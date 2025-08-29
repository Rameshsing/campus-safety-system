"""
Video processing package for Campus Safety System
"""

from .capture import VideoCapture
from .stream_handler import StreamHandler

__all__ = ['VideoCapture', 'StreamHandler']