"""
Audio Capture Module for PJAudio
Captures system audio using WASAPI loopback on Windows

Optimized for long-running sessions (10+ hours):
- Memory-efficient buffer management
- Automatic resource cleanup
- Robust error recovery
"""

import numpy as np
import threading
import queue
from typing import Optional
import time
import gc


class AudioCapture:
    """Capture system audio using WASAPI loopback - Optimized for long sessions."""
    
    # Constants for memory management
    MAX_BUFFER_SIZE = 16000 * 30  # Max 30 seconds of audio in buffer
    QUEUE_TIMEOUT = 2.0
    
    def __init__(self, sample_rate: int = 16000, chunk_duration: float = 2.0):
        """
        Initialize audio capture.
        
        Args:
            sample_rate: Target sample rate (default 16000 for Whisper)
            chunk_duration: Duration of each audio chunk in seconds
        """
        self.sample_rate = sample_rate
        self.chunk_duration = chunk_duration
        self.chunk_samples = int(sample_rate * chunk_duration)
        
        self._stream = None
        self._audio_queue = queue.Queue(maxsize=5)  # Smaller queue = less memory
        self._buffer = np.array([], dtype=np.float32)
        self._running = False
        self._lock = threading.Lock()
        
        self._pyaudio = None
        self._device_index = None
        self._device_sample_rate = 48000
        
        # Stats for monitoring
        self._chunks_processed = 0
        self._last_gc_time = time.time()
        self._gc_interval = 300  # GC every 5 minutes
    
    def _find_loopback_device(self):
        """Find WASAPI loopback device."""
        try:
            import pyaudiowpatch as pyaudio
            self._pyaudio = pyaudio.PyAudio()
            
            # Find WASAPI loopback device
            wasapi_info = self._pyaudio.get_host_api_info_by_type(pyaudio.paWASAPI)
            
            # Get default speakers
            default_speakers = self._pyaudio.get_device_info_by_index(
                wasapi_info["defaultOutputDevice"]
            )
            
            # Find loopback device for default speakers
            for i in range(self._pyaudio.get_device_count()):
                device = self._pyaudio.get_device_info_by_index(i)
                if (device.get("isLoopbackDevice", False) and 
                    default_speakers["name"] in device["name"]):
                    self._device_index = i
                    return device
            
            # Fallback: find any loopback device
            for i in range(self._pyaudio.get_device_count()):
                device = self._pyaudio.get_device_info_by_index(i)
                if device.get("isLoopbackDevice", False):
                    self._device_index = i
                    return device
            
            raise RuntimeError("Không tìm thấy thiết bị loopback WASAPI")
            
        except Exception as e:
            raise RuntimeError(f"Lỗi khởi tạo audio: {e}")
    
    def _audio_callback(self, in_data, frame_count, time_info, status):
        """Callback for audio stream - optimized for memory."""
        import pyaudiowpatch as pyaudio
        
        if not self._running:
            return (None, pyaudio.paComplete)
        
        try:
            # Convert bytes to numpy array
            audio_data = np.frombuffer(in_data, dtype=np.float32)
            
            # If stereo, convert to mono efficiently
            if len(audio_data) > frame_count:
                audio_data = audio_data.reshape(-1, 2).mean(axis=1).astype(np.float32)
            
            # Resample if needed
            if self._device_sample_rate != self.sample_rate:
                # Use simple decimation for speed (48000/16000 = 3)
                ratio = self._device_sample_rate / self.sample_rate
                if ratio == 3.0:
                    # Fast path: simple decimation
                    audio_data = audio_data[::3].copy()
                else:
                    # Slower path: scipy resample
                    import scipy.signal as signal
                    new_length = int(len(audio_data) / ratio)
                    audio_data = signal.resample(audio_data, new_length).astype(np.float32)
            
            with self._lock:
                # Append to buffer
                self._buffer = np.concatenate([self._buffer, audio_data])
                
                # Prevent buffer overflow
                if len(self._buffer) > self.MAX_BUFFER_SIZE:
                    self._buffer = self._buffer[-self.MAX_BUFFER_SIZE:]
                
                # Extract chunks
                while len(self._buffer) >= self.chunk_samples:
                    chunk = self._buffer[:self.chunk_samples].copy()
                    self._buffer = self._buffer[self.chunk_samples:]
                    
                    # Try to add to queue
                    try:
                        self._audio_queue.put_nowait(chunk)
                    except queue.Full:
                        # Drop oldest, add new
                        try:
                            self._audio_queue.get_nowait()
                        except queue.Empty:
                            pass
                        try:
                            self._audio_queue.put_nowait(chunk)
                        except queue.Full:
                            pass
            
            # Periodic garbage collection for long sessions
            self._chunks_processed += 1
            current_time = time.time()
            if current_time - self._last_gc_time > self._gc_interval:
                gc.collect()
                self._last_gc_time = current_time
            
        except Exception as e:
            print(f"Audio callback error: {e}")
        
        return (None, pyaudio.paContinue if self._running else pyaudio.paComplete)
    
    def start(self):
        """Start audio capture."""
        import pyaudiowpatch as pyaudio
        
        device = self._find_loopback_device()
        
        # Configure stream parameters
        channels = int(device["maxInputChannels"])
        self._device_sample_rate = int(device["defaultSampleRate"])
        
        print(f"Audio device: {device['name']}")
        print(f"Channels: {channels}, Device rate: {self._device_sample_rate}, Target rate: {self.sample_rate}")
        
        self._running = True
        self._chunks_processed = 0
        
        # Open audio stream with optimized buffer
        self._stream = self._pyaudio.open(
            format=pyaudio.paFloat32,
            channels=channels,
            rate=self._device_sample_rate,
            input=True,
            input_device_index=self._device_index,
            frames_per_buffer=int(self._device_sample_rate * 0.1),  # 100ms buffer
            stream_callback=self._audio_callback
        )
        
        self._stream.start_stream()
        print("Audio capture started")
    
    def stop(self):
        """Stop audio capture and cleanup resources."""
        self._running = False
        
        if self._stream:
            try:
                self._stream.stop_stream()
                self._stream.close()
            except Exception as e:
                print(f"Error stopping stream: {e}")
            self._stream = None
        
        if self._pyaudio:
            try:
                self._pyaudio.terminate()
            except Exception as e:
                print(f"Error terminating PyAudio: {e}")
            self._pyaudio = None
        
        # Clear buffer and queue
        with self._lock:
            self._buffer = np.array([], dtype=np.float32)
        
        # Clear queue
        while not self._audio_queue.empty():
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                break
        
        # Force garbage collection
        gc.collect()
        
        print(f"Audio capture stopped. Processed {self._chunks_processed} chunks.")
    
    def get_chunk(self, timeout: float = 2.0) -> Optional[np.ndarray]:
        """Get an audio chunk from the queue."""
        try:
            return self._audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def is_running(self) -> bool:
        """Check if audio capture is running."""
        return self._running
    
    def get_stats(self) -> dict:
        """Get capture statistics."""
        return {
            "chunks_processed": self._chunks_processed,
            "buffer_size": len(self._buffer),
            "queue_size": self._audio_queue.qsize(),
            "running": self._running
        }


class MockAudioCapture(AudioCapture):
    """Mock audio capture for testing without actual audio device."""
    
    def __init__(self, sample_rate: int = 16000, chunk_duration: float = 3.0):
        super().__init__(sample_rate, chunk_duration)
    
    def start(self):
        """Start mock audio capture."""
        self._running = True
        print("Mock audio capture started (for testing)")
    
    def stop(self):
        """Stop mock audio capture."""
        self._running = False
        print("Mock audio capture stopped")
    
    def get_chunk(self, timeout: float = 1.0) -> Optional[np.ndarray]:
        """Return silence for testing."""
        time.sleep(timeout)
        if self._running:
            return np.zeros(self.chunk_samples, dtype=np.float32)
        return None
