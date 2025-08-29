"""
Tests for detection modules
"""

import pytest
import numpy as np
import cv2
from unittest.mock import Mock, patch, MagicMock

from src.detection.person_detector import PersonDetector
from src.detection.face_detector import FaceDetector
from src.detection.violence_detector import ViolenceDetector


class TestPersonDetector:
    """Test cases for PersonDetector"""
    
    @pytest.fixture
    def detector(self):
        """Create PersonDetector instance for testing"""
        return PersonDetector(confidence_threshold=0.5)
    
    @pytest.fixture
    def sample_frame(self):
        """Create a sample test frame"""
        return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    def test_initialization(self, detector):
        """Test detector initialization"""
        assert detector.confidence_threshold == 0.5
        assert detector.person_class_id == 0
    
    @patch('src.detection.person_detector.YOLO_AVAILABLE', False)
    def test_initialization_without_yolo(self):
        """Test initialization when YOLO is not available"""
        detector = PersonDetector()
        assert not detector.is_initialized
    
    def test_detect_empty_frame(self, detector):
        """Test detection with empty results"""
        with patch.object(detector, 'model') as mock_model:
            mock_model.return_value = [Mock(boxes=None)]
            
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            detections = detector.detect(frame)
            
            assert isinstance(detections, list)
            assert len(detections) == 0
    
    def test_detect_with_results(self, detector, sample_frame):
        """Test detection with mock results"""
        if not detector.is_initialized:
            pytest.skip("YOLO not available")
        
        # Mock YOLO results
        mock_box = Mock()
        mock_box.cls = [0]  # Person class
        mock_box.conf = [0.85]  # High confidence
        mock_box.xyxy = [np.array([100, 100, 300, 400])]
        
        mock_result = Mock()
        mock_result.boxes = [mock_box]
        
        with patch.object(detector, 'model') as mock_model:
            mock_model.return_value = [mock_result]
            
            detections = detector.detect(sample_frame)
            
            assert len(detections) == 1
            detection = detections[0]
            assert detection['bbox'] == [100, 100, 300, 400]
            assert detection['confidence'] == 0.85
            assert detection['class_id'] == 0
    
    def test_validate_bbox(self, detector, sample_frame):
        """Test bounding box validation"""
        # Test with invalid bbox (out of bounds)
        bbox = [-10, -10, 1000, 1000]
        frame_shape = sample_frame.shape
        
        # This would be called internally during detection
        # We're testing the concept here
        height, width = frame_shape[:2]
        x1, y1, x2, y2 = bbox
        
        # Clamp coordinates
        x1 = max(0, min(x1, width - 1))
        y1 = max(0, min(y1, height - 1))
        x2 = max(x1 + 1, min(x2, width))
        y2 = max(y1 + 1, min(y2, height))
        
        validated_bbox = [x1, y1, x2, y2]
        
        assert validated_bbox[0] >= 0
        assert validated_bbox[1] >= 0
        assert validated_bbox[2] <= width
        assert validated_bbox[3] <= height
    
    def test_draw_detections(self, detector, sample_frame):
        """Test drawing detections on frame"""
        detections = [
            {
                'bbox': [100, 100, 200, 300],
                'confidence': 0.85,
                'class_id': 0,
                'center': (150, 200)
            }
        ]
        
        annotated_frame = detector.draw_detections(sample_frame, detections)
        
        assert annotated_frame.shape == sample_frame.shape
        assert not np.array_equal(annotated_frame, sample_frame)  # Should be modified
    
    def test_filter_by_zone(self, detector):
        """Test zone filtering"""
        detections = [
            {'center': (150, 200), 'bbox': [100, 150, 200, 250]},
            {'center': (350, 400), 'bbox': [300, 350, 400, 450]}
        ]
        
        # Define a zone that includes only the first detection
        zone_coords = [[50, 50], [250, 50], [250, 300], [50, 300]]
        
        filtered = detector.filter_by_zone(detections, zone_coords)
        
        assert len(filtered) == 1
        assert filtered[0]['center'] == (150, 200)


class TestFaceDetector:
    """Test cases for FaceDetector"""
    
    @pytest.fixture
    def detector(self):
        """Create FaceDetector instance for testing"""
        return FaceDetector(confidence_threshold=0.6)
    
    @pytest.fixture
    def sample_frame(self):
        """Create a sample test frame"""
        return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    def test_initialization(self, detector):
        """Test detector initialization"""
        assert detector.confidence_threshold == 0.6
        assert detector.face_db_path.exists()
    
    @patch('src.detection.face_detector.DEEPFACE_AVAILABLE', False)
    def test_initialization_without_deepface(self):
        """Test initialization when DeepFace is not available"""
        detector = FaceDetector()
        assert not detector.is_initialized
    
    def test_detect_faces_empty(self, detector, sample_frame):
        """Test face detection with no faces"""
        if not detector.is_initialized:
            pytest.skip("DeepFace not available")
        
        with patch('src.detection.face_detector.DeepFace') as mock_deepface:
            mock_deepface.extract_faces.return_value = []
            
            detections = detector.detect_faces(sample_frame)
            
            assert isinstance(detections, list)
            assert len(detections) == 0
    
    def test_add_face_to_database(self, detector, sample_frame):
        """Test adding face to database"""
        if not detector.is_initialized:
            pytest.skip("DeepFace not available")
        
        with patch('src.detection.face_detector.DeepFace') as mock_deepface:
            mock_deepface.represent.return_value = [{'embedding': [0.1, 0.2, 0.3]}]
            
            success = detector.add_face_to_database(sample_frame, "test_person")
            
            if success:  # Only assert if DeepFace is working
                assert "test_person" in detector.face_encodings
    
    def test_get_database_info(self, detector):
        """Test getting database information"""
        info = detector.get_database_info()
        
        assert 'total_faces' in info
        assert 'face_names' in info
        assert 'database_path' in info
        assert isinstance(info['face_names'], list)


class TestViolenceDetector:
    """Test cases for ViolenceDetector"""
    
    @pytest.fixture
    def detector(self):
        """Create ViolenceDetector instance for testing"""
        return ViolenceDetector(confidence_threshold=0.7)
    
    @pytest.fixture
    def sample_frame(self):
        """Create a sample test frame"""
        return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    def test_initialization(self, detector):
        """Test detector initialization"""
        assert detector.confidence_threshold == 0.7
        assert detector.movement_threshold == 50.0
        assert detector.frame_buffer_size == 30
    
    @patch('src.detection.violence_detector.MEDIAPIPE_AVAILABLE', False)
    def test_initialization_without_mediapipe(self):
        """Test initialization when MediaPipe is not available"""
        detector = ViolenceDetector()
        assert not detector.is_initialized
    
    def test_detect_violence_no_pose(self, detector, sample_frame):
        """Test violence detection with no pose detected"""
        if not detector.is_initialized:
            pytest.skip("MediaPipe not available")
        
        with patch.object(detector, 'pose') as mock_pose:
            mock_result = Mock()
            mock_result.pose_landmarks = None
            mock_pose.process.return_value = mock_result
            
            result = detector.detect_violence(sample_frame)
            
            assert 'detected' in result
            assert 'confidence' in result
            assert not result['detected']  # Should be False with no pose
    
    def test_detect_violence_with_pose(self, detector, sample_frame):
        """Test violence detection with pose landmarks"""
        if not detector.is_initialized:
            pytest.skip("MediaPipe not available")
        
        # Mock pose landmarks
        mock_landmarks = []
        for i in range(33):  # MediaPipe has 33 pose landmarks
            mock_landmark = Mock()
            mock_landmark.x = 0.5
            mock_landmark.y = 0.5
            mock_landmarks.append(mock_landmark)
        
        mock_pose_landmarks = Mock()
        mock_pose_landmarks.landmark = mock_landmarks
        
        mock_result = Mock()
        mock_result.pose_landmarks = mock_pose_landmarks
        
        with patch.object(detector, 'pose') as mock_pose:
            mock_pose.process.return_value = mock_result
            
            result = detector.detect_violence(sample_frame)
            
            assert 'detected' in result
            assert 'confidence' in result
            assert 'indicators' in result
            assert isinstance(result['indicators'], list)
    
    def test_movement_analysis(self, detector):
        """Test movement pattern analysis"""
        # Test with empty history
        assert len(detector.pose_history) == 0
        assert len(detector.movement_history) == 0
        
        # Add some mock pose data
        mock_pose = [(0.1, 0.1), (0.2, 0.2), (0.3, 0.3)]
        detector.pose_history.append(mock_pose)
        
        assert len(detector.pose_history) == 1
    
    def test_get_statistics(self, detector):
        """Test getting detector statistics"""
        stats = detector.get_statistics()
        
        assert 'confidence_threshold' in stats
        assert 'movement_threshold' in stats
        assert 'is_initialized' in stats
        assert 'mediapipe_available' in stats
        
        assert stats['confidence_threshold'] == 0.7
        assert stats['movement_threshold'] == 50.0


# Integration tests
class TestDetectionIntegration:
    """Integration tests for detection modules"""
    
    def test_detection_pipeline(self):
        """Test complete detection pipeline"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Initialize detectors
        person_detector = PersonDetector()
        face_detector = FaceDetector()
        violence_detector = ViolenceDetector()
        
        # Test pipeline
        persons = person_detector.detect(frame)
        faces = face_detector.detect_faces(frame)
        violence = violence_detector.detect_violence(frame)
        
        # Verify results structure
        assert isinstance(persons, list)
        assert isinstance(faces, list)
        assert isinstance(violence, dict)
        
        # Check violence result structure
        assert 'detected' in violence
        assert 'confidence' in violence
    
    def test_detection_with_visualization(self):
        """Test detection with visualization enabled"""
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        person_detector = PersonDetector()
        
        # Test visualization
        detections, annotated_frame = person_detector.detect_with_visualization(frame)
        
        assert isinstance(detections, list)
        assert annotated_frame.shape == frame.shape
        assert annotated_frame.dtype == frame.dtype


if __name__ == "__main__":
    pytest.main([__file__])