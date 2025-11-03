#!/bin/bash

# Quick deployment script for AI Voice Agent
set -e

echo "🚀 AI Voice Agent - Quick Deploy"
echo "================================"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Copy environment config
if [ ! -f .env ]; then
    echo "📝 Creating environment configuration..."
    cp .env.example .env
    echo "✅ Environment file created"
fi

# Create model directories
echo "📁 Creating model directories..."
mkdir -p models/{whisper,piper,indic-tts,ollama}
mkdir -p logs
mkdir -p temp

# Build and start services
echo "🔨 Building and starting services..."
docker-compose up -d --build

echo "⏳ Waiting for services to initialize..."
sleep 30

# Check if services are running
echo "🔍 Checking service health..."
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend is healthy"
else
    echo "❌ Backend health check failed"
    docker-compose logs backend
    exit 1
fi

if curl -f http://localhost > /dev/null 2>&1; then
    echo "✅ Frontend is accessible"
else
    echo "❌ Frontend not accessible"
    docker-compose logs frontend
    exit 1
fi

# Setup Ollama models
echo "🦙 Setting up Ollama models..."
docker-compose exec -T ollama ollama pull llama3.1
echo "✅ Base model downloaded"

# Try to pull Indic model
docker-compose exec -T ollama ollama pull indic-llama || {
    echo "⚠️ Indic model not available, using llama3.1 for all languages"
}

echo ""
echo "🎉 Deployment Complete!"
echo "========================="
echo "🌐 Web Interface: http://localhost"
echo "🔗 API Docs: http://localhost:8000/docs"
echo "📊 Health Check: http://localhost:8000/health"
echo ""
echo "📱 Usage:"
echo "1. Open http://localhost in your browser"
echo "2. Allow microphone permissions"
echo "3. Select language or use auto-detect"
echo "4. Click the microphone and start speaking!"
echo ""
echo "🛠️ Management commands:"
echo "- Stop: docker-compose down"
echo "- Logs: docker-compose logs -f"
echo "- Restart: docker-compose restart"
echo ""
echo "📋 Supported Languages:"
echo "- Hindi (हिन्दी)"
echo "- Punjabi (ਪੰਜਾਬੀ)"  
echo "- Tamil (தமிழ்)"
echo "- Bengali (বাংলা)"
echo "- English"