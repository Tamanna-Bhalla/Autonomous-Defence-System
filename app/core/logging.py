import logging
import json
import sys
from datetime import datetime
from typing import Any, Dict

class JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log_entry: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "funcName": record.funcName,
        }
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if they exist
        if hasattr(record, "extra"):
            log_entry.update(record.extra)
            
        return json.dumps(log_entry)

def setup_logging(level: int = logging.INFO):
    logger = logging.getLogger("addss")
    logger.setLevel(level)
    
    # Check if handlers already exist to avoid duplicates
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        
        # In a real FAANG setup, we'd check an ENV var like APP_ENV
        # For this project, let's default to JSON if not interactive
        if not sys.stdout.isatty():
             handler.setFormatter(JSONFormatter())
        else:
             formatter = logging.Formatter(
                 '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
                 datefmt='%Y-%m-%d %H:%M:%S'
             )
             handler.setFormatter(formatter)
             
        logger.addHandler(handler)
    
    # Prevent propagation to root logger to avoid double logging
    logger.propagate = False
    return logger

# Singleton instance
logger = setup_logging()
