from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config import APP_NAME
from app.routes.auth import router as auth_router
from app.routes.health import router
from app.services.auth import EmailTaken, Unauthorized

app = FastAPI(title=APP_NAME)
app.include_router(router)
app.include_router(auth_router)


@app.exception_handler(Unauthorized)
async def unauthorized(request, exc):
    return JSONResponse({"detail": "Invalid credentials"}, status_code=401,
                        headers={"WWW-Authenticate": "Bearer"})


@app.exception_handler(EmailTaken)
async def duplicate(request, exc):
    return JSONResponse({"detail": "Email already registered"}, status_code=409)


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    # Never echo submitted credentials in validation responses.
    fields = [error["loc"] for error in exc.errors()]
    return JSONResponse({"detail": "Invalid input", "fields": fields}, status_code=422)
