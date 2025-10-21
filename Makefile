.PHONY: help install test lint format run docker-build docker-up docker-down clean

help:
	@echo "W9 Analyzer - Available Commands"
	@echo "================================="
	@echo "install          Install dependencies"
	@echo "test             Run tests with coverage"
	@echo "test-fast        Run tests without coverage"
	@echo "lint             Run linters (flake8, mypy)"
	@echo "format           Format code with black"
	@echo "run              Run development server"
	@echo "docker-build     Build Docker image"
	@echo "docker-up        Start Docker containers"
	@echo "docker-down      Stop Docker containers"
	@echo "clean            Clean temporary files"

install:
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -e .

install-dev:
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -e ".[dev]"

test:
	pytest -v --cov=src --cov-report=html --cov-report=term-missing

test-fast:
	pytest -v

test-unit:
	pytest -v tests/ -m "not integration"

test-integration:
	pytest -v tests/ -m integration

lint:
	flake8 src/ tests/ --max-line-length=100 --exclude=__pycache__
	mypy src/ --ignore-missing-imports

format:
	black src/ tests/ --line-length=100

format-check:
	black src/ tests/ --line-length=100 --check

run:
	uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

run-prod:
	uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4

docker-build:
	docker build -t w9-analyzer:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f w9-analyzer

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete
	find . -type f -name "*.db" -delete
	rm -rf build/ dist/ temp_uploads/ *.log

setup-env:
	cp .env.example .env
	@echo "Created .env file. Please edit it with your configuration."

