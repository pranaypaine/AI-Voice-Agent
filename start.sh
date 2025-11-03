#!/bin/bash

# Quick start script for AI Voice Agent
echo "🎤 Starting AI Voice Agent..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating environment file..."
    cp .env.example .env
fi

# Create directories
mkdir -p models logs temp

# Start with Docker Compose
echo "🐳 Starting services with Docker..."
docker-compose up -d

# Wait for services
echo "⏳ Waiting for services to start..."
sleep 10

# Check status
echo "🔍 Checking service status..."
docker-compose ps

echo ""
echo "🎉 AI Voice Agent is starting!"
echo ""
echo "📡 Services:"
echo "  - Frontend: http://localhost"
echo "  - Backend API: http://localhost:8000"
echo "  - API Docs: http://localhost:8000/docs"
echo "  - Ollama: http://localhost:11434"
echo ""
echo "⚡ Quick Commands:"
echo "  - View logs: docker-compose logs -f"
echo "  - Stop: docker-compose down"
echo "  - Restart: docker-compose restart"
echo "  - Test: ./scripts/test_system.sh"
echo ""

# Optional: Open browser
if command -v xdg-open > /dev/null; then
    echo "🌐 Opening browser..."
    sleep 5 && xdg-open http://localhost &
elif command -v open > /dev/null; then
    echo "🌐 Opening browser..."
    sleep 5 && open http://localhost &
fi