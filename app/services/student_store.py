from typing import Any, Dict

from sqlalchemy.orm import Session

from app.errors import NotFoundError
from models import ExamModel, QuestionModel, StudentExamStatusModel, SubmissionModel


def get_exam_question_or_raise(db: Session, exam_id: int, question_id: int) -> QuestionModel:
    question = db.query(QuestionModel).filter(
        QuestionModel.id == question_id,
        QuestionModel.exam_id == exam_id,
    ).first()
    if not question:
        raise NotFoundError("找不到对应的题目")
    return question


def list_student_submissions_map(db: Session, student_id: str, exam_id: int) -> Dict[int, Dict[str, str]]:
    submissions = db.query(SubmissionModel).filter(
        SubmissionModel.student_id == student_id,
        SubmissionModel.exam_id == exam_id,
    ).all()
    return {
        submission.question_id: {
            "answer": submission.student_answer or "",
            "status": submission.status,
        }
        for submission in submissions
    }


def format_saved_status(raw_status: str) -> str:
    if raw_status == "AC":
        return "评测通过"
    if raw_status in {"Compile Error", "CE"}:
        return "编译错误"
    if raw_status:
        return f"未全过({raw_status})"
    return ""


def upsert_submission_record(
    db: Session,
    student_id: str,
    exam_id: int,
    question_id: int,
    student_answer: str,
    auto_score: float,
    status: str,
) -> None:
    submission = db.query(SubmissionModel).filter(
        SubmissionModel.student_id == student_id,
        SubmissionModel.exam_id == exam_id,
        SubmissionModel.question_id == question_id,
    ).first()
    if submission:
        submission.student_answer = student_answer
        submission.auto_score = auto_score
        if not submission.is_modified:
            submission.final_score = auto_score
        submission.status = status
    else:
        db.add(SubmissionModel(
            student_id=student_id,
            exam_id=exam_id,
            question_id=question_id,
            student_answer=student_answer,
            auto_score=auto_score,
            final_score=auto_score,
            status=status,
        ))
    exam = db.query(ExamModel).filter(ExamModel.id == exam_id).first()
    if exam:
        exam.answers_revision = (exam.answers_revision or 0) + 1
    db.commit()


def lock_student_exam_record(db: Session, student_id: str, exam_id: int, status_record: StudentExamStatusModel) -> None:
    if status_record:
        status_record.status = 1
    else:
        db.add(StudentExamStatusModel(student_id=student_id, exam_id=exam_id, status=1))
    db.commit()