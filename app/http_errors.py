from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.errors import ConflictError, DomainError, ForbiddenError, NotFoundError


def register_exception_handlers(application: FastAPI) -> None:
    @application.exception_handler(NotFoundError)
    async def handle_not_found(_: Request, error: NotFoundError):
        return JSONResponse(status_code=error.status_code, content={"detail": error.message})

    @application.exception_handler(ForbiddenError)
    async def handle_forbidden(_: Request, error: ForbiddenError):
        return JSONResponse(status_code=error.status_code, content={"detail": error.message})

    @application.exception_handler(ConflictError)
    async def handle_conflict(_: Request, error: ConflictError):
        return JSONResponse(status_code=error.status_code, content={"detail": error.message})

    @application.exception_handler(ValueError)
    async def handle_value_error(_: Request, error: ValueError):
        return JSONResponse(status_code=400, content={"detail": str(error)})

    @application.exception_handler(DomainError)
    async def handle_domain_error(_: Request, error: DomainError):
        return JSONResponse(status_code=error.status_code, content={"detail": error.message})