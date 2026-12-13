from flask import Flask, request, redirect, session
app = Flask(__name__)
app.secret_key = 'jamil-secret-123'
users = {}
@app.route('/')
def home():
    return redirect('/login')
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u = request.form.get('username').strip()
        p = request.form.get('password').strip()
        if u in users:
            return "Username taken, <a href='/login'>Go to Login</a>"
        users[u] = p
        return redirect('/login')
    return '<h2>Register</h2><form method="POST">Username: <input name="username"><br><br>Password: <input type="password" name="password"><br><br><button>Register</button></form>'
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username').strip()
        p = request.form.get('password').strip()
        if u in users and users[u] == p:
            session['user'] = u
            return redirect('/generator')
        return "Wrong username or password, <a href='/login'>Try again</a>"
    return '<h2>Login</h2><form method="POST">Username: <input name="username"><br><br>Password: <input type="password" name="password"><br><br><button>Login</button></form>'
@app.route('/generator')
def generator():
    if 'user' not in session:
        return redirect('/login')
    return f"<h1>Welcome {session['user']}! YOU MADE IT!</h1>"
if __name__ == '__main__':
    app.run(debug=True)
