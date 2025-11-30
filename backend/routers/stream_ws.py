from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import os
import json
import asyncio

from backend.camera.camera_manager import CameraManager

router = APIRouter()
camera_manager = CameraManager()

@router.websocket("/ws/video")
async def video_stream(websocket: WebSocket):
    await websocket.accept()
    user_id = os.getenv("USER_ID")
    rtsp_url = os.getenv("RTSP_URL")

    if not user_id or not rtsp_url:
        await websocket.send_json({"error": "USER_ID ou RTSP_URL não definido."})
        await websocket.close()
        return

    print(f"🌐 WebSocket conectado para USER_ID={user_id}")

    # Callback seguro para enviar frames
    async def ws_callback(u_id, detections, frame_bytes):
        if u_id != user_id:
            return
        try:
            json_dets = [
                {
                    "label": d.get("identity") or d.get("label", "unknown"),
                    "confidence": round(d.get("confidence", 0.0), 2),
                    "bbox": [int(x) for x in d.get("bbox", [0,0,0,0])]
                } for d in detections
            ]
            await websocket.send_text(json.dumps({"detections": json_dets}))
            await websocket.send_bytes(frame_bytes)
        except Exception as e:
            print(f"[WS SEND ERRO]: {type(e).__name__} - {e}")

    # Guarda callback antigo e cria fallback seguro
    old_callback = camera_manager.callback
    async def safe_old_callback(u_id, detections, frame_bytes):
        if old_callback:
            try:
                await old_callback(u_id, detections, frame_bytes)
            except TypeError:
                # antigo callback aceita só 2 args
                await old_callback(u_id, detections)

    # Registra callback ativo
    camera_manager.register_callback(ws_callback)

    # Inicia captura da câmera/vídeo
    await camera_manager.start_camera(user_id, rtsp_url)

    try:
        while True:
            # Mantém websocket vivo
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        print("🔌 Cliente desconectou do /ws/video")
    finally:
        # Restaura callback antigo de forma segura
        camera_manager.register_callback(safe_old_callback)
        await camera_manager.shutdown()
        if websocket.client_state.name != "DISCONNECTED":
            await websocket.close()
        print(f"🔌 WebSocket encerrado para USER_ID={user_id}")
