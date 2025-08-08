from datetime import datetime

class DetectionHistory:
    def __init__(self, user_id, detected_at, prediction, confidence, filename=None):
        self.user_id = str(user_id)
        self.detected_at = detected_at
        self.prediction = prediction
        self.confidence = confidence
        self.filename = filename

    def to_dict(self):
        return {
            'user_id': self.user_id,
            'detected_at': self.detected_at.isoformat(),
            'prediction': self.prediction,
            'confidence': self.confidence,
            'filename': self.filename
        }

    @staticmethod
    def from_dict(data):
        return DetectionHistory(
            user_id=data['user_id'],
            detected_at=datetime.fromisoformat(data['detected_at']),
            prediction=data['prediction'],
            confidence=data['confidence'],
            filename=data.get('filename')
        ) 