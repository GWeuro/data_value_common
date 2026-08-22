"""test_rules — 规则加载、标签匹配与组合候选测试。"""

import textwrap
from pathlib import Path

import pytest
from data_value_common.components.rules import (
    CombinationCandidate,
    CombinationRule,
    TagRule,
    TagSuggestion,
    load_combination_rules,
    load_tag_rules,
    suggest_combinations,
    suggest_tags,
)


# ── 标签匹配测试 ─────────────────────────────────────────


class TestSuggestTags:
    @pytest.fixture()
    def sample_rules(self):
        return [
            TagRule(
                id="tag_id",
                tag="IDENTITY",
                confidence=0.92,
                any_keywords=["编号", "ID"],
                evidence_template="包含身份关键词：{keyword}",
            ),
            TagRule(
                id="tag_time",
                tag="TIME",
                confidence=0.90,
                any_keywords=["时间", "日期"],
                evidence_template="包含时间关键词：{keyword}",
            ),
            TagRule(
                id="tag_amount",
                tag="PERFORMANCE",
                confidence=0.88,
                any_keywords=["金额", "收入"],
                evidence_template="包含绩效关键词：{keyword}",
            ),
        ]

    def test_match_identity(self, sample_rules):
        result = suggest_tags(["客户编号"], sample_rules)
        assert len(result) == 1
        assert result[0].field_name == "客户编号"
        assert "IDENTITY" in result[0].tag_codes
        assert result[0].confidence == 0.92

    def test_match_time(self, sample_rules):
        result = suggest_tags(["订单时间"], sample_rules)
        assert len(result) == 1
        assert "TIME" in result[0].tag_codes

    def test_no_match(self, sample_rules):
        result = suggest_tags(["备注信息"], sample_rules)
        assert len(result) == 0

    def test_multiple_fields(self, sample_rules):
        result = suggest_tags(["客户编号", "订单时间", "订单金额", "备注"], sample_rules)
        assert len(result) == 3  # 备注不匹配

    def test_case_insensitive(self, sample_rules):
        result = suggest_tags(["customer_id"], sample_rules)
        assert len(result) == 1
        assert "IDENTITY" in result[0].tag_codes

    def test_evidence_formatting(self, sample_rules):
        result = suggest_tags(["客户编号"], sample_rules)
        assert "编号" in result[0].evidence

    def test_empty_fields(self, sample_rules):
        result = suggest_tags([], sample_rules)
        assert result == []

    def test_empty_rules(self):
        result = suggest_tags(["客户编号"], [])
        assert result == []


# ── 组合候选测试 ─────────────────────────────────────────


class TestSuggestCombinations:
    @pytest.fixture()
    def sample_rules(self):
        return [
            CombinationRule(
                id="obj_eval",
                name="对象价值评估",
                required_tags=["IDENTITY", "TIME", "PERFORMANCE"],
                optional_tags=["BEHAVIOR"],
                field_count_min=3,
                field_count_max=5,
                business_goals=["增收"],
                base_confidence=0.84,
            ),
        ]

    def test_match_combination(self, sample_rules):
        tagged = {
            "客户编号": ["IDENTITY"],
            "订单时间": ["TIME"],
            "订单金额": ["PERFORMANCE"],
        }
        result = suggest_combinations(tagged, sample_rules)
        assert len(result) == 1
        assert result[0].rule_id == "obj_eval"
        assert set(result[0].required_fields) == {"客户编号", "订单时间", "订单金额"}

    def test_insufficient_fields(self, sample_rules):
        tagged = {
            "客户编号": ["IDENTITY"],
            "订单时间": ["TIME"],
        }
        result = suggest_combinations(tagged, sample_rules)
        assert len(result) == 0

    def test_no_matching_tags(self, sample_rules):
        tagged = {
            "备注": ["OTHER"],
        }
        result = suggest_combinations(tagged, sample_rules)
        assert len(result) == 0

    def test_field_count_max_limit(self, sample_rules):
        tagged = {
            f"field_{i}": ["IDENTITY"] for i in range(10)
        }
        result = suggest_combinations(tagged, sample_rules)
        if result:
            assert len(result[0].required_fields) <= 5

    def test_requires_all_required_tags(self, sample_rules):
        tagged = {
            "客户编号": ["IDENTITY"],
            "订单编号": ["IDENTITY"],
            "设备编号": ["IDENTITY"],
        }
        result = suggest_combinations(tagged, sample_rules)
        assert result == []


# ── YAML 加载测试 ─────────────────────────────────────────


class TestLoadRules:
    def test_load_tag_rules_from_base_scenario(self):
        yaml_path = (
            Path(__file__).resolve().parent.parent
            / "src"
            / "data_value_common"
            / "scenarios"
            / "base"
            / "rules"
            / "value_tags.yaml"
        )
        rules = load_tag_rules(yaml_path)
        assert len(rules) > 0
        assert all(r.id for r in rules)
        assert all(r.tag for r in rules)

    def test_load_combination_rules_from_base_scenario(self):
        yaml_path = (
            Path(__file__).resolve().parent.parent
            / "src"
            / "data_value_common"
            / "scenarios"
            / "base"
            / "rules"
            / "combination_rules.yaml"
        )
        rules = load_combination_rules(yaml_path)
        assert len(rules) > 0
        assert all(r.id for r in rules)

    def test_load_nonexistent_file(self, tmp_path):
        result = load_tag_rules(tmp_path / "nonexistent.yaml")
        assert result == []

    def test_load_combination_nonexistent(self, tmp_path):
        result = load_combination_rules(tmp_path / "nonexistent.yaml")
        assert result == []
