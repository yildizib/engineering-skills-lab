import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { mapSources, readCoverage } from "./v8-lines.mjs";

const negative = fileURLToPath(new URL("./fixtures/negative.mjs", import.meta.url));
const unloaded = fileURLToPath(new URL("./fixtures/unloaded.mjs", import.meta.url));

test("negative branch, uncalled function and unloaded source are missed", async () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "lab-v8-negative-"));
  try {
    const mapping = await mapSources([negative, unloaded]);
    assert.throws(() => readCoverage(directory, mapping), /Empty V8 coverage/);
    const run = spawnSync(process.execPath, [negative], {
      env: { ...process.env, NODE_V8_COVERAGE: directory }, encoding: "utf8",
    });
    assert.equal(run.status, 0, run.stderr);
    const result = readCoverage(directory, mapping);
    const measured = result[pathToFileURL(negative).href];
    assert.equal(measured.loaded, true);
    assert.deepEqual([...measured.lines].filter(([, hit]) => !hit).map(([line]) => line), [5, 8]);
    assert.equal(measured.lines.get(3), true);
    const absent = result[pathToFileURL(unloaded).href];
    assert.equal(absent.loaded, false);
    assert.ok(absent.lines.size > 0);
    assert.ok([...absent.lines.values()].every((hit) => !hit));
    assert.throws(() => readCoverage(directory, {}), /Empty source mapping/);
    assert.throws(() => readCoverage(directory, { "file:///missing.mjs": [{ line: 1, offset: 0 }] }),
      /No mapped scripts/);
  } finally {
    fs.rmSync(directory, { recursive: true, force: true });
  }
});

test("empty source list is rejected", async () => {
  await assert.rejects(mapSources([]), /Empty source list/);
});
