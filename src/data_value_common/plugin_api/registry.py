"""场景插件注册中心。

提供插件注册、查找、列出和内置插件自动发现功能。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..core.errors import CommonError
from .contract import ScenarioPlugin


@dataclass(frozen=True)
class ScenarioPackage:
    scenario_id: str
    name: str
    version: str
    tag_rules: list
    combination_rules: list
    prompt_fragments: list


@dataclass(frozen=True)
class ScenarioContext:
    tag_rules: list = field(default_factory=list)
    combination_rules: list = field(default_factory=list)
    prompt_fragments: list = field(default_factory=list)
    plugin_trace: list = field(default_factory=list)


class ScenarioRegistry:
    """场景插件注册中心。

    Usage::

        registry = ScenarioRegistry()
        registry.discover_builtin()  # 自动注册内置场景

        # 手动注册
        registry.register(my_plugin)

        # 查找
        plugin = registry.get("enterprise")
        all_plugins = registry.list_all()
    """

    def __init__(self) -> None:
        self._plugins: Dict[str, ScenarioPlugin] = {}

    def register(self, plugin: ScenarioPlugin) -> None:
        """注册场景插件。

        Args:
            plugin: 实现 ScenarioPlugin 协议的插件实例。

        Raises:
            CommonError: scenario_id 为空或已注册时抛出。
        """
        sid = plugin.scenario_id
        if not sid:
            raise CommonError(
                code="PLUGIN_INVALID",
                message="场景插件缺少 scenario_id",
            )
        if sid in self._plugins:
            raise CommonError(
                code="PLUGIN_DUPLICATE",
                message=f"场景 {sid!r} 已注册",
                details={"scenario_id": sid},
            )
        self._plugins[sid] = plugin

    def get(self, scenario_id: str) -> Optional[ScenarioPlugin]:
        """按 ID 查找已注册插件，未找到返回 None。"""
        return self._plugins.get(scenario_id)

    def list_all(self) -> List[ScenarioPlugin]:
        """返回所有已注册插件列表。"""
        return list(self._plugins.values())

    def list_ids(self) -> List[str]:
        """返回所有已注册插件 ID 列表。"""
        return list(self._plugins.keys())

    def has(self, scenario_id: str) -> bool:
        """检查某 ID 是否已注册。"""
        return scenario_id in self._plugins

    def discover_builtin(self) -> int:
        """自动发现并注册 ``scenarios/`` 下的内置插件。

        内置插件需要在其包的 ``__init__.py`` 中定义 ``plugin`` 变量。

        Returns:
            成功注册的插件数量。
        """
        count = 0
        # 内置场景列表
        builtin_modules = [
            "data_value_common.scenarios.base",
            "data_value_common.scenarios.enterprise",
            "data_value_common.scenarios.weather",
            "data_value_common.scenarios.grid",
            "data_value_common.scenarios.city_governance",
        ]
        import importlib

        for module_name in builtin_modules:
            try:
                mod = importlib.import_module(module_name)
            except ImportError:
                continue
            plugin = getattr(mod, "plugin", None)
            if plugin is not None and not self.has(plugin.scenario_id):
                self.register(plugin)
                count += 1
        return count


def load_scenario_package(scenario_id: str) -> ScenarioPackage:
    """Load one registered built-in scenario as a data package."""
    registry = ScenarioRegistry()
    registry.discover_builtin()
    plugin = registry.get(scenario_id)
    if plugin is None:
        raise CommonError(
            code="SCENARIO_NOT_FOUND",
            message=f"场景不存在: {scenario_id}",
            details={"scenario_id": scenario_id},
        )
    return ScenarioPackage(
        scenario_id=plugin.scenario_id,
        name=plugin.name,
        version=plugin.version,
        tag_rules=plugin.get_tag_rules(),
        combination_rules=plugin.get_combination_rules(),
        prompt_fragments=plugin.get_prompt_fragments(),
    )


def merge_scenario_context(packages: List[ScenarioPackage]) -> ScenarioContext:
    """Merge scenario packages and keep a trace for inference audit."""
    context = ScenarioContext()
    for package in packages:
        context.tag_rules.extend(package.tag_rules)
        context.combination_rules.extend(package.combination_rules)
        context.prompt_fragments.extend(package.prompt_fragments)
        context.plugin_trace.append(
            {
                "scenario_id": package.scenario_id,
                "version": package.version,
                "tag_rules": len(package.tag_rules),
                "combination_rules": len(package.combination_rules),
                "prompt_fragments": len(package.prompt_fragments),
            }
        )
    return context
