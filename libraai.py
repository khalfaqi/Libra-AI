import logging
import base64
import uuid
import httpx
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    ContextTypes,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from app.config.settings import settings

# --- CONFIGURATION ---
# Telegram Bot Token loaded from application settings
TELEGRAM_TOKEN = settings.TELEGRAM_BOT_TOKEN

# Backend API endpoint (adjust if backend is not running locally)
API_URL = "http://localhost:8000/chat"

# --- LOGGING SETUP ---
# Configure basic logging format and level
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- HELPER FUNCTIONS ---

async def call_backend_api(thread_id: str, question: str = None, image_b64: str = None):
    """
    Send a request to the FastAPI backend.
    Supports text-based questions and optional image input (Base64).
    """
    payload = {
        "thread_id": thread_id,
        "question": question,
        "image_base64": image_b64
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(API_URL, json=payload)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as exc:
            # Network-level error (connection, timeout, DNS, etc.)
            logger.error(f"An error occurred while requesting {exc.request.url!r}.")
            return None
        except httpx.HTTPStatusError as exc:
            # Backend returned a non-2xx HTTP response
            logger.error(
                f"Error response {exc.response.status_code} "
                f"while requesting {exc.request.url!r}."
            )
            return None

def get_reset_keyboard():
    """
    Create an inline keyboard with a single 'Reset' button.
    Used to reset the conversation session.
    """
    keyboard = [
        [InlineKeyboardButton("Reset", callback_data='reset_session')]
    ]
    return InlineKeyboardMarkup(keyboard)

# --- HANDLERS ---

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handle the /start command.
    Initializes a new conversation session and shows a welcome message.
    """
    # Generate a new thread_id for a fresh session
    new_thread_id = str(uuid.uuid4())
    context.user_data['thread_id'] = new_thread_id
    
    # Initial instruction message for the user
    welcome_text = "You can either ask question or upload a cover book"
    await update.message.reply_text(welcome_text)

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handle incoming text messages from the user.
    Sends the text to the backend and returns the response.
    """
    user_text = update.message.text
    
    # Retrieve existing thread_id or create a new one
    thread_id = context.user_data.get('thread_id')
    if not thread_id:
        thread_id = str(uuid.uuid4())
        context.user_data['thread_id'] = thread_id

    # Show 'typing...' indicator while processing
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action='typing'
    )

    # Call backend API with user question
    response = await call_backend_api(
        thread_id=thread_id,
        question=user_text
    )

    if response and response.get("answer"):
        # Reply with backend answer and reset button
        await update.message.reply_text(
            response["answer"],
            reply_markup=get_reset_keyboard()
        )
    else:
        # Fallback message if backend is unreachable
        await update.message.reply_text(
            "Sorry, I'm having trouble connecting to the library server."
        )

async def handle_photo_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handle photo uploads (book cover images).
    The image is encoded to Base64 and sent to the backend.
    """
    # 1. Get the highest resolution photo
    photo_file = await update.message.photo[-1].get_file()
    
    # 2. Download image and encode it as Base64
    image_byte_array = await photo_file.download_as_bytearray()
    image_b64 = base64.b64encode(image_byte_array).decode('utf-8')
    
    # 3. Retrieve or create a thread_id
    thread_id = context.user_data.get('thread_id')
    if not thread_id:
        thread_id = str(uuid.uuid4())
        context.user_data['thread_id'] = thread_id
        
    # Show typing indicator
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action='typing'
    )

    # 4. Use caption as optional question
    caption_text = update.message.caption  
    if not caption_text:
        caption_text = "What book is this?"

    # Call backend API with image and question
    response = await call_backend_api(
        thread_id=thread_id, 
        question=caption_text,  
        image_b64=image_b64
    )

    if response and response.get("answer"):
        answer = response["answer"]

        # Ensure answer is a string before sending
        if not isinstance(answer, str):
            answer = str(answer)

        await update.message.reply_text(
            answer,
            reply_markup=get_reset_keyboard()
        )
    else:
        await update.message.reply_text(
            "Sorry, I couldn't process that image."
        )

async def reset_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handle 'Reset' button click.
    Clears the session memory and restarts the conversation flow.
    """
    query = update.callback_query
    await query.answer()  # Remove loading state on the button

    # Clear existing thread_id (reset session memory)
    context.user_data['thread_id'] = None

    # Send closing message
    goodbye_text = (
        "Since you already click \"reset\", "
        "that mean our conversation is done, thank you for entering our library"
    )
    await query.message.reply_text(goodbye_text)

    # Send welcome message again
    restart_text = "Hi, welcome to our library, click\n/start for help"
    await query.message.reply_text(restart_text)

# --- MAIN APPLICATION ---

if __name__ == '__main__':
    # Ensure Telegram token is properly set
    if TELEGRAM_TOKEN == "GANTI_DENGAN_TOKEN_BOT_KAMU_DARI_BOTFATHER":
        print("Error: Please set your TELEGRAM_TOKEN.")
        exit()

    # Build Telegram application
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    # Register handlers
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CallbackQueryHandler(reset_button_callback, pattern='reset_session'))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo_message))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_text_message))

    print("Bot is running...")
    app.run_polling()
