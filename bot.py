import asyncio
import os
import discord
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, BufferedInputFile
from aiohttp import web

# --- НАСТРОЙКИ ---
DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

DS_CHAT_ID = 1501921422849736904
TG_CHAT_ID = -1003300889855
DS_TEASER_ID = 1501921257904406678
TG_TEASER_ID = -1003365893485

# --- НАСТРОЙКИ КЛИЕНТОВ ---
intents = discord.Intents.default()
intents.message_content = True
ds_client = discord.Client(intents=intents)
tg_bot = Bot(token=TELEGRAM_BOT_TOKEN)
dp = Dispatcher()

# --- ВЕБ-СЕРВЕР ДЛЯ RENDER (чтобы не усыпляли) ---
async def handle(request):
    return web.Response(text="Бот работает!")

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    print(f"Веб-сервер запущен на порту {port}")

# --- ЛОГИКА ---
@dp.message(F.chat.id.in_([TG_CHAT_ID, TG_TEASER_ID]))
async def handle_tg_message(message: Message):
    if message.is_automatic_forward: return
    name = message.from_user.full_name if message.from_user else "TG User"
    text = message.text or message.caption or ""
    ds_channel = ds_client.get_channel(DS_CHAT_ID if message.chat.id == TG_CHAT_ID else DS_TEASER_ID)
    if ds_channel:
        await ds_channel.send(f"**[TG] {name}**: {text}")

@ds_client.event
async def on_message(message):
    if message.author.bot: return
    target_tg_id = TG_CHAT_ID if message.channel.id == DS_CHAT_ID else (TG_TEASER_ID if message.channel.id == DS_TEASER_ID else None)
    
    if target_tg_id:
        text = f"<b>{message.author.display_name}:</b>\n{message.content}"
        if message.attachments:
            for attach in message.attachments:
                file_bytes = await attach.read()
                tg_file = BufferedInputFile(file_bytes, filename=attach.filename)
                if attach.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    await tg_bot.send_photo(chat_id=target_tg_id, photo=tg_file, caption=text, parse_mode="HTML")
                else:
                    await tg_bot.send_document(chat_id=target_tg_id, document=tg_file, caption=text, parse_mode="HTML")
                text = ""
        if text:
            await tg_bot.send_message(chat_id=target_tg_id, text=text, parse_mode="HTML")

async def main():
    await asyncio.gather(start_web_server(), ds_client.start(DISCORD_TOKEN), dp.start_polling(tg_bot))

if __name__ == "__main__":
    asyncio.run(main())
