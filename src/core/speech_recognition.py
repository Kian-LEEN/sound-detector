"""
Speech Recognition Module for PJAudio
Uses Faster-Whisper for speech-to-text conversion

Optimized for long-running sessions (10+ hours):
- Efficient GPU memory management
- Automatic CUDA cache clearing
- Optimized inference parameters
"""

import numpy as np
from typing import Optional, List
import os
import warnings
import gc
import time

# Suppress warnings
warnings.filterwarnings("ignore")


class SpeechRecognizer:
    """Speech recognition using Faster-Whisper - Optimized for long sessions."""
    
    # Language mapping - use ISO 639-1 codes that Whisper accepts
    LANGUAGE_MAP = {
        "vi": "vi",        # Vietnamese
        "en": "en",        # English  
        "auto": None       # Auto-detect
    }
    
    def __init__(
        self,
        model_size: str = "base",
        use_gpu: bool = True,
        language: str = "vi"
    ):
        """
        Initialize speech recognizer.
        
        Args:
            model_size: Whisper model size (tiny, base, small, medium, large)
            use_gpu: Whether to use GPU acceleration
            language: Language code (vi, en, auto)
        """
        self.model_size = model_size
        self.use_gpu = use_gpu
        self.language = language
        self._model = None
        self._device = "cuda" if use_gpu else "cpu"
        self._compute_type = "float16" if use_gpu else "int8"
        
        # Stats for monitoring
        self._transcriptions_count = 0
        self._last_cache_clear = time.time()
        self._cache_clear_interval = 600  # Clear CUDA cache every 10 minutes
    
    def load_model(self):
        """Load the Whisper model."""
        try:
            from faster_whisper import WhisperModel
            
            print(f"Loading Whisper model: {self.model_size}")
            print(f"Device: {self._device}, Compute type: {self._compute_type}")
            
            # Check CUDA availability
            if self.use_gpu:
                try:
                    import torch
                    if not torch.cuda.is_available():
                        print("CUDA not available, falling back to CPU")
                        self._device = "cpu"
                        self._compute_type = "int8"
                    else:
                        # Log GPU info
                        gpu_name = torch.cuda.get_device_name(0)
                        gpu_memory = torch.cuda.get_device_properties(0).total_memory / 1024**3
                        print(f"GPU: {gpu_name} ({gpu_memory:.1f} GB)")
                except ImportError:
                    print("PyTorch not found, using CPU")
                    self._device = "cpu"
                    self._compute_type = "int8"
            
            # Get model directory
            model_dir = self._get_model_dir()
            
            # Load model with optimized settings
            self._model = WhisperModel(
                self.model_size,
                device=self._device,
                compute_type=self._compute_type,
                download_root=model_dir,
                cpu_threads=4 if self._device == "cpu" else 1,
                num_workers=2  # Parallel processing
            )
            
            print("Model loaded successfully")
            
        except Exception as e:
            raise RuntimeError(f"Failed to load Whisper model: {e}")
    
    def _get_model_dir(self) -> str:
        """Get directory for storing models."""
        app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
        model_dir = os.path.join(app_data, "PJAudio", "models")
        os.makedirs(model_dir, exist_ok=True)
        return model_dir
    
    def _maybe_clear_cache(self):
        """Periodically clear CUDA cache for long sessions."""
        if not self.use_gpu or self._device != "cuda":
            return
            
        current_time = time.time()
        if current_time - self._last_cache_clear > self._cache_clear_interval:
            try:
                import torch
                torch.cuda.empty_cache()
                self._last_cache_clear = current_time
            except Exception:
                pass
    
    def transcribe(self, audio_data: np.ndarray) -> str:
        """
        Transcribe audio data to text.
        
        Args:
            audio_data: Audio data as numpy array (float32, 16kHz)
            
        Returns:
            Transcribed text
        """
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        if len(audio_data) == 0:
            return ""
        
        # Ensure correct format - use contiguous array for efficiency
        if not audio_data.flags['C_CONTIGUOUS']:
            audio_data = np.ascontiguousarray(audio_data, dtype=np.float32)
        else:
            audio_data = audio_data.astype(np.float32)
        
        # Normalize audio
        max_val = np.max(np.abs(audio_data))
        if max_val > 0:
            audio_data = audio_data / max_val
        
        # Check if audio is too quiet (likely silence)
        rms = np.sqrt(np.mean(audio_data ** 2))
        if rms < 0.005:
            return ""
        
        try:
            # Get language setting
            language = self.LANGUAGE_MAP.get(self.language)
            
            # Transcribe with optimized settings
            segments, info = self._model.transcribe(
                audio_data,
                language=language,
                beam_size=3,  # Reduced for speed
                best_of=2,    # Reduced for speed
                temperature=0.0,
                condition_on_previous_text=False,
                no_speech_threshold=0.5,
                log_prob_threshold=-1.0,
                compression_ratio_threshold=2.4,
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=300,
                    speech_pad_ms=200,
                    threshold=0.5
                ),
                without_timestamps=True,
                suppress_blank=True,
            )
            
            # Collect text efficiently
            text_parts = [segment.text.strip() for segment in segments]
            result = " ".join(text_parts).strip()
            
            # Update stats and maybe clear cache
            self._transcriptions_count += 1
            if self._transcriptions_count % 100 == 0:
                self._maybe_clear_cache()
                gc.collect()  # Periodic GC
            
            return result
            
        except Exception as e:
            print(f"Transcription error: {e}")
            return ""
    
    def transcribe_file(self, file_path: str) -> str:
        """
        Transcribe audio from file.
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Transcribed text
        """
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        try:
            language = self.LANGUAGE_MAP.get(self.language)
            
            segments, info = self._model.transcribe(
                file_path,
                language=language,
                beam_size=5,
                vad_filter=True
            )
            
            text_parts = []
            for segment in segments:
                text_parts.append(segment.text.strip())
            
            return " ".join(text_parts).strip()
            
        except Exception as e:
            print(f"Transcription error: {e}")
            return ""
    
    def is_loaded(self) -> bool:
        """Check if model is loaded."""
        return self._model is not None
    
    def unload(self):
        """Unload the model to free memory."""
        if self._model is not None:
            del self._model
            self._model = None
            
            # Force garbage collection
            import gc
            gc.collect()
            
            if self.use_gpu:
                try:
                    import torch
                    torch.cuda.empty_cache()
                except ImportError:
                    pass


class MockSpeechRecognizer(SpeechRecognizer):
    """Mock speech recognizer for testing."""
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._test_responses = [
            "Xin chào",
            "Khánh ơi nghe máy đi",
            "Hôm nay trời đẹp quá",
            "Lê Nam Khánh có nghe không",
        ]
        self._response_index = 0
    
    def load_model(self):
        """Mock model loading."""
        print("Mock model loaded")
        self._model = True
    
    def transcribe(self, audio_data: np.ndarray) -> str:
        """Return test responses."""
        response = self._test_responses[self._response_index]
        self._response_index = (self._response_index + 1) % len(self._test_responses)
        return response
