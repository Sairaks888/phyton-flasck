from flask import Flask, render_template, request, redirect, url_for, flash, session
from mysql.connector import connect, Error
import random

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_flash'

DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'test',
    'charset': 'utf8mb4',
    'use_unicode': True,
    'collation': 'utf8mb4_general_ci'
}

def init_db():
    queries = [
        """CREATE TABLE IF NOT EXISTS settings (
            id INT PRIMARY KEY DEFAULT 1,
            min_length INT DEFAULT 4,
            max_length INT DEFAULT 20,
            allowed_chars VARCHAR(255) DEFAULT 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_',
            generate_count INT DEFAULT 1
        ) DEFAULT CHARSET=utf8mb4""",
        
        """CREATE TABLE IF NOT EXISTS history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            login VARCHAR(100) NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) DEFAULT CHARSET=utf8mb4"""
    ]
    
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor() as cursor:
                for q in queries:
                    cursor.execute(q)
                
                cursor.execute("SELECT COUNT(*) FROM settings")
                if cursor.fetchone()[0] == 0:
                    cursor.execute("""
                        INSERT INTO settings (id, min_length, max_length, allowed_chars, generate_count) 
                        VALUES (1, 4, 20, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_', 1)
                    """)
                    
                    test_logins = ['user123', 'ivan_2024', 'xXx_007', 'Alexey', 'k3nT_27']
                    for login in test_logins:
                        cursor.execute("INSERT INTO history (login) VALUES (%s)", (login,))
                        
                connection.commit()
    except Error as e:
        print(f"Ошибка инициализации БД: {e}")

def generate_login(length, required_chars):
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT allowed_chars FROM settings WHERE id = 1")
                allowed = cursor.fetchone()['allowed_chars']
    except:
        allowed = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_'
    
    req = required_chars[:length]
    remaining_length = length - len(req)
    random_part = ''.join(random.choice(allowed) for _ in range(remaining_length))
    
   
    result_list = list(req + random_part)
    random.shuffle(result_list)
    
    return ''.join(result_list)

@app.route('/')
def index():
    settings = {}
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM settings WHERE id = 1")
                settings = cursor.fetchone()
    except Error as e:
        flash(f"Ошибка БД: {e}", "error")
        
    return render_template('index.html', settings=settings)

@app.route('/generate', methods=['POST'])
def generate():
    length = int(request.form.get('length', 8))
    required_chars = request.form.get('required_chars', '').strip()
    
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT generate_count FROM settings WHERE id = 1")
                count = cursor.fetchone()[0]
                
                generated = []
                for _ in range(count):
                    login = generate_login(length, required_chars)
                    cursor.execute("INSERT INTO history (login) VALUES (%s)", (login,))
                    generated.append(login)
                
                connection.commit()
                flash(f"Успешно сгенерировано: {', '.join(generated)}", "success")
    except Error as e:
        flash(f"Ошибка при генерации: {e}", "error")

    return redirect(url_for('index'))

@app.route('/history')
def history():
    logs = []
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM history ORDER BY created_at DESC")
                logs = cursor.fetchall()
    except Error as e:
        flash(f"Ошибка БД: {e}", "error")
        
    return render_template('history.html', logs=logs)

@app.route('/clear_history', methods=['POST'])
def clear_history():
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor() as cursor:
                cursor.execute("TRUNCATE TABLE history")
                connection.commit()
        flash("История очищена!", "success")
    except Error as e:
        flash(f"Ошибка при очистке: {e}", "error")
    return redirect(url_for('history'))

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                if request.method == 'POST':
                    min_len = int(request.form.get('min_length'))
                    max_len = int(request.form.get('max_length'))
                    allowed = request.form.get('allowed_chars')
                    count = int(request.form.get('generate_count'))
                    
                    cursor.execute("""
                        UPDATE settings 
                        SET min_length = %s, max_length = %s, allowed_chars = %s, generate_count = %s
                        WHERE id = 1
                    """, (min_len, max_len, allowed, count))
                    connection.commit()
                    flash("Настройки успешно обновлены!", "success")
                
                cursor.execute("SELECT * FROM settings WHERE id = 1")
                settings = cursor.fetchone()
                
    except Error as e:
        flash(f"Ошибка БД: {e}", "error")
        settings = {}

    return render_template('admin.html', settings=settings)

if __name__ == '__main__':
    init_db() 
    app.run(debug=True)