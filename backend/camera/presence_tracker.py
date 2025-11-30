# backend/camera/presence_tracker.py
from typing import List, Dict, Any, Set
from backend.ai.tracker.object_cache import ObjectCache
import time
import threading

class PresenceTracker:
    """
    Gerencia presença dos gatos exclusivamente e notifica ActionTracker.
    Funcionalidade original mantida.
    """

    def __init__(self, vision, action_tracker=None, exit_debounce: float = 1.0,
                 enter_threshold: int = 2, exit_threshold: int = 2):
        self.vision = vision
        self.cache = ObjectCache(ttl_seconds=3, movement_threshold=10)
        self.action_tracker = action_tracker

        # trava para evitar reentrância
        self._processing_lock = threading.Lock()

        # debounce para saídas
        self._last_exit_notified: Dict[str, float] = {}
        self.exit_debounce = exit_debounce

        # threshold para entrada e saída
        self.enter_threshold = enter_threshold
        self.exit_threshold = exit_threshold
        self._pending_entries: Dict[str, int] = {}
        self._pending_exits: Dict[str, int] = {}

        # set interno para registro único de entradas
        self._cats_inside: Set[str] = set()

    def _names_from_cache_keys(self, keys: Set[str]) -> Set[str]:
        return {k.split(":", 1)[0] for k in keys}

    # ================= Async Update =================
    async def update(self, user_id: str, detections: List[Dict[str, Any]]):
        if not self._processing_lock.acquire(blocking=False):
            print("🔁 [Presence] update ignorado — já está em processamento (reentrância).")
            return

        try:
            cats_before = self.cache.get_cats(user_id)
            visible_names = set()
            visible_bboxes = []
            registered_this_frame = set()  # evita registro duplicado neste frame

            for det in detections:
                if det.get("label") != "cat":
                    continue
                name = det.get("class_label")
                bbox = det.get("bbox")
                if not name or bbox is None:
                    continue

                print(f"🐾 [Presence] Gato detectado: {name} bbox={bbox}")

                # registro seguro no cache
                cats_cache = self.cache.get_cats(user_id)
                matched_key = None
                for key, data in cats_cache.items():
                    if key.startswith(name + ":"):
                        dist = self.cache._center_distance(data["bbox"], bbox)
                        size = max(bbox[2]-bbox[0], bbox[3]-bbox[1])
                        if dist < 0.05 * size:
                            data["bbox"] = bbox
                            data["last_seen"] = time.time()
                            matched_key = key
                            break

                self._pending_entries[name] = self._pending_entries.get(name, 0) + 1
                self._pending_exits.pop(name, None)

                if (self._pending_entries[name] >= self.enter_threshold and
                    name not in self._cats_inside and
                    name not in registered_this_frame):
                    print(f"➕ [Presence] Novo gato '{name}' registrado após {self.enter_threshold} frames.")
                    self.cache.register_cat(user_id, name, bbox)
                    registered_this_frame.add(name)
                    self._cats_inside.add(name)
                    self._pending_entries.pop(name, None)

                    # notificar ActionTracker async
                    if self.action_tracker is not None:
                        try:
                            await self.action_tracker.process_detections([{
                                "label": "cat",
                                "class_label": name,
                                "event": "entered"
                            }], user_id=user_id)
                        except Exception as e:
                            print(f"❌ [Presence] Falha ao notificar ActionTracker (entered): {e}")

                visible_names.add(name)
                visible_bboxes.append(bbox)

            for pending_name in list(self._pending_entries.keys()):
                if pending_name not in visible_names:
                    self._pending_entries.pop(pending_name, None)

            self.cache.refresh_cats_visibility(user_id, visible_bboxes)
            removed_keys = self.cache.cleanup_cats(user_id)
            removed_unique = list(dict.fromkeys(removed_keys))

            # Saídas
            now = time.time()
            for cat_name in list(self._cats_inside):
                if cat_name in visible_names:
                    self._pending_exits.pop(cat_name, None)
                    continue

                self._pending_exits[cat_name] = self._pending_exits.get(cat_name, 0) + 1
                count = self._pending_exits[cat_name]
                if count < self.exit_threshold:
                    continue

                last = self._last_exit_notified.get(cat_name, 0)
                if now - last < self.exit_debounce:
                    continue

                print(f"🟧 [Presence] Gato saiu: {cat_name}")
                if self.action_tracker is not None:
                    try:
                        await self.action_tracker.process_detections([{
                            "label": "cat",
                            "class_label": cat_name,
                            "event": "exited",
                            "disappeared": True
                        }], user_id=user_id)
                    except Exception as e:
                        print(f"❌ [Presence] Falha ao notificar ActionTracker (exited): {e}")

                self._last_exit_notified[cat_name] = now
                self._pending_exits.pop(cat_name, None)
                self._cats_inside.discard(cat_name)

        finally:
            self._processing_lock.release()
