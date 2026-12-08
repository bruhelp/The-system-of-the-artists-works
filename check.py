import sqlite3

# Путь к вашей базе данных
DB_PATH = "data/art_gallery.sqlite"

try:
    # Подключаемся к БД
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Запрос 1: Картины
    cursor.execute("SELECT COUNT(*) FROM paints;")
    paints = cursor.fetchone()[0]

    # Запрос 2: Коллекции
    cursor.execute("SELECT COUNT(*) FROM collections;")
    collections = cursor.fetchone()[0]

    print(f"Количество картин в БД: {paints}")
    print(f"Количество коллекций в БД: {collections}")

    conn.close()

except sqlite3.Error as e:
    print(f"Ошибка базы данных: {e}")
