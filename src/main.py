from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.responses import JSONResponse
from tortoise.contrib.fastapi import tortoise_exception_handlers

from src.common.exceptions import CoreException
from src.database import register_orm
from src.modules.auth.router import router as auth_router
from src.modules.role.router import router as role_router
from src.modules.user.router import router as user_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with register_orm(app):
        yield


async def core_exception_handler(_, exc: CoreException):
    return JSONResponse(status_code=exc.status_code, content={"message": exc.message})


async def health():
    return {"status": "ok"}


def create_app() -> FastAPI:
    # Os handlers precisam ser registrados aqui: no `lifespan` a pilha de middlewares já está
    # montada, e um handler registrado lá não vale.
    app = FastAPI(lifespan=lifespan, exception_handlers=tortoise_exception_handlers())
    app.exception_handler(CoreException)(core_exception_handler)

    app.include_router(auth_router)
    app.include_router(user_router)
    app.include_router(role_router)
    app.get("/health")(health)

    return app


app = create_app()
