from enum import Enum
from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator

class ExpenseCategory(str, Enum):
    FUEL = "Fuel"
    PARKING = "Parking"
    SPARE_PARTS = "Spare Parts"
    MEALS = "Meals"
    OTHER = "Other"

class SourceType(str, Enum):
    TEXT = "Text"
    IMAGE = "Image"

class AmountIssue(str, Enum):
    MISSING = "missing"
    UNCLEAR = "unclear"
    CONFLICTING = "conflicting"


class ExpenseItem(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    amount: Decimal | None = Field(default=None, gt=0, description="The confirmed total amount paid. Null if missing or unclear.")
    currency: str = Field(default="EGP", pattern=r"^[A-Z]{3}$", description="Three-letter currency code.")
    category: ExpenseCategory = Field(description="The category of the expense.")
    description: str = Field(min_length=2, description="A brief description of the expense.")
    expense_date: date | None = Field(default=None, description="The date of the expense, if available.")
    merchant: str | None = Field(default=None, description="The merchant or shop name, if available.")
    amount_issue: AmountIssue | None = Field(default=None, description="Why the amount cannot be confirmed.")

    @model_validator(mode="after")
    def validate_amount(self):
        if self.amount is None and self.amount_issue is None:
            raise ValueError("An unclear amount must have an amount_issue.")
        
        if self.amount is not None and self.amount_issue is not None:
            raise ValueError("A confirmed amount cannot have an amount_issue.")

        return self



class ExpenseExtractionResult(BaseModel):
    expenses: list[ExpenseItem] = Field(default_factory=list, description="All expenses found in the user message or receipt.")
    needs_clarification: bool = Field(description="Whether the user must clarify information.")
    clarification_question: str | None = Field(default=None, description="A clear question asking the user for missing information.")

    @model_validator(mode="after")
    def validate_extraction(self):
        has_unclear_amount = any(
            expense.amount is None
            for expense in self.expenses
        )

        if has_unclear_amount and not self.needs_clarification:
            raise ValueError("Unconfirmed amounts require clarification.")
        
        if self.needs_clarification:
            if not self.clarification_question:
                raise ValueError("A clarification question is required.")

        else:
            if not self.expenses:
                raise ValueError("At least one expense is required.")
            if self.clarification_question is not None:
                raise ValueError("No clarification question is needed.")

        return self


class ExpenseRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: int = Field(gt=0)
    technician_name: str | None = None
    amount: Decimal = Field(gt=0, description="Confirmed expense amount.")
    currency: str = Field(default="EGP", pattern=r"^[A-Z]{3}$")
    category: ExpenseCategory
    description: str = Field(min_length=2)
    expense_date: date | None = None
    merchant: str | None = None
    source_type: SourceType
    created_at: datetime








