# Requirements of the library system

Every test refers to one of these IDs. The numbers are also copied (by hand) into
`datagen/spec.py`, which the synthetic-data tests use as their oracle.

## R1 Books
| ID | Rule |
|---|---|
| R1.1 | The ISBN is an ISBN-13: 13 digits (hyphens and spaces are allowed and removed) with a correct check digit. Two books cannot have the same ISBN. |
| R1.2 | The title has 1 to 200 characters (after removing spaces at both ends). |
| R1.3 | The author name follows the name rule R2.1. |
| R1.4 | The publication year is a whole number from 1450 to the current year. |
| R1.5 | A book has 1 to 20 copies. |

## R2 Members
| ID | Rule |
|---|---|
| R2.1 | The name has 2 to 100 characters: letters of any alphabet (Turkish letters included), spaces, apostrophes, hyphens and dots. No digits or other symbols. |
| R2.2 | The e-mail address has a valid format (ASCII letters, digits and `._%+-` before the `@`). |
| R2.3 | The member type is `student` or `staff`. |
| R2.4 | Two members cannot have the same e-mail address (upper/lower case does not matter). |

## R3 Loan limit
A student may hold at most **3** books at the same time; a staff member at most **10**.

## R4 Loan period
A student keeps a book for **14** days, a staff member for **28** days. Due date = borrow date + loan period.

## R5 Borrow permission (decision table)
A member may borrow a book only if **all** of these hold, checked in this order; the first failing
condition is the reason given:
1. the member is active (else `MEMBER_INACTIVE`),
2. the member has no overdue loan (else `HAS_OVERDUE`),
3. the member is under the loan limit of R3 (else `LIMIT_REACHED`),
4. at least one copy is available (else `NOT_AVAILABLE`).

## R6 Late fee
**2 TL** for every day after the due date, at most **50 TL**. Returning on or before the due date costs nothing.

## R7 Loan life cycle (state machine)
| ID | Rule |
|---|---|
| R7.1 | A new loan is `ACTIVE`. It becomes `OVERDUE` on the day after the due date (the due date itself is still `ACTIVE`). |
| R7.2 | Returning an `ACTIVE` or `OVERDUE` loan makes it `RETURNED` and charges the fee of R6. `RETURNED` is final. A return date before the borrow date is invalid. |
| R7.3 | An `ACTIVE` loan can be renewed **once**; the due date moves forward by one loan period. `OVERDUE` and `RETURNED` loans cannot be renewed. |

## R8 Search
Searching for books looks at title and author and ignores upper/lower case, **including the Turkish
letters I/ı and İ/i** (searching `YILDIRIM` finds `Yıldırım`). An empty search returns all books.

## API error codes
| HTTP status | Meaning |
|---|---|
| 400 | Invalid input (validation error, missing field, bad date, no JSON body) |
| 404 | Unknown book, member or loan |
| 409 | Valid input but a library rule forbids it (R3, R5, R7, duplicates) |
