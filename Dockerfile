FROM node:22-bookworm-slim AS frontend-build

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

ARG RENDER_GIT_COMMIT
ARG QUANTCI_BUILD_REVISION
ENV RENDER_GIT_COMMIT=$RENDER_GIT_COMMIT QUANTCI_BUILD_REVISION=$QUANTCI_BUILD_REVISION
RUN npm run build

FROM python:3.14.10-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    QUANTCI_ENV=production \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    OPENBLAS_NUM_THREADS=1 \
    PORT=10000

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    libgomp1 \
    libstdc++6 \
    ca-certificates \
    git && \
    rm -rf /var/lib/apt/lists/*

COPY requirements-runtime.txt .

RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements-runtime.txt && \
    python -m pip check

COPY . .

COPY --from=frontend-build /app/frontend/dist /app/frontend/dist

RUN useradd --create-home quantci && \
    chown -R quantci:quantci /app

USER quantci

EXPOSE 10000

ARG QUANTCI_BUILD_REVISION
ENV QUANTCI_BUILD_REVISION=$QUANTCI_BUILD_REVISION

CMD ["python", "-m", "backend.app.start"]
