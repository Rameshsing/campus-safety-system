"""
Database management for storing incidents, configurations, and audit logs
"""

import sqlite3
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Manages SQLite database for the Campus Safety System
    """
    
    def __init__(self, db_path: str = "data/campus_safety.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create database and tables
        self._initialize_database()
        
        logger.info(f"Database initialized at {db_path}")
    
    def _initialize_database(self):
        """Initialize database with required tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create incidents table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS incidents (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        incident_id TEXT UNIQUE NOT NULL,
                        camera_id TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        priority TEXT NOT NULL,
                        timestamp DATETIME NOT NULL,
                        description TEXT,
                        detection_data TEXT,
                        evidence_files TEXT,
                        resolved BOOLEAN DEFAULT FALSE,
                        resolved_by TEXT,
                        resolved_at DATETIME,
                        notes TEXT,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create users table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT UNIQUE NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        role TEXT NOT NULL,
                        permissions TEXT,
                        active BOOLEAN DEFAULT TRUE,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        last_login DATETIME
                    )
                """)
                
                # Create audit_logs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS audit_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER,
                        action TEXT NOT NULL,
                        resource_type TEXT,
                        resource_id TEXT,
                        details TEXT,
                        ip_address TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (user_id) REFERENCES users (id)
                    )
                """)
                
                # Create camera_configs table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS camera_configs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        camera_id TEXT UNIQUE NOT NULL,
                        name TEXT NOT NULL,
                        config_data TEXT NOT NULL,
                        active BOOLEAN DEFAULT TRUE,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create system_stats table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS system_stats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        metric_name TEXT NOT NULL,
                        metric_value REAL NOT NULL,
                        camera_id TEXT,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create indexes
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_incidents_timestamp ON incidents (timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_incidents_camera_id ON incidents (camera_id)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs (timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_system_stats_timestamp ON system_stats (timestamp)")
                
                conn.commit()
                
        except sqlite3.Error as e:
            logger.error(f"Database initialization error: {e}")
            raise
    
    def create_incident(self, incident_data: Dict[str, Any]) -> Optional[str]:
        """Create a new incident record"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                incident_id = incident_data.get('incident_id', 
                    f"INC_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
                
                cursor.execute("""
                    INSERT INTO incidents (
                        incident_id, camera_id, event_type, priority, 
                        timestamp, description, detection_data, evidence_files
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    incident_id,
                    incident_data['camera_id'],
                    incident_data['event_type'],
                    incident_data['priority'],
                    incident_data['timestamp'],
                    incident_data.get('description', ''),
                    json.dumps(incident_data.get('detection_data', {})),
                    json.dumps(incident_data.get('evidence_files', []))
                ))
                
                conn.commit()
                logger.info(f"Created incident: {incident_id}")
                return incident_id
                
        except sqlite3.Error as e:
            logger.error(f"Error creating incident: {e}")
            return None
    
    def get_incident(self, incident_id: str) -> Optional[Dict[str, Any]]:
        """Get incident by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute("SELECT * FROM incidents WHERE incident_id = ?", (incident_id,))
                
                row = cursor.fetchone()
                if row:
                    incident = dict(row)
                    incident['detection_data'] = json.loads(incident['detection_data'] or '{}')
                    incident['evidence_files'] = json.loads(incident['evidence_files'] or '[]')
                    return incident
                
                return None
                
        except sqlite3.Error as e:
            logger.error(f"Error getting incident {incident_id}: {e}")
            return None
    
    def search_incidents(self, 
                        camera_id: Optional[str] = None,
                        event_type: Optional[str] = None,
                        priority: Optional[str] = None,
                        start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None,
                        resolved: Optional[bool] = None,
                        limit: int = 100,
                        offset: int = 0) -> List[Dict[str, Any]]:
        """Search incidents with filters"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Build query with filters
                query = "SELECT * FROM incidents WHERE 1=1"
                params = []
                
                if camera_id:
                    query += " AND camera_id = ?"
                    params.append(camera_id)
                
                if event_type:
                    query += " AND event_type = ?"
                    params.append(event_type)
                
                if priority:
                    query += " AND priority = ?"
                    params.append(priority)
                
                if start_date:
                    query += " AND timestamp >= ?"
                    params.append(start_date.isoformat())
                
                if end_date:
                    query += " AND timestamp <= ?"
                    params.append(end_date.isoformat())
                
                if resolved is not None:
                    query += " AND resolved = ?"
                    params.append(resolved)
                
                query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                incidents = []
                for row in rows:
                    incident = dict(row)
                    incident['detection_data'] = json.loads(incident['detection_data'] or '{}')
                    incident['evidence_files'] = json.loads(incident['evidence_files'] or '[]')
                    incidents.append(incident)
                
                return incidents
                
        except sqlite3.Error as e:
            logger.error(f"Error searching incidents: {e}")
            return []
    
    def update_incident(self, incident_id: str, updates: Dict[str, Any]) -> bool:
        """Update incident record"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Build update query
                set_clauses = []
                params = []
                
                for field, value in updates.items():
                    if field in ['detection_data', 'evidence_files'] and isinstance(value, (dict, list)):
                        value = json.dumps(value)
                    set_clauses.append(f"{field} = ?")
                    params.append(value)
                
                if not set_clauses:
                    return True
                
                query = f"UPDATE incidents SET {', '.join(set_clauses)} WHERE incident_id = ?"
                params.append(incident_id)
                
                cursor.execute(query, params)
                conn.commit()
                
                return cursor.rowcount > 0
                
        except sqlite3.Error as e:
            logger.error(f"Error updating incident {incident_id}: {e}")
            return False
    
    def resolve_incident(self, incident_id: str, resolved_by: str, notes: str = "") -> bool:
        """Mark incident as resolved"""
        updates = {
            'resolved': True,
            'resolved_by': resolved_by,
            'resolved_at': datetime.now().isoformat(),
            'notes': notes
        }
        return self.update_incident(incident_id, updates)
    
    def create_user(self, username: str, email: str, role: str, 
                   permissions: Dict[str, Any] = None) -> Optional[int]:
        """Create a new user"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO users (username, email, role, permissions)
                    VALUES (?, ?, ?, ?)
                """, (
                    username,
                    email,
                    role,
                    json.dumps(permissions or {})
                ))
                
                conn.commit()
                user_id = cursor.lastrowid
                logger.info(f"Created user: {username} (ID: {user_id})")
                return user_id
                
        except sqlite3.Error as e:
            logger.error(f"Error creating user: {e}")
            return None
    
    def get_user(self, user_id: Optional[int] = None, 
                username: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get user by ID or username"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                if user_id:
                    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
                elif username:
                    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
                else:
                    return None
                
                row = cursor.fetchone()
                if row:
                    user = dict(row)
                    user['permissions'] = json.loads(user['permissions'] or '{}')
                    return user
                
                return None
                
        except sqlite3.Error as e:
            logger.error(f"Error getting user: {e}")
            return None
    
    def log_audit_event(self, user_id: Optional[int], action: str, 
                       resource_type: str = None, resource_id: str = None,
                       details: Dict[str, Any] = None, ip_address: str = None):
        """Log an audit event"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO audit_logs (
                        user_id, action, resource_type, resource_id, 
                        details, ip_address
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    action,
                    resource_type,
                    resource_id,
                    json.dumps(details or {}),
                    ip_address
                ))
                
                conn.commit()
                
        except sqlite3.Error as e:
            logger.error(f"Error logging audit event: {e}")
    
    def record_system_stat(self, metric_name: str, metric_value: float, 
                          camera_id: Optional[str] = None):
        """Record a system statistic"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute("""
                    INSERT INTO system_stats (metric_name, metric_value, camera_id)
                    VALUES (?, ?, ?)
                """, (metric_name, metric_value, camera_id))
                
                conn.commit()
                
        except sqlite3.Error as e:
            logger.error(f"Error recording system stat: {e}")
    
    def get_system_stats(self, metric_name: str, 
                        start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None,
                        camera_id: Optional[str] = None,
                        limit: int = 1000) -> List[Dict[str, Any]]:
        """Get system statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                query = "SELECT * FROM system_stats WHERE metric_name = ?"
                params = [metric_name]
                
                if start_date:
                    query += " AND timestamp >= ?"
                    params.append(start_date.isoformat())
                
                if end_date:
                    query += " AND timestamp <= ?"
                    params.append(end_date.isoformat())
                
                if camera_id:
                    query += " AND camera_id = ?"
                    params.append(camera_id)
                
                query += " ORDER BY timestamp DESC LIMIT ?"
                params.append(limit)
                
                cursor.execute(query, params)
                return [dict(row) for row in cursor.fetchall()]
                
        except sqlite3.Error as e:
            logger.error(f"Error getting system stats: {e}")
            return []
    
    def get_incident_summary(self, days: int = 30) -> Dict[str, Any]:
        """Get incident summary statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                start_date = datetime.now() - timedelta(days=days)
                
                # Total incidents
                cursor.execute("""
                    SELECT COUNT(*) FROM incidents 
                    WHERE timestamp >= ?
                """, (start_date.isoformat(),))
                total_incidents = cursor.fetchone()[0]
                
                # Incidents by priority
                cursor.execute("""
                    SELECT priority, COUNT(*) FROM incidents 
                    WHERE timestamp >= ? GROUP BY priority
                """, (start_date.isoformat(),))
                by_priority = dict(cursor.fetchall())
                
                # Incidents by type
                cursor.execute("""
                    SELECT event_type, COUNT(*) FROM incidents 
                    WHERE timestamp >= ? GROUP BY event_type
                """, (start_date.isoformat(),))
                by_type = dict(cursor.fetchall())
                
                # Resolution rate
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN resolved = 1 THEN 1 ELSE 0 END) as resolved
                    FROM incidents WHERE timestamp >= ?
                """, (start_date.isoformat(),))
                
                result = cursor.fetchone()
                total, resolved = result
                resolution_rate = (resolved / total * 100) if total > 0 else 0
                
                return {
                    'total_incidents': total_incidents,
                    'by_priority': by_priority,
                    'by_type': by_type,
                    'resolution_rate': resolution_rate,
                    'period_days': days
                }
                
        except sqlite3.Error as e:
            logger.error(f"Error getting incident summary: {e}")
            return {}
    
    def cleanup_old_data(self, days_to_keep: int = 90):
        """Clean up old data beyond retention period"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cutoff_date = datetime.now() - timedelta(days=days_to_keep)
                
                # Delete old resolved incidents
                cursor.execute("""
                    DELETE FROM incidents 
                    WHERE resolved = 1 AND timestamp < ?
                """, (cutoff_date.isoformat(),))
                
                incidents_deleted = cursor.rowcount
                
                # Delete old audit logs
                cursor.execute("""
                    DELETE FROM audit_logs WHERE timestamp < ?
                """, (cutoff_date.isoformat(),))
                
                audit_logs_deleted = cursor.rowcount
                
                # Delete old system stats
                cursor.execute("""
                    DELETE FROM system_stats WHERE timestamp < ?
                """, (cutoff_date.isoformat(),))
                
                stats_deleted = cursor.rowcount
                
                conn.commit()
                
                logger.info(f"Cleaned up old data: {incidents_deleted} incidents, "
                           f"{audit_logs_deleted} audit logs, {stats_deleted} stats")
                
                return {
                    'incidents_deleted': incidents_deleted,
                    'audit_logs_deleted': audit_logs_deleted,
                    'stats_deleted': stats_deleted
                }
                
        except sqlite3.Error as e:
            logger.error(f"Error during cleanup: {e}")
            return {}
    
    def backup_database(self, backup_path: str) -> bool:
        """Create a backup of the database"""
        try:
            backup_path = Path(backup_path)
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            
            with sqlite3.connect(self.db_path) as source:
                with sqlite3.connect(backup_path) as backup:
                    source.backup(backup)
            
            logger.info(f"Database backed up to {backup_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error backing up database: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get database information and statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get table counts
                tables = ['incidents', 'users', 'audit_logs', 'camera_configs', 'system_stats']
                table_counts = {}
                
                for table in tables:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    table_counts[table] = cursor.fetchone()[0]
                
                # Get database size
                db_size = self.db_path.stat().st_size if self.db_path.exists() else 0
                
                return {
                    'database_path': str(self.db_path),
                    'database_size_bytes': db_size,
                    'table_counts': table_counts,
                    'total_records': sum(table_counts.values())
                }
                
        except sqlite3.Error as e:
            logger.error(f"Error getting database info: {e}")
            return {}