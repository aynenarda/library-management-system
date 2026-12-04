"""Synthetic loan scenarios, including requests that must be REJECTED.

The history generator (generator.py) only produces loans that are allowed, so
the system never sees a 4th loan of a student or a second renewal. These
scenarios ask for such things on purpose. Names, e-mails and ISBNs come from
Faker, the member type and the number of late days are chosen at random, and
the expected result of every step comes from spec.py (the requirements),
never from the code under test.

A scenario is a small, self-contained data set plus a list of steps:
    {"action": "borrow",  "member": "S1", "book": 0, "day": 0, "expect": "OK", "loan": "a"}
    {"action": "return",  "loan": "a", "day": 20, "expect": "OK", "fee": 12}
    {"action": "renew",   "loan": "a", "day": 5,  "expect": "OK", "due": 28}
    {"action": "deactivate", "member": "S1"}
"expect" is "OK" or the error code the system must give. "day", "due" are
days after START.
"""

import random
from datetime import date

from datagen import spec
from datagen.edge_cases import isbn13_from_12
from datagen.generator import SAFE_DOMAINS, make_faker

START = date(2026, 3, 2)
TEMPLATES = ["loan_limit", "overdue_blocks", "no_copy_left", "renew_twice",
             "renew_overdue", "return_twice", "late_fee", "inactive_member"]
LATE_DAYS = [0, 1, 24, 25, 26]  # boundaries of R6 (a random value is added too)


class _Builder:
    """Collects the members, books and steps of one scenario."""

    def __init__(self, fake, rng, number):
        self.fake, self.rng, self.number = fake, rng, number
        self.members, self.books, self.steps = [], [], []

    def member(self, member_type):
        member_id = f"S{self.number:03d}-{len(self.members) + 1}"
        self.members.append({"member_id": member_id, "name": self.fake.name(),
                             "email": f"{self.fake.unique.user_name()}@{self.rng.choice(SAFE_DOMAINS)}",
                             "member_type": member_type})
        return member_id

    def book(self, copies=1):
        isbn = isbn13_from_12(f"979{self.number:04d}{len(self.books):05d}")
        self.books.append({"isbn": isbn, "title": self.fake.catch_phrase(), "author": self.fake.name(),
                           "year": self.rng.randint(1950, 2026), "copies": copies})
        return len(self.books) - 1

    def step(self, **step):
        self.steps.append(step)


def _loan_limit(b, member_type):  # R3: the limit itself is allowed, one more is not
    m = b.member(member_type)
    limit = spec.MAX_LOANS[member_type]
    books = [b.book() for _ in range(limit + 1)]
    for i in books[:limit]:
        b.step(action="borrow", member=m, book=i, day=0, expect="OK")
    b.step(action="borrow", member=m, book=books[limit], day=0, expect="LIMIT_REACHED")


def _overdue_blocks(b, member_type):  # R5 rule 2 and the R7.1 boundary
    m = b.member(member_type)
    first, second, third = b.book(), b.book(), b.book()
    days = spec.LOAN_DAYS[member_type]
    b.step(action="borrow", member=m, book=first, day=0, expect="OK")
    b.step(action="borrow", member=m, book=second, day=days, expect="OK")            # due date: not overdue yet
    b.step(action="borrow", member=m, book=third, day=days + 1, expect="HAS_OVERDUE")


def _no_copy_left(b, member_type):  # R5 rule 4, and the copy comes back after a return
    m1, m2 = b.member(member_type), b.member(member_type)
    book = b.book(copies=1)
    back = b.rng.randint(1, spec.LOAN_DAYS[member_type])
    b.step(action="borrow", member=m1, book=book, day=0, expect="OK", loan="a")
    b.step(action="borrow", member=m2, book=book, day=0, expect="NOT_AVAILABLE")
    b.step(action="return", loan="a", day=back, expect="OK", fee=0)
    b.step(action="borrow", member=m2, book=book, day=back, expect="OK")


def _renew_twice(b, member_type):  # R7.3: one renewal, due date moves by one loan period
    m = b.member(member_type)
    days = spec.LOAN_DAYS[member_type]
    when = b.rng.randint(0, days)
    b.step(action="borrow", member=m, book=b.book(), day=0, expect="OK", loan="a")
    b.step(action="renew", loan="a", day=when, expect="OK", due=2 * days)
    b.step(action="renew", loan="a", day=when, expect="RENEWAL_LIMIT")


def _renew_overdue(b, member_type):  # R7.3: an overdue loan cannot be renewed
    m = b.member(member_type)
    late = b.rng.randint(1, 30)
    b.step(action="borrow", member=m, book=b.book(), day=0, expect="OK", loan="a")
    b.step(action="renew", loan="a", day=spec.LOAN_DAYS[member_type] + late, expect="LOAN_OVERDUE")


def _return_twice(b, member_type):  # R7.2: RETURNED is final
    m = b.member(member_type)
    day = b.rng.randint(1, spec.LOAN_DAYS[member_type] + 40)
    b.step(action="borrow", member=m, book=b.book(), day=0, expect="OK", loan="a")
    b.step(action="return", loan="a", day=day, expect="OK",
           fee=spec.expected_fee(day - spec.LOAN_DAYS[member_type]))
    b.step(action="return", loan="a", day=day, expect="ALREADY_RETURNED")


def _late_fee(b, member_type):  # R6 boundaries, plus one random value
    m = b.member(member_type)
    days = spec.LOAN_DAYS[member_type]
    for late in LATE_DAYS + [b.rng.randint(2, 60)]:
        book = b.book()
        name = f"late{late}"
        b.step(action="borrow", member=m, book=book, day=0, expect="OK", loan=name)
        b.step(action="return", loan=name, day=days + late, expect="OK", fee=spec.expected_fee(late))


def _inactive_member(b, member_type):  # R5 rule 1
    m = b.member(member_type)
    b.step(action="deactivate", member=m)
    b.step(action="borrow", member=m, book=b.book(), day=0, expect="MEMBER_INACTIVE")


BUILDERS = {"loan_limit": _loan_limit, "overdue_blocks": _overdue_blocks, "no_copy_left": _no_copy_left,
            "renew_twice": _renew_twice, "renew_overdue": _renew_overdue, "return_twice": _return_twice,
            "late_fee": _late_fee, "inactive_member": _inactive_member}


def generate_scenarios(seed: int = 42, n: int = 24) -> list[dict]:
    """n scenarios. Every template is used for both member types before random picks start."""
    fake = make_faker(seed)
    rng = random.Random(seed)
    plan = [(t, mt) for t in TEMPLATES for mt in ("student", "staff")]
    while len(plan) < n:
        plan.append((rng.choice(TEMPLATES), rng.choice(("student", "staff"))))
    scenarios = []
    for number, (template, member_type) in enumerate(plan[:n], start=1):
        builder = _Builder(fake, rng, number)
        BUILDERS[template](builder, member_type)
        scenarios.append({"name": f"{number:02d}-{template}-{member_type}", "template": template,
                          "members": builder.members, "books": builder.books, "steps": builder.steps})
    return scenarios
