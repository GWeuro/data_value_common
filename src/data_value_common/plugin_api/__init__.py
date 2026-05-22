"""plugin_api — 插件协议与注册中心"""

from .contract import ScenarioPlugin
from .registry import ScenarioRegistry

__all__ = [
    "ScenarioPlugin",
    "ScenarioRegistry",
]
