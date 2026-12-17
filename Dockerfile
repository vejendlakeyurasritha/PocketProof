# Stage 1: Build React + TypeScript + Vite frontend
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI backend + built SPA
FROM python:3.13-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    APP_TIMEZONE=Asia/Kolkata \
    PORT=8000

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY data /app/data
COPY scripts /app/scripts
COPY docs /app/docs
COPY PARAM_API_SPEC.md /app/PARAM_API_SPEC.md
COPY EVALUATION.md /app/EVALUATION.md
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

RUN mkdir -p /app/storage/documents /app/storage/database /app/storage/embeddings \
    && python /app/scripts/generate_demo_documents.py \
    && python /app/scripts/seed_database.py

WORKDIR /app/backend
EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
