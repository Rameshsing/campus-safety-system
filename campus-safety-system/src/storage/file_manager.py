"""
File management for storing video clips, images, and other evidence files
"""

import os
import shutil
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import json
import cv2
import numpy as np
from collections import defaultdict

logger = logging.getLogger(__name__)


class FileManager:
    """
    Manages file storage for the Campus Safety System
    """
    
    def __init__(self, base_storage_path: str = "incidents"):
        self.base_path = Path(base_storage_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.clips_path = self.base_path / "clips"
        self.snapshots_path = self.base_path / "snapshots"
        self.reports_path = self.base_path / "reports"
        
        for path in [self.clips_path, self.snapshots_path, self.reports_path]:
            path.mkdir(parents=True, exist_ok=True)
        
        # Storage limits (in bytes)
        self.max_total_storage = 10 * 1024 * 1024 * 1024  # 10GB default
        self.max_file_age_days = 90  # 90 days default
        
        logger.info(f"File manager initialized at {base_storage_path}")
    
    def save_incident_clip(self, camera_id: str, incident_id: str, 
                          frames: List[np.ndarray], fps: int = 30,
                          metadata: Dict[str, Any] = None) -> Optional[str]:
        """
        Save video clip for an incident
        
        Args:
            camera_id: Camera identifier
            incident_id: Incident identifier
            frames: List of video frames
            fps: Frames per second for output video
            metadata: Additional metadata to save
            
        Returns:
            Path to saved clip file
        """
        if not frames:
            logger.warning("No frames provided for clip")
            return None
        
        try:
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{camera_id}_{incident_id}_{timestamp}.mp4"
            clip_path = self.clips_path / filename
            
            # Get frame dimensions
            height, width = frames[0].shape[:2]
            
            # Create video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(clip_path), fourcc, fps, (width, height))
            
            # Write frames
            for frame in frames:
                out.write(frame)
            
            out.release()
            
            # Save metadata
            if metadata:
                metadata_path = clip_path.with_suffix('.json')
                with open(metadata_path, 'w') as f:
                    json.dump(metadata, f, indent=2)
            
            # Calculate file hash for integrity
            file_hash = self._calculate_file_hash(clip_path)
            
            logger.info(f"Saved incident clip: {filename} (hash: {file_hash[:8]})")
            return str(clip_path)
            
        except Exception as e:
            logger.error(f"Error saving incident clip: {e}")
            return None
    
    def save_incident_snapshot(self, camera_id: str, incident_id: str,
                             frame: np.ndarray, 
                             metadata: Dict[str, Any] = None) -> Optional[str]:
        """
        Save snapshot image for an incident
        
        Args:
            camera_id: Camera identifier
            incident_id: Incident identifier
            frame: Image frame to save
            metadata: Additional metadata
            
        Returns:
            Path to saved snapshot file
        """
        try:
            # Generate filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{camera_id}_{incident_id}_{timestamp}.jpg"
            snapshot_path = self.snapshots_path / filename
            
            # Save image
            cv2.imwrite(str(snapshot_path), frame, 
                       [cv2.IMWRITE_JPEG_QUALITY, 95])
            
            # Save metadata
            if metadata:
                metadata_path = snapshot_path.with_suffix('.json')
                with open(metadata_path, 'w') as f:
                    json.dump(metadata, f, indent=2)
            
            # Calculate file hash
            file_hash = self._calculate_file_hash(snapshot_path)
            
            logger.info(f"Saved incident snapshot: {filename} (hash: {file_hash[:8]})")
            return str(snapshot_path)
            
        except Exception as e:
            logger.error(f"Error saving incident snapshot: {e}")
            return None
    
    def save_report(self, report_name: str, content: str, 
                   format_type: str = "txt") -> Optional[str]:
        """
        Save a text report
        
        Args:
            report_name: Name for the report
            content: Report content
            format_type: File format (txt, json, html)
            
        Returns:
            Path to saved report
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{report_name}_{timestamp}.{format_type}"
            report_path = self.reports_path / filename
            
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"Saved report: {filename}")
            return str(report_path)
            
        except Exception as e:
            logger.error(f"Error saving report: {e}")
            return None
    
    def get_file_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        """Get information about a file"""
        try:
            path = Path(file_path)
            if not path.exists():
                return None
            
            stat = path.stat()
            file_hash = self._calculate_file_hash(path)
            
            return {
                'path': str(path),
                'name': path.name,
                'size_bytes': stat.st_size,
                'created_at': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified_at': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                'hash': file_hash,
                'extension': path.suffix
            }
            
        except Exception as e:
            logger.error(f"Error getting file info: {e}")
            return None
    
    def list_incident_files(self, incident_id: str = None,
                           camera_id: str = None,
                           start_date: datetime = None,
                           end_date: datetime = None) -> List[Dict[str, Any]]:
        """List files with optional filters"""
        files = []
        
        try:
            # Search in clips and snapshots
            for search_path in [self.clips_path, self.snapshots_path]:
                for file_path in search_path.iterdir():
                    if file_path.is_file() and not file_path.suffix == '.json':
                        
                        # Apply filters
                        if incident_id and incident_id not in file_path.name:
                            continue
                        
                        if camera_id and not file_path.name.startswith(camera_id):
                            continue
                        
                        # Date filtering based on file modification time
                        if start_date or end_date:
                            file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                            if start_date and file_time < start_date:
                                continue
                            if end_date and file_time > end_date:
                                continue
                        
                        file_info = self.get_file_info(str(file_path))
                        if file_info:
                            file_info['type'] = 'clip' if search_path == self.clips_path else 'snapshot'
                            files.append(file_info)
            
            return sorted(files, key=lambda x: x['created_at'], reverse=True)
            
        except Exception as e:
            logger.error(f"Error listing files: {e}")
            return []
    
    def delete_file(self, file_path: str) -> bool:
        """Delete a file and its metadata"""
        try:
            path = Path(file_path)
            if not path.exists():
                return False
            
            # Delete main file
            path.unlink()
            
            # Delete metadata file if exists
            metadata_path = path.with_suffix('.json')
            if metadata_path.exists():
                metadata_path.unlink()
            
            logger.info(f"Deleted file: {path.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            return False
    
    def cleanup_old_files(self, days_to_keep: int = None) -> Dict[str, Any]:
        """Clean up old files beyond retention period"""
        if days_to_keep is None:
            days_to_keep = self.max_file_age_days
        
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        deleted_files = []
        freed_space = 0
        
        try:
            for search_path in [self.clips_path, self.snapshots_path, self.reports_path]:
                for file_path in search_path.iterdir():
                    if file_path.is_file():
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        
                        if file_time < cutoff_date:
                            file_size = file_path.stat().st_size
                            
                            # Delete metadata file first if exists
                            metadata_path = file_path.with_suffix('.json')
                            if metadata_path.exists():
                                metadata_path.unlink()
                            
                            # Delete main file
                            file_path.unlink()
                            
                            deleted_files.append(str(file_path))
                            freed_space += file_size
            
            logger.info(f"Cleanup completed: {len(deleted_files)} files deleted, "
                       f"{freed_space / (1024*1024):.1f}MB freed")
            
            return {
                'deleted_files_count': len(deleted_files),
                'freed_space_bytes': freed_space,
                'deleted_files': deleted_files
            }
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            return {'error': str(e)}
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage usage statistics"""
        try:
            stats = {
                'total_size_bytes': 0,
                'file_counts': defaultdict(int),
                'size_by_type': defaultdict(int),
                'oldest_file': None,
                'newest_file': None
            }
            
            oldest_time = float('inf')
            newest_time = 0
            
            for search_path in [self.clips_path, self.snapshots_path, self.reports_path]:
                path_type = search_path.name
                
                for file_path in search_path.iterdir():
                    if file_path.is_file() and not file_path.suffix == '.json':
                        file_size = file_path.stat().st_size
                        file_time = file_path.stat().st_mtime
                        
                        stats['total_size_bytes'] += file_size
                        stats['file_counts'][path_type] += 1
                        stats['size_by_type'][path_type] += file_size
                        
                        if file_time < oldest_time:
                            oldest_time = file_time
                            stats['oldest_file'] = {
                                'path': str(file_path),
                                'date': datetime.fromtimestamp(file_time).isoformat()
                            }
                        
                        if file_time > newest_time:
                            newest_time = file_time
                            stats['newest_file'] = {
                                'path': str(file_path),
                                'date': datetime.fromtimestamp(file_time).isoformat()
                            }
            
            # Convert defaultdicts to regular dicts
            stats['file_counts'] = dict(stats['file_counts'])
            stats['size_by_type'] = dict(stats['size_by_type'])
            
            # Calculate usage percentage
            usage_percentage = (stats['total_size_bytes'] / self.max_total_storage * 100 
                             if self.max_total_storage > 0 else 0)
            stats['usage_percentage'] = usage_percentage
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting storage stats: {e}")
            return {}
    
    def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of a file"""
        try:
            hash_sha256 = hashlib.sha256()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
            
        except Exception as e:
            logger.error(f"Error calculating file hash: {e}")
            return ""
    
    def verify_file_integrity(self, file_path: str, expected_hash: str) -> bool:
        """Verify file integrity using hash"""
        try:
            actual_hash = self._calculate_file_hash(Path(file_path))
            return actual_hash == expected_hash
            
        except Exception as e:
            logger.error(f"Error verifying file integrity: {e}")
            return False
    
    def backup_files(self, backup_path: str, 
                    include_clips: bool = True,
                    include_snapshots: bool = True,
                    include_reports: bool = True) -> bool:
        """Create backup of stored files"""
        try:
            backup_dir = Path(backup_path)
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy directories
            if include_clips and self.clips_path.exists():
                shutil.copytree(self.clips_path, backup_dir / "clips", 
                              dirs_exist_ok=True)
            
            if include_snapshots and self.snapshots_path.exists():
                shutil.copytree(self.snapshots_path, backup_dir / "snapshots",
                              dirs_exist_ok=True)
            
            if include_reports and self.reports_path.exists():
                shutil.copytree(self.reports_path, backup_dir / "reports",
                              dirs_exist_ok=True)
            
            logger.info(f"Files backed up to {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error backing up files: {e}")
            return False
    
    def set_storage_limits(self, max_storage_bytes: int, max_age_days: int):
        """Set storage limits"""
        self.max_total_storage = max_storage_bytes
        self.max_file_age_days = max_age_days
        logger.info(f"Storage limits updated: {max_storage_bytes} bytes, {max_age_days} days")