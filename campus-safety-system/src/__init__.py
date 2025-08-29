"""
Campus Safety System - Main Package
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

# Package level imports
from .main import CampusSafetySystem
from .config.settings import Config

__all__ = ['CampusSafetySystem', 'Config']