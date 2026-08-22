"""Alpha-stage pure functions shared by inference runtime."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, List, Sequence, Set, Tuple

from ..core.errors import CommonError
from .rules import CombinationRule
from .semantic import require_semantic_tag


NumberRange = Tuple[float, float]


@dataclass(frozen=True)
class TaggedField:
    name: str
    semantic_tag: str
    causal_role: str
    confidence: float


@dataclass(frozen=True)
class BusinessObjectCandidate:
    name: str
    field_names: List[str]
    object_type: str = "business_object"
    confidence: float = 0.7


@dataclass(frozen=True)
class OpportunityCardCandidate:
    title: str
    field_names: List[str]
    business_object_names: List[str]
    business_problem: str
    business_action: str
    target_kpi: str
    value_type: str
    gap_summary: str
    validation_plan: str
    score: float
    confidence: float


@dataclass(frozen=True)
class GapEvaluation:
    available_tags: List[str]
    missing_required_tags: List[str]
    missing_optional_tags: List[str]
    is_ready: bool


@dataclass(frozen=True)
class TagConflict:
    field_name: str
    tags: List[str]
    reason: str


@dataclass(frozen=True)
class ValueRange:
    lower: float
    upper: float
    formula: str = "V = A x DeltaP x F x E"


@dataclass(frozen=True)
class RuleSimulationResult:
    delta_probability: float
    estimated_value: float
    claims_statistical_causality: bool = False
    method_note: str = "规则型情景模拟，仅用于敏感性估算，不声明统计因果。"


def _safe_semantic_tag(code: str) -> str | None:
    try:
        return require_semantic_tag(code)
    except CommonError:
        return None


def identify_tag_conflicts(field_tags: dict[str, Sequence[str]]) -> List[TagConflict]:
    """Identify fields with ambiguous or dirty tag assignments."""
    conflicts: List[TagConflict] = []
    for field_name, tags in field_tags.items():
        normalized_tags = []
        invalid_tags = []
        for tag in tags:
            normalized = _safe_semantic_tag(tag)
            if normalized is None:
                invalid_tags.append(tag)
            else:
                normalized_tags.append(normalized)
        unique_tags = sorted(set(normalized_tags))
        if invalid_tags:
            conflicts.append(
                TagConflict(
                    field_name=field_name,
                    tags=list(tags),
                    reason="INVALID_TAG",
                )
            )
        elif len(unique_tags) > 1:
            conflicts.append(
                TagConflict(
                    field_name=field_name,
                    tags=unique_tags,
                    reason="MULTIPLE_PRIMARY_TAGS",
                )
            )
    return conflicts


def suggest_objects(fields: Sequence[TaggedField]) -> List[BusinessObjectCandidate]:
    """Generate lightweight object candidates from tagged fields."""
    anchor_fields = [
        field.name for field in fields
        if _safe_semantic_tag(field.semantic_tag) == "IDENTITY"
    ]
    if not anchor_fields:
        return []
    supporting_fields = [
        field.name for field in fields
        if field.name not in anchor_fields
        and _safe_semantic_tag(field.semantic_tag) is not None
    ]
    return [
        BusinessObjectCandidate(
            name=f"{anchor_fields[0]}对象",
            field_names=anchor_fields + supporting_fields,
            confidence=0.75,
        )
    ]


def suggest_opportunity_cards(
    fields: Sequence[TaggedField],
    objects: Sequence[BusinessObjectCandidate],
    rules: Sequence[CombinationRule],
) -> List[OpportunityCardCandidate]:
    """Generate opportunity card candidates without inventing field names."""
    known_fields = {field.name for field in fields}
    fields_by_tag: dict[str, List[str]] = {}
    for field in fields:
        tag = _safe_semantic_tag(field.semantic_tag)
        if tag is not None:
            fields_by_tag.setdefault(tag, []).append(field.name)

    cards: List[OpportunityCardCandidate] = []
    for rule in rules:
        selected: List[str] = []
        required_tags = [require_semantic_tag(tag) for tag in rule.required_tags]
        optional_tags = [require_semantic_tag(tag) for tag in rule.optional_tags]
        if any(not fields_by_tag.get(tag) for tag in required_tags):
            continue
        for tag in required_tags + optional_tags:
            selected.extend(fields_by_tag.get(tag, []))
        field_names = [name for name in dict.fromkeys(selected) if name in known_fields]
        if len(field_names) < rule.field_count_min:
            continue
        field_names = field_names[: rule.field_count_max]
        cards.append(
            OpportunityCardCandidate(
                title=rule.name,
                field_names=field_names,
                business_object_names=[obj.name for obj in objects],
                business_problem=f"围绕{rule.name}识别可验证的数据价值机会",
                business_action="确认字段、补齐缺口并开展业务验证",
                target_kpi=rule.business_goals[0] if rule.business_goals else "待确认KPI",
                value_type=(
                    "risk_reduction"
                    if any("风险" in goal or "控风险" in goal for goal in rule.business_goals)
                    else "value_creation"
                ),
                gap_summary="按规则检查必需字段与增强字段缺口",
                validation_plan="由业务专家确认假设后开展规则型模拟或小样本验证",
                score=round(rule.base_confidence * 100, 2),
                confidence=rule.base_confidence,
            )
        )
    return cards


def evaluate_gaps(
    available_tags: Iterable[str],
    required_tags: Iterable[str],
    optional_tags: Iterable[str] = (),
) -> GapEvaluation:
    """Compare available SemanticTags with required and optional tags."""
    available = {require_semantic_tag(tag) for tag in available_tags}
    required = {require_semantic_tag(tag) for tag in required_tags}
    optional = {require_semantic_tag(tag) for tag in optional_tags}
    missing_required = sorted(required - available)
    missing_optional = sorted(optional - available)
    return GapEvaluation(
        available_tags=sorted(available),
        missing_required_tags=missing_required,
        missing_optional_tags=missing_optional,
        is_ready=not missing_required,
    )


def calculate_value_range(
    affected_units: NumberRange,
    delta_probability: NumberRange,
    frequency: NumberRange,
    effect_value: NumberRange,
) -> ValueRange:
    """Calculate ``V = A x DeltaP x F x E`` as a conservative interval."""
    ranges = [affected_units, delta_probability, frequency, effect_value]
    if any(lower < 0 or upper < 0 or lower > upper for lower, upper in ranges):
        raise CommonError(
            code="VALUE_RANGE_INVALID",
            message="价值区间输入必须为非负且 lower <= upper",
        )
    if delta_probability[1] > 1:
        raise CommonError(
            code="VALUE_RANGE_INVALID",
            message="DeltaP 概率区间不能大于 1",
        )
    lower = affected_units[0] * delta_probability[0] * frequency[0] * effect_value[0]
    upper = affected_units[1] * delta_probability[1] * frequency[1] * effect_value[1]
    return ValueRange(lower=lower, upper=upper)


def run_rule_simulation(
    baseline_probability: float,
    adjusted_probability: float,
    frequency: float,
    effect_value: float,
) -> RuleSimulationResult:
    """Run a rule-based sensitivity simulation without causal claims."""
    if min(baseline_probability, adjusted_probability, frequency, effect_value) < 0:
        raise CommonError(
            code="SIMULATION_INVALID",
            message="模拟输入不能为负数",
        )
    if baseline_probability > 1 or adjusted_probability > 1:
        raise CommonError(
            code="SIMULATION_INVALID",
            message="模拟概率输入不能大于 1",
        )
    delta = baseline_probability - adjusted_probability
    return RuleSimulationResult(
        delta_probability=delta,
        estimated_value=delta * frequency * effect_value,
    )
