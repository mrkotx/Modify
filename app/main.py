from fastapi import FastAPI, Form, Cookie
from fastapi.responses import PlainTextResponse, HTMLResponse, RedirectResponse

from pathlib import Path
from datetime import date
import sqlite3

gen_dir = Path(__file__).resolve().parent.parent

app = FastAPI()


# GET
@app.get('/', response_class=HTMLResponse)
def menu(game: str = None, search: str = None):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    conn.create_function('MY_LOWER', 1, lambda x: x.lower() if x else x)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT game FROM mods')
    games = cursor.fetchall()

    html = '<h1 style="display: inline-block; margin-right: 20px;"><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
    html += ('<form action="/" method="get" style="display: inline-block;">'
             '<input type="text" name="search" placeholder="Поиск мода...">'
             '<button type="submit"> Найти </button></form>')
    html += '<a href="/profile" style="float: right;"><button> Профиль </button></a>'
    if search:
        html += '<a href="/"><button>Назад</button></a>'
        cursor.execute("SELECT mod_id, title, game, category, downloads, rating FROM mods WHERE MY_LOWER(title) LIKE ?",
                       (f'%{search.lower()}%',))
        mods = cursor.fetchall()
        for mod_id, title, game, category, downloads, rating in mods:
            html += (f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a> | {game} | '
                     f'Категория: {category} | Оценка: {rating} | Скачиваний: {downloads}</p>')
    elif game:
        html += '<a href="/"><button>Назад</button></a>'
        cursor.execute('SELECT mod_id, title, game, category, downloads, rating FROM mods WHERE game = ?', (game,))
        mods = cursor.fetchall()
        for mod_id, title, game, category, downloads, rating in mods:
            html += (f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a> | {game} | '
                     f'Категория: {category} | Оценка: {rating} | Скачиваний: {downloads}</p>')
    else:
        for obj in games:
            html += f'<p><h1><a href="/?game={obj[0]}"><button>{obj[0]}</button></a></h1></p>'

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
        for username, role, registration_date in info:
            html += f'<h1> {username} </h1>'
            html += f'<p> {role} </p>'
            html += f'<p> Дата регистрации: {registration_date} </p>'
            if target_user == current_user:
                html += '<p><a href="/logout"><button>Выйти из аккаунта</button></a></p>'
        cursor.execute("SELECT mod_id, title, game, category, downloads, rating FROM mods WHERE author = ?",
                       (target_user,))
        profile_mods = cursor.fetchall()
        for mod_id, title, game, category, downloads, rating in profile_mods:
            html += (f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a> | {game} | '
                     f'Категория: {category} | Оценка: {rating} | Скачиваний: {downloads}</p>')
        conn.close()
        return html


@app.get('/mod', response_class=HTMLResponse)
def mode(mod_id: int, current_user : str = Cookie(default=None)):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT title, description, game, category, author, downloads, rating, upload_date FROM mods WHERE mod_id = ?',
        (mod_id,))
    mod_deploy = cursor.fetchall()
    cursor.execute('SELECT username, text, rating, date FROM comments WHERE mod_id = ?',
                   (mod_id,))
    comments_deploy = cursor.fetchall()

    html = '<h1 style="display: inline-block; margin-right: 20px;"><a href="/" style="text-decoration: none; color: black;">Modify</a></h1>'
    html += '<h2 style="display: inline-block; margin-right: 20px"> Мод </h2>'
    html += '<button onclick="history.back()">Назад</button>'
    for title, description, game, category, author, downloads, rating, upload_date in mod_deploy:
        html += f'<p><h1>{title}</h1></p>'
        html += f'<p> Игра: {game}</p>'
        html += f'<p> Категория: {category}</p>'
        html += f'<p> Дата обновления: {upload_date}</p>'
        html += f'<p> Автор: <a href="/profile?username={author}"><button> {author} </button></a></p>'
        html += f'<p> Скачивания: {downloads}</p>'
        html += f'<p> Рейтинг: {rating}</p>'
        html += '<h1> Описание </h1>'
        html += f'<p>{description}</p>'
        html += f'<p><a href="/download?mod_id={mod_id}"><button> Скачать </button></a></p>'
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
    for username, text, rating, time in comments_deploy:
        html += f'<p><a href="/profile?username={username}"><button>{username}</button></a> Оценка: {rating} Дата: {time}</p>'
        html += f'<p>{text}</p>'
    conn.close()
    return html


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
def login(username : str = Form(...),
          password : str = Form(...)):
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

    cursor.execute("SELECT ROUND(AVG(rating), 2) FROM comments WHERE mod_id = ?", (mod_id,))
    new_avg_rate = cursor.fetchone()[0]
    cursor.execute("UPDATE mods SET rating = ? WHERE mod_id = ?", (new_avg_rate, mod_id))
    conn.commit()
    conn.close()
    return RedirectResponse(url=f'/mod?mod_id={mod_id}', status_code=303)


if __name__ == '__main__':
    import uvicorn

    uvicorn.run(app, host='127.0.0.1', port=8080)
