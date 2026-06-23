from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class StudentIdentityData(BaseModel):
    student_id: str
    student_name: str
    class_name: str


class StudentLoginResponse(BaseModel):
    status: str
    message: str
    data: StudentIdentityData


class SimpleMessageResponse(BaseModel):
    status: str
    message: str


class CreateExamResponse(SimpleMessageResponse):
    exam_id: int


class ExamStatusPayload(BaseModel):
    status_code: int
    status_text: str
    remaining_seconds: Optional[int]
    allowed_class_count: int
    submitted_student_count: int
    locked_student_count: int


class ActivateExamResponse(SimpleMessageResponse):
    exam_status: ExamStatusPayload


class TeacherExamSummary(BaseModel):
    id: int
    exam_name: str
    duration: int
    is_active: int
    status_text: str
    remaining_seconds: Optional[int]
    allowed_classes: str
    allowed_class_count: int
    submitted_student_count: int
    locked_student_count: int
    pool_question_count: int
    final_question_count: int
    has_unexported_answers: bool


class TeacherClassSummary(BaseModel):
    id: int
    class_name: str


class TeacherStudentSummary(BaseModel):
    student_id: str
    student_name: str


class TeacherTestCasePayload(BaseModel):
    input_data: str
    output_data: str


class TeacherQuestionSummary(BaseModel):
    id: int
    question_type: str
    content: str
    max_score: float
    options: Optional[str]
    standard_answer: Optional[str]
    time_limit: int
    test_cases: List[TeacherTestCasePayload] = Field(default_factory=list)


class TeacherQuestionBankSummary(TeacherQuestionSummary):
    pass


class TeacherExamPoolItem(BaseModel):
    id: int
    question_bank_id: int
    question_type: str
    content: str
    max_score: float


class TeacherScoreItem(BaseModel):
    question_index: int
    question_type: str
    max_score: float
    final_score: float
    status: str


class TeacherStudentScoresResponse(BaseModel):
    status: str
    student_name: str
    scores: List[TeacherScoreItem]


class StudentQuestionPayload(BaseModel):
    id: int
    question_type: str
    content: str
    max_score: float
    options: Optional[str]
    time_limit: int
    saved_answer: str
    saved_status: str


class ActiveExamQuestionsResponse(BaseModel):
    status: str
    exam_id: int
    exam_name: str
    remaining_seconds: int
    questions: List[StudentQuestionPayload]


class NoExamResponse(SimpleMessageResponse):
    pass


class ObjectiveSubmitResponse(SimpleMessageResponse):
    result: str
    score_get: float


class CodeSubmitResponse(BaseModel):
    status: str
    score: float
    passed_count: int
    total_count: int
    debug_info: List[Dict[str, Any]]
    detail: Optional[str] = None