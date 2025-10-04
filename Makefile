# ChimiaDAO Development Makefile
# Provides convenient commands for development, testing, and deployment

.PHONY: help dev up down build test lint clean logs shell db-migrate db-reset

# Default target
help:
	@echo "ChimiaDAO Development Commands"
	@echo "============================="
	@echo ""
	@echo "Development:"
	@echo "  dev         - Start all services in development mode"
	@echo "  up          - Start all services (alias for dev)"
	@echo "  down        - Stop all services"
	@echo "  build       - Build all Docker images"
	@echo "  rebuild     - Rebuild all images from scratch"
	@echo "  logs        - Show logs from all services"
	@echo "  logs-f      - Follow logs from all services"
	@echo ""
	@echo "Backend Development:"
	@echo "  backend-dev - Start only the FastAPI backend for local development"
	@echo "  backend-test - Run backend tests"
	@echo "  backend-lint - Run backend linting and type checking"
	@echo "  backend-shell - Access backend container shell"
	@echo ""
	@echo "Database:"
	@echo "  db-migrate  - Run database migrations"
	@echo "  db-reset    - Reset database and run migrations"
	@echo "  db-shell    - Access database shell"
	@echo ""
	@echo "Services:"
	@echo "  mol-adt     - Start only mol-adt service"
	@echo "  plutus      - Start only plutus-validator service"
	@echo "  frontend    - Start only frontend service"
	@echo ""
	@echo "Maintenance:"
	@echo "  clean       - Clean up containers and volumes"
	@echo "  clean-all   - Clean everything including images"
	@echo "  health      - Check health of all services"

# Development commands
dev: up

up:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
	@echo "ChimiaDAO services started in development mode"
	@echo "Services available at:"
	@echo "  - Frontend:     http://localhost:3000"
	@echo "  - FastAPI API:  http://localhost:8000"
	@echo "  - API Docs:     http://localhost:8000/docs"
	@echo "  - Mol-ADT:      http://localhost:3002"
	@echo "  - Plutus:       http://localhost:3001"
	@echo "  - IPFS Gateway: http://localhost:8080"
	@echo "  - PostgreSQL:   localhost:5432"

down:
	docker compose down

build:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml build

rebuild:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml build --no-cache

logs:
	docker compose logs

logs-f:
	docker compose logs -f

# Backend-specific commands
backend-dev:
	cd packages/fastapi-backend && uv run fastapi dev

backend-test:
	docker compose exec fastapi-backend uv run pytest

backend-lint:
	docker compose exec fastapi-backend uv run ruff check
	docker compose exec fastapi-backend uv run mypy app/

backend-shell:
	docker compose exec fastapi-backend bash

# Database commands
db-migrate:
	docker compose exec fastapi-backend uv run alembic upgrade head

db-reset:
	docker compose exec fastapi-backend uv run alembic downgrade base
	docker compose exec fastapi-backend uv run alembic upgrade head

db-shell:
	docker compose exec postgres psql -U chimia -d chimiadao_dev

# Individual service commands
mol-adt:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d postgres ipfs mol-adt

plutus:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d postgres ipfs plutus-validator

frontend:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d fastapi-backend frontend

# Health checks
health:
	@echo "Checking service health..."
	@curl -s http://localhost:8000/health/detailed | jq . || echo "FastAPI backend not responding"
	@curl -s http://localhost:3002/health | jq . || echo "Mol-ADT service not responding"
	@curl -s http://localhost:3001/health | jq . || echo "Plutus service not responding"
	@curl -s http://localhost:5001/api/v0/version | jq . || echo "IPFS not responding"

# Cleanup commands
clean:
	docker compose down -v
	docker system prune -f

clean-all:
	docker compose down -v --rmi all
	docker system prune -af

# Testing commands
test:
	@echo "Running all tests..."
	docker compose exec fastapi-backend uv run pytest -v
	@echo "Backend tests completed"

lint:
	@echo "Running linting and type checking..."
	docker compose exec fastapi-backend uv run ruff check app/
	docker compose exec fastapi-backend uv run mypy app/
	@echo "Linting completed"

# Installation and setup
setup:
	@echo "Setting up ChimiaDAO development environment..."
	@echo "Installing dependencies..."
	cd packages/fastapi-backend && uv sync --extra dev
	@echo "Building Docker images..."
	docker compose -f docker-compose.yml -f docker-compose.dev.yml build
	@echo "Setup completed! Run 'make dev' to start all services."