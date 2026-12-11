// Copies the Pyodide runtime from node_modules into public/pyodide so the code editor
// works without internet. Runs automatically before `npm run dev` / `npm run build`.
const fs = require("fs");
const path = require("path");
const src = path.join(__dirname, "..", "node_modules", "pyodide");
const dst = path.join(__dirname, "..", "public", "pyodide");
const files = ["pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];
if (!fs.existsSync(src)) {
  console.warn("[copy-pyodide] node_modules/pyodide missing - the editor will use the CDN");
  process.exit(0);
}
fs.mkdirSync(dst, { recursive: true });
for (const f of files) {
  const a = path.join(src, f), b = path.join(dst, f);
  if (!fs.existsSync(b) || fs.statSync(b).size !== fs.statSync(a).size) fs.copyFileSync(a, b);
}
console.log("[copy-pyodide] Pyodide ready in public/pyodide");
