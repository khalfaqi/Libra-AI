import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters, CallbackQueryHandler
)
import os
from app.config.settings import settings

# ----------------------
# Configuration
# ----------------------
API_URL = "http://127.0.0.1:8080/ask"  

# ----------------------
# State Storage
# ----------------------
user_states = {}


# ----------------------
# Normalize Question
# ----------------------
def normalize_question(question: str, state: dict) -> str:
    """
    Handle vague references such as 'that book', 'this book', 'the previous one'
    by replacing them with the title of the current_book.
    """
    if not question:
        return question

    q_lower = question.lower()
    current_book = state.get("current_book", {})

    if current_book and any(kw in q_lower for kw in ["that book", "this book", "the previous one"]):
        title = current_book.get("title")
        if title:
            question = question.replace("that book", title)
            question = question.replace("this book", title)
            question = question.replace("the previous one", title)
    return question


# ----------------------
# API Communication
# ----------------------
def call_api(question: str = None, image_path: str = None) -> dict:
    """
    Call the FastAPI endpoint to get the response.
    """
    payload = {
        "question": question,
        "image_path": image_path
    }

    try:
        response = requests.post(API_URL, json=payload, timeout=60)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"❌ API request failed: {str(e)}")
        return {"answer": "❌ Sorry, I couldn't process your request right now. Please try again later."}
    except Exception as e:
        print(f"❌ Unexpected error during API call: {str(e)}")
        return {"answer": "❌ An unexpected error occurred."}


# ----------------------
# Pipeline Replacement
# ----------------------
def run_pipeline(user_id, user_input=None, question=None):
    """
    Replace the local pipeline with an API call to FastAPI.
    """
    last_state = user_states.get(user_id, {})
    # Normalize question if needed
    if question:
        question = normalize_question(question, last_state)

    # Call API
    result = call_api(question=question, image_path=user_input)

    answer = result.get("answer", "❌ No answer available.")
    metadata = result.get("metadata", {})

    # Update user state with current book if available in metadata
    current_book = metadata.get("current_book", last_state.get("current_book", {}))

    state = {
        "current_book": current_book,
        "answer": answer,
        "metadata": metadata
    }

    user_states[user_id] = state
    return answer


# ----------------------
# Utility: Keyboard Menu
# ----------------------
def get_start_menu():
    keyboard = [
        [
            InlineKeyboardButton("📖 Upload Cover", callback_data="upload"),
            InlineKeyboardButton("❓ Ask Directly", callback_data="ask")
        ],
        [InlineKeyboardButton("🔴 Stop/Reset", callback_data="reset")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_chat_menu():
    keyboard = [[InlineKeyboardButton("🔴 Stop/Reset", callback_data="reset")]]
    return InlineKeyboardMarkup(keyboard)


# ----------------------
# Handlers
# ----------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hello 👋! You can send a direct question about a book, "
        "or upload a book cover to get started.",
        reply_markup=get_start_menu()
    )


async def reset_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset via command /reset"""
    user_id = update.message.from_user.id
    if user_id in user_states:
        del user_states[user_id]
    await update.message.reply_text(
        "✅ Session has been reset. Start again with /start.",
        reply_markup=get_start_menu()
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    question = update.message.text
    answer = run_pipeline(user_id, question=question)
    await update.message.reply_text(answer, reply_markup=get_chat_menu())


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    photo = update.message.photo[-1]  # Ambil foto dengan resolusi tertinggi
    file = await photo.get_file()
    file_path = f"temp_{user_id}.jpg"  # Simpan langsung di root, seperti kode asli
    await file.download_to_drive(file_path)

    answer = run_pipeline(user_id, user_input=file_path)
    await update.message.reply_text(answer, reply_markup=get_chat_menu())

    # Hapus file setelah dikirim ke API
    if os.path.exists(file_path):
        os.remove(file_path)


# ----------------------
# Callback for Menu
# ----------------------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    await query.answer()

    if query.data == "reset":
        if user_id in user_states:
            del user_states[user_id]
        await query.message.reply_text(
            "✅ Session has been reset. Start again with /start.",
            reply_markup=get_start_menu()
        )

    elif query.data == "upload":
        await query.message.reply_text("📸 Please upload a book cover now.", reply_markup=get_chat_menu())

    elif query.data == "ask":
        await query.message.reply_text("❓ Type your question directly about the book.", reply_markup=get_chat_menu())


# ----------------------
# Main
# ----------------------
def main():
    # Ganti TOKEN dengan token bot Telegram Anda
    TOKEN = settings.TELEGRAM_BOT_TOKEN

    if not TOKEN:
        raise ValueError("❌ TELEGRAM_BOT_TOKEN has not been set in the environment variable")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset_user))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("🤖 Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()