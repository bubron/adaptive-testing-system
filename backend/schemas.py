from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime

class GenerateQuestionsRequest(BaseModel):
    topic: str
    count_single: int
    count_multiple: int
    count_open: int
    difficulty: float
    context_text: Optional[str] = None

class StartSessionRequest(BaseModel):
    student_name: str
    topic: str

class SubmitAnswerRequest(BaseModel):
    session_id: int
    question_id: int
    answer: Any
    time_taken: float

class QuestionOut(BaseModel):
    id: int
    topic: str
    question_type: str
    text: str
    options: Optional[List[str]] = None
    difficulty: float

    class Config:
        from_attributes = True

class TestSessionOut(BaseModel):
    id: int
    student_name: str
    topic: str
    current_theta: float
    completed: bool
    passed_questions: List[int]
    total_score: float
    created_at: datetime

    class Config:
        from_attributes = True

class ResponseLogOut(BaseModel):
    id: int
    session_id: int
    question_id: int
    is_correct: bool
    score: float
    time_taken: float
    student_answer: Any
    created_at: datetime

    class Config:
        from_attributes = True