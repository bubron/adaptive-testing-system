import os
import json
import logging
import asyncio
from typing import List, Dict, Any
from fastapi import HTTPException, status
from google import genai
from google.genai import types
from google.genai.errors import APIError

logger = logging.getLogger(__name__)

class GeminiService:
    def __init__(self):
        self.model_name = "gemini-2.5-flash"
        self.api_key = os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise RuntimeError("Критична помилка: Змінна оточення GEMINI_API_KEY не налаштована!")
        self.client = genai.Client(api_key=self.api_key)

    async def generate_questions_ai(
            self,
            topic: str,
            count_single: int,
            count_multiple: int,
            count_open: int,
            base_difficulty: float,
            context_text: str = None
    ) -> List[Dict[str, Any]]:

        total_requested = count_single + count_multiple + count_open
        if total_requested <= 0:
            return []

        context_clause = f"\nГенеруй питання на основі наступного тексту лекційних матеріалів:\n[ДЖЕРЕЛО ДЛЯ ГЕНЕРАЦІЇ]: {context_text}\n" if context_text else ""

        prompt = f"""
        Ти — професійний викладач, методист та інженер тестових систем. Твоє завдання — згенерувати рівно {total_requested} тестових питань з теми: "{topic}".
        Рівень складності має приблизно відповідати коефіцієнту {base_difficulty} (за шкалою від 0.0 до 1.0).
        {context_clause}

        КРИТИЧНО ВАЖЛИВІ ПРАВИЛА СКЛАДАННЯ ПИТАНЬ (СУВОРЕ ДОТРИМАННЯ):
        1. АВТОНОМНІСТЬ ТА АНОНІМНІСТЬ ДЖЕРЕЛА: Кожне питання має бути абсолютно самодостатнім. СУВОРО ЗАБОРОНЕНО використовувати фрази на кшталт: "згідно з наданими матеріалами", "відповідно до тексту лекції", "як зазначено в матеріалі", "у наведеному тексті", "описаній у практичному кейсі" тощо. Студент не повинен знати, що питання згенеровані з якогось стороннього файлу. Питання має звучати так, ніби воно перевіряє загальні фундаментальні знання з теми.

        2. ПРЯМА ІН'ЄКЦІЯ КОДУ ТА КЕЙСІВ: Якщо питання стосується аналізу певного коду, фрагменту програми, алгоритму, псевдокоду (наприклад, функції `withdraw`, банківського аккаунту тощо) або конкретної практичної ситуації — цей код/псевдокод або детальний опис ситуації ОБОВ'ЯЗКОВО має бути повністю включений безпосередньо в полі "text" самого питання! 
           - Використовуй переноси рядків (\\n) для форматування коду всередині поля "text", щоб він відображався структуровано.
           - Заборонено посилатися на псевдокод чи кейси, якщо вони фізично не прописані у полі "text".

        Вимоги до типів питань:
        - {count_single} питань з однією правильною відповіддю (question_type: "single")
        - {count_multiple} питань з кількома правильними відповідями (question_type: "multiple")
        - {count_open} питань з розгорнутою текстовою відповіддю (question_type: "open")

        Поверни результат ВИКЛЮЧНО як JSON-масив об'єктів. Не використовуй блоки розмітки ```json ... ```, надішли чистий текст рядка. Структура об'єкта:
        {{
          "topic": "{topic}",
          "question_type": "single" | "multiple" | "open",
          "text": "Текст питання (у разі потреби аналізу коду, сам код вставляти сюди через \\n. Наприклад: 'Яка помилка є в коді:\\n\\nvoid withdraw() {{\\n  balance -= amount;\\n}}')",
          "options": ["Варіант 1", "Варіант 2", "Варіант 3", "Варіант 4"], // Для 'single' та 'multiple' обов'язково 4 варіанти. Для 'open' передай пустий масив [].
          "correct_answer": Any, // Для 'single': точний рядок правильного варіанту. Для 'multiple': масив правильних рядків-варіантів. Для 'open': масив з 3-5 ключових слів/фраз, наявність яких є критерієм успішної відповіді.
          "difficulty": {base_difficulty},
          "avg_time": 30.0 
        }}
        """

        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2
                    )
                )
            )

            clean_text = response.text.strip()
            if clean_text.startswith("```"):
                clean_text = clean_text.split("```")[1]
                if clean_text.startswith("json"):
                    clean_text = clean_text[4:]
            clean_text = clean_text.strip()

            questions_data = json.loads(clean_text)
            if not isinstance(questions_data, list):
                if isinstance(questions_data, dict) and "questions" in questions_data:
                    questions_data = questions_data["questions"]
                else:
                    raise ValueError("Некоректний формат відповіді від моделі.")

            return questions_data

        except APIError as e:
            logger.error(f"Gemini API Error: {e}")
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"API Error: {str(e)}")
        except Exception as e:
            logger.error(f"Error: {e}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))