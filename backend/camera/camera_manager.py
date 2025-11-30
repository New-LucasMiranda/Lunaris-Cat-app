import cv2
import asyncio
import time
import mimetypes
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor

from backend.ai.vision.vision_handler import VisionHandler
from backend.camera.presence_tracker import PresenceTracker
from backend.ai.tracker.action_tracker import ActionTracker
from backend.camera.frame_loop import process_single_frame_async
from backend.camera.vlc_capture import VLCCapture


def is_video_file(url: str) -> bool:
    """Detecta automaticamente se a URL é um arquivo de vídeo local."""
    path = urlparse(url).path
    mtype, _ = mimetypes.guess_type(path)

    if mtype and mtype.startswith("video"):
        return True

    video_ext = (".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv")
    return path.lower().endswith(video_ext)


# ... todas as imports continuam iguais

class CameraManager:
    """CameraManager com auto deteção de vídeo/câmera e FPS real."""

    def __init__(self, max_workers=4, input_size=256, target_fps=12, classify_concurrency=4):
        print("🟦 [CameraManager] Inicializando...")

        # Vision + trackers
        self.vision = VisionHandler()
        self.presence_tracker = PresenceTracker(self.vision)

        try:
            self.action_tracker = ActionTracker(object_cache=self.presence_tracker.cache)
            self.presence_tracker.action_tracker = self.action_tracker

            # Passar WS sender
            self.action_tracker.ws_sender = self._ws_send_log

            print("🟩 ActionTracker conectado.")
        except:
            self.action_tracker = None
            print("❌ Erro ao conectar ActionTracker.")

        # Infra
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.input_size = input_size
        self.target_fps = target_fps

        self.frame_queue = asyncio.Queue(maxsize=1)
        self.ws_queue = asyncio.Queue(maxsize=1)
        self.classify_semaphore = asyncio.Semaphore(classify_concurrency)

        self.callback = None
        self.camera_task = None
        self.process_task = None
        self.ws_task = None

    # -------------------------------------------------------------
    # FUNÇÃO AUXILIAR PARA ENVIAR LOGS
    # -------------------------------------------------------------
    async def _ws_send_log(self, payload: dict):
        """Envia logs de ActionTracker via WebSocket"""
        if self.callback:
            try:
                # Envia pelo mesmo callback usado para frames
                await self.callback(None, [payload], b'')  # frame_bytes vazio
            except Exception as e:
                print(f"[WS_LOG_ERRO]: {type(e).__name__} - {e}")

# ... resto do arquivo continua igual, sem alterações nos loops


    def register_callback(self, callback):
        self.callback = callback

    # -------------------------------------------------------------

    async def start_camera(self, user_id: str, url: str):
        if self.camera_task:
            print("⚠️ Já existe uma câmera ativa.")
            return

        print(f"🎥 [CameraManager] Iniciando captura de: {url}")

        # Seleciona automaticamente o loop certo
        if is_video_file(url):
            print("📁 Detectado VÍDEO → usando OpenCV")
            self.camera_task = asyncio.create_task(self._video_loop(url))
        else:
            print("🌐 Detectado STREAM → usando VLC")
            self.camera_task = asyncio.create_task(self._camera_loop_vlc(url))

        self.process_task = asyncio.create_task(self._process_loop(user_id))
        self.ws_task = asyncio.create_task(self._ws_loop(user_id))

    # -------------------------------------------------------------
    # LOOP PARA STREAM (RTSP, HTTP etc.)
    # -------------------------------------------------------------

    async def _camera_loop_vlc(self, url):
        print(f"🎥 [CameraLoop:VLC] Iniciando {url}")

        vlc_cap = VLCCapture(url, width=1280, height=720)

        frame_interval = 1 / self.target_fps
        prev_time = time.time()

        try:
            while True:
                ret, frame = await vlc_cap.read()
                if not ret:
                    await asyncio.sleep(0.05)
                    continue

                now = time.time()
                dt = now - prev_time
                if dt < frame_interval:
                    await asyncio.sleep(frame_interval - dt)
                prev_time = time.time()

                if self.frame_queue.full():
                    try: self.frame_queue.get_nowait()
                    except: pass

                await self.frame_queue.put(frame)

        except asyncio.CancelledError:
            pass
        finally:
            vlc_cap.stop()
            print("📴 VLC encerrado.")

    # -------------------------------------------------------------
    # LOOP PARA VÍDEO LOCAL (COM FPS REAL)
    # -------------------------------------------------------------

    async def _video_loop(self, path):
        print(f"🎞️ [VideoLoop] Abrindo arquivo: {path}")

        cap = cv2.VideoCapture(path)
        if not cap.isOpened():
            print("❌ Falha ao abrir vídeo")
            return

        real_fps = cap.get(cv2.CAP_PROP_FPS)
        if real_fps <= 0:
            real_fps = self.target_fps

        frame_interval = 1 / real_fps
        prev_time = time.time()

        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    print("🔁 Reiniciando vídeo...")
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue

                # Respeita o FPS original do vídeo (evita fast-forward)
                now = time.time()
                dt = now - prev_time
                if dt < frame_interval:
                    await asyncio.sleep(frame_interval - dt)
                prev_time = time.time()

                if self.frame_queue.full():
                    try: self.frame_queue.get_nowait()
                    except: pass

                await self.frame_queue.put(frame)

        except asyncio.CancelledError:
            pass
        finally:
            cap.release()
            print("📴 Vídeo encerrado.")

    # -------------------------------------------------------------
    # PROCESSAMENTO
    # -------------------------------------------------------------

    async def _process_loop(self, user_id):
        print("🟦 [ProcessLoop] Iniciado.")
        min_interval = 1 / self.target_fps
        last_process = time.time()

        while True:
            frame = await self.frame_queue.get()
            now = time.time()

            if now - last_process < min_interval:
                await asyncio.sleep(min_interval - (now - last_process))
            last_process = time.time()

            try:
                detections, frame_bytes = await process_single_frame_async(
                    frame, self.vision, self.input_size, self.executor,
                    classify_semaphore=self.classify_semaphore,
                    target_fps=self.target_fps
                )
            except Exception as e:
                print(f"❌ Erro processamento: {e}")
                continue

            # Update presence
            try:
                await self.presence_tracker.update(user_id, detections)
            except Exception as e:
                print("❌ PresenceTracker erro:", e)

            # Update action tracker
            if self.action_tracker:
                asyncio.create_task(
                    self.action_tracker.process_detections(detections, user_id=user_id)
                )

            # Websocket
            if frame_bytes and self.callback:
                if self.ws_queue.full():
                    try: self.ws_queue.get_nowait()
                    except: pass

                await self.ws_queue.put((detections, frame_bytes))

    # -------------------------------------------------------------
    # WEBSOCKET
    # -------------------------------------------------------------

    async def _ws_loop(self, user_id):
        print("🌐 WS iniciado")

        min_interval = 1 / self.target_fps
        last_send = 0

        while True:
            detections, frame_bytes = await self.ws_queue.get()
            now = time.time()

            if now - last_send < min_interval:
                continue
            last_send = now

            if self.callback:
                asyncio.create_task(self.callback(user_id, detections, frame_bytes))
