import matplotlib.pyplot as plt
import pandas as pd
# График 1
pd_mods = pd.read_csv('../data/mods.csv')
pd_mods['game'] = pd_mods['game'].replace('The Elder Scrolls V: Skyrim', 'Skyrim')
pd_sorted = pd_mods.groupby('game')['downloads'].sum().sort_values()
plt.figure(figsize=(15, 6))
plt.bar(pd_sorted.index, pd_sorted.values)
plt.title('Соотношение игр и количества скачанных модов на них')
plt.xlabel('Игры')
plt.ylabel('Скачивания')
plt.grid()
plt.show()

# График 2
avg = pd_mods.groupby('has_instructions')['rating'].mean().round(2)
labels = ['Без инструкции', 'С инструкцией']
values = [avg[False], avg[True]]
plt.ylim(0, 5)
for i in range(len(values)):
    plt.text(i, values[i]+0.1, values[i], ha = 'center')
plt.bar(labels, values)
plt.title('Соотношение рейтингов с учетом наличия инструкции')
plt.xlabel('Инструкция')
plt.ylabel('Рейтинг')
plt.grid()
plt.show()

# График 3
pd_comms = pd.read_csv('../data/comments.csv')
merged = pd_comms.merge(pd_mods[['mod_id', 'has_instructions']], on='mod_id')
avg = merged.groupby('has_instructions')['rating'].mean().round(2)
values = [avg[False], avg[True]]
plt.bar(labels, values)
plt.title('Соотношение оценок всех модов с учетом наличия инструкции')
plt.xlabel('Инструкция')
plt.ylabel('Оценка')
for i in range(len(values)):
    plt.text(i, values[i]+0.1, values[i], ha='center')
plt.grid()
plt.show()

# График 4
category_mods = pd_mods['category'].value_counts()
plt.pie(category_mods.values, labels=category_mods.index)
plt.show()

# График 5
mod_counts = pd_mods.groupby('category').size()
avg_dl = pd_mods.groupby('category')['downloads'].mean().round(2)
plt.scatter(mod_counts, avg_dl)
for i, category in enumerate(mod_counts.index):
    plt.text(mod_counts.iloc[i], avg_dl.iloc[i], category)
plt.xlabel('Количество модов')
plt.ylabel('Средние скачивания')
plt.title('Предложение vs Спрос')
plt.grid()
plt.show()