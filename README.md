# Local AI Telegram Bot (llama.cpp Bridge)

An asynchronous, non-blocking Telegram Bot written in Python that interfaces with a local `llama.cpp` server (using its OpenAI-compatible completions API). It is optimized for multi-user concurrency and secured with access authorization.

## Features

- **Local & Private:** No API calls to OpenAI, Anthropic, or external cloud LLM providers.
- **Stateful Conversation (Memory):** Automatically persists conversation history in a local SQLite database, supporting multi-turn dialogue context.
- **Real-Time Token Streaming:** Renders LLM output token-by-token in real time. Appends a trailing `"..."` during active generation to indicate progress.
- **Conformant Chat-Template Sanitizer:** Merges consecutive messages of the same role, strips empty contents, and removes truncated leading assistant entries to strictly comply with `llama.cpp` Jinja role-alternating requirements.
- **Request Serialization Lock:** Employs an asynchronous lock per user/chat to process incoming prompts sequentially, preserving message order and database sanity under concurrent loads.
- **Asynchronous Execution:** Handles incoming messages concurrently across different users without blocking using `python-telegram-bot` (`block=False`) and `aiohttp`.
- **Interactive Help Guide:** Displays an inline "glass button" markup on `/start` command that renders a formatted help manual using interactive callback queries.
- **Clear Context Command:** Supports a `/clear` command to wipe context memory for a clean session.
- **Access Control:** Secured by an explicit list of allowed numerical Telegram user IDs.
- **Secure Configuration:** Sensitive tokens and endpoints are kept in an ignored `.env` file.

## Prerequisites

- **Python 3.8+**
- A running instance of **llama.cpp** (with the server active, usually starting with `./llama-server` or `llama.cpp --server`). Make sure it hosts the chat completion endpoint (e.g. `/v1/chat/completions`).

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/local-ai-bot.git
   cd local-ai-bot
   ```

2. **Create a virtual environment and activate it:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install the dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Copy the example environment file:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and fill in your details:
   - `TELEGRAM_TOKEN`: Your bot token received from [@BotFather](https://t.me/BotFather).
   - `ALLOWED_USER_IDS`: Your Telegram User ID (you can get this from bots like `@userinfobot`). Multiple IDs can be separated by commas (e.g., `12345678,87654321`).
   - `LLAMA_SERVER_URL`: The completion URL of your running llama-server (default is `http://127.0.0.1:1124/v1/chat/completions`).
   - `DB_PATH`: The local SQLite history database filepath (default is `bot_history.db`).
   - `HISTORY_LIMIT`: The rolling history window message limit (default is `10`).
   - `SYSTEM_PROMPT`: The custom instructions defining the LLM assistant's persona.
   - `STREAM_INTERVAL`: Throttling delay (in seconds) for editing Telegram streaming text (default is `1.5`).

## Usage

Start the bot with:
```bash
python main.py
```

Send `/start` to the bot on Telegram. If your ID is in `ALLOWED_USER_IDS`, the bot will respond and start accepting prompts!
Send `/clear` at any time to wipe context history and start a new conversation.
