# Installation Guide

## Prerequisites

### System Requirements
- **Operating System**: Windows 10+, macOS 10.14+, or Ubuntu 18.04+
- **Python**: 3.8 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 2GB free space minimum
- **Camera**: USB webcam or IP camera (for live monitoring)

### Hardware Recommendations
- **CPU**: Multi-core processor (Intel i5/AMD Ryzen 5 or better)
- **GPU**: NVIDIA GPU with CUDA support (optional, for enhanced performance)
- **Storage**: SSD recommended for video storage

## Quick Installation

### Option 1: Automated Setup (Recommended)
```bash
# Clone the repository
git clone <repository-url>
cd campus-safety-system

# Run setup script
python scripts/setup.py
```

### Option 2: Manual Installation

#### Step 1: Create Virtual Environment
```bash
# Create virtual environment
python -m venv campus-safety-env

# Activate virtual environment
# On Windows:
campus-safety-env\Scripts\activate
# On macOS/Linux:
source campus-safety-env/bin/activate
```

#### Step 2: Install Dependencies
```bash
# Upgrade pip
pip install --upgrade pip

# Install core packages
pip install opencv-python numpy PyYAML Pillow psutil python-dateutil

# Install AI/ML packages
pip install ultralytics deepface mediapipe

# Install web interface packages
pip install streamlit plotly pandas

# Install optional packages
pip install twilio pytest pytest-cov
```

#### Step 3: Create Directories
```bash
mkdir -p data/logs data/models data/face_database
mkdir -p incidents/clips incidents/snapshots incidents/reports
mkdir -p config tests/data/videos tests/data/images
```

#### Step 4: Download AI Models
```bash
python scripts/install_models.py
```

## System-Specific Installation

### Windows
```powershell
# Install Microsoft Visual C++ Build Tools if not already installed
# Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

# Install Python packages
pip install opencv-python numpy PyYAML ultralytics deepface mediapipe streamlit
```

### macOS
```bash
# Install Homebrew if not already installed
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install system dependencies
brew install opencv ffmpeg

# Install Python packages
pip install opencv-python numpy PyYAML ultralytics deepface mediapipe streamlit
```

### Ubuntu/Debian
```bash
# Update system packages
sudo apt update

# Install system dependencies
sudo apt install python3-dev python3-pip python3-opencv libopencv-dev
sudo apt install ffmpeg libsm6 libxext6 libfontconfig1 libxrender1

# Install Python packages
pip3 install opencv-python numpy PyYAML ultralytics deepface mediapipe streamlit