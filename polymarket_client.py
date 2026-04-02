import httpx
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

DATA_API_BASE = "https://data-api.polymarket.com"

async def get_top_traders(limit: int = 100) -> List[Dict[str, Any]]:
    """Fetches top traders from the Polymarket leaderboard."""
    url = f"{DATA_API_BASE}/v1/leaderboard?category=OVERALL&timePeriod=ALL&orderBy=PNL&limit={limit}"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching leaderboard: {e}")
            return []

async def get_recent_trades(proxy_wallet: str, limit: int = 20) -> List[Dict[str, Any]]:
    """Fetches recent trades for a specific proxy wallet."""
    url = f"{DATA_API_BASE}/trades?user={proxy_wallet}&takerOnly=false&limit={limit}"
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching trades for {proxy_wallet}: {e}")
            return []
