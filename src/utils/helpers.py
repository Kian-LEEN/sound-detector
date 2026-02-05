"""
Utility functions for PJAudio
"""

import os
import sys
import winreg
from typing import Optional


def get_app_data_dir() -> str:
    """Get application data directory."""
    app_data = os.environ.get("APPDATA", os.path.expanduser("~"))
    app_dir = os.path.join(app_data, "PJAudio")
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


def get_resource_path(relative_path: str) -> str:
    """
    Get absolute path to resource, works for dev and PyInstaller.
    
    Args:
        relative_path: Relative path to resource
        
    Returns:
        Absolute path to resource
    """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    return os.path.join(base_path, relative_path)


def add_to_startup(app_name: str = "PJAudio", app_path: Optional[str] = None) -> bool:
    """
    Add application to Windows startup.
    
    Args:
        app_name: Name for the startup entry
        app_path: Path to executable (uses current if None)
        
    Returns:
        True if successful
    """
    if app_path is None:
        app_path = sys.executable
    
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )
        winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, f'"{app_path}"')
        winreg.CloseKey(key)
        return True
    except Exception as e:
        print(f"Failed to add to startup: {e}")
        return False


def remove_from_startup(app_name: str = "PJAudio") -> bool:
    """
    Remove application from Windows startup.
    
    Args:
        app_name: Name of the startup entry
        
    Returns:
        True if successful
    """
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, app_name)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return True  # Already not in startup
    except Exception as e:
        print(f"Failed to remove from startup: {e}")
        return False


def is_in_startup(app_name: str = "PJAudio") -> bool:
    """
    Check if application is in Windows startup.
    
    Args:
        app_name: Name of the startup entry
        
    Returns:
        True if in startup
    """
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0,
            winreg.KEY_READ
        )
        winreg.QueryValueEx(key, app_name)
        winreg.CloseKey(key)
        return True
    except FileNotFoundError:
        return False
    except Exception:
        return False


def check_cuda_available() -> tuple[bool, str]:
    """
    Check if CUDA is available for GPU acceleration.
    
    Returns:
        Tuple of (is_available, message)
    """
    try:
        import torch
        if torch.cuda.is_available():
            device_name = torch.cuda.get_device_name(0)
            return True, f"CUDA available: {device_name}"
        else:
            return False, "CUDA not available"
    except ImportError:
        return False, "PyTorch not installed"
    except Exception as e:
        return False, f"Error checking CUDA: {e}"


def format_time(seconds: float) -> str:
    """
    Format seconds to human-readable time string.
    
    Args:
        seconds: Time in seconds
        
    Returns:
        Formatted string (e.g., "1h 23m 45s")
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0 or hours > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    
    return " ".join(parts)
