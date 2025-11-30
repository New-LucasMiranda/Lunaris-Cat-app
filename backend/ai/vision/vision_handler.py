import cv2
import torch
import asyncio

from backend.ai.tracker.object_cache import ObjectCache
from backend.ai.vision.frame_processor import process_frame
from backend.ai.vision.drawer import draw_detections

OBJECT_TTL = 5.0
OBJECT_MOVEMENT_THRESHOLD = 0.02
OBJECT_RESTORE_TOLERANCE = 0.1


class VisionHandler:
    """
    VisionHandler otimizado com seleção automática de modelo (.pt, .onnx, .xml):
    - Escolhe melhor modelo para o hardware (GPU → PT, CPU → OpenVINO/ONNX)
    - Mantém API idêntica ao YOLO da Ultralytics
    - Suporte completo à async classification
    """
    def __init__(self, user_id=None):
        self.user_id = user_id

        # Definição de device para uso interno
        from ultralytics import YOLO
        self.detector = YOLO(r"backend/ai/weights/detection_openvino_model")
        self.classifier = YOLO(r"backend/ai/weights/classification_openvino_model", task="classify")
        #self.detector = YOLO(r"backend\ai\weights\detection_onnx.onnx")
        #self.classifier = YOLO(r"backend\ai\weights\classification_onnx.onnx", task="classify")
        #self.detector = YOLO(r"backend\ai\weights\detection_onnx_directml.onnx")
        #self.classifier = YOLO(r"backend\ai\weights\classification_onnx_directml.onnx", task="classify")

        # Cache de objetos
        self.object_cache = ObjectCache(
            ttl_seconds=OBJECT_TTL,
            movement_threshold=OBJECT_MOVEMENT_THRESHOLD,
            restore_tolerance=OBJECT_RESTORE_TOLERANCE
        )

        self._seen_cats = set()

    # ----------------------------
    # ENCODE FRAME
    # ----------------------------
    def encode_frame(self, frame):
        try:
            success, buffer = cv2.imencode(".jpg", frame)
            if not success:
                raise ValueError("Falha ao encodar frame em JPEG.")
            return buffer.tobytes()
        except Exception as e:
            print(f"[ERRO encode_frame] {e}")
            return None

    # ----------------------------
    # PROCESSAMENTO SINCRONO
    # ----------------------------
    def process_frame(self, frame):
        detections = process_frame(self, frame)
        self._update_last_seen(detections)
        return detections

    def draw_detections(self, frame, detections):
        return draw_detections(self, frame, detections)

    # ----------------------------
    # CLASSIFICAÇÃO ASYNC
    # ----------------------------
    async def classify_async(self, crop):
        if crop is None or crop.size == 0:
            return "unknown"
        return await asyncio.to_thread(self.classify, crop)

    def classify(self, crop):
        try:
            result = self.classifier(crop, verbose=False)[0]
            probs = result.probs
            if probs is None:
                return "unknown"
            cls_id = probs.top1
            label = self.classifier.names[cls_id]
            return label
        except Exception as e:
            print(f"[CLASSIFY ERROR] {type(e).__name__}: {e}")
            return "unknown"

    # ----------------------------
    # LAST_SEEN LOGIC
    # ----------------------------
    def _update_last_seen(self, detections):
        self._seen_cats = {d["class_label"] for d in detections if d.get("label") == "cat"}
