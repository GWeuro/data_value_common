"""公共异常基类。

不依赖 FastAPI HTTPException，保持 common 无 Web 框架依赖。
inference 等上层项目可以捕获 CommonError 并转换为对应的 HTTP 错误。
"""

from __future__ import annotations

from typing import Any, Dict


class CommonError(Exception):
    """公共包统一异常。

    Attributes:
        code: 机器可读的错误码，如 ``JSON_PARSE_ERROR``。
        message: 人类可读的错误消息。
        details: 附加的结构化错误信息。
    """

    def __init__(
        self,
        code: str,
        message: str,
        details: Dict[str, Any] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(f"[{code}] {message}")
