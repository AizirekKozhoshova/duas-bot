import os
import logging
import random
import pytz
from datetime import datetime, time as datetime_time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, 
    CommandHandler, 
    CallbackQueryHandler, 
    ContextTypes,
    MessageHandler,
    filters,
    JobQueue
)

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Получаем токен из переменных окружения
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

if not TOKEN:
    logger.error("Токен не найден! Установите переменную TELEGRAM_BOT_TOKEN в Secrets")
    # Для локального теста (НЕ ДЛЯ ПРОДАКШЕНА!)
    # TOKEN = "ВАШ_ТОКЕН_ЗДЕСЬ"

# Часовой пояс Кыргызстана (Бишкек)
KYRGYZSTAN_TZ = pytz.timezone('Asia/Bishkek')  # GMT+6

# База данных дуа
DUAS_DATABASE = {
    "утро": [
        {
            "id": "morning_1",
            "arabic": "اللَّهُمَّ بِكَ أَصْبَحْنَا، وَبِكَ أَمْسَيْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ النُّشُورُ",
            "translation": "О Аллах, с Тобой мы встретили утро и с Тобой встретим вечер, Тобой мы живы и Тобой умрем, и к Тебе воскресение.",
            "source": "Ат-Тирмизи, 3391",
            "transliteration": "Аллахумма би-кя асбахна, ва би-кя амсайна, ва би-кя няхья, ва би-кя намуту, ва иляйкя-н-нушур",
            "time_recommendation": "После утреннего намаза (Фаджр)"
        }
    ],
    "вечер": [
        {
            "id": "evening_1",
            "arabic": "اللَّهُمَّ بِكَ أَمْسَيْنَا، وَبِكَ أَصْبَحْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ الْمَصِيرُ",
            "translation": "О Аллах, с Тобой мы дожили до вечера и с Тобой доживем до утра, Тобой мы живы и Тобой умрем, и к Тебе возвращение.",
            "source": "Ат-Тирмизи, 3391",
            "transliteration": "Аллахумма би-кя амсайна, ва би-кя асбахна, ва би-кя няхья, ва би-кя намуту, ва иляйкя-ль-масир",
            "time_recommendation": "После вечернего намаза (Магриб)"
        }
    ],
    "еда": [
        {
            "id": "food_1",
            "arabic": "بِسْمِ اللَّهِ",
            "translation": "С именем Аллаха.",
            "source": "Ат-Тирмизи, 1859",
            "transliteration": "Бисмилля",
            "time_recommendation": "Перед каждым приемом пищи"
        }
    ],
    "сон": [
        {
            "id": "sleep_1",
            "arabic": "بِاسْمِكَ رَبِّي وَضَعْتُ جَنْبِي، وَبِكَ أَرْفَعُهُ، إِنْ أَمْسَكْتَ نَفْسِي فَارْحَمْهَا، وَإِنْ أَرْسَلْتَهَا فَاحْفَظْهَا بِمَا تَحْفَظُ بِهِ عِبَادَكَ الصَّالِحِينَ",
            "translation": "С именем Твоим, Господи, я улегся на бок и с именем Твоим я поднимусь. Если Ты заберешь мою душу, то помилуй ее, а если отпустишь, то защити ее тем, чем защищаешь Своих праведных рабов.",
            "source": "Аль-Бухари, 6320",
            "transliteration": "Би-сми-кя, Рабби, вада'ту джанби, ва би-кя арфа'уху. Ин амсакта нафси фархамха, ва ин арсальтаха фа-хфазха би-ма тахфазу бихи 'ибада-кя ас-салихин",
            "time_recommendation": "Перед сном"
        }
    ]
}

# Хранилище пользовательских настроек
user_preferences = {}

# ========== КЛАВИАТУРЫ ==========
def get_main_keyboard():
    """Главное меню"""
    keyboard = [
        [
            InlineKeyboardButton("🌅 Сейчас утро", callback_data="send_morning_now"),
            InlineKeyboardButton("🌇 Сейчас вечер", callback_data="send_evening_now")
        ],
        [
            InlineKeyboardButton("🍽️ Перед едой", callback_data="send_food_now"),
            InlineKeyboardButton("😴 Перед сном", callback_data="send_sleep_now")
        ],
        [
            InlineKeyboardButton("📖 Случайная дуа", callback_data="random_dua"),
            InlineKeyboardButton("⏰ Мои напоминания", callback_data="my_reminders")
        ],
        [
            InlineKeyboardButton("⚙️ Настройки", callback_data="settings"),
            InlineKeyboardButton("❓ Помощь", callback_data="help")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# ========== ФУНКЦИИ ДЛЯ ОТПРАВКИ ДУА ==========
def get_kyrgyzstan_time():
    """Получить текущее время в Кыргызстане"""
    return datetime.now(KYRGYZSTAN_TZ)

async def send_dua_by_category(context: ContextTypes.DEFAULT_TYPE, category: str, is_scheduled: bool = False):
    """Отправить дуа по категории"""
    job = context.job
    user_id = job.chat_id if hasattr(job, 'chat_id') else context._chat_id
    
    duas = DUAS_DATABASE.get(category, [])
    if not duas:
        return
    
    dua = random.choice(duas)
    
    category_titles = {
        "утро": "🌅 УТРЕННЯЯ ДУА",
        "вечер": "🌇 ВЕЧЕРНЯЯ ДУА",
        "еда": "🍽️ ДУА ПЕРЕД ЕДОЙ",
        "сон": "😴 ДУА ПЕРЕД СНОМ"
    }
    
    title = category_titles.get(category, "ДУА")
    
    if is_scheduled:
        prefix = f"*{title} (Напоминание)*\n"
    else:
        prefix = f"*{title}*\n"
    
    text = f"""
{prefix}
*Время в Кыргызстане:* {get_kyrgyzstan_time().strftime('%H:%M')}

{dua['arabic']}

*Транслитерация:*
`{dua['transliteration']}`

*Перевод:*
{dua['translation']}

*Источник:* {dua['source']}
*Когда читать:* {dua['time_recommendation']}

{'🤲 *Это автоматическое напоминание!*' if is_scheduled else '🤲 *Бисмиллях, начните с имени Аллаха!*'}
"""
    
    try:
        await context.bot.send_message(
            chat_id=user_id,
            text=text,
            parse_mode='Markdown',
            reply_markup=get_main_keyboard()
        )
        logger.info(f"Отправлена дуа '{category}' пользователю {user_id} (scheduled: {is_scheduled})")
    except Exception as e:
        logger.error(f"Ошибка отправки дуа: {e}")

# ========== НАПОМИНАНИЯ ПО РАСПИСАНИЮ ==========
async def scheduled_morning(context: ContextTypes.DEFAULT_TYPE):
    """Утреннее напоминание по расписанию"""
    await send_dua_by_category(context, "утро", is_scheduled=True)

async def scheduled_evening(context: ContextTypes.DEFAULT_TYPE):
    """Вечернее напоминание по расписанию"""
    await send_dua_by_category(context, "вечер", is_scheduled=True)

async def scheduled_food(context: ContextTypes.DEFAULT_TYPE):
    """Напоминание перед едой"""
    await send_dua_by_category(context, "еда", is_scheduled=True)

async def scheduled_sleep(context: ContextTypes.DEFAULT_TYPE):
    """Напоминание перед сном"""
    await send_dua_by_category(context, "сон", is_scheduled=True)

# ========== КОМАНДЫ ПО ЗАПРОСУ ==========
async def send_morning_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправить утреннюю дуа по запросу"""
    query = update.callback_query
    if query:
        await query.answer()
        user_id = query.from_user.id
    else:
        user_id = update.effective_user.id
    
    # Используем context для отправки
    context._chat_id = user_id
    await send_dua_by_category(context, "утро", is_scheduled=False)

async def send_evening_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправить вечернюю дуа по запросу"""
    query = update.callback_query
    if query:
        await query.answer()
        user_id = query.from_user.id
    else:
        user_id = update.effective_user.id
    
    context._chat_id = user_id
    await send_dua_by_category(context, "вечер", is_scheduled=False)

async def send_food_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправить дуа перед едой по запросу"""
    query = update.callback_query
    if query:
        await query.answer()
        user_id = query.from_user.id
    else:
        user_id = update.effective_user.id
    
    context._chat_id = user_id
    await send_dua_by_category(context, "еда", is_scheduled=False)

async def send_sleep_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправить дуа перед сном по запросу"""
    query = update.callback_query
    if query:
        await query.answer()
        user_id = query.from_user.id
    else:
        user_id = update.effective_user.id
    
    context._chat_id = user_id
    await send_dua_by_category(context, "сон", is_scheduled=False)

# ========== ОСНОВНЫЕ КОМАНДЫ ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    user = update.effective_user
    user_id = user.id
    
    # Регистрируем пользователя
    if user_id not in user_preferences:
        user_preferences[user_id] = {
            "name": user.first_name,
            "reminders": True,
            "joined": datetime.now().isoformat()
        }
        
        # Настраиваем автоматические напоминания
        if context.application:
            setup_automatic_reminders(context.application, user_id)
    
    text = f"""
🤲 *Ассаламу алейкум, {user.first_name}!*

Добро пожаловать в *DuasEverydayBot* 📿

*Я умею:*
✅ Отправлять дуа **по вашему запросу** (кнопки ниже)
✅ Присылать **автоматические напоминания** в нужное время
✅ Работать по времени **Кыргызстана** (GMT+6)

*Текущее время в КР:* {get_kyrgyzstan_time().strftime('%H:%M')}

*Выберите действие:*
"""
    
    await update.message.reply_text(
        text,
        reply_markup=get_main_keyboard(),
        parse_mode='Markdown'
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    text = """
*📚 ПОМОЩЬ ПО КОМАНДАМ*

*Основные команды:*
/start - Главное меню
/help - Эта справка
/morning - Утренняя дуа сейчас
/evening - Вечерняя дуа сейчас
/food - Дуа перед едой
/sleep - Дуа перед сном
/random - Случайная дуа
/time - Текущее время в Кыргызстане

*Или используйте кнопки в меню!*

*🕐 Автоматические напоминания:*
Бот сам отправляет дуа в:
• 6:00 - Утренняя дуа
• 13:00 - Перед обедом  
• 18:00 - Вечерняя дуа
• 22:00 - Перед сном

*Бот работает 24/7 в облаке!*
"""
    
    await update.message.reply_text(text, parse_mode='Markdown')

async def random_dua_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Случайная дуа"""
    all_duas = []
    for category, duas in DUAS_DATABASE.items():
        for dua in duas:
            dua["category"] = category
            all_duas.append(dua)
    
    if all_duas:
        dua = random.choice(all_duas)
        
        category_names = {
            "утро": "🌅 Утренняя дуа",
            "вечер": "🌇 Вечерняя дуа", 
            "еда": "🍽️ Дуа о еде",
            "сон": "😴 Дуа перед сном"
        }
        
        text = f"""
*{category_names.get(dua['category'], 'Дуа')}*

{dua['arabic']}

*Транслитерация:*
`{dua['transliteration']}`

*Перевод:*
{dua['translation']}

*Источник:* {dua['source']}
*Когда читать:* {dua['time_recommendation']}
"""
        
        await update.message.reply_text(
            text,
            parse_mode='Markdown',
            reply_markup=get_main_keyboard()
        )

async def time_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Текущее время в Кыргызстане"""
    current_time = get_kyrgyzstan_time()
    
    text = f"""
*🕒 ВРЕМЯ В КЫРГЫЗСТАНЕ*

*Текущее время:* {current_time.strftime('%H:%M:%S')}
*Дата:* {current_time.strftime('%d.%m.%Y')}
*Часовой пояс:* GMT+6 (Asia/Bishkek)

*Расписание напоминаний:*
• 6:00 - 🌅 Утренняя дуа
• 13:00 - 🍽️ Перед обедом
• 18:00 - 🌇 Вечерняя дуа  
• 22:00 - 😴 Перед сном

*Следующее напоминание через:* {get_next_reminder(current_time)}
"""
    
    await update.message.reply_text(text, parse_mode='Markdown')

def get_next_reminder(current_time):
    """Вычислить до следующего напоминания"""
    hour = current_time.hour
    
    if hour < 6:
        return f"{6-hour} час(а)"
    elif hour < 13:
        return f"{13-hour} час(а)"
    elif hour < 18:
        return f"{18-hour} час(а)"
    elif hour < 22:
        return f"{22-hour} час(а)"
    else:
        return f"{30-hour} час(а)"  # До следующего утра

# ========== НАСТРОЙКА АВТОМАТИЧЕСКИХ НАПОМИНАНИЙ ==========
def setup_automatic_reminders(application: Application, user_id: int):
    """Настроить автоматические напоминания для пользователя"""
    job_queue = application.job_queue
    
    # Утреннее - 6:00
    job_queue.run_daily(
        scheduled_morning,
        time=datetime_time(hour=6, minute=0, tzinfo=KYRGYZSTAN_TZ),
        days=tuple(range(7)),
        chat_id=user_id,
        name=f"auto_morning_{user_id}"
    )
    
    # Перед обедом - 13:00
    job_queue.run_daily(
        scheduled_food,
        time=datetime_time(hour=13, minute=0, tzinfo=KYRGYZSTAN_TZ),
        days=tuple(range(7)),
        chat_id=user_id,
        name=f"auto_food_{user_id}"
    )
    
    # Вечернее - 18:00
    job_queue.run_daily(
        scheduled_evening,
        time=datetime_time(hour=18, minute=0, tzinfo=KYRGYZSTAN_TZ),
        days=tuple(range(7)),
        chat_id=user_id,
        name=f"auto_evening_{user_id}"
    )
    
    # Перед сном - 22:00
    job_queue.run_daily(
        scheduled_sleep,
        time=datetime_time(hour=22, minute=0, tzinfo=KYRGYZSTAN_TZ),
        days=tuple(range(7)),
        chat_id=user_id,
        name=f"auto_sleep_{user_id}"
    )
    
    logger.info(f"Настроены автоматические напоминания для пользователя {user_id}")

# ========== ТЕКСТОВЫЕ КОМАНДЫ ==========
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка текстовых команд"""
    text = update.message.text.lower()
    
    if text in ['утро', 'утренняя', 'morning']:
        await send_morning_now(update, context)
    elif text in ['вечер', 'вечерняя', 'evening']:
        await send_evening_now(update, context)
    elif text in ['еда', 'обед', 'food']:
        await send_food_now(update, context)
    elif text in ['сон', 'спать', 'sleep']:
        await send_sleep_now(update, context)
    elif text in ['случайная', 'random']:
        await random_dua_command(update, context)
    elif text in ['время', 'time']:
        await time_command(update, context)
    else:
        await update.message.reply_text(
            "Используйте кнопки меню или команды:\n"
            "/start - меню\n"
            "/help - помощь",
            reply_markup=get_main_keyboard()
        )

# ========== ОБРАБОТЧИК КНОПОК ==========
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка нажатий кнопок"""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "send_morning_now":
        await send_morning_now(update, context)
    elif data == "send_evening_now":
        await send_evening_now(update, context)
    elif data == "send_food_now":
        await send_food_now(update, context)
    elif data == "send_sleep_now":
        await send_sleep_now(update, context)
    elif data == "random_dua":
        # Создаем фейковое сообщение для обработки
        update.message = type('obj', (object,), {
            'reply_text': lambda text, **kwargs: query.edit_message_text(text, **kwargs)
        })()
        await random_dua_command(update, context)
    elif data == "help":
        await help_command(update, context)
    else:
        await query.edit_message_text(
            "Используйте кнопки ниже:",
            reply_markup=get_main_keyboard()
        )

# ========== ОСНОВНАЯ ФУНКЦИЯ ==========
def main():
    """Запуск бота в Replit"""
    if not TOKEN:
        print("❌ ОШИБКА: Токен не найден!")
        print("В Replit: Добавьте в Secrets переменную TELEGRAM_BOT_TOKEN")
        return
    
    print("=" * 70)
    print("🤲 ЗАПУСК DuasEverydayBot - ГИБРИДНЫЙ РЕЖИМ")
    print(f"📍 Часовой пояс: Кыргызстан (GMT+6)")
    print(f"🕒 Текущее время: {datetime.now(KYRGYZSTAN_TZ).strftime('%H:%M:%S')}")
    print("=" * 70)
    
    # Создаем приложение
    application = Application.builder().token(TOKEN).build()
    
    # Регистрируем команды
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("morning", send_morning_now))
    application.add_handler(CommandHandler("evening", send_evening_now))
    application.add_handler(CommandHandler("food", send_food_now))
    application.add_handler(CommandHandler("sleep", send_sleep_now))
    application.add_handler(CommandHandler("random", random_dua_command))
    application.add_handler(CommandHandler("time", time_command))
    
    # Обработчики кнопок
    application.add_handler(CallbackQueryHandler(button_handler))
    
    # Обработчик текстовых сообщений
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND, 
        handle_text
    ))
    
    # Запускаем бота
    print("✅ Бот запущен в гибридном режиме!")
    print("📱 Telegram: @DuasEverydayBot")
    print("🎯 Режимы работы:")
    print("   1. По запросу - кнопки / команды")
    print("   2. Автонапоминания - по расписанию")
    print("⏰ Расписание автонапоминаний:")
    print("   🌅 6:00 - Утренняя дуа")
    print("   🍽️ 13:00 - Перед обедом")
    print("   🌇 18:00 - Вечерняя дуа")
    print("   😴 22:00 - Перед сном")
    print("=" * 70)
    
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()