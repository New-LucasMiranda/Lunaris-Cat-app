from .utils import calculate_overlap
from .constants import OBJECT_TYPES, MIN_OVERLAP_RATIO

CACHE_STRICT_THRESHOLD = 0.40
OVERLAP_SAME_OBJECT = 0.99


class ObjectResolver:

    def __init__(self, object_cache=None):
        self.object_cache = object_cache

    # =================================================================
    # Atualizar cache com detecções
    # =================================================================
    def update_cache_with_detections(self, user_id, objects):
        cached_objs = self.object_cache.get_objects(user_id)

        for obj in objects:
            raw_name = obj.get("class_label") or obj.get("label")
            name = (raw_name or "").strip().lower()
            bbox = obj.get("bbox")

            if not name or not bbox:
                continue

            best_match = None
            best_overlap = 0

            # MATCH COM CACHE EXISTENTE
            for key, data in cached_objs.items():
                existing_name = (data.get("label") or "").strip().lower()
                if existing_name != name:
                    continue

                ov = calculate_overlap(bbox, data.get("bbox", bbox))
                if ov > best_overlap:
                    best_overlap = ov
                    best_match = key

            # DECISÃO
            if best_match:
                old_bbox = cached_objs[best_match].get("bbox", bbox)
                ov = calculate_overlap(bbox, old_bbox)

                if ov < OVERLAP_SAME_OBJECT:
                    # atualizar bounding box (movimento)
                    self.object_cache.register_object(
                        user_id,
                        {
                            "label": name,
                            "class_label": name,
                            "bbox": bbox
                        }
                    )
                # se overlap alto, nada faz
            else:
                # novo objeto no cache
                self.object_cache.register_object(
                    user_id,
                    {
                        "label": name,
                        "class_label": name,
                        "bbox": bbox
                    }
                )

    # =================================================================
    # Melhor objeto entre frame e cache
    # =================================================================
    def best_object_or_cache(self, bbox_cat, objects, user_id):

        # padronizar visíveis
        for o in objects:
            lbl = o.get("label") or o.get("class_label")
            lbl = (lbl or "").strip().lower()
            o["label"] = lbl
            o["class_label"] = lbl

        best_obj, best_overlap = self._choose_best_object(bbox_cat, objects)

        # TENTAR CACHE
        cached_objs = self.object_cache.get_objects(user_id)

        for key, data in cached_objs.items():
            bbox_cached = data.get("bbox")
            if not bbox_cached:
                continue

            data_label = (data.get("label") or "").strip().lower()
            data["label"] = data_label
            data["class_label"] = data_label

            ov = calculate_overlap(bbox_cat, bbox_cached)

            if ov > best_overlap:
                best_overlap = ov
                best_obj = data

        return best_obj, best_overlap

    # =================================================================
    # Escolher melhor objeto visível
    # =================================================================
    def _choose_best_object(self, bbox_cat, objects):
        best_obj = None
        best_overlap = 0

        x1_min, y1_min, x1_max, y1_max = bbox_cat
        area_cat = (x1_max - x1_min) * (y1_max - y1_min)

        for obj in objects:
            bbox = obj.get("bbox")
            if not bbox:
                continue

            ox1, oy1, ox2, oy2 = bbox

            inter_x = max(0, min(x1_max, ox2) - max(x1_min, ox1))
            inter_y = max(0, min(y1_max, oy2) - max(y1_min, oy1))

            if inter_x == 0 or inter_y == 0:
                continue

            inter_area = inter_x * inter_y
            ratio = inter_area / area_cat

            if ratio > best_overlap:
                best_overlap = ratio
                best_obj = obj

        return best_obj, best_overlap

    # =================================================================
    # Resolver tipo de ação
    # =================================================================
    def resolve_object_type(self, obj):
        if not obj:
            return None

        label = (obj.get("label") or "").strip().lower()
        class_label = (obj.get("class_label") or "").strip().lower()

        # sandbox → sempre use_sandbox
        if label == "sandbox":
            return "use_sandbox"

        # desnormalizado: compara original com lowercase
        object_types_norm = {k.lower(): v for k, v in OBJECT_TYPES.items()}

        # qualquer bowl (frame ou cache)
        if label in ("bowl", "food bowl", "water bowl"):
            if class_label in object_types_norm:
                return object_types_norm[class_label]

        return None
