from sqlalchemy import Column, Integer, String, Date, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from backend.database import Base
import uuid

class Pet(Base):
    __tablename__ = "pets"

    # ID do pet (chave primária)
    id = Column(Integer, primary_key=True, index=True)

    # Informações básicas
    name = Column(String(50), nullable=False)
    species = Column(String(50), nullable=False)   # Ex: "Cat", "Dog"
    breed = Column(String(50), nullable=True)      # Raça
    age = Column(Integer, nullable=True)

    # Informações de saúde e monitoramento
    vaccinated = Column(Boolean, default=False)

    # Controle do monitoramento
    last_seen = Column(DateTime(timezone=True))
    active = Column(Boolean, default=True)        # Pet ainda ativo no sistema

    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    owner = relationship("User", back_populates="pets")


    def __repr__(self):
        return f"<Pet(id={self.id}, name={self.name}, species={self.species}, last_seen={self.last_seen})>"
