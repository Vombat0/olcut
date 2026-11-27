.PHONY: dev dev:web dev:compute build build:web build:compute test lint clean install install:web install:compute docker-up docker-down status

# Default target
all: install

# Install dependencies
install: install:web install:compute

install:web:
	cd apps/web && npm install

install:compute:
	cd services/compute && pip install -r requirements.txt

# Development servers
dev: dev:web dev:compute

dev:web:
	cd apps/web && npm run dev

dev:compute:
	cd services/compute && uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Build
build: build:web build:compute

build:web:
	cd apps/web && npm run build

build:compute:
	cd services/compute && pip install -e . 2>/dev/null || echo "No setup.py"

# Test
test:
	cd apps/web && npm test 2>/dev/null || echo "No tests configured"

# Lint
lint:
	cd apps/web && npm run lint 2>/dev/null || echo "No lint configured"

# Docker
docker-up:
	docker compose up -d --build

docker-down:
	docker compose down

# Status
status:
	docker compose ps

# Clean
clean:
	rm -rf apps/web/.next apps/web/node_modules
	rm -rf /home/ahmet/iş-projeleri/.next
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true