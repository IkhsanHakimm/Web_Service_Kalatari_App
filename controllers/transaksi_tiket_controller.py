from flask import request, jsonify, render_template
from models.transaksi_tiket_model import TransaksiTiket
from database import get_db
from datetime import datetime
from bson import ObjectId
import midtransclient
from config import Config
import re

class TransaksiTiketController:
    @staticmethod
    def checkout():
        db = get_db()
        data = request.json
        # Validasi email
        if not data.get('email') or not re.match(r'^[^@]+@[^@]+\.[^@]+$', data['email']):
            return jsonify({'error': 'Email harus diisi dan valid'}), 400
        transaksi = TransaksiTiket(
            user_id=data['user_id'],
            event_id=data['event_id'],
            qty=data['qty'],
            total=data['total'],
            status='pending',
            payment_type=data.get('payment_type'),
            expired_at=datetime.utcnow()  # bisa diatur expired time sesuai kebutuhan
        )
        result = db.transaksi_tiket.insert_one(transaksi.to_dict())
        transaksi._id = result.inserted_id

        # Integrasi Midtrans Snap
        snap = midtransclient.Snap(
            is_production=False,
            server_key=Config.MIDTRANS_SERVER_KEY,
            client_key=Config.MIDTRANS_CLIENT_KEY
        )
        order_id = f"TIKET-{str(transaksi._id)}"
        snap_params = {
            "transaction_details": {
                "order_id": order_id,
                "gross_amount": transaksi.total
            },
            "customer_details": {
                "first_name": data.get('name', 'User'),
                "email": data.get('email', ''),
                "phone": data.get('phone', '')
            },
            "item_details": [
                {
                    "id": transaksi.event_id,
                    "price": transaksi.total,
                    "quantity": transaksi.qty,
                    "name": "Tiket Event"
                }
            ]
        }
        snap_response = snap.create_transaction(snap_params)
        payment_token = snap_response['token']
        payment_url = snap_response['redirect_url']
        # Simpan token dan url ke transaksi
        db.transaksi_tiket.update_one(
            {'_id': transaksi._id},
            {'$set': {'payment_token': payment_token, 'payment_url': payment_url, 'order_id': order_id}}
        )
        transaksi.payment_token = payment_token
        transaksi.payment_url = payment_url
        transaksi.order_id = order_id
        return jsonify({
            'transaksi': transaksi.to_dict(),
            'payment_url': payment_url
        }), 201

    @staticmethod
    def detail(transaksi_id):
        db = get_db()
        try:
            transaksi = db.transaksi_tiket.find_one({'_id': ObjectId(transaksi_id)})
        except Exception:
            return jsonify({'error': 'ID tidak valid'}), 400
        if not transaksi:
            return jsonify({'error': 'Transaksi tidak ditemukan'}), 404
        # Perjelas response agar frontend mudah polling status
        return jsonify({
            'status': 'success',
            'transaksi_id': transaksi_id,
            'payment_status': transaksi.get('status', 'pending'),
            'payment_url': transaksi.get('payment_url'),
            'total': transaksi.get('total'),
            'event_id': transaksi.get('event_id'),
            'qty': transaksi.get('qty'),
            'created_at': transaksi.get('created_at'),
            'updated_at': transaksi.get('updated_at'),
            # tambahkan field lain jika perlu
        }), 200

    @staticmethod
    def list_user(user_id):
        db = get_db()
        transaksi_list = list(db.transaksi_tiket.find({'user_id': user_id}))
        return jsonify([TransaksiTiket.from_dict(t).to_dict() for t in transaksi_list])

    @staticmethod
    def bayar():
        # Endpoint ini dinonaktifkan, pembayaran hanya diproses otomatis oleh webhook Midtrans
        return jsonify({'error': 'Pembayaran hanya diproses otomatis oleh Midtrans'}), 403

    @staticmethod
    def list_admin():
        db = get_db()
        transaksi = list(db.transaksi_tiket.find())
        return render_template('transaksi/list.html', transaksi=transaksi)

    @staticmethod
    def midtrans_webhook():
        db = get_db()
        notif = request.json
        order_id = notif.get('order_id')
        transaction_status = notif.get('transaction_status')
        # Simpan status dari Midtrans langsung ke database
        result = db.transaksi_tiket.update_one(
            {'order_id': order_id},
            {'$set': {'status': transaction_status, 'updated_at': datetime.utcnow().isoformat()}}
        )
        if result.matched_count == 0:
            return jsonify({'message': 'Transaksi tidak ditemukan'}), 404
        return jsonify({'message': 'Notifikasi diterima', 'status': transaction_status}), 200 