"""Deterministic comparisons; similarity is a review hint, never a diagnosis."""

import json
from collections import defaultdict
from itertools import combinations


def value_key(value):
    # Python considers True == 1: retain the JSON type in comparisons.
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def assignment_key(item):
    return item["variable"], value_key(item["value"])


def rule_signature(rule):
    conditions = frozenset(assignment_key(item) for item in rule["conditions"]["items"])
    operator = rule["conditions"]["operator"] if len(conditions) > 1 else "and"
    return operator, conditions


def _branches(rule):
    items = rule["conditions"]["items"]
    return [[item] for item in items] if rule["conditions"]["operator"] == "or" else [items]


def _satisfiable(items):
    values = {}
    for item in items:
        key = item["variable"]
        value = value_key(item["value"])
        if key in values and values[key] != value:
            return False
        values[key] = value
    return True


def analyze_knowledge(snapshot):
    findings = []
    groups = defaultdict(list)
    for fact in snapshot["facts"]:
        groups[(fact["variable"], fact["context_key"], fact["observed_at"])].append(fact)
    for (variable, context, observed_at), facts in groups.items():
        if len({value_key(fact["value"]) for fact in facts}) > 1:
            findings.append(
                {
                    "kind": "fact_conflict",
                    "severity": "conflict",
                    "fact_ids": [f["id"] for f in facts],
                    "rule_ids": [],
                    "variable": variable,
                    "context_key": context,
                    "observed_at": observed_at,
                    "explanation": "Для одного свойства в одном контексте сохранены разные значения. Уточните исходные факты.",
                }
            )
    for rule in snapshot["rules"]:
        if not any(_satisfiable(branch) for branch in _branches(rule)):
            findings.append(
                {
                    "kind": "unreachable_rule",
                    "severity": "warning",
                    "rule_ids": [rule["id"]],
                    "explanation": "Условия правила несовместимы: оно не сможет сработать.",
                }
            )
        by_variable = defaultdict(set)
        for item in rule["conclusions"]:
            by_variable[item["variable"]].add(value_key(item["value"]))
        if any(len(values) > 1 for values in by_variable.values()):
            findings.append(
                {
                    "kind": "rule_conflict",
                    "severity": "conflict",
                    "rule_ids": [rule["id"]],
                    "explanation": "Одно правило присваивает переменной несовместимые значения.",
                }
            )
    for left, right in combinations(snapshot["rules"], 2):
        left_outputs = {assignment_key(item) for item in left["conclusions"]}
        right_outputs = {assignment_key(item) for item in right["conclusions"]}
        overlap = any(_satisfiable(a + b) for a in _branches(left) for b in _branches(right))
        opposition = {
            a[0] for a in left_outputs for b in right_outputs if a[0] == b[0] and a[1] != b[1]
        }
        same = rule_signature(left) == rule_signature(right)
        if opposition and overlap:
            kind, severity = "rule_conflict", "conflict"
            explanation = "Условия могут выполняться одновременно, но заключения противоречат друг другу. Проверьте правила и их приоритеты."
        elif same and left_outputs == right_outputs:
            kind, severity = "duplicate", "warning"
            explanation = "Условия и заключения правил совпадают."
        elif (left_outputs & right_outputs) or (rule_signature(left)[1] & rule_signature(right)[1]):
            kind, severity = "similar", "info"
            explanation = "Правила содержат общие условия или заключения. Это повод для проверки, а не подтверждённое противоречие."
        else:
            continue
        findings.append(
            {
                "kind": kind,
                "severity": severity,
                "rule_ids": [left["id"], right["id"]],
                "agent_ids": list(dict.fromkeys([left["agent_id"], right["agent_id"]])),
                "explanation": explanation,
            }
        )
    return findings
