# Core module
from .audio_capture import AudioCapture
from .speech_recognition import SpeechRecognizer
from .keyword_detector import KeywordDetector
from .alert_manager import AlertManager
from .updater import UpdateChecker, get_current_version

__all__ = ["AudioCapture", "SpeechRecognizer", "KeywordDetector", "AlertManager", "UpdateChecker", "get_current_version"]
