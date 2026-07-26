# Emet — trust layer for enterprise AI.
#
# One container that runs the FastAPI app + a bundled Ollama for embeddings + a
# headless Chromium for the web-automation path. Sized for a fat-RAM free host
# (Hugging Face Spaces: 16 GB, non-root UID 1000, port 7860). Postgres+pgvector is
# NOT in here — point DATABASE_URL at a managed free tier (Neon/Supabase). See DEPLOY.md.
FROM python:3.12-slim

# --- system deps (root) ----------------------------------------------------
# curl/ca-certificates: fetch the ollama installer. The rest are Chromium's shared
# libs so Playwright can launch headless; installing them here (as root) means the
# per-user `playwright install chromium` later only needs the browser binary.
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      curl ca-certificates gnupg zstd \
      libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
      libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 \
      libgbm1 libpango-1.0-0 libcairo2 libasound2 libatspi2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Ollama binary (embedding backend). Installed to /usr/local/bin, usable by any user.
RUN curl -fsSL https://ollama.com/install.sh | sh

# --- non-root user (HF Spaces runs the container as UID 1000) ---------------
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    OLLAMA_HOST=http://127.0.0.1:11434 \
    OLLAMA_MODELS=/home/user/.ollama/models \
    PLAYWRIGHT_BROWSERS_PATH=/home/user/.cache/ms-playwright \
    EMET_BROWSER_HEADLESS=1 \
    EMET_BROWSER_PROFILE_DIR=/home/user/app/.browser_profile \
    EMET_ENV=production
WORKDIR /home/user/app

# --- python deps (cached unless requirements change) ------------------------
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt \
    && python -m spacy download en_core_web_lg \
    && python -m playwright install chromium

# --- bake the embedding model into the image --------------------------------
# Start ollama transiently during build, pull nomic-embed-text, stop it. The model
# lands in OLLAMA_MODELS, which is an image layer — so it survives restarts on hosts
# with ephemeral disks (no re-download on every cold start).
RUN ollama serve & \
    for i in $(seq 1 60); do curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break; sleep 1; done && \
    ollama pull nomic-embed-text && \
    pkill -f "ollama serve" || true

# --- app --------------------------------------------------------------------
COPY --chown=user . .

EXPOSE 7860
ENTRYPOINT ["bash", "docker-entrypoint.sh"]
