import unittest
from unittest.mock import Mock, patch

from src.processing_instruction import ProcessingAnswer


class ProcessingAnswerTests(unittest.TestCase):
    @patch("src.processing_instruction.requests.post")
    def test_string_mock_does_not_call_model(self, post):
        processor = ProcessingAnswer(json_answer='{"variables": [], "facts": [], "rules": []}')
        self.assertEqual(processor.json_answer["variables"], [])
        post.assert_not_called()

    @patch("src.processing_instruction.requests.post")
    def test_dict_mock_and_setter_do_not_call_model(self, post):
        processor = ProcessingAnswer(json_answer={"variables": []})
        processor.json_answer = '{"variables": [{"id": "signal_present"}]}'
        self.assertEqual(processor.json_answer["variables"][0]["id"], "signal_present")
        post.assert_not_called()

    @patch("src.processing_instruction.requests.post")
    def test_request_settings_are_injected_and_result_is_cached(self, post):
        response = Mock()
        response.json.return_value = {"choices": [{"message": {"content": "{}"}}]}
        post.return_value = response
        processor = ProcessingAnswer(instruction_text="Whole document", model_name="test-model", api_url="http://example.test/model", timeout=12)
        self.assertEqual(processor.json_answer, {})
        self.assertEqual(processor.json_answer, {})
        post.assert_called_once()
        self.assertEqual(post.call_args.args[0], "http://example.test/model")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "test-model")
        self.assertEqual(post.call_args.kwargs["timeout"], 12)

    @patch("src.processing_instruction.requests.post")
    def test_missing_server_content_has_clear_error(self, post):
        post.return_value.json.return_value = {"error": "missing model"}
        with self.assertRaisesRegex(ValueError, "нет текста модели"):
            ProcessingAnswer(instruction_text="Document")

    @patch("src.processing_instruction.requests.post")
    def test_blank_text_is_rejected_without_mock(self, post):
        with self.assertRaisesRegex(ValueError, "Текст инструкции пуст"):
            ProcessingAnswer(instruction_text=" ")
        post.assert_not_called()
