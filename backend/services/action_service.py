from datetime import datetime
from sqlalchemy.orm import Session
from backend.models.action import Action


class ActionService:
    """
    Service responsável por intermediar gravação e consulta de ações no banco.
    NÃO importa ActionTracker (evita import circular).
    """

    def __init__(self, db: Session):
        self.db = db

    # --------------------------------------------------
    # MÉTODO CHAMADO PELO ActionTracker
    # --------------------------------------------------
    def create_action(self, pet_id: int, action_type: str, start_time: datetime, end_time: datetime):
        """Cria uma ação associada a um pet."""
        new_action = Action(
            pet_id=pet_id,
            action_type=action_type,
            start_time=start_time,
           	end_time=end_time
        )

        self.db.add(new_action)
        self.db.commit()
        self.db.refresh(new_action)
        return new_action

    # --------------------------------------------------
    # CONSULTAS
    # --------------------------------------------------
    def get_actions_by_pet(self, pet_id: int):
        return self.db.query(Action).filter(Action.pet_id == pet_id).all()

    def get_recent_actions(self, limit: int = 10):
        return (
            self.db.query(Action)
            .order_by(Action.start_time.desc())
            .limit(limit)
            .all()
        )

    def delete_action(self, action_id: int):
        action = self.db.query(Action).filter(Action.id == action_id).first()
        if action:
            self.db.delete(action)
            self.db.commit()
            return True
        return False

    # --------------------------------------------------
    # ANÁLISE
    # --------------------------------------------------
    def get_total_time_by_type(self, pet_id: int, action_type: str):
        actions = (
            self.db.query(Action)
            .filter(Action.pet_id == pet_id, Action.action_type == action_type)
            .all()
        )

        total = 0
        for act in actions:
            if act.start_time and act.end_time:
                total += (act.end_time - act.start_time).total_seconds()

        return round(total, 2)

    def get_actions_by_type(self, action_type: str, pet_id: int | None = None, limit: int | None = None):
        query = self.db.query(Action).filter(Action.action_type == action_type)

        if pet_id:
            query = query.filter(Action.pet_id == pet_id)

        query = query.order_by(Action.start_time.desc())

        if limit:
            query = query.limit(limit)

        return query.all()
