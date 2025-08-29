"""
Main application entry point for Campus Safety System
"""

import cv2
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional
import threading
import signal
import sys

from .config.settings import Config
from .video.capture import VideoCapture
from .video.stream_handler import StreamHandler

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/campus_safety.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class CampusSafetySystem:
    """
    Main orchestrator for the Campus Safety System
    Manages video capture, AI processing, and alerting
    """
    
    def __init__(self, config_path: str = "src/config/camera_config.yaml"):
        """Initialize the campus safety system"""
        self.config = Config()
        self.config.load_camera_config(config_path)
        
        self.video_captures: Dict[str, VideoCapture] = {}
        self.stream_handlers: Dict[str, StreamHandler] = {}
        self.running = False
        
        # Thread management
        self.threads = []
        self.shutdown_event = threading.Event()
        
        logger.info("Campus Safety System initialized")
    
    def setup_cameras(self):
        """Initialize all configured cameras"""
        try:
            cameras = self.config.get_cameras()
            logger.info(f"Setting up {len(cameras)} cameras")
            
            for camera_id, camera_config in cameras.items():
                # Create video capture for each camera
                video_capture = VideoCapture(
                    camera_id=camera_id,
                    source=camera_config.get('source', 0),
                    fps=camera_config.get('fps', 30)
                )
                
                # Create stream handler for processing
                stream_handler = StreamHandler(
                    camera_id=camera_id,
                    video_capture=video_capture,
                    config=camera_config
                )
                
                self.video_captures[camera_id] = video_capture
                self.stream_handlers[camera_id] = stream_handler
                
                logger.info(f"Camera {camera_id} setup complete")
                
        except Exception as e:
            logger.error(f"Failed to setup cameras: {e}")
            raise
    
    def start_processing(self):
        """Start video processing for all cameras"""
        if self.running:
            logger.warning("System is already running")
            return
        
        self.running = True
        logger.info("Starting video processing...")
        
        try:
            # Start a thread for each camera
            for camera_id, stream_handler in self.stream_handlers.items():
                thread = threading.Thread(
                    target=self._process_camera_stream,
                    args=(camera_id, stream_handler),
                    daemon=True
                )
                thread.start()
                self.threads.append(thread)
                logger.info(f"Started processing thread for camera {camera_id}")
            
            logger.info("All cameras started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start processing: {e}")
            self.stop_processing()
            raise
    
    def _process_camera_stream(self, camera_id: str, stream_handler: StreamHandler):
        """Process individual camera stream in a separate thread"""
        logger.info(f"Processing started for camera {camera_id}")
        
        while self.running and not self.shutdown_event.is_set():
            try:
                # Process one frame
                stream_handler.process_frame()
                
                # Small delay to prevent CPU overload
                time.sleep(0.001)  # 1ms delay
                
            except Exception as e:
                logger.error(f"Error processing camera {camera_id}: {e}")
                time.sleep(1)  # Wait before retrying
        
        logger.info(f"Processing stopped for camera {camera_id}")
    
    def stop_processing(self):
        """Stop all video processing"""
        if not self.running:
            return
        
        logger.info("Stopping video processing...")
        self.running = False
        self.shutdown_event.set()
        
        # Wait for all threads to finish
        for thread in self.threads:
            thread.join(timeout=5)
        
        # Clean up video captures
        for video_capture in self.video_captures.values():
            video_capture.release()
        
        logger.info("All processing stopped")
    
    def get_status(self) -> Dict:
        """Get system status"""
        return {
            'running': self.running,
            'cameras': len(self.video_captures),
            'active_threads': len([t for t in self.threads if t.is_alive()]),
            'timestamp': datetime.now().isoformat()
        }
    
    def run(self):
        """Main run method"""
        try:
            # Setup signal handlers for graceful shutdown
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)
            
            # Initialize and start system
            self.setup_cameras()
            self.start_processing()
            
            logger.info("Campus Safety System is running. Press Ctrl+C to stop.")
            
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Received interrupt signal")
        except Exception as e:
            logger.error(f"System error: {e}")
        finally:
            self.stop_processing()
            logger.info("Campus Safety System stopped")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}")
        self.running = False


def main():
    """Main entry point"""
    print("Starting Campus Safety System...")
    
    # Create and run the system
    system = CampusSafetySystem()
    system.run()


if __name__ == "__main__":
    main()