"""
Person detection module using YOLO
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
import os

logger = logging.getLogger(__name__)

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    logger.warning("YOLO not available. Install with: pip install ultralytics")


class PersonDetector:
    """
    Person detection using YOLO model
    """
    
    def __init__(self, model_path: str = "yolov8n.pt", confidence_threshold: float = 0.5):
        """
        Initialize person detector
        
        Args:
            model_path: Path to YOLO model file
            confidence_threshold: Minimum confidence for detections
        """
        self.model_path = model_path
        self.confidence_threshold = confidence_threshold
        self.model = None
        self.is_initialized = False
        
        # Person class ID in COCO dataset (YOLO uses COCO by default)
        self.person_class_id = 0
        
        # Initialize model
        self._initialize_model()
        
    def _initialize_model(self):
        """Initialize YOLO model"""
        if not YOLO_AVAILABLE:
            logger.error("YOLO not available. Person detection will not work.")
            return
            
        try:
            # Download model if it doesn't exist
            if not os.path.exists(self.model_path):
                logger.info(f"Downloading YOLO model: {self.model_path}")
            
            self.model = YOLO(self.model_path)
            self.is_initialized = True
            logger.info(f"Person detector initialized with model: {self.model_path}")
            
        except Exception as e:
            logger.error(f"Failed to initialize YOLO model: {e}")
            self.is_initialized = False
    
    def detect(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect persons in frame
        
        Args:
            frame: Input frame (BGR format)
            
        Returns:
            List of detection dictionaries with keys:
            - bbox: [x1, y1, x2, y2] bounding box coordinates
            - confidence: Detection confidence score
            - class_id: Class ID (0 for person)
            - center: (cx, cy) center point
        """
        if not self.is_initialized:
            return []
        
        try:
            # Run inference
            results = self.model(frame, verbose=False)
            
            detections = []
            
            # Process results
            for result in results:
                if result.boxes is not None:
                    for box in result.boxes:
                        # Get box data
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        
                        # Filter for person class and confidence
                        if cls == self.person_class_id and conf >= self.confidence_threshold:
                            # Get bounding box coordinates
                            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                            
                            # Calculate center point
                            cx = int((x1 + x2) / 2)
                            cy = int((y1 + y2) / 2)
                            
                            detection = {
                                'bbox': [int(x1), int(y1), int(x2), int(y2)],
                                'confidence': conf,
                                'class_id': cls,
                                'center': (cx, cy),
                                'area': (x2 - x1) * (y2 - y1)
                            }
                            
                            detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error in person detection: {e}")
            return []
    
    def detect_with_visualization(self, frame: np.ndarray) -> Tuple[List[Dict], np.ndarray]:
        """
        Detect persons and return frame with bounding boxes drawn
        
        Args:
            frame: Input frame
            
        Returns:
            Tuple of (detections, annotated_frame)
        """
        detections = self.detect(frame)
        annotated_frame = self.draw_detections(frame, detections)
        return detections, annotated_frame
    
    def draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        Draw bounding boxes on frame
        
        Args:
            frame: Input frame
            detections: List of detections
            
        Returns:
            Frame with bounding boxes drawn
        """
        annotated_frame = frame.copy()
        
        for detection in detections:
            bbox = detection['bbox']
            confidence = detection['confidence']
            
            # Draw bounding box
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), 
                         (0, 255, 0), 2)
            
            # Draw confidence score
            label = f"Person: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
            
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - label_size[1] - 10),
                         (bbox[0] + label_size[0], bbox[1]), (0, 255, 0), -1)
            
            cv2.putText(annotated_frame, label, (bbox[0], bbox[1] - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        
        return annotated_frame
    
    def filter_by_zone(self, detections: List[Dict], zone_coords: List[List[int]]) -> List[Dict]:
        """
        Filter detections by zone coordinates
        
        Args:
            detections: List of detections
            zone_coords: Zone coordinates [[x1,y1], [x2,y2], [x3,y3], [x4,y4]]
            
        Returns:
            Filtered detections within the zone
        """
        if not zone_coords or len(zone_coords) < 3:
            return detections
        
        filtered_detections = []
        zone_poly = np.array(zone_coords, dtype=np.int32)
        
        for detection in detections:
            center = detection['center']
            # Check if center point is inside polygon
            if cv2.pointPolygonTest(zone_poly, center, False) >= 0:
                filtered_detections.append(detection)
        
        return filtered_detections
    
    def count_persons_in_zones(self, detections: List[Dict], zones: Dict[str, List[List[int]]]) -> Dict[str, int]:
        """
        Count persons in multiple zones
        
        Args:
            detections: List of detections
            zones: Dictionary of zone_name: coordinates
            
        Returns:
            Dictionary of zone_name: person_count
        """
        zone_counts = {}
        
        for zone_name, zone_coords in zones.items():
            filtered = self.filter_by_zone(detections, zone_coords)
            zone_counts[zone_name] = len(filtered)
        
        return zone_counts
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get detector statistics"""
        return {
            'model_path': self.model_path,
            'confidence_threshold': self.confidence_threshold,
            'is_initialized': self.is_initialized,
            'yolo_available': YOLO_AVAILABLE
        }