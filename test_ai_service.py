
import unittest
from unittest.mock import patch, MagicMock

import httpx
from openai import RateLimitError,APIStatusError,AuthenticationError

from ai_service import generate_response


class TestAIRetry(unittest.TestCase):

    @patch("ai_service.time.sleep")
    @patch("ai_service.client.chat.completions.create")
    def test_retry_after_rate_limit(self, mock_create, mock_sleep):

        request = httpx.Request(
            "POST",
            "https://openrouter.ai/api/v1/chat/completions"
        )

        http_response = httpx.Response(
            429,
            headers={"Retry-After": "1"},
            request=request
        )

        rate_limit_error = RateLimitError(
            "Rate limit exceeded",
            response=http_response,
            body={"error": {"message": "Rate limit exceeded"}}
        )

        successful_response = MagicMock()
        successful_response.id = "test-request-123"
        successful_response.model = "test-model"
        successful_response.usage = None
        successful_response.choices = [
            MagicMock(
                finish_reason="stop",
                message=MagicMock(content='{"category":"billing"}')
            )
        ]

        mock_create.side_effect = [
            rate_limit_error,
            successful_response
        ]

        response, latency = generate_response(
            "I was charged twice."
        )

        self.assertEqual(response.id, "test-request-123")
        self.assertEqual(mock_create.call_count, 2)
        mock_sleep.assert_called_once_with(1.0)

    @patch("ai_service.time.sleep")
    @patch("ai_service.client.chat.completions.create")
    def test_retry_after_server_error(self, mock_create, mock_sleep):

        request = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
        http_response = httpx.Response(503, request=request)

        server_error = APIStatusError(
            "Service unavailable",
            response=http_response,
            body={"error": {"message": "Service unavailable"}}
        )

        successful_response = MagicMock()
        successful_response.id = "test-503"
        successful_response.model = "test-model"
        successful_response.usage = None
        successful_response.choices = [
            MagicMock(
                finish_reason="stop",
                message=MagicMock(content='{"category":"billing"}')
            )
        ]

        mock_create.side_effect = [server_error, successful_response]

        response, latency = generate_response("Test ticket")

        self.assertEqual(response.id, "test-503")
        self.assertEqual(mock_create.call_count, 2)
        mock_sleep.assert_called_once()


    @patch("ai_service.time.sleep")
    @patch("ai_service.client.chat.completions.create")
    def test_max_retries_exhausted(self, mock_create, mock_sleep):

        request = httpx.Request(
            "POST",
            "https://openrouter.ai/api/v1/chat/completions"
        )

        http_response = httpx.Response(503, request=request)

        server_error = APIStatusError(
            "Service unavailable",
            response=http_response,
            body={"error": {"message": "Service unavailable"}}
        )

        mock_create.side_effect = server_error

        with self.assertRaises(APIStatusError):
            generate_response("Test ticket")

        self.assertEqual(mock_create.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 2)


    @patch("ai_service.client.chat.completions.create")
    def test_authentication_error_no_retry(self, mock_create):

        request = httpx.Request(
            "POST",
            "https://openrouter.ai/api/v1/chat/completions"
        )

        http_response = httpx.Response(401, request=request)

        auth_error = AuthenticationError(
            "Invalid API key",
            response=http_response,
            body={"error": {"message": "Invalid API key"}}
        )

        mock_create.side_effect = auth_error

        with self.assertRaises(AuthenticationError):
            generate_response("Test ticket")

        self.assertEqual(mock_create.call_count, 1)

if __name__ == "__main__":
    unittest.main()
