"""Edge-case rich synthetic data: Faker values pushed to the boundaries.

Random Faker data is "typical" data; it almost never hits an exact boundary
such as a title of exactly 200 characters. This module mixes Faker output with
the boundary values from the requirements, so the edge cases are always present.
"""

import random

from datagen import spec
from datagen.generator import SAFE_DOMAINS, make_faker


def isbn13_from_12(first12: str) -> str:
    """Add the correct check digit to 12 digits."""
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(first12))
    return first12 + str((10 - total % 10) % 10)


def edge_case_books(seed: int = 7, current_year: int = 2026) -> list[dict]:
    """Valid books that sit exactly on the boundaries of R1 (all must be ACCEPTED)."""
    fake = make_faker(seed)
    rng = random.Random(seed)
    word = lambda: fake.word()
    # exactly 200 characters, never ending with a space
    long_title = " ".join(word() for _ in range(60))[: spec.MAX_TITLE_LENGTH].rstrip().ljust(spec.MAX_TITLE_LENGTH, "x")
    rows = [
        ("title length 1", "A", fake.name(), 2000, 1),
        ("title length 200", long_title, fake.name(), 2000, 1),
        ("oldest year 1450", fake.catch_phrase(), fake.name(), spec.MIN_YEAR, 1),
        ("current year", fake.catch_phrase(), fake.name(), current_year, 1),
        ("max copies 20", fake.catch_phrase(), fake.name(), 2010, spec.MAX_COPIES),
        ("Turkish dotted/dotless I", "Iğdır'ın İnce Işıkları", "İlkay Işık", 1999, 2),
        ("apostrophe and hyphen in author", fake.catch_phrase(), "Ayşe O'Neil-Yılmaz", 1985, 1),
        ("author with initials", fake.catch_phrase(), "J. R. R. Tolkien", 1954, 3),
        ("author length 2", fake.catch_phrase(), "Ed", 2001, 1),
    ]
    books = []
    for case, title, author, year, copies in rows:
        isbn = isbn13_from_12("978" + "".join(str(rng.randint(0, 9)) for _ in range(9)))
        books.append({"case": case, "isbn": isbn, "title": title, "author": author,
                      "year": year, "copies": copies})
    return books


def invalid_books(seed: int = 7, current_year: int = 2026) -> list[dict]:
    """Books just OUTSIDE the boundaries of R1 (all must be REJECTED)."""
    fake = make_faker(seed)
    good_isbn = isbn13_from_12("978605000001")
    rows = [
        ("empty title", good_isbn, "   ", fake.name(), 2000, 1, "INVALID_TITLE"),
        ("title length 201", good_isbn, "x" * 201, fake.name(), 2000, 1, "INVALID_TITLE"),
        ("year 1449", good_isbn, fake.catch_phrase(), fake.name(), 1449, 1, "INVALID_YEAR"),
        ("next year", good_isbn, fake.catch_phrase(), fake.name(), current_year + 1, 1, "INVALID_YEAR"),
        ("0 copies", good_isbn, fake.catch_phrase(), fake.name(), 2000, 0, "INVALID_COPIES"),
        ("21 copies", good_isbn, fake.catch_phrase(), fake.name(), 2000, 21, "INVALID_COPIES"),
        ("wrong check digit", good_isbn[:-1] + str((int(good_isbn[-1]) + 1) % 10),
         fake.catch_phrase(), fake.name(), 2000, 1, "INVALID_ISBN"),
        ("12 digits", good_isbn[:-1], fake.catch_phrase(), fake.name(), 2000, 1, "INVALID_ISBN"),
        ("author with digit", good_isbn, fake.catch_phrase(), fake.name() + " 2", 2000, 1, "INVALID_NAME"),
    ]
    return [{"case": c, "isbn": i, "title": t, "author": a, "year": y, "copies": n, "expected": e}
            for c, i, t, a, y, n, e in rows]


def edge_case_members(seed: int = 7) -> list[dict]:
    """Valid members on the boundaries of R2 (all must be ACCEPTED)."""
    fake = make_faker(seed)
    rows = [
        ("name length 2", "Su", "student"),
        ("name length 100", ("Çağla " * 20)[:99] + "a", "staff"),
        ("Turkish letters", "Şükrü Öztürk Ğüleç", "student"),
        ("dotted capital I", "İbrahim Işıl", "staff"),
        ("apostrophe", "Seán O'Brien", "student"),
        ("Faker name", fake.name(), "student"),
    ]
    members = []
    for i, (case, name, member_type) in enumerate(rows):
        user = fake.unique.user_name()
        email = f"{user}+lib{i}@{SAFE_DOMAINS[i % 3]}"  # '+' is a legal e-mail character
        members.append({"case": case, "member_id": f"E{i + 1:03d}", "name": name,
                        "email": email, "member_type": member_type})
    return members
