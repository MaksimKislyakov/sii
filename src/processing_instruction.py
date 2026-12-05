import json

import requests

from src.core.config import MODEL_API_URL, MODEL_NAME, MODEL_TIMEOUT
from src.data.knowledge_schema import KNOWLEDGE_RESPONSE_FORMAT
from src.data.system_promt import SYSTEM_PROMT


def decode_model_answer(value: str | dict) -> dict:
    """Accept a JSON object or one complete JSON block, never guessed substrings."""
    if isinstance(value, str):
        text = value.lstrip("\ufeff \t\r\n").rstrip()
        lines = text.splitlines()
        if (
            len(lines) >= 3
            and lines[0].strip().lower() in ("```json", "```")
            and lines[-1].strip() == "```"
        ):
            text = "\n".join(lines[1:-1]).strip()
        if not text:
            raise json.JSONDecodeError(
                "Модель вернула пустой ответ. Повторите запрос и проверьте журнал LM Studio",
                text,
                0,
            )
        try:
            knowledge = json.loads(text)
        except json.JSONDecodeError as error:
            raise json.JSONDecodeError(
                "Ответ модели не удалось прочитать как JSON. "
                "Нужен один полный JSON-объект без пояснений; проверьте ответ в LM Studio",
                error.doc,
                error.pos,
            ) from error
    else:
        knowledge = value
    if not isinstance(knowledge, dict):
        raise ValueError("Модель должна вернуть JSON-объект")
    return knowledge


class ProcessingAnswer:
    def __init__(
        self,
        json_answer: str | dict | None = None,
        instruction_text: str | None = None,
        system_promt: str = SYSTEM_PROMT,
        *,
        model_name: str = MODEL_NAME,
        api_url: str = MODEL_API_URL,
        timeout: float = MODEL_TIMEOUT,
        response_format: dict | None = None,
    ):
        self.instruction_text = instruction_text
        self.system_promt = system_promt
        self.model_name = model_name
        self.api_url = api_url
        self.timeout = timeout
        self.response_format = response_format
        if json_answer is None:
            json_answer = self.processing_instruction()
        self.json_answer = json_answer

    def processing_instruction(self) -> str:
        if not self.instruction_text or not self.instruction_text.strip():
            raise ValueError("Текст инструкции пуст")
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": self.system_promt},
                {"role": "user", "content": self.instruction_text},
            ],
            "temperature": 0,
        }
        if self.response_format is not None:
            payload["response_format"] = self.response_format
        response = requests.post(self.api_url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        try:
            response_json = response.json()
        except ValueError as error:
            raise ValueError(
                "LM Studio вернул ответ не в формате JSON. Проверьте адрес API и журнал сервера"
            ) from error
        try:
            choice = response_json["choices"][0]
            answer = choice["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError("В ответе сервера нет текста модели") from error
        if choice.get("finish_reason") == "length":
            raise ValueError(
                "Ответ модели обрезан по лимиту токенов. Увеличьте лимит ответа в LM Studio "
                "или сократите текст запроса"
            )
        if not isinstance(answer, str):
            raise ValueError("Сервер должен вернуть текст ответа модели")
        return answer

    @property
    def json_answer(self) -> dict:
        return self._json_answer

    @json_answer.setter
    def json_answer(self, value: str | dict):
        self._json_answer = decode_model_answer(value)


def processing_instruction(instruction_text: str, system_promt: str = SYSTEM_PROMT) -> dict:
    """Удобный вызов обработчика без явного создания объекта."""
    return ProcessingAnswer(
        instruction_text=instruction_text,
        system_promt=system_promt,
        response_format=KNOWLEDGE_RESPONSE_FORMAT,
    ).json_answer
