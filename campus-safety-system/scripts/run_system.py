#!/usr/bin/env python3
"""
Run the Campus Safety System with proper configuration
"""

import sys
import os
import argparse
import signal
from pathlib import Path
import yaml
import logging

# Add src to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))


def setup_signal_handlers(system):
    """Setup signal handlers for graceful shutdown"""
    def signal_handler(sig, frame):
        print("\\n🛑 Shutting down system...")
        if system:
            system.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def load_configuration(config_path: str) -> dict:
    """Load configuration from file"""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        print(f"❌ Configuration file not found: {config_path}")
        return None
    except yaml.YAMLError as e:
        print(f"❌ Error parsing configuration file: {e}")
        return None


def validate_configuration(config: dict) -> bool:
    """Validate configuration"""
    if not config:
        return False
    
    # Check required sections
    required_sections = ['cameras', 'system']
    for section in required_sections:
        if section not in config:
            print(f"❌ Missing required configuration section: {section}")
            return False
    
    # Check cameras
    if not config['cameras']:
        print("❌ No cameras configured")
        return False
    
    return True


def check_dependencies():
    """Check if required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    required_packages = [
        ('cv2', 'opencv-python'),
        ('numpy', 'numpy'),
        ('yaml', 'PyYAML')
    ]
    
    optional_packages = [
        ('ultralytics', 'ultralytics'),
        ('deepface', 'deepface'),
        ('mediapipe', 'mediapipe')
    ]
    
    missing_required = []
    missing_optional = []
    
    for module_name, package_name in required_packages:
        try:
            __import__(module_name)
            print(f"   ✅ {package_name}")
        except ImportError:
            print(f"   ❌ {package_name}")
            missing_required.append(package_name)
    
    for module_name, package_name in optional_packages:
        try:
            __import__(module_name)
            print(f"   ✅ {package_name}")
        except ImportError:
            print(f"   ⚠️  {package_name} (optional)")
            missing_optional.append(package_name)
    
    if missing_required:
        print(f"\\n❌ Missing required packages: {', '.join(missing_required)}")
        print("Install with: pip install " + " ".join(missing_required))
        return False
    
    if missing_optional:
        print(f"\\nℹ️  Optional packages not installed: {', '.join(missing_optional)}")
        print("Some features may not be available.")
    
    return True


def setup_logging(log_level: str = "INFO"):
    """Setup logging configuration"""
    from src.utils.logger import setup_logger
    
    logger = setup_logger(
        name="campus_safety",
        log_level=log_level,
        log_dir="data/logs"
    )
    
    return logger


def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Campus Safety System")
    parser.add_argument(
        "--config", "-c",
        default="config/camera_config.yaml",
        help="Configuration file path"
    )
    parser.add_argument(
        "--log-level", "-l",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level"
    )
    parser.add_argument(
        "--no-gui",
        action="store_true",
        help="Run without GUI (headless mode)"
    )
    parser.add_argument(
        "--test-mode",
        action="store_true",
        help="Run in test mode with dummy data"
    )
    
    args = parser.parse_args()
    
    print("🛡️  Campus Safety System")
    print("=" * 40)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Setup logging
    logger = setup_logging(args.log_level)
    logger.info("Starting Campus Safety System")
    
    # Load configuration
    config = load_configuration(args.config)
    if not validate_configuration(config):
        sys.exit(1)
    
    print(f"✅ Configuration loaded from {args.config}")
    
    try:
        # Import and initialize system
        from src.main import CampusSafetySystem
        
        system = CampusSafetySystem(
            config=config,
            gui_enabled=not args.no_gui,
            test_mode=args.test_mode
        )
        
        # Setup signal handlers for graceful shutdown
        setup_signal_handlers(system)
        
        print("🚀 Starting system...")
        system.start()
        
        # Keep main thread alive
        try:
            system.wait_for_completion()
        except KeyboardInterrupt:
            pass
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure all source files are in place")
        sys.exit(1)
    except Exception as e:
        print(f"❌ System error: {e}")
        logger.error(f"System error: {e}", exc_info=True)
        sys.exit(1)
    finally:
        print("\\n🛑 System stopped")


if __name__ == "__main__":
    main()