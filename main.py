from telegram.ext import Application, CommandHandler, MessageHandler, filters
from config import telegramApiKey
from handlers import startCommand, handleDocument


def main():
    application = Application.builder().token(telegramApiKey).build()
    application.add_handler(CommandHandler("start", startCommand))
    application.add_handler(MessageHandler(filters.Document.ALL, handleDocument))
    application.run_polling()


if __name__ == "__main__":
    main()