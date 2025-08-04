import logging
import sys
import traceback
import asyncio
import signal
import os
import re
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackContext
from telegram.error import BadRequest, NetworkError
from dotenv import load_dotenv
from pathlib import Path
from alchemy import generate_idea, StyleManager, contains_banned_words
from flask import Flask
from threading import Thread

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    stream=sys.stdout
)
logger = logging.getLogger("AlchemistBot")

# Загрузка .env
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)
TOKEN = os.getenv("TELEGRAM_TOKEN")
YOUR_USER_ID = 910388734  # Замените на ваш ID в Telegram

if not TOKEN:
    logger.critical("❌ Токен не найден! Проверьте .env файл")
    exit(1)

# Flask app для Replit
app_flask = Flask('')

@app_flask.route('/')
def home():
    return "🔮 Алхимик идей работает! /start в Telegram для начала"

def run_flask():
    app_flask.run(host='0.0.0.0', port=8080)

# Функция для создания клавиатуры выбора стиля
def get_style_keyboard():
    keyboard = [
        [StyleManager.STYLES["realism"]["name"]],
        [StyleManager.STYLES["fantasy"]["name"]],
        [StyleManager.STYLES["random"]["name"]]
    ]
    return ReplyKeyboardMarkup(
        keyboard, 
        resize_keyboard=True,
        one_time_keyboard=True
    )

# Клавиатура для возврата к генерации
def get_back_keyboard():
    keyboard = [["Вернуться в лабораторию🔮"]]
    return ReplyKeyboardMarkup(
        keyboard, 
        resize_keyboard=True,
        one_time_keyboard=True
    )

# Обработчики команд
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    logger.info(f"Получена команда /start от {user_id}")
    
    welcome_text = (
        "🔮 *Добро пожаловать в лабораторию творчества\! Я — Алхимик Идей\!*\n\n"
        "✨ *Моя магия:* превращаю случайные понятия в неожиданные концепции "
        "по принципам *латерального мышления*\.\n\n"
        "📌 *Философия творчества:*\n"
        "> _«Кажущееся „безумие“ служит источником творчества тогда, когда кто\-то высказывает мысль, "
        "не вписывающуюся в привычную систему взглядов\.\.\. Но иногда новая сумасшедшая идея оказывается верной»_\n"
        "_― Эдвард де Боно_\n\n"
        "🔧 *Простые шаги к идее:*\n"
        "1\\. Выбери стиль генерации\n"
        "2\\. Пришли 2\\-3 понятия через запятую, например: `кофе, музыка`\n"
        "3\\. Получи уникальную концепцию с описанием и изображением\!\n\n"
        "💫 *Примеры волшебных превращений:*\n"
        "\\ 🌧️ Дождь × 📚 Книги → *Живой зонт\\-читатель*: устройство, рассказывающее истории под шум дождя\n"
        "\\ 🚀 Космос × 👶 Дети → *Ночник\\-вселенная*: проектор, превращающий комнату в звездолёт\n"
        "\\ Кофе × 🎨 Искусство → *Арт\\-капуччино*: бариста рисует портреты гостей на кофейной пенке\n\n"
        "🎯 *Твоя выгода:*\n"
        "\\ 💥 Взламываешь творческие блоки\n"
        "\\ 💡 Находишь идеи для проектов\n"
        "\\ 🧠 Прокачиваешь нестандартное мышление\n\n"
        "ℹ️ Хочешь глубже понять метод? Напиши /theory\n\n"
        "Готов творить? Выбирай стиль:"
    )
    
    await update.message.reply_text(
        welcome_text,
        parse_mode="MarkdownV2",
        reply_markup=get_style_keyboard()
    )

# Команда для объяснения теории латерального мышления
async def theory_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    logger.info(f"Получена команда /theory от {user_id}")
    
    theory_text = (
        "🧠 *Латеральное мышление: Искусство неочевидных решений*\n\n"
        "⚡️ *Что это?*\n"
        "Метод творческого мышления, разработанный психологом *Эдвард де Боно* в 1967 году\. "
        "Его цель — ломать шаблоны и находить прорывные идеи через неочевидные ассоциации\.\n\n"
        
        "💥 *Суть метода:*\n"
        "> _«Кажущееся „безумие“ служит источником творчества тогда, когда кто\-то высказывает мысль, "
        "не вписывающуюся в привычную систему взглядов\. Автор дерзкой идеи почти всегда подвергается жестоким нападкам, "
        "часто вполне заслуженным\. Но иногда новая сумасшедшая идея оказывается верной, "
        "и изменять приходится систему взглядов»_\n"
        "_― Эдвард де Боно_\n\n"
        
        "🛣️ *Метод «Случайный вход»:*\n"
        "1\. Выбираем случайное понятие, например, «яблоко»\n"
        "2\. Ищем неожиданные связи с нашей задачей\n"
        "3\. Развиваем самые абсурдные ассоциации\n"
        "4\. Отбираем перспективные идеи\n\n"
        
        "🤖 *Какую роль я играю?*\n"
        "Я — ваш *нейросетевой провокатор*, а не замена творческому мышлению:\n\n"
        "⚗️ *Моя работа:*\n"
        "• Анализирую миллионы возможных ассоциаций\n"
        "• Сознательно избегаю очевидных связей\n"
        "• Генерирую провокационные сочетания\n"
        "• Служу катализатором вашего творчества\n\n"
        
        "🧩 *Твоя роль:*\n"
        "• Сознательно выбираешь исходные понятия\n"
        "• Интерпретируешь и развиваешь полученные концепции\n"
        "• Отбираешь самые перспективные идеи\n\n"
        
        "💡 *Пример нашего сотрудничества:*\n"
        "Ваш запрос: `кофе, искусство`\n"
        "Моя провокация: Напиток, меняющий вкус в ритме музыки\n"
        "Ваше развитие: Кофейня, где каждый напиток \"звучит\" по\-особенному\n\n"
       
        "📚 *Хочешь глубже?*\n"
        "Прочти книгу Эдварда де Боно [«Искусство думать\. Латеральное мышление как способ решения сложных задач»](https://www.litres.ru/book/edvard-de-bono/iskusstvo-dumat-lateralnoe-myshlenie-kak-sposob-resheniya-s-9370055/?ysclid=mdws7m4si0700591944)"

    )
    
    await update.message.reply_text(
        theory_text,
        parse_mode="MarkdownV2",
        disable_web_page_preview=True,
        reply_markup=get_back_keyboard()  # Кнопка возврата
    )

# Обработка возврата к генерации
async def back_to_generation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    logger.info(f"Пользователь {user_id} запросил возврат к генерации")
    
    # Очищаем состояние пользователя
    if 'style' in context.user_data:
        del context.user_data['style']
    
    text = (
        "🔮 *Возвращаемся в лабораторию творчества\!*\n\n"
        "✨ Выбери стиль генерации и пришли 2-3 понятия через запятую\n\n"
        "Напоминаю процесс:\n"
        "1\\. Выбери стиль генерации\n"
        "2\\. Пришли 2\\-3 понятия $например: `кофе, музыка`$\n"
        "3\\. Получи уникальную концепцию с описанием и изображением\!\n\n"
        "💡 *Примеры:*\n"
        "\\- Кофе × Искусство → Арт\\-капуччино\n"
        "\\- Книги × Дождь → Живой зонт\\-читатель\n\n"
        "Готов творить? Выбирай стиль:"
    )
    
    await update.message.reply_text(
        text,
        parse_mode="MarkdownV2",
        reply_markup=get_style_keyboard()
    )

async def style_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    logger.info(f"Пользователь {user_id} запросил смену стиля")
    
    await update.message.reply_text(
        "🎨 Выбери стиль генерации для следующей идеи:",
        reply_markup=get_style_keyboard()
    )

async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != YOUR_USER_ID:
        await update.message.reply_text("❌ Недостаточно прав! Эта команда только для владельца бота.")
        return

    await update.message.reply_text("🛑 Останавливаю бота...")
    logger.critical(f"Остановка по команде пользователя {user_id}")
    context.application.stop()

async def handle_style_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    selected = update.message.text
    response = ""
    
    if selected == StyleManager.STYLES["realism"]["name"]:
        context.user_data['style'] = "realism"
        response = StyleManager.STYLES["realism"]["response"]
    elif selected == StyleManager.STYLES["fantasy"]["name"]:
        context.user_data['style'] = "fantasy"
        response = StyleManager.STYLES["fantasy"]["response"]
    else:
        context.user_data['style'] = "random"
        response = StyleManager.STYLES["random"]["response"]
    
    logger.info(f"Пользователь {user_id} выбрал стиль: {context.user_data['style']}")
    
    await update.message.reply_text(
        f"{response}\n\nТеперь пришли мне 2-3 понятия через запятую, например:\nкофе, музыка",
        reply_markup=ReplyKeyboardRemove()
    )

# Основной обработчик текстовых сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_input = update.message.text
        user_id = update.effective_user.id
        logger.info(f"Получено сообщение от {user_id}: {user_input}")

        # Пропускаем команды
        if user_input.startswith('/'):
            return

        # Проверка на запрещенные слова В САМОМ НАЧАЛЕ
        if contains_banned_words(user_input):
            await update.message.reply_text("⚠️ Запрос содержит запрещенную тематику")
            # Сброс состояния и предложение начать заново
            if 'style' in context.user_data:
                del context.user_data['style']
            await update.message.reply_text(
                "✨ Хочешь создать новую идею? Выбери стиль генерации:",
                reply_markup=get_style_keyboard()
            )
            return

        if 'style' not in context.user_data:
            await update.message.reply_text(
                "🎨 Сначала выбери стиль генерации:",
                reply_markup=get_style_keyboard()
            )
            return

        concepts = [c.strip() for c in user_input.split(",") if c.strip()]

        if len(concepts) < 2:
            await update.message.reply_text("🧪 Нужно минимум 2 понятия! Разделяй запятыми.")
            return
        if len(concepts) > 3:
            await update.message.reply_text("🧪 Оптимально 2-3 понятия! Для лучшего результата.")
            return

        # Промежуточное сообщение
        processing_msg = await update.message.reply_text("⏳ Ожидайте, генерирую идею...")
        
        await update.message.reply_chat_action(action="typing")
        logger.info(f"Генерация идеи для: {concepts}")

        style = context.user_data['style']
        logger.info(f"Используемый стиль генерации: {style}")

        # Таймаут для генерации идеи (2 минуты)
        try:
            idea = await asyncio.wait_for(
                generate_idea(concepts, style), 
                timeout=120
            )
        except asyncio.TimeoutError:
            await processing_msg.edit_text("⏳ Превышено время генерации. Попробуй другие понятия или попозже")
            # Сброс состояния
            if 'style' in context.user_data:
                del context.user_data['style']
            await update.message.reply_text(
                "✨ Хочешь создать еще одну идею? Выбери стиль генерации:",
                reply_markup=get_style_keyboard()
            )
            return
        except Exception as e:
            logger.error(f"Ошибка генерации идеи: {str(e)}", exc_info=True)
            await processing_msg.edit_text("⚗️ Ошибка генерации. Попробуйте другие понятия")
            # Сброс состояния
            if 'style' in context.user_data:
                del context.user_data['style']
            await update.message.reply_text(
                "✨ Хочешь создать новую идею? Выбери стиль генерации:",
                reply_markup=get_style_keyboard()
            )
            return
        
        # Проверка на запрещенные слова в сгенерированном контенте
        if contains_banned_words(idea) or "⚠️" in idea or "запрещен" in idea.lower():
            await processing_msg.edit_text("🚫 Не удалось сгенерировать идею из-за ограничений контента")
            logger.warning(f"Запрещенный контент в идее: {idea[:100]}...")
            # Сброс состояния и предложение начать заново
            if 'style' in context.user_data:
                del context.user_data['style']
            await update.message.reply_text(
                "✨ Хочешь создать новую идею? Выбери стиль генерации:",
                reply_markup=get_style_keyboard()
            )
            return
        
        try:
            # Обновляем промежуточное сообщение результатом
            await processing_msg.edit_text(idea, parse_mode="HTML")
        except BadRequest as e:
            logger.error(f"Ошибка при отправке HTML: {str(e)}")
            clean_idea = re.sub(r'<[^>]+>', '', idea)
            await processing_msg.edit_text(clean_idea)
        
        # Предложение создать новую идею
        await update.message.reply_text(
            "✨ Хочешь создать еще одну идею? Выбери стиль генерации:",

            reply_markup=get_style_keyboard()
        )
        # Сброс стиля для новой идеи
        if 'style' in context.user_data:
            del context.user_data['style']

    except Exception as e:
        logger.error(f"Ошибка обработки сообщения: {str(e)}", exc_info=True)
        error_text = (
            "⚗️ Алхимический эксперимент провалился! "
            "Попробуй другие понятия или измени стиль генерации /style"
        )
        await update.message.reply_text(error_text)
        # Сброс состояния и предложение начать заново
        if 'style' in context.user_data:
            del context.user_data['style']
        await update.message.reply_text(
            "✨ Хочешь попробовать снова? Выбери стиль генерации:",
            reply_markup=get_style_keyboard()
        )

async def error_handler(update: object, context: CallbackContext):
    logger.error(f"Ошибка: {context.error}", exc_info=True)
    if update and hasattr(update, 'message'):
        try:
            await update.message.reply_text("⚠️ Произошла критическая ошибка")
        except BadRequest as e:
            logger.error(f"Ошибка при отправке сообщения об ошибке: {e}")

def main():
    try:
        logger.info("=" * 50)
        logger.info("🚀 ЗАПУСК БОТА АЛХИМИКА НА REPLIT")
        logger.info(f"Токен: {TOKEN[:5]}...")
        logger.info(f"Владелец: {YOUR_USER_ID}")
        logger.info("=" * 50)

        # Запускаем Flask в отдельном потоке для Replit
        flask_thread = Thread(target=run_flask)
        flask_thread.daemon = True
        flask_thread.start()
        logger.info("🔄 Flask сервер запущен для Replit")

        logger.info("Создаем приложение Telegram...")
        app = Application.builder().token(TOKEN).build()
        logger.info("Регистрируем обработчики...")
        
        # Порядок важен: сначала обработчики сообщений с кнопок, потом команды, потом общий текст
        app.add_handler(MessageHandler(
            filters.Text([
                StyleManager.STYLES["realism"]["name"],
                StyleManager.STYLES["fantasy"]["name"],
                StyleManager.STYLES["random"]["name"]
            ]), 
            handle_style_selection
        ))
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("stop", stop_command))
        app.add_handler(CommandHandler("style", style_command))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        app.add_error_handler(error_handler)
        
        logger.info("Обработчики зарегистрированы")

        # Обработка сигналов для корректного завершения
        def signal_handler(signum, frame):
            logger.info(f"Получен сигнал {signum}, останавливаем бота...")
            app.stop_running()

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # Для Windows (на Replit не нужно, но пусть будет)
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        logger.info("✅ Бот запущен. Ожидание сообщений... (Ctrl+C для остановки)")
        app.add_handler(CommandHandler("theory", theory_command))
        app.run_polling(
            poll_interval=1.0, 
            timeout=10,
            drop_pending_updates=True
        )

    except Exception as e:
        logger.critical(f"КРИТИЧЕСКАЯ ОШИБКА: {e}\n{traceback.format_exc()}")

if __name__ == "__main__":
    main()