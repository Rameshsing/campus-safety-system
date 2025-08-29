"""
Test suite for Campus Safety System
"""

import sys
import os
from pathlib import Path

# Add src directory to path for imports
test_dir = Path(__file__).parent
project_root = test_dir.parent
src_dir = project_root / "src"

if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

# Test configuration
TEST_DATA_DIR = test_dir / "data"
TEST_VIDEOS_DIR = TEST_DATA_DIR / "videos"
TEST_IMAGES_DIR = TEST_DATA_DIR / "images"

# Create test directories if they don't exist
TEST_DATA_DIR.mkdir(exist_ok=True)
TEST_VIDEOS_DIR.mkdir(exist_ok=True)
TEST_IMAGES_DIR.mkdir(exist_ok=True)