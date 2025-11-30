# backend/schemas/pet_schema.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# Base para criação e atualização
class PetBase(BaseModel):
    name: str
    species: str
    breed: Optional[str] = None
    age: Optional[int] = None

# Modelo para criação
class PetCreate(PetBase):
    pass

# Modelo de atualização
class PetUpdate(BaseModel):
    name: Optional[str] = None
    species: Optional[str] = None
    breed: Optional[str] = None
    age: Optional[int] = None
    vaccinated: Optional[bool] = None
    active: Optional[bool] = None

# Modelo de resposta
class PetResponse(PetBase):
    id: int
    vaccinated: bool
    active: bool
    last_seen: Optional[datetime] = None

    model_config = {
        "from_attributes": True  # Substitui orm_mode do Pydantic V1
    }
