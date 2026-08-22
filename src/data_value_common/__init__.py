"""data_value_common — 场景组件库、插件库、公共规则与模板库"""

__version__ = "0.1.0"

from .components.alpha import (
    calculate_value_range,
    evaluate_gaps,
    identify_tag_conflicts,
    run_rule_simulation,
    suggest_objects,
    suggest_opportunity_cards,
)
from .components.rules import suggest_tags
from .plugin_api.registry import (
    load_scenario_package,
    merge_scenario_context,
)

__all__ = [
    "__version__",
    "load_scenario_package",
    "merge_scenario_context",
    "suggest_tags",
    "suggest_objects",
    "suggest_opportunity_cards",
    "identify_tag_conflicts",
    "evaluate_gaps",
    "calculate_value_range",
    "run_rule_simulation",
]
