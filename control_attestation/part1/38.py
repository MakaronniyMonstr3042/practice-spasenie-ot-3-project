from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)


@app.route('/students', methods=['GET', 'POST'])
def students():

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        grade_raw = request.form.get('grade', '').strip()

        if not name:
            return render_template(
                'students.html',
                students=[],
                error='Имя обязательно'
            )

        try:
            grade = int(grade_raw)
        except ValueError:
            return render_template(
                'students.html',
                students=[],
                error='Оценка должна быть целым числом'
            )

        if not 1 <= grade <= 5:
            return render_template(
                'students.html',
                students=[],
                error='Оценка должна быть от 1 до 5'
            )

        conn = sqlite3.connect('students.db')

        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO students (name, grade) VALUES (?, ?)",
                (name, grade)
            )

            conn.commit()

        except sqlite3.Error as e:
            conn.rollback()
            return render_template(
                'students.html',
                students=[],
                error=str(e)
            )

        finally:
            conn.close()

        return redirect(url_for('students'))

    conn = sqlite3.connect('students.db')

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, grade FROM students")
        students_list = cursor.fetchall()

    except sqlite3.Error as e:
        conn.rollback()
        return render_template(
            'students.html',
            students=[],
            error=str(e)
        )

    finally:
        conn.close()

    return render_template(
        'students.html',
        students=students_list
    )