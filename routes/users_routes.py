from flask import Blueprint, render_template
from flask_login import login_required
from models.admin_model import Admin
from database import get_db

users_bp = Blueprint('users', __name__, url_prefix='/users')

@users_bp.route('/')
@login_required
def index():
    db = get_db()
    users_data = list(db.admins.find())
    users = [Admin.from_dict(user_data) for user_data in users_data]
    total_users = len(users)
    return render_template('users.html', users=users, total_users=total_users) 