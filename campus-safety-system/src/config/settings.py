"""
Configuration management for Campus Safety System
"""

import yaml
import json
import os
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class Config:
    """
    Configuration manager for the Campus Safety System
    Handles loading and accessing configuration from various sources
    """
    
    def __init__(self):
        """Initialize configuration with default values"""
        self.cameras: Dict[str, Any] = {}
        self.system_config: Dict[str, Any] = {
            'video': {
                'default_fps': 30,
                'buffer_size': 10,
                'recording_duration': 30  # seconds for incident clips
            },
            'detection': {
                'person_confidence': 0.5,
                'face_confidence': 0.5,
                'violence_threshold': 0.7
            },
            'alerts': {
                'email_enabled': False,
                'sms_enabled': False,
                'dashboard_alerts': True
            },
            'storage': {
                'incidents_path': 'incidents/',
                'max_storage_days': 30,
                'auto_cleanup': True
            }
        }
        
        self.zones: Dict[str, Any] = {}
        self.rules: Dict[str, Any] = {}
        
    def load_camera_config(self, config_path: str):
        """Load camera configuration from YAML file"""
        try:
            if not os.path.exists(config_path):
                logger.warning(f"Camera config file not found: {config_path}")
                self._create_default_camera_config(config_path)
            
            with open(config_path, 'r') as file:
                config_data = yaml.safe_load(file)
                self.cameras = config_data.get('cameras', {})
                self.zones = config_data.get('zones', {})
                
            logger.info(f"Loaded configuration for {len(self.cameras)} cameras")
            
        except Exception as e:
            logger.error(f"Failed to load camera config: {e}")
            raise
    
    def _create_default_camera_config(self, config_path: str):
        """Create a default camera configuration file"""
        default_config = {
            'cameras': {
                'cam_01': {
                    'name': 'Main Entrance',
                    'source': 0,  # Default webcam
                    'type': 'webcam',
                    'fps': 30,
                    'resolution': [640, 480],
                    'enabled_modules': {
                        'person_detection': True,
                        'face_recognition': False,
                        'violence_detection': False,
                        'crowd_analysis': False
                    },
                    'zones': ['entrance'],
                    'active_hours': {
                        'start': '00:00',
                        'end': '23:59'
                    }
                }
            },
            'zones': {
                'entrance': {
                    'name': 'Main Entrance Zone',
                    'coordinates': [[0, 0], [640, 0], [640, 480], [0, 480]],
                    'rules': ['after_hours_detection', 'person_count']
                }
            }
        }
        
        # Create config directory if it doesn't exist
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        
        with open(config_path, 'w') as file:
            yaml.dump(default_config, file, default_flow_style=False)
        
        logger.info(f"Created default camera config at {config_path}")
        
        # Load the newly created config
        self.cameras = default_config['cameras']
        self.zones = default_config['zones']
    
    def get_cameras(self) -> Dict[str, Any]:
        """Get all camera configurations"""
        return self.cameras
    
    def get_camera_config(self, camera_id: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific camera"""
        return self.cameras.get(camera_id)
    
    def get_system_config(self, key: str = None) -> Any:
        """Get system configuration"""
        if key:
            return self._get_nested_value(self.system_config, key)
        return self.system_config
    
    def get_zones(self) -> Dict[str, Any]:
        """Get all zone configurations"""
        return self.zones
    
    def get_zone_config(self, zone_id: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific zone"""
        return self.zones.get(zone_id)
    
    def update_camera_config(self, camera_id: str, config: Dict[str, Any]):
        """Update configuration for a specific camera"""
        if camera_id in self.cameras:
            self.cameras[camera_id].update(config)
            logger.info(f"Updated config for camera {camera_id}")
        else:
            logger.warning(f"Camera {camera_id} not found for config update")
    
    def save_camera_config(self, config_path: str):
        """Save current camera configuration to file"""
        try:
            config_data = {
                'cameras': self.cameras,
                'zones': self.zones
            }
            
            with open(config_path, 'w') as file:
                yaml.dump(config_data, file, default_flow_style=False)
            
            logger.info(f"Saved camera config to {config_path}")
            
        except Exception as e:
            logger.error(f"Failed to save camera config: {e}")
            raise
    
    def _get_nested_value(self, dictionary: Dict, key: str) -> Any:
        """Get nested dictionary value using dot notation"""
        keys = key.split('.')
        value = dictionary
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        
        return value


# Global config instance
config_instance = Config()


def get_config() -> Config:
    """Get the global configuration instance"""
    return config_instance