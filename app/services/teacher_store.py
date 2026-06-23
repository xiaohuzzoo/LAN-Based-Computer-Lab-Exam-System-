import io
import json
import random
import time
import zipfile
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.errors import NotFoundError
from app.services.common import build_exam_status_payload, get_exam_by_id
from models import ClassModel, ExamModel, ExamQuestionPoolModel, QuestionBankModel, QuestionBankTestCaseModel, QuestionModel, StudentExamStatusModel, StudentModel, SubmissionModel, TestCaseModel


def delete_class_by_id(db: Session, class_id: int) -> Dict[str, str]:
    clazz = db.query(ClassModel).filter(ClassModel.id == class_id).first()
    if not clazz:
        raise NotFoundError("找不到该班级记录")
    db.delete(clazz)
    db.commit()
    return {"status": "success", "message": f"成功解散班级 [{clazz.class_name}]，已同步清理其属下所有学生白名单。"}


def create_exam_record(db: Session, exam_name: str, duration: int) -> Dict[str, Any]:
    exam_name_clean = exam_name.strip()
    existing_exam = db.query(ExamModel).filter(ExamModel.exam_name == exam_name_clean).first()
    if existing_exam:
        raise ValueError("考试名称已存在，请换个名字")
    new_exam = ExamModel(exam_name=exam_name_clean, duration=duration, is_active=0)
    db.add(new_exam)
    db.commit()
    db.refresh(new_exam)
    return {"status": "success", "message": f"成功创建考试：[{new_exam.exam_name}]，时长 {new_exam.duration} 分钟。", "exam_id": new_exam.id}


def activate_exam_record(db: Session, exam_id: int, allowed_classes: str) -> Dict[str, Any]:
    db.query(ExamModel).update({ExamModel.is_active: 0})
    exam = db.query(ExamModel).filter(ExamModel.id == exam_id).first()
    if not exam:
        db.rollback()
        raise NotFoundError("找不到该考试ID")
    db.query(StudentExamStatusModel).filter(StudentExamStatusModel.exam_id == exam_id).delete()
    db.query(SubmissionModel).filter(SubmissionModel.exam_id == exam_id).delete()
    exam.is_active = 1
    exam.allowed_classes = allowed_classes.strip()
    exam.start_time = int(time.time())
    exam.answers_revision = 0
    exam.answers_exported_revision = 0
    db.commit()
    return {"status": "success", "message": f"考试 [{exam.exam_name}] 历史作答及状态已全部格式化，现已成功激活上线！", "exam_status": build_exam_status_payload(db, exam)}


def end_exam_record(db: Session, exam_id: int) -> Dict[str, Any]:
    exam = db.query(ExamModel).filter(ExamModel.id == exam_id).first()
    if not exam:
        raise NotFoundError("找不到该考试ID")
    exam.is_active = 2
    db.commit()
    return {"status": "success", "message": f"考试 [{exam.exam_name}] 已被手动结束封卷！", "exam_status": build_exam_status_payload(db, exam)}


def upload_students_from_excel(db: Session, class_name: str, filename: str, contents: bytes) -> Dict[str, str]:
    if not filename.endswith((".xlsx", ".xls")):
        raise ValueError("只能上传 Excel 文件 (.xlsx 或 .xls)")
    try:
        dataframe = pd.read_excel(io.BytesIO(contents))
        dataframe.columns = [str(col).strip() for col in dataframe.columns]
    except Exception as error:
        raise ValueError(f"文件解析失败: {str(error)}")
    if "学号" not in dataframe.columns or "姓名" not in dataframe.columns:
        raise ValueError("Excel 模版错误！必须包含 '学号' 和 '姓名' 两列")
    normalized_class_name = class_name.strip()
    clazz = db.query(ClassModel).filter(ClassModel.class_name == normalized_class_name).first()
    if not clazz:
        clazz = ClassModel(class_name=normalized_class_name)
        db.add(clazz)
        db.commit()
        db.refresh(clazz)
    success_count = 0
    for _, row in dataframe.iterrows():
        raw_id = str(row["学号"]).strip()
        if raw_id.endswith(".0"):
            raw_id = raw_id[:-2]
        if len(raw_id) != 10 or not raw_id.isdigit():
            continue
        raw_name = str(row["姓名"]).strip()
        existing_student = db.query(StudentModel).filter(StudentModel.student_id == raw_id).first()
        if existing_student:
            continue
        db.add(StudentModel(student_id=raw_id, student_name=raw_name, class_id=clazz.id))
        success_count += 1
    db.commit()
    return {"status": "success", "message": f"成功导入班级 [{class_name}]，共导入 {success_count} 名学生。"}


def _decode_bytes(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("gbk", errors="ignore")


def _parse_zip_test_cases(zip_filename: str, zip_contents: bytes) -> List[Dict[str, str]]:
    if not zip_filename or not zip_filename.endswith(".zip"):
        raise ValueError("程序题测试点必须是 .zip 压缩包")
    if not zip_contents:
        raise ValueError("测试点压缩包内容为空")
    test_cases = []
    try:
        with zipfile.ZipFile(io.BytesIO(zip_contents)) as zip_reader:
            file_list = zip_reader.namelist()
            for filename in file_list:
                if not filename.endswith(".in") or filename.startswith("__MACOSX"):
                    continue
                out_filename = filename[:-3] + ".out"
                if out_filename not in file_list:
                    continue
                test_cases.append({"input_data": _decode_bytes(zip_reader.read(filename)).strip(), "output_data": _decode_bytes(zip_reader.read(out_filename)).strip()})
    except Exception as error:
        raise ValueError(f"测试点压缩包解析失败: {str(error)}")
    if not test_cases:
        raise ValueError("压缩包中没有识别到任何成对的 .in / .out 测试点")
    return test_cases


def _parse_manual_test_cases(test_cases_json: Optional[str]) -> List[Dict[str, str]]:
    if not test_cases_json:
        return []
    try:
        raw_cases = json.loads(test_cases_json)
    except json.JSONDecodeError:
        raise ValueError("手工测试点数据不是合法 JSON")
    if not isinstance(raw_cases, list):
        raise ValueError("手工测试点数据格式错误，必须是数组")
    cleaned = []
    for item in raw_cases:
        if not isinstance(item, dict):
            raise ValueError("手工测试点项格式错误")
        input_data = str(item.get("input_data", ""))
        output_data = str(item.get("output_data", ""))
        if input_data.strip() or output_data.strip():
            cleaned.append({"input_data": input_data, "output_data": output_data})
    return cleaned


def _replace_question_test_cases(db: Session, question_id: int, test_cases: List[Dict[str, str]]) -> int:
    db.query(TestCaseModel).filter(TestCaseModel.question_id == question_id).delete()
    for case in test_cases:
        db.add(TestCaseModel(question_id=question_id, input_data=case["input_data"], output_data=case["output_data"]))
    db.commit()
    return len(test_cases)


def _replace_bank_test_cases(db: Session, question_bank_id: int, test_cases: List[Dict[str, str]]) -> int:
    db.query(QuestionBankTestCaseModel).filter(QuestionBankTestCaseModel.question_bank_id == question_bank_id).delete()
    for case in test_cases:
        db.add(QuestionBankTestCaseModel(question_bank_id=question_bank_id, input_data=case["input_data"], output_data=case["output_data"]))
    db.commit()
    return len(test_cases)


def save_exam_question(db: Session, exam_id: int, question_type: str, content: str, max_score: float, options: str, standard_answer: str, time_limit: int, question_id: int, zip_filename: str, zip_contents: bytes, test_cases_json: str) -> Dict[str, str]:
    exam = get_exam_by_id(db, exam_id)
    if question_id:
        question = db.query(QuestionModel).filter(QuestionModel.id == question_id).first()
        if not question:
            raise NotFoundError("找不到指定的题目记录")
        question.question_type = question_type
        question.content = content.strip()
        question.max_score = max_score
        question.options = options.strip() if options else None
        question.standard_answer = standard_answer.strip() if standard_answer else None
        question.time_limit = time_limit
    else:
        question = QuestionModel(exam_id=exam.id, question_type=question_type, content=content.strip(), max_score=max_score, options=options.strip() if options else None, standard_answer=standard_answer.strip() if standard_answer else None, time_limit=time_limit)
        db.add(question)
    db.commit()
    db.refresh(question)
    if question_type != "code":
        return {"status": "success", "message": "题目保存成功。"}
    manual_test_cases = _parse_manual_test_cases(test_cases_json)
    zip_test_cases = _parse_zip_test_cases(zip_filename, zip_contents) if zip_filename else []
    if zip_test_cases:
        count = _replace_question_test_cases(db, question.id, zip_test_cases)
        return {"status": "success", "message": f"程序题保存成功！共绑定了 {count} 组测试点。"}
    if manual_test_cases:
        count = _replace_question_test_cases(db, question.id, manual_test_cases)
        return {"status": "success", "message": f"程序题保存成功！共绑定了 {count} 组手工测试点。"}
    if question_id:
        return {"status": "success", "message": "程序题保存成功，原有测试点已保留。"}
    raise ValueError("新建程序题时必须上传测试点压缩包，或在前端至少录入一组测试点")


def save_bank_question(db: Session, question_type: str, content: str, max_score: float, options: str, standard_answer: str, time_limit: int, question_bank_id: int, zip_filename: str, zip_contents: bytes, test_cases_json: str) -> Dict[str, Any]:
    if question_bank_id:
        question = db.query(QuestionBankModel).filter(QuestionBankModel.id == question_bank_id).first()
        if not question:
            raise NotFoundError("找不到题库题目")
        question.question_type = question_type
        question.content = content.strip()
        question.max_score = max_score
        question.options = options.strip() if options else None
        question.standard_answer = standard_answer.strip() if standard_answer else None
        question.time_limit = time_limit
    else:
        question = QuestionBankModel(question_type=question_type, content=content.strip(), max_score=max_score, options=options.strip() if options else None, standard_answer=standard_answer.strip() if standard_answer else None, time_limit=time_limit)
        db.add(question)
    db.commit()
    db.refresh(question)
    if question_type != "code":
        return {"status": "success", "message": "题库题目保存成功。", "question_bank_id": question.id}
    manual_test_cases = _parse_manual_test_cases(test_cases_json)
    zip_test_cases = _parse_zip_test_cases(zip_filename, zip_contents) if zip_filename else []
    if zip_test_cases:
        _replace_bank_test_cases(db, question.id, zip_test_cases)
        return {"status": "success", "message": "题库程序题保存成功。", "question_bank_id": question.id}
    if manual_test_cases:
        _replace_bank_test_cases(db, question.id, manual_test_cases)
        return {"status": "success", "message": "题库程序题保存成功。", "question_bank_id": question.id}
    if question_bank_id:
        return {"status": "success", "message": "题库程序题保存成功，原有测试点已保留。", "question_bank_id": question.id}
    raise ValueError("新建题库程序题时必须提供测试点")


def add_question_bank_to_exam_pool(db: Session, exam_id: int, question_bank_id: int) -> Dict[str, str]:
    exam = get_exam_by_id(db, exam_id)
    bank = db.query(QuestionBankModel).filter(QuestionBankModel.id == question_bank_id).first()
    if not bank:
        raise NotFoundError("找不到题库题目")
    exists = db.query(ExamQuestionPoolModel).filter(ExamQuestionPoolModel.exam_id == exam.id, ExamQuestionPoolModel.question_bank_id == bank.id).first()
    if exists:
        return {"status": "success", "message": "该题已在候选池中，无需重复加入。"}
    db.add(ExamQuestionPoolModel(exam_id=exam.id, question_bank_id=bank.id))
    db.commit()
    return {"status": "success", "message": "题目已加入考试候选池。"}


def remove_question_from_exam_pool(db: Session, pool_id: int) -> Dict[str, str]:
    item = db.query(ExamQuestionPoolModel).filter(ExamQuestionPoolModel.id == pool_id).first()
    if not item:
        raise NotFoundError("找不到候选池记录")
    db.delete(item)
    db.commit()
    return {"status": "success", "message": "题目已从候选池移除。"}


def _clone_bank_question_to_exam(db: Session, exam_id: int, bank: QuestionBankModel) -> None:
    question = QuestionModel(exam_id=exam_id, source_bank_question_id=bank.id, question_type=bank.question_type, content=bank.content, options=bank.options, standard_answer=bank.standard_answer, max_score=bank.max_score, time_limit=bank.time_limit)
    db.add(question)
    db.commit()
    db.refresh(question)
    for case in bank.test_cases:
        db.add(TestCaseModel(question_id=question.id, input_data=case.input_data, output_data=case.output_data))
    db.commit()


def generate_random_exam_questions(db: Session, exam_id: int, single_count: int, multiple_count: int, blank_count: int, code_count: int) -> Dict[str, str]:
    exam = get_exam_by_id(db, exam_id)
    if exam.is_active == 1:
        raise ValueError("考试进行中，禁止重新生成正式卷面")
    grouped: Dict[str, List[QuestionBankModel]] = {"single": [], "multiple": [], "blank": [], "code": []}
    for item in exam.question_pool:
        if item.question_bank.question_type in grouped:
            grouped[item.question_bank.question_type].append(item.question_bank)
    requested = {"single": single_count, "multiple": multiple_count, "blank": blank_count, "code": code_count}
    for key, count in requested.items():
        if count < 0:
            raise ValueError("随机下发数量不能为负数")
        if count > len(grouped[key]):
            raise ValueError(f"{key} 题型候选不足，无法下发 {count} 道")
    db.query(TestCaseModel).filter(TestCaseModel.question_id.in_(db.query(QuestionModel.id).filter(QuestionModel.exam_id == exam.id))).delete(synchronize_session=False)
    db.query(QuestionModel).filter(QuestionModel.exam_id == exam.id).delete(synchronize_session=False)
    db.query(SubmissionModel).filter(SubmissionModel.exam_id == exam.id).delete(synchronize_session=False)
    db.query(StudentExamStatusModel).filter(StudentExamStatusModel.exam_id == exam.id).delete(synchronize_session=False)
    exam.answers_revision = 0
    exam.answers_exported_revision = 0
    db.commit()
    for question_type, count in requested.items():
        for bank in random.sample(grouped[question_type], count) if count else []:
            _clone_bank_question_to_exam(db, exam.id, bank)
    return {"status": "success", "message": f"考试 [{exam.exam_name}] 已按题型随机生成正式卷面。"}


def _build_import_exam_name(db: Session, exam_name: str) -> str:
    base_name = exam_name.strip() or "导入试卷"
    candidate = base_name
    suffix = 1
    while db.query(ExamModel).filter(ExamModel.exam_name == candidate).first():
        suffix += 1
        candidate = f"{base_name}-导入副本{suffix}"
    return candidate


def import_paper_record(db: Session, filename: str, contents: bytes) -> Dict[str, Any]:
    if not filename.lower().endswith(".json"):
        raise ValueError("只能导入 JSON 试卷文件")
    try:
        payload = json.loads(_decode_bytes(contents))
    except Exception as error:
        raise ValueError(f"试卷文件解析失败: {str(error)}")
    exam_payload = payload.get("exam")
    questions_payload = payload.get("questions")
    if not isinstance(exam_payload, dict) or not isinstance(questions_payload, list):
        raise ValueError("试卷文件格式错误，缺少 exam 或 questions 节点")
    exam_name = _build_import_exam_name(db, str(exam_payload.get("exam_name", "")).strip())
    duration = int(exam_payload.get("duration", 120))
    new_exam = ExamModel(exam_name=exam_name, duration=duration, is_active=0)
    db.add(new_exam)
    db.commit()
    db.refresh(new_exam)
    imported_question_count = 0
    for item in questions_payload:
        if not isinstance(item, dict):
            continue
        question = QuestionModel(exam_id=new_exam.id, question_type=str(item.get("question_type", "")).strip(), content=str(item.get("content", "")).strip(), max_score=float(item.get("max_score", 0)), options=item.get("options"), standard_answer=item.get("standard_answer"), time_limit=int(item.get("time_limit", 1000) or 1000))
        db.add(question)
        db.commit()
        db.refresh(question)
        for case in item.get("test_cases", []):
            if isinstance(case, dict):
                db.add(TestCaseModel(question_id=question.id, input_data=str(case.get("input_data", "")), output_data=str(case.get("output_data", ""))))
        db.commit()
        imported_question_count += 1
    return {"status": "success", "message": f"试卷 [{new_exam.exam_name}] 导入成功，共导入 {imported_question_count} 道题。", "exam_id": new_exam.id}


def modify_score_record(db: Session, exam_id: int, student_id: str, question_index: int, final_score: float) -> Dict[str, str]:
    student = db.query(StudentModel).filter(StudentModel.student_id == student_id.strip()).first()
    if not student:
        raise ValueError("找不到该学号对应的学生记录")
    questions = db.query(QuestionModel).filter(QuestionModel.exam_id == exam_id).order_by(QuestionModel.id.asc()).all()
    if question_index < 1 or question_index > len(questions):
        raise ValueError(f"题号超出本场考试范围，当前考试共 {len(questions)} 道题")
    target_question = questions[question_index - 1]
    if final_score < 0:
        raise ValueError("修改后的分数不能为负数")
    if final_score > target_question.max_score:
        raise ValueError(f"分数超出上限！该题最高分只能给 {target_question.max_score} 分")
    submission = db.query(SubmissionModel).filter(SubmissionModel.student_id == student.student_id, SubmissionModel.exam_id == exam_id, SubmissionModel.question_id == target_question.id).first()
    if submission:
        submission.final_score = round(final_score, 1)
        submission.is_modified = 1
    else:
        db.add(SubmissionModel(student_id=student.student_id, exam_id=exam_id, question_id=target_question.id, student_answer="", auto_score=0.0, final_score=round(final_score, 1), is_modified=1, status="手工改分"))
    db.commit()
    return {"status": "success", "message": f"成功将学号 [{student.student_id}] 第 {question_index} 题的分数修改为 {final_score} 分。"}