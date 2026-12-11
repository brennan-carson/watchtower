from sqlalchemy.orm import Session

from app.models.check import Check


class CheckRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, check: Check) -> Check:
        self.session.add(check)
        self.session.commit()
        self.session.refresh(check)
        return check
