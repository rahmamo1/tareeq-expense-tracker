
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal

from src.schemas import (
    ExpenseItem,
    ExpenseRecord,
    SourceType,
)


# Database location
DATABASE_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "expenses.db"
)


class DatabaseError(Exception):
    """Raised when a database operation fails."""


def get_connection(db_path: Path = DATABASE_PATH):
    """
    Create and return a SQLite database connection.
    """

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row

    return connection


def init_db(db_path: Path = DATABASE_PATH):
    """
    Create the expenses table if it does not exist.
    """

    connection = get_connection(db_path)

    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    technician_name TEXT,
                    amount TEXT NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'EGP',
                    category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    expense_date TEXT,
                    merchant TEXT,
                    source_type TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    except sqlite3.Error as e:
        raise DatabaseError(f"Failed to initialize database: {e}") from e

    finally:
        connection.close()


def save_expenses(
    expenses: list[ExpenseItem],
    technician_name: str | None = None,
    source_type: SourceType = SourceType.TEXT,
    db_path: Path = DATABASE_PATH,
) -> list[int]:
    """
    Save all confirmed expenses in one transaction.

    Returns the IDs of the saved records.
    """

    if not expenses:
        raise ValueError("There are no expenses to save.")

    # Validate all expenses before opening the transaction.
    for expense in expenses:
        if expense.amount is None:
            raise ValueError("Cannot save an expense without a confirmed amount.")

        if expense.amount <= Decimal("0"):
            raise ValueError("Expense amount must be greater than zero.")

    init_db(db_path)

    connection = get_connection(db_path)
    saved_ids = []

    try:
        with connection:
            for expense in expenses:

                created_at = datetime.now(timezone.utc).isoformat()

                cursor = connection.execute(
                    """
                    INSERT INTO expenses (
                        technician_name,
                        amount,
                        currency,
                        category,
                        description,
                        expense_date,
                        merchant,
                        source_type,
                        created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        technician_name,
                        str(expense.amount),
                        expense.currency,
                        expense.category.value,
                        expense.description,
                        (
                            expense.expense_date.isoformat()
                            if expense.expense_date
                            else None
                        ),
                        expense.merchant,
                        source_type.value,
                        created_at,
                    ),
                )

                saved_ids.append(cursor.lastrowid)

        return saved_ids

    except sqlite3.Error as e:
        raise DatabaseError(f"Failed to save expenses: {e}") from e

    finally:
        connection.close()


def get_all_expenses(
    technician_name: str | None = None,
    db_path: Path = DATABASE_PATH,
) -> list[ExpenseRecord]:
    """
    Retrieve saved expenses from the database.

    If technician_name is provided, return only
    that technician's expenses.
    """

    init_db(db_path)

    connection = get_connection(db_path)

    try:
        if technician_name:
            rows = connection.execute(
                """
                SELECT * FROM expenses
                WHERE technician_name = ?
                ORDER BY id DESC
                """,
                (technician_name,),
            ).fetchall()

        else:
            rows = connection.execute(
                """
                SELECT * FROM expenses
                ORDER BY id DESC
                """
            ).fetchall()

        return [
            ExpenseRecord.model_validate(dict(row))
            for row in rows
        ]

    except (sqlite3.Error, ValueError) as e:
        raise DatabaseError(f"Failed to retrieve expenses: {e}") from e

    finally:
        connection.close()
