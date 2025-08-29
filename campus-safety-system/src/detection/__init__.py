"""
AI Detection modules for Campus Safety System
"""

from .person_detector import PersonDetector
from .face_detector import FaceDetector
from .violence_detector import ViolenceDetector

__all__ = ['PersonDetector', 'FaceDetector', 'ViolenceDetector']