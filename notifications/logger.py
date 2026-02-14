import logging
import json
import sys
from typing import Any, Dict
from datetime import datetime
from pathlib import Path


class StructuredFormatter(logging.Formatter):
    """Custom formatter for structured JSON logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, 'extra'):
            log_data.update(record.extra)
        
        return json.dumps(log_data)


class TradingLogger:
    """Centralized logging system for trading system."""
    
    def __init__(
        self,
        name: str = "trading_system",
        log_dir: str = "logs",
        level: str = "INFO"
    ):
        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.upper()))
        
        # Clear existing handlers
        self.logger.handlers.clear()
        
        # Create log directory
        Path(log_dir).mkdir(exist_ok=True)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler with structured format
        file_handler = logging.FileHandler(
            f"{log_dir}/{name}_{datetime.now().strftime('%Y%m%d')}.log"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(StructuredFormatter())
        self.logger.addHandler(file_handler)
        
        # Error file handler
        error_handler = logging.FileHandler(
            f"{log_dir}/{name}_errors_{datetime.now().strftime('%Y%m%d')}.log"
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(StructuredFormatter())
        self.logger.addHandler(error_handler)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        self.logger.info(message, extra=kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message."""
        self.logger.warning(message, extra=kwargs)
    
    def error(self, message: str, **kwargs) -> None:
        """Log error message."""
        self.logger.error(message, extra=kwargs)
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        self.logger.debug(message, extra=kwargs)
    
    def critical(self, message: str, **kwargs) -> None:
        """Log critical message."""
        self.logger.critical(message, extra=kwargs)
    
    def trade(self, trade_data: Dict[str, Any]) -> None:
        """Log trade execution."""
        self.info("Trade executed", **{"type": "trade", "data": trade_data})
    
    def signal(self, signal_data: Dict[str, Any]) -> None:
        """Log trading signal."""
        self.info("Signal generated", **{"type": "signal", "data": signal_data})
    
    def risk(self, risk_data: Dict[str, Any]) -> None:
        """Log risk event."""
        self.warning("Risk event", **{"type": "risk", "data": risk_data})
    
    def system(self, system_data: Dict[str, Any]) -> None:
        """Log system event."""
        self.info("System event", **{"type": "system", "data": system_data})


# Global logger instance
_global_logger: TradingLogger = None


def get_logger(
    name: str = "trading_system",
    log_dir: str = "logs",
    level: str = "INFO"
) -> TradingLogger:
    """Get or create global logger instance."""
    global _global_logger
    
    if _global_logger is None:
        _global_logger = TradingLogger(name, log_dir, level)
    
    return _global_logger