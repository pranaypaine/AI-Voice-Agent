# Natural Speech for Indian Regional Languages

## Overview
This document describes the natural speech enhancements implemented for Indian regional languages (Hindi, Punjabi, Tamil, Bengali) to make the TTS output sound more natural and conversational.

## Natural Speech Parameters

### 1. Speaking Pace (Length Scale)
Controls the overall speaking speed to match natural conversation patterns in each language.

| Language | Length Scale | Speed Adjustment | Rationale |
|----------|-------------|------------------|-----------|
| Hindi (hi) | 0.95 | 5% faster | Hindi speakers naturally speak at a moderate-fast pace |
| Punjabi (pa) | 0.92 | 8% faster | Punjabi is traditionally spoken more rapidly |
| Tamil (ta) | 0.90 | 10% faster | Tamil has a naturally quick speaking rhythm |
| Bengali (bn) | 0.93 | 7% faster | Bengali maintains a moderate-fast conversational pace |
| English (en) | 1.0 | Default | Standard English baseline |

**Technical Note**: Lower length_scale = faster speech. Values below 1.0 reduce phoneme duration proportionally.

### 2. Voice Variation (Noise Scale)
Adds natural variations to the voice to avoid robotic monotone speech.

- **Value**: 0.667 for all languages
- **Effect**: Introduces subtle variations in voice characteristics
- **Benefit**: Makes speech sound more human-like and less synthetic

### 3. Phoneme Duration Variation (Noise W)
Controls the variation in phoneme length for natural prosody.

| Language | Noise W | Effect |
|----------|---------|--------|
| Hindi (hi) | 0.8 | Moderate variation for natural Hindi rhythm |
| Punjabi (pa) | 0.8 | Consistent with Hindi patterns |
| Tamil (ta) | 0.75 | Higher variation for Tamil's dynamic rhythm |
| Bengali (bn) | 0.8 | Moderate variation |
| English (en) | 0.8 | Standard variation |

**Technical Note**: Higher noise_w = more variation in phoneme durations, creating natural speech rhythm.

## Piper TTS Implementation

### Command Line Parameters
The natural speech parameters are applied to Piper TTS using command-line flags:

```bash
piper \
  --model <voice_model.onnx> \
  --output_file <output.wav> \
  --length_scale 0.95 \     # Speaking pace
  --noise_scale 0.667 \      # Voice variation
  --noise_w 0.8              # Phoneme variation
```

### Configuration in Code
```python
# Language-specific configuration
"hi": {
    "piper": "hi_IN-priyamvada-medium",
    "length_scale": 0.95,   # Natural Hindi pace
    "noise_scale": 0.667,   # Voice naturalness
    "noise_w": 0.8,         # Rhythm variation
    "speaking_rate": 0.95   # Overall rate multiplier
}
```

## Espeak Fallback Implementation

### Speed Settings (Words Per Minute)
When Piper is unavailable, espeak is used with optimized speaking rates:

| Language | Speed (WPM) | Adjustment |
|----------|------------|------------|
| Hindi (hi) | 165 | 10% faster than default |
| Punjabi (pa) | 170 | 13% faster than default |
| Tamil (ta) | 175 | 17% faster than default |
| Bengali (bn) | 168 | 12% faster than default |
| English (en) | 160 | Baseline |

### Additional Espeak Parameters
```bash
espeak \
  -v<language> \
  -s<speed> \    # Speaking rate in WPM
  -p50 \         # Natural pitch (50 = neutral)
  -a150          # Clear amplitude/volume
```

## Benefits of Natural Speech

### 1. **Improved Comprehension**
- Natural pace matches listener expectations
- Reduces cognitive load for understanding
- Enhances message retention

### 2. **Better User Experience**
- Less robotic and mechanical sounding
- More engaging and pleasant to listen to
- Reduces listener fatigue

### 3. **Cultural Authenticity**
- Respects natural speaking patterns of each language
- Maintains cultural speech characteristics
- Creates more authentic regional experiences

### 4. **Emotional Connection**
- Natural variations convey warmth
- Prosody variations add expressiveness
- Reduces uncanny valley effect

## Technical Details

### Piper TTS Parameters Explained

**Length Scale** (`--length_scale`)
- Range: 0.5 to 2.0 (typical: 0.8 to 1.2)
- Effect: Multiplier for phoneme durations
- Lower = faster speech, Higher = slower speech
- Default: 1.0

**Noise Scale** (`--noise_scale`)
- Range: 0.0 to 1.0 (typical: 0.333 to 0.8)
- Effect: Amount of random variation in voice characteristics
- Lower = more consistent/robotic, Higher = more varied/natural
- Default: 0.667

**Noise W** (`--noise_w`)
- Range: 0.0 to 1.0 (typical: 0.6 to 0.9)
- Effect: Variation in phoneme durations (prosody)
- Lower = more uniform timing, Higher = more natural rhythm
- Default: 0.8

### Performance Impact
- **Minimal**: Natural speech parameters add negligible processing overhead
- **Latency**: Same as default Piper synthesis (~1-2 seconds for typical sentences)
- **Quality**: Significant perceptual improvement with no quality loss

## Testing Natural Speech

### 1. Test Different Languages
```python
# Test Hindi
await tts_service.synthesize("नमस्ते! मैं आपका AI सहायक हूं।", "hi")

# Test Punjabi
await tts_service.synthesize("ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡਾ AI ਸਹਾਇਕ ਹਾਂ।", "pa")

# Test Tamil
await tts_service.synthesize("வணக்கம்! நான் உங்கள் AI உதவியாளர்.", "ta")

# Test Bengali
await tts_service.synthesize("নমস্কার! আমি আপনার AI সহায়ক।", "bn")
```

### 2. Compare with Default
Switch between adjusted and default parameters to hear the difference:
- Default: Sounds mechanical and too slow
- Natural: Sounds conversational and authentic

### 3. User Feedback Metrics
- Comprehension: Is the message clear?
- Naturalness: Does it sound human-like?
- Pace: Is the speed comfortable?
- Engagement: Is it pleasant to listen to?

## Future Enhancements

### 1. Adaptive Rate
- Detect sentence complexity
- Slow down for complex/technical content
- Speed up for simple greetings

### 2. Emotion Parameters
- Add sentiment-aware prosody
- Adjust tone based on message context
- Implement emphasis for important words

### 3. User Preferences
- Allow users to adjust pace preference
- Save personal voice settings
- Provide "slow mode" for better comprehension

### 4. Context-Aware Speech
- Formal vs. casual tone adjustment
- Time-of-day appropriate energy levels
- Conversation history-aware pacing

## Troubleshooting

### Speech Too Fast
Increase `length_scale` values (e.g., 0.95 → 1.0)

### Speech Too Robotic
Increase `noise_scale` and `noise_w` values

### Unnatural Rhythm
Adjust `noise_w` to add more prosody variation

### Volume Issues
For espeak: Adjust `-a` parameter (amplitude)
For Piper: Post-process with audio normalization

## References

### Piper TTS Documentation
- GitHub: https://github.com/rhasspy/piper
- Parameters: https://github.com/rhasspy/piper/blob/master/TRAINING.md

### Speech Naturalness Research
- Prosody in TTS: Duration, pitch, and energy patterns
- Cross-linguistic speaking rates study
- Indian languages phonetic characteristics

### Best Practices
- Test with native speakers
- Iterate based on user feedback
- Balance naturalness with clarity
- Consider regional variations within languages

## Configuration Reference

### Full Configuration Example
```python
voice_config = {
    "hi": {
        "piper": "hi_IN-priyamvada-medium",
        "length_scale": 0.95,    # 5% faster pace
        "noise_scale": 0.667,     # Natural variation
        "noise_w": 0.8,           # Rhythm variation
        "speaking_rate": 0.95     # Overall multiplier
    }
}
```

### Applying Configuration
The parameters are automatically applied in the TTS synthesis pipeline:
1. Language detected/selected
2. Parameters fetched from `voice_config`
3. Piper command constructed with natural speech flags
4. Audio synthesized with optimized settings
5. Audio returned to user

---

**Last Updated**: October 15, 2025
**Version**: 1.0
**Applies To**: Hindi, Punjabi, Tamil, Bengali regional language TTS
