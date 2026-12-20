// Daily Torque prompts for a day: node prompts.js play/index.html [N]
// Reads the live game file so the teaser always matches /play. N defaults to today's dig number (New York date).
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");
const pi = src.indexOf("const P=["), ti = src.indexOf("const TIERS");
if (pi < 0 || ti < 0) throw new Error("prompt list not found");
const grab = name => { const m = src.match(new RegExp("function " + name + "\\([\\s\\S]*?\\n}")); if (!m) throw new Error(name + " not found"); return m[0]; };
const per = (src.match(/const PER=(\d+)/) || [0, "5"])[1];
const ep = src.match(/const EPOCH=Date\.UTC\((\d+),(\d+),(\d+)\)/);
const code = src.slice(pi, ti) + "\nconst PER=" + per + ";const DB=P;\n" + grab("rng") + "\n" + grab("promptsFor") + "\nmodule.exports={P,promptsFor};";
const m = { exports: {} }; new Function("module", code)(m);
let N = parseInt(process.argv[3] || "0", 10);
if (!N) {
  const ny = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" }).split("-").map(Number);
  N = Math.floor((Date.UTC(ny[0], ny[1] - 1, ny[2]) - Date.UTC(+ep[1], +ep[2], +ep[3])) / 86400000) + 1;
}
const ids = m.exports.promptsFor(N);
const d = new Date(Date.UTC(+ep[1], +ep[2], +ep[3]) + (N - 1) * 86400000);
console.log(JSON.stringify({ n: N, date: d.toISOString().slice(0, 10), prompts: ids.map(i => m.exports.P[i][0]) }));
