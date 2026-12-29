from decimal import Decimal

from src.schemas import (
    ExpenseItem,
    ExpenseExtractionResult,
)

class ExpenseValidationError(Exception):
    """Raised when extracted expenses cannot be accepted."""


class ClarificationRequired(Exception):
    """Raised when user input is needed before saving expenses."""

def validate_extraction(result: ExpenseExtractionResult):
    """
    Validate extracted expenses before allowing them
    to proceed to the database layer.
    """

    # 1. Check if clarification is required
    if result.needs_clarification:
        raise ClarificationRequired(result.clarification_question or "Please clarify the expense details.")

    # 2. Check if expenses exist
    if not result.expenses:
        raise ExpenseValidationError("No expenses were found in the submission.")

    # 3. Validate every expense
    for index, expense in enumerate(result.expenses):
        if expense.amount is None:
            raise ClarificationRequired(f"Expense {index} has no confirmed amount.")
        if expense.amount <= Decimal("0"):
            raise ExpenseValidationError(f"Expense {index} must have an amount greater than zero.")
        if not expense.description.strip() or len(expense.description.strip()) < 2:
            raise ExpenseValidationError(f"Expense {index} has an empty description.")

    # 4. Return expenses only if ALL are valid
    return result.expenses


def build_clarification_context(original_message: str,
                                clarification_question: str,
                                user_reply: str,
                                ) -> str:
        """
        Combine the original submission with the user's
        clarification so the AI can analyze them together.
        """

        if not user_reply or not user_reply.strip():
            raise ValueError( "The clarification reply cannot be empty.")

        return f"""
    Original technician submission:
    {original_message}

    Clarification question asked:
    {clarification_question}

    Technician's clarification reply:
    {user_reply.strip()}

    Re-analyze the original submission using the clarification.
    Do not invent any missing information.
    Return all expenses from the original submission.
    """