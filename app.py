from flask import Flask, render_template, request, jsonify, redirect, session
import os, sqlite3
from werkzeug.security import generate_password_hash as _gph, check_password_hash

def generate_password_hash(password):
    return _gph(password, method='pbkdf2:sha256')

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'jamil-secret-123')
DB = 'users.db'

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)')
    # Permanent demo account for clients: demo / demo123
    conn.execute('INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)',
                 ('demo', generate_password_hash('demo123')))
    conn.commit()
    conn.close()

init_db()

def generate_content(topic):
    t = topic.lower()
    if "fitness" in t:
        caption = "🔥 No excuses! Your fitness journey starts TODAY! 💪"
    elif "food" in t:
        caption = "🍕 Craving food? You deserve the best! 😋"
    elif "business" in t:
        caption = "💼 Your business empire starts with ONE step! 🚀"
    else:
        caption = f"✨ {topic} is trending! This is your moment! 🔥"
    return {"caption": caption,
            "hashtags": "#viral #trending #fyp #explore #motivation #success",
            "ideas": [f"Top 5 {topic} mistakes", f"How I started {topic}", f"3 {topic} secrets"]}

@app.route('/')
def home():
    return redirect('/generator' if 'user' in session else '/login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u = (request.form.get('username') or '').strip()
        p = (request.form.get('password') or '').strip()
        if not u or not p:
            return "Fill both fields, <a href='/register'>Try again</a>"
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)',
                         (u, generate_password_hash(p)))
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            return "Username taken, <a href='/login'>Go to Login</a>"
        conn.close()
        return redirect('/login')
    return '''<h2>Register</h2><form method="POST">
    Username: <input name="username"><br><br>
    Password: <input type="password" name="password"><br><br>
    <button>Register</button></form>
    <p>Have account? <a href="/login">Login</a></p>'''

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = (request.form.get('username') or '').strip()
        p = (request.form.get('password') or '').strip()
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username=?', (u,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], p):
            session['user'] = u
            return redirect('/generator')
        return "Wrong username or password, <a href='/login'>Try again</a>"
    return '''<h2>Login</h2><form method="POST">
    Username: <input name="username"><br><br>
    Password: <input type="password" name="password"><br><br>
    <button>Login</button></form>
    <p>No account? <a href="/register">Register</a></p>
    <p>Demo: demo / demo123</p>'''

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/generator')
def generator():
    if 'user' not in session:
        return redirect('/login')
    try:
        return render_template('index.html')
    except Exception:
        return f"<h1>Welcome {session['user']}! YOU MADE IT!</h1><p>Generator working.</p><a href='/logout'>Logout</a>"

@app.route('/generate', methods=['POST'])
def gen():
    if 'user' not in session:
        return jsonify({"error": "Please login"}), 401
    data = request.get_json(silent=True) or {}
    return jsonify(generate_content(data.get('topic', 'Fitness')))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)