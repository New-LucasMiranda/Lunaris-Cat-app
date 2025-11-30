import sys
import os

# 🔧 Corrige path para Python 3.12+ (para rodar o script de fora do backend)
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, ".."))
sys.path.insert(0, project_root)

from backend.database import Base, engine, SessionLocal
from backend.models.pet import Pet
from backend.models.action import Action
from backend.models.user import User
from backend.models.camera import Camera

def init_database():
    print("⏳ Criando tabelas no banco de dados...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tabelas criadas com sucesso.")

    db = SessionLocal()

    # Evita duplicação do usuário
    existing_user = db.query(User).filter(User.email == "Fernanda@example.com").first()
    if not existing_user:
        user = User(
            name="Fernanda",
            email="Fernanda@example.com",
            password="123456"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print("✅ Usuário inicial criado.")
    else:
        user = existing_user
        print("ℹ️ Usuário já existente, usando registro atual.")

    # Pets de exemplo associados ao usuário
    pets = [
        Pet(name="Kovu", species="cat", age=7, vaccinated=True, owner_id=user.id),
        Pet(name="Simba", species="cat", age=7, vaccinated=True, owner_id=user.id)
    ]

    for pet in pets:
        db.add(pet)

    db.commit()
    db.close()
    print("✅ Dados iniciais inseridos com sucesso (usuário e pets).")


if __name__ == "__main__":
    init_database()
