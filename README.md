# 🤖 Local AI Telegram Bot (llama.cpp Bridge)

A clean, lightweight, and fully asynchronous Telegram Bot that connects directly to your local `llama.cpp` server (via its OpenAI-compatible API). Keep your conversations private and run them entirely on your own hardware!

---

## ✨ Features

- **🔒 100% Private & Local:** No external cloud API calls. Runs entirely on your own machine.
- **💬 Conversation Memory:** Persists chat history in a local SQLite database for multi-turn chats.
- **⚡ Real-Time Streaming:** Streams model responses token-by-token with an active generation indicator (`...`).
- **🛡️ Jinja Sanitizer:** Automatically merges consecutive duplicate roles, cleans empty prompts, and handles context truncations to avoid template parser errors.
- **🔒 Concurrency Protection:** Serializes concurrent inputs per user/chat using asynchronous locks to prevent race conditions.
- **⚙️ Configurable:** Customize system prompts, history windows, and update intervals via a `.env` file.
- **💡 Interactive Guide:** Includes an inline `/start` guide and support for a `/clear` command to reset memory.

---

## 🛠️ Getting Started

### 1. Clone & Set Up
```bash
git clone https://github.com/aliaw00/Local-AI-Telegram-Bot.git
cd Local-AI-Telegram-Bot

# Set up virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env` and fill in your details:
```bash
cp .env.example .env
```
Key configuration fields:
- `TELEGRAM_TOKEN`: Your bot token from [@BotFather](https://t.me/BotFather).
- `ALLOWED_USER_IDS`: Your Telegram ID (comma-separated list) to restrict access to your bot.
- `LLAMA_SERVER_URL`: URL of your local llama.cpp server (default: `http://127.0.0.1:1124/v1/chat/completions`).

---

## 🚀 Run & Usage

1. **Fire up your llama.cpp server:**
   ```bash
   ./llama-server -m path/to/model.gguf -c 2048 --port 1124
   ```
2. **Start the bot:**
   ```bash
   python main.py
   ```
3. **Usage:**
   - Message the bot on Telegram to start chatting.
   - Send `/clear` to erase the conversation history and start a fresh session.
