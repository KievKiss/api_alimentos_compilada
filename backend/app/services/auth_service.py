from datetime import timedelta

from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException
from backend.app.core.security import create_access_token, hash_password, verify_password
from backend.app.repositories.auth_repository import AuthRepository


class AuthService:
    def __init__(self, repository: AuthRepository):
        self.repository = repository
        self.settings = get_settings()

    def bootstrap_admin(self):
        existing = self.repository.get_by_username(self.settings.admin_username)
        if existing:
            return existing
        return self.repository.create(self.settings.admin_username, hash_password(self.settings.admin_password))

    def authenticate(self, username: str, password: str) -> str:
        admin = self.repository.get_by_username(username)
        if not admin or not verify_password(password, admin.password_hash) or not admin.is_active:
            raise AppException('Invalid credentials.', code='invalid_credentials', status_code=401)
        return create_access_token(admin.username, expires_delta=timedelta(minutes=self.settings.jwt_access_token_expire_minutes))
