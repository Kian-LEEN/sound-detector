"""
PJAudio - Main Application Module
"""

import sys
import os
import traceback
import faulthandler

# Enable faulthandler to catch segfaults
faulthandler.enable()


def main():
    """Main entry point for the application."""
    
    try:
        # === CRITICAL: Load model BEFORE Qt to avoid crash ===
        print("Loading settings...")
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        
        from config.settings import Settings
        settings = Settings()
        
        print("Pre-loading speech recognition model...")
        from core.speech_recognition import SpeechRecognizer
        
        recognizer = SpeechRecognizer(
            model_size=settings.model_size,
            use_gpu=settings.use_gpu,
            language=settings.language
        )
        recognizer.load_model()
        print(f"Model loaded on {recognizer._device.upper()}")
        
        # === Now safe to import and create Qt ===
        print("Initializing UI...")
        
        from PyQt6.QtWidgets import QApplication, QMessageBox
        from PyQt6.QtCore import Qt, QCoreApplication
        from PyQt6.QtGui import QIcon
        
        # High DPI support
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        
        # Application metadata
        QCoreApplication.setOrganizationName("PJAudio")
        QCoreApplication.setApplicationName("PJAudio")
        
        # Get version from updater module
        from core.updater import get_current_version
        QCoreApplication.setApplicationVersion(get_current_version())
        
        # Create application
        app = QApplication(sys.argv)
        app.setQuitOnLastWindowClosed(False)  # Keep running in tray
        
        # Global exception handler
        def exception_hook(exctype, value, tb):
            error_msg = ''.join(traceback.format_exception(exctype, value, tb))
            print(f"ERROR: {error_msg}", file=sys.stderr)
            try:
                QMessageBox.critical(None, "Lỗi", f"{value}\n\n{error_msg[:500]}")
            except:
                pass
            sys.__excepthook__(exctype, value, tb)
        
        sys.excepthook = exception_hook
        
        # Set application icon
        icon_path = os.path.join(
            os.path.dirname(__file__), 
            "resources", "icons", "app_icon.png"
        )
        if os.path.exists(icon_path):
            app.setWindowIcon(QIcon(icon_path))
        
        # Apply stylesheet
        style_path = os.path.join(
            os.path.dirname(__file__),
            "resources", "styles", "style.qss"
        )
        if os.path.exists(style_path):
            with open(style_path, "r", encoding="utf-8") as f:
                app.setStyleSheet(f.read())
        
        # Create and show main window (pass pre-loaded recognizer)
        print("Creating main window...")
        from ui.main_window import MainWindow
        window = MainWindow(settings, recognizer)
        print("Showing window...")
        window.show()
        
        print("Starting event loop...")
        return app.exec()
        
    except Exception as e:
        print(f"FATAL ERROR: {e}", file=sys.stderr)
        traceback.print_exc()
        input("Press Enter to exit...")
        return 1


if __name__ == "__main__":
    sys.exit(main())
