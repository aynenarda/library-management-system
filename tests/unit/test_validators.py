"""Unit tests for input validation (R1, R2).
Techniques: equivalence partitioning (EP) and boundary value analysis (BVA)."""

import pytest

from library import validators as v
from library.errors import ValidationError

pytestmark = pytest.mark.unit


# R1.1 ISBN-13 - equivalence partitioning: one representative per class
@pytest.mark.parametrize("isbn, valid", [
    ("9780132350884", True),        # valid: 13 digits, correct check digit
    ("978-0-13-235088-4", True),    # valid: same ISBN with hyphens
    ("978 0 13 235088 4", True),    # valid: same ISBN with spaces
    ("9780132350885", False),       # invalid: wrong check digit
    ("978013235088", False),        # invalid: 12 digits (boundary 13-1)
    ("97801323508841", False),      # invalid: 14 digits (boundary 13+1)
    ("978013235088X", False),       # invalid: contains a letter
    ("", False),                    # invalid: empty
])
def test_isbn_equivalence_classes(isbn, valid):
    if valid:
        assert v.normalize_isbn(isbn) == "9780132350884"
    else:
        with pytest.raises(ValidationError):
            v.normalize_isbn(isbn)


# R1.4 year in [1450, current year] - boundary values
@pytest.mark.parametrize("year, valid", [
    (1449, False), (1450, True), (1451, True),
    (2025, True), (2026, True), (2027, False),
])
def test_year_boundaries(year, valid):
    if valid:
        assert v.validate_year(year, current_year=2026) == year
    else:
        with pytest.raises(ValidationError):
            v.validate_year(year, current_year=2026)


@pytest.mark.parametrize("year", ["2000", 2000.0, True, None])
def test_year_wrong_type_is_rejected(year):
    with pytest.raises(ValidationError):
        v.validate_year(year, current_year=2026)


# R1.2 title has 1..200 characters - boundary values
@pytest.mark.parametrize("length, valid", [(0, False), (1, True), (2, True), (199, True), (200, True), (201, False)])
def test_title_length_boundaries(length, valid):
    title = "a" * length
    if valid:
        assert v.validate_title(title) == title
    else:
        with pytest.raises(ValidationError):
            v.validate_title(title)


def test_title_of_only_spaces_is_rejected():
    with pytest.raises(ValidationError):
        v.validate_title("    ")


# R1.5 copies in [1, 20] - boundary values
@pytest.mark.parametrize("copies, valid", [(0, False), (1, True), (2, True), (19, True), (20, True), (21, False)])
def test_copies_boundaries(copies, valid):
    if valid:
        assert v.validate_copies(copies) == copies
    else:
        with pytest.raises(ValidationError):
            v.validate_copies(copies)


# R2.1 name: 2..100 characters, letters / space / ' / - / . only
@pytest.mark.parametrize("name, valid", [
    ("A", False),                # length 1 (boundary)
    ("Su", True),                # length 2 (boundary)
    ("a" * 100, True),           # length 100 (boundary)
    ("a" * 101, False),          # length 101 (boundary)
    ("Şükrü Öztürk", True),      # Turkish letters
    ("İbrahim Işık", True),      # dotted capital İ and dotless ı
    ("Seán O'Brien-Kaya", True), # apostrophe and hyphen
    ("J. R. R. Tolkien", True),  # dots
    ("Ali2", False),             # digit
    ("ali@kaya", False),         # symbol
])
def test_name_partitions_and_boundaries(name, valid):
    if valid:
        assert v.validate_name(name) == name
    else:
        with pytest.raises(ValidationError):
            v.validate_name(name)


# R2.2 e-mail format - equivalence partitioning
@pytest.mark.parametrize("email, valid", [
    ("ali.kaya@example.com", True),
    ("ali+lib@example.org", True),
    ("ali@sub.example.net", True),
    ("ali.example.com", False),     # no @
    ("ali@example", False),         # no top level domain
    ("@example.com", False),        # no local part
    ("ali kaya@example.com", False),  # space
    ("çağla@example.com", False),   # non-ASCII local part
])
def test_email_partitions(email, valid):
    if valid:
        assert v.validate_email(email) == email
    else:
        with pytest.raises(ValidationError):
            v.validate_email(email)


# R2.3 member type - two valid classes, one invalid class
@pytest.mark.parametrize("member_type, valid", [("student", True), ("staff", True), ("teacher", False), ("", False)])
def test_member_type_partitions(member_type, valid):
    if valid:
        assert v.validate_member_type(member_type) == member_type
    else:
        with pytest.raises(ValidationError):
            v.validate_member_type(member_type)
