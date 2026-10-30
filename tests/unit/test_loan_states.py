"""Unit tests for the loan life cycle (R7). Technique: state transition testing.

    ACTIVE --return--> RETURNED          ACTIVE --renew (once)--> ACTIVE
    ACTIVE --date > due--> OVERDUE       OVERDUE --return + fee--> RETURNED
Invalid: RETURNED->return, RETURNED->renew, OVERDUE->renew, second renew.
"""

from datetime import date, timedelta

import pytest

from library.errors import BusinessRuleError, ValidationError
from library.models import ACTIVE, OVERDUE, RETURNED, Loan

pytestmark = pytest.mark.unit

BORROW = date(2026, 6, 1)
DUE = BORROW + timedelta(days=14)


@pytest.fixture
def loan():
    return Loan("L00001", "M0001", "9780132350884", "student", BORROW, DUE)


# ----- valid transitions -----
def test_new_loan_is_active(loan):
    assert loan.status(BORROW) == ACTIVE


def test_active_until_due_date_then_overdue(loan):
    # boundary of the time-based transition: due date itself is still ACTIVE
    assert loan.status(DUE) == ACTIVE
    assert loan.status(DUE + timedelta(days=1)) == OVERDUE


def test_active_to_returned_on_time_without_fee(loan):
    assert loan.mark_returned(DUE) == 0
    assert loan.status(DUE) == RETURNED


def test_overdue_to_returned_with_fee(loan):
    late_day = DUE + timedelta(days=3)
    assert loan.status(late_day) == OVERDUE
    assert loan.mark_returned(late_day) == 6
    assert loan.status(late_day) == RETURNED


def test_active_renew_stays_active_with_later_due_date(loan):
    new_due = loan.renew(BORROW + timedelta(days=5))
    assert new_due == DUE + timedelta(days=14)
    assert loan.status(DUE + timedelta(days=1)) == ACTIVE


# ----- invalid transitions -----
def test_returned_loan_cannot_be_returned_again(loan):
    loan.mark_returned(DUE)
    with pytest.raises(BusinessRuleError) as error:
        loan.mark_returned(DUE)
    assert error.value.code == "ALREADY_RETURNED"


def test_returned_loan_cannot_be_renewed(loan):
    loan.mark_returned(BORROW)
    with pytest.raises(BusinessRuleError) as error:
        loan.renew(BORROW)
    assert error.value.code == "ALREADY_RETURNED"


def test_overdue_loan_cannot_be_renewed(loan):
    with pytest.raises(BusinessRuleError) as error:
        loan.renew(DUE + timedelta(days=1))
    assert error.value.code == "LOAN_OVERDUE"


def test_second_renewal_is_rejected(loan):
    loan.renew(BORROW)
    with pytest.raises(BusinessRuleError) as error:
        loan.renew(BORROW)
    assert error.value.code == "RENEWAL_LIMIT"


def test_return_before_borrow_date_is_rejected(loan):
    with pytest.raises(ValidationError):
        loan.mark_returned(BORROW - timedelta(days=1))
    assert loan.status(BORROW) == ACTIVE  # state did not change
