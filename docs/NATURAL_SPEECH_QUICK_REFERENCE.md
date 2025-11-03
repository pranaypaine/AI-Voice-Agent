# Natural Speech Quick Reference

## Language Parameters At-a-Glance

| Language | Code | Length Scale | Speed % | WPM (Fallback) |
|----------|------|--------------|---------|----------------|
| **Hindi** | hi | 0.95 | +5% faster | 165 |
| **Punjabi** | pa | 0.92 | +8% faster | 170 |
| **Tamil** | ta | 0.90 | +10% faster | 175 |
| **Bengali** | bn | 0.93 | +7% faster | 168 |
| **English** | en | 1.00 | baseline | 160 |

## Common Parameters (All Languages)

```python
"noise_scale": 0.667    # Voice naturalness
"noise_w": 0.8          # Rhythm variation (0.75 for Tamil)
```

## Piper Command Example

```bash
# Hindi Example
piper \
  --model hi_IN-priyamvada-medium.onnx \
  --output_file output.wav \
  --length_scale 0.95 \
  --noise_scale 0.667 \
  --noise_w 0.8 \
  < input.txt
```

## Espeak Fallback Example

```bash
# Hindi Example
espeak \
  -vhi \          # Hindi voice
  -s165 \         # 165 words per minute
  -p50 \          # Natural pitch
  -a150 \         # Clear amplitude
  -w output.wav \ # Output file
  "Text to speak"
```

## Parameter Descriptions

### Length Scale
- **Lower = Faster**: 0.90 = 10% faster
- **Higher = Slower**: 1.10 = 10% slower
- **Default**: 1.0
- **Range**: 0.5 - 2.0 (practical: 0.8 - 1.2)

### Noise Scale
- **Purpose**: Voice variation (prevents monotone)
- **Lower = Robotic**: 0.333 = very consistent
- **Higher = Natural**: 0.8 = more varied
- **Sweet Spot**: 0.667
- **Range**: 0.0 - 1.0

### Noise W
- **Purpose**: Phoneme duration variation (prosody)
- **Lower = Uniform**: 0.6 = consistent timing
- **Higher = Natural**: 0.9 = varied rhythm
- **Sweet Spot**: 0.8 (0.75 for Tamil)
- **Range**: 0.0 - 1.0

## Quick Adjustments

### Make Speech Faster
```python
"length_scale": 0.85  # Current - 0.10
```

### Make Speech Slower
```python
"length_scale": 1.05  # Current + 0.10
```

### More Natural (Less Robotic)
```python
"noise_scale": 0.8,   # Increase from 0.667
"noise_w": 0.85       # Increase from 0.8
```

### More Consistent (Less Varied)
```python
"noise_scale": 0.5,   # Decrease from 0.667
"noise_w": 0.7        # Decrease from 0.8
```

## Testing Phrases

### Hindi (hi)
```
नमस्ते! मैं आपका AI सहायक हूं। मैं आपकी कैसे मदद कर सकता हूं?
```

### Punjabi (pa)
```
ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡਾ AI ਸਹਾਇਕ ਹਾਂ। ਮੈਂ ਤੁਹਾਡੀ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?
```

### Tamil (ta)
```
வணக்கம்! நான் உங்கள் AI உதவியாளர். நான் உங்களுக்கு எப்படி உதவ முடியும்?
```

### Bengali (bn)
```
নমস্কার! আমি আপনার AI সহায়ক। আমি কিভাবে আপনাকে সাহায্য করতে পারি?
```

### English (en)
```
Hello! I'm your AI voice assistant. How can I help you today?
```

## File Location

**Configuration File:**
```
/backend/app/services/tts_service.py
```

**Lines:** 20-48 (voice_config dictionary)

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Speech too fast | Increase `length_scale` by 0.05 |
| Speech too slow | Decrease `length_scale` by 0.05 |
| Sounds robotic | Increase `noise_scale` to 0.8 |
| Too much variation | Decrease `noise_scale` to 0.5 |
| Unnatural rhythm | Adjust `noise_w` ±0.1 |
| No change heard | Check backend reloaded |

## Quick Test

1. Change language in UI
2. Listen to greeting
3. Notice natural pace
4. Compare across languages

## Revert to Default

Set all `length_scale` to `1.0` in voice_config dictionary.

---

**Last Updated**: October 15, 2025
