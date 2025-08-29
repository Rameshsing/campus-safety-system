"""
Video capture module for handling camera streams
"""

import cv2
import time
import numpy as np
from typing import Optional, Tuple, Union
import logging
import threading
from collections import deque

logger = logging.getLogger(__name__)


class VideoCapture:
    """
    Enhanced video capture class for handling various video sources
    Supports webcams, IP cameras, and video files
    """
    
    def __init__(self, camera_id: str, source: Union[str, int], fps: int = 30):
        """
        Initialize video capture
        
        Args:
            camera_id: Unique identifier for the camera
            source: Video source (webcam index, RTSP URL, or file path)
            fps: Target frames per second
        """
        self.camera_id = camera_id
        self.source = source
        self.target_fps = fps
        self.frame_interval = 1.0 / fps if fps > 0 else 0.033  # ~30 FPS default
        
        # Video capture object
        self.cap: Optional[cv2.VideoCapture] = None
        self.is_opened = False
        
        # Frame management
        self.current_frame: Optional[np.ndarray] = None
        self.frame_count = 0
        self.last_frame_time = 0
        
        # Buffer for recent frames
        self.frame_buffer = deque(maxlen=10)
        self.buffer_lock = threading.Lock()
        
        # Status tracking
        self.connection_attempts = 0
        self.max_connection_attempts = 5
        self.last_successful_read = time.time()
        
        logger.info(f"Initializing video capture for camera {camera_id}")
        self.initialize()
    
    def initialize(self) -> bool:
        """Initialize the video capture"""
        try:
            logger.info(f"Connecting to camera {self.camera_id} at source: {self.source}")
            
            # Create VideoCapture object
            self.cap = cv2.VideoCapture(self.source)
            
            # Set properties for better performance
            if isinstance(self.source, int):  # Webcam
                self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                self.cap.set(cv2.CAP_PROP_FPS, self.target_fps)
                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for real-time
            
            # Check if camera opened successfully
            if not self.cap.isOpened():
                raise RuntimeError(f"Could not open video source: {self.source}")
            
            # Test read a frame
            ret, frame = self.cap.read()
            if not ret or frame is None:
                raise RuntimeError("Could not read frame from video source")
            
            self.current_frame = frame
            self.is_opened = True
            self.connection_attempts = 0
            
            # Get actual properties
            actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            actual_fps = self.cap.get(cv2.CAP_PROP_FPS)
            
            logger.info(f"Camera {self.camera_id} opened successfully:")
            logger.info(f"  Resolution: {actual_width}x{actual_height}")
            logger.info(f"  FPS: {actual_fps}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize camera {self.camera_id}: {e}")
            self.connection_attempts += 1
            self.is_opened = False
            
            if self.cap:
                self.cap.release()
                self.cap = None
            
            return False
    
    def read_frame(self) -> Tuple[bool, Optional[np.ndarray]]:
        """
        Read the next frame from the video source
        
        Returns:
            Tuple of (success, frame)
        """
        if not self.is_opened or self.cap is None:
            # Try to reconnect if connection was lost
            if self.connection_attempts < self.max_connection_attempts:
                logger.warning(f"Attempting to reconnect camera {self.camera_id}")
                if self.initialize():
                    return self.read_frame()
            return False, None
        
        try:
            # Control frame rate
            current_time = time.time()
            time_since_last_frame = current_time - self.last_frame_time
            
            if time_since_last_frame < self.frame_interval:
                # Return cached frame if reading too fast
                return True, self.current_frame.copy() if self.current_frame is not None else None
            
            # Read new frame
            ret, frame = self.cap.read()
            
            if not ret or frame is None:
                logger.warning(f"Failed to read frame from camera {self.camera_id}")
                self.connection_attempts += 1
                return False, None
            
            # Update frame data
            self.current_frame = frame
            self.frame_count += 1
            self.last_frame_time = current_time
            self.last_successful_read = current_time
            self.connection_attempts = 0
            
            # Add to buffer
            with self.buffer_lock:
                self.frame_buffer.append({
                    'frame': frame.copy(),
                    'timestamp': current_time,
                    'frame_number': self.frame_count
                })
            
            return True, frame
            
        except Exception as e:
            logger.error(f"Error reading frame from camera {self.camera_id}: {e}")
            self.connection_attempts += 1
            return False, None
    
    def get_latest_frame(self) -> Optional[np.ndarray]:
        """Get the most recent frame without advancing the stream"""
        return self.current_frame.copy() if self.current_frame is not None else None
    
    def get_frame_buffer(self) -> list:
        """Get recent frames from buffer"""
        with self.buffer_lock:
            return list(self.frame_buffer)
    
    def get_properties(self) -> dict:
        """Get camera properties"""
        if not self.cap:
            return {}
        
        return {
            'width': int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': self.cap.get(cv2.CAP_PROP_FPS),
            'frame_count': self.frame_count,
            'is_opened': self.is_opened,
            'connection_attempts': self.connection_attempts,
            'last_read': self.last_successful_read
        }
    
    def is_healthy(self) -> bool:
        """Check if the camera connection is healthy"""
        if not self.is_opened:
            return False
        
        # Check if we've had recent successful reads
        time_since_last_read = time.time() - self.last_successful_read
        return time_since_last_read < 5.0  # Consider unhealthy if no reads in 5 seconds
    
    def release(self):
        """Release the video capture resources"""
        logger.info(f"Releasing camera {self.camera_id}")
        
        self.is_opened = False
        
        if self.cap:
            self.cap.release()
            self.cap = None
        
        # Clear buffers
        with self.buffer_lock:
            self.frame_buffer.clear()
        
        self.current_frame = None