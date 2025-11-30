from sqlalchemy.orm import Session
from datetime import datetime, timezone
from backend.models.pet import Pet


# ========================
# 🐾 CRUD DE PETS
# ========================

def create_pet(db: Session, user_id: int, name: str, species: str, breed: str = None, age: int = None):
    """
    Cria um novo pet vinculado a um usuário.
    """
    new_pet = Pet(
        name=name,
        species=species,
        breed=breed,
        age=age,
        vaccinated=False,
        active=True,
        last_seen=None,
        owner_id=user_id
    )
    db.add(new_pet)
    db.commit()
    db.refresh(new_pet)
    return new_pet


def get_all_pets(db: Session, user_id: int = None, active_only: bool = True):
    """
    Retorna todos os pets.
    - Se user_id for fornecido, retorna apenas os pets do usuário.
    - Se active_only=True, filtra apenas pets ativos.
    """
    query = db.query(Pet)
    if user_id is not None:
        query = query.filter(Pet.owner_id == user_id)
    if active_only:
        query = query.filter(Pet.active.is_(True))
    return query.all()


def get_pet_by_id(db: Session, pet_id: int, user_id: int = None):
    """
    Retorna um pet pelo ID.
    Se user_id for fornecido, valida que o pet pertence ao usuário.
    """
    query = db.query(Pet).filter(Pet.id == pet_id)
    if user_id is not None:
        query = query.filter(Pet.owner_id == user_id)
    return query.first()


def update_pet(db: Session, pet_id: int, updates: dict, user_id: int = None):
    """
    Atualiza informações de um pet.
    """
    pet = get_pet_by_id(db, pet_id, user_id)
    if not pet:
        return None

    for key, value in updates.items():
        if hasattr(pet, key):
            setattr(pet, key, value)

    db.commit()
    db.refresh(pet)
    return pet


def vaccinate_pet(db: Session, pet_id: int, user_id: int = None):
    """
    Marca o pet como vacinado.
    """
    pet = get_pet_by_id(db, pet_id, user_id)
    if not pet:
        return None

    pet.vaccinated = True
    db.commit()
    db.refresh(pet)
    return pet


def deactivate_pet(db: Session, pet_id: int, user_id: int = None):
    """
    Desativa o pet em vez de deletá-lo.
    """
    pet = get_pet_by_id(db, pet_id, user_id)
    if not pet:
        return None

    pet.active = False
    db.commit()
    db.refresh(pet)
    return pet


# ========================
# 🕓 INTERAÇÕES E STATUS
# ========================

def update_last_seen(db: Session, user_id: int, name: str, species: str):
    """
    Atualiza o campo 'last_seen' com base no nome, espécie e dono do pet.
    NÃO cria um novo registro se o pet não existir.
    """
    pet = db.query(Pet).filter(
        Pet.name == name,
        Pet.species == species,
        Pet.owner_id == user_id
    ).first()

    if not pet:
        return None

    pet.last_seen = datetime.now(timezone.utc)
    pet.active = True
    db.commit()
    db.refresh(pet)
    return pet

def resolve_pet_id(db: Session, user_id: int, pet_name: str, species: str = "cat"):
    """
    Resolve o ID do pet com base no user_id, nome e espécie.
    Retorna:
        - ID do pet, se encontrado
        - None, caso contrário
    """
    pet = db.query(Pet).filter(
        Pet.owner_id == user_id,
        Pet.name == pet_name,
        Pet.species == species
    ).first()

    if not pet:
        print(f"⚠️ [PetResolver] Pet '{pet_name}' ({species}) não encontrado para user_id={user_id}")
        return None

    print(f"🟩 [PetResolver] Pet '{pet_name}' → ID={pet.id}")
    return pet.id


