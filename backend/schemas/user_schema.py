from pydantic import BaseModel, EmailStr
from typing import List, Optional
from uuid import UUID
from datetime import datetime

# Schema de resposta simplificado dos pets (para evitar dependência circular)
class PetSummary(BaseModel):
    id: UUID
    name: str
    species: str

    model_config = {
        "from_attributes": True  # Substitui orm_mode do Pydantic V1
    }

# Schema de criação de usuário
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

# Schema de resposta completa
class UserResponse(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime
    pets: Optional[List[PetSummary]] = []

    model_config = {
        "from_attributes": True  # Substitui orm_mode do Pydantic V1
    }

# Schema de atualização (opcional)
class UserUpdate(BaseModel):
    name: Optional[str] = None
    password: Optional[str] = None
