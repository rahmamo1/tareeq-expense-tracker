from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest

from src import ai_service
from src.schemas import ExpenseCategory, ExpenseExtractionResult


def _mock_client_with_response(response_text: str | None):
    mock_response = MagicMock()
    mock_response.text = response_text

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response
    mock_client.__enter__.return_value = mock_client
    mock_client.__exit__.return_value = None
    return mock_client


def test_extract_expenses_empty_input_raises_value_error():
    with pytest.raises(ValueError, match="Please provide a text message or a receipt image."):
        ai_service.extract_expenses(message="   ", image_bytes=None)


def test_extract_expenses_empty_image_raises_value_error():
    with pytest.raises(ValueError, match="empty"):
        ai_service.extract_expenses(
            message="",
            image_bytes=b"",
            image_mime_type="image/jpeg",
        )


def test_extract_expenses_unsupported_mime_type_raises_value_error():
    with pytest.raises(ValueError, match="Unsupported image type"):
        ai_service.extract_expenses(
            message="",
            image_bytes=b"fake-image-bytes",
            image_mime_type="application/pdf",
        )


def test_extract_expenses_missing_api_key_raises_ai_service_error(monkeypatch):
    monkeypatch.setattr(ai_service, "GENAI_API_KEY", None)

    with pytest.raises(ai_service.AIServiceError, match="GENAI_API_KEY"):
        ai_service.extract_expenses(message="دفعت 250 جنيه بنزين")


def test_extract_expenses_success_text(monkeypatch):
    monkeypatch.setattr(ai_service, "GENAI_API_KEY", "test-key")
    monkeypatch.setattr(ai_service, "GENAI_MODEL", "gemini-2.5-flash")

    sample_json = """
    {
        "expenses": [
            {
                "amount": 250,
                "currency": "EGP",
                "category": "Fuel",
                "description": "بنزين للسيارة",
                "expense_date": "2026-12-29",
                "merchant": null,
                "amount_issue": null
            }
        ],
        "needs_clarification": false,
        "clarification_question": null
    }
    """

    mock_client = _mock_client_with_response(sample_json)

    with patch.object(ai_service.genai, "Client", return_value=mock_client):
        result = ai_service.extract_expenses(
            message="انا دفعت 250 جنيه في البنزين النهارده"
        )

    assert isinstance(result, ExpenseExtractionResult)
    assert result.needs_clarification is False
    assert len(result.expenses) == 1
    assert result.expenses[0].amount == Decimal("250")
    assert result.expenses[0].category == ExpenseCategory.FUEL


def test_extract_expenses_empty_response_raises_ai_service_error(monkeypatch):
    monkeypatch.setattr(ai_service, "GENAI_API_KEY", "test-key")
    mock_client = _mock_client_with_response("")

    with patch.object(ai_service.genai, "Client", return_value=mock_client):
        with pytest.raises(ai_service.AIServiceError, match="empty response"):
            ai_service.extract_expenses(message="دفعت 100 جنيه ركنة")


def test_extract_expenses_invalid_json_raises_ai_service_error(monkeypatch):
    monkeypatch.setattr(ai_service, "GENAI_API_KEY", "test-key")
    mock_client = _mock_client_with_response('{"invalid": true}')

    with patch.object(ai_service.genai, "Client", return_value=mock_client):
        with pytest.raises(ai_service.AIServiceError, match="failed validation"):
            ai_service.extract_expenses(message="دفعت 100 جنيه ركنة")