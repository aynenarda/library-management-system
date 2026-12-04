# Library Management System – AI-assisted test suite

CMPE 411 term project, topic **36**: *A library management system (your own small version)*
with AI element **G: synthetic books, members and loans with Faker**.

* **Application under test:** a small Python library system (books, members, loans, late fees,
  search) with a Flask REST API. Rules are listed in [REQUIREMENTS.md](REQUIREMENTS.md).
* **AI element:** a Faker-based generator of realistic and edge-case Turkish/English data, checked
  for validity, variety and privacy ([datagen/](datagen/)).
* **Tests:** 233 automated test cases (pytest) at four levels: unit, API, end-to-end, synthetic data.

## Install and run (under 5 minutes)

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Expected result: `233 passed`.

More commands:

| Command | What it does |
|---|---|
| `pytest -m unit` / `-m api` / `-m e2e` / `-m data` | run one test level only |
| `pytest --cov=library --cov-branch` | tests with branch coverage |
| `python -m datagen.report` | generate data (seed 42) and write a quality report to `reports/` |
| `python -m datagen.report --seed 7 --books 200 --members 80 --loans 500` | another data set |
| `python -m datagen.report --naive` | reproduce the naive generator (ignores the overdue rule) |
| `python -m datagen.report --old-search` | reproduce the Turkish "I" search defect |
| `python tools/mutation_check.py` | hand-made mutation test, 20 mutants (about 2 minutes) |
| `python -m library.api` | start the REST API on http://127.0.0.1:5000 |
| `pip install -r report/requirements.txt` then `python report/figures.py` and `python report/build_report.py --student-number <no>` | rebuild the report from the course template into `report/out/` |

## Project structure

```
library/                 application under test
  validators.py          input rules R1, R2
  rules.py               loan limit, loan period, late fee, decision table (R3-R6)
  models.py              Book, Member, Loan (Loan = state machine, R7)
  service.py             LibraryService: borrow, return, renew, search (R8)
  api.py                 Flask REST API
datagen/                 AI element G (synthetic data)
  generator.py           Faker generator: books, members, loan history (seeded)
  edge_cases.py          Faker data placed exactly on the requirement boundaries
  scenarios.py           Faker loan scenarios, including requests that must be rejected
  spec.py                requirement numbers typed by hand = independent test oracle
  loader.py              replays a data set or a scenario through the real system (oracle)
  quality.py             validity, variety, privacy, boundary checks
  baseline.py            hand-written data used for comparison and as test fixtures
  report.py              command line report
tests/
  unit/                  validators, rules, loan states, service
  api/                   HTTP requests via the Flask test client
  e2e/                   complete librarian journeys through the API
  data/                  tests of the generator + tests driven by synthetic data and scenarios
tools/mutation_check.py  small mutation test: are the tests able to fail?
docs/test_design.md      test design techniques and traceability to requirements
docs/evaluation.md       critical evaluation of the AI element (with numbers)
reports/                 generated reports (data quality, mutation results)
report/                  scripts that build the project report (Word) from the course template
```

## Test levels and numbers

| Level | Folder | Test functions | Test cases (with parametrize) |
|---|---|---|---|
| Unit | `tests/unit` | 36 | 101 |
| API | `tests/api` | 15 | 18 |
| End-to-end | `tests/e2e` | 3 | 3 |
| Synthetic data | `tests/data` | 21 | 111 |
| **Total** | | **75** | **233** |

Branch coverage of `library/`: **97 %** (unit + API + e2e alone: 97 %; synthetic data tests alone: 69 %).

## Test design techniques

Equivalence partitioning, boundary value analysis, a decision table and state transition testing.
See [docs/test_design.md](docs/test_design.md).

## Key findings

* The synthetic Turkish names found a **real defect**: searching `YILDIRIM` did not find `Yıldırım`
  (Python's `casefold()` does not know Turkish I/ı/İ/i). None of the 117 hand-written tests found it.
* The first data tests took the expected values from the code itself, so they killed only
  **7 of 14** mutants. With an independent oracle (`datagen/spec.py`) they killed **11 of 14**, and
  with the rejected-loan scenarios (`datagen/scenarios.py`) **14 of 14**. On six mutants written
  *after* the scenarios they kill **5 of 6**; the hand-written tests kill all 20.
* Faker alone hit only 3 of 12 boundary targets; with `edge_cases.py` all 12.

Details: [docs/evaluation.md](docs/evaluation.md).
