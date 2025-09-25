import logging
import sys


def setup_logging(level=logging.INFO):
    """Configures the root logger for the application."""
    log_formatter = logging.Formatter(
        '%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s'
    )
    root_logger = logging.getLogger()

    # Clear existing handlers
    root_logger.handlers = []

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(log_formatter)
    root_logger.addHandler(console_handler)

    root_logger.setLevel(level)
    logging.info("Logging configured.")
