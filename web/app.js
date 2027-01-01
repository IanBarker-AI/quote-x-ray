// The page. React without a build step: htm turns the html`...` strings into elements.
const { useEffect, useRef, useState } = React;
const html = htm.bind(React.createElement);

const LEVELS = { high: "High", medium: "Medium", low: "Low" };
const dollars = (n) => n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

// Cut part of the quote into pieces wherever a highlight or a price starts or ends.
// Two findings can share the same words.
function pieces(text, [from, to], spots) {
  const inside = text.slice(from, to);
  const prices = [...inside.matchAll(/\$\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?%/g)].map((m) => [from + m.index, from + m.index + m[0].length]);
  const edges = new Set([from, to]);
  [...spots, ...prices].forEach((spot) => spot.forEach((at) => at > from && at < to && edges.add(at)));
  const cuts = [...edges].sort((a, b) => a - b);
  const covers = ([a, b], start, end) => a <= start && b >= end;
  return cuts.slice(0, -1).map((start, i) => {
    const end = cuts[i + 1];
    return {
      start,
      words: text.slice(start, end),
      price: prices.some((p) => covers(p, start, end)),
      hits: spots.map((s, n) => (covers(s, start, end) ? n : -1)).filter((n) => n >= 0),
    };
  });
}

function Paper({ report, chosen, choose }) {
  const lit = useRef(null);
  const first = useRef(true);
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    lit.current?.scrollIntoView({ block: "center", behavior: calm ? "auto" : "smooth" });
  }, [chosen]);

  const { text } = report;
  const spots = report.findings.map((f) => Engine.locate(text, f.evidence));
  let placed = false;
  const show = (part) => pieces(text, part, spots).map((p) => {
    const words = p.price ? html`<b key=${p.start}>${p.words}</b>` : p.words;
    if (!p.hits.length) return html`<span key=${p.start}>${words}</span>`;
    const on = p.hits.includes(chosen);
    const ref = on && !placed ? lit : null;
    if (on) placed = true;
    return html`<mark key=${p.start} ref=${ref} className=${on ? "on" : ""} onClick=${() => choose(p.hits[0])}>${words}</mark>`;
  });

  // Rows of a table sit together in one <table>; everything else stands alone.
  const blocks = [];
  for (const block of layoutQuote(text)) {
    const last = blocks[blocks.length - 1];
    if (block.type === "table" && last?.type === "table" && !block.gap) last.rows.push(block.parts);
    else blocks.push(block.type === "table" ? { ...block, rows: [block.parts] } : block);
  }
  return html`<section className="card paper" aria-label="The quote">
    ${blocks.map((block, i) => {
      const { type, parts, gap } = block;
      const name = `${type}${gap ? " gap" : ""}`;
      if (type === "table") {
        return html`<div key=${i} className="table"><table><tbody>${block.rows.map((cells, r) => html`<tr key=${r}>${cells.map((c) =>
          r ? html`<td key=${c[0]}>${show(c)}</td>` : html`<th key=${c[0]}>${show(c)}</th>`)}</tr>`)}</tbody></table></div>`;
      }
      if (type === "title" || type === "heading") return html`<h3 key=${i} className=${name}>${show(parts[0])}</h3>`;
      if (parts.length === 2) return html`<div key=${i} className=${name}><span>${show(parts[0])}</span><span>${show(parts[1])}</span></div>`;
      return html`<p key=${i} className=${name}>${show(parts[0])}</p>`;
    })}
  </section>`;
}

function Cost({ costs, cancelBy }) {
  if (!costs.years) {
    return html`<section className="card cost"><h2>We can’t work out the cost yet</h2>
      <p className="soft">The quote does not say: ${costs.missing.join(", ")}. Ask the vendor for it.</p></section>`;
  }
  const page = costs.price_on_page;
  const rows = costs.years.map((y, i) => [`Year ${i + 1}`, y, ""]);
  if (page) rows.unshift(["Quoted", page, "page"]);
  const most = Math.max(...rows.map((r) => r[1])) || 1;
  const extra = costs.above_page > 0;
  const day = cancelBy && new Date(`${cancelBy}T12:00:00`).toLocaleDateString("en-US", { dateStyle: "long" });
  return html`<section className="card cost">
    <div className="totals">
      ${page && html`<div><p>Quoted for three years</p><p className="quoted">${dollars(page * 3)}</p></div>`}
      <div><p>Real three-year cost</p><p className="big">${dollars(costs.three_year)}</p></div>
    </div>
    ${extra && html`<p className="pill over">${dollars(costs.above_page)} more than quoted</p>`}
    ${costs.above_page === 0 && html`<p className="pill even">Matches the quote</p>`}
    <div className="years">${rows.map(([name, amount, kind]) => {
      const within = page ? Math.min(amount, page) : amount;
      return html`<div key=${name} className=${kind}><span>${name}</span>
        <span className="bar"><i style=${{ width: `${(within / most) * 100}%` }}></i>${amount > within && html`<i className="over" style=${{ width: `${((amount - within) / most) * 100}%` }}></i>`}</span>
        <b>${dollars(amount)}</b></div>`;
    })}</div>
    ${extra && html`<p className="key soft"><i></i>Above the quoted yearly price</p>`}
    <ul className="notes soft">
      ${day && html`<li key="day">Last safe day to cancel: ${day}.</li>`}
      ${costs.notes.map((n) => html`<li key=${n}>${n}</li>`)}
    </ul>
  </section>`;
}

function Findings({ findings, chosen, choose }) {
  const count = findings.length;
  return html`<section className="card finds">
    <header className=${count ? "" : "clear"}><span className="count">${count || "✓"}</span>
      <div><h2>${count ? `${count === 1 ? "Thing" : "Things"} to push back on` : "Nothing to push back on"}</h2>
      <p>${count ? "Tap one to see the exact words in the quote." : "We looked for five kinds of costly terms and found none."}</p></div></header>
    ${findings.map((f, i) => html`<button key=${i} aria-pressed=${i === chosen} onClick=${() => choose(i)}>
      <span><strong>${f.title}</strong><span className=${`level ${f.level}`}>${LEVELS[f.level]}</span></span>
      <span className="amount">${f.impact ? dollars(f.impact) : ""}</span>
      <span className="why">${f.meaning}</span>
      <span className="label">${f.impact_label || ""}</span>
    </button>`)}
  </section>`;
}

function Email({ report }) {
  const [picked, setPicked] = useState(() => report.findings.map((f) => f.level === "high"));
  const [edited, setEdited] = useState(null);
  const [copied, setCopied] = useState("");
  if (!report.findings.length) return null;
  const text = edited ?? Engine.email(report.product, report.findings.filter((f, i) => picked[i]));
  const flip = (n) => { setPicked(picked.map((p, i) => (i === n ? !p : p))); setEdited(null); setCopied(""); };
  const copy = () => navigator.clipboard.writeText(text)
    .then(() => setCopied("Copied")).catch(() => setCopied("Select the text and copy it"));
  return html`<section className="card email">
    <div><h2>Ask for better terms</h2>
      <p className="soft">Choose what to ask for. You can edit the email before you copy it.</p>
      ${report.findings.map((f, i) => html`<label key=${i} className="tick"><input id=${`ask-${i}`} type="checkbox" checked=${picked[i]} onChange=${() => flip(i)}/>
        <span>${f.type === "extra_fee" ? f.meaning.split(":")[0] : f.title}</span></label>`)}</div>
    <div><textarea id="email" aria-label="Email" placeholder="Choose at least one thing to ask for" value=${text} onChange=${(e) => { setEdited(e.target.value); setCopied(""); }}></textarea>
      <button className="go" disabled=${!text.trim()} onClick=${copy}>${copied || "Copy email"}</button></div>
  </section>`;
}

function Report({ report }) {
  const [chosen, choose] = useState(0);
  return html`<div><div className="split">
    <${Paper} report=${report} chosen=${chosen} choose=${choose}/>
    <div className="results">
      <${Cost} costs=${report.costs} cancelBy=${report.cancel_by}/>
      <${Findings} findings=${report.findings} chosen=${chosen} choose=${choose}/>
    </div>
  </div><${Email} report=${report}/></div>`;
}

// Reading a quote. There are two ways: ask Claude on the visitor's own plan (when the page is open
// inside Claude), or ask our server (on the public site).

async function readWithPlan(sample, text, data) {
  const prompt = `${data.instructions}

Reply with only one JSON object that matches this JSON Schema. Include every field.
${JSON.stringify(data.schema)}

<quote>
${text}
</quote>`;
  const reading = await sample.json(prompt);
  return Engine.build(text, reading, data.rules);
}

async function readWithServer(text, code) {
  const body = new FormData();
  body.append("text", text);
  const answer = await fetch("api/analyze", { method: "POST", body, headers: { "x-access-code": encodeURIComponent(code) } });
  const report = await answer.json();
  if (!answer.ok) throw { say: typeof report.detail === "string" ? report.detail : undefined };
  return report;
}

const PLAN_ERRORS = {
  not_granted: "Claude was not allowed to read the quote. Refresh the page, try again and choose Allow.",
  sampling_disabled: "Claude is not available on this account.",
  rate_limited: "You have reached a usage limit on your Claude plan. Please try again later.",
  session_expired: "Please sign in to Claude again.",
  refused: "Claude would not read this text. Is it a software quote?",
};

async function pdfText(file) {
  if (file.size > 4 * 1024 * 1024) throw { say: "That file is over 4 MB." };
  const pdf = await import("./lib/pdf.min.js");
  pdf.GlobalWorkerOptions.workerSrc = new URL("lib/pdf.worker.min.js", document.baseURI).href;
  let doc;
  try {
    doc = await pdf.getDocument({ data: await file.arrayBuffer() }).promise;
  } catch (problem) {
    console.error(problem);
    throw { say: "We could not open that PDF. Try copying its text and pasting it instead." };
  }
  if (doc.numPages > 30) throw { say: "That PDF is over 30 pages." };
  const pages = [];
  for (let n = 1; n <= doc.numPages; n++) {
    const { items } = await (await doc.getPage(n)).getTextContent();
    const lines = [{ text: "", width: 0, y: 0 }];
    for (const item of items) {
      const line = lines[lines.length - 1];
      line.text += item.str;
      if (item.str.trim()) line.y = item.transform[5];
      line.width += item.width || 0;
      if (item.hasEOL) lines.push({ text: "", width: 0, y: 0 });
    }
    pages.push(Engine.unwrap(lines));
  }
  const text = pages.join("\n").trim();
  if (text.length < 40) throw { say: "That PDF looks like a scan. Only PDFs with real text work." };
  return text;
}

function OwnQuote({ data, sample, live, text, setText, done }) {
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  if (!sample && !live) {
    return html`<section className="card form"><h2>Your own quote is coming soon</h2>
      <p>Reading a new quote uses AI, which is not switched on in this public demo yet. The five examples show exactly what you would get.</p>
      <p><a href="https://github.com/IanBarker-AI/quote-x-ray">See how it works on GitHub</a></p></section>`;
  }
  const attempt = async (label, work) => {
    setBusy(label);
    setError("");
    try {
      await work();
    } catch (problem) {
      console.error(problem);
      setError(problem?.say || PLAN_ERRORS[problem?.code] || "Something went wrong. Please try again.");
    }
    setBusy("");
  };
  const upload = (event) => {
    const file = event.target.files[0];
    event.target.value = "";
    if (file) attempt("Opening the PDF…", async () => setText(await pdfText(file)));
  };
  const send = (event) => {
    event.preventDefault();
    const quote = text.trim();
    if (quote.length < 40) return setError("There is not enough text to read.");
    if (quote.length > 60000) return setError("That quote is too long. Paste only the pricing and terms.");
    attempt("Reading your quote. This can take a minute…", async () =>
      done(sample ? await readWithPlan(sample, quote, data) : await readWithServer(quote, code)));
  };
  return html`<form className="card form" onSubmit=${send}>
    <h2>Check a quote</h2>
    <div><p>No quote handy? Fill in a made-up one:</p>
      <div className="pick small">${data.practice.map((p) => html`<button type="button" key=${p.name} onClick=${() => { setText(p.text); setError(""); }}>${p.name}</button>`)}</div></div>
    <label>Quote text<textarea id="text" placeholder="Paste a quote here" value=${text} onChange=${(e) => setText(e.target.value)}></textarea></label>
    <label>Or choose a PDF, up to 4 MB<input id="file" type="file" accept="application/pdf" disabled=${!!busy} onChange=${upload}/></label>
    ${!sample && html`<label>Access code<input id="code" type="password" autoComplete="off" value=${code} onChange=${(e) => setCode(e.target.value)}/></label>`}
    <p className="soft">${sample
      ? "This uses your own Claude plan, and Claude may ask you to allow it. This page does not save your quote."
      : "This site does not save your quote. Its text is sent to Anthropic’s Claude API to be read, and Anthropic may keep it for up to 30 days."}</p>
    ${error && html`<p className="error" role="alert">${error}</p>`}
    <button className="go" disabled=${!!busy || !text.trim() || (!sample && !code)}>${busy || "Check this quote"}</button>
  </form>`;
}

function App({ saved }) {
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [live, setLive] = useState(false);
  const [claudeSample, setClaudeSample] = useState(null);
  const [view, setView] = useState(saved.view || "01-crm");
  const [text, setText] = useState(saved.text || "");
  const [own, setOwn] = useState(null);
  keep = { view, text };

  useEffect(() => {
    fetch("data.json").then((r) => r.json()).then(setData).catch(() => setFailed(true));
    fetch("api/status").then((r) => r.json()).then((s) => setLive(s.live === true)).catch(() => {});
    // Wrapped in a function because React would otherwise call it.
    window.claude?.use?.("sample").then((s) => s && setClaudeSample(() => s)).catch(() => {});
  }, []);

  const sample = data?.samples.find((s) => s.id === view);
  return html`<main>
    <h1><svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8"/><path d="M9 11h14M9 16h14M9 21h8"/></svg>Quote X-Ray</h1>
    <p className="lead">See what a software quote really costs, and what to push back on.</p>
    <nav className="pick" aria-label="Choose a quote">
      ${data && html`<span className="soft">Example quotes</span>`}
      ${data?.samples.map((s) => html`<button key=${s.id} aria-pressed=${view === s.id} onClick=${() => setView(s.id)}>${s.name}</button>`)}
      ${data && html`<button className="own" aria-pressed=${view === "own"} onClick=${() => { setView("own"); setOwn(null); }}>Check your own quote</button>`}
    </nav>
    ${failed && html`<p className="error">The samples did not load. Please refresh the page.</p>`}
    ${sample && html`<${Report} key=${view} report=${sample.report}/>`}
    ${data && view === "own" && (own
      ? html`<div><p className="again"><button onClick=${() => setOwn(null)}>Check another quote</button></p><${Report} report=${own}/></div>`
      : html`<${OwnQuote} data=${data} sample=${claudeSample} live=${live} text=${text} setText=${setText} done=${setOwn}/>`)}
    <footer className="soft">The sample quotes, vendors and prices are made up. This is not legal or financial advice.</footer>
  </main>`;
}

// When Claude refreshes the page for a new version, put back what was typed.
let keep = {};
const hot = window.claude?.hot;
hot?.snapshot?.(() => keep);
const start = (saved) => ReactDOM.createRoot(document.getElementById("app")).render(html`<${App} saved=${saved || {}}/>`);
if (hot?.ready) hot.ready(start);
else start(hot?.data);
