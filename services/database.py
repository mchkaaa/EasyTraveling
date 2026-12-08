import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

DB_NAME = "travel.db"


def init_db():
    """Створює необхідні таблиці бази даних."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()

        # Таблиця користувачів
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                avatar_path TEXT
            )
        """)

        # Таблиця збережених туристичних маршрутів
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS saved_trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                origin TEXT,
                destination TEXT,
                dates TEXT,
                plan_data TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        conn.commit()
    finally:
        conn.close()


def create_user(name, email, password):
    """Додає нового користувача в базу."""
    hashed_password = generate_password_hash(password)

    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, hashed_password)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def verify_user(email, password):
    """Шукає користувача і перевіряє правильність пароля."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, password_hash FROM users WHERE email = ?", (email,))
        user_record = cursor.fetchone()
    finally:
        conn.close()

    if user_record is None:
        return None

    user_id = user_record[0]
    db_password_hash = user_record[1]

    if check_password_hash(db_password_hash, password):
        return user_id
    return None


def check_email_exists(email):
    """Перевіряє, чи вже є такий email у базі."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        return cursor.fetchone() is not None
    finally:
        conn.close()


def update_user_name(user_id, new_name):
    """Оновлює ім'я користувача в профілі."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET name = ? WHERE id = ?", (new_name, user_id))
        conn.commit()
        return True
    except Exception as e:
        print(f"Помилка оновлення імені: {e}")
        return False
    finally:
        conn.close()


def update_user_avatar(user_id, avatar_path):
    """Оновлює шлях до аватарки користувача."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET avatar_path = ? WHERE id = ?", (avatar_path, user_id))
        conn.commit()
        return True
    except Exception as e:
        print(f"Помилка оновлення аватарки: {e}")
        return False
    finally:
        conn.close()


def delete_saved_trip(trip_id):
    """Видаляє збережену подорож."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM saved_trips WHERE id = ?", (trip_id,))
        conn.commit()
        return True
    except Exception as e:
        print(f"Помилка видалення подорожі: {e}")
        return False
    finally:
        conn.close()


def get_user_trips(user_id):
    """Повертає список збережених подорожей користувача."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, origin, destination, dates, plan_data FROM saved_trips WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        return cursor.fetchall()
    finally:
        conn.close()


def update_trip_plan_data(trip_id, plan_data_json):
    """Оновлює JSON-дані плану подорожі (наприклад, стан чек-листа)."""
    conn = sqlite3.connect(DB_NAME)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE saved_trips SET plan_data = ? WHERE id = ?",
            (plan_data_json, trip_id),
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()