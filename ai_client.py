"""
Unified AI Client for Local AI Telegram Bot.
Supports multiple AI providers including:
- Local llama.cpp server (OpenAI-compatible API)
- OpenAI API
- Any OpenAI-compatible API endpoint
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


def get_api_endpoint():
    """
    Returns the appropriate API endpoint based on the configured provider.
    
    Returns:
        str: The API URL to use for requests
    """
    if AI_PROVIDER == "local":
        return LLAMA_SERVER_URL
    else:
        # For openai and any other OpenAI-compatible provider
        return OPENAI_API_URL


def get_api_headers():
    """
    Returns the appropriate headers based on the configured provider.
    
    Returns:
        dict: Headers to include in API requests
    """
    headers = {"Content-Type": "application/json"}
    
    if AI_PROVIDER != "local":
        # OpenAI and compatible APIs require Bearer token
        if OPENAI_API_KEY:
            headers["Authorization"] = f"Bearer {OPENAI_API_KEY}"
        else:
            logger.error("OPENAI_API_KEY is required for non-local providers")
            raise ValueError("OPENAI_API_KEY must be set for OpenAI and cloud providers")
    
    return headers


def get_model_name():
    """
    Returns the model name to use based on the configured provider.
    
    Returns:
        str: Model name for the API request
    """
    if AI_PROVIDER == "local":
        return None  # Local llama.cpp doesn't need model name in request
    else:
        return OPENAI_MODEL


async def query_ai(messages: list, temperature: float = 0.7):
    """
    Unified async function to query AI models from various providers.
    Streams back response tokens as they are generated.
    
    Args:
        messages: A list of message dictionaries (role and content keys).
        temperature: Controls randomness in generation (higher is more creative).
        
    Yields:
        Generated token chunks (strings).
        
    Raises:
        RuntimeError: If the query fails due to connectivity or server errors.
        ValueError: If configuration is invalid for the selected provider.
    """
    endpoint = get_api_endpoint()
    headers = get_api_headers()
    model = get_model_name()
    
    # Construct payload based on provider type
    payload = {
        "messages": messages,
        "temperature": temperature,
        "stream": True
    }
    
    # Add model name for OpenAI-compatible APIs (not needed for local llama.cpp)
    if model and AI_PROVIDER != "local":
        payload["model"] = model
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                endpoint, 
                json=payload, 
                headers=headers,
                timeout=120
            ) as response:
                
                if response.status != 200:
                    error_body = await response.text()
                    error_msg = f"AI Server Error (Status {response.status}): {error_body}"
                    logger.error(error_msg)
                    raise RuntimeError(error_msg)
                
                # Process the server-sent events stream line by line
                # Both local llama.cpp and OpenAI API use SSE format
                while True:
                    line_bytes = await response.content.readline()
                    if not line_bytes:
                        break
                    line = line_bytes.decode('utf-8').strip()
                    if not line:
                        continue
                    if line.startswith("data: "):
                        data_str = line[len("data: "):]
                        if data_str.strip() == "[DONE]":
                            break
                        try:
                            data = json.loads(data_str)
                            # Handle both local and OpenAI response formats
                            if 'choices' in data:
                                choice = data['choices'][0]
                                delta = choice.get('delta', {})
                                content = delta.get('content', '')
                                if content:
                                    yield content
                        except json.JSONDecodeError:
                            # Skip malformed lines
                            continue
    
    except aiohttp.ClientConnectorError as e:
        provider_name = "local llama.cpp" if AI_PROVIDER == "local" else f"{AI_PROVIDER} (OpenAI-compatible)"
        error_msg = f"Connection Failed: Could not reach {provider_name} server at {endpoint}. Is it running/accessible?"
        logger.error(error_msg)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        if isinstance(e, (RuntimeError, ValueError)):
            raise
        error_msg = f"An unexpected streaming error occurred: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e


# Backwards compatibility alias
async def query_llama_server(messages: list, temperature: float = 0.7):
    """
    Backwards compatible function name for existing code.
    Now supports all providers, not just local llama.cpp.
    """
    async for token in query_ai(messages, temperature):
        yield token
