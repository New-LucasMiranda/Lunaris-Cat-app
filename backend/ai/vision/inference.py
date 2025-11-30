import cv2
from backend.ai.vision.bbox_utils import choose_and_convert_bbox

def infer_objects(model, frame, conf_threshold=0.25, top_k=8):
    """
    Inferência de objetos usando somente .pt (Ultralytics YOLO)
    Retorna lista de detecções: {"label", "bbox", "confidence"}.
    """
    detections = []
    try:
        h, w = frame.shape[:2]
        results = model(frame)
        for det in results[0].boxes:
            try:
                conf = float(det.conf)
                if conf < conf_threshold:
                    continue
                cls_id = int(det.cls)
                label = str(model.names[cls_id] if hasattr(model, "names") else cls_id)
                x1, y1, x2, y2 = map(float, det.xyxy[0].tolist())
                bbox = choose_and_convert_bbox((x1, y1, x2, y2), w, h, normalized=False)
                detections.append({
                    "label": str(label),
                    "bbox": [int(coord) for coord in bbox],
                    "confidence": float(conf)
                })
            except Exception:
                continue

        # Ordena por confiança e aplica top_k
        detections = sorted(detections, key=lambda d: -d["confidence"])[:top_k]

        # Blindagem final
        for det in detections:
            det["confidence"] = float(det.get("confidence", 0))
            det["label"] = str(det.get("label", "unknown"))
            det["bbox"] = [int(c) for c in det.get("bbox", [0,0,0,0])]

        return detections
    except Exception as e:
        print(f"[ERRO INFER_OBJECTS] {type(e).__name__}: {e}")
        return []

def infer_classification(model, crop):
    """
    Classifica um crop (BGR) usando modelo .pt
    Retorna label textual ou 'unknown'.
    """
    try:
        if crop is None or crop.size == 0:
            return "unknown"

        resized = cv2.resize(crop, (640, 640))
        label = "unknown"
        try:
            res = model(resized)
            if hasattr(res[0], "probs") and res[0].probs is not None:
                top_idx = int(res[0].probs.top1)
                label = str(model.names[top_idx] if hasattr(model, "names") else top_idx)
        except Exception:
            label = "unknown"

        return label
    except Exception as e:
        print(f"[ERRO INFER_CLASSIFICATION] {type(e).__name__}: {e}")
        return "unknown"
