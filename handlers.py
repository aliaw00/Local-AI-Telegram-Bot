"""
Telegram event handlers module.
Defines start, message, callback query, and clear handler functions to respond to Telegram events.
"""

import asyncio
import telegram
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from config import ALLOWED_USER_IDS, HISTORY_LIMIT, SYSTEM_PROMPT, STREAM_INTERVAL, logger
from ai_client import query_llama_server
import db

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /start command.
    Checks if the user ID is in ALLOWED_USER_IDS, sends a greeting message,
    and displays an inline keyboard (glass button) to access the Help Guide.
    """
    user_id = update.effective_user.id
    if user_id not in ALLOWED_USER_IDS:
        logger.warning(f"Unauthorized /start attempt by user ID: {user_id}")
        return

    # Create the Inline Keyboard (glass button) under the message
    keyboard = [
        [InlineKeyboardButton("📖 Help Guide", callback_data="help_guide")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await context.bot.send_message(
        chat_id=update.effective_chat.id, 
        text="👋 Welcome! Concurrently-enabled llama.cpp Bridge Active. Send a message to begin.",
        reply_markup=reply_markup
    )

async def help_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles callback queries from the '📖 Help Guide' button.
    Authenticates the user, answers the query, and replies with instructions.
    """
    query = update.callback_query
    user_id = query.from_user.id

    if user_id not in ALLOWED_USER_IDS:
        logger.warning(f"Unauthorized help callback attempt by user ID: {user_id}")
        await query.answer("Access Denied", show_alert=True)
        return

    # Acknowledge the callback query (clears loading state)
    await query.answer()

    help_text = (
        "🤖 *Local AI Bot Guide*\n\n"
        "Here is a simple guide on how to use this bot:\n"
        "1️⃣ **Send a Prompt**: Just type and send any text message directly in this chat.\n"
        "2️⃣ **Wait for Generation**: The bot will show a dynamic 'Thinking' status while the local LLM generates its response.\n"
        "3️⃣ **Concurrency**: You can send multiple questions without waiting for the previous ones to finish.\n\n"
        "🔌 *Backend Details:*\n"
        "- Powered locally by a running `llama.cpp` server.\n"
        "- Completely private and secure."
    )

    await query.message.reply_text(text=help_text, parse_mode="Markdown")

async def _animate_thinking(message: telegram.Message):
    """
    Background animation loop that updates a message's text periodically
    to display a live progress status (e.g., Thinking. -> Thinking.. -> Thinking...).
    """
    frames = [
        "Thinking 🤖",
        "Thinking. 🤖",
        "Thinking.. 🤖",
        "Thinking... 🤖",
        "Thinking.. 🤖",
        "Thinking. 🤖"
    ]
    idx = 0
    try:
        while True:
            await asyncio.sleep(1.2)
            idx = (idx + 1) % len(frames)
            try:
                await message.edit_text(frames[idx])
            except telegram.error.BadRequest as e:
                # Catch scenarios like "Message is not modified" or if the message was deleted
                if "Message is not modified" not in str(e):
                    logger.warning(f"Failed to edit thinking indicator: {e}")
            except Exception as e:
                logger.warning(f"Error updating thinking animation: {e}")
    except asyncio.CancelledError:
        # Expected exit when the main AI task completes
        pass

# Global lock dictionary to serialize requests per chat/user to prevent concurrent race conditions
_chat_locks = {}

def _get_chat_lock(chat_id: int) -> asyncio.Lock:
    if chat_id not in _chat_locks:
        _chat_locks[chat_id] = asyncio.Lock()
    return _chat_locks[chat_id]

def sanitize_chat_history(messages: list) -> list:
    """
    Sanitizes conversation history to strictly comply with alternating 
    user/assistant roles, handle leading assistant messages, and strip empty content.
    """
    if not messages:
        return []

    # Extract system prompt if present (should be at index 0)
    system_msg = None
    start_idx = 0
    if messages[0]["role"] == "system":
        system_msg = messages[0].copy()
        start_idx = 1

    # Process conversational messages (user and assistant)
    raw_conv = messages[start_idx:]
    conv_messages = []

    for msg in raw_conv:
        # Ignore empty messages
        if not msg.get("content", "").strip():
            continue
            
        role = msg["role"]
        content = msg["content"]

        # Merge consecutive messages with the same role
        if conv_messages and conv_messages[-1]["role"] == role:
            conv_messages[-1]["content"] += f"\n\n{content}"
        else:
            conv_messages.append({"role": role, "content": content})

    # Ensure the conversation starts with a 'user' message.
    # If the first message is an 'assistant' message, we discard it
    # because it has no preceding user context in the sliced history.
    while conv_messages and conv_messages[0]["role"] == "assistant":
        conv_messages.pop(0)

    # Reassemble: system prompt (if present) followed by alternating user/assistant messages
    result = []
    if system_msg:
        result.append(system_msg)
    result.extend(conv_messages)
    return result

async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /clear command.
    Deletes conversation history for the user, locking the user context first to prevent race conditions.
    """
    user_id = update.effective_user.id
    if user_id not in ALLOWED_USER_IDS:
        logger.warning(f"Unauthorized /clear attempt by user ID: {user_id}")
        return

    chat_id = update.effective_chat.id
    
    # Acquire the lock to prevent concurrent modification of the history database
    lock = _get_chat_lock(chat_id)
    async with lock:
        db.clear_history(chat_id)
        await context.bot.send_message(
            chat_id=chat_id,
            text="🧹 Chat history has been cleared! Starting a new conversation."
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles incoming user messages.
    - Locks per chat_id to prevent concurrency race conditions for a single user.
    - Validates sender authorization.
    - Merges consecutive messages of the same role to strictly alternate user/assistant roles (avoiding Jinja errors).
    - Persists user prompt and fetches conversation history.
    - Sends an initial 'Thinking' message.
    - Launches a concurrent animation loop to keep the thinking message alive.
    - Queries the local llama.cpp server with full conversation payload.
    - Edits the thinking message with the model's finalized response.
    - Persists model response to conversation history.
    """
    user_id = update.effective_user.id

    # Authorize user
    if user_id not in ALLOWED_USER_IDS:
        logger.warning(f"Unauthorized access block applied for user ID: {user_id}")
        return

    user_text = update.message.text
    chat_id = update.effective_chat.id

    # Acquire chat lock to serialize requests per user
    lock = _get_chat_lock(chat_id)
    async with lock:
        # Safely show typing status in the chat header
        try:
            await context.bot.send_chat_action(chat_id=chat_id, action='typing')
        except telegram.error.NetworkError as e:
            logger.warning(f"Could not send typing header indicator: {e}")

        # Send the initial thinking placeholder message
        thinking_msg = None
        try:
            thinking_msg = await context.bot.send_message(
                chat_id=chat_id, 
                text="Thinking 🤖"
            )
        except Exception as e:
            logger.error(f"Failed to send initial placeholder message: {e}")

        # Start the dynamic thinking animation loop if the placeholder message was sent successfully
        animation_task = None
        if thinking_msg:
            animation_task = asyncio.create_task(_animate_thinking(thinking_msg))

        # Retrieve history from DB and construct conversation payload
        history = db.get_history(chat_id, limit=HISTORY_LIMIT)
        
        # Build raw message array
        raw_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for role, content in history:
            raw_messages.append({"role": role, "content": content})
        raw_messages.append({"role": "user", "content": user_text})

        # Sanitize to strictly enforce role alternation, handle empty messages, and drop leading assistant entries
        messages = sanitize_chat_history(raw_messages)

        # Save user message to database
        db.add_message(chat_id, "user", user_text)

        # Initialize streaming variables
        accumulated_text = ""
        last_update_time = asyncio.get_event_loop().time()
        success = False

        try:
            # Start querying the server stream
            stream = query_llama_server(messages)
            async for token in stream:
                # Stop the thinking animation loop as soon as the first token arrives
                if animation_task:
                    animation_task.cancel()
                    try:
                        await animation_task
                    except asyncio.CancelledError:
                        pass
                    animation_task = None

                accumulated_text += token

                # Throttle message updates using STREAM_INTERVAL
                current_time = asyncio.get_event_loop().time()
                if current_time - last_update_time >= STREAM_INTERVAL:
                    if thinking_msg:
                        try:
                            await thinking_msg.edit_text(text=accumulated_text + "...")
                            last_update_time = current_time
                        except telegram.error.BadRequest as e:
                            if "Message is not modified" not in str(e):
                                logger.warning(f"Failed to edit streaming message: {e}")
                        except Exception as e:
                            logger.warning(f"Unexpected error editing streaming text: {e}")
            
            success = True
            reply_text = accumulated_text
        except Exception as e:
            # Clean up animation task if error happened before first token
            if animation_task:
                animation_task.cancel()
                try:
                    await animation_task
                except asyncio.CancelledError:
                    pass
                animation_task = None

            if accumulated_text:
                reply_text = accumulated_text + f"\n\n⚠️ (Generation interrupted: {e})"
            else:
                reply_text = f"Error querying local AI: {e}"

        # Save LLM response to database if query was successful and generated something
        if success and reply_text:
            db.add_message(chat_id, "assistant", reply_text)

        # Deliver final response (complete message or error info)
        if thinking_msg:
            try:
                await thinking_msg.edit_text(text=reply_text)
            except telegram.error.BadRequest as e:
                if "Message is not modified" not in str(e):
                    logger.warning(f"Could not edit final response message: {e}. Sending new response message.")
                    try:
                        await context.bot.send_message(chat_id=chat_id, text=reply_text)
                    except Exception as send_err:
                        logger.error(f"Failed to send fallback response message: {send_err}")
            except telegram.error.NetworkError as e:
                logger.error(f"Failed to deliver final response due to Telegram Network Error: {e}")
        else:
            try:
                await context.bot.send_message(chat_id=chat_id, text=reply_text)
            except Exception as e:
                logger.error(f"Failed to send fallback response message: {e}")

