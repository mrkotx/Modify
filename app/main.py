from fastapi import FastAPI, Form, Cookie
from fastapi.responses import PlainTextResponse, HTMLResponse, RedirectResponse

from pathlib import Path
from datetime import date
import html as html_lib
import sqlite3
import urllib.parse

try:
    from app.steam_api import get_steam_game_info
except ImportError:
    from steam_api import get_steam_game_info

gen_dir = Path(__file__).resolve().parent.parent

app = FastAPI()


def render_steam_card(game_name: str) -> str:
    steam_info = get_steam_game_info(game_name)
    if not steam_info:
        return ''
    return f'''
    <div style="margin: 10px 0;">
        <img src="{steam_info['image']}" alt="{game_name}" width="320">
        <p>Steam: <b>{steam_info['name']}</b> | Цена в Steam: {steam_info['price']} |
        Metascore: {steam_info['metascore']} |
        <a href="{steam_info['steam_url']}" target="_blank"><button>Открыть в Steam</button></a></p>
    </div>
    <hr>
    '''


SORT_SQL = {
    'downloads': 'ORDER BY downloads DESC',
    'rating': 'ORDER BY rating DESC',
    'date': 'ORDER BY upload_date DESC',
    'title': 'ORDER BY title ASC',
}

SORT_LABELS = [
    (None, 'По умолчанию'),
    ('downloads', 'По скачиваниям'),
    ('rating', 'По рейтингу'),
    ('date', 'По дате'),
    ('title', 'По названию А-Я'),
]


def build_menu_url(game: str = None, search: str = None, sort: str = None, category: str = None) -> str:
    """Собирает URL для каталога с учётом активных фильтров и сортировки."""
    params = {}
    if game:
        params['game'] = game
    if search:
        params['search'] = search
    if category:
        params['category'] = category
    if sort:
        params['sort'] = sort
    if not params:
        return '/'
    return '/?' + urllib.parse.urlencode(params)


# GET
@app.get('/', response_class=HTMLResponse)
def menu(game: str = None, search: str = None, sort: str = None, category: str = None):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    conn.create_function('MY_LOWER', 1, lambda x: x.lower() if x else x)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT game FROM mods')
    games = cursor.fetchall()

    search_placeholder = f'Поиск мода в {game}...' if game else 'Поиск мода...'
    hidden_inputs = ''
    if game:
        hidden_inputs += f'<input type="hidden" name="game" value="{html_lib.escape(game, quote=True)}">'
    if category:
        hidden_inputs += f'<input type="hidden" name="category" value="{html_lib.escape(category, quote=True)}">'
    if sort:
        hidden_inputs += f'<input type="hidden" name="sort" value="{html_lib.escape(sort, quote=True)}">'

    html = '<h1 style="display: inline-block; margin-right: 20px;"><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
    html += (f'<form action="/" method="get" style="display: inline-block;">'
             f'{hidden_inputs}'
             f'<input type="text" name="search" value="{html_lib.escape(search or "", quote=True)}" placeholder="{html_lib.escape(search_placeholder, quote=True)}">'
             '<button type="submit"> Найти </button></form>')
    html += '<a href="/profile" style="float: right;"><button> Профиль </button></a>'

    if search or game or category:
        if game and (search or category):
            html += f'<p><a href="{build_menu_url(game=game, sort=sort)}"><button>Сбросить фильтр</button></a> '
            html += '<a href="/"><button>К играм</button></a></p>'
        else:
            html += '<p><a href="/"><button>Назад</button></a></p>'

        if game:
            html += f'<h2>{html_lib.escape(game)}</h2>'
            html += render_steam_card(game)

        if search:
            scope = f' в игре {html_lib.escape(game)}' if game else ''
            html += f'<p>Поиск{scope}: <b>{html_lib.escape(search)}</b></p>'

        # сортировка
        html += '<p>Сортировка: '
        for sort_key, sort_title in SORT_LABELS:
            url = build_menu_url(game=game, search=search, sort=sort_key, category=category)
            label = f'<b>[{sort_title}]</b>' if sort == sort_key else sort_title
            html += f'<a href="{url}"><button>{label}</button></a> '
        html += '</p>'

        # панель фильтра по категориям
        if game:
            cursor.execute('SELECT DISTINCT category FROM mods WHERE game = ?', (game,))
        else:
            cursor.execute('SELECT DISTINCT category FROM mods')
        categories = [row[0] for row in cursor.fetchall()]

        html += '<p>Категория: '
        all_cat_url = build_menu_url(game=game, search=search, sort=sort, category=None)
        all_cat_label = '<b>[Все]</b>' if not category else 'Все'
        html += f'<a href="{all_cat_url}"><button>{all_cat_label}</button></a> '
        for cat in categories:
            cat_url = build_menu_url(game=game, search=search, sort=sort, category=cat)
            cat_label = f'<b>[{cat}]</b>' if category == cat else cat
            html += f'<a href="{cat_url}"><button>{cat_label}</button></a> '
        html += '</p><hr>'

        # формируем общий SQL запрос с фильтрами и сортировкой
        conditions = []
        params = []
        if game:
            conditions.append('game = ?')
            params.append(game)
        if search:
            conditions.append('MY_LOWER(title) LIKE ?')
            params.append(f'%{search.lower()}%')
        if category:
            conditions.append('category = ?')
            params.append(category)

        where_clause = 'WHERE ' + ' AND '.join(conditions)
        order_clause = SORT_SQL.get(sort, '')
        query = f'SELECT mod_id, title, game, category, downloads, rating, upload_date FROM mods {where_clause} {order_clause}'
        cursor.execute(query, params)
        mods = cursor.fetchall()

        if not mods:
            html += '<p>Моды не найдены.</p>'
        for mod_id, title, mod_game, mod_category, downloads, rating, upload_date in mods:
            html += (f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a> | {mod_game} | '
                     f'Категория: {mod_category} | Оценка: {rating} | Скачиваний: {downloads} | Дата: {upload_date}</p>')
    else:
        for obj in games:
            html += f'<p><h1><a href="{build_menu_url(game=obj[0])}"><button>{obj[0]}</button></a></h1></p>'

    conn.close()
    return html


@app.get('/profile', response_class=HTMLResponse)
def profile(username: str = None, current_user: str = Cookie(default=None)):
    target_user = username or current_user
    if not target_user:
        html = (gen_dir / 'app' / 'templates' / 'auth.html').read_text(encoding='utf-8')
        return html
    else:
        html = '<h1 style="display: inline-block; margin-right: 20px;"><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
        if not username:
            html += '<a href="/"><button>На главную</button></a>'
        else:
            html += '<button onclick="history.back()">Назад</button>'
        html += '<h1> Профиль </h1>'
        conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
        cursor = conn.cursor()
        cursor.execute("SELECT username, role, registration_date FROM users WHERE username = ?", (target_user,))
        info = cursor.fetchall()

        # вывод данных профиля
        for username, role, registration_date in info:
            html += f'<h1> {username} </h1>'
            html += f'<p> {role} </p>'
            html += f'<p> Дата регистрации: {registration_date} </p>'

            # проверка на свой профиль или чужой
            if target_user == current_user:
                if role == 'автор':
                    html += f'<p><a href="/new_mod"><button> Создать мод </button></a></p>'
                html += '<p><a href="/logout"><button>Выйти из аккаунта</button></a></p>'
        cursor.execute("SELECT mod_id, title, game, category, downloads, rating FROM mods WHERE author = ?",
                       (target_user,))
        profile_mods = cursor.fetchall()

        # перечисление модов профиля
        for mod_id, title, game, category, downloads, rating in profile_mods:
            html += (f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a> | {game} | '
                     f'Категория: {category} | Оценка: {rating} | Скачиваний: {downloads}</p>')
        conn.close()
        return html


@app.get('/mod', response_class=HTMLResponse)
def mode(mod_id: int, current_user: str = Cookie(default=None)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT title, description, game, category, author, downloads, rating, upload_date FROM mods WHERE mod_id = ?',
        (mod_id,))
    mod_deploy = cursor.fetchall()
    cursor.execute('SELECT comment_id, username, text, rating, date FROM comments WHERE mod_id = ?',
                   (mod_id,))
    comments_deploy = cursor.fetchall()

    html = '<h1 style="display: inline-block; margin-right: 20px;"><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
    html += '<h2 style="display: inline-block; margin-right: 20px"> Мод </h2>'
    html += '<button onclick="history.back()">Назад</button>'
    html += '<a href="/profile" style="float: right;"><button> Профиль </button></a>'
    for title, description, game, category, author, downloads, rating, upload_date in mod_deploy:
        html += f'<p><h1>{title}</h1></p>'
        html += f'<p> Игра: {game}</p>'
        html += render_steam_card(game)
        html += f'<p> Категория: {category}</p>'
        html += f'<p> Дата обновления: {upload_date}</p>'
        html += f'<p> Автор: <a href="/profile?username={author}"><button> {author} </button></a></p>'
        html += f'<p> Скачивания: {downloads}</p>'
        html += f'<p> Рейтинг: {rating}</p>'
        html += '<h1> Описание </h1>'
        html += f'<p>{description}</p>'
        html += f'<p><a href="/download?mod_id={mod_id}"><button> Скачать </button></a></p>'
        if current_user == author:
            html += f'''<form action="/delete_mod" method="post" style="display: inline;">
                    <input type="hidden" name="mod_id" value="{mod_id}">
                    <button type="submit">Удалить мод</button>
                    </form>'''
    # комментарии
    html += '<h1> Комментарии </h1>'
    if current_user:
        html += f'''
            <form action="/add_comment" method="post">
                <input type="hidden" name="mod_id" value="{mod_id}">
                <p>Вы комментируете как: <b>{current_user}</b></p>
                <p>Оценка: <input type="number" name="rating" min="1" max="5" value="5" required></p>
                <p><textarea name="text" placeholder="Оставьте комментарий..." required></textarea></p>
                <button type="submit">Отправить</button>
            </form>
            '''
    else:
        html += f'<p>Войдите в аккаунт, чтобы оставлять комментарии: <a href="/profile"><button>Войти</button></a></p>'
    for comment_id, username, text, rating, time in comments_deploy:
        html += f'<p><a href="/profile?username={username}"><button>{username}</button></a> Оценка: {rating} Дата: {time}</p>'
        html += f'<p>{text}</p>'
        if username == current_user:
            html += f'''<form action="/delete_comm" method="post" style="display: inline;">
                    <input type="hidden" name="comment_id" value="{comment_id}">
                    <input type="hidden" name="mod_id" value="{mod_id}">
                    <button type="submit">Удалить</button>
                    </form>'''
    conn.close()
    return html


@app.get("/new_mod", response_class=HTMLResponse)
def new_mod(current_user: str = Cookie(default=None)):
    if not current_user:
        return RedirectResponse(url="/profile", status_code=303)
    return (gen_dir / 'app' / 'templates' / 'new_mod.html').read_text(encoding='utf-8')


@app.get('/download')
def download(mod_id: int):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()

    # обновляем скачивания, собираем txt файл для скачивания
    cursor.execute("UPDATE mods SET downloads = downloads + 1 WHERE mod_id = ?", (mod_id,))
    conn.commit()
    cursor.execute("SELECT title, author, game, description FROM mods WHERE mod_id = ?", (mod_id,))
    mod = cursor.fetchone()
    conn.close()
    title, author, game, desc = mod
    file = f'Название: {title}\n Автор: {author}\n Игра: {game}\n Описание и установка:\n {desc}'
    return PlainTextResponse(content=file, headers={"Content-Disposition": f"attachment; filename=mod_{mod_id}.txt"})


# POST
@app.post('/register', response_class=HTMLResponse)
def register(username: str = Form(...),
             password: str = Form(...),
             role: str = Form(...)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()

    # проверка на занятость ника
    cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        return ('<h1><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
                '<h2>Такой логин уже занят!</h2>'
                '<a href="/profile"><button>Попробовать снова</button></a> '
                '<a href="/"><button>На главную</button></a>')

    # регистрация
    cursor.execute("SELECT MAX(user_id) FROM users")
    new_id = cursor.fetchone()[0] + 1
    today = str(date.today())
    cursor.execute("INSERT INTO users (user_id, username, password, role, registration_date) VALUES (?, ?, ?, ?, ?)",
                   (new_id, username, password, role, today))
    conn.commit()
    conn.close()
    response = RedirectResponse(url="/profile", status_code=303)
    response.set_cookie(key='current_user', value=username)
    return response


@app.post('/login', response_class=HTMLResponse)
def login(username: str = Form(...),
          password: str = Form(...)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute("SELECT username, password FROM users WHERE username = ?"
                   " AND password = ?", (username, password))
    if cursor.fetchall():
        response = RedirectResponse(url='/profile', status_code=303)
        response.set_cookie(key='current_user', value=username)
        conn.commit()
        conn.close()
        return response
    else:
        conn.close()
        return ('<h1><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
                '<h2>Неверный логин или пароль!</h2>'
                '<a href="/profile"><button>Попробовать снова</button></a> '
                '<a href="/"><button>На главную</button></a>')


@app.get('/logout')
def logout():
    response = RedirectResponse(url='/', status_code=303)
    response.delete_cookie(key='current_user')
    return response


@app.post('/add_mod')
def add_mod(current_user: str = Cookie(default=None),
            title: str = Form(...),
            game: str = Form(...),
            category: str = Form(...),
            desc: str = Form(...),
            has_instructions: bool = Form(False)):
    if not current_user:
        return RedirectResponse(url='/profile', status_code=303)
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    rating = 0
    downloads = 0
    today = str(date.today())
    new_id = cursor.execute("SELECT MAX(mod_id) FROM mods").fetchone()[0] + 1
    cursor.execute(
        "INSERT INTO mods (mod_id, title, game, category, author, description, has_instructions, rating, downloads, upload_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (new_id, title, game, category, current_user, desc, int(has_instructions), rating, downloads, today))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/profile", status_code=303)


@app.post('/add_comment')
def add_comment(mod_id: int = Form(...),
                current_user: str = Cookie(default=None),
                rating: int = Form(...),
                text: str = Form(...)):
    if not current_user:
        return RedirectResponse(url='/profile', status_code=303)

    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()

    cursor.execute("SELECT MAX(comment_id) FROM comments")
    new_id = cursor.fetchone()[0] + 1
    today = str(date.today())
    cursor.execute("INSERT INTO comments (comment_id, mod_id, username, rating, text, date) VALUES (?, ?, ?, ?, ?, ?)",
                   (new_id, mod_id, current_user, rating, text, today))

    # пересчет рейтинга
    cursor.execute("SELECT ROUND(AVG(rating), 2) FROM comments WHERE mod_id = ?", (mod_id,))
    new_avg_rate = cursor.fetchone()[0] or 0
    cursor.execute("UPDATE mods SET rating = ? WHERE mod_id = ?", (new_avg_rate, mod_id))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f'/mod?mod_id={mod_id}', status_code=303)


@app.post('/delete_mod')
def delete_mod(current_user=Cookie(default=None),
               mod_id: int = Form(...)):
    if not current_user:
        return RedirectResponse(url='/profile', status_code=303)
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM mods WHERE mod_id = ? AND author = ?", (mod_id, current_user))
    if cursor.rowcount > 0:
        cursor.execute("DELETE FROM comments WHERE mod_id = ?", (mod_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url='/profile', status_code=303)


@app.post('/delete_comm')
def delete_comm(current_user=Cookie(default=None),
                comment_id: int = Form(...),
                mod_id: int = Form(...)):
    if not current_user:
        return RedirectResponse(url='/profile', status_code=303)
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM comments WHERE username = ? AND comment_id = ?",
                   (current_user, comment_id))
    # пересчет рейтинга
    cursor.execute("SELECT ROUND(AVG(rating), 2) FROM comments WHERE mod_id = ?", (mod_id,))
    new_avg_rate = cursor.fetchone()[0] or 0
    cursor.execute("UPDATE mods SET rating = ? WHERE mod_id = ?", (new_avg_rate, mod_id))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f'/mod?mod_id={mod_id}', status_code=303)


if __name__ == '__main__':
    import uvicorn

    uvicorn.run(app, host='127.0.0.1', port=8080)
