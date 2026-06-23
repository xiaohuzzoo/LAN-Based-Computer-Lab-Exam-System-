import time
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.errors import ForbiddenError
from app.services.common import get_current_active_exam, validate_student_exam_access
from app.services.student_code_runner import execute_code_submission
from app.services.student_grading import grade_objective_submission
from app.services.student_store import (
    format_saved_status,
    get_exam_question_or_raise,
    list_student_submissions_map,
    lock_student_exam_record,
    upsert_submission_record,
)
from models import QuestionModel, StudentExamStatusModel, StudentModel


def login_student(db: Session, student_id: str, student_name: str) -> Dict[str, Any]:
    normalized_student_id = student_id.strip()
    normalized_student_name = student_name.strip()

    if len(normalized_student_id) != 10 or not normalized_student_id.isdigit():
        raise ValueError("学号格式不正确，必须为 10 位数字")

    student = db.query(StudentModel).filter(
        StudentModel.student_id == normalized_student_id,
        StudentModel.student_name == normalized_student_name,
    ).first()
    if not student:
        raise ValueError("身份验证失败！学号与姓名不匹配，请核对后再试")

    active_exam = get_current_active_exam(db)
    if active_exam:
        status_record = db.query(StudentExamStatusModel).filter(
            StudentExamStatusModel.student_id == normalized_student_id,
            StudentExamStatusModel.exam_id == active_exam.id,
        ).first()
        if status_record and status_record.status == 1:
            raise ValueError("身份校验失败：您已提交过本场考试的试卷，系统已封锁您的重复登录权限！")

        if active_exam.allowed_classes:
            allowed_ids = [item.strip() for item in active_exam.allowed_classes.split(",") if item.strip()]
            if str(student.class_id) not in allowed_ids:
                raise ForbiddenError("身份校验成功，但您所在的班级未被允许进入本场考试。")

        if not status_record:
            db.add(StudentExamStatusModel(student_id=normalized_student_id, exam_id=active_exam.id, status=0))
            db.commit()

    return {
        "status": "success",
        "message": f"验证通过！欢迎进入考试系统，{student.student_name} 同学。",
        "data": {
            "student_id": student.student_id,
            "student_name": student.student_name,
            "class_name": student.clazz.class_name,
        },
    }


def get_active_exam_questions_payload(db: Session, student_id: str = None) -> Dict[str, Any]:
    active_exam = get_current_active_exam(db)
    if not active_exam:
        return {"status": "no_exam", "message": "目前没有正在进行中的考试，请等待老师开启。"}

    if student_id:
        status_record = db.query(StudentExamStatusModel).filter(
            StudentExamStatusModel.student_id == student_id,
            StudentExamStatusModel.exam_id == active_exam.id,
        ).first()
        if status_record and status_record.status == 1:
            return {"status": "no_exam", "message": "您已提交过本场考试的试卷，答题面板已被永久锁死。"}

        student = db.query(StudentModel).filter(StudentModel.student_id == student_id).first()
        if student and active_exam.allowed_classes:
            allowed_ids = [item.strip() for item in active_exam.allowed_classes.split(",") if item.strip()]
            if str(student.class_id) not in allowed_ids:
                return {"status": "no_exam", "message": "您所在的班级未被允许加入本次考试，请联系监考老师。"}

    current_time = int(time.time())
    exam_start = active_exam.start_time if active_exam.start_time else current_time
    remaining_seconds = active_exam.duration * 60 - (current_time - exam_start)
    if remaining_seconds <= 0:
        active_exam.is_active = 2
        db.commit()
        return {"status": "no_exam", "message": "考试时间已到，考试已自动结束。"}

    submissions_by_question = list_student_submissions_map(db, student_id, active_exam.id) if student_id else {}
    objective_questions = []
    code_questions = []
    questions = db.query(QuestionModel).filter(QuestionModel.exam_id == active_exam.id).all()

    for question in questions:
        saved_info = submissions_by_question.get(question.id, {"answer": "", "status": ""})
        question_payload = {
            "id": question.id,
            "question_type": question.question_type,
            "content": question.content,
            "max_score": question.max_score,
            "options": question.options,
            "time_limit": question.time_limit,
            "saved_answer": saved_info["answer"],
            "saved_status": format_saved_status(saved_info["status"]),
        }
        if question.question_type == "code":
            code_questions.append(question_payload)
        else:
            objective_questions.append(question_payload)

    return {
        "status": "success",
        "exam_id": active_exam.id,
        "exam_name": active_exam.exam_name,
        "remaining_seconds": remaining_seconds,
        "questions": objective_questions + code_questions,
    }


def submit_objective_answer(
    db: Session,
    student_id: str,
    exam_id: int,
    question_id: int,
    student_answer: str,
) -> Dict[str, Any]:
    normalized_student_id = student_id.strip()
    _, exam, _ = validate_student_exam_access(db, normalized_student_id, exam_id)

    question = get_exam_question_or_raise(db, exam.id, question_id)
    if question.question_type == "code":
        raise ValueError("程序题请使用专属接口")

    grading_result = grade_objective_submission(question, student_answer)
    upsert_submission_record(
        db,
        normalized_student_id,
        exam.id,
        question_id,
        student_answer,
        grading_result["score"],
        grading_result["status"],
    )
    return {
        "status": "success",
        "message": "无感同步成功",
        "result": grading_result["status"],
        "score_get": grading_result["score"],
    }


def submit_code_answer(
    db: Session,
    student_id: str,
    exam_id: int,
    question_id: int,
    language: str,
    student_code: str,
) -> Dict[str, Any]:
    normalized_student_id = student_id.strip()
    _, exam, _ = validate_student_exam_access(db, normalized_student_id, exam_id)

    question = get_exam_question_or_raise(db, exam.id, question_id)
    if question.question_type != "code":
        raise ValueError("题目不存在、题型不匹配，或不属于当前考试")

    result = execute_code_submission(question, language, student_code)
    upsert_submission_record(
        db,
        normalized_student_id,
        exam.id,
        question_id,
        student_code,
        result["score"],
        result["status"],
    )
    return result


def finalize_student_exam(db: Session, student_id: str, exam_id: int) -> Dict[str, Any]:
    normalized_student_id = student_id.strip()
    _, exam, status_record = validate_student_exam_access(db, normalized_student_id, exam_id)
    lock_student_exam_record(db, normalized_student_id, exam.id, status_record)
    return {"status": "success", "message": "您的答题记录在机房服务器端已成功封锁归档，感谢参加本场考试！"}