from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from backend.app.api.router import api_router
from backend.app.core.config import get_settings
from backend.app.core.exceptions import AppException
from backend.app.core.logging import configure_logging
from backend.app.core.responses import error_response, success_response

configure_logging()
settings = get_settings()
app = FastAPI(title=settings.app_name, version='1.0.0', docs_url='/docs', redoc_url='/redoc', openapi_url='/openapi.json')
app.include_router(api_router)


@app.get('/health')
def healthcheck():
    return success_response({'status': 'ok'})


@app.exception_handler(AppException)
async def app_exception_handler(_: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content=error_response(exc.message, exc.code, exc.details))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=error_response('Validation error.', 'validation_error', {'errors': exc.errors()}))


@app.exception_handler(IntegrityError)
async def integrity_exception_handler(_: Request, exc: IntegrityError):
    return JSONResponse(status_code=409, content=error_response('Database integrity error.', 'integrity_error', {'detail': str(exc.orig)}))


@app.exception_handler(Exception)
async def generic_exception_handler(_: Request, exc: Exception):
    return JSONResponse(status_code=500, content=error_response('Internal server error.', 'internal_error', {'detail': str(exc)}))
