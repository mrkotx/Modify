"""
Скрипт предпросмотра данных для проекта Modify.
Быстрая проверка трех таблиц (mods.csv, comments.csv, users.csv)
и ключевых метрик для этапа анализа.
"""

import os
import sys
import pandas as pd

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

TABLES = [
    ("mods.csv", "Каталог модов"),
    ("comments.csv", "Комментарии и отзывы"),
    ("users.csv", "Пользователи и авторы")
]


def preview():
    print("=" * 70)
    print("ПРЕДПРОСМОТР ДАННЫХ ПРОЕКТА MODIFY")
    print(f"Директория: {DATA_DIR}")
    print("=" * 70)

    for filename, desc in TABLES:
        filepath = os.path.join(DATA_DIR, filename)
        if not os.path.exists(filepath):
            print(f"[ОШИБКА] Файл не найден: {filename}")
            continue

        df = pd.read_csv(filepath)
        print(f"\n>>> {filename} ({desc})")
        print(f"    Размерность: {df.shape[0]} строк, {df.shape[1]} колонок")
        print(f"    Колонки: {', '.join(df.columns)}")
        print("    Пример первой записи:")
        for col, val in list(df.iloc[0].items())[:6]:
            print(f"      - {col}: {val}")

    print("\n" + "=" * 70)
    print("БАЗОВЫЕ МЕТРИКИ ДЛЯ АНАЛИЗА (ЭТАП 3):")
    print("=" * 70)

    mods_df = pd.read_csv(os.path.join(DATA_DIR, "mods.csv"))
    comments_df = pd.read_csv(os.path.join(DATA_DIR, "comments.csv"))

    # 1. Топ-3 игры по скачиваниям
    top_games = mods_df.groupby("game")["downloads"].sum().sort_values(ascending=False).head(3)
    print("\n1. Топ-3 игры по суммарным скачиваниям модов:")
    for game, dls in top_games.items():
        print(f"   - {game}: {dls:,} скачиваний")

    # 2. Влияние инструкции в описании на рейтинг
    rating_by_guide = mods_df.groupby("has_instructions")["rating"].mean()
    print("\n2. Средний рейтинг мода:")
    print(f"   - С инструкцией по установке:    {rating_by_guide.get(True, 0):.2f} / 5.0")
    print(f"   - Без инструкции:                {rating_by_guide.get(False, 0):.2f} / 5.0")

    # 3. Средняя оценка в комментариях
    merged = comments_df.merge(mods_df[["mod_id", "has_instructions"]], on="mod_id")
    com_rating = merged.groupby("has_instructions")["rating"].mean()
    print("\n3. Средняя оценка игроков в комментариях:")
    print(f"   - Моды с инструкцией:            {com_rating.get(True, 0):.2f} / 5.0")
    print(f"   - Моды без инструкции:           {com_rating.get(False, 0):.2f} / 5.0")
    print("=" * 70)


if __name__ == "__main__":
    preview()
