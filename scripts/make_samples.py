"""Writes web/data.json: everything the page needs from the Python side.

It holds the finished report for each sample, the practice quotes, and one shared copy of the
instructions, answer format and rules, so the page and the server cannot drift apart.
"""

import json
from pathlib import Path

from engine import rules
from engine.reader import INSTRUCTIONS
from engine.report import build
from engine.schema import Quote

ROOT = Path(__file__).parent.parent
QUOTES = ROOT / "tests" / "quotes"
SAMPLES = {
    "01-crm": "CRM",
    "02-help-desk": "Help desk",
    "03-payroll": "Payroll",
    "04-analytics": "Analytics",
    "05-security": "Security",
}
PRACTICE = {"06-practice-scheduling": "Tough quote", "07-practice-backup": "Fair quote"}


def page_data() -> dict:
    samples = []
    for stem, name in SAMPLES.items():
        key = json.loads((QUOTES / f"{stem}.json").read_text())
        report = build((QUOTES / f"{stem}.txt").read_text(), Quote.model_validate(key["reading"]))
        del report["fields"]
        samples.append({"id": stem, "name": name, "report": report})
    return {
        "samples": samples,
        "practice": [
            {"name": name, "text": (QUOTES / f"{stem}.txt").read_text()}
            for stem, name in PRACTICE.items()
        ],
        "instructions": INSTRUCTIONS,
        "schema": Quote.model_json_schema(),
        "rules": {k: getattr(rules, k) for k in dir(rules) if k.isupper()},
    }


if __name__ == "__main__":
    text = json.dumps(page_data(), indent=1, ensure_ascii=False) + "\n"
    (ROOT / "web" / "data.json").write_text(text)
