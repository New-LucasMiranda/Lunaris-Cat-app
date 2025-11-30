from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from backend.database import Base

class Action(Base):
    __tablename__ = "actions"

    id = Column(Integer, primary_key=True, index=True)
    pet_id = Column(Integer, ForeignKey("pets.id"), nullable=False)
    action_type = Column(String(50), nullable=False)

    # Marcar início e fim da ação
    start_time = Column(DateTime(timezone=True), server_default=func.now())
    end_time = Column(DateTime(timezone=True), nullable=True)  # será preenchido quando a ação terminar

    pet = relationship("Pet", backref="actions")

    def __repr__(self):
        return f"<Action(id={self.id}, pet_id={self.pet_id}, action_type={self.action_type})>"
