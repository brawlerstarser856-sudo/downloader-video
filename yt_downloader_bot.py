import os
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from yt_dlp import YoutubeDL

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Конфигурация
TOKEN = "7949247863:AAGLiYE-92KueBgmMnCnvpQCrXzvZCHkohw"  # Замените на токен из @BotFather
DOWNLOAD_FOLDER = "downloads"
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB - лимит Telegram

os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    await update.message.reply_text(
        "🎬 YouTube Video Downloader\n\n"
        "Отправьте мне ссылку на YouTube видео, и я скачаю его для вас.\n\n"
        "⚠️ Работает без FFmpeg - доступны только готовые MP4-файлы\n"
        "⏳ Максимальный размер: 50MB"
    )

async def download_video(update: Update, url: str):
    """Функция скачивания видео"""
    msg = await update.message.reply_text("🔍 Анализирую ссылку...")
    
    try:
        ydl_opts = {
            'format': 'best[ext=mp4]',  # Только готовые MP4 без объединения потоков
            'outtmpl': f'{DOWNLOAD_FOLDER}/%(id)s.%(ext)s',
            'quiet': True,
            'no_warnings': True,
            'socket_timeout': 30,
            'extractor_retries': 3,
            'noplaylist': True,
        }

        with YoutubeDL(ydl_opts) as ydl:
            info = await asyncio.to_thread(ydl.extract_info, url, download=True)
            file_path = ydl.prepare_filename(info)
        
        # Проверка размера файла
        file_size = os.path.getsize(file_path)
        if file_size > MAX_FILE_SIZE:
            await msg.edit_text(
                f"❌ Видео слишком большое ({file_size//1024//1024}MB). "
                f"Лимит Telegram: {MAX_FILE_SIZE//1024//1024}MB."
            )
            os.remove(file_path)
            return

        await msg.edit_text("📤 Отправляю видео...")
        with open(file_path, 'rb') as f:
            await update.message.reply_video(
                video=f,
                caption=f"🎬 {info['title']}",
                supports_streaming=True,
                duration=info.get('duration', 0),
                width=info.get('width'),
                height=info.get('height')
            )
        
        os.remove(file_path)
        await msg.delete()

    except Exception as e:
        logger.error(f"Ошибка: {str(e)}", exc_info=True)
        await msg.edit_text(f"❌ Ошибка: {str(e)}")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    text = update.message.text.strip()
    
    if not ("youtube.com" in text or "youtu.be" in text):
        await update.message.reply_text("❌ Это не похоже на ссылку YouTube")
        return
    
    await download_video(update, text)

def main():
    """Запуск бота"""
    application = Application.builder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    logger.info("Бот запущен и готов к работе!")
    application.run_polling()

if __name__ == "__main__":
    main()