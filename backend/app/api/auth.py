from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.responses import success_response
from backend.app.db.session import get_db
from backend.app.repositories.auth_repository import AuthRepository
from backend.app.schemas.auth import LoginRequest
from backend.app.services.auth_service import AuthService

router = APIRouter(prefix='/auth', tags=['Auth'])


@router.post('/login')
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    token = AuthService(AuthRepository(db)).authenticate(payload.username, payload.password)
    return success_response({'access_token': token, 'token_type': 'bearer'})
