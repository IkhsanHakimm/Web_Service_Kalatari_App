from flask import Blueprint
from controllers.transaksi_tiket_controller import TransaksiTiketController

tiket_api_bp = Blueprint('tiket_api', __name__)

# Checkout/beli tiket
@tiket_api_bp.route('/api/tiket/checkout', methods=['POST'])
def checkout():
    return TransaksiTiketController.checkout()

# Detail transaksi tiket
@tiket_api_bp.route('/api/tiket/<string:transaksi_id>', methods=['GET'])
def detail(transaksi_id):
    return TransaksiTiketController.detail(transaksi_id)

# List transaksi tiket user
@tiket_api_bp.route('/api/tiket/user/<string:user_id>', methods=['GET'])
def list_user(user_id):
    return TransaksiTiketController.list_user(user_id)

# Konfirmasi pembayaran
@tiket_api_bp.route('/api/tiket/bayar', methods=['POST'])
def bayar():
    return TransaksiTiketController.bayar()

# List transaksi tiket untuk admin
@tiket_api_bp.route('/admin/transaksi', methods=['GET'])
def admin_list_transaksi():
    return TransaksiTiketController.list_admin()

# Webhook Midtrans
@tiket_api_bp.route('/api/tiket/midtrans-webhook', methods=['POST'])
def midtrans_webhook():
    return TransaksiTiketController.midtrans_webhook() 