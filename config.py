"""
Configuration module for the Local AI Telegram Bot.
Handles loading environment variables from a .env file, parsing settings,
and setting up the global logger configuration.
"""

import os
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Setup structured logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Load Environment Variables ---

# Retrieve Telegram Bot Token (required)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
if not TELEGRAM_TOKEN:
    logger.error("TELEGRAM_TOKEN is missing from your environment/config. Please set it in .env")

# Retrieve and parse Allowed User IDs (required for security)
raw_user_ids = os.getenv("ALLOWED_USER_IDS", "")
ALLOWED_USER_IDS = []
if raw_user_ids:
    try:
        # Split by comma and convert each non-empty ID to an integer
        ALLOWED_USER_IDS = [int(uid.strip()) for uid in raw_user_ids.split(",") if uid.strip()]
    except ValueError as e:
        logger.error(
            f"Invalid ALLOWED_USER_IDS format in .env. "
            f"Ensure it is a comma-separated list of integers. Error: {e}"
        )
else:
    logger.warning("ALLOWED_USER_IDS is empty. No users will be authorized to use the bot.")

# Retrieve Llama.cpp / LLM Completion endpoint (defaults to standard OpenAI-compatible completions)
LLAMA_SERVER_URL = os.getenv(
    "LLAMA_SERVER_URL", 
    "http://127.0.0.1:1124/v1/chat/completions"
)

# Retrieve SQLite database path (defaults to local database file)
DB_PATH = os.getenv("DB_PATH", "bot_history.db")

# Retrieve rolling conversation history limit (defaults to last 10 messages)
try:
    HISTORY_LIMIT = int(os.getenv("HISTORY_LIMIT", "10"))
except ValueError:
    logger.warning("Invalid HISTORY_LIMIT in environment. Defaulting to 10.")
    HISTORY_LIMIT = 10

# Retrieve global system prompt instructing the model
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT", 
    "You are a helpful, concise local AI assistant."
)

# Retrieve streaming update interval (defaults to 1.5 seconds)
try:
    STREAM_INTERVAL = float(os.getenv("STREAM_INTERVAL", "1.5"))
except ValueError:
    logger.warning("Invalid STREAM_INTERVAL in environment. Defaulting to 1.5.")
    STREAM_INTERVAL = 1.5

logger.info("Configuration loaded successfully.")
logger.info(f"Authorized Users Count: {len(ALLOWED_USER_IDS)}")
logger.info(f"LLM Completion URL: {LLAMA_SERVER_URL}")
logger.info(f"Database Path: {DB_PATH}")
logger.info(f"History Limit (Messages): {HISTORY_LIMIT}")
logger.info(f"Streaming Update Interval: {STREAM_INTERVAL}s")
