import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request, Response
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import RequestResponseEndpoint

from app.config import Settings
from app.db import Database
from app.model import SalesModel
from app.routes import router


def create_app(config: Settings) -> FastAPI:
    database = Database(config.db_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            database.engine.dispose()

    app = FastAPI(
        title="Прогноз выручки Mars",
        version="1.0",
        description="POST /forward принимает 56 дневных сумм. Для истории нужен токен из POST /token.",
        lifespan=lifespan,
    )
    app.state.db = database
    app.state.model = SalesModel()
    app.state.config = config
    app.include_router(router)

    @app.middleware("http")
    async def measure(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.method != "POST" or request.url.path != "/forward":
            return await call_next(request)
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            elapsed = (perf_counter() - start) * 1000
            try:
                await run_in_threadpool(database.record, status, elapsed)
            except SQLAlchemyError:
                logging.exception("Не удалось записать время запроса")

    return app
