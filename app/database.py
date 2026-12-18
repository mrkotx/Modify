#импорт csv в database или исправление бд
import sqlite3
import pandas as pd
from pathlib import Path

gen_dir = Path(__file__).resolve().parent.parent

conn = sqlite3.connect(gen_dir / 'db' / 'modify.db')


mods_pd = pd.read_csv(gen_dir / 'data' / 'mods.csv')
users_pd = pd.read_csv(gen_dir / 'data' / 'users.csv', dtype={'password': str})
comments_pd = pd.read_csv(gen_dir / 'data' / 'comments.csv')

mods_pd.to_sql('mods', conn, if_exists='replace', index=False)
users_pd.to_sql('users', conn, if_exists='replace', index=False)
comments_pd.to_sql('comments', conn, if_exists='replace', index=False)

conn.close()
print('done')
