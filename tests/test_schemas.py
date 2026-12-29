from datetime import date, datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from src.schemas import (
    AmountIssue,
    ExpenseCategory,
    ExpenseExtractionResult,
    ExpenseItem,
    ExpenseRecord,
    SourceType,
)


def test_valid_confirmed_expense_item():
    item = ExpenseItem(
        amount=Decimal("250.50"),
        currency="EGP",
        category=ExpenseCategory.FUEL,
        description="Fuel refill for field van",
        expense_date=date(2026, 12, 29),
        merchant="TotalEnergies",
    )

    assert item.amount == Decimal("250.50")
    assert item.currency == "EGP"
    assert item.category == ExpenseCategory.FUEL
    assert item.amount_issue is None


def test_valid_unclear_expense_item_with_issue():
    item = ExpenseItem(
        amount=None,
        currency="EGP",
        category=ExpenseCategory.PARKING,
        description="Parking fee",
        amount_issue=AmountIssue.MISSING,
    )

    assert item.amount is None
    assert item.amount_issue == AmountIssue.MISSING


def test_expense_item_missing_amount_without_issue_fails():
    with pytest.raises(ValidationError):
        ExpenseItem(
            amount=None,
            category=ExpenseCategory.MEALS,
            description="Lunch during site visit",
        )


def test_expense_item_confirmed_amount_with_issue_fails():
    with pytest.raises(ValidationError):
        ExpenseItem(
            amount=Decimal("100"),
            category=ExpenseCategory.MEALS,
            description="Lunch during site visit",
            amount_issue=AmountIssue.UNCLEAR,
        )


def test_expense_item_invalid_currency_fails():
    with pytest.raises(ValidationError):
        ExpenseItem(
            amount=Decimal("150"),
            currency="egp",  # must be 3 uppercase letters
            category=ExpenseCategory.OTHER,
            description="Misc expense",
        )


def test_extraction_result_valid_confirmed():
    result = ExpenseExtractionResult(
        expenses=[
            ExpenseItem(
                amount=Decimal("250"),
                category=ExpenseCategory.FUEL,
                description="Fuel payment",
            )
        ],
        needs_clarification=False,
        clarification_question=None,
    )

    assert len(result.expenses) == 1
    assert result.needs_clarification is False


def test_extraction_result_unclear_amount_requires_clarification():
    with pytest.raises(ValidationError):
        ExpenseExtractionResult(
            expenses=[
                ExpenseItem(
                    amount=None,
                    category=ExpenseCategory.FUEL,
                    description="Fuel payment",
                    amount_issue=AmountIssue.MISSING,
                )
            ],
            needs_clarification=False,
            clarification_question=None,
        )


def test_extraction_result_needs_clarification_requires_question():
    with pytest.raises(ValidationError):
        ExpenseExtractionResult(
            expenses=[
                ExpenseItem(
                    amount=None,
                    category=ExpenseCategory.FUEL,
                    description="Fuel payment",
                    amount_issue=AmountIssue.MISSING,
                )
            ],
            needs_clarification=True,
            clarification_question=None,
        )


def test_extraction_result_no_clarification_requires_expenses():
    with pytest.raises(ValidationError):
        ExpenseExtractionResult(
            expenses=[],
            needs_clarification=False,
            clarification_question=None,
        )


def test_extraction_result_no_clarification_forbids_question():
    with pytest.raises(ValidationError):
        ExpenseExtractionResult(
            expenses=[
                ExpenseItem(
                    amount=Decimal("80"),
                    category=ExpenseCategory.PARKING,
                    description="Garage parking",
                )
            ],
            needs_clarification=False,
            clarification_question="How much did you pay?",
        )


def test_expense_record_valid():
    record = ExpenseRecord(
        id=1,
        technician_name="Rahma",
        amount=Decimal("250.00"),
        currency="EGP",
        category=ExpenseCategory.FUEL,
        description="Fuel refill",
        expense_date=date(2026, 12, 29),
        merchant="ChillOut",
        source_type=SourceType.TEXT,
        created_at=datetime(2026, 12, 29, 22, 0, 0),
    )

    assert record.id == 1
    assert record.source_type == SourceType.TEXT


def test_expense_record_rejects_non_positive_amount():
    with pytest.raises(ValidationError):
        ExpenseRecord(
            id=1,
            amount=Decimal("0"),
            category=ExpenseCategory.FUEL,
            description="Fuel refill",
            source_type=SourceType.TEXT,
            created_at=datetime(2026, 12, 29, 22, 0, 0),
        )


def test_expense_record_forbids_extra_fields():
    with pytest.raises(ValidationError):
        ExpenseRecord(
            id=1,
            amount=Decimal("100"),
            category=ExpenseCategory.FUEL,
            description="Fuel refill",
            source_type=SourceType.TEXT,
            created_at=datetime(2026, 12, 29, 22, 0, 0),
            unexpected_field="nope",
        )