from flask import Flask, render_template, request, redirect, url_for, flash, session
from mysql.connector import connect, Error
import random
import string
from datetime import datetime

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
    """Создает таблицы и заполняет их тестовыми данными"""
    queries = [
        """CREATE TABLE IF NOT EXISTS pass_settings (
            id INT PRIMARY KEY DEFAULT 1,
            min_length INT DEFAULT 4,
            max_length INT DEFAULT 32,
            allow_digits BOOLEAN DEFAULT TRUE,
            allow_lowercase BOOLEAN DEFAULT TRUE,
            allow_uppercase BOOLEAN DEFAULT TRUE,
            allow_special BOOLEAN DEFAULT TRUE,
            special_chars VARCHAR(50) DEFAULT '!@#$%^&*()_+-=',
            generate_count INT DEFAULT 1
        ) DEFAULT CHARSET=utf8mb4""",
        
        """CREATE TABLE IF NOT EXISTS pass_history (
            id INT AUTO_INCREMENT PRIMARY KEY,
            password_val VARCHAR(100) NOT NULL,
            strength VARCHAR(20) NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        ) DEFAULT CHARSET=utf8mb4"""
    ]
    
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor() as cursor:
                for q in queries:
                    cursor.execute(q)
                
               
                cursor.execute("SELECT COUNT(*) FROM pass_settings")
                if cursor.fetchone()[0] == 0:
                    cursor.execute("""
                        INSERT INTO pass_settings (id, min_length, max_length, allow_digits, allow_lowercase, allow_uppercase, allow_special, special_chars, generate_count) 
                        VALUES (1, 4, 32, 1, 1, 1, 1, '!@#$%^&*()_+-=', 1)
                    """)
                    
                    
                    test_passwords = [('1234', 'Слабый'), ('abcdef', 'Средний'), ('aB3!xY9@', 'Сильный'), ('qwerty123', 'Средний')]
                    for pw, strength in test_passwords:
                        cursor.execute("INSERT INTO pass_history (password_val, strength) VALUES (%s, %s)", (pw, strength))
                        
                connection.commit()
    except Error as e:
        print(f"Ошибка инициализации БД: {e}")

def evaluate_strength(password, use_digits, use_lower, use_upper, use_special):
    """Оценка надежности пароля"""
    # Простая эвристика: длина + разнообразие символов
    length_score = len(password)
    
    if length_score < 6:
        return "Слабый"
    if length_score < 10:
        if use_special or (use_digits and (use_lower or use_upper)):
            return "Средний"
        return "Слабый"
    
    if use_special and use_digits and (use_lower or use_upper):
        return "Сильный"
    if use_digits and (use_lower or use_upper):
        return "Средний"
    return "Слабый"

def generate_password(length, use_digits, use_lower, use_upper, use_special, special_chars):
    """Генерация пароля по настройкам"""
    chars = ""
    if use_digits: chars += string.digits
    if use_lower: chars += string.ascii_lowercase
    if use_upper: chars += string.ascii_uppercase
    if use_special: chars += special_chars
    
    if not chars:
        return "" 
        
    return ''.join(random.choice(chars) for _ in range(length))

@app.route('/')
def index():
    settings = {}
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM pass_settings WHERE id = 1")
                settings = cursor.fetchone()
    except Error as e:
        flash(f"Ошибка БД: {e}", "error")
        
    return render_template('index.html', settings=settings)

@app.route('/generate', methods=['POST'])
def generate():
    length = int(request.form.get('length', 8))
    complexity = request.form.get('complexity', 'mixed')
    use_special = 'use_special' in request.form
    
    
    use_digits = complexity in ['digits', 'mixed']
    use_lower = complexity in ['letters', 'mixed']
    use_upper = complexity in ['letters', 'mixed']
    
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT generate_count, special_chars FROM pass_settings WHERE id = 1")
                db_settings = cursor.fetchone()
                count = db_settings['generate_count']
                special_chars = db_settings['special_chars']
                
                generated = []
                for _ in range(count):
                    pwd = generate_password(length, use_digits, use_lower, use_upper, use_special, special_chars)
                    if not pwd:
                        flash("Ошибка: все наборы символов отключены в админке!", "error")
                        return redirect(url_for('index'))
                        
                    strength = evaluate_strength(pwd, use_digits, use_lower, use_upper, use_special)
                    cursor.execute("INSERT INTO pass_history (password_val, strength) VALUES (%s, %s)", (pwd, strength))
                    generated.append({'val': pwd, 'strength': strength})
                
                connection.commit()
                session['last_generated'] = generated
    except Error as e:
        flash(f"Ошибка при генерации: {e}", "error")

    return redirect(url_for('index'))

@app.route('/history')
def history():
    logs = []
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute("SELECT * FROM pass_history ORDER BY created_at DESC")
                logs = cursor.fetchall()
    except Error as e:
        flash(f"Ошибка БД: {e}", "error")
        
    return render_template('history.html', logs=logs)

@app.route('/clear_history', methods=['POST'])
def clear_history():
    try:
        with connect(**DB_CONFIG) as connection:
            with connection.cursor() as cursor:
                cursor.execute("TRUNCATE TABLE pass_history")
                connection.commit()
        session.pop('last_generated', None)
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
                    allow_dig = 1 if 'allow_digits' in request.form else 0
                    allow_low = 1 if 'allow_lowercase' in request.form else 0
                    allow_up = 1 if 'allow_uppercase' in request.form else 0
                    allow_spec = 1 if 'allow_special' in request.form else 0
                    special = request.form.get('special_chars')
                    count = int(request.form.get('generate_count'))
                    
                    cursor.execute("""
                        UPDATE pass_settings 
                        SET min_length = %s, max_length = %s, allow_digits = %s, allow_lowercase = %s, allow_uppercase = %s, allow_special = %s, special_chars = %s, generate_count = %s
                        WHERE id = 1
                    """, (min_len, max_len, allow_dig, allow_low, allow_up, allow_spec, special, count))
                    connection.commit()
                    flash("Настройки успешно обновлены!", "success")
                
                cursor.execute("SELECT * FROM pass_settings WHERE id = 1")
                settings = cursor.fetchone()
                
    except Error as e:
        flash(f"Ошибка БД: {e}", "error")
        settings = {}

    return render_template('admin.html', settings=settings)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)