// Turns the plain text of a quote into a laid-out document: title, headings, label and value rows,
// numbered terms and tables. It only decides how text looks. Every block keeps its position in the
// original text, so highlights still land on the exact words and nothing is left out.
const layoutQuote = (() => {
  const CAPS = /^[^a-z]*[A-Z]{3}[^a-z]*$/;

  function isHeading(line, before, after) {
    const words = line.trim();
    if (words.length > 40 || /[$_]|: |[.,;:!?]$/.test(words) || !/[A-Za-z]{3}/.test(words)) return false;
    if (CAPS.test(words)) return true;
    return !before.trim() && !!after.trim() && !/\s{3,}/.test(words);
  }

  return (text) => {
    const lines = [];
    let at = 0;
    for (const words of text.split("\n")) {
      lines.push({ words, start: at });
      at += words.length + 1;
    }
    const blocks = [];
    let gap = false;
    lines.forEach(({ words, start }, i) => {
      if (!words.trim()) { gap = true; return; }
      const from = start + words.length - words.trimStart().length;
      const to = start + words.trimEnd().length;
      const line = words.trim();
      const add = (type, parts) => { blocks.push({ type, parts, gap }); gap = false; };
      const before = lines[i - 1]?.words ?? "", after = lines[i + 1]?.words ?? "";

      if (!blocks.length && line.length <= 60) return add("title", [[from, to]]);
      if (blocks.length === 1 && !gap && blocks[0].type === "title" && !line.includes(": ")) return add("subtitle", [[from, to]]);

      // Columns split by runs of spaces, on two or more lines in a row
      const cells = [...line.matchAll(/\S+(?: \S+)*/g)].map((m) => [from + m.index, from + m.index + m[0].length]);
      const wide = (other) => other.trim().split(/\s{2,}/).length === cells.length;
      if (cells.length >= 3 && (wide(before) || wide(after))) return add("table", cells);

      if (isHeading(words, before, after)) return add("heading", [[from, to]]);

      const number = /^(?:\d{1,2}[.)]|[a-z][.)]|[-•*]) +/.exec(line);
      if (number) return add("item", [[from, from + number[0].trimEnd().length], [from + number[0].length, to]]);

      const row = /^([A-Z][^:.$]{1,47}):\s+(?=\S)/.exec(line);
      if (row && line.length < 110 && !line.includes("___")) return add("row", [[from, from + row[1].length], [from + row[0].length, to]]);

      add("text", [[from, to]]);
    });
    return blocks;
  };
})();
if (typeof module !== "undefined") module.exports = layoutQuote;
