from dotenv import load_dotenv
import os
import google.generativeai as genai

# 1. Открываем наш секретный файл
load_dotenv()

# 2. Достаём оттуда ключ
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

print("🔑 Проверяю ключ...")

if GEMINI_API_KEY:
    print("✅ Ключ найден!")
    
    # 3. Даём ключ Gemini
    genai.configure(api_key=GEMINI_API_KEY)
    
    # 4. Создаём "мозг" бота
    model = genai.GenerativeModel('gemini-pro')
    
    print("🔄 Спрашиваю у AI...")
    
    # 5. Задаём вопрос AI
    response = model.generate_content("Привет! Напиши короткое приветствие на русском для моего чат-бота")
    
    print("✅ AI ответил!")
    print("🤖 Ответ AI:", response.text)
    
else:
    print("❌ Ключ не найден! Проверь файл .env")