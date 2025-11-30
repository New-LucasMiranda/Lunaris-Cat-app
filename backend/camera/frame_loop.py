import cv2
import asyncio
from backend.ai.vision.inference import infer_objects

CROP_PADDING = 5  # pixels extras

async def process_single_frame_async(frame, vision, input_size, executor, classify_semaphore=None, target_fps=12, last_results=None):
    """Processa um frame equilibrando FPS e acurácia"""
    loop = asyncio.get_running_loop()
    
    # 1️⃣ Limita taxa de processamento
    min_interval = 1.0 / target_fps
    if not hasattr(process_single_frame_async, "_last_time"):
        process_single_frame_async._last_time = 0.0
    now = loop.time()
    elapsed = now - process_single_frame_async._last_time
    if elapsed < min_interval:
        await asyncio.sleep(min_interval - elapsed)
    process_single_frame_async._last_time = loop.time()

    # 2️⃣ Detecção rápida
    detections = await loop.run_in_executor(executor, _detect_objects_sync, frame, vision, input_size)

    # 3️⃣ Preparar crops
    crops = []
    h, w = frame.shape[:2]
    for det in detections:
        if det["label"] in ["cat", "bowl"]:
            x1, y1, x2, y2 = det["bbox"]
            x1_pad = max(x1 - CROP_PADDING, 0)
            y1_pad = max(y1 - CROP_PADDING, 0)
            x2_pad = min(x2 + CROP_PADDING, w-1)
            y2_pad = min(y2 + CROP_PADDING, h-1)
            crop = frame[y1_pad:y2_pad, x1_pad:x2_pad]
            crops.append((det, crop, det["label"]))
        else:
            det["class_label"] = None
            det["final_label"] = det["label"]

    # 4️⃣ Classificação async
    if crops:
        await _classify_crops_async(crops, vision, classify_semaphore)

    # 5️⃣ Annotate frame
    try:
        annotated = vision.draw_detections(frame, detections)
    except Exception as e:
        print(f"⚠️ [Frame] Erro ao desenhar BBoxes: {e}")
        annotated = frame

    # 6️⃣ Encode para bytes (JPEG alta qualidade)
    try:
        _, buf = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
        frame_bytes = buf.tobytes()
    except Exception as e:
        print(f"⚠️ [Frame] Falha ao encodar frame: {e}")
        frame_bytes = None

    return detections, frame_bytes


def _detect_objects_sync(frame, vision, input_size):
    """Detecção sync com redimensionamento equilibrado"""
    h, w = frame.shape[:2]
    scale = min(input_size / max(h, w), 1.0)
    small_frame = cv2.resize(frame, (int(w*scale), int(h*scale)), interpolation=cv2.INTER_LINEAR) if scale < 1 else frame
    try:
        detections = infer_objects(vision.detector, small_frame)
    except Exception as e:
        print(f"❌ [Detect] Erro: {type(e).__name__} - {e}")
        detections = []

    # Ajusta bbox para frame original
    if scale < 1:
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            det["bbox"] = (
                max(int(x1/scale), 0),
                max(int(y1/scale), 0),
                min(int(x2/scale), w-1),
                min(int(y2/scale), h-1)
            )
    return detections


async def _classify_crops_async(crops, vision, semaphore=None):
    """Classifica crops async, limitado por semaphore"""
    loop = asyncio.get_running_loop()
    tasks = []
    for det, crop, lbl in crops:
        if semaphore:
            tasks.append(_sem_classify(det, crop, lbl, vision, semaphore, loop))
        else:
            tasks.append(loop.run_in_executor(None, _classify_crop, det, crop, lbl, vision))
    if tasks:
        await asyncio.gather(*tasks)


async def _sem_classify(det, crop, lbl, vision, semaphore, loop):
    async with semaphore:
        await loop.run_in_executor(None, _classify_crop, det, crop, lbl, vision)


def _classify_crop(det, crop, lbl, vision):
    try:
        if crop.size == 0:
            class_label = "unknown"
        else:
            class_label = vision.classify(crop)
    except Exception as e:
        print(f"❌ [Classify] Erro: {type(e).__name__} - {e}")
        class_label = "unknown"
    det["class_label"] = class_label
    det["final_label"] = f"{lbl} - {class_label}"
