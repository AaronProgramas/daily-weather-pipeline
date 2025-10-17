.PHONY: help setup install test clean run stop docker-up docker-down lint format

# Default target
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Taquara Weather Pipeline - Available Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

setup: ## Run initial setup (creates venv, installs deps, inits Airflow)
	@echo "$(BLUE)Running setup...$(NC)"
	chmod +x setup.sh
	./setup.sh
	@echo "$(GREEN)✓ Setup complete!$(NC)"

install: ## Install dependencies
	@echo "$(BLUE)Installing dependencies...$(NC)"
	pip install -r requirements.txt
	@echo "$(GREEN)✓ Dependencies installed$(NC)"

install-dev: ## Install development dependencies
	@echo "$(BLUE)Installing development dependencies...$(NC)"
	pip install -r requirements-dev.txt
	@echo "$(GREEN)✓ Dev dependencies installed$(NC)"

test: ## Run all tests
	@echo "$(BLUE)Running tests...$(NC)"
	pytest tests/ -v

test-coverage: ## Run tests with coverage report
	@echo "$(BLUE)Running tests with coverage...$(NC)"
	pytest tests/ --cov=include --cov-report=html --cov-report=term
	@echo "$(YELLOW)Open htmlcov/index.html to view coverage report$(NC)"

test-watch: ## Run tests in watch mode
	@echo "$(BLUE)Running tests in watch mode...$(NC)"
	pytest-watch tests/ -v

lint: ## Run linter
	@echo "$(BLUE)Running linter...$(NC)"
	flake8 include/ tests/ dags/
	@echo "$(GREEN)✓ Linting complete$(NC)"

format: ## Format code with black
	@echo "$(BLUE)Formatting code...$(NC)"
	black include/ tests/ dags/
	isort include/ tests/ dags/
	@echo "$(GREEN)✓ Code formatted$(NC)"

type-check: ## Run type checker
	@echo "$(BLUE)Running type checker...$(NC)"
	mypy include/
	@echo "$(GREEN)✓ Type checking complete$(NC)"

clean: ## Clean up generated files
	@echo "$(BLUE)Cleaning up...$(NC)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/ .coverage
	@echo "$(GREEN)✓ Cleanup complete$(NC)"

clean-data: ## Clean up data directory
	@echo "$(YELLOW)⚠️  This will delete all CSV files in data/$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		rm -rf data/*; \
		echo "$(GREEN)✓ Data cleaned$(NC)"; \
	fi

init-airflow: ## Initialize Airflow database
	@echo "$(BLUE)Initializing Airflow...$(NC)"
	airflow db init
	@echo "$(GREEN)✓ Airflow initialized$(NC)"

create-admin: ## Create Airflow admin user
	@echo "$(BLUE)Creating admin user...$(NC)"
	airflow users create \
		--username admin \
		--firstname Admin \
		--lastname User \
		--role Admin \
		--email admin@example.com \
		--password admin
	@echo "$(GREEN)✓ Admin user created (username: admin, password: admin)$(NC)"

run-webserver: ## Start Airflow webserver
	@echo "$(BLUE)Starting Airflow webserver on port 8080...$(NC)"
	airflow webserver -p 8080

run-scheduler: ## Start Airflow scheduler
	@echo "$(BLUE)Starting Airflow scheduler...$(NC)"
	airflow scheduler

run: ## Start both webserver and scheduler (requires terminal multiplexer)
	@echo "$(BLUE)Starting Airflow...$(NC)"
	@echo "$(YELLOW)Note: This requires tmux. Install with: sudo apt install tmux$(NC)"
	tmux new-session -d -s airflow 'make run-webserver'
	tmux split-window -v -t airflow 'make run-scheduler'
	tmux attach -t airflow

stop: ## Stop Airflow (kill webserver and scheduler)
	@echo "$(BLUE)Stopping Airflow...$(NC)"
	pkill -f "airflow webserver" || true
	pkill -f "airflow scheduler" || true
	@echo "$(GREEN)✓ Airflow stopped$(NC)"

docker-up: ## Start services with Docker Compose
	@echo "$(BLUE)Starting Docker services...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)✓ Services started$(NC)"
	@echo "$(YELLOW)Access Airflow UI at: http://localhost:8080$(NC)"

docker-down: ## Stop Docker services
	@echo "$(BLUE)Stopping Docker services...$(NC)"
	docker-compose down
	@echo "$(GREEN)✓ Services stopped$(NC)"

docker-logs: ## Show Docker logs
	docker-compose logs -f

docker-clean: ## Clean Docker volumes and images
	@echo "$(YELLOW)⚠️  This will remove all containers, volumes, and images$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker-compose down -v --rmi all; \
		echo "$(GREEN)✓ Docker cleaned$(NC)"; \
	fi

check: ## Run all checks (lint, type-check, test)
	@echo "$(BLUE)Running all checks...$(NC)"
	make lint
	make type-check
	make test
	@echo "$(GREEN)✓ All checks passed!$(NC)"

env-check: ## Check if .env file is configured
	@echo "$(BLUE)Checking environment configuration...$(NC)"
	@if [ -f .env ]; then \
		echo "$(GREEN)✓ .env file exists$(NC)"; \
		if grep -q "your_" .env; then \
			echo "$(YELLOW)⚠️  .env contains placeholder values$(NC)"; \
			echo "$(YELLOW)   Please update .env with your credentials$(NC)"; \
		else \
			echo "$(GREEN)✓ .env appears to be configured$(NC)"; \
		fi \
	else \
		echo "$(YELLOW)⚠️  .env file not found$(NC)"; \
		echo "$(YELLOW)   Run: cp .env.example .env$(NC)"; \
	fi

test-fetcher: ## Test weather fetcher module
	@echo "$(BLUE)Testing weather fetcher...$(NC)"
	cd include/weather && python fetcher.py

test-loader: ## Test Snowflake loader module
	@echo "$(BLUE)Testing Snowflake loader...$(NC)"
	cd include/database && python snowflake_loader.py

test-email: ## Test email service module
	@echo "$(BLUE)Testing email service...$(NC)"
	cd include/notifications && python email_service.py

dag-test: ## Test DAG for syntax errors
	@echo "$(BLUE)Testing DAG syntax...$(NC)"
	python dags/weather_taquara_dag.py
	@echo "$(GREEN)✓ DAG syntax is valid$(NC)"

status: ## Show Airflow status
	@echo "$(BLUE)Airflow Status:$(NC)"
	@if pgrep -f "airflow webserver" > /dev/null; then \
		echo "$(GREEN)✓ Webserver: Running$(NC)"; \
	else \
		echo "$(YELLOW)✗ Webserver: Not running$(NC)"; \
	fi
	@if pgrep -f "airflow scheduler" > /dev/null; then \
		echo "$(GREEN)✓ Scheduler: Running$(NC)"; \
	else \
		echo "$(YELLOW)✗ Scheduler: Not running$(NC)"; \
	fi

logs: ## Show Airflow logs
	@echo "$(BLUE)Recent Airflow logs:$(NC)"
	tail -n 50 logs/scheduler/latest/*.log 2>/dev/null || echo "No logs found"

requirements-update: ## Update requirements.txt (use cautiously)
	@echo "$(BLUE)Updating requirements...$(NC)"
	pip list --outdated
	@echo "$(YELLOW)To update, run: pip install --upgrade <package>$(NC)"