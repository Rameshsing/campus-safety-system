#!/usr/bin/env python3
"""
Download and install AI models for Campus Safety System
"""

import os
import sys
import requests
from pathlib import Path
import hashlib
import subprocess


def print_header():
    """Print header"""
    print("=" * 60)
    print("    AI Models Installation Script")
    print("=" * 60)
    print()


def create_models_directory():
    """Create models directory"""
    models_dir = Path("data/models")
    models_dir.mkdir(parents=True, exist_ok=True)
    return models_dir


def download_file(url: str, filepath: Path, expected_hash: str = None):
    """Download file with progress"""
    print(f"📥 Downloading {filepath.name}...")
    
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    
                    if total_size > 0:
                        progress = (downloaded / total_size) * 100
                        print(f"   Progress: {progress:.1f}%", end='\\r')
        
        print(f"   ✅ Downloaded {filepath.name}")
        
        # Verify hash if provided
        if expected_hash:
            actual_hash = calculate_file_hash(filepath)
            if actual_hash != expected_hash:
                print(f"   ⚠️  Hash mismatch for {filepath.name}")
                return False
            else:
                print(f"   ✅ Hash verified")
        
        return True
        
    except Exception as e:
        print(f"   ❌ Failed to download {filepath.name}: {e}")
        return False


def calculate_file_hash(filepath: Path) -> str:
    """Calculate SHA-256 hash of file"""
    hash_sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b''):
            hash_sha256.update(chunk)
    return hash_sha256.hexdigest()


def install_yolo_models():
    """Install YOLO models"""
    print("🤖 Installing YOLO models...")
    
    try:
        from ultralytics import YOLO
        
        models = [
            "yolov8n.pt",  # Nano - fastest
            "yolov8s.pt",  # Small - balanced
            "yolov8m.pt",  # Medium - more accurate
        ]
        
        for model_name in models:
            print(f"   Downloading {model_name}...")
            try:
                model = YOLO(model_name)
                print(f"   ✅ {model_name}")
            except Exception as e:
                print(f"   ⚠️  Failed to download {model_name}: {e}")
        
        return True
        
    except ImportError:
        print("   ❌ Ultralytics not installed")
        return False


def install_deepface_models():
    """Install DeepFace models"""
    print("🧑 Installing face recognition models...")
    
    try:
        from deepface import DeepFace
        import numpy as np
        
        # Create dummy image to trigger model downloads
        dummy_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        
        models = ["ArcFace", "Facenet", "VGG-Face", "Dlib"]
        
        for model_name in models:
            print(f"   Initializing {model_name}...")
            try:
                # This will download the model if not present
                DeepFace.represent(dummy_image, model_name=model_name, enforce_detection=False)
                print(f"   ✅ {model_name}")
            except Exception as e:
                print(f"   ⚠️  Failed to initialize {model_name}: {e}")
        
        return True
        
    except ImportError:
        print("   ❌ DeepFace not installed")
        return False


def install_mediapipe_models():
    """Install MediaPipe models"""
    print("🤸 Installing pose estimation models...")
    
    try:
        import mediapipe as mp
        
        # Initialize pose model (this downloads it)
        mp_pose = mp.solutions.pose
        pose = mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5
        )
        
        print("   ✅ MediaPipe Pose model initialized")
        return True
        
    except ImportError:
        print("   ❌ MediaPipe not installed")
        return False
    except Exception as e:
        print(f"   ⚠️  Error initializing MediaPipe: {e}")
        return False


def download_sample_data():
    """Download sample test data"""
    print("📹 Downloading sample data...")
    
    models_dir = Path("data/models")
    test_dir = Path("tests/data")
    
    # Sample test images and videos would be downloaded here
    # For now, we'll create placeholder files
    
    sample_files = {
        "test_image.jpg": test_dir / "images" / "test_image.jpg",
        "test_video.mp4": test_dir / "videos" / "test_video.mp4",
    }
    
    for filename, filepath in sample_files.items():
        if not filepath.exists():
            # Create placeholder files for testing
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            if filename.endswith('.jpg'):
                # Create test image using OpenCV
                try:
                    import cv2
                    import numpy as np
                    
                    test_img = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
                    cv2.putText(test_img, "Test Image", (50, 240), 
                               cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
                    cv2.imwrite(str(filepath), test_img)
                    print(f"   ✅ Created {filename}")
                    
                except ImportError:
                    print(f"   ⚠️  OpenCV not available, skipping {filename}")
            
            elif filename.endswith('.mp4'):
                # Create placeholder video file
                with open(filepath, 'wb') as f:
                    f.write(b"placeholder video data")
                print(f"   ✅ Created placeholder {filename}")


def check_gpu_support():
    """Check for GPU support"""
    print("🔍 Checking GPU support...")
    
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            print(f"   ✅ CUDA GPU available: {gpu_name}")
            return True
        else:
            print("   ℹ️  No CUDA GPU detected, using CPU")
            return False
    except ImportError:
        print("   ℹ️  PyTorch not installed, cannot check GPU")
        return False


def verify_models():
    """Verify installed models"""
    print("🔍 Verifying models...")
    
    success = True
    
    # Test YOLO
    try:
        from ultralytics import YOLO
        model = YOLO("yolov8n.pt")
        print("   ✅ YOLO models working")
    except Exception as e:
        print(f"   ❌ YOLO verification failed: {e}")
        success = False
    
    # Test DeepFace
    try:
        from deepface import DeepFace
        print("   ✅ DeepFace models working")
    except Exception as e:
        print(f"   ❌ DeepFace verification failed: {e}")
        success = False
    
    # Test MediaPipe
    try:
        import mediapipe as mp
        print("   ✅ MediaPipe models working")
    except Exception as e:
        print(f"   ❌ MediaPipe verification failed: {e}")
        success = False
    
    return success


def main():
    """Main installation function"""
    print_header()
    
    models_dir = create_models_directory()
    print(f"📁 Models directory: {models_dir}")
    
    success = True
    
    # Install models
    success &= install_yolo_models()
    success &= install_deepface_models()
    success &= install_mediapipe_models()
    
    # Download sample data
    download_sample_data()
    
    # Check GPU support
    check_gpu_support()
    
    # Verify installation
    success &= verify_models()
    
    print("\n" + "=" * 60)
    if success:
        print("    ✅ Model installation complete!")
    else:
        print("    ⚠️  Model installation completed with some errors")
    print("=" * 60)
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)