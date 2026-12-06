"""Exercise ONNX integration at the service boundary with fake DB and storage."""
from types import SimpleNamespace

import cv2
import numpy as np

from backend import onnx_model, service


def test_screening_uses_processed_image_and_persists_full_precision(monkeypatch):
    photo = np.zeros((512, 512, 3), dtype=np.uint8)
    image_bytes = cv2.imencode('.jpg', photo)[1].tobytes()
    probability = 0.014734399926332933
    predictions = {
        'cataract': {'raw_score': -3.0, 'calibrated_score': 0.002, 'result': 'no_concern'},
        'glaucoma': {'raw_score': -1.25, 'calibrated_score': probability, 'result': 'uncertain'},
    }
    calls = []

    class FakeConnection:
        def execute(self, query, args=()):
            sql = ' '.join(query.split())
            calls.append((sql, args))

            if sql == "SELECT 1 FROM patients WHERE id = %s AND created_by = %s":
                value = {"exists": 1} if args == ("P-001", 1) else None
            elif sql.startswith("INSERT INTO condition_results"):
                value = {"id": 1}
            else:
                value = None

            return SimpleNamespace(fetchone=lambda: value)

    monkeypatch.setattr(service, 'get_patient', lambda *args: {})
    monkeypatch.setattr(service, 'get_image_row', lambda *args: {
        'patient_id': 'P-001', 'eye': 'left', 'quality_status': 'passed', 'sha256': None,
    })
    monkeypatch.setattr(service, 'model_version', lambda *args: {'id': onnx_model.VERSION, 'is_mock': False})
    monkeypatch.setattr(service.db, 'next_id_postgres', lambda conn, table, prefix, width: prefix + '0001')
    downloads, uploads, inferences = [], [], []

    def download(bucket, path):
        downloads.append((bucket, path))
        return image_bytes

    def screen(image):
        inferences.append(image.shape)
        return predictions, {'cataract': None, 'glaucoma': photo}

    monkeypatch.setattr(service, 'storage_download', download)
    monkeypatch.setattr(service, 'storage_upload', lambda bucket, path, content: uploads.append((bucket, path)))
    monkeypatch.setattr(onnx_model, 'get_runtime', lambda: SimpleNamespace(screen=screen))
    assert service.create_screening(FakeConnection(), 1, 'P-001', 'left', 'IMG-0001') == 'SCR-0001'
    assert downloads == [('processed-images', 'IMG-0001_512.jpg')]
    assert inferences == [(512, 512, 3)]
    screening = [args for sql, args in calls if sql.startswith('INSERT INTO screenings')][0]
    assert screening[-2:] == (onnx_model.VERSION, 'refer')
    results = [args for sql, args in calls if sql.startswith('INSERT INTO condition_results')]
    assert results[1] == ('SCR-0001', 'glaucoma', -1.25, probability, 'uncertain')
    assert uploads == [('heatmaps', 'HM-0001.jpg')]
    assert len([sql for sql, _ in calls if sql.startswith('INSERT INTO heatmaps')]) == 1
