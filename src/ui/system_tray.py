"""
System Tray Icon for PJAudio
"""

from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QBrush
from PyQt6.QtCore import Qt

import os


class SystemTrayIcon(QSystemTrayIcon):
    """System tray icon with context menu."""
    
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        
        self._setup_icon()
        self._setup_menu()
        self._connect_signals()
    
    def _setup_icon(self):
        """Setup the tray icon."""
        # Try to load icon from resources
        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "resources", "icons", "app_icon.png"
        )
        
        if os.path.exists(icon_path):
            self.setIcon(QIcon(icon_path))
        else:
            # Create a simple colored icon as fallback
            self.setIcon(self._create_default_icon())
        
        self.setToolTip("PJAudio - Keyword Alert System")
    
    def _create_default_icon(self) -> QIcon:
        """Create a default icon if no icon file exists."""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw a microphone-like icon
        painter.setBrush(QBrush(QColor("#4CAF50")))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(16, 8, 32, 32)
        painter.drawRect(24, 40, 16, 16)
        
        painter.end()
        
        return QIcon(pixmap)
    
    def _setup_menu(self):
        """Setup the context menu."""
        menu = QMenu()
        
        # Show/Hide action
        self.action_show = QAction("Hiện cửa sổ", self)
        self.action_show.triggered.connect(self._toggle_window)
        menu.addAction(self.action_show)
        
        menu.addSeparator()
        
        # Start/Stop listening
        self.action_start = QAction("▶ Bắt đầu lắng nghe", self)
        self.action_start.triggered.connect(self.main_window._start_listening)
        menu.addAction(self.action_start)
        
        self.action_stop = QAction("⏹ Dừng lắng nghe", self)
        self.action_stop.triggered.connect(self.main_window._stop_listening)
        self.action_stop.setEnabled(False)
        menu.addAction(self.action_stop)
        
        menu.addSeparator()
        
        # Exit
        action_exit = QAction("🚪 Thoát", self)
        action_exit.triggered.connect(self.main_window._quit_app)
        menu.addAction(action_exit)
        
        self.setContextMenu(menu)
    
    def _connect_signals(self):
        """Connect signals."""
        self.activated.connect(self._on_activated)
    
    def _on_activated(self, reason):
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._toggle_window()
    
    def _toggle_window(self):
        """Toggle main window visibility."""
        if self.main_window.isVisible():
            self.main_window.hide()
            self.action_show.setText("Hiện cửa sổ")
        else:
            self.main_window.show()
            self.main_window.activateWindow()
            self.main_window.raise_()
            self.action_show.setText("Ẩn cửa sổ")
    
    def update_listening_state(self, is_listening: bool):
        """Update menu actions based on listening state."""
        self.action_start.setEnabled(not is_listening)
        self.action_stop.setEnabled(is_listening)
