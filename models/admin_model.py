from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import logging
from datetime import datetime
from bson import ObjectId

logger = logging.getLogger(__name__)

class Admin(UserMixin):
    def __init__(self, username, password):
        self._id = ObjectId()
        self.username = username
        self.password = password
        self._is_active = True
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<Admin {self.username}>'

    def get_id(self):
        """Mengembalikan ID admin sebagai string untuk Flask-Login"""
        return str(self._id)

    @property
    def is_active(self):
        return self._is_active

    @is_active.setter
    def is_active(self, value):
        self._is_active = bool(value)

    def set_password(self, password):
        """Hash password menggunakan metode scrypt"""
        try:
            if not isinstance(password, str):
                raise ValueError("Password must be a string")
            
            password = password.strip()
            if not password:
                raise ValueError("Password cannot be empty")
                
            self.password = generate_password_hash(password, method='scrypt')
            logger.debug(f"Password hashed successfully for user {self.username}")
            logger.debug(f"Generated hash: {self.password}")
        except Exception as e:
            logger.error(f"Error hashing password for user {self.username}: {e}")
            raise

    def check_password(self, password):
        """Verifikasi password"""
        try:
            if not isinstance(password, str):
                logger.error(f"Invalid password type for user {self.username}: {type(password)}")
                return False
                
            password = password.strip()
            if not password:
                logger.error(f"Empty password for user {self.username}")
                return False
                
            result = check_password_hash(self.password, password)
            logger.debug(f"Password check for user {self.username}: {'Success' if result else 'Failed'}")
            logger.debug(f"Stored hash: {self.password}")
            logger.debug(f"Input password length: {len(password)}")
            return result
        except Exception as e:
            logger.error(f"Error checking password for user {self.username}: {e}")
            return False

    def to_dict(self):
        return {
            '_id': str(self._id),
            'username': self.username,
            'password': self.password,
            'is_active': self._is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
    
    @staticmethod
    def from_dict(data):
        admin = Admin(
            username=data['username'],
            password=data['password']
        )
        admin._id = ObjectId(data['_id'])
        admin._is_active = data.get('is_active', True)
        admin.created_at = datetime.fromisoformat(data['created_at']) if data.get('created_at') else None
        admin.updated_at = datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None
        return admin 