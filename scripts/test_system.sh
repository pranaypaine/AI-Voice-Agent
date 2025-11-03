#!/bin/bash

# System test script for AI Voice Agent
echo "🧪 AI Voice Agent - System Test"
echo "================================"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_test() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

print_pass() {
    echo -e "${GREEN}[PASS]${NC} $1"
}

print_fail() {
    echo -e "${RED}[FAIL]${NC} $1"
}

print_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Test Docker services
print_test "Checking Docker services..."
if docker-compose ps | grep -q "Up"; then
    print_pass "Docker services are running"
else
    print_fail "Docker services not running"
    exit 1
fi

# Test backend health
print_test "Testing backend health..."
if curl -f -s http://localhost:8000/health > /dev/null; then
    print_pass "Backend is healthy"
else
    print_fail "Backend health check failed"
    echo "Backend logs:"
    docker-compose logs --tail=20 backend
    exit 1
fi

# Test frontend accessibility  
print_test "Testing frontend accessibility..."
if curl -f -s http://localhost > /dev/null; then
    print_pass "Frontend is accessible"
else
    print_fail "Frontend not accessible"
    echo "Frontend logs:"
    docker-compose logs --tail=20 frontend
    exit 1
fi

# Test Ollama service
print_test "Testing Ollama service..."
if curl -f -s http://localhost:11434/api/version > /dev/null; then
    print_pass "Ollama is running"
else
    print_warn "Ollama may not be ready yet"
fi

# Test API endpoints
print_test "Testing API endpoints..."

# Test languages endpoint
if curl -f -s http://localhost:8000/languages | grep -q "languages"; then
    print_pass "Languages API working"
else
    print_fail "Languages API failed"
fi

# Test model availability
print_test "Checking available models..."
MODELS=$(docker-compose exec -T ollama ollama list 2>/dev/null | tail -n +2 | wc -l)
if [ "$MODELS" -gt 0 ]; then
    print_pass "Ollama models available ($MODELS models)"
else
    print_warn "No Ollama models found - run setup script"
fi

# Test WebSocket connection (basic)
print_test "Testing WebSocket endpoint..."
if curl -f -s -H "Upgrade: websocket" -H "Connection: upgrade" http://localhost:8000/ws/test > /dev/null; then
    print_pass "WebSocket endpoint accessible"
else
    print_warn "WebSocket test inconclusive (normal for basic test)"
fi

# Test model directories
print_test "Checking model directories..."
if [ -d "models" ]; then
    print_pass "Models directory exists"
    
    if [ "$(ls -A models/)" ]; then
        print_pass "Models directory contains files"
    else
        print_warn "Models directory is empty - run download script"
    fi
else
    print_fail "Models directory missing"
fi

# Test resource usage
print_test "Checking resource usage..."
MEMORY_USAGE=$(docker stats --no-stream --format "table {{.MemUsage}}" | tail -n +2 | head -1 | cut -d'/' -f1 | sed 's/[^0-9.]//g')
if [ -n "$MEMORY_USAGE" ]; then
    print_pass "Memory usage: ${MEMORY_USAGE}MB"
else
    print_warn "Could not determine memory usage"
fi

# Test log files
print_test "Checking log accessibility..."
if docker-compose logs backend | head -1 > /dev/null 2>&1; then
    print_pass "Logs are accessible"
else
    print_warn "Cannot access logs"
fi

echo ""
echo "🏁 System Test Complete!"
echo "========================="

# Summary
echo "📊 Test Summary:"
echo "- Backend: $(curl -f -s http://localhost:8000/health >/dev/null && echo '✅ Healthy' || echo '❌ Failed')"
echo "- Frontend: $(curl -f -s http://localhost >/dev/null && echo '✅ Accessible' || echo '❌ Failed')"  
echo "- Ollama: $(curl -f -s http://localhost:11434/api/version >/dev/null && echo '✅ Running' || echo '⚠️ Not Ready')"
echo "- Models: $([ -d models ] && [ "$(ls -A models/)" ] && echo '✅ Available' || echo '⚠️ Missing')"

echo ""
echo "🎯 Next Steps:"
echo "1. Open http://localhost in your browser"
echo "2. Allow microphone permissions"
echo "3. Test voice interaction"
echo ""
echo "🔧 If issues found:"
echo "- Check logs: docker-compose logs -f"
echo "- Restart: docker-compose restart"
echo "- Rebuild: docker-compose up -d --build"