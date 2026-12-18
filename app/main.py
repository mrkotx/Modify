from fastapi import FastAPI, Form, Cookie, Request
from fastapi.responses import PlainTextResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from pathlib import Path
from datetime import date
import sqlite3
import urllib.parse

try:
    from app.steam_api import get_steam_game_info, get_game_cover
except ImportError:
    from steam_api import get_steam_game_info, get_game_cover

gen_dir = Path(__file__).resolve().parent.parent

app = FastAPI()
app.mount('/static', StaticFiles(directory=gen_dir / 'app' / 'static'), name='static')
templates = Jinja2Templates(directory=gen_dir / 'app' / 'templates')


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


def build_menu_url(game: str = None,
                   search: str = None,
                   sort: str = None,
                   category: str = None) -> str:
    # собирает url для каталога с учётом активных фильтров и сортировки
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


templates.env.globals['build_menu_url'] = build_menu_url


# GET
@app.get('/', response_class=HTMLResponse)
def menu(request: Request,
         game: str = None,
         search: str = None,
         sort: str = None,
         category: str = None,
         current_user: str = Cookie(default=None)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    conn.create_function('MY_LOWER', 1, lambda x: x.lower() if x else x)
    cursor = conn.cursor()

    if search or game or category:
        # панель фильтра по категориям
        if game:
            cursor.execute('SELECT DISTINCT category FROM mods WHERE game = ?', (game,))
        else:
            cursor.execute('SELECT DISTINCT category FROM mods')
        categories = [row[0] for row in cursor.fetchall()]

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
        query = f'SELECT mod_id, title, game, category, downloads, rating, upload_date, author, has_instructions FROM mods {where_clause} {order_clause}'
        cursor.execute(query, params)
        mods = cursor.fetchall()
        steam_info = get_steam_game_info(game) if game else None
        conn.close()

        return templates.TemplateResponse(request=request, name='index.html', context={
            'current_user': current_user,
            'game': game,
            'search': search,
            'sort': sort,
            'category': category,
            'sort_labels': SORT_LABELS,
            'categories': categories,
            'mods': mods,
            'steam_info': steam_info,
            'games_cards': None,
        })
    else:
        cursor.execute('SELECT game, COUNT(*) FROM mods GROUP BY game')
        games = cursor.fetchall()
        games_cards = [(obj[0], obj[1], get_game_cover(obj[0])) for obj in games]
        conn.close()

        return templates.TemplateResponse(request=request, name='index.html', context={
            'current_user': current_user,
            'game': None,
            'search': None,
            'sort': None,
            'category': None,
            'games_cards': games_cards,
        })


@app.get('/profile', response_class=HTMLResponse)
def profile(request: Request, username: str = None, current_user: str = Cookie(default=None)):
    target_user = username or current_user
    if not target_user:
        return templates.TemplateResponse(request=request, name='auth.html', context={
            'current_user': None,
            'error': None,
            'active_tab': 'login',
            'game': None,
            'search': None,
            'sort': None,
            'category': None,
        })
    else:
        conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
        cursor = conn.cursor()
        cursor.execute("SELECT username, role, registration_date FROM users WHERE username = ?", (target_user,))
        info = cursor.fetchall()
        cursor.execute("SELECT mod_id, title, game, category, downloads, rating FROM mods WHERE author = ?",
                       (target_user,))
        profile_mods = cursor.fetchall()
        conn.close()

        return templates.TemplateResponse(request=request, name='profile.html', context={
            'current_user': current_user,
            'target_user': target_user,
            'username_param': username,
            'info': info,
            'profile_mods': profile_mods,
            'game': None,
            'search': None,
            'sort': None,
            'category': None,
        })


@app.get('/mod', response_class=HTMLResponse)
def mode(request: Request, mod_id: int, current_user: str = Cookie(default=None)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT title, description, game, category, author, downloads, rating, upload_date, has_instructions FROM mods WHERE mod_id = ?',
        (mod_id,))
    mod_deploy = cursor.fetchall()
    cursor.execute('SELECT comment_id, username, text, rating, date FROM comments WHERE mod_id = ?',
                   (mod_id,))
    comments_deploy = cursor.fetchall()
    conn.close()

    mod_game = mod_deploy[0][2] if mod_deploy else None
    steam_info = get_steam_game_info(mod_game) if mod_game else None

    return templates.TemplateResponse(request=request, name='mod.html', context={
        'current_user': current_user,
        'mod_id': mod_id,
        'mod_deploy': mod_deploy,
        'comments_deploy': comments_deploy,
        'steam_info': steam_info,
        'game': mod_game,
        'search': None,
        'sort': None,
        'category': None,
    })


@app.get("/new_mod", response_class=HTMLResponse)
def new_mod(request: Request, current_user: str = Cookie(default=None)):
    if not current_user:
        return RedirectResponse(url="/profile", status_code=303)
    return templates.TemplateResponse(request=request, name='new_mod.html', context={
        'current_user': current_user,
        'game': None,
        'search': None,
        'sort': None,
        'category': None,
    })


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
def register(request: Request,
             username: str = Form(...),
             password: str = Form(...),
             role: str = Form(...)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()

    # проверка на занятость ника
    cursor.execute("SELECT username FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        return templates.TemplateResponse(request=request, name='auth.html', context={
            'current_user': None,
            'error': 'Такой логин уже занят!',
            'active_tab': 'register',
            'game': None,
            'search': None,
            'sort': None,
            'category': None,
        })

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
def login(request: Request,
          username: str = Form(...),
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
        return templates.TemplateResponse(request=request, name='auth.html', context={
            'current_user': None,
            'error': 'Неверный логин или пароль!',
            'active_tab': 'login',
            'game': None,
            'search': None,
            'sort': None,
            'category': None,
        })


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
