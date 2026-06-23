import os
import shutil
import subprocess
import sys
import uuid
from typing import Any, Dict

from models import QuestionModel


def execute_code_submission(question: QuestionModel, language: str, student_code: str) -> Dict[str, Any]:
    normalized_language = language.strip().lower()
    if normalized_language not in {"python", "c"}:
        raise ValueError("当前仅支持 Python 和 C 两种程序题语言")
    if not question.test_cases:
        raise ValueError("该题未配置任何测试点，无法判题")

    temp_dir = os.path.join(os.getcwd(), "test_cases_dir", str(uuid.uuid4()))
    os.makedirs(temp_dir, exist_ok=True)
    code_file_path = os.path.join(temp_dir, "solution.py" if normalized_language == "python" else "solution.c")
    normalized_code = student_code.replace("\r\n", "\n").replace("\r", "\n")

    with open(code_file_path, "w", encoding="utf-8") as file_handle:
        file_handle.write(normalized_code)

    try:
        if normalized_language == "c":
            compile_error = compile_c_code(temp_dir, code_file_path)
            if compile_error:
                return {
                    "status": "Compile Error",
                    "score": 0.0,
                    "passed_count": 0,
                    "total_count": len(question.test_cases),
                    "debug_info": [],
                    "detail": compile_error,
                }
        return run_test_cases(temp_dir, code_file_path, normalized_language, question)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def compile_c_code(temp_dir: str, code_file_path: str) -> str:
    exe_path = os.path.join(temp_dir, "solution.exe")
    compile_process = subprocess.run(
        ["gcc", code_file_path, "-o", exe_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if compile_process.returncode == 0:
        return ""
    try:
        return compile_process.stderr.decode("utf-8")
    except UnicodeDecodeError:
        return compile_process.stderr.decode("gbk", errors="ignore")


def run_test_cases(temp_dir: str, code_file_path: str, language: str, question: QuestionModel) -> Dict[str, Any]:
    passed_cases = 0
    final_status = "AC"
    debug_details = []
    total_cases = len(question.test_cases)

    for index, case in enumerate(question.test_cases):
        run_command = [sys.executable, code_file_path] if language == "python" else [os.path.join(temp_dir, "solution.exe")]
        input_bytes = case.input_data.encode("utf-8") if case.input_data else b""
        try:
            process = subprocess.run(
                run_command,
                input=input_bytes,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False,
                timeout=float(question.time_limit) / 1000.0,
            )
            stdout_str = decode_process_output(process.stdout)
            stderr_str = decode_process_output(process.stderr)
            if process.returncode != 0:
                final_status = "Runtime Error"
                debug_details.append({"test_case_idx": index + 1, "result": "Runtime Error", "error_log": stderr_str.strip()})
                continue

            user_output = " ".join(stdout_str.strip().split())
            expected_output = " ".join((case.output_data or "").strip().split())
            if user_output == expected_output:
                passed_cases += 1
                debug_details.append({"test_case_idx": index + 1, "result": "Passed"})
            else:
                if final_status == "AC":
                    final_status = "Wrong Answer"
                debug_details.append({
                    "test_case_idx": index + 1,
                    "result": "Wrong Answer",
                    "input_given": case.input_data,
                    "expected_output": expected_output,
                    "actual_user_output": user_output,
                })
        except subprocess.TimeoutExpired:
            final_status = "Time Limit Exceeded"
            debug_details.append({"test_case_idx": index + 1, "result": "Time Limit Exceeded"})

    return {
        "status": final_status,
        "score": round((passed_cases / total_cases) * question.max_score, 1),
        "passed_count": passed_cases,
        "total_count": total_cases,
        "debug_info": debug_details,
    }


def decode_process_output(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError:
        return content.decode("gbk", errors="ignore")