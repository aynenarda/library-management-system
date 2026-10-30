"""Quality checks for generated data: validity, variety and privacy.

These are the three checks the project brief asks for under option G.
"""

from collections import Counter
from datetime import date

from datagen.generator import SAFE_DOMAINS
from datagen.spec import MAX_FEE, MAX_LOANS
from datagen.loader import load_dataset
from library.models import OVERDUE

TURKISH_LETTERS = set("çğıöşüÇĞİÖŞÜ")
# Domains of real e-mail providers: a synthetic member must never use them.
REAL_PROVIDERS = ("gmail.com", "hotmail.com", "yahoo.com", "outlook.com", "yandex.com",
                  "icloud.com", "mynet.com", "ttmail.com")
# Faker puts titles in front of some names ("Öğr. Ayşe Demir", "Bayan Elif Kaya",
# "Dr. John Smith"). A first word that ends with a dot is counted as a title too.
TITLE_WORDS = ("Bay", "Bayan", "Mr", "Mrs", "Ms", "Miss")


def has_title_prefix(name: str) -> bool:
    first = name.split()[0]
    return first.endswith(".") or first in TITLE_WORDS


def check_validity(dataset: dict) -> dict:
    """Validity = share of records the real system accepts when the data is replayed."""
    _service, rejected = load_dataset(dataset)
    kinds = Counter(kind for kind, _record, _code in rejected)
    reasons = Counter(code for _kind, _record, code in rejected)
    total = {k: len(dataset[k + "s"]) for k in ("book", "member", "loan")}
    return {
        "books_valid_pct": _pct(total["book"] - kinds["book"], total["book"]),
        "members_valid_pct": _pct(total["member"] - kinds["member"], total["member"]),
        "loans_valid_pct": _pct(total["loan"] - kinds["loan"], total["loan"]),
        "rejection_reasons": dict(reasons),
    }


def check_variety(dataset: dict) -> dict:
    """Variety = how different the records are from each other."""
    books, members, loans = dataset["books"], dataset["members"], dataset["loans"]
    names = [m["name"] for m in members] + [b["author"] for b in books]
    years = [b["year"] for b in books]
    title_lengths = [len(b["title"]) for b in books]
    return {
        "unique_titles_pct": _pct(len({b["title"] for b in books}), len(books)),
        "unique_authors_pct": _pct(len({b["author"] for b in books}), len(books)),
        "names_with_turkish_letters_pct": _pct(sum(1 for n in names if TURKISH_LETTERS & set(n)), len(names)),
        "names_with_title_prefix_pct": _pct(sum(1 for n in names if has_title_prefix(n)), len(names)),
        "year_min": min(years), "year_max": max(years),
        "title_length_min": min(title_lengths), "title_length_max": max(title_lengths),
        "member_types": dict(Counter(m["member_type"] for m in members)),
        "loans_returned_pct": _pct(sum(1 for l in loans if l["return_date"]), len(loans)),
    }


def check_privacy(dataset: dict) -> dict:
    """Privacy = no data that could point to a real person or a real mailbox."""
    emails = [m["email"] for m in dataset["members"]]
    domains = [e.rsplit("@", 1)[1].lower() for e in emails]
    return {
        "emails_on_reserved_domains_pct": _pct(sum(1 for d in domains if d in SAFE_DOMAINS), len(domains)),
        "emails_on_real_providers": sum(1 for d in domains if d in REAL_PROVIDERS),
        "duplicate_emails": len(emails) - len({e.lower() for e in emails}),
        "extra_personal_fields": sorted({k for m in dataset["members"] for k in m}
                                        - {"member_id", "name", "email", "member_type"}),
    }


def check_interesting_states(dataset: dict) -> dict:
    """Does the data reach the states our tests care about (boundaries of R3 and R6)?"""
    service, _rejected = load_dataset(dataset)
    today = date.fromisoformat(dataset["today"])
    loans = list(service.loans.values())
    fees = [loan.fee for loan in loans if loan.return_date]
    open_per_member = Counter(loan.member_id for loan in loans if loan.return_date is None)
    return {
        "late_returns": sum(1 for f in fees if f > 0),
        "fee_cap_reached": sum(1 for f in fees if f == MAX_FEE),
        "members_at_loan_limit": sum(1 for mid, n in open_per_member.items()
                                     if n == MAX_LOANS[service.members[mid].member_type]),
        "books_with_no_copy_left": sum(1 for b in service.books.values() if b.copies_available == 0),
        "overdue_open_loans": sum(1 for loan in loans if loan.status(today) == OVERDUE),
    }


def search_case_mismatches(dataset: dict) -> list[tuple[str, str]]:
    """Metamorphic check for R8: searching the UPPER or lower case form of a
    title or author must still find the book. Returns the failing (text, query) pairs."""
    service, _rejected = load_dataset(dataset)
    failures = []
    for book in service.books.values():
        for text in (book.title, book.author):
            for query in (text.upper(), text.lower()):
                if book not in service.search_books(query):
                    failures.append((text, query))
    return failures


def check_boundaries(dataset: dict, current_year: int = 2026) -> dict:
    """Which boundary values of R1/R2 (and tricky characters) appear in the data?"""
    books, members = dataset["books"], dataset["members"]
    titles = [b["title"].strip() for b in books]
    names = [m["name"].strip() for m in members] + [b["author"].strip() for b in books]
    targets = {
        "title length 1": any(len(t) == 1 for t in titles),
        "title length 200": any(len(t) == 200 for t in titles),
        "year 1450": any(b["year"] == 1450 for b in books),
        "year = current year": any(b["year"] == current_year for b in books),
        "copies 1": any(b["copies"] == 1 for b in books),
        "copies 20": any(b["copies"] == 20 for b in books),
        "name length 2": any(len(n) == 2 for n in names),
        "name length 100": any(len(n) == 100 for n in names),
        "dotted capital İ": any("İ" in n for n in names + titles),
        "dotless ı": any("ı" in n for n in names + titles),
        "apostrophe in name": any("'" in n for n in names),
        "'+' in e-mail": any("+" in m["email"] for m in members),
    }
    return {"hit": sum(targets.values()), "of": len(targets), "targets": targets}


def full_report(dataset: dict) -> dict:
    return {
        "validity": check_validity(dataset),
        "variety": check_variety(dataset),
        "privacy": check_privacy(dataset),
        "interesting_states": check_interesting_states(dataset),
        "boundaries": check_boundaries(dataset),
    }


def _pct(part: int, whole: int) -> float:
    return round(100 * part / whole, 1) if whole else 100.0
