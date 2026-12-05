"""Extract, normalize and validate knowledge with one bounded corrective request."""

import json
from dataclasses import dataclass

from src.data.repair_prompt import REPAIR_PROMPT
from src.data.system_promt import SYSTEM_PROMT
from src.processing_instruction import processing_instruction
from src.services.normalization import normalize_references
from src.services.validation import validate_answer


@dataclass
class ExtractionResult:
    answer: dict
    attempts: int
    corrections: list[dict]

    @property
    def report(self):
        return {"attempts": self.attempts, "corrections": self.corrections}


def extract_knowledge(text: str, *, requester=None) -> ExtractionResult:
    if not text or not text.strip():
        raise ValueError("Текст инструкции пуст")
    requester = requester or processing_instruction
    request_text, prompt = text, SYSTEM_PROMT
    for attempt in range(1, 3):
        previous_answer = None
        unresolved = []
        try:
            answer = requester(request_text, prompt)
            previous_answer = answer
            prepared = normalize_references(answer)
            previous_answer = prepared.answer
            unresolved = prepared.unresolved
            validate_answer(prepared.answer, text)
            return ExtractionResult(prepared.answer, attempt, prepared.corrections)
        except ValueError as error:
            if attempt == 2:
                raise ValueError(
                    "Ответ модели не прошёл проверку после автоматического исправления: "
                    f"{error}. Неоднозначные ссылки не заменяются наугад. "
                    "Можно загрузить исправленный JSON-ответ"
                ) from error
            request_text = json.dumps(
                {
                    "document": text,
                    "previous_answer": previous_answer,
                    "errors": [str(error)],
                    "unresolved_references": unresolved,
                },
                ensure_ascii=False,
            )
            prompt = REPAIR_PROMPT
    raise AssertionError("Unreachable extraction attempt")


def extract_validated_instruction(text: str) -> dict:
    """CLI/import adapter; callers that display the report use extract_knowledge."""
    return extract_knowledge(text).answer
