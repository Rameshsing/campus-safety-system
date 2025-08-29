"""
Multi-object tracking for maintaining person identities across frames
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
from collections import defaultdict
import time

logger = logging.getLogger(__name__)


class TrackedObject:
    """Represents a tracked object with history"""
    
    def __init__(self, track_id: int, bbox: List[int], confidence: float):
        self.track_id = track_id
        self.bbox = bbox  # [x1, y1, x2, y2]
        self.confidence = confidence
        self.center = ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)
        
        # History tracking
        self.position_history = [self.center]
        self.bbox_history = [bbox]
        self.confidence_history = [confidence]
        
        # State tracking
        self.frames_since_update = 0
        self.total_frames_tracked = 1
        self.first_seen = time.time()
        self.last_seen = time.time()
        
        # Movement analysis
        self.velocity = (0, 0)
        self.total_distance = 0.0
        
    def update(self, bbox: List[int], confidence: float):
        """Update tracked object with new detection"""
        old_center = self.center
        self.bbox = bbox
        self.confidence = confidence
        self.center = ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2)
        
        # Update history
        self.position_history.append(self.center)
        self.bbox_history.append(bbox)
        self.confidence_history.append(confidence)
        
        # Limit history size
        max_history = 50
        if len(self.position_history) > max_history:
            self.position_history = self.position_history[-max_history:]
            self.bbox_history = self.bbox_history[-max_history:]
            self.confidence_history = self.confidence_history[-max_history:]
        
        # Update state
        self.frames_since_update = 0
        self.total_frames_tracked += 1
        self.last_seen = time.time()
        
        # Calculate velocity and distance
        dx = self.center[0] - old_center[0]
        dy = self.center[1] - old_center[1]
        self.velocity = (dx, dy)
        self.total_distance += np.sqrt(dx**2 + dy**2)
    
    def predict_next_position(self) -> Tuple[int, int]:
        """Predict next position based on velocity"""
        predicted_x = self.center[0] + self.velocity[0]
        predicted_y = self.center[1] + self.velocity[1]
        return (int(predicted_x), int(predicted_y))
    
    def get_average_velocity(self, frames: int = 5) -> Tuple[float, float]:
        """Get average velocity over last N frames"""
        if len(self.position_history) < 2:
            return (0.0, 0.0)
        
        frames = min(frames, len(self.position_history) - 1)
        if frames < 1:
            return (0.0, 0.0)
        
        start_pos = self.position_history[-(frames + 1)]
        end_pos = self.position_history[-1]
        
        avg_vx = (end_pos[0] - start_pos[0]) / frames
        avg_vy = (end_pos[1] - start_pos[1]) / frames
        
        return (avg_vx, avg_vy)
    
    def is_stationary(self, threshold: float = 5.0) -> bool:
        """Check if object has been stationary"""
        if len(self.position_history) < 3:
            return False
        
        recent_positions = self.position_history[-3:]
        max_distance = 0.0
        
        for i in range(len(recent_positions)):
            for j in range(i + 1, len(recent_positions)):
                pos1, pos2 = recent_positions[i], recent_positions[j]
                distance = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                max_distance = max(max_distance, distance)
        
        return max_distance < threshold
    
    def get_loitering_time(self) -> float:
        """Get time spent loitering (in seconds)"""
        return time.time() - self.first_seen
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'track_id': self.track_id,
            'bbox': self.bbox,
            'confidence': self.confidence,
            'center': self.center,
            'velocity': self.velocity,
            'total_frames_tracked': self.total_frames_tracked,
            'total_distance': self.total_distance,
            'loitering_time': self.get_loitering_time(),
            'is_stationary': self.is_stationary()
        }


class ObjectTracker:
    """
    Multi-object tracker for maintaining identities across frames
    """
    
    def __init__(self, 
                 max_disappeared: int = 10,
                 max_distance: float = 100.0,
                 min_confidence: float = 0.3):
        """
        Initialize object tracker
        
        Args:
            max_disappeared: Maximum frames an object can be missing before deletion
            max_distance: Maximum distance to associate detections with existing tracks
            min_confidence: Minimum confidence for new track creation
        """
        self.max_disappeared = max_disappeared
        self.max_distance = max_distance
        self.min_confidence = min_confidence
        
        # Tracking state
        self.tracked_objects: Dict[int, TrackedObject] = {}
        self.next_track_id = 1
        
        # Statistics
        self.total_tracks_created = 0
        self.total_tracks_lost = 0
        
        logger.info("Object tracker initialized")
    
    def update(self, detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Update tracker with new detections
        
        Args:
            detections: List of detection dictionaries with 'bbox' and 'confidence'
            
        Returns:
            List of tracked objects with track IDs
        """
        # Filter detections by confidence
        valid_detections = [d for d in detections if d.get('confidence', 0) >= self.min_confidence]
        
        # If no existing tracks, create new tracks for all detections
        if not self.tracked_objects:
            for detection in valid_detections:
                self._create_new_track(detection)
        else:
            # Match detections to existing tracks
            self._match_detections_to_tracks(valid_detections)
        
        # Update disappeared counter and remove stale tracks
        self._update_disappeared_tracks()
        
        # Return current tracked objects
        return [obj.to_dict() for obj in self.tracked_objects.values()]
    
    def _match_detections_to_tracks(self, detections: List[Dict[str, Any]]):
        """Match new detections to existing tracks using distance"""
        if not detections:
            return
        
        # Calculate distance matrix between detections and tracks
        track_ids = list(self.tracked_objects.keys())
        distance_matrix = np.zeros((len(detections), len(track_ids)))
        
        for i, detection in enumerate(detections):
            det_center = self._get_center_from_bbox(detection['bbox'])
            
            for j, track_id in enumerate(track_ids):
                track = self.tracked_objects[track_id]
                predicted_pos = track.predict_next_position()
                
                # Calculate distance
                distance = np.sqrt(
                    (det_center[0] - predicted_pos[0])**2 + 
                    (det_center[1] - predicted_pos[1])**2
                )
                distance_matrix[i, j] = distance
        
        # Find optimal assignment using simple greedy approach
        used_detection_indices = set()
        used_track_indices = set()
        
        # Sort by distance and assign
        assignments = []
        for _ in range(min(len(detections), len(track_ids))):
            min_distance = float('inf')
            best_detection_idx = -1
            best_track_idx = -1
            
            for i in range(len(detections)):
                if i in used_detection_indices:
                    continue
                for j in range(len(track_ids)):
                    if j in used_track_indices:
                        continue
                    if distance_matrix[i, j] < min_distance:
                        min_distance = distance_matrix[i, j]
                        best_detection_idx = i
                        best_track_idx = j
            
            # If distance is within threshold, make assignment
            if min_distance <= self.max_distance:
                assignments.append((best_detection_idx, best_track_idx))
                used_detection_indices.add(best_detection_idx)
                used_track_indices.add(best_track_idx)
            else:
                break
        
        # Update matched tracks
        for det_idx, track_idx in assignments:
            track_id = track_ids[track_idx]
            detection = detections[det_idx]
            self.tracked_objects[track_id].update(detection['bbox'], detection['confidence'])
        
        # Create new tracks for unmatched detections
        for i, detection in enumerate(detections):
            if i not in used_detection_indices:
                self._create_new_track(detection)
    
    def _create_new_track(self, detection: Dict[str, Any]):
        """Create a new track from detection"""
        track_id = self.next_track_id
        self.next_track_id += 1
        
        tracked_obj = TrackedObject(
            track_id=track_id,
            bbox=detection['bbox'],
            confidence=detection['confidence']
        )
        
        self.tracked_objects[track_id] = tracked_obj
        self.total_tracks_created += 1
        
        logger.debug(f"Created new track {track_id}")
    
    def _update_disappeared_tracks(self):
        """Update disappeared counter and remove stale tracks"""
        tracks_to_remove = []
        
        for track_id, track in self.tracked_objects.items():
            track.frames_since_update += 1
            
            if track.frames_since_update > self.max_disappeared:
                tracks_to_remove.append(track_id)
        
        # Remove stale tracks
        for track_id in tracks_to_remove:
            logger.debug(f"Removing stale track {track_id}")
            del self.tracked_objects[track_id]
            self.total_tracks_lost += 1
    
    def _get_center_from_bbox(self, bbox: List[int]) -> Tuple[int, int]:
        """Calculate center point from bounding box"""
        x1, y1, x2, y2 = bbox
        return ((x1 + x2) // 2, (y1 + y2) // 2)
    
    def get_track_by_id(self, track_id: int) -> Optional[TrackedObject]:
        """Get tracked object by ID"""
        return self.tracked_objects.get(track_id)
    
    def get_tracks_in_zone(self, zone_coords: List[List[int]]) -> List[TrackedObject]:
        """Get all tracks currently in a specified zone"""
        if not zone_coords or len(zone_coords) < 3:
            return list(self.tracked_objects.values())
        
        zone_poly = np.array(zone_coords, dtype=np.int32)
        tracks_in_zone = []
        
        for track in self.tracked_objects.values():
            if cv2.pointPolygonTest(zone_poly, track.center, False) >= 0:
                tracks_in_zone.append(track)
        
        return tracks_in_zone
    
    def get_loitering_tracks(self, threshold_seconds: float = 60.0) -> List[TrackedObject]:
        """Get tracks that have been loitering (stationary) for too long"""
        loitering_tracks = []
        
        for track in self.tracked_objects.values():
            if (track.is_stationary() and 
                track.get_loitering_time() > threshold_seconds):
                loitering_tracks.append(track)
        
        return loitering_tracks
    
    def draw_tracks(self, frame: np.ndarray, show_trails: bool = True, show_ids: bool = True) -> np.ndarray:
        """
        Draw tracking results on frame
        
        Args:
            frame: Input frame
            show_trails: Whether to show movement trails
            show_ids: Whether to show track IDs
            
        Returns:
            Annotated frame
        """
        annotated_frame = frame.copy()
        
        for track in self.tracked_objects.values():
            bbox = track.bbox
            track_id = track.track_id
            confidence = track.confidence
            
            # Choose color based on track age
            if track.total_frames_tracked < 5:
                color = (0, 255, 255)  # Yellow for new tracks
            elif track.is_stationary():
                color = (0, 0, 255)    # Red for stationary
            else:
                color = (0, 255, 0)    # Green for moving
            
            # Draw bounding box
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
            
            # Draw track ID and info
            if show_ids:
                label = f"ID:{track_id} ({confidence:.2f})"
                if track.is_stationary():
                    label += " [STATIONARY]"
                
                label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
                cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - label_size[1] - 10),
                             (bbox[0] + label_size[0], bbox[1]), color, -1)
                
                cv2.putText(annotated_frame, label, (bbox[0], bbox[1] - 5),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Draw movement trail
            if show_trails and len(track.position_history) > 1:
                points = np.array(track.position_history[-10:], dtype=np.int32)  # Last 10 positions
                cv2.polylines(annotated_frame, [points], False, color, 2)
                
                # Draw current position
                cv2.circle(annotated_frame, track.center, 4, color, -1)
        
        return annotated_frame
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get tracking statistics"""
        active_tracks = len(self.tracked_objects)
        stationary_count = sum(1 for t in self.tracked_objects.values() if t.is_stationary())
        
        return {
            'active_tracks': active_tracks,
            'total_created': self.total_tracks_created,
            'total_lost': self.total_tracks_lost,
            'stationary_tracks': stationary_count,
            'max_disappeared': self.max_disappeared,
            'max_distance': self.max_distance,
            'min_confidence': self.min_confidence
        }
    
    def reset(self):
        """Reset tracker state"""
        self.tracked_objects.clear()
        self.next_track_id = 1
        logger.info("Tracker state reset")