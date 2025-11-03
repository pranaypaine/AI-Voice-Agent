import os
from typing import Dict, List, Optional
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

class ModelConfig(BaseModel):
    name: str
    path: str
    language_support: List[str]
    enabled: bool = True

class LanguageConfig(BaseModel):
    code: str
    label: str
    native: str
    stt_model: str
    tts_model: str
    llm_prompt_template: str
    greeting_message: str

class Config:
    def __init__(self):
        self.load_config()
    
    def load_config(self):
        # Model paths
        self.model_base_path = os.getenv("MODEL_PATH", "/app/models")
        
        # STT Configuration
        self.stt_models = {
            "whisper": ModelConfig(
                name="whisper-base",
                path=f"{self.model_base_path}/whisper/base",
                language_support=["hi", "pa", "ta", "bn", "en"],
                enabled=True
            ),
            "indic_stt": ModelConfig(
                name="indic-stt",
                path=f"{self.model_base_path}/indic-stt",
                language_support=["hi", "pa", "ta", "bn"],
                enabled=True
            )
        }
        
        # TTS Configuration
        self.tts_models = {
            "piper": ModelConfig(
                name="piper",
                path=f"{self.model_base_path}/piper",
                language_support=["hi", "ta", "en"],
                enabled=True
            ),
            "indic_tts": ModelConfig(
                name="indic-tts",
                path=f"{self.model_base_path}/indic-tts",
                language_support=["hi", "pa", "ta", "bn"],
                enabled=True
            )
        }
        
        # LLM Configuration
        self.llm_config = {
            "ollama_host": os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            "default_model": os.getenv("LLM_MODEL", "llama3.1"),
            "indic_model": os.getenv("INDIC_LLM_MODEL", "indic-llama"),
            "max_tokens": int(os.getenv("MAX_TOKENS", "512")),
            "temperature": float(os.getenv("TEMPERATURE", "0.7"))
        }
        
        # Language Configuration
        self.languages = {
            "hi": LanguageConfig(
                code="hi",
                label="Hindi",
                native="हिन्दी",
                stt_model="whisper",
                tts_model="indic_tts",
                llm_prompt_template="आप एक सहायक AI हैं। कृपया हिंदी में उत्तर दें।",
                greeting_message="नमस्ते! मैं आपका AI सहायक हूं। मैं आपकी कैसे मदद कर सकता हूं?"
            ),
            "pa": LanguageConfig(
                code="pa",
                label="Punjabi", 
                native="ਪੰਜਾਬੀ",
                stt_model="indic_stt",
                tts_model="indic_tts",
                llm_prompt_template="ਤੁਸੀਂ ਇੱਕ ਸਹਾਇਕ AI ਹੋ। ਕਿਰਪਾ ਕਰਕੇ ਪੰਜਾਬੀ ਵਿੱਚ ਜਵਾਬ ਦਿਓ।",
                greeting_message="ਸਤ ਸ੍ਰੀ ਅਕਾਲ! ਮੈਂ ਤੁਹਾਡਾ AI ਸਹਾਇਕ ਹਾਂ। ਮੈਂ ਤੁਹਾਡੀ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?"
            ),
            "ta": LanguageConfig(
                code="ta",
                label="Tamil",
                native="தமிழ்",
                stt_model="whisper",
                tts_model="indic_tts",
                llm_prompt_template="நீங்கள் ஒரு உதவியாளர் AI ஆவீர்கள். தயவுசெய்து தமிழில் பதிலளியுங்கள்.",
                greeting_message="வணக்கம்! நான் உங்கள் AI உதவியாளர். நான் உங்களுக்கு எப்படி உதவ முடியும்?"
            ),
            "bn": LanguageConfig(
                code="bn",
                label="Bengali",
                native="বাংলা",
                stt_model="indic_stt",
                tts_model="indic_tts",
                llm_prompt_template="আপনি একজন সহায়ক AI। দয়া করে বাংলায় উত্তর দিন।",
                greeting_message="নমস্কার! আমি আপনার AI সহায়ক। আমি কিভাবে আপনাকে সাহায্য করতে পারি?"
            ),
            "en": LanguageConfig(
                code="en",
                label="English",
                native="English",
                stt_model="whisper",
                tts_model="piper",
                llm_prompt_template="You are a helpful AI assistant. Please respond in English.",
                greeting_message="Hello! I'm your AI voice assistant. How can I help you today?"
            )
        }
        
        # Audio Configuration
        self.audio_config = {
            "sample_rate": int(os.getenv("SAMPLE_RATE", "16000")),
            "channels": int(os.getenv("CHANNELS", "1")),
            "chunk_size": int(os.getenv("CHUNK_SIZE", "1024")),
            "format": "wav",
            "vad_aggressiveness": int(os.getenv("VAD_AGGRESSIVENESS", "2"))
        }
        
        # API Configuration
        self.api_config = {
            "host": os.getenv("API_HOST", "0.0.0.0"),
            "port": int(os.getenv("API_PORT", "8000")),
            "cors_origins": os.getenv("CORS_ORIGINS", "*").split(","),
            "max_file_size": int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB
        }
    
    def get_stt_model(self, language: str) -> str:
        """Get appropriate STT model for language"""
        if language in self.languages:
            return self.languages[language].stt_model
        return "whisper"  # Default fallback
    
    def get_tts_model(self, language: str) -> str:
        """Get appropriate TTS model for language"""
        if language in self.languages:
            return self.languages[language].tts_model
        return "piper"  # Default fallback
    
    def get_llm_prompt(self, language: str) -> str:
        """Get LLM prompt template for language"""
        if language in self.languages:
            return self.languages[language].llm_prompt_template
        return self.languages["en"].llm_prompt_template
    
    def get_greeting(self, language: str) -> str:
        """Get greeting message for language"""
        if language in self.languages:
            return self.languages[language].greeting_message
        return self.languages["en"].greeting_message
    
    def get_supported_languages(self) -> List[Dict[str, str]]:
        """Get list of supported languages"""
        return [
            {
                "code": lang.code,
                "label": lang.label,
                "native": lang.native
            }
            for lang in self.languages.values()
        ]