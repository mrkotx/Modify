"""
Генератор данных для проекта Modify (каталог игровых модификаций).
Учебный курс: Python (МФТИ / Сетевой бакалавриат).

Генерирует 3 компактные таблицы (CSV):
1. mods.csv - каталог модов (название, игра, категория, автор, скачивания, рейтинг, инструкция, описание)
2. comments.csv - отзывы и комментарии пользователей к модам
3. users.csv - профили пользователей и авторов
"""

import os
import sys
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

RANDOM_SEED = 42
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Справочники игр и категорий
GAMES = [
    "The Elder Scrolls V: Skyrim",
    "The Witcher 3",
    "Cyberpunk 2077",
    "Minecraft",
    "Baldur's Gate 3",
    "Fallout 4",
    "GTA V",
    "Stardew Valley"
]

CATEGORIES = [
    "Графика и визуал",
    "Геймплей и механики",
    "Исправление ошибок (Патчи)",
    "Интерфейс и HUD",
    "Квесты и локации",
    "Оружие и броня",
    "Русификаторы и озвучка",
    "Утилиты и инструменты"
]

CATEGORY_MOD_NAMES = {
    "Графика и визуал": [
        ("4K Текстуры высокого разрешения", "Пак реалистичных HD-текстур окружения и персонажей."),
        ("Реалистичное освещение и туман", "Переработка шейдеров света, теней и погодных эффектов."),
        ("Кинематографичный ReShade", "Готовый пресет постобработки с улучшенным контрастом."),
        ("Плотная растительность и леса", "Увеличение плотности травы и переработка моделей деревьев.")
    ],
    "Геймплей и механики": [
        ("Хардкорное выживание и голод", "Добавлены потребности в еде, сне и шкала усталости."),
        ("Динамичная боевая система", "Новые анимации парирования, уклонений и умный AI врагов."),
        ("Переработка дерева навыков", "Полный ребаланс способностей и прокачки персонажа."),
        ("Реалистичная экономика", "Сбалансированные цены у торговцев и награды за задания.")
    ],
    "Исправление ошибок (Патчи)": [
        ("Неофициальный патч сообщества", "Комплексное исправление сотен известных багов движка."),
        ("Фикс вылетов и утечек памяти", "Оптимизация распределения памяти для стабильного FPS."),
        ("Патч поддержки мониторов 21:9", "Корректное отображение интерфейса на ультрашироких экранах.")
    ],
    "Интерфейс и HUD": [
        ("Минималистичный интерфейс", "Чистый экран без лишних панелей, компас скрывается вне боя."),
        ("Улучшенный инвентарь и сортировка", "Быстрый поиск предметов, фильтрация по весу и категориям."),
        ("Быстрый лут в стиле Fallout 4", "Окно предпросмотра содержимого контейнеров без открытия меню.")
    ],
    "Квесты и локации": [
        ("Хроники забытой долины", "Новая сюжетная линия с 12 квестами и озвученными диалогами."),
        ("Гильдия наемников", "Цепочка контрактов на опасных монстров и уникальные награды.")
    ],
    "Оружие и броня": [
        ("Арсенал дамасской стали", "Набор детализированных мечей, кинжалов и луков."),
        ("Одежда странника и плащи", "Лорная легкая экипировка с защитой от холода.")
    ],
    "Русификаторы и озвучка": [
        ("Полный профессиональный русификатор", "Качественный перевод текста, интерфейса и книг."),
        ("Студийный дубляж диалогов", "Озвучка персонажей профессиональными актерами.")
    ],
    "Утилиты и инструменты": [
        ("Меню настройки модов (MCM)", "Удобное внутриигровое меню конфигурации параметров модов."),
        ("Менеджер быстрых сохранений", "Автоматические бэкапы сейвов перед сложными моментами.")
    ]
}

INSTRUCTION_TEMPLATES = [
    "Инструкция по установке: 1. Скопируйте файлы из архива в папку Data/Mods. 2. Активируйте мод в лаунчере или Vortex. 3. Запустите игру через Mod Loader.",
    "Инструкция: распакуйте архив в корневую директорию игры с заменой файлов. Требуется установленный Script Extender актуальной версии.",
    "Порядок установки: поместите файлы в папку mods. В файле loadorder.txt переместите строку мода в самый конец списка для избежания конфликтов.",
    "Инструкция: установите через Mod Organizer 2 или Nexus Vortex в один клик. Проверьте совместимость в разделе 'Конфликты'."
]

USERNAMES_MODDERS = [
    "NordicDev", "GeraltCraft", "CyberCoder", "VaultMaster", "DragonSmith",
    "PixelEngineer", "RedstoneGuru", "ShadowModder", "FrostWizard", "AstraMaker",
    "IronForge", "NeonKnight", "HexExpert", "VortexDev", "SilverBlade"
]

USERNAMES_PLAYERS = [
    "Alex_Gamer", "MaxPayneRU", "DarkSoul", "SkyWalker22", "BioShockFan",
    "Stalker_99", "Dovahkiin", "NightCityBoy", "WolfRider", "CoffeeAddict",
    "GhostRider", "Kate_Fox", "Ivan_Pro", "PixelCat", "SilentHunter",
    "Terminator", "RogueOne", "Phoenix99", "NeoMatrix", "EchoPilot"
]


def generate_users(num_users=300):
    """Генерация таблицы пользователей (авторы и игроки)."""
    users = []
    start_date = datetime(2023, 1, 1)

    for uid in range(1, num_users + 1):
        is_modder = uid <= len(USERNAMES_MODDERS) or random.random() < 0.20
        if is_modder:
            role = "автор"
            base = random.choice(USERNAMES_MODDERS)
            name = f"{base}_{random.randint(10, 99)}" if random.random() < 0.5 else base
        else:
            role = "игрок"
            base = random.choice(USERNAMES_PLAYERS)
            name = f"{base}_{random.randint(10, 999)}"

        reg_days = random.randint(0, 1200)
        reg_date = (start_date + timedelta(days=reg_days)).strftime("%Y-%m-%d")

        users.append({
            "user_id": uid,
            "username": name,
            "role": role,
            "registration_date": reg_date
        })

    return pd.DataFrame(users).drop_duplicates(subset=["username"]).reset_index(drop=True)


def generate_mods(users_df, num_mods=600):
    """Генерация основного каталога модов."""
    modder_names = users_df[users_df["role"] == "автор"]["username"].tolist()
    if not modder_names:
        modder_names = ["CommunityAuthor"]

    mods = []
    start_date = datetime(2023, 3, 1)

    for mod_id in range(1, num_mods + 1):
        game = random.choice(GAMES)
        category = random.choice(CATEGORIES)
        base_name, base_desc = random.choice(CATEGORY_MOD_NAMES[category])

        variant = random.choice(["", " v2.0", " Remastered", " Definitive Edition", " Reborn", " Lite"])
        title = f"{base_name}{variant}"
        author = random.choice(modder_names)

        # Скачивания: логнормальное распределение (большинство модов ~500-5000, хиты до 300 000)
        downloads = int(np.clip(np.random.lognormal(mean=7.5, sigma=1.4), 30, 450000))

        # Наличие инструкции в описании (ключевой фактор для анализа)
        has_instructions = random.random() < 0.60

        if has_instructions:
            guide_text = random.choice(INSTRUCTION_TEMPLATES)
            description = f"{base_desc} {guide_text}"
            # Рейтинг с инструкцией в среднем выше (~4.45)
            rating = round(float(np.clip(np.random.normal(loc=4.48, scale=0.35), 2.8, 5.0)), 2)
        else:
            description = f"{base_desc} Инструкция по установке отсутствует, ставьте на свой страх и риск."
            # Рейтинг без инструкции заметно ниже (~3.92)
            rating = round(float(np.clip(np.random.normal(loc=3.90, scale=0.52), 1.8, 4.8)), 2)

        upload_days = random.randint(0, 1100)
        upload_date = (start_date + timedelta(days=upload_days)).strftime("%Y-%m-%d")

        mods.append({
            "mod_id": mod_id,
            "title": title,
            "game": game,
            "category": category,
            "author": author,
            "downloads": downloads,
            "rating": rating,
            "has_instructions": has_instructions,
            "description": description,
            "upload_date": upload_date
        })

    return pd.DataFrame(mods)


def generate_comments(mods_df, users_df, num_comments=2000):
    """Генерация отзывов и комментариев к модам."""
    player_names = users_df["username"].tolist()
    mods_lookup = mods_df.set_index("mod_id")
    mod_ids = mods_df["mod_id"].tolist()

    comments = []

    positive_texts = [
        "Отличный мод, все работает стабильно, FPS не просел!",
        "Спасибо автору, игра преобразилась, текстуры великолепные.",
        "Установил за пару минут благодаря понятной инструкции, респект!",
        "Идеальное дополнение к оригинальной игре, обязателен к установке.",
        "Патч действительно помог избавиться от вылетов в Новиграде/Вайтране."
    ]

    neutral_texts = [
        "Мод неплохой, но есть пара мелких недочетов в анимациях.",
        "Работает, но с русификатором шрифты местами сползают.",
        "Нормально, хотя ждал чуть большего количества нового контента."
    ]

    issue_texts = [
        "Не работает! Игра вылетает на загрузочном экране. Как правильно ставить?",
        "Автор, напиши нормальную инструкцию, в архиве каша из файлов!",
        "Конфликтует с другими модами, сломал сохранение. Не рекомендую без гайда.",
        "Черный экран после установки. Где подробные шаги для Mod Organizer?"
    ]

    for cid in range(1, num_comments + 1):
        mid = random.choice(mod_ids)
        mod_info = mods_lookup.loc[mid]
        uname = random.choice(player_names)
        has_guide = mod_info["has_instructions"]

        # Если инструкции нет, игроки чаще жалуются на проблемы и ставят низкие оценки
        if not has_guide and random.random() < 0.55:
            text = random.choice(issue_texts)
            rating = random.choice([1, 2, 3])
        elif random.random() < 0.70:
            text = random.choice(positive_texts)
            rating = random.choice([4, 5, 5])
        else:
            text = random.choice(neutral_texts)
            rating = random.choice([3, 4])

        up_date = datetime.strptime(mod_info["upload_date"], "%Y-%m-%d")
        comment_date = (up_date + timedelta(days=random.randint(1, 180))).strftime("%Y-%m-%d")

        comments.append({
            "comment_id": cid,
            "mod_id": mid,
            "username": uname,
            "text": text,
            "rating": rating,
            "date": comment_date
        })

    return pd.DataFrame(comments)


def main():
    print("=" * 60)
    print("Генерация упрощенного набора данных для Modify...")
    print(f"Папка сохранения: {OUTPUT_DIR}")
    print("=" * 60)

    # 1. Пользователи
    users_df = generate_users(num_users=300)
    users_path = os.path.join(OUTPUT_DIR, "users.csv")
    users_df.to_csv(users_path, index=False, encoding="utf-8")
    print(f"[OK] users.csv сохранен: {len(users_df)} строк, {len(users_df.columns)} колонок")

    # 2. Моды
    mods_df = generate_mods(users_df, num_mods=600)
    mods_path = os.path.join(OUTPUT_DIR, "mods.csv")
    mods_df.to_csv(mods_path, index=False, encoding="utf-8")
    print(f"[OK] mods.csv сохранен: {len(mods_df)} строк, {len(mods_df.columns)} колонок")

    # 3. Комментарии
    comments_df = generate_comments(mods_df, users_df, num_comments=2000)
    comments_path = os.path.join(OUTPUT_DIR, "comments.csv")
    comments_df.to_csv(comments_path, index=False, encoding="utf-8")
    print(f"[OK] comments.csv сохранен: {len(comments_df)} строк, {len(comments_df.columns)} колонок")

    print("=" * 60)
    print("Генерация успешно завершена!")
    print("=" * 60)


if __name__ == "__main__":
    main()
