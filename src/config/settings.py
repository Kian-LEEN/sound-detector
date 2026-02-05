"""
Settings management for PJAudio
"""

import os
import json
from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class Settings:
    """Application settings with default values."""
    
    # Keywords to detect
    keywords: List[str] = field(default_factory=lambda: ["Khánh", "Lê Nam Khánh"])
    
    # Language for speech recognition (vi, en, auto)
    language: str = "vi"
    
    # Use GPU acceleration if available
    use_gpu: bool = True
    
    # Whisper model size (tiny, base, small, medium, large)
    # Use 'tiny' or 'base' for fast response, 'small'/'medium' for better accuracy
    model_size: str = "base"
    
    # Alert settings
    alert_sound: str = "default"
    alert_volume: int = 100
    alert_repeat: int = 3
    
    # Detection sensitivity (0.0 - 1.0)
    sensitivity: float = 0.6
    
    # Audio settings
    sample_rate: int = 16000
    chunk_duration: float = 1.5  # seconds - smaller = faster response
    
    # UI settings
    start_minimized: bool = False
    minimize_to_tray: bool = True
    start_with_windows: bool = False
    
    # Update settings
    check_updates_on_startup: bool = True
    skipped_version: str = ""  # Version that user chose to skip
    
    # Config file path
    _config_path: str = field(default="", repr=False)
    
    def __post_init__(self):
        """Initialize config path and load settings."""
        if not self._config_path:
            app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
            config_dir = os.path.join(app_data, "PJAudio")
            os.makedirs(config_dir, exist_ok=True)
            self._config_path = os.path.join(config_dir, "config.json")
        
        self.load()
    
    def load(self):
        """Load settings from config file."""
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for key, value in data.items():
                        if hasattr(self, key) and not key.startswith("_"):
                            setattr(self, key, value)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load settings: {e}")
    
    def save(self):
        """Save settings to config file."""
        try:
            data = {k: v for k, v in asdict(self).items() if not k.startswith("_")}
            with open(self._config_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Error: Could not save settings: {e}")
    
    def reset(self):
        """Reset to default settings."""
        defaults = Settings.__dataclass_fields__
        for name, field_info in defaults.items():
            if not name.startswith("_"):
                default = field_info.default
                if default is not field_info.default_factory:
                    setattr(self, name, default)
                else:
                    setattr(self, name, field_info.default_factory())
        self.save()
    
    def get_model_path(self) -> str:
        """Get path to store downloaded models."""
        app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
        model_dir = os.path.join(app_data, "PJAudio", "models")
        os.makedirs(model_dir, exist_ok=True)
        return model_dir
    
    @property
    def config_path(self) -> str:
        return self._config_path
