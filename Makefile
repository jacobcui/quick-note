.PHONY: help install build up down logs dev_db dev_backend dev_frontend lint

help:
	@echo "Available commands:"
	@echo "  make install      - Install dependencies locally"
	@echo "  make build        - Build Docker images"
	@echo "  make up           - Start services in background"
	@echo "  make down         - Stop services"
	@echo "  make logs         - View logs"
	@echo "  make dev_db       - Start database container only"
	@echo "  make dev_backend  - Run backend locally with reload"
	@echo "  make dev_frontend - Run frontend locally with hot reload"
	@echo "  make lint         - Run python linters (isort, black, flake8)"
	@echo "  make backup-db    - Backup database to backups/ directory"
	@echo "  make restore-db   - Restore database from file (Usage: make restore-db FILE=...)"

install:
	cd backend && uv sync
	cd frontend && npm install

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

dev_db:
	docker-compose up -d db

dev_backend:
	cd backend && uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

dev_frontend:
	cd frontend && npm run dev

lint:
	cd backend && uv run isort . --skip .venv
	cd backend && uv run black . --extend-exclude .venv
	cd backend && uv run flake8 --max-line-length 120 --exclude .venv,.git,__pycache__

backup-db:
	mkdir -p backups
	docker-compose exec -T db pg_dump -U user -d quicknote --clean --if-exists > backups/backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "Backup created in backups/ directory"

restore-db:
	@if [ -z "$(FILE)" ]; then echo "Usage: make restore-db FILE=path/to/backup.sql"; exit 1; fi
	cat $(FILE) | docker-compose exec -T db psql -U user -d quicknote
	@echo "Database restored from $(FILE)"
