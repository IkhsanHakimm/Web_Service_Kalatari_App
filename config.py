import os
from dotenv import load_dotenv
from datetime import timedelta


load_dotenv()

class Config:
    # MongoDB Configuration
    MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/capstone2')
    
    # Flask Configuration
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-123')
    
    # JWT Configuration
    JWT_SECRET_KEY = 'jwt-secret-key'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=10)

    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = "981059191432-f0m105ip5p6vlenv7hii244cko4chab8.apps.googleusercontent.com"
    GOOGLE_SCOPES = [
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/userinfo.profile',
        'openid'
    ]
    
    # CORS Configuration
    CORS_HEADERS = 'Content-Type'
    CORS_RESOURCES = {
        r"/*": {
            "origins": "*",
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "Access-Control-Allow-Credentials"],
            "supports_credentials": True,
            "expose_headers": ["Content-Range", "X-Content-Range"]
        }
    }

    # Upload Configuration
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 50 MB

    # Flask-Mail Configuration
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USE_SSL = False
    MAIL_USERNAME = 'elcapstone69@gmail.com'
    MAIL_PASSWORD = 'siad fffv ajwx zsly'
    MAIL_DEFAULT_SENDER = 'elcapstone69@gmail.com'
    OTP_EXPIRY_MINUTES = 10 

    # MIDTRANS CONFIG
    MIDTRANS_MERCHANT_ID = 'G603659504'
    MIDTRANS_CLIENT_KEY = 'SB-Mid-client-AZyywIzwV-n7MdZW'
    MIDTRANS_SERVER_KEY = 'SB-Mid-server-lw9Z5YVV0DuEFpY1zT2wgkaD'
    MIDTRANS_BASE_URL = 'https://api.sandbox.midtrans.com/v2/'  # Sandbox URL 