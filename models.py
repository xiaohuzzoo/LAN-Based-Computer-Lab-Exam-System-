# -*- coding: utf-8 -*-
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class ClassModel(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    class_name = Column(String, unique=True, nullable=False)

    students = relationship("StudentModel", back_populates="clazz", cascade="all, delete-orphan")


class StudentModel(Base):
    __tablename__ = "students"

    student_id = Column(String(10), primary_key=True)
    student_name = Column(String, nullable=False)
    class_id = Column(Integer, ForeignKey("classes.id"), nullable=False)

    clazz = relationship("ClassModel", back_populates="students")
    submissions = relationship("SubmissionModel", back_populates="student", cascade="all, delete-orphan")


class ExamModel(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exam_name = Column(String, nullable=False)
    duration = Column(Integer, default=120)
    is_active = Column(Integer, default=0)
    start_time = Column(Integer, nullable=True)
    allowed_classes = Column(Text, nullable=True)
    answers_revision = Column(Integer, default=0)
    answers_exported_revision = Column(Integer, default=0)

    questions = relationship("QuestionModel", back_populates="exam", cascade="all, delete-orphan")
    submissions = relationship("SubmissionModel", back_populates="exam", cascade="all, delete-orphan")
    question_pool = relationship("ExamQuestionPoolModel", back_populates="exam", cascade="all, delete-orphan")


class QuestionBankModel(Base):
    __tablename__ = "question_bank"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_type = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    options = Column(Text, nullable=True)
    standard_answer = Column(Text, nullable=True)
    max_score = Column(Float, nullable=False)
    time_limit = Column(Integer, default=1000)

    test_cases = relationship("QuestionBankTestCaseModel", back_populates="question_bank", cascade="all, delete-orphan")
    exam_pool_links = relationship("ExamQuestionPoolModel", back_populates="question_bank")


class QuestionBankTestCaseModel(Base):
    __tablename__ = "question_bank_test_cases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_bank_id = Column(Integer, ForeignKey("question_bank.id"), nullable=False)
    input_data = Column(Text, nullable=True)
    output_data = Column(Text, nullable=True)

    question_bank = relationship("QuestionBankModel", back_populates="test_cases")


class ExamQuestionPoolModel(Base):
    __tablename__ = "exam_question_pool"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    question_bank_id = Column(Integer, ForeignKey("question_bank.id"), nullable=False)

    exam = relationship("ExamModel", back_populates="question_pool")
    question_bank = relationship("QuestionBankModel", back_populates="exam_pool_links")


class QuestionModel(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    source_bank_question_id = Column(Integer, ForeignKey("question_bank.id"), nullable=True)
    question_type = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    options = Column(Text, nullable=True)
    standard_answer = Column(Text, nullable=True)
    max_score = Column(Float, nullable=False)
    time_limit = Column(Integer, default=1000)

    exam = relationship("ExamModel", back_populates="questions")
    test_cases = relationship("TestCaseModel", back_populates="question", cascade="all, delete-orphan")
    submissions = relationship("SubmissionModel", back_populates="question", cascade="all, delete-orphan")


class TestCaseModel(Base):
    __tablename__ = "test_cases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    input_data = Column(Text, nullable=True)
    output_data = Column(Text, nullable=True)

    question = relationship("QuestionModel", back_populates="test_cases")


class SubmissionModel(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(String(10), ForeignKey("students.student_id"), nullable=False)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)

    student_answer = Column(Text, nullable=True)
    auto_score = Column(Float, default=0.0)
    final_score = Column(Float, default=0.0)
    is_modified = Column(Integer, default=0)
    teacher_remark = Column(Text, nullable=True)
    status = Column(String, default="Pending")

    student = relationship("StudentModel", back_populates="submissions")
    exam = relationship("ExamModel", back_populates="submissions")
    question = relationship("QuestionModel", back_populates="submissions")


class StudentExamStatusModel(Base):
    __tablename__ = "student_exam_statuses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(String(10), ForeignKey("students.student_id"), nullable=False)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    status = Column(Integer, default=0)

    student = relationship("StudentModel")
    exam = relationship("ExamModel")