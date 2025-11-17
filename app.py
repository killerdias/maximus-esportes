from flask import Flask, render_template, request, flash, redirect, url_for, session
from config import Config
from models import db, Noticia, Usuario
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import os
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Faça login para acessar a área administrativa.'
login_manager.login_message_category = "warning"

@login_manager.user_loader
def load_user(id):
    return Usuario.query.get(int(id))

# Pastas
UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ========================================
# ROTAS PÚBLICAS (igual antes)
# ========================================
@app.route('/')
def index():
    ultimas = Noticia.query.order_by(Noticia.data.desc()).limit(3).all()
    return render_template('index.html', noticias=ultimas)

@app.route('/horarios')
def horarios(): return render_template('horarios.html')

@app.route('/quem-somos')
def quem_somos(): return render_template('quem_somos.html')

@app.route('/noticias')
def noticias():
    pagina = request.args.get('pagina', 1, type=int)
    noticias = Noticia.query.order_by(Noticia.data.desc()).paginate(page=pagina, per_page=6)
    return render_template('noticias.html', noticias=noticias)

@app.route('/noticia/<slug>')
def noticia_detalhe(slug):
    noticia = Noticia.query.filter_by(slug=slug).first_or_404()
    return render_template('noticia_detalhe.html', noticia=noticia)

@app.route('/contato')
def contato(): return render_template('contato.html')

# ========================================
# ÁREA ADMINISTRATIVA
# ========================================
@app.route('/admin/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']
        usuario = Usuario.query.filter_by(email=email).first()
        
        if usuario and usuario.check_password(senha):
            login_user(usuario)
            flash('Login realizado com sucesso!', 'success')
            return redirect(url_for('admin_painel'))
        else:
            flash('E-mail ou senha incorretos!', 'danger')
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
@login_required
def logout():
    logout_user()
    flash('Você saiu da área admin.', 'info')
    return redirect(url_for('index'))

@app.route('/admin')
@login_required
def admin_painel():
    noticias = Noticia.query.order_by(Noticia.data.desc()).all()
    return render_template('admin_painel.html', noticias=noticias)

@app.route('/admin/nova', methods=['GET', 'POST'])
@login_required
def admin_nova():
    if request.method == 'POST':
        titulo = request.form['titulo']
        conteudo = request.form['conteudo']
        
        slug = titulo.lower()
        slug = ''.join(c for c in slug if c.isalnum() or c in (' ', '-')).replace(' ', '-')[:100]

        imagem = None
        if 'imagem' in request.files:
            file = request.files['imagem']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                nome, ext = os.path.splitext(filename)
                filename = f"{nome}_{int(datetime.now().timestamp())}{ext}"
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                imagem = filename

        noticia = Noticia(titulo=titulo, slug=slug, conteudo=conteudo, imagem=imagem)
        db.session.add(noticia)
        db.session.commit()
        flash('Notícia publicada com sucesso!', 'success')
        return redirect(url_for('admin_painel'))

    return render_template('admin_nova.html')

# ========================================
# CRIA O BANCO + USUÁRIO ADMIN NA PRIMEIRA VEZ
# ========================================
def criar_admin():
    with app.app_context():
        db.create_all()
        # Cria usuário admin se ainda não existir
        if not Usuario.query.filter_by(email='admin@goldeplaca.com').first():
            admin = Usuario(nome='Administrador', email='admin@goldeplaca.com')
            admin.set_password('goldeplaca2025')  # ← TROQUE ESSA SENHA DEPOIS!!!
            db.session.add(admin)
            db.session.commit()
            print("USUÁRIO ADMIN CRIADO!")
            print("E-mail: admin@goldeplaca.com")
            print("Senha: goldeplaca2025")
        else:
            print("Banco e usuário admin já existem!")

if __name__ == '__main__':
    criar_admin()
    app.run(debug=True)