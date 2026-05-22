"""推理输出结构定义。

使用纯 dataclass，不依赖 pydantic。
inference 侧可以用 pydantic BaseModel 包裹这些结构做校验。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class SingleFieldValue:
    """单字段价值分析结果。"""

    raw_field: str
    normalized_meaning: str
    value_tags: List[str]
    potential_use: str
    confidence: float
    reasoning: str


@dataclass
class EmergentScenario:
    """多字段组合涌现场景。"""

    fields: List[str]
    scenario_name: str
    business_goals: List[str]
    logic: str
    outputs: List[str]
    confidence: float
    why_combination_matters: str
    data_gaps: List[str] = field(default_factory=list)


@dataclass
class InferenceOutput:
    """推理输出完整结构。"""

    single_field_values: List[SingleFieldValue]
    emergent_scenarios: List[EmergentScenario]
    value_summary: str
    project_entry_points: List[str]
