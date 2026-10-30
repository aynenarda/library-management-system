"""Unit tests for business rules.
R6 late fee: boundary value analysis.  R5 borrow permission: decision table."""

from itertools import product

import pytest

from library.rules import borrow_decision, late_fee

pytestmark = pytest.mark.unit


# R6: 2 TL per day late, at most 50 TL.
# Partitions: on time (0) | charged per day (1..24) | capped (25 and more)
@pytest.mark.parametrize("days_late, expected_fee", [
    (0, 0),     # on time - boundary
    (1, 2),     # first late day - boundary
    (2, 4),
    (24, 48),   # last day below the cap
    (25, 50),   # exactly the cap
    (26, 50),   # first day after the cap
    (365, 50),  # far in the capped partition
])
def test_late_fee_boundaries(days_late, expected_fee):
    assert late_fee(days_late) == expected_fee


def test_late_fee_negative_days_is_an_error():
    with pytest.raises(ValueError):
        late_fee(-1)


# R5: decision table (Y = True, N = False, None = "does not matter")
DECISION_TABLE = [
    # rule, active, overdue, under_limit, available, expected
    ("R1", False, None, None, None, "MEMBER_INACTIVE"),
    ("R2", True, True, None, None, "HAS_OVERDUE"),
    ("R3", True, False, False, None, "LIMIT_REACHED"),
    ("R4", True, False, True, False, "NOT_AVAILABLE"),
    ("R5", True, False, True, True, "OK"),
]


@pytest.mark.parametrize("rule, active, overdue, under_limit, available, expected",
                         DECISION_TABLE, ids=[r[0] for r in DECISION_TABLE])
def test_borrow_decision_table(rule, active, overdue, under_limit, available, expected):
    # "does not matter" cells are filled with True here; the next test checks both values
    args = [True if value is None else value for value in (active, overdue, under_limit, available)]
    assert borrow_decision(*args) == expected


def test_decision_table_is_complete_for_all_16_combinations():
    """Expand every '-' cell to both Y and N: each of the 2^4 = 16 combinations
    must match exactly one rule, and the function must return that rule's result."""
    for combo in product([True, False], repeat=4):
        matching = [row for row in DECISION_TABLE
                    if all(cell is None or cell == value for cell, value in zip(row[1:5], combo))]
        assert len(matching) == 1, f"{combo} matches {len(matching)} rules"
        assert borrow_decision(*combo) == matching[0][5]
