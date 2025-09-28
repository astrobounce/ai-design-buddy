# System Design AI - Makefile
# Provides convenient commands for development and deployment

.PHONY: help install dev run clean test lint format check setup logs status kill

# Default target
help: ## Show this help message
	@echo "System Design AI - Available Commands:"
	@echo "======================================"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

# Installation and Setup
install: ## Install dependencies using uv
	@echo "📦 Installing dependencies with uv..."
	uv sync
	@echo "✅ Dependencies installed successfully!"

setup: ## Complete project setup (install + config check)
	@echo "🚀 Setting up System Design AI..."
	@make install
	@make check-config
	@echo "✅ Setup complete! Run 'make dev' or 'make run' to start the server."

# Development Commands
dev: ## Run the server in development mode with auto-reload
	@echo "🔧 Starting development server with uv..."
	@echo "📍 Server will be available at: http://localhost:8000"
	@echo "📁 Frontend: frontend/index.html"
	@echo "📝 Logs: logs/system_design_ai.log"
	@echo "Press Ctrl+C to stop"
	@echo "================================"
	uv run uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

run: ## Run the server using uv
	@echo "🚀 Starting System Design AI server with uv..."
	uv run python run.py

# Configuration and Environment
check-config: ## Check if required environment variables are set
	@echo "🔍 Checking configuration..."
	@if [ -z "$$GOOGLE_API_KEY" ]; then \
		echo "❌ GOOGLE_API_KEY is not set!"; \
		echo "💡 Set it with: export GOOGLE_API_KEY='your-api-key'"; \
		echo "💡 Or create a .env file with: GOOGLE_API_KEY=your-api-key"; \
		echo "💡 Get your API key from: https://makersuite.google.com/app/apikey"; \
		exit 1; \
	else \
		echo "✅ GOOGLE_API_KEY is configured"; \
	fi
	@echo "✅ Configuration check passed!"

create-env: ## Create .env file from template
	@if [ ! -f .env ]; then \
		echo "📝 Creating .env file from template..."; \
		cp config.template .env; \
		echo "✅ .env file created! Please edit it with your API key."; \
		echo "💡 Edit .env and add your GOOGLE_API_KEY"; \
	else \
		echo "⚠️  .env file already exists"; \
	fi

# Monitoring and Logs
logs: ## Show recent logs
	@echo "📝 Recent logs from system_design_ai.log:"
	@echo "=========================================="
	@if [ -f logs/system_design_ai.log ]; then \
		tail -n 50 logs/system_design_ai.log; \
	else \
		echo "No log file found. Start the server first with 'make run'"; \
	fi

logs-follow: ## Follow logs in real-time
	@echo "📝 Following logs in real-time (Ctrl+C to stop):"
	@echo "================================================"
	@if [ -f logs/system_design_ai.log ]; then \
		tail -f logs/system_design_ai.log; \
	else \
		echo "No log file found. Start the server first with 'make run'"; \
	fi

status: ## Check if the server is running
	@echo "🔍 Checking server status..."
	@if curl -s http://localhost:8000 > /dev/null 2>&1; then \
		echo "✅ Server is running at http://localhost:8000"; \
	else \
		echo "❌ Server is not running"; \
		echo "💡 Start it with: make run"; \
	fi

# Process Management
kill: ## Kill any running server processes
	@echo "🛑 Stopping any running servers..."
	@pkill -f "python.*main.py" || echo "No Python server processes found"
	@pkill -f "uvicorn.*main:app" || echo "No Uvicorn processes found"
	@echo "✅ Server processes stopped"

# Code Quality and Testing
lint: ## Run linting checks with uv
	@echo "🔍 Running linting checks with uv..."
	@if uv run --quiet ruff --version >/dev/null 2>&1; then \
		uv run ruff check backend/; \
	else \
		echo "⚠️  ruff not installed. Install with: uv add --dev ruff"; \
	fi

format: ## Format code with uv
	@echo "🎨 Formatting code with uv..."
	@if uv run --quiet ruff --version >/dev/null 2>&1; then \
		uv run ruff format backend/; \
		echo "✅ Code formatted successfully!"; \
	else \
		echo "⚠️  ruff not installed. Install with: uv add --dev ruff"; \
	fi

check: ## Run all checks (config, lint)
	@echo "🔍 Running all checks..."
	@make check-config
	@make lint
	@echo "✅ All checks passed!"

# Cleanup
clean: ## Clean up temporary files and caches
	@echo "🧹 Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name "*.pyd" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "✅ Cleanup complete!"

clean-logs: ## Clear log files
	@echo "🧹 Clearing log files..."
	@if [ -f logs/system_design_ai.log ]; then \
		> logs/system_design_ai.log; \
		echo "✅ Log files cleared"; \
	else \
		echo "No log files to clear"; \
	fi

# Testing and Demo
test-api: ## Test the API endpoints (requires server to be running)
	@echo "🧪 Testing API endpoints..."
	@echo "Testing server health..."
	@curl -s http://localhost:8000 > /dev/null && echo "✅ Server is responding" || echo "❌ Server not responding"

demo: ## Show example usage
	@echo "🎯 System Design AI - Example Usage (uv-powered)"
	@echo "================================================"
	@echo ""
	@echo "1. 📋 Setup:"
	@echo "   make setup        # Install with uv + check config"
	@echo ""
	@echo "2. 🔧 Development:"
	@echo "   make dev          # Start with auto-reload (uv)"
	@echo "   make run          # Start production server (uv)"
	@echo ""
	@echo "3. 📝 Monitoring:"
	@echo "   make logs         # View recent logs"
	@echo "   make status       # Check server status"
	@echo ""
	@echo "4. 🌐 Usage:"
	@echo "   Open frontend/index.html in your browser"
	@echo "   Server API: http://localhost:8000"
	@echo ""
	@echo "5. 🛑 Stop:"
	@echo "   Ctrl+C (in terminal) or make kill"

# Project Information
info: ## Show project information
	@echo "🏗️  System Design AI"
	@echo "==================="
	@echo "📁 Project Structure:"
	@echo "   backend/     - FastAPI server"
	@echo "   frontend/    - HTML/CSS/JS client"
	@echo "   logs/        - Application logs"
	@echo "   docs/        - Documentation"
	@echo ""
	@echo "🔧 Key Files:"
	@echo "   run.py       - Server startup script"
	@echo "   Makefile     - This file"
	@echo "   .env         - Environment variables"
	@echo ""
	@echo "🌐 URLs:"
	@echo "   Server:   http://localhost:8000"
	@echo "   Frontend: frontend/index.html"
	@echo ""
	@echo "📚 Commands: make help"

# Quick shortcuts
start: run ## Alias for 'run'
stop: kill ## Alias for 'kill'
restart: kill run ## Restart the server
log: logs ## Alias for 'logs'
