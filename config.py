# config.py
# Цей файл безпечно комітити в GitHub
# Фактичні ключі будуть у .env

import os
from dotenv import load_dotenv

# Завантажуємо змінні з .env файлу
load_dotenv()

# Налаштування
class Config:
    # === API ключі (беруться з змінних оточення) ===
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    
    # === Налаштування DeepSeek ===
    DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
    DEEPSEEK_MODEL = "deepseek-chat"
    
    # === Налаштування бота ===
    MAX_HISTORY_LENGTH = 10  # Зберігати останні 10 обмінів
    MAX_TOKENS = 2000
    TEMPERATURE = 0.7
    
    # === Системний промпт ===
    SYSTEM_PROMPT = """
    Ти корисний асистент, який розмовляє українською мовою.
    Відповідай чітко, по суті, без зайвої води.
    Якщо не знаєш відповіді - чесно скажи про це.
    Використовуй українську мову для всіх відповідей.
    Будь ласка, уникай загальних фраз на кшталт "як AI модель".
    """
    
    # === Перевірка налаштувань ===
    @classmethod
    def validate(cls):
        """Перевіряє, чи всі ключі налаштовані"""
        errors = []
        
        if not cls.DEEPSEEK_API_KEY:
            errors.append("DEEPSEEK_API_KEY не встановлено")
        if not cls.TELEGRAM_BOT_TOKEN:
            errors.append("TELEGRAM_BOT_TOKEN не встановлено")
        
        if errors:
            raise ValueError(f"Помилка конфігурації: {', '.join(errors)}")
        
        return True