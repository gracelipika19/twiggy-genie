from fastapi import FastAPI

from app.config import APP_NAME
from app.routes.health import router

app = FastAPI(title=APP_NAME)
app.include_router(router)
