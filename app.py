from flask import Flask, render_template, request, jsonify, redirect, session
import os, json, urllib.request, sqlite3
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


def ai_generate(topic, platform, tone):
    key = os.environ.get('GROQ_API_KEY')
    if not key:
        return None
    prompt = "Create social media content. Topic: "+topic+". Platform: "+platform+". Tone: "+tone+". Reply with ONLY valid JSON, no markdown, with keys caption, hashtags, and ideas where ideas is a list of 3 strings."
    body = json.dumps({"model":"llama-3.1-8b-instant","messages":[{"role":"user","content":prompt}],"temperature":0.9}).encode()
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=body, headers={"Authorization":"Bearer "+key,"Content-Type":"application/json","User-Agent":"Mozilla/5.0 ai-content-generator","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        text = data["choices"][0]["message"]["content"].strip().strip('`')
        if text.startswith('json'):
            text = text[4:].strip()
        result = json.loads(text)
        result["platform"] = platform
        return result
    except urllib.error.HTTPError as e:
        print("Groq error:", e, e.read().decode()[:300])
    except urllib.error.HTTPError as e:
        print("Groq error:", e, e.read().decode()[:300])
    except Exception as e:
        print("Groq error:", e)
        return None

def generate_content(topic, platform="Instagram", tone="Motivational"):
    ai = ai_generate(topic, platform, tone)
    if ai:
        return ai
    t = topic.lower()
    if "fitness" in t or "gym" in t or "workout" in t:
        base = "Your fitness journey starts with ONE step! 💪"
        tags = "#fitness #gym #workout #health #motivation"
    elif "business" in t or "money" in t:
        base = "Your business empire starts with ONE step! 🚀"
        tags = "#business #entrepreneur #money #success #hustle"
    elif "food" in t or "cooking" in t:
        base = f"This {topic} will make you hungry! 🍽️"
        tags = "#foodie #food #cooking #recipe #yummy"
    else:
        base = f"✨ {topic} is trending! This is your moment! 🔥"
        tags = f"#{topic.replace(' ','')} #viral #trending #explore #motivation"
    if platform == "TikTok":
        caption = f"POV: You finally start {topic} 😳🔥 " + base + " Watch till the end! 👀"
        hashtags = tags + " #fyp #foryou #tiktokmademebuyit"
        ideas = [f"3 {topic} mistakes in 30 seconds", f"Day 1 of {topic} challenge", f"Things nobody tells you about {topic}"]
    elif platform == "X":
        caption = f"{topic}: start small, stay consistent, win big. 🧵👇"
        hashtags = " ".join(tags.split()[:3])
        ideas = [f"A thread: 5 lessons from {topic}", f"Hot take on {topic}", f"Ask your audience about {topic}"]
    elif platform == "LinkedIn":
        caption = f"Lessons from {topic} that changed how I work. Consistency beats motivation, every time. What has {topic} taught you?"
        hashtags = tags + " #leadership #growth #career"
        ideas = [f"My {topic} journey and key lessons", f"3 professional lessons from {topic}", f"Why {topic} matters in business"]
    else:
        caption = base + " Save this post and tag someone who needs it! 📌"
        hashtags = tags + " #reels #instagood #viralpost"
        ideas = [f"Top 5 {topic} mistakes", f"How I started {topic}", f"3 {topic} secrets"]
    if tone == "Funny":
        caption = "😂 " + caption + " No excuses, even my excuses don tire!"
    elif tone == "Professional":
        caption = caption.replace("🔥","").replace("💪","").strip() + " Consistency and strategy deliver results."
    else:
        caption = "🔥 " + caption + " You can do this. Start today!"
    return {"caption": caption, "hashtags": hashtags, "ideas": ideas, "platform": platform}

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
    return render_template('register.html')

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
    return render_template('login.html')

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
    return jsonify(generate_content(data.get('topic', 'Fitness'), data.get('platform', 'Instagram'), data.get('tone', 'Motivational')))

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
