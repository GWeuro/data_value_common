"""JSON 清洗与提取工具。

用于处理 LLM 输出中常见的非标准 JSON，包括：
- <think>...</think> 思考标签
- Markdown 代码围栏 (```json ... ```)
- JSON 前后的多余文本
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict

from .errors import CommonError

# 预编译正则
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
_FENCE_START_RE = re.compile(r"^```(?:json)?\s*", re.MULTILINE)
_FENCE_END_RE = re.compile(r"\s*```\s*$", re.MULTILINE)


def strip_think_tags(text: str) -> str:
    """移除 ``<think>...</think>`` 标签及其内容。"""
    return _THINK_RE.sub("", text).strip()


def strip_markdown_fence(text: str) -> str:
    """移除 Markdown 代码围栏（```json ... ```）。

    如果文本没有围栏包裹，原样返回。
    """
    if not text.lstrip().startswith("```"):
        return text
    text = _FENCE_START_RE.sub("", text)
    text = _FENCE_END_RE.sub("", text)
    return text.strip()


def extract_json_object(text: str) -> Dict[str, Any]:
    """从可能包含杂质的文本中提取 JSON 对象。

    处理步骤：
    1. 清除 <think> 标签
    2. 清除 Markdown 围栏
    3. 尝试直接解析
    4. 失败则查找 ``{...}`` 子串再解析

    Raises:
        CommonError: JSON 解析失败时抛出，code 为 ``JSON_PARSE_ERROR``。
    """
    cleaned = strip_think_tags(text)
    cleaned = strip_markdown_fence(cleaned)

    # 尝试直接解析
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except json.JSONDecodeError:
        pass

    # 查找 {...} 子串
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as exc:
            raise CommonError(
                code="JSON_PARSE_ERROR",
                message="文本中找到 JSON 片段但解析失败，可能被截断",
                details={"error": str(exc), "content_length": len(text)},
            ) from exc

    raise CommonError(
        code="JSON_PARSE_ERROR",
        message="文本中未找到有效 JSON 对象",
        details={"content_length": len(text)},
    )
