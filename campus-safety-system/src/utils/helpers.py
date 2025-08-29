"""
Utility helper functions for Campus Safety System
"""

import cv2
import numpy as np
import json
import yaml
from typing import Dict, List, Any, Optional, Tuple, Union
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import base64
import time
import psutil
import threading
import queue


def validate_bbox(bbox: List[int], frame_shape: Tuple[int, int]) -> List[int]:
    """
    Validate and clamp bounding box coordinates to frame boundaries
    
    Args:
        bbox: [x1, y1, x2, y2] bounding box coordinates
        frame_shape: (height, width) of the frame
        
    Returns:
        Validated bounding box coordinates
    """
    height, width = frame_shape[:2]
    
    x1, y1, x2, y2 = bbox
    
    # Clamp coordinates to frame boundaries
    x1 = max(0, min(x1, width - 1))
    y1 = max(0, min(y1, height - 1))
    x2 = max(x1 + 1, min(x2, width))
    y2 = max(y1 + 1, min(y2, height))
    
    return [x1, y1, x2, y2]


def calculate_bbox_area(bbox: List[int]) -> int:
    """Calculate area of bounding box"""
    x1, y1, x2, y2 = bbox
    return (x2 - x1) * (y2 - y1)


def calculate_bbox_center(bbox: List[int]) -> Tuple[int, int]:
    """Calculate center point of bounding box"""
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) // 2, (y1 + y2) // 2)


def calculate_distance(point1: Tuple[int, int], point2: Tuple[int, int]) -> float:
    """Calculate Euclidean distance between two points"""
    x1, y1 = point1
    x2, y2 = point2
    return np.sqrt((x2 - x1)**2 + (y2 - y1)**2)


def calculate_iou(bbox1: List[int], bbox2: List[int]) -> float:
    """
    Calculate Intersection over Union (IoU) of two bounding boxes
    
    Args:
        bbox1: First bounding box [x1, y1, x2, y2]
        bbox2: Second bounding box [x1, y1, x2, y2]
        
    Returns:
        IoU score between 0 and 1
    """
    x1_1, y1_1, x2_1, y2_1 = bbox1
    x1_2, y1_2, x2_2, y2_2 = bbox2
    
    # Calculate intersection area
    x1_i = max(x1_1, x1_2)
    y1_i = max(y1_1, y1_2)
    x2_i = min(x2_1, x2_2)
    y2_i = min(y2_1, y2_2)
    
    if x2_i <= x1_i or y2_i <= y1_i:
        return 0.0
    
    intersection_area = (x2_i - x1_i) * (y2_i - y1_i)
    
    # Calculate union area
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    union_area = area1 + area2 - intersection_area
    
    if union_area <= 0:
        return 0.0
    
    return intersection_area / union_area


def resize_image(image: np.ndarray, target_size: Tuple[int, int], 
                keep_aspect_ratio: bool = True) -> np.ndarray:
    """
    Resize image to target size
    
    Args:
        image: Input image
        target_size: (width, height) target dimensions
        keep_aspect_ratio: Whether to maintain aspect ratio
        
    Returns:
        Resized image
    """
    if not keep_aspect_ratio:
        return cv2.resize(image, target_size)
    
    height, width = image.shape[:2]
    target_width, target_height = target_size
    
    # Calculate scaling factor
    scale_x = target_width / width
    scale_y = target_height / height
    scale = min(scale_x, scale_y)
    
    # Calculate new dimensions
    new_width = int(width * scale)
    new_height = int(height * scale)
    
    # Resize image
    resized = cv2.resize(image, (new_width, new_height))
    
    # Add padding if needed
    if new_width < target_width or new_height < target_height:
        # Create blank image with target size
        result = np.zeros((target_height, target_width, 3), dtype=np.uint8)
        
        # Calculate padding
        pad_x = (target_width - new_width) // 2
        pad_y = (target_height - new_height) // 2
        
        # Place resized image in center
        result[pad_y:pad_y+new_height, pad_x:pad_x+new_width] = resized
        
        return result
    
    return resized


def encode_image_base64(image: np.ndarray, format: str = '.jpg') -> str:
    """
    Encode image to base64 string
    
    Args:
        image: Input image
        format: Image format (.jpg, .png)
        
    Returns:
        Base64 encoded string
    """
    _, buffer = cv2.imencode(format, image)
    image_base64 = base64.b64encode(buffer).decode('utf-8')
    return image_base64


def decode_image_base64(image_base64: str) -> np.ndarray:
    """
    Decode base64 string to image
    
    Args:
        image_base64: Base64 encoded image string
        
    Returns:
        Decoded image
    """
    image_data = base64.b64decode(image_base64)
    nparr = np.frombuffer(image_data, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    return image


def load_config_file(file_path: str) -> Dict[str, Any]:
    """
    Load configuration from JSON or YAML file
    
    Args:
        file_path: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")
    
    try:
        with open(path, 'r', encoding='utf-8') as f:
            if path.suffix.lower() in ['.yml', '.yaml']:
                return yaml.safe_load(f)
            else:
                return json.load(f)
    except Exception as e:
        raise ValueError(f"Error loading configuration file: {e}")


def save_config_file(config: Dict[str, Any], file_path: str):
    """
    Save configuration to JSON or YAML file
    
    Args:
        config: Configuration dictionary
        file_path: Path to save file
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(path, 'w', encoding='utf-8') as f:
        if path.suffix.lower() in ['.yml', '.yaml']:
            yaml.dump(config, f, default_flow_style=False, indent=2)
        else:
            json.dump(config, f, indent=2)


def generate_unique_id(prefix: str = "") -> str:
    """
    Generate unique identifier
    
    Args:
        prefix: Optional prefix for the ID
        
    Returns:
        Unique identifier string
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    hash_input = f"{timestamp}_{time.time()}".encode('utf-8')
    hash_suffix = hashlib.md5(hash_input).hexdigest()[:8]
    
    if prefix:
        return f"{prefix}_{timestamp}_{hash_suffix}"
    else:
        return f"{timestamp}_{hash_suffix}"


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to human-readable string
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string
    """
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def format_file_size(bytes_size: int) -> str:
    """
    Format file size in bytes to human-readable string
    
    Args:
        bytes_size: Size in bytes
        
    Returns:
        Formatted size string
    """
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    size = float(bytes_size)
    unit_index = 0
    
    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1
    
    return f"{size:.1f} {units[unit_index]}"


def get_system_info() -> Dict[str, Any]:
    """
    Get system information and resource usage
    
    Returns:
        Dictionary with system information
    """
    try:
        # CPU information
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        
        # Memory information
        memory = psutil.virtual_memory()
        memory_total = memory.total
        memory_used = memory.used
        memory_percent = memory.percent
        
        # Disk information
        disk = psutil.disk_usage('/')
        disk_total = disk.total
        disk_used = disk.used
        disk_percent = (disk_used / disk_total) * 100
        
        return {
            'cpu': {
                'percent': cpu_percent,
                'count': cpu_count
            },
            'memory': {
                'total': memory_total,
                'used': memory_used,
                'percent': memory_percent,
                'total_formatted': format_file_size(memory_total),
                'used_formatted': format_file_size(memory_used)
            },
            'disk': {
                'total': disk_total,
                'used': disk_used,
                'percent': disk_percent,
                'total_formatted': format_file_size(disk_total),
                'used_formatted': format_file_size(disk_used)
            },
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        return {'error': str(e), 'timestamp': datetime.now().isoformat()}


class FrameBuffer:
    """Thread-safe frame buffer for video processing"""
    
    def __init__(self, max_size: int = 10):
        self.max_size = max_size
        self.frames = queue.Queue(maxsize=max_size)
        self.lock = threading.Lock()
    
    def put(self, frame: np.ndarray, timestamp: Optional[float] = None):
        """Add frame to buffer"""
        if timestamp is None:
            timestamp = time.time()
        
        frame_data = {
            'frame': frame.copy(),
            'timestamp': timestamp
        }
        
        try:
            self.frames.put(frame_data, block=False)
        except queue.Full:
            # Remove oldest frame and add new one
            try:
                self.frames.get(block=False)
                self.frames.put(frame_data, block=False)
            except queue.Empty:
                pass
    
    def get(self, timeout: float = 1.0) -> Optional[Dict[str, Any]]:
        """Get frame from buffer"""
        try:
            return self.frames.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_latest(self) -> Optional[Dict[str, Any]]:
        """Get most recent frame, discarding older ones"""
        latest_frame = None
        
        # Get all frames and keep only the latest
        while not self.frames.empty():
            try:
                latest_frame = self.frames.get(block=False)
            except queue.Empty:
                break
        
        return latest_frame
    
    def clear(self):
        """Clear all frames from buffer"""
        while not self.frames.empty():
            try:
                self.frames.get(block=False)
            except queue.Empty:
                break
    
    def size(self) -> int:
        """Get current buffer size"""
        return self.frames.qsize()


class RateLimiter:
    """Rate limiter for controlling processing frequency"""
    
    def __init__(self, max_calls: int, time_window: float):
        """
        Initialize rate limiter
        
        Args:
            max_calls: Maximum number of calls allowed
            time_window: Time window in seconds
        """
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = []
        self.lock = threading.Lock()
    
    def is_allowed(self) -> bool:
        """Check if a call is allowed within the rate limit"""
        with self.lock:
            current_time = time.time()
            
            # Remove old calls outside the time window
            self.calls = [call_time for call_time in self.calls 
                         if current_time - call_time < self.time_window]
            
            # Check if we can make another call
            if len(self.calls) < self.max_calls:
                self.calls.append(current_time)
                return True
            
            return False
    
    def wait_time(self) -> float:
        """Get time to wait before next call is allowed"""
        with self.lock:
            if len(self.calls) < self.max_calls:
                return 0.0
            
            current_time = time.time()
            oldest_call = min(self.calls)
            
            return max(0.0, self.time_window - (current_time - oldest_call))


def validate_camera_url(url: str) -> bool:
    """
    Validate camera URL format
    
    Args:
        url: Camera URL to validate
        
    Returns:
        True if URL format is valid
    """
    if isinstance(url, int):  # Webcam index
        return url >= 0
    
    if not isinstance(url, str):
        return False
    
    # Check for common camera URL patterns
    valid_prefixes = ['rtsp://', 'http://', 'https://', 'file://']
    
    return any(url.startswith(prefix) for prefix in valid_prefixes)


def create_test_image(width: int = 640, height: int = 480, 
                     text: str = "Test Image") -> np.ndarray:
    """
    Create test image for development and testing
    
    Args:
        width: Image width
        height: Image height
        text: Text to display on image
        
    Returns:
        Test image
    """
    # Create colored background
    image = np.random.randint(50, 200, (height, width, 3), dtype=np.uint8)
    
    # Add text
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 1
    color = (255, 255, 255)
    thickness = 2
    
    # Calculate text size and position
    text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
    text_x = (width - text_size[0]) // 2
    text_y = (height + text_size[1]) // 2
    
    cv2.putText(image, text, (text_x, text_y), font, font_scale, color, thickness)
    
    # Add timestamp
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cv2.putText(image, timestamp, (10, height - 20), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return image


def ensure_directory_exists(directory: str):
    """Ensure directory exists, create if it doesn't"""
    Path(directory).mkdir(parents=True, exist_ok=True)


def cleanup_old_files(directory: str, max_age_days: int = 30) -> int:
    """
    Clean up files older than specified age
    
    Args:
        directory: Directory to clean
        max_age_days: Maximum age in days
        
    Returns:
        Number of files deleted
    """
    if not Path(directory).exists():
        return 0
    
    cutoff_time = time.time() - (max_age_days * 24 * 60 * 60)
    deleted_count = 0
    
    for file_path in Path(directory).rglob('*'):
        if file_path.is_file() and file_path.stat().st_mtime < cutoff_time:
            try:
                file_path.unlink()
                deleted_count += 1
            except OSError:
                pass  # Skip files that can't be deleted
    
    return deleted_count