#!/bin/bash

# GPU-accelerated startup script for AI Voice Agent

echo "🚀 Starting AI Voice Agent with GPU acceleration..."

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "✓ Virtual environment activated"
else
    echo "❌ Virtual environment not found. Run setup first."
    exit 1
fi

# Set cuDNN library path for ONNX Runtime GPU support
CUDNN_PATH="$SCRIPT_DIR/venv/lib/python3.12/site-packages/nvidia/cudnn/lib"
if [ -d "$CUDNN_PATH" ]; then
    export LD_LIBRARY_PATH="$CUDNN_PATH:$LD_LIBRARY_PATH"
    echo "✓ cuDNN libraries added to LD_LIBRARY_PATH"
fi

# Verify GPU availability
echo ""
echo "🔍 Checking GPU availability..."
python -c "
import torch
import onnxruntime as ort

print(f'PyTorch CUDA: {torch.cuda.is_available()}')
if torch.cuda.is_available():
    print(f'GPU Device: {torch.cuda.get_device_name(0)}')
    print(f'CUDA Version: {torch.version.cuda}')

print(f'ONNX Runtime Providers: {ort.get_available_providers()}')
"

# Start backend
echo ""
echo "🎙️  Starting backend server..."
cd backend
python main.py
