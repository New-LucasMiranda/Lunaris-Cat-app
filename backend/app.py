from fastapi import FastAPI, WebSocket, Request, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os
import asyncio
import json
import base64

from backend.database import SessionLocal
from backend.services.user_service import get_user_by_id
from backend.camera.camera_manager import CameraManager
from backend.routers import camera_routers, stream_ws, user_routers, pet_routers, action_routers
from backend.ai.vision.vision_handler import VisionHandler

templates = Jinja2Templates(directory="frontend/templates")
vision_handler = VisionHandler()
camera_manager = CameraManager()
active_websockets = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Iniciando Lunaris Vision System...")
    user_id = os.getenv("USER_ID")
    rtsp_url = os.getenv("RTSP_URL")
    yield
    print("🛑 Encerrando Lunaris e liberando streams...")
    await camera_manager.shutdown()
    print("✅ Todos os recursos liberados.")

app = FastAPI(title="🌙 Lunaris Vision API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# Rotas
app.include_router(camera_routers.router)
app.include_router(stream_ws.router)
app.include_router(user_routers.router)
app.include_router(pet_routers.router)
app.include_router(action_routers.router)

@app.get("/camera_view", response_class=HTMLResponse)
async def view_camera(request: Request):
    return templates.TemplateResponse("camera_view.html", {"request": request})

@app.get("/report", response_class=HTMLResponse)
async def report_page(request: Request):
    USER_ID = os.getenv("USER_ID") or ""
    return templates.TemplateResponse("report.html", {"request": request, "USER_ID": USER_ID})

@app.websocket("/ws/video")
async def video_stream(websocket: WebSocket):
    await websocket.accept()
    user_id = os.getenv("USER_ID")
    rtsp_url = os.getenv("RTSP_URL")
    if not user_id or not rtsp_url:
        await websocket.send_json({"error": "USER_ID ou RTSP_URL não definido."})
        await websocket.close()
        return

    active_websockets[user_id] = websocket

    async def ws_callback(uid, detections, frame_bytes):
        if uid != user_id:
            return
        try:
            json_dets = [
                {"label": d.get("identity") or d.get("label", "unknown"),
                 "confidence": round(d.get("confidence", 0.0), 2),
                 "bbox": [int(x) for x in d.get("bbox", [0,0,0,0])]}
                for d in detections
            ]
            await websocket.send_text(json.dumps({"detections": json_dets}))
            await websocket.send_bytes(frame_bytes)
        except Exception as e:
            print(f"[WS SEND ERRO]: {type(e).__name__} - {e}")

    old_callback = camera_manager.callback
    camera_manager.register_callback(ws_callback)

    await camera_manager.start_camera(user_id, rtsp_url)

    try:
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        print("🔌 Cliente desconectou do /ws/video")
    finally:
        camera_manager.register_callback(old_callback)
        active_websockets.pop(user_id, None)
        await camera_manager.shutdown()
        if websocket.client_state.name != "DISCONNECTED":
            await websocket.close()
        print(f"🔌 WebSocket encerrado para USER_ID={user_id}")
