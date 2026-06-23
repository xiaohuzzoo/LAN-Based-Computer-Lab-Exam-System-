from fastapi import APIRouter
from fastapi.responses import FileResponse

from schemas import SimpleMessageResponse

router = APIRouter()


@router.get("/")
async def teacher_console():
    return FileResponse("static/teacher.html")


@router.get("/health", response_model=SimpleMessageResponse)
async def health():
    return {"status": "success", "message": "局域网考试系统后端已就绪"}
