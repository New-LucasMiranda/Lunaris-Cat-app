# backend/routers/action_router.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.schemas.action_schema import ActionCreate, ActionResponse
from typing import List

router = APIRouter(prefix="/actions", tags=["Actions"])


def get_service(db: Session):
    """Import lazy para evitar circular import."""
    from backend.services.action_service import ActionService
    return ActionService(db)


@router.post("/", response_model=ActionResponse)
def create_action(action: ActionCreate, db: Session = Depends(get_db)):
    service = get_service(db)
    return service.create_action(
        pet_id=action.pet_id,
        action_type=action.action_type,
        start_time=action.start_time,
        end_time=action.end_time
    )


@router.get("/", response_model=List[ActionResponse])
def get_all_actions(db: Session = Depends(get_db)):
    service = get_service(db)
    return service.get_recent_actions(limit=9999)


@router.get("/type/{action_type}", response_model=List[ActionResponse])
def get_actions_by_type(action_type: str, db: Session = Depends(get_db)):
    service = get_service(db)
    actions = service.get_actions_by_type(action_type)

    if not actions:
        raise HTTPException(status_code=404, detail=f"No actions found for type '{action_type}'")

    return actions


@router.get("/pet/{pet_id}", response_model=List[ActionResponse])
def get_actions_by_pet(pet_id: int, db: Session = Depends(get_db)):
    service = get_service(db)
    actions = service.get_actions_by_pet(pet_id)

    if not actions:
        raise HTTPException(status_code=404, detail=f"No actions found for pet ID {pet_id}")

    return actions
