"""The web server. Quotes are read in memory and never written to disk or to a log."""

import hmac
import io
import os
from urllib.parse import unquote

from fastapi import FastAPI, Form, Header, HTTPException, UploadFile
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from engine.reader import CouldNotRead
from engine.report import analyze

MAX_FILE = 4 * 1024 * 1024  # Vercel refuses requests over 4.5 MB
MAX_PAGES = 30
MAX_TEXT = 60_000

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def _live() -> bool:
    return bool(os.getenv("ACCESS_CODE") and os.getenv("ANTHROPIC_API_KEY"))


def _pdf_text(data: bytes) -> str:
    try:
        pages = PdfReader(io.BytesIO(data)).pages
        if len(pages) > MAX_PAGES:
            raise HTTPException(413, f"That PDF is over {MAX_PAGES} pages.")
        return "\n".join(page.extract_text() for page in pages)
    except (PyPdfError, ValueError, KeyError) as error:
        raise HTTPException(400, "We could not open that PDF.") from error


@app.get("/api/status")
def status() -> dict:
    return {"live": _live()}


@app.post("/api/analyze")
def analyze_quote(
    text: str = Form(""),
    file: UploadFile | None = None,
    x_access_code: str = Header(""),
) -> dict:
    if not _live():
        raise HTTPException(503, "Reading your own quote is not turned on yet.")
    if not hmac.compare_digest(unquote(x_access_code).encode(), os.environ["ACCESS_CODE"].encode()):
        raise HTTPException(401, "That access code is not right.")
    if file is not None:
        data = file.file.read(MAX_FILE + 1)
        if len(data) > MAX_FILE:
            raise HTTPException(413, "That file is over 4 MB.")
        if not data.startswith(b"%PDF"):
            raise HTTPException(400, "Please upload a PDF, or paste the text.")
        text = _pdf_text(data)
    text = text.strip()
    if len(text) < 40:
        raise HTTPException(400, "There is not enough text to read. Scanned PDFs do not work yet.")
    if len(text) > MAX_TEXT:
        raise HTTPException(413, "That quote is too long. Paste only the pricing and terms.")
    try:
        return analyze(text)
    except CouldNotRead as error:
        raise HTTPException(502, str(error)) from error


app.frontend("/", directory="web")
