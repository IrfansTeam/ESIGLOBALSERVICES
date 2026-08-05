import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'esi-global-services-secret-key-2024')
app.config['UPLOAD_FOLDER'] = 'static/images'
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # 2MB max file size

# Initialize extensions
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'

DATABASE = 'database.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                full_name TEXT,
                phone TEXT,
                location TEXT,
                bio TEXT,
                skills TEXT,
                role TEXT DEFAULT 'user',
                profile_image TEXT DEFAULT 'default.png',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS skill_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                category TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            );
        """)

        # Create default admin if not exists
        cursor = db.execute("SELECT * FROM users WHERE username = ?", ('admin',))
        if cursor.fetchone() is None:
            hashed_pw = bcrypt.generate_password_hash('admin123').decode('utf-8')
            db.execute("""
                INSERT INTO users (username, email, password, full_name, role, bio)
                VALUES (?, ?, ?, ?, ?, ?)
            """, ('admin', 'admin@esi.com', hashed_pw, 'Administrator', 'admin', 'System Administrator'))

        db.commit()
        print("Database initialized!")

class User(UserMixin):
    def __init__(self, id, username, email, password, full_name, phone, location, bio, skills, role, profile_image, created_at):
        self.id = id
        self.username = username
        self.email = email
        self.password = password
        self.full_name = full_name
        self.phone = phone
        self.location = location
        self.bio = bio
        self.skills = skills
        self.role = role
        self.profile_image = profile_image
        self.created_at = created_at

@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user:
        return User(**dict(user))
    return None

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required!', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# ==================== ROUTES ====================

@app.route('/')
def index():
    db = get_db()
    posts = db.execute("""
        SELECT sp.*, u.username, u.full_name, u.profile_image 
        FROM skill_posts sp 
        JOIN users u ON sp.user_id = u.id 
        ORDER BY sp.created_at DESC LIMIT 10
    """).fetchall()
    total_users = db.execute("SELECT COUNT(*) as count FROM users").fetchone()['count']
    total_posts = db.execute("SELECT COUNT(*) as count FROM skill_posts").fetchone()['count']
    return render_template('index.html', posts=posts, total_users=total_users, total_posts=total_posts)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        full_name = request.form['full_name'].strip()

        if not username or not email or not password:
            flash('All fields are required!', 'danger')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('register'))

        if len(password) < 6:
            flash('Password must be at least 6 characters!', 'danger')
            return redirect(url_for('register'))

        db = get_db()

        if db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone():
            flash('Username already taken!', 'danger')
            return redirect(url_for('register'))

        if db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone():
            flash('Email already registered!', 'danger')
            return redirect(url_for('register'))

        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')

        db.execute("""
            INSERT INTO users (username, email, password, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        """, (username, email, hashed_pw, full_name, 'user'))
        db.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        db = get_db()
        user_data = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

        if user_data and bcrypt.check_password_hash(user_data['password'], password):
            user = User(**dict(user_data))
            login_user(user, remember=True)
            flash(f'Welcome back, {user.full_name or user.username}!', 'success')

            next_page = request.args.get('next')
            if user.role == 'admin':
                return redirect(next_page or url_for('admin_dashboard'))
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'danger')

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    db = get_db()

    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))

    my_posts = db.execute("""
        SELECT * FROM skill_posts WHERE user_id = ? ORDER BY created_at DESC
    """, (current_user.id,)).fetchall()

    all_posts = db.execute("""
        SELECT sp.*, u.username, u.full_name 
        FROM skill_posts sp 
        JOIN users u ON sp.user_id = u.id 
        WHERE sp.user_id != ?
        ORDER BY sp.created_at DESC LIMIT 20
    """, (current_user.id,)).fetchall()

    return render_template('dashboard.html', my_posts=my_posts, all_posts=all_posts)

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    db = get_db()
    users = db.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    posts = db.execute("""
        SELECT sp.*, u.username FROM skill_posts sp 
        JOIN users u ON sp.user_id = u.id 
        ORDER BY sp.created_at DESC
    """).fetchall()

    stats = {
        'total_users': len(users),
        'total_posts': len(posts),
        'admin_count': sum(1 for u in users if u['role'] == 'admin'),
        'user_count': sum(1 for u in users if u['role'] == 'user')
    }

    return render_template('admin_dashboard.html', users=users, posts=posts, stats=stats)

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    if user_id == current_user.id:
        flash('You cannot delete yourself!', 'danger')
        return redirect(url_for('admin_dashboard'))

    db = get_db()
    db.execute("DELETE FROM skill_posts WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()
    flash('User deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/user/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_user(user_id):
    db = get_db()

    if request.method == 'POST':
        full_name = request.form['full_name'].strip()
        email = request.form['email'].strip()
        role = request.form['role']
        location = request.form.get('location', '').strip()
        phone = request.form.get('phone', '').strip()
        bio = request.form.get('bio', '').strip()
        skills = request.form.get('skills', '').strip()

        db.execute("""
            UPDATE users SET full_name = ?, email = ?, role = ?, location = ?, 
            phone = ?, bio = ?, skills = ? WHERE id = ?
        """, (full_name, email, role, location, phone, bio, skills, user_id))
        db.commit()
        flash('User updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))

    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return render_template('edit_user.html', user=user)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    db = get_db()

    if request.method == 'POST':
        full_name = request.form['full_name'].strip()
        email = request.form['email'].strip()
        phone = request.form.get('phone', '').strip()
        location = request.form.get('location', '').strip()
        bio = request.form.get('bio', '').strip()
        skills = request.form.get('skills', '').strip()

        # Check email uniqueness
        existing = db.execute("SELECT * FROM users WHERE email = ? AND id != ?", (email, current_user.id)).fetchone()
        if existing:
            flash('Email already in use!', 'danger')
            return redirect(url_for('profile'))

        db.execute("""
            UPDATE users SET full_name = ?, email = ?, phone = ?, location = ?, bio = ?, skills = ?
            WHERE id = ?
        """, (full_name, email, phone, location, bio, skills, current_user.id))
        db.commit()

        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))

    user = db.execute("SELECT * FROM users WHERE id = ?", (current_user.id,)).fetchone()
    return render_template('profile.html', user=user)

@app.route('/post-skill', methods=['POST'])
@login_required
def post_skill():
    title = request.form['title'].strip()
    description = request.form['description'].strip()
    category = request.form['category'].strip()

    if not title or not description or not category:
        flash('All fields are required!', 'danger')
        return redirect(url_for('dashboard'))

    db = get_db()
    db.execute("""
        INSERT INTO skill_posts (user_id, title, description, category)
        VALUES (?, ?, ?, ?)
    """, (current_user.id, title, description, category))
    db.commit()

    flash('Skill posted successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/delete-post/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    db = get_db()
    post = db.execute("SELECT * FROM skill_posts WHERE id = ?", (post_id,)).fetchone()

    if not post:
        flash('Post not found!', 'danger')
        return redirect(url_for('dashboard'))

    if post['user_id'] != current_user.id and current_user.role != 'admin':
        flash('Unauthorized!', 'danger')
        return redirect(url_for('dashboard'))

    db.execute("DELETE FROM skill_posts WHERE id = ?", (post_id,))
    db.commit()
    flash('Post deleted successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/users')
def users():
    db = get_db()
    all_users = db.execute("""
        SELECT id, username, full_name, location, skills, profile_image, created_at 
        FROM users WHERE role = 'user' ORDER BY created_at DESC
    """).fetchall()
    return render_template('users.html', users=all_users)

@app.route('/user/<int:user_id>')
def view_user(user_id):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        flash('User not found!', 'danger')
        return redirect(url_for('index'))

    posts = db.execute("SELECT * FROM skill_posts WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
    return render_template('view_user.html', user=user, posts=posts)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
