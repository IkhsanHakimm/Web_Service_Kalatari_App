from flask import Blueprint, request, jsonify
from models.user_model import User
from database import get_db
import jwt
from datetime import datetime, timedelta
from functools import wraps
from bson import ObjectId
from flask_mail import Message
from extensions import mail
from config import Config
import re
from google.oauth2 import id_token
from google.auth.transport import requests
import firebase_admin
from firebase_admin import credentials, auth as firebase_auth
import os
from models.login_history_model import LoginHistory

user_auth = Blueprint('user_auth', __name__)

# JWT Configuration
JWT_SECRET = 'your-secret-key'  # Change this to a secure secret key
JWT_ALGORITHM = 'HS256'
JWT_EXPIRATION_DELTA = timedelta(days=1)

# Rate limiting configuration (OTP only)
OTP_RATE_LIMIT = 3  # Maximum OTP requests per hour
otp_requests = {}  # Store OTP request timestamps

# Inisialisasi Firebase Admin SDK (hanya sekali di seluruh aplikasi)
FIREBASE_CRED_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../aplikasikalatari-firebase-adminsdk-fbsvc-c38996428b.json')
if not firebase_admin._apps:
    cred = credentials.Certificate(FIREBASE_CRED_PATH)
    firebase_admin.initialize_app(cred)

def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_password(password):
    if len(password) < 6:
        return False
    if not re.search(r'[A-Za-z]', password):
        return False
    if not re.search(r'\d', password):
        return False
    return True

def validate_phone(phone):
    if not phone:
        return True
    pattern = r'^\+?[0-9]{10,15}$'
    return bool(re.match(pattern, phone))

def validate_name(name):
    if len(name) < 2:
        return False
    if len(name) > 50:
        return False
    return True

def validate_otp(otp):
    return bool(re.match(r'^\d{6}$', otp))

def check_rate_limit(email):
    current_time = datetime.utcnow()
    if email in otp_requests:
        otp_requests[email] = [t for t in otp_requests[email] if current_time - t < timedelta(hours=1)]
        if len(otp_requests[email]) >= OTP_RATE_LIMIT:
            return False
    return True

def add_rate_limit(email):
    current_time = datetime.utcnow()
    if email not in otp_requests:
        otp_requests[email] = []
    otp_requests[email].append(current_time)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token tidak ditemukan'}), 401
        try:
            token = token.split(' ')[1]
            data = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            if datetime.utcnow().timestamp() > data['exp']:
                return jsonify({'message': 'Token telah kadaluarsa'}), 401
            db = get_db()
            user_data = db.users.find_one({'_id': ObjectId(data['user_id'])})
            if not user_data:
                return jsonify({'message': 'Token tidak valid'}), 401
            current_user = User.from_dict(user_data)
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token telah kadaluarsa'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token tidak valid'}), 401
        except Exception:
            return jsonify({'message': 'Terjadi kesalahan saat validasi token'}), 500
        return f(current_user, *args, **kwargs)
    return decorated

@user_auth.route('/register', methods=['POST', 'OPTIONS'])
def register():
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json()
        if not data or not data.get('email') or not data.get('password') or not data.get('name'):
            return jsonify({'message': 'Semua field harus diisi'}), 400
        if not validate_email(data['email']):
            return jsonify({'message': 'Format email tidak valid'}), 400
        if not validate_password(data['password']):
            return jsonify({'message': 'Password harus minimal 6 karakter dan mengandung huruf dan angka'}), 400
        if not validate_name(data['name']):
            return jsonify({'message': 'Nama harus antara 2-50 karakter'}), 400
        if data.get('phone_number') and not validate_phone(data['phone_number']):
            return jsonify({'message': 'Format nomor telepon tidak valid'}), 400
        db = get_db()
        if db.users.find_one({'email': data['email']}):
            return jsonify({'message': 'Email sudah terdaftar'}), 400
        new_user = User(
            email=data['email'],
            password='',  # Kosongkan dulu, akan di-hash
            name=data['name'],
            phone_number=data.get('phone_number'),
            is_verified=False,
            is_active=False
        )
        new_user.set_password(data['password'])  # Hash password
        otp = new_user.generate_otp('register')
        result = db.users.insert_one(new_user.to_dict())
        new_user._id = result.inserted_id
        send_otp_email(new_user.email, otp, 'register')
        return jsonify({
            'message': 'Registrasi berhasil, silakan verifikasi dengan OTP',
            'email': data['email']
        }), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat registrasi'}), 500

@user_auth.route('/verify-registration', methods=['POST', 'OPTIONS'])
def verify_registration():
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json()
        if not data or not data.get('email') or not data.get('otp'):
            return jsonify({'message': 'Semua field harus diisi'}), 400
        if not validate_otp(data['otp']):
            return jsonify({'message': 'Format OTP tidak valid'}), 400
        db = get_db()
        user_data = db.users.find_one({'email': data['email']})
        if not user_data:
            return jsonify({'message': 'Pengguna tidak ditemukan'}), 404
        user = User.from_dict(user_data)
        if getattr(user, 'otp_is_used', False):
            return jsonify({'message': 'OTP sudah digunakan. Silakan minta OTP baru.'}), 400
        if not user.verify_otp(data['otp'], 'register'):
            return jsonify({'message': 'OTP tidak valid atau sudah kadaluarsa'}), 400
        user.mark_otp_used()
        user.is_verified = True
        user.is_active = True
        db.users.update_one(
            {'_id': user._id},
            {'$set': {
                'otp_is_used': True,
                'is_verified': True,
                'is_active': True,
                'updated_at': datetime.utcnow().isoformat()
            }}
        )
        return jsonify({'message': 'Verifikasi registrasi berhasil'}), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat verifikasi'}), 500

@user_auth.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'message': 'Semua field harus diisi'}), 400
        db = get_db()
        user_data = db.users.find_one({'email': data['email']})
        if not user_data:
            return jsonify({'message': 'Email atau password salah'}), 401
        user = User.from_dict(user_data)
        if not user.check_password(data['password']):
            return jsonify({'message': 'Email atau password salah'}), 401
        if not getattr(user, 'is_verified', False) or not getattr(user, 'is_active', False):
            return jsonify({
                'message': 'Akun belum diverifikasi. Silakan verifikasi email Anda terlebih dahulu.',
                'user': user.to_dict()
            }), 403
        token = jwt.encode({
            'user_id': str(user._id),
            'exp': datetime.utcnow() + JWT_EXPIRATION_DELTA
        }, JWT_SECRET, algorithm=JWT_ALGORITHM)
        # Catat login history otomatis
        ip_address = request.remote_addr
        if not ip_address:
            ip_address = request.headers.get('X-Forwarded-For', 'Unknown IP')
            if ',' in ip_address:
                ip_address = ip_address.split(',')[0].strip()
        device_info = request.headers.get('X-Device-Info') or request.headers.get('User-Agent', 'Unknown Device')
        history = LoginHistory(
            user_id=user._id,
            login_time=datetime.utcnow(),
            ip_address=ip_address,
            device_info=device_info,
            status='success'
        )
        db.login_histories.insert_one(history.to_dict())
        return jsonify({
            'token': token,
            'user': user.to_dict()
        }), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat login'}), 500

@user_auth.route('/forgot-password', methods=['POST'])
def forgot_password():
    try:
        data = request.get_json()
        if not data or not data.get('email'):
            return jsonify({'message': 'Email harus diisi'}), 400
        if not validate_email(data['email']):
            return jsonify({'message': 'Format email tidak valid'}), 400
        if not check_rate_limit(data['email']):
            return jsonify({'message': 'Terlalu banyak permintaan OTP. Silakan coba lagi dalam 1 jam.'}), 429
        db = get_db()
        user_data = db.users.find_one({'email': data['email']})
        if not user_data:
            return jsonify({'message': 'Email tidak ditemukan'}), 404
        user = User.from_dict(user_data)
        user.generate_otp('reset')
        db.users.update_one(
            {'_id': user._id},
            {'$set': {
                'otp_code': user.otp_code,
                'otp_purpose': user.otp_purpose,
                'otp_created_at': user.otp_created_at.isoformat() if user.otp_created_at else None,
                'otp_expires_at': user.otp_expires_at.isoformat() if user.otp_expires_at else None,
                'otp_is_used': user.otp_is_used,
                'updated_at': datetime.utcnow().isoformat()
            }}
        )
        add_rate_limit(data['email'])
        send_otp_email(user.email, user.otp_code, 'reset')
        return jsonify({
            'message': 'OTP telah dikirim ke email Anda',
            'email': data['email']
        }), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat memproses permintaan'}), 500

@user_auth.route('/verify-reset-password', methods=['POST'])
def verify_reset_password():
    try:
        data = request.get_json()
        if not data or not data.get('email') or not data.get('otp'):
            return jsonify({'message': 'Email dan OTP harus diisi'}), 400
        db = get_db()
        user_data = db.users.find_one({'email': data['email']})
        if not user_data:
            return jsonify({'message': 'Pengguna tidak ditemukan'}), 404
        user = User.from_dict(user_data)
        if getattr(user, 'otp_is_used', False):
            return jsonify({'message': 'OTP sudah digunakan. Silakan minta OTP baru.'}), 400
        if not user.verify_otp(data['otp'], 'reset'):
            return jsonify({'message': 'OTP tidak valid atau sudah kadaluarsa'}), 400
        user.mark_otp_used()
        db.users.update_one(
            {'_id': user._id},
            {'$set': {
                'otp_is_used': True,
                'updated_at': datetime.utcnow().isoformat()
            }}
        )
        return jsonify({'message': 'Verifikasi OTP berhasil'}), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat verifikasi OTP'}), 500

@user_auth.route('/reset-password', methods=['POST'])
def reset_password():
    try:
        data = request.get_json()
        if not data or not data.get('email') or not data.get('new_password'):
            return jsonify({'message': 'Email dan password baru harus diisi'}), 400
        if not validate_password(data['new_password']):
            return jsonify({'message': 'Password harus minimal 6 karakter dan mengandung huruf dan angka'}), 400
        db = get_db()
        user_data = db.users.find_one({'email': data['email']})
        if not user_data:
            return jsonify({'message': 'Pengguna tidak ditemukan'}), 404
        user = User.from_dict(user_data)
        if not getattr(user, 'otp_is_used', False):
            return jsonify({'message': 'Silakan verifikasi OTP terlebih dahulu'}), 400
        if user.check_password(data['new_password']):
            return jsonify({'message': 'Password baru tidak boleh sama dengan password lama'}), 400
        user.set_password(data['new_password'])  # Hash password baru
        db.users.update_one(
            {'_id': user._id},
            {'$set': {
                'password': user.password,
                'updated_at': datetime.utcnow().isoformat()
            }}
        )
        return jsonify({'message': 'Reset password berhasil'}), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat reset password'}), 500

@user_auth.route('/profile', methods=['GET'])
@token_required
def get_profile(current_user):
    try:
        return jsonify(current_user.to_dict()), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat mengambil profil'}), 500

@user_auth.route('/profile', methods=['PUT', 'OPTIONS'])
@token_required
def update_profile(current_user):
    if request.method == 'OPTIONS':
        return '', 200
    try:
        data = request.get_json()
        db = get_db()
        update_data = {}
        if data.get('name'):
            if not validate_name(data['name']):
                return jsonify({'message': 'Nama harus antara 2-50 karakter'}), 400
            update_data['name'] = data['name']
        if data.get('phone_number'):
            if not validate_phone(data['phone_number']):
                return jsonify({'message': 'Format nomor telepon tidak valid'}), 400
            update_data['phone_number'] = data['phone_number']
        if data.get('password'):
            if not validate_password(data['password']):
                return jsonify({'message': 'Password harus minimal 6 karakter dan mengandung huruf dan angka'}), 400
            if not data.get('current_password'):
                return jsonify({'message': 'Password saat ini diperlukan untuk mengubah password'}), 400
            if not current_user.check_password(data['current_password']):
                return jsonify({'message': 'Password saat ini tidak sesuai'}), 401
            if current_user.check_password(data['password']):
                return jsonify({'message': 'Password baru tidak boleh sama dengan password lama'}), 400
            current_user.set_password(data['password'])
            update_data['password'] = current_user.password
        update_data['updated_at'] = datetime.utcnow().isoformat()
        db.users.update_one(
            {'_id': current_user._id},
            {'$set': update_data}
        )
        updated_user = User.from_dict(db.users.find_one({'_id': current_user._id}))
        return jsonify(updated_user.to_dict()), 200
    except Exception as e:
        return jsonify({'message': 'Terjadi kesalahan saat mengupdate profil'}), 500

@user_auth.route('/google', methods=['POST'])
def google_auth():
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return jsonify({'status': 'error', 'message': 'Missing or invalid Authorization header'}), 401

    id_token_str = auth_header.split('Bearer ')[-1]
    try:
        decoded_token = firebase_auth.verify_id_token(id_token_str)
        uid = decoded_token['uid']
        email = decoded_token.get('email')
        name = decoded_token.get('name', 'User Google')
        picture = decoded_token.get('picture')
        db = get_db()
        user_data = db.users.find_one({'email': email})
        if not user_data:
            new_user = User(
                email=email,
                password='',
                name=name,
                phone_number=None,
                is_verified=True,
                is_active=True,
                google_id=uid,  # <-- tambahkan google_id
                picture=picture if hasattr(User, 'picture') else None
            )
            result = db.users.insert_one(new_user.to_dict())
            new_user._id = result.inserted_id
            user = new_user
        else:
            user = User.from_dict(user_data)
            # update google_id jika belum ada
            if not getattr(user, 'google_id', None):
                db.users.update_one({'_id': user._id}, {'$set': {'google_id': uid}})
                user.google_id = uid
        # lanjutkan seperti biasa
        token = jwt.encode({
            'user_id': str(user._id),
            'exp': datetime.utcnow() + JWT_EXPIRATION_DELTA
        }, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return jsonify({'token': token, 'user': user.to_dict()}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Google login failed: {str(e)}'}), 401

@user_auth.route('/logout', methods=['POST'])
@token_required
def logout(current_user):
    # Pada JWT, logout dilakukan di sisi client dengan menghapus token.
    # Jika ingin blacklist token, perlu implementasi tambahan (misal: Redis).
    return jsonify({'message': 'Logout berhasil, silakan hapus token di sisi client.'}), 200

@user_auth.route('/delete-account', methods=['DELETE'])
@token_required
def delete_account(current_user):
    try:
        db = get_db()
        db.users.delete_one({'_id': current_user._id})
        return jsonify({'message': 'Akun berhasil dihapus.'}), 200
    except Exception:
        return jsonify({'message': 'Terjadi kesalahan saat menghapus akun.'}), 500

def send_otp_email(recipient, otp, purpose):
    try:
        subject = "Kode OTP Kalatari"
        if purpose == 'register':
            body = f"Terima kasih telah mendaftar di Kalatari. Kode OTP Anda untuk verifikasi adalah: {otp}"
        elif purpose == 'reset':
            body = f"Kode OTP Anda untuk reset password di Kalatari adalah: {otp}"
        else:
            body = f"Kode OTP Anda: {otp}"
        msg = Message(subject, recipients=[recipient], body=body)
        mail.send(msg)
    except Exception as e:
        raise Exception('Gagal mengirim email OTP') 