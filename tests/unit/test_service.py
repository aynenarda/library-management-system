"""Unit tests for LibraryService (R2.4, R3, R4, R5, R8)."""

from datetime import timedelta

import pytest

from library.errors import BusinessRuleError, NotFoundError
from tests.conftest import CLEAN_CODE, CURRENT_YEAR, DESIGN_PATTERNS, STAFF, STUDENT, STUDENT_2, TODAY

pytestmark = pytest.mark.unit

ALL_ISBNS = ["9780132350884", "9780201633610", "9780262033848", "9789750719387", "9780131103627"]


def test_borrow_and_return_update_available_copies(service):
    loan = service.borrow(STUDENT, CLEAN_CODE, TODAY)
    assert service.get_book(CLEAN_CODE).copies_available == 1
    service.return_book(loan.loan_id, TODAY)
    assert service.get_book(CLEAN_CODE).copies_available == 2


@pytest.mark.parametrize("member_id, days", [(STUDENT, 14), (STAFF, 28)])
def test_loan_period_depends_on_member_type(service, member_id, days):  # R4
    loan = service.borrow(member_id, CLEAN_CODE, TODAY)
    assert loan.due_date == TODAY + timedelta(days=days)


def test_student_can_hold_3_loans_but_not_4(service):  # R3 boundary: 3 ok, 4 rejected
    for isbn in ALL_ISBNS[:3]:
        service.borrow(STUDENT, isbn, TODAY)
    with pytest.raises(BusinessRuleError) as error:
        service.borrow(STUDENT, ALL_ISBNS[3], TODAY)
    assert error.value.code == "LIMIT_REACHED"


def test_staff_limit_is_10(empty_service):  # R3 boundary: 10 ok, 11 rejected
    from datagen.edge_cases import isbn13_from_12
    svc = empty_service
    staff = svc.add_member("Deniz Hoca", "deniz@example.com", "staff")
    isbns = [svc.add_book(isbn13_from_12(f"978000000{i:03d}"), f"Book {i}", "Some Author", 2000,
                          current_year=CURRENT_YEAR).isbn for i in range(11)]
    for isbn in isbns[:10]:
        svc.borrow(staff.member_id, isbn, TODAY)
    with pytest.raises(BusinessRuleError) as error:
        svc.borrow(staff.member_id, isbns[10], TODAY)
    assert error.value.code == "LIMIT_REACHED"


def test_last_copy_then_not_available(service):  # R5 rule 4
    service.borrow(STUDENT, DESIGN_PATTERNS, TODAY)  # the only copy
    with pytest.raises(BusinessRuleError) as error:
        service.borrow(STUDENT_2, DESIGN_PATTERNS, TODAY)
    assert error.value.code == "NOT_AVAILABLE"


def test_member_with_overdue_loan_cannot_borrow(service):  # R5 rule 2
    service.borrow(STUDENT, CLEAN_CODE, TODAY)
    later = TODAY + timedelta(days=15)  # one day after the due date
    with pytest.raises(BusinessRuleError) as error:
        service.borrow(STUDENT, DESIGN_PATTERNS, later)
    assert error.value.code == "HAS_OVERDUE"


def test_inactive_member_cannot_borrow(service):  # R5 rule 1
    service.deactivate_member(STUDENT)
    with pytest.raises(BusinessRuleError) as error:
        service.borrow(STUDENT, CLEAN_CODE, TODAY)
    assert error.value.code == "MEMBER_INACTIVE"


def test_duplicate_isbn_is_rejected(service):
    with pytest.raises(BusinessRuleError) as error:
        service.add_book("978-0-13-235088-4", "Copy", "Robert Martin", 2008, current_year=CURRENT_YEAR)
    assert error.value.code == "DUPLICATE_ISBN"


def test_duplicate_email_is_rejected_case_insensitive(service):  # R2.4
    with pytest.raises(BusinessRuleError) as error:
        service.add_member("Another Ali", "ALI.KAYA@example.com")
    assert error.value.code == "DUPLICATE_EMAIL"


@pytest.mark.parametrize("call", [
    lambda s: s.get_book("9780000000000"),
    lambda s: s.get_member("M9999"),
    lambda s: s.return_book("L99999", TODAY),
    lambda s: s.borrow("M9999", CLEAN_CODE, TODAY),
])
def test_unknown_ids_raise_not_found(service, call):
    with pytest.raises(NotFoundError):
        call(service)


# R8: case-insensitive search in title and author
@pytest.mark.parametrize("query, expected_isbn", [
    ("clean", CLEAN_CODE),
    ("CLEAN CODE", CLEAN_CODE),
    ("gamma", DESIGN_PATTERNS),
    ("MÜZESİ", "9789750719387"),
])
def test_search_is_case_insensitive(service, query, expected_isbn):
    assert [b.isbn for b in service.search_books(query)] == [expected_isbn]


def test_empty_search_returns_all_books(service):
    assert len(service.search_books("")) == 5


# Regression tests for the defect found by synthetic Turkish data (docs/evaluation.md)
@pytest.mark.parametrize("stored, query", [
    ("Asu Yıldırım", "YILDIRIM"),    # dotless ı  <-> I
    ("Asu Yıldırım", "yıldırım"),
    ("İrfan Erdoğan", "irfan"),      # dotted İ   <-> i
    ("İrfan Erdoğan", "İrfan".lower()),  # Python adds a combining dot here
    ("Irmak Demir", "ırmak"),
])
def test_search_handles_turkish_i_letters(empty_service, stored, query):
    empty_service.add_book("9780132350884", "Some Title", stored, 2000, current_year=CURRENT_YEAR)
    assert len(empty_service.search_books(query)) == 1
