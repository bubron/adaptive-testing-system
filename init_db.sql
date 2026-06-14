CREATE TABLE IF NOT EXISTS questions (
    id SERIAL PRIMARY KEY,
    question_type VARCHAR(50) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    text TEXT NOT NULL,
    options JSONB,
    correct_answer JSONB NOT NULL,
    difficulty FLOAT DEFAULT 0.5,
    success_rate FLOAT DEFAULT 0.5,
    total_attempts INT DEFAULT 0,
    correct_attempts INT DEFAULT 0,
    avg_time FLOAT DEFAULT 30.0
);

CREATE TABLE IF NOT EXISTS test_sessions (
    id SERIAL PRIMARY KEY,
    student_name VARCHAR(255) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    current_theta FLOAT DEFAULT 0.5,
    completed BOOLEAN DEFAULT FALSE,
    passed_questions JSONB DEFAULT '[]'::jsonb,
    total_score FLOAT DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS response_logs (
    id SERIAL PRIMARY KEY,
    session_id INT REFERENCES test_sessions(id) ON DELETE CASCADE,
    question_id INT REFERENCES questions(id) ON DELETE CASCADE,
    is_correct BOOLEAN NOT NULL,
    score FLOAT NOT NULL,
    time_taken FLOAT NOT NULL,
    student_answer JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);