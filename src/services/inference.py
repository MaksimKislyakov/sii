"""Finite equality-based inference with explanations and explicit conflicts."""

from collections import defaultdict

from src.services.analysis import value_key


def _prepare(snapshot, context_key, observed_at, overrides):
    variables = {item["code"]: item for item in snapshot["variables"]}
    for code, value in overrides.items():
        if code not in variables:
            raise ValueError(f"Неизвестная переменная: {code}")
        kind = variables[code]["type"]
        if not {
            "boolean": type(value) is bool,
            "number": type(value) in (int, float),
            "string": isinstance(value, str),
        }[kind]:
            raise ValueError(f"Неверный тип значения: {code}")
    facts = snapshot["facts"]
    contexts = {f["context_key"] for f in facts}
    if context_key is None and len(contexts) > 1:
        raise ValueError("Выберите контекст: факты разных объектов нельзя смешивать")
    if context_key is None and contexts:
        context_key = next(iter(contexts))
    facts = [f for f in facts if f["context_key"] == context_key]
    times = {f["observed_at"] for f in facts}
    if observed_at is None and len(times) > 1:
        raise ValueError("Выберите время наблюдения: состояния разных моментов нельзя смешивать")
    if observed_at is None and times:
        observed_at = next(iter(times))
    facts = [f for f in facts if f["observed_at"] == observed_at]
    groups = defaultdict(list)
    for fact in facts:
        groups[fact["variable"]].append(fact)
    memory, origins, conflicts = {}, {}, []
    for code, items in groups.items():
        if code in overrides:
            continue
        if len({value_key(item["value"]) for item in items}) != 1:
            conflicts.append(
                {
                    "variable": code,
                    "fact_ids": [item["id"] for item in items],
                    "explanation": "Противоречащие факты: задайте уточнённое значение для этого запуска.",
                }
            )
            continue
        memory[code] = items[0]["value"]
        origins[code] = {
            "kind": "fact",
            "fact_ids": [item["id"] for item in items],
            "agent_ids": list({item["agent_id"] for item in items}),
        }
    for code, value in overrides.items():
        memory[code] = value
        origins[code] = {"kind": "user", "agent_ids": []}
    return memory, origins, conflicts, context_key, observed_at


def _matches(item, memory):
    code = item["variable"]
    return code in memory and value_key(memory[code]) == value_key(item["value"])


def _applies(rule, memory):
    matches = [_matches(item, memory) for item in rule["conditions"]["items"]]
    return all(matches) if rule["conditions"]["operator"] == "and" else any(matches)


def _record_step(steps, communications, rule, origins, memory):
    used = [
        {**item, "origin": origins[item["variable"]]}
        for item in rule["conditions"]["items"]
        if _matches(item, memory)
    ]
    step = {
        "number": len(steps) + 1,
        "rule_id": rule["id"],
        "agent_id": rule["agent_id"],
        "quote": rule["quote"],
        "conditions": used,
        "conclusions": rule["conclusions"],
    }
    steps.append(step)
    for item in used:
        for sender in item["origin"].get("agent_ids", []):
            if sender != rule["agent_id"]:
                communications.append(
                    {
                        "step": step["number"],
                        "from_agent_id": sender,
                        "to_agent_id": rule["agent_id"],
                        "variable": item["variable"],
                        "value": item["value"],
                        "rule_id": rule["id"],
                    }
                )
    return step


def forward_inference(snapshot, *, context_key=None, observed_at=None, overrides=None):
    memory, origins, conflicts, context, observed = _prepare(
        snapshot, context_key, observed_at, overrides or {}
    )
    blocked = {item["variable"] for item in conflicts}
    steps, communications, processed = [], [], set()
    rules = sorted(snapshot["rules"], key=lambda rule: (-rule["priority"], rule["id"]))
    while True:
        applicable = [r for r in rules if r["id"] not in processed and _applies(r, memory)]
        if not applicable:
            break
        candidates = defaultdict(list)
        for rule in applicable:
            for item in rule["conclusions"]:
                candidates[item["variable"]].append((rule, item["value"]))
        winning_rules, rejected_rules = set(), set()
        for code, entries in candidates.items():
            priority = max(rule["priority"] for rule, value in entries)
            winners = [(rule, value) for rule, value in entries if rule["priority"] == priority]
            values = {value_key(value) for rule, value in winners}
            if (
                code in blocked
                or len(values) > 1
                or (code in memory and any(value_key(memory[code]) != value for value in values))
            ):
                conflicts.append(
                    {
                        "variable": code,
                        "rule_ids": [rule["id"] for rule, value in winners],
                        "explanation": "Заключение не применено: противоречие с рабочей памятью или правило равного приоритета.",
                    }
                )
                rejected_rules.update(rule["id"] for rule, value in entries)
            else:
                winning_rules.update(rule["id"] for rule, value in winners)
        # A rule is atomic: do not apply only part of its conclusions.
        changed = False
        for rule in applicable:
            processed.add(rule["id"])
            if rule["id"] not in winning_rules or rule["id"] in rejected_rules:
                continue
            if any(
                rule["priority"]
                < max(other["priority"] for other, value in candidates[item["variable"]])
                for item in rule["conclusions"]
            ):
                continue
            # Previous rule in this batch may already have established a value.
            if any(
                item["variable"] in memory
                and value_key(memory[item["variable"]]) != value_key(item["value"])
                for item in rule["conclusions"]
            ):
                continue
            step = _record_step(steps, communications, rule, origins, memory)
            for item in rule["conclusions"]:
                code = item["variable"]
                if code not in memory:
                    memory[code] = item["value"]
                    origins[code] = {
                        "kind": "rule",
                        "rule_id": rule["id"],
                        "step": step["number"],
                        "agent_ids": [rule["agent_id"]],
                    }
                    changed = True
        if not changed:
            break
    return {
        "mode": "forward",
        "status": "needs_clarification" if conflicts else "completed",
        "context_key": context,
        "observed_at": observed,
        "memory": memory,
        "origins": origins,
        "steps": steps,
        "communications": communications,
        "conflicts": conflicts,
    }


def backward_inference(snapshot, goal, *, context_key=None, observed_at=None, overrides=None):
    memory, origins, conflicts, context, observed = _prepare(
        snapshot, context_key, observed_at, overrides or {}
    )
    variables = {item["code"]: item for item in snapshot["variables"]}
    if goal["variable"] not in variables:
        raise ValueError("Неизвестная целевая переменная")
    _prepare(
        snapshot,
        context_key,
        observed_at,
        {**(overrides or {}), goal["variable"]: goal["value"]},
    )
    blocked = {item["variable"] for item in conflicts}
    steps, communications, checks = [], [], []
    active = set()

    def resolve(code):
        if code in memory:
            return memory[code]
        if code in blocked:
            return None
        if code in active:
            checks.append(
                {
                    "variable": code,
                    "status": "cycle",
                    "explanation": "Циклическая зависимость не доказывает цель.",
                }
            )
            return None
        active.add(code)
        matched = []
        rules = sorted(
            (
                r
                for r in snapshot["rules"]
                if any(item["variable"] == code for item in r["conclusions"])
            ),
            key=lambda r: (-r["priority"], r["id"]),
        )
        try:
            for rule in rules:
                conditions = rule["conditions"]["items"]
                results = []
                for item in conditions:
                    value = resolve(item["variable"])
                    results.append(
                        value is not None and value_key(value) == value_key(item["value"])
                    )
                applies = all(results) if rule["conditions"]["operator"] == "and" else any(results)
                checks.append(
                    {
                        "variable": code,
                        "rule_id": rule["id"],
                        "status": "matched" if applies else "not_proven",
                        "conditions": [
                            {**item, "satisfied": ok}
                            for item, ok in zip(conditions, results, strict=True)
                        ],
                    }
                )
                if applies:
                    matched.append(rule)
            if not matched:
                return None
            priority = max(rule["priority"] for rule in matched)
            winners = [rule for rule in matched if rule["priority"] == priority]
            values = {
                value_key(item["value"])
                for rule in winners
                for item in rule["conclusions"]
                if item["variable"] == code
            }
            if len(values) != 1:
                blocked.add(code)
                conflicts.append(
                    {
                        "variable": code,
                        "rule_ids": [rule["id"] for rule in winners],
                        "explanation": "Подходящие правила равного приоритета дают разные результаты.",
                    }
                )
                return None
            for rule in winners:
                own_outputs = defaultdict(set)
                for item in rule["conclusions"]:
                    own_outputs[item["variable"]].add(value_key(item["value"]))
                if any(len(values) > 1 for values in own_outputs.values()):
                    blocked.add(code)
                    conflicts.append(
                        {
                            "variable": code,
                            "rule_ids": [rule["id"]],
                            "explanation": "Правило содержит несовместимые заключения.",
                        }
                    )
                    continue
                if any(
                    item["variable"] in blocked
                    or (
                        item["variable"] in memory
                        and value_key(memory[item["variable"]]) != value_key(item["value"])
                    )
                    for item in rule["conclusions"]
                ):
                    conflicts.append(
                        {
                            "variable": code,
                            "rule_ids": [rule["id"]],
                            "explanation": "Другое заключение правила противоречит рабочей памяти.",
                        }
                    )
                    continue
                step = _record_step(steps, communications, rule, origins, memory)
                for item in rule["conclusions"]:
                    if item["variable"] not in memory:
                        memory[item["variable"]] = item["value"]
                        origins[item["variable"]] = {
                            "kind": "rule",
                            "rule_id": rule["id"],
                            "step": step["number"],
                            "agent_ids": [rule["agent_id"]],
                        }
            return memory.get(code)
        finally:
            active.remove(code)

    value = resolve(goal["variable"])
    status = (
        "unknown"
        if value is None
        else "proven"
        if value_key(value) == value_key(goal["value"])
        else "refuted"
    )
    if goal["variable"] in blocked:
        status = "conflict"
    return {
        "mode": "backward",
        "status": status,
        "goal": goal,
        "context_key": context,
        "observed_at": observed,
        "memory": memory,
        "origins": origins,
        "steps": steps,
        "checks": checks,
        "communications": communications,
        "conflicts": conflicts,
    }
