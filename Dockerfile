FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt .
COPY requirements-ml.txt .

RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt -r requirements-ml.txt \
    && python -m pip check

COPY backend ./backend
COPY frontend ./frontend

COPY machine_learning/artifacts/techwatch_ml_v1.joblib ./machine_learning/artifacts/
COPY machine_learning/artifacts/techwatch_ml_v1_metadata.json ./machine_learning/artifacts/

COPY machine_learning/artifacts/techwatch_ml_v2.joblib ./machine_learning/artifacts/
COPY machine_learning/artifacts/techwatch_ml_v2_metadata.json ./machine_learning/artifacts/

COPY machine_learning/artifacts/techwatch_ml_v3.joblib ./machine_learning/artifacts/
COPY machine_learning/artifacts/techwatch_ml_v3_metadata.json ./machine_learning/artifacts/

COPY tests ./tests
COPY .streamlit ./.streamlit

RUN mkdir -p /app/data \
    /app/backend/reports/generated

EXPOSE 8000 8501

CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000", "--workers", "1"]
