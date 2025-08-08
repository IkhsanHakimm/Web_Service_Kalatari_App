from flask import Blueprint, render_template, flash, redirect, url_for, jsonify
from controllers.tarian_controller import TarianController
from models.tarian_model import Tarian
from database import get_db
from flask_login import login_required
import logging
from bson import ObjectId
from routes.user_auth_routes import token_required

logger = logging.getLogger(__name__)
tarian_bp = Blueprint('tarian', __name__)

# Web Routes
@tarian_bp.route('/')
@login_required
def index():
    try:
        db = get_db()
        tarians_data = list(db.tarians.find())
        tarians = []
        for tarian_data in tarians_data:
            try:
                tarian = Tarian.from_dict(tarian_data)
                tarians.append(tarian)
            except Exception as e:
                logger.error(f"Error converting tarian data: {e}")
                continue
        return render_template('tarian/index.html', tarians=tarians)
    except Exception as e:
        logger.error(f"Error in tarian index: {e}")
        flash('Terjadi kesalahan saat mengambil data tarian', 'error')
        return render_template('tarian/index.html', tarians=[])

@tarian_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    try:
        return TarianController.create_form()
    except Exception as e:
        logger.error(f"Error in tarian create: {e}")
        flash('Terjadi kesalahan saat membuat tarian', 'error')
        return redirect(url_for('tarian.index'))

@tarian_bp.route('/edit/<string:id>', methods=['GET', 'POST'])
@login_required
def edit(id):
    try:
        if not ObjectId.is_valid(id):
            flash('ID tarian tidak valid', 'error')
            return redirect(url_for('tarian.index'))
        return TarianController.update_form(id)
    except Exception as e:
        logger.error(f"Error in tarian edit: {e}")
        flash('Terjadi kesalahan saat mengedit tarian', 'error')
        return redirect(url_for('tarian.index'))

@tarian_bp.route('/delete/<string:id>', methods=['POST'])
@login_required
def delete(id):
    try:
        if not ObjectId.is_valid(id):
            flash('ID tarian tidak valid', 'error')
            return redirect(url_for('tarian.index'))
        return TarianController.delete_form(id)
    except Exception as e:
        logger.error(f"Error in tarian delete: {e}")
        flash('Terjadi kesalahan saat menghapus tarian', 'error')
        return redirect(url_for('tarian.index'))

# USER API Routes
@tarian_bp.route('/api/tarian', methods=['GET'])
@token_required
def get_all_tarian(current_user):
    try:
        return TarianController.get_all()
    except Exception as e:
        logger.error(f"Error in get_all_tarian: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@tarian_bp.route('/api/tarian/<string:id>', methods=['GET'])
@token_required
def get_tarian(current_user, id):
    try:
        if not ObjectId.is_valid(id):
            return jsonify({'error': 'Invalid ID'}), 400
        return TarianController.get_by_id(id)
    except Exception as e:
        logger.error(f"Error in get_tarian: {e}")
        return jsonify({'error': 'Internal server error'}), 500

