"""Synthetic test data generator (AI element G) built on Faker.

It creates three kinds of records:
    books   - ISBN-13, title, author, year, number of copies
    members - name, e-mail, member type
    loans   - who borrowed which book, when it was due and when it came back

Design choices:
* Reproducible: the same seed always gives the same data.
* Turkish + English locales, so names contain letters like ç, ğ, ı, İ, ş, ö, ü.
* Privacy-aware: no real person data is used as input; e-mails only use the
  reserved domains example.com / example.org / example.net (RFC 2606), so
  they can never reach a real mailbox; no phone numbers or addresses are kept.
* Loans are simulated day by day so they respect the library rules
  (stock, loan limit, no borrowing while a loan is overdue).
"""

import random
from datetime import date, timedelta

from faker import Faker

from datagen.spec import LOAN_DAYS, MAX_LOANS

LOCALES = ["tr_TR", "en_US"]
SAFE_DOMAINS = ("example.com", "example.org", "example.net")
SIM_START = date(2026, 1, 1)   # first day of the simulated loan history
SIM_DAYS = 180                  # length of the simulated history
TODAY = SIM_START + timedelta(days=SIM_DAYS)  # "today" for the generated data set


def make_faker(seed: int) -> Faker:
    fake = Faker(LOCALES)
    fake.seed_instance(seed)
    return fake


def generate_books(fake: Faker, rng: random.Random, n: int, current_year: int = TODAY.year) -> list[dict]:
    books = []
    for _ in range(n):
        # Faker has no book-title provider, so a short catch phrase is used as a title.
        title = fake.catch_phrase() if rng.random() < 0.5 else fake.sentence(nb_words=rng.randint(1, 5)).rstrip(".")
        # Most library books are modern: 80% from 1950 on, 20% older.
        year = rng.randint(1950, current_year) if rng.random() < 0.8 else rng.randint(1450, 1949)
        books.append({
            "isbn": fake.unique.isbn13(),
            "title": title,
            "author": fake.name(),
            "year": year,
            "copies": rng.choice([1, 1, 1, 2, 2, 3, 5]),
        })
    return books


def generate_members(fake: Faker, rng: random.Random, n: int) -> list[dict]:
    members = []
    for i in range(n):
        user = fake.unique.user_name()
        members.append({
            "member_id": f"M{i + 1:04d}",
            "name": fake.name(),
            "email": f"{user}@{rng.choice(SAFE_DOMAINS)}",
            "member_type": "student" if rng.random() < 0.8 else "staff",
        })
    return members


def generate_loans(rng: random.Random, books: list[dict], members: list[dict], n: int,
                   respect_overdue_rule: bool = True) -> list[dict]:
    """Simulate a loan history. `respect_overdue_rule=False` reproduces the first,
    naive version of this generator (see docs/evaluation.md)."""
    borrow_days = sorted(rng.randrange(SIM_DAYS) for _ in range(n))
    loans = []

    def open_loans(predicate, day):
        # a loan is open on `day` if it is not returned yet (returns happen before borrows)
        return [l for l in loans if predicate(l) and (l["return_date"] is None or l["return_date"] > day)]

    for offset in borrow_days:
        day = SIM_START + timedelta(days=offset)
        for _attempt in range(20):  # try a few random (member, book) pairs
            member = rng.choice(members)
            book = rng.choice(books)
            member_open = open_loans(lambda l: l["member_id"] == member["member_id"], day)
            book_open = open_loans(lambda l: l["isbn"] == book["isbn"], day)
            if len(member_open) >= MAX_LOANS[member["member_type"]]:
                continue
            if len(book_open) >= book["copies"]:
                continue
            if respect_overdue_rule and any(l["due_date"] < day for l in member_open):
                continue
            due = day + timedelta(days=LOAN_DAYS[member["member_type"]])
            # 80% of loans come back, some of them late (up to 30 days after the due date)
            returned = day + timedelta(days=rng.randint(1, LOAN_DAYS[member["member_type"]] + 30))
            loans.append({
                "member_id": member["member_id"],
                "isbn": book["isbn"],
                "borrow_date": day,
                "due_date": due,
                "return_date": returned if rng.random() < 0.8 and returned <= TODAY else None,
            })
            break
    return [{**l, "borrow_date": l["borrow_date"].isoformat(), "due_date": l["due_date"].isoformat(),
             "return_date": l["return_date"].isoformat() if l["return_date"] else None} for l in loans]


def generate_dataset(seed: int = 42, n_books: int = 100, n_members: int = 50, n_loans: int = 300,
                     respect_overdue_rule: bool = True) -> dict:
    """Generate a complete, reproducible data set as plain JSON-friendly dicts."""
    fake = make_faker(seed)
    rng = random.Random(seed)
    books = generate_books(fake, rng, n_books)
    members = generate_members(fake, rng, n_members)
    loans = generate_loans(rng, books, members, n_loans, respect_overdue_rule)
    return {"seed": seed, "today": TODAY.isoformat(), "books": books, "members": members, "loans": loans}
