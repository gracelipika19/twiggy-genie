import logging
from contextlib import asynccontextmanager
from threading import Event, Thread

from sqlalchemy.orm import Session

from app import database
from app.config import CommerceSettings
from app.services.lifecycle import advance_pending


def simulate(stop, interval):
    while not stop.wait(interval):
        try:
            with Session(database.engine()) as db:
                advance_pending(db)
        except Exception as exc:
            logging.error("Simulator tick failed (%s)", type(exc).__name__)


@asynccontextmanager
async def lifespan(app):
    stop = Event()
    worker = Thread(target=simulate, args=(stop, CommerceSettings().simulator_interval_seconds),
                    daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop.set()
        worker.join(timeout=2)
