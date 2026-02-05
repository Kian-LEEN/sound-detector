"""
Cleanup Script for PJAudio
Removes all build artifacts and cache files
"""

import os
import shutil
from pathlib import Path


def get_project_root() -> Path:
    """Get project root directory."""
    return Path(__file__).parent.parent


def clean_all():
    """Remove all build artifacts and cache files."""
    project_root = get_project_root()
    
    print("=" * 50)
    print("PJAudio Cleanup Script")
    print("=" * 50)
    
    # Directories to remove
    dirs_to_clean = [
        "build",
        "dist", 
        "output",
        "*.egg-info",
    ]
    
    # Clean directories
    for pattern in dirs_to_clean:
        if "*" in pattern:
            for dir_path in project_root.glob(pattern):
                if dir_path.is_dir():
                    print(f"Removing: {dir_path}")
                    shutil.rmtree(dir_path)
        else:
            dir_path = project_root / pattern
            if dir_path.exists():
                print(f"Removing: {dir_path}")
                shutil.rmtree(dir_path)
    
    # Clean __pycache__ directories
    for pycache in project_root.rglob("__pycache__"):
        print(f"Removing: {pycache}")
        shutil.rmtree(pycache)
    
    # Clean .pyc files
    for pyc in project_root.rglob("*.pyc"):
        print(f"Removing: {pyc}")
        pyc.unlink()
    
    # Clean .pyo files
    for pyo in project_root.rglob("*.pyo"):
        print(f"Removing: {pyo}")
        pyo.unlink()
    
    # Clean pytest cache
    for pytest_cache in project_root.rglob(".pytest_cache"):
        print(f"Removing: {pytest_cache}")
        shutil.rmtree(pytest_cache)
    
    # Clean mypy cache
    for mypy_cache in project_root.rglob(".mypy_cache"):
        print(f"Removing: {mypy_cache}")
        shutil.rmtree(mypy_cache)
    
    print("\n" + "=" * 50)
    print("Cleanup completed!")
    print("=" * 50)


def main():
    """Main entry point."""
    clean_all()


if __name__ == "__main__":
    main()
