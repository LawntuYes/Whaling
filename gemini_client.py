import os
import google.generativeai as genai
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY and GEMINI_API_KEY != "your_google_gemini_api_key_here":
    genai.configure(api_key=GEMINI_API_KEY)
else:
    logger.warning("GEMINI_API_KEY not found in environment. Gemini features will not work.")

# Using Gemini 1.5 Flash for continuous 1-sentence insights
try:
    model = genai.GenerativeModel('gemini-1.5-flash')
except Exception as e:
    logger.error(f"Failed to initialize Gemini model: {e}")
    model = None

async def get_trade_insight(market_title: str, side: str, outcome: str, position_size: float) -> str:
    """Gets a 1-sentence insightful summary about the trade."""
    if not model or not GEMINI_API_KEY or GEMINI_API_KEY == "your_google_gemini_api_key_here":
        return "AI analysis disabled. (Set GEMINI_API_KEY in .env)"
    
    prompt = f"""
You are an expert prediction market analyst. 
A top 100 profitable Polymarket trader just made the following trade:
- Market: "{market_title}"
- Position Taken: They executed a {side} order on the "{outcome}" outcome
- Total Capital Risked: ${position_size:,.2f}

Explain why this trade matters in exactly 1 concise sentence. Focus on the sentiment or implication of a whale taking this position.
"""
    try:
        response = await model.generate_content_async(prompt)
        return response.text.strip().replace("\n", " ")
    except Exception as e:
        logger.error(f"Error calling Gemini: {e}")
        return "Insight currently unavailable."
