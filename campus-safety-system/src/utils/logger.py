"""
Logging configuration and utilities for Campus Safety System
"""

import logging
import logging.handlers
import os
from datetime import datetime
from pathlib import Path
from typing import Optional


def setup_logger(name: str = "campus_safety", 
                log_level: str = "INFO",
                log_dir: str = "data/logs",
                max_file_size: int = 10 * 1024 * 1024,  # 10MB
                backup_count: int = 5) -> logging.Logger:
    """
    Set up logging configuration for the Campus Safety System
    
    Args:
        name: Logger name
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_dir: Directory to store log files
        max_file_size: Maximum size of each log file in bytes
        backup_count: Number of backup log files to keep
        
    Returns:
        Configured logger instance
    """
    
    # Create log directory if it doesn't exist
    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    logger.handlers.clear()
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # File handler with rotation
    log_file = log_path / f"{name}.log"
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=max_file_size,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(simple_formatter)
    logger.addHandler(console_handler)
    
    # Error file handler (separate file for errors)
    error_file = log_path / f"{name}_errors.log"
    error_handler = logging.handlers.RotatingFileHandler(
        error_file,
        maxBytes=max_file_size,
        backupCount=backup_count,
        encoding='utf-8'
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(detailed_formatter)
    logger.addHandler(error_handler)
    
    # Prevent duplicate log messages
    logger.propagate = False
    
    logger.info(f"Logger '{name}' initialized with level {log_level}")
    
    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get existing logger instance
    
    Args:
        name: Logger name
        
    Returns:
        Logger instance
    """
    return logging.getLogger(name)


def setup_module_logger(module_name: str, parent_logger: str = "campus_safety") -> logging.Logger:
    """
    Set up logger for a specific module
    
    Args:
        module_name: Name of the module
        parent_logger: Name of parent logger
        
    Returns:
        Module logger instance
    """
    logger_name = f"{parent_logger}.{module_name}"
    logger = logging.getLogger(logger_name)
    
    # Inherit configuration from parent logger
    if not logger.handlers:
        parent = logging.getLogger(parent_logger)
        if parent.handlers:
            logger.parent = parent
    
    return logger


class PerformanceLogger:
    """Context manager for performance logging"""
    
    def __init__(self, logger: logging.Logger, operation: str, log_level: int = logging.INFO):
        self.logger = logger
        self.operation = operation
        self.log_level = log_level
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.log(self.log_level, f"Starting {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        duration = datetime.now() - self.start_time
        duration_ms = duration.total_seconds() * 1000
        
        if exc_type is None:
            self.logger.log(self.log_level, f"Completed {self.operation} in {duration_ms:.2f}ms")
        else:
            self.logger.error(f"Failed {self.operation} after {duration_ms:.2f}ms: {exc_val}")
        
        return False  # Don't suppress exceptions


class LogContext:
    """Context manager for adding context to log messages"""
    
    def __init__(self, logger: logging.Logger, **context):
        self.logger = logger
        self.context = context
        self.old_factory = None
    
    def __enter__(self):
        # Store old factory
        self.old_factory = logging.getLogRecordFactory()
        
        # Create new factory that adds context
        def factory(*args, **kwargs):
            record = self.old_factory(*args, **kwargs)
            for key, value in self.context.items():
                setattr(record, key, value)
            return record
        
        logging.setLogRecordFactory(factory)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        # Restore old factory
        logging.setLogRecordFactory(self.old_factory)


def log_function_call(logger: logging.Logger):
    """Decorator to log function calls"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            func_name = f"{func.__module__}.{func.__name__}"
            
            # Log function entry
            logger.debug(f"Entering {func_name}")
            
            try:
                result = func(*args, **kwargs)
                logger.debug(f"Exiting {func_name}")
                return result
            except Exception as e:
                logger.error(f"Exception in {func_name}: {e}")
                raise
        
        return wrapper
    return decorator


def configure_third_party_loggers(level: str = "WARNING"):
    """Configure logging levels for third-party libraries"""
    third_party_loggers = [
        'urllib3',
        'requests',
        'PIL',
        'matplotlib',
        'cv2',
        'mediapipe',
        'deepface',
        'ultralytics'
    ]
    
    for logger_name in third_party_loggers:
        logger = logging.getLogger(logger_name)
        logger.setLevel(getattr(logging, level.upper()))


class ColoredFormatter(logging.Formatter):
    """Colored console formatter for better readability"""
    
    COLORS = {
        'DEBUG': '\\033[36m',      # Cyan
        'INFO': '\\033[32m',       # Green
        'WARNING': '\\033[33m',    # Yellow
        'ERROR': '\\033[31m',      # Red
        'CRITICAL': '\\033[35m',   # Magenta
    }
    
    RESET = '\\033[0m'
    
    def format(self, record):
        # Add color to levelname
        if record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"
            )
        
        return super().format(record)


def setup_colored_console_logging(logger: logging.Logger):
    """Add colored console output to logger"""
    # Remove existing console handlers
    for handler in logger.handlers[:]:
        if isinstance(handler, logging.StreamHandler) and handler.stream.name == '<stderr>':
            logger.removeHandler(handler)
    
    # Add colored console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    colored_formatter = ColoredFormatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(colored_formatter)
    logger.addHandler(console_handler)


class MemoryHandler(logging.Handler):
    """In-memory log handler for dashboard display"""
    
    def __init__(self, capacity: int = 1000):
        super().__init__()
        self.capacity = capacity
        self.records = []
    
    def emit(self, record):
        """Store log record in memory"""
        try:
            formatted_record = {
                'timestamp': datetime.fromtimestamp(record.created).isoformat(),
                'level': record.levelname,
                'message': self.format(record),
                'module': record.module,
                'filename': record.filename,
                'lineno': record.lineno
            }
            
            self.records.append(formatted_record)
            
            # Remove oldest records if capacity exceeded
            if len(self.records) > self.capacity:
                self.records = self.records[-self.capacity:]
                
        except Exception:
            self.handleError(record)
    
    def get_records(self, level: Optional[str] = None, limit: Optional[int] = None) -> list:
        """Get stored log records"""
        records = self.records
        
        # Filter by level if specified
        if level:
            records = [r for r in records if r['level'] == level.upper()]
        
        # Apply limit
        if limit:
            records = records[-limit:]
        
        return records
    
    def clear(self):
        """Clear stored records"""
        self.records.clear()


# Global memory handler for dashboard
_memory_handler = None

def get_memory_handler() -> MemoryHandler:
    """Get global memory handler instance"""
    global _memory_handler
    if _memory_handler is None:
        _memory_handler = MemoryHandler()
    return _memory_handler