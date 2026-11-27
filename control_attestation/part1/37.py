import sqlite3

DB_PATH = 'students.db'


def add_student(name, grade):
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO students (name, grade) VALUES (?, ?)",
            (name, grade)
        )

        conn.commit()
        return True

    except sqlite3.Error:
        conn.rollback()
        return False

    finally:
        conn.close()


def get_all_students():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, grade FROM students")

        rows = cursor.fetchall()

        return [
            (row['id'], row['name'], row['grade'])
            for row in rows
        ]

    except sqlite3.Error:
        conn.rollback()
        return []

    finally:
        conn.close()


def update_grade(student_id, new_grade):
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE students SET grade = ? WHERE id = ?",
            (new_grade, student_id)
        )

        affected = cursor.rowcount
        conn.commit()

        return affected

    except sqlite3.Error:
        conn.rollback()
        return 0

    finally:
        conn.close()


def delete_failing():
    conn = sqlite3.connect(DB_PATH)

    try:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM students WHERE grade < ?",
            (3,)
        )

        affected = cursor.rowcount
        conn.commit()

        return affected

    except sqlite3.Error:
        conn.rollback()
        return 0

    finally:
        conn.close()