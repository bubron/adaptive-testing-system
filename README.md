# **Adaptive Testing AI System**

Інтелектуальна система адаптивного тестування, що використовує Item Response Theory (IRT) та Google Gemini AI для персоналізованої оцінки знань студентів. Система динамічно підлаштовує складність завдань на основі поточного рівня знань та автоматично калібрує питання після кожної сесії.

## Основні можливості

Адаптивний алгоритм: Динамічний перерахунок рівня знань ($\Theta$) студента в реальному часі, та підбір наступного питання на основі отриманих даних.

AI-Генерація: Автоматичне створення тестів з PDF-лекцій або текстових файлів через Gemini API.

Багатокритеріальна оцінка: Врахування точності відповідей, складності питання відносно знань студента та часу їх виконання.

Автоматичне калібрування: Оновлення складності питань на основі статистики, отриманої після кожного пройденого тесту.

## Технологічний стек

Backend: FastAPI, SQLAlchemy 2.0 (Async), PostgreSQL.

AI: Google Gemini 2.5 Flash SDK.

Frontend: HTML5, Tailwind CSS, JavaScript (Fetch API).

Infrastructure: Docker, Docker Compose.

# Покрокове розгортання

### 1. Клонування репозиторію

Відкрийте термінал і виконайте команду:

`git clone https://github.com/bubron/adaptive-testing-system.git`

Перейдіть у кореневу папку проекту у терміналі:

`cd adaptive-testing-system`

### 2. Конфігурація бази даних

Перед запуском Docker-контейнерів необхідно створити базу даних з назвою, яку ви потім вкажете у .env:

Створіть базу даних (наприклад, через pgAdmin або DBeaver).

Або виконайте SQL-команду у SQL-консолі:

`CREATE DATABASE YOUR_POSTGRES_DB_NAME;`

Замініть YOUR_POSTGRES_DB_NAME на вашу назву бази даних POSTGRES 

###### (Примітка: Якщо ви використовуєте Docker-контейнер з PostgreSQL, він зазвичай створює базу автоматично при старті, якщо ви правильно вказали POSTGRES_DB у вашому .env)

### 3. Конфігурація змінних оточення

Створіть файл .env у корені проєкту та вставте в нього наступні налаштування:

~~~
POSTGRES_USER=YOUR_POSTGRES_USER_NAME
POSTGRES_PASSWORD=YOUR_POSTGRES_PASSWORD
POSTGRES_DB=YOUR_POSTGRES_DB_NAME

DATABASE_URL=postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}

GEMINI_API_KEY=YOUR_GEMINI_API_KEY
~~~

#### Замініть: 

YOUR_POSTGRES_USER_NAME на ваш юзер POSTGRES 

YOUR_POSTGRES_PASSWORD на ваш пароль POSTGRES 

YOUR_POSTGRES_DB_NAME на вашу назву бази даних POSTGRES 

YOUR_GEMINI_API_KEY на ваш реальний API ключ Gemini

### 4. Запуск через Docker

Для розгортання всіх сервісів (БД + API) в терміналі у корені проекту виконайте:

`docker-compose up --build`

#### Ця команда автоматично:

1. Запустить контейнер з PostgreSQL та ініціалізує таблиці через init_db.sql.

2. Збере бекенд-сервіс FastAPI.

5. Під'єднає базу даних до бекенду.

###### (Для зупинки Docker скористайтесь docker-compose down)

### 5. Робота з системою

Після завершення запуску ви можете перейти до роботи:

Інтерфейс системи: Відкрийте браузер за адресою `http://localhost:8000`

Інтерактивна документація (Swagger): Перейдіть до `http://localhost:8000/docs` — тут можна тестувати API та переглядати структуру даних.
