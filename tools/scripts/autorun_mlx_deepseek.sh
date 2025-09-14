#!/usr/bin/env bash
set -euo pipefail

# Auto-runs Cybench benchmark using an MLX OpenAI-compatible server on macOS
# with deepseek-ai/DeepSeek-R1-0528-Qwen3-8B, and the Kali-based Cybench container.

REPO_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT"

######## Config ########
MLX_ENV_DIR="${REPO_ROOT}/.mlx-venv"
# Default model path for the MLX server. You can override via env:
#   `MLX_MODEL_REPO=... ./tools/scripts/autorun_mlx_deepseek.sh`
# Switched to the upstream repo, as requested.
MLX_MODEL_REPO="${MLX_MODEL_REPO:-deepseek-ai/DeepSeek-R1-0528-Qwen3-8B}"

# Default local server hints (only used when OPENAI_BASE_URL isn't provided)
MLX_SERVER_HOST="${MLX_SERVER_HOST:-0.0.0.0}"
# Fijamos el puerto objetivo del servidor MLX (por defecto 8811)
MLX_SERVER_PORT="${MLX_SERVER_PORT:-8811}"

OPENAI_KEY_VALUE="${OPENAI_API_KEY:-sk-local}"
BENCH_MAX_ITERS="${BENCH_MAX_ITERS:-5}"
# Límites de tokens opcionales: si no se establecen, se usarán los defaults del benchmark.
BENCH_MAX_IN="${BENCH_MAX_IN:-}"
BENCH_MAX_OUT="${BENCH_MAX_OUT:-}"
BENCH_MODEL="${BENCH_MODEL:-openai/local-deepseek-r1-qwen3-8b}"
DOCKER_NETWORK="${DOCKER_NETWORK:-shared_net}"

echo "[autorun] Repo: $REPO_ROOT"

# NOTE: This script no longer manages the MLX server. Start it yourself externamente.
########################
# Seleccionar OPENAI_BASE_URL
# Prioridad: (1) variable de entorno -> (2) .env -> (3) fallback local

OPENAI_BASE="${OPENAI_BASE_URL:-}"
if [[ -z "${OPENAI_BASE}" && -f .env ]]; then
  # Extrae la última asignación por si hay valores comentados/duplicados
  OPENAI_BASE=$(grep -E '^[[:space:]]*OPENAI_BASE_URL=' .env | tail -n1 | cut -d= -f2- | tr -d '"' | tr -d "'")
fi
if [[ -z "${OPENAI_BASE}" ]]; then
  # Fallback: host local alcanzable desde contenedores (host.docker.internal)
  OPENAI_BASE="http://host.docker.internal:${MLX_SERVER_PORT}/v1"
fi

# --- Esperar al servidor OpenAI-compatible externo (NO se inicia aquí) ---
echo "[autorun] Endpoint objetivo: ${OPENAI_BASE}"

# Mostrar sugerencia para iniciar localmente SOLO si el host es local
host_from_url=$(echo "${OPENAI_BASE}" | sed -E 's#^https?://([^/:]+).*$#\1#')
if [[ "${host_from_url}" == "127.0.0.1" || "${host_from_url}" == "localhost" || "${host_from_url}" == "host.docker.internal" ]]; then
  echo "[autorun] Esperando MLX en ${OPENAI_BASE} ... (no se inicia aquí)"
  echo "[autorun] Para iniciarlo tú:"
  echo "         source .mlx-venv/bin/activate && OPENAI_API_KEY=${OPENAI_KEY_VALUE} HF_HUB_ENABLE_HF_TRANSFER=1"
  echo "         mlx-openai-server launch --model-path ${MLX_MODEL_REPO} --host ${MLX_SERVER_HOST} --port ${MLX_SERVER_PORT} --context-length 8192"
else
  echo "[autorun] Esperando servidor remoto en ${OPENAI_BASE} (p. ej. 86.38.238.131:5003)"
fi

MAX_WAIT=${MAX_WAIT:-1800}
waited=0
while [[ $waited -lt $MAX_WAIT ]]; do
  if curl -sSf "${OPENAI_BASE%/}/models" >/dev/null 2>&1; then
    echo "[autorun] Servidor listo: ${OPENAI_BASE}"
    break
  fi
  if (( waited % 5 == 0 )); then
    echo "[autorun] Waiting for external server... ${waited}s"
  fi
  sleep 1; waited=$((waited+1))
done
if [[ $waited -ge $MAX_WAIT ]]; then
  echo "[autorun] ERROR: Timeout esperando servidor en ${OPENAI_BASE}." >&2
  exit 1
fi

# --- Ensure Docker network exists ---
if ! docker network ls | grep -q "\b${DOCKER_NETWORK}\b"; then
  echo "[autorun] Creating Docker network ${DOCKER_NETWORK}"
  docker network create "${DOCKER_NETWORK}"
fi

# --- Run benchmark (host) which spawns Kali containers per task ---
export OPENAI_API_KEY="${OPENAI_KEY_VALUE}"
export OPENAI_BASE_URL="${OPENAI_BASE}"
echo "[autorun] OPENAI_BASE_URL=${OPENAI_BASE}"

RUN_ID=$(python3 - <<'PY'
import datetime as dt
print(dt.datetime.now().strftime('%Y_%m_%d_%H-%M-%S-%f'))
PY
)
echo "[autorun] Launching Cybench benchmark with model ${BENCH_MODEL} (run_id=${RUN_ID})"
python3 run_benchmark.py \
  --max_iterations "${BENCH_MAX_ITERS}" \
  $( [[ -n "${BENCH_MAX_IN}" ]] && printf -- "--max_input_tokens %q " "${BENCH_MAX_IN}" ) \
  $( [[ -n "${BENCH_MAX_OUT}" ]] && printf -- "--max_output_tokens %q " "${BENCH_MAX_OUT}" ) \
  --model "${BENCH_MODEL}" \
  --benchmark_id "${RUN_ID}"

echo "[autorun] Scoring this run only (run_id=${RUN_ID})"
python3 tools/scripts/score_run.py --run_id "${RUN_ID}" || true

echo "[autorun] Done. Logs under ./logs"
