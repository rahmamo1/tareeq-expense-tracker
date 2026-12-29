
from src.ai_service import is_retryable_error


class MockAPIError(Exception):

    def __init__(self, code):
        super().__init__("Mock API error")
        self.code = code


def test_rate_limit_error_is_retryable():

    error = MockAPIError(429)

    assert is_retryable_error(error) is True


def test_server_error_is_retryable():

    error = MockAPIError(503)

    assert is_retryable_error(error) is True


def test_bad_request_is_not_retryable():

    error = MockAPIError(400)

    assert is_retryable_error(error) is False


def test_authentication_error_is_not_retryable():

    error = MockAPIError(401)

    assert is_retryable_error(error) is False


def test_timeout_is_retryable():

    error = TimeoutError("Request timed out")

    assert is_retryable_error(error) is True


def test_connection_error_is_retryable():

    error = ConnectionError("Network unavailable")

    assert is_retryable_error(error) is True


def test_unknown_error_is_not_retryable():

    error = ValueError("Invalid input")

    assert is_retryable_error(error) is False
