#!/usr/bin/env python3
"""
Setup script for Campus Safety System
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def print_header():
    """Print setup header"""
    print("=" * 60)
    print("    Campus Safety System - Setup Script")
    print("=" * 60)
    print()


def check_python_version():
    """Check if Python version is compatible"""
    print("🔍 Checking Python version...")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8 or higher is required!")
        print(f"   Current version: {version.major}.{version.minor}.{version.micro}")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} - Compatible")
    return True


def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    directories = [
        "data/logs",
        "data/models",
        "data/face_database",
        "incidents/clips",
        "incidents/snapshots",
        "incidents/reports",
        "config",
        "tests/data/videos",
        "tests/data/images"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"   ✅ Created: {directory}")


def install_system_dependencies():
    """Install system-level dependencies"""
    print("\n🔧 Checking system dependencies...")
    
    system = platform.system().lower()
    
    if system == "linux":
        print("   Linux detected - You may need to install:")
        print("   sudo apt-get update")
        print("   sudo apt-get install python3-opencv libopencv-dev")
        print("   sudo apt-get install ffmpeg libsm6 libxext6")
        
    elif system == "darwin":  # macOS
        print("   macOS detected - You may need to install:")
        print("   brew install opencv ffmpeg")
        
    elif system == "windows":
        print("   Windows detected - Dependencies will be installed via pip")
    
    print("   ⚠️  Please install system dependencies manually if needed")


def install_python_packages():
    """Install Python packages"""
    print("\n📦 Installing Python packages...")
    
    # Core packages
    core_packages = [
        "opencv-python==4.8.1.78",
        "numpy==1.24.3",
        "PyYAML==6.0.1",
        "Pillow>=10.0.0",
        "psutil>=5.9.0",
        "python-dateutil>=2.8.0",
    ]
    
    # AI/ML packages
    ai_packages = [
        "ultralytics>=8.0.0",
        "deepface>=0.0.79",
        "mediapipe>=0.10.0",
    ]
    
    # Web interface packages
    web_packages = [
        "streamlit>=1.28.0",
        "plotly>=5.15.0",
        "pandas>=2.0.0",
    ]
    
    # Optional packages
    optional_packages = [
        "twilio>=8.5.0",  # For SMS notifications
        "pytest>=7.0.0",  # For testing
        "pytest-cov>=4.0.0",  # For test coverage
    ]
    
    all_packages = core_packages + ai_packages + web_packages + optional_packages
    
    for package in all_packages:
        try:
            print(f"   Installing {package}...")
            subprocess.run([sys.executable, "-m", "pip", "install", package], 
                         check=True, capture_output=True)
            print(f"   ✅ {package}")
        except subprocess.CalledProcessError as e:
            print(f"   ⚠️  Failed to install {package}: {e}")


def download_models():
    """Download AI models"""
    print("\n🤖 Downloading AI models...")
    
    try:
        # Import after installation
        from ultralytics import YOLO
        
        # Download YOLOv8 models
        models = ["yolov8n.pt", "yolov8s.pt"]
        
        for model in models:
            print(f"   Downloading {model}...")
            yolo = YOLO(model)
            print(f"   ✅ {model}")
            
    except ImportError:
        print("   ⚠️  YOLO not available - models will be downloaded on first use")
    except Exception as e:
        print(f"   ⚠️  Error downloading models: {e}")


def create_config_files():
    """Create default configuration files"""
    print("\n⚙️  Creating configuration files...")
    
    # Camera configuration
    camera_config = """cameras:
  cam_01:
    name: "Main Entrance"
    source: 0  # Webcam index or RTSP URL
    resolution: [640, 480]
    fps: 30
    enabled_modules:
      person_detection: true
      face_recognition: false
      violence_detection: true
    zones:
      entrance:
        coordinates: [[0, 0], [640, 0], [640, 480], [0, 480]]
        name: "Main Entrance Area"

  cam_02:
    name: "Lab Area"
    source: 1
    resolution: [640, 480]
    fps: 25
    enabled_modules:
      person_detection: true
      face_recognition: true
      violence_detection: true
    zones:
      lab:
        coordinates: [[100, 100], [540, 100], [540, 380], [100, 380]]
        name: "Laboratory"

system:
  log_level: "INFO"
  max_storage_gb: 10
  retention_days: 90
  frame_buffer_size: 10
  
notifications:
  email:
    enabled: false
    smtp_server: "smtp.gmail.com"
    smtp_port: 587
    username: ""
    password: ""
    recipients: []
  
  sms:
    enabled: false
    twilio_sid: ""
    twilio_token: ""
    from_number: ""
    recipients: []
"""
    
    with open("config/camera_config.yaml", "w") as f:
        f.write(camera_config)
    print("   ✅ config/camera_config.yaml")
    
    # Environment configuration
    env_config = """# Campus Safety System Environment Configuration
# Copy this to .env and fill in your values

# Database
DATABASE_PATH=data/campus_safety.db

# Logging
LOG_LEVEL=INFO
LOG_DIR=data/logs

# Storage
STORAGE_PATH=incidents
MAX_STORAGE_GB=10
RETENTION_DAYS=90

# AI Models
PERSON_DETECTION_THRESHOLD=0.5
FACE_RECOGNITION_THRESHOLD=0.7
VIOLENCE_DETECTION_THRESHOLD=0.7

# Email Notifications (Optional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=
EMAIL_PASSWORD=
NOTIFICATION_EMAILS=

# SMS Notifications (Optional)
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
NOTIFICATION_PHONES=

# Dashboard
DASHBOARD_PORT=8501
DASHBOARD_HOST=localhost
"""
    
    with open("config/.env.example", "w") as f:
        f.write(env_config)
    print("   ✅ config/.env.example")


def create_run_scripts():
    """Create convenience run scripts"""
    print("\n📜 Creating run scripts...")
    
    # Main system runner
    run_system = '''#!/usr/bin/env python3
"""
Run the Campus Safety System
"""

import sys
import os
from pathlib import Path

# Add src to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root / "src"))

if __name__ == "__main__":
    try:
        from src.main import main
        main()
    except KeyboardInterrupt:
        print("\\nSystem stopped by user")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
'''
    
    with open("run_system.py", "w") as f:
        f.write(run_system)
    print("   ✅ run_system.py")
    
    # Dashboard runner
    run_dashboard = '''#!/usr/bin/env python3
"""
Run the Campus Safety Dashboard
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Run Streamlit dashboard"""
    project_root = Path(__file__).parent
    dashboard_path = project_root / "src" / "dashboard" / "app.py"
    
    if not dashboard_path.exists():
        print("❌ Dashboard not found!")
        return
    
    print("🚀 Starting Campus Safety Dashboard...")
    print("   Access at: http://localhost:8501")
    print("   Press Ctrl+C to stop")
    
    try:
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", 
            str(dashboard_path),
            "--server.port", "8501",
            "--server.address", "localhost"
        ])
    except KeyboardInterrupt:
        print("\\n🛑 Dashboard stopped")

if __name__ == "__main__":
    main()
'''
    
    with open("run_dashboard.py", "w") as f:
        f.write(run_dashboard)
    print("   ✅ run_dashboard.py")
    
    # Make scripts executable on Unix systems
    if os.name != 'nt':
        os.chmod("run_system.py", 0o755)
        os.chmod("run_dashboard.py", 0o755)


def verify_installation():
    """Verify installation"""
    print("\n🔍 Verifying installation...")
    
    try:
        # Test core imports
        import cv2
        import numpy as np
        import yaml
        print("   ✅ Core packages working")
        
        # Test AI packages
        try:
            import ultralytics
            print("   ✅ YOLO available")
        except ImportError:
            print("   ⚠️  YOLO not available")
        
        try:
            import deepface
            print("   ✅ DeepFace available")
        except ImportError:
            print("   ⚠️  DeepFace not available")
        
        try:
            import mediapipe
            print("   ✅ MediaPipe available")
        except ImportError:
            print("   ⚠️  MediaPipe not available")
        
        # Test web packages
        try:
            import streamlit
            print("   ✅ Streamlit available")
        except ImportError:
            print("   ⚠️  Streamlit not available")
        
        return True
        
    except ImportError as e:
        print(f"   ❌ Import error: {e}")
        return False


def print_completion_message():
    """Print completion message"""
    print("\n" + "=" * 60)
    print("    🎉 Setup Complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Review config/camera_config.yaml")
    print("2. Copy config/.env.example to .env and configure")
    print("3. Run the system:")
    print("   python run_system.py")
    print("4. Access dashboard:")
    print("   python run_dashboard.py")
    print()
    print("For help, see docs/installation.md")
    print()


def main():
    """Main setup function"""
    print_header()
    
    if not check_python_version():
        return False
    
    create_directories()
    install_system_dependencies()
    install_python_packages()
    download_models()
    create_config_files()
    create_run_scripts()
    
    if verify_installation():
        print_completion_message()
        return True
    else:
        print("\n❌ Setup completed with errors. Check the messages above.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)