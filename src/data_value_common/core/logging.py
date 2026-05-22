"""统一日志初始化，避免重复添加 handler。"""

from __future__ import annotations

import logging
import sys

_INITIALIZED: set[str] = set()


def get_logger(name: str, *, level: int = logging.INFO) -> logging.Logger:
    """获取或创建 logger，保证同名 logger 只初始化一次。

    Args:
        name: logger 名称，通常传 ``__name__``。
        level: 日志级别，默认 INFO。

    Returns:
        已配置好 handler 和 formatter 的 logger 实例。
    """
    logger = logging.getLogger(name)

    if name in _INITIALIZED:
        return logger

    logger.setLevel(level)
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.propagate = False

    _INITIALIZED.add(name)
    return logger
