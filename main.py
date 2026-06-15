"""
main entry point for the local AI telegram bot.
Initializes the Telegram application, registers handlers, and starts polling.


"""

import sys
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from config import TELEGRAM_TOKEN, logger
from handlers import start, handle_message, help_callback, clear
import db

def main():
    """Starts the bot application."""
    if not TELEGRAM_TOKEN:
        logger.critical("TELEGRAM_TOKEN is not configured! Exiting...")
        sys.exit(1)

    # Initialize the SQLite database
    db.init_db()

    # Initialize the application instance
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    
    # Add handler for the /start command.
    # block=False enables concurrent request handling for multiple user messages.
    app.add_handler(CommandHandler('start', start, block=False))
    
    # Add handler for the /clear command.
    app.add_handler(CommandHandler('clear', clear, block=False))
    
    # Add handler for Callback Queries (inline keyboard button clicks)
    app.add_handler(CallbackQueryHandler(help_callback, block=False))
    
    # Add handler for general text messages (excluding commands).
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message, block=False))
    
    logger.info("Starting non-blocking polling interface...")
    app.run_polling()

if __name__ == '__main__':
    main()

