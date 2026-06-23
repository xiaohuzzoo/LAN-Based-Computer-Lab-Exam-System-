from typing import Dict, Union

from models import QuestionModel


def grade_objective_submission(question: QuestionModel, student_answer: str) -> Dict[str, Union[float, str]]:
    standard_answer = question.standard_answer.strip().upper() if question.standard_answer else ""
    normalized_answer = student_answer.strip().upper()

    if question.question_type == "blank":
        standard_answer = question.standard_answer.strip() if question.standard_answer else ""
        normalized_answer = student_answer.strip()
        is_correct = normalized_answer == standard_answer
        return {
            "score": question.max_score if is_correct else 0.0,
            "status": "AC" if is_correct else "Wrong Answer",
        }

    if question.question_type == "multiple":
        standard_set = {char for char in standard_answer if char.isalpha()}
        user_set = {char for char in normalized_answer if char.isalpha()}
        if user_set == standard_set:
            return {"score": question.max_score, "status": "AC"}
        if user_set.issubset(standard_set) and user_set:
            return {"score": round(question.max_score * 0.5, 1), "status": "PC"}
        return {"score": 0.0, "status": "Wrong Answer"}

    is_correct = normalized_answer == standard_answer
    return {
        "score": question.max_score if is_correct else 0.0,
        "status": "AC" if is_correct else "Wrong Answer",
    }