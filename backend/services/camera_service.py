from backend.models.camera import Camera
from backend.database import SessionLocal

def get_cameras_by_user(user_id: str):
    db = SessionLocal()
    cameras = db.query(Camera).filter_by(user_id=user_id).all()
    db.close()
    return cameras

def create_camera(user_id: str, name: str, rtsp_url: str):
    db = SessionLocal()
    camera = Camera(user_id=user_id, name=name, rtsp_url=rtsp_url)
    db.add(camera)
    db.commit()
    db.refresh(camera)
    db.close()
    return camera

def delete_camera(camera_id: str):
    db = SessionLocal()
    db.query(Camera).filter_by(id=camera_id).delete()
    db.commit()
    db.close()
