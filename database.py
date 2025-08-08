from pymongo import MongoClient
from config import Config
import logging

logger = logging.getLogger(__name__)

try:
    # Coba koneksi ke MongoDB
    client = MongoClient(Config.MONGODB_URI, serverSelectionTimeoutMS=5000)
    # Test koneksi
    client.server_info()
    db = client.get_database()
    
    # Pastikan koleksi tarian ada
    if 'tarians' not in db.list_collection_names():
        db.create_collection('tarians')
        logger.info("Created tarians collection")
    
    logger.info("Successfully connected to MongoDB")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB: {e}")
    raise

def get_db():
    return db 