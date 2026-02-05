"""
PJAudio - Keyword Alert System
Setup script for packaging and distribution
"""

from setuptools import setup, find_packages
import os

# Read README
with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

# Read requirements
def read_requirements(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="pjaudio",
    version="1.0.0",
    author="Kian-LEEN",
    author_email="cp.enderboy@gmail.com",
    description="PJAudio (sound-detector) - Keyword Alert System for Windows",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Kian-LEEN/sound-detector",
    project_urls={
        "Bug Tracker": "https://github.com/Kian-LEEN/sound-detector/issues",
        "Documentation": "https://github.com/Kian-LEEN/sound-detector#readme",
        "Source Code": "https://github.com/Kian-LEEN/sound-detector",
        "Author": "https://github.com/Kian-LEEN",
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Multimedia :: Sound/Audio :: Speech",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Environment :: Win32 (MS Windows)",
        "Environment :: X11 Applications :: Qt",
    ],
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.10",
    install_requires=[
        "PyQt6>=6.5.0",
        "PyAudioWPatch>=0.2.12.6",
        "sounddevice>=0.4.6",
        "numpy>=1.24.0",
        "faster-whisper>=1.0.0",
        "pydub>=0.25.1",
    ],
    extras_require={
        "cuda": [
            "nvidia-cublas-cu12",
            "nvidia-cudnn-cu12",
        ],
        "dev": [
            "pytest>=7.0.0",
            "pyinstaller>=6.0.0",
        ],
    },
    entry_points={
        "gui_scripts": [
            "pjaudio=main:main",
        ],
    },
    include_package_data=True,
    package_data={
        "": [
            "resources/icons/*",
            "resources/sounds/*",
            "resources/styles/*",
        ],
    },
)
