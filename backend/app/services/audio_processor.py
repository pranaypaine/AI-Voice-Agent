import base64
import io
import logging
import numpy as np
import webrtcvad
from typing import Optional, List, Tuple
import librosa
import soundfile as sf
from scipy import signal
from scipy.signal import butter, lfilter, sosfilt
from pydub import AudioSegment
import shutil

# Set ffmpeg path explicitly for pydub
ffmpeg_path = shutil.which("ffmpeg") or "/usr/bin/ffmpeg"
ffprobe_path = shutil.which("ffprobe") or "/usr/bin/ffprobe"

AudioSegment.converter = ffmpeg_path
AudioSegment.ffmpeg = ffmpeg_path 
AudioSegment.ffprobe = ffprobe_path

# Verify paths exist
import os
if not os.path.exists(ffmpeg_path):
    print(f"Warning: FFmpeg not found at {ffmpeg_path}")
if not os.path.exists(ffprobe_path):
    print(f"Warning: FFprobe not found at {ffprobe_path}")

print(f"FFmpeg path: {ffmpeg_path}")
print(f"FFprobe path: {ffprobe_path}")

logger = logging.getLogger(__name__)

class AudioProcessor:
    def __init__(self, config):
        self.config = config
        self.sample_rate = config.audio_config["sample_rate"]
        self.channels = config.audio_config["channels"]
        self.chunk_size = config.audio_config["chunk_size"]
        
        # Initialize VAD
        self.vad = webrtcvad.Vad(config.audio_config["vad_aggressiveness"])
        
        # Audio processing parameters
        self.frame_duration = 30  # ms
        self.frame_size = int(self.sample_rate * self.frame_duration / 1000)
        
        # High-quality processing parameters
        self.high_quality_mode = True  # Enable advanced processing
        self.noise_floor_db = -60  # dB
        self.spectral_gate_threshold = 0.02
        self.pre_emphasis_coef = 0.97
        self.target_lufs = -23.0  # EBU R128 standard
        self.max_peak = -1.0  # dB true peak
        
        # Advanced filters
        self._init_filters()
    
    def _init_filters(self):
        """Initialize high-quality audio filters"""
        try:
            # High-pass filter (remove DC offset and rumble < 80Hz)
            self.hp_sos = signal.butter(
                6, 80.0, btype='highpass', 
                fs=self.sample_rate, output='sos'
            )
            
            # Low-pass filter (anti-aliasing, remove frequencies > 7.5kHz for speech)
            self.lp_sos = signal.butter(
                4, 7500.0, btype='lowpass',
                fs=self.sample_rate, output='sos'
            )
            
            # Notch filter for 50/60Hz hum removal
            self.notch_filters = []
            for freq in [50, 60, 100, 120]:  # Harmonics of power line interference
                q_factor = 30.0
                w0 = freq / (self.sample_rate / 2)
                b_notch, a_notch = signal.iirnotch(w0, q_factor)
                self.notch_filters.append((b_notch, a_notch))
            
            logger.info("High-quality audio filters initialized")
        except Exception as e:
            logger.warning(f"Filter initialization failed: {e}")
            self.hp_sos = None
            self.lp_sos = None
            self.notch_filters = []
    
    async def process_audio_base64(self, audio_base64: str) -> np.ndarray:
        """Process base64 encoded audio data"""
        try:
            # Decode base64 audio
            audio_bytes = base64.b64decode(audio_base64)
            return await self.process_audio(audio_bytes)
        except Exception as e:
            logger.error(f"Error processing base64 audio: {e}")
            raise
    
    async def process_audio(self, audio_data: bytes) -> np.ndarray:
        """Process raw audio bytes"""
        try:
            # Convert bytes to AudioSegment
            audio = AudioSegment.from_file(io.BytesIO(audio_data))
            
            # Convert to mono if needed
            if audio.channels > 1:
                audio = audio.set_channels(1)
            
            # Convert to target sample rate
            if audio.frame_rate != self.sample_rate:
                audio = audio.set_frame_rate(self.sample_rate)
            
            # Convert to numpy array
            audio_array = np.array(audio.get_array_of_samples(), dtype=np.float32)
            
            # Normalize
            audio_array = audio_array / np.max(np.abs(audio_array))
            
            # Apply preprocessing
            processed_audio = self.preprocess_audio(audio_array)
            
            return processed_audio
            
        except Exception as e:
            logger.error(f"Error processing audio: {e}")
            raise
    
    def preprocess_audio(self, audio: np.ndarray) -> np.ndarray:
        """Apply high-quality audio preprocessing pipeline"""
        try:
            input_rms = np.sqrt(np.mean(audio**2))
            logger.debug(f"Processing audio: {len(audio)} samples, input RMS={input_rms:.4f}")
            
            if not self.high_quality_mode:
                # Fast mode: basic processing
                audio = self.remove_dc_offset(audio)
                audio = self.apply_highpass_filter(audio)
                audio = self.reduce_noise_fallback(audio)
                audio = self.normalize_loudness(audio)
                audio = np.clip(audio, -1.0, 1.0)
                return audio
            
            # High-quality mode: full pipeline
            
            # Step 1: Remove DC offset
            audio = self.remove_dc_offset(audio)
            
            # Step 2: Apply high-pass filter (remove rumble)
            audio = self.apply_highpass_filter(audio)
            
            # Step 3: Remove power line hum
            audio = self.remove_power_line_hum(audio)
            
            # Step 4: Detect and repair clipping
            audio = self.repair_clipping(audio)
            
            # Step 5: Advanced noise reduction with spectral gating
            audio = self.reduce_noise_advanced(audio)
            
            # Step 6: Apply pre-emphasis for speech clarity
            audio = self.apply_pre_emphasis(audio)
            
            # Step 7: Dynamic range compression
            audio = self.apply_compression(audio)
            
            # Step 8: Normalize to target loudness (LUFS)
            audio = self.normalize_loudness(audio)
            
            # Step 9: Apply low-pass filter (anti-aliasing)
            audio = self.apply_lowpass_filter(audio)
            
            # Step 10: Final limiting to prevent clipping
            audio = self.apply_limiter(audio)
            
            output_rms = np.sqrt(np.mean(audio**2))
            output_peak = np.max(np.abs(audio))
            logger.debug(f"Processed audio: output RMS={output_rms:.4f}, Peak={output_peak:.4f}")
            
            return audio
            
        except Exception as e:
            logger.error(f"Error in preprocessing: {e}")
            return audio
    
    def remove_dc_offset(self, audio: np.ndarray) -> np.ndarray:
        """Remove DC offset from audio signal"""
        try:
            dc_offset = np.mean(audio)
            return audio - dc_offset
        except Exception as e:
            logger.warning(f"DC offset removal failed: {e}")
            return audio
    
    def remove_power_line_hum(self, audio: np.ndarray) -> np.ndarray:
        """Remove 50/60Hz power line hum and harmonics"""
        try:
            if not self.notch_filters:
                return audio
            
            filtered = audio.copy()
            for b_notch, a_notch in self.notch_filters:
                filtered = signal.lfilter(b_notch, a_notch, filtered)
            
            return filtered
        except Exception as e:
            logger.warning(f"Power line hum removal failed: {e}")
            return audio
    
    def repair_clipping(self, audio: np.ndarray, threshold: float = 0.99) -> np.ndarray:
        """Detect and repair clipped samples using interpolation"""
        try:
            # Find clipped samples
            clipped_mask = np.abs(audio) >= threshold
            
            if not np.any(clipped_mask):
                return audio  # No clipping detected
            
            # Find clipping regions
            clipped_indices = np.where(clipped_mask)[0]
            
            if len(clipped_indices) > len(audio) * 0.1:
                logger.warning("Severe clipping detected (>10% of samples), repair may be limited")
            
            # Interpolate clipped regions
            audio_repaired = audio.copy()
            
            # Group consecutive clipped samples
            i = 0
            while i < len(clipped_indices):
                start = clipped_indices[i]
                end = start
                
                # Find end of clipping region
                while i < len(clipped_indices) - 1 and clipped_indices[i + 1] == clipped_indices[i] + 1:
                    end = clipped_indices[i + 1]
                    i += 1
                
                # Get context for interpolation
                context_size = min(10, start, len(audio) - end - 1)
                
                if context_size > 0:
                    # Use cubic spline interpolation
                    pre_samples = audio[start - context_size:start]
                    post_samples = audio[end + 1:end + 1 + context_size]
                    
                    if len(pre_samples) > 0 and len(post_samples) > 0:
                        # Create interpolation points
                        x_known = np.concatenate([
                            np.arange(-context_size, 0),
                            np.arange(end - start + 1, end - start + 1 + context_size)
                        ])
                        y_known = np.concatenate([pre_samples, post_samples])
                        x_interp = np.arange(0, end - start + 1)
                        
                        # Interpolate
                        y_interp = np.interp(x_interp, x_known, y_known)
                        audio_repaired[start:end + 1] = y_interp
                
                i += 1
            
            return audio_repaired
            
        except Exception as e:
            logger.warning(f"Clipping repair failed: {e}")
            return audio
    
    def reduce_noise_advanced(self, audio: np.ndarray) -> np.ndarray:
        """Advanced noise reduction using spectral gating and Wiener filtering"""
        try:
            # Parameters
            n_fft = 2048
            hop_length = n_fft // 4
            
            # Compute STFT
            stft = librosa.stft(audio, n_fft=n_fft, hop_length=hop_length)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            # Estimate noise profile from quietest frames
            frame_energy = np.sum(magnitude ** 2, axis=0)
            noise_frames_idx = np.argsort(frame_energy)[:max(10, len(frame_energy) // 20)]
            noise_profile = np.median(magnitude[:, noise_frames_idx], axis=1, keepdims=True)
            
            # Spectral gating with smooth transition
            snr = magnitude / (noise_profile + 1e-10)
            
            # Soft gating function (sigmoid-based)
            gate_threshold = 2.0
            gate_slope = 5.0
            gate = 1.0 / (1.0 + np.exp(-gate_slope * (snr - gate_threshold)))
            
            # Apply Wiener-like filtering
            wiener_factor = (magnitude ** 2) / (magnitude ** 2 + noise_profile ** 2 + 1e-10)
            
            # Combine gating and Wiener filtering
            combined_gain = gate * wiener_factor
            
            # Smooth gains over time to avoid musical noise
            combined_gain = signal.medfilt2d(combined_gain, kernel_size=(3, 5))
            
            # Apply gain
            clean_magnitude = magnitude * combined_gain
            
            # Reconstruct signal
            clean_stft = clean_magnitude * np.exp(1j * phase)
            clean_audio = librosa.istft(clean_stft, hop_length=hop_length, length=len(audio))
            
            return clean_audio
            
        except Exception as e:
            logger.warning(f"Advanced noise reduction failed: {e}, using fallback")
            return self.reduce_noise_fallback(audio)
    
    def reduce_noise_fallback(self, audio: np.ndarray) -> np.ndarray:
        """Fallback simple noise reduction"""
        try:
            stft = librosa.stft(audio)
            magnitude = np.abs(stft)
            phase = np.angle(stft)
            
            noise_estimate = np.mean(magnitude[:, :10], axis=1, keepdims=True)
            alpha = 1.5
            beta = 0.01
            
            clean_magnitude = magnitude - alpha * noise_estimate
            clean_magnitude = np.maximum(clean_magnitude, beta * magnitude)
            
            clean_stft = clean_magnitude * np.exp(1j * phase)
            clean_audio = librosa.istft(clean_stft)
            
            return clean_audio
        except Exception as e:
            logger.warning(f"Fallback noise reduction failed: {e}")
            return audio
    
    def apply_pre_emphasis(self, audio: np.ndarray) -> np.ndarray:
        """Apply pre-emphasis filter to boost high frequencies (improves speech clarity)"""
        try:
            # Pre-emphasis: y[n] = x[n] - α * x[n-1]
            emphasized = np.append(audio[0], audio[1:] - self.pre_emphasis_coef * audio[:-1])
            return emphasized
        except Exception as e:
            logger.warning(f"Pre-emphasis failed: {e}")
            return audio
    
    def apply_compression(self, audio: np.ndarray, threshold: float = -20.0, 
                         ratio: float = 4.0, attack: float = 0.005, 
                         release: float = 0.1) -> np.ndarray:
        """Apply dynamic range compression to even out volume levels"""
        try:
            # Convert threshold from dB to linear
            threshold_lin = 10 ** (threshold / 20.0)
            
            # Calculate envelope
            audio_abs = np.abs(audio)
            envelope = audio_abs.copy()
            
            # Attack and release coefficients
            attack_coef = np.exp(-1.0 / (attack * self.sample_rate))
            release_coef = np.exp(-1.0 / (release * self.sample_rate))
            
            # Smooth envelope
            for i in range(1, len(envelope)):
                if envelope[i] > envelope[i - 1]:
                    envelope[i] = attack_coef * envelope[i - 1] + (1 - attack_coef) * envelope[i]
                else:
                    envelope[i] = release_coef * envelope[i - 1] + (1 - release_coef) * envelope[i]
            
            # Calculate gain reduction
            gain = np.ones_like(envelope)
            over_threshold = envelope > threshold_lin
            
            if np.any(over_threshold):
                # Apply compression ratio
                gain[over_threshold] = threshold_lin * (envelope[over_threshold] / threshold_lin) ** (1.0 / ratio - 1.0)
            
            # Apply gain
            compressed = audio * gain
            
            return compressed
            
        except Exception as e:
            logger.warning(f"Compression failed: {e}")
            return audio
    
    def normalize_loudness(self, audio: np.ndarray) -> np.ndarray:
        """Normalize audio to target LUFS (EBU R128 standard)"""
        try:
            # Calculate RMS as proxy for loudness
            rms = np.sqrt(np.mean(audio ** 2))
            
            if rms < 1e-6:
                return audio  # Too quiet, avoid division by zero
            
            # Target RMS from LUFS (approximate conversion)
            # -23 LUFS ≈ 0.1 RMS
            target_rms = 10 ** (self.target_lufs / 20.0) * 0.1
            
            # Calculate gain
            gain = target_rms / rms
            
            # Limit gain to prevent excessive amplification
            gain = min(gain, 10.0)  # Max 20dB boost
            
            normalized = audio * gain
            
            return normalized
            
        except Exception as e:
            logger.warning(f"Loudness normalization failed: {e}")
            return audio
    
    def apply_lowpass_filter(self, audio: np.ndarray) -> np.ndarray:
        """Apply low-pass filter for anti-aliasing"""
        try:
            if self.lp_sos is not None:
                filtered = signal.sosfilt(self.lp_sos, audio)
                return filtered
            return audio
        except Exception as e:
            logger.warning(f"Low-pass filter failed: {e}")
            return audio
    
    def apply_limiter(self, audio: np.ndarray, ceiling: float = -0.1) -> np.ndarray:
        """Apply brick-wall limiter to prevent clipping"""
        try:
            # Convert ceiling from dB to linear
            ceiling_lin = 10 ** (ceiling / 20.0)
            
            # Soft clipping using tanh
            limited = np.tanh(audio / ceiling_lin) * ceiling_lin
            
            # Ensure absolute max is within ceiling
            peak = np.max(np.abs(limited))
            if peak > ceiling_lin:
                limited = limited * (ceiling_lin / peak)
            
            return limited
            
        except Exception as e:
            logger.warning(f"Limiter failed: {e}")
            return np.clip(audio, -1.0, 1.0)
    
    def apply_highpass_filter(self, audio: np.ndarray) -> np.ndarray:
        """Apply high-pass filter to remove low-frequency noise and rumble"""
        try:
            if self.hp_sos is not None:
                filtered = signal.sosfilt(self.hp_sos, audio)
                return filtered
            
            # Fallback
            nyquist = self.sample_rate / 2
            high = 80.0 / nyquist
            b, a = signal.butter(4, high, btype='high')
            filtered_audio = signal.filtfilt(b, a, audio)
            
            return filtered_audio
            
        except Exception as e:
            logger.warning(f"High-pass filter failed: {e}")
            return audio
    
    def detect_voice_activity(self, audio: np.ndarray) -> List[Tuple[int, int]]:
        """Detect voice activity in audio using VAD"""
        try:
            # Convert float audio to 16-bit PCM
            pcm_audio = (audio * 32767).astype(np.int16)
            
            # Frame the audio
            frames = []
            voice_segments = []
            
            for i in range(0, len(pcm_audio) - self.frame_size, self.frame_size):
                frame = pcm_audio[i:i + self.frame_size]
                frames.append(frame)
            
            # Detect voice activity
            voice_frames = []
            for i, frame in enumerate(frames):
                try:
                    is_speech = self.vad.is_speech(frame.tobytes(), self.sample_rate)
                    voice_frames.append(is_speech)
                except:
                    # If VAD fails, assume it's speech
                    voice_frames.append(True)
            
            # Find continuous voice segments
            in_speech = False
            start_frame = 0
            
            for i, is_voice in enumerate(voice_frames):
                if is_voice and not in_speech:
                    # Start of speech
                    start_frame = i
                    in_speech = True
                elif not is_voice and in_speech:
                    # End of speech
                    end_frame = i
                    voice_segments.append((
                        start_frame * self.frame_size,
                        end_frame * self.frame_size
                    ))
                    in_speech = False
            
            # Handle case where speech continues to end
            if in_speech:
                voice_segments.append((
                    start_frame * self.frame_size,
                    len(pcm_audio)
                ))
            
            return voice_segments
            
        except Exception as e:
            logger.error(f"VAD failed: {e}")
            # Return entire audio as one segment if VAD fails
            return [(0, len(audio))]
    
    def extract_voice_segments(self, audio: np.ndarray) -> np.ndarray:
        """Extract only voice segments from audio"""
        try:
            voice_segments = self.detect_voice_activity(audio)
            
            if not voice_segments:
                return audio
            
            # Concatenate voice segments
            voice_audio_segments = []
            for start, end in voice_segments:
                voice_audio_segments.append(audio[start:end])
            
            if voice_audio_segments:
                voice_audio = np.concatenate(voice_audio_segments)
                return voice_audio
            else:
                return audio
                
        except Exception as e:
            logger.error(f"Voice extraction failed: {e}")
            return audio
    
    def split_audio_chunks(self, audio: np.ndarray, chunk_duration: float = 30.0) -> List[np.ndarray]:
        """Split audio into chunks for processing"""
        chunk_samples = int(chunk_duration * self.sample_rate)
        chunks = []
        
        for i in range(0, len(audio), chunk_samples):
            chunk = audio[i:i + chunk_samples]
            if len(chunk) > self.sample_rate:  # Only include chunks > 1 second
                chunks.append(chunk)
        
        return chunks
    
    def audio_to_base64(self, audio: np.ndarray, format: str = "wav") -> str:
        """Convert numpy audio array to base64 string"""
        try:
            # Create in-memory buffer
            buffer = io.BytesIO()
            
            # Write audio to buffer
            sf.write(buffer, audio, self.sample_rate, format=format)
            
            # Get bytes and encode to base64
            audio_bytes = buffer.getvalue()
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
            
            return audio_base64
            
        except Exception as e:
            logger.error(f"Error converting audio to base64: {e}")
            raise
    
    def get_audio_duration(self, audio: np.ndarray) -> float:
        """Get audio duration in seconds"""
        return len(audio) / self.sample_rate
    
    def get_audio_stats(self, audio: np.ndarray) -> dict:
        """Get comprehensive audio statistics and quality metrics"""
        try:
            rms = np.sqrt(np.mean(audio ** 2))
            peak = np.max(np.abs(audio))
            
            # Calculate dynamic range
            if rms > 1e-6:
                dynamic_range_db = 20 * np.log10(peak / rms)
            else:
                dynamic_range_db = 0.0
            
            # Calculate crest factor
            crest_factor = peak / (rms + 1e-10)
            
            # Estimate SNR (signal-to-noise ratio)
            noise_floor = np.percentile(np.abs(audio), 5)
            signal_level = np.percentile(np.abs(audio), 95)
            if noise_floor > 1e-6:
                snr_db = 20 * np.log10(signal_level / noise_floor)
            else:
                snr_db = 100.0
            
            # Detect clipping
            clipping_count = np.sum(np.abs(audio) > 0.99)
            clipping_percent = (clipping_count / len(audio)) * 100
            
            # Calculate zero-crossing rate (indicator of noise/distortion)
            zero_crossings = np.sum(np.abs(np.diff(np.sign(audio)))) / 2
            zcr = zero_crossings / len(audio)
            
            return {
                "duration": self.get_audio_duration(audio),
                "sample_rate": self.sample_rate,
                "channels": 1,
                "samples": len(audio),
                "rms": float(rms),
                "rms_db": float(20 * np.log10(rms + 1e-10)),
                "peak": float(peak),
                "peak_db": float(20 * np.log10(peak + 1e-10)),
                "dynamic_range_db": float(dynamic_range_db),
                "crest_factor": float(crest_factor),
                "snr_db": float(snr_db),
                "clipping_samples": int(clipping_count),
                "clipping_percent": float(clipping_percent),
                "zero_crossing_rate": float(zcr),
                "quality_score": self._calculate_quality_score(snr_db, clipping_percent, dynamic_range_db)
            }
        except Exception as e:
            logger.error(f"Error calculating audio stats: {e}")
            return {
                "duration": self.get_audio_duration(audio),
                "sample_rate": self.sample_rate,
                "channels": 1,
                "samples": len(audio),
                "error": str(e)
            }
    
    def _calculate_quality_score(self, snr_db: float, clipping_percent: float, 
                                 dynamic_range_db: float) -> str:
        """Calculate overall audio quality score"""
        try:
            score = 100.0
            
            # Penalize low SNR
            if snr_db < 20:
                score -= (20 - snr_db) * 2
            
            # Penalize clipping
            score -= clipping_percent * 10
            
            # Penalize low dynamic range
            if dynamic_range_db < 10:
                score -= (10 - dynamic_range_db) * 3
            
            score = max(0, min(100, score))
            
            if score >= 90:
                return "excellent"
            elif score >= 75:
                return "good"
            elif score >= 60:
                return "fair"
            elif score >= 40:
                return "poor"
            else:
                return "very_poor"
        except:
            return "unknown"