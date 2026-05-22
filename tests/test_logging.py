"""test_logging — 日志初始化测试。"""

import logging
from data_value_common.core.logging import get_logger, _INITIALIZED


class TestGetLogger:
    def test_returns_logger(self):
        logger = get_logger("test_module_a")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module_a"

    def test_has_handler(self):
        logger = get_logger("test_module_b")
        assert len(logger.handlers) >= 1

    def test_no_duplicate_handlers(self):
        """连续调用两次不应添加重复 handler。"""
        name = "test_module_no_dup"
        logger1 = get_logger(name)
        handler_count_1 = len(logger1.handlers)
        logger2 = get_logger(name)
        handler_count_2 = len(logger2.handlers)
        assert logger1 is logger2
        assert handler_count_1 == handler_count_2

    def test_different_names_different_loggers(self):
        l1 = get_logger("test_module_x")
        l2 = get_logger("test_module_y")
        assert l1 is not l2

    def test_propagate_disabled(self):
        logger = get_logger("test_module_prop")
        assert logger.propagate is False

    def test_custom_level(self):
        logger = get_logger("test_module_debug", level=logging.DEBUG)
        assert logger.level == logging.DEBUG
