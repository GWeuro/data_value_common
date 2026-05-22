"""场景插件协议。

定义 ScenarioPlugin 的接口约定。
所有场景插件（base、enterprise、grid 等）必须实现此协议。
"""

from __future__ import annotations

from typing import Any, Dict, List, Protocol, runtime_checkable

from ..components.prompts import PromptFragment
from ..components.rules import CombinationRule, TagRule


@runtime_checkable
class ScenarioPlugin(Protocol):
    """场景插件协议。

    每个场景插件需要提供以下属性和方法：

    属性：
        scenario_id: 唯一场景 ID，如 ``"base"``、``"enterprise"``。
        name: 场景显示名称。
        description: 场景描述。
        version: 场景版本。

    方法：
        get_tag_rules: 返回该场景的标签匹配规则。
        get_combination_rules: 返回该场景的字段组合规则。
        get_prompt_fragments: 返回该场景追加到通用 Prompt 的片段。
        enhance_output: 对推理结果进行后处理（补充、过滤、置信度调整）。
        get_examples: 返回示例输入，用于前端演示和测试。
    """

    @property
    def scenario_id(self) -> str: ...

    @property
    def name(self) -> str: ...

    @property
    def description(self) -> str: ...

    @property
    def version(self) -> str: ...

    def get_tag_rules(self) -> List[TagRule]: ...

    def get_combination_rules(self) -> List[CombinationRule]: ...

    def get_prompt_fragments(self) -> List[PromptFragment]: ...

    def enhance_output(self, output: Dict[str, Any]) -> Dict[str, Any]: ...

    def get_examples(self) -> List[Dict[str, Any]]: ...
