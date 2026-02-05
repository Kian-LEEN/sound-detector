"""
Generate default alert sounds for PJAudio
"""

import os
import wave
import struct
import math
from pathlib import Path


def generate_sine_wave(frequency: float, duration: float, sample_rate: int = 44100) -> list:
    """Generate a sine wave."""
    num_samples = int(sample_rate * duration)
    samples = []
    
    for i in range(num_samples):
        t = i / sample_rate
        # Envelope for smooth start/end
        envelope = min(1.0, min(t * 50, (duration - t) * 50))
        value = envelope * math.sin(2 * math.pi * frequency * t)
        samples.append(value)
    
    return samples


def generate_ring_sound(duration: float = 0.5, sample_rate: int = 44100) -> list:
    """Generate a ring/bell sound."""
    num_samples = int(sample_rate * duration)
    samples = []
    
    # Bell frequencies (fundamental + overtones)
    frequencies = [800, 1200, 1600, 2000]
    amplitudes = [1.0, 0.5, 0.25, 0.125]
    
    for i in range(num_samples):
        t = i / sample_rate
        # Exponential decay envelope
        envelope = math.exp(-t * 6)
        
        value = 0
        for freq, amp in zip(frequencies, amplitudes):
            value += amp * math.sin(2 * math.pi * freq * t)
        
        value *= envelope
        samples.append(value)
    
    return samples


def generate_ding_dong(sample_rate: int = 44100) -> list:
    """Generate ding-dong sound."""
    samples = []
    
    # Ding
    ding = generate_ring_sound(0.3, sample_rate)
    samples.extend(ding)
    
    # Short silence
    silence = [0] * int(sample_rate * 0.1)
    samples.extend(silence)
    
    # Dong (lower pitch)
    dong_samples = int(sample_rate * 0.4)
    frequencies = [600, 900, 1200]
    amplitudes = [1.0, 0.5, 0.25]
    
    for i in range(dong_samples):
        t = i / sample_rate
        envelope = math.exp(-t * 5)
        
        value = 0
        for freq, amp in zip(frequencies, amplitudes):
            value += amp * math.sin(2 * math.pi * freq * t)
        
        value *= envelope
        samples.append(value)
    
    return samples


def generate_alert_pattern(sample_rate: int = 44100) -> list:
    """Generate attention-grabbing alert pattern."""
    samples = []
    
    # Pattern: beep-beep-beep
    for i in range(3):
        # Beep
        beep_duration = 0.15
        beep_samples = int(sample_rate * beep_duration)
        
        for j in range(beep_samples):
            t = j / sample_rate
            envelope = min(1.0, min(t * 100, (beep_duration - t) * 100))
            
            # Two-tone beep
            value = envelope * (
                0.7 * math.sin(2 * math.pi * 1000 * t) +
                0.3 * math.sin(2 * math.pi * 1500 * t)
            )
            samples.append(value)
        
        # Gap between beeps
        if i < 2:
            gap = [0] * int(sample_rate * 0.1)
            samples.extend(gap)
    
    return samples


def save_wav(samples: list, filename: str, sample_rate: int = 44100):
    """Save samples to WAV file."""
    # Normalize
    max_val = max(abs(s) for s in samples) or 1
    samples = [s / max_val * 0.8 for s in samples]  # 80% volume
    
    # Convert to 16-bit integers
    int_samples = [int(s * 32767) for s in samples]
    
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        
        for sample in int_samples:
            wav_file.writeframes(struct.pack('<h', sample))


def main():
    """Generate all default sounds."""
    # Get sounds directory
    script_dir = Path(__file__).parent
    sounds_dir = script_dir.parent / "src" / "resources" / "sounds"
    sounds_dir.mkdir(parents=True, exist_ok=True)
    
    print("Generating alert sounds...")
    
    # Generate default alert
    print("  - alert_default.wav")
    samples = generate_alert_pattern()
    save_wav(samples, str(sounds_dir / "alert_default.wav"))
    
    # Generate ring sound
    print("  - alert_ring.wav")
    samples = []
    for _ in range(3):
        samples.extend(generate_ring_sound(0.4))
        samples.extend([0] * 4410)  # 100ms gap
    save_wav(samples, str(sounds_dir / "alert_ring.wav"))
    
    # Generate ding dong
    print("  - alert_ding.wav")
    samples = generate_ding_dong()
    save_wav(samples, str(sounds_dir / "alert_ding.wav"))
    
    # Generate bell
    print("  - alert_bell.wav")
    samples = generate_ring_sound(0.8)
    save_wav(samples, str(sounds_dir / "alert_bell.wav"))
    
    print(f"\nSounds saved to: {sounds_dir}")


if __name__ == "__main__":
    main()
