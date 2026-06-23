import time

from sqlalchemy.orm import Session

from app.errors import ForbiddenError, NotFoundError
from models import ExamModel, StudentExamStatusModel, StudentModel, SubmissionModel


def get_exam_by_id(db: Session, exam_id: int):
    exam = db.query(ExamModel).filter(ExamModel.id == exam_id).first()
    if not exam:
        raise NotFoundError("找不到对应的考试记录")
    return exam


def settle_exam_if_expired(db: Session, exam: ExamModel) -> bool:
    if exam.is_active != 1 or not exam.start_time:
        return False
    remaining_seconds = exam.duration * 60 - (int(time.time()) - exam.start_time)
    if remaining_seconds > 0:
        return False
    exam.is_active = 2
    db.commit()
    db.refresh(exam)
    return True


def get_active_exam_or_raise(db: Session, exam_id: int):
    exam = get_exam_by_id(db, exam_id)
    if settle_exam_if_expired(db, exam):
        raise ValueError("考试时间已到，当前考场已自动结束")
    if exam.is_active != 1:
        raise ValueError("当前考试未处于进行中状态，不能继续作答")
    return exam


def get_current_active_exam(db: Session):
    exam = db.query(ExamModel).filter(ExamModel.is_active == 1).first()
    if not exam:
        return None
    if settle_exam_if_expired(db, exam):
        return None
    return exam


def validate_student_exam_access(db: Session, student_id: str, exam_id: int):
    s_id = student_id.strip()
    student = db.query(StudentModel).filter(StudentModel.student_id == s_id).first()
    if not student:
        raise NotFoundError("找不到该学号对应的学生记录")

    exam = get_active_exam_or_raise(db, exam_id)

    if exam.allowed_classes:
        allowed_ids = [x.strip() for x in exam.allowed_classes.split(",") if x.strip()]
        if allowed_ids and str(student.class_id) not in allowed_ids:
            raise ForbiddenError("您所在的班级未被允许参加本场考试")

    status_record = db.query(StudentExamStatusModel).filter(
        StudentExamStatusModel.student_id == s_id,
        StudentExamStatusModel.exam_id == exam_id
    ).first()
    if status_record and status_record.status == 1:
        raise ForbiddenError("您已交卷，当前答题记录已锁定")

    return student, exam, status_record


def build_exam_status_payload(db: Session, exam: ExamModel):
    settle_exam_if_expired(db, exam)
    current_time = int(time.time())
    status_code = exam.is_active
    status_text = "未激活"
    remaining_seconds = None

    if status_code == 1:
        if exam.start_time:
            remaining_seconds = max(0, exam.duration * 60 - (current_time - exam.start_time))
        status_text = "进行中"
    elif status_code == 2:
        status_text = "已结束"
        if exam.start_time:
            remaining_seconds = 0

    allowed_ids = [x.strip() for x in (exam.allowed_classes or "").split(",") if x.strip()]
    allowed_class_count = len(allowed_ids)
    submission_count = db.query(SubmissionModel.student_id).filter(
        SubmissionModel.exam_id == exam.id
    ).distinct().count()
    locked_count = db.query(StudentExamStatusModel).filter(
        StudentExamStatusModel.exam_id == exam.id,
        StudentExamStatusModel.status == 1
    ).count()

    return {
        "status_code": status_code,
        "status_text": status_text,
        "remaining_seconds": remaining_seconds,
        "allowed_class_count": allowed_class_count,
        "submitted_student_count": submission_count,
        "locked_student_count": locked_count,
    }
