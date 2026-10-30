"""The numbers from REQUIREMENTS.md, typed in by hand.

They are deliberately NOT imported from the `library` package. If the data
generator and the tests took these values from the code under test, a bug in
the code (for example MAX_FEE = 60) would change the expected values too, and
no test would notice. This was measured with tools/mutation_check.py: see
docs/evaluation.md, "shared oracle" problem.
"""

MIN_YEAR = 1450                              # R1.4
MAX_TITLE_LENGTH = 200                       # R1.2
MIN_COPIES, MAX_COPIES = 1, 20               # R1.5
MIN_NAME_LENGTH, MAX_NAME_LENGTH = 2, 100    # R2.1
MAX_LOANS = {"student": 3, "staff": 10}      # R3
LOAN_DAYS = {"student": 14, "staff": 28}     # R4
FEE_PER_DAY, MAX_FEE = 2, 50                 # R6


def expected_fee(days_late: int) -> int:
    """R6 written again from the requirement text (not from library/rules.py)."""
    return min(max(0, days_late) * FEE_PER_DAY, MAX_FEE)
