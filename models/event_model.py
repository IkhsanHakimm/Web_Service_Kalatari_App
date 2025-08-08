from datetime import datetime
from bson import ObjectId

class Event:
    def __init__(self, nama_event, deskripsi, tanggal, lokasi, gambar_url=None, harga=None, kuota=None):
        self._id = ObjectId()
        self.nama_event = nama_event
        self.deskripsi = deskripsi
        self.tanggal = tanggal
        self.lokasi = lokasi
        self.gambar_url = gambar_url
        self.harga = float(harga) if harga else 0
        self.kuota = int(kuota) if kuota else 0
        self.is_active = True
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self):
        return {
            '_id': str(self._id),
            'id': str(self._id),
            'nama_event': self.nama_event,
            'deskripsi': self.deskripsi,
            'tanggal': self.tanggal.isoformat() if self.tanggal else None,
            'lokasi': self.lokasi,
            'gambar_url': self.gambar_url,
            'harga': self.harga,
            'kuota': self.kuota,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @staticmethod
    def from_dict(data):
        tanggal = None
        if data.get('tanggal'):
            if isinstance(data['tanggal'], str):
                tanggal = datetime.fromisoformat(data['tanggal'])
            else:
                tanggal = data['tanggal']
        event = Event(
            nama_event=data['nama_event'],
            deskripsi=data.get('deskripsi', ''),
            tanggal=tanggal,
            lokasi=data.get('lokasi', ''),
            gambar_url=data.get('gambar_url'),
            harga=data.get('harga'),
            kuota=data.get('kuota')
        )
        event._id = data['_id']
        event.is_active = data.get('is_active', True)
        if data.get('created_at'):
            if isinstance(data['created_at'], str):
                event.created_at = datetime.fromisoformat(data['created_at'])
            else:
                event.created_at = data['created_at']
        else:
            event.created_at = None
        if data.get('updated_at'):
            if isinstance(data['updated_at'], str):
                event.updated_at = datetime.fromisoformat(data['updated_at'])
            else:
                event.updated_at = data['updated_at']
        else:
            event.updated_at = None
        return event

    @classmethod
    def get_all_active(cls):
        return cls.query.filter_by(is_active=True).all()

    @classmethod
    def get_by_id(cls, event_id):
        return cls.query.get(event_id) 