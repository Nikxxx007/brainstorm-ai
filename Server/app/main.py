from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import concepts, evaluations, health, knowledge, mode_proposals, modes, projects, runs
from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler, unexpected_error_handler
from app.core.langsmith import configure_langsmith
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.app_env)
    configure_langsmith(settings)

    app = FastAPI(title=settings.app_name)
    if settings.cors_enabled:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=settings.cors_allow_credentials,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)

    app.include_router(health.router)
    app.include_router(projects.router)
    app.include_router(modes.router)
    app.include_router(mode_proposals.router)
    app.include_router(knowledge.router)
    app.include_router(runs.router)
    app.include_router(concepts.router)
    app.include_router(evaluations.router)
    return app


app = create_app()
