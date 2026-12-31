import io

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

import server

GOOD = {"x-access-code": "open-sesame"}
TEXT = "A quote with enough words in it to be worth reading. " * 3


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ACCESS_CODE", "open-sesame")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    monkeypatch.setattr(server, "analyze", lambda text: {"text": text})
    return TestClient(server.app)


def test_off_until_a_code_and_key_are_set(client, monkeypatch):
    monkeypatch.delenv("ACCESS_CODE")
    assert client.get("/api/status").json() == {"live": False}
    assert client.post("/api/analyze", data={"text": TEXT}, headers=GOOD).status_code == 503


def test_wrong_code(client):
    assert client.post("/api/analyze", data={"text": TEXT}).status_code == 401


def test_code_with_symbols(client, monkeypatch):
    monkeypatch.setenv("ACCESS_CODE", "50% off é")
    headers = {"x-access-code": "50%25%20off%20%C3%A9"}
    assert client.post("/api/analyze", data={"text": TEXT}, headers=headers).status_code == 200


def test_text_goes_through(client):
    r = client.post("/api/analyze", data={"text": TEXT}, headers=GOOD)
    assert r.json() == {"text": TEXT.strip()}


@pytest.mark.parametrize(
    ("data", "code"),
    [(b"hello", 400), (b"%PDF broken", 400), (b"%PDF" + b"0" * server.MAX_FILE, 413)],
)
def test_bad_files(client, data, code):
    r = client.post("/api/analyze", files={"file": ("q.pdf", data)}, headers=GOOD)
    assert r.status_code == code


def test_pdf_with_no_text_is_explained(client):
    pdf = PdfWriter()
    pdf.add_blank_page(200, 200)
    out = io.BytesIO()
    pdf.write(out)
    r = client.post("/api/analyze", files={"file": ("q.pdf", out.getvalue())}, headers=GOOD)
    assert r.status_code == 400
    assert "Scanned" in r.json()["detail"]


def test_page_is_served(client):
    assert "Quote X-Ray" in client.get("/").text
