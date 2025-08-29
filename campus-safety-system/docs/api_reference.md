## 3. docs/api_reference.md

```markdown
# API Reference

## Overview

The Campus Safety System provides both Python API for integration and REST API for remote access. This document covers all available APIs, classes, and methods.

## Python API

### Core Classes

#### CampusSafetySystem

Main system orchestrator class.

```python
from src.main import CampusSafetySystem

system = CampusSafetySystem(
    config=config_dict,
    gui_enabled=True,
    test_mode=False
)
```

**Methods:**

- `start()` - Start the surveillance system
- `stop()` - Stop the surveillance system
- `add_camera(camera_config)` - Add new camera
- `remove_camera(camera_id)` - Remove camera
- `get_system_status()` - Get current system status
- `get_statistics()` - Get system statistics

### Detection Modules

#### PersonDetector

Person detection using YOLO models.

```python
from src.detection.person_detector import PersonDetector

detector = PersonDetector(
    model_path="yolov8n.pt",
    confidence_threshold=0.5,
    device="auto"
)
```

**Methods:**

- `detect(frame)` - Detect persons in frame
  - **Parameters**: `frame` (numpy.ndarray) - Input image
  - **Returns**: List of detection dictionaries
  
- `detect_with_visualization(frame)` - Detect with annotations
  - **Returns**: Tuple of (detections, annotated_frame)
  
- `draw_detections(frame, detections)` - Draw detection boxes
  - **Returns**: Annotated frame

- `filter_by_zone(detections, zone_coords)` - Filter detections by zone
  - **Returns**: Filtered detections list

**Detection Format:**
```python
{
    'bbox': [x1, y1, x2, y2],  # Bounding box coordinates
    'confidence': 0.85,         # Detection confidence (0-1)
    'class_id': 0,             # Class ID (0 for person)
    'center': (150, 200)       # Center point
}
```

#### FaceDetector

Face detection and recognition using DeepFace.

```python
from src.detection.face_detector import FaceDetector

detector = FaceDetector(
    model_name="ArcFace",
    confidence_threshold=0.7,
    face_db_path="data/face_database"
)
```

**Methods:**

- `detect_faces(frame)` - Detect faces in frame
- `recognize_faces(frame)` - Detect and recognize faces
- `add_face_to_database(frame, person_name)` - Add face to database
- `remove_face_from_database(person_name)` - Remove face from database
- `get_database_info()` - Get face database information

**Face Detection Format:**
```python
{
    'bbox': [x1, y1, x2, y2],
    'confidence': 0.92,
    'identity': 'John Doe',      # None if unknown
    'distance': 0.35             # Recognition distance
}
```

#### ViolenceDetector

Violence detection using MediaPipe pose estimation.

```python
from src.detection.violence_detector import ViolenceDetector

detector = ViolenceDetector(
    confidence_threshold=0.7,
    movement_threshold=50.0
)
```

**Methods:**

- `detect_violence(frame)` - Detect violence in frame
- `get_statistics()` - Get detection statistics
- `reset_history()` - Reset pose history

**Violence Detection Format:**
```python
{
    'detected': True,           # Violence detected boolean
    'confidence': 0.83,         # Detection confidence
    'indicators': [             # Violence indicators
        'rapid_movement',
        'aggressive_posture'
    ],
    'pose_data': {...}         # Raw pose landmarks
}
```

### Tracking Module

#### ObjectTracker

Multi-object tracking with ID persistence.

```python
from src.tracking.object_tracker import ObjectTracker

tracker = ObjectTracker(
    max_disappeared=5,
    max_distance=50.0,
    min_confidence=0.3
)
```

**Methods:**

- `update(detections)` - Update tracker with new detections
- `get_track_by_id(track_id)` - Get specific track
- `get_tracks_in_zone(zone_coords)` - Get tracks in zone
- `get_loitering_tracks(threshold_seconds)` - Get loitering tracks
- `reset()` - Reset all tracks

**Tracked Object Format:**
```python
{
    'track_id': 1,
    'bbox': [x1, y1, x2, y2],
    'confidence': 0.85,
    'center': (150, 200),
    'velocity': (5, -2),
    'total_frames_tracked': 45,
    'loitering_time': 120.5,
    'is_stationary': False
}
```

### Rules Engine

#### RuleEngine

Event-driven rule evaluation system.

```python
from src.rules.rule_engine import RuleEngine, Rule

engine = RuleEngine()

# Create custom rule
rule = Rule("custom_rule", "Custom Rule")
rule.add_condition("persons", "gt", 0)
rule.add_action("send_alert", {"message": "Person detected"})
engine.add_rule(rule)

# Evaluate rules
events = engine.evaluate_all_rules(detection_data)
```

**Methods:**

- `add_rule(rule)` - Add rule to engine
- `remove_rule(rule_id)` - Remove rule
- `enable_rule(rule_id)` - Enable rule
- `disable_rule(rule_id)` - Disable rule
- `evaluate_all_rules(data)` - Evaluate all rules
- `register_event_handler(event_type, handler)` - Register event handler

#### PolicyManager

Pre-built security policy management.

```python
from src.rules.policies import PolicyManager

policy_manager = PolicyManager(rule_engine)

# Apply security policy
policy_manager.apply_policy("standard_security")

# Get available policies
policies = policy_manager.list_policies()
```

**Methods:**

- `apply_policy(policy_name)` - Apply security policy
- `create_custom_policy(name, description, rules, settings)` - Create custom policy
- `get_recommended_policy(environment, security_level)` - Get recommendation

### Storage Modules

#### DatabaseManager

SQLite database management for incidents and logs.

```python
from src.storage.database import DatabaseManager

db = DatabaseManager("data/campus_safety.db")

# Create incident
incident_data = {
    'camera_id': 'cam_01',
    'event_type': 'person_detected',
    'priority': 'medium',
    'timestamp': datetime.now().isoformat(),
    'detection_data': {...}
}
incident_id = db.create_incident(incident_data)
```

**Methods:**

- `create_incident(incident_data)` - Create incident record
- `get_incident(incident_id)` - Get incident by ID
- `search_incidents(**filters)` - Search incidents with filters
- `update_incident(incident_id, updates)` - Update incident
- `resolve_incident(incident_id, resolved_by, notes)` - Mark as resolved

#### FileManager

File storage management for clips and evidence.

```python
from src.storage.file_manager import FileManager

file_manager = FileManager("incidents")

# Save incident clip
clip_path = file_manager.save_incident_clip(
    camera_id="cam_01",
    incident_id="INC_001",
    frames=frame_list,
    fps=30
)
```

**Methods:**

- `save_incident_clip(camera_id, incident_id, frames, fps, metadata)` - Save video clip
- `save_incident_snapshot(camera_id, incident_id, frame, metadata)` - Save snapshot
- `list_incident_files(**filters)` - List stored files
- `delete_file(file_path)` - Delete file
- `cleanup_old_files(days_to_keep)` - Cleanup old files

### Notification Modules

#### EmailHandler

Email notification system.

```python
from src.notifications.email_handler import EmailHandler

email_handler = EmailHandler(
    smtp_server="smtp.gmail.com",
    smtp_port=587,
    username="user@example.com",
    password="password"
)

# Send alert
email_handler.send_alert(
    to_emails=["admin@example.com"],
    subject="Security Alert",
    message="Person detected in restricted area",
    priority="high"
)
```

#### SMSHandler

SMS notification via Twilio.

```python
from src.notifications.sms_handler import SMSHandler

sms_handler = SMSHandler(
    account_sid="twilio_sid",
    auth_token="twilio_token",
    from_number="+1234567890"
)

# Send SMS alert
result = sms_handler.send_alert(
    to_numbers=["+1987654321"],
    message="Security alert",
    priority="critical"
)
```

### Utility Functions

#### Logger

Logging configuration and utilities.

```python
from src.utils.logger import setup_logger, PerformanceLogger

# Setup logger
logger = setup_logger("app_name", "INFO")

# Performance logging context manager
with PerformanceLogger(logger, "processing_frames"):
    # Processing code here
    pass
```

#### Helpers

Common utility functions.

```python
from src.utils.helpers import (
    validate_bbox,
    calculate_iou,
    resize_image,
    generate_unique_id
)

# Validate bounding box
bbox = validate_bbox([10, 10, 100, 200], (480, 640))

# Calculate IoU
iou = calculate_iou(bbox1, bbox2)

# Resize image
resized = resize_image(image, (320, 240), keep_aspect_ratio=True)
```

## REST API

Enable REST API in configuration:

```yaml
api:
  enabled: true
  host: "0.0.0.0"
  port: 8000
  secret_key: "your-secret-key"
```

### Endpoints

#### System Status

```http
GET /api/v1/status
```

**Response:**
```json
{
    "status": "running",
    "uptime_seconds": 3600,
    "cameras": {
        "cam_01": "online",
        "cam_02": "offline"
    },
    "active_incidents": 2,
    "system_health": "good"
}
```

#### Camera Management

```http
GET /api/v1/cameras
POST /api/v1/cameras
PUT /api/v1/cameras/{camera_id}
DELETE /api/v1/cameras/{camera_id}
```

#### Incidents

```http
GET /api/v1/incidents
GET /api/v1/incidents/{incident_id}
PUT /api/v1/incidents/{incident_id}
POST /api/v1/incidents/{incident_id}/resolve
```

**Query Parameters:**
- `camera_id` - Filter by camera
- `event_type` - Filter by event type  
- `priority` - Filter by priority
- `start_date` - Start date (ISO format)
- `end_date` - End date (ISO format)
- `resolved` - Filter by resolution status
- `limit` - Maximum results (default: 100)
- `offset` - Result offset (default: 0)

#### Face Database

```http
GET /api/v1/faces
POST /api/v1/faces
DELETE /api/v1/faces/{person_name}
```

#### System Configuration

```http
GET /api/v1/config
PUT /api/v1/config
POST /api/v1/config/reload
```

#### Real-time Events

WebSocket endpoint for real-time updates:

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/events');
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('Event:', data);
};
```

**Event Format:**
```json
{
    "event_id": "evt_123",
    "event_type": "person_detected",
    "camera_id": "cam_01",
    "timestamp": "2024-01-15T10:30:25Z",
    "priority": "medium",
    "data": {
        "detections": [...],
        "rule_id": "after_hours"
    }
}
```

## Error Handling

### Exception Classes

```python
from src.exceptions import (
    CameraSafetyError,
    DetectionError,
    DatabaseError,
    ConfigurationError
)

try:
    system.start()
except CameraSafetyError as e:
    logger.error(f"System error: {e}")
except DetectionError as e:
    logger.error(f"Detection error: {e}")
```

### Error Codes

- `CAM_001` - Camera connection failed
- `DET_001` - Model loading failed
- `DET_002` - Detection processing error
- `DB_001` - Database connection error
- `DB_002` - Query execution error
- `CFG_001` - Configuration parsing error
- `NOT_001` - Notification sending failed

## Integration Examples

### Custom Detection Module

```python
from src.detection.base_detector import BaseDetector

class CustomDetector(BaseDetector):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.is_initialized = True
    
    def detect(self, frame):
        # Custom detection logic
        detections = []
        # ... processing ...
        return detections
    
    def get_statistics(self):
        return {
            'total_detections': self.total_detections,
            'average_confidence': self.avg_confidence
        }

# Register detector
from src.main import CampusSafetySystem
system = CampusSafetySystem()
system.register_detector('custom', CustomDetector())
```

### Custom Rule Action

```python
def custom_action_handler(event_data, parameters):
    """Custom action handler for rules"""
    print(f"Custom action triggered: {event_data}")
    # Custom action logic here
    return True

# Register handler
rule_engine.register_event_handler('custom_action', custom_action_handler)

# Use in rule
rule = Rule("custom_rule", "Custom Rule")
rule.add_action("custom_action", {"param": "value"})
```

### External Integration

```python
import requests

class ExternalSystemIntegration:
    def __init__(self, api_url, api_key):
        self.api_url = api_url
        self.headers = {"Authorization": f"Bearer {api_key}"}
    
    def send_alert(self, incident_data):
        """Send alert to external system"""
        response = requests.post(
            f"{self.api_url}/alerts",
            json=incident_data,
            headers=self.headers
        )
        return response.status_code == 200

# Register as event handler
integration = ExternalSystemIntegration("https://api.example.com", "key")
rule_engine.register_event_handler('external_alert', integration.send_alert)
```

## Testing

### Unit Testing

```python
import pytest
from src.detection.person_detector import PersonDetector

def test_person_detection():
    detector = PersonDetector()
    frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    detections = detector.detect(frame)
    
    assert isinstance(detections, list)
    for detection in detections:
        assert 'bbox' in detection
        assert 'confidence' in detection
```

### Integration Testing

```python
def test_full_pipeline():
    """Test complete detection pipeline"""
    system = CampusSafetySystem(test_mode=True)
    
    # Mock camera frame
    frame = create_test_image()
    
    # Process frame
    results = system.process_frame("test_cam", frame)
    
    assert 'detections' in results
    assert 'events' in results
```

For more examples and detailed documentation, see the source code and example scripts in the `examples/` directory.
```

## Summary

I've provided complete code for:

### Tests (3 files)
- `tests/__init__.py` - Test suite initialization
- `tests/test_detection.py` - Detection module tests with mocking
- `tests/test_tracking.py` - Tracking module comprehensive tests  
- `tests/test_rules.py` - Rules engine and policy tests

### Scripts (3 files)
- `scripts/setup.py` - Automated installation and setup
- `scripts/install_models.py` - AI model downloading script
- `scripts/run_system.py` - Production system runner with configuration

### Documentation (3 files)
- `docs/installation.md` - Complete installation guide
- `docs/configuration.md` - Comprehensive configuration reference
- `docs/api_reference.md` - Full API documentation

## Key Features of This Code:

✅ **Professional Test Suite** - Unit tests with mocking for all modules  
✅ **Production Scripts** - Installation, setup, and deployment scripts  
✅ **Comprehensive Docs** - Installation, configuration, and API guides  
✅ **Error Handling** - Proper exception handling and validation  
✅ **Cross-Platform** - Support for Windows, macOS, and Linux  
✅ **Performance Testing** - Integration and performance test examples  
✅ **API Documentation** - Complete Python and REST API reference  

This completes your **enterprise-level campus safety system** with full testing, deployment scripts, and professional documentation ready for your hackathon! 🚀