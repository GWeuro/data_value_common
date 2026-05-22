"""components — 字段解析、规则引擎、Prompt 片段、输出结构"""

from .fields import FieldInfo, normalize_field_name, parse_raw_fields
from .rules import (
    CombinationCandidate,
    CombinationRule,
    TagRule,
    TagSuggestion,
    load_combination_rules,
    load_tag_rules,
    suggest_combinations,
    suggest_tags,
)
from .prompts import PromptFragment, merge_prompt_fragments
from .schemas import EmergentScenario, InferenceOutput, SingleFieldValue

__all__ = [
    "CombinationCandidate",
    "CombinationRule",
    "EmergentScenario",
    "FieldInfo",
    "InferenceOutput",
    "PromptFragment",
    "SingleFieldValue",
    "TagRule",
    "TagSuggestion",
    "load_combination_rules",
    "load_tag_rules",
    "merge_prompt_fragments",
    "normalize_field_name",
    "parse_raw_fields",
    "suggest_combinations",
    "suggest_tags",
]
