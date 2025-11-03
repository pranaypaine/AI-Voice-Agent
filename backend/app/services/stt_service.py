import asyncio
import logging
import os
import numpy as np
from typing import Optional, List
import whisper
from faster_whisper import WhisperModel
import torch
from concurrent.futures import ThreadPoolExecutor
import tempfile
import soundfile as sf

logger = logging.getLogger(__name__)

class STTService:
    def __init__(self, config):
        self.config = config
        self.models = {}
        self.executor = ThreadPoolExecutor(max_workers=2)

        self.device, self.compute_type = self._resolve_device()
        logger.info(f"STT service using device={self.device}, compute_type={self.compute_type}")

        # Initialize models
        self._initialize_models()

    def _resolve_device(self) -> tuple[str, str]:
        preferred = os.getenv("WHISPER_DEVICE", "auto").lower()
        compute_preference = os.getenv("WHISPER_COMPUTE_TYPE")

        if preferred in {"cuda", "gpu"}:
            if torch.cuda.is_available():
                device = "cuda"
            else:
                logger.warning("WHISPER_DEVICE set to GPU but CUDA unavailable; falling back to CPU")
                device = "cpu"
        elif preferred == "cpu":
            device = "cpu"
        else:  # auto
            device = "cuda" if torch.cuda.is_available() else "cpu"

        # Use float32 for CUDA to avoid cuDNN issues with float16
        # faster-whisper can still use GPU efficiently with float32
        if device == "cuda":
            compute_type = compute_preference or "float32"
        else:
            compute_type = compute_preference or "int8"

        return device, compute_type
    
    def _initialize_models(self):
        """Initialize STT models"""
        try:
            # Initialize Faster-Whisper (more efficient)
            self._init_whisper_model()
            
            # Initialize IndicSTT models (placeholder for now)
            self._init_indic_models()
            
            logger.info("STT models initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize STT models: {e}")
    
    def _init_whisper_model(self):
        """Initialize Whisper model"""
        try:
            model_size = "base"  # Can be tiny, base, small, medium, large
            model_dir = self.config.stt_models["whisper"].path
            os.makedirs(model_dir, exist_ok=True)

            try:
                self.models["whisper"] = WhisperModel(
                    model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                    num_workers=2 if self.device == "cuda" else 1,
                    download_root=model_dir
                )

                logger.info(
                    f"Whisper model ({model_size}) loaded on {self.device} "
                    f"with compute_type={self.compute_type}"
                )
            except Exception as e:
                # If CUDA fails (e.g., cuDNN issues), fall back to CPU
                if self.device == "cuda":
                    logger.warning(f"CUDA initialization failed: {e}. Falling back to CPU")
                    self.device = "cpu"
                    self.compute_type = "int8"
                    
                    self.models["whisper"] = WhisperModel(
                        model_size,
                        device="cpu",
                        compute_type="int8",
                        num_workers=1,
                        download_root=model_dir
                    )
                    logger.info(f"Whisper model ({model_size}) loaded on CPU (fallback)")
                else:
                    raise
                    
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            # Final fallback to regular whisper
            try:
                fallback_device = "cpu"  # Always use CPU for final fallback
                self.models["whisper"] = whisper.load_model("base", device=fallback_device)
                self.device = fallback_device
                logger.info("Loaded fallback Whisper model on CPU")
            except Exception as e2:
                logger.error(f"Failed to load fallback Whisper: {e2}")
    
    def _init_indic_models(self):
        """Initialize Indic STT models"""
        # Placeholder for IndicSTT models
        # In practice, you would load pre-trained models from AI4Bharat
        # For now, we'll use Whisper for all languages
        logger.info("Indic STT models placeholder initialized")
    
    async def transcribe(self, audio: np.ndarray, language: str = "auto") -> str:
        """Transcribe audio to text"""
        try:
            # Determine which model to use
            model_type = self.config.get_stt_model(language)
            
            if model_type == "whisper" or model_type not in self.models:
                return await self._transcribe_whisper(audio, language)
            else:
                # Use specific Indic model (placeholder)
                return await self._transcribe_indic(audio, language)
                
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return ""
    
    async def _transcribe_whisper(self, audio: np.ndarray, language: str) -> str:
        """Transcribe using Whisper model"""
        try:
            # Run transcription in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            
            # Create temporary file for audio
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                sf.write(temp_file.name, audio, self.config.audio_config["sample_rate"])
                temp_path = temp_file.name
            
            try:
                # Run transcription in executor
                result = await loop.run_in_executor(
                    self.executor,
                    self._whisper_transcribe_sync,
                    temp_path,
                    language
                )
                
                return result
                
            finally:
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                    
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            return ""
    
    def _whisper_transcribe_sync(self, audio_path: str, language: str) -> str:
        """Synchronous Whisper transcription"""
        try:
            model = self.models.get("whisper")
            if not model:
                return ""
            
            # Set language for transcription
            whisper_lang = self._map_language_to_whisper(language)
            
            if isinstance(model, WhisperModel):
                # Faster-Whisper
                segments, info = model.transcribe(
                    audio_path,
                    language=whisper_lang if whisper_lang != "auto" else None,
                    beam_size=5,
                    word_timestamps=False,
                    vad_filter=True,
                    vad_parameters=dict(
                        min_silence_duration_ms=500
                    )
                )
                
                # Combine segments
                transcript = " ".join([segment.text.strip() for segment in segments])
                
            else:
                # Regular Whisper
                result = model.transcribe(
                    audio_path,
                    language=whisper_lang if whisper_lang != "auto" else None
                )
                transcript = result["text"].strip()
            
            logger.info(f"Transcribed ({language}): {transcript[:100]}...")
            return transcript
            
        except Exception as e:
            logger.error(f"Sync Whisper transcription failed: {e}")
            return ""
    
    def _map_language_to_whisper(self, language: str) -> str:
        """Map our language codes to Whisper language codes"""
        mapping = {
            "hi": "hi",  # Hindi
            "pa": "pa",  # Punjabi
            "ta": "ta",  # Tamil
            "bn": "bn",  # Bengali
            "en": "en",  # English
            "auto": "auto"
        }
        return mapping.get(language, "auto")
    
    async def _transcribe_indic(self, audio: np.ndarray, language: str) -> str:
        """Transcribe using Indic STT models (placeholder)"""
        try:
            # This is a placeholder for IndicSTT implementation
            # In practice, you would:
            # 1. Load the appropriate IndicSTT model for the language
            # 2. Preprocess audio according to model requirements
            # 3. Run inference
            # 4. Post-process results
            
            logger.warning(f"IndicSTT not implemented, falling back to Whisper for {language}")
            return await self._transcribe_whisper(audio, language)
            
        except Exception as e:
            logger.error(f"Indic STT failed: {e}")
            return ""
    
    async def transcribe_streaming(self, audio_chunks: List[np.ndarray], language: str = "auto") -> List[str]:
        """Transcribe streaming audio chunks"""
        try:
            transcripts = []
            
            for chunk in audio_chunks:
                if len(chunk) > self.config.audio_config["sample_rate"]:  # At least 1 second
                    transcript = await self.transcribe(chunk, language)
                    if transcript:
                        transcripts.append(transcript)
            
            return transcripts
            
        except Exception as e:
            logger.error(f"Streaming transcription failed: {e}")
            return []
    
    def get_supported_languages(self) -> List[str]:
        """Get supported languages for STT"""
        return ["hi", "pa", "ta", "bn", "en", "auto"]
    
    def is_model_ready(self, model_type: str = "whisper") -> bool:
        """Check if model is ready"""
        return model_type in self.models and self.models[model_type] is not None
    
    async def warm_up_models(self):
        """Warm up models with dummy audio"""
        try:
            # Create dummy audio (1 second of silence)
            dummy_audio = np.zeros(self.config.audio_config["sample_rate"], dtype=np.float32)
            
            # Warm up Whisper
            await self.transcribe(dummy_audio, "en")
            
            logger.info("STT models warmed up successfully")
            
        except Exception as e:
            logger.error(f"Model warm-up failed: {e}")
    
    def get_model_info(self) -> dict:
        """Get information about loaded models"""
        return {
            "whisper": {
                "loaded": "whisper" in self.models,
                "type": type(self.models.get("whisper", None)).__name__ if "whisper" in self.models else None
            },
            "indic_stt": {
                "loaded": False,  # Placeholder
                "languages": ["hi", "pa", "ta", "bn"]
            },
            "device": "cuda" if torch.cuda.is_available() else "cpu"
        }