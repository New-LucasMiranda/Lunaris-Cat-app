# backend/routers/pet_router.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.services import pet_service
from backend.schemas.pet_schema import PetCreate, PetUpdate, PetResponse
from typing import List

router = APIRouter(prefix="/pets", tags=["Pets"])

# Criar novo pet (associado a um user_id simples)
@router.post("/", response_model=PetResponse)
def create_pet(
    pet: PetCreate,
    user_id: int = Query(..., description="ID do dono do pet"),
    db: Session = Depends(get_db)
):
    new_pet = pet_service.create_pet(
        db=db,
        user_id=user_id,
        name=pet.name,
        species=pet.species,
        breed=pet.breed,
        age=pet.age
    )
    return new_pet


# Obter todos os pets de um usuário
@router.get("/", response_model=List[PetResponse])
def get_all_pets(
    user_id: int = Query(..., description="ID do dono do pet"),
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    pets = pet_service.get_all_pets(db=db, user_id=user_id, active_only=active_only)
    return pets


# Obter pet por ID
@router.get("/{pet_id}", response_model=PetResponse)
def get_pet_by_id(pet_id: int, db: Session = Depends(get_db)):
    pet = pet_service.get_pet_by_id(db, pet_id)
    if not pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet


# Atualizar pet
@router.put("/{pet_id}", response_model=PetResponse)
def update_pet(pet_id: int, updates: PetUpdate, db: Session = Depends(get_db)):
    updated_pet = pet_service.update_pet(db, pet_id, updates.dict(exclude_unset=True))
    if not updated_pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return updated_pet


# Marcar como vacinado
@router.put("/{pet_id}/vaccinate", response_model=PetResponse)
def vaccinate_pet(pet_id: int, db: Session = Depends(get_db)):
    pet = pet_service.vaccinate_pet(db, pet_id)
    if not pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet


# Desativar pet
@router.put("/{pet_id}/deactivate", response_model=PetResponse)
def deactivate_pet(pet_id: int, db: Session = Depends(get_db)):
    pet = pet_service.deactivate_pet(db, pet_id)
    if not pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet


# Atualizar última vez visto (por nome, espécie e user_id)
@router.put("/update-last-seen", response_model=PetResponse)
def update_last_seen(
    user_id: int = Query(..., description="ID do dono do pet"),
    name: str = Query(..., description="Nome do pet"),
    species: str = Query(..., description="Espécie do pet"),
    db: Session = Depends(get_db)
):
    pet = pet_service.update_last_seen(db, user_id, name, species)
    if not pet:
        raise HTTPException(status_code=404, detail="Pet não encontrado")
    return pet
