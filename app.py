from flask import Flask, render_template, redirect, url_for, send_from_directory
from config import Config
from database import get_db
from models.admin_model import Admin
from routes.admin_auth_routes import auth_bp
from routes.dashboard_routes import dashboard_bp
from routes.users_routes import users_bp
from routes.user_auth_routes import user_auth
from routes.tarian_routes import tarian_bp
from routes.event_routes import event_admin_bp, event_api_bp
from routes.tiket_routes import tiket_api_bp
from routes.login_history_routes import login_history_bp
from routes.scraper_routes import scraper_bp
from routes.deteksi_routes import deteksi_bp
from flask_login import LoginManager, current_user
import logging
from flask_cors import CORS
from extensions import login_manager, mail
import os
from bson import ObjectId

logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
app.config.from_object(Config)

# Buat folder uploads jika belum ada
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Route untuk melayani file upload
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# Konfigurasi CORS menggunakan settings dari config.py
cors = CORS(app, resources=app.config['CORS_RESOURCES'])

# Tambahkan decorator untuk menangani OPTIONS request
@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# Inisialisasi Login Manager
login_manager.init_app(app)
login_manager.login_view = 'auth.login'

@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    admin_data = db.admins.find_one({'_id': ObjectId(user_id)})
    if admin_data:
        return Admin.from_dict(admin_data)
    return None

# Registrasi blueprint
app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(users_bp)
app.register_blueprint(user_auth, url_prefix='/user_auth')
app.register_blueprint(tarian_bp, url_prefix='/tarian')
app.register_blueprint(event_admin_bp)
app.register_blueprint(event_api_bp)
app.register_blueprint(tiket_api_bp)
app.register_blueprint(login_history_bp, url_prefix='/login_history')
app.register_blueprint(scraper_bp)
app.register_blueprint(deteksi_bp, url_prefix='/deteksi')


# Route utama
@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    return redirect(url_for('auth.login'))

mail.init_app(app)

if __name__ == '__main__':
    app.run(debug=True) 