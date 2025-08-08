from flask import request, jsonify, render_template, redirect, url_for, flash
from models.event_model import Event
from database import get_db
from datetime import datetime
from bson import ObjectId
from werkzeug.utils import secure_filename
import os

class EventController:
    @staticmethod
    def list_api():
        db = get_db()
        events = list(db.events.find().sort('tanggal', -1))
        return jsonify([Event.from_dict(e).to_dict() for e in events])

    @staticmethod
    def detail_api(event_id):
        db = get_db()
        event = db.events.find_one({'_id': event_id})
        if not event:
            return jsonify({'error': 'Event not found'}), 404
        return jsonify(Event.from_dict(event).to_dict())

    @staticmethod
    def create_api():
        db = get_db()
        data = request.json
        event = Event(
            nama_event=data['nama_event'],
            deskripsi=data.get('deskripsi'),
            tanggal=datetime.fromisoformat(data['tanggal']),
            lokasi=data.get('lokasi'),
            gambar_url=data.get('gambar_url'),
            harga=data['harga'],
            kuota=data['kuota']
        )
        result = db.events.insert_one(event.to_dict())
        event._id = result.inserted_id
        return jsonify(event.to_dict()), 201

    @staticmethod
    def update_api(event_id):
        db = get_db()
        event = db.events.find_one({'_id': event_id})
        if not event:
            return jsonify({'error': 'Event not found'}), 404

        data = request.json
        update_data = {
            'nama_event': data['nama_event'],
            'deskripsi': data.get('deskripsi'),
            'tanggal': datetime.fromisoformat(data['tanggal']),
            'lokasi': data.get('lokasi'),
            'gambar_url': data.get('gambar_url'),
            'harga': data['harga'],
            'kuota': data['kuota'],
            'updated_at': datetime.utcnow()
        }

        db.events.update_one({'_id': event_id}, {'$set': update_data})
        updated_event = db.events.find_one({'_id': event_id})
        return jsonify(Event.from_dict(updated_event).to_dict())

    @staticmethod
    def delete_api(event_id):
        db = get_db()
        result = db.events.delete_one({'_id': event_id})
        if result.deleted_count == 0:
            return jsonify({'error': 'Event not found'}), 404
        return jsonify({'message': 'Event deleted'})

    # ADMIN WEB CRUD
    @staticmethod
    def list_admin():
        db = get_db()
        events = list(db.events.find().sort('tanggal', -1))
        return render_template('event/list.html', events=[Event.from_dict(e).to_dict() for e in events])

    @staticmethod
    def create_admin():
        if request.method == 'POST':
            db = get_db()
            nama_event = request.form['nama_event']
            deskripsi = request.form.get('deskripsi')
            tanggal = datetime.fromisoformat(request.form['tanggal'])
            lokasi = request.form.get('lokasi')
            harga = request.form['harga']
            kuota = request.form['kuota']

            # Handle file upload
            gambar_file = request.files.get('gambar')
            gambar_url = ''
            if gambar_file and gambar_file.filename:
                filename = secure_filename(gambar_file.filename)
                upload_path = os.path.join('static', 'uploads', filename)
                gambar_file.save(upload_path)
                gambar_url = filename

            event = Event(
                nama_event=nama_event,
                deskripsi=deskripsi,
                tanggal=tanggal,
                lokasi=lokasi,
                gambar_url=gambar_url,
                harga=harga,
                kuota=kuota
            )

            result = db.events.insert_one(event.to_dict())
            event._id = result.inserted_id

            flash('Event berhasil ditambahkan', 'event')
            return redirect(url_for('event_admin.event_admin_list'))
        return render_template('event/form.html', event=None)

    @staticmethod
    def delete_admin(event_id):
        db = get_db()
        try:
            print(f"Deleting event with ID: {event_id}")
            event = db.events.find_one({'_id': event_id})
            if not event:
                print(f"Event not found with ID: {event_id}")
                flash('Event tidak ditemukan', 'event')
                return redirect(url_for('event_admin.event_admin_list'))
            result = db.events.delete_one({'_id': event_id})
            print(f"Delete result: {result.deleted_count}")
            if result.deleted_count > 0:
                flash('Event berhasil dihapus', 'event')
            else:
                flash('Gagal menghapus event', 'event')
        except Exception as e:
            print(f"Error in delete_admin: {str(e)}")
            flash(f'Error: {str(e)}', 'event')
        return redirect(url_for('event_admin.event_admin_list'))

    @staticmethod
    def edit_admin(event_id):
        db = get_db()
        try:
            event = db.events.find_one({'_id': event_id})
            if not event:
                flash('Event tidak ditemukan', 'event')
                return redirect(url_for('event_admin.event_admin_list'))
            if request.method == 'POST':
                update_data = {
                    'nama_event': request.form['nama_event'],
                    'deskripsi': request.form.get('deskripsi', ''),
                    'tanggal': datetime.fromisoformat(request.form['tanggal']),
                    'lokasi': request.form.get('lokasi', ''),
                    'harga': float(request.form['harga']),
                    'kuota': int(request.form['kuota']),
                    'updated_at': datetime.utcnow()
                }
                # Handle file upload
                gambar_file = request.files.get('gambar')
                if gambar_file and gambar_file.filename:
                    filename = secure_filename(gambar_file.filename)
                    upload_path = os.path.join('static', 'uploads', filename)
                    gambar_file.save(upload_path)
                    update_data['gambar_url'] = filename
                else:
                    # Jika tidak upload baru, gunakan gambar lama
                    update_data['gambar_url'] = event.get('gambar_url', '')
                result = db.events.update_one(
                    {'_id': event_id},
                    {'$set': update_data}
                )
                if result.modified_count > 0:
                    flash('Event berhasil diupdate', 'event')
                else:
                    flash('Tidak ada perubahan yang dilakukan', 'event')
                return redirect(url_for('event_admin.event_admin_list'))
            return render_template('event/form.html', event=Event.from_dict(event).to_dict())
        except Exception as e:
            flash(f'Error: {str(e)}', 'event')
            return redirect(url_for('event_admin.event_admin_list')) 