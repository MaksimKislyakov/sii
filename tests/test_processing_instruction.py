import contextlib
import importlib
import io
import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from src import processing_instruction as processor


class ProcessingInstructionTests(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).parent / "fixtures" / "model_answer.json"
        self.knowledge = json.loads(fixture.read_text(encoding="utf-8"))
        self.response = Mock()
        self.response.json.return_value = {
            "choices": [{"message": {"content": json.dumps(self.knowledge)}}]
        }

    @patch("src.processing_instruction.requests.post")
    def test_returns_decoded_response_without_losing_records(self, post):
        post.return_value = self.response

        result = processor.processing_instruction("Текст инструкции")

        self.assertEqual(result, self.knowledge)
        self.assertIsInstance(result, dict)
        self.assertEqual(len(result["rules"]), 7)
        cable_values = [
            fact["value"]
            for fact in result["facts"]
            if fact["variable"] == "video_cable_connected_to_monitor"
        ]
        self.assertEqual(cable_values, [True, False])

    @patch("src.processing_instruction.requests.post")
    def test_sends_whole_document_once_with_system_message_first(self, post):
        post.return_value = self.response
        instruction_text = "Первый абзац.\n\nВторой абзац.\n"

        processor.processing_instruction(instruction_text, "Пользовательский промпт")

        post.assert_called_once()
        messages = post.call_args.kwargs["json"]["messages"]
        self.assertEqual(
            messages,
            [
                {"role": "system", "content": "Пользовательский промпт"},
                {"role": "user", "content": instruction_text},
            ],
        )
        self.assertGreater(post.call_args.kwargs["timeout"], 0)

    @patch("src.processing_instruction.requests.post")
    def test_rejects_empty_instruction_before_request(self, post):
        for text in ("", " \n\t"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, "Текст инструкции пуст"):
                    processor.processing_instruction(text)
        post.assert_not_called()

    @patch("src.processing_instruction.requests.post")
    def test_preserves_http_error_instead_of_accessing_choices(self, post):
        post.return_value = self.response
        self.response.raise_for_status.side_effect = requests.HTTPError("400")

        with self.assertRaises(requests.HTTPError):
            processor.processing_instruction("Текст инструкции")

        self.response.json.assert_not_called()

    @patch("src.processing_instruction.requests.post")
    def test_preserves_connection_timeout(self, post):
        post.side_effect = requests.Timeout("LM Studio did not respond")

        with self.assertRaises(requests.Timeout):
            processor.processing_instruction("Текст инструкции")

    @patch("src.processing_instruction.requests.post")
    def test_rejects_invalid_json_from_model(self, post):
        post.return_value = self.response
        self.response.json.return_value["choices"][0]["message"]["content"] = "не JSON"

        with self.assertRaises(json.JSONDecodeError):
            processor.processing_instruction("Текст инструкции")

    @patch("src.processing_instruction.requests.post")
    def test_rejects_non_object_json(self, post):
        post.return_value = self.response
        for answer in ("[]", "null", '"text"', "42", "true"):
            with self.subTest(answer=answer):
                self.response.json.return_value["choices"][0]["message"]["content"] = answer
                with self.assertRaisesRegex(ValueError, "JSON-объект"):
                    processor.processing_instruction("Текст инструкции")

    def test_import_does_not_read_instruction_call_model_or_print(self):
        output = io.StringIO()
        with (
            patch.object(Path, "read_text", side_effect=AssertionError("File read")),
            patch("builtins.open", side_effect=AssertionError("File open")),
            patch("requests.post") as post,
            contextlib.redirect_stdout(output),
        ):
            importlib.reload(processor)

        post.assert_not_called()
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
