# backend/schemas/action_schema.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

# Base genérica para Action
class ActionBase(BaseModel):
    pet_id: int
    action_type: str
    start_time: datetime
    end_time: datetime

# Criação
class ActionCreate(ActionBase):
    pass

# Resposta
class ActionResponse(ActionBase):
    id: int

    model_config = {
        "from_attributes": True  # Substitui orm_mode do Pydantic V1
    }
