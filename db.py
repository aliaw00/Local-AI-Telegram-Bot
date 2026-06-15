"""
Database helper module for the Local AI Telegram Bot.
Handles persisting and retrieving user message history using a local SQLite database.
"""

import sqlite3
from config import DB_PATH, logger

def init_db():
    """
    Initializes the SQLite database and creates the chat_history table
    along with required indexes if they do not exist.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            # Create the chat history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chat_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Index on chat_id to optimize history retrieval
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_chat_id ON chat_history (chat_id)
            """)
            conn.commit()
        logger.info(f"Database initialized successfully at: {DB_PATH}")
    except Exception as e:
        logger.critical(f"Failed to initialize SQLite database: {e}", exc_info=True)
        raise

def add_message(chat_id: int, role: str, content: str):
    """
    Saves a message to the database for a given chat ID.
    
    Args:
        chat_id: The Telegram chat/user ID.
        role: The sender's role ('system', 'user', or 'assistant').
        content: The text content of the message.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO chat_history (chat_id, role, content) VALUES (?, ?, ?)",
                (chat_id, role, content)
            )
            conn.commit()
    except Exception as e:
        logger.error(f"Failed to save message to database: {e}", exc_info=True)

def get_history(chat_id: int, limit: int) -> list:
    """
    Retrieves the last `limit` messages for a chat ID, ordered chronologically.
    
    Args:
        chat_id: The Telegram chat/user ID.
        limit: The maximum number of messages to retrieve.
        
    Returns:
        A list of tuples: (role, content)
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            # Retrieve the N latest messages in reverse order first,
            # then sort them chronologically (ascending by database ID)
            cursor.execute("""
                SELECT role, content FROM (
                    SELECT role, content, id 
                    FROM chat_history 
                    WHERE chat_id = ? 
                    ORDER BY id DESC 
                    LIMIT ?
                ) ORDER BY id ASC
            """, (chat_id, limit))
            return cursor.fetchall()
    except Exception as e:
        logger.error(f"Failed to retrieve history from database: {e}", exc_info=True)
        return []

def clear_history(chat_id: int):
    """
    Removes all message history for a given chat ID.
    
    Args:
        chat_id: The Telegram chat/user ID to clear.
    """
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM chat_history WHERE chat_id = ?", (chat_id,))
            conn.commit()
        logger.info(f"Cleared chat history for chat ID: {chat_id}")
    except Exception as e:
        logger.error(f"Failed to clear history from database: {e}", exc_info=True)
