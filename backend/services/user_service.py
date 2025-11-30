from sqlalchemy.orm import Session
from backend.models.user import User
from backend.schemas.user_schema import UserCreate, UserUpdate
from datetime import datetime, timezone
from uuid import UUID
from backend.models.pet import Pet

def create_user(db: Session, user_data: UserCreate):
    # Evita duplicidade
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise ValueError("E-mail já cadastrado.")

    # Cria novo usuário (senha ainda sem hash)
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password=user_data.password,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


def get_all_users(db: Session):
    return db.query(User).all()


def get_user_by_id(db: Session, user_id: UUID):
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def update_user(db: Session, user_id: UUID, updates: UserUpdate):
    user = get_user_by_id(db, user_id)
    if not user:
        return None

    if updates.name:
        user.name = updates.name
    if updates.password:
        user.password = updates.password  # ainda sem hash

    user.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: UUID):
    user = get_user_by_id(db, user_id)
    if not user:
        return None

    db.delete(user)
    db.commit()
    return user

def get_all_pets(db: Session, user_id: str, active_only: bool = True):
    """
    Retorna todos os pets do usuário (por owner_id UUID).
    """

    query = db.query(Pet).filter(Pet.owner_id == user_id)

    if active_only:
        query = query.filter(Pet.active == True)

    pets = query.all()

    print(f"🔍 [Pets] Buscando pets do usuário {user_id} → encontrados: {len(pets)}")

    return pets

