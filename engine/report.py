"""Quote text in, full report out."""

from . import costs, evidence, findings
from .schema import Quote


def build(document: str, raw: Quote) -> dict:
    quote, dropped = evidence.keep_proven(document, raw)
    found = findings.find(quote)
    for item in found:
        item["start"], item["end"] = evidence.locate(document, item["evidence"])
    last_day = findings.cancel_by(quote) if quote.auto_renews.value else None
    return {
        "vendor": quote.vendor.value,
        "product": quote.product.value,
        "text": document,
        "costs": costs.work_out(quote),
        "cancel_by": last_day.isoformat() if last_day else None,
        "findings": found,
        "dropped_no_proof": dropped,
        "fields": quote.model_dump(),
    }


def analyze(document: str) -> dict:
    from .reader import read_quote

    return build(document, read_quote(document))
