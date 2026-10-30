"""REST API on top of LibraryService (Flask).

Run the server:   python -m library.api      (then open http://127.0.0.1:5000/books)

Dates are sent as "YYYY-MM-DD" in a "date" field. If no date is sent, today is used.
"""

from datetime import date

from flask import Flask, jsonify, request

from library.errors import BusinessRuleError, LibraryError, NotFoundError, ValidationError
from library.service import LibraryService

STATUS_CODES = {ValidationError: 400, NotFoundError: 404, BusinessRuleError: 409}


def _body() -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("INVALID_BODY", "Request body must be a JSON object")
    return data


def _required(data: dict, *fields):
    missing = [f for f in fields if f not in data]
    if missing:
        raise ValidationError("MISSING_FIELD", f"Missing field(s): {', '.join(missing)}")
    return [data[f] for f in fields]


def _date(data: dict) -> date:
    value = data.get("date")
    if value is None:
        return date.today()
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValidationError("INVALID_DATE", "date must be in YYYY-MM-DD format")


def create_app(service: LibraryService | None = None) -> Flask:
    app = Flask(__name__)
    svc = service or LibraryService()
    app.config["SERVICE"] = svc

    @app.errorhandler(LibraryError)
    def handle_library_error(error: LibraryError):
        status = STATUS_CODES.get(type(error), 400)
        return jsonify({"error": error.code, "message": error.message}), status

    # ---------- books ----------
    @app.post("/books")
    def add_book():
        data = _body()
        isbn, title, author, year = _required(data, "isbn", "title", "author", "year")
        book = svc.add_book(isbn, title, author, year, data.get("copies", 1))
        return jsonify(book.to_dict()), 201

    @app.get("/books")
    def search_books():
        return jsonify([b.to_dict() for b in svc.search_books(request.args.get("q", ""))])

    @app.get("/books/<isbn>")
    def get_book(isbn):
        return jsonify(svc.get_book(isbn).to_dict())

    # ---------- members ----------
    @app.post("/members")
    def add_member():
        data = _body()
        name, email = _required(data, "name", "email")
        member = svc.add_member(name, email, data.get("member_type", "student"))
        return jsonify(member.to_dict()), 201

    @app.get("/members/<member_id>")
    def get_member(member_id):
        return jsonify(svc.get_member(member_id).to_dict())

    @app.get("/members/<member_id>/loans")
    def member_loans(member_id):
        svc.get_member(member_id)  # 404 if the member does not exist
        today = date.today()
        return jsonify([loan.to_dict(today) for loan in svc.loans_of(member_id)])

    # ---------- loans ----------
    @app.post("/loans")
    def borrow():
        data = _body()
        member_id, isbn = _required(data, "member_id", "isbn")
        today = _date(data)
        loan = svc.borrow(member_id, isbn, today)
        return jsonify(loan.to_dict(today)), 201

    @app.post("/loans/<loan_id>/return")
    def return_book(loan_id):
        data = request.get_json(silent=True) or {}
        today = _date(data)
        fee = svc.return_book(loan_id, today)
        return jsonify({"fee": fee, "loan": svc.get_loan(loan_id).to_dict(today)})

    @app.post("/loans/<loan_id>/renew")
    def renew(loan_id):
        data = request.get_json(silent=True) or {}
        today = _date(data)
        return jsonify(svc.renew(loan_id, today).to_dict(today))

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
