import sqlite3

conn = sqlite3.connect('data/news.db')
cursor = conn.cursor()
try:
    cursor.execute('ALTER TABLE articles ADD COLUMN region TEXT DEFAULT "World"')
    conn.commit()
    print('✅ Region column added successfully.')
except Exception as e:
    print(f'⚠️ Error: {e}')
conn.close()
