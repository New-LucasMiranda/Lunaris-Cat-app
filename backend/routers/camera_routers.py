from fastapi import APIRouter, HTTPException
from backend.services import camera_service

router = APIRouter(prefix="/cameras", tags=["Cameras"])

@router.get("/{user_id}")
def list_user_cameras(user_id: str):
    return camera_service.get_cameras_by_user(user_id)

@router.post("/{user_id}")
def register_camera(user_id: str, name: str, rtsp_url: str):
    return camera_service.create_camera(user_id, name, rtsp_url)

@router.delete("/{camera_id}")
def remove_camera(camera_id: str):
    camera_service.delete_camera(camera_id)
    return {"status": "deleted"}
