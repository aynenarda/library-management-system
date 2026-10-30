"""End-to-end tests: complete user journeys through the API, from an empty
library to the final state, in the order a real librarian would work."""

import pytest

pytestmark = pytest.mark.e2e

BOOKS = [
    {"isbn": "9780132350884", "title": "Clean Code", "author": "Robert Martin", "year": 2008, "copies": 1},
    {"isbn": "9780201633610", "title": "Design Patterns", "author": "Erich Gamma", "year": 1994, "copies": 1},
    {"isbn": "9780262033848", "title": "Introduction to Algorithms", "author": "Thomas Cormen", "year": 2009, "copies": 1},
    {"isbn": "9789750719387", "title": "Masumiyet Müzesi", "author": "Orhan Pamuk", "year": 2008, "copies": 1},
]


def setup_library(client):
    for book in BOOKS:
        assert client.post("/books", json=book).status_code == 201
    student = client.post("/members", json={"name": "Elif Şahin", "email": "elif@example.com"}).get_json()
    return student["member_id"]


def borrow(client, member_id, isbn, day):
    return client.post("/loans", json={"member_id": member_id, "isbn": isbn, "date": day})


def test_journey_borrow_renew_return_late_then_borrow_again(client):
    member = setup_library(client)

    loan = borrow(client, member, BOOKS[0]["isbn"], "2026-03-01").get_json()       # due 03-15
    assert client.get(f"/books/{BOOKS[0]['isbn']}").get_json()["copies_available"] == 0

    renewed = client.post(f"/loans/{loan['loan_id']}/renew", json={"date": "2026-03-10"}).get_json()
    assert renewed["due_date"] == "2026-03-29"

    returned = client.post(f"/loans/{loan['loan_id']}/return", json={"date": "2026-04-01"}).get_json()
    assert returned["fee"] == 6                                                       # 3 days late
    assert client.get(f"/books/{BOOKS[0]['isbn']}").get_json()["copies_available"] == 1

    assert borrow(client, member, BOOKS[0]["isbn"], "2026-04-02").status_code == 201
    history = client.get(f"/members/{member}/loans").get_json()
    assert [l["status"] for l in history][0] == "RETURNED"
    assert len(history) == 2


def test_journey_overdue_loan_blocks_borrowing_until_returned(client):
    member = setup_library(client)
    loan = borrow(client, member, BOOKS[0]["isbn"], "2026-03-01").get_json()          # due 03-15

    blocked = borrow(client, member, BOOKS[1]["isbn"], "2026-03-20")
    assert blocked.status_code == 409
    assert blocked.get_json()["error"] == "HAS_OVERDUE"

    fee = client.post(f"/loans/{loan['loan_id']}/return", json={"date": "2026-03-20"}).get_json()["fee"]
    assert fee == 10                                                                  # 5 days late
    assert borrow(client, member, BOOKS[1]["isbn"], "2026-03-20").status_code == 201


def test_journey_student_reaches_loan_limit_and_frees_a_slot(client):
    member = setup_library(client)
    loans = [borrow(client, member, b["isbn"], "2026-05-01").get_json() for b in BOOKS[:3]]

    fourth = borrow(client, member, BOOKS[3]["isbn"], "2026-05-02")
    assert fourth.status_code == 409
    assert fourth.get_json()["error"] == "LIMIT_REACHED"

    client.post(f"/loans/{loans[0]['loan_id']}/return", json={"date": "2026-05-03"})
    assert borrow(client, member, BOOKS[3]["isbn"], "2026-05-03").status_code == 201
