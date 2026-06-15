import json
import aiohttp
from config import LLAMA_SERVER_URL, logger

async def query_llama_server(
    messages: list, 
    temperature: float = 0.7
):
    """
    Sends an asynchronous POST request to the llama.cpp server's chat completions endpoint.
    Streams back response tokens as they are generated.
    
    Args:
        messages: A list of message dictionaries (role and content keys).
        temperature: Controls randomness in generation (higher is more creative).
        
    Yields:
        Generated token chunks (strings).
        
    Raises:
        RuntimeError: If the query fails due to connectivity or server errors.
    """
    # Construct standard OpenAI-style completions payload with stream=True
    payload = {
        "messages": messages,
        "temperature": temperature,
        "stream": True
    }

    try:
        # Asynchronous HTTP POST session to local llama.cpp
        async with aiohttp.ClientSession() as session:
            async with session.post(LLAMA_SERVER_URL, json=payload, timeout=120) as response:
                if response.status != 200:
                    error_body = await response.text()
                    error_msg = f"LLaMA Server Error (Status {response.status}): {error_body}"
                    logger.error(error_msg)
                    raise RuntimeError(error_msg)

                # Process the server-sent events stream line by line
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
                            choice = data['choices'][0]
                            delta = choice.get('delta', {})
                            content = delta.get('content', '')
                            if content:
                                yield content
                        except json.JSONDecodeError:
                            # Skip malformed lines
                            continue

    except aiohttp.ClientConnectorError as e:
        error_msg = f"Connection Failed: Could not reach llama-server at {LLAMA_SERVER_URL}. Is it running?"
        logger.error(error_msg)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        if isinstance(e, RuntimeError):
            raise
        error_msg = f"An unexpected streaming error occurred: {str(e)}"
        logger.error(error_msg, exc_info=True)
        raise RuntimeError(error_msg) from e
