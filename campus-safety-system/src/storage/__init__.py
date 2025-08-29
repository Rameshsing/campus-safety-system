"""
Storage module for Campus Safety System
"""

from .database import DatabaseManager
from .file_manager import FileManager

__all__ = ['DatabaseManager', 'FileManager']