"""System-level tests driven by synthetic data: load hundreds of generated
records into the system and check rules that must ALWAYS hold (invariants).
Expected values come from datagen/spec.py (the requirements), not from the code."""

from datetime import date

import pytest

from datagen.generator import generate_dataset
from datagen.loader import load_dataset
from datagen.quality import search_case_mismatches
from datagen.spec import LOAN_DAYS, MAX_FEE, MAX_LOANS, expected_fee

pytestmark = pytest.mark.data

SEEDS = [1, 2, 3, 42]


@pytest.fixture(scope="module", params=SEEDS, ids=lambda s: f"seed{s}")
def replay(request):
    data = generate_dataset(seed=request.param)
    service, rejected = load_dataset(data)
    return data, service, rejected


def test_copies_stay_between_zero_and_total(replay):
    _data, service, _rejected = replay
    for book in service.books.values():
        assert 0 <= book.copies_available <= book.copies_total


def test_no_member_exceeds_the_loan_limit(replay):  # R3
    _data, service, _rejected = replay
    for member in service.members.values():
        assert len(service.open_loans_of(member.member_id)) <= MAX_LOANS[member.member_type]


def test_due_dates_and_fees_follow_the_rules(replay):  # R4, R6
    _data, service, _rejected = replay
    for loan in service.loans.values():
        assert (loan.due_date - loan.borrow_date).days == LOAN_DAYS[loan.member_type]
        if loan.return_date:
            expected = expected_fee((loan.return_date - loan.due_date).days)
            assert loan.fee == expected <= MAX_FEE


def test_open_loans_match_borrowed_copies(replay):
    _data, service, _rejected = replay
    for book in service.books.values():
        open_loans = [l for l in service.loans.values() if l.isbn == book.isbn and l.return_date is None]
        assert book.copies_total - book.copies_available == len(open_loans)


def test_search_finds_every_book_in_upper_and_lower_case(replay):  # R8, metamorphic relation
    data, _service, _rejected = replay
    assert search_case_mismatches(data) == []


def test_generated_history_ends_before_today(replay):
    data, service, _rejected = replay
    today = date.fromisoformat(data["today"])
    assert all(loan.borrow_date < today for loan in service.loans.values())
