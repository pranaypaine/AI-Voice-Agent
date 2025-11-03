# Open-Source AI Voice Agent — Implementation Document (with Indian Language Support)

**Purpose:** A complete, step-by-step implementation guide other AIs or engineers can follow to build a fully open-source AI voice agent (listen → think → talk) with multilingual and regional Indian language support (Hindi, Punjabi, Tamil, Bengali) and a web UI.

**Scope:** Local-first, privacy-respecting architecture using open-source components for Speech-to-Text (STT), Language Model (LLM), Text-to-Speech (TTS), optional memory, and a React web UI. Includes infra, APIs, Docker, CI/CD, testing, and deployment guidance. Extended for multilingual speech/text workflows.

---

## 1. System Overview

### 1.1 Goals
- Real-time or near-real-time voice interaction (streaming where possible).
- Fully open-source stack (no closed-source models or cloud-only services required).
- Modular components supporting **Indian languages: Hindi, Punjabi, Tamil, Bengali**.
- Web UI for microphone input and audio output, plus an admin interface.
- Local-first with optional server for heavy models, scaling via containers.

### 1.2 High-level architecture
```
[Browser Web UI]
    ↕ WebRTC / WebSocket
[Backend (FastAPI)]
    ↕ gRPC/HTTP
[Audio Processor: VAD, Preproc]
    ↕
[STT (whisper.cpp / Vosk / IndicSTT)]
    ↕ text
[LLM (Ollama / Mistral / Indic-LLaMA / Gemma)]
    ↕ text
[TTS (piper / Indic-TTS / Coqui TTS)]
    ↕ audio
[Audio Out → Browser]
```

---

## 2. Multilingual Component Choices

### 🗣️ Speech-to-Text (STT)
| Option | Supports | Notes |
|--------|-----------|-------|
| **Whisper.cpp / Faster-Whisper** | Hindi, Bengali, Tamil, Punjabi (multilingual) | High accuracy, works offline |
| **Vosk** | Many Indian languages | Lightweight and CPU friendly |
| **IndicSTT (AI4Bharat)** | 12+ Indian languages | Deep learning models optimized for Indian speech |

> **Recommended combo:** Use Whisper for general-purpose; switch to IndicSTT for low-resource settings.

Example config:
```json
"stt": {
  "engine": "whisper",
  "language": "hi"  // hi (Hindi), pa (Punjabi), ta (Tamil), bn (Bengali)
}
```

### 🧠 LLM (Reasoning Engine)
| Model | Language Coverage | Description |
|--------|--------------------|--------------|
| **LLaMA 3 / Mistral** | Multilingual | Base reasoning model |
| **Indic-LLaMA / Indic-Gemma** | Hindi, Bengali, Tamil, Punjabi, and others | Fine-tuned for Indian languages |

> Use Ollama or `text-generation-webui` to host these locally.

### 🗨️ Text-to-Speech (TTS)
| Option | Supports | Notes |
|--------|-----------|-------|
| **Piper** | Hindi, Tamil | Fast and offline |
| **Indic-TTS** | Hindi, Bengali, Tamil, Telugu, others | High-quality voices from IIT Madras / AI4Bharat |
| **Coqui TTS** | All Indian languages (via multilingual model) | GPU preferred |

Example config:
```json
"tts": {
  "engine": "indic-tts",
  "voice": "female_hi",
  "speed": 1.0
}
```

---

## 3. Dataflow Adjustments for Multilingual Support
1. **User selects or auto-detects language** in the UI.
2. Browser sends language code (e.g., "hi-IN") with audio chunks.
3. Backend routes audio to the corresponding STT model.
4. Transcript text processed through multilingual LLM (auto-detect or configured language).
5. Response text sent to TTS engine supporting the same language.
6. Audio streamed back to client for playback.

---

## 4. UI Enhancements for Language Support
- Add a **language selector dropdown** (Hindi, Punjabi, Tamil, Bengali, English).
- Show detected language dynamically if auto-detect enabled.
- Allow switching language mid-session.
- Display transcripts and translations (optional bilingual display).

Example UI JSON config:
```json
{
  "languages": [
    {"code": "hi", "label": "Hindi"},
    {"code": "pa", "label": "Punjabi"},
    {"code": "ta", "label": "Tamil"},
    {"code": "bn", "label": "Bengali"},
    {"code": "en", "label": "English"}
  ]
}
```

---

## 5. Backend Enhancements

### 5.1 STT Routing
```python
def transcribe_audio(audio, lang_code):
    if lang_code in ["hi", "bn", "pa", "ta"]:
        model = IndicSTT(lang=lang_code)
    else:
        model = WhisperModel("base")
    return model.transcribe(audio)
```

### 5.2 LLM Language Control
Use the language tag in the system prompt:
```
SYSTEM: You are a multilingual assistant. Respond in the same language as user input ({lang_code}).
```

### 5.3 TTS Routing
```python
def synthesize_text(text, lang_code):
    if lang_code in ["hi", "bn", "pa", "ta"]:
        engine = IndicTTS(lang=lang_code)
    else:
        engine = PiperTTS(lang="en")
    return engine.speak(text)
```

---

## 6. Testing Multilingual Pipelines
- Use sample datasets from AI4Bharat for each language.
- Test accuracy of STT → LLM → TTS loop per language.
- Ensure low latency under 1s per turn for Hindi (baseline metric).

---

## 7. Deployment Notes
- Preload or lazy-load models by language.
- Cache last used model per session to reduce switching overhead.
- Consider separate containers for each language model when scaling.

---

## 8. Example User Flow
1. User opens UI and selects **Hindi**.
2. Speaks → Audio captured and sent with lang code “hi-IN”.
3. Whisper/IndicSTT transcribes Hindi speech.
4. Indic-LLaMA generates Hindi response text.
5. Indic-TTS generates Hindi voice output.
6. Browser plays Hindi audio.

---

## 9. Supported Language Codes
| Language | Code | STT Engine | TTS Engine | LLM |
|-----------|------|-------------|-------------|------|
| Hindi | hi | Whisper / IndicSTT | Piper / Indic-TTS | Indic-LLaMA |
| Punjabi | pa | IndicSTT | Indic-TTS | Indic-LLaMA |
| Tamil | ta | Whisper / IndicSTT | Piper / Indic-TTS | Indic-LLaMA |
| Bengali | bn | Whisper / IndicSTT | Indic-TTS | Indic-LLaMA |

---

## 10. Future Expansion
- Add Gujarati, Marathi, Telugu using AI4Bharat and IndicNLP resources.
- Integrate translation layer (e.g., `nllb-200`) for multilingual conversations.
- Fine-tune voice models for natural prosody in Indian accents.

---

*This updated implementation document adds complete multilingual and Indian regional language support to the AI voice agent architecture.*

