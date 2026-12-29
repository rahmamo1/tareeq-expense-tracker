
import pytest
from decimal import Decimal

from src.schemas import ExpenseItem, SourceType
from src.database import (
    init_db,
    save_expenses,
    get_all_expenses,
)


@pytest.fixture
def test_db(tmp_path):
    """
    Create a temporary database for each test.
    """

    db_path = tmp_path / "test_expenses.db"
    init_db(db_path)

    return db_path


def test_database_initialization(test_db):
    assert test_db.exists()


def test_save_and_retrieve_expense(test_db):

    expenses = [
        ExpenseItem(
            amount=Decimal("150.50"),
            currency="EGP",
            category="Fuel",
            description="Gasoline",
            merchant="TotalEnergies",
        )
    ]

    saved_ids = save_expenses(
        expenses=expenses,
        technician_name="Ahmed",
        source_type=SourceType.TEXT,
        db_path=test_db,
    )

    assert len(saved_ids) == 1

    retrieved = get_all_expenses(db_path=test_db)

    assert len(retrieved) == 1
    assert retrieved[0].id == saved_ids[0]
    assert retrieved[0].technician_name == "Ahmed"
    assert retrieved[0].amount == Decimal("150.50")
    assert retrieved[0].category.value == "Fuel"
    assert retrieved[0].description == "Gasoline"
    assert retrieved[0].source_type == SourceType.TEXT


def test_save_multiple_expenses(test_db):

    expenses = [
        ExpenseItem(
            amount=100,
            category="Fuel",
            description="Gasoline",
        ),
        ExpenseItem(
            amount=50,
            category="Parking",
            description="Parking fee",
        ),
    ]

    saved_ids = save_expenses(
        expenses=expenses,
        db_path=test_db,
    )

    retrieved = get_all_expenses(db_path=test_db)

    assert len(saved_ids) == 2
    assert len(retrieved) == 2


def test_filter_expenses_by_technician(test_db):

    expenses = [
        ExpenseItem(
            amount=100,
            category="Fuel",
            description="Gasoline",
        )
    ]

    save_expenses(
        expenses=expenses,
        technician_name="Ahmed",
        db_path=test_db,
    )

    save_expenses(
        expenses=expenses,
        technician_name="Mohamed",
        db_path=test_db,
    )

    ahmed_expenses = get_all_expenses(
        technician_name="Ahmed",
        db_path=test_db,
    )

    assert len(ahmed_expenses) == 1
    assert ahmed_expenses[0].technician_name == "Ahmed"


def test_cannot_save_expense_without_confirmed_amount(test_db):

    expenses = [
        ExpenseItem(
            amount=None,
            category="Fuel",
            description="Gasoline",
            amount_issue="missing",
        )
    ]

    with pytest.raises(ValueError):
        save_expenses(
            expenses=expenses,
            db_path=test_db,
        )

    assert get_all_expenses(db_path=test_db) == []


def test_cannot_save_empty_list(test_db):

    with pytest.raises(ValueError):
        save_expenses(
            expenses=[],
            db_path=test_db,
        )
