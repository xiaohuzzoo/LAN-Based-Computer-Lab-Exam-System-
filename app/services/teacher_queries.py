import json
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.errors import NotFoundError
from app.services.common import build_exam_status_payload, get_exam_by_id
from models import ClassModel, ExamModel, ExamQuestionPoolModel, QuestionBankModel, QuestionModel, StudentModel, SubmissionModel


def list_exams(db: Session) -> List[Dict[str, Any]]:
    exams = db.query(ExamModel).order_by(ExamModel.id.desc()).all()
    result = []
    for exam in exams:
        status_payload = build_exam_status_payload(db, exam)
        result.append(
            {
                "id": exam.id,
                "exam_name": exam.exam_name,
                "duration": exam.duration,
                "is_active": status_payload["status_code"],
                "status_text": status_payload["status_text"],
                "remaining_seconds": status_payload["remaining_seconds"],
                "allowed_classes": exam.allowed_classes or "",
                "allowed_class_count": status_payload["allowed_class_count"],
                "submitted_student_count": status_payload["submitted_student_count"],
                "locked_student_count": status_payload["locked_student_count"],
                "pool_question_count": len(exam.question_pool),
                "final_question_count": len(exam.questions),
                "has_unexported_answers": bool((exam.answers_revision or 0) > (exam.answers_exported_revision or 0)),
            }
        )
    return result


def list_classes(db: Session) -> List[Dict[str, Any]]:
    classes = db.query(ClassModel).all()
    return [{"id": item.id, "class_name": item.class_name} for item in classes]


def list_class_students(db: Session, class_id: int) -> List[Dict[str, Any]]:
    students = db.query(StudentModel).filter(StudentModel.class_id == class_id).all()
    return [{"student_id": item.student_id, "student_name": item.student_name} for item in students]


def _serialize_test_cases(test_cases: list) -> List[Dict[str, str]]:
    return [
        {
            "input_data": case.input_data or "",
            "output_data": case.output_data or "",
        }
        for case in test_cases
    ]


def list_exam_questions(db: Session, exam_id: int) -> List[Dict[str, Any]]:
    questions = db.query(QuestionModel).filter(QuestionModel.exam_id == exam_id).order_by(QuestionModel.id.asc()).all()
    return [
        {
            "id": item.id,
            "question_type": item.question_type,
            "content": item.content,
            "max_score": item.max_score,
            "options": item.options,
            "standard_answer": item.standard_answer,
            "time_limit": item.time_limit,
            "test_cases": _serialize_test_cases(item.test_cases),
        }
        for item in questions
    ]


def list_question_bank(db: Session, question_type: str = "") -> List[Dict[str, Any]]:
    query = db.query(QuestionBankModel).order_by(QuestionBankModel.id.desc())
    if question_type:
        query = query.filter(QuestionBankModel.question_type == question_type)
    items = query.all()
    return [
        {
            "id": item.id,
            "question_type": item.question_type,
            "content": item.content,
            "max_score": item.max_score,
            "options": item.options,
            "standard_answer": item.standard_answer,
            "time_limit": item.time_limit,
            "test_cases": _serialize_test_cases(item.test_cases),
        }
        for item in items
    ]


def list_exam_question_pool(db: Session, exam_id: int, question_type: str = "") -> List[Dict[str, Any]]:
    query = db.query(ExamQuestionPoolModel).filter(ExamQuestionPoolModel.exam_id == exam_id)
    items = query.all()
    result = []
    for item in items:
        bank = item.question_bank
        if question_type and bank.question_type != question_type:
            continue
        result.append(
            {
                "id": item.id,
                "question_bank_id": bank.id,
                "question_type": bank.question_type,
                "content": bank.content,
                "max_score": bank.max_score,
            }
        )
    return result


def get_student_scores_payload(db: Session, exam_id: int, student_id: str) -> Dict[str, Any]:
    student = db.query(StudentModel).filter(StudentModel.student_id == student_id).first()
    if not student:
        raise NotFoundError("找不到该学号对应的学生白名单")

    questions = db.query(QuestionModel).filter(QuestionModel.exam_id == exam_id).order_by(QuestionModel.id.asc()).all()
    scores = []
    for index, question in enumerate(questions):
        submission = db.query(SubmissionModel).filter(
            SubmissionModel.exam_id == exam_id,
            SubmissionModel.student_id == student_id,
            SubmissionModel.question_id == question.id,
        ).first()
        scores.append(
            {
                "question_index": index + 1,
                "question_type": question.question_type,
                "max_score": question.max_score,
                "final_score": submission.final_score if submission else 0.0,
                "status": submission.status if submission else "未答题",
            }
        )
    return {"status": "success", "student_name": student.student_name, "scores": scores}


def _list_exam_target_students(db: Session, exam_id: int) -> List[StudentModel]:
    exam = get_exam_by_id(db, exam_id)
    if exam.allowed_classes:
        try:
            allowed_ids = [int(item.strip()) for item in exam.allowed_classes.split(",") if item.strip()]
            return db.query(StudentModel).filter(StudentModel.class_id.in_(allowed_ids)).all()
        except ValueError:
            return db.query(StudentModel).all()

    submitted_student_ids = db.query(SubmissionModel.student_id).filter(SubmissionModel.exam_id == exam_id).distinct().all()
    student_ids = [item[0] for item in submitted_student_ids]
    if not student_ids:
        return []
    return db.query(StudentModel).filter(StudentModel.student_id.in_(student_ids)).all()


def export_scores_dataframe_payload(db: Session, exam_id: int) -> Dict[str, Any]:
    students = _list_exam_target_students(db, exam_id)

    rows = []
    for student in students:
        submissions = db.query(SubmissionModel).filter(
            SubmissionModel.student_id == student.student_id,
            SubmissionModel.exam_id == exam_id,
        ).all()
        best_scores = {}
        for submission in submissions:
            if submission.question_id not in best_scores or submission.final_score > best_scores[submission.question_id]:
                best_scores[submission.question_id] = submission.final_score
        rows.append(
            {
                "学号": student.student_id,
                "姓名": student.student_name,
                "班级": student.clazz.class_name if student.clazz else "未分配班级",
                "总分": sum(best_scores.values()),
                "已答题数": len(best_scores),
            }
        )

    return {"rows": rows, "filename": f"exam_{exam_id}_scores.xlsx"}


def export_answers_dataframe_payload(db: Session, exam_id: int) -> Dict[str, Any]:
    exam = get_exam_by_id(db, exam_id)
    students = _list_exam_target_students(db, exam_id)
    questions = db.query(QuestionModel).filter(QuestionModel.exam_id == exam_id).order_by(QuestionModel.id.asc()).all()

    rows = []
    for student in students:
        submissions = db.query(SubmissionModel).filter(
            SubmissionModel.student_id == student.student_id,
            SubmissionModel.exam_id == exam_id,
        ).all()
        submissions_by_question = {submission.question_id: submission for submission in submissions}
        row: Dict[str, Any] = {
            "学号": student.student_id,
            "姓名": student.student_name,
            "班级": student.clazz.class_name if student.clazz else "未分配班级",
            "考试ID": exam.id,
            "考试名称": exam.exam_name,
            "总分": round(sum(submission.final_score for submission in submissions), 1),
        }
        for index, question in enumerate(questions, start=1):
            submission = submissions_by_question.get(question.id)
            row[f"第{index}题-题型"] = question.question_type
            row[f"第{index}题-满分"] = question.max_score
            row[f"第{index}题-得分"] = submission.final_score if submission else 0.0
            row[f"第{index}题-状态"] = submission.status if submission else "未答题"
            row[f"第{index}题-作答内容"] = submission.student_answer if submission and submission.student_answer else ""
        rows.append(row)

    exam.answers_exported_revision = exam.answers_revision or 0
    db.commit()
    return {"rows": rows, "filename": f"exam_{exam_id}_answers.xlsx"}


def export_paper_payload(db: Session, exam_id: int) -> Dict[str, Any]:
    exam = get_exam_by_id(db, exam_id)
    questions = db.query(QuestionModel).filter(QuestionModel.exam_id == exam_id).order_by(QuestionModel.id.asc()).all()
    payload = {
        "meta": {
            "schema_version": 2,
            "exported_at": datetime.utcnow().isoformat() + "Z",
            "source_exam_name": exam.exam_name,
        },
        "exam": {"exam_name": exam.exam_name, "duration": exam.duration},
        "questions": [
            {
                "question_type": question.question_type,
                "content": question.content,
                "max_score": question.max_score,
                "options": question.options,
                "standard_answer": question.standard_answer,
                "time_limit": question.time_limit,
                "test_cases": _serialize_test_cases(question.test_cases),
            }
            for question in questions
        ],
    }
    return {"filename": f"exam_{exam_id}_paper.json", "content": json.dumps(payload, ensure_ascii=False, indent=2)}