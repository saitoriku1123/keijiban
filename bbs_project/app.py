from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Board, Thread, Post
from datetime import datetime
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///bbs.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'super-secret-key-999'

db.init_app(app)

@app.before_request
def create_db():
    if not os.path.exists('bbs.db'):
        db.create_all()
        if not Board.query.first():
            db.session.add(Board(title="雑談板", category="一般"))
            db.session.add(Board(title="技術板", category="プログラミング"))
            db.session.add(Board(title="質問板", category="サポート"))
            db.session.commit()

# --- 認証系 ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        if User.query.filter_by(username=username).first():
            flash('そのユーザ名は既に使用されています')
            return redirect(url_for('register'))
        new_user = User(username=username, email=email)
        db.session.add(new_user)
        db.session.commit()
        session['user_id'] = new_user.id
        return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        user = User.query.filter_by(username=username).first()
        if user:
            session['user_id'] = user.id
            return redirect(url_for('index'))
        flash('ユーザが見つかりません')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

# --- 掲示板系 ---
@app.route('/')
def index():
    boards = Board.query.all()
    user = User.query.get(session.get('user_id')) if 'user_id' in session else None
    return render_template('index.html', boards=boards, user=user)

@app.route('/board/<int:board_id>')
def view_board(board_id):
    board = Board.query.get_or_404(board_id)
    threads = Thread.query.filter_by(board_id=board_id).order_by(Thread.created_at.desc()).all()
    user = User.query.get(session.get('user_id')) if 'user_id' in session else None
    return render_template('board.html', board=board, threads=threads, user=user)

@app.route('/board/<int:board_id>/thread/new', methods=['GET', 'POST'])
def create_thread(board_id):
    if 'user_id' not in session: return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        new_thread = Thread(title=title, board_id=board_id, user_id=session['user_id'])
        db.session.add(new_thread)
        db.session.commit()
        db.session.add(Post(content=content, thread_id=new_thread.id, user_id=session['user_id']))
        db.session.commit()
        return redirect(url_for('view_board', board_id=board_id))
    return render_template('create_thread.html', board_id=board_id)

@app.route('/thread/<int:thread_id>', methods=['GET', 'POST'])
def view_thread(thread_id):
    thread = Thread.query.get_or_404(thread_id)
    if request.method == 'POST':
        if 'user_id' not in session: return redirect(url_for('login'))
        content = request.form.get('content')
        parent_id = request.form.get('parent_id') or None
        db.session.add(Post(content=content, thread_id=thread_id, user_id=session['user_id'], parent_id=parent_id))
        db.session.commit()
        return redirect(url_for('view_thread', thread_id=thread_id))
    posts = Post.query.filter_by(thread_id=thread_id).all()
    user = User.query.get(session.get('user_id')) if 'user_id' in session else None
    return render_template('thread.html', thread=thread, posts=posts, user=user)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
