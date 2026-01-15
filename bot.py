# bot.py
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import aiohttp
import json

# Імпортуємо конфігурацію
from config import Config

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Перевіряємо конфігурацію
try:
    Config.validate()
    logger.info("✅ Конфігурація валідна")
except ValueError as e:
    logger.error(f"❌ {e}")
    exit(1)

# ========== DEEPSEEK API ==========
async def get_deepseek_response(user_message: str, chat_history: list = None) -> str:
    """Отримати відповідь від DeepSeek"""
    headers = {
        "Authorization": f"Bearer {Config.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    messages = [{"role": "system", "content": Config.SYSTEM_PROMPT}]
    
    # Додаємо історію, якщо є
    if chat_history:
        messages.extend(chat_history[-(Config.MAX_HISTORY_LENGTH * 2):])
    
    # Додаємо поточне повідомлення
    messages.append({"role": "user", "content": user_message})
    
    data = {
        "model": Config.DEEPSEEK_MODEL,
        "messages": messages,
        "max_tokens": Config.MAX_TOKENS,
        "temperature": Config.TEMPERATURE,
        "stream": False
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                Config.DEEPSEEK_API_URL,
                headers=headers,
                json=data,
                timeout=30
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    return result["choices"][0]["message"]["content"]
                else:
                    error_text = await response.text()
                    logger.error(f"DeepSeek API error: {response.status}, {error_text}")
                    return "Вибачте, сталася помилка. Спробуйте пізніше."
                    
    except Exception as e:
        logger.error(f"Error calling DeepSeek: {e}")
        return "Помилка з'єднання з AI. Спробуйте ще раз."

# ========== TELEGRAM HANDLERS ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /start"""
    welcome_text = (
        "👋 Вітаю! Я AI-асистент на базі DeepSeek.\n\n"
        "✨ Можу допомогти з:\n"
        "• Відповідями на питання\n"
        "• Текстами та ідеями\n"
        "• Аналізом інформації\n\n"
        "Просто напишіть повідомлення!\n\n"
        "ℹ️ Команда /help - довідка"
    )
    await update.message.reply_text(welcome_text)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник команди /help"""
    help_text = (
        "🆘 Довідка:\n\n"
        "Просто напишіть будь-яке повідомлення, і я відповім.\n\n"
        "📋 Команди:\n"
        "/start - Початок роботи\n"
        "/help - Ця довідка\n"
        "/clear - Очистити історію розмови\n"
        "/stats - Показати статистику\n\n"
        "💾 Бот зберігає контекст останніх повідомлень."
    )
    await update.message.reply_text(help_text)

async def clear_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Очистити історію розмови"""
    if "chat_history" in context.chat_data:
        context.chat_data["chat_history"] = []
    await update.message.reply_text("✅ Історію розмови очищено!")

async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показати статистику"""
    history_length = len(context.chat_data.get("chat_history", [])) // 2
    stats_text = (
        f"📊 Статистика розмови:\n\n"
        f"• Повідомлень в історії: {history_length}\n"
        f"• Макс. історія: {Config.MAX_HISTORY_LENGTH} обмінів\n"
        f"• Модель: {Config.DEEPSEEK_MODEL}\n"
        f"• ID чату: {update.effective_chat.id}"
    )
    await update.message.reply_text(stats_text)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробляє всі текстові повідомлення"""
    user_message = update.message.text
    
    # Логуємо (без особистих даних)
    logger.info(f"Message from {update.effective_user.id}: {user_message[:50]}...")
    
    # Показуємо "печатає..."
    await update.message.chat.send_action(action="typing")
    
    # Отримуємо або створюємо історію розмови
    if "chat_history" not in context.chat_data:
        context.chat_data["chat_history"] = []
    
    # Отримуємо відповідь від DeepSeek
    response = await get_deepseek_response(
        user_message,
        context.chat_data["chat_history"]
    )
    
    # Оновлюємо історію
    context.chat_data["chat_history"].extend([
        {"role": "user", "content": user_message},
        {"role": "assistant", "content": response}
    ])
    
    # Обмежуємо історію
    max_items = Config.MAX_HISTORY_LENGTH * 2
    if len(context.chat_data["chat_history"]) > max_items:
        context.chat_data["chat_history"] = context.chat_data["chat_history"][-max_items:]
    
    # Надсилаємо відповідь
    await update.message.reply_text(response)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробник помилок"""
    logger.error(f"Error: {context.error}")
    if update and update.message:
        await update.message.reply_text("❌ Сталася помилка. Спробуйте пізніше або /start")

# ========== ЗАПУСК БОТА ==========
def main():
    """Запуск бота"""
    # Створюємо додаток
    application = Application.builder().token(Config.TELEGRAM_BOT_TOKEN).build()
    
    # Додаємо обробники команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("clear", clear_history))
    application.add_handler(CommandHandler("stats", show_stats))
    
    # Додаємо обробник текстових повідомлень
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        handle_message
    ))
    
    # Додаємо обробник помилок
    application.add_error_handler(error_handler)
    
    # Запускаємо бота
    logger.info("🤖 Бот запущено...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()