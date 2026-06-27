
# ================= НАСТРОЙКИ =================
# Для wordpress.com
# WP_SITE = f"https://{WP_DOMAIN}"
# ============================================

# ====++++
import asyncio
import aiohttp
import hashlib
import json
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

TOKEN = os.getenv("TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
WP_DOMAIN = "nu4k.wordpress.com"

bot = Bot(token=TOKEN)
dp = Dispatcher()
last_hash = None

if not TOKEN or not CHAT_ID:
    print("❌ Не знайдено TOKEN або CHAT_ID в Environment Variables!")
    exit(1)

def main_menu():
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📰 Новини / Зміни", callback_data="news")],
        [InlineKeyboardButton(text="📄 Всі сторінки", callback_data="pages")],
    ])
    return keyboard

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer("👋 Бот моніторингу сайту nu4k.wordpress.com\nОберіть Вашу подальшу дію:", reply_markup=main_menu())

@dp.callback_query(F.data == "news")
async def show_news(callback):
    global last_hash
    await callback.message.answer("🔄 Завантажаю новини...")
    url = f"https://public-api.wordpress.com/wp/v2/sites/{WP_DOMAIN}/posts?per_page=5"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                current_hash = hashlib.md5(json.dumps(data, sort_keys=True).encode()).hexdigest()
                if last_hash and last_hash != current_hash:
                    await callback.message.answer("🚨 Є зміни!")
                last_hash = current_hash
                
                text = "📰 <b>Останні пости:</b>\n\n"
                for post in data:
                    text += f"• <a href='{post['link']}'>{post['title']['rendered']}</a>\n"
                await callback.message.answer(text, parse_mode="HTML", disable_web_page_preview=True)
            else:
                await callback.message.answer("Ошибка загрузки новостей.")
    await callback.answer()

@dp.callback_query(F.data == "pages")
async def show_pages(callback):
    await callback.message.answer("📄 Завантажую список сторінок...")
    url = f"https://public-api.wordpress.com/wp/v2/sites/{WP_DOMAIN}/pages?per_page=20"
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                text = "📄 <b>Доступні сторінки:</b>\n\n"
                for page in data:
                    title = page['title']['rendered']
                    link = page['link']
                    text += f"• <a href='{link}'>{title}</a>\n"
                await callback.message.answer(text, parse_mode="HTML", disable_web_page_preview=True)
            else:
                await callback.message.answer("Помилка завантаження сторінок.")
    await callback.answer()

@dp.message(Command("open"))
async def open_page(message: Message):
    try:
        slug = message.text.split(maxsplit=1)[1].strip()
    except:
        await message.answer("❌ Використання: /open slug\nНаприклад: /open information-to-student")
        return

    await message.answer(f"🔍 Відкриваю сторінку...")
    url = f"https://public-api.wordpress.com/wp/v2/sites/{WP_DOMAIN}/pages?slug={slug}"
    
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                if data:
                    p = data[0]
                    content = p['content']['rendered'][:700] + "..." 
                    await message.answer(f"📄 <b>{p['title']['rendered']}</b>\n\n{content}\n\n🔗 {p['link']}", parse_mode="HTML", disable_web_page_preview=True)
                else:
                    await message.answer("❌ Сторінка не знайдена.")
            else:
                await message.answer("Помилка завантаження сторінrки.")

async def main():
    print("🤖 Бот запустили...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
