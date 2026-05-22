"""base 场景插件实现。

通用数据价值场景，默认启用。
提供基础的字段标签规则、组合规则和通用 Prompt 片段。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from ...components.prompts import PromptFragment
from ...components.rules import (
    CombinationRule,
    TagRule,
    load_combination_rules,
    load_tag_rules,
)

_SCENARIO_DIR = Path(__file__).resolve().parent
_RULES_DIR = _SCENARIO_DIR / "rules"
_PROMPTS_DIR = _SCENARIO_DIR / "prompts"


class BaseScenarioPlugin:
    """通用数据价值场景插件。"""

    @property
    def scenario_id(self) -> str:
        return "base"

    @property
    def name(self) -> str:
        return "通用数据价值"

    @property
    def description(self) -> str:
        return "默认启用的通用数据价值分析场景，不绑定具体行业。"

    @property
    def version(self) -> str:
        return "1.0"

    def get_tag_rules(self) -> List[TagRule]:
        """加载 base 场景的标签规则。"""
        return load_tag_rules(_RULES_DIR / "value_tags.yaml")

    def get_combination_rules(self) -> List[CombinationRule]:
        """加载 base 场景的组合规则。"""
        return load_combination_rules(_RULES_DIR / "combination_rules.yaml")

    def get_prompt_fragments(self) -> List[PromptFragment]:
        """加载 base 场景的通用 Prompt 片段。"""
        prompt_path = _PROMPTS_DIR / "base_prompt.md"
        if prompt_path.exists():
            content = prompt_path.read_text(encoding="utf-8")
            return [
                PromptFragment(role="system", content=content, priority=10)
            ]
        return []

    def enhance_output(self, output: Dict[str, Any]) -> Dict[str, Any]:
        """base 场景不做额外输出增强，原样返回。"""
        return output

    def get_examples(self) -> List[Dict[str, Any]]:
        """返回通用示例输入。"""
        return [
            {
                "name": "通用字段分析示例",
                "raw_input": "客户编号, 订单时间, 订单金额, 客户状态, 客户城市",
                "goals": ["增收", "控风险"],
                "scenario_ids": ["base"],
            }
        ]
