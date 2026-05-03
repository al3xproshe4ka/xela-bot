import logging
import os
import uuid
import requests

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import firebase_admin
from firebase_admin import credentials, storage

TELEGRAM_TOKEN = "8618888736:AAFm7xE9zKF_HZAOYHEvYd8xbYiy7USZuvk"
FIREBASE_CRED_PATH = "firebase-key.json"
BUCKET_NAME = "xela-5c013.firebasestorage.app"

cred = credentials.Certificate(FIREBASE_CRED_PATH)
firebase_admin.initialize_app(cred, {'storageBucket': BUCKET_NAME})

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def generate_image_url(prompt: str) -> bytes:
    styled_prompt = f"{prompt}, cyberpunk neon portrait, digital art, vibrant colors"
    url = f"https://image.pollinations.ai/prompt/{requests.utils.quote(styled_prompt)}?width=512&height=512&nologo=true&seed={uuid.uuid4().int % 10000}"
    resp = requests.get(url, timeout=25)
    resp.raise_for_status()
    return resp.content

def upload_to_storage(image_bytes: bytes, user_id: int) -> str:
    bucket = storage.bucket()
    file_name = f"avatars/{user_id}_{uuid.uuid4().hex}.jpg"
    blob = bucket.blob(file_name)
    blob.upload_from_string(image_bytes, content_type='image/jpeg')
    blob.make_public()
    return blob.public_url

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎨 Я генерирую аватарки для Xela!\n"
        "Напиши описание, например: `blue cat` — и получишь ссылку."
    )

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = update.message.text.strip()
    if len(prompt) < 2:
        await update.message.reply_text("Опиши персонажа хотя бы парой слов.")
        return
    await update.message.reply_text("⏳ Генерирую...")
    try:
        image_bytes = generate_image_url(prompt)
        public_url = upload_to_storage(image_bytes, update.effective_user.id)
        await update.message.reply_text(
            f"✅ Ссылка:\n`{public_url}`",
            parse_mode='Markdown'
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {e}")

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    logger.info("BOT STARTED")
    app.run_polling()

if __name__ == '__main__':
    main()