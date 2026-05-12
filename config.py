import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

telegramApiKey = os.getenv("TELEGRAM_BOT_TOKEN")
openrouterApiKey = os.getenv("OPENROUTER_API_KEY")

openrouterClient = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=openrouterApiKey,
)

MODEL_NAME = "nvidia/nemotron-3-super-120b-a12b:free"