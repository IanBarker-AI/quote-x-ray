"""Saves the report for each sample quote, so the samples on the page work without the AI."""

import json
from pathlib import Path

from engine.report import build
from engine.schema import Quote

ROOT = Path(__file__).parent.parent
NAMES = {
    "01-crm": "CRM",
    "02-help-desk": "Help desk",
    "03-payroll": "Payroll",
    "04-analytics": "Analytics",
    "05-security": "Security",
}


def samples() -> list[dict]:
    out = []
    for stem, name in NAMES.items():
        path = ROOT / "tests" / "quotes" / f"{stem}.txt"
        key = json.loads(path.with_suffix(".json").read_text())
        report = build(path.read_text(), Quote.model_validate(key["reading"]))
        del report["fields"]
        out.append({"id": stem, "name": name, "report": report})
    return out


if __name__ == "__main__":
    text = json.dumps(samples(), indent=1, ensure_ascii=False) + "\n"
    (ROOT / "web" / "samples.json").write_text(text)
