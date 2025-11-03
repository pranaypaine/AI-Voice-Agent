import logging
import numpy as np
import os
from typing import Optional, Dict, List
from langdetect import detect, detect_langs
import librosa
import torch
from transformers import WhisperProcessor, WhisperForConditionalGeneration

# Set environment variables to reduce warnings
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
# Suppress ONNX Runtime warnings
os.environ["OMP_NUM_THREADS"] = "1"
os.environ.setdefault("ORT_LOG_SEVERITY_LEVEL", "3")

logger = logging.getLogger(__name__)

class LanguageDetector:
    def __init__(self, config):
        self.config = config
        self.supported_languages = ["hi", "pa", "ta", "bn", "en"]
        self.device = self._resolve_device()
        
        # Language mapping for langdetect to our codes
        self.lang_mapping = {
            "hi": "hi",  # Hindi
            "pa": "pa",  # Punjabi  
            "ta": "ta",  # Tamil
            "bn": "bn",  # Bengali
            "en": "en",  # English
            "ur": "hi",  # Urdu -> Hindi (similar)
            "ne": "hi",  # Nepali -> Hindi (similar script)
        }
        
        # Audio-based language detection using Whisper
        self.audio_detector = None
        self._load_audio_detector()

    def _resolve_device(self) -> str:
        preferred = os.getenv("LANG_DETECT_DEVICE", os.getenv("WHISPER_DEVICE", "auto")).lower()

        # Default to CPU for language detector to avoid cuDNN/dtype issues
        # Language detection is fast enough on CPU
        if preferred in {"cuda", "gpu"}:
            if torch.cuda.is_available():
                logger.info("Language detector: GPU requested, using CUDA with float32")
                return "cuda"
            logger.warning("Language detector requested GPU but CUDA unavailable; defaulting to CPU")
        elif preferred == "cpu":
            return "cpu"

        # Auto mode: prefer CPU for stability
        return "cpu"
    
    def _load_audio_detector(self):
        """Load audio-based language detection model"""
        try:
            # Use small whisper model for language detection
            model_name = "openai/whisper-small"
            self.audio_processor = WhisperProcessor.from_pretrained(model_name)
            
            # Always use float32 to avoid dtype mismatches
            # float16 requires cuDNN which may not be available
            self.audio_model = WhisperForConditionalGeneration.from_pretrained(
                model_name,
                torch_dtype=torch.float32,
                low_cpu_mem_usage=True
            )
            self.audio_model = self.audio_model.to(self.device)
            
            # Set to evaluation mode
            self.audio_model.eval()
            
            logger.info(f"Audio language detector loaded successfully on {self.device} with float32")
        except Exception as e:
            logger.warning(f"Failed to load audio language detector: {e}")
            self.audio_detector = None
    
    async def detect_text_language(self, text: str) -> str:
        """Detect language from text"""
        try:
            if not text or len(text.strip()) < 3:
                return "en"  # Default to English for short text
            
            # Use langdetect for text-based detection
            detected = detect(text)
            
            # Map to our supported languages
            if detected in self.lang_mapping:
                mapped_lang = self.lang_mapping[detected]
                if mapped_lang in self.supported_languages:
                    logger.info(f"Detected text language: {detected} -> {mapped_lang}")
                    return mapped_lang
            
            # Fallback: Check if text contains specific script characters
            script_lang = self._detect_by_script(text)
            if script_lang:
                return script_lang
            
            # Default to English
            return "en"
            
        except Exception as e:
            logger.error(f"Text language detection failed: {e}")
            return "en"
    
    async def detect_language(self, audio: np.ndarray) -> str:
        """Detect language from audio"""
        try:
            # First try audio-based detection if available
            if self.audio_model is not None:
                audio_lang = await self._detect_audio_language(audio)
                if audio_lang:
                    return audio_lang
            
            # Fallback: Use simple heuristics based on audio characteristics
            return await self._detect_audio_heuristics(audio)
            
        except Exception as e:
            logger.error(f"Audio language detection failed: {e}")
            return "en"
    
    async def _detect_audio_language(self, audio: np.ndarray) -> Optional[str]:
        """Detect language using Whisper model"""
        try:
            # Ensure audio is the right length (30 seconds max for Whisper)
            max_length = 30 * self.config.audio_config["sample_rate"]
            if len(audio) > max_length:
                audio = audio[:max_length]
            
            # Prepare audio for Whisper
            inputs = self.audio_processor(
                audio, 
                sampling_rate=self.config.audio_config["sample_rate"], 
                return_tensors="pt"
            )
            
            # Move inputs to CPU to match model device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}
            
            # Generate with language detection
            with torch.no_grad():
                # Force language detection by generating a small amount of text
                generated_ids = self.audio_model.generate(
                    inputs["input_features"],
                    max_length=10,
                    task="transcribe",
                    language=None,  # Auto-detect language
                    return_dict_in_generate=True,
                    pad_token_id=self.audio_processor.tokenizer.eos_token_id,
                    attention_mask=torch.ones(
                        inputs["input_features"].shape[:2],
                        dtype=torch.long,
                        device=self.device
                    )
                )
            
            # Decode to get the language token
            generated_text = self.audio_processor.batch_decode(
                generated_ids.sequences, 
                skip_special_tokens=False
            )[0]
            
            # Extract language from special tokens
            # Whisper uses language tokens like <|hi|>, <|en|>, etc.
            detected_lang = self._extract_whisper_language(generated_text)
            
            if detected_lang and detected_lang in self.supported_languages:
                logger.info(f"Audio language detected: {detected_lang}")
                return detected_lang
            
            return None
            
        except Exception as e:
            logger.error(f"Whisper language detection failed: {e}")
            return None
    
    def _extract_whisper_language(self, generated_text: str) -> Optional[str]:
        """Extract language code from Whisper generated text"""
        try:
            # Look for language tokens in the format <|lang|>
            import re
            lang_pattern = r'<\|(\w{2})\|>'
            matches = re.findall(lang_pattern, generated_text)
            
            if matches:
                return matches[0]
            
            return None
            
        except Exception:
            return None
    
    async def _detect_audio_heuristics(self, audio: np.ndarray) -> str:
        """Simple heuristic-based audio language detection"""
        try:
            # Extract audio features
            features = self._extract_audio_features(audio)
            
            # Simple classification based on spectral characteristics
            # This is a placeholder - in practice, you'd use a trained model
            
            # For now, return English as default
            return "en"
            
        except Exception as e:
            logger.error(f"Heuristic audio detection failed: {e}")
            return "en"
    
    def _extract_audio_features(self, audio: np.ndarray) -> Dict:
        """Extract audio features for language detection"""
        try:
            # Extract MFCC features
            mfccs = librosa.feature.mfcc(
                y=audio, 
                sr=self.config.audio_config["sample_rate"], 
                n_mfcc=13
            )
            
            # Extract other features
            spectral_centroids = librosa.feature.spectral_centroid(
                y=audio, 
                sr=self.config.audio_config["sample_rate"]
            )
            
            zero_crossing_rate = librosa.feature.zero_crossing_rate(audio)
            
            return {
                "mfcc_mean": np.mean(mfccs, axis=1),
                "mfcc_std": np.std(mfccs, axis=1),
                "spectral_centroid_mean": np.mean(spectral_centroids),
                "zcr_mean": np.mean(zero_crossing_rate)
            }
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return {}
    
    def _detect_by_script(self, text: str) -> Optional[str]:
        """Detect language by script/character analysis"""
        try:
            # Count characters from different scripts
            script_counts = {
                "hi": 0,  # Devanagari
                "ta": 0,  # Tamil
                "bn": 0,  # Bengali
                "pa": 0,  # Gurmukhi
                "en": 0   # Latin
            }
            
            for char in text:
                unicode_val = ord(char)
                
                # Devanagari (Hindi)
                if 0x0900 <= unicode_val <= 0x097F:
                    script_counts["hi"] += 1
                # Tamil
                elif 0x0B80 <= unicode_val <= 0x0BFF:
                    script_counts["ta"] += 1
                # Bengali
                elif 0x0980 <= unicode_val <= 0x09FF:
                    script_counts["bn"] += 1
                # Gurmukhi (Punjabi)
                elif 0x0A00 <= unicode_val <= 0x0A7F:
                    script_counts["pa"] += 1
                # Latin (English)
                elif 0x0020 <= unicode_val <= 0x007F:
                    if char.isalpha():
                        script_counts["en"] += 1
            
            # Find the script with highest count
            if max(script_counts.values()) > 0:
                detected_script = max(script_counts, key=script_counts.get)
                if script_counts[detected_script] > len(text) * 0.3:  # At least 30% of characters
                    return detected_script
            
            return None
            
        except Exception as e:
            logger.error(f"Script detection failed: {e}")
            return None
    
    def get_language_confidence(self, text: str) -> Dict[str, float]:
        """Get confidence scores for different languages"""
        try:
            if not text or len(text.strip()) < 3:
                return {"en": 1.0}
            
            # Get probability distribution from langdetect
            lang_probs = detect_langs(text)
            
            # Convert to our format
            confidence_scores = {}
            for lang_prob in lang_probs:
                lang_code = lang_prob.lang
                if lang_code in self.lang_mapping:
                    mapped_lang = self.lang_mapping[lang_code]
                    if mapped_lang in self.supported_languages:
                        confidence_scores[mapped_lang] = lang_prob.prob
            
            # Add script-based confidence
            script_lang = self._detect_by_script(text)
            if script_lang and script_lang not in confidence_scores:
                confidence_scores[script_lang] = 0.8
            
            # Ensure we have at least English
            if not confidence_scores:
                confidence_scores["en"] = 1.0
            
            return confidence_scores
            
        except Exception as e:
            logger.error(f"Language confidence calculation failed: {e}")
            return {"en": 1.0}
    
    def is_language_supported(self, language: str) -> bool:
        """Check if language is supported"""
        return language in self.supported_languages
    
    def get_supported_languages(self) -> List[str]:
        """Get list of supported language codes"""
        return self.supported_languages.copy()