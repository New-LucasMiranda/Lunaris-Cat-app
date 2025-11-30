from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.database import Base
import uuid

class Camera(Base):
    __tablename__ = "cameras"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    rtsp_url = Column(String(300), nullable=False)
    status = Column(String(50), default="offline")

    # Relação reversa
    owner = relationship("User", back_populates="cameras")

    def __repr__(self):
        return f"<Camera(name={self.name}, user_id={self.user_id})>"
