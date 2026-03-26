import logging
import os
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.helpers import escape_markdown

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)

# Состояния анкеты
(STATE_START, STATE_PROPERTY_TYPE, STATE_NEW_SECONDARY, STATE_BUDGET,
 STATE_ROOMS, STATE_AREA, STATE_DETAILS, STATE_DISTRICT, STATE_MICRODISTRICT,
 STATE_AMENITIES, STATE_SEARCHING, STATE_FAVORITES) = range(12)

# Клавиатуры
def property_type_keyboard():
    return ReplyKeyboardMarkup([
        ["🏠 Покупка дома", "🏢 Покупка квартиры"],
        ["🏡 Аренда дома", "🏠 Аренда квартиры"],
        ["🏪 Аренда помещения", "🏬 Покупка помещения"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def new_secondary_keyboard():
    return ReplyKeyboardMarkup([
        ["🏗 Новостройка (первичка)", "🏘 Вторичка"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def budget_keyboard():
    return ReplyKeyboardMarkup([
        ["💰 до 5 млн", "💰 5-10 млн"],
        ["💰 10-15 млн", "💰 15-25 млн"],
        ["💰 25+ млн", "💰 Свой бюджет"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def rooms_keyboard():
    return ReplyKeyboardMarkup([
        ["1 комната", "2 комнаты", "3 комнаты"],
        ["4+ комнат", "Студия"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def area_keyboard():
    return ReplyKeyboardMarkup([
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def details_house_keyboard():
    return ReplyKeyboardMarkup([
        ["1 этаж", "2 этажа", "3+ этажей"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def details_apartment_keyboard():
    return ReplyKeyboardMarkup([
        ["До 5 этажей", "5-10 этажей", "10+ этажей"],
        ["Есть лифт", "Нет лифта"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def district_keyboard():
    return ReplyKeyboardMarkup([
        ["Центральный", "Хостинский", "Адлерский"],
        ["Лазаревский", "Мамайский"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def microdistrict_keyboard():
    return ReplyKeyboardMarkup([
        ["Курортный городок", "Бытха", "Приморье"],
        ["Светлана", "Звездный городок", "Донская"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def amenities_keyboard():
    return ReplyKeyboardMarkup([
        ["Школа/детский сад", "Магазины", "Транспорт"],
        ["Парк", "Море", "Всё включено"],
        ["🔄 Начать заново", "❤️ Избранное"]
    ], resize_keyboard=True)

def main_menu_keyboard():
    return ReplyKeyboardMarkup([
        ["🔍 Новый поиск", "❤️ Избранное"]
    ], resize_keyboard=True)

# Обработчики
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🏠 *Поиск недвижимости в Сочи*\n\n"
        "Выберите вид сделки:",
        parse_mode="Markdown",
        reply_markup=property_type_keyboard()
    )
    return STATE_PROPERTY_TYPE

async def handle_property_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["property_type"] = text
    await update.message.reply_text(
        "🏗 *Первичка или вторичка?*",
        parse_mode="Markdown",
        reply_markup=new_secondary_keyboard()
    )
    return STATE_NEW_SECONDARY

async def handle_new_secondary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["new_secondary"] = text
    await update.message.reply_text(
        "💰 *Выберите бюджет:*",
        parse_mode="Markdown",
        reply_markup=budget_keyboard()
    )
    return STATE_BUDGET

async def handle_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["budget"] = text
    
    # Проверяем, нужно ли спрашивать про комнаты
    prop_type = context.user_data.get("property_type", "")
    if "квартира" in prop_type or "дом" in prop_type:
        await update.message.reply_text(
            "🛏 *Сколько комнат?*",
            parse_mode="Markdown",
            reply_markup=rooms_keyboard()
        )
        return STATE_ROOMS
    else:
        await update.message.reply_text(
            "📐 *Сколько квадратных метров?*\n\n"
            "Напишите число (например: 50)",
            parse_mode="Markdown",
            reply_markup=area_keyboard()
        )
        return STATE_AREA

async def handle_rooms(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["rooms"] = text
    await update.message.reply_text(
        "📐 *Сколько квадратных метров?*\n\n"
        "Напишите число (например: 50)",
        parse_mode="Markdown",
        reply_markup=area_keyboard()
    )
    return STATE_AREA

async def handle_area(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["area"] = text
    
    # Характеристики в зависимости от типа
    prop_type = context.user_data.get("property_type", "")
    if "дом" in prop_type:
        await update.message.reply_text(
            "🏡 *Характеристики дома:*\n\n"
            "Сколько этажей?",
            parse_mode="Markdown",
            reply_markup=details_house_keyboard()
        )
    else:
        await update.message.reply_text(
            "🏢 *Характеристики квартиры:*\n\n"
            "Этажность дома?",
            parse_mode="Markdown",
            reply_markup=details_apartment_keyboard()
        )
    return STATE_DETAILS

async def handle_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["details"] = text
    await update.message.reply_text(
        "📍 *Выберите район:*",
        parse_mode="Markdown",
        reply_markup=district_keyboard()
    )
    return STATE_DISTRICT

async def handle_district(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["district"] = text
    await update.message.reply_text(
        "🏘 *Выберите микрорайон:*",
        parse_mode="Markdown",
        reply_markup=microdistrict_keyboard()
    )
    return STATE_MICRODISTRICT

async def handle_microdistrict(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["microdistrict"] = text
    await update.message.reply_text(
        "🏪 *Какие удобства поблизости?*\n\n"
        "Можно выбрать несколько",
        parse_mode="Markdown",
        reply_markup=amenities_keyboard()
    )
    return STATE_AMENITIES

async def handle_amenities(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "🔄 Начать заново":
        return await start(update, context)
    if text == "❤️ Избранное":
        return await show_favorites(update, context)
    
    context.user_data["amenities"] = text
    
    # Формируем результаты поиска (заглушка)
    await update.message.reply_text(
        "🔍 *Поиск объектов...*",
        parse_mode="Markdown"
    )
    
    # Показываем результаты
    await show_results(update, context)
    return STATE_SEARCHING

async def show_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Формируем критерии поиска
    criteria = context.user_data
    result_text = (
        "📋 *Ваши критерии поиска:*\n\n"
        f"🏠 Тип: {criteria.get('property_type', '-')}\n"
        f"🏗 {criteria.get('new_secondary', '-')}\n"
        f"💰 Бюджет: {criteria.get('budget', '-')}\n"
    )
    
    if criteria.get("rooms"):
        result_text += f"🛏 Комнаты: {criteria.get('rooms')}\n"
    if criteria.get("area"):
        result_text += f"📐 Площадь: {criteria.get('area')} м²\n"
    if criteria.get("details"):
        result_text += f"📝 {criteria.get('details')}\n"
    if criteria.get("district"):
        result_text += f"📍 Район: {criteria.get('district')}\n"
    if criteria.get("microdistrict"):
        result_text += f"🏘 Микрорайон: {criteria.get('microdistrict')}\n"
    if criteria.get("amenities"):
        result_text += f"🏪 Удобства: {criteria.get('amenities')}\n"
    
    result_text += "\n⚠️ *Парсер пока в разработке.*\nСкоро здесь будут реальные объекты!"
    
    await update.message.reply_text(
        result_text,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard()
    )

async def show_favorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❤️ *Избранное*\n\nПока пусто. Добавляйте объекты кнопкой ⭐",
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard()
    )
    return STATE_FAVORITES

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    # Обработка кнопок (избранное и т.д.)

def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable is not set")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_property_type))
    app.add_handler(CallbackQueryHandler(button_callback))

    logger.info("Bot started, polling...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
