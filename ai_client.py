"""
Unified AI Client for Local AI Telegram Bot.
Supports multiple AI providers including:
- Local llama.cpp server (OpenAI-compatible API)
- OpenRouter / OpenAI-compatible cloud APIs
"""

import json
import aiohttp
from config import (
    AI_PROVIDER,
    LLAMA_SERVER_URL,
    OPENAI_API_KEY,
    OPENAI_API_URL,
    OPENAI_MODEL,
    logger
)


def get_api_endpoint() -> str:
    """
    Returns the full endpoint URL.
    For OpenRouter/OpenAI-compatible raw HTTP calls, we must use /chat/completions.
    """
    if AI_PROVIDER == "local":
        return LLAMA_SERVER_URL
    return OPENAI_API_URL.rstrip("/") + "/chat/completions"


def get_api_headers() -> dict:
    headers = {"Content-Type": "application/json"}

    if AI_PROVIDER != "local":
        if not OPENAI_API_KEY:
            logger.error("OPENAI_API_KEY is required for non-local providers")
            raise ValueError("OPENAI_API_KEY must be set for cloud providers")

        headers["Authorization"] = f"Bearer {OPENAI_API_KEY}"

        # Optional but recommended by OpenRouter docs
        headers["HTTP-Referer"] = "http://localhost"
        headers["X-OpenRouter-Title"] = "Telegram AI Bot"

    return headers


def get_model_name():
    if AI_PROVIDER == "local":
        return None
    return OPENAI_MODEL


async def query_ai(messages: list, temperature: float = 0.7, stream: bool = False):
    """
    Query AI from local or cloud provider.

    stream=False is recommended first for debugging.
    stream=True works too, but requires SSE parsing.
    """
    endpoint = get_api_endpoint()
    headers = get_api_headers()
    model = get_model_name()

    payload = {
        "messages": messages,
        "temperature": temperature,
        "stream": stream,
    }

    if model:
        payload["model"] = model

    timeout = aiohttp.ClientTimeout(total=120, connect=30, sock_read=120)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                endpoint,
                json=payload,
                headers=headers
            ) as response:

                if response.status != 200:
                    error_body = await response.text()
                    error_msg = f"AI Server Error (Status {response.status}): {error_body}"
                    logger.error(error_msg)
                    raise RuntimeError(error_msg)

                # Non-streaming mode: simpler and more reliable for Telegram bots
                if not stream:
                    data = await response.json()
                    content = data["choices"][0]["message"]["content"]
                    if content:
                        yield content
                    return

                # Streaming mode: parse SSE
                while True:
                    line_bytes = await response.content.readline()
                    if not line_bytes:
                        break

                    line = line_bytes.decode("utf-8").strip()
                    if not line:
                        continue

                    # OpenRouter may send SSE comment lines like ": OPENROUTER PROCESSING"
                    if line.startswith(":"):
                        continue

                    if not line.startswith("data:"):
                        continue

                    data_str = line[len("data:"):].strip()

                    if data_str == "[DONE]":
                        break

                    try:
                        data = json.loads(data_str)

                        # Handle API error objects inside stream
                        if "error" in data:
                            raise RuntimeError(f"API error: {data['error']}")

                        choices = data.get("choices", [])
                        if not choices:
                            continue

                        choice = choices[0]

                        # Streaming token
                        delta = choice.get("delta", {})
                        content = delta.get("content")

                        if content:
                            yield content

                        # Some providers may send final message in other shapes
                        message = choice.get("message", {})
                        if not content and "content" in message:
                            final_content = message["content"]
                            if final_content:
                                yield final_content

                    except json.JSONDecodeError:
                        continue

    except aiohttp.ClientConnectorError as e:
        provider_name = "local llama.cpp" if AI_PROVIDER == "local" else "Cloud AI/OpenAI-compatible"
        error_msg = (
            f"Connection Failed: Could not reach {provider_name} server at {endpoint}. "
            f"Check URL, internet access, and API availability."
        )
        logger.error(error_msg)
        raise RuntimeError(error_msg) from e

    except Exception as e:
        if isinstance(e, (RuntimeError, ValueError)):
            raise
        error_msg = f"An unexpected streaming error occurred: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e


async def query_llama_server(messages: list, temperature: float = 0.7):
    async for token in query_ai(messages, temperature):
        yield token