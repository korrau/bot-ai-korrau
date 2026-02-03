# bot.py
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import httpx

# Загрузка переменных окружения
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

BOT_NAME = "MyAIBot"
AI_MODEL = "gpt-3.5-turbo"
TEMPERATURE = 0.7

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    await update.message.reply_text(
        f"👋 Привет! Я {BOT_NAME}, твой AI помощник.\n\n"
        "Задавай мне вопросы и я помогу! 🤖\n"
        "/help - получить справку"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    await update.message.reply_text(
        "📚 Чем я могу помочь:\n\n"
        "• Ответить на вопросы\n"
        "• Помочь с информацией\n"
        "• Обсудить разные темы\n"
        "• Помочь с учебой или работой\n\n"
        "Просто напиши свой вопрос! 💬"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка сообщений"""
    user_message = update.message.text
    user_id = update.effective_user.id
    
    # Показать "печатает..."
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action="typing"
    )
    
    try:
        # Запрос к OpenAI API
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": AI_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a helpful and informative AI assistant."
                        },
                        {
                            "role": "user",
                            "content": user_message
                        }
                    ],
                    "temperature": TEMPERATURE,
                    "max_tokens": 2000
                }
            )
        
        data = response.json()
        
        if 'choices' in data and len(data['choices']) > 0:
            ai_response = data['choices'][0]['message']['content']
            
            # Отправить ответ частями если он очень длинный
            if len(ai_response) > 4096:
                for i in range(0, len(ai_response), 4096):
                    await update.message.reply_text(ai_response[i:i+4096])
            else:
                await update.message.reply_text(ai_response)
        else:
            await update.message.reply_text(
                "❌ Не получилось получить ответ. Попробуй еще раз."
            )
    
    except httpx.TimeoutException:
        await update.message.reply_text(
            "⏱️ Время ожидания истекло. OpenAI не ответил вовремя. Попробуй позже."
        )
    except Exception as e:
        print(f"Ошибка: {str(e)}")
        await update.message.reply_text(
            f"❌ Ошибка: {str(e)}\n\n"
            "Проверь:\n"
            "• API ключ введен правильно?\n"
            "• На счете есть деньги?\n"
            "• Интернет работает?"
        )

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик ошибок"""
    print(f'Update {update} вызвал ошибку {context.error}')

def main():
    """Запуск бота"""
    
    # Проверка токенов
    if not TELEGRAM_TOKEN or not OPENAI_API_KEY:
        raise ValueError(
            "❌ Ошибка: установи переменные окружения:\n"
            "TELEGRAM_TOKEN и OPENAI_API_KEY"
        )
    
    # Создание приложения
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Добавление обработчиков команд
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    
    # Обработчик сообщений
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    # Обработчик ошибок
    app.add_error_handler(error_handler)
    
    # Запуск
    print(f"✅ {BOT_NAME} запущен и готов к работе!")
    print("Нажми Ctrl+C чтобы остановить")
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()