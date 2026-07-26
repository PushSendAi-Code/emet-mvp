#!/usr/bin/env bash
# Emet container entrypoint: bring up the local embedding backend, then the app.
#
# Embeddings run on a bundled Ollama (nomic-embed-text) so retrieval never depends on
# a third party's rate limit — the same reason the local dev setup uses Ollama. This
# keeps RELEVANCE_FLOOR (calibrated against nomic-embed-text) valid in the cloud, so
# nothing about verification behaviour changes between laptop and deploy.
set -euo pipefail

export OLLAMA_HOST="${OLLAMA_HOST:-http://127.0.0.1:11434}"
OLLAMA_URL="${OLLAMA_HOST}"

echo "[entrypoint] starting ollama serve ..."
ollama serve &
OLLAMA_PID=$!

# Wait for the embedding backend before accepting traffic — a request that races the
# model load would fail retrieval and get logged as a spurious 'no source'.
echo "[entrypoint] waiting for ollama to be ready ..."
for i in $(seq 1 60); do
  if curl -sf "${OLLAMA_URL}/api/tags" >/dev/null 2>&1; then
    echo "[entrypoint] ollama is up."
    break
  fi
  if ! kill -0 "$OLLAMA_PID" 2>/dev/null; then
    echo "[entrypoint] FATAL: ollama serve exited during startup." >&2
    exit 1
  fi
  sleep 1
done

# The embedding model is baked into the image at build time, but pull again as a
# no-op safety net in case a volume mount shadowed the baked model directory.
ollama pull nomic-embed-text >/dev/null 2>&1 || true

PORT="${PORT:-7860}"
echo "[entrypoint] starting uvicorn on 0.0.0.0:${PORT} ..."
exec uvicorn app:app --host 0.0.0.0 --port "${PORT}"
