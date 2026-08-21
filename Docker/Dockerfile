# ==========================================
# STAGE 1: Build del Frontend (Node.js 20)
# ==========================================
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend

# Copia delle dipendenze ed installazione
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci || npm install

# Copia del codice sorgente frontend e build per la produzione
COPY frontend/ ./
RUN npm run build

# ==========================================
# STAGE 2: Runtime Backend (Python 3.12 Slim)
# ==========================================
FROM python:3.12-slim

# Variabili d'ambiente per Python e LANDrop Pro
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/backend \
    LANDROP_HOST=0.0.0.0 \
    LANDROP_PORT=8765 \
    LANDROP_DIRECTORY_ROOT=/zimaos/downloads \
    LANDROP_DESTINATION=/zimaos/downloads/LANDrop-Ricevuti \
    LANDROP_DOWNLOAD_DIRECTORY=/zimaos/downloads/LANDrop-Condivisi \
    LANDROP_CONFIG_FILE=/app/data/settings.json

WORKDIR /app

# Installazione librerie di sistema essenziali (inclusa python3-tk per compatibilità)
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-tk \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copia e installazione dei requisiti Python
COPY Docker/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copia del backend e delle risorse condivise
COPY backend /app/backend
COPY shared /app/shared

# Copia del frontend compilato dallo Stage 1
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

# Creazione delle directory destinate ai volumi di dati
RUN mkdir -p /zimaos/downloads/LANDrop-Ricevuti \
    /zimaos/downloads/LANDrop-Condivisi \
    /app/data

# Porta di rete esposta
EXPOSE 8765

# Healthcheck di verifica dello stato del servizio
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8765/api/status || exit 1

# Esecuzione del server Uvicorn
WORKDIR /app/backend
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8765"]
