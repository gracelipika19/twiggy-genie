from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from starlette.exceptions import HTTPException
from app.services.errors import ServiceError
from app.config import APP_NAME
from app.routes.auth import router as auth_router
from app.routes.health import router
from app.routes.commerce import router as commerce_router
from app.services.auth import EmailTaken, Unauthorized

from app.simulator import lifespan

app = FastAPI(title=APP_NAME, lifespan=lifespan)
app.include_router(router)
app.include_router(auth_router)
app.include_router(commerce_router)


def error(status, code, message, headers=None):
    return JSONResponse({"ok": False, "code": code, "message": message},
                        status_code=status, headers=headers)


@app.exception_handler(ServiceError)
async def service_error(request, exc):
    return error(exc.status, exc.code, exc.message)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    code = {401: "UNAUTHORIZED", 404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
    return error(exc.status_code, code.get(exc.status_code, "HTTP_ERROR"), str(exc.detail), exc.headers)


@app.exception_handler(Exception)
async def internal_error(request, exc):
    return error(500, "INTERNAL_ERROR", "Request failed")


@app.exception_handler(Unauthorized)
async def unauthorized(request, exc):
    return error(401, "UNAUTHORIZED", "Invalid credentials", {"WWW-Authenticate": "Bearer"})


@app.exception_handler(EmailTaken)
async def duplicate(request, exc):
    return error(409, "EMAIL_TAKEN", "Email already registered")


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    # Never echo submitted credentials in validation responses.
    return error(422, "INVALID_INPUT", "Invalid request fields")
