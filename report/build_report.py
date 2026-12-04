"""Build the project report from the course template (Word), then export it to PDF.

Usage (from the repository root, after `python report/figures.py`):
    python report/build_report.py --student-number 123456789 [--date "11 December 2026"]
        [--template ../Project_Report_Template.docx]

The student number is passed on the command line so it is not stored in the public repository.
Output: report/out/Project_Report.docx (export to PDF with Word: File > Save As > PDF).
"""

import argparse
import copy
import json
import sys
from datetime import date
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report" / "out"
sys.path.insert(0, str(ROOT))
from datagen.scenarios import generate_scenarios  # noqa: E402

NAME = "Kadir Arda Özsoy"
REPO = "https://github.com/aynenarda/library-management-system"

args = argparse.ArgumentParser()
args.add_argument("--student-number", default="[student number]")
args.add_argument("--date", default=date.today().strftime("%d %B %Y").lstrip("0"))
args.add_argument("--template", default=str(ROOT.parent / "Project_Report_Template.docx"))
args = args.parse_args()

d = docx.Document(args.template)
body = d.element.body
children = list(body.iterchildren())
paras = [c for c in children if c.tag == qn("w:p")]
tables = [c for c in children if c.tag == qn("w:tbl")]
cover_tbl, sample_tbl = tables[0], copy.deepcopy(tables[1])
bullet_ppr = copy.deepcopy(next(p for p in paras if "Which test levels" in "".join(p.itertext())).find(qn("w:pPr")))
heading_ppr = copy.deepcopy(next(p for p in paras if "".join(p.itertext()).startswith("1. Application"))
                            .find(qn("w:pPr")))

# ---- title block and cover table (kept from the template) ----
docx.text.paragraph.Paragraph(paras[1], d).runs[0].text = "Project Report"
subtitle = docx.text.paragraph.Paragraph(paras[2], d)
subtitle.runs[0].text = "Library management system: an AI-assisted test suite with synthetic data"
for run in subtitle.runs[1:]:
    run.text = ""
cover = docx.table.Table(cover_tbl, d)
values = [f"{NAME}, {args.student_number}",
          "Own small library management system (Python, Flask REST API), topic 36",
          "G: synthetic books, members and loans with Faker",
          REPO,
          args.date]
for row, value in zip(cover.rows[1:], values):
    p = row.cells[1].paragraphs[0]
    for run in p.runs:
        run.text = ""
    p.add_run(value)

# ---- remove the template's guidance after the cover table (keep sectPr) ----
after = False
for c in children:
    if c is cover_tbl:
        after = True
    elif after and c.tag != qn("w:sectPr"):
        body.remove(c)

counters = {"Table": 0, "Figure": 0}


def para(text="", bold_prefix=None, italic=False, size=None):
    p = d.add_paragraph()
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    run = p.add_run(text)
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(6)
    return p


def heading(text):
    p = d.add_paragraph()
    p._p.insert(0, copy.deepcopy(heading_ppr))
    p.add_run(text)
    p.paragraph_format.keep_with_next = True


def sub(text):
    p = d.add_paragraph()
    run = p.add_run(text)
    run.bold = True
    run.font.color.rgb = RGBColor(0x14, 0x21, 0x3D)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True


def bullet(text, bold_prefix=None):
    p = d.add_paragraph()
    p._p.insert(0, copy.deepcopy(bullet_ppr))
    if bold_prefix:
        p.add_run(bold_prefix).bold = True
    p.add_run(text)


def code(text):
    p = d.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.space_after = Pt(6)
    ppr = p._p.get_or_add_pPr()
    ppr.append(ppr.makeelement(qn("w:shd"), {qn("w:val"): "clear", qn("w:color"): "auto", qn("w:fill"): "EEEEEE"}))
    lines = text.split("\n")
    for i, line in enumerate(lines):
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)
        if i < len(lines) - 1:
            run.add_break()


def caption(kind, text):
    counters[kind] += 1
    p = d.add_paragraph()
    run = p.add_run(f"{kind} {counters[kind]}. ")
    run.bold = True
    run.font.size = Pt(9.5)
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(9.5)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = kind == "Table"  # never leave a table caption alone at a page end
    if kind == "Figure":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER


def table(headers, rows, widths=None, cap=None, font=9.5):
    """A table in the template's style (navy header row, thin borders)."""
    if cap:
        caption("Table", cap)
    t = copy.deepcopy(sample_tbl)
    header_tr, body_tr = t.findall(qn("w:tr"))[:2]
    for tr in t.findall(qn("w:tr")):
        t.remove(tr)
    widths = widths or [1] * len(headers)
    widths = [int(9026 * w / sum(widths)) for w in widths]
    grid = t.find(qn("w:tblGrid"))
    for g in list(grid):
        grid.remove(g)
    for w in widths:
        grid.append(grid.makeelement(qn("w:gridCol"), {qn("w:w"): str(w)}))

    def make_row(template_tr, cells, bold=False):
        tr = copy.deepcopy(template_tr)
        tcs = tr.findall(qn("w:tc"))
        for tc in tcs:
            tr.remove(tc)
        for value, w in zip(cells, widths):
            tc = copy.deepcopy(tcs[0])
            tc.find(qn("w:tcPr")).find(qn("w:tcW")).set(qn("w:w"), str(w))
            p = tc.find(qn("w:p"))
            for r in p.findall(qn("w:r")):
                p.remove(r)
            run = docx.text.paragraph.Paragraph(p, d).add_run(str(value))
            run.font.size = Pt(font)
            if template_tr is header_tr:
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            elif bold:
                run.bold = True
            tr.append(tc)
        return tr

    t.append(make_row(header_tr, headers))
    for row in rows:
        t.append(make_row(body_tr, row, bold=str(row[0]).startswith("Total")))
    body.insert(len(body) - 1, t)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def figure(name, width_cm, cap):
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(OUT / name), width=Cm(width_cm))
    caption("Figure", cap)


# ================================================================ 1
heading("1. Application under test")
para("The application under test is a small library management system that I wrote in Python for this project "
     "(topic 36). It manages books, members and loans. A librarian can add books (ISBN-13, title, author, year, "
     "number of copies) and members (name, e-mail, student or staff), lend a book, renew a loan once, take a book "
     "back and search the catalogue. It applies the library rules: a loan limit (3 books for students, 10 for staff), "
     "a loan period (14 or 28 days), a late fee of 2 TL per day capped at 50 TL, and \"no new loan while a loan is "
     "overdue\". The rules are written as numbered requirements R1 to R8 in REQUIREMENTS.md, so every test can be "
     "traced back to a rule. The logic is exposed through a Flask REST API (for example POST /loans, "
     "POST /loans/<id>/return, GET /books?q=).")
para("I chose this topic because the rules have many numeric limits and clear states, which suit the test design "
     "techniques of the course, and because a library holds personal data (names, e-mail addresses), which makes "
     "privacy-aware synthetic data a meaningful AI element. In scope: input validation, business rules, the loan "
     "life cycle, search and the REST API. Out of scope: a user interface, log-in and authorization, a real "
     "database (data is kept in memory), concurrency and performance.")
figure("fig1_architecture.png", 15.5,
       "Architecture: the generator feeds data and scenarios through the replay loader into the real service; "
       "the tests use the API, the service and an independent oracle (spec.py).")

# ================================================================ 2
heading("2. Test strategy")
sub("Test levels")
bullet(" validators, rules, the loan state machine and LibraryService are tested in isolation. These tests are "
       "fast (under 1 s for 101 cases) and point directly at the faulty function.", "Unit level:")
bullet(" real HTTP requests to the Flask app through its test client (no server needed). They check status codes "
       "(201, 400, 404, 409), JSON bodies and error codes, i.e. the contract a client sees.", "API level:")
bullet(" three complete librarian journeys through the API (borrow, renew, late return, borrow again; overdue "
       "blocks borrowing; loan limit reached and freed). They check that the parts work together.",
       "End-to-end level:")
bullet(" the generator itself is tested (validity, variety, privacy); hundreds of generated records are replayed "
       "through the system to check invariants; and 48 generated scenarios check requests that must succeed or be "
       "rejected.", "Synthetic-data level:")
para("All time-dependent methods take a 'today' argument instead of reading the clock, so no test depends on the "
     "real date. Every test gets a fresh service or client from a fixture, so tests are independent of each other.")
sub("Quality characteristics")
para("The main focus is functional suitability: correct fees, limits, dates and states, and correct input "
     "validation. Two further characteristics are covered on a small scale: privacy, which is part of security "
     "(the test data must not contain real personal data), and the internationalisation side of usability "
     "(Turkish names and search). Performance, reliability under load and security of the API (authentication, "
     "injection) are not covered.")
sub("Risks")
table(["Risk", "Impact", "Covered by"], [
    ["Wrong fee at a boundary (day 25 cap, day 0)", "Member over- or under-charged",
     "BVA unit tests, data invariants, late-fee scenarios"],
    ["Loan allowed although a rule forbids it", "Books lost, unfair use", "Decision table, e2e journeys, scenarios"],
    ["Invalid state change (renew after return)", "Corrupt loan history", "State transition tests, scenarios"],
    ["Bad input accepted (wrong ISBN, year 2099)", "Corrupt catalogue", "EP/BVA validator tests, API 400 tests"],
    ["Turkish names not found by search", "Librarian cannot find a book", "Synthetic Turkish data + metamorphic test"],
    ["Real personal data in test data", "Privacy breach", "Privacy checks on generated data"],
    ["Concurrency, load, authentication", "-", "Not covered (out of scope)"],
], widths=[3.2, 2.4, 3.2], cap="Main risks and how they are covered.")

# ================================================================ 3
heading("3. Test design")
para("Four techniques from the course are applied. The full tables are in docs/test_design.md; the most "
     "important rows are shown here.")
sub("3.1 Equivalence partitioning and boundary value analysis")
para("For each input rule I split the values into valid and invalid classes and took one representative per class. "
     "For each range I tested the values on, just below and just above each boundary. The late fee (R6) has three "
     "partitions: on time (0 days), charged per day (1 to 24 days) and capped (25 days or more).")
table(["Requirement", "Technique", "Test values", "Test function"], [
    ["R1.4 year in [1450, current year]", "BVA", "1449, 1450, 1451, 2025, 2026, 2027", "test_year_boundaries"],
    ["R1.2 title has 1-200 characters", "BVA", "0, 1, 2, 199, 200, 201", "test_title_length_boundaries"],
    ["R1.5 copies in [1, 20]", "BVA", "0, 1, 2, 19, 20, 21", "test_copies_boundaries"],
    ["R2.1 name 2-100 characters, letters only", "EP + BVA",
     "length 1, 2, 100, 101; Turkish letters; İ/ı; apostrophe; digit; '@'", "test_name_partitions_and_boundaries"],
    ["R1.1 ISBN-13 with check digit", "EP",
     "valid, with hyphens, with spaces, wrong check digit, 12 and 14 digits, letter, empty",
     "test_isbn_equivalence_classes"],
    ["R2.2 e-mail format", "EP", "normal, '+', sub-domain; no '@', no TLD, space, non-ASCII",
     "test_email_partitions"],
    ["R6 fee 2 TL/day, max 50 TL", "EP + BVA", "0, 1, 2, 24, 25, 26, 365 days -> 0, 2, 4, 48, 50, 50, 50 TL; -1",
     "test_late_fee_boundaries"],
    ["R3 student limit 3, staff 10", "BVA", "3rd loan OK, 4th rejected; 10th OK, 11th rejected",
     "test_student_can_hold_3_loans_but_not_4, test_staff_limit_is_10"],
], widths=[2.6, 1.3, 3.2, 2.9], cap="Equivalence partitions and boundary values (unit tests in tests/unit/).",
    font=8.5)
sub("3.2 Decision table (R5: may this member borrow this book?)")
para("Four conditions give 2^4 = 16 combinations. Because the conditions are checked in a fixed order, the table "
     "collapses to five rules with 'does not matter' (-) cells:")
table(["Condition / action", "R1", "R2", "R3", "R4", "R5"], [
    ["Member active", "N", "Y", "Y", "Y", "Y"],
    ["Has an overdue loan", "-", "Y", "N", "N", "N"],
    ["Under the loan limit", "-", "-", "N", "Y", "Y"],
    ["Copy available", "-", "-", "-", "N", "Y"],
    ["Result", "MEMBER_INACTIVE", "HAS_OVERDUE", "LIMIT_REACHED", "NOT_AVAILABLE", "OK"],
], widths=[2.6, 1.6, 1.5, 1.6, 1.7, 0.8], cap="Decision table for borrowing.", font=8.5)
para("test_borrow_decision_table has one case per rule. test_decision_table_is_complete_for_all_16_combinations "
     "expands every '-' cell and checks that each of the 16 combinations matches exactly one rule, so the table is "
     "complete and free of contradictions. Each rule is also exercised through the service (for example "
     "test_member_with_overdue_loan_cannot_borrow), the API and the synthetic scenarios.")
sub("3.3 State transition testing (R7: loan life cycle)")
figure("fig2_states.png", 14.5, "State diagram of a loan.")
table(["Transition", "Expected", "Test function (tests/unit/test_loan_states.py)"], [
    ["ACTIVE -> (due date) / (due date + 1)", "ACTIVE / OVERDUE", "test_active_until_due_date_then_overdue"],
    ["ACTIVE -> return on time", "RETURNED, fee 0", "test_active_to_returned_on_time_without_fee"],
    ["OVERDUE -> return 3 days late", "RETURNED, fee 6 TL", "test_overdue_to_returned_with_fee"],
    ["ACTIVE -> renew", "ACTIVE, due + 14 days", "test_active_renew_stays_active_with_later_due_date"],
    ["RETURNED -> return / renew", "ALREADY_RETURNED", "test_returned_loan_cannot_be_returned_again / _renewed"],
    ["OVERDUE -> renew", "LOAN_OVERDUE", "test_overdue_loan_cannot_be_renewed"],
    ["ACTIVE (renewed) -> renew", "RENEWAL_LIMIT", "test_second_renewal_is_rejected"],
    ["ACTIVE -> return before borrow date", "error, state unchanged", "test_return_before_borrow_date_is_rejected"],
], widths=[3.0, 2.2, 4.0], cap="Valid and invalid transitions.", font=8.5)
sub("3.4 Metamorphic relation for search (R8)")
para("For 100 random books there is no simple list of expected search results, so I used a relation instead: "
     "searching the upper-case or lower-case form of a title or author must still find that book. This relation "
     "is checked on every generated book (datagen/quality.py, search_case_mismatches).")

# ================================================================ 4
heading("4. Automation")
sub("Frameworks and tools")
bullet(" the standard Python test framework; parametrize turns each design table into one test function, "
       "fixtures give every test a fresh state, and markers (unit, api, e2e, data) select a level [3].", "pytest 9:")
bullet(" a small, well-known web framework; its test client sends real requests to the app without starting a "
       "server, which makes API tests fast and stable [4].", "Flask 3:")
bullet(" the synthetic data library required by the topic; it has a Turkish locale [2].", "Faker 40:")
bullet(" branch coverage.", "pytest-cov:")
bullet(" a hand-made mutation script (tools/mutation_check.py) because common mutation tools do not run well on "
       "Windows; it applies 20 small bugs one at a time and runs each group of tests.", "Mutation check:")
bullet(" a GitHub Actions workflow runs the suite on every push.", "CI:")
sub("Project structure")
code("library/      application: validators.py, rules.py, models.py, service.py, api.py\n"
     "datagen/      AI element: generator.py, edge_cases.py, scenarios.py, spec.py, loader.py, quality.py\n"
     "tests/unit/   validators, rules, loan states, service       (101 cases)\n"
     "tests/api/    HTTP requests through the Flask test client    (18 cases)\n"
     "tests/e2e/    complete librarian journeys through the API     (3 cases)\n"
     "tests/data/   generator quality, invariants, scenarios        (111 cases)\n"
     "tests/conftest.py  fixtures: service with hand-written data, empty service, API client\n"
     "tools/mutation_check.py, docs/, reports/, report/, REQUIREMENTS.md, README.md")
para("Test data lives in three places: hand-written sample data in datagen/baseline.py (used by the fixtures), "
     "generated data and scenarios from datagen/, and the expected values of the requirements in datagen/spec.py.")
sub("How to run")
code("python -m venv .venv\n.venv\\Scripts\\activate          (macOS/Linux: source .venv/bin/activate)\n"
     "pip install -r requirements.txt\npytest                                   -> 233 passed\n"
     "pytest -m unit | -m api | -m e2e | -m data\npython -m datagen.report                 (data quality report)\n"
     "python tools/mutation_check.py           (mutation results)")
sub("Locator strategy")
para("There is no user interface, so there are no UI locators. API tests address resources by their REST paths "
     "and identify errors by stable machine-readable codes (for example \"error\": \"LIMIT_REACHED\") instead of "
     "message texts, so changing a message does not break a test.")

# ================================================================ 5
heading("5. AI element")
para("The AI element is option G: a generator of synthetic books, members and loans built on Faker, together with "
     "the checks that judge its output. Faker is not a learning model but a rule-based random generator with "
     "locale dictionaries; the course lists it under synthetic test data, and I treat it critically below.")
sub("What it does")
bullet(" Faker with the locales tr_TR and en_US, seeded (seed_instance), so the same seed always gives the same data "
       "(checked by test_same_seed_gives_identical_data).", "Setup:")
bullet(" isbn13() for the ISBN, name() for the author, catch_phrase() or a short sentence for the title (Faker has "
       "no book titles), year: 80 % from 1950 on and 20 % older, copies from a small weighted list.", "Books:")
bullet(" name(), member type 80 % student / 20 % staff, e-mail = Faker user name + example.com/.org/.net. "
       "No phone, address or birth date is generated.", "Members:")
bullet(" a 180-day loan history is simulated day by day: a random member and book are chosen, and the loan is only "
       "created if the stock, the loan limit and the overdue rule allow it; 80 % of loans are returned, some late "
       "(up to 30 days after the due date).", "Loan history:")
bullet(" Faker values placed exactly on the requirement boundaries (title of 1 and 200 characters, year 1450 and "
       "current year, 20 copies, names of 2 and 100 characters, İ/ı, apostrophes, '+' in e-mails) and just "
       "outside them, with the expected error code.", "Edge cases:")
bullet(" eight templates (loan limit, overdue blocks borrowing, no copy left, renew twice, renew overdue, return "
       "twice, late-fee boundaries, inactive member) filled with Faker members and books, a random member type and "
       "random days. Every step states the result the requirements demand, taken from spec.py: 'OK' or an error "
       "code, a fee, a new due date.", "Loan scenarios (added in the second iteration):")
sub("How it is integrated")
para("The generator is a Python module used in three ways: (1) pytest uses it directly in tests/data/ (4 seeds of "
     "about 260 loans each and 48 scenarios with 222 steps per run, about 2 s); (2) python -m datagen.report writes "
     "a JSON data set and a Markdown quality report to reports/; (3) loader.py replays a data set or a scenario "
     "through the real LibraryService in date order and collects every rejection or mismatch.")
sub("Example input and output")
dataset = json.loads((ROOT / "reports" / "dataset_seed42.json").read_text(encoding="utf-8"))
scenario = next(s for s in generate_scenarios(seed=42) if s["template"] == "overdue_blocks")
steps = "\n".join("  " + json.dumps(step, ensure_ascii=False) for step in scenario["steps"])
code("$ python -m datagen.report --seed 42      (first record of each kind)\n"
     "book:   " + json.dumps(dataset["books"][0], ensure_ascii=False) + "\n"
     "member: " + json.dumps(dataset["members"][0], ensure_ascii=False) + "\n"
     "loan:   " + json.dumps(dataset["loans"][0], ensure_ascii=False) + "\n\n"
     f"scenario {scenario['name']} (generate_scenarios(seed=42)):\n" + steps)
para("The book author already shows two findings of Section 6: Turkish letters (ı, ş) and an academic title "
     "('Arş. Gör.') in front of the name. The loan was returned 17 days late (fee 34 TL). In the scenario, a "
     "student borrows on day 0 (due day 14), may still borrow on day 14, but must be rejected on day 15.",
     italic=True, size=9.5)

# ================================================================ 6
heading("6. Validation and critical evaluation")
sub("How I checked the output")
bullet(" every record goes through the real validators and every loan through the real borrow/return rules "
       "(validity = share accepted).", "Replay oracle:")
bullet(" I switched off one rule in the generator (--naive) and changed one expected scenario result on purpose, "
       "to see whether the checks notice.", "Can the check fail?")
bullet(" unique values, share of Turkish letters, ranges, member types, open and returned loans (variety); "
       "e-mail domains, duplicates and extra personal fields (privacy).", "Metrics:")
bullet(" the same metrics on 5 hand-written books and 3 members; boundary targets reached; defects found; "
       "mutants killed by each group of tests, including mutants written after the generator.",
       "Baseline and usefulness:")
table(["Measure", "Hand-written", "Faker", "Faker + edge cases"], [
    ["Books / members / loans", "5 / 3 / 3", "100 / 50 / 258", "109 / 56 / 258"],
    ["Valid books / members / loans %", "100 / 100 / 100", "100 / 100 / 100", "100 / 100 / 100"],
    ["Names with Turkish letters %", "0", "42.0", "42.4"],
    ["Names starting with a title (Öğr., Dr., Bayan...) %", "0", "14.7", "15.2"],
    ["Year range / title length range", "1988-2009 / 10-26", "1477-2024 / 2-46", "1450-2026 / 1-200"],
    ["E-mails on reserved domains %", "100", "100", "100"],
    ["Late returns / 50 TL cap reached", "1 / 0", "120 / 23", "120 / 23"],
    ["Overdue open loans / members at limit", "0 / 0", "60 / 2", "60 / 2"],
    ["Boundary targets hit (of 12)", "1", "3", "12"],
], widths=[3.6, 1.9, 1.9, 2.0], cap="Data quality for seed 42 (python -m datagen.report). Seeds 1, 2 and 3 give "
                                        "similar values: always 100 % valid, 38-42 % Turkish letters.", font=8.5)
sub("Where the AI element helped")
para("It found a real defect that my hand-written tests missed. With the first search code, which compared "
     "casefold() strings, the metamorphic search check failed for 7, 9, 13 and 11 of 400 queries (seeds 1, 2, 3, 42). "
     "Example: the author 'Yalın Şener' was not found with the query 'YALIN ŞENER', because Python lower-cases 'I' "
     "to 'i', while in Turkish 'I' is the capital of 'ı'. After the first fix a second variant appeared: "
     "\"İ\".lower() gives 'i' plus an invisible combining dot (U+0307), so 'İrfan Erdoğan' was not found with its "
     "own lower-case form. To check that the hand-written suite really missed it, I put the defect back "
     "(mutant M11) and ran the 117 hand-written tests without the regression test that I added afterwards: all "
     "117 passed, while the synthetic test failed for all four seeds.", "Defect found: ")
para(" one data set reaches 120 late returns, 23 fee-cap cases, 60 overdue loans and 2 members exactly at the "
     "limit in 0.26 s; the hand-written data reaches 1, 0, 0 and 0.", "More states:")
para(" six invariants (stock never negative, no member over the limit, correct due dates and fees, stock equals "
     "open loans, search, history before 'today') are checked on about 1,000 loans per run.", "Invariants:")
sub("Where it failed or misled me")
para(" Faker alone reached only 3 of 12 boundary targets: no title of length 1 or 200, no year 1450, no 20 "
     "copies, no 2- or 100-character name, no apostrophe. Typical random data lies in the middle of the ranges. "
     "Only the hand-designed edge-case module reaches 12 of 12 (Figure 3, left).",
     "1. Random data misses the boundaries.")
para(" In the first version the generator, the edge cases and the data tests imported the limits (MAX_FEE, "
     "LOAN_DAYS, MIN_YEAR...) from the code under test. When a mutant changed the fee cap from 50 to 60 TL, the data "
     "test computed the expected fee with the same wrong value and passed. The data tests killed only 7 of 14 "
     "mutants. I typed the requirement numbers again by hand in datagen/spec.py, which the data side now uses as "
     "its oracle; the data tests then killed 11 of 14 (Table 6, Figure 3, right).", "2. Shared oracle.")
para(" The three survivors (M3 student limit 3->4, M13 limit check < -> <=, M7 two renewals) were invisible because "
     "the history generator only produced loans that should succeed. I added the loan scenarios, which also produce "
     "requests that must be rejected; the data tests then killed 14 of 14. Because I designed the scenarios knowing "
     "these survivors, I then wrote six new mutants (M15-M20) and measured again: the data tests killed 5 of 6. "
     "The survivor M18 makes the duplicate e-mail check case-sensitive; the generator never repeats an e-mail "
     "address (for privacy), so rule R2.4 is never exercised by synthetic data.", "3. Only 'happy' data at first.")
table(["Mutants", "Change", "Hand-written", "Data v1", "Data v2 (spec.py)", "Data v3 (scenarios)"], [
    ["M1, M2, M4, M8", "fee cap 50->60, fee 2->1 TL/day, student period 14->15, min year 1450->1451",
     "killed", "survived", "killed", "killed"],
    ["M3, M7, M13", "student limit 3->4, two renewals allowed, limit check < -> <=",
     "killed", "survived", "survived", "killed"],
    ["M5, M6, M9-M12, M14", "overdue rule, due-date boundary, ISBN weights, apostrophe, Turkish I, stock, "
                            "free late day", "killed", "killed", "killed", "killed"],
    ["Total M1-M14", "", "14 / 14", "7 / 14", "11 / 14", "14 / 14"],
    ["M15-M17, M19, M20 (unseen)", "staff limit 10->9, renewal from today, deactivation ignored, search ignores "
                                   "author, staff period 28->21", "killed", "-", "-", "killed"],
    ["M18 (unseen)", "duplicate e-mail check case-sensitive", "killed", "-", "-", "survived"],
    ["Total M15-M20", "", "6 / 6", "-", "-", "5 / 6"],
], widths=[1.9, 3.4, 1.2, 1.0, 1.2, 1.3], cap="Mutation results (tools/mutation_check.py, single-bug mutants). "
                                              "M15-M20 were written after the scenarios.", font=8)
figure("fig3_comparison.png", 15.5, "Boundary targets reached by each data source (left) and mutants M1-M14 "
                                    "killed by each group of tests (right).")
para(" every record passed validation, but 14.7 % of the names begin with a title such as 'Öğr.', 'Arş. Gör.', "
     "'Dr.', 'Av.' or 'Bayan', one name was 'Emine. İhsanoğlu', and the titles are Latin lorem ipsum ('Laboriosam') "
     "or English business phrases ('Face-to-face local parallelism'). The validity metric showed 100 % for all of "
     "this; only reading the data revealed it.", "4. Valid is not realistic:")
para(" with the overdue rule switched off (--naive), 116 to 133 of 300 loans (39-44 %) were rejected with "
     "HAS_OVERDUE. The replay oracle caught it; without it, tests would have run on impossible situations.",
     "5. A naive generator produces invalid data:")
para(" e-mails are built on the reserved domains example.com/.org/.net (RFC 2606 [1]), checked by a test. Faker's "
     "own email() used only example domains in this version, but free_email() produced 100 % gmail.com, yahoo.com "
     "and hotmail.com addresses in 1,000 samples, so the domain is enforced by my code, not trusted. A generated "
     "name can still match a real person by chance; this is acceptable only because it is never combined with real "
     "contact data.", "6. Privacy:")
sub("What I would not trust the AI element to do without a human")
bullet(" the expected values must come from the requirements and a human (shared-oracle result).",
       "Deciding the oracle:")
bullet(" random data must be combined with boundaries and rejected requests chosen by a tester.",
       "Covering boundaries and negative cases:")
bullet(" only reading the data showed the titles in names and the lorem-ipsum book titles.", "Judging realism:")
bullet(" the safe e-mail domain has to be enforced and tested.", "Privacy by default:")

# ================================================================ 7
heading("7. Results")
table(["Level", "Test functions", "Test cases", "Passed", "Failed"], [
    ["Unit", "36", "101", "101", "0"],
    ["API", "15", "18", "18", "0"],
    ["End-to-end", "3", "3", "3", "0"],
    ["Synthetic data", "21", "111", "111", "0"],
    ["Total", "75", "233", "233", "0"],
], widths=[2.4, 1.6, 1.6, 1.4, 1.4], cap="Tests per level (pytest, about 2 s in total).")
para("Branch coverage of the application package library/ is 97 % (unit tests alone 75 %, API 88 %, end-to-end 80 %, "
     "synthetic-data tests alone 69 %). The uncovered lines are two defensive type checks and the server start line. "
     "Mutation: the hand-written tests kill 20 of 20 mutants, the synthetic-data tests 19 of 20.")
sub("Defect found")
bullet(" a librarian searching 'YALIN ŞENER' or 'İrfan Erdoğan'.lower() gets no result for an existing book.",
       "Failure:")
bullet(" normalize_text() in service.py used only casefold(), which maps 'I' to 'i' and 'İ' to 'i' + U+0307.",
       "Defect:")
bullet(" I assumed casefold() makes any text case-insensitive; it does not know the Turkish I/ı/İ/i rules. "
       "Fixed by folding all four letters to 'i' and removing U+0307; regression tests added.", "Likely error:")
sub("Known limitations")
bullet("The synthetic data never repeats an e-mail or produces invalid members, so the duplicate rule R2.4 is only "
       "covered by hand-written tests (surviving mutant M18).")
bullet("20 hand-made mutants are a small sample, and 3 of them guided the design of the scenarios; a mutation tool "
       "would create many more and less biased mutants.")
bullet("The history generator gives up after 20 tries per day, so it produced 249-282 loans instead of 300 (1,950 of "
       "3,000 for a larger set, which took 9 s).")
bullet("No UI, no database, no concurrency or load tests; the data is in memory only.")

# ================================================================ 8
heading("8. Reflection")
para("The most important lesson was that a green data test proves little if the test takes its expected values "
     "from the code it tests: my first data tests passed with half of the seeded bugs inside. The second lesson was "
     "that 'valid' and 'realistic' are different measures; the data was 100 % valid and still full of titles in "
     "names and lorem-ipsum book titles. The third was about my own bias: after fixing the survivors, a perfect "
     "score only meant something once I tested against mutants I had not seen. On the positive side, plain Turkish "
     "names found a defect that I would not have thought of, which shows the value of realistic, locale-specific "
     "data next to designed test cases.")
para("With two more weeks I would generate invalid and duplicate members as well (to cover R2.4), replace the "
     "hand-made mutation script with a mutation tool to get an unbiased sample, add renewals to the simulated "
     "history, and make the loan simulation faster for large data sets.")

# ================================================================ 9
heading("9. AI usage statement")
table(["Tool", "What I used it for", "How I checked the result"], [
    ["Faker 40 (library)", "Generating synthetic books, members, loans and loan scenarios (the AI element)",
     "Replay through the real system, quality metrics, mutation check, reading the data"],
    ["Claude (Anthropic), in Claude Code", "Writing the application, the tests, the data generator, the "
     "mutation script, the documentation and a draft of this report",
     "Ran the full suite, the data report and the mutation check myself; read and reviewed every file and "
     "this report"],
], widths=[2.2, 3.4, 3.4])
para(f"I confirm that I can explain every part of this submission. Signature: {NAME}")

sub("References")
para("[1] D. Eastlake, A. Panitz. RFC 2606: Reserved Top Level DNS Names. IETF, 1999.", size=9.5)
para("[2] Faker documentation, version 40. https://faker.readthedocs.io", size=9.5)
para("[3] pytest documentation, version 9. https://docs.pytest.org", size=9.5)
para("[4] Flask documentation, version 3, \"Testing Flask Applications\". https://flask.palletsprojects.com",
     size=9.5)

OUT.mkdir(exist_ok=True)
target = OUT / "Project_Report.docx"
d.save(target)
print(f"Saved {target}")
