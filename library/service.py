"""LibraryService: the core of the application. It keeps everything in memory.

All methods that depend on time take a `today` argument instead of reading
the clock. This keeps tests deterministic (no flaky tests at midnight).
"""

from datetime import date, timedelta

from library import validators as v
from library.errors import BusinessRuleError, NotFoundError
from library.models import OVERDUE, Book, Loan, Member
from library.rules import LOAN_DAYS, MAX_LOANS, borrow_decision


def normalize_text(text: str) -> str:
    """R8: lower-case text for case-insensitive search.

    Turkish has four 'i' letters: I, ı, İ, i. Plain casefold() turns "YILDIRIM"
    into "yildirim", which does not match "yıldırım" (defect found by the
    synthetic Turkish data, see docs/evaluation.md). So all four are folded to 'i'.
    Python's "İ".lower() gives "i" + an invisible combining dot (U+0307),
    so that dot is removed as well.
    """
    for letter in ("İ", "I", "ı"):
        text = text.replace(letter, "i")
    return text.casefold().replace("̇", "")


class LibraryService:
    def __init__(self):
        self.books: dict[str, Book] = {}
        self.members: dict[str, Member] = {}
        self.loans: dict[str, Loan] = {}
        self._next_member = 1
        self._next_loan = 1

    # ---------- books ----------
    def add_book(self, isbn, title, author, year, copies=1, current_year=None) -> Book:
        isbn = v.normalize_isbn(isbn)
        if isbn in self.books:
            raise BusinessRuleError("DUPLICATE_ISBN", "A book with this ISBN already exists")
        copies = v.validate_copies(copies)
        book = Book(isbn=isbn,
                    title=v.validate_title(title),
                    author=v.validate_name(author, "author"),
                    year=v.validate_year(year, current_year),
                    copies_total=copies,
                    copies_available=copies)
        self.books[isbn] = book
        return book

    def get_book(self, isbn) -> Book:
        key = isbn.replace("-", "").replace(" ", "") if isinstance(isbn, str) else isbn
        if key not in self.books:
            raise NotFoundError("BOOK_NOT_FOUND", f"No book with ISBN {isbn}")
        return self.books[key]

    def search_books(self, query: str) -> list[Book]:
        """R8: case-insensitive search in title and author. Empty query returns all books."""
        q = normalize_text(query or "")
        return [b for b in self.books.values()
                if q in normalize_text(b.title) or q in normalize_text(b.author)]

    # ---------- members ----------
    def add_member(self, name, email, member_type="student", member_id=None) -> Member:
        name = v.validate_name(name)
        email = v.validate_email(email)
        member_type = v.validate_member_type(member_type)
        if any(m.email.lower() == email.lower() for m in self.members.values()):
            raise BusinessRuleError("DUPLICATE_EMAIL", "This e-mail is already registered")  # R2.4
        if member_id is None:
            member_id = f"M{self._next_member:04d}"
            self._next_member += 1
        if member_id in self.members:
            raise BusinessRuleError("DUPLICATE_MEMBER_ID", "This member id already exists")
        member = Member(member_id=member_id, name=name, email=email, member_type=member_type)
        self.members[member_id] = member
        return member

    def get_member(self, member_id) -> Member:
        if member_id not in self.members:
            raise NotFoundError("MEMBER_NOT_FOUND", f"No member with id {member_id}")
        return self.members[member_id]

    def deactivate_member(self, member_id) -> Member:
        member = self.get_member(member_id)
        member.active = False
        return member

    # ---------- loans ----------
    def get_loan(self, loan_id) -> Loan:
        if loan_id not in self.loans:
            raise NotFoundError("LOAN_NOT_FOUND", f"No loan with id {loan_id}")
        return self.loans[loan_id]

    def loans_of(self, member_id) -> list[Loan]:
        return [loan for loan in self.loans.values() if loan.member_id == member_id]

    def open_loans_of(self, member_id) -> list[Loan]:
        return [loan for loan in self.loans_of(member_id) if loan.return_date is None]

    def borrow(self, member_id, isbn, today: date) -> Loan:
        """R3, R4, R5: check the decision table, then create a loan."""
        member = self.get_member(member_id)
        book = self.get_book(isbn)
        open_loans = self.open_loans_of(member_id)
        decision = borrow_decision(
            member_active=member.active,
            has_overdue=any(loan.status(today) == OVERDUE for loan in open_loans),
            under_limit=len(open_loans) < MAX_LOANS[member.member_type],
            copy_available=book.copies_available > 0,
        )
        if decision != "OK":
            raise BusinessRuleError(decision, f"Borrowing is not allowed: {decision}")
        loan = Loan(loan_id=f"L{self._next_loan:05d}",
                    member_id=member_id,
                    isbn=book.isbn,
                    member_type=member.member_type,
                    borrow_date=today,
                    due_date=today + timedelta(days=LOAN_DAYS[member.member_type]))
        self._next_loan += 1
        book.copies_available -= 1
        self.loans[loan.loan_id] = loan
        return loan

    def return_book(self, loan_id, today: date) -> int:
        """R6, R7: return a book and get the late fee in TL."""
        loan = self.get_loan(loan_id)
        fee = loan.mark_returned(today)
        self.books[loan.isbn].copies_available += 1
        return fee

    def renew(self, loan_id, today: date) -> Loan:
        """R7.3: renew a loan once, if it is not overdue."""
        loan = self.get_loan(loan_id)
        loan.renew(today)
        return loan

