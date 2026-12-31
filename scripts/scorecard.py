"""Reads every test quote with the real AI and scores it against the answer key. Costs API credit."""

import json
import os
import sys
from pathlib import Path

from engine.reader import MODEL, read_quote
from engine.report import build

QUOTES = Path(__file__).parent.parent / "tests" / "quotes"


def main() -> None:
    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set. Add it as a repository secret first.")
    lines = [
        f"## Scorecard ({MODEL})",
        "",
        "| Quote | Cost right | Caught | Missed | False alarms | Dropped, no proof |",
        "|---|---|---|---|---|---|",
    ]
    for path in sorted(QUOTES.glob("*.txt")):
        text, key = path.read_text(), json.loads(path.with_suffix(".json").read_text())
        got = build(text, read_quote(text))
        want = {f["type"] for f in key["findings"]}
        have = {f["type"] for f in got["findings"]}
        right = got["costs"]["three_year"] == key["costs"]["three_year"]
        cells = [
            path.stem,
            "yes" if right else f"no ({got['costs']['three_year']})",
            f"{len(want & have)} of {len(want)}",
            ", ".join(sorted(want - have)) or "none",
            ", ".join(sorted(have - want)) or "none",
            ", ".join(got["dropped_no_proof"]) or "none",
        ]
        lines.append(f"| {' | '.join(cells)} |")
    table = "\n".join(lines)
    print(table)
    if summary := os.getenv("GITHUB_STEP_SUMMARY"):
        Path(summary).write_text(table + "\n")


if __name__ == "__main__":
    main()
