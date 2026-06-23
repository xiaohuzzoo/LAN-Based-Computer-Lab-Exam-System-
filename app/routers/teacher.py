import io
from typing import List

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.teacher_exam import (
    activate_exam_record,
    add_question_bank_to_exam_pool,
    create_exam_record,
    delete_class_by_id,
    end_exam_record,
    export_answers_dataframe_payload,
    export_paper_payload,
    export_scores_dataframe_payload,
    generate_random_exam_questions,
    get_student_scores_payload,
    import_paper_record,
    list_classes,
    list_class_students,
    list_exam_question_pool,
    list_exam_questions,
    list_exams,
    list_question_bank,
    modify_score_record,
    remove_question_from_exam_pool,
    save_bank_question,
    save_exam_question,
    upload_students_from_excel,
)
from schemas import (
    ActivateExamResponse,
    CreateExamResponse,
    SimpleMessageResponse,
    TeacherClassSummary,
    TeacherExamPoolItem,
    TeacherExamSummary,
    TeacherQuestionBankSummary,
    TeacherQuestionSummary,
    TeacherStudentScoresResponse,
    TeacherStudentSummary,
)

router = APIRouter()


@router.get("/api/teacher/exams", response_model=List[TeacherExamSummary])
def get_all_exams(db: Session = Depends(get_db)):
    return list_exams(db)


@router.get("/api/teacher/classes", response_model=List[TeacherClassSummary])
def get_all_classes(db: Session = Depends(get_db)):
    return list_classes(db)


@router.get("/api/teacher/class_students", response_model=List[TeacherStudentSummary])
def get_class_students(class_id: int, db: Session = Depends(get_db)):
    return list_class_students(db, class_id)


@router.get("/api/teacher/exam_questions", response_model=List[TeacherQuestionSummary])
def get_exam_questions(exam_id: int, db: Session = Depends(get_db)):
    return list_exam_questions(db, exam_id)


@router.get("/api/teacher/question_bank", response_model=List[TeacherQuestionBankSummary])
def get_question_bank(question_type: str = "", db: Session = Depends(get_db)):
    return list_question_bank(db, question_type)


@router.get("/api/teacher/exam_question_pool", response_model=List[TeacherExamPoolItem])
def get_exam_question_pool(exam_id: int, question_type: str = "", db: Session = Depends(get_db)):
    return list_exam_question_pool(db, exam_id, question_type)


@router.get("/api/teacher/student_scores", response_model=TeacherStudentScoresResponse)
def get_student_scores(exam_id: int, student_id: str, db: Session = Depends(get_db)):
    return get_student_scores_payload(db, exam_id, student_id)


@router.post("/api/teacher/delete_class", response_model=SimpleMessageResponse)
def delete_class(class_id: int = Form(...), db: Session = Depends(get_db)):
    return delete_class_by_id(db, class_id)


@router.post("/api/teacher/upload_students", response_model=SimpleMessageResponse)
async def upload_students(class_name: str = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    return upload_students_from_excel(db, class_name, file.filename or "", await file.read())


@router.post("/api/teacher/create_exam", response_model=CreateExamResponse)
async def create_exam(exam_name: str = Form(...), duration: int = Form(120), db: Session = Depends(get_db)):
    return create_exam_record(db, exam_name, duration)


@router.post("/api/teacher/add_question", response_model=SimpleMessageResponse)
async def add_question(exam_id: int = Form(...), question_type: str = Form(...), content: str = Form(...), max_score: float = Form(...), options: str = Form(None), standard_answer: str = Form(None), time_limit: int = Form(1000), question_id: int = Form(None), test_cases_json: str = Form(None), zip_file: UploadFile = File(None), db: Session = Depends(get_db)):
    zip_contents = await zip_file.read() if zip_file else None
    zip_filename = zip_file.filename if zip_file else None
    return save_exam_question(db, exam_id, question_type, content, max_score, options, standard_answer, time_limit, question_id, zip_filename, zip_contents, test_cases_json)


@router.post("/api/teacher/save_bank_question", response_model=SimpleMessageResponse)
async def save_bank_question_api(question_type: str = Form(...), content: str = Form(...), max_score: float = Form(...), options: str = Form(None), standard_answer: str = Form(None), time_limit: int = Form(1000), question_bank_id: int = Form(None), test_cases_json: str = Form(None), zip_file: UploadFile = File(None), db: Session = Depends(get_db)):
    zip_contents = await zip_file.read() if zip_file else None
    zip_filename = zip_file.filename if zip_file else None
    return save_bank_question(db, question_type, content, max_score, options, standard_answer, time_limit, question_bank_id, zip_filename, zip_contents, test_cases_json)


@router.post("/api/teacher/add_pool_question", response_model=SimpleMessageResponse)
def add_pool_question(exam_id: int = Form(...), question_bank_id: int = Form(...), db: Session = Depends(get_db)):
    return add_question_bank_to_exam_pool(db, exam_id, question_bank_id)


@router.post("/api/teacher/remove_pool_question", response_model=SimpleMessageResponse)
def remove_pool_question(pool_id: int = Form(...), db: Session = Depends(get_db)):
    return remove_question_from_exam_pool(db, pool_id)


@router.post("/api/teacher/generate_random_exam", response_model=SimpleMessageResponse)
def generate_random_exam(exam_id: int = Form(...), single_count: int = Form(0), multiple_count: int = Form(0), blank_count: int = Form(0), code_count: int = Form(0), db: Session = Depends(get_db)):
    return generate_random_exam_questions(db, exam_id, single_count, multiple_count, blank_count, code_count)


@router.post("/api/teacher/modify_score", response_model=SimpleMessageResponse)
async def modify_score(exam_id: int = Form(...), student_id: str = Form(...), question_index: int = Form(...), final_score: float = Form(...), db: Session = Depends(get_db)):
    return modify_score_record(db, exam_id, student_id, question_index, final_score)


@router.post("/api/teacher/activate_exam", response_model=ActivateExamResponse)
async def activate_exam(exam_id: int = Form(...), allowed_classes: str = Form(""), db: Session = Depends(get_db)):
    return activate_exam_record(db, exam_id, allowed_classes)


@router.post("/api/teacher/end_exam", response_model=ActivateExamResponse)
async def end_exam(exam_id: int = Form(...), db: Session = Depends(get_db)):
    return end_exam_record(db, exam_id)


def build_excel_response(payload: dict, sheet_name: str) -> StreamingResponse:
    dataframe = pd.DataFrame(payload["rows"])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name=sheet_name)
    output.seek(0)
    headers = {"Content-Disposition": f'attachment; filename="{payload["filename"]}"'}
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers=headers)


@router.get("/api/teacher/export_scores")
async def export_scores(exam_id: int, db: Session = Depends(get_db)):
    return build_excel_response(export_scores_dataframe_payload(db, exam_id), "考试成绩汇总")


@router.get("/api/teacher/export_answers")
async def export_answers(exam_id: int, db: Session = Depends(get_db)):
    return build_excel_response(export_answers_dataframe_payload(db, exam_id), "学生答题留存")


@router.get("/api/teacher/export_paper")
async def export_paper(exam_id: int, db: Session = Depends(get_db)):
    payload = export_paper_payload(db, exam_id)
    return Response(content=payload["content"], media_type="application/json", headers={"Content-Disposition": f'attachment; filename="{payload["filename"]}"'})


@router.post("/api/teacher/import_paper", response_model=CreateExamResponse)
async def import_paper(file: UploadFile = File(...), db: Session = Depends(get_db)):
    return import_paper_record(db, file.filename or "", await file.read())