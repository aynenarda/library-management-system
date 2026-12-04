"""Load a generated data set into a LibraryService by *replaying* it.

Replaying is the validity oracle for the generated data: every book and member
goes through the real validators, and every loan goes through the real
borrow/return rules in date order. Anything the system rejects is collected
instead of being silently ignored.
"""

from datetime import date, timedelta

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


def run_scenario(scenario: dict, start: date) -> list[str]:
    """Run the steps of one scenario (datagen/scenarios.py) against a fresh service.
    Returns a list of mismatches between expected and actual results; empty = all as expected."""
    service = LibraryService()
    for book in scenario["books"]:
        service.add_book(book["isbn"], book["title"], book["author"], book["year"], book["copies"])
    for member in scenario["members"]:
        service.add_member(member["name"], member["email"], member["member_type"], member_id=member["member_id"])

    loans, mismatches = {}, []
    for number, step in enumerate(scenario["steps"], start=1):
        action = step["action"]
        if action == "deactivate":
            service.deactivate_member(step["member"])
            continue
        day = start + timedelta(days=step["day"])
        result, actual = None, "OK"
        try:
            if action == "borrow":
                result = service.borrow(step["member"], scenario["books"][step["book"]]["isbn"], day)
                if "loan" in step:
                    loans[step["loan"]] = result.loan_id
            elif action == "return":
                result = service.return_book(loans[step["loan"]], day)
            elif action == "renew":
                result = service.renew(loans[step["loan"]], day)
        except LibraryError as error:
            actual = error.code
        if actual != step["expect"]:
            mismatches.append(f"step {number} {action}: expected {step['expect']}, got {actual}")
        elif action == "return" and "fee" in step and result != step["fee"]:
            mismatches.append(f"step {number} return: expected fee {step['fee']}, got {result}")
        elif action == "renew" and "due" in step and result.due_date != start + timedelta(days=step["due"]):
            mismatches.append(f"step {number} renew: expected due {start + timedelta(days=step['due'])}, "
                              f"got {result.due_date}")
    return mismatches
