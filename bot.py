import asyncio
import random
import time
import aiosqlite
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from openai import AsyncOpenAI

# ========== ТВОИ ТОКЕНЫ ==========
BOT_TOKEN = "8824698142:AAHzEAI_MB0kfU4xc_LVleh02tWzPRmpd8c"
DEEPSEEK_API_KEY = "sk-55e4a9edd54248de9f9d394f24acd5da"
# =================================

NICHES = ["бизнес", "игры", "мемы", "технологии", "лайфхаки"]

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

openai_client = AsyncOpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com"
)

# ========== БАЗА ДАННЫХ ==========
DB_PATH = "bot.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                subscribed_niches TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS sent_videos (
                user_id INTEGER,
                video_url TEXT,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, video_url)
            )
        """)
        await db.commit()

async def get_user_niches(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT subscribed_niches FROM users WHERE user_id=?", (user_id,)) as cur:
            row = await cur.fetchone()
            if row and row[0]:
                return json.loads(row[0])
            return []

async def save_user_niches(user_id: int, username: str, niches: list):
    niches_json = json.dumps(niches, ensure_ascii=False)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO users (user_id, username, subscribed_niches) VALUES (?, ?, ?)",
            (user_id, username, niches_json)
        )
        await db.commit()

async def already_sent(user_id: int, video_url: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT 1 FROM sent_videos WHERE user_id=? AND video_url=?", (user_id, video_url)) as cur:
            return await cur.fetchone() is not None

async def mark_as_sent(user_id: int, video_url: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO sent_videos (user_id, video_url) VALUES (?, ?)",
            (user_id, video_url)
        )
        await db.commit()

# ========== ЗАГЛУШКА ВИДЕО ==========
MOCK_VIDEOS = {
    "бизнес": [
        {"url": "https://vm.tiktok.com/biz1", "description": "Бизнес-лайфхак: как сэкономить"},
        {"url": "https://vm.tiktok.com/biz2", "description": "Стартап за 24 часа"}
    ],
    "игры": [
        {"url": "https://vm.tiktok.com/game1", "description": "Новый баг в игре"},
        {"url": "https://vm.tiktok.com/game2", "description": "Спидран рекорд"}
    ],
    "мемы": [
        {"url": "https://vm.tiktok.com/mem1", "description": "Кот смешно упал"},
        {"url": "https://vm.tiktok.com/mem2", "description": "Неловкая ситуация"}
    ],
    "технологии": [
        {"url": "https://vm.tiktok.com/tech1", "description": "Обзор нового гаджета"},
        {"url": "https://vm.tiktok.com/tech2", "description": "Нейросеть делает невозможное"}
    ],
    "лайфхаки": [
        {"url": "https://vm.tiktok.com/life1", "description": "Секрет быстрой уборки"},
        {"url": "https://vm.tiktok.com/life2", "description": "Кухонный лайфхак"}
    ],
}

def get_mock_videos():
    results = []
    now = int(time.time())
    for niche, videos in MOCK_VIDEOS.items():
        for video in videos:
            base_views = random.randint(2000, 20000)
            growth = random.uniform(0.2, 0.9)
            views = int(base_views * (1 + growth))
            likes = int(views * random.uniform(0.05, 0.15))
            comments = int(views * random.uniform(0.005, 0.03))
            shares = int(views * random.uniform(0.01, 0.05))
            results.append({
                "url": video["url"],
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "timestamp": now,
                "description": video["description"],
                "hashtags": [f"#{niche}", "#тренд"],
                "niche": niche
            })
    return results

# ========== АНАЛИЗАТОР ==========
previous_metrics = {}

def analyze_videos(current_batch):
    trending = []
    now = int(datetime.now().timestamp())
    for video in current_batch:
        url = video["url"]
        prev = previous_metrics.get(url)
        video["growth_rate_percent"] = 0.0
        if prev:
            delta_views = video["views"] - prev["views"]
            time_diff_hours = (video["timestamp"] - prev["timestamp"]) / 3600
            if time_diff_hours > 0 and prev["views"] > 0:
                rate = (delta_views / prev["views"]) / time_diff_hours
                video["growth_rate_percent"] = round(rate * 100, 1)
        previous_metrics[url] = {"views": video["views"], "timestamp": video["timestamp"]}
        engagement = (video["likes"] + video["comments"] + video["shares"]) / max(video["views"], 1)
        if video["growth_rate_percent"] > 25 and video["views"] < 100_000 and engagement > 0.05:
            video["engagement_rate"] = round(engagement * 100, 1)
            trending.append(video)
    return trending

# ========== ИИ ==========
async def generate_commentary(video: dict) -> dict:
    prompt = f"""Ты — тренд-аналитик TikTok. Видео:
- Описание: {video.get('description', '')}
- Хештеги: {', '.join(video.get('hashtags', []))}
- Просмотры: {video['views']}, рост за час: {video['growth_rate_percent']}%
- Вовлечённость: {video.get('engagement_rate', 0)}%
- Ниша: {video.get('niche', 'общая')}

Объясни кратко (1-2 предложения), почему это видео скорее всего станет вирусным.
Затем предложи 2-3 конкретные идеи, как на основе этого тренда можно заработать или создать контент."""

    try:
        response = await openai_client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.8,
            max_tokens=300
        )
        text = response.choices[0].message.content.strip()
        parts = text.split("\n")
        why = ""
        earn = []
        found_earn = False
        for line in parts:
            if "почему" in line.lower() and not found_earn:
                why = line
            elif "заработать" in line.lower() or "контент" in line.lower():
                found_earn = True
                earn.append(line)
            elif found_earn:
                earn.append(line)
        return {
            "why_viral": why if why else text[:150],
            "how_to_earn": "\n".join(earn) if earn else text[150:]
        }
    except Exception as e:
        return {"why_viral": "Ошибка анализа", "how_to_earn": str(e)}

# ========== КЛАВИАТУРА ==========
def niches_keyboard(selected: list = None):
    builder = InlineKeyboardBuilder()
    for niche in NICHES:
        prefix = "✅ " if niche in (selected or []) else ""
        builder.button(text=f"{prefix}{niche}", callback_data=f"toggle:{niche}")
    builder.button(text="Готово", callback_data="done")
    builder.adjust(2)
    return builder.as_markup()

# ========== ХЕНДЛЕРЫ ==========
@dp.message(Command("start"))
async def start_cmd(message: types.Message):
    await message.answer(
        "👋 Привет! Я бот «Тренд Радар».\nВыбери интересные ниши, и я буду присылать сигналы о взлетающих видео.",
        reply_markup=niches_keyboard()
    )

@dp.callback_query(lambda c: c.data and c.data.startswith("toggle"))
async def toggle_niche(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    niche = callback.data.split(":")[1]
    current = await get_user_niches(user_id)
    if niche in current:
        current.remove(niche)
    else:
        current.append(niche)
    await save_user_niches(user_id, callback.from_user.username or "", current)
    await callback.message.edit_reply_markup(reply_markup=niches_keyboard(current))
    await callback.answer()

@dp.callback_query(lambda c: c.data == "done")
async def done_cmd(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    niches = await get_user_niches(user_id)
    if not niches:
        await callback.answer("Выбери хотя бы одну нишу!", show_alert=True)
        return
    await callback.message.answer(f"Отлично! Буду следить за нишами: {', '.join(niches)}")
    await callback.answer()

@dp.message(Command("radar"))
async def radar_cmd(message: types.Message):
    user_id = message.from_user.id
    niches = await get_user_niches(user_id)
    if not niches:
        await message.answer("Сначала выбери ниши через /start")
        return
    await message.answer("🔍 Ищу тренды...")
    all_videos = get_mock_videos()
    filtered = [v for v in all_videos if v.get("niche") in niches]
    if not filtered:
        await message.answer("Нет подходящих сигналов.")
        return
    trending = analyze_videos(filtered)[:5]
    if not trending:
        await message.answer("Пока нет взлетающих видео. Попробуй позже.")
        return
    for video in trending:
        if await already_sent(user_id, video["url"]):
            continue
        ai = await generate_commentary(video)
        msg = (
            f"🚀 <b>Взлёт: #{video['niche']}</b>\n"
            f"📈 Рост: +{video['growth_rate_percent']}% за час | ER: {video.get('engagement_rate', 0)}%\n"
            f"🎥 {video['url']}\n\n"
            f"💡 <i>{ai['why_viral']}</i>\n\n"
            f"💰 {ai['how_to_earn']}"
        )
        await message.answer(msg, disable_web_page_preview=True)
        await mark_as_sent(user_id, video["url"])
    await message.answer("✅ Это все сигналы на сейчас.")

# ========== ЗАПУСК ==========
async def main():
    await init_db()
    print("База данных готова")
    print("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    print("Запускаю...")
    asyncio.run(main())