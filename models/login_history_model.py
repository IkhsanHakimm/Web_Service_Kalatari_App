from datetime import datetime
from bson import ObjectId

class LoginHistory:
    def __init__(self, user_id, login_time, ip_address, device_info, status):
        self._id = ObjectId()
        self.user_id = user_id
        self.login_time = login_time
        self.ip_address = ip_address
        self.device_info = device_info
        self.status = status  # 'success' or 'failed'
        self.created_at = datetime.utcnow()
    
    def to_dict(self):
        return {
            '_id': str(self._id),
            'user_id': str(self.user_id),
            'login_time': self.login_time.isoformat(),
            'ip_address': self.ip_address,
            'device_info': self.device_info,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }
    
    @staticmethod
    def from_dict(data):
        history = LoginHistory(
            user_id=ObjectId(data['user_id']),
            login_time=datetime.fromisoformat(data['login_time']),
            ip_address=data['ip_address'],
            device_info=data['device_info'],
            status=data['status']
        )
        history._id = ObjectId(data['_id'])
        history.created_at = datetime.fromisoformat(data['created_at'])
        return history 