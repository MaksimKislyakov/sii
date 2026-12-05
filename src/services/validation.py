"""Validate model/import data before opening a database transaction."""

import math
from datetime import date, datetime


def validate_answer(answer, text):
    if not isinstance(answer, dict):
        raise ValueError("Ответ должен быть JSON-объектом")
    for key in ("variables", "facts", "rules"):
        if not isinstance(answer.get(key), list):
            raise ValueError(f"Ответ должен содержать массив {key}")
    variables = {}
    for item in answer["variables"]:
        if not isinstance(item, dict):
            raise ValueError("Переменная должна быть объектом")
        code, name, kind = item.get("id"), item.get("name"), item.get("type")
        if (
            not isinstance(code, str)
            or not code.strip()
            or not isinstance(name, str)
            or not name.strip()
        ):
            raise ValueError("У переменной должны быть непустые id и name")
        if code in variables:
            raise ValueError(f"Переменная объявлена повторно: {code}")
        if kind not in ("boolean", "number", "string"):
            raise ValueError(f"Неизвестный тип переменной: {kind}")
        variables[code] = kind
        _author(item)

    def assignment(item, path):
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("variable"), str)
            or "value" not in item
        ):
            raise ValueError(
                f"Неверная запись {path}: ожидается объект с полями variable (строка) и value. "
                "Повторите разбор или исправьте JSON-ответ"
            )
        code, value = item["variable"], item["value"]
        if code not in variables:
            raise ValueError(f"{path}: Не объявлена переменная: {code}")
        valid = {
            "boolean": type(value) is bool,
            "number": type(value) in (int, float) and (type(value) is int or math.isfinite(value)),
            "string": isinstance(value, str),
        }
        if not valid[variables[code]]:
            raise ValueError(f"{path}: Значение {code} не соответствует типу {variables[code]}")

    for index, fact in enumerate(answer["facts"]):
        assignment(fact, f"facts[{index}]")
        _author(fact)
        if fact.get("context_key") is not None and not isinstance(fact["context_key"], str):
            raise ValueError("context_key должен быть строкой или null")
        if fact.get("observed_at") is not None:
            if not isinstance(fact["observed_at"], str):
                raise ValueError("observed_at должен быть строкой ISO 8601")
            datetime.fromisoformat(fact["observed_at"])
    for index, rule in enumerate(answer["rules"]):
        if not isinstance(rule, dict):
            raise ValueError("Правило должно быть объектом")
        _author(rule)
        conditions, conclusions = rule.get("conditions"), rule.get("conclusions")
        if not isinstance(conditions, dict) or conditions.get("operator") not in (
            "and",
            "or",
        ):
            raise ValueError("У правила нужны conditions и operator and/or")
        for field, items in (
            ("conditions.items", conditions.get("items")),
            ("conclusions", conclusions),
        ):
            if not isinstance(items, list) or not items:
                raise ValueError("Условия и заключения должны быть непустыми массивами")
            for item_index, item in enumerate(items):
                assignment(item, f"rules[{index}].{field}[{item_index}]")
        quote = rule.get("quote")
        if not isinstance(quote, str) or not quote or quote not in text:
            raise ValueError("Цитата правила отсутствует в исходном тексте")
        if rule.get("priority") is not None and type(rule["priority"]) is not int:
            raise ValueError("Приоритет должен быть целым числом")
    metadata = answer.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("metadata должна быть объектом")
    for key in ("domain_name", "domain_description", "author", "document_date"):
        if metadata.get(key) is not None and not isinstance(metadata[key], str):
            raise ValueError(f"metadata.{key} должна быть строкой или null")
    if metadata.get("document_date"):
        date.fromisoformat(metadata["document_date"])
    fragments = answer.get("unprocessed_fragments", [])
    if not isinstance(fragments, list):
        raise ValueError("unprocessed_fragments должна быть массивом")
    for item in fragments:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("quote"), str)
            or not item["quote"]
            or not isinstance(item.get("reason"), str)
        ):
            raise ValueError("Необработанный фрагмент должен содержать quote и reason")


def _author(item):
    if item.get("author") is not None and not isinstance(item["author"], str):
        raise ValueError("Автор должен быть строкой или null")
