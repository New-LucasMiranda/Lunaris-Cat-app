import cv2
from backend.ai.tracker.object_cache import ObjectCache
from backend.ai.vision.inference import infer_objects, infer_classification

def process_frame(handler, frame):
    """
    Orquestra detecção -> cache -> classificação refinada.
    Corrigido para evitar erros de ordenação e problemas de bbox.
    """

    # 1. Inferência bruta
    detections = infer_objects(handler.detector, frame)

    # Nenhuma detecção → limpar cache e sair
    if not detections:
        try:
            handler.object_cache.cleanup(handler.user_id)
        except Exception:
            pass
        return []

    refined = []

    for det in detections:

        # ---------- LABEL SEMPRE STRING ----------
        label = str(det.get("label", "unknown"))
        det["label"] = label

        # ---------- BBOX FORÇADA A INTEIROS ----------
        try:
            x1, y1, x2, y2 = map(int, det["bbox"])
        except Exception:
            # bbox inválida → ignora
            continue

        # ---------- SANITY CLAMP ----------
        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(frame.shape[1] - 1, x2)
        y2 = min(frame.shape[0] - 1, y2)

        if x2 <= x1 or y2 <= y1:
            continue

        # ---------- CLASSIFICAÇÃO APENAS CAT/BOWL ----------
        if label == "cat" or "bowl" in label:
            crop = frame[y1:y2, x1:x2]
            if crop.size > 0:
                try:
                    identity = infer_classification(handler.classifier, crop)
                    det["identity"] = identity if identity != "unknown" else None
                except Exception as e:
                    print(f"[CLASSIFICATION] Erro: {e}")
                    det["identity"] = None
        else:
            det["identity"] = None

        # ---------- ATUALIZA CACHE ----------
        try:
            handler.object_cache.register_object(handler.user_id, label, (x1, y1, x2, y2))
        except Exception as e:
            print(f"[CACHE] Erro ao registrar objeto: {e}")

        refined.append(det)

    # ---------- LIMPA OBJETOS QUE SUMIRAM ----------
    try:
        handler.object_cache.cleanup(handler.user_id)
    except:
        pass

    # ---------- ORDENAR DETECÇÕES SEM ERROS ----------
    # - label convertido para str
    # - confiança convertida para float (evita comparação inválida)
    try:
        refined = sorted(
            refined,
            key=lambda d: (str(d["label"]), -float(d.get("confidence", 0)))
        )
    except Exception as e:
        print(f"[SORT] Erro ao ordenar detecções: {e}")

    return refined
