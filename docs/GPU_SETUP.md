# GPU Setup Guide for AI Voice Agent

## Issue Identified

Your system has GPU support but was missing proper ONNX Runtime GPU configuration. The errors you saw:

```
Unable to load any of {libcudnn_ops.so.9.1.0, libcudnn_ops.so.9.1, libcudnn_ops.so.9, libcudnn_ops.so}
Invalid handle. Cannot load symbol cudnnCreateTensorDescriptor
```

This happened because:
1. `onnxruntime` (CPU-only) was installed instead of `onnxruntime-gpu`
2. cuDNN libraries weren't in the library path for ONNX Runtime

## Fixes Applied

### 1. Installed ONNX Runtime GPU
```bash
pip uninstall -y onnxruntime
pip install onnxruntime-gpu
```

Now supports: `CUDAExecutionProvider` and `TensorrtExecutionProvider`

### 2. Updated Environment Configuration

**`.env` changes:**
- Changed `WHISPER_COMPUTE_TYPE=float16` → `float32` (more stable with cuDNN 9.x)

**`backend/main.py` changes:**
- Added automatic cuDNN library path setup on startup
- Dynamically finds venv cuDNN libraries and adds to `LD_LIBRARY_PATH`

### 3. Service Configuration Updates

**`backend/app/services/stt_service.py`:**
- Changed default compute type to `float32` for CUDA
- Added comprehensive fallback: CUDA → CPU if cuDNN fails
- Prevents crashes from library issues

**`backend/app/services/language_detector.py`:**
- Uses `float32` dtype (avoids float/half type mismatches)
- Defaults to CPU in auto mode (language detection is fast enough)
- GPU still available via `LANG_DETECT_DEVICE=cuda`

## Starting the Server

### Option 1: New GPU-optimized Script
```bash
./start-gpu.sh
```

This script:
- Activates venv
- Sets up cuDNN library path
- Verifies GPU availability
- Starts backend

### Option 2: Manual Start with Library Path
```bash
cd backend
source ../venv/bin/activate
export LD_LIBRARY_PATH="$PWD/../venv/lib/python3.12/site-packages/nvidia/cudnn/lib:$LD_LIBRARY_PATH"
python main.py
```

### Option 3: Direct Python (auto-configures)
```bash
cd backend
source ../venv/bin/activate
python main.py
```
The script now auto-detects and sets the cuDNN path.

## Verification

After starting, you should see:
```
INFO:app.services.language_detector:Audio language detector loaded successfully on cpu with float32
INFO:app.services.stt_service:STT service using device=cuda, compute_type=float32
INFO:app.services.stt_service:Whisper model (base) loaded on cuda with compute_type=float32
```

**No more cuDNN errors!**

## GPU Environment Variables

Current `.env` settings:
```bash
CUDA_VISIBLE_DEVICES=0                    # Use first GPU
WHISPER_DEVICE=cuda                       # Enable GPU for Whisper STT
WHISPER_COMPUTE_TYPE=float32              # Stable precision for cuDNN 9.x
LANG_DETECT_DEVICE=auto                   # CPU (fast enough, more stable)
```

### Optional Overrides

**Force CPU mode (troubleshooting):**
```bash
WHISPER_DEVICE=cpu
```

**Enable GPU for language detector:**
```bash
LANG_DETECT_DEVICE=cuda
```

**Try float16 (if cuDNN 8.x available):**
```bash
WHISPER_COMPUTE_TYPE=float16
```

## Performance Notes

### With GPU (RTX 3060):
- **Whisper STT**: ~5-10x faster than CPU
- **Language Detection**: Minimal benefit (CPU is fine)
- **TTS (Piper)**: CPU-optimized, no GPU needed

### Compute Types:
- `float32`: Best compatibility, still 3-5x faster on GPU
- `float16`: Fastest but requires cuDNN 8.x (may cause errors with 9.x)
- `int8`: CPU-optimized, compact

## Troubleshooting

### If you still see cuDNN errors:

1. **Check ONNX Runtime providers:**
```bash
python -c "import onnxruntime as ort; print(ort.get_available_providers())"
```
Should show: `['TensorrtExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider']`

2. **Verify cuDNN libraries:**
```bash
find venv/lib -name "libcudnn*.so*"
```

3. **Test library path:**
```bash
export LD_LIBRARY_PATH="$PWD/venv/lib/python3.12/site-packages/nvidia/cudnn/lib:$LD_LIBRARY_PATH"
ldd venv/lib/python3.12/site-packages/onnxruntime/capi/onnxruntime_pybind11_state.cpython-*.so | grep cudnn
```

4. **Fall back to CPU if needed:**
   Edit `.env`: `WHISPER_DEVICE=cpu`

## System Requirements

- **NVIDIA GPU**: RTX series (Turing/Ampere/Ada) recommended
- **CUDA**: 11.8+ or 12.x (you have 12.8 ✓)
- **NVIDIA Driver**: 525+ for CUDA 12 (you have 560.94 ✓)
- **WSL2**: GPU support enabled ✓

## What Changed

| Component | Before | After |
|-----------|--------|-------|
| ONNX Runtime | CPU-only | GPU-enabled with CUDA + TensorRT |
| cuDNN Path | Not set | Auto-configured in startup |
| Whisper Precision | float16 (unstable) | float32 (stable) |
| Fallback Logic | None | CUDA → CPU graceful fallback |
| Language Detector | Attempted GPU | CPU (optimal for speed) |

## Next Steps

1. Test the speech pipeline with GPU acceleration
2. Monitor GPU usage: `nvidia-smi -l 1`
3. Compare CPU vs GPU transcription speed
4. Adjust compute type if needed for your workload
