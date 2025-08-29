
## 1. README.md

```markdown
# Campus Safety & Surveillance System 🛡️

A comprehensive AI-powered campus safety and surveillance system with real-time monitoring, intelligent detection, and automated alerting capabilities.

![Python](https://img.shields.io/badge/python-v3.8+-blue.svg)
![OpenCV](https://img.shields.io/badge/opencv-4.8.1-green.svg)
![YOLO](https://img.shields.io/badge/yolo-v8-orange.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

## 🚀 Features

### Core Functionality
- **Multi-Camera Support**: Monitor multiple cameras simultaneously
- **AI Detection**: Person, face, violence, and crowd detection
- **Real-time Processing**: Live video analysis with sub-second latency
- **Smart Alerting**: Email and SMS notifications with priority levels
- **Web Dashboard**: Modern Streamlit interface for monitoring and management

### AI Modules
- **Person Detection**: YOLOv8-based person identification with zone filtering
- **Face Recognition**: DeepFace integration with database management
- **Violence Detection**: MediaPipe pose estimation for behavior analysis
- **Object Tracking**: Multi-object tracking with ID persistence

### Data Management
- **SQLite Database**: Incident logging and audit trails
- **File Management**: Automatic clip and snapshot storage
- **Data Retention**: Configurable cleanup and archival policies

## 📸 Screenshots

### Dashboard Overview
- Live monitoring with multiple camera feeds
- Real-time incident alerts and notifications
- System health and performance metrics

### Incident Management
- Comprehensive incident logging and tracking
- Evidence collection with video clips and snapshots
- Automated report generation

## 🏗️ Quick Start

### Prerequisites
- Python 3.8 or higher
- OpenCV-compatible camera or IP camera
- 4GB RAM minimum (8GB recommended)
- 2GB free storage space

### 1. Clone Repository
```bash
git clone https://github.com/your-username/campus-safety-system.git
cd campus-safety-system
```

### 2. Automated Setup (Recommended)
```bash
# Run setup script - installs dependencies and downloads models
python scripts/setup.py
```

### 3. Manual Installation (Alternative)
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create directories
mkdir -p data/logs data/models data/face_database
mkdir -p incidents/clips incidents/snapshots incidents/reports

# Download AI models
python scripts/install_models.py
```

### 4. Configuration

Copy and configure the environment file:
```bash
cp .env.example .env
# Edit .env with your settings
```

Edit camera configuration:
```bash
# Edit config/camera_config.yaml
# Set your camera sources and detection preferences
```

### 5. Run the System

Start the main surveillance system:
```bash
python run_system.py
```

Start the web dashboard (in another terminal):
```bash
python run_dashboard.py
# Access at: http://localhost:8501
```

## 📁 Project Structure

```
campus-safety-system/
├── src/
│   ├── main.py                 # System orchestrator
│   ├── config/                 # Configuration management
│   │   ├── settings.py
│   │   └── camera_config.yaml
│   ├── video/                  # Video processing
│   │   ├── capture.py
│   │   └── stream_handler.py
│   ├── detection/              # AI detection modules
│   │   ├── person_detector.py
│   │   ├── face_detector.py
│   │   └── violence_detector.py
│   ├── tracking/               # Object tracking
│   │   └── object_tracker.py
│   ├── rules/                  # Event rules and policies
│   │   ├── rule_engine.py
│   │   └── policies.py
│   ├── storage/                # Database and file management
│   │   ├── database.py
│   │   └── file_manager.py
│   ├── notifications/          # Email and SMS alerts
│   │   ├── email_handler.py
│   │   └── sms_handler.py
│   ├── dashboard/              # Web interface
│   │   └── app.py
│   └── utils/                  # Utility functions
│       ├── logger.py
│       └── helpers.py
├── tests/                      # Test suite
│   ├── test_detection.py
│   ├── test_tracking.py
│   └── test_rules.py
├── scripts/                    # Setup and deployment scripts
│   ├── setup.py
│   ├── install_models.py
│   └── run_system.py
├── docs/                       # Documentation
│   ├── installation.md
│   ├── configuration.md
│   └── api_reference.md
├── config/                     # Configuration files
├── data/                       # Runtime data and logs
├── incidents/                  # Stored evidence
└── requirements.txt
```

## ⚙️ Configuration

### Camera Setup
Configure cameras in `config/camera_config.yaml`:

```yaml
cameras:
  cam_01:
    name: "Main Entrance"
    source: 0  # Webcam index or RTSP URL
    resolution: [640, 480]
    fps: 30
    enabled_modules:
      person_detection: true
      face_recognition: false
      violence_detection: true
```

### Security Policies
Choose from pre-built security levels:
- **Minimal**: Basic violence detection only
- **Standard**: Balanced monitoring (default)
- **Strict**: High sensitivity alerts
- **Maximum**: Comprehensive surveillance

### Notifications
Configure email and SMS alerts in `.env`:
```env
# Email settings
SMTP_SERVER=smtp.gmail.com
EMAIL_USERNAME=your-email@gmail.com
EMAIL_PASSWORD=your-app-password

# SMS settings (Twilio)
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
```

## 🤖 AI Models

The system uses state-of-the-art AI models:

- **YOLOv8**: Fast and accurate person detection
- **DeepFace**: Face recognition with multiple backend models
- **MediaPipe**: Real-time pose estimation for violence detection

Models are automatically downloaded on first run or via:
```bash
python scripts/install_models.py
```

## 📊 Dashboard Features

Access the web dashboard at `http://localhost:8501`:

- **Live Monitoring**: Real-time camera feeds and detection results
- **Incident Management**: Review, resolve, and export incidents
- **Rule Configuration**: Customize detection rules and policies
- **System Status**: Monitor system health and performance
- **Analytics**: View trends and generate reports

## 🔧 Advanced Configuration

### Performance Optimization
```yaml
# High-performance setup
system:
  max_processing_threads: 8
  frame_buffer_size: 30
  gpu_enabled: true

# Low-resource setup  
system:
  max_processing_threads: 2
  frame_buffer_size: 5
  gpu_enabled: false
```

### Custom Detection Zones
```yaml
zones:
  entrance:
    coordinates: [[100, 100], [500, 100], [500, 400], [100, 400]]
    name: "Main Entrance"
    
  restricted_area:
    coordinates: [[200, 200], [400, 200], [400, 350], [200, 350]]
    name: "Restricted Zone"
    priority: "high"
```

## 🧪 Testing

Run the test suite:
```bash
# Run all tests
python -m pytest tests/

# Run with coverage
python -m pytest tests/ --cov=src

# Run specific test module
python -m pytest tests/test_detection.py -v
```

## 📈 Performance

### System Requirements
- **CPU**: Multi-core recommended for real-time processing
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: SSD recommended for video clip storage
- **GPU**: Optional NVIDIA GPU for enhanced performance

### Optimization Tips
- Use YOLOv8n (nano) for fastest detection
- Reduce camera resolution for better performance
- Adjust detection confidence thresholds
- Enable GPU acceleration when available

## 🔐 Security & Privacy

### Data Protection
- Local storage of all surveillance data
- Encrypted database connections
- Secure API endpoints
- Configurable user authentication

### Privacy Compliance
- Configurable data retention periods
- Automatic file cleanup
- Audit logging for all actions
- Face database management tools

## 🐛 Troubleshooting

### Common Issues

**Camera Connection Failures**
```bash
# Check camera permissions
ls /dev/video*
# Test camera access
python -c "import cv2; cap = cv2.VideoCapture(0); print(cap.isOpened())"
```

**AI Model Loading Issues**
```bash
# Check model downloads
ls data/models/
# Manual model download
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

**Dashboard Not Loading**
```bash
# Check Streamlit installation
streamlit --version
# Clear cache
streamlit cache clear
```

See [docs/installation.md](docs/installation.md) for detailed troubleshooting.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup
```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests before committing
python -m pytest tests/

# Run code formatting
black src/ tests/
flake8 src/ tests/
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **YOLOv8**: [Ultralytics](https://github.com/ultralytics/ultralytics) for object detection
- **DeepFace**: [serengil](https://github.com/serengil/deepface) for face recognition
- **MediaPipe**: [Google](https://github.com/google/mediapipe) for pose estimation
- **Streamlit**: For the web dashboard framework

## 📞 Support

For questions and support:
- 📖 [Documentation](docs/)
- 🐛 [Issues](https://github.com/your-username/campus-safety-system/issues)
- 💬 [Discussions](https://github.com/your-username/campus-safety-system/discussions)

## 🗺️ Roadmap

- [ ] Mobile app for remote monitoring
- [ ] Advanced analytics and reporting
- [ ] Integration with external security systems
- [ ] Cloud deployment support
- [ ] Multi-language support
- [ ] Advanced ML model training tools

---

**Built for Campus Safety** 🛡️ | **Powered by AI** 🤖 | **Open Source** 💻

**Made with ❤️ for hackathons and real-world security applications**
```