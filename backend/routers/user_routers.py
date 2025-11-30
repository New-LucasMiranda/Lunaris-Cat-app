from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from uuid import UUID
from backend.schemas.pet_schema import PetResponse
from backend.database import SessionLocal
from backend.schemas.user_schema import UserCreate, UserUpdate
from backend.services import user_service
from typing import List
# ============================================================
# Dependência de sessão do banco
# ============================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============================================================
# Criação do router
# ============================================================

router = APIRouter(
    prefix="/users",
    tags=["Users"],
    responses={404: {"description": "Usuário não encontrado"}}
)

# ============================================================
# Rotas principais
# ============================================================

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Cria um novo usuário.
    - Evita duplicidade por e-mail.
    """
    try:
        return user_service.create_user(db, user_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao criar usuário: {e}")


@router.get("/", status_code=status.HTTP_200_OK)
def list_users(db: Session = Depends(get_db)):
    """
    Retorna todos os usuários cadastrados.
    """
    users = user_service.get_all_users(db)
    return {"total": len(users), "users": users}


@router.get("/{user_id}", status_code=status.HTTP_200_OK)
def get_user(user_id: UUID, db: Session = Depends(get_db)):
    """
    Busca um usuário específico pelo ID.
    """
    user = user_service.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return user


@router.get("/by_email/{email}", status_code=status.HTTP_200_OK)
def get_user_by_email(email: str, db: Session = Depends(get_db)):
    """
    Busca um usuário específico pelo e-mail.
    """
    user = user_service.get_user_by_email(db, email)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return user


@router.put("/{user_id}", status_code=status.HTTP_200_OK)
def update_user(user_id: UUID, updates: UserUpdate, db: Session = Depends(get_db)):
    """
    Atualiza informações de um usuário (nome/senha).
    """
    user = user_service.update_user(db, user_id, updates)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return user


@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(user_id: UUID, db: Session = Depends(get_db)):
    """
    Remove um usuário definitivamente.
    """
    user = user_service.delete_user(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return {"message": "Usuário removido com sucesso.", "deleted_user": user}

@router.get("/{user_id}/pets", response_model=List[PetResponse])
def get_user_pets(
    user_id: str,
    active_only: bool = Query(True, description="Retorna apenas pets ativos"),
    db: Session = Depends(get_db)
):
    pets = user_service.get_all_pets(db, user_id=user_id, active_only=active_only)
    if not pets:
        raise HTTPException(status_code=404, detail="Nenhum pet encontrado para este usuário")
    return pets