#!/usr/bin/env bash
# Manual local deployment helper script.
# Production deployments run automatically via GitHub Actions.
set -Eeuo pipefail

IMAGE="${FASTBRACE_IMAGE:?FASTBRACE_IMAGE is required}"
CONFIG_PORT="${CONFIG_PORT:-8888}"
COMPOSE_FILE="deploy/docker-compose.yml"

echo "Stopping old containers..."
FASTBRACE_IMAGE="$IMAGE" docker compose -f "$COMPOSE_FILE" down --remove-orphans || true

echo "Pruning dangling images..."
docker image prune -f

echo "Starting services..."
FASTBRACE_IMAGE="$IMAGE" CONFIG_PORT="$CONFIG_PORT" docker compose -f "$COMPOSE_FILE" up -d

echo "Waiting for health check..."
for _ in $(seq 1 20); do
  if curl -fsS "http://127.0.0.1:${CONFIG_PORT}/health" | grep -q '"status":"healthy"'; then
    echo "Deployment succeeded"
    exit 0
  fi
  sleep 5
done

echo "Health check timed out"
FASTBRACE_IMAGE="$IMAGE" docker compose -f "$COMPOSE_FILE" logs --tail=50 api
exit 1
