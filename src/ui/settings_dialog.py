"""
Settings Dialog for PJAudio
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
    QWidget, QFormLayout, QLineEdit, QComboBox,
    QCheckBox, QSpinBox, QSlider, QPushButton,
    QLabel, QGroupBox, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt

from config.settings import Settings


class SettingsDialog(QDialog):
    """Settings configuration dialog."""
    
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        
        self.setWindowTitle("Cài đặt - PJAudio")
        self.setMinimumSize(500, 400)
        
        self._setup_ui()
        self._load_settings()
    
    def _setup_ui(self):
        """Setup the dialog UI."""
        layout = QVBoxLayout(self)
        
        # Tab widget
        tabs = QTabWidget()
        
        # General tab
        general_tab = QWidget()
        general_layout = QVBoxLayout(general_tab)
        
        # Speech recognition settings
        sr_group = QGroupBox("Nhận dạng giọng nói")
        sr_layout = QFormLayout(sr_group)
        
        self.combo_language = QComboBox()
        self.combo_language.addItems(["Tiếng Việt", "English", "Tự động"])
        sr_layout.addRow("Ngôn ngữ:", self.combo_language)
        
        self.combo_model = QComboBox()
        self.combo_model.addItems(["tiny", "base", "small", "medium", "large"])
        self.combo_model.setToolTip(
            "tiny: Nhanh nhất, độ chính xác thấp\n"
            "base: Cân bằng (khuyến nghị)\n"
            "small: Tốt hơn, cần nhiều RAM hơn\n"
            "medium: Rất tốt, cần GPU\n"
            "large: Tốt nhất, yêu cầu GPU mạnh"
        )
        sr_layout.addRow("Model:", self.combo_model)
        
        self.check_gpu = QCheckBox("Sử dụng GPU (CUDA) nếu có")
        sr_layout.addRow("", self.check_gpu)
        
        self.spin_sensitivity = QSpinBox()
        self.spin_sensitivity.setRange(1, 100)
        self.spin_sensitivity.setSuffix("%")
        sr_layout.addRow("Độ nhạy:", self.spin_sensitivity)
        
        general_layout.addWidget(sr_group)
        
        # Audio settings
        audio_group = QGroupBox("Âm thanh")
        audio_layout = QFormLayout(audio_group)
        
        self.combo_sample_rate = QComboBox()
        self.combo_sample_rate.addItems(["16000", "22050", "44100", "48000"])
        audio_layout.addRow("Sample Rate:", self.combo_sample_rate)
        
        self.spin_chunk = QSpinBox()
        self.spin_chunk.setRange(1, 10)
        self.spin_chunk.setSuffix(" giây")
        audio_layout.addRow("Độ dài chunk:", self.spin_chunk)
        
        general_layout.addWidget(audio_group)
        general_layout.addStretch()
        
        tabs.addTab(general_tab, "Chung")
        
        # Alert tab
        alert_tab = QWidget()
        alert_layout = QVBoxLayout(alert_tab)
        
        alert_group = QGroupBox("Cài đặt cảnh báo")
        alert_form = QFormLayout(alert_group)
        
        self.combo_sound = QComboBox()
        self.combo_sound.addItems(["Mặc định", "Ring Ring", "Ding Dong", "Tùy chọn..."])
        alert_form.addRow("Âm thanh:", self.combo_sound)
        
        vol_layout = QHBoxLayout()
        self.slider_volume = QSlider(Qt.Orientation.Horizontal)
        self.slider_volume.setRange(0, 100)
        self.label_volume = QLabel("100%")
        vol_layout.addWidget(self.slider_volume)
        vol_layout.addWidget(self.label_volume)
        alert_form.addRow("Âm lượng:", vol_layout)
        
        self.spin_repeat = QSpinBox()
        self.spin_repeat.setRange(1, 10)
        alert_form.addRow("Số lần lặp:", self.spin_repeat)
        
        alert_layout.addWidget(alert_group)
        alert_layout.addStretch()
        
        tabs.addTab(alert_tab, "Cảnh báo")
        
        # Startup tab
        startup_tab = QWidget()
        startup_layout = QVBoxLayout(startup_tab)
        
        startup_group = QGroupBox("Khởi động")
        startup_form = QFormLayout(startup_group)
        
        self.check_start_windows = QCheckBox("Khởi động cùng Windows")
        startup_form.addRow("", self.check_start_windows)
        
        self.check_start_minimized = QCheckBox("Khởi động ở chế độ thu nhỏ")
        startup_form.addRow("", self.check_start_minimized)
        
        self.check_minimize_tray = QCheckBox("Thu nhỏ vào khay hệ thống khi đóng")
        startup_form.addRow("", self.check_minimize_tray)
        
        startup_layout.addWidget(startup_group)
        startup_layout.addStretch()
        
        tabs.addTab(startup_tab, "Khởi động")
        
        layout.addWidget(tabs)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_reset = QPushButton("Đặt lại mặc định")
        btn_reset.clicked.connect(self._reset_settings)
        btn_layout.addWidget(btn_reset)
        
        btn_cancel = QPushButton("Hủy")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        
        btn_save = QPushButton("Lưu")
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._save_settings)
        btn_layout.addWidget(btn_save)
        
        layout.addLayout(btn_layout)
        
        # Connect signals
        self.slider_volume.valueChanged.connect(
            lambda v: self.label_volume.setText(f"{v}%")
        )
    
    def _load_settings(self):
        """Load current settings to UI."""
        # Language
        lang_map = {"vi": 0, "en": 1, "auto": 2}
        self.combo_language.setCurrentIndex(lang_map.get(self.settings.language, 0))
        
        # Model
        self.combo_model.setCurrentText(self.settings.model_size)
        
        # GPU
        self.check_gpu.setChecked(self.settings.use_gpu)
        
        # Sensitivity
        self.spin_sensitivity.setValue(int(self.settings.sensitivity * 100))
        
        # Sample rate
        self.combo_sample_rate.setCurrentText(str(self.settings.sample_rate))
        
        # Chunk duration
        self.spin_chunk.setValue(int(self.settings.chunk_duration))
        
        # Volume
        self.slider_volume.setValue(self.settings.alert_volume)
        
        # Repeat
        self.spin_repeat.setValue(self.settings.alert_repeat)
        
        # Startup
        self.check_start_windows.setChecked(self.settings.start_with_windows)
        self.check_start_minimized.setChecked(self.settings.start_minimized)
        self.check_minimize_tray.setChecked(self.settings.minimize_to_tray)
    
    def _save_settings(self):
        """Save settings from UI."""
        # Language
        lang_map = {0: "vi", 1: "en", 2: "auto"}
        self.settings.language = lang_map.get(self.combo_language.currentIndex(), "vi")
        
        # Model
        self.settings.model_size = self.combo_model.currentText()
        
        # GPU
        self.settings.use_gpu = self.check_gpu.isChecked()
        
        # Sensitivity
        self.settings.sensitivity = self.spin_sensitivity.value() / 100.0
        
        # Sample rate
        self.settings.sample_rate = int(self.combo_sample_rate.currentText())
        
        # Chunk duration
        self.settings.chunk_duration = float(self.spin_chunk.value())
        
        # Volume
        self.settings.alert_volume = self.slider_volume.value()
        
        # Repeat
        self.settings.alert_repeat = self.spin_repeat.value()
        
        # Startup
        self.settings.start_with_windows = self.check_start_windows.isChecked()
        self.settings.start_minimized = self.check_start_minimized.isChecked()
        self.settings.minimize_to_tray = self.check_minimize_tray.isChecked()
        
        self.settings.save()
        self.accept()
    
    def _reset_settings(self):
        """Reset to default settings."""
        reply = QMessageBox.question(
            self,
            "Xác nhận",
            "Bạn có chắc muốn đặt lại tất cả cài đặt về mặc định?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.settings.reset()
            self._load_settings()
