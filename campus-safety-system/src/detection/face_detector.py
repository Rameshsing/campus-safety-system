"""
Face detection and recognition module using DeepFace
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
import os
import pickle
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    logger.warning("DeepFace not available. Install with: pip install deepface")


class FaceDetector:
    """
    Face detection and recognition using DeepFace
    """
    
    def __init__(self, 
                 model_name: str = "ArcFace", 
                 detector_backend: str = "opencv",
                 confidence_threshold: float = 0.6,
                 face_db_path: str = "data/face_database"):
        """
        Initialize face detector
        
        Args:
            model_name: Face recognition model ('VGG-Face', 'Facenet', 'ArcFace', 'Dlib', 'SFace')
            detector_backend: Face detection backend ('opencv', 'ssd', 'dlib', 'mtcnn', 'retinaface')
            confidence_threshold: Minimum confidence for face recognition
            face_db_path: Path to face database directory
        """
        self.model_name = model_name
        self.detector_backend = detector_backend
        self.confidence_threshold = confidence_threshold
        self.face_db_path = Path(face_db_path)
        
        # Face database
        self.face_encodings = {}
        self.is_initialized = False
        
        # Create face database directory
        self.face_db_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize
        self._initialize_model()
        self._load_face_database()
    
    def _initialize_model(self):
        """Initialize DeepFace model"""
        if not DEEPFACE_AVAILABLE:
            logger.error("DeepFace not available. Face detection will not work.")
            return
        
        try:
            # Test DeepFace by running a small detection
            test_image = np.ones((100, 100, 3), dtype=np.uint8) * 128
            DeepFace.extract_faces(test_image, detector_backend=self.detector_backend, enforce_detection=False)
            
            self.is_initialized = True
            logger.info(f"Face detector initialized with model: {self.model_name}")
            
        except Exception as e:
            logger.error(f"Failed to initialize DeepFace: {e}")
            self.is_initialized = False
    
    def _load_face_database(self):
        """Load face encodings from database"""
        try:
            encodings_file = self.face_db_path / "face_encodings.pkl"
            if encodings_file.exists():
                with open(encodings_file, 'rb') as f:
                    self.face_encodings = pickle.load(f)
                logger.info(f"Loaded {len(self.face_encodings)} face encodings from database")
            else:
                logger.info("No existing face database found. Starting with empty database.")
                
        except Exception as e:
            logger.error(f"Error loading face database: {e}")
            self.face_encodings = {}
    
    def _save_face_database(self):
        """Save face encodings to database"""
        try:
            encodings_file = self.face_db_path / "face_encodings.pkl"
            with open(encodings_file, 'wb') as f:
                pickle.dump(self.face_encodings, f)
            logger.info(f"Saved {len(self.face_encodings)} face encodings to database")
            
        except Exception as e:
            logger.error(f"Error saving face database: {e}")
    
    def detect_faces(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect faces in frame
        
        Args:
            frame: Input frame (BGR format)
            
        Returns:
            List of face detection dictionaries
        """
        if not self.is_initialized:
            return []
        
        try:
            # Convert BGR to RGB for DeepFace
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Extract faces
            face_objs = DeepFace.extract_faces(
                rgb_frame, 
                detector_backend=self.detector_backend,
                enforce_detection=False,
                align=True
            )
            
            # Get face regions for bounding boxes
            try:
                face_locations = DeepFace.extract_faces(
                    rgb_frame,
                    detector_backend=self.detector_backend,
                    enforce_detection=False,
                    align=False
                )
            except:
                face_locations = []
            
            detections = []
            h, w = frame.shape[:2]
            
            for i, face_obj in enumerate(face_objs):
                if face_obj is not None:
                    # Estimate bounding box (DeepFace doesn't always return exact coordinates)
                    face_h, face_w = face_obj.shape[:2]
                    
                    # Simple bounding box estimation
                    x1 = max(0, int(w * 0.1 * i))  # Rough estimation
                    y1 = max(0, int(h * 0.1 * i))
                    x2 = min(w, x1 + int(face_w * 4))  # Scale up from face chip
                    y2 = min(h, y1 + int(face_h * 4))
                    
                    detection = {
                        'bbox': [x1, y1, x2, y2],
                        'confidence': 0.8,  # Default confidence
                        'face_chip': face_obj,
                        'center': ((x1 + x2) // 2, (y1 + y2) // 2)
                    }
                    
                    detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Error in face detection: {e}")
            return []
    
    def recognize_faces(self, frame: np.ndarray, face_detections: List[Dict] = None) -> List[Dict[str, Any]]:
        """
        Recognize faces in frame
        
        Args:
            frame: Input frame
            face_detections: Pre-detected faces (if None, will detect first)
            
        Returns:
            List of recognition results
        """
        if not self.is_initialized or not self.face_encodings:
            return []
        
        if face_detections is None:
            face_detections = self.detect_faces(frame)
        
        recognition_results = []
        
        try:
            for detection in face_detections:
                face_chip = detection.get('face_chip')
                if face_chip is not None:
                    # Get face encoding
                    try:
                        encoding = DeepFace.represent(
                            face_chip,
                            model_name=self.model_name,
                            enforce_detection=False
                        )[0]['embedding']
                        
                        # Compare with known faces
                        best_match = None
                        best_distance = float('inf')
                        
                        for name, known_encoding in self.face_encodings.items():
                            # Calculate distance (similarity)
                            distance = np.linalg.norm(np.array(encoding) - np.array(known_encoding))
                            
                            if distance < best_distance:
                                best_distance = distance
                                best_match = name
                        
                        # Check if match is good enough
                        if best_match and best_distance < (1.0 - self.confidence_threshold):
                            recognition_results.append({
                                **detection,
                                'identity': best_match,
                                'distance': best_distance,
                                'confidence': 1.0 - best_distance
                            })
                        else:
                            recognition_results.append({
                                **detection,
                                'identity': 'Unknown',
                                'distance': best_distance,
                                'confidence': 0.0
                            })
                    
                    except Exception as e:
                        logger.error(f"Error in face recognition: {e}")
                        recognition_results.append({
                            **detection,
                            'identity': 'Error',
                            'confidence': 0.0
                        })
        
        except Exception as e:
            logger.error(f"Error in face recognition process: {e}")
        
        return recognition_results
    
    def add_face_to_database(self, frame: np.ndarray, name: str, bbox: List[int] = None) -> bool:
        """
        Add a face to the recognition database
        
        Args:
            frame: Frame containing the face
            name: Name/ID for the person
            bbox: Bounding box [x1, y1, x2, y2] (if None, will detect)
            
        Returns:
            Success status
        """
        if not self.is_initialized:
            return False
        
        try:
            if bbox:
                # Crop face from bounding box
                x1, y1, x2, y2 = bbox
                face_crop = frame[y1:y2, x1:x2]
            else:
                face_crop = frame
            
            # Convert to RGB
            rgb_face = cv2.cvtColor(face_crop, cv2.COLOR_BGR2RGB)
            
            # Get face encoding
            encoding = DeepFace.represent(
                rgb_face,
                model_name=self.model_name,
                enforce_detection=False
            )[0]['embedding']
            
            # Add to database
            self.face_encodings[name] = encoding
            
            # Save face image
            face_image_path = self.face_db_path / f"{name}.jpg"
            cv2.imwrite(str(face_image_path), face_crop)
            
            # Save database
            self._save_face_database()
            
            logger.info(f"Added face for '{name}' to database")
            return True
            
        except Exception as e:
            logger.error(f"Error adding face to database: {e}")
            return False
    
    def remove_face_from_database(self, name: str) -> bool:
        """Remove a face from the database"""
        try:
            if name in self.face_encodings:
                del self.face_encodings[name]
                
                # Remove image file
                face_image_path = self.face_db_path / f"{name}.jpg"
                if face_image_path.exists():
                    face_image_path.unlink()
                
                # Save database
                self._save_face_database()
                
                logger.info(f"Removed face '{name}' from database")
                return True
            else:
                logger.warning(f"Face '{name}' not found in database")
                return False
                
        except Exception as e:
            logger.error(f"Error removing face from database: {e}")
            return False
    
    def draw_face_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """Draw face detection results on frame"""
        annotated_frame = frame.copy()
        
        for detection in detections:
            bbox = detection['bbox']
            identity = detection.get('identity', 'Unknown')
            confidence = detection.get('confidence', 0.0)
            
            # Draw bounding box
            color = (0, 255, 0) if identity != 'Unknown' else (0, 0, 255)
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
            
            # Draw label
            if identity != 'Unknown':
                label = f"{identity}: {confidence:.2f}"
            else:
                label = "Unknown"
            
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0]
            cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - label_size[1] - 10),
                         (bbox[0] + label_size[0], bbox[1]), color, -1)
            
            cv2.putText(annotated_frame, label, (bbox[0], bbox[1] - 5),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return annotated_frame
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get information about the face database"""
        return {
            'total_faces': len(self.face_encodings),
            'face_names': list(self.face_encodings.keys()),
            'database_path': str(self.face_db_path),
            'model_name': self.model_name,
            'detector_backend': self.detector_backend
        }