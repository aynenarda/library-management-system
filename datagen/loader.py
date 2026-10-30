"""Load a generated data set into a LibraryService by *replaying* it.

Replaying is the validity oracle for the generated data: every book and member
goes through the real validators, and every loan goes through the real
borrow/return rules in date order. Anything the system rejects is collected
instead of being silently ignored.
"""

from datetime import date

from library.errors import LibraryError
from library.service import LibraryService


def load_dataset(dataset: dict, current_year: int | None = None):
    """Return (service, rejected). `rejected` is a list of (kind, record, error_code)."""
    service = LibraryService()
    rejected = []

    for book in dataset["books"]:
        try:
            service.add_book(book["isbn"], book["title"], book["author"], book["year"],
                             book["copies"], current_year=current_year)
        except LibraryError as error:
            rejected.append(("book", book, error.code))

    for member in dataset["members"]:
        try:
            service.add_member(member["name"], member["email"], member["member_type"],
                               member_id=member["member_id"])
        except LibraryError as error:
            rejected.append(("member", member, error.code))

    # Build one time line of events. On the same day returns come before borrows.
    events = []
    for index, loan in enumerate(dataset["loans"]):
        events.append((date.fromisoformat(loan["borrow_date"]), 1, index, "borrow"))
        if loan["return_date"]:
            events.append((date.fromisoformat(loan["return_date"]), 0, index, "return"))
    events.sort()

    loan_ids = {}  # data set index -> loan id inside the service
    for day, _order, index, kind in events:
        loan = dataset["loans"][index]
        try:
            if kind == "borrow":
                loan_ids[index] = service.borrow(loan["member_id"], loan["isbn"], day).loan_id
            elif index in loan_ids:
                service.return_book(loan_ids[index], day)
        except LibraryError as error:
            rejected.append(("loan", loan, error.code))

    return service, rejected
