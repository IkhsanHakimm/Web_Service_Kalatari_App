import os
import tempfile
from flask import Blueprint, request, jsonify
from models.deteksi_history_model import DetectionHistory
from database import get_db
from datetime import datetime
from routes.user_auth_routes import token_required
import numpy as np
import tensorflow as tf
import mediapipe as mp

# Blueprint

deteksi_bp = Blueprint('deteksi', __name__)

# Load model Keras sekali saja
deteksi_model = tf.keras.models.load_model(os.path.join('models', 'deteksi', 'best_model.keras'))

# Helper: ekstrak pose dari video
mp_pose = mp.solutions.pose

# Mapping label ke nama tari
LABEL_MAP = {
    0: "Tari Dolalak",
    1: "tari baladewan",
    2: "tari bondan kendi",
    3: "tari cepetan",
    4: "tari endel",
    5: "tari gambir anom",
    6: "tari gambyong",
    7: "tari jalungmas",
    8: "tari kridhajati",
    9: "tari luyung"
}

def extract_pose_from_video(video_path):
    import cv2
    pose = mp_pose.Pose(static_image_mode=False, min_detection_confidence=0.5)
    cap = cv2.VideoCapture(video_path)
    all_landmarks = []
    frame_count = 0
    fps = cap.get(cv2.CAP_PROP_FPS) or 30  # default 30 jika tidak terbaca
    max_frames = int(min(fps * 10, 300))  # maksimal 10 detik ATAU 300 frame
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frame_count += 1
        if frame_count > max_frames:
            break
        if frame_count % 5 != 0:  # sampling setiap 5 frame
            continue
        frame = cv2.resize(frame, (256, 256))  # resize agar lebih cepat
        image_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(image_rgb)
        if results.pose_landmarks:
            landmarks = np.array([[lm.x, lm.y, lm.z, lm.visibility] for lm in results.pose_landmarks.landmark]).flatten()
            all_landmarks.append(landmarks)
    cap.release()
    pose.close()
    if not all_landmarks:
        return None
    return np.mean(all_landmarks, axis=0)

@deteksi_bp.route('/deteksi/upload', methods=['POST'])
@token_required
def deteksi_upload(current_user):
    if 'video' not in request.files:
        return jsonify({'message': 'File video tidak ditemukan'}), 400
    video = request.files['video']
    if video.filename == '':
        return jsonify({'message': 'Nama file kosong'}), 400
    # Simpan file sementara
    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp:
        video.save(temp.name)
        temp_path = temp.name
    try:
        # Ekstrak pose
        pose_features = extract_pose_from_video(temp_path)
        if pose_features is None:
            os.remove(temp_path)
            return jsonify({'message': 'Tidak ditemukan pose pada video'}), 400
        # Prediksi
        pose_features = np.expand_dims(pose_features, axis=0)  # batch 1
        pred = deteksi_model.predict(pose_features)
        pred_label = int(np.argmax(pred))
        confidence = float(np.max(pred))
        pred_name = LABEL_MAP.get(pred_label, str(pred_label))
        # Simpan riwayat deteksi
        db = get_db()
        history = DetectionHistory(
            user_id=current_user._id,
            detected_at=datetime.utcnow(),
            prediction=pred_name,
            confidence=confidence,
            filename=None  # Tidak simpan file
        )
        db.deteksi_histories.insert_one(history.to_dict())
        # Hapus file sementara
        os.remove(temp_path)
        return jsonify({
            'prediction': pred_name,
            'confidence': confidence
        }), 200
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        return jsonify({'message': f'Error: {str(e)}'}), 500

@deteksi_bp.route('/deteksi/history', methods=['GET'])
@token_required
def deteksi_history(current_user):
    try:
        db = get_db()
        histories = list(db.deteksi_histories.find({'user_id': str(current_user._id)}))
        for h in histories:
            h['_id'] = str(h['_id'])
        return jsonify({'histories': histories}), 200
    except Exception as e:
        return jsonify({'message': f'Error: {str(e)}'}), 500 