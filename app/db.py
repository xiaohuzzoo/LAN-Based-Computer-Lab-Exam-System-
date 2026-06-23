from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

from models import Base

DATABASE_URL = "sqlite:///./database/exam.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _table_exists(connection, table_name: str) -> bool:
    result = connection.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' AND name = :table_name"),
        {"table_name": table_name},
    ).fetchone()
    return result is not None


def _column_exists(connection, table_name: str, column_name: str) -> bool:
    rows = connection.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
    return any(row[1] == column_name for row in rows)


def _run_sqlite_migrations() -> None:
    with engine.begin() as connection:
        if _table_exists(connection, "questions") and not _column_exists(connection, "questions", "source_bank_question_id"):
            connection.execute(text("ALTER TABLE questions ADD COLUMN source_bank_question_id INTEGER"))
        if _table_exists(connection, "exams") and not _column_exists(connection, "exams", "answers_revision"):
            connection.execute(text("ALTER TABLE exams ADD COLUMN answers_revision INTEGER DEFAULT 0"))
        if _table_exists(connection, "exams") and not _column_exists(connection, "exams", "answers_exported_revision"):
            connection.execute(text("ALTER TABLE exams ADD COLUMN answers_exported_revision INTEGER DEFAULT 0"))



def init_db():
    Base.metadata.create_all(bind=engine)
    _run_sqlite_migrations()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()