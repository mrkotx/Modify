# Modify — Каталог игровых модификаций

Веб-каталог модов для популярных игр (*The Elder Scrolls V: Skyrim, The Witcher 3, Cyberpunk 2077, Fallout 4, Baldur's Gate 3, Stardew Valley, GTA V, Minecraft*) с инструкциями по установке, профилями авторов, комментариями и интеграцией со Steam Store API.

---

## Быстрый запуск

1. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
2. (Опционально) Пересоздайте или сбросьте базу данных `db/modify.db` из CSV-файлов:
   ```bash
   python app/database.py
   ```
3. Запустите веб-сервер:
   ```bash
   python app/main.py
   ```
4. Откройте в браузере: `http://127.0.0.1:8080`  
   Для проверки входа можно использовать любой аккаунт из базы, например: логин `IronForge_45`, пароль `12345` (роль `автор`).

---

## Стек и архитектура

* **Backend:** Python, FastAPI, Uvicorn ([`app/main.py`](app/main.py))
* **База данных:** SQLite ([`db/modify.db`](db/modify.db)), импорт и сброс из CSV через `pandas` ([`app/database.py`](app/database.py))
* **Внешнее API:** публичный Steam Store API ([`app/steam_api.py`](app/steam_api.py)) с кэшированием `lru_cache` — подгружает обложки игр, цены, оценку Metascore и ссылки на страницу в Steam
* **Frontend:** Jinja2Templates + StaticFiles, Bootstrap 5 и кастомный тёмный 8-bit стиль ([`app/templates/`](app/templates/), [`app/static/`](app/static/))
* **Аналитика данных:** Pandas и Matplotlib ([`analytics/analysis.ipynb`](analytics/analysis.ipynb), [`analytics/graphics.py`](analytics/graphics.py))

---

## Основной функционал

* **Каталог игр и модов:** главная страница с вертикальными карточками игр, поиск модов по названию (в том числе внутри выбранной игры, с регистронезависимым поиском на русском языке), фильтр по категориям и сортировка по скачиваниям, рейтингу, дате и названию.
* **Страница мода и скачивание:** описание с инструкцией по установке, карточка игры из Steam API, скачивание `.txt`-файла с описанием и автоувеличением счётчика `downloads`.
* **Аккаунты и профили:** регистрация (`игрок` / `автор`), вход с сохранением сессии в Cookie, страница профиля со списком опубликованных модов.
* **Публикация, удаление и отзывы:** создание и удаление модов (для роли `автор`), добавление и удаление комментариев с автоматическим пересчётом среднего рейтинга мода (`AVG(rating)`).

---

## Версия без фронтенда (`raw-html`)

Первоначальный MVP-прототип бэкенда с минимальным встроенным HTML (без Jinja2 и Bootstrap) сохранён в отдельной Git-ветке `raw-html`:

```bash
git checkout raw-html
```

Для возврата к финальной версии с фронтендом:

```bash
git checkout develop
```

---

## Сгенерированные данные

В папке [`data/`](data/) хранятся 3 связанные CSV-таблицы (исходная генерация с фиксированным `RANDOM_SEED = 42` в [`scripts/generate_data.py`](scripts/generate_data.py)):

| Файл | Описание | Записей | Поля |
| :--- | :--- | :---: | :--- |
| [`data/mods.csv`](data/mods.csv) | Каталог модификаций | 600 | `mod_id`, `title`, `game`, `category`, `author`, `downloads`, `rating`, `has_instructions`, `description`, `upload_date` |
| [`data/comments.csv`](data/comments.csv) | Комментарии и оценки | 2,000 | `comment_id`, `mod_id`, `username`, `text`, `rating`, `date` |
| [`data/users.csv`](data/users.csv) | Пользователи и авторы | 285 | `user_id`, `username`, `role`, `registration_date`, `password` |

Подробное описание полей — в [`docs/data_dictionary.md`](docs/data_dictionary.md).
