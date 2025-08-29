"""
Violence detection module using pose estimation and movement analysis
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
from collections import deque
import math

logger = logging.getLogger(__name__)

try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    logger.warning("MediaPipe not available. Install with: pip install mediapipe")


class ViolenceDetector:
    """
    Violence detection using pose estimation and movement analysis
    """
    
    def __init__(self, 
                 confidence_threshold: float = 0.7,
                 movement_threshold: float = 50.0,
                 frame_buffer_size: int = 30):
        """
        Initialize violence detector
        
        Args:
            confidence_threshold: Minimum confidence for violence detection
            movement_threshold: Minimum movement speed to consider aggressive
            frame_buffer_size: Number of frames to analyze for movement patterns
        """
        self.confidence_threshold = confidence_threshold
        self.movement_threshold = movement_threshold
        self.frame_buffer_size = frame_buffer_size
        
        # MediaPipe pose detector
        self.mp_pose = None
        self.pose = None
        
        # Movement tracking
        self.pose_history = deque(maxlen=frame_buffer_size)
        self.movement_history = deque(maxlen=frame_buffer_size)
        
        self.is_initialized = False
        
        # Initialize model
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize MediaPipe pose estimation"""
        if not MEDIAPIPE_AVAILABLE:
            logger.error("MediaPipe not available. Violence detection will not work.")
            return
        
        try:
            self.mp_pose = mp.solutions.pose
            self.pose = self.mp_pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                enable_segmentation=False,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            
            self.is_initialized = True
            logger.info("Violence detector initialized with MediaPipe Pose")
            
        except Exception as e:
            logger.error(f"Failed to initialize MediaPipe Pose: {e}")
            self.is_initialized = False
    
    def detect_violence(self, frame: np.ndarray, person_detections: List[Dict] = None) -> Dict[str, Any]:
        """
        Detect violence in frame using pose estimation
        
        Args:
            frame: Input frame (BGR format)
            person_detections: List of person detections from person detector
            
        Returns:
            Dictionary with violence detection results
        """
        if not self.is_initialized:
            return {'detected': False, 'confidence': 0.0, 'reason': 'Model not initialized'}
        
        try:
            # Convert BGR to RGB for MediaPipe
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Get pose landmarks
            results = self.pose.process(rgb_frame)
            
            violence_indicators = []
            overall_confidence = 0.0
            
            if results.pose_landmarks:
                # Extract key pose points
                landmarks = results.pose_landmarks.landmark
                
                # Analyze pose for violence indicators
                violence_score = 0.0
                
                # 1. Check for raised arms (potential striking pose)
                raised_arms_score = self._check_raised_arms(landmarks)
                violence_score += raised_arms_score
                if raised_arms_score > 0.3:
                    violence_indicators.append(f"Raised arms detected (score: {raised_arms_score:.2f})")
                
                # 2. Check for aggressive postures
                posture_score = self._check_aggressive_posture(landmarks)
                violence_score += posture_score
                if posture_score > 0.3:
                    violence_indicators.append(f"Aggressive posture (score: {posture_score:.2f})")
                
                # 3. Analyze movement patterns
                movement_score = self._analyze_movement_patterns(landmarks)
                violence_score += movement_score
                if movement_score > 0.3:
                    violence_indicators.append(f"Aggressive movement (score: {movement_score:.2f})")
                
                # 4. Check for fighting stances
                stance_score = self._check_fighting_stance(landmarks)
                violence_score += stance_score
                if stance_score > 0.3:
                    violence_indicators.append(f"Fighting stance (score: {stance_score:.2f})")
                
                # Normalize score (0-1 range)
                overall_confidence = min(violence_score / 4.0, 1.0)
            
            # Determine if violence is detected
            violence_detected = overall_confidence >= self.confidence_threshold
            
            result = {
                'detected': violence_detected,
                'confidence': overall_confidence,
                'indicators': violence_indicators,
                'pose_detected': results.pose_landmarks is not None,
                'frame_analyzed': True
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error in violence detection: {e}")
            return {'detected': False, 'confidence': 0.0, 'reason': f'Error: {str(e)}'}
    
    def _check_raised_arms(self, landmarks) -> float:
        """Check for raised arms indicating potential striking"""
        try:
            # Get shoulder and wrist positions
            left_shoulder = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER]
            left_wrist = landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST]
            right_wrist = landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST]
            
            score = 0.0
            
            # Check if left arm is raised above shoulder
            if left_wrist.y < left_shoulder.y - 0.1:  # y decreases upward
                score += 0.5
            
            # Check if right arm is raised above shoulder
            if right_wrist.y < right_shoulder.y - 0.1:
                score += 0.5
            
            return score
            
        except Exception as e:
            logger.debug(f"Error checking raised arms: {e}")
            return 0.0
    
    def _check_aggressive_posture(self, landmarks) -> float:
        """Check for aggressive body posture"""
        try:
            # Get key body points
            nose = landmarks[self.mp_pose.PoseLandmark.NOSE]
            left_shoulder = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip = landmarks[self.mp_pose.PoseLandmark.LEFT_HIP]
            right_hip = landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP]
            
            score = 0.0
            
            # Check for forward lean (aggressive stance)
            shoulder_center_x = (left_shoulder.x + right_shoulder.x) / 2
            hip_center_x = (left_hip.x + right_hip.x) / 2
            
            forward_lean = abs(shoulder_center_x - hip_center_x)
            if forward_lean > 0.05:  # Significant lean
                score += 0.4
            
            # Check shoulder width (tensed shoulders)
            shoulder_width = abs(left_shoulder.x - right_shoulder.x)
            if shoulder_width > 0.25:  # Wide shoulder stance
                score += 0.3
            
            return min(score, 1.0)
            
        except Exception as e:
            logger.debug(f"Error checking posture: {e}")
            return 0.0
    
    def _analyze_movement_patterns(self, landmarks) -> float:
        """Analyze movement patterns for aggressive behavior"""
        try:
            # Store current pose
            current_pose = self._extract_key_points(landmarks)
            self.pose_history.append(current_pose)
            
            if len(self.pose_history) < 3:
                return 0.0
            
            # Calculate movement between frames
            movement_speed = self._calculate_movement_speed()
            self.movement_history.append(movement_speed)
            
            # Analyze movement patterns
            score = 0.0
            
            # High speed movements
            if movement_speed > self.movement_threshold:
                score += 0.4
            
            # Erratic movement patterns
            if len(self.movement_history) >= 5:
                movement_variance = np.var(list(self.movement_history)[-5:])
                if movement_variance > 200:  # High variance indicates erratic movement
                    score += 0.3
            
            # Sudden direction changes
            direction_changes = self._count_direction_changes()
            if direction_changes > 2:
                score += 0.3
            
            return min(score, 1.0)
            
        except Exception as e:
            logger.debug(f"Error analyzing movement: {e}")
            return 0.0
    
    def _check_fighting_stance(self, landmarks) -> float:
        """Check for typical fighting stances"""
        try:
            # Get key points for stance analysis
            left_wrist = landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST]
            right_wrist = landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST]
            left_elbow = landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW]
            right_elbow = landmarks[self.mp_pose.PoseLandmark.RIGHT_ELBOW]
            nose = landmarks[self.mp_pose.PoseLandmark.NOSE]
            
            score = 0.0
            
            # Check for defensive/offensive hand positions near face
            face_region_threshold = 0.15
            
            if (abs(left_wrist.x - nose.x) < face_region_threshold and 
                abs(left_wrist.y - nose.y) < face_region_threshold):
                score += 0.3
            
            if (abs(right_wrist.x - nose.x) < face_region_threshold and 
                abs(right_wrist.y - nose.y) < face_region_threshold):
                score += 0.3
            
            # Check for bent elbows (boxing stance)
            left_elbow_angle = self._calculate_elbow_angle(landmarks, 'left')
            right_elbow_angle = self._calculate_elbow_angle(landmarks, 'right')
            
            if 60 < left_elbow_angle < 120:  # Typical fighting elbow angle
                score += 0.2
            if 60 < right_elbow_angle < 120:
                score += 0.2
            
            return min(score, 1.0)
            
        except Exception as e:
            logger.debug(f"Error checking fighting stance: {e}")
            return 0.0
    
    def _extract_key_points(self, landmarks) -> List[Tuple[float, float]]:
        """Extract key body points for movement analysis"""
        key_landmarks = [
            self.mp_pose.PoseLandmark.NOSE,
            self.mp_pose.PoseLandmark.LEFT_SHOULDER,
            self.mp_pose.PoseLandmark.RIGHT_SHOULDER,
            self.mp_pose.PoseLandmark.LEFT_ELBOW,
            self.mp_pose.PoseLandmark.RIGHT_ELBOW,
            self.mp_pose.PoseLandmark.LEFT_WRIST,
            self.mp_pose.PoseLandmark.RIGHT_WRIST
        ]
        
        points = []
        for landmark_idx in key_landmarks:
            landmark = landmarks[landmark_idx]
            points.append((landmark.x, landmark.y))
        
        return points
    
    def _calculate_movement_speed(self) -> float:
        """Calculate movement speed between recent frames"""
        if len(self.pose_history) < 2:
            return 0.0
        
        current_pose = self.pose_history[-1]
        previous_pose = self.pose_history[-2]
        
        total_distance = 0.0
        for i in range(len(current_pose)):
            dx = current_pose[i][0] - previous_pose[i][0]
            dy = current_pose[i][1] - previous_pose[i][1]
            distance = math.sqrt(dx**2 + dy**2)
            total_distance += distance
        
        return total_distance * 1000  # Scale up for better sensitivity
    
    def _count_direction_changes(self) -> int:
        """Count direction changes in recent movement"""
        if len(self.movement_history) < 3:
            return 0
        
        changes = 0
        recent_movements = list(self.movement_history)[-6:]  # Last 6 frames
        
        for i in range(1, len(recent_movements) - 1):
            if recent_movements[i-1] < recent_movements[i] > recent_movements[i+1]:
                changes += 1
            elif recent_movements[i-1] > recent_movements[i] < recent_movements[i+1]:
                changes += 1
        
        return changes
    
    def _calculate_elbow_angle(self, landmarks, side: str) -> float:
        """Calculate elbow angle for fighting stance detection"""
        try:
            if side == 'left':
                shoulder = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER]
                elbow = landmarks[self.mp_pose.PoseLandmark.LEFT_ELBOW]
                wrist = landmarks[self.mp_pose.PoseLandmark.LEFT_WRIST]
            else:
                shoulder = landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER]
                elbow = landmarks[self.mp_pose.PoseLandmark.RIGHT_ELBOW]
                wrist = landmarks[self.mp_pose.PoseLandmark.RIGHT_WRIST]
            
            # Calculate vectors
            v1 = (shoulder.x - elbow.x, shoulder.y - elbow.y)
            v2 = (wrist.x - elbow.x, wrist.y - elbow.y)
            
            # Calculate angle
            dot_product = v1[0] * v2[0] + v1[1] * v2[1]
            magnitude1 = math.sqrt(v1[0]**2 + v1[1]**2)
            magnitude2 = math.sqrt(v2[0]**2 + v2[1]**2)
            
            if magnitude1 == 0 or magnitude2 == 0:
                return 180.0
            
            cos_angle = dot_product / (magnitude1 * magnitude2)
            cos_angle = max(-1.0, min(1.0, cos_angle))  # Clamp to [-1, 1]
            
            angle_radians = math.acos(cos_angle)
            angle_degrees = math.degrees(angle_radians)
            
            return angle_degrees
            
        except Exception as e:
            logger.debug(f"Error calculating elbow angle: {e}")
            return 180.0
    
    def draw_violence_detection(self, frame: np.ndarray, detection_result: Dict) -> np.ndarray:
        """Draw violence detection results on frame"""
        annotated_frame = frame.copy()
        
        if detection_result['detected']:
            # Draw warning overlay
            overlay = annotated_frame.copy()
            cv2.rectangle(overlay, (0, 0), (annotated_frame.shape[1], 100), (0, 0, 255), -1)
            annotated_frame = cv2.addWeighted(annotated_frame, 0.7, overlay, 0.3, 0)
            
            # Add warning text
            cv2.putText(annotated_frame, "VIOLENCE DETECTED!", (20, 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)
            
            confidence = detection_result['confidence']
            cv2.putText(annotated_frame, f"Confidence: {confidence:.2f}", (20, 80),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        return annotated_frame
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get detector statistics"""
        return {
            'confidence_threshold': self.confidence_threshold,
            'movement_threshold': self.movement_threshold,
            'frame_buffer_size': self.frame_buffer_size,
            'pose_history_length': len(self.pose_history),
            'movement_history_length': len(self.movement_history),
            'is_initialized': self.is_initialized,
            'mediapipe_available': MEDIAPIPE_AVAILABLE
        }