import logging
import logging.handlers
import os
from pathlib import Path
from typing import Any

from .config import config


def setup_logger(name: str) -> logging.Logger:
    """
    设置包含控制台和文件处理器的日志记录器。
    确保输出目录存在。
    """
    logger = logging.getLogger(name)

    # 如果日志记录器已设置，防止多次添加处理程序
    if logger.handlers:
        return logger

    log_level = config.logging.get("level", "INFO").upper()
    logger.setLevel(log_level)

    formatter = logging.Formatter(config.logging.get("format"))

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件处理器
    log_file_path = Path(config.paths.get("log_file", "output/app.log"))

    # 确保目录存在
    log_file_path.parent.mkdir(parents=True, exist_ok=True)

    file_handler = logging.handlers.RotatingFileHandler(
        log_file_path,
        maxBytes=config.logging.get("max_bytes", 10485760),
        backupCount=config.logging.get("backup_count", 5),
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def log_execution(
    logger: logging.Logger, stage: str, input_data: Any = None, output_data: Any = None
):
    """
    用于调试详细执行步骤的日志辅助函数。
    """
    logger.debug(f"=== {stage} 开始 ===")
    if input_data:
        logger.debug(f"输入: {input_data}")

    if output_data:
        logger.debug(f"输出: {output_data}")

    logger.debug(f"=== {stage} 结束 ===")
