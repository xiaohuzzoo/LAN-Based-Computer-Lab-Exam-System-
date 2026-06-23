from fastapi import APIRouter

from schemas import SimpleMessageResponse

router = APIRouter()


@router.get("/", response_model=SimpleMessageResponse)
async def root():
    return {"status": "success", "message": "局域网考试系统后端已就绪"}
