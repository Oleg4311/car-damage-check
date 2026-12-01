# Сборка фронтенда
FROM node:26-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
# API на том же адресе, что и страница
RUN VITE_API_URL= npm run build

# Backend, который заодно раздаёт собранный фронтенд
FROM python:3.15-slim
# 1: добавить torch (CPU) и зависимости инференса; образ станет намного больше
ARG WITH_MODEL=0
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DEFAULT_TIMEOUT=120 PIP_RETRIES=10
WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements-model.txt ./
RUN if [ "$WITH_MODEL" = "1" ]; then \
      pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu \
      && pip install --no-cache-dir -r requirements-model.txt; \
    else \
      pip install --no-cache-dir -r requirements.txt; \
    fi
COPY backend/app ./app
COPY --from=frontend /frontend/dist /app/frontend/dist
RUN useradd --system app
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=60s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/status', timeout=2)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
