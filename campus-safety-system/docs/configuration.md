## Configuration

### Camera Configuration
Create `config/camera_config.yaml`:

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
    zones:
      entrance:
        coordinates: [[0, 0], [640, 0], [640, 480], [0, 480]]
        name: "Main Entrance Area"

system:
  log_level: "INFO"
  max_storage_gb: 10
  retention_days: 90
```

### Environment Variables
Create `.env` file:

```env
# Database
DATABASE_PATH=data/campus_safety.db

# Logging
LOG_LEVEL=INFO
LOG_DIR=data/logs

# AI Models
PERSON_DETECTION_THRESHOLD=0.5
FACE_RECOGNITION_THRESHOLD=0.7
VIOLENCE_DETECTION_THRESHOLD=0.7

# Email Notifications (Optional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_USERNAME=your-email@example.com
EMAIL_PASSWORD=your-password

# SMS Notifications (Optional)
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_PHONE_NUMBER=+1234567890
```

## Verification

### Test Installation
```bash
# Run system tests
python -m pytest tests/

# Test camera access
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera:', cap.isOpened())"

# Test AI models
python scripts/install_models.py
```

### Run System
```bash
# Start main system
python run_system.py

# Start dashboard (in separate terminal)
python run_dashboard.py
```

## Troubleshooting

### Common Issues

#### Camera Not Detected
```bash
# List available cameras (Linux)
ls /dev/video*

# Test camera access
python -c "
import cv2
for i in range(5):
    cap = cv2.VideoCapture(i)
    if cap.isOpened():
        print(f'Camera {i}: Available')
        cap.release()
    else:
        print(f'Camera {i}: Not available')
"
```

#### YOLO Models Not Loading
```bash
# Clear YOLO cache
rm -rf ~/.cache/torch/hub/ultralytics_yolov8*

# Reinstall ultralytics
pip uninstall ultralytics
pip install ultralytics

# Download models manually
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

#### DeepFace Installation Issues
```bash
# Install specific tensorflow version
pip install tensorflow==2.12.0

# Install deepface
pip install deepface

# Clear DeepFace cache
rm -rf ~/.deepface/
```

#### Permission Denied (Linux/macOS)
```bash
# Add user to video group
sudo usermod -a -G video $USER

# Set camera permissions
sudo chmod 666 /dev/video*

# Logout and login again
```

### Performance Optimization

#### Enable GPU Support
```bash
# Install CUDA (NVIDIA GPUs)
# Follow NVIDIA CUDA installation guide

# Install PyTorch with CUDA
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Verify GPU support
python -c "import torch; print('CUDA:', torch.cuda.is_available())"
```

#### Optimize for Low-End Hardware
- Use YOLOv8n (nano) model instead of larger variants
- Reduce camera resolution in configuration
- Increase frame skip rate
- Disable unused detection modules

#### Memory Optimization
- Reduce frame buffer size
- Enable automatic cleanup
- Set lower retention periods
- Monitor system resources

## Getting Help

### Support Channels
- **Documentation**: `docs/` directory
- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions

### Diagnostic Commands
```bash
# System information
python -c "
import platform, sys, cv2, numpy as np
print(f'Platform: {platform.platform()}')
print(f'Python: {sys.version}')
print(f'OpenCV: {cv2.__version__}')
print(f'NumPy: {np.__version__}')
"

# Check GPU
python -c "
try:
    import torch
    print(f'PyTorch: {torch.__version__}')
    print(f'CUDA available: {torch.cuda.is_available()}')
    if torch.cuda.is_available():
        print(f'GPU: {torch.cuda.get_device_name(0)}')
except ImportError:
    print('PyTorch not installed')
"

# Test imports
python -c "
packages = ['cv2', 'numpy', 'yaml', 'ultralytics', 'deepface', 'mediapipe', 'streamlit']
for pkg in packages:
    try:
        __import__(pkg)
        print(f'✅ {pkg}')
    except ImportError:
        print(f'❌ {pkg}')
"
```

## Next Steps

After successful installation:

1. **Configure Cameras**: Edit `config/camera_config.yaml`
2. **Set Up Notifications**: Configure email/SMS in `.env`
3. **Add Face Database**: Use dashboard to add known faces
4. **Test System**: Run with test data first
5. **Monitor Performance**: Check logs and system resources
6. **Customize Rules**: Adjust detection rules and policies

For detailed configuration options, see [Configuration Guide](configuration.md).
```

## 2. docs/configuration.md

```markdown
# Configuration Guide

## Overview

The Campus Safety System uses YAML configuration files for system settings and environment variables for sensitive data. This guide covers all configuration options.

## Configuration Files

### Camera Configuration (`config/camera_config.yaml`)

#### Basic Structure
```yaml
cameras:
  cam_01:
    name: "Camera Display Name"
    source: 0  # Camera source
    resolution: [640, 480]  # [width, height]
    fps: 30
    enabled_modules:
      person_detection: true
      face_recognition: false
      violence_detection: true
    zones: {}  # Optional detection zones

system:
  log_level: "INFO"
  max_storage_gb: 10
  retention_days: 90

notifications:
  email:
    enabled: false
  sms:
    enabled: false
```

#### Camera Sources

**USB Webcam**
```yaml
source: 0  # First webcam
source: 1  # Second webcam
```

**IP Camera (RTSP)**
```yaml
source: "rtsp://username:password@192.168.1.100:554/stream"
source: "rtsp://admin:admin123@10.0.0.50/cam/realmonitor?channel=1&subtype=0"
```

**HTTP Stream**
```yaml
source: "http://192.168.1.100:8080/video"
```

**Video File (for testing)**
```yaml
source: "/path/to/video.mp4"
source: "tests/data/videos/test_video.mp4"
```

#### Detection Modules Configuration

```yaml
enabled_modules:
  person_detection: true
  face_recognition: true
  violence_detection: true
  
# Module-specific settings
detection_settings:
  person_detection:
    confidence_threshold: 0.5
    model_size: "n"  # n, s, m, l, x
    
  face_recognition:
    confidence_threshold: 0.7
    model_name: "ArcFace"
    enforce_detection: true
    
  violence_detection:
    confidence_threshold: 0.7
    movement_threshold: 50.0
    frame_buffer_size: 30
```

#### Detection Zones

Define specific areas for monitoring:

```yaml
zones:
  entrance:
    coordinates: [[100, 100], [500, 100], [500, 400], [100, 400]]
    name: "Main Entrance"
    
  restricted_area:
    coordinates: [[200, 200], [400, 200], [400, 350], [200, 350]]
    name: "Restricted Zone"
    priority: "high"
    
  parking_lot:
    coordinates: [[0, 300], [640, 300], [640, 480], [0, 480]]
    name: "Parking Area"
    after_hours_only: true
```

#### Multi-Camera Setup

```yaml
cameras:
  entrance_cam:
    name: "Main Entrance"
    source: "rtsp://admin:pass@192.168.1.101/stream"
    resolution: [1920, 1080]
    fps: 25
    enabled_modules:
      person_detection: true
      face_recognition: true
      violence_detection: false
    zones:
      lobby:
        coordinates: [[0, 0], [1920, 0], [1920, 1080], [0, 1080]]
        
  lab_cam:
    name: "Laboratory"
    source: "rtsp://admin:pass@192.168.1.102/stream"
    resolution: [1280, 720]
    fps: 30
    enabled_modules:
      person_detection: true
      face_recognition: false
      violence_detection: true
      
  parking_cam:
    name: "Parking Lot"
    source: "rtsp://admin:pass@192.168.1.103/stream"
    resolution: [640, 480]
    fps: 15
    enabled_modules:
      person_detection: true
      face_recognition: false
      violence_detection: false
```

### System Configuration

```yaml
system:
  # Logging
  log_level: "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
  log_dir: "data/logs"
  max_log_size_mb: 10
  log_backup_count: 5
  
  # Storage
  storage_path: "incidents"
  max_storage_gb: 10
  retention_days: 90
  auto_cleanup: true
  
  # Performance
  frame_buffer_size: 10
  max_processing_threads: 4
  gpu_enabled: true
  
  # Database
  database_path: "data/campus_safety.db"
  backup_interval_hours: 24
```

### Security Policies

```yaml
security_policy: "standard_security"  # minimal, standard, strict, maximum

# Or define custom policy
custom_rules:
  after_hours_detection:
    enabled: true
    time_range: "18:00-08:00"
    zones: ["entrance", "lab"]
    
  crowd_detection:
    enabled: true
    threshold: 5
    zones: ["lobby"]
    
  loitering_detection:
    enabled: false
    duration_minutes: 10
```

### Environment Variables (`.env`)

Create `.env` file for sensitive configuration:

```env
# Database
DATABASE_PATH=data/campus_safety.db
DATABASE_BACKUP_PATH=backups/

# Logging
LOG_LEVEL=INFO
LOG_DIR=data/logs

# AI Model Settings
PERSON_DETECTION_THRESHOLD=0.5
FACE_RECOGNITION_THRESHOLD=0.7
VIOLENCE_DETECTION_THRESHOLD=0.7

# Face Recognition Database
FACE_DATABASE_PATH=data/face_database

# Email Notifications
EMAIL_ENABLED=true
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USE_TLS=true
EMAIL_USERNAME=security@example.com
EMAIL_PASSWORD=your-app-password
EMAIL_FROM_NAME=Campus Security
NOTIFICATION_EMAILS=admin@example.com,security@example.com

# SMS Notifications
SMS_ENABLED=true
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_PHONE_NUMBER=+1234567890
NOTIFICATION_PHONES=+1234567891,+1234567892

# Dashboard Settings
DASHBOARD_PORT=8501
DASHBOARD_HOST=localhost
DASHBOARD_PASSWORD=secure123

# API Settings (if using API mode)
API_ENABLED=false
API_PORT=8000
API_HOST=0.0.0.0
API_SECRET_KEY=your-secret-key

# Storage Settings
STORAGE_PATH=incidents
MAX_STORAGE_GB=50
RETENTION_DAYS=180
CLEANUP_ENABLED=true

# Performance Settings
GPU_ENABLED=true
MAX_THREADS=8
FRAME_BUFFER_SIZE=30
```

## Advanced Configuration

### Custom Detection Rules

Create custom rules in `config/custom_rules.yaml`:

```yaml
rules:
  custom_person_rule:
    name: "After Hours Person Detection"
    description: "Detect people during non-business hours"
    conditions:
      - field: "detections.persons"
        operator: "gt"
        value: 0
      - field: "current_time"
        operator: "time_between"
        value: ["18:00", "08:00"]
    actions:
      - type: "send_alert"
        parameters:
          message: "After hours person detected"
          priority: "high"
      - type: "save_clip"
        parameters:
          duration: 30
    cooldown_seconds: 300
    
  violence_escalation:
    name: "Violence Escalation"
    description: "High confidence violence detection"
    conditions:
      - field: "detections.violence.detected"
        operator: "eq"
        value: true
      - field: "detections.violence.confidence"
        operator: "gte"
        value: 0.8
    actions:
      - type: "send_alert"
        parameters:
          message: "URGENT: Violence detected!"
          priority: "critical"
      - type: "send_sms"
        parameters:
          message: "Violence detected at {camera_name}"
      - type: "save_clip"
        parameters:
          duration: 60
    cooldown_seconds: 60
```

### Face Recognition Database

Configure face database in `config/face_database.yaml`:

```yaml
face_database:
  storage_path: "data/face_database"
  model: "ArcFace"  # ArcFace, Facenet, VGG-Face, Dlib
  distance_metric: "cosine"
  threshold: 0.7
  
  # Auto-learning settings
  auto_learn:
    enabled: false
    confidence_threshold: 0.9
    samples_required: 5
    
  # Known persons
  persons:
    - name: "John Doe"
      role: "Staff"
      authorized_zones: ["all"]
      
    - name: "Jane Smith"
      role: "Student"
      authorized_zones: ["lab", "library"]
      
    - name: "Security Guard"
      role: "Security"
      authorized_zones: ["all"]
      authorized_hours: "24/7"
```

### Network Configuration

For distributed setups, configure networking in `config/network.yaml`:

```yaml
network:
  mode: "standalone"  # standalone, client, server
  
  # Server mode (central processing)
  server:
    host: "0.0.0.0"
    port: 8080
    max_connections: 10
    
  # Client mode (remote cameras)
  client:
    server_host: "192.168.1.100"
    server_port: 8080
    camera_id: "remote_01"
    
  # Streaming settings
  streaming:
    enabled: true
    port: 8554
    quality: "medium"  # low, medium, high
    framerate: 15
```

## Performance Tuning

### High-Performance Configuration

```yaml
system:
  # Use more threads
  max_processing_threads: 8
  
  # Larger buffers
  frame_buffer_size: 30
  
  # GPU acceleration
  gpu_enabled: true
  
  # Optimized models
detection_settings:
  person_detection:
    model_size: "s"  # Balance between speed and accuracy
  face_recognition:
    model_name: "Facenet"  # Faster than ArcFace
  violence_detection:
    frame_buffer_size: 15  # Reduce for faster processing
```

### Low-Resource Configuration

```yaml
system:
  max_processing_threads: 2
  frame_buffer_size: 5
  gpu_enabled: false
  
cameras:
  cam_01:
    resolution: [320, 240]  # Lower resolution
    fps: 10  # Reduced framerate
    
detection_settings:
  person_detection:
    model_size: "n"  # Fastest model
    confidence_threshold: 0.6
  face_recognition:
    enabled: false  # Disable if not needed
  violence_detection:
    frame_buffer_size: 5
```

## Configuration Validation

Validate configuration before starting:

```bash
# Check configuration syntax
python -c "
import yaml
with open('config/camera_config.yaml') as f:
    config = yaml.safe_load(f)
print('Configuration is valid')
"

# Test camera connections
python -c "
import cv2, yaml
with open('config/camera_config.yaml') as f:
    config = yaml.safe_load(f)
for cam_id, cam_config in config['cameras'].items():
    cap = cv2.VideoCapture(cam_config['source'])
    if cap.isOpened():
        print(f'✅ {cam_id}: {cam_config[\"name\"]}')
        cap.release()
    else:
        print(f'❌ {cam_id}: Connection failed')
"
```

## Best Practices

### Security
- Use strong passwords in RTSP URLs
- Enable HTTPS for web dashboard
- Regularly rotate API keys
- Limit network access to cameras

### Performance
- Start with lower resolutions and increase gradually
- Monitor system resources during operation
- Use appropriate model sizes for your hardware
- Enable GPU acceleration if available

### Maintenance
- Regular database backups
- Monitor storage usage
- Update AI models periodically
- Review and adjust detection thresholds

### Reliability
- Configure multiple notification methods
- Set up health monitoring
- Use UPS for critical systems
- Test failover scenarios

## Troubleshooting Configuration

### Common Issues

**Invalid YAML Syntax**
```bash
# Use yamllint to check syntax
pip install yamllint
yamllint config/camera_config.yaml
```

**Camera Connection Issues**
```bash
# Test RTSP stream
ffplay "rtsp://user:pass@192.168.1.100:554/stream"

# Check network connectivity
ping 192.168.1.100
telnet 192.168.1.100 554
```

**Permission Issues**
```bash
# Fix file permissions
chmod 644 config/*.yaml
chmod 600 .env

# Fix directory permissions
chmod 755 data/ incidents/
```

For more troubleshooting help, see the [API Reference](api_reference.md).
```