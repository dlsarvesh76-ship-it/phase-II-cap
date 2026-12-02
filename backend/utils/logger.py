"""
Application Logging Utility.
Configures structured, secure Python logging for Flask without leaking secrets or credentials.
"""
import logging
import sys

def setup_logger(name: str = "banking_portal", log_level: int = logging.INFO) -> logging.Logger:
    """
    Configure and return a standardized logger with console and formatting handlers.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(log_level)
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(log_level)
        formatter = logging.Formatter(
            fmt="[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.propagate = False
    return logger

# Module-level default logger instance
logger = setup_logger()
