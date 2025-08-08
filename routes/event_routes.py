from flask import Blueprint, request
from controllers.event_controller import EventController

# Blueprint untuk admin event
event_admin_bp = Blueprint('event_admin', __name__)

# Halaman list event + form/modal (admin)
@event_admin_bp.route('/admin/event', methods=['GET', 'POST'])
def event_admin_list():
    if request.method == 'POST':
        return EventController.create_admin()
    return EventController.list_admin()

# Edit event (admin, via modal/form)
@event_admin_bp.route('/admin/event/edit/<string:event_id>', methods=['POST'])
def event_admin_edit(event_id):
    return EventController.edit_admin(event_id)

# Hapus event (admin, via tombol di list)
@event_admin_bp.route('/admin/event/delete/<string:event_id>', methods=['POST'])
def event_admin_delete(event_id):
    return EventController.delete_admin(event_id)

# Blueprint untuk API event (user/mobile)
event_api_bp = Blueprint('event_api', __name__)

@event_api_bp.route('/api/event', methods=['GET'])
def api_event_list():
    return EventController.list_api()

@event_api_bp.route('/api/event/<string:event_id>', methods=['GET'])
def api_event_detail(event_id):
    return EventController.detail_api(event_id)

