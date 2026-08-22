"""规则加载、标签匹配与组合候选。

规则以 YAML 文件提供，格式与 inference 的 value_tags.yaml / combination_rules.yaml 兼容。
核心函数接收规则列表作为参数（不硬编码路径），使场景插件可以提供不同规则集。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

import yaml

from .semantic import require_semantic_tag


# ── 数据结构 ──────────────────────────────────────────────


@dataclass
class TagRule:
    """标签匹配规则。"""

    id: str
    tag: str
    confidence: float = 0.8
    any_keywords: List[str] = field(default_factory=list)
    evidence_template: str = ""


@dataclass
class CombinationRule:
    """字段组合规则。"""

    id: str
    name: str
    required_tags: List[str] = field(default_factory=list)
    optional_tags: List[str] = field(default_factory=list)
    field_count_min: int = 2
    field_count_max: int = 5
    business_goals: List[str] = field(default_factory=list)
    base_confidence: float = 0.8


@dataclass
class TagSuggestion:
    """字段标签匹配结果。"""

    field_name: str
    tag_codes: List[str]
    evidence: str
    confidence: float


@dataclass
class CombinationCandidate:
    """组合候选结果。"""

    required_fields: List[str]
    rule_id: str
    rule_name: str
    business_goals: List[str]
    base_confidence: float


# ── YAML 加载 ─────────────────────────────────────────────


def load_tag_rules(path: str | Path) -> List[TagRule]:
    """从 YAML 文件加载标签规则列表。"""
    p = Path(path)
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    rules: List[TagRule] = []
    for r in data.get("rules", []):
        rules.append(
            TagRule(
                id=r.get("id", ""),
                tag=require_semantic_tag(r.get("tag", "")),
                confidence=float(r.get("confidence", 0.8)),
                any_keywords=r.get("match", {}).get("any_keywords", []),
                evidence_template=r.get("evidence_template", ""),
            )
        )
    return rules


def load_combination_rules(path: str | Path) -> List[CombinationRule]:
    """从 YAML 文件加载组合规则列表。"""
    p = Path(path)
    if not p.exists():
        return []
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    rules: List[CombinationRule] = []
    for r in data.get("rules", []):
        rules.append(
            CombinationRule(
                id=r.get("id", ""),
                name=r.get("name", ""),
                required_tags=[
                    require_semantic_tag(tag)
                    for tag in r.get("required_tags", [])
                ],
                optional_tags=[
                    require_semantic_tag(tag)
                    for tag in r.get("optional_tags", [])
                ],
                field_count_min=int(r.get("field_count_min", 2)),
                field_count_max=int(r.get("field_count_max", 5)),
                business_goals=r.get("business_goals", []),
                base_confidence=float(r.get("base_confidence", 0.8)),
            )
        )
    return rules


def validate_tag_rules(tag_rules: List[TagRule]) -> None:
    """Validate that all tag rules reference the current SemanticTag catalog."""
    for rule in tag_rules:
        require_semantic_tag(rule.tag)


def validate_combination_rules(combination_rules: List[CombinationRule]) -> None:
    """Validate that combination rules reference the current SemanticTag catalog."""
    for rule in combination_rules:
        for tag in rule.required_tags + rule.optional_tags:
            require_semantic_tag(tag)


# ── 匹配逻辑 ─────────────────────────────────────────────


def suggest_tags(
    field_names: List[str],
    tag_rules: List[TagRule],
) -> List[TagSuggestion]:
    """对字段名列表执行标签匹配。

    Args:
        field_names: 字段名列表。
        tag_rules: 标签规则列表（来自 YAML 或场景插件）。

    Returns:
        匹配到标签的字段列表（未匹配到的字段不包含在结果中）。
    """
    suggestions: List[TagSuggestion] = []
    for field_name in field_names:
        matched_tags: List[str] = []
        evidences: List[str] = []
        max_conf = 0.0
        for rule in tag_rules:
            for kw in rule.any_keywords:
                if kw.lower() in field_name.lower():
                    matched_tags.append(rule.tag)
                    conf = rule.confidence
                    if conf > max_conf:
                        max_conf = conf
                    if rule.evidence_template:
                        evidences.append(
                            rule.evidence_template.format(keyword=kw)
                        )
                    break  # 同一规则只匹配一次
        if matched_tags:
            suggestions.append(
                TagSuggestion(
                    field_name=field_name,
                    tag_codes=sorted(set(matched_tags)),
                    evidence="; ".join(evidences),
                    confidence=max_conf,
                )
            )
    return suggestions


def suggest_combinations(
    tagged_fields: Dict[str, List[str]],
    combination_rules: List[CombinationRule],
) -> List[CombinationCandidate]:
    """基于已标注字段和组合规则，生成组合候选。

    Args:
        tagged_fields: 字段名 -> 标签列表的映射。
        combination_rules: 组合规则列表。

    Returns:
        满足规则条件的组合候选列表。
    """
    candidates: List[CombinationCandidate] = []
    for rule in combination_rules:
        if any(
            not any(required_tag in tags for tags in tagged_fields.values())
            for required_tag in rule.required_tags
        ):
            continue
        all_tags = rule.required_tags + rule.optional_tags
        candidate_fields: List[str] = []
        for fname, tags in tagged_fields.items():
            if any(t in tags for t in all_tags):
                candidate_fields.append(fname)
        if len(candidate_fields) >= rule.field_count_min:
            candidates.append(
                CombinationCandidate(
                    required_fields=candidate_fields[: rule.field_count_max],
                    rule_id=rule.id,
                    rule_name=rule.name,
                    business_goals=rule.business_goals,
                    base_confidence=rule.base_confidence,
                )
            )
    return candidates
