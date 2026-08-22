import pytest

from data_value_common.components.alpha import (
    TaggedField,
    calculate_value_range,
    identify_tag_conflicts,
    evaluate_gaps,
    run_rule_simulation,
    suggest_objects,
    suggest_opportunity_cards,
)
from data_value_common.components.rules import (
    CombinationRule,
    validate_combination_rules,
    validate_tag_rules,
)
from data_value_common.components.semantic import (
    SEMANTIC_TAG_CODES,
    normalize_semantic_tag,
)
from data_value_common.core.errors import CommonError
from data_value_common.plugin_api.registry import (
    load_scenario_package,
    merge_scenario_context,
)
import data_value_common as dvc


def test_semantic_tag_catalog_contains_12_current_tags():
    assert SEMANTIC_TAG_CODES == [
        "IDENTITY",
        "TIME",
        "SPACE",
        "STATUS",
        "BEHAVIOR",
        "RISK",
        "VALUE",
        "RESOURCE",
        "CAPABILITY",
        "DEMAND",
        "RULE",
        "OUTCOME",
    ]
    assert normalize_semantic_tag("PERFORMANCE") == "VALUE"


def test_package_exports_stable_alpha_api():
    assert dvc.load_scenario_package is load_scenario_package
    assert dvc.merge_scenario_context is merge_scenario_context
    assert dvc.suggest_opportunity_cards is suggest_opportunity_cards
    assert dvc.identify_tag_conflicts is identify_tag_conflicts
    assert dvc.evaluate_gaps is evaluate_gaps
    assert dvc.calculate_value_range is calculate_value_range
    assert dvc.run_rule_simulation is run_rule_simulation


def test_rule_validation_rejects_unknown_semantic_tags():
    with pytest.raises(CommonError) as exc_info:
        validate_combination_rules(
            [CombinationRule(id="bad", name="坏规则", required_tags=["OTHER"])]
        )
    assert exc_info.value.code == "RULE_INVALID_TAG"


def test_base_scenario_package_uses_valid_semantic_tags():
    package = load_scenario_package("base")

    validate_tag_rules(package.tag_rules)
    validate_combination_rules(package.combination_rules)
    assert package.scenario_id == "base"
    assert package.tag_rules
    assert package.combination_rules


def test_merge_scenario_context_preserves_plugin_trace():
    package = load_scenario_package("base")
    context = merge_scenario_context([package])

    assert context.plugin_trace == [
        {
            "scenario_id": "base",
            "version": "1.0",
            "tag_rules": len(package.tag_rules),
            "combination_rules": len(package.combination_rules),
            "prompt_fragments": len(package.prompt_fragments),
        }
    ]


def test_opportunity_candidates_only_reference_input_fields():
    fields = [
        TaggedField("客户编号", "IDENTITY", "实体锚定", 0.9),
        TaggedField("订单时间", "TIME", "时序锚定", 0.9),
        TaggedField("订单金额", "VALUE", "结果成效", 0.9),
    ]
    objects = suggest_objects(fields)
    cards = suggest_opportunity_cards(
        fields,
        objects,
        [
            CombinationRule(
                id="value_by_customer",
                name="客户价值识别",
                required_tags=["IDENTITY", "TIME", "VALUE"],
                business_goals=["增收"],
            )
        ],
    )

    assert cards
    known_fields = {field.name for field in fields}
    assert set(cards[0].field_names).issubset(known_fields)


def test_opportunity_candidates_require_all_required_tags():
    fields = [
        TaggedField("客户编号", "IDENTITY", "实体锚定", 0.9),
        TaggedField("订单编号", "IDENTITY", "实体锚定", 0.9),
        TaggedField("设备编号", "IDENTITY", "实体锚定", 0.9),
    ]

    cards = suggest_opportunity_cards(
        fields,
        suggest_objects(fields),
        [
            CombinationRule(
                id="requires_time_value",
                name="需要时间和价值",
                required_tags=["IDENTITY", "TIME", "VALUE"],
                field_count_min=3,
            )
        ],
    )

    assert cards == []


def test_suggest_objects_skips_unknown_dirty_tags():
    fields = [
        TaggedField("客户编号", "IDENTITY", "实体锚定", 0.9),
        TaggedField("脏字段", "UNKNOWN", "未知", 0.1),
    ]

    objects = suggest_objects(fields)

    assert objects
    assert objects[0].field_names == ["客户编号"]


def test_identify_tag_conflicts_marks_multiple_primary_tags():
    conflicts = identify_tag_conflicts(
        {
            "客户编号": ["IDENTITY", "TIME"],
            "订单时间": ["TIME"],
        }
    )

    assert len(conflicts) == 1
    assert conflicts[0].field_name == "客户编号"
    assert conflicts[0].reason == "MULTIPLE_PRIMARY_TAGS"


def test_evaluate_gaps_marks_missing_required_fields():
    result = evaluate_gaps(
        available_tags={"IDENTITY", "TIME"},
        required_tags={"IDENTITY", "TIME", "VALUE"},
        optional_tags={"RISK"},
    )

    assert result.missing_required_tags == ["VALUE"]
    assert result.missing_optional_tags == ["RISK"]
    assert result.is_ready is False


def test_calculate_value_range_rejects_invalid_inputs():
    with pytest.raises(CommonError) as exc_info:
        calculate_value_range(
            affected_units=(-1, 3),
            delta_probability=(0.1, 0.2),
            frequency=(1, 2),
            effect_value=(100, 200),
        )
    assert exc_info.value.code == "VALUE_RANGE_INVALID"


def test_calculate_value_range_rejects_probability_above_one():
    with pytest.raises(CommonError) as exc_info:
        calculate_value_range(
            affected_units=(1, 3),
            delta_probability=(0.1, 1.2),
            frequency=(1, 2),
            effect_value=(100, 200),
        )
    assert exc_info.value.code == "VALUE_RANGE_INVALID"


def test_run_rule_simulation_does_not_claim_statistical_causality():
    result = run_rule_simulation(
        baseline_probability=0.3,
        adjusted_probability=0.2,
        frequency=10,
        effect_value=1000,
    )

    assert result.delta_probability == pytest.approx(0.1)
    assert result.estimated_value == pytest.approx(1000)
    assert result.claims_statistical_causality is False
    assert "规则型" in result.method_note


def test_run_rule_simulation_rejects_probability_above_one():
    with pytest.raises(CommonError) as exc_info:
        run_rule_simulation(
            baseline_probability=1.1,
            adjusted_probability=0.2,
            frequency=10,
            effect_value=1000,
        )
    assert exc_info.value.code == "SIMULATION_INVALID"
