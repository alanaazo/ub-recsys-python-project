from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'


# Database initialization
def init_db():
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            name TEXT,
            middle_name TEXT,
            last_name TEXT,
            birthday TEXT,
            nationality TEXT,
            quiz_completed INTEGER DEFAULT 0
        )
    """)
    
    # Quiz responses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_responses (
            user_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            answer TEXT NOT NULL,
            PRIMARY KEY (user_id, question_id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
    
    # Recommendations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            movie TEXT NOT NULL,
            UNIQUE(user_id, movie),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()


# Helper functions
def get_db_connection():
    return sqlite3.connect("users.db")


@app.route('/')
def welcome():
    return render_template('welcome.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, quiz_completed FROM users WHERE username = ? AND password = ?", (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user_id'] = user[0]
            if user[1]:  # Quiz completed
                return redirect(url_for('recommendations'))
            return redirect(url_for('questionnaire'))
        else:
            flash("Invalid username or password.", "error")
            return redirect(url_for('login'))

    return render_template('login.html')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (username, email, password))
            conn.commit()
            flash("Account created successfully! Please log in.", "success")
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash("Username or email already exists.", "error")
        finally:
            conn.close()

    return render_template('signup.html')


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user:
            session['reset_user_id'] = user[0]
            flash("Email verified! Please reset your password.", "info")
            return redirect(url_for('reset_password'))
        else:
            flash("Email not found.", "error")

    return render_template('forgot_password.html')


@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if 'reset_user_id' not in session:
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        if new_password == confirm_password:
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET password = ? WHERE id = ?", (new_password, session['reset_user_id']))
            conn.commit()
            conn.close()
            session.pop('reset_user_id')
            flash("Password reset successfully!", "success")
            return redirect(url_for('login'))
        else:
            flash("Passwords do not match.", "error")

    return render_template('reset_password.html')


questions = [
    {"id": 1, "question": "What is your preferred movie duration?", "options": ["90 mins", "120 mins", "150 mins"]},
    {"id": 2, "question": "What genre do you prefer?", "options": ["Action", "Romance", "Comedy", "Thriller", "Horror"]},
    {"id": 3, "question": "Which actor would you like to see?", "options": ["Leonardo DiCaprio", "Scarlett Johansson", "Tom Cruise", "Meryl Streep"]},
    {"id": 4, "question": "What vibe are you looking for?", "options": ["Exciting", "Romantic", "Chill", "Mysterious", "Scary"]}
]


@app.route('/questionnaire', methods=['GET', 'POST'])
def questionnaire():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        question_id = int(request.form.get('question_id'))
        answer = request.form.get('answer')
        cursor.execute("INSERT OR REPLACE INTO quiz_responses (user_id, question_id, answer) VALUES (?, ?, ?)", (user_id, question_id, answer))
        conn.commit()

        next_question_index = question_id
        if next_question_index < len(questions):
            return render_template('questionnaire.html', question=questions[next_question_index])
        else:
            cursor.execute("UPDATE users SET quiz_completed = 1 WHERE id = ?", (user_id,))
            conn.commit()
            return redirect(url_for('recommendations'))

    return render_template('questionnaire.html', question=questions[0])


@app.route('/recommendations')
def recommendations():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT answer FROM quiz_responses WHERE user_id = ?", (user_id,))
    answers = cursor.fetchall()

    sample_recommendations = [
        {"title": "Inception", "description": "A mind-bending thriller by Christopher Nolan."},
        {"title": "Titanic", "description": "A romantic epic by James Cameron."}
    ]
    conn.close()

    return render_template('recommendations.html', recommendations=sample_recommendations, answers=answers)


@app.route('/update-profile', methods=['GET', 'POST'])
def update_profile():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT username, email, name, middle_name, last_name, birthday, nationality FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        cursor.execute("""
            UPDATE users SET username = ?, email = ? WHERE id = ?
        """, (username, email, user_id))
        conn.commit()
        flash("Profile updated successfully!", "success")
        return redirect(url_for('recommendations'))

    conn.close()
    return render_template('update_profile.html', user=user)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('welcome'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
