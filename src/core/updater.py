"""
Auto-updater module for PJAudio
Checks GitHub releases for new versions and handles automatic updates.
"""

import os
import sys
import json
import shutil
import subprocess
import tempfile
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass
from urllib import request
from urllib.error import URLError, HTTPError
import re


# GitHub repository information
GITHUB_OWNER = "Kian-LEEN"
GITHUB_REPO = "sound-detector"
GITHUB_API_URL = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"

# Current version - should match pyproject.toml
CURRENT_VERSION = "1.0.0"


@dataclass
class ReleaseInfo:
    """Information about a GitHub release."""
    version: str
    tag_name: str
    name: str
    body: str  # Release notes
    download_url: str
    asset_name: str
    published_at: str
    html_url: str


def parse_version(version_str: str) -> Tuple[int, ...]:
    """
    Parse version string to tuple for comparison.
    
    Examples:
        "1.0.0" -> (1, 0, 0)
        "v1.2.3" -> (1, 2, 3)
        "2.0.0-beta" -> (2, 0, 0)
    """
    # Remove 'v' prefix if present
    version_str = version_str.lstrip('v').lstrip('V')
    
    # Remove any suffix like -beta, -alpha, -rc1
    version_str = re.split(r'[-+]', version_str)[0]
    
    # Split by '.' and convert to integers
    try:
        parts = [int(p) for p in version_str.split('.')]
        # Pad to at least 3 parts
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts)
    except ValueError:
        return (0, 0, 0)


def compare_versions(version1: str, version2: str) -> int:
    """
    Compare two version strings.
    
    Returns:
        -1 if version1 < version2
         0 if version1 == version2
         1 if version1 > version2
    """
    v1 = parse_version(version1)
    v2 = parse_version(version2)
    
    if v1 < v2:
        return -1
    elif v1 > v2:
        return 1
    else:
        return 0


def is_newer_version(remote_version: str, current_version: str = CURRENT_VERSION) -> bool:
    """Check if remote version is newer than current version."""
    return compare_versions(remote_version, current_version) > 0


def fetch_latest_release() -> Optional[ReleaseInfo]:
    """
    Fetch latest release information from GitHub API.
    
    Returns:
        ReleaseInfo if successful, None otherwise
    """
    try:
        req = request.Request(
            GITHUB_API_URL,
            headers={
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': f'PJAudio/{CURRENT_VERSION}'
            }
        )
        
        with request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
        
        # Find Windows executable in assets
        download_url = ""
        asset_name = ""
        
        for asset in data.get('assets', []):
            name = asset.get('name', '')
            # Look for Windows installer or executable
            if name.endswith('.exe') or name.endswith('.msi') or name.endswith('.zip'):
                download_url = asset.get('browser_download_url', '')
                asset_name = name
                break
        
        if not download_url:
            # Fallback to zipball if no assets
            download_url = data.get('zipball_url', '')
            asset_name = f"{GITHUB_REPO}-{data.get('tag_name', 'latest')}.zip"
        
        return ReleaseInfo(
            version=data.get('tag_name', '').lstrip('v'),
            tag_name=data.get('tag_name', ''),
            name=data.get('name', ''),
            body=data.get('body', ''),
            download_url=download_url,
            asset_name=asset_name,
            published_at=data.get('published_at', ''),
            html_url=data.get('html_url', '')
        )
        
    except HTTPError as e:
        print(f"HTTP Error fetching release info: {e.code} - {e.reason}")
        return None
    except URLError as e:
        print(f"URL Error fetching release info: {e.reason}")
        return None
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return None
    except Exception as e:
        print(f"Error fetching release info: {e}")
        return None


def download_update(release: ReleaseInfo, progress_callback=None) -> Optional[str]:
    """
    Download update file from GitHub.
    
    Args:
        release: Release information
        progress_callback: Optional callback function(downloaded, total) for progress
        
    Returns:
        Path to downloaded file if successful, None otherwise
    """
    if not release.download_url:
        print("No download URL available")
        return None
    
    try:
        # Create temp directory for download
        temp_dir = os.path.join(tempfile.gettempdir(), "PJAudio_Update")
        os.makedirs(temp_dir, exist_ok=True)
        
        download_path = os.path.join(temp_dir, release.asset_name)
        
        # Download with progress
        req = request.Request(
            release.download_url,
            headers={'User-Agent': f'PJAudio/{CURRENT_VERSION}'}
        )
        
        with request.urlopen(req, timeout=60) as response:
            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0
            chunk_size = 8192
            
            with open(download_path, 'wb') as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    
                    if progress_callback and total_size > 0:
                        progress_callback(downloaded, total_size)
        
        return download_path
        
    except Exception as e:
        print(f"Error downloading update: {e}")
        return None


def create_update_script(installer_path: str) -> str:
    """
    Create a batch script to run after app closes to complete update.
    
    Args:
        installer_path: Path to the downloaded installer
        
    Returns:
        Path to the created batch script
    """
    temp_dir = os.path.join(tempfile.gettempdir(), "PJAudio_Update")
    script_path = os.path.join(temp_dir, "update.bat")
    
    # Get current app path
    if getattr(sys, 'frozen', False):
        app_path = sys.executable
        app_dir = os.path.dirname(app_path)
    else:
        app_path = sys.executable
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    # Create batch script
    script_content = f'''@echo off
echo PJAudio - Đang cập nhật...
echo.

REM Đợi ứng dụng đóng hoàn toàn
timeout /t 3 /nobreak > nul

REM Kiểm tra file cài đặt
if not exist "{installer_path}" (
    echo Lỗi: Không tìm thấy file cài đặt!
    pause
    exit /b 1
)

REM Chạy file cài đặt
echo Đang chạy trình cài đặt...
if /i "{installer_path}" == "*.exe" (
    start "" /wait "{installer_path}" /SILENT /NORESTART
) else if /i "{installer_path}" == "*.msi" (
    msiexec /i "{installer_path}" /quiet /norestart
) else (
    start "" "{installer_path}"
)

REM Khởi động lại ứng dụng sau khi cài đặt
echo.
echo Cập nhật hoàn tất! Đang khởi động lại ứng dụng...
timeout /t 2 /nobreak > nul

REM Tìm và chạy ứng dụng mới
if exist "{app_path}" (
    start "" "{app_path}"
) else (
    echo Không tìm thấy ứng dụng. Vui lòng khởi động thủ công.
    pause
)

REM Dọn dẹp
del /q "{installer_path}" 2>nul
exit
'''
    
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)
    
    return script_path


def run_update(installer_path: str) -> bool:
    """
    Start the update process and close the application.
    
    Args:
        installer_path: Path to downloaded installer
        
    Returns:
        True if update script was started successfully
    """
    try:
        script_path = create_update_script(installer_path)
        
        # Start update script
        subprocess.Popen(
            ['cmd', '/c', script_path],
            creationflags=subprocess.CREATE_NEW_CONSOLE | subprocess.DETACHED_PROCESS,
            close_fds=True
        )
        
        return True
        
    except Exception as e:
        print(f"Error starting update: {e}")
        return False


class UpdateChecker:
    """
    Class to manage update checking and installation.
    Designed to work with Qt signals for UI integration.
    """
    
    def __init__(self, skipped_version: str = ""):
        self.skipped_version = skipped_version
        self.latest_release: Optional[ReleaseInfo] = None
        self._download_path: Optional[str] = None
    
    def check_for_updates(self) -> Optional[ReleaseInfo]:
        """
        Check for available updates.
        
        Returns:
            ReleaseInfo if update available, None otherwise
        """
        self.latest_release = fetch_latest_release()
        
        if self.latest_release is None:
            return None
        
        # Check if this version should be skipped
        if self.skipped_version and self.latest_release.version == self.skipped_version:
            print(f"Version {self.skipped_version} was skipped by user")
            return None
        
        # Check if newer
        if is_newer_version(self.latest_release.version):
            return self.latest_release
        
        return None
    
    def download_update(self, progress_callback=None) -> bool:
        """
        Download the latest update.
        
        Args:
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if download successful
        """
        if self.latest_release is None:
            return False
        
        self._download_path = download_update(self.latest_release, progress_callback)
        return self._download_path is not None
    
    def install_update(self) -> bool:
        """
        Install the downloaded update.
        
        Returns:
            True if update process started successfully
        """
        if self._download_path is None:
            return False
        
        return run_update(self._download_path)
    
    @property
    def current_version(self) -> str:
        return CURRENT_VERSION
    
    @property
    def download_path(self) -> Optional[str]:
        return self._download_path


def get_current_version() -> str:
    """Get current application version."""
    return CURRENT_VERSION
