from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppException
from backend.app.core.security import decode_access_token
from backend.app.db.session import get_db
from backend.app.repositories.auth_repository import AuthRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_admin(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme), db: Session = Depends(get_db)) -> str:
    if not credentials:
        raise AppException('Authentication required.', code='not_authenticated', status_code=401)
    try:
        payload = decode_access_token(credentials.credentials)
    except JWTError as exc:
        raise AppException('Invalid token.', code='invalid_token', status_code=401) from exc
    username = payload.get('sub')
    if not username:
        raise AppException('Invalid token subject.', code='invalid_token', status_code=401)
    admin = AuthRepository(db).get_by_username(username)
    if not admin or not admin.is_active:
        raise AppException('Admin user not available.', code='admin_not_found', status_code=401)
    return admin.username
