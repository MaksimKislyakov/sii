import json

import requests

from src.core.config import MODEL_API_URL, MODEL_NAME, MODEL_TIMEOUT
from src.data.system_promt import SYSTEM_PROMT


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
    ):
        self.instruction_text = instruction_text
        self.system_promt = system_promt
        self.model_name = model_name
        self.api_url = api_url
        self.timeout = timeout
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
        response = requests.post(self.api_url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        response_json = response.json()
        try:
            answer = response_json["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError("В ответе сервера нет текста модели") from error
        if not isinstance(answer, str):
            raise ValueError("Сервер должен вернуть текст ответа модели")
        return answer

    @property
    def json_answer(self) -> dict:
        return self._json_answer

    @json_answer.setter
    def json_answer(self, value: str | dict):
        knowledge = json.loads(value) if isinstance(value, str) else value
        if not isinstance(knowledge, dict):
            raise ValueError("Модель должна вернуть JSON-объект")
        self._json_answer = knowledge


def processing_instruction(instruction_text: str, system_promt: str = SYSTEM_PROMT) -> dict:
    """Удобный вызов обработчика без явного создания объекта."""
    return ProcessingAnswer(
        instruction_text=instruction_text, system_promt=system_promt
    ).json_answer
