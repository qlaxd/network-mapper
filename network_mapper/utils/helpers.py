import logging
import sys
import ipaddress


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


def is_private_ip(ip_str: str) -> bool:
    """
    Checks if a given IP address string is in a private (RFC 1918) range.

    Args:
        ip_str: The IP address to check.

    Returns:
        True if the IP is private, False otherwise.
    """
    if not ip_str:
        return False
    try:
        ip_obj = ipaddress.ip_address(ip_str)
        return ip_obj.is_private
    except ValueError:
        # If the string is not a valid IP address, it's not a private IP.
        return False
