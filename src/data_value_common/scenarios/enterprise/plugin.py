"""enterprise 场景插件实现。

提供企业场景的元数据和基本能力。
"""

from typing import Any, Dict, List

from ...components.prompts import PromptFragment
from ...components.rules import CombinationRule, TagRule


class EnterpriseScenarioPlugin:
    """企业数据价值场景插件。"""

    @property
    def scenario_id(self) -> str:
        return "enterprise"

    @property
    def name(self) -> str:
        return "企业数据价值"

    @property
    def description(self) -> str:
        return "用于评估企业、客户、订单、经营及风险等相关数据的场景插件。"

    @property
    def version(self) -> str:
        return "1.0"

    def get_tag_rules(self) -> List[TagRule]:
        """目前暂不添加未经确认的企业规则。"""
        return []

    def get_combination_rules(self) -> List[CombinationRule]:
        """目前暂不添加未经确认的组合规则。"""
        return []

    def get_prompt_fragments(self) -> List[PromptFragment]:
        """目前暂不添加未经确认的 Prompt。"""
        return []

    def enhance_output(self, output: Dict[str, Any]) -> Dict[str, Any]:
        """不修改原始输出。"""
        return output

    def get_examples(self) -> List[Dict[str, Any]]:
        """暂不提供未确认的验收样例。"""
        return []
