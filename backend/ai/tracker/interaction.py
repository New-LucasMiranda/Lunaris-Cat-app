import asyncio
from datetime import datetime, timezone

from .constants import (
    MIN_OVERLAP_RATIO, MAX_MISSED_FRAMES,
    MIN_ACTION_DURATION, MAX_MOVEMENT_THRESHOLD
)
from .utils import calculate_stability_ratio
from backend.database import SessionLocal
from backend.services.pet_service import resolve_pet_id


class InteractionManager:

    def __init__(self, active_interactions, action_service):
        self.active_interactions = active_interactions
        self.action_service = action_service
        self.ws_sender = None  # opcional, será setado pelo ActionTracker

    # =================================================================
    # PROCESSAR INTERAÇÃO
    # =================================================================
    def process_interaction(self, user_id, pet_name, action_type,
                            overlap_val, bbox, cx, cy, now):

        key = (user_id, pet_name)
        found_interaction = False

        # =====================================================
        # EXISTE INTERAÇÃO ATIVA?
        # =====================================================
        if key in self.active_interactions:
            inter = self.active_interactions[key]
            current_action = inter["action_type"]

            # Mantém ou perde contato
            if action_type == current_action and overlap_val >= MIN_OVERLAP_RATIO:
                inter["missed_frames"] = 0
            else:
                inter["missed_frames"] += 1

            # ---------------------------------------------------
            # Troca de ação
            # ---------------------------------------------------
            if action_type and action_type != current_action and overlap_val >= MIN_OVERLAP_RATIO:
                self._log_ws(f"[Swap] {pet_name}: {current_action} → {action_type}")
                self._finalize_interaction(key, now, persist_thresholds=True)
                self._update_or_start(user_id, pet_name, action_type, cx, cy, bbox, now)
                found_interaction = True

            else:
                # Continuação
                self._update_or_start(user_id, pet_name, current_action, cx, cy, bbox, now)
                found_interaction = True

            # Finalização automática
            if inter["missed_frames"] > MAX_MISSED_FRAMES:
                self._log_ws(f"[AutoFinalize] {pet_name} perdeu o objeto.")
                self._finalize_interaction(key, now, persist_thresholds=True)

        # =====================================================
        # INICIAR NOVA INTERAÇÃO
        # =====================================================
        elif action_type and overlap_val >= MIN_OVERLAP_RATIO:
            self._log_ws(f"[Start] {pet_name} começou '{action_type}'")
            self._update_or_start(user_id, pet_name, action_type, cx, cy, bbox, now)
            found_interaction = True

        # =====================================================
        # FRAME NÃO DETECTOU MAIS OBJETO
        # =====================================================
        if key in self.active_interactions and not found_interaction:
            inter = self.active_interactions[key]
            inter["missed_frames"] += 1

            if inter["missed_frames"] > MAX_MISSED_FRAMES:
                self._log_ws(f"[Timeout] Perdeu contato com {pet_name}.")
                self._finalize_interaction(key, now, persist_thresholds=True)

    # =================================================================
    # INICIAR / ATUALIZAR
    # =================================================================
    def _update_or_start(self, user_id, pet_name, action_type, cx, cy, bbox, now):
        key = (user_id, pet_name)
        if key not in self.active_interactions:
            # Início
            self.active_interactions[key] = {
                "action_type": action_type,
                "start": now,
                "bbox_history": [bbox],
                "positions": [(cx, cy)],
                "frame_count": 1,
                "last_seen": now,
                "missed_frames": 0
            }
        else:
            # Atualização
            inter = self.active_interactions[key]
            inter["bbox_history"].append(bbox)
            inter["positions"].append((cx, cy))
            inter["frame_count"] += 1
            inter["last_seen"] = now

    # =================================================================
    # FINALIZAR
    # =================================================================
    def _finalize_interaction(self, key, now_ts, persist_thresholds=False):
        inter = self.active_interactions.pop(key, None)
        if not inter:
            return

        duration = now_ts - inter["start"]
        stability = calculate_stability_ratio(inter["positions"], inter["bbox_history"])

        # ------------------------ Thresholds ------------------------
        if persist_thresholds:
            if duration < MIN_ACTION_DURATION:
                self._log_ws(f"[Reject] Duração insuficiente ({duration:.2f}s)")
                return

            if stability > MAX_MOVEMENT_THRESHOLD:
                self._log_ws(f"[Reject] Movimento instável ({stability:.4f})")
                return

        user_id, pet_name = key

        # Resolver pet_id
        db = SessionLocal()
        try:
            pet_id = resolve_pet_id(db, user_id, pet_name, "cat")
        finally:
            db.close()

        if not pet_id:
            self._log_ws(f"[Reject] pet_id não encontrado para {pet_name}")
            return

        start_dt = datetime.fromtimestamp(inter["start"], tz=timezone.utc)
        end_dt = datetime.fromtimestamp(now_ts, tz=timezone.utc)

        # Persistir no banco
        try:
            self.action_service.create_action(
                pet_id=pet_id,
                action_type=inter["action_type"],
                start_time=start_dt,
                end_time=end_dt
            )
            self._log_ws(f"[Saved] Ação '{inter['action_type']}' registrada para {pet_name}")
        except Exception as e:
            self._log_ws(f"[DBError] {e}")

    # =================================================================
    # FUNÇÃO AUXILIAR WS
    # =================================================================
    def _log_ws(self, message):
        """Loga no console e envia via WebSocket, se disponível"""
        timestamp = datetime.now().strftime("%d/%m %H:%M:%S")
        print(f"{timestamp} {message}")
        if self.ws_sender:
            asyncio.create_task(self.ws_sender({
                "type": "action_log",
                "message": message,
                "timestamp": timestamp
            }))
