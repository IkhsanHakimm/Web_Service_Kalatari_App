from datetime import datetime
from bson import ObjectId

class Tarian:
    def __init__(self, nama_tarian, deskripsi, gambar_url=None, kota_asal=None):
        self._id = ObjectId()
        self.nama_tarian = nama_tarian
        self.deskripsi = deskripsi
        self.gambar_url = gambar_url
        self.kota_asal = kota_asal
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self):
        return {
            '_id': str(self._id),
            'nama_tarian': self.nama_tarian,
            'deskripsi': self.deskripsi,
            'gambar_url': self.gambar_url,
            'kota_asal': self.kota_asal,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @staticmethod
    def from_dict(data):
        tarian = Tarian(
            nama_tarian=data['nama_tarian'],
            deskripsi=data['deskripsi'],
            gambar_url=data.get('gambar_url'),
            kota_asal=data.get('kota_asal')
        )
        tarian._id = ObjectId(data['_id'])
        tarian.created_at = datetime.fromisoformat(data['created_at']) if data.get('created_at') else None
        tarian.updated_at = datetime.fromisoformat(data['updated_at']) if data.get('updated_at') else None
        return tarian 