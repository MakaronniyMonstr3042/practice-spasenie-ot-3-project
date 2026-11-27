import sqlite3

DB_PATH = 'library.db'


def add_book(title, author, year):
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO books (title, author, year) VALUES (?, ?, ?)",
            (title, author, year)
        )

        conn.commit()
        return True

    except sqlite3.Error:
        conn.rollback()
        return False

    finally:
        conn.close()


def get_books_by_author(author):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, title, year FROM books WHERE author = ?",
            (author,)
        )

        rows = cursor.fetchall()

        return [
            (row['id'], row['title'], row['year'])
            for row in rows
        ]

    except sqlite3.Error:
        conn.rollback()
        return []

    finally:
        conn.close()


def update_year(book_id, new_year):
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE books SET year = ? WHERE id = ?",
            (new_year, book_id)
        )

        affected = cursor.rowcount
        conn.commit()

        return affected

    except sqlite3.Error:
        conn.rollback()
        return 0

    finally:
        conn.close()


def delete_old_books(before_year):
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM books WHERE year < ?",
            (before_year,)
        )

        affected = cursor.rowcount
        conn.commit()

        return affected

    except sqlite3.Error:
        conn.rollback()
        return 0

    finally:
        conn.close()