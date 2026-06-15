"""
Legacy entrypoint wrapper for the Local AI Telegram Bot.
Delegates execution to the new modular entrypoint in main.py.
"""

from main import main

if __name__ == '__main__':
    main()
