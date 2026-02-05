# PJAudio (sound-detector)

> **Keyword Alert System** - Hệ thống cảnh báo từ khóa

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows-blue.svg)
![Version](https://img.shields.io/badge/Version-1.0.0-green.svg)

Ứng dụng lắng nghe âm thanh hệ thống và phát cảnh báo khi phát hiện từ khóa được chỉ định. Hữu ích cho các cuộc họp online (Google Meet, Zoom, Teams) hoặc khi xem video.

## ✨ Tính năng

- 🎤 Lắng nghe âm thanh hệ thống (system audio loopback)
- 🗣️ Nhận dạng giọng nói đa ngôn ngữ (Tiếng Việt, Tiếng Anh, ...)
- 🔔 Phát cảnh báo khi phát hiện từ khóa
- 🚀 Tận dụng GPU (CUDA) để xử lý nhanh hơn
- 💻 Giao diện thân thiện, chạy nền trong system tray
- ⚙️ Tùy chỉnh từ khóa và cài đặt
- 🔄 Tự động kiểm tra và cập nhật phiên bản mới

## 📋 Yêu cầu hệ thống

- Windows 10/11
- Python 3.10 trở lên
- (Tùy chọn) NVIDIA GPU với CUDA để tăng tốc

## 🚀 Cài đặt từ mã nguồn

### 1. Clone repository

```bash
git clone https://github.com/Kian-LEEN/sound-detector.git
cd sound-detector
```

### 2. Tạo môi trường ảo

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Cài đặt dependencies

**Với GPU (CUDA):**
```bash
pip install -r requirements-cuda.txt
```

**Không có GPU:**
```bash
pip install -r requirements.txt
```

### 4. Chạy ứng dụng

```bash
python src/main.py
```

## 📦 Build Installer

### Yêu cầu
- Inno Setup 6 (tải từ https://jrsoftware.org/isinfo.php)

### Build

```bash
# Build executable
python scripts/build.py

# Tạo installer (sau khi build xong)
# Mở scripts/installer.iss bằng Inno Setup và compile
```

## 🎯 Cách sử dụng

1. Khởi động ứng dụng
2. Thêm từ khóa cần theo dõi (mặc định: "Khánh", "Lê Nam Khánh")
3. Chọn ngôn ngữ nhận dạng
4. Nhấn "Bắt đầu lắng nghe"
5. Ứng dụng sẽ chạy nền và phát cảnh báo khi phát hiện từ khóa

## ⚙️ Cấu hình

File cấu hình được lưu tại: `%APPDATA%/PJAudio/config.json`

```json
{
  "keywords": ["Khánh", "Lê Nam Khánh"],
  "language": "vi",
  "use_gpu": true,
  "model_size": "base",
  "alert_sound": "default",
  "alert_volume": 100,
  "sensitivity": 0.6
}
```

## 🏗️ Cấu trúc Project

```
sound-detector/
├── src/
│   ├── main.py              # Entry point
│   ├── app.py               # Main application
│   ├── config/
│   │   └── settings.py      # Cấu hình ứng dụng
│   ├── core/
│   │   ├── audio_capture.py # Capture system audio
│   │   ├── speech_recognition.py
│   │   ├── keyword_detector.py
│   │   ├── alert_manager.py
│   │   └── updater.py       # Auto-update module
│   ├── ui/
│   │   ├── main_window.py   # Cửa sổ chính
│   │   ├── settings_dialog.py
│   │   ├── system_tray.py   # System tray icon
│   │   └── update_dialog.py # Dialog cập nhật
│   ├── utils/
│   │   └── helpers.py
│   └── resources/
│       ├── icons/
│       ├── sounds/
│       └── styles/
├── scripts/
│   ├── build.py             # Build executable
│   ├── clean.py             # Cleanup script
│   ├── generate_icons.py
│   ├── generate_sounds.py
│   └── installer.iss
├── tests/
├── requirements.txt
├── requirements-cuda.txt
├── pyproject.toml
├── PJAudio.spec
└── README.md
```

## 📝 License

MIT License - xem file [LICENSE](LICENSE) để biết thêm chi tiết.

## 👤 Tác giả

**Kian-LEEN**
- GitHub: [@Kian-LEEN](https://github.com/Kian-LEEN)
- Email: cp.enderboy@gmail.com

## 🤝 Đóng góp

Mọi đóng góp đều được chào đón! Hãy tạo [issue](https://github.com/Kian-LEEN/sound-detector/issues) hoặc [pull request](https://github.com/Kian-LEEN/sound-detector/pulls).

## ⭐ Ủng hộ

Nếu dự án này hữu ích với bạn, hãy cho một ⭐ trên GitHub!
