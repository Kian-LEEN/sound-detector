"""
Build Script for PJAudio
Creates standalone executable using PyInstaller
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent


def clean_build_dirs():
    """Clean previous build directories."""
    project_root = get_project_root()
    
    dirs_to_clean = ["build", "dist", "output"]
    
    for dir_name in dirs_to_clean:
        dir_path = project_root / dir_name
        if dir_path.exists():
            print(f"Cleaning {dir_path}...")
            shutil.rmtree(dir_path)
    
    # Clean __pycache__ directories
    for pycache in project_root.rglob("__pycache__"):
        print(f"Cleaning {pycache}...")
        shutil.rmtree(pycache)


def create_spec_file() -> str:
    """Create PyInstaller spec file."""
    project_root = get_project_root()
    src_dir = project_root / "src"
    resources_dir = src_dir / "resources"
    
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect faster-whisper data files
datas = [
    (r'{resources_dir}', 'resources'),
]

# Collect hidden imports for faster-whisper
hiddenimports = [
    'faster_whisper',
    'ctranslate2',
    'huggingface_hub',
    'tokenizers',
    'numpy',
    'PyQt6',
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
]

a = Analysis(
    [r'{src_dir / "main.py"}'],
    pathex=[r'{src_dir}'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PJAudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=r'{resources_dir / "icons" / "app_icon.ico"}' if (resources_dir / "icons" / "app_icon.ico").exists() else None,
)
'''
    
    spec_path = project_root / "PJAudio.spec"
    with open(spec_path, "w", encoding="utf-8") as f:
        f.write(spec_content)
    
    return str(spec_path)


def build_executable():
    """Build the executable using PyInstaller."""
    project_root = get_project_root()
    
    print("=" * 50)
    print("PJAudio Build Script")
    print("=" * 50)
    
    # Clean previous builds
    print("\n[1/3] Cleaning previous builds...")
    clean_build_dirs()
    
    # Use existing spec file or create new one
    spec_path = project_root / "PJAudio.spec"
    if spec_path.exists():
        print(f"\n[2/3] Using existing spec file: {spec_path}")
    else:
        print("\n[2/3] Creating PyInstaller spec file...")
        spec_path = create_spec_file()
        print(f"Created: {spec_path}")
    
    # Run PyInstaller
    print("\n[3/3] Running PyInstaller...")
    try:
        subprocess.run(
            [sys.executable, "-m", "PyInstaller", str(spec_path), "--clean"],
            check=True,
            cwd=project_root
        )
    except subprocess.CalledProcessError as e:
        print(f"Error running PyInstaller: {e}")
        return False
    
    # Move output
    print("\nOrganizing output...")
    dist_dir = project_root / "dist"
    output_dir = project_root / "output"
    output_dir.mkdir(exist_ok=True)
    
    exe_path = dist_dir / "PJAudio.exe"
    if exe_path.exists():
        target_path = output_dir / "PJAudio.exe"
        shutil.copy2(exe_path, target_path)
        print(f"Executable created: {target_path}")
        
        # Get file size
        size_mb = target_path.stat().st_size / (1024 * 1024)
        print(f"File size: {size_mb:.2f} MB")
    else:
        print("Error: Executable not found!")
        return False
    
    print("\n" + "=" * 50)
    print("Build completed successfully!")
    print("=" * 50)
    print(f"\nOutput directory: {output_dir}")
    print("\nNext steps:")
    print("1. Test the executable: output/PJAudio.exe")
    print("2. Create installer: Open scripts/installer.iss in Inno Setup")
    
    return True


def main():
    """Main entry point."""
    success = build_executable()
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
