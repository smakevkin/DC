import csv
import json
import os
import sys
from openai import OpenAI
from dotenv import load_dotenv

# Проверяем наличие аргумента с именем файла
if len(sys.argv) < 2:
    print("Ошибка: Не указан файл для обработки")
    print("Использование: python3 main.py <файл.csv>")
    sys.exit(1)

input_file = sys.argv[1]

# Проверяем существование файла
if not os.path.exists(input_file):
    print(f"Ошибка: Файл '{input_file}' не существует")
    sys.exit(1)

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
)

MODEL_NAME = "nvidia/nemotron-3-super-120b-a12b:free"

results = []

with open(input_file, "r") as file:
    reader = csv.DictReader(file)
    
    if "id" not in reader.fieldnames or "review" not in reader.fieldnames:
        print("Ошибка: CSV файл должен содержать колонки 'id' и 'review'")
        sys.exit(1)

    for row in reader:
        review = row["review"]

        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0,
            messages=[
                {
                    "role": "user",
                    "content": f"""
                    Определи:
                    1. Тональность отзыва (positive / negative / neutral)
                    2. Основную тему

                    Верни ответ строго в JSON формате:

                    {{
                    "sentiment": "...",
                    "topic": "..."
                    }}

                    Отзыв:
                    {review}
                    """,
                }
            ],
        )

        content = response.choices[0].message.content.strip()
        content = content.replace("```json", "").replace("```", "").strip()

        try:
            parsed = json.loads(content)

            results.append(
                {
                    "id": row["id"],
                    "review": review,
                    "sentiment": parsed["sentiment"],
                    "topic": parsed["topic"],
                }
            )

            print(f"Обработан: {review}")

        except Exception as e:
            print(f"Ошибка: {review}")
            print(content)

output_file = os.path.splitext(input_file)[0] + "_results.json"

with open(output_file, "w", encoding="utf-8") as file:
    json.dump(results, file, ensure_ascii=False, indent=2)

print(f"Данные сохранены в {output_file}")