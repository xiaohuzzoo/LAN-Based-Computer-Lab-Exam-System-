import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db import init_db
from app.http_errors import register_exception_handlers
from app.routers import root, student, teacher


def create_app() -> FastAPI:
    init_db()
    application = FastAPI(title="无网机房考试系统")
    register_exception_handlers(application)
    application.mount("/static", StaticFiles(directory="static"), name="static")
    application.include_router(root.router)
    application.include_router(teacher.router)
    application.include_router(student.router)
    return application


app = create_app()


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8080)