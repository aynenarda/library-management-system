"""Input validation for books and members (requirements R1 and R2).

Every function returns the cleaned value or raises ValidationError.
"""

import re
from datetime import date

from library.errors import ValidationError

MIN_YEAR = 1450            # R1.4: printing press, earliest accepted year
MAX_TITLE_LENGTH = 200     # R1.2
MIN_NAME_LENGTH = 2        # R2.1
MAX_NAME_LENGTH = 100      # R2.1
MIN_COPIES = 1             # R1.5
MAX_COPIES = 20            # R1.5
MEMBER_TYPES = ("student", "staff")  # R2.3

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def normalize_isbn(isbn: str) -> str:
    """R1.1: an ISBN-13 has 13 digits (hyphens and spaces are allowed and removed)
    and a correct check digit."""
    if not isinstance(isbn, str):
        raise ValidationError("INVALID_ISBN", "ISBN must be a string")
    digits = isbn.replace("-", "").replace(" ", "")
    if len(digits) != 13 or not digits.isdigit():
        raise ValidationError("INVALID_ISBN", "ISBN must have exactly 13 digits")
    # Check digit: weights 1,3,1,3,... ; the weighted sum must be divisible by 10.
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(digits))
    if total % 10 != 0:
        raise ValidationError("INVALID_ISBN", "ISBN check digit is wrong")
    return digits


def validate_title(title: str) -> str:
    """R1.2: title has 1 to 200 characters after trimming spaces."""
    if not isinstance(title, str) or not (1 <= len(title.strip()) <= MAX_TITLE_LENGTH):
        raise ValidationError("INVALID_TITLE", f"Title must have 1-{MAX_TITLE_LENGTH} characters")
    return title.strip()


def validate_name(name: str, field: str = "name") -> str:
    """R1.3 / R2.1: 2 to 100 characters; only letters (any alphabet, so Turkish
    letters are fine), spaces, apostrophes, hyphens and dots."""
    if not isinstance(name, str):
        raise ValidationError("INVALID_NAME", f"{field} must be a string")
    name = name.strip()
    if not (MIN_NAME_LENGTH <= len(name) <= MAX_NAME_LENGTH):
        raise ValidationError("INVALID_NAME", f"{field} must have {MIN_NAME_LENGTH}-{MAX_NAME_LENGTH} characters")
    if not all(ch.isalpha() or ch in " '-." for ch in name):
        raise ValidationError("INVALID_NAME", f"{field} contains a character that is not allowed")
    return name


def validate_year(year, current_year: int | None = None) -> int:
    """R1.4: publication year is a whole number from 1450 to the current year."""
    current_year = current_year or date.today().year
    if isinstance(year, bool) or not isinstance(year, int) or not (MIN_YEAR <= year <= current_year):
        raise ValidationError("INVALID_YEAR", f"Year must be between {MIN_YEAR} and {current_year}")
    return year


def validate_copies(copies) -> int:
    """R1.5: a book has 1 to 20 copies."""
    if isinstance(copies, bool) or not isinstance(copies, int) or not (MIN_COPIES <= copies <= MAX_COPIES):
        raise ValidationError("INVALID_COPIES", f"Copies must be between {MIN_COPIES} and {MAX_COPIES}")
    return copies


def validate_email(email: str) -> str:
    """R2.2: a simple e-mail format check (ASCII only)."""
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email.strip()):
        raise ValidationError("INVALID_EMAIL", "E-mail address is not valid")
    return email.strip()


def validate_member_type(member_type: str) -> str:
    """R2.3: a member is either a 'student' or 'staff'."""
    if member_type not in MEMBER_TYPES:
        raise ValidationError("INVALID_MEMBER_TYPE", f"Member type must be one of {MEMBER_TYPES}")
    return member_type
