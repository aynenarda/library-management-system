"""Shared fixtures. Every test gets a NEW service or client, so tests never
depend on each other (test independence)."""

from datetime import date

import pytest

from datagen.baseline import HANDWRITTEN_BOOKS, HANDWRITTEN_MEMBERS
from library.api import create_app
from library.service import LibraryService

TODAY = date(2026, 6, 1)   # fixed "today": tests never read the real clock
CURRENT_YEAR = 2026

CLEAN_CODE = "9780132350884"      # 2 copies
DESIGN_PATTERNS = "9780201633610"  # 1 copy
STUDENT = "M0001"
STUDENT_2 = "M0002"
STAFF = "M0003"


@pytest.fixture
def empty_service():
    return LibraryService()


@pytest.fixture
def service():
    """A service with the 5 hand-written books and 3 members (2 students, 1 staff)."""
    svc = LibraryService()
    for b in HANDWRITTEN_BOOKS:
        svc.add_book(b["isbn"], b["title"], b["author"], b["year"], b["copies"], current_year=CURRENT_YEAR)
    for m in HANDWRITTEN_MEMBERS:
        svc.add_member(m["name"], m["email"], m["member_type"], member_id=m["member_id"])
    return svc


@pytest.fixture
def client():
    """Flask test client: calls the real API without starting a web server."""
    app = create_app(LibraryService())
    app.config["TESTING"] = True
    return app.test_client()
