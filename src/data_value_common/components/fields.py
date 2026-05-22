"""字段解析与标准化。

将原始字段文本拆分、去重、标准化为结构化 FieldInfo 列表。
不依赖 FastAPI，解析失败时抛出 CommonError。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List

from ..core.errors import CommonError

# 支持换行、逗号、分号、顿号等中英文分隔符
_SEPARATORS = re.compile(r"[\n,;；，、\t]+")


@dataclass
class FieldInfo:
    """解析后的字段信息。

    Attributes:
        name: 原始字段名（已 strip）。
        aliases: 字段别名列表，默认为空。
        data_type: 数据类型描述，默认为空。
        sample_values: 示例值，默认为空。
    """

    name: str
    aliases: List[str] = field(default_factory=list)
    data_type: str = ""
    sample_values: List[str] = field(default_factory=list)


def normalize_field_name(name: str) -> str:
    """标准化字段名：去除首尾空白，连续空白替换为单个下划线。"""
    return re.sub(r"\s+", "_", name.strip())


def parse_raw_fields(raw_input: str) -> List[FieldInfo]:
    """将原始文本解析为字段列表。

    支持多种分隔符：换行、逗号、分号、顿号。
    自动去重，保持输入顺序。

    Args:
        raw_input: 原始字段文本，如 ``"客户编号, 订单时间, 订单金额"``。

    Returns:
        去重后的 FieldInfo 列表。

    Raises:
        CommonError: 输入为空时抛出 ``FIELD_INPUT_EMPTY``。
    """
    parts = [p.strip() for p in _SEPARATORS.split(raw_input) if p.strip()]

    # 去重但保持顺序
    seen: set[str] = set()
    fields: List[FieldInfo] = []
    for p in parts:
        if p not in seen:
            seen.add(p)
            fields.append(FieldInfo(name=p))

    if not fields:
        raise CommonError(
            code="FIELD_INPUT_EMPTY",
            message="字段输入为空",
        )

    return fields
