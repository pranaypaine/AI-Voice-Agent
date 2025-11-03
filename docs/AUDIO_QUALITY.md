# Audio Quality Optimization Guide

## Overview

The audio processor now includes advanced signal processing to deliver **broadcast-quality audio** with:

✅ **Distortion Removal** - Clipping detection and repair  
✅ **Advanced Noise Reduction** - Spectral gating + Wiener filtering  
✅ **Power Line Hum Removal** - 50/60Hz notch filters  
✅ **Dynamic Range Compression** - Even volume levels  
✅ **Loudness Normalization** - EBU R128 standard (-23 LUFS)  
✅ **Speech Clarity Enhancement** - Pre-emphasis filtering  
✅ **Anti-Aliasing** - High/low-pass filters  

## Processing Pipeline

### High-Quality Mode (Default)

```
Input Audio
    ↓
1. DC Offset Removal        → Remove DC bias
    ↓
2. High-Pass Filter (80Hz)  → Remove rumble/wind noise
    ↓
3. Power Line Hum Removal   → Notch 50/60/100/120Hz
    ↓
4. Clipping Repair          → Interpolate clipped samples
    ↓
5. Advanced Noise Reduction → Spectral gating + Wiener
    ↓
6. Pre-Emphasis (0.97)      → Boost high frequencies
    ↓
7. Compression (4:1 @ -20dB)→ Even out dynamics
    ↓
8. Loudness Normalization   → Target -23 LUFS
    ↓
9. Low-Pass Filter (7.5kHz) → Anti-aliasing
    ↓
10. Brick-Wall Limiter      → Prevent clipping
    ↓
Output Audio (Broadcast Quality)
```

### Fast Mode

For real-time applications with lower latency:
```
DC Removal → High-Pass → Basic Noise Reduction → Normalize → Clip
```

## Configuration

### Environment Variables (`.env`)

```bash
# Enable/disable high-quality processing
AUDIO_HIGH_QUALITY=true          # true = full pipeline, false = fast mode

# Pre-emphasis coefficient (0.0-1.0)
AUDIO_PRE_EMPHASIS=0.97          # Higher = more high-frequency boost

# Target loudness (LUFS)
AUDIO_TARGET_LUFS=-23.0          # EBU R128 standard for broadcast

# Compression settings
AUDIO_COMPRESSION_RATIO=4.0      # 4:1 ratio
AUDIO_COMPRESSION_THRESHOLD=-20.0 # dB threshold
```

### Code Configuration

```python
from app.services.audio_processor import AudioProcessor
from app.utils.config import Config

config = Config()
processor = AudioProcessor(config)

# Toggle high-quality mode
processor.high_quality_mode = True  # or False for fast mode

# Adjust parameters
processor.target_lufs = -23.0       # Loudness target
processor.pre_emphasis_coef = 0.97  # Speech clarity
processor.noise_floor_db = -60      # Noise gate threshold
```

## Features Explained

### 1. DC Offset Removal
Removes constant bias in the signal that can cause distortion.

**When to use:** Always (automatic)

### 2. High-Pass Filter (80Hz)
Removes low-frequency rumble, wind noise, and handling noise.

**Cutoff:** 80Hz (6th-order Butterworth)  
**Effect:** Cleaner speech, less muddy sound

### 3. Power Line Hum Removal
Notch filters at 50/60Hz and harmonics (100/120Hz) remove electrical interference.

**Target frequencies:** 50, 60, 100, 120 Hz  
**Q-factor:** 30 (narrow notches)

### 4. Clipping Repair
Detects and repairs samples that exceeded the input range using cubic interpolation.

**Detection threshold:** 0.99 (-0.09 dB)  
**Repair method:** Cubic spline interpolation  
**Max repairable:** Up to 10% of samples

### 5. Advanced Noise Reduction

**Method:** Spectral gating + Wiener filtering  
**Features:**
- Estimates noise profile from quietest frames
- Soft spectral gating (sigmoid-based, no harsh cuts)
- Wiener filtering for optimal SNR
- Temporal smoothing to prevent "musical noise"

**Parameters:**
- Gate threshold: 2.0 (SNR)
- Median filtering: 3×5 kernel

### 6. Pre-Emphasis
Boosts high frequencies to improve speech intelligibility.

**Formula:** `y[n] = x[n] - α * x[n-1]`  
**Coefficient α:** 0.97  
**Effect:** Crisper consonants, clearer speech

### 7. Dynamic Range Compression

Reduces the difference between loud and quiet parts for consistent volume.

**Parameters:**
- **Threshold:** -20 dB
- **Ratio:** 4:1
- **Attack:** 5ms (fast response to peaks)
- **Release:** 100ms (smooth gain recovery)

**Effect:** More consistent volume, easier to hear quiet speech

### 8. Loudness Normalization

Normalizes audio to EBU R128 broadcast standard.

**Target:** -23 LUFS (Loudness Units relative to Full Scale)  
**Max boost:** 20 dB (prevents over-amplification of noise)  
**Effect:** Consistent perceived loudness

### 9. Low-Pass Filter (7.5kHz)

Anti-aliasing filter removes frequencies above speech range.

**Cutoff:** 7500 Hz (4th-order Butterworth)  
**Effect:** Removes high-frequency noise, prevents aliasing

### 10. Brick-Wall Limiter

Prevents output clipping with soft limiting.

**Ceiling:** -0.1 dB  
**Method:** Hyperbolic tangent (smooth saturation)  
**Effect:** No digital clipping, smooth peaks

## Quality Metrics

The processor now provides comprehensive quality metrics:

```python
stats = processor.get_audio_stats(audio)

# Available metrics:
stats = {
    "duration": 5.2,              # seconds
    "sample_rate": 16000,
    "rms": 0.089,                 # Root mean square
    "rms_db": -21.0,              # RMS in dB
    "peak": 0.42,                 # Peak amplitude
    "peak_db": -7.5,              # Peak in dB
    "dynamic_range_db": 13.5,     # Peak/RMS ratio
    "crest_factor": 4.7,          # Peak/RMS
    "snr_db": 42.3,               # Signal-to-noise ratio
    "clipping_samples": 0,        # Clipped samples
    "clipping_percent": 0.0,      # % clipped
    "zero_crossing_rate": 0.08,   # Noise indicator
    "quality_score": "excellent"  # excellent/good/fair/poor/very_poor
}
```

### Quality Score Criteria

| Score | SNR | Clipping | Dynamic Range | Description |
|-------|-----|----------|---------------|-------------|
| **Excellent** | >20dB | <0.1% | >10dB | Broadcast quality |
| **Good** | >15dB | <1% | >8dB | Professional |
| **Fair** | >10dB | <5% | >6dB | Acceptable |
| **Poor** | >5dB | <10% | >4dB | Needs improvement |
| **Very Poor** | <5dB | >10% | <4dB | Significant issues |

## Performance

### Processing Time

| Mode | Duration | Latency | CPU Usage |
|------|----------|---------|-----------|
| **High-Quality** | ~100ms per 5s audio | ~200ms | Moderate |
| **Fast** | ~20ms per 5s audio | ~40ms | Low |

### Memory Usage

- **Input:** 16-bit PCM, 16kHz mono
- **Processing:** Float32 (temporary)
- **Output:** Float32 normalized
- **Peak memory:** ~10MB per 30s audio

## Use Cases

### 1. Voice Agent (Real-time)
```python
processor.high_quality_mode = True  # Full quality
processor.target_lufs = -23.0       # Broadcast standard
```

**Result:** Crystal-clear voice with minimal noise and distortion

### 2. Podcast/Recording
```python
processor.high_quality_mode = True
processor.apply_compression(audio, ratio=6.0, threshold=-25.0)
```

**Result:** Professional podcast quality

### 3. Low-Latency Streaming
```python
processor.high_quality_mode = False  # Fast mode
```

**Result:** <50ms latency, good quality

### 4. Noisy Environment
```python
processor.noise_floor_db = -50  # More aggressive gating
processor.target_lufs = -20.0   # Louder output
```

**Result:** Better noise suppression

## Troubleshooting

### Audio sounds muffled
- **Cause:** Low-pass filter too aggressive
- **Fix:** Increase cutoff or disable: `processor.lp_sos = None`

### Audio sounds harsh/bright
- **Cause:** Pre-emphasis too high
- **Fix:** Reduce coefficient: `processor.pre_emphasis_coef = 0.90`

### Still hearing noise
- **Cause:** Noise profile estimation failed
- **Fix:** Ensure initial ~0.5s has minimal speech

### Audio too quiet
- **Cause:** Low input level + conservative normalization
- **Fix:** Increase target: `processor.target_lufs = -20.0`

### Audio clipping/distorted
- **Cause:** Over-compression or limiting
- **Fix:** Reduce compression ratio or threshold

### Processing too slow
- **Cause:** High-quality mode on low-end hardware
- **Fix:** Use fast mode: `processor.high_quality_mode = False`

## Technical Details

### Filter Design

All filters use **second-order sections (SOS)** format for numerical stability:

```python
# High-pass: 6th-order Butterworth @ 80Hz
hp_sos = signal.butter(6, 80.0, btype='highpass', fs=16000, output='sos')

# Low-pass: 4th-order Butterworth @ 7500Hz
lp_sos = signal.butter(4, 7500.0, btype='lowpass', fs=16000, output='sos')

# Notch: IIR notch @ 50/60/100/120Hz, Q=30
notch = signal.iirnotch(w0, Q=30)
```

### Noise Reduction Algorithm

1. **STFT** with 2048-point FFT, 75% overlap
2. **Noise estimation** from quietest 5% of frames
3. **SNR calculation** per frequency bin
4. **Soft gating** using sigmoid: `gate = 1 / (1 + exp(-k(SNR - threshold)))`
5. **Wiener filtering** using power spectral density
6. **Median filtering** (3×5) to remove musical noise
7. **ISTFT** reconstruction

### Compression Algorithm

Envelope-following compressor with:
- **Attack time:** 5ms (fast peak detection)
- **Release time:** 100ms (smooth recovery)
- **Gain calculation:** `gain = threshold * (level / threshold)^(1/ratio - 1)`
- **Smooth envelope** using exponential averaging

## References

- **EBU R128:** Loudness normalization for broadcasting
- **ITU-R BS.1770:** Loudness measurement
- **Spectral Subtraction:** Boll, 1979
- **Wiener Filtering:** Wiener, 1949
- **Pre-emphasis:** Used in telephony and speech coding

## Future Enhancements

Planned improvements:
- [ ] Adaptive noise profiling
- [ ] Multi-band compression
- [ ] Automatic EQ adjustment
- [ ] Room tone removal
- [ ] Echo cancellation
- [ ] Voice activity detection integration
- [ ] Real-time processing mode
- [ ] GPU acceleration for STFT

## API Reference

See code documentation in `audio_processor.py` for detailed API reference.
