// The page. React without a build step: htm turns the html`...` strings into elements.
const { useEffect, useRef, useState } = React;
const html = htm.bind(React.createElement);

const LEVELS = { high: "High", medium: "Medium", low: "Low" };
const dollars = (n) => n.toLocaleString("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });

// Cut the quote into plain and highlighted pieces. Two findings can share the same line.
function pieces(text, findings) {
  const edges = new Set([0, text.length]);
  findings.forEach((f) => edges.add(f.start).add(f.end));
  const cuts = [...edges].sort((a, b) => a - b);
  return cuts.slice(0, -1).map((start, i) => {
    const end = cuts[i + 1];
    const hits = findings.map((f, n) => (f.start <= start && f.end >= end ? n : -1)).filter((n) => n >= 0);
    return { start, words: text.slice(start, end), hits };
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
  let placed = false;
  return html`<section className="card paper" aria-label="The quote">
    ${pieces(report.text, report.findings).map((p) => {
      if (!p.hits.length) return html`<span key=${p.start}>${p.words}</span>`;
      const on = p.hits.includes(chosen);
      const ref = on && !placed ? lit : null;
      if (on) placed = true;
      return html`<mark key=${p.start} ref=${ref} className=${on ? "on" : ""} onClick=${() => choose(p.hits[0])}>${p.words}</mark>`;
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
  const most = Math.max(...rows.map((r) => r[1]));
  const day = cancelBy && new Date(`${cancelBy}T12:00:00`).toLocaleDateString("en-US", { dateStyle: "long" });
  return html`<section className="card cost">
    <p className="soft">Real three-year cost</p>
    <p className="big">${dollars(costs.three_year)}</p>
    ${costs.above_page > 0 && html`<p className="above">${dollars(costs.above_page)} more than the quoted price suggests</p>`}
    ${costs.above_page === 0 && html`<p className="above">Exactly what the quoted price suggests</p>`}
    <div className="years">${rows.map(([name, amount, kind]) => html`<div key=${name} className=${kind}>
      <span>${name}</span><i style=${{ width: `${(amount / most) * 100}%` }}></i><b>${dollars(amount)}</b></div>`)}</div>
    <ul className="notes soft">
      ${day && html`<li key="day">Last safe day to cancel: ${day}.</li>`}
      ${costs.notes.map((n) => html`<li key=${n}>${n}</li>`)}
    </ul>
  </section>`;
}

function Findings({ findings, chosen, choose }) {
  const count = findings.length;
  return html`<section className="card finds">
    <header><h2>${count ? `${count} ${count === 1 ? "thing" : "things"} to push back on` : "Nothing to push back on"}</h2>
      <p className="soft">${count ? "Tap one to see the exact words in the quote." : "We looked for five kinds of costly terms and found none."}</p></header>
    ${findings.map((f, i) => html`<button key=${i} aria-pressed=${i === chosen} onClick=${() => choose(i)}>
      <span><strong>${f.title}</strong><span className=${`level ${f.level}`}>${LEVELS[f.level]}</span></span>
      <span className="amount">${f.impact ? dollars(f.impact) : ""}</span>
      <span className="why">${f.meaning}</span>
      <span className="label">${f.impact_label || ""}</span>
    </button>`)}
  </section>`;
}

function Report({ report }) {
  const [chosen, choose] = useState(0);
  return html`<div className="split">
    <${Paper} report=${report} chosen=${chosen} choose=${choose}/>
    <div className="results">
      <${Cost} costs=${report.costs} cancelBy=${report.cancel_by}/>
      <${Findings} findings=${report.findings} chosen=${chosen} choose=${choose}/>
    </div>
  </div>`;
}

function OwnQuote({ live, done }) {
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (!live) {
    return html`<section className="card form"><h2>Reading your own quote comes next</h2>
      <p>This preview only has the sample quotes. Pasting text and uploading a PDF work once the site is connected to the Claude API.</p></section>`;
  }
  const send = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    const body = new FormData();
    if (file) body.append("file", file);
    else body.append("text", text);
    try {
      const answer = await fetch("api/analyze", { method: "POST", body, headers: { "x-access-code": encodeURIComponent(code) } });
      const data = await answer.json();
      if (!answer.ok) throw new Error(typeof data.detail === "string" ? data.detail : "");
      done(data);
    } catch (problem) {
      const known = problem.message && !(problem instanceof TypeError) && !(problem instanceof SyntaxError);
      setError(known ? problem.message : "Something went wrong. Please try again.");
      setBusy(false);
    }
  };
  return html`<form className="card form" onSubmit=${send}>
    <h2>Check your own quote</h2>
    <label>Paste the quote<textarea id="text" value=${text} disabled=${!!file} onChange=${(e) => setText(e.target.value)}></textarea></label>
    <label>Or upload a PDF, up to 4 MB<input id="file" type="file" accept="application/pdf" onChange=${(e) => setFile(e.target.files[0] || null)}/></label>
    <label>Access code<input id="code" type="password" autoComplete="off" value=${code} onChange=${(e) => setCode(e.target.value)}/></label>
    <p className="soft">This site does not save your quote. Its text is sent to Anthropic’s Claude API to be read, and Anthropic may keep it for up to 30 days.</p>
    ${error && html`<p className="error" role="alert">${error}</p>`}
    <button className="go" disabled=${busy || !code || !(file || text.trim())}>${busy ? "Reading your quote…" : "Check this quote"}</button>
  </form>`;
}

function App() {
  const [samples, setSamples] = useState(null);
  const [failed, setFailed] = useState(false);
  const [live, setLive] = useState(false);
  const [view, setView] = useState("01-crm");
  const [own, setOwn] = useState(null);

  useEffect(() => {
    fetch("samples.json").then((r) => r.json()).then(setSamples).catch(() => setFailed(true));
    fetch("api/status").then((r) => r.json()).then((s) => setLive(s.live === true)).catch(() => {});
  }, []);

  const sample = samples?.find((s) => s.id === view);
  return html`<main>
    <h1>Quote X-Ray</h1>
    <p className="lead">See what a software quote really costs, and what to push back on.</p>
    <nav className="pick" aria-label="Choose a quote">
      ${samples?.map((s) => html`<button key=${s.id} aria-pressed=${view === s.id} onClick=${() => setView(s.id)}>${s.name}</button>`)}
      <button className="own" aria-pressed=${view === "own"} onClick=${() => { setView("own"); setOwn(null); }}>Use your own quote</button>
    </nav>
    ${failed && html`<p className="error">The samples did not load. Please refresh the page.</p>`}
    ${sample && html`<${Report} key=${view} report=${sample.report}/>`}
    ${view === "own" && (own ? html`<${Report} report=${own}/>` : html`<${OwnQuote} live=${live} done=${setOwn}/>`)}
    <footer className="soft">The sample quotes, vendors and prices are made up. This is not legal or financial advice.</footer>
  </main>`;
}

ReactDOM.createRoot(document.getElementById("app")).render(html`<${App}/>`);
