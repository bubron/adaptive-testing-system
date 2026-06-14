import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:47312@127.0.0.1:5432/adaptive_testing"
)

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,      # Перевіряє життєздатність з'єднання перед кожним запитом
    pool_recycle=1800,       # Автоматично оновлює старі з'єднання кожні 30 хвилин
    pool_size=10,            # Максимальна кількість постійних з'єднань
    max_overflow=20          # Скільки додаткових з'єднань можна створити при пікових навантаженнях
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()