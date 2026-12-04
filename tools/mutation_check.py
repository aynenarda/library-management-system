"""A small hand-made mutation test.

Each mutation puts ONE small bug into a copy of the code (for example `>` -> `>=`).
Then the tests run. If at least one test fails, the mutant is "killed" (good).
If all tests pass, the mutant "survived": the tests cannot see that bug.

The suite is run in two groups to compare them:
    hand-written  = unit + api + e2e tests (my own test design)
    synthetic     = data tests (driven by the Faker data)

Usage:  python tools/mutation_check.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (id, file, original text, mutated text, description)
MUTATIONS = [
    ("M1", "library/rules.py", "MAX_FEE = 50", "MAX_FEE = 60", "fee cap 50 -> 60"),
    ("M2", "library/rules.py", "FEE_PER_DAY = 2", "FEE_PER_DAY = 1", "fee per day 2 -> 1"),
    ("M3", "library/rules.py", '"student": 3', '"student": 4', "student limit 3 -> 4"),
    ("M4", "library/rules.py", "LOAN_DAYS = {\"student\": 14", "LOAN_DAYS = {\"student\": 15", "student period 14 -> 15"),
    ("M5", "library/rules.py", "    if has_overdue:", "    if False and has_overdue:", "overdue check removed"),
    ("M6", "library/models.py", "if today > self.due_date:", "if today >= self.due_date:", "overdue starts on due date"),
    ("M7", "library/models.py", "MAX_RENEWALS = 1", "MAX_RENEWALS = 2", "two renewals allowed"),
    ("M8", "library/validators.py", "MIN_YEAR = 1450", "MIN_YEAR = 1451", "min year 1450 -> 1451"),
    ("M9", "library/validators.py", "(1 if i % 2 == 0 else 3)", "(3 if i % 2 == 0 else 1)", "ISBN weights swapped"),
    ("M10", "library/validators.py", "or ch in \" '-.\"", "or ch in \" -.\"", "apostrophe not allowed in names"),
    ("M11", "library/service.py", "    for letter in (\"İ\", \"I\", \"ı\"):\n        text = text.replace(letter, \"i\")\n",
     "", "Turkish I folding removed (the original defect)"),
    ("M12", "library/service.py", "        self.books[loan.isbn].copies_available += 1\n", "",
     "returned copy not put back"),
    ("M13", "library/service.py", "under_limit=len(open_loans) < MAX_LOANS", "under_limit=len(open_loans) <= MAX_LOANS",
     "limit check off by one"),
    ("M14", "library/models.py", "days_late = max(0, (today - self.due_date).days)",
     "days_late = max(0, (today - self.due_date).days - 1)", "one free late day"),
    # M15-M20 were added AFTER datagen/scenarios.py was written. The scenarios were
    # designed with M3, M7 and M13 in mind, so these new mutants check whether the
    # synthetic data also catches bugs it was not designed for.
    ("M15", "library/rules.py", '"staff": 10', '"staff": 9', "staff limit 10 -> 9"),
    ("M16", "library/models.py", "self.due_date = self.due_date + timedelta",
     "self.due_date = today + timedelta", "renewal counts from today, not from due date"),
    ("M17", "library/service.py", "member.active = False", "member.active = True", "deactivation ignored"),
    ("M18", "library/service.py", "m.email.lower() == email.lower()", "m.email == email",
     "duplicate e-mail check case-sensitive"),
    ("M19", "library/service.py", "if q in normalize_text(b.title) or q in normalize_text(b.author)]",
     "if q in normalize_text(b.title)]", "search ignores the author"),
    ("M20", "library/rules.py", '"staff": 28', '"staff": 21', "staff period 28 -> 21"),
]

GROUPS = {"hand-written": ["-m", "unit or api or e2e"], "synthetic": ["-m", "data"]}


def run_tests(workdir: Path, marker_args: list[str]) -> bool:
    """True if the tests PASS (mutant survived)."""
    result = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *marker_args],
                            cwd=workdir, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return result.returncode == 0


def main():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for mid, file, original, mutated, description in MUTATIONS:
            work = Path(tmp) / mid
            shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".venv", ".git", "reports", "__pycache__"))
            source = (work / file).read_text(encoding="utf-8")
            assert source.count(original) == 1, f"{mid}: text not found exactly once in {file}"
            (work / file).write_text(source.replace(original, mutated), encoding="utf-8")
            killed = {group: not run_tests(work, args) for group, args in GROUPS.items()}
            rows.append((mid, description, killed))
            print(f"{mid:4} {description:45} " + "  ".join(
                f"{g}: {'killed' if k else 'SURVIVED'}" for g, k in killed.items()), flush=True)

    lines = ["| Mutation | Description | " + " | ".join(GROUPS) + " | All tests |",
             "|---|---|" + "---|" * (len(GROUPS) + 1)]
    for mid, description, killed in rows:
        cells = ["killed" if killed[g] else "survived" for g in GROUPS]
        lines.append(f"| {mid} | {description} | " + " | ".join(cells)
                     + f" | {'killed' if any(killed.values()) else 'survived'} |")
    totals = {g: sum(k[g] for _, _, k in rows) for g in GROUPS}
    lines.append("| Total killed | | " + " | ".join(f"{totals[g]}/{len(rows)}" for g in GROUPS)
                 + f" | {sum(any(k.values()) for _, _, k in rows)}/{len(rows)} |")
    table = "\n".join(lines)
    print("\n" + table)
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "mutation_results.md").write_text("# Mutation results\n\n" + table + "\n", encoding="utf-8")
    print("Written: reports/mutation_results.md")


if __name__ == "__main__":
    main()
