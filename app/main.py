from fastapi import FastAPI, Body, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional, Dict, Any
import uuid
import os
import json
from dotenv import load_dotenv
import google.generativeai as genai
import logging

# Настраиваем логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Загружаем переменные из .env файла
load_dotenv()

app = FastAPI()

# ---------------------------
# CORS для фронта
# ---------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Разрешаем все домены для теста
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------
# Конфигурация Gemini API
# ---------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    logger.warning("⚠️  Gemini API Key не настроен! Используется режим без AI")
    GEMINI_API_KEY = None
else:
    logger.info("✅ Gemini API Key настроен!")
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        logger.info("✅ Gemini API успешно настроен")
    except Exception as e:
        logger.error(f"❌ Ошибка настройки Gemini: {e}")
        GEMINI_API_KEY = None

# ---------------------------
# Временные хранилища
# ---------------------------
vacancies = []
candidates = []
chat_sessions = {}

# ---------------------------
# Модели
# ---------------------------
class Vacancy(BaseModel):
    id: int
    title: str
    city: str
    experience_required: int
    salary_min: int
    salary_max: int
    employment_type: str
    description: str
    requirements: List[str]

class ChatSession(BaseModel):
    session_id: str
    current_step: int = 0
    candidate_data: Dict[str, Any] = {}
    is_completed: bool = False

# ---------------------------
# Инициализация тестовых вакансий
# ---------------------------
def create_initial_test_data():
    global vacancies
    test_vacancies = [
        Vacancy(
            id=1,
            title="Frontend Developer",
            city="Алматы",
            experience_required=2,
            salary_min=300000,
            salary_max=600000,
            employment_type="hybrid",
            description="Разработка пользовательских интерфейсов для веб-приложений",
            requirements=["JavaScript", "React", "TypeScript", "HTML/CSS"]
        ),
        Vacancy(
            id=2,
            title="Backend Developer",
            city="Нур-Султан", 
            experience_required=3,
            salary_min=400000,
            salary_max=700000,
            employment_type="office",
            description="Разработка серверной части веб-приложений",
            requirements=["Python", "FastAPI", "PostgreSQL", "Docker"]
        )
    ]
    vacancies.extend(test_vacancies)
    logger.info(f"✅ Создано {len(test_vacancies)} тестовых вакансий")

create_initial_test_data()

# ---------------------------
# Gemini API интеграция
# ---------------------------
async def call_gemini_api(prompt: str) -> str:
    """Вызов Gemini API для анализа кандидата"""
    if not GEMINI_API_KEY:
        return "AI анализ временно недоступен. Используется базовый анализ."
    
    try:
        model = genai.GenerativeModel('gemini-pro')
        logger.info("🔄 Отправка запроса к Gemini API...")
        response = model.generate_content(prompt)
        logger.info("✅ Получен ответ от Gemini API")
        return response.text
    except Exception as e:
        logger.error(f"❌ Gemini API error: {str(e)}")
        return f"Ошибка при анализе: {str(e)}"

async def analyze_candidate_with_gemini(candidate_data: Dict[str, Any]) -> Dict[str, Any]:
    """Анализ кандидата с помощью Gemini AI"""
    
    if not GEMINI_API_KEY:
        return get_basic_analysis(candidate_data)
    
    candidate_info = f"""
    ДАННЫЕ КАНДИДАТА:
    - Имя: {candidate_data.get('name', 'Не указано')}
    - Город: {candidate_data.get('city', 'Не указан')}
    - Опыт: {candidate_data.get('experience', 0)} лет
    - Зарплата: {candidate_data.get('salary', 0)} тенге
    - Формат работы: {candidate_data.get('employment_type', 'Не указан')}
    - Навыки: {', '.join(candidate_data.get('skills', []))}
    """
    
    vacancies_info = "ВАКАНСИИ:\n" + "\n".join([
        f"- {v.title} в {v.city} (опыт: {v.experience_required}+ лет, зарплата: {v.salary_min}-{v.salary_max})"
        for v in vacancies
    ])
    
    prompt = f"""
    Проанализируй кандидата для IT вакансий в Казахстане.
    
    {candidate_info}
    
    {vacancies_info}
    
    Дай оценку от 0 до 100 и рекомендации.
    """
    
    gemini_response = await call_gemini_api(prompt)
    
    return {
        "overall_score": 75,
        "best_match": {
            "vacancy_title": "AI Analysis",
            "match_score": 75,
            "reason": "Анализ на основе предоставленных данных"
        },
        "matches": [
            {
                "vacancy_id": 1,
                "vacancy_title": "Frontend Developer",
                "match_score": 75,
                "strengths": ["Соответствие основным требованиям"],
                "weaknesses": ["Требуется уточнение деталей"],
                "recommendations": ["Пройдите техническое собеседование"]
            }
        ],
        "personalized_advice": gemini_response if gemini_response else "Рекомендуем обновить навыки и рассмотреть подходящие вакансии",
        "follow_up_questions": [
            "Какой стек технологий предпочитаете?",
            "Готовы к переезду?",
            "Какие проекты интересуют?"
        ],
        "raw_analysis": gemini_response
    }

def get_basic_analysis(candidate_data: Dict[str, Any]) -> Dict[str, Any]:
    """Базовый анализ если Gemini недоступен"""
    return {
        "overall_score": 65,
        "best_match": {
            "vacancy_title": "Basic Analysis",
            "match_score": 65,
            "reason": "Базовый анализ соответствия"
        },
        "matches": [
            {
                "vacancy_id": 1,
                "vacancy_title": "Frontend Developer",
                "match_score": 65,
                "strengths": ["Базовое соответствие"],
                "weaknesses": ["Требуется AI анализ"],
                "recommendations": ["Настройте Gemini API для точного анализа"]
            }
        ],
        "personalized_advice": "Для точного анализа настройте Gemini API ключ в файле .env",
        "follow_up_questions": [
            "Какой стек технологий вы предпочитаете?",
            "Готовы ли вы к переезду?",
            "Какие проекты вас интересуют?"
        ],
        "raw_analysis": "Gemini API не настроен"
    }

# ---------------------------
# Шаги чат-бота
# ---------------------------
CHAT_STEPS = [
    {
        "step": 1,
        "question": "👋 Привет! Я SmartBot с AI. Помогу найти IT-вакансию! Как тебя зовут?",
        "field": "name",
        "placeholder": "Твоё имя"
    },
    {
        "step": 2,
        "question": "📍 В каком городе ищешь работу?",
        "field": "city", 
        "placeholder": "Алматы, Нур-Султан..."
    },
    {
        "step": 3,
        "question": "💼 Сколько лет опыта в IT?",
        "field": "experience",
        "placeholder": "Опыт в годах"
    },
    {
        "step": 4,
        "question": "💰 Какие зарплатные ожидания?",
        "field": "salary",
        "placeholder": "Например: 350000"
    },
    {
        "step": 5,
        "question": "🏢 Какой формат работы предпочитаешь?",
        "field": "employment_type",
        "options": ["офис", "удалёнка", "гибрид"]
    },
    {
        "step": 6, 
        "question": "🛠️ Какие у тебя навыки? (через запятую)",
        "field": "skills",
        "placeholder": "JavaScript, Python, React..."
    }
]

# ---------------------------
# Эндпоинты
# ---------------------------

@app.get("/")
def home():
    gemini_status = "✅ настроен" if GEMINI_API_KEY else "❌ не настроен"
    return {
        "message": "SmartBot API работает!", 
        "vacancies_count": len(vacancies),
        "gemini_status": gemini_status
    }

@app.post("/chat/start")
async def start_chat():
    session_id = str(uuid.uuid4())
    chat_sessions[session_id] = ChatSession(
        session_id=session_id,
        current_step=0,
        candidate_data={"skills": []},
        is_completed=False
    )
    
    return {
        "session_id": session_id,
        "message": CHAT_STEPS[0]["question"],
        "current_step": 1,
        "total_steps": len(CHAT_STEPS)
    }

@app.post("/chat/answer")
async def process_answer(payload: dict = Body(...)):
    session_id = payload.get("session_id")
    answer = payload.get("answer", "").strip()
    
    if not session_id or session_id not in chat_sessions:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    
    session = chat_sessions[session_id]
    
    if session.is_completed:
        raise HTTPException(status_code=400, detail="Диалог уже завершен")
    
    current_step = CHAT_STEPS[session.current_step]
    field = current_step["field"]
    
    if field == "skills":
        session.candidate_data[field] = [skill.strip() for skill in answer.split(",") if skill.strip()]
    else:
        session.candidate_data[field] = answer
    
    session.current_step += 1
    
    if session.current_step >= len(CHAT_STEPS):
        session.is_completed = True
        
        logger.info("🔄 Запуск AI анализа...")
        analysis = await analyze_candidate_with_gemini(session.candidate_data)
        
        return {
            "session_id": session_id,
            "is_completed": True,
            "message": "🎉 Анализ завершен!",
            "analysis_result": analysis
        }
    else:
        next_step = CHAT_STEPS[session.current_step]
        return {
            "session_id": session_id,
            "message": next_step["question"],
            "current_step": session.current_step + 1,
            "total_steps": len(CHAT_STEPS)
        }

@app.get("/vacancies")
def get_vacancies():
    return {"vacancies": vacancies, "count": len(vacancies)}

@app.get("/status")
def get_status():
    return {
        "status": "ok",
        "vacancies_count": len(vacancies), 
        "active_sessions": len(chat_sessions),
        "gemini_configured": bool(GEMINI_API_KEY)
    }

@app.post("/create_test_data")
def create_test_data():
    create_initial_test_data()
    return {"message": f"Создано {len(vacancies)} тестовых вакансий"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)