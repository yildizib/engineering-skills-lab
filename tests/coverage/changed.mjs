import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync, spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { mapSources, readCoverage } from "./v8-lines.mjs";

const root = fileURLToPath(new URL("../../", import.meta.url));
const [base, candidate] = process.argv.slice(2);
const git = (...args) => execFileSync("git", args, { cwd: root, encoding: "utf8" }).trimEnd();
if (!/^[a-f0-9]{40}$/.test(base ?? "") || !/^[a-f0-9]{40}$/.test(candidate ?? "")) {
  throw new Error("Supply full base and candidate commit SHAs");
}
if (git("rev-parse", "HEAD") !== candidate || git("status", "--porcelain")) {
  throw new Error("Candidate must be clean checked-out HEAD");
}
git("merge-base", "--is-ancestor", base, candidate);
const names = git("diff", "--name-only", "--diff-filter=ACMRT", base, candidate, "--", "adapters")
  .split("\n").filter((name) => name.endsWith(".mjs") && !name.endsWith(".test.mjs"));
if (!names.length) throw new Error("No changed production adapter modules");
const changed = new Map();
for (const name of names) {
  const lines = new Set();
  const diff = git("diff", "--no-ext-diff", "--unified=0", base, candidate, "--", name);
  let current;
  for (const text of diff.split("\n")) {
    const hunk = text.match(/^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@/);
    if (hunk) current = Number(hunk[1]);
    else if (current !== undefined && text.startsWith("+")) lines.add(current++);
    else if (current !== undefined && text.startsWith(" ")) current++;
  }
  changed.set(name, lines);
}

function testFiles(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const name = path.join(directory, entry.name);
    return entry.isDirectory() ? testFiles(name) : entry.name.endsWith(".test.mjs") ? [name] : [];
  });
}
const tests = testFiles(path.join(root, "adapters")).sort();
if (!tests.length) throw new Error("No adapter fixtures");
const directory = fs.mkdtempSync(path.join(os.tmpdir(), "lab-v8-coverage-"));
try {
  const mapping = await mapSources(names.map((name) => path.join(root, name)));
  const run = spawnSync(process.execPath, ["--test", ...tests], {
    cwd: root, env: { ...process.env, NODE_V8_COVERAGE: directory }, stdio: "inherit",
  });
  if (run.error || run.status !== 0) throw new Error(`Adapter fixtures failed: ${run.error ?? run.status}`);
  const result = readCoverage(directory, mapping);
  let total = 0;
  let hits = 0;
  for (const name of names) {
    const url = pathToFileURL(fs.realpathSync(path.join(root, name))).href;
    const source = result[url];
    if (!source) throw new Error(`Missing source coverage mapping: ${name}`);
    const relevant = [...changed.get(name)].filter((line) => source.lines.has(line));
    const missed = relevant.filter((line) => !source.lines.get(line));
    total += relevant.length;
    hits += relevant.length - missed.length;
    console.log(`${name}: ${relevant.length - missed.length}/${relevant.length} changed executable lines; ` +
      `missed ${missed.join(",") || "none"}; ${source.loaded ? "loaded" : "UNLOADED"}`);
  }
  if (!total) throw new Error("Empty changed executable coverage");
  console.log(`TOTAL ${hits}/${total} (${(100 * hits / total).toFixed(2)}%) base=${base} candidate=${candidate}`);
} finally {
  fs.rmSync(directory, { recursive: true, force: true });
}
