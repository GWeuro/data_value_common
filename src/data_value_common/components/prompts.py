"""Prompt 片段管理。

场景插件可以提供 PromptFragment，由推理层合并为完整 Prompt。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass
class PromptFragment:
    """一段 Prompt 片段。

    Attributes:
        role: 片段角色，如 ``"system"``、``"constraint"``、``"example"``。
        content: 片段内容文本。
        priority: 合并排序优先级，数值越小越靠前。默认 100。
    """

    role: str
    content: str
    priority: int = 100


def merge_prompt_fragments(fragments: List[PromptFragment]) -> str:
    """将多个 Prompt 片段按优先级合并为一段文本。

    片段按 priority 升序排列，同优先级保持原始顺序。
    片段之间以两个换行分隔。

    Args:
        fragments: Prompt 片段列表。

    Returns:
        合并后的 Prompt 文本。
    """
    sorted_fragments = sorted(fragments, key=lambda f: f.priority)
    return "\n\n".join(f.content for f in sorted_fragments if f.content.strip())
