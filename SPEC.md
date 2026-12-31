# Quote X-Ray

(Called Fine Print in early planning.)

Drop in a software quote. See what it really costs, and what to push back on.

## Who it is for
Founders and operations leads about to sign or renew a software contract.

## The 10-second demo
Upload a quote. The real three-year cost appears next to the price on the page. Click any finding and
the exact line lights up in the document.

## Version 1
- [ ] Read a pasted or uploaded quote into structured fields with the Claude API (written, not yet scored)
- [x] Work out one-year and three-year cost in plain code, never by the AI
- [x] Flag auto-renewal, price increases, notice windows, minimums and add-on fees
- [x] Tie every finding to the exact line it came from, or do not show it
- [ ] Draft a short, polite email asking for better terms
- [ ] Public scorecard: planted issues caught, missed and wrong on 20 test quotes (7 written so far)

## Not in version 1
Accounts, saved documents, market price benchmarks, legal advice.

## Rules
- Uploads are not stored. Say plainly that text goes to the Claude API and may be kept there up to 30 days.
- All public examples use made-up quotes.
- Monthly API spending is capped.
- Uploads are limited to 4 MB, because Vercel refuses requests over 4.5 MB.

## Stack
Python (FastAPI), React, Claude API, Vercel, GitHub Actions for tests and the scorecard.

## Biggest risks
1. **The AI misreads a quote.** Every value needs its exact words, code checks them, and the scorecard
   shows the errors that get through.
2. **Someone runs up the API bill.** Live reading needs an access code until launch. Visitor and daily
   limits come before it is removed.
3. **People upload private documents.** Nothing is stored, and the page says where the text goes.

## Done when
A stranger can open the link on a phone, tap the sample quote, and understand it without help.
