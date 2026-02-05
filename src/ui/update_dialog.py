"""
Update Dialog UI for PJAudio
Shows update notification with options: Update, Skip, Later
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QProgressBar, QTextEdit, QFrame,
    QMessageBox, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon

from typing import Optional
import os

from core.updater import UpdateChecker, ReleaseInfo, get_current_version


class DownloadThread(QThread):
    """Thread for downloading updates."""
    
    progress_updated = pyqtSignal(int, int)  # downloaded, total
    download_finished = pyqtSignal(bool)  # success
    error_occurred = pyqtSignal(str)
    
    def __init__(self, update_checker: UpdateChecker, parent=None):
        super().__init__(parent)
        self.update_checker = update_checker
    
    def run(self):
        """Download the update."""
        try:
            success = self.update_checker.download_update(
                progress_callback=self._progress_callback
            )
            self.download_finished.emit(success)
        except Exception as e:
            self.error_occurred.emit(str(e))
            self.download_finished.emit(False)
    
    def _progress_callback(self, downloaded: int, total: int):
        """Callback for download progress."""
        self.progress_updated.emit(downloaded, total)


class UpdateCheckThread(QThread):
    """Thread for checking updates in background."""
    
    update_available = pyqtSignal(object)  # ReleaseInfo or None
    check_finished = pyqtSignal()
    error_occurred = pyqtSignal(str)
    
    def __init__(self, update_checker: UpdateChecker, parent=None):
        super().__init__(parent)
        self.update_checker = update_checker
    
    def run(self):
        """Check for updates."""
        try:
            release = self.update_checker.check_for_updates()
            self.update_available.emit(release)
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            self.check_finished.emit()


class UpdateDialog(QDialog):
    """
    Dialog showing available update with options:
    - Update: Download and install immediately
    - Skip: Skip this version, don't notify again
    - Later: Close dialog, notify again next time
    """
    
    # Signals
    update_requested = pyqtSignal()  # User wants to update
    skip_requested = pyqtSignal(str)  # User wants to skip this version
    later_requested = pyqtSignal()  # User wants to be reminded later
    
    def __init__(self, release_info: ReleaseInfo, parent=None):
        super().__init__(parent)
        self.release_info = release_info
        self.update_checker = UpdateChecker()
        self.update_checker.latest_release = release_info
        self.download_thread: Optional[DownloadThread] = None
        
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        self.setWindowTitle("Cập nhật có sẵn")
        self.setMinimumSize(500, 400)
        self.setModal(True)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header_layout = QHBoxLayout()
        
        # Update icon (using emoji as fallback)
        icon_label = QLabel("🔄")
        icon_label.setFont(QFont("Segoe UI Emoji", 32))
        header_layout.addWidget(icon_label)
        
        # Title and version info
        title_layout = QVBoxLayout()
        
        title_label = QLabel("Phiên bản mới có sẵn!")
        title_label.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title_layout.addWidget(title_label)
        
        version_label = QLabel(
            f"Phiên bản hiện tại: <b>{get_current_version()}</b> → "
            f"Phiên bản mới: <b style='color: #4CAF50;'>{self.release_info.version}</b>"
        )
        version_label.setTextFormat(Qt.TextFormat.RichText)
        title_layout.addWidget(version_label)
        
        header_layout.addLayout(title_layout, 1)
        layout.addLayout(header_layout)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        
        # Release notes
        notes_label = QLabel("Ghi chú phát hành:")
        notes_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        layout.addWidget(notes_label)
        
        self.notes_text = QTextEdit()
        self.notes_text.setReadOnly(True)
        self.notes_text.setMaximumHeight(150)
        release_notes = self.release_info.body if self.release_info.body else "Không có ghi chú phát hành."
        self.notes_text.setMarkdown(release_notes)
        layout.addWidget(self.notes_text)
        
        # Progress section (hidden by default)
        self.progress_frame = QFrame()
        progress_layout = QVBoxLayout(self.progress_frame)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        
        self.progress_label = QLabel("Đang tải xuống...")
        progress_layout.addWidget(self.progress_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        progress_layout.addWidget(self.progress_bar)
        
        self.progress_frame.setVisible(False)
        layout.addWidget(self.progress_frame)
        
        # Spacer
        layout.addStretch()
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        self.btn_later = QPushButton("Để sau")
        self.btn_later.setMinimumHeight(40)
        self.btn_later.setToolTip("Nhắc lại lần sau khi mở ứng dụng")
        self.btn_later.clicked.connect(self._on_later_clicked)
        
        self.btn_skip = QPushButton("Hủy bỏ")
        self.btn_skip.setMinimumHeight(40)
        self.btn_skip.setToolTip("Bỏ qua phiên bản này, chỉ thông báo khi có phiên bản mới hơn")
        self.btn_skip.clicked.connect(self._on_skip_clicked)
        
        self.btn_update = QPushButton("🔄 Cập nhật ngay")
        self.btn_update.setMinimumHeight(40)
        self.btn_update.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                border-radius: 5px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:pressed {
                background-color: #3d8b40;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.btn_update.clicked.connect(self._on_update_clicked)
        
        button_layout.addWidget(self.btn_later)
        button_layout.addWidget(self.btn_skip)
        button_layout.addStretch()
        button_layout.addWidget(self.btn_update)
        
        layout.addLayout(button_layout)
    
    def _on_update_clicked(self):
        """Handle Update button click."""
        self._set_buttons_enabled(False)
        self.progress_frame.setVisible(True)
        self.progress_label.setText("Đang tải xuống bản cập nhật...")
        self.progress_bar.setValue(0)
        
        # Start download thread
        self.download_thread = DownloadThread(self.update_checker, self)
        self.download_thread.progress_updated.connect(self._on_download_progress)
        self.download_thread.download_finished.connect(self._on_download_finished)
        self.download_thread.error_occurred.connect(self._on_download_error)
        self.download_thread.start()
    
    def _on_skip_clicked(self):
        """Handle Skip button click."""
        reply = QMessageBox.question(
            self,
            "Bỏ qua phiên bản này?",
            f"Bạn có chắc muốn bỏ qua phiên bản {self.release_info.version}?\n\n"
            "Bạn sẽ chỉ được thông báo khi có phiên bản mới hơn.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.skip_requested.emit(self.release_info.version)
            self.accept()
    
    def _on_later_clicked(self):
        """Handle Later button click."""
        self.later_requested.emit()
        self.reject()
    
    def _on_download_progress(self, downloaded: int, total: int):
        """Handle download progress update."""
        if total > 0:
            percent = int((downloaded / total) * 100)
            self.progress_bar.setValue(percent)
            
            # Format sizes
            downloaded_mb = downloaded / (1024 * 1024)
            total_mb = total / (1024 * 1024)
            self.progress_label.setText(
                f"Đang tải xuống... {downloaded_mb:.1f} MB / {total_mb:.1f} MB ({percent}%)"
            )
    
    def _on_download_finished(self, success: bool):
        """Handle download completion."""
        if success:
            self.progress_label.setText("Tải xuống hoàn tất! Đang chuẩn bị cập nhật...")
            self.progress_bar.setValue(100)
            
            # Start update process
            QTimer.singleShot(1000, self._start_update)
        else:
            self._on_download_error("Tải xuống thất bại")
    
    def _on_download_error(self, error: str):
        """Handle download error."""
        self.progress_frame.setVisible(False)
        self._set_buttons_enabled(True)
        
        QMessageBox.critical(
            self,
            "Lỗi tải xuống",
            f"Không thể tải xuống bản cập nhật:\n\n{error}\n\n"
            "Vui lòng kiểm tra kết nối mạng và thử lại."
        )
    
    def _start_update(self):
        """Start the update installation process."""
        self.progress_label.setText("Đang khởi động trình cập nhật...")
        
        # Start update
        if self.update_checker.install_update():
            self.update_requested.emit()
            
            # Show message and close app
            QMessageBox.information(
                self,
                "Cập nhật",
                "Ứng dụng sẽ đóng để hoàn tất cập nhật.\n"
                "Vui lòng chờ trong giây lát..."
            )
            
            # Close application
            self.accept()
            QApplication.instance().quit()
        else:
            QMessageBox.critical(
                self,
                "Lỗi cập nhật",
                "Không thể khởi động trình cập nhật.\n"
                "Vui lòng tải xuống và cài đặt thủ công từ GitHub."
            )
            self._set_buttons_enabled(True)
            self.progress_frame.setVisible(False)
    
    def _set_buttons_enabled(self, enabled: bool):
        """Enable or disable all buttons."""
        self.btn_update.setEnabled(enabled)
        self.btn_skip.setEnabled(enabled)
        self.btn_later.setEnabled(enabled)
    
    def closeEvent(self, event):
        """Handle dialog close."""
        if self.download_thread and self.download_thread.isRunning():
            reply = QMessageBox.question(
                self,
                "Hủy tải xuống?",
                "Đang tải xuống bản cập nhật. Bạn có muốn hủy không?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return
            
            self.download_thread.terminate()
            self.download_thread.wait(3000)
        
        event.accept()


def check_for_updates_async(settings, callback):
    """
    Check for updates asynchronously.
    
    Args:
        settings: Application settings
        callback: Function to call with ReleaseInfo if update available
    
    Returns:
        UpdateCheckThread instance
    """
    checker = UpdateChecker(skipped_version=settings.skipped_version)
    thread = UpdateCheckThread(checker)
    
    def on_update_available(release):
        if release:
            callback(release)
    
    thread.update_available.connect(on_update_available)
    thread.start()
    
    return thread, checker
