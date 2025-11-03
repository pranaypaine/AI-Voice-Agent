#!/bin/bash
# Robust startup script with cuDNN library path configuration
# This ensures LD_LIBRARY_PATH is set before Python starts

set -e

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "🚀 Starting AI Voice Agent with GPU support..."
echo "Project root: $PROJECT_ROOT"

# Activate virtual environment
if [ -f "$PROJECT_ROOT/venv/bin/activate" ]; then
    source "$PROJECT_ROOT/venv/bin/activate"
    echo "✓ Virtual environment activated"
else
    echo "❌ Virtual environment not found at $PROJECT_ROOT/venv"
    exit 1
fi

# Configure cuDNN library paths
CUDNN_PATHS=(
    "$PROJECT_ROOT/venv/lib/python3.12/site-packages/nvidia/cudnn/lib"
    "$PROJECT_ROOT/venv/lib/python3.12/site-packages/nvidia/cuda_runtime/lib"
    "$PROJECT_ROOT/venv/lib/python3.12/site-packages/ctranslate2.libs"
)

NEW_LD_PATH=""
for CUDNN_PATH in "${CUDNN_PATHS[@]}"; do
    if [ -d "$CUDNN_PATH" ]; then
        if [ -z "$NEW_LD_PATH" ]; then
            NEW_LD_PATH="$CUDNN_PATH"
        else
            NEW_LD_PATH="$NEW_LD_PATH:$CUDNN_PATH"
        fi
        echo "✓ Found cuDNN path: $CUDNN_PATH"
    fi
done

if [ -z "$NEW_LD_PATH" ]; then
    echo "⚠️  Warning: No cuDNN library paths found"
else
    # Prepend new paths to existing LD_LIBRARY_PATH
    if [ -n "$LD_LIBRARY_PATH" ]; then
        export LD_LIBRARY_PATH="$NEW_LD_PATH:$LD_LIBRARY_PATH"
    else
        export LD_LIBRARY_PATH="$NEW_LD_PATH"
    fi
    echo "✓ LD_LIBRARY_PATH configured"
fi

# Verify GPU setup
echo ""
echo "🔍 Verifying GPU environment..."
python3 -c "
import sys
try:
    import torch
    if torch.cuda.is_available():
        print('✓ PyTorch CUDA:', torch.cuda.get_device_name(0))
    else:
        print('⚠️  PyTorch CUDA not available')
except Exception as e:
    print(f'⚠️  Could not check PyTorch: {e}')

try:
    import onnxruntime as ort
    providers = ort.get_available_providers()
    if 'CUDAExecutionProvider' in providers:
        print('✓ ONNX Runtime: CUDA provider available')
    else:
        print('⚠️  ONNX Runtime: CUDA provider missing')
        print(f'   Available providers: {providers}')
except Exception as e:
    print(f'⚠️  Could not check ONNX Runtime: {e}')
"

echo ""
echo "🎙️  Starting backend server..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

cd "$PROJECT_ROOT/backend"

# Run with LD_LIBRARY_PATH inherited
exec python3 main.py
