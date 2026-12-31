// Reads [[text, reading], ...] as JSON on stdin and prints the page engine's report for each.
const Engine = require("../web/engine.js");
const { rules, cases } = JSON.parse(require("fs").readFileSync(0, "utf8"));
console.log(JSON.stringify(cases.map(([text, reading]) => Engine.build(text, reading, rules))));
