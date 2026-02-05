"""
Main Window UI for PJAudio
"""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QListWidget, QListWidgetItem,
    QLineEdit, QComboBox, QSlider, QGroupBox, QFrame,
    QMessageBox, QSpinBox, QCheckBox, QProgressBar,
    QStatusBar, QMenuBar, QMenu, QSplitter, QTextEdit
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QAction, QIcon, QFont, QCloseEvent

import os
from typing import Optional

from config.settings import Settings
from core.audio_capture import AudioCapture
from core.speech_recognition import SpeechRecognizer
from core.keyword_detector import KeywordDetector
from core.alert_manager import AlertManager
from core.updater import UpdateChecker, get_current_version
from ui.system_tray import SystemTrayIcon
from ui.settings_dialog import SettingsDialog
from ui.update_dialog import UpdateDialog, UpdateCheckThread


class ListeningThread(QThread):
    """Thread for continuous audio listening - Optimized for long sessions."""
    
    text_recognized = pyqtSignal(str)
    keyword_detected = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    stats_updated = pyqtSignal(dict)  # New signal for stats
    
    def __init__(self, settings: Settings, recognizer: SpeechRecognizer, parent=None):
        super().__init__(parent)
        self.settings = settings
        self._running = False
        self.audio_capture: Optional[AudioCapture] = None
        self.recognizer = recognizer
        self.detector: Optional[KeywordDetector] = None
        
        # Stats for long-running monitoring
        self._start_time = None
        self._chunks_processed = 0
        self._keywords_detected = 0
        self._errors_count = 0
    
    def run(self):
        """Main thread loop - optimized for long sessions."""
        import gc
        import time
        
        self._running = True
        self._start_time = time.time()
        self._chunks_processed = 0
        self._keywords_detected = 0
        
        try:
            self.status_changed.emit("Đang khởi tạo...")
            
            self.audio_capture = AudioCapture(
                sample_rate=self.settings.sample_rate,
                chunk_duration=self.settings.chunk_duration
            )
            
            self.detector = KeywordDetector(
                keywords=self.settings.keywords,
                sensitivity=self.settings.sensitivity
            )
            
            self.status_changed.emit("Đang lắng nghe...")
            self.audio_capture.start()
            
            # Timing for periodic tasks
            last_gc_time = time.time()
            last_stats_time = time.time()
            gc_interval = 300  # GC every 5 minutes
            stats_interval = 60  # Stats every 1 minute
            
            while self._running:
                try:
                    # Get audio chunk
                    audio_data = self.audio_capture.get_chunk(timeout=2.0)
                    
                    if audio_data is not None and len(audio_data) > 0:
                        self._chunks_processed += 1
                        
                        # Check audio level efficiently
                        import numpy as np
                        audio_level = np.abs(audio_data).mean()
                        
                        # Only process if audio is above threshold
                        if audio_level > 0.001:
                            # Recognize speech
                            text = self.recognizer.transcribe(audio_data)
                            
                            if text and text.strip():
                                self.text_recognized.emit(text)
                                
                                # Check for keywords
                                detected = self.detector.detect(text)
                                if detected:
                                    self._keywords_detected += len(detected)
                                    for keyword in detected:
                                        self.keyword_detected.emit(keyword)
                    
                    # Periodic garbage collection
                    current_time = time.time()
                    if current_time - last_gc_time > gc_interval:
                        gc.collect()
                        last_gc_time = current_time
                    
                    # Periodic stats update
                    if current_time - last_stats_time > stats_interval:
                        runtime = current_time - self._start_time
                        stats = {
                            "runtime_hours": runtime / 3600,
                            "chunks_processed": self._chunks_processed,
                            "keywords_detected": self._keywords_detected,
                            "errors": self._errors_count
                        }
                        self.stats_updated.emit(stats)
                        last_stats_time = current_time
                    
                except Exception as e:
                    self._errors_count += 1
                    print(f"Processing error: {e}")
                    # Don't crash on single errors, continue running
                    if self._errors_count > 100:
                        self.error_occurred.emit(f"Too many errors: {e}")
                        break
                    self.msleep(500)
                    continue
                
                # Small sleep to prevent CPU overload
                self.msleep(50)
                
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            if self.audio_capture:
                self.audio_capture.stop()
            
            runtime = time.time() - self._start_time if self._start_time else 0
            print(f"Listening stopped. Runtime: {runtime/3600:.2f} hours, "
                  f"Chunks: {self._chunks_processed}, Keywords: {self._keywords_detected}")
            
            self.status_changed.emit("Đã dừng")
            gc.collect()
    
    def stop(self):
        """Stop the listening thread."""
        self._running = False
        self.wait(5000)  # Wait up to 5 seconds


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self, settings: Settings, recognizer: Optional[SpeechRecognizer] = None, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.listening_thread: Optional[ListeningThread] = None
        self.alert_manager = AlertManager(settings)
        self._recognizer = recognizer  # Pre-loaded recognizer (to avoid Qt/CUDA crash)
        self._update_check_thread: Optional[UpdateCheckThread] = None
        self._update_checker: Optional[UpdateChecker] = None
        
        self._setup_ui()
        self._setup_tray()
        self._setup_menu()
        self._connect_signals()
        self._load_settings_to_ui()
        
        # Check for updates on startup
        if self.settings.check_updates_on_startup:
            QTimer.singleShot(2000, self._check_for_updates)
    
    def _setup_ui(self):
        """Setup the main UI."""
        self.setWindowTitle("PJAudio - Keyword Alert System")
        self.setMinimumSize(800, 600)
        self.resize(900, 700)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Top section - Controls
        controls_group = QGroupBox("Điều khiển")
        controls_layout = QHBoxLayout(controls_group)
        
        self.btn_start = QPushButton("▶ Bắt đầu lắng nghe")
        self.btn_start.setMinimumHeight(50)
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
        """)
        
        self.btn_stop = QPushButton("⏹ Dừng")
        self.btn_stop.setMinimumHeight(50)
        self.btn_stop.setEnabled(False)
        self.btn_stop.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-size: 14px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #da190b;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.btn_test_alert = QPushButton("🔔 Test Alert")
        self.btn_test_alert.setMinimumHeight(50)
        
        controls_layout.addWidget(self.btn_start, 2)
        controls_layout.addWidget(self.btn_stop, 2)
        controls_layout.addWidget(self.btn_test_alert, 1)
        
        layout.addWidget(controls_group)
        
        # Middle section - Splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left side - Keywords
        keywords_group = QGroupBox("Từ khóa theo dõi")
        keywords_layout = QVBoxLayout(keywords_group)
        
        # Keyword input
        input_layout = QHBoxLayout()
        self.keyword_input = QLineEdit()
        self.keyword_input.setPlaceholderText("Nhập từ khóa mới...")
        self.btn_add_keyword = QPushButton("+ Thêm")
        self.btn_add_keyword.setMinimumWidth(80)
        input_layout.addWidget(self.keyword_input)
        input_layout.addWidget(self.btn_add_keyword)
        keywords_layout.addLayout(input_layout)
        
        # Keywords list
        self.keywords_list = QListWidget()
        self.keywords_list.setAlternatingRowColors(True)
        keywords_layout.addWidget(self.keywords_list)
        
        # Remove button
        self.btn_remove_keyword = QPushButton("🗑 Xóa từ khóa đã chọn")
        keywords_layout.addWidget(self.btn_remove_keyword)
        
        splitter.addWidget(keywords_group)
        
        # Right side - Settings and Log
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)
        
        # Quick settings
        quick_settings = QGroupBox("Cài đặt nhanh")
        qs_layout = QVBoxLayout(quick_settings)
        
        # Language
        lang_layout = QHBoxLayout()
        lang_layout.addWidget(QLabel("Ngôn ngữ:"))
        self.combo_language = QComboBox()
        self.combo_language.addItems(["Tiếng Việt", "English", "Tự động"])
        lang_layout.addWidget(self.combo_language, 1)
        qs_layout.addLayout(lang_layout)
        
        # Model size
        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("Model:"))
        self.combo_model = QComboBox()
        self.combo_model.addItems(["tiny", "base", "small", "medium", "large"])
        self.combo_model.setCurrentText("base")
        model_layout.addWidget(self.combo_model, 1)
        qs_layout.addLayout(model_layout)
        
        # GPU
        self.check_gpu = QCheckBox("Sử dụng GPU (CUDA)")
        qs_layout.addWidget(self.check_gpu)
        
        # Volume
        vol_layout = QHBoxLayout()
        vol_layout.addWidget(QLabel("Âm lượng cảnh báo:"))
        self.slider_volume = QSlider(Qt.Orientation.Horizontal)
        self.slider_volume.setRange(0, 100)
        self.slider_volume.setValue(100)
        self.label_volume = QLabel("100%")
        vol_layout.addWidget(self.slider_volume, 1)
        vol_layout.addWidget(self.label_volume)
        qs_layout.addLayout(vol_layout)
        
        right_layout.addWidget(quick_settings)
        
        # Log output
        log_group = QGroupBox("Nhật ký nhận dạng")
        log_layout = QVBoxLayout(log_group)
        
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(200)
        self.log_output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: Consolas, monospace;
                font-size: 12px;
            }
        """)
        log_layout.addWidget(self.log_output)
        
        self.btn_clear_log = QPushButton("Xóa nhật ký")
        log_layout.addWidget(self.btn_clear_log)
        
        right_layout.addWidget(log_group, 1)
        
        splitter.addWidget(right_widget)
        splitter.setSizes([300, 500])
        
        layout.addWidget(splitter, 1)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.status_label = QLabel("Sẵn sàng")
        self.status_bar.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(200)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
    
    def _setup_tray(self):
        """Setup system tray icon."""
        self.tray_icon = SystemTrayIcon(self)
        self.tray_icon.show()
    
    def _setup_menu(self):
        """Setup menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&Tệp")
        
        action_settings = QAction("⚙ Cài đặt", self)
        action_settings.setShortcut("Ctrl+,")
        action_settings.triggered.connect(self._show_settings)
        file_menu.addAction(action_settings)
        
        file_menu.addSeparator()
        
        action_exit = QAction("🚪 Thoát", self)
        action_exit.setShortcut("Ctrl+Q")
        action_exit.triggered.connect(self._quit_app)
        file_menu.addAction(action_exit)
        
        # Help menu
        help_menu = menubar.addMenu("&Trợ giúp")
        
        action_check_update = QAction("🔄 Kiểm tra cập nhật", self)
        action_check_update.triggered.connect(self._check_for_updates_manual)
        help_menu.addAction(action_check_update)
        
        help_menu.addSeparator()
        
        action_about = QAction("ℹ Về PJAudio", self)
        action_about.triggered.connect(self._show_about)
        help_menu.addAction(action_about)
    
    def _connect_signals(self):
        """Connect UI signals to slots."""
        self.btn_start.clicked.connect(self._start_listening)
        self.btn_stop.clicked.connect(self._stop_listening)
        self.btn_test_alert.clicked.connect(self._test_alert)
        
        self.btn_add_keyword.clicked.connect(self._add_keyword)
        self.keyword_input.returnPressed.connect(self._add_keyword)
        self.btn_remove_keyword.clicked.connect(self._remove_keyword)
        
        self.slider_volume.valueChanged.connect(self._on_volume_changed)
        self.btn_clear_log.clicked.connect(self.log_output.clear)
        
        self.combo_language.currentIndexChanged.connect(self._save_ui_settings)
        self.combo_model.currentIndexChanged.connect(self._save_ui_settings)
        self.check_gpu.stateChanged.connect(self._save_ui_settings)
    
    def _load_settings_to_ui(self):
        """Load settings to UI controls."""
        # Keywords
        self.keywords_list.clear()
        for keyword in self.settings.keywords:
            self.keywords_list.addItem(keyword)
        
        # Language
        lang_map = {"vi": 0, "en": 1, "auto": 2}
        self.combo_language.setCurrentIndex(lang_map.get(self.settings.language, 0))
        
        # Model
        self.combo_model.setCurrentText(self.settings.model_size)
        
        # GPU
        self.check_gpu.setChecked(self.settings.use_gpu)
        
        # Volume
        self.slider_volume.setValue(self.settings.alert_volume)
    
    def _save_ui_settings(self):
        """Save UI settings to config."""
        # Keywords
        self.settings.keywords = [
            self.keywords_list.item(i).text() 
            for i in range(self.keywords_list.count())
        ]
        
        # Language
        lang_map = {0: "vi", 1: "en", 2: "auto"}
        self.settings.language = lang_map.get(self.combo_language.currentIndex(), "vi")
        
        # Model
        self.settings.model_size = self.combo_model.currentText()
        
        # GPU
        self.settings.use_gpu = self.check_gpu.isChecked()
        
        # Volume
        self.settings.alert_volume = self.slider_volume.value()
        
        self.settings.save()
    
    def _add_keyword(self):
        """Add a new keyword."""
        keyword = self.keyword_input.text().strip()
        if keyword:
            # Check if already exists
            existing = [
                self.keywords_list.item(i).text().lower() 
                for i in range(self.keywords_list.count())
            ]
            if keyword.lower() not in existing:
                self.keywords_list.addItem(keyword)
                self.keyword_input.clear()
                self._save_ui_settings()
            else:
                QMessageBox.warning(self, "Cảnh báo", "Từ khóa này đã tồn tại!")
    
    def _remove_keyword(self):
        """Remove selected keyword."""
        current = self.keywords_list.currentRow()
        if current >= 0:
            self.keywords_list.takeItem(current)
            self._save_ui_settings()
    
    def _on_volume_changed(self, value):
        """Handle volume slider change."""
        self.label_volume.setText(f"{value}%")
        self.settings.alert_volume = value
        self.alert_manager.set_volume(value)
    
    def _start_listening(self):
        """Start the listening thread."""
        self._save_ui_settings()
        
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate
        self.status_label.setText("Đang khởi động...")
        
        # Check if recognizer is available (should be pre-loaded)
        if self._recognizer is None or not self._recognizer.is_loaded():
            QMessageBox.critical(self, "Lỗi", "Model chưa được tải. Vui lòng khởi động lại ứng dụng.")
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.progress_bar.setVisible(False)
            return
        
        self.listening_thread = ListeningThread(self.settings, self._recognizer, self)
        self.listening_thread.text_recognized.connect(self._on_text_recognized)
        self.listening_thread.keyword_detected.connect(self._on_keyword_detected)
        self.listening_thread.error_occurred.connect(self._on_error)
        self.listening_thread.status_changed.connect(self._on_status_changed)
        self.listening_thread.stats_updated.connect(self._on_stats_updated)
        self.listening_thread.start()
    
    def _stop_listening(self):
        """Stop the listening thread."""
        if self.listening_thread:
            self.status_label.setText("Đang dừng...")
            self.listening_thread.stop()
            self.listening_thread = None
        
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.status_label.setText("Đã dừng")
    
    def _on_text_recognized(self, text: str):
        """Handle recognized text."""
        self.log_output.append(f"📝 {text}")
        # Auto-scroll to bottom
        scrollbar = self.log_output.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
        
        # Limit log size to prevent memory leak (keep last 500 lines)
        doc = self.log_output.document()
        if doc.blockCount() > 500:
            cursor = self.log_output.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.movePosition(cursor.MoveOperation.Down, cursor.MoveMode.KeepAnchor, 100)
            cursor.removeSelectedText()
            cursor.deleteChar()  # Remove newline
    
    def _on_keyword_detected(self, keyword: str):
        """Handle keyword detection."""
        self.log_output.append(f"🔔 <b style='color: #ff6b6b;'>PHÁT HIỆN: {keyword}</b>")
        self.alert_manager.play_alert()
        
        # Show notification
        self.tray_icon.showMessage(
            "PJAudio - Phát hiện từ khóa!",
            f"Đã phát hiện: {keyword}",
            QSystemTrayIcon.MessageIcon.Information,
            3000
        )
    
    def _on_error(self, error: str):
        """Handle errors."""
        self.log_output.append(f"❌ <b style='color: red;'>Lỗi: {error}</b>")
        QMessageBox.critical(self, "Lỗi", f"Đã xảy ra lỗi:\n{error}")
        self._stop_listening()
    
    def _on_status_changed(self, status: str):
        """Handle status changes."""
        self.status_label.setText(status)
        if status == "Đang lắng nghe...":
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100)
    
    def _on_stats_updated(self, stats: dict):
        """Handle stats updates from listening thread."""
        runtime_hours = stats.get("runtime_hours", 0)
        chunks = stats.get("chunks_processed", 0)
        keywords = stats.get("keywords_detected", 0)
        
        # Format runtime
        hours = int(runtime_hours)
        minutes = int((runtime_hours - hours) * 60)
        runtime_str = f"{hours}h {minutes}m"
        
        self.status_label.setText(
            f"🎧 Đang lắng nghe... | ⏱ {runtime_str} | 📊 {chunks} chunks | 🔔 {keywords} phát hiện"
        )
    
    def _test_alert(self):
        """Test the alert sound."""
        self.alert_manager.play_alert()
    
    def _show_settings(self):
        """Show settings dialog."""
        dialog = SettingsDialog(self.settings, self)
        if dialog.exec():
            self._load_settings_to_ui()
    
    def _show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "Về PJAudio",
            f"""<h2>PJAudio - Keyword Alert System</h2>
            <p>Phiên bản {get_current_version()}</p>
            <p>Ứng dụng lắng nghe âm thanh hệ thống và phát cảnh báo 
            khi phát hiện từ khóa được chỉ định.</p>
            <p>© 2026 PJAudio</p>
            """
        )
    
    def _check_for_updates(self):
        """Check for updates in background."""
        self._update_checker = UpdateChecker(skipped_version=self.settings.skipped_version)
        self._update_check_thread = UpdateCheckThread(self._update_checker, self)
        self._update_check_thread.update_available.connect(self._on_update_available)
        self._update_check_thread.start()
    
    def _check_for_updates_manual(self):
        """Check for updates manually (triggered by user)."""
        self.status_label.setText("🔍 Đang kiểm tra cập nhật...")
        
        # For manual check, don't skip any version
        self._update_checker = UpdateChecker(skipped_version="")
        self._update_check_thread = UpdateCheckThread(self._update_checker, self)
        self._update_check_thread.update_available.connect(self._on_update_available_manual)
        self._update_check_thread.check_finished.connect(
            lambda: self.status_label.setText("Sẵn sàng")
        )
        self._update_check_thread.start()
    
    def _on_update_available(self, release):
        """Handle update available (auto check)."""
        if release:
            self._show_update_dialog(release)
    
    def _on_update_available_manual(self, release):
        """Handle update available (manual check)."""
        if release:
            self._show_update_dialog(release)
        else:
            QMessageBox.information(
                self,
                "Kiểm tra cập nhật",
                f"Bạn đang sử dụng phiên bản mới nhất ({get_current_version()})."
            )
    
    def _show_update_dialog(self, release):
        """Show the update dialog."""
        dialog = UpdateDialog(release, self)
        
        # Connect signals
        dialog.skip_requested.connect(self._on_update_skipped)
        dialog.update_requested.connect(self._on_update_requested)
        
        dialog.exec()
    
    def _on_update_skipped(self, version: str):
        """Handle user skipping an update."""
        self.settings.skipped_version = version
        self.settings.save()
    
    def _on_update_requested(self):
        """Handle user requesting update."""
        # App will close, handled by UpdateDialog
        pass
    
    def _quit_app(self):
        """Quit the application."""
        self._stop_listening()
        from PyQt6.QtWidgets import QApplication
        QApplication.quit()
    
    def closeEvent(self, event: QCloseEvent):
        """Handle window close event."""
        if self.settings.minimize_to_tray:
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "PJAudio",
                "Ứng dụng vẫn đang chạy trong khay hệ thống",
                QSystemTrayIcon.MessageIcon.Information,
                2000
            )
        else:
            self._quit_app()


# Import for type hints
from PyQt6.QtWidgets import QSystemTrayIcon
