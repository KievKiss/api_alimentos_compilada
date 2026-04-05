from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import AdminUser


class AuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_username(self, username: str) -> AdminUser | None:
        return self.db.scalar(select(AdminUser).where(AdminUser.username == username))

    def create(self, username: str, password_hash: str) -> AdminUser:
        admin = AdminUser(username=username, password_hash=password_hash, is_active=True)
        self.db.add(admin)
        self.db.commit()
        self.db.refresh(admin)
        return admin
