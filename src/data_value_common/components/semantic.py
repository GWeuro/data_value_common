"""SemanticTag catalog and compatibility helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from ..core.errors import CommonError


@dataclass(frozen=True)
class SemanticTagDefinition:
    code: str
    name: str
    core_question: str


SEMANTIC_TAGS: List[SemanticTagDefinition] = [
    SemanticTagDefinition("IDENTITY", "主体识别", "这是谁 / 这是什么"),
    SemanticTagDefinition("TIME", "时间定位", "什么时候发生"),
    SemanticTagDefinition("SPACE", "空间定位", "在哪里发生"),
    SemanticTagDefinition("STATUS", "状态判断", "当前处于什么状态"),
    SemanticTagDefinition("BEHAVIOR", "行为记录", "发生了什么动作"),
    SemanticTagDefinition("RISK", "风险判断", "有多危险"),
    SemanticTagDefinition("VALUE", "价值度量", "值多少钱 / 带来多少收益或损失"),
    SemanticTagDefinition("RESOURCE", "资源约束", "用了什么资源 / 资源是否足够"),
    SemanticTagDefinition("CAPABILITY", "能力条件", "是否具备完成动作的能力"),
    SemanticTagDefinition("DEMAND", "需求信号", "谁需要什么 / 需求强弱如何"),
    SemanticTagDefinition("RULE", "规则约束", "应该遵守什么规则或阈值"),
    SemanticTagDefinition("OUTCOME", "结果成效", "最终结果是否改善"),
]

SEMANTIC_TAG_CODES = [tag.code for tag in SEMANTIC_TAGS]
SEMANTIC_TAG_CODE_SET = set(SEMANTIC_TAG_CODES)

_ALIASES: Dict[str, str] = {
    "VALUE_TAG": "VALUE",
    "PERFORMANCE": "VALUE",
    "RELATION": "IDENTITY",
    "METRIC": "VALUE",
}


def normalize_semantic_tag(code: str) -> str:
    """Normalize current SemanticTag codes and old compatibility aliases."""
    normalized = code.strip().upper()
    return _ALIASES.get(normalized, normalized)


def require_semantic_tag(code: str) -> str:
    """Return a normalized tag code or raise when it is not in the catalog."""
    normalized = normalize_semantic_tag(code)
    if normalized not in SEMANTIC_TAG_CODE_SET:
        raise CommonError(
            code="RULE_INVALID_TAG",
            message=f"未知 SemanticTag: {code}",
            details={"tag": code},
        )
    return normalized
