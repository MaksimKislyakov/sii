"""Resolve formatting differences in references without guessing their meaning."""

import unicodedata
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass


@dataclass
class NormalizationResult:
    answer: dict
    corrections: list[dict]
    unresolved: list[dict]


def _reference_key(value: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFKC", value).casefold()
        if char != "_" and not char.isspace()
    )


def _assignments(answer):
    facts = answer.get("facts")
    if isinstance(facts, list):
        for index, fact in enumerate(facts):
            yield f"facts[{index}].variable", fact
    rules = answer.get("rules")
    if not isinstance(rules, list):
        return
    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            continue
        conditions = rule.get("conditions")
        items = conditions.get("items") if isinstance(conditions, dict) else None
        for field, values in (
            ("conditions.items", items),
            ("conclusions", rule.get("conclusions")),
        ):
            if isinstance(values, list):
                for item_index, item in enumerate(values):
                    yield f"rules[{index}].{field}[{item_index}].variable", item


def normalize_references(answer: dict) -> NormalizationResult:
    """Use exact IDs first, then unique normalized IDs/names; keep ambiguity unresolved."""
    result = NormalizationResult(deepcopy(answer), [], [])
    if not isinstance(answer, dict):
        return result
    variables = answer.get("variables")
    if not isinstance(variables, list):
        return result
    codes = set()
    aliases = defaultdict(set)
    for variable in variables:
        if not isinstance(variable, dict):
            continue
        code = variable.get("id")
        if not isinstance(code, str) or not code.strip():
            continue
        codes.add(code)
        for value in (code, variable.get("name")):
            if isinstance(value, str) and (key := _reference_key(value)):
                aliases[key].add(code)

    for path, item in _assignments(result.answer):
        if not isinstance(item, dict) or not isinstance(item.get("variable"), str):
            continue
        reference = item["variable"]
        if reference in codes:
            continue
        matches = sorted(aliases.get(_reference_key(reference), ()))
        if len(matches) == 1:
            item["variable"] = matches[0]
            result.corrections.append({"path": path, "from": reference, "to": matches[0]})
        else:
            result.unresolved.append({"path": path, "variable": reference, "candidates": matches})
    return result
