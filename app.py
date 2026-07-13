from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField, SubmitField
from wtforms.validators import InputRequired, Length
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kunci-rahasia-ganti-ini'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:////home/Fahrijidan666/database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

UPLOAD_FOLDER = '/home/Fahrijidan666/static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# ==================== MODEL ====================
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Article(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    category = db.Column(db.String(50), nullable=True)
    
class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    article_id = db.Column(db.Integer, db.ForeignKey('article.id'), nullable=False)
    
    # Relasi ke artikel
    article = db.relationship('Article', backref=db.backref('comments', lazy=True, cascade="all, delete-orphan"))
    
class GuestMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    pesan = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ==================== FORM ====================
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[InputRequired()])
    password = PasswordField('Password', validators=[InputRequired()])
    submit = SubmitField('Login')

class ArticleForm(FlaskForm):
    title = StringField('Judul', validators=[InputRequired(), Length(min=3, max=200)])
    content = TextAreaField('Konten', validators=[InputRequired(), Length(min=10)])
    image = StringField('Link Gambar (opsional)', validators=[Length(max=500)])
    category = StringField('Kategori (opsional)', validators=[Length(max=50)])
    submit = SubmitField('Simpan')

class GuestForm(FlaskForm):
    nama = StringField('Nama', validators=[InputRequired()])
    pesan = TextAreaField('Pesan', validators=[InputRequired()])
    submit = SubmitField('Kirim')
    
class CommentForm(FlaskForm):
    name = StringField('Nama', validators=[InputRequired()])
    content = TextAreaField('Komentar', validators=[InputRequired()])
    submit = SubmitField('Kirim Komentar')

# ==================== LOAD USER ====================
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ==================== ROUTE ====================
@app.route('/')
def index():
    articles = Article.query.order_by(Article.created_at.desc()).all()
    return render_template('index.html', articles=articles)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            return "Username atau password salah!"
    return render_template('login.html', form=form)

@app.route('/dashboard')
@login_required
def dashboard():
    articles = Article.query.order_by(Article.created_at.desc()).all()
    return render_template('dashboard.html', articles=articles)

@app.route('/dashboard/add', methods=['GET', 'POST'])
@login_required
def add_article():
    form = ArticleForm()
    if form.validate_on_submit():
        # ===== PROSES UPLOAD GAMBAR =====
        image_filename = None
        
        if 'image_file' in request.files:
            file = request.files['image_file']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_filename = f"/static/uploads/{filename}"
        
        if form.image.data:
            image_filename = form.image.data
        
        article = Article(
            title=form.title.data,
            content=form.content.data,
            image=image_filename,
            category=form.category.data
        )
        db.session.add(article)
        db.session.commit()
        return redirect(url_for('dashboard'))
    return render_template('add_article.html', form=form)

@app.route('/dashboard/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_article(id):
    article = Article.query.get_or_404(id)
    form = ArticleForm(obj=article)
    
    if form.validate_on_submit():
        # ===== PROSES UPLOAD GAMBAR BARU =====
        if 'image_file' in request.files:
            file = request.files['image_file']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                article.image = f"/static/uploads/{filename}"
        
        if form.image.data:
            article.image = form.image.data
        
        article.title = form.title.data
        article.content = form.content.data
        article.category = form.category.data
        db.session.commit()
        return redirect(url_for('dashboard'))
    
    return render_template('edit_article.html', form=form, article=article)

@app.route('/dashboard/delete/<int:id>')
@login_required
def delete_article(id):
    article = Article.query.get_or_404(id)
    db.session.delete(article)
    db.session.commit()
    return redirect(url_for('dashboard'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/article/<int:id>', methods=['GET', 'POST'])
def detail(id):
    article = Article.query.get_or_404(id)
    form = CommentForm()
    
    if form.validate_on_submit():
        comment = Comment(
            name=form.name.data,
            content=form.content.data,
            article_id=article.id
        )
        db.session.add(comment)
        db.session.commit()
        return redirect(url_for('detail', id=article.id))
    
    return render_template('detail.html', article=article, form=form)

@app.route('/guest', methods=['GET', 'POST'])
def guest():
    form = GuestForm()
    if form.validate_on_submit():
        msg = GuestMessage(
            nama=form.nama.data,
            pesan=form.pesan.data
        )
        db.session.add(msg)
        db.session.commit()
        return redirect(url_for('guest'))
    messages = GuestMessage.query.order_by(GuestMessage.created_at.desc()).all()
    return render_template('guest.html', form=form, messages=messages)

@app.route('/category/<string:cat>')
def category(cat):
    articles = Article.query.filter_by(category=cat).order_by(Article.created_at.desc()).all()
    return render_template('category.html', articles=articles, category=cat)

# ==================== BUAT ADMIN ====================
def create_admin():
    with app.app_context():
        if not User.query.filter_by(username='fahri').first():
            admin = User(
                username='fahri',
                password=generate_password_hash('ganden')
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin fahri dibuat!")
        else:
            print("ℹ️ Admin sudah ada.")

# ==================== JALANKAN ====================
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        create_admin()
    app.run(host='0.0.0.0', port=5000, debug=True)

# ==================== UNTUK WSGI ====================
application = app