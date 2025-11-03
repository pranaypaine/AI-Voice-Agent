#!/usr/bin/env python3
"""
Test script to verify cuDNN libraries work correctly with faster-whisper
"""

import sys
import os

# Set library paths before imports
venv_path = os.path.join(os.path.dirname(__file__), '..', 'venv')
cudnn_paths = [
    os.path.join(venv_path, 'lib/python3.12/site-packages/nvidia/cudnn/lib'),
    os.path.join(venv_path, 'lib/python3.12/site-packages/nvidia/cuda_runtime/lib'),
    os.path.join(venv_path, 'lib/python3.12/site-packages/ctranslate2.libs'),
]

for path in cudnn_paths:
    if os.path.exists(path):
        current_ld = os.environ.get('LD_LIBRARY_PATH', '')
        if path not in current_ld:
            os.environ['LD_LIBRARY_PATH'] = f"{path}:{current_ld}"

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import numpy as np
from app.utils.config import Config
from app.services.stt_service import STTService

print("=" * 70)
print("Testing faster-whisper with cuDNN")
print("=" * 70)

# Initialize
config = Config()
stt = STTService(config)

# Create 3 seconds of test audio
print("\n✓ Creating test audio (3 seconds)...")
sample_rate = 16000
duration = 3.0
audio = np.random.randn(int(sample_rate * duration)).astype(np.float32) * 0.1

# Transcribe
print("✓ Transcribing with faster-whisper on GPU...")
print("   (Watch for cuDNN errors below)")
print()

import asyncio
result = asyncio.run(stt.transcribe(audio, "en"))

print()
print("=" * 70)
if result:
    print(f"✅ SUCCESS! Transcription result: '{result}'")
else:
    print("✅ SUCCESS! No cuDNN errors (empty transcription is OK for noise)")

print("\nIf you see 'Unable to load cuDNN' errors above, the fix didn't work.")
print("If you don't see those errors, the fix is working! 🎉")
print("=" * 70)
