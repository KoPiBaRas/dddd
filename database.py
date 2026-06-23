import aiosqlite
import json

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