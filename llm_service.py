import re
from config import openrouterClient, MODEL_NAME


def analyzeData(df):
    dfInfo = (
        f"Shape: {df.shape[0]} rows x {df.shape[1]} columns\n"
        f"Columns & types:\n{df.dtypes.to_string()}\n\n"
        f"Descriptive statistics:\n{df.describe(include='all').to_string()}\n\n"
        f"Missing values per column:\n{df.isnull().sum().to_string()}\n\n"
        f"First 5 rows:\n{df.head().to_string()}"
    )
    prompt = (
        "Ты старший аналитик данных. Проведи профессиональный анализ предоставленного датасета "
        "и подготовь структурированный аналитический отчёт на русском языке.\n\n"
        "Отчёт должен содержать следующие разделы:\n"
        "1. Общая характеристика датасета — количество записей и признаков, типы данных, пропуски.\n"
        "2. Описательная статистика — ключевые метрики (среднее, медиана, разброс) для числовых полей; "
        "распределение категориальных переменных.\n"
        "3. Ключевые наблюдения — аномалии, выбросы, интересные закономерности в данных.\n"
        "4. Выводы и рекомендации — краткие actionable-выводы для принятия решений.\n\n"
        "Пиши лаконично, без лишней воды. Используй конкретные цифры из данных.\n"
        "ВАЖНО: Ответ должен быть не длиннее 3500 символов.\n\n"
        f"Данные:\n{dfInfo}"
    )

    response = openrouterClient.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты старший аналитик данных. Пишешь строгие, структурированные отчёты "
                    "с конкретными цифрами и профессиональными выводами. Без лирики."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
        extra_headers={
            "HTTP-Referer": "https://your-site.com",
            "X-Title": "Data Analysis Bot",
        },
    )
    return response.choices[0].message.content.strip()


def generatePlotCode(df):
    dfInfo = (
        f"Total rows: {len(df)}\n"
        f"Columns: {list(df.columns)}\n"
        f"Data types:\n{df.dtypes.to_string()}\n\n"
        f"Descriptive statistics:\n{df.describe(include='all').to_string()}\n\n"
        f"First 5 rows:\n{df.head().to_string()}"
    )
    prompt = (
        "Ты эксперт по визуализации данных. Напиши Python-код для построения "
        "информативного и красиво оформленного графика по предоставленному датасету.\n\n"
        "СТРОГИЕ ТРЕБОВАНИЯ К КОДУ:\n"
        "- Используй fig, ax = plt.subplots(figsize=(12, 6))\n"
        "- Если на оси X больше 8 категорий — показывай только топ-10 по значению и подписывай через "
        "ax.set_xticklabels(..., rotation=45, ha='right', fontsize=9)\n"
        "- Всегда вызывай plt.tight_layout() перед сохранением\n"
        "- Добавляй заголовок (ax.set_title), подписи осей (ax.set_xlabel, ax.set_ylabel)\n"
        "- Используй стиль: ax.spines[['top','right']].set_visible(False), сетку ax.yaxis.grid(True, linestyle='--', alpha=0.7)\n"
        "- Цветовая схема: используй палитру 'steelblue' или matplotlib colormap 'tab10'\n"
        "- Сохраняй в buf командой plt.savefig(buf, format='PNG', dpi=150, bbox_inches='tight')\n"
        "- НЕ вызывай plt.show()\n"
        "- buf уже создан как BytesIO объект, df уже содержит данные, pd, plt, np уже импортированы\n\n"
        "Ответ: ТОЛЬКО код в блоке ```python ... ```, без пояснений вне блока.\n\n"
        f"Информация о датасете:\n{dfInfo}"
    )

    response = openrouterClient.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "Ты генерируешь чистый, исполняемый Python-код для визуализации данных. "
                    "Код должен быть читаемым, хорошо оформленным и строго следовать инструкциям."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )
    content = response.choices[0].message.content.strip()
    codeMatch = re.search(r"```python\s*(.*?)\s*```", content, re.DOTALL)
    return codeMatch.group(1).strip() if codeMatch else content