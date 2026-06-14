from sqlalchemy import Column, Integer, String, Float, Boolean, JSON, DateTime, ForeignKey
from sqlalchemy.sql import func
from backend.database import Base

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, index=True, nullable=False)
    question_type = Column(String, nullable=False)
    text = Column(String, nullable=False)
    options = Column(JSON, nullable=True)
    correct_answer = Column(JSON, nullable=False)
    difficulty = Column(Float, default=0.5)
    success_rate = Column(Float, default=0.5)
    total_attempts = Column(Integer, default=0)
    correct_attempts = Column(Integer, default=0)
    avg_time = Column(Float, default=30.0)

class TestSession(Base):
    __tablename__ = "test_sessions"

    id = Column(Integer, primary_key=True, index=True)
    student_name = Column(String, nullable=False)
    topic = Column(String, nullable=False)
    current_theta = Column(Float, default=0.5)
    completed = Column(Boolean, default=False)
    passed_questions = Column(JSON, default=list)
    total_score = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ResponseLog(Base):
    __tablename__ = "response_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("test_sessions.id"), nullable=False)
    question_id = Column(Integer, ForeignKey("questions.id"), nullable=False)
    is_correct = Column(Boolean, nullable=False)
    score = Column(Float, nullable=False)
    time_taken = Column(Float, nullable=False)
    student_answer = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())