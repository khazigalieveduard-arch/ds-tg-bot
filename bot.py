import asyncio
import discord
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, BufferedInputFile

# === НАСТРОЙКИ (ВСТАВЬ СВОИ ТОКЕНЫ) ===
import os
DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

# ID КАНАЛОВ И ЧАТОВ
DS_CHAT_ID = 1501921422849736904
TG_CHAT_ID = -1003300889855

DS_TEASER_ID = 1501921257904406678
TG_TEASER_ID = -1003365893485
# ======================================

# Настройка Дискорда
intents = discord.Intents.default()
intents.message_content = True
ds_client = discord.Client(intents=intents)

# Настройка Телеграма
tg_bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

# -----------------------------------------------------
# 1. ОТПРАВКА ИЗ ТЕЛЕГРАМА В ДИСКОРД (Двусторонняя связь)
# -----------------------------------------------------
@dp.message(F.chat.id == TG_CHAT_ID)
async def handle_tg_message(message: Message):
    # Игнорируем авто-пересылку из канала с тизерами (чтобы не было бесконечного цикла!)
    if message.is_automatic_forward:
        return

    # Получаем имя автора и текст
    name = message.from_user.full_name if message.from_user else "Кто-то из ТГ"
    text = message.text or message.caption or ""

    # Отправляем в нужный канал Дискорда
    ds_channel = ds_client.get_channel(DS_CHAT_ID)
    if ds_channel:
        # Для простоты пока пересылаем только текст из ТГ в ДС
        await ds_channel.send(f"**[TG] {name}**: {text}")


# -----------------------------------------------------
# 2. ОТПРАВКА ИЗ ДИСКОРДА В ТЕЛЕГРАМ
# -----------------------------------------------------
@ds_client.event
async def on_message(message):
    # Игнорируем сообщения от самого бота
    if message.author.bot:
        return

    # Определяем, куда отправлять сообщение
    target_tg_id = None
    if message.channel.id == DS_CHAT_ID:
        target_tg_id = TG_CHAT_ID # Из чата в чат
    elif message.channel.id == DS_TEASER_ID:
        target_tg_id = TG_TEASER_ID # Из тизеров в канал
    
    if target_tg_id:
        text = f"<b>{message.author.display_name}:</b>\n{message.content}"
        
        # Если есть картинки или файлы
        if message.attachments:
            for attach in message.attachments:
                # Скачиваем файл из Дискорда в память бота
                file_bytes = await attach.read()
                tg_file = BufferedInputFile(file_bytes, filename=attach.filename)
                
                # Если это картинка - отправляем красиво как фото
                if attach.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    await tg_bot.send_photo(chat_id=target_tg_id, photo=tg_file, caption=text, parse_mode="HTML")
                # Если видео/гифка/документ - отправляем как документ
                else:
                    await tg_bot.send_document(chat_id=target_tg_id, document=tg_file, caption=text, parse_mode="HTML")
                
                text = "" # Очищаем текст, чтобы он не дублировался, если файлов несколько
        
        # Если файлов не было, просто отправляем текст
        if text:
            await tg_bot.send_message(chat_id=target_tg_id, text=text, parse_mode="HTML")


# --- ЗАМЕНИ ЭТОТ КУСОК В КОНЦЕ ФАЙЛА ---
async def main():
    print("Запуск системы...")
    try:
        await ds_client.login(DISCORD_TOKEN)
        print("Дискорд авторизован")
        
        # Запускаем задачи
        print("Подключаемся к серверам...")
        await asyncio.gather(
            ds_client.connect(),
            dp.start_polling(tg_bot)
        )
    except Exception as e:
        print(f"ОШИБКА: {e}")