#!/usr/bin/env python3
"""
Generate challenging test audio samples with various quality issues
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import numpy as np
import soundfile as sf


def generate_noisy_speech(duration=5.0, sample_rate=16000):
    """Generate speech with heavy noise"""
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Speech-like signal with formants
    signal = np.zeros_like(t)
    
    # Fundamental frequency varies (speech prosody)
    f0 = 120 + 30 * np.sin(2 * np.pi * 0.5 * t)
    
    # Add harmonics (speech formants)
    for h in [1, 2, 3, 4, 5]:
        amp = 0.3 / h
        signal += amp * np.sin(2 * np.pi * f0 * h * t)
    
    # Add heavy noise (poor SNR ~10dB)
    noise = np.random.normal(0, 0.08, len(t))
    signal += noise
    
    # Add power line hum with harmonics
    signal += 0.08 * np.sin(2 * np.pi * 60 * t)
    signal += 0.04 * np.sin(2 * np.pi * 120 * t)
    signal += 0.02 * np.sin(2 * np.pi * 180 * t)
    
    # Add DC offset
    signal += 0.15
    
    # Add clipping (distortion)
    signal = np.clip(signal, -0.85, 0.85)
    
    return signal / 1.2


def generate_clipped_audio(duration=5.0, sample_rate=16000):
    """Generate heavily clipped audio"""
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Clean signal
    signal = 0.5 * np.sin(2 * np.pi * 200 * t)
    
    # Amplify and clip
    signal = signal * 3.0
    signal = np.clip(signal, -1.0, 1.0)
    
    return signal


def generate_rumble_audio(duration=5.0, sample_rate=16000):
    """Generate audio with low-frequency rumble"""
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Speech
    signal = 0.2 * np.sin(2 * np.pi * 150 * t)
    
    # Low-frequency rumble
    signal += 0.5 * np.sin(2 * np.pi * 30 * t)
    signal += 0.3 * np.sin(2 * np.pi * 50 * t)
    
    return signal / 1.5


def generate_dynamic_range_audio(duration=5.0, sample_rate=16000):
    """Generate audio with extreme dynamic range"""
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Alternating quiet and loud sections
    signal = np.zeros_like(t)
    
    section_samples = len(t) // 4
    
    # Very quiet
    signal[:section_samples] = 0.02 * np.sin(2 * np.pi * 200 * t[:section_samples])
    
    # Medium
    signal[section_samples:2*section_samples] = 0.3 * np.sin(2 * np.pi * 200 * t[:section_samples])
    
    # Loud
    signal[2*section_samples:3*section_samples] = 0.8 * np.sin(2 * np.pi * 200 * t[:section_samples])
    
    # Very quiet again
    signal[3*section_samples:] = 0.01 * np.sin(2 * np.pi * 200 * t[:len(signal)-3*section_samples])
    
    return signal


if __name__ == "__main__":
    sample_rate = 16000
    
    print("🎵 Generating challenging test audio samples...")
    
    # Create test samples directory
    os.makedirs("test_samples", exist_ok=True)
    
    # Generate samples
    samples = {
        "noisy_speech.wav": generate_noisy_speech,
        "clipped_audio.wav": generate_clipped_audio,
        "rumble_audio.wav": generate_rumble_audio,
        "dynamic_range.wav": generate_dynamic_range_audio,
    }
    
    for filename, generator in samples.items():
        filepath = os.path.join("test_samples", filename)
        audio = generator(duration=5.0, sample_rate=sample_rate)
        sf.write(filepath, audio, sample_rate)
        print(f"   ✓ Generated: {filepath}")
    
    print("\n✅ Test samples created in test_samples/")
    print("\nRun these tests:")
    print("  python scripts/test_audio_quality.py -i test_samples/noisy_speech.wav -o test_samples/noisy_enhanced.wav")
    print("  python scripts/test_audio_quality.py -i test_samples/clipped_audio.wav -o test_samples/clipped_enhanced.wav")
    print("  python scripts/test_audio_quality.py -i test_samples/rumble_audio.wav -o test_samples/rumble_enhanced.wav")
    print("  python scripts/test_audio_quality.py -i test_samples/dynamic_range.wav -o test_samples/dynamic_enhanced.wav")
