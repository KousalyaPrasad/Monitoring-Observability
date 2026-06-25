#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# setup.sh — Bootstrap the Monitoring & Observability stack
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

BOLD='\033[1m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

info()    { echo -e "${GREEN}[INFO]${NC} $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC} $*"; }
error()   { echo -e "${RED}[ERROR]${NC} $*"; exit 1; }
section() { echo -e "\n${BOLD}══ $* ══${NC}"; }

# ── Prerequisites check ───────────────────────────────────────────────────────
section "Checking prerequisites"

command -v docker   >/dev/null 2>&1 || error "docker is required but not installed"
command -v docker-compose >/dev/null 2>&1 || error "docker-compose is required"
info "Docker: $(docker --version)"
info "Docker Compose: $(docker-compose --version)"

# ── Environment setup ─────────────────────────────────────────────────────────
section "Setting up environment"

if [ ! -f .env ]; then
  info "Creating .env from .env.example"
  cp .env.example .env
  warn "Please review and update .env with your actual values before proceeding"
  warn "Press Enter to continue or Ctrl+C to abort..."
  read -r
else
  info ".env already exists"
fi

# ── Directory structure ───────────────────────────────────────────────────────
section "Creating required directories"

mkdir -p prometheus/rules alertmanager/templates grafana/dashboards
mkdir -p grafana/provisioning/{datasources,dashboards}
info "Directories ready"

# ── Pull Docker images ────────────────────────────────────────────────────────
section "Pulling Docker images"

docker-compose pull
info "Images pulled"

# ── Start the stack ───────────────────────────────────────────────────────────
section "Starting monitoring stack"

docker-compose up -d
info "Stack started"

# ── Health check wait ─────────────────────────────────────────────────────────
section "Waiting for services to be healthy"

wait_for_service() {
  local name=$1
  local url=$2
  local max_attempts=30
  local attempt=0

  echo -n "  Waiting for $name"
  until curl -sf "$url" >/dev/null 2>&1; do
    attempt=$((attempt + 1))
    if [ $attempt -ge $max_attempts ]; then
      echo " ✗"
      error "$name did not become healthy within ${max_attempts}s"
    fi
    echo -n "."
    sleep 2
  done
  echo " ✓"
}

wait_for_service "Prometheus"    "http://localhost:9090/-/healthy"
wait_for_service "Grafana"       "http://localhost:3000/api/health"
wait_for_service "AlertManager"  "http://localhost:9093/-/healthy"

# ── Summary ───────────────────────────────────────────────────────────────────
section "Stack is running 🎉"

echo ""
echo "  📊 Grafana:       http://localhost:3000"
echo "     Username:      admin"
echo "     Password:      (see GRAFANA_ADMIN_PASSWORD in .env)"
echo ""
echo "  🔥 Prometheus:    http://localhost:9090"
echo "  🔔 AlertManager:  http://localhost:9093"
echo "  📦 Node Exporter: http://localhost:9100/metrics"
echo "  🐳 cAdvisor:      http://localhost:8080"
echo ""
echo "  To stop the stack:   docker-compose down"
echo "  To view logs:        docker-compose logs -f"
echo ""
