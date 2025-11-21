"""Logging configuration"""
import sys
from loguru import logger
from config.settings import settings


def setup_logger():
    """Configure loguru logger"""
    # Remove default handler
    logger.remove()

    # Add custom handler with format
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=settings.log_level,
        colorize=True
    )

    # Add file handler for production
    if settings.is_production:
        logger.add(
            "logs/app_{time:YYYY-MM-DD}.log",
            rotation="00:00",
            retention="30 days",
            compression="zip",
            level="INFO"
        )

    logger.info(f"Logger initialized - Level: {settings.log_level}, Env: {settings.app_env}")
    return logger
