import json
from pathlib import Path

import pytest

from engine import costs, evidence, findings, report
from engine.schema import Quote

QUOTES = sorted((Path(__file__).parent / "quotes").glob("*.txt"))


def load(path: Path) -> tuple[str, dict]:
    return path.read_text(), json.loads(path.with_suffix(".json").read_text())


def quote(**changes) -> Quote:
    base = load(QUOTES[4])[1]["reading"]  # the clean quote
    return Quote.model_validate(base | changes)


@pytest.mark.parametrize("path", QUOTES, ids=lambda p: p.stem)
def test_report_matches_answer_key(path):
    text, key = load(path)
    result = report.build(text, Quote.model_validate(key["reading"]))

    assert result["dropped_no_proof"] == []
    assert result["costs"]["years"] == key["costs"]["years"]
    assert result["costs"]["three_year"] == key["costs"]["three_year"]
    assert result["cancel_by"] == key["cancel_by"]
    got = {(f["type"], f["level"], f["evidence"]) for f in result["findings"]}
    assert got == {(f["type"], f["level"], f["evidence"]) for f in key["findings"]}
    for f in result["findings"]:
        assert text[f["start"] : f["end"]] == f["evidence"]


def test_impacts_for_the_crm_quote():
    text, key = load(QUOTES[0])
    result = report.build(text, Quote.model_validate(key["reading"]))
    impact = {f["type"]: f["impact"] for f in result["findings"]}
    assert impact == {
        "auto_renewal": 25920.0,  # 24,000 x 1.08
        "price_increase": 5913.60,  # 1,920 + 3,993.60
        "notice_window": None,
        "extra_fee": 3500.0,
    }


def test_increase_at_renewal_waits_for_the_first_term():
    q = quote(
        term_months={"value": 24, "evidence": "x"},
        renewal_term_months={"value": 12, "evidence": "x"},
        increase={"percent": 10, "timing": "at_renewal", "is_maximum": False, "evidence": "x"},
    )
    assert costs.work_out(q)["years"] == [5760, 5760, 6336]


def test_missing_price_is_reported_not_guessed():
    nothing = {"value": None, "evidence": None}
    q = quote(price_per_seat={**nothing, "period": None}, stated_annual_total=nothing)
    out = costs.work_out(q)
    assert out["missing"] == ["price per seat"]
    assert out["three_year"] is None
    assert findings.find(q) == []


def test_flat_price_without_seats_still_works():
    nothing = {"value": None, "evidence": None}
    q = quote(price_per_seat={**nothing, "period": None}, seats=nothing)
    assert costs.work_out(q)["three_year"] == 17280


def test_locate_handles_line_breaks_spaces_and_curly_quotes():
    doc = "Terms.\nCustomer\u2019s  order\n   renews \u201cautomatically\u201d each year."
    start, end = evidence.locate(doc, "Customer's order renews \"automatically\"")
    assert doc[start:end] == "Customer\u2019s  order\n   renews \u201cautomatically\u201d"


def test_made_up_words_are_dropped():
    text, key = load(QUOTES[4])
    reading = key["reading"] | {
        "auto_renews": {"value": True, "evidence": "This order renews automatically."}
    }
    result = report.build(text, Quote.model_validate(reading))
    assert result["dropped_no_proof"] == ["auto_renews"]
    assert result["findings"] == []


def test_real_words_with_the_wrong_number_are_dropped():
    text, key = load(QUOTES[0])
    reading = key["reading"]
    reading["increase"]["percent"] = 12
    result = report.build(text, Quote.model_validate(reading))
    assert result["dropped_no_proof"] == ["increase"]
    assert "price_increase" not in {f["type"] for f in result["findings"]}


@pytest.mark.parametrize(
    ("number", "words", "expected"),
    [
        (60, "sixty (60) days", True),
        (5, "five percent", True),
        (24000, "$24,000.00", True),
        (4000, "$24,000.00", False),
    ],
)
def test_mentions(number, words, expected):
    assert evidence.mentions(number, words) is expected



def test_each_minimum_is_judged_on_its_own():
    q = quote(
        seats={"value": 10, "evidence": "x"},
        minimum_seats={"value": 20, "evidence": "seats"},  # 20 x $4 x 12 = $960 a year
        minimum_annual_spend={"value": 100, "evidence": "spend"},  # well under what they pay
        stated_annual_total={"value": None, "evidence": None},
    )
    got = {f["evidence"]: (f["level"], f["impact"]) for f in findings.find(q)}
    assert got == {"seats": ("high", 1440.0), "spend": ("low", None)}
