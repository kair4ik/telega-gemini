import telegram
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler
from telegram.ext import filters  # Импортируем модуль filters отдельно
import google.generativeai as genai
import logging
import json
import os
from collections import deque

# --- Конфигурация ---
# Вставьте сюда ваш токен Telegram-бота
TELEGRAM_BOT_TOKEN = api_key = os.getenv('TELEGRAM_BOT_TOKEN')
# Вставьте сюда ваш API-ключ Gemini
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
# --- Конец конфигурации ---

# Настройка логирования
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация Gemini
try:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-2.5-flash-lite')
    logger.info("Gemini API успешно инициализирован.")
except Exception as e:
    logger.error(f"Ошибка при инициализации Gemini API: {e}")

# Хранилище для истории чата (последние 50 сообщений)
chat_histories = {} # Словарь для хранения истории чата для каждого пользователя

async def start(update, context):
    """Обработчик команды /start"""
    user_id = update.effective_user.id
    if user_id not in chat_histories:
        chat_histories[user_id] = model.start_chat(history=[])
    await update.message.reply_text('Привет! Я - бот, который общается с Gemini. Просто напиши мне что-нибудь, и я отвечу.')

async def handle_message(update, context):
    """
    Обработчик всех текстовых сообщений, которые не являются командами.
    Отправляет сообщение пользователя в Gemini и отправляет ответ обратно.
    """
    user_id = update.effective_user.id
    user_message = update.message.text
    logger.info(f"Получено сообщение от пользователя: {user_message}")

    if user_id not in chat_histories:
        chat_histories[user_id] = model.start_chat(history=[])

    try:
        chat_session = chat_histories[user_id]
        response = await chat_session.send_message_async(user_message)
        gemini_response = response.text.strip()
        logger.info(f"Gemini response: {gemini_response}")
        await update.message.reply_text(gemini_response)
    except Exception as e:
        logger.error(f"Ошибка при работе с Gemini API: {e}")
        await update.message.reply_text(f"Произошла ошибка при обработке вашего сообщения: {e}")

def main():
    """Основная функция для запуска бота"""
    application = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", start))

    # Добавляем обработчик для всех остальных текстовых сообщений (не команд)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    async def error_handler(update, context):
        """Log the error and send a telegram message to notify the user."""
        logger.error(f"Update {update} caused error {context.error}")
        if update and update.effective_message:
            await update.effective_message.reply_text(
                f"Произошла ошибка: {context.error}. Пожалуйста, попробуйте еще раз."
            )

    application.add_error_handler(error_handler)

    # Запускаем бота
    application.run_polling()
    logger.info("Бот запущен и готов общаться с Gemini!")


if __name__ == '__main__':
    main()
