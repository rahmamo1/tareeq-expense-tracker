import pytest
from pydantic import ValidationError

from src.schemas import (
    ExpenseItem,
    ExpenseExtractionResult,
)

from src.expense_service import (
    validate_extraction,
    ClarificationRequired,
    ExpenseValidationError,
    build_clarification_context,
)


def test_valid_expenses():

    result = ExpenseExtractionResult(
        expenses=[
            ExpenseItem(
                amount=100,
                category="Fuel",
                description="Gasoline"
            ),
            ExpenseItem(
                amount=50,
                category="Parking",
                description="Parking fee"
            )
        ],
        needs_clarification=False,
        clarification_question=None
    )

    expenses = validate_extraction(result)

    assert len(expenses) == 2
    assert expenses[0].amount == 100
    assert expenses[1].amount == 50


def test_missing_amount_requires_clarification():

    result = ExpenseExtractionResult(
        expenses=[
            ExpenseItem(
                amount=None,
                category="Fuel",
                description="Gasoline",
                amount_issue="missing"
            )
        ],
        needs_clarification=True,
        clarification_question="What was the amount?"
    )

    with pytest.raises(ClarificationRequired):
        validate_extraction(result)


def test_empty_expenses_are_rejected():

    result = ExpenseExtractionResult(
        expenses=[],
        needs_clarification=True,
        clarification_question="Please describe your expense."
    )

    with pytest.raises(ClarificationRequired):
        validate_extraction(result)


def test_clarification_context():

    context = build_clarification_context(
        original_message="100 EGP fuel",
        clarification_question="How much was parking?",
        user_reply="50 EGP"
    )

    assert "100 EGP fuel" in context
    assert "50 EGP" in context
    assert "How much was parking?" in context


def test_empty_clarification_reply():

    with pytest.raises(ValueError):
        build_clarification_context(
            original_message="100 EGP fuel",
            clarification_question="How much was parking?",
            user_reply="   "
        )

def test_zero_amount_is_rejected():

    with pytest.raises(ValidationError):
        ExpenseItem(
            amount=0,
            category="Fuel",
            description="Gasoline"
        )