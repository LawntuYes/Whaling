import aiosqlite
import os

DB_PATH = "whale_tracker.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id TEXT PRIMARY KEY,
                proxy_wallet TEXT NOT NULL,
                rank INTEGER,
                market_slug TEXT,
                position_side TEXT,
                position_size REAL,
                timestamp INTEGER,
                gemini_insight TEXT
            )
        """)
        await db.commit()

async def is_trade_processed(trade_id: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT 1 FROM trades WHERE id = ?", (trade_id,)) as cursor:
            return await cursor.fetchone() is not None

async def save_trade(trade_id: str, proxy_wallet: str, rank: int, market_slug: str, position_side: str, position_size: float, timestamp: int, gemini_insight: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO trades (id, proxy_wallet, rank, market_slug, position_side, position_size, timestamp, gemini_insight)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (trade_id, proxy_wallet, rank, market_slug, position_side, position_size, timestamp, gemini_insight))
        await db.commit()

async def get_recent_trades(limit: int = 50):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM trades ORDER BY timestamp DESC LIMIT ?", (limit,)) as cursor:
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
