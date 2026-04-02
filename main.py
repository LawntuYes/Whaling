import asyncio
import logging
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import time

from db import init_db, is_trade_processed, save_trade, get_recent_trades
from polymarket_client import get_top_traders, get_recent_trades as get_pm_trades
from gemini_client import get_trade_insight

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Polymarket Whale Tracker")
templates = Jinja2Templates(directory="templates")

# Store top traders in memory
TOP_TRADERS = []

@app.on_event("startup")
async def startup_event():
    await init_db()
    asyncio.create_task(update_top_traders_loop())
    asyncio.create_task(poll_trades_loop())

async def update_top_traders_loop():
    """Fetches the top 100 traders once a day or on startup."""
    global TOP_TRADERS
    while True:
        try:
            logger.info("Fetching top 100 traders...")
            traders = await get_top_traders(limit=100)
            if traders:
                # Assign a rank to each
                TOP_TRADERS = [(i+1, t.get("proxyWallet")) for i, t in enumerate(traders) if t.get("proxyWallet")]
                logger.info(f"Loaded {len(TOP_TRADERS)} top traders.")
            else:
                logger.warning("Failed to fetch top traders.")
        except Exception as e:
            logger.error(f"Error in update_top_traders_loop: {e}")
        # Refresh top traders daily
        await asyncio.sleep(86400)

async def poll_trades_loop():
    """Polls the recent trades of the top traders every 2 minutes."""
    while True:
        try:
            if not TOP_TRADERS:
                await asyncio.sleep(5)
                continue
                
            logger.info("Starting a new polling cycle for trades...")
            
            # Polymarket API returns transactions. We want ones in the last 10 minutes (600s).
            ten_minutes_ago = int(time.time()) - 600
            
            # To avoid API rate limits, we poll them in chunks with slight delays
            chunk_size = 10
            for i in range(0, len(TOP_TRADERS), chunk_size):
                chunk = TOP_TRADERS[i:i+chunk_size]
                
                tasks = []
                for rank, wallet in chunk:
                    tasks.append(process_trader(rank, wallet, ten_minutes_ago))
                
                await asyncio.gather(*tasks)
                await asyncio.sleep(1) # sleep between chunks
            
        except Exception as e:
            logger.error(f"Error in poll_trades_loop: {e}")
            
        logger.info("Sleeping for 2 minutes before next polling cycle...")
        await asyncio.sleep(120)

async def process_trader(rank: int, wallet: str, min_timestamp: int):
    """Fetches trades for a trader and processes new ones."""
    try:
        trades = await get_pm_trades(proxy_wallet=wallet, limit=5)
        for t in trades:
            trade_ts = t.get("timestamp", 0)
            if trade_ts < min_timestamp:
                continue # Too old
                
            # Try to uniquely identify a trade. Sometimes transactionHash maps to multiple trades in one swap. 
            # It's better to combine txhash and asset to get a unique id.
            trade_id = t.get("transactionHash")
            asset = t.get("asset", "")
            unique_trade_id = f"{trade_id}-{asset}"
            
            if not trade_id:
                continue
                
            if await is_trade_processed(unique_trade_id):
                continue
                
            # It's a new recent trade!
            title = t.get("title", "Unknown Market")
            side = t.get("side", "Unknown")
            outcome = t.get("outcome", "Unknown")
            size = t.get("size", 0.0)
            price = t.get("price", 0.0)
            position_size = float(size) * float(price)
            
            # Only care about somewhat meaningful trades (e.g. > $1) to avoid spam?
            # User wants top 100 whales anyway, so maybe everything goes. I will let all sizes through.
            
            # Get AI Insight
            insight = await get_trade_insight(market_title=title, side=side, outcome=outcome, position_size=position_size)
            
            await save_trade(
                trade_id=unique_trade_id,
                proxy_wallet=wallet,
                rank=rank,
                market_slug=title,
                position_side=f"{side} {outcome}",
                position_size=position_size,
                timestamp=trade_ts,
                gemini_insight=insight
            )
            logger.info(f"Processed new trade for Rank {rank}: {title}")
    except Exception as e:
        logger.error(f"Error processing trader {wallet}: {e}")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/api/feed")
async def get_feed():
    trades = await get_recent_trades(limit=100)
    return {"trades": trades}
