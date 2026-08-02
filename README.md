# 🤖 Local AI Telegram Bot

A clean, lightweight, and fully asynchronous Telegram Bot that connects to your AI models. Supports **local llama.cpp servers** and **any OpenAI-compatible API** (OpenAI, Cloudflare, Azure, etc.). Keep your conversations private or leverage cloud AI - your choice!

---

## ✨ Features

- **🔒 100% Private & Local:** No external cloud API calls when using local llama.cpp. Runs entirely on your own machine.
- **☁️ Cloud AI Support:** Connect to OpenAI, Cloudflare Workers AI, Azure OpenAI, or any OpenAI-compatible API.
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

#### AI Provider Configuration
Choose your AI provider by setting `AI_PROVIDER`:
- `AI_PROVIDER=local` (default) - Use local llama.cpp server
- `AI_PROVIDER=openai` - Use OpenAI API
- `AI_PROVIDER=cloudflare` (or any custom name) - Use any OpenAI-compatible API

#### Configuration Fields
**Required for all setups:**
- `TELEGRAM_TOKEN`: Your bot token from [@BotFather](https://t.me/BotFather).
- `ALLOWED_USER_IDS`: Your Telegram ID (comma-separated list) to restrict access to your bot.

**For Local (llama.cpp):**
- `LLAMA_SERVER_URL`: URL of your local llama.cpp server (default: `http://127.0.0.1:1124/v1/chat/completions`).

**For Cloud AI (OpenAI, Cloudflare, Azure, etc.):**
- `OPENAI_API_KEY`: Your API key from the provider.
- `OPENAI_API_URL`: API endpoint (defaults to OpenAI: `https://api.openai.com/v1/chat/completions`).
- `OPENAI_MODEL`: Model name (e.g., `gpt-3.5-turbo`, `gpt-4`, `@cf/mistral/mistral-7b-instruct` for Cloudflare).

---

## 🚀 Run & Usage

### For Local (llama.cpp)
1. **Fire up your llama.cpp server:**
   ```bash
   ./llama-server -m path/to/model.gguf -c 2048 --port 1124
   ```
2. **Start the bot:**
   ```bash
   python main.py
   ```

### For Cloud AI (OpenAI, etc.)
1. **Set your API key in `.env`:**
   ```bash
   AI_PROVIDER=openai
   OPENAI_API_KEY=your_api_key_here
   OPENAI_MODEL=gpt-3.5-turbo
   ```
2. **Start the bot:**
   ```bash
   python main.py
   ```

### Usage (Same for all providers)
- Message the bot on Telegram to start chatting.
- Send `/clear` to erase the conversation history and start a fresh session.
- Send `/start` to see the welcome message and help guide.

---

## 📝 Notes

### Supported AI Providers
- **Local:** Any OpenAI-compatible local server (llama.cpp, Ollama, etc.)
- **OpenAI:** Official OpenAI API (`api.openai.com`)
- **Cloudflare:** Cloudflare Workers AI (e.g., `@cf/mistral/mistral-7b-instruct`)
- **Azure:** Azure OpenAI Service (custom endpoint URLs)
- **Any OpenAI-compatible:** Any service implementing the OpenAI chat completions API

### Provider Examples

**Cloudflare Workers AI:**
```bash
AI_PROVIDER=cloudflare
OPENAI_API_KEY=your_cloudflare_api_key
OPENAI_API_URL=https://api.cloudflare.com/client/v4/accounts/YOUR_ACCOUNT/ai/v1/chat/completions
OPENAI_MODEL=@cf/mistral/mistral-7b-instruct
```

**Azure OpenAI:**
```bash
AI_PROVIDER=azure
OPENAI_API_KEY=your_azure_api_key
OPENAI_API_URL=https://your-resource.openai.azure.com/openai/deployments/your-deployment/chat/completions
OPENAI_MODEL=gpt-35-turbo  # or your deployed model name
```

### Switching Between Providers
Simply change the `AI_PROVIDER` and corresponding settings in your `.env` file and restart the bot. No code changes required!
