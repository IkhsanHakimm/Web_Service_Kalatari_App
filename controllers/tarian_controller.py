from flask import jsonify, request, redirect, url_for, flash, render_template
from models.tarian_model import Tarian
from database import get_db
import os
from werkzeug.utils import secure_filename
from config import Config
from bson import ObjectId
from datetime import datetime

class TarianController:
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

    @staticmethod
    def allowed_file(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in TarianController.ALLOWED_EXTENSIONS

    @staticmethod
    def get_all():
        try:
            db = get_db()
            # Get optional kota_asal parameter from query string
            kota_asal = request.args.get('kota_asal')

            query = {}
            if kota_asal:
                query['kota_asal'] = kota_asal

            tarians = list(db.tarians.find(query))
            result = []
            for tarian in tarians:
                try:
                    # Pastikan semua field yang diperlukan ada
                    if all(key in tarian for key in ['nama_tarian', 'deskripsi']):
                        tarian_obj = Tarian.from_dict(tarian)
                        result.append(tarian_obj.to_dict())
                except Exception as e:
                    print(f"Error converting tarian: {e}")
                    continue

            return jsonify({
                'status': 'success',
                'data': result
            })
        except Exception as e:
            print(f"Error in get_all: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500

    @staticmethod
    def get_by_id(id):
        try:
            db = get_db()
            tarian = db.tarians.find_one({'_id': ObjectId(id)})
            if not tarian:
                return jsonify({
                    'status': 'error',
                    'message': 'Tarian not found'
                }), 404

            # Pastikan semua field yang diperlukan ada
            if not all(key in tarian for key in ['nama_tarian', 'deskripsi']):
                return jsonify({
                    'status': 'error',
                    'message': 'Invalid tarian data'
                }), 400

            tarian_obj = Tarian.from_dict(tarian)
            return jsonify({
                'status': 'success',
                'data': tarian_obj.to_dict()
            })
        except Exception as e:
            print(f"Error in get_by_id: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500

    @staticmethod
    def create():
        db = get_db()
        if 'gambar' in request.files:
            file = request.files['gambar']
            if file and TarianController.allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
                file.save(filepath)
                gambar_url = filename
            else:
                return jsonify({'error': 'Invalid file type'}), 400
        else:
            gambar_url = request.form.get('gambar_url')

        tarian = Tarian(
            nama_tarian=request.form.get('nama_tarian'),
            deskripsi=request.form.get('deskripsi'),
            gambar_url=gambar_url,
            kota_asal=request.form.get('kota_asal')
        )
        
        result = db.tarians.insert_one(tarian.to_dict())
        tarian._id = result.inserted_id
        return jsonify(tarian.to_dict()), 201

    @staticmethod
    def update(id):
        db = get_db()
        tarian = db.tarians.find_one({'_id': id})
        if not tarian:
            return jsonify({'error': 'Tarian not found'}), 404

        if 'gambar' in request.files:
            file = request.files['gambar']
            if file and TarianController.allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
                file.save(filepath)
                gambar_url = filename
            else:
                return jsonify({'error': 'Invalid file type'}), 400
        else:
            gambar_url = request.form.get('gambar_url')

        update_data = {
            'nama_tarian': request.form.get('nama_tarian', tarian['nama_tarian']),
            'deskripsi': request.form.get('deskripsi', tarian['deskripsi']),
            'gambar_url': gambar_url or tarian['gambar_url'],
            'kota_asal': request.form.get('kota_asal', tarian.get('kota_asal')),
            'updated_at': datetime.utcnow().isoformat()
        }

        db.tarians.update_one({'_id': id}, {'$set': update_data})
        updated_tarian = db.tarians.find_one({'_id': id})
        return jsonify(Tarian.from_dict(updated_tarian).to_dict())

    @staticmethod
    def delete(id):
        db = get_db()
        result = db.tarians.delete_one({'_id': ObjectId(id)})
        if result.deleted_count == 0:
            return jsonify({'error': 'Tarian not found'}), 404
        return jsonify({'message': 'Tarian deleted successfully'})

    @staticmethod
    def create_form():
        if request.method == 'POST':
            db = get_db()
            if 'gambar' in request.files:
                file = request.files['gambar']
                if file and TarianController.allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
                    file.save(filepath)
                    gambar_url = filename
                else:
                    flash('Tipe file tidak valid', 'error')
                    return redirect(url_for('tarian.index'))
            else:
                gambar_url = request.form.get('gambar_url')

            tarian = Tarian(
                nama_tarian=request.form.get('nama_tarian'),
                deskripsi=request.form.get('deskripsi'),
                gambar_url=gambar_url,
                kota_asal=request.form.get('kota_asal')
            )
            
            result = db.tarians.insert_one(tarian.to_dict())
            tarian._id = result.inserted_id
            flash('Tarian berhasil ditambahkan', 'success')
            return redirect(url_for('tarian.index'))
        
        return render_template('tarian/form.html')

    @staticmethod
    def update_form(id):
        db = get_db()
        tarian = db.tarians.find_one({'_id': id})
        if not tarian:
            flash('Tarian tidak ditemukan', 'error')
            return redirect(url_for('tarian.index'))

        if request.method == 'POST':
            if 'gambar' in request.files and request.files['gambar'].filename:
                file = request.files['gambar']
                if file and TarianController.allowed_file(file.filename):
                    filename = secure_filename(file.filename)
                    filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
                    file.save(filepath)
                    gambar_url = filename
                else:
                    flash('Tipe file tidak valid', 'error')
                    return redirect(url_for('tarian.edit', id=id))
            else:
                gambar_url = request.form.get('gambar_url')

            update_data = {
                'nama_tarian': request.form.get('nama_tarian'),
                'deskripsi': request.form.get('deskripsi'),
                'gambar_url': gambar_url or tarian['gambar_url'],
                'kota_asal': request.form.get('kota_asal', tarian.get('kota_asal')),
                'updated_at': datetime.utcnow().isoformat()
            }

            db.tarians.update_one({'_id': id}, {'$set': update_data})
            flash('Tarian berhasil diupdate', 'success')
            return redirect(url_for('tarian.index'))
        
        return redirect(url_for('tarian.index'))

    @staticmethod
    def delete_form(id):
        try:
            print("ID yang diterima untuk hapus:", id, type(id))
            db = get_db()
            print("Semua ID di database:", [str(x['_id']) for x in db.tarians.find()])
            # Pastikan ID valid
            if not id:
                flash('ID tarian tidak valid', 'error')
                return redirect(url_for('tarian.index'))
                
            result = db.tarians.delete_one({'_id': id})
            if result.deleted_count == 0:
                flash('Tarian tidak ditemukan', 'error')
            else:
                flash('Tarian berhasil dihapus', 'success')
            return redirect(url_for('tarian.index'))
        except Exception as e:
            flash(f'Terjadi kesalahan: {str(e)}', 'error')
            return redirect(url_for('tarian.index')) 