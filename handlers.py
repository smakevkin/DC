import os
import uuid
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from io import BytesIO
from pathlib import Path
from telegram import Update
from telegram.ext import CallbackContext

from llm_service import analyzeData, generatePlotCode

MAX_MESSAGE_LENGTH = 4096

ALLOWED_MODULES = {
    "matplotlib", "matplotlib.pyplot", "matplotlib.dates", "matplotlib.ticker",
    "matplotlib.patches", "matplotlib.lines", "matplotlib.cm",
    "numpy", "pandas", "math", "datetime", "collections",
    "itertools", "functools", "re", "io",
}


def splitMessage(text: str, maxLength: int = MAX_MESSAGE_LENGTH) -> list:
    if len(text) <= maxLength:
        return [text]

    parts = []
    currentPart = ""

    for paragraph in text.split("\n\n"):
        if len(currentPart) + len(paragraph) + 2 <= maxLength:
            currentPart = (currentPart + "\n\n" + paragraph).lstrip("\n")
        else:
            if currentPart:
                parts.append(currentPart)
            if len(paragraph) > maxLength:
                currentPart = ""
                for word in paragraph.split():
                    if len(currentPart) + len(word) + 1 <= maxLength:
                        currentPart = (currentPart + " " + word).lstrip()
                    else:
                        parts.append(currentPart)
                        currentPart = word
            else:
                currentPart = paragraph

    if currentPart:
        parts.append(currentPart)

    return parts


async def sendLongMessage(update: Update, text: str):
    for part in splitMessage(text):
        await update.message.reply_text(part, parse_mode=None)


def safeImport(name, globals=None, locals=None, fromlist=(), level=0):
    top = name.split(".")[0]
    if name in ALLOWED_MODULES or top in ALLOWED_MODULES:
        return __import__(name, globals, locals, fromlist, level)
    raise ImportError(f"Import of '{name}' is not allowed.")


def detectDelimiter(path: str, encoding: str) -> str:
    candidates = [",", ";", "|", "\t"]
    with open(path, "r", encoding=encoding, errors="replace") as f:
        lines = [f.readline() for _ in range(20)]
    lines = [l for l in lines if l.strip()]

    bestSep = ","
    bestScore = -1

    for sep in candidates:
        counts = [line.count(sep) for line in lines]
        avg = sum(counts) / len(counts) if counts else 0
        if avg < 1:
            continue
        variance = sum((c - avg) ** 2 for c in counts) / len(counts)
        score = avg / (1 + variance)
        if score > bestScore:
            bestScore = score
            bestSep = sep

    return bestSep


def readCsvSmart(path: str) -> pd.DataFrame:
    encodings = ["utf-8-sig", "utf-8", "cp1251", "latin-1"]
    usedEnc = "utf-8"
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc) as f:
                f.read(1024)
            usedEnc = enc
            break
        except UnicodeDecodeError:
            continue

    sep = detectDelimiter(path, usedEnc)
    return pd.read_csv(path, sep=sep, encoding=usedEnc, encoding_errors="replace")


def coerceNumericColumns(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if df[col].dtype == object:
            cleaned = (
                df[col].astype(str)
                .str.strip()
                .str.replace(r"[₹$€£%\s]", "", regex=True)
            )
            converted = pd.to_numeric(cleaned, errors="coerce")
            if converted.notna().sum() / len(df) >= 0.5:
                df[col] = converted
    return df


async def startCommand(update: Update, context: CallbackContext):
    await update.message.reply_text(
        "Привет! Отправь мне CSV или Excel файл для анализа."
    )


async def handleDocument(update: Update, context: CallbackContext):
    document = update.message.document
    fileName = document.file_name or "data_file"
    suffix = Path(fileName).suffix.lower()

    if suffix not in [".csv", ".xlsx", ".xls"]:
        await update.message.reply_text("Неподдерживаемый формат. Отправьте CSV или Excel файл.")
        return

    localPath = f"data_file_{uuid.uuid4().hex}{suffix}"

    tgFile = await document.get_file()
    await tgFile.download_to_drive(localPath)
    await update.message.reply_text("Файл загружен. Начинаю анализ...")

    try:
        df = readCsvSmart(localPath) if suffix == ".csv" else pd.read_excel(localPath)
        df = coerceNumericColumns(df)

        dtypeInfo = df.dtypes.to_string()
        if len(dtypeInfo) > 500:
            dtypeInfo = dtypeInfo[:500] + "\n...(показаны первые 500 символов)"

        await update.message.reply_text(
            f"Файл прочитан: {df.shape[0]} строк x {df.shape[1]} колонок\n"
            f"Типы данных:\n<pre>{dtypeInfo}</pre>",
            parse_mode="HTML",
        )

        await update.message.reply_text("Провожу анализ данных...")
        analysis = analyzeData(df)
        await sendLongMessage(update, analysis)

        await update.message.reply_text("Генерирую график...")
        plotCode = generatePlotCode(df)

        safeBuiltins = {
            "__import__": safeImport,
            "True": True, "False": False, "None": None,
            "int": int, "float": float, "str": str, "list": list, "dict": dict,
            "tuple": tuple, "set": set, "frozenset": frozenset, "bool": bool,
            "range": range, "len": len, "print": print, "abs": abs, "all": all,
            "any": any, "bin": bin, "chr": chr, "divmod": divmod, "enumerate": enumerate,
            "filter": filter, "format": format, "getattr": getattr, "hasattr": hasattr,
            "hash": hash, "hex": hex, "id": id, "isinstance": isinstance,
            "issubclass": issubclass, "iter": iter, "map": map, "max": max,
            "min": min, "next": next, "object": object, "oct": oct, "ord": ord,
            "pow": pow, "repr": repr, "reversed": reversed, "round": round,
            "slice": slice, "sorted": sorted, "sum": sum, "zip": zip,
            "Exception": Exception, "ValueError": ValueError, "TypeError": TypeError,
            "KeyError": KeyError, "IndexError": IndexError, "StopIteration": StopIteration,
        }

        buf = BytesIO()
        execEnv = {
            "pd": pd, "plt": plt, "np": np,
            "BytesIO": BytesIO, "df": df, "buf": buf,
            "__builtins__": safeBuiltins,
        }

        exec(plotCode, execEnv)

        # buf — тот же объект, что передали в execEnv; plt.savefig(buf, ...) пишет в него напрямую
        if buf.getbuffer().nbytes > 0:
            buf.seek(0)
            await update.message.reply_photo(photo=buf)
        else:
            await update.message.reply_text("Не удалось построить график по сгенерированному коду.")

    except Exception as e:
        print(f"Error: {e}")
        await update.message.reply_text(f"Ошибка при обработке файла: {e}")
    finally:
        plt.close("all")
        if os.path.exists(localPath):
            os.remove(localPath)