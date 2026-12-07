FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DUAL_MODEL_MODE=onnx
ENV ORT_THREADS=1

COPY requirements.txt requirements-onnx.txt pyproject.toml ./
COPY src/ ./src/

RUN pip install --no-cache-dir -r requirements-onnx.txt

COPY backend/ ./backend/
COPY scripts/quality_check.py scripts/eye_view_check.py scripts/preprocess_images.py ./scripts/

EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8080} --workers 1"]