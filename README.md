# Quote X-Ray

Drop in a software quote. See what it really costs, and what to push back on.

**[Try it live](https://ianbarker-ai.github.io/quote-x-ray/)** with five example quotes. No sign-in needed.

![A quote on the left, its real three-year cost and four things to push back on at the right](docs/screenshot.png)

**Status:** working, and still being tested. The math and rules pass every test on seven made-up
quotes. The AI reader has matched the answer key on the one quote tried so far. A full scorecard,
including its mistakes, comes next.

## How it works

1. **Read.** Claude copies the facts out of the quote, with the exact words for each one.
2. **Prove.** Code checks that those words are really in the quote. No proof, no finding.
3. **Add up.** Plain Python works out each year's cost. The AI never does math.
4. **Flag.** Five written rules look for automatic renewals, price increases, long notice windows,
   minimums, and fees outside the headline price.
5. **Ask.** Pick the points you care about and copy a short, polite email to the vendor.

## What is where

| File | What it does |
|---|---|
| `engine/reader.py` | The only code that calls the Claude API |
| `engine/evidence.py` | The proof checks |
| `engine/costs.py` | The math |
| `engine/rules.py` | What counts as high, medium or low. Easy to edit. |
| `engine/findings.py` | The five checks |
| `server.py` | The web server |
| `web/` | The page. `web/engine.js` repeats the checks and math in the browser, and tests hold it to the Python. |
| `tests/quotes/` | Sample quotes and their answer keys |

## Run it

```
uv run pytest
uv run uvicorn server:app --reload
```

The samples work without any setup. There are two ways to read your own quote:

- **Inside Claude:** open the page as a Claude artifact. It uses the visitor's own Claude plan, so it
  needs no API key.
- **On its own site:** set two environment variables, `ANTHROPIC_API_KEY` and `ACCESS_CODE`.

After changing a quote, a rule or the instructions, run `uv run python -m scripts.make_samples`.

## Your quote

This app does not save or log quotes. The text is sent to the Claude API to be read, and Anthropic
may keep it for up to 30 days.

## Limits

It does not read scanned PDFs. It is not legal or financial advice.
