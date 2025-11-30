import time
import asyncio, inspect
from datetime import datetime, timezone

from .utils import get_center
from backend.database import SessionLocal
from backend.services.pet_service import update_last_seen

from .object_resolver import ObjectResolver
from .interaction import InteractionManager


class ActionTracker:
    """
    ActionTracker otimizado, assíncrono e de alta performance.
    Logs de ação enviados via WS se ws_sender definido.
    """

    def __init__(self, object_cache=None, metadata_callback=None, fps=30):
        self.db = SessionLocal()
        self._action_service = None  # lazy init
        self.object_cache = object_cache
        self.metadata_callback = metadata_callback
        self.fps = fps

        self.active_interactions = {}  # {(user_id, cat_name): {...}}

        self.resolver = ObjectResolver(object_cache)
        self.interactions = InteractionManager(
            active_interactions=self.active_interactions,
            action_service=self.action_service  # usa property
        )

        # WebSocket sender opcional
        self.ws_sender = None

        # Semaphore para limitar paralelismo
        self._semaphore = asyncio.Semaphore(4)

        # Fila interna de tasks
        self._task_queue = asyncio.Queue(maxsize=16)
        self._worker_task = asyncio.create_task(self._worker_loop())

    @property
    def action_service(self):
        """Import lazy do ActionService para evitar circular import"""
        if self._action_service is None:
            from backend.services.action_service import ActionService
            self._action_service = ActionService(self.db)
        return self._action_service

    # ========================== Worker Loop ==========================
    async def _worker_loop(self):
        while True:
            func, args = await self._task_queue.get()
            async with self._semaphore:
                try:
                    if inspect.iscoroutinefunction(func):
                        await func(*args)
                    else:
                        await asyncio.to_thread(func, *args)
                except Exception as e:
                    print(f"❌ [ActionTracker Worker] {e}")

    # =================================================================
    # PROCESSAMENTO PRINCIPAL (async)
    # =================================================================
    async def process_detections(self, detections, user_id=None):
        now = time.time()

        # Eventos de saída (PresenceTracker)
        for det in detections:
            if det.get("event") == "exited" and det.get("label") == "cat":
                name = det.get("class_label")
                await self._task_queue.put((self._update_last_seen, (user_id, name, "cat")))
                return

        cats = [d for d in detections if d.get("label") == "cat"]
        objects = [d for d in detections if d.get("label") in ["bowl", "sandbox"]]

        print(f"\n🧠 [ActionTracker] {len(cats)} gatos, {len(objects)} objetos")

        # Atualizar cache
        if self.object_cache and user_id:
            self.resolver.update_cache_with_detections(user_id, objects)

        # Processar cada gato de forma paralela
        tasks = [self._process_cat(cat, objects, user_id, now) for cat in cats]
        await asyncio.gather(*tasks)

    # ========================== Processar cada gato ==========================
    async def _process_cat(self, cat, objects, user_id, now):
        pet_name = cat.get("class_label")
        bbox_cat = cat.get("bbox")
        if not pet_name or not bbox_cat:
            return

        cx, cy = get_center(bbox_cat)

        # Melhor objeto (ou cache)
        best_obj, overlap_val = self.resolver.best_object_or_cache(bbox_cat, objects, user_id)
        best_action = self.resolver.resolve_object_type(best_obj) if best_obj else None

        if best_action:
            log_msg = f"{pet_name} → {best_action} ({overlap_val:.3f})"
            print(f"🔗 {log_msg}")
            await self._send_ws_log("info", log_msg)

        # Enviar ao InteractionManager (não bloqueante)
        await self._task_queue.put((
            self.interactions.process_interaction,
            (user_id, pet_name, best_action, overlap_val, bbox_cat, cx, cy, now)
        ))

    # =================================================================
    # UPDATE LAST SEEN (async-friendly)
    # =================================================================
    async def _update_last_seen(self, user_id, pet_name, species):
        try:
            update_last_seen(self.db, user_id, pet_name, species)
            msg = f"LastSeen atualizado: {pet_name}"
            print(f"🟢 {msg}")
            await self._send_ws_log("last_seen", msg)
        except Exception as e:
            print(f"❌ [LastSeen] {e}")

    # =================================================================
    # FUNÇÃO AUXILIAR WS
    # =================================================================
    async def _send_ws_log(self, log_type, message):
        """Envia logs via WebSocket, se ws_sender estiver definido"""
        if not self.ws_sender:
            return
        timestamp = datetime.now().strftime("%d/%m %H:%M:%S")
        payload = {"type": log_type, "message": message, "timestamp": timestamp}
        try:
            await self.ws_sender(payload)
        except Exception as e:
            print(f"❌ [WS_SEND] {e}")
