"""
Alert Manager Module for PJAudio
Handles playing alert sounds when keywords are detected
"""

import os
import threading
from typing import Optional
import time
import subprocess


def set_system_volume(volume_percent: int = 100, unmute: bool = True):
    """
    Set Windows system volume and optionally unmute.
    
    Args:
        volume_percent: Volume level 0-100
        unmute: Whether to unmute the system
    """
    try:
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL, CoInitialize, CoUninitialize
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        
        # Initialize COM for this thread
        CoInitialize()
        
        try:
            # Get default audio endpoint
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(
                IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))
            
            # Unmute if requested
            if unmute:
                volume.SetMute(0, None)
            
            # Set volume (0.0 to 1.0)
            volume_scalar = max(0.0, min(1.0, volume_percent / 100.0))
            volume.SetMasterVolumeLevelScalar(volume_scalar, None)
            
            print(f"[VOLUME] System volume set to {volume_percent}%{', unmuted' if unmute else ''}")
            return True
        finally:
            CoUninitialize()
        
    except Exception as e:
        print(f"[VOLUME] pycaw error: {e}, using fallback...")
        # Fallback: use PowerShell SendKeys
        try:
            ps_script = '''
$shell = New-Object -ComObject WScript.Shell
for ($i = 0; $i -lt 50; $i++) {
    $shell.SendKeys([char]175)
    Start-Sleep -Milliseconds 10
}
'''
            subprocess.run(
                ['powershell', '-ExecutionPolicy', 'Bypass', '-Command', ps_script],
                capture_output=True, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            print(f"[VOLUME] Used PowerShell fallback")
            return True
        except Exception as e2:
            print(f"[VOLUME] Fallback also failed: {e2}")
        return False


class AlertManager:
    """Manage alert sounds and notifications."""
    
    # Built-in sound names
    SOUNDS = {
        "default": "alert_default.wav",
        "ring": "alert_ring.wav",
        "ding": "alert_ding.wav",
        "bell": "alert_bell.wav"
    }
    
    def __init__(self, settings):
        """
        Initialize alert manager.
        
        Args:
            settings: Application settings
        """
        self.settings = settings
        self._volume = settings.alert_volume / 100.0
        self._repeat = settings.alert_repeat
        self._playing = False
        self._lock = threading.Lock()
        
        # Get sounds directory
        self._sounds_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "resources", "sounds"
        )
    
    def _get_sound_path(self, sound_name: str) -> Optional[str]:
        """
        Get the full path to a sound file.
        
        Args:
            sound_name: Name of the sound
            
        Returns:
            Full path to sound file, or None if not found
        """
        # Check if it's a built-in sound
        if sound_name in self.SOUNDS:
            path = os.path.join(self._sounds_dir, self.SOUNDS[sound_name])
            if os.path.exists(path):
                return path
        
        # Check if it's a custom path
        if os.path.exists(sound_name):
            return sound_name
        
        # Check in sounds directory
        path = os.path.join(self._sounds_dir, sound_name)
        if os.path.exists(path):
            return path
        
        return None
    
    def play_alert(self, sound_name: Optional[str] = None, blocking: bool = False):
        """
        Play an alert sound.
        
        Args:
            sound_name: Name of sound to play (uses settings if None)
            blocking: Whether to block until sound finishes
        """
        if self._playing:
            return
        
        # IMPORTANT: Set system volume to 100% and unmute BEFORE playing alert
        # Run in background thread to avoid blocking
        def volume_thread():
            set_system_volume(100, unmute=True)
        threading.Thread(target=volume_thread, daemon=True).start()
        
        sound = sound_name or self.settings.alert_sound
        
        if blocking:
            self._play_sound(sound)
        else:
            thread = threading.Thread(target=self._play_sound, args=(sound,))
            thread.daemon = True
            thread.start()
    
    def _play_sound(self, sound_name: str):
        """
        Internal method to play sound.
        
        Args:
            sound_name: Name of sound to play
        """
        with self._lock:
            if self._playing:
                return
            self._playing = True
        
        try:
            sound_path = self._get_sound_path(sound_name)
            
            if sound_path:
                self._play_wav(sound_path)
            else:
                # Fallback: use Windows beep
                self._play_system_beep()
            
        except Exception as e:
            print(f"Error playing alert: {e}")
            self._play_system_beep()
        finally:
            with self._lock:
                self._playing = False
    
    def _play_wav(self, file_path: str):
        """
        Play a WAV file.
        
        Args:
            file_path: Path to WAV file
        """
        try:
            import winsound
            
            for i in range(self._repeat):
                winsound.PlaySound(
                    file_path, 
                    winsound.SND_FILENAME | winsound.SND_ASYNC
                )
                # Wait for sound to finish
                time.sleep(0.5)
            
        except ImportError:
            # winsound not available, try pygame
            try:
                import pygame
                pygame.mixer.init()
                sound = pygame.mixer.Sound(file_path)
                sound.set_volume(self._volume)
                
                for i in range(self._repeat):
                    sound.play()
                    time.sleep(sound.get_length() + 0.1)
                    
            except ImportError:
                self._play_system_beep()
    
    def _play_system_beep(self):
        """Play system beep as fallback."""
        try:
            import winsound
            
            for i in range(self._repeat):
                # Play a loud beep
                winsound.Beep(1000, 500)  # 1000 Hz for 500ms
                winsound.Beep(1200, 500)  # 1200 Hz for 500ms
                time.sleep(0.2)
                
        except Exception as e:
            print(f"Could not play system beep: {e}")
    
    def set_volume(self, volume: int):
        """
        Set the alert volume.
        
        Args:
            volume: Volume level (0-100)
        """
        self._volume = max(0, min(100, volume)) / 100.0
    
    def set_repeat(self, repeat: int):
        """
        Set the number of times to repeat alert.
        
        Args:
            repeat: Number of repetitions
        """
        self._repeat = max(1, min(10, repeat))
    
    def stop(self):
        """Stop currently playing alert."""
        self._playing = False
    
    @staticmethod
    def generate_alert_sound(output_path: str, frequency: int = 1000, duration: float = 0.5):
        """
        Generate a simple alert sound WAV file.
        
        Args:
            output_path: Path to save the WAV file
            frequency: Sound frequency in Hz
            duration: Sound duration in seconds
        """
        import wave
        import struct
        import math
        
        sample_rate = 44100
        num_samples = int(sample_rate * duration)
        
        # Generate sine wave
        samples = []
        for i in range(num_samples):
            t = i / sample_rate
            # Add envelope for smoother sound
            envelope = min(1.0, min(t * 20, (duration - t) * 20))
            value = envelope * math.sin(2 * math.pi * frequency * t)
            # Add harmonics for richer sound
            value += 0.3 * envelope * math.sin(4 * math.pi * frequency * t)
            value += 0.1 * envelope * math.sin(6 * math.pi * frequency * t)
            samples.append(int(value * 32767 * 0.5))
        
        # Write WAV file
        with wave.open(output_path, 'w') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 16-bit
            wav_file.setframerate(sample_rate)
            
            for sample in samples:
                wav_file.writeframes(struct.pack('<h', sample))
