import json
import re

from src.core.config import PROJECT_ROOT

EXAMPLES_ROOT = PROJECT_ROOT / "examples"


def list_examples():
    return json.loads((EXAMPLES_ROOT / "catalog.json").read_text(encoding="utf-8"))


def get_example(key):
    item = next((item for item in list_examples() if item["id"] == key), None)
    if item is None:
        raise ValueError("Учебный пример не найден")
    return {
        **item,
        "file_name": f"{key}.txt",
        "text": (EXAMPLES_ROOT / f"{key}.txt").read_text(encoding="utf-8"),
        "answer": json.loads((EXAMPLES_ROOT / f"{key}_answer.json").read_text(encoding="utf-8")),
    }


def mock_chat(message, available_codes):
    # This is an explicit fixture matcher, not a pretend general-purpose NLP model.
    phrases = {}
    for example in list_examples():
        phrases.update(example["chat_inputs"])
    facts, unrecognized = [], []
    for part in re.split(r"[,;.!?\n]+", message.casefold()):
        phrase = " ".join(part.split()).strip()
        if not phrase:
            continue
        values = {
            code: value
            for code, value in phrases.get(phrase, {}).items()
            if code in available_codes
        }
        if not values:
            unrecognized.append(phrase)
        facts.extend({"variable": code, "value": value} for code, value in values.items())
    return {"facts": facts, "unrecognized": unrecognized}
