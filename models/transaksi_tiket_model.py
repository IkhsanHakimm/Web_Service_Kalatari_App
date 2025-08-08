from datetime import datetime
from bson import ObjectId

class TransaksiTiket:
    def __init__(self, user_id, event_id, qty, total, status='pending', payment_type=None, payment_token=None, payment_url=None, kode_tiket=None, expired_at=None):
        self._id = ObjectId()
        self.user_id = user_id
        self.event_id = event_id
        self.qty = qty
        self.total = total
        self.status = status
        self.payment_type = payment_type
        self.payment_token = payment_token
        self.payment_url = payment_url
        self.kode_tiket = kode_tiket
        self.expired_at = expired_at
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self):
        return {
            '_id': str(self._id),
            'user_id': self.user_id,
            'event_id': self.event_id,
            'qty': self.qty,
            'total': float(self.total) if self.total else 0,
            'status': self.status,
            'payment_type': self.payment_type,
            'payment_token': self.payment_token,
            'payment_url': self.payment_url,
            'kode_tiket': self.kode_tiket,
            'expired_at': self.expired_at.isoformat() if self.expired_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @staticmethod
    def from_dict(data):
        transaksi = TransaksiTiket(
            user_id=data['user_id'],
            event_id=data['event_id'],
            qty=data['qty'],
            total=data['total'],
            status=data.get('status', 'pending'),
            payment_type=data.get('payment_type'),
            payment_token=data.get('payment_token'),
            payment_url=data.get('payment_url'),
            kode_tiket=data.get('kode_tiket'),
            expired_at=datetime.fromisoformat(data['expired_at']) if data.get('expired_at') else None
        )
        transaksi._id = ObjectId(data['_id'])
        transaksi.created_at = datetime.fromisoformat(data['created_at']) if data.get('created_at') else None
        transaksi.updated_at = datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None
        return transaksi 