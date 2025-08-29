"""
Stream handler for processing video frames and coordinating AI modules
"""

import cv2
import time
import numpy as np
from typing import Dict, Any, Optional, List
import logging
import threading
from datetime import datetime, timedelta
import os

from .capture import VideoCapture

logger = logging.getLogger(__name__)


class StreamHandler:
    """
    Handles video stream processing for a single camera
    Coordinates AI modules, manages frame analysis, and triggers events
    """
    
    def __init__(self, camera_id: str, video_capture: VideoCapture, config: Dict[str, Any]):
        """
        Initialize stream handler
        
        Args:
            camera_id: Unique camera identifier
            video_capture: VideoCapture instance for this camera
            config: Camera configuration dictionary
        """
        self.camera_id = camera_id
        self.video_capture = video_capture
        self.config = config
        
        # Processing state
        self.is_processing = False
        self.frames_processed = 0
        self.last_process_time = time.time()
        
        # Detection results cache
        self.detection_cache: Dict[str, Any] = {}
        self.cache_lock = threading.Lock()
        
        # AI modules (will be initialized when detection modules are added)
        self.enabled_modules = config.get('enabled_modules', {})
        self.ai_modules = {}
        
        # Event management
        self.recent_events = []
        self.event_cooldown = config.get('alert_cooldown', 60)  # seconds
        
        # Frame display (for debugging/monitoring)
        self.show_display = config.get('show_display', False)
        self.display_scale = config.get('display_scale', 1.0)
        
        # Performance tracking
        self.fps_counter = 0
        self.fps_start_time = time.time()
        self.avg_processing_time = 0.0
        
        logger.info(f"StreamHandler initialized for camera {camera_id}")
        self._log_enabled_modules()
    
    def _log_enabled_modules(self):
        """Log which AI modules are enabled"""
        enabled = [module for module, enabled in self.enabled_modules.items() if enabled]
        if enabled:
            logger.info(f"Camera {self.camera_id} enabled modules: {', '.join(enabled)}")
        else:
            logger.info(f"Camera {self.camera_id} has no AI modules enabled")
    
    def process_frame(self) -> bool:
        """
        Process a single frame from the video stream
        
        Returns:
            bool: True if frame was processed successfully
        """
        start_time = time.time()
        
        try:
            # Check if camera should be active at this time
            if not self._is_camera_active():
                time.sleep(0.1)  # Sleep briefly if not active
                return True
            
            # Read frame from video capture
            success, frame = self.video_capture.read_frame()
            
            if not success or frame is None:
                logger.warning(f"Failed to read frame from camera {self.camera_id}")
                return False
            
            # Process the frame through AI modules
            detection_results = self._process_ai_modules(frame)
            
            # Analyze results and trigger events if necessary
            events = self._analyze_detections(detection_results, frame)
            
            # Handle any triggered events
            if events:
                self._handle_events(events, frame)
            
            # Update display if enabled
            if self.show_display:
                self._update_display(frame, detection_results)
            
            # Update statistics
            self._update_stats(start_time)
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing frame for camera {self.camera_id}: {e}")
            return False
    
    def _is_camera_active(self) -> bool:
        """Check if camera should be active based on schedule"""
        active_hours = self.config.get('active_hours', {'start': '00:00', 'end': '23:59'})
        
        try:
            current_time = datetime.now().time()
            start_time = datetime.strptime(active_hours['start'], '%H:%M').time()
            end_time = datetime.strptime(active_hours['end'], '%H:%M').time()
            
            # Handle overnight schedules (e.g., 22:00 to 06:00)
            if start_time <= end_time:
                return start_time <= current_time <= end_time
            else:
                return current_time >= start_time or current_time <= end_time
                
        except Exception as e:
            logger.error(f"Error checking active hours for camera {self.camera_id}: {e}")
            return True  # Default to active if there's an error
    
    def _process_ai_modules(self, frame: np.ndarray) -> Dict[str, Any]:
        """
        Process frame through enabled AI modules
        NOTE: This is a placeholder - actual AI implementation will be added later
        """
        results = {}
        
        try:
            # Person Detection - PLACEHOLDER
            if self.enabled_modules.get('person_detection', False):
                results['persons'] = []  # Will be replaced with YOLO
            
            # Face Recognition - PLACEHOLDER
            if self.enabled_modules.get('face_recognition', False):
                results['faces'] = []  # Will be replaced with DeepFace
            
            # Violence Detection - PLACEHOLDER
            if self.enabled_modules.get('violence_detection', False):
                results['violence'] = {'detected': False, 'confidence': 0.0}
            
            # Crowd Analysis - PLACEHOLDER
            if self.enabled_modules.get('crowd_analysis', False):
                results['crowd'] = {'person_count': 0, 'is_crowded': False}
            
            # Cache results
            with self.cache_lock:
                self.detection_cache.update(results)
            
            return results
            
        except Exception as e:
            logger.error(f"Error in AI processing for camera {self.camera_id}: {e}")
            return {}
    
    def _analyze_detections(self, detection_results: Dict[str, Any], frame: np.ndarray) -> List[Dict]:
        """Analyze detection results and determine if events should be triggered"""
        events = []
        
        # This is where rule engine logic will be added
        # For now, just log that processing is happening
        if detection_results:
            logger.debug(f"Camera {self.camera_id} processed frame with results: {detection_results.keys()}")
        
        return events
    
    def _handle_events(self, events: List[Dict], frame: np.ndarray):
        """Handle triggered events"""
        for event in events:
            logger.info(f"Event triggered: {event}")
            # TODO: Add alert sending, database logging, etc.
    
    def _update_display(self, frame: np.ndarray, detection_results: Dict[str, Any]):
        """Update display window (for debugging)"""
        try:
            display_frame = frame.copy()
            
            # Add camera info text
            cv2.putText(display_frame, f"Camera: {self.camera_id}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # Show frame
            cv2.imshow(f"Camera {self.camera_id}", display_frame)
            cv2.waitKey(1)
            
        except Exception as e:
            logger.error(f"Error updating display: {e}")
    
    def _update_stats(self, start_time: float):
        """Update processing statistics"""
        processing_time = time.time() - start_time
        self.frames_processed += 1
        
        # Calculate FPS every second
        self.fps_counter += 1
        if time.time() - self.fps_start_time >= 1.0:
            fps = self.fps_counter / (time.time() - self.fps_start_time)
            logger.debug(f"Camera {self.camera_id} FPS: {fps:.1f}")
            
            self.fps_counter = 0
            self.fps_start_time = time.time()