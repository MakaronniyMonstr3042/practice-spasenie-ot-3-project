from flask import Flask, render_template, request
import sqlite3

app = Flask(__name__)


@app.route('/books')
def books():
    author = request.args.get('author')

    conn = sqlite3.connect('library.db')

    try:
        cursor = conn.cursor()

        if author:
            cursor.execute(
                "SELECT id, title, author, year FROM books WHERE author = ?",
                (author,)
            )
        else:
            cursor.execute(
                "SELECT id, title, author, year FROM books"
            )

        books_list = cursor.fetchall()

    except sqlite3.Error as e:
        conn.rollback()
        return render_template(
            'books.html',
            books=[],
            error=str(e)
        )

    finally:
        conn.close()

    return render_template(
        'books.html',
        books=books_list
    )