"""test_registry — 插件注册中心测试。"""

import pytest
from data_value_common.core.errors import CommonError
from data_value_common.plugin_api.registry import ScenarioRegistry


class _FakePlugin:
    """用于测试的假插件。"""

    def __init__(self, scenario_id="fake", name="Fake", description="", version="1.0"):
        self._scenario_id = scenario_id
        self._name = name
        self._description = description
        self._version = version

    @property
    def scenario_id(self):
        return self._scenario_id

    @property
    def name(self):
        return self._name

    @property
    def description(self):
        return self._description

    @property
    def version(self):
        return self._version

    def get_tag_rules(self):
        return []

    def get_combination_rules(self):
        return []

    def get_prompt_fragments(self):
        return []

    def enhance_output(self, output):
        return output

    def get_examples(self):
        return []


class TestScenarioRegistry:
    def test_register_and_get(self):
        registry = ScenarioRegistry()
        plugin = _FakePlugin(scenario_id="test1")
        registry.register(plugin)
        assert registry.get("test1") is plugin

    def test_get_nonexistent(self):
        registry = ScenarioRegistry()
        assert registry.get("nonexistent") is None

    def test_list_all(self):
        registry = ScenarioRegistry()
        registry.register(_FakePlugin(scenario_id="a"))
        registry.register(_FakePlugin(scenario_id="b"))
        assert len(registry.list_all()) == 2

    def test_list_ids(self):
        registry = ScenarioRegistry()
        registry.register(_FakePlugin(scenario_id="x"))
        registry.register(_FakePlugin(scenario_id="y"))
        assert set(registry.list_ids()) == {"x", "y"}

    def test_has(self):
        registry = ScenarioRegistry()
        registry.register(_FakePlugin(scenario_id="exists"))
        assert registry.has("exists") is True
        assert registry.has("nope") is False

    def test_duplicate_raises(self):
        registry = ScenarioRegistry()
        registry.register(_FakePlugin(scenario_id="dup"))
        with pytest.raises(CommonError) as exc_info:
            registry.register(_FakePlugin(scenario_id="dup"))
        assert exc_info.value.code == "PLUGIN_DUPLICATE"

    def test_empty_id_raises(self):
        registry = ScenarioRegistry()
        with pytest.raises(CommonError) as exc_info:
            registry.register(_FakePlugin(scenario_id=""))
        assert exc_info.value.code == "PLUGIN_INVALID"


class TestDiscoverBuiltin:
    def test_discovers_base(self):
        registry = ScenarioRegistry()
        count = registry.discover_builtin()
        assert count >= 1
        assert registry.has("base")

    def test_base_plugin_properties(self):
        registry = ScenarioRegistry()
        registry.discover_builtin()
        base = registry.get("base")
        assert base is not None
        assert base.scenario_id == "base"
        assert base.name == "通用数据价值"
        assert base.version == "1.0"

    def test_base_tag_rules(self):
        registry = ScenarioRegistry()
        registry.discover_builtin()
        base = registry.get("base")
        rules = base.get_tag_rules()
        assert len(rules) > 0

    def test_base_combination_rules(self):
        registry = ScenarioRegistry()
        registry.discover_builtin()
        base = registry.get("base")
        rules = base.get_combination_rules()
        assert len(rules) > 0

    def test_base_prompt_fragments(self):
        registry = ScenarioRegistry()
        registry.discover_builtin()
        base = registry.get("base")
        fragments = base.get_prompt_fragments()
        assert len(fragments) > 0
        assert fragments[0].role == "system"

    def test_base_examples(self):
        registry = ScenarioRegistry()
        registry.discover_builtin()
        base = registry.get("base")
        examples = base.get_examples()
        assert len(examples) > 0

    def test_idempotent_discover(self):
        registry = ScenarioRegistry()
        count1 = registry.discover_builtin()
        count2 = registry.discover_builtin()
        assert count2 == 0  # 第二次不重复注册
