import pytest
from data_value_common.scenarios.enterprise.plugin import EnterpriseScenarioPlugin
from data_value_common.scenarios.enterprise import plugin as exported_plugin

def test_enterprise_plugin_metadata():
    plugin = EnterpriseScenarioPlugin()
    assert plugin.scenario_id == "enterprise"
    assert plugin.name == "企业数据价值"
    assert plugin.version == "1.0"
    assert "企业" in plugin.description

def test_enterprise_plugin_rules_are_empty_initially():
    plugin = EnterpriseScenarioPlugin()
    assert plugin.get_tag_rules() == []
    assert plugin.get_combination_rules() == []
    assert plugin.get_prompt_fragments() == []
    assert plugin.get_examples() == []
    
    # enhance_output should return original
    output = {"test": 123}
    assert plugin.enhance_output(output) == output

def test_enterprise_plugin_exported_correctly():
    assert isinstance(exported_plugin, EnterpriseScenarioPlugin)
