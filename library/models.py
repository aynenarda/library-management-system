"""Data classes for books, members and loans.

The Loan class is a small state machine (requirement R7):

    ACTIVE --return--> RETURNED
    ACTIVE --renew (once)--> ACTIVE  (due date moves forward)
    ACTIVE --time passes due date--> OVERDUE
    OVERDUE --return (fee is charged)--> RETURNED
    RETURNED is final: no return, no renew.
    OVERDUE cannot be renewed.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta

from library.errors import BusinessRuleError, ValidationError
from library.rules import LOAN_DAYS, late_fee

ACTIVE = "ACTIVE"
OVERDUE = "OVERDUE"
RETURNED = "RETURNED"
MAX_RENEWALS = 1  # R7.3


@dataclass
class Book:
    isbn: str
    title: str
    author: str
    year: int
    copies_total: int
    copies_available: int

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class Member:
    member_id: str
    name: str
    email: str
    member_type: str = "student"
    active: bool = True

    def to_dict(self) -> dict:
        return dict(self.__dict__)


@dataclass
class Loan:
    loan_id: str
    member_id: str
    isbn: str
    member_type: str
    borrow_date: date
    due_date: date
    return_date: date | None = None
    renewals: int = 0
    fee: int = field(default=0)

    def status(self, today: date) -> str:
        """The current state. OVERDUE is not stored; it follows from the date."""
        if self.return_date is not None:
            return RETURNED
        if today > self.due_date:
            return OVERDUE
        return ACTIVE

    def mark_returned(self, today: date) -> int:
        """Transition ACTIVE/OVERDUE -> RETURNED. Returns the late fee (R6, R7.2)."""
        if self.status(today) == RETURNED:
            raise BusinessRuleError("ALREADY_RETURNED", "This loan is already returned")
        if today < self.borrow_date:
            raise ValidationError("INVALID_DATE", "Return date is before the borrow date")
        days_late = max(0, (today - self.due_date).days)
        self.fee = late_fee(days_late)
        self.return_date = today
        return self.fee

    def renew(self, today: date) -> date:
        """Transition ACTIVE -> ACTIVE with a later due date (R7.3)."""
        state = self.status(today)
        if state == RETURNED:
            raise BusinessRuleError("ALREADY_RETURNED", "A returned loan cannot be renewed")
        if state == OVERDUE:
            raise BusinessRuleError("LOAN_OVERDUE", "An overdue loan cannot be renewed")
        if self.renewals >= MAX_RENEWALS:
            raise BusinessRuleError("RENEWAL_LIMIT", "A loan can be renewed only once")
        self.renewals += 1
        self.due_date = self.due_date + timedelta(days=LOAN_DAYS[self.member_type])
        return self.due_date

    def to_dict(self, today: date | None = None) -> dict:
        data = dict(self.__dict__)
        for key in ("borrow_date", "due_date", "return_date"):
            data[key] = data[key].isoformat() if data[key] else None
        data["status"] = self.status(today or date.today())
        return data
