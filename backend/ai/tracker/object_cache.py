import time
from collections import defaultdict
from math import sqrt


class ObjectCache:
    """
    Cache unificado para objetos e gatos.
    - Objetos estáticos: bowls, sandbox etc.
    - Gatos com TTL independente.
    - Contador isolado para evitar conflitos com identificadores reais.
    """

    def __init__(self, ttl_seconds=10, movement_threshold=0.02, restore_tolerance=3.0):
        self.ttl_seconds = ttl_seconds
        self.movement_threshold = movement_threshold
        self.restore_tolerance = restore_tolerance

        # cache[user_id] = {
        #   "objects": { "bowl:1": {...}, ... },
        #   "cats":    { "Simba:1": {...}, ... },
        #   "_counter": 0
        # }
        self.cache = {}

    # ============================================================
    # ESTRUTURA POR USUÁRIO
    # ============================================================
    def _ensure_user(self, user_id: str):
        if user_id not in self.cache:
            self.cache[user_id] = {
                "objects": {},
                "cats": {},
                "_counter": 0
            }

    # ============================================================
    # UTILIDADES
    # ============================================================
    def _next_counter(self, user_id: str) -> int:
        self._ensure_user(user_id)
        self.cache[user_id]["_counter"] += 1
        return self.cache[user_id]["_counter"]

    def _iou(self, bbox1, bbox2):
        x1_min, y1_min, x1_max, y1_max = bbox1
        x2_min, y2_min, x2_max, y2_max = bbox2

        inter_x1 = max(x1_min, x2_min)
        inter_y1 = max(y1_min, y2_min)
        inter_x2 = min(x1_max, x2_max)
        inter_y2 = min(y1_max, y2_max)

        inter_area = max(0, inter_x2 - inter_x1) * max(0, inter_y2 - inter_y1)
        area1 = (x1_max - x1_min) * (y1_max - y1_min)
        area2 = (x2_max - x2_min) * (y2_max - y2_min)

        union = area1 + area2 - inter_area
        return inter_area / union if union > 0 else 0

    def _center_distance(self, bbox1, bbox2):
        x1_c = (bbox1[0] + bbox1[2]) / 2
        y1_c = (bbox1[1] + bbox1[3]) / 2
        x2_c = (bbox2[0] + bbox2[2]) / 2
        y2_c = (bbox2[1] + bbox2[3]) / 2
        return sqrt((x1_c - x2_c) ** 2 + (y1_c - y2_c) ** 2)

    def _bbox_is_visible(self, bbox, visible_bboxes):
        for vb in visible_bboxes:
            if self._iou(bbox, vb) > 0.25:
                return True
        return False

    # ============================================================
    # VALIDAÇÃO
    # ============================================================
    def _validate_object_input(self, label, bbox):
        if not label or not isinstance(label, str):
            print(f"⚠️ [Cache] Objeto inválido ignorado (label): {label}")
            return False
        if (
            not bbox
            or not isinstance(bbox, (tuple, list))
            or len(bbox) != 4
            or not all(isinstance(x, (int, float)) for x in bbox)
        ):
            print(f"⚠️ [Cache] Objeto inválido ignorado (bbox): {bbox}")
            return False
        return True

    # ============================================================
    # OBJETOS ESTÁTICOS (versão final corrigida)
    # ============================================================
    def register_object(self, user_id, obj: dict):
        """
        Esperado:
        {
            "label": "bowl",
            "class_label": "Water bowl",  # normalizado
            "bbox": [...]
        }
        """

        obj_label = obj.get("class_label") or obj.get("label")
        bbox = obj.get("bbox")

        if not self._validate_object_input(obj_label, bbox):
            return None

        self._ensure_user(user_id)
        objects = self.cache[user_id]["objects"]

        matched_key = None
        now = time.time()

        # Matching por class_label (consistente entre frames)
        for key, data in objects.items():
            if data.get("class_label") != obj_label:
                continue

            iou = self._iou(data["bbox"], bbox)
            dist = self._center_distance(data["bbox"], bbox)

            if iou > 0.8 or dist < self.movement_threshold:
                matched_key = key
                break

        # Atualiza objeto existente
        if matched_key:
            objects[matched_key]["bbox"] = bbox
            objects[matched_key]["timestamp"] = now
            return matched_key

        # Novo objeto
        key = f"{obj_label}:{self._next_counter(user_id)}"
        objects[key] = {
            "label": obj.get("label"),
            "class_label": obj.get("class_label"),
            "bbox": bbox,
            "timestamp": now
        }

        print(f"📦 [Cache] Novo objeto registrado: {obj_label} → {key}")
        return key

    def refresh_visibility(self, user_id, cats):
        self._ensure_user(user_id)
        now = time.time()
        objects = self.cache[user_id]["objects"]

        for key, data in objects.items():
            obj_bbox = data["bbox"]
            for cat in cats:
                overlap = self._iou(obj_bbox, cat["bbox"])
                if overlap > 0.25:
                    data["timestamp"] = now
                    print(f"🔄 [Cache] Objeto '{data['label']}' visível por gato '{cat['label']}'")
                    break

    def cleanup(self, user_id):
        self._ensure_user(user_id)
        now = time.time()
        objects = self.cache[user_id]["objects"]

        to_remove = [
            key for key, data in objects.items()
            if now - data["timestamp"] > self.ttl_seconds
        ]

        for key in to_remove:
            print(f"🗑️ [Cache] Removendo objeto expirado: {key}")
            del objects[key]

    # ============================================================
    # GATOS (TTL INDEPENDENTE)
    # ============================================================
    def register_cat(self, user_id: str, name: str, bbox, ttl: int = None):
        if not self._validate_object_input("cat", bbox) or not name:
            return None

        self._ensure_user(user_id)
        now = time.time()
        cats = self.cache[user_id]["cats"]

        # Atualização
        if name in cats:
            dist = self._center_distance(cats[name]["bbox"], bbox)
            size = max(bbox[2] - bbox[0], bbox[3] - bbox[1])
            if dist > size * 0.1:
                cats[name]["bbox"] = bbox
                print(f"📍 [Cache] Atualizando posição do gato: {name}")

            cats[name]["last_seen"] = now
            return name

        # Novo gato
        cats[name] = {
            "label": "cat",
            "bbox": bbox,
            "last_seen": now,
            "ttl": ttl or self.ttl_seconds
        }

        print(f"🐾 [Cache] Novo gato registrado: {name}")
        return name

    def get_cats(self, user_id: str):
        self._ensure_user(user_id)
        return self.cache[user_id]["cats"]

    def refresh_cats_visibility(self, user_id: str, visible_bboxes):
        self._ensure_user(user_id)
        cats = self.get_cats(user_id)
        now = time.time()
        for key, data in cats.items():
            if self._bbox_is_visible(data["bbox"], visible_bboxes):
                data["last_seen"] = now
                print(f"🔄 [Cache] Gato '{key}' visível")

    def cleanup_cats(self, user_id: str):
        self._ensure_user(user_id)
        cats = self.get_cats(user_id)
        now = time.time()
        removed = []

        for key, data in list(cats.items()):
            if now - data["last_seen"] > data["ttl"]:
                print(f"🗑️ [Cache] Removendo gato expirado: {key}")
                del cats[key]
                removed.append(key)

        return removed

    # ============================================================
    # LEITURA DE OBJETOS
    # ============================================================
    def get_objects(self, user_id):
        self._ensure_user(user_id)
        return self.cache[user_id]["objects"]
