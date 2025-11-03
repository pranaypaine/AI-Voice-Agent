# AI Voice Agent - Makefile for easy development and deployment

.PHONY: help install start stop restart logs clean test dev-setup prod-deploy

# Default target
help:
	@echo "🎤 AI Voice Agent - Available Commands"
	@echo "====================================="
	@echo ""
	@echo "📦 Setup Commands:"
	@echo "  install      - Full installation (interactive)"
	@echo "  dev-setup    - Development environment setup"
	@echo "  models       - Download AI models"
	@echo ""
	@echo "🚀 Runtime Commands:"
	@echo "  start        - Start all services"
	@echo "  stop         - Stop all services"  
	@echo "  restart      - Restart all services"
	@echo "  logs         - View service logs"
	@echo ""
	@echo "🔧 Development Commands:"
	@echo "  dev-backend  - Start backend only (dev mode)"
	@echo "  dev-frontend - Start frontend only (dev mode)"
	@echo "  test         - Run system tests"
	@echo ""
	@echo "🐳 Docker Commands:"
	@echo "  build        - Build Docker images"
	@echo "  prod-deploy  - Production deployment"
	@echo "  clean        - Clean up containers and volumes"
	@echo ""
	@echo "ℹ️  Usage: make <command>"

# Installation
install:
	@echo "🎯 Running interactive installation..."
	./install.sh

dev-setup:
	@echo "🛠️ Setting up development environment..."
	./scripts/dev_setup.sh

models:
	@echo "🔽 Downloading models..."
	./scripts/download_models.sh

# Runtime
start:
	@echo "🚀 Starting AI Voice Agent..."
	./start.sh

stop:
	@echo "🛑 Stopping services..."
	docker-compose down

restart:
	@echo "🔄 Restarting services..."
	docker-compose restart

logs:
	@echo "📋 Viewing logs (Ctrl+C to exit)..."
	docker-compose logs -f

# Development
dev-backend:
	@echo "🐍 Starting backend in development mode..."
	cd backend && python main.py

dev-frontend:
	@echo "⚛️ Starting frontend in development mode..."
	cd frontend && npm start

test:
	@echo "🧪 Running system tests..."
	./scripts/test_system.sh

# Docker
build:
	@echo "🔨 Building Docker images..."
	docker-compose build

prod-deploy:
	@echo "🚀 Production deployment..."
	./scripts/deploy_production.sh

clean:
	@echo "🧹 Cleaning up..."
	docker-compose down -v
	docker system prune -f
	@echo "✅ Cleanup complete"

# Quick status check
status:
	@echo "📊 Service Status:"
	@docker-compose ps
	@echo ""
	@echo "🔗 Quick Links:"
	@echo "  Frontend: http://localhost"
	@echo "  Backend:  http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/docs"

# Setup environment
env:
	@if [ ! -f .env ]; then \
		echo "📝 Creating .env file..."; \
		cp .env.example .env; \
		echo "✅ Please edit .env file as needed"; \
	else \
		echo "⚠️ .env file already exists"; \
	fi

# Create directories
dirs:
	@echo "📁 Creating directories..."
	@mkdir -p models/{whisper,piper,indic-tts,ollama}
	@mkdir -p logs temp
	@echo "✅ Directories created"