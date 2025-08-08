from flask import Blueprint, request, jsonify
from models.login_history_model import LoginHistory
from database import get_db
from datetime import datetime
from bson import ObjectId
from routes.user_auth_routes import token_required
import logging

login_history_bp = Blueprint('login_history', __name__)
logger = logging.getLogger(__name__)

@login_history_bp.route('/record', methods=['POST'])
def record_login():
    try:
        data = request.get_json()
        if not data or not data.get('user_id'):
            return jsonify({'message': 'User ID tidak lengkap'}), 400

        # Validasi user_id
        try:
            user_id = ObjectId(data['user_id'])
        except Exception:
            return jsonify({'message': 'Format User ID tidak valid'}), 400

        # Dapatkan IP address dari request
        ip_address = request.remote_addr
        if not ip_address:
            # Coba dapatkan dari X-Forwarded-For header jika menggunakan proxy
            ip_address = request.headers.get('X-Forwarded-For', 'Unknown IP')
            if ',' in ip_address:
                # Ambil IP pertama jika ada multiple IPs
                ip_address = ip_address.split(',')[0].strip()
        
        # Dapatkan info perangkat dari User-Agent header
        device_info = request.headers.get('User-Agent', 'Unknown Device')
        
        # Validasi status
        status = data.get('status', 'success')
        if status not in ['success', 'failed']:
            status = 'success'  # Default ke success jika status tidak valid

        db = get_db()
        
        # Verifikasi user exists
        user = db.users.find_one({'_id': user_id})
        if not user:
            return jsonify({'message': 'User tidak ditemukan'}), 404

        history = LoginHistory(
            user_id=user_id,
            login_time=datetime.utcnow(),
            ip_address=ip_address,
            device_info=device_info,
            status=status
        )
        
        result = db.login_histories.insert_one(history.to_dict())
        
        logger.info(f"Login history recorded for user {user_id}: {status}")
        
        return jsonify({
            'message': 'Riwayat login berhasil dicatat',
            'history_id': str(result.inserted_id),
            'data': {
                'user_id': str(user_id),
                'login_time': history.login_time.isoformat(),
                'ip_address': ip_address,
                'device_info': device_info,
                'status': status
            }
        }), 201
    except Exception as e:
        logger.error(f"Error recording login history: {str(e)}")
        return jsonify({'message': f'Terjadi kesalahan: {str(e)}'}), 500

@login_history_bp.route('/debug', methods=['GET'])
def debug_login_history():
    try:
        db = get_db()
        # Get all records
        all_records = list(db.login_histories.find({}))
        
        # Format records for display
        formatted_records = []
        for record in all_records:
            formatted_record = {
                '_id': str(record['_id']),
                'user_id': str(record['user_id']),
                'login_time': record['login_time'].isoformat() if 'login_time' in record else None,
                'ip_address': record.get('ip_address', 'Unknown'),
                'device_info': record.get('device_info', 'Unknown'),
                'status': record.get('status', 'unknown'),
                'created_at': record['created_at'].isoformat() if 'created_at' in record else None
            }
            formatted_records.append(formatted_record)
        
        return jsonify({
            'total_records': len(formatted_records),
            'records': formatted_records
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@login_history_bp.route('/user/<user_id>', methods=['GET'])
@token_required
def get_user_login_history(current_user, user_id):
    try:
        logger.info(f"=== Start Fetching Login History ===")
        logger.info(f"Requested user_id: {user_id}")
        logger.info(f"Current user ID: {current_user._id}")
        
        db = get_db()
        # Verifikasi bahwa user yang meminta adalah user yang sama
        if str(current_user._id) != user_id:
            logger.warning(f"Unauthorized access attempt. Requested user_id: {user_id}, Current user: {current_user._id}")
            return jsonify({'message': 'Unauthorized'}), 403

        # Ambil history untuk user spesifik
        histories = list(db.login_histories.find(
            {'user_id': user_id}  # Menggunakan string user_id langsung
        ).sort('login_time', -1))

        logger.info(f"Found {len(histories)} records for user {user_id}")

        # Format histories
        formatted_histories = []
        for history in histories:
            try:
                formatted_history = {
                    '_id': str(history['_id']),
                    'user_id': str(history['user_id']),
                    'login_time': history['login_time'],  # Sudah dalam format string
                    'ip_address': history.get('ip_address', 'Unknown'),
                    'device_info': history.get('device_info', 'Unknown'),
                    'status': history.get('status', 'unknown'),
                    'created_at': history['created_at']  # Sudah dalam format string
                }
                formatted_histories.append(formatted_history)
                logger.info(f"Successfully formatted history: {formatted_history}")
            except Exception as e:
                logger.error(f"Error formatting history: {str(e)}")
                continue

        logger.info(f"=== End Fetching Login History ===")
        logger.info(f"Returning {len(formatted_histories)} formatted histories")
        
        return jsonify({
            'message': 'Riwayat login berhasil diambil',
            'histories': formatted_histories
        }), 200
    except Exception as e:
        logger.error(f"Error in get_user_login_history: {str(e)}")
        return jsonify({'message': f'Terjadi kesalahan: {str(e)}'}), 500

@login_history_bp.route('/<history_id>', methods=['DELETE'])
@token_required
def delete_login_history(current_user, history_id):
    try:
        db = get_db()
        # Cari history dengan _id string
        history = db.login_histories.find_one({'_id': history_id})

        if not history:
            return jsonify({'message': 'Riwayat login tidak ditemukan'}), 404

        # Verifikasi bahwa user yang menghapus adalah pemilik riwayat
        if str(history['user_id']) != str(current_user._id):
            return jsonify({'message': 'Unauthorized'}), 403

        db.login_histories.delete_one({'_id': history_id})
        return jsonify({'message': 'Riwayat login berhasil dihapus'}), 200
    except Exception as e:
        return jsonify({'message': f'Terjadi kesalahan: {str(e)}'}), 500 