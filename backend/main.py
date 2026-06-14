from fastapi import FastAPI, Depends, HTTPException, Request, UploadFile, File, Form, status
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import os
import sys
import asyncio
from typing import Optional
import pypdf, io

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from backend.database import engine, Base, get_db
from backend.models import Question, TestSession, ResponseLog
from backend.schemas import StartSessionRequest, SubmitAnswerRequest, QuestionOut
from backend.services.adaptive_engine import AdaptiveEngine
from backend.services.gemini_service import GeminiService

app = FastAPI(title="Adaptive Testing AI System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "frontend"))


from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "frontend")), name="static")

gemini_service = GeminiService()


@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/api/questions/topics")
async def get_unique_topics(db: AsyncSession = Depends(get_db)):
    query = select(Question.topic).distinct()
    result = await db.execute(query)
    topics = result.scalars().all()
    return [t for t in topics if t]


@app.post("/api/admin/generate")
async def generate_questions(
        topic: str = Form(...),
        count_single: int = Form(..., ge=0),
        count_multiple: int = Form(..., ge=0),
        count_open: int = Form(..., ge=0),
        difficulty: float = Form(..., ge=0.0, le=1.0),
        file: Optional[UploadFile] = File(None),
        db: AsyncSession = Depends(get_db)
):
    if count_single + count_multiple + count_open == 0:
        raise HTTPException(
            status_code=400,
            detail="Загальна кількість питань для генерації повинна бути більшою за 0."
        )

    context_text = None
    if file:
        try:
            filename = file.filename.lower()
            content_bytes = await file.read()

            if filename.endswith('.txt'):
                context_text = content_bytes.decode("utf-8", errors="ignore")

            elif filename.endswith('.pdf'):
                pdf_stream = io.BytesIO(content_bytes)
                pdf_reader = pypdf.PdfReader(pdf_stream)

                extracted_pages = []
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        extracted_pages.append(page_text)

                context_text = "\n".join(extracted_pages)

                if not context_text.strip():
                    raise HTTPException(
                        status_code=400,
                        detail="PDF файл успішно зчитано, але він не містить текстового шару (скановане зображення)."
                    )
            else:
                raise HTTPException(
                    status_code=400,
                    detail="Непідтримуваний формат файлу. Дозволено лише .txt та .pdf"
                )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Помилка обробки файлу: {str(e)}")

    questions_data = await gemini_service.generate_questions_ai(
        topic=topic,
        count_single=count_single,
        count_multiple=count_multiple,
        count_open=count_open,
        base_difficulty=difficulty,
        context_text=context_text
    )

    saved_count = 0
    for q_dict in questions_data:
        try:
            new_q = Question(
                topic=q_dict.get("topic", topic),
                question_type=q_dict.get("question_type", "single"),
                text=q_dict.get("text", ""),
                options=q_dict.get("options"),
                correct_answer=q_dict.get("correct_answer"),
                difficulty=float(q_dict.get("difficulty", difficulty)),
                success_rate=0.5,
                total_attempts=0,
                correct_attempts=0,
                avg_time=float(q_dict.get("avg_time", 30.0))
            )
            db.add(new_q)
            saved_count += 1
        except Exception:
            continue

    await db.commit()
    return {"status": "success", "generated_questions": len(questions_data), "saved_questions": saved_count}


@app.post("/api/session/start")
async def start_session(payload: StartSessionRequest, db: AsyncSession = Depends(get_db)):
    query = select(func.count()).select_from(Question).where(Question.topic == payload.topic)
    result = await db.execute(query)
    count = result.scalar_one()

    if count == 0:
        raise HTTPException(status_code=404, detail=f"Для теми '{payload.topic}' немає питань у базі.")

    session = TestSession(
        student_name=payload.student_name,
        topic=payload.topic,
        current_theta=0.5,
        completed=False,
        passed_questions=[]
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return {"session_id": session.id, "student_name": session.student_name, "topic": session.topic}


@app.get("/api/session/{session_id}/next", response_model=QuestionOut)
async def get_next_question(session_id: int, db: AsyncSession = Depends(get_db)):
    session_query = select(TestSession).where(TestSession.id == session_id)
    session_result = await db.execute(session_query)
    session = session_result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Сесію не знайдено")
    if session.completed:
        raise HTTPException(status_code=400, detail="Сесію вже завершено")

    questions_query = select(Question).where(Question.topic == session.topic)
    questions_result = await db.execute(questions_query)
    all_questions = questions_result.scalars().all()

    logs_query = select(ResponseLog).where(ResponseLog.session_id == session_id)
    logs_result = await db.execute(logs_query)
    past_logs = logs_result.scalars().all()

    next_q = AdaptiveEngine.select_next_question(
        questions=all_questions,
        passed_ids=session.passed_questions or [],
        theta=session.current_theta,
        past_logs=past_logs
    )

    if not next_q:
        session.completed = True
        await db.commit()
        raise HTTPException(status_code=status.HTTP_204_NO_CONTENT, detail="Питання вичерпано.")

    return next_q


@app.post("/api/session/submit")
async def submit_answer(payload: SubmitAnswerRequest, db: AsyncSession = Depends(get_db)):
    session_query = select(TestSession).where(TestSession.id == payload.session_id)
    session_result = await db.execute(session_query)
    session = session_result.scalar_one_or_none()

    if not session or session.completed:
        raise HTTPException(status_code=400, detail="Некоректна або закрита сесія")

    question_query = select(Question).where(Question.id == payload.question_id)
    question_result = await db.execute(question_query)
    question = question_result.scalar_one_or_none()

    if not question:
        raise HTTPException(status_code=404, detail="Питання не знайдено")

    is_correct = False
    score = 0.0
    student_ans = payload.answer

    if question.question_type == "single":
        if str(student_ans).strip().lower() == str(question.correct_answer).strip().lower():
            is_correct = True
            score = 1.0

    elif question.question_type == "multiple":
        if isinstance(student_ans, list) and isinstance(question.correct_answer, list):
            student_set = set(str(x).strip().lower() for x in student_ans)
            correct_set = set(str(x).strip().lower() for x in question.correct_answer)
            if student_set == correct_set:
                is_correct = True
                score = 1.0
            else:
                if correct_set:
                    matched = len(student_set.intersection(correct_set))
                    extra = len(student_set - correct_set)
                    score = max(0.0, (matched - extra) / len(correct_set))
                    is_correct = (score == 1.0)

    elif question.question_type == "open":
        text_ans = str(student_ans).strip().lower()
        if isinstance(question.correct_answer, list):
            keywords = [str(k).strip().lower() for k in question.correct_answer]
            if keywords:
                found = sum(1 for k in keywords if k in text_ans)
                score = found / len(keywords)
                is_correct = (score >= 0.6)  # Успішно, якщо згадано понад 60% ключів
        else:
            if str(question.correct_answer).strip().lower() in text_ans:
                is_correct = True
                score = 1.0

    new_theta = AdaptiveEngine.reestimate_theta(
        current_theta=session.current_theta,
        score=score,
        time_taken=payload.time_taken,
        avg_time=question.avg_time
    )

    session.current_theta = new_theta
    question.total_attempts += 1
    if is_correct:
        question.correct_attempts += 1
    question.success_rate = question.correct_attempts / question.total_attempts

    log = ResponseLog(
        session_id=session.id,
        question_id=question.id,
        is_correct=is_correct,
        score=score,
        time_taken=payload.time_taken,
        student_answer=student_ans
    )
    db.add(log)

    current_passed = list(session.passed_questions or [])
    current_passed.append(question.id)
    session.passed_questions = current_passed
    session.total_score += score
    await db.commit()

    return {"is_correct": is_correct, "score": score, "new_theta": new_theta}


@app.get("/api/session/{session_id}/result")
async def get_result(session_id: int, db: AsyncSession = Depends(get_db)):
    session_query = select(TestSession).where(TestSession.id == session_id)
    session_result = await db.execute(session_query)
    session = session_result.scalar_one_or_none()

    if not session:
        raise HTTPException(status_code=404, detail="Сесію не знайдено")

    session.completed = True
    await db.commit()

    logs_query = select(ResponseLog).where(ResponseLog.session_id == session_id)
    logs_result = await db.execute(logs_query)
    logs = logs_result.scalars().all()

    for log in logs:
        q_query = select(Question).where(Question.id == log.question_id)
        q_result = await db.execute(q_query)
        q = q_result.scalar_one_or_none()
        if q:
            q.difficulty = AdaptiveEngine.calibrate_question_difficulty(q)

    await db.commit()
    return {
        "session_id": session.id,
        "student_name": session.student_name,
        "topic": session.topic,
        "final_theta": session.current_theta,
        "total_score": session.total_score,
        "questions_answered": len(logs)
    }