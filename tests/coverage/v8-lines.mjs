// V8 breakpoint locations define executable lines; no source rewriting.
import fs from "node:fs";
import inspector from "node:inspector";
import path from "node:path";
import vm from "node:vm";
import { pathToFileURL } from "node:url";

export async function mapSources(files) {
  if (!files.length) throw new Error("Empty source list");
  const session = new inspector.Session();
  session.connect();
  const send = (method, params = {}) => new Promise((resolve, reject) =>
    session.post(method, params, (error, result) => error ? reject(error) : resolve(result)));
  try {
    await send("Debugger.enable");
    const ids = new Map();
    session.on("Debugger.scriptParsed", ({ params }) => ids.set(params.url, params.scriptId));
    const mapping = {};
    for (const file of files) {
      const absolute = fs.realpathSync(file);
      const url = pathToFileURL(absolute).href;
      const source = fs.readFileSync(absolute, "utf8");
      const module = new vm.SourceTextModule(source, { identifier: url });
      // Linking causes scriptParsed without evaluating module code. Imports are
      // intentionally unresolved: actual execution is measured separately.
      await module.link(() => new vm.SyntheticModule([], () => {})).catch(() => {});
      await new Promise((resolve) => setImmediate(resolve));
      const scriptId = ids.get(url);
      if (!scriptId) throw new Error(`Missing V8 source mapping: ${url}`);
      const { locations } = await send("Debugger.getPossibleBreakpoints", {
        start: { scriptId, lineNumber: 0, columnNumber: 0 },
      });
      const starts = [0];
      for (let i = 0; i < source.length; i++) if (source[i] === "\n") starts.push(i + 1);
      const points = locations.map(({ lineNumber, columnNumber }) => ({
        line: lineNumber + 1, offset: starts[lineNumber] + columnNumber,
      })).filter(({ offset }) => offset < source.length);
      if (!points.length) throw new Error(`Empty executable mapping: ${url}`);
      mapping[url] = points;
    }
    return mapping;
  } finally {
    session.disconnect();
  }
}

export function readCoverage(directory, mapping) {
  if (!Object.keys(mapping).length) throw new Error("Empty source mapping");
  const files = fs.readdirSync(directory).filter((name) => name.endsWith(".json"));
  if (!files.length) throw new Error("Empty V8 coverage directory");
  const scripts = new Map();
  let coveredScripts = 0;
  for (const name of files) {
    const report = JSON.parse(fs.readFileSync(path.join(directory, name), "utf8"));
    if (!Array.isArray(report.result)) throw new Error(`Invalid V8 coverage: ${name}`);
    for (const item of report.result) {
      if (!mapping[item.url]) continue;
      const entries = scripts.get(item.url) ?? [];
      entries.push(item);
      scripts.set(item.url, entries);
      coveredScripts++;
    }
  }
  if (!coveredScripts) throw new Error("No mapped scripts in V8 coverage");
  const result = {};
  for (const [url, points] of Object.entries(mapping)) {
    const entries = scripts.get(url) ?? [];
    const lines = new Map();
    for (const point of points) {
      let hit = false;
      for (const entry of entries) {
        const ranges = entry.functions.flatMap((fn) => fn.ranges)
          .filter((range) => range.startOffset <= point.offset && point.offset < range.endOffset)
          .sort((a, b) => (a.endOffset - a.startOffset) - (b.endOffset - b.startOffset));
        if (ranges.length && ranges[0].count > 0) { hit = true; break; }
      }
      lines.set(point.line, (lines.get(point.line) ?? false) || hit);
    }
    result[url] = { loaded: entries.length > 0, lines };
  }
  return result;
}
