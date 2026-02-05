"""
PJAudio - Keyword Alert System
Entry point for the application
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import main

if __name__ == "__main__":
    sys.exit(main())
