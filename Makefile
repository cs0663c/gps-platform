.PHONY: build up down logs shell-backend shell-db clean

# Multi-arch builds
build:
	docker buildx build --platform linux/amd64,linux/arm64 -t gps-backend ./backend
	docker buildx build --platform linux/amd64,linux/arm64 -t gps-frontend ./frontend

# Local development
up:
	docker compose up -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

# Shell access
shell-backend:
	docker compose exec backend bash

shell-db:
	docker compose exec db psql -U gps -d gps_platform

# Database
migrate:
	docker compose exec backend alembic upgrade head

makemigrations:
	docker compose exec backend alembic revision --autogenerate -m "auto"

# Clean up
clean:
	docker compose down -v
	rm -rf backend/__pycache__ backend/app/**/__pycache__
