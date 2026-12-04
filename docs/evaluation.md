# Critical evaluation of the AI element (G: synthetic data with Faker)

All numbers below come from commands in this repository and can be reproduced:
`python -m datagen.report [--naive] [--old-search]` and `python tools/mutation_check.py`.
Default data set: seed 42, 100 books, 50 members, 300 requested loans.

An honest note first: Faker is not machine learning. It is a rule-based random generator with
locale dictionaries (here Turkish `tr_TR` and English `en_US`). The course lists it under option G,
"synthetic test data". The "intelligence" in this project is in how the data is shaped (edge cases,
simulated loan history) and, more importantly, in how it is checked.

## 1. How the output was checked

| Check | Method | Where |
|---|---|---|
| Validity | **Replay oracle**: every record goes through the real validators and every loan through the real borrow/return rules, in date order. Rejections are counted, not ignored. | `datagen/loader.py`, `quality.check_validity` |
| Can the validity check fail? | Run a generator that ignores one rule (`--naive`) and see whether the oracle notices. | `test_validity_check_detects_the_naive_generator` |
| Rejected requests | Faker-based scenarios whose steps must succeed or fail with a given error code (expected results from `spec.py`); one expected result is changed on purpose to show the check can fail. | `datagen/scenarios.py`, `tests/data/test_scenarios.py` |
| Variety | unique titles/authors, share of Turkish letters, year and length ranges, member types, open vs returned loans | `quality.check_variety` |
| Privacy | e-mail domains, duplicates, extra personal fields | `quality.check_privacy` |
| Usefulness | boundary targets reached; interesting states reached; defects found; mutants killed | `quality.check_boundaries`, `check_interesting_states`, `tools/mutation_check.py` |
| Baseline | the same checks on 5 hand-written books / 3 members (`datagen/baseline.py`) | report column "Hand-written" |

## 2. Results: validity, variety, privacy

Table 1 – Data quality, seed 42 (`reports/data_quality_seed42.md`)

| Measure | Hand-written | Faker | Faker + edge cases |
|---|---|---|---|
| Books / members / loans | 5 / 3 / 3 | 100 / 50 / 258 | 109 / 56 / 258 |
| Books / members / loans valid % | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| Unique titles % | 100 | 99.0 | 99.1 |
| Names with Turkish letters % | 0 | 42.0 | 42.4 |
| Names with a title prefix (Dr., Öğr., Bayan…) % | 0 | 14.7 | 15.2 |
| Year range | 1988–2009 | 1477–2024 | 1450–2026 |
| Title length range | 10–26 | 2–46 | 1–200 |
| E-mails on reserved domains % | 100 | 100 | 100 |
| Late returns / fee cap reached | 1 / 0 | 120 / 23 | 120 / 23 |
| Members exactly at loan limit | 0 | 2 | 2 |
| Overdue open loans | 0 | 60 | 60 |
| Boundary targets hit (of 12) | 1 | 3 | 12 |

Over seeds 1, 2, 3 and 42 the results are stable: 100 % valid books, members and loans; 38–42 %
of names with Turkish letters; all 400 Faker ISBNs had a correct check digit.

**Privacy.** No real data is used as input. E-mails are built as `<faker user name>@example.{com,org,net}`;
these domains are reserved by RFC 2606 and can never reach a real mailbox. Members have no phone,
address or birth date (`extra_personal_fields = []`). I measured Faker's own e-mail methods on 1,000
values each: in this Faker version `email()` already used only example domains for both locales, but
`free_email()` produced 100 % `gmail.com`/`yahoo.com`/`hotmail.com` addresses. That is why the domain
is set by my code and checked by a test instead of trusting the library. Limitation: a generated name
can still be the name of a real person by chance; this is harmless only because it is never combined
with real contact data.

## 3. Where the AI element helped

1. **It found a real defect that my hand-written tests missed.** With the original search
   (`casefold()`), the metamorphic search check failed for 7, 9, 13 and 11 of 400 queries
   (seeds 1, 2, 3, 42). Example: author `Yalın Şener` was not found with the query `YALIN ŞENER`.
   Python turns `I` into `i`, but in Turkish `I` is the capital of `ı`. A second failure appeared after
   the first fix: `"İ".lower()` is `i` + an invisible combining dot (U+0307), so `İrfan Erdoğan` was not
   found with `"İrfan Erdoğan".lower()`. Both are fixed in `library/service.py::normalize_text`.
   I checked that the hand-written suite really missed it: with the defect put back
   (mutant M11) and without the regression test written afterwards, **all 117 hand-written tests
   passed**, while the synthetic search test failed for all 4 seeds.
   - Failure: a librarian searching "YILDIRIM" gets no result.
   - Defect: search compared `casefold()` strings.
   - Likely error: I assumed `casefold()` handles every language; it does not handle Turkish I.
2. **Many more states are reached.** Hand-written data had 1 late return and no fee-cap case; one
   synthetic data set has 120 late returns, 23 fee-cap (50 TL) cases, 60 overdue loans and 2 members
   exactly at their limit, generated in 0.26 s.
3. **Invariant tests on hundreds of records** (`tests/data/test_synthetic_replay.py`): stock never
   negative, no member over the limit, due dates and fees correct for every loan.

## 4. Where it failed or misled me

1. **Random data does not hit boundaries.** Faker alone reached only 3 of 12 boundary targets
   (no title of length 1 or 200, no year 1450, no 20 copies, no name of length 2 or 100, no apostrophe).
   Typical random data is "in the middle". I had to add `datagen/edge_cases.py`, which places Faker
   values exactly on the requirement boundaries (12 of 12).
2. **Shared oracle – the data tests could not see half of the bugs.** In the first version the
   generator, the edge cases and the data tests imported the limits (`MAX_FEE`, `LOAN_DAYS`, `MIN_YEAR` …)
   from the code under test. The mutation check showed the problem:

   Table 2 – Mutants killed (`tools/mutation_check.py`)

   | Test group | First version (M1–M14) | After `spec.py` (M1–M14) | After `scenarios.py` (M1–M14) | Unseen mutants M15–M20 |
   |---|---|---|---|---|
   | Hand-written (unit + API + e2e) | 14 / 14 | 14 / 14 | 14 / 14 | 6 / 6 |
   | Synthetic data tests only | **7 / 14** | **11 / 14** | **14 / 14** | **5 / 6** |

   Example: mutant M1 changes the fee cap from 50 to 60 TL. The data test computed the expected fee
   with the same (now wrong) function, so it passed. Fix: the requirement numbers are typed again by
   hand in `datagen/spec.py`, so the oracle is independent of the code.
3. **Only "happy" data at first.** After the `spec.py` fix, 3 mutants still survived the data tests:
   M3 (student limit 3→4), M13 (limit check `<` → `<=`) and M7 (two renewals allowed). The history
   generator only produces loans that *should* succeed, so the system never saw a 4th loan of a student
   and never a renewal. I added `datagen/scenarios.py`: eight Faker-based scenario templates (loan limit,
   overdue blocks borrowing, no copy left, renew twice, renew overdue, return twice, late-fee boundaries,
   inactive member), each with the expected result of every step taken from `spec.py`. 48 scenarios
   (seeds 42 and 7) pass, and the data tests now kill 14 of 14.
   **Caveat:** I designed these scenarios knowing which mutants survived, so 14/14 on the same mutants is
   optimistic. To check this, I wrote six new mutants (M15–M20) only after the scenarios were finished.
   The data tests killed 5 of them. The survivor, M18 (duplicate e-mail check becomes case-sensitive),
   is not visible because the generator, for privacy, never repeats an e-mail address, so the duplicate
   rule R2.4 is never exercised by synthetic data. The hand-written tests kill all 20 mutants.
4. **"Valid" does not mean "realistic".** All records pass validation, but 14.7 % of the generated names
   start with a title such as `Öğr.`, `Arş. Gör.`, `Dr.`, `Av.` or `Bayan`, and one Faker name was
   `Emine. İhsanoğlu` (a dot after a first name). Faker has no book-title provider, so titles are Latin
   lorem ipsum (`Laboriosam`) or English business phrases (`Face-to-face local parallelism`), never
   Turkish titles. The validity metric was 100 % for all of this.
5. **A naive generator produces invalid data.** To show that the replay oracle can fail, the generator
   was run without the "no borrowing while a loan is overdue" rule (`--naive`): 116–133 of 300 loans
   (39–44 %) were rejected with `HAS_OVERDUE` (seeds 1, 2, 3, 42). Without the replay check this data
   would have looked fine, but tests built on it would have been testing impossible situations.
6. **Fewer loans than requested.** The generator gives up after 20 random tries per day, so it produced
   249–282 loans instead of 300, and 1,950 instead of 3,000 for a larger set (which also took 9 s,
   because the open-loan lookup is a simple linear scan).

## 5. What I would not trust the AI element to do without a human

* **Deciding the expected result.** The oracle (`spec.py`, the requirements) must come from a human;
  item 2 above shows what happens otherwise.
* **Covering boundaries.** Random data has to be combined with boundary values chosen by a tester.
* **Judging realism.** Only reading the data showed the title prefixes and the lorem-ipsum titles.
* **Privacy by default.** Faker *can* produce real provider domains (`free_email()`); the safe domain
  must be enforced and tested.
