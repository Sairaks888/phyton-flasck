from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect
from datetime import datetime
import re
app = Flask(__name__)
app.secret_key = 'super-secret-key-change-in-production' 
csrf = CSRFProtect(app)
users_db = {}
EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not username or not email or not password:
            flash('Все поля обязательны!', 'error')
            return redirect(url_for('register'))
        if not EMAIL_REGEX.match(email):
            flash('Неверный формат email!', 'error')
            return redirect(url_for('register'))
        if username in users_db:
            flash('Пользователь уже существует!', 'error')
            return redirect(url_for('register'))
        users_db[username] = {
            "email": email,
            "password_hash": generate_password_hash(password),
            "last_login": None 
        }
        flash('Регистрация успешна! Теперь войдите.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = users_db.get(username)
        if user and check_password_hash(user['password_hash'], password):
            session['username'] = username
            now_str = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
            users_db[username]['last_login'] = now_str
            return redirect(url_for('dashboard'))
        else:
            flash('Неверный логин или пароль!', 'error')
            return redirect(url_for('login'))
    return render_template('login.html')
@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        flash('Пожалуйста, войдите в систему.', 'error')
        return redirect(url_for('login'))
    username = session['username']
    if username not in users_db:
        session.pop('username', None)
        flash('Сессия устарела. Пожалуйста, войдите заново.', 'error')
        return redirect(url_for('login'))
    user_data = users_db[username]
    return render_template(
        'dashboard.html', 
        username=username, 
        email=user_data['email'],
        last_login=user_data['last_login'],
        first_letter=username[0].upper() 
    )
@app.route('/change-password', methods=['GET', 'POST'])
def change_password():
    if 'username' not in session:
        return redirect(url_for('login'))
    username = session['username']
    if username not in users_db:
        session.pop('username', None)
        flash('Сессия устарела. Пожалуйста, войдите заново.', 'error')
        return redirect(url_for('login'))
    if request.method == 'POST':
        old_password = request.form.get('old_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')      
        if not check_password_hash(users_db[username]['password_hash'], old_password):
            flash('Старый пароль неверен!', 'error')
            return redirect(url_for('change_password'))
        if new_password != confirm_password:
            flash('Новые пароли не совпадают!', 'error')
            return redirect(url_for('change_password'))
        if len(new_password) < 4:
            flash('Новый пароль слишком короткий (минимум 4 символа)!', 'error')
            return redirect(url_for('change_password'))        
        users_db[username]['password_hash'] = generate_password_hash(new_password)
        flash('Пароль успешно изменен!', 'success')
        return redirect(url_for('dashboard'))
    return render_template('change_password.html')
@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('Вы вышли из аккаунта.', 'success')
    return redirect(url_for('login'))
if __name__ == '__main__':
    app.run(debug=True)