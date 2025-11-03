#!/usr/bin/env python3
"""
Audio Quality Test Script

Tests the enhanced audio processor with quality metrics.
Run from project root: python scripts/test_audio_quality.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import numpy as np
import soundfile as sf
from app.utils.config import Config
from app.services.audio_processor import AudioProcessor
import argparse


def generate_test_audio(duration=5.0, sample_rate=16000):
    """Generate test audio with various quality issues"""
    print("🎵 Generating test audio with:")
    
    t = np.linspace(0, duration, int(duration * sample_rate))
    
    # Clean speech-like signal (fundamental + harmonics)
    signal = np.zeros_like(t)
    f0 = 150  # Hz (typical male voice)
    for harmonic in range(1, 6):
        amplitude = 0.2 / harmonic
        signal += amplitude * np.sin(2 * np.pi * f0 * harmonic * t)
    
    print(f"   ✓ Speech-like signal @ {f0}Hz with harmonics")
    
    # Add noise
    noise_level = 0.02
    noise = np.random.normal(0, noise_level, len(t))
    signal += noise
    print(f"   ✓ Gaussian noise (SNR ≈ {20*np.log10(0.2/noise_level):.1f} dB)")
    
    # Add 60Hz hum
    hum = 0.05 * np.sin(2 * np.pi * 60 * t)
    signal += hum
    print("   ✓ 60Hz power line hum")
    
    # Add DC offset
    signal += 0.1
    print("   ✓ DC offset")
    
    # Add some clipping
    signal[1000:1100] = 0.95
    signal[5000:5050] = -0.95
    print("   ✓ Simulated clipping")
    
    # Normalize to prevent actual clipping
    signal = signal / (np.max(np.abs(signal)) * 1.1)
    
    return signal


def print_stats(stats, label):
    """Pretty print audio statistics"""
    print(f"\n📊 {label}")
    print(f"   Duration: {stats['duration']:.2f}s")
    print(f"   RMS: {stats['rms']:.4f} ({stats['rms_db']:.1f} dB)")
    print(f"   Peak: {stats['peak']:.4f} ({stats['peak_db']:.1f} dB)")
    print(f"   Dynamic Range: {stats['dynamic_range_db']:.1f} dB")
    print(f"   SNR: {stats['snr_db']:.1f} dB")
    print(f"   Clipping: {stats['clipping_samples']} samples ({stats['clipping_percent']:.2f}%)")
    print(f"   Quality: {stats['quality_score'].upper()}")


def main():
    parser = argparse.ArgumentParser(description='Test audio quality processor')
    parser.add_argument('--input', '-i', help='Input audio file (or generates test audio)')
    parser.add_argument('--output', '-o', default='output_enhanced.wav', help='Output file')
    parser.add_argument('--fast', action='store_true', help='Use fast mode instead of high-quality')
    parser.add_argument('--stats-only', action='store_true', help='Only show statistics without processing')
    args = parser.parse_args()
    
    print("=" * 70)
    print("🎙️  Audio Quality Enhancement Test")
    print("=" * 70)
    
    # Initialize processor
    config = Config()
    processor = AudioProcessor(config)
    
    if args.fast:
        processor.high_quality_mode = False
        print("\n⚡ Mode: FAST (low latency)")
    else:
        processor.high_quality_mode = True
        print("\n✨ Mode: HIGH QUALITY (full processing)")
    
    # Load or generate audio
    if args.input:
        print(f"\n📂 Loading: {args.input}")
        audio, sr = sf.read(args.input)
        
        # Resample if needed
        if sr != processor.sample_rate:
            print(f"   Resampling: {sr}Hz → {processor.sample_rate}Hz")
            import librosa
            audio = librosa.resample(audio, orig_sr=sr, target_sr=processor.sample_rate)
        
        # Convert to mono if needed
        if len(audio.shape) > 1:
            print("   Converting to mono")
            audio = np.mean(audio, axis=1)
    else:
        print("\n🎵 Generating test audio...")
        audio = generate_test_audio(duration=5.0, sample_rate=processor.sample_rate)
    
    # Get original stats
    print("\n" + "=" * 70)
    original_stats = processor.get_audio_stats(audio)
    print_stats(original_stats, "ORIGINAL AUDIO QUALITY")
    
    if args.stats_only:
        return
    
    # Process audio
    print("\n" + "=" * 70)
    print("⚙️  Processing audio...")
    print()
    
    processed = processor.preprocess_audio(audio)
    
    # Get processed stats
    print("\n" + "=" * 70)
    processed_stats = processor.get_audio_stats(processed)
    print_stats(processed_stats, "PROCESSED AUDIO QUALITY")
    
    # Show improvements
    print("\n" + "=" * 70)
    print("📈 IMPROVEMENTS")
    
    snr_improvement = processed_stats['snr_db'] - original_stats['snr_db']
    print(f"   SNR: {snr_improvement:+.1f} dB")
    
    clip_reduction = original_stats['clipping_percent'] - processed_stats['clipping_percent']
    print(f"   Clipping: {clip_reduction:+.2f}%")
    
    quality_map = {'very_poor': 0, 'poor': 1, 'fair': 2, 'good': 3, 'excellent': 4}
    quality_before = quality_map.get(original_stats['quality_score'], 0)
    quality_after = quality_map.get(processed_stats['quality_score'], 0)
    print(f"   Quality: {original_stats['quality_score']} → {processed_stats['quality_score']}")
    
    # Save output
    print("\n" + "=" * 70)
    print(f"💾 Saving processed audio: {args.output}")
    sf.write(args.output, processed, processor.sample_rate)
    
    if args.input:
        original_file = args.output.replace('.wav', '_original.wav')
        print(f"💾 Saving original for comparison: {original_file}")
        sf.write(original_file, audio, processor.sample_rate)
    
    print("\n✅ Done! Compare the audio files to hear the difference.")
    print("=" * 70)


if __name__ == "__main__":
    main()
