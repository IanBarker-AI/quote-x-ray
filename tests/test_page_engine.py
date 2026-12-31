"""The page has its own copy of the math, in JavaScript. These tests hold it to the Python."""

import copy
import json
import random
import subprocess
from pathlib import Path

from engine.report import build
from engine.schema import Quote
from scripts.make_samples import QUOTES, ROOT, page_data

HERE = Path(__file__).parent


def readings() -> list[tuple[str, dict]]:
    paths = sorted(QUOTES.glob("*.txt"))
    return [(p.read_text(), json.loads(p.with_suffix(".json").read_text())["reading"]) for p in paths]


def scrambled(rng: random.Random, text: str, reading: dict) -> tuple[str, dict]:
    """Change the numbers and switch things on and off, keeping every value provable."""
    r = copy.deepcopy(reading)
    lines = []

    def say(value):
        lines.append(f"Line {len(lines)} says {value}")
        return lines[-1]

    def maybe(name, value, **more):
        value = None if rng.random() < 0.15 else value
        r[name] = {"value": value, "evidence": say(value) if value is not None else None, **more}

    maybe("seats", rng.randint(0, 400))
    maybe("price_per_seat", round(rng.uniform(1, 900), 2), period=rng.choice(["month", "year"]))
    maybe("stated_annual_total", round(rng.uniform(500, 90000), 2))
    maybe("term_months", rng.choice([1, 6, 12, 18, 24, 36, 60]))
    maybe("renewal_term_months", rng.choice([1, 3, 12, 24]))
    maybe("notice_days", rng.choice([0, 15, 30, 45, 60, 90, 120]))
    maybe("auto_renews", rng.random() < 0.7)
    maybe("minimum_seats", rng.randint(0, 400))
    maybe("minimum_annual_spend", round(rng.uniform(0, 60000), 2))
    maybe("start_date", f"202{rng.randint(4, 9)}-{rng.randint(1, 12):02}-{rng.randint(1, 31):02}")
    percent = rng.choice([None, 0, 2.5, 3, 5, 7.25, 12])
    r["increase"] = {
        "percent": percent,
        "timing": rng.choice(["every_year", "at_renewal"]),
        "is_maximum": rng.random() < 0.3,
        "evidence": say(percent) if percent is not None else None,
    }
    r["one_time_fees"] = [
        {"name": f"Fee {i}", "amount": a, "evidence": say(a)}
        for i, a in enumerate(round(rng.uniform(1, 9000), 2) for _ in range(rng.randint(0, 2)))
    ]
    r["recurring_fees"] = [
        {
            "name": f"Plan {i}",
            "amount": a,
            "period": rng.choice(["month", "year"]),
            "in_stated_total": rng.random() < 0.5,
            "evidence": say(a) if rng.random() < 0.9 else "words that are not there",
        }
        for i, a in enumerate(round(rng.uniform(1, 900), 2) for _ in range(rng.randint(0, 2)))
    ]
    return "\n".join([text, *lines]), r


def test_page_and_server_always_agree():
    rng = random.Random(7)
    real = readings()
    cases = real + [scrambled(rng, *rng.choice(real)) for _ in range(600)]
    data = json.dumps({"rules": page_data()["rules"], "cases": cases})
    run = ["node", str(HERE / "run_page_engine.js")]
    out = subprocess.run(run, input=data, capture_output=True, text=True, check=True, timeout=60)
    for (text, reading), page in zip(cases, json.loads(out.stdout), strict=True):
        server = build(text, Quote.model_validate(reading))
        del server["fields"]
        for finding in server["findings"]:
            del finding["start"], finding["end"]
        assert page == server, text


def test_page_survives_a_messy_ai_answer():
    messy = [None, [], {}, {"seats": "forty"}, {"seats": {"value": -3}}, {"one_time_fees": [None, {}]}]
    data = json.dumps({"rules": page_data()["rules"], "cases": [["Some text", m] for m in messy]})
    run = ["node", str(HERE / "run_page_engine.js")]
    out = subprocess.run(run, input=data, capture_output=True, text=True, check=True, timeout=60)
    assert all(r["findings"] == [] and r["costs"]["missing"] for r in json.loads(out.stdout))


def test_saved_page_data_is_up_to_date():
    assert json.loads((ROOT / "web" / "data.json").read_text()) == json.loads(json.dumps(page_data()))


def page_function(call: str):
    code = f"const E = require('./web/engine.js'); console.log(JSON.stringify({call}))"
    out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True, cwd=ROOT)
    return json.loads(out.stdout)


def test_email_is_short_and_only_uses_the_findings():
    for sample in page_data()["samples"]:
        found = sample["report"]["findings"]
        for asks in (found, found[:1]):
            text = page_function(f"E.email('Test App', {json.dumps(asks)})")
            assert len(text.split()) < 150
            assert all(f["ask"] in text for f in asks)
            assert bool(text) == bool(asks)


def test_pdf_lines_become_sentences_and_paragraphs():
    lines = [
        ("TERMS", 40, 700),
        ("This runs to the edge of", 100, 688),
        ("the page.", 30, 676),
        ("A full line that ends a paragraph.", 100, 664),
        ("NEXT", 20, 640),
        ("Short", 20, 628),
    ]
    given = json.dumps([{"text": t, "width": w, "y": y} for t, w, y in lines])
    assert page_function(f"E.unwrap({given})") == (
        "TERMS\nThis runs to the edge of the page.\nA full line that ends a paragraph.\n\nNEXT\nShort"
    )


def test_the_laid_out_quote_leaves_nothing_out():
    code = """
      const layout = require('./web/document.js');
      const texts = JSON.parse(require('fs').readFileSync(0, 'utf8'));
      console.log(JSON.stringify(texts.map((t) => layout(t).flatMap((b) => b.parts))));
    """
    texts = [p.read_text() for p in sorted(QUOTES.glob("*.txt"))]
    texts += ["", "One line", "A pasted paragraph with no structure.\r\n\r\n  - and: a list\n\n\n"]
    run = ["node", "-e", code]
    data = json.dumps(texts)
    out = subprocess.run(run, input=data, capture_output=True, text=True, check=True, cwd=ROOT)
    for text, parts in zip(texts, json.loads(out.stdout), strict=True):
        assert parts == sorted(parts)
        left = list(text)
        for start, end in parts:
            left[start:end] = [" "] * (end - start)
        # Only the colon between a label and its value is replaced by the layout
        assert "".join(left).replace(":", "").strip() == ""
