"""Proof checks. A value only counts if its words are really in the quote."""

import re

from .schema import Quote

SWAPS = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}
WORDS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty"
).split()


def _simplify(text: str) -> tuple[str, list[int]]:
    """Straighten quotes and squeeze whitespace, remembering where each character came from."""
    out, where = [], []
    for i, ch in enumerate(text):
        if ch.isspace():
            if out and out[-1] == " ":
                continue
            ch = " "
        out.append(SWAPS.get(ch, ch))
        where.append(i)
    return "".join(out), where


def locate(document: str, words: str | None) -> tuple[int, int] | None:
    """Start and end of `words` in the document, or None if they are not there."""
    needle = _simplify(words or "")[0].strip()
    if not needle:
        return None
    haystack, where = _simplify(document)
    at = haystack.find(needle)
    if at < 0:
        return None
    return where[at], where[at + len(needle) - 1] + 1


def mentions(number: float, words: str) -> bool:
    """True if the number itself is written in the words, as digits or spelled out."""
    found = {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", words)}
    found |= {float(WORDS.index(w)) for w in re.findall(r"[a-z]+", words.lower()) if w in WORDS}
    return any(abs(number - n) < 0.005 for n in found)


# For these, the number has to be printed in the evidence. Terms are left out because a quote may
# say "three years" where we store 36 months.
PRINTED = {
    "seats": "value",
    "price_per_seat": "value",
    "stated_annual_total": "value",
    "notice_days": "value",
    "increase": "percent",
    "minimum_seats": "value",
    "minimum_annual_spend": "value",
}


def keep_proven(document: str, quote: Quote) -> tuple[Quote, list[str]]:
    """Blank out every value that cannot be proven. Returns the clean quote and what was dropped."""
    data, dropped = quote.model_dump(), []
    for name, field in data.items():
        if isinstance(field, list):
            kept = []
            for fee in field:
                ok = locate(document, fee["evidence"]) and mentions(fee["amount"], fee["evidence"])
                kept.append(fee) if ok else dropped.append(f"{name}: {fee['name']}")
            data[name] = kept
            continue
        key = "percent" if name == "increase" else "value"
        value = field[key]
        if value is None:
            continue
        proven = locate(document, field["evidence"]) is not None
        # "Price stays the same" proves a 0% increase without printing a zero.
        if proven and name in PRINTED and value != 0:
            proven = mentions(value, field["evidence"])
        if not proven:
            field[key] = field["evidence"] = None
            dropped.append(name)
    return Quote.model_validate(data), dropped
