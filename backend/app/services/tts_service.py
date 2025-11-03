import asyncio
import base64
import logging
import os
import tempfile
from typing import Dict, List, Optional
import numpy as np
import soundfile as sf
from concurrent.futures import ThreadPoolExecutor
import subprocess
import io

logger = logging.getLogger(__name__)

class TTSService:
    def __init__(self, config):
        self.config = config
        self.models = {}
        self.executor = ThreadPoolExecutor(max_workers=2)
        
        # Voice configurations for different languages
        self.voice_config = {
            "hi": {
                "piper": "hi_IN-priyamvada-medium",
                "indic_tts": "female_hi",
                "fallback": "en_US-amy-medium",
                "length_scale": 0.95,  # Slightly faster for natural Hindi speech
                "noise_scale": 0.667,  # Adds naturalness
                "noise_w": 0.8,  # Phoneme length variation
                "speaking_rate": 0.95  # 5% faster than default
            },
            "pa": {
                "indic_tts": "female_pa",
                "fallback": "hi_IN-priyamvada-medium",
                "length_scale": 0.92,  # Punjabi tends to be spoken slightly faster
                "noise_scale": 0.667,
                "noise_w": 0.8,
                "speaking_rate": 0.92
            },
            "ta": {
                "piper": "en_US-amy-medium", 
                "indic_tts": "female_ta",
                "fallback": "en_US-amy-medium",
                "length_scale": 0.90,  # Tamil is often spoken faster
                "noise_scale": 0.667,
                "noise_w": 0.75,  # More variation for natural flow
                "speaking_rate": 0.90
            },
            "bn": {
                "indic_tts": "female_bn",
                "fallback": "hi_IN-priyamvada-medium",
                "length_scale": 0.93,  # Moderate pace for Bengali
                "noise_scale": 0.667,
                "noise_w": 0.8,
                "speaking_rate": 0.93
            },
            "en": {
                "piper": "en_US-amy-medium",
                "fallback": "en_US-amy-medium",
                "length_scale": 1.0,  # Default pace for English
                "noise_scale": 0.667,
                "noise_w": 0.8,
                "speaking_rate": 1.0
            }
        }
        
        # Initialize TTS engines
        self._initialize_engines()
    
    def _initialize_engines(self):
        """Initialize TTS engines"""
        try:
            self._init_piper()
            self._init_indic_tts()
            
            logger.info("TTS engines initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize TTS engines: {e}")
    
    def _init_piper(self):
        """Initialize Piper TTS"""
        try:
            # Check if piper is available
            result = subprocess.run(["piper", "--help"], capture_output=True, text=True)
            if result.returncode == 0:
                self.models["piper"] = True
                logger.info("Piper TTS initialized")
            else:
                logger.warning("Piper TTS not available")
                
        except Exception as e:
            logger.warning(f"Piper initialization failed: {e}")
            self.models["piper"] = False
    
    def _init_indic_tts(self):
        """Initialize Indic TTS (placeholder)"""
        try:
            # Placeholder for IndicTTS initialization
            # In practice, you would load AI4Bharat's TTS models
            self.models["indic_tts"] = False  # Set to False for now
            logger.info("Indic TTS placeholder initialized")
            
        except Exception as e:
            logger.error(f"Indic TTS initialization failed: {e}")
    
    async def synthesize(self, text: str, language: str = "en", voice: Optional[str] = None) -> str:
        """Synthesize speech from text"""
        try:
            if not text or not text.strip():
                return ""
            
            # Clean text
            cleaned_text = self._clean_text(text, language)
            
            # Select TTS engine
            engine = self._select_engine(language)
            
            # Generate speech
            if engine == "piper":
                audio_data = await self._synthesize_piper(cleaned_text, language, voice)
            elif engine == "indic_tts":
                audio_data = await self._synthesize_indic(cleaned_text, language, voice)
            else:
                # Fallback to simple TTS or return empty
                audio_data = await self._synthesize_fallback(cleaned_text, language)
            
            return audio_data
            
        except Exception as e:
            logger.error(f"TTS synthesis failed: {e}")
            return ""
    
    def _select_engine(self, language: str) -> str:
        """Select appropriate TTS engine for language"""
        tts_model = self.config.get_tts_model(language)
        
        if tts_model == "piper" and self.models.get("piper", False):
            return "piper"
        elif tts_model == "indic_tts" and self.models.get("indic_tts", False):
            return "indic_tts"
        elif self.models.get("piper", False):
            return "piper"  # Fallback to piper if available
        else:
            return "fallback"
    
    def _clean_text(self, text: str, language: str) -> str:
        """Clean text for TTS synthesis"""
        try:
            # Remove extra whitespace
            text = " ".join(text.split())
            
            # Remove special characters that might cause issues
            # Keep language-specific characters
            if language == "hi":
                # Keep Devanagari characters
                pass
            elif language == "ta":
                # Keep Tamil characters
                pass
            elif language == "bn":
                # Keep Bengali characters
                pass
            elif language == "pa":
                # Keep Gurmukhi characters
                pass
            
            # Limit text length for TTS (most engines have limits)
            max_length = 500
            if len(text) > max_length:
                text = text[:max_length] + "..."
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Text cleaning failed: {e}")
            return text
    
    async def _synthesize_piper(self, text: str, language: str, voice: Optional[str] = None) -> str:
        """Synthesize using Piper TTS"""
        try:
            # Get voice configuration
            voice_name = voice or self._get_voice_name("piper", language)
            
            # Run Piper synthesis in thread pool
            loop = asyncio.get_event_loop()
            audio_data = await loop.run_in_executor(
                self.executor,
                self._piper_synthesize_sync,
                text,
                voice_name,
                language  # Pass language for natural speech parameters
            )
            
            return audio_data
            
        except Exception as e:
            logger.error(f"Piper synthesis failed: {e}")
            return ""
    
    def _piper_synthesize_sync(self, text: str, voice_name: str, language: str = "en") -> str:
        """Synchronous Piper synthesis"""
        try:
            # Create temporary files
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as text_file:
                text_file.write(text)
                text_path = text_file.name
            
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as audio_file:
                audio_path = audio_file.name
            
            try:
                # Find voice model path
                voice_model_path = self._find_piper_model(voice_name)

                if not voice_model_path:
                    logger.error(f"Piper model not found: {voice_name}")
                    return ""

                voice_config_path = self._find_piper_config(voice_name)

                # Get language-specific parameters for natural speech
                lang_config = self.voice_config.get(language, {})
                length_scale = lang_config.get("length_scale", 1.0)
                noise_scale = lang_config.get("noise_scale", 0.667)
                noise_w = lang_config.get("noise_w", 0.8)

                # Run piper command with natural speech parameters
                cmd = [
                    "piper",
                    "--model", voice_model_path,
                    "--output_file", audio_path,
                    "--length_scale", str(length_scale),  # Controls speaking pace
                    "--noise_scale", str(noise_scale),    # Adds voice variation
                    "--noise_w", str(noise_w)             # Phoneme duration variation
                ]

                if voice_config_path:
                    cmd.extend(["--config", voice_config_path])
                
                result = subprocess.run(
                    cmd,
                    input=text,
                    text=True,
                    capture_output=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    # Read generated audio file
                    with open(audio_path, 'rb') as f:
                        audio_bytes = f.read()
                    
                    # Convert to base64
                    audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
                    return audio_base64
                else:
                    logger.error(f"Piper command failed: {result.stderr}")
                    return ""
                    
            finally:
                # Clean up temporary files
                for path in [text_path, audio_path]:
                    if os.path.exists(path):
                        os.unlink(path)
                        
        except Exception as e:
            logger.error(f"Piper sync synthesis failed: {e}")
            return ""
    
    def _find_piper_model(self, voice_name: str) -> Optional[str]:
        """Find Piper model file"""
        try:
            model_paths = []

            # Prefer configured model directory
            model_base = self.config.tts_models["piper"].path if hasattr(self.config, "tts_models") else None
            if model_base:
                model_paths.extend([
                    os.path.join(model_base, f"{voice_name}.onnx"),
                    os.path.join(model_base, voice_name, f"{voice_name}.onnx")
                ])

            # Common fallback locations
            model_paths.extend([
                f"/app/models/piper/{voice_name}.onnx",
                f"./models/piper/{voice_name}.onnx",
                f"/usr/share/piper-voices/{voice_name}.onnx"
            ])

            for path in model_paths:
                if path and os.path.exists(path):
                    return path

            logger.warning(f"Piper model not found: {voice_name}")
            return None

        except Exception as e:
            logger.error(f"Model search failed: {e}")
            return None

    def _find_piper_config(self, voice_name: str) -> Optional[str]:
        """Find accompanying Piper model config file"""
        try:
            config_paths = []

            model_base = self.config.tts_models["piper"].path if hasattr(self.config, "tts_models") else None
            if model_base:
                config_paths.extend([
                    os.path.join(model_base, f"{voice_name}.onnx.json"),
                    os.path.join(model_base, voice_name, f"{voice_name}.onnx.json")
                ])

            config_paths.extend([
                f"/app/models/piper/{voice_name}.onnx.json",
                f"./models/piper/{voice_name}.onnx.json",
                f"/usr/share/piper-voices/{voice_name}.onnx.json"
            ])

            for path in config_paths:
                if path and os.path.exists(path):
                    return path

            return None

        except Exception as e:
            logger.error(f"Config search failed: {e}")
            return None
    
    async def _synthesize_indic(self, text: str, language: str, voice: Optional[str] = None) -> str:
        """Synthesize using Indic TTS (placeholder)"""
        try:
            # This is a placeholder for IndicTTS implementation
            # In practice, you would:
            # 1. Load the appropriate IndicTTS model
            # 2. Preprocess text according to language requirements
            # 3. Run inference
            # 4. Post-process audio output
            
            logger.warning(f"IndicTTS not implemented, falling back to Piper for {language}")
            return await self._synthesize_piper(text, language, voice)
            
        except Exception as e:
            logger.error(f"Indic TTS failed: {e}")
            return ""
    
    async def _synthesize_fallback(self, text: str, language: str) -> str:
        """Fallback TTS synthesis"""
        try:
            # Simple fallback - could use espeak or similar
            logger.info("Using fallback TTS")
            
            # Try espeak as fallback
            if await self._check_espeak_available():
                return await self._synthesize_espeak(text, language)
            
            # If no TTS available, return empty
            return ""
            
        except Exception as e:
            logger.error(f"Fallback TTS failed: {e}")
            return ""
    
    async def _check_espeak_available(self) -> bool:
        """Check if espeak is available"""
        try:
            result = subprocess.run(["espeak", "--version"], capture_output=True)
            return result.returncode == 0
        except:
            return False
    
    async def _synthesize_espeak(self, text: str, language: str) -> str:
        """Synthesize using espeak (fallback)"""
        try:
            # Map languages to espeak codes
            espeak_langs = {
                "hi": "hi",
                "pa": "pa",
                "ta": "ta",
                "bn": "bn",
                "en": "en"
            }
            
            # Language-specific speaking rates (words per minute)
            # Indian languages naturally spoken faster than default
            espeak_speeds = {
                "hi": 165,  # 10% faster - Hindi natural pace
                "pa": 170,  # 13% faster - Punjabi tends faster
                "ta": 175,  # 17% faster - Tamil is generally quick
                "bn": 168,  # 12% faster - Bengali moderate-fast
                "en": 160   # Standard English pace
            }
            
            espeak_lang = espeak_langs.get(language, "en")
            espeak_speed = espeak_speeds.get(language, 160)
            
            # Create temporary audio file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as audio_file:
                audio_path = audio_file.name
            
            try:
                # Run espeak with natural pace
                cmd = [
                    "espeak",
                    f"-v{espeak_lang}",
                    f"-s{espeak_speed}",  # Natural speaking rate
                    "-p50",  # Pitch (50 = natural)
                    "-a150",  # Amplitude/volume
                    "-w", audio_path,  # Output to file
                    text
                ]
                
                result = subprocess.run(cmd, capture_output=True, timeout=15)
                
                if result.returncode == 0:
                    with open(audio_path, 'rb') as f:
                        audio_bytes = f.read()
                    
                    audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
                    return audio_base64
                else:
                    return ""
                    
            finally:
                if os.path.exists(audio_path):
                    os.unlink(audio_path)
                    
        except Exception as e:
            logger.error(f"Espeak synthesis failed: {e}")
            return ""
    
    def _get_voice_name(self, engine: str, language: str) -> str:
        """Get voice name for engine and language"""
        if language in self.voice_config:
            lang_config = self.voice_config[language]
            if engine in lang_config:
                return lang_config[engine]
            else:
                return lang_config.get("fallback", "en_US-amy-medium")
        
        return "en_US-amy-medium"  # Default fallback
    
    def get_available_voices(self) -> Dict[str, List[str]]:
        """Get available voices for each language"""
        voices = {}
        
        for lang, config in self.voice_config.items():
            lang_voices = []
            
            for engine, voice in config.items():
                if engine != "fallback":
                    if engine == "piper" and self.models.get("piper", False):
                        lang_voices.append(f"{engine}:{voice}")
                    elif engine == "indic_tts" and self.models.get("indic_tts", False):
                        lang_voices.append(f"{engine}:{voice}")
            
            if lang_voices:
                voices[lang] = lang_voices
        
        return voices
    
    def get_supported_languages(self) -> List[str]:
        """Get supported languages for TTS"""
        return list(self.voice_config.keys())
    
    async def test_synthesis(self, language: str = "en") -> bool:
        """Test TTS synthesis for a language"""
        try:
            test_texts = {
                "hi": "नमस्ते, मैं एक आवाज़ सहायक हूँ।",
                "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ, ਮੈਂ ਇੱਕ ਆਵਾਜ਼ ਸਹਾਇਕ ਹਾਂ।",
                "ta": "வணக்கம், நான் ஒரு குரல் உதவியாளர்.",
                "bn": "নমস্কার, আমি একটি ভয়েস সহায়ক।",
                "en": "Hello, I am a voice assistant."
            }
            
            test_text = test_texts.get(language, test_texts["en"])
            result = await self.synthesize(test_text, language)
            
            return len(result) > 0
            
        except Exception as e:
            logger.error(f"TTS test failed for {language}: {e}")
            return False
    
    def get_engine_info(self) -> Dict:
        """Get TTS engine information"""
        return {
            "engines": {
                "piper": {
                    "available": self.models.get("piper", False),
                    "languages": ["hi", "ta", "en"]
                },
                "indic_tts": {
                    "available": self.models.get("indic_tts", False),
                    "languages": ["hi", "pa", "ta", "bn"]
                }
            },
            "voices": self.get_available_voices(),
            "supported_languages": self.get_supported_languages()
        }