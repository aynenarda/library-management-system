# Test design

Four techniques from the course are used. Each table below shows the requirement,
the derived test values and the test function that implements them.

## 1. Equivalence partitioning (EP)

The input space is split into classes that the system should treat the same way.
One representative value per class is enough.

| Requirement | Valid classes | Invalid classes | Test function |
|---|---|---|---|
| R1.1 ISBN-13 | digits only; with hyphens; with spaces | wrong check digit; 12 digits; 14 digits; letter; empty | `tests/unit/test_validators.py::test_isbn_equivalence_classes` |
| R2.1 name | Turkish letters; İ and ı; apostrophe + hyphen; dots | digit; symbol `@` | `test_validators.py::test_name_partitions_and_boundaries` |
| R2.2 e-mail | normal; with `+`; sub-domain | no `@`; no TLD; no local part; space; non-ASCII | `test_validators.py::test_email_partitions` |
| R2.3 member type | `student`; `staff` | any other text | `test_validators.py::test_member_type_partitions` |
| R1.4 year type | int | string, float, bool, None | `test_validators.py::test_year_wrong_type_is_rejected` |
| R6 late fee | on time (0) / per day (1–24) / capped (≥25) | negative | `tests/unit/test_rules.py::test_late_fee_boundaries` |

## 2. Boundary value analysis (BVA)

For every range, the values on, just below and just above each boundary are tested.

| Requirement | Range | Test values | Test function |
|---|---|---|---|
| R1.4 year | [1450, 2026] | 1449, 1450, 1451, 2025, 2026, 2027 | `test_validators.py::test_year_boundaries` |
| R1.2 title length | [1, 200] | 0, 1, 2, 199, 200, 201 | `test_validators.py::test_title_length_boundaries` |
| R1.5 copies | [1, 20] | 0, 1, 2, 19, 20, 21 | `test_validators.py::test_copies_boundaries` |
| R2.1 name length | [2, 100] | 1, 2, 100, 101 | `test_validators.py::test_name_partitions_and_boundaries` |
| R1.1 ISBN length | exactly 13 | 12, 13, 14 | `test_validators.py::test_isbn_equivalence_classes` |
| R6 late fee | 0 / 1..24 / ≥25 days | 0, 1, 2, 24, 25, 26, 365 → 0, 2, 4, 48, 50, 50, 50 TL | `test_rules.py::test_late_fee_boundaries` |
| R3 student limit | ≤ 3 loans | 3rd loan OK, 4th rejected | `tests/unit/test_service.py::test_student_can_hold_3_loans_but_not_4` |
| R3 staff limit | ≤ 10 loans | 10th OK, 11th rejected | `test_service.py::test_staff_limit_is_10` |
| R7.1 overdue | due date | due date → ACTIVE, due + 1 → OVERDUE | `tests/unit/test_loan_states.py::test_active_until_due_date_then_overdue` |

The synthetic edge-case data (`datagen/edge_cases.py`) repeats the R1/R2 boundaries with
Faker-generated values around them: `tests/data/test_generator_quality.py::test_edge_case_books_are_accepted`
(9 cases on the boundary) and `::test_invalid_edge_case_books_are_rejected` (9 cases just outside).

## 3. Decision table (R5 – may the member borrow?)

4 conditions → 2⁴ = 16 combinations, collapsed to 5 rules with "–" (does not matter):

| Condition / action | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| Member active | N | Y | Y | Y | Y |
| Has an overdue loan | – | Y | N | N | N |
| Under the loan limit | – | – | N | Y | Y |
| Copy available | – | – | – | N | Y |
| **Result** | MEMBER_INACTIVE | HAS_OVERDUE | LIMIT_REACHED | NOT_AVAILABLE | OK |

* `tests/unit/test_rules.py::test_borrow_decision_table` – one test case per rule (5).
* `tests/unit/test_rules.py::test_decision_table_is_complete_for_all_16_combinations` – expands every
  "–" and checks that each of the 16 combinations matches exactly one rule (the table is complete and
  has no contradictions).
* Each rule is also tested through the service: `test_service.py::test_inactive_member_cannot_borrow` (R1),
  `::test_member_with_overdue_loan_cannot_borrow` (R2), `::test_student_can_hold_3_loans_but_not_4` (R3),
  `::test_last_copy_then_not_available` (R4).

## 4. State transition testing (R7 – loan life cycle)

```
            borrow                 return (fee 0)
   (start) -------> ACTIVE ---------------------------> RETURNED (final)
                    |  ^  \                                ^
         renew once |__|   \ day after due date            | return (fee > 0)
                            v                              |
                           OVERDUE ------------------------+
```

| # | From | Event | To / result | Test function (`tests/unit/test_loan_states.py`) |
|---|---|---|---|---|
| T1 | – | borrow | ACTIVE | `test_new_loan_is_active` |
| T2 | ACTIVE | date passes due date | OVERDUE | `test_active_until_due_date_then_overdue` |
| T3 | ACTIVE | return | RETURNED, fee 0 | `test_active_to_returned_on_time_without_fee` |
| T4 | OVERDUE | return | RETURNED, fee 6 TL | `test_overdue_to_returned_with_fee` |
| T5 | ACTIVE | renew | ACTIVE, due + 14 days | `test_active_renew_stays_active_with_later_due_date` |
| X1 | RETURNED | return | error ALREADY_RETURNED | `test_returned_loan_cannot_be_returned_again` |
| X2 | RETURNED | renew | error ALREADY_RETURNED | `test_returned_loan_cannot_be_renewed` |
| X3 | OVERDUE | renew | error LOAN_OVERDUE | `test_overdue_loan_cannot_be_renewed` |
| X4 | ACTIVE (renewed once) | renew | error RENEWAL_LIMIT | `test_second_renewal_is_rejected` |
| X5 | ACTIVE | return before borrow date | error, state unchanged | `test_return_before_borrow_date_is_rejected` |

All 5 valid transitions and 5 invalid ones are covered. The e2e test
`tests/e2e/test_library_journeys.py::test_journey_borrow_renew_return_late_then_borrow_again` walks the
path ACTIVE → renew → OVERDUE → RETURNED through the API.

The synthetic scenarios in `datagen/scenarios.py` repeat several of these transitions with
Faker data and random member types (`tests/data/test_scenarios.py`): T3/T4 with the late-fee
boundaries, T5 + X4 (`renew_twice`), X3 (`renew_overdue`) and X1 (`return_twice`).

## 5. Metamorphic relation (R8 – search)

There is no simple expected list for "search 100 random books", so a relation is used instead:
*searching the UPPER-case or lower-case form of a title or author must still find that book*.
Implemented in `datagen/quality.py::search_case_mismatches`, tested on 4 synthetic data sets in
`tests/data/test_synthetic_replay.py::test_search_finds_every_book_in_upper_and_lower_case`.

## Traceability: requirement → tests

| Requirement | Unit | API | E2E | Data |
|---|---|---|---|---|
| R1 books | test_validators (ISBN, title, year, copies), test_service (duplicate ISBN) | test_add_invalid_book_returns_400, test_add_duplicate_book_returns_409 | – | edge-case books, validity |
| R2 members | test_validators (name, e-mail, type), test_service (duplicate e-mail) | test_add_member_* | – | edge-case members, privacy |
| R3 loan limit | test_student_can_hold_3_loans_but_not_4, test_staff_limit_is_10 | – | test_journey_student_reaches_loan_limit… | test_no_member_exceeds_the_loan_limit, scenario `loan_limit` |
| R4 loan period | test_loan_period_depends_on_member_type | test_borrow_returns_201_with_due_date | journey 1 | test_due_dates_and_fees_follow_the_rules |
| R5 decision table | test_borrow_decision_table, 16 combinations, service tests | test_borrow_unavailable_book_returns_409 | journeys 2 and 3 | replay validity (HAS_OVERDUE), scenarios `overdue_blocks`, `no_copy_left`, `inactive_member` |
| R6 late fee | test_late_fee_boundaries | test_late_return_returns_fee | journeys 1 and 2 | test_due_dates_and_fees_follow_the_rules, scenario `late_fee` (0, 1, 24, 25, 26 days + random) |
| R7 life cycle | test_loan_states (10 tests) | test_renew_twice_returns_409… | journey 1 | scenarios `renew_twice`, `renew_overdue`, `return_twice` |
| R8 search | test_search_is_case_insensitive, test_search_handles_turkish_i_letters | test_search_books_by_query | – | metamorphic search test |
