"""Library business rules as small pure functions (requirements R3 to R6).

Pure functions (no database, no clock) are the easiest code to unit test.
"""

MAX_LOANS = {"student": 3, "staff": 10}   # R3: active loans a member may hold
LOAN_DAYS = {"student": 14, "staff": 28}  # R4: loan period in days
FEE_PER_DAY = 2                           # R6: TL per day late
MAX_FEE = 50                              # R6: the fee never exceeds 50 TL


def late_fee(days_late: int) -> int:
    """R6: 2 TL for every day late, at most 50 TL. On time (0 days) costs nothing."""
    if days_late < 0:
        raise ValueError("days_late cannot be negative")
    return min(days_late * FEE_PER_DAY, MAX_FEE)


def borrow_decision(member_active: bool, has_overdue: bool,
                    under_limit: bool, copy_available: bool) -> str:
    """R5: decision table for 'may this member borrow this book now?'.

    The conditions are checked in a fixed order, so the first failing
    condition decides the reason that is returned:

        Rule               1     2     3     4     5
        member active      N     Y     Y     Y     Y
        has overdue loan   -     Y     N     N     N
        under loan limit   -     -     N     Y     Y
        copy available     -     -     -     N     Y
        -----------------------------------------------
        result          INACTIVE OVERDUE LIMIT UNAVAIL OK
    ('-' means "does not matter")
    """
    if not member_active:
        return "MEMBER_INACTIVE"
    if has_overdue:
        return "HAS_OVERDUE"
    if not under_limit:
        return "LIMIT_REACHED"
    if not copy_available:
        return "NOT_AVAILABLE"
    return "OK"
