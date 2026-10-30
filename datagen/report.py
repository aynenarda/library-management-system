"""Generate a synthetic data set and write a data quality report.

Usage:
    python -m datagen.report                 # seed 42, writes reports/
    python -m datagen.report --seed 7 --books 200 --members 80 --loans 500
    python -m datagen.report --naive         # first generator version (ignores the overdue rule)
    python -m datagen.report --old-search    # search code before the Turkish 'I' fix
"""

import argparse
import json
from pathlib import Path

import library.service
from datagen.baseline import HANDWRITTEN_DATASET
from datagen.edge_cases import edge_case_books, edge_case_members
from datagen.generator import generate_dataset
from datagen.quality import full_report, search_case_mismatches


def build_datasets(args) -> dict:
    synthetic = generate_dataset(args.seed, args.books, args.members, args.loans,
                                 respect_overdue_rule=not args.naive)
    with_edges = dict(synthetic)
    with_edges["books"] = synthetic["books"] + [
        {k: b[k] for k in ("isbn", "title", "author", "year", "copies")} for b in edge_case_books()]
    with_edges["members"] = synthetic["members"] + [
        {k: m[k] for k in ("member_id", "name", "email", "member_type")} for m in edge_case_members()]
    return {"Hand-written": HANDWRITTEN_DATASET, "Faker": synthetic, "Faker + edge cases": with_edges}


def to_markdown(reports: dict, mismatches: dict, args) -> str:
    names = list(reports)
    lines = [f"# Data quality report (seed {args.seed}{', naive generator' if args.naive else ''}"
             f"{', old search' if args.old_search else ''})", "",
             "| Measure | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]

    def row(label, getter):
        lines.append(f"| {label} | " + " | ".join(str(getter(reports[n])) for n in names) + " |")

    row("Books / members / loans", lambda r: f"{r['_size']}")
    row("Books valid %", lambda r: r["validity"]["books_valid_pct"])
    row("Members valid %", lambda r: r["validity"]["members_valid_pct"])
    row("Loans valid % (replay)", lambda r: r["validity"]["loans_valid_pct"])
    row("Rejection reasons", lambda r: r["validity"]["rejection_reasons"] or "-")
    row("Unique titles %", lambda r: r["variety"]["unique_titles_pct"])
    row("Names with Turkish letters %", lambda r: r["variety"]["names_with_turkish_letters_pct"])
    row("Names with a title prefix (Dr., Bayan...) %", lambda r: r["variety"]["names_with_title_prefix_pct"])
    row("Year range", lambda r: f"{r['variety']['year_min']}-{r['variety']['year_max']}")
    row("Title length range", lambda r: f"{r['variety']['title_length_min']}-{r['variety']['title_length_max']}")
    row("E-mails on reserved domains %", lambda r: r["privacy"]["emails_on_reserved_domains_pct"])
    row("E-mails on real providers", lambda r: r["privacy"]["emails_on_real_providers"])
    row("Late returns", lambda r: r["interesting_states"]["late_returns"])
    row("Fee cap (50 TL) reached", lambda r: r["interesting_states"]["fee_cap_reached"])
    row("Members exactly at loan limit", lambda r: r["interesting_states"]["members_at_loan_limit"])
    row("Overdue open loans", lambda r: r["interesting_states"]["overdue_open_loans"])
    row("Boundary targets hit", lambda r: f"{r['boundaries']['hit']}/{r['boundaries']['of']}")
    lines.append("| Search case mismatches (R8) | " + " | ".join(str(len(mismatches[n])) for n in names) + " |")

    lines += ["", "## Boundary targets", "", "| Target | " + " | ".join(names) + " |",
              "|---" * (len(names) + 1) + "|"]
    for target in reports[names[0]]["boundaries"]["targets"]:
        lines.append(f"| {target} | " + " | ".join(
            "yes" if reports[n]["boundaries"]["targets"][target] else "no" for n in names) + " |")

    examples = [pair for n in names for pair in mismatches[n]][:5]
    if examples:
        lines += ["", "## Search mismatch examples", ""]
        lines += [f"- `{text}` not found with query `{query}`" for text, query in examples]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--books", type=int, default=100)
    parser.add_argument("--members", type=int, default=50)
    parser.add_argument("--loans", type=int, default=300)
    parser.add_argument("--naive", action="store_true", help="ignore the overdue rule when generating loans")
    parser.add_argument("--old-search", action="store_true", help="use plain casefold() search (before the fix)")
    parser.add_argument("--out", default="reports")
    args = parser.parse_args(argv)

    if args.old_search:
        library.service.normalize_text = str.casefold  # reproduce the defect

    datasets = build_datasets(args)
    reports, mismatches = {}, {}
    for name, data in datasets.items():
        reports[name] = full_report(data)
        reports[name]["_size"] = f"{len(data['books'])} / {len(data['members'])} / {len(data['loans'])}"
        mismatches[name] = search_case_mismatches(data)

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    suffix = f"seed{args.seed}" + ("_naive" if args.naive else "") + ("_oldsearch" if args.old_search else "")
    markdown = to_markdown(reports, mismatches, args)
    (out / f"data_quality_{suffix}.md").write_text(markdown, encoding="utf-8")
    (out / f"dataset_{suffix}.json").write_text(
        json.dumps(datasets["Faker"], ensure_ascii=False, indent=2), encoding="utf-8")
    print(markdown)
    print(f"Written: {out / f'data_quality_{suffix}.md'} and {out / f'dataset_{suffix}.json'}")


if __name__ == "__main__":
    main()
