// The same proof checks, math and rules as the Python in engine/, for when the page runs on its own.
// tests/test_page_engine.py runs both on hundreds of quotes and fails if any answer differs.
const Engine = (() => {
  const SWAPS = { "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-" };
  const WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen " +
    "fifteen sixteen seventeen eighteen nineteen twenty").split(" ");
  const PRINTED = ["seats", "price_per_seat", "stated_annual_total", "notice_days", "increase", "minimum_seats", "minimum_annual_spend"];
  const PER_YEAR = { month: 12, year: 1 };
  const ORDER = { high: 0, medium: 1, low: 2 };
  const cents = (n) => Math.round(n * 100 + 1e-6) / 100;
  const money = (n) => "$" + Math.round(n + 1e-9).toLocaleString("en-US");

  // Proof

  function simplify(text) {
    const out = [], where = [];
    for (let i = 0; i < text.length; i++) {
      let ch = text[i];
      if (/\s/.test(ch)) {
        if (out[out.length - 1] === " ") continue;
        ch = " ";
      }
      out.push(SWAPS[ch] || ch);
      where.push(i);
    }
    return [out.join(""), where];
  }

  function locate(text, words) {
    const needle = simplify(words || "")[0].trim();
    if (!needle) return null;
    const [haystack, where] = simplify(text);
    const at = haystack.indexOf(needle);
    return at < 0 ? null : [where[at], where[at + needle.length - 1] + 1];
  }

  function mentions(number, words) {
    const found = (words.match(/\d[\d,]*(?:\.\d+)?/g) || []).map((n) => Number(n.replaceAll(",", "")));
    for (const w of words.toLowerCase().match(/[a-z]+/g) || []) if (WORDS.includes(w)) found.push(WORDS.indexOf(w));
    return found.some((n) => Math.abs(number - n) < 0.005);
  }

  // Make sure the AI's answer has the shape we asked for. Anything odd becomes "not stated".
  function tidy(raw) {
    const num = (n) => (typeof n === "number" && Number.isFinite(n) && n >= 0 ? n : null);
    const whole = (n) => (Number.isInteger(n) && n >= 0 ? n : null);
    const str = (s) => (typeof s === "string" && s.trim() ? s : null);
    const period = (p) => (p in PER_YEAR ? p : null);
    const field = (name, check) => {
      const f = raw?.[name] ?? {};
      return { ...f, value: check(f.value), evidence: str(f.evidence) };
    };
    const fees = (name) => (Array.isArray(raw?.[name]) ? raw[name] : [])
      .filter((f) => f && num(f.amount) !== null && str(f.name) && str(f.evidence));
    const up = raw?.increase ?? {};
    const price = field("price_per_seat", num);
    return {
      vendor: field("vendor", str), product: field("product", str), start_date: field("start_date", str),
      seats: field("seats", whole), term_months: field("term_months", whole),
      renewal_term_months: field("renewal_term_months", whole), notice_days: field("notice_days", whole),
      minimum_seats: field("minimum_seats", whole),
      stated_annual_total: field("stated_annual_total", num), minimum_annual_spend: field("minimum_annual_spend", num),
      price_per_seat: { ...price, period: period(price.period) },
      auto_renews: field("auto_renews", (b) => (typeof b === "boolean" ? b : null)),
      increase: {
        percent: num(up.percent), timing: up.timing === "at_renewal" ? "at_renewal" : "every_year",
        is_maximum: up.is_maximum === true, evidence: str(up.evidence),
      },
      one_time_fees: fees("one_time_fees"),
      recurring_fees: fees("recurring_fees").filter((f) => period(f.period)),
    };
  }

  function keepProven(text, q) {
    const dropped = [];
    for (const [name, field] of Object.entries(q)) {
      if (Array.isArray(field)) {
        q[name] = field.filter((fee) => {
          const ok = locate(text, fee.evidence) && mentions(fee.amount, fee.evidence);
          if (!ok) dropped.push(`${name}: ${fee.name}`);
          return ok;
        });
        continue;
      }
      const key = name === "increase" ? "percent" : "value";
      const value = field[key];
      if (value === null) continue;
      let proven = locate(text, field.evidence) !== null;
      if (proven && PRINTED.includes(name) && value !== 0) proven = mentions(value, field.evidence);
      if (!proven) {
        field[key] = field.evidence = null;
        dropped.push(name);
      }
    }
    return dropped;
  }

  // Math

  const sum = (list) => list.reduce((a, b) => a + b, 0);
  const perYear = (fee) => fee.amount * PER_YEAR[fee.period];

  const MINIMUMS = ["minimum_seats", "minimum_annual_spend"];

  // `minimums` lists which minimums to count.
  function yearlyBase(q, minimums = MINIMUMS) {
    const least = (name) => (minimums.includes(name) && q[name].value) || 0;
    const price = q.price_per_seat, seats = q.seats.value;
    let total;
    if (price.value !== null && price.period && seats !== null) {
      const billed = Math.max(seats, least("minimum_seats"));
      total = billed * price.value * PER_YEAR[price.period] + sum(q.recurring_fees.map(perYear));
    } else if (q.stated_annual_total.value !== null) {
      total = q.stated_annual_total.value + sum(q.recurring_fees.filter((f) => !f.in_stated_total).map(perYear));
    } else return null;
    return Math.max(total, least("minimum_annual_spend"));
  }

  function increasesBy(month, q) {
    if (q.increase.timing !== "at_renewal") return Math.floor(month / 12);
    const term = q.term_months.value || 12;
    return month < term ? 0 : 1 + Math.floor((month - term) / (q.renewal_term_months.value || term));
  }

  // Cost from one month up to another. Adds up the rates first to keep rounding error tiny.
  function span(q, from, to, { rising = true, minimums = MINIMUMS } = {}) {
    const rate = rising ? 1 + (q.increase.percent || 0) / 100 : 1;
    let rates = 0;
    for (let m = from; m < to; m++) rates += rate ** increasesBy(m, q);
    return (yearlyBase(q, minimums) * rates) / 12;
  }

  function workOut(q) {
    const price = q.price_per_seat;
    if (yearlyBase(q) === null) {
      const missing = [];
      if (q.seats.value === null) missing.push("number of seats");
      if (price.value === null || !price.period) missing.push("price per seat");
      return { missing: missing.length ? missing : ["price"], years: null, three_year: null };
    }
    const once = sum(q.one_time_fees.map((f) => f.amount));
    const years = [0, 12, 24].map((m) => cents(span(q, m, m + 12) + (m ? 0 : once)));
    const total = cents(sum(years));
    let page = q.stated_annual_total.value;
    if (page === null && price.value !== null && price.period && q.seats.value !== null) {
      page = q.seats.value * price.value * PER_YEAR[price.period];
    }
    page = page === null ? null : cents(page);
    const notes = [];
    if (q.increase.percent === null) notes.push("The quote does not say what happens to the price later, so we kept it flat.");
    else if (q.increase.is_maximum) notes.push(`The increase is “up to” ${q.increase.percent}%. We used the full amount.`);
    if ((q.term_months.value || 0) < 36) notes.push("Three years assumes you keep the software after the first term.");
    return {
      missing: [], price_on_page: page, years, three_year: total,
      above_page: page === null ? null : cents(total - 3 * page), notes,
    };
  }

  // Findings

  function cancelBy(q) {
    const start = /^(\d{4})-(\d{2})-(\d{2})$/.exec(q.start_date.value || "");
    if (!start || !q.term_months.value || !q.notice_days.value) return null;
    const [y, m, d] = start.slice(1).map(Number);
    if (m < 1 || m > 12 || d < 1 || d > new Date(Date.UTC(y, m, 0)).getUTCDate()) return null;
    const month = m - 1 + q.term_months.value;
    const lastDay = new Date(Date.UTC(y, month + 1, 0)).getUTCDate();
    return new Date(Date.UTC(y, month, Math.min(d, lastDay) - 1 - q.notice_days.value)).toISOString().slice(0, 10);
  }

  function find(q, rules) {
    const found = [];
    const level = (n, bar) => bar.find(([atLeast]) => n >= atLeast)[1];
    const add = (type, title, meaning, ask, lvl, evidence, impact, label) =>
      found.push({ type, title, meaning, ask, level: lvl, impact: impact ? cents(impact) : null, impact_label: impact ? label : null, evidence });
    const base = yearlyBase(q);
    const priced = base !== null;

    if (q.auto_renews.value) {
      const months = q.renewal_term_months.value || q.term_months.value || 12;
      const term = q.term_months.value, more = q.renewal_term_months.value;
      add("auto_renewal", "Renews by itself", `If you forget to cancel, you are signed up for another ${months} months.`,
        "Can we make renewal opt-in, so it only continues if we both sign again?",
        level(months, rules.AUTO_RENEWAL), q.auto_renews.evidence,
        priced && term && more ? cents(span(q, term, term + more)) : null, "locked in if you miss the date");
    }
    if (q.increase.percent) {
      const when = q.increase.timing === "at_renewal" ? "at each renewal" : "every year";
      const upTo = q.increase.is_maximum ? "up to " : "";
      add("price_increase", "Price goes up",
        `Your price ${upTo ? "can rise up to" : "rises"} ${q.increase.percent}% ${when}.`,
        `The quote allows a price increase of ${upTo}${q.increase.percent}% ${when}. Can we lock today's price for three years?`,
        level(q.increase.percent, rules.PRICE_INCREASE), q.increase.evidence,
        priced ? cents(span(q, 0, 36) - span(q, 0, 36, { rising: false })) : 0, "added over three years");
    }
    const days = q.notice_days.value || 0;
    if (q.auto_renews.value && days > rules.NOTICE_OK_UP_TO) {
      const last = cancelBy(q);
      const by = last ? ` Say no by ${new Date(last).toLocaleDateString("en-US", { dateStyle: "long", timeZone: "UTC" })}.` : "";
      add("notice_window", "Early cancellation deadline", `You must cancel ${days} days before the term ends.${by}`,
        `Can we shorten the ${days}-day cancellation notice to 30 days?`,
        level(days, rules.NOTICE_DAYS), q.notice_days.evidence);
    }
    const seats = q.seats.value || 0, floor = q.minimum_seats.value || 0, spend = q.minimum_annual_spend.value || 0;
    const seatText = floor <= seats ? `You cannot drop below ${floor} seats.` : `You need ${seats} seats but pay for at least ${floor}.`;
    for (const [amount, now, name, text, ask] of [
      [floor, seats, "minimum_seats", seatText, `Can we remove the ${floor}-seat minimum and pay for the seats we use?`],
      [spend, yearlyBase(q, []) || 0, "minimum_annual_spend", `You owe at least ${money(spend)} a year.`,
        `Can we remove the ${money(spend)} yearly minimum and pay for what we use?`],
    ]) {
      if (!amount) continue;
      const extra = priced ? cents(span(q, 0, 36, { minimums: [name] }) - span(q, 0, 36, { minimums: [] })) : 0;
      const near = now && (amount / now) * 100 >= rules.MINIMUM_CLOSE;
      add("minimum", "Minimum you must pay", text, ask, extra ? "high" : near ? "medium" : "low", q[name].evidence, extra, "extra over three years");
    }
    const year = q.stated_annual_total.value || base || 1;
    for (const fee of [...q.one_time_fees, ...q.recurring_fees.filter((f) => !f.in_stated_total)]) {
      const yearly = "period" in fee;
      const amount = yearly ? perYear(fee) : fee.amount;
      if (!amount) continue;
      add("extra_fee", "Fee outside the price", `${fee.name}: ${money(amount)}${yearly ? " a year" : " once"}, on top of the yearly price.`,
        yearly ? `Can you include this in the price: ${fee.name}, ${money(amount)} a year?` : `Can you waive or reduce this one-time charge: ${fee.name}, ${money(amount)}?`,
        level((amount / year) * 100, rules.EXTRA_FEES), fee.evidence, yearly ? amount * 3 : amount, yearly ? "over three years" : "in year one");
    }
    return found.sort((a, b) => ORDER[a.level] - ORDER[b.level] || (b.impact || 0) - (a.impact || 0));
  }

  function build(text, raw, rules) {
    const q = tidy(raw);
    const dropped = keepProven(text, q);
    return {
      vendor: q.vendor.value, product: q.product.value, text, costs: workOut(q),
      cancel_by: q.auto_renews.value ? cancelBy(q) : null, findings: find(q, rules), dropped_no_proof: dropped,
    };
  }

  // The pushback email. Built from the findings, so it can only say what the quote says.
  function email(product, asks) {
    if (!asks.length) return "";
    const list = asks.map((f) => `- ${f.ask}`).join("\n");
    return `Hi,

Thank you for the quote${product ? ` for ${product}` : ""}. We are interested, and I would like to settle ${asks.length === 1 ? "one point" : "a few points"} before we sign:

${list}

If you can agree to ${asks.length === 1 ? "this" : "these"}, please send an updated quote and I will review it right away.

Thank you`;
  }

  // PDFs break lines wherever the page ends. Join a line to the next one when it ran the full width,
  // and start a new paragraph when the space below it is bigger than usual. `y` counts up the page.
  function unwrap(all) {
    const lines = all.filter((l) => l.text.trim());
    const below = lines.map((l, i) => (i < lines.length - 1 ? l.y - lines[i + 1].y : 0));
    const sizes = below.filter((g) => g > 0).sort((a, b) => a - b);
    const usual = sizes[Math.floor(sizes.length / 4)] || 0;
    const full = Math.max(0, ...lines.map((l) => l.width)) * 0.8;
    return lines.map((line, i) => {
      if (i === lines.length - 1) return line.text.trim();
      const gap = below[i] > usual * 1.3 ? "\n\n" : line.width >= full ? " " : "\n";
      return line.text.trim() + gap;
    }).join("");
  }

  return { build, locate, email, unwrap };
})();
if (typeof module !== "undefined") module.exports = Engine;
