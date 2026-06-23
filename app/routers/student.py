from typing import Union

from fastapi import APIRouter, Depends, Form
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.student_exam import (
    finalize_student_exam,
    get_active_exam_questions_payload,
    login_student,
    submit_code_answer,
    submit_objective_answer,
)
from schemas import (
    ActiveExamQuestionsResponse,
    CodeSubmitResponse,
    NoExamResponse,
    ObjectiveSubmitResponse,
    SimpleMessageResponse,
    StudentLoginResponse,
)

router = APIRouter()


@router.post("/api/student/login", response_model=StudentLoginResponse)
async def student_login(
    student_id: str = Form(...),
    student_name: str = Form(...),
    db: Session = Depends(get_db),
):
    return login_student(db, student_id, student_name)


@router.get("/api/student/active_exam_questions", response_model=Union[ActiveExamQuestionsResponse, NoExamResponse])
async def get_active_exam_questions(student_id: str = None, db: Session = Depends(get_db)):
    return get_active_exam_questions_payload(db, student_id)


@router.post("/api/student/submit_objective", response_model=ObjectiveSubmitResponse)
async def submit_objective(
    student_id: str = Form(...),
    exam_id: int = Form(...),
    question_id: int = Form(...),
    student_answer: str = Form(...),
    db: Session = Depends(get_db),
):
    return submit_objective_answer(db, student_id, exam_id, question_id, student_answer)


@router.post("/api/student/submit_code", response_model=CodeSubmitResponse)
async def submit_code(
    student_id: str = Form(...),
    exam_id: int = Form(...),
    question_id: int = Form(...),
    language: str = Form(...),
    student_code: str = Form(...),
    db: Session = Depends(get_db),
):
    return submit_code_answer(db, student_id, exam_id, question_id, language, student_code)


@router.post("/api/student/finalize_exam", response_model=SimpleMessageResponse)
async def finalize_exam(
    student_id: str = Form(...),
    exam_id: int = Form(...),
    db: Session = Depends(get_db),
):
    return finalize_student_exam(db, student_id, exam_id)