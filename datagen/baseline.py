"""Hand-written test data (the baseline). This is what a tester would type by hand
without any generator. The synthetic data is compared against it in docs/evaluation.md.
It is also used as the sample data in tests/conftest.py.
"""

HANDWRITTEN_BOOKS = [
    {"isbn": "9780132350884", "title": "Clean Code", "author": "Robert Martin", "year": 2008, "copies": 2},
    {"isbn": "9780201633610", "title": "Design Patterns", "author": "Erich Gamma", "year": 1994, "copies": 1},
    {"isbn": "9780262033848", "title": "Introduction to Algorithms", "author": "Thomas Cormen", "year": 2009, "copies": 3},
    {"isbn": "9789750719387", "title": "Masumiyet Müzesi", "author": "Orhan Pamuk", "year": 2008, "copies": 1},
    {"isbn": "9780131103627", "title": "The C Programming Language", "author": "Brian Kernighan", "year": 1988, "copies": 2},
]

HANDWRITTEN_MEMBERS = [
    {"member_id": "M0001", "name": "Ali Kaya", "email": "ali.kaya@example.com", "member_type": "student"},
    {"member_id": "M0002", "name": "Ayse Demir", "email": "ayse.demir@example.com", "member_type": "student"},
    {"member_id": "M0003", "name": "Mehmet Can", "email": "mehmet.can@example.org", "member_type": "staff"},
]

HANDWRITTEN_DATASET = {
    "seed": None,
    "today": "2026-07-01",
    "books": HANDWRITTEN_BOOKS,
    "members": HANDWRITTEN_MEMBERS,
    "loans": [
        {"member_id": "M0001", "isbn": "9780132350884", "borrow_date": "2026-06-01",
         "due_date": "2026-06-15", "return_date": "2026-06-10"},
        {"member_id": "M0002", "isbn": "9780201633610", "borrow_date": "2026-06-01",
         "due_date": "2026-06-15", "return_date": "2026-06-20"},
        {"member_id": "M0003", "isbn": "9780262033848", "borrow_date": "2026-06-05",
         "due_date": "2026-07-03", "return_date": None},
    ],
}
