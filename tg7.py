import math
import datetime
import requests
import logging
import os
import pytz  # Убедись, что установлен: pip install pytz
from aiogram import Bot, Dispatcher, types
from aiogram.filters.command import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import asyncio
import json

# Настройка логгирования
logging.basicConfig(
    filename='bot.log',
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)

# Токен бота и ключ API
API_TOKEN = "7949772851:AAGc_2TkO-qx8Rm1fA-6dRrdPeJ4WCAOkVA"
OWM_API_KEY = "e936ef25c94ceaef160c5d7aca16003d"

# Инициализация бота
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Админ
ADMIN_CHAT_ID = 150884193  # твой ID

# Эмодзи для погоды
code_to_smile = {
    "Clear": "☀️ Ясно",
    "Clouds": "☁️ Облачно",
    "Rain": "🌧 Дождь",
    "Drizzle": "🌦 Мелкий дождь",
    "Thunderstorm": "⚡ Гроза",
    "Snow": "❄️ Снег",
    "Mist": "🌫 Туман"
}

# Файл для хранения подписчиков
SUBSCRIBERS_FILE = "subscribers.json"

# Загрузка подписчиков из файла
try:
    with open(SUBSCRIBERS_FILE, "r") as f:
        SUBSCRIBED_USERS = set(json.load(f))
except (FileNotFoundError, json.JSONDecodeError):
    SUBSCRIBED_USERS = set()

# Сохранение подписчиков
def save_subscribers():
    with open(SUBSCRIBERS_FILE, "w") as f:
        json.dump(list(SUBSCRIBED_USERS), f)

# Клавиатура для админа
def get_admin_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Получить логи", callback_data="get_logs")]
    ])

# Команда /start
@dp.message(Command("start"))
async def start_command(message: types.Message):
    chat_id = message.chat.id
    if chat_id not in SUBSCRIBED_USERS:
        SUBSCRIBED_USERS.add(chat_id)
        save_subscribers()
    await message.answer("Напиши название города, я пришлю прогноз погоды. "
                         "Ежедневный прогноз будет приходить в 6:30 по МСК.")

# Команда /stop
@dp.message(Command("stop"))
async def stop_command(message: types.Message):
    chat_id = message.chat.id
    if chat_id in SUBSCRIBED_USERS:
        SUBSCRIBED_USERS.remove(chat_id)
        save_subscribers()
        await message.answer("Вы отписаны от ежедневного прогноза.")
    else:
        await message.answer("Вы не подписаны на рассылку.")

# Команда /logs — отправляет файл логов
@dp.message(Command("logs"))
async def logs_command(message: types.Message):
    if message.from_user.id != ADMIN_CHAT_ID:
        await message.reply("❌ У вас нет прав на эту команду.")
        return

    try:
        if not os.path.exists("bot.log"):
            await message.reply("❌ Файл логов не найден.")
            return

        await message.reply("📤 Отправляю файл логов...")
        await bot.send_document(
            chat_id=ADMIN_CHAT_ID,
            document=FSInputFile("bot.log")
        )
    except Exception as e:
        await message.reply(f"❌ Не удалось отправить логи: {e}")

# Команда /testsend — тестовая рассылка
@dp.message(Command("testsend"))
async def test_send_command(message: types.Message):
    if message.from_user.id != ADMIN_CHAT_ID:
        await message.reply("❌ У вас нет прав на эту команду.")
        return

    await send_daily_forecast()
    await message.reply("✅ Тестовая рассылка выполнена.")

# Обработка нажатий на инлайн-кнопки
@dp.callback_query()
async def handle_callback(callback_query: types.CallbackQuery):
    if callback_query.from_user.id != ADMIN_CHAT_ID:
        await callback_query.answer("❌ У вас нет прав на это действие.")
        return

    if callback_query.data == "get_logs":
        try:
            if not os.path.exists("bot.log"):
                await bot.send_message(ADMIN_CHAT_ID, "❌ Файл логов не найден.")
                return

            await bot.send_message(ADMIN_CHAT_ID, "📥 Файл логов:")
            await bot.send_document(
                chat_id=ADMIN_CHAT_ID,
                document=FSInputFile("bot.log")
            )
        except Exception as e:
            await bot.send_message(ADMIN_CHAT_ID, f"❌ Не удалось отправить логи: {e}")
        await callback_query.answer("Файл логов отправлен.")

# Функция получения погоды
async def get_weather_for_city(city, chat_id=None, message=None):
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&lang=ru&units=metric&appid={OWM_API_KEY}"
        response = requests.get(url)
        data = response.json()

        if data.get("cod") != 200:
            error_msg = "❌ Город не найден."
            logging.warning(f"[WEATHER] Город не найден: {city}")
            if message:
                await message.reply(error_msg)
            else:
                await bot.send_message(chat_id, error_msg)
            return

        city_name = data["name"]
        cur_temp = data["main"]["temp"]
        humidity = data["main"]["humidity"]
        pressure = data["main"]["pressure"]
        wind = data["wind"]["speed"]
        sunrise_timestamp = datetime.datetime.fromtimestamp(data["sys"]["sunrise"])
        sunset_timestamp = datetime.datetime.fromtimestamp(data["sys"]["sunset"])
        length_of_the_day = sunset_timestamp - sunrise_timestamp

        weather_description = data["weather"][0]["main"]
        wd = code_to_smile.get(weather_description, "Неизвестно")

        result = (
            f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            f"🌆 Погода в городе: {city_name}\n"
            f"🌡 Температура: {cur_temp}°C {wd}\n"
            f"💧 Влажность: {humidity}%\n"
            f"📉 Давление: {math.ceil(pressure / 1.333)} мм рт. ст.\n"
            f"🌬 Ветер: {wind} м/с\n"
            f"🌅 Восход: {sunrise_timestamp.strftime('%H:%M')}\n"
            f"🌇 Закат: {sunset_timestamp.strftime('%H:%M')}\n"
            f"⏱ День: {length_of_the_day}\n"
            "\n📌 Прогноз на 24 часа:\n"
        )

        forecast_url = f"http://api.openweathermap.org/data/2.5/forecast?q={city}&lang=ru&units=metric&appid={OWM_API_KEY}"
        forecast_response = requests.get(forecast_url)
        forecast_data = forecast_response.json()

        if forecast_data.get("cod") == "200":
            for i in range(8):  # первые 8 записей — 24 часа
                forecast = forecast_data["list"][i]
                forecast_time = datetime.datetime.fromtimestamp(forecast["dt"]).strftime("%H:%M")
                temp = forecast["main"]["temp"]
                weather = forecast["weather"][0]["main"]
                emoji = code_to_smile.get(weather, "Неизвестно")
                result += f"🕒 {forecast_time}: {temp}°C, {emoji}\n"
        else:
            result += "❌ Не удалось загрузить прогноз на 24 часа.\n"

        result += "\nХорошей погоды!"

        if message:
            await message.reply(result)
        else:
            await bot.send_message(chat_id, result)

    except Exception as e:
        logging.error(f"[ERROR] Ошибка при получении погоды: {e}")
        error_msg = "❌ Не могу получить погоду. Проверь название города."
        if message:
            await message.reply(error_msg)
        else:
            await bot.send_message(chat_id, error_msg)

# Обработка текстовых сообщений
@dp.message()
async def handle_message(message: types.Message):
    text = message.text.strip()
    chat_id = message.chat.id

    if text.startswith("/"):
        return  # игнорируем команды

    # Автоматическая подписка
    if chat_id not in SUBSCRIBED_USERS:
        SUBSCRIBED_USERS.add(chat_id)
        save_subscribers()
        await message.answer("🔔 Вы подписаны на ежедневную рассылку. Прогноз будет приходить в 6:30 по МСК.")

    # Получаем погоду
    await get_weather_for_city(text, message=message)

# Ежедневная рассылка
async def send_daily_forecast():
    log = f"[INFO] Рассылка прогноза начата. Подписчиков: {len(SUBSCRIBED_USERS)}"
    print(log)
    logging.info(log)

    if not SUBSCRIBED_USERS:
        logging.warning("❌ Нет подписчиков для рассылки.")
        return

    for chat_id in list(SUBSCRIBED_USERS):
        try:
            await get_weather_for_city("Москва", chat_id=chat_id)
            logging.info(f"✅ Прогноз успешно отправлен чату: {chat_id}")
            await asyncio.sleep(0.5)
        except Exception as e:
            error = f"[ERROR] Не удалось отправить чату {chat_id}: {e}"
            logging.error(error)

# Запуск бота
async def main():
    scheduler = AsyncIOScheduler(timezone=pytz.timezone("Europe/Moscow"))
    scheduler.add_job(
        send_daily_forecast,
        CronTrigger(hour=6, minute=30, timezone=pytz.timezone("Europe/Moscow")),
        id="daily_weather"
    )
    scheduler.start()

    logging.info("[INFO] Бот запущен...")
    print("[INFO] Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())