from fastapi import FastAPI
from fastapi.responses import PlainTextResponse, HTMLResponse
from pathlib import Path
import sqlite3

gen_dir = Path(__file__).resolve().parent.parent

app = FastAPI()

@app.get('/', response_class=HTMLResponse)
def menu(game : str = None, search : str = None):

    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    conn.create_function('MY_LOWER', 1, lambda x: x.lower() if x else x)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT game FROM mods')
    games = cursor.fetchall()

    html = '<h1 style="display: inline-block; margin-right: 20px;"> Modify </h1>'
    html += ('<form action="/" method="get" style="display: inline-block;">'
             '<input type="text" name="search" placeholder="Поиск мода...">'
             '<button type="submit"> Найти </button></form>')
    html += '<a href="/profile" style="float: right;"><button> Профиль </button></a>'
    if search:
        html += '<button onclick="history.back()">Назад</button>'
        cursor.execute("SELECT mod_id, title, game, category FROM mods WHERE MY_LOWER(title) LIKE ?",
                       (f'%{search.lower()}%',))
        mods = cursor.fetchall()
        for mod_id, title, game, category in mods:
            html += f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a></p>'
    elif game:
        html += '<button onclick="history.back()">Назад</button>'
        cursor.execute('SELECT mod_id, title, game, category FROM mods WHERE game = ?', (game,))
        mods = cursor.fetchall()
        for mod_id, title, game, category in mods:
            html += f'<p><a href="/mod?mod_id={mod_id}"><button>{title}</button></a></p>'
    else:
        for obj in games:
            html += f'<p><h1><a href="/?game={obj[0]}"><button>{obj[0]}</button></h1></p>'

    conn.close()
    return html

@app.get('/profile', response_class=HTMLResponse)
def profile(name='Гость'):
    html = f'<h1> Привет, {name}! </h1>'
    html += '<button onclick="history.back()">Назад</button>'
    return html

@app.get('/mod', response_class=HTMLResponse)
def mode(mod_id : int):
    conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')
    cursor = conn.cursor()
    cursor.execute('SELECT title, description, game, category, author, downloads, rating, upload_date FROM mods WHERE mod_id = ?',
                   (mod_id,))
    mod_deploy = cursor.fetchall()
    cursor.execute('SELECT username, text, rating, date FROM comments WHERE mod_id = ?',
                   (mod_id,))
    comments_deploy = cursor.fetchall()

    html = '<h1 style="display: inline-block; margin-right: 20px"> Мод </h1>'
    html += '<button onclick="history.back()">Назад</button>'
    for title, description, game, category, author, downloads, rating, upload_date in mod_deploy:
        html += f'<p><h1>{title}</h1></p>'
        html += f'<p> Игра: {game}</p>'
        html += f'<p> Категория: {category}</p>'
        html += f'<p> Дата обновления: {upload_date}</p>'
        html += f'<p> Автор: {author}</p>'
        html += f'<p> Скачивания: {downloads}</p>'
        html += f'<p> Рейтинг: {rating}</p>'
        html += '<h1> Описание </h1>'
        html += f'<p>{description}</p>'
    html += '<h1> Комментарии </h1>'
    for username, text, rating, date in comments_deploy:
        html += f'<p>{username} Оценка: {rating} Дата: {date}</p>'
        html += f'<p>{text}</p>'
    conn.close()
    return html

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8080)