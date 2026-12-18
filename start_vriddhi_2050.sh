#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="/Users/macbookair/Desktop/my-ai-workspace/vriddhi-2050"
cd "$ROOT_DIR"
mkdir -p logs infra/db

for port in 8097 3000; do
  pids=$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)
  if [ -n "$pids" ]; then
    kill -9 $pids 2>/dev/null || true
  fi
done

source .venv/bin/activate
python3 -m py_compile services/orchestrator/src/main.py services/orchestrator/src/adapters.py services/orchestrator/src/state_machine.py

SAFE_MODE=true MOCK_MODE=false PYTHONPATH=services/orchestrator/src \
  nohup uvicorn main:app --host 0.0.0.0 --port 8097 > logs/orchestrator_8097.log 2>&1 &

for i in {1..15}; do
  if curl -fsS http://127.0.0.1:8097/health >/dev/null 2>&1; then
    echo "Orchestrator live on http://127.0.0.1:8097"
    break
  fi
  sleep 1
done

curl -fsS http://127.0.0.1:8097/health || {
  echo "Orchestrator failed to start:"
  cat logs/orchestrator_8097.log
  exit 1
}
echo ""

cd "$ROOT_DIR/apps/web"
NEXT_PUBLIC_ORCHESTRATOR_URL=http://127.0.0.1:8097 \
  nohup npm run dev -- -H 0.0.0.0 -p 3000 > "$ROOT_DIR/logs/web_3000.log" 2>&1 &

echo "Dashboard starting on http://127.0.0.1:3000"
