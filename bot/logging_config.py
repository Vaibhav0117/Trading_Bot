import os
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(log_file="logs/trading_bot.log", console_level=logging.INFO, file_level=logging.DEBUG):
    """
    Sets up structured logging to both a file and the console.
    Ensures that the log directory exists.
    """
    # Determine the directory for the log file
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # Define standard format for log entries
    log_format = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] - %(message)s"
    )

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)  # Capture all logs, filter at handler level

    # Clear existing handlers to prevent duplicate logging
    if root_logger.hasHandlers():
        root_logger.handlers.clear()

    # 1. File Handler (with rotation to manage file sizes)
    try:
        file_handler = RotatingFileHandler(
            log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
        )
        file_handler.setLevel(file_level)
        file_handler.setFormatter(log_format)
        root_logger.addHandler(file_handler)
    except Exception as e:
        print(f"Warning: Failed to setup log file handler: {e}")

    # 2. Console Handler (for simple, clean output)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(log_format)
    root_logger.addHandler(console_handler)

    # Lower third-party library verbosity to avoid clutter
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    # Return standard logger for the system root
    logger = logging.getLogger("trading_bot")
    logger.debug("Logging initialized successfully. File: %s", log_file)
    return logger

# Create a default logger for direct import
logger = logging.getLogger("trading_bot")
