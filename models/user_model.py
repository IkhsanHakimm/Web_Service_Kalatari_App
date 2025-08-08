from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import random
import string
import logging
from bson import ObjectId

logger = logging.getLogger(__name__)

class User:
    def __init__(self, email, password=None, name=None, phone_number=None, is_verified=False, is_active=False, google_id=None, profile_picture=None, **kwargs):
        self._id = ObjectId()
        self.email = email
        self.password = password
        self.name = name
        self.phone_number = phone_number
        self.is_verified = is_verified
        self.is_active = is_active
        self.google_id = google_id
        self.profile_picture = profile_picture
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
        
        # OTP fields
        self.otp_code = None
        self.otp_purpose = None
        self.otp_created_at = None
        self.otp_expires_at = None
        self.otp_is_used = False
    
    def set_password(self, password):
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password, password)
    
    def generate_otp(self, purpose, expires_in_minutes=10):
        try:
            self.otp_code = ''.join(random.choices(string.digits, k=6))
            self.otp_purpose = purpose
            self.otp_created_at = datetime.utcnow()
            self.otp_expires_at = self.otp_created_at + timedelta(minutes=expires_in_minutes)
            self.otp_is_used = False
            logger.debug(f"Generated OTP for {self.email}: {self.otp_code}")
            return self.otp_code
        except Exception as e:
            logger.error(f"Error generating OTP: {str(e)}")
            raise
    
    def verify_otp(self, otp_code, purpose):
        try:
            if not self.otp_code or self.otp_is_used or self.otp_purpose != purpose:
                logger.debug(f"OTP validation failed: code exists: {bool(self.otp_code)}, is_used: {self.otp_is_used}, purpose match: {self.otp_purpose == purpose}")
                return False
            if datetime.utcnow() > self.otp_expires_at:
                logger.debug("OTP expired")
                return False
            valid = self.otp_code == otp_code
            logger.debug(f"OTP validation result: {valid}")
            return valid
        except Exception as e:
            logger.error(f"Error verifying OTP: {str(e)}")
            return False
    
    def mark_otp_used(self):
        try:
            self.otp_is_used = True
            logger.debug(f"Marked OTP as used for {self.email}")
        except Exception as e:
            logger.error(f"Error marking OTP as used: {str(e)}")
            raise
    
    def to_dict(self):
        return {
            'id': str(self._id) if hasattr(self, '_id') and self._id is not None else None,
            'email': self.email,
            'password': self.password,
            'name': self.name,
            'phone_number': self.phone_number,
            'is_verified': self.is_verified,
            'is_active': self.is_active,
            'google_id': self.google_id,
            'profile_picture': self.profile_picture,
            'created_at': self.created_at.strftime('%Y-%m-%dT%H:%M:%S') if self.created_at else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%dT%H:%M:%S') if self.updated_at else None,
            'otp_code': self.otp_code if not self.otp_is_used else None,
            'otp_purpose': self.otp_purpose,
            'otp_created_at': self.otp_created_at.strftime('%Y-%m-%dT%H:%M:%S') if self.otp_created_at else None,
            'otp_expires_at': self.otp_expires_at.strftime('%Y-%m-%dT%H:%M:%S') if self.otp_expires_at else None,
            'otp_is_used': int(self.otp_is_used)
        }
    
    @staticmethod
    def from_dict(data):
        user = User(
            email=data['email'],
            password=data.get('password'),
            name=data.get('name'),
            phone_number=data.get('phone_number'),
            is_verified=data.get('is_verified', False),
            is_active=data.get('is_active', False),
            google_id=data.get('google_id'),
            profile_picture=data.get('profile_picture')
        )
        user._id = ObjectId(data['_id']) if str(data.get('_id')).startswith('6') or str(data.get('_id')).startswith('5') else data.get('_id', None)
        user.created_at = datetime.fromisoformat(data['created_at']) if data.get('created_at') else None
        user.updated_at = datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None
        user.otp_code = data.get('otp_code')
        user.otp_purpose = data.get('otp_purpose')
        user.otp_created_at = datetime.fromisoformat(data['otp_created_at']) if data.get('otp_created_at') else None
        user.otp_expires_at = datetime.fromisoformat(data['otp_expires_at']) if data.get('otp_expires_at') else None
        user.otp_is_used = bool(data.get('otp_is_used', False))
        return user 