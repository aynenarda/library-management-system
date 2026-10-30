"""API-level tests: real HTTP requests to the Flask app through its test client.
They check status codes, JSON bodies and error codes (R1-R7 seen from outside)."""

import pytest

pytestmark = pytest.mark.api

BOOK = {"isbn": "978-0-13-235088-4", "title": "Clean Code", "author": "Robert Martin", "year": 2008, "copies": 1}
MEMBER = {"name": "Ayşe Yıldız", "email": "ayse@example.com", "member_type": "student"}


def add_book_and_member(client, book=BOOK, member=MEMBER):
    assert client.post("/books", json=book).status_code == 201
    response = client.post("/members", json=member)
    assert response.status_code == 201
    return response.get_json()["member_id"]


# ----- books -----
def test_add_book_returns_201_and_normalized_isbn(client):
    response = client.post("/books", json=BOOK)
    assert response.status_code == 201
    assert response.get_json()["isbn"] == "9780132350884"
    assert response.get_json()["copies_available"] == 1


@pytest.mark.parametrize("field, bad_value, error", [
    ("isbn", "9780132350885", "INVALID_ISBN"),
    ("year", 1449, "INVALID_YEAR"),
    ("title", "", "INVALID_TITLE"),
    ("copies", 21, "INVALID_COPIES"),
])
def test_add_invalid_book_returns_400(client, field, bad_value, error):
    response = client.post("/books", json={**BOOK, field: bad_value})
    assert response.status_code == 400
    assert response.get_json()["error"] == error


def test_add_book_with_missing_field_returns_400(client):
    response = client.post("/books", json={"isbn": BOOK["isbn"]})
    assert response.status_code == 400
    assert response.get_json()["error"] == "MISSING_FIELD"


def test_add_book_without_json_body_returns_400(client):
    response = client.post("/books", data="not json", content_type="text/plain")
    assert response.status_code == 400
    assert response.get_json()["error"] == "INVALID_BODY"


def test_add_duplicate_book_returns_409(client):
    client.post("/books", json=BOOK)
    response = client.post("/books", json=BOOK)
    assert response.status_code == 409
    assert response.get_json()["error"] == "DUPLICATE_ISBN"


def test_get_unknown_book_returns_404(client):
    response = client.get("/books/9780000000000")
    assert response.status_code == 404
    assert response.get_json()["error"] == "BOOK_NOT_FOUND"


def test_search_books_by_query(client):
    client.post("/books", json=BOOK)
    client.post("/books", json={**BOOK, "isbn": "9780201633610", "title": "Design Patterns", "author": "Erich Gamma"})
    response = client.get("/books", query_string={"q": "GAMMA"})
    assert response.status_code == 200
    assert [b["title"] for b in response.get_json()] == ["Design Patterns"]


# ----- members -----
def test_add_member_returns_generated_id(client):
    response = client.post("/members", json=MEMBER)
    assert response.status_code == 201
    assert response.get_json()["member_id"] == "M0001"
    assert client.get("/members/M0001").get_json()["name"] == "Ayşe Yıldız"


def test_add_member_with_invalid_email_returns_400(client):
    response = client.post("/members", json={**MEMBER, "email": "not-an-email"})
    assert response.status_code == 400
    assert response.get_json()["error"] == "INVALID_EMAIL"


# ----- loans -----
def test_borrow_returns_201_with_due_date(client):
    member_id = add_book_and_member(client)
    response = client.post("/loans", json={"member_id": member_id, "isbn": BOOK["isbn"], "date": "2026-06-01"})
    assert response.status_code == 201
    body = response.get_json()
    assert body["due_date"] == "2026-06-15"
    assert body["status"] == "ACTIVE"


def test_borrow_unavailable_book_returns_409(client):
    member_id = add_book_and_member(client)
    client.post("/loans", json={"member_id": member_id, "isbn": BOOK["isbn"], "date": "2026-06-01"})
    response = client.post("/loans", json={"member_id": member_id, "isbn": BOOK["isbn"], "date": "2026-06-01"})
    assert response.status_code == 409
    assert response.get_json()["error"] == "NOT_AVAILABLE"


def test_borrow_with_unknown_member_returns_404(client):
    client.post("/books", json=BOOK)
    response = client.post("/loans", json={"member_id": "M9999", "isbn": BOOK["isbn"], "date": "2026-06-01"})
    assert response.status_code == 404


def test_borrow_with_bad_date_returns_400(client):
    member_id = add_book_and_member(client)
    response = client.post("/loans", json={"member_id": member_id, "isbn": BOOK["isbn"], "date": "01/06/2026"})
    assert response.status_code == 400
    assert response.get_json()["error"] == "INVALID_DATE"


def test_late_return_returns_fee(client):
    member_id = add_book_and_member(client)
    loan = client.post("/loans", json={"member_id": member_id, "isbn": BOOK["isbn"], "date": "2026-06-01"}).get_json()
    response = client.post(f"/loans/{loan['loan_id']}/return", json={"date": "2026-06-20"})  # 5 days late
    assert response.status_code == 200
    assert response.get_json()["fee"] == 10
    assert response.get_json()["loan"]["status"] == "RETURNED"


def test_renew_twice_returns_409_the_second_time(client):
    member_id = add_book_and_member(client)
    loan = client.post("/loans", json={"member_id": member_id, "isbn": BOOK["isbn"], "date": "2026-06-01"}).get_json()
    first = client.post(f"/loans/{loan['loan_id']}/renew", json={"date": "2026-06-10"})
    assert first.status_code == 200
    assert first.get_json()["due_date"] == "2026-06-29"
    second = client.post(f"/loans/{loan['loan_id']}/renew", json={"date": "2026-06-11"})
    assert second.status_code == 409
    assert second.get_json()["error"] == "RENEWAL_LIMIT"
