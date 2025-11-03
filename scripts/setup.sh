#!/bin/bash

# AI Voice Agent Setup Script
# This script sets up the complete AI Voice Agent with all dependencies

set -e

echo "🚀 Setting up AI Voice Agent..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running on Linux
if [[ "$OSTYPE" != "linux-gnu"* ]]; then
    print_warning "This script is designed for Linux. Some steps may need manual adjustment on other systems."
fi

# Check for required commands
check_command() {
    if ! command -v $1 &> /dev/null; then
        print_error "$1 is required but not installed."
        return 1
    fi
}

print_status "Checking system requirements..."

# Check Docker
if ! check_command docker; then
    print_error "Docker is required. Please install Docker first."
    exit 1
fi

# Check Docker Compose
if ! check_command docker-compose && ! docker compose version &> /dev/null; then
    print_error "Docker Compose is required. Please install Docker Compose first."
    exit 1
fi

print_success "System requirements met"

# Create necessary directories
print_status "Creating project directories..."
mkdir -p models/{whisper,piper,indic-tts,ollama}
mkdir -p logs
mkdir -p temp

print_success "Directories created"

# Copy environment file
print_status "Setting up environment configuration..."
if [ ! -f .env ]; then
    cp .env.example .env
    print_success "Environment file created. Please edit .env as needed."
else
    print_warning ".env file already exists. Skipping copy."
fi

# Download models script
print_status "Creating model download script..."
cat > scripts/download_models.sh << 'EOF'
#!/bin/bash

echo "🔽 Downloading AI models..."

# Create model directories
mkdir -p models/{whisper,piper,indic-tts,ollama}

# Download Whisper models
echo "Downloading Whisper models..."
cd models/whisper
if [ ! -f "base.pt" ]; then
    python -c "
import whisper
model = whisper.load_model('base')
print('Whisper base model downloaded')
"
fi
cd ../..

# Download Piper voices (English, Hindi, Tamil)
echo "Downloading Piper TTS voices..."
mkdir -p models/piper
cd models/piper

# English voice
if [ ! -f "en_US-amy-medium.onnx" ]; then
    wget -q https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx
    wget -q https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/amy/medium/en_US-amy-medium.onnx.json
    echo "Downloaded English voice"
fi

# Hindi voice
if [ ! -f "hi_IN-female-medium.onnx" ]; then
    echo "Hindi Piper voice not available, will use fallback"
fi

# Tamil voice  
if [ ! -f "ta_IN-female-medium.onnx" ]; then
    echo "Tamil Piper voice not available, will use fallback"
fi

cd ../..

echo "✅ Basic models downloaded. Ollama models will be downloaded on first use."
EOF

chmod +x scripts/download_models.sh

# Setup Ollama models script
print_status "Creating Ollama setup script..."
cat > scripts/setup_ollama.sh << 'EOF'
#!/bin/bash

echo "🦙 Setting up Ollama models..."

# Wait for Ollama service to be ready
wait_for_ollama() {
    echo "Waiting for Ollama to be ready..."
    for i in {1..30}; do
        if curl -s http://localhost:11434/api/version > /dev/null; then
            echo "Ollama is ready!"
            return 0
        fi
        echo "Waiting... ($i/30)"
        sleep 2
    done
    echo "Ollama failed to start"
    return 1
}

# Pull required models
pull_model() {
    echo "Pulling $1..."
    if curl -X POST http://localhost:11434/api/pull -d "{\"name\":\"$1\"}" | grep -q "success"; then
        echo "✅ $1 pulled successfully"
    else
        echo "❌ Failed to pull $1"
    fi
}

if wait_for_ollama; then
    # Pull base models
    pull_model "llama3.1"
    
    # Try to pull Indic model (may not be available)
    echo "Attempting to pull Indic model..."
    pull_model "indic-llama" || echo "Indic model not available, using llama3.1 for all languages"
    
    echo "✅ Ollama setup complete"
else
    echo "❌ Ollama setup failed"
    exit 1
fi
EOF

chmod +x scripts/setup_ollama.sh

# Development setup script
print_status "Creating development setup script..."
cat > scripts/dev_setup.sh << 'EOF'
#!/bin/bash

echo "🛠️ Setting up development environment..."

# Install backend dependencies
echo "Installing Python dependencies..."
cd backend
python -m pip install --upgrade pip
pip install -r requirements.txt
cd ..

# Install frontend dependencies  
echo "Installing Node.js dependencies..."
cd frontend
npm install
cd ..

# Copy development config
cp config/.env.development .env

echo "✅ Development environment ready!"
echo "To start development:"
echo "  Backend: cd backend && python main.py"
echo "  Frontend: cd frontend && npm start"
echo "  Ollama: ollama serve (in separate terminal)"
EOF

chmod +x scripts/dev_setup.sh

# Production deployment script
print_status "Creating production deployment script..."
cat > scripts/deploy_production.sh << 'EOF'
#!/bin/bash

echo "🚀 Deploying to production..."

# Stop existing containers
echo "Stopping existing containers..."
docker-compose down

# Build and start services
echo "Building and starting services..."
docker-compose up -d --build

# Wait for services to be ready
echo "Waiting for services to be ready..."
sleep 30

# Setup Ollama models
echo "Setting up Ollama models..."
docker-compose exec ollama bash -c "
    ollama pull llama3.1
    ollama pull indic-llama || echo 'Indic model not available'
"

# Check health
echo "Checking service health..."
if curl -f http://localhost/api/health; then
    echo "✅ Production deployment successful!"
    echo "Access the app at: http://localhost"
else
    echo "❌ Deployment health check failed"
    docker-compose logs
    exit 1
fi
EOF

chmod +x scripts/deploy_production.sh

# Main installation script
print_status "Creating main installation script..."
cat > install.sh << 'EOF'
#!/bin/bash

echo "🎯 AI Voice Agent Installation"
echo "Choose installation type:"
echo "1) Development Setup"
echo "2) Production Deployment (Docker)"
echo "3) Download Models Only"

read -p "Enter your choice (1-3): " choice

case $choice in
    1)
        echo "Setting up development environment..."
        ./scripts/dev_setup.sh
        ./scripts/download_models.sh
        echo "✅ Development setup complete!"
        echo "Start Ollama: ollama serve"
        echo "Then run: ./scripts/setup_ollama.sh"
        ;;
    2)
        echo "Starting production deployment..."
        ./scripts/download_models.sh
        ./scripts/deploy_production.sh
        ;;
    3)
        echo "Downloading models..."
        ./scripts/download_models.sh
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac
EOF

chmod +x install.sh

print_success "Setup scripts created successfully!"

print_status "Creating README with usage instructions..."

# Create comprehensive README
cat > README.md << 'EOF'
# AI Voice Agent

A complete multilingual AI voice assistant supporting Hindi, Punjabi, Tamil, Bengali, and English with automatic language detection.

## Features

- 🗣️ **Speech-to-Text**: Whisper and IndicSTT support
- 🧠 **Language Model**: Ollama with Llama 3.1 and Indic models
- 🔊 **Text-to-Speech**: Piper and IndicTTS engines
- 🌐 **Multilingual**: Auto-detect Hindi, Punjabi, Tamil, Bengali, English
- 💻 **Web Interface**: React-based responsive UI
- 🐳 **Docker Ready**: Easy deployment with Docker Compose
- 🔄 **Real-time**: WebSocket-based voice interaction

## Quick Start

### Option 1: Docker Deployment (Recommended)

```bash
# Clone and setup
git clone <repository>
cd AI-Voice-Agent

# Run installation
./install.sh
# Choose option 2 for production deployment

# Access the app
open http://localhost
```

### Option 2: Development Setup

```bash
# Prerequisites
# - Python 3.11+
# - Node.js 18+
# - Ollama installed

# Setup development environment
./install.sh
# Choose option 1 for development setup

# Start services
# Terminal 1: Start Ollama
ollama serve

# Terminal 2: Setup Ollama models  
./scripts/setup_ollama.sh

# Terminal 3: Start backend
cd backend
python main.py

# Terminal 4: Start frontend
cd frontend
npm start
```

## System Requirements

### Minimum
- 8GB RAM
- 4 CPU cores
- 10GB disk space
- Internet connection (for model downloads)

### Recommended  
- 16GB+ RAM
- 8+ CPU cores
- NVIDIA GPU (for better performance)
- 50GB+ disk space

## Architecture

```
Frontend (React) → Backend (FastAPI) → Services:
                                     ├── STT (Whisper/IndicSTT)
                                     ├── LLM (Ollama)
                                     └── TTS (Piper/IndicTTS)
```

## Configuration

Edit `.env` file for custom configuration:

```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Model Configuration  
OLLAMA_HOST=http://localhost:11434
LLM_MODEL=llama3.1
INDIC_LLM_MODEL=indic-llama

# Audio Settings
SAMPLE_RATE=16000
VAD_AGGRESSIVENESS=2
```

## Usage

1. **Open the web interface**
2. **Select language** (or use Auto-detect)
3. **Click microphone** to start speaking
4. **Or type a message** using the text input
5. **Get responses** in the same language

## Supported Languages

| Language | Code | STT | LLM | TTS |
|----------|------|-----|-----|-----|
| Hindi | hi | ✅ | ✅ | ✅ |
| Punjabi | pa | ✅ | ✅ | ✅ |
| Tamil | ta | ✅ | ✅ | ✅ |
| Bengali | bn | ✅ | ✅ | ✅ |
| English | en | ✅ | ✅ | ✅ |

## Troubleshooting

### Common Issues

1. **Microphone not working**
   - Ensure browser has microphone permissions
   - Use HTTPS in production

2. **Models not loading**
   - Run `./scripts/download_models.sh`
   - Check disk space
   - Verify internet connection

3. **Ollama connection failed**
   - Ensure Ollama is running: `ollama serve`
   - Check port 11434 is not blocked

4. **Docker issues**
   - Ensure Docker daemon is running
   - Check available disk space
   - Try: `docker system prune`

### Logs

```bash
# Docker logs
docker-compose logs backend
docker-compose logs frontend
docker-compose logs ollama

# Development logs
tail -f logs/app.log
```

## Development

### Project Structure

```
AI-Voice-Agent/
├── backend/          # FastAPI backend
├── frontend/         # React frontend  
├── docker/          # Docker configs
├── config/          # Configuration files
├── scripts/         # Setup scripts
├── models/          # AI models
└── docker-compose.yml
```

### API Endpoints

- `GET /health` - Health check
- `GET /languages` - Supported languages
- `POST /transcribe` - Audio transcription
- `POST /chat` - Text chat
- `WS /ws/{client_id}` - WebSocket connection

### Adding New Languages

1. Update `config/config.json`
2. Add language mapping in services
3. Download appropriate models
4. Update frontend language selector

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes
4. Add tests
5. Submit pull request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Create GitHub issue
- Check troubleshooting section
- Review logs for errors

---

Built with ❤️ for multilingual AI interaction
EOF

print_success "README.md created"

print_status "Final setup steps..."

# Make all scripts executable
chmod +x scripts/*.sh
chmod +x install.sh

print_success "🎉 AI Voice Agent setup complete!"
print_status "Next steps:"
echo "1. Run: ./install.sh"
echo "2. Choose your installation type"
echo "3. Follow the prompts"
echo ""
print_status "For production: Choose option 2 (Docker deployment)"
print_status "For development: Choose option 1 (Development setup)"