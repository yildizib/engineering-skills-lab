import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SPEC = importlib.util.spec_from_file_location("python_changed_coverage", Path(__file__).with_name("measure.py"))
measure = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(measure)


class CoverageFixtures(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.repo = Path(self.directory.name)
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.write("runner.py", "import subprocess, sys\nsubprocess.run([sys.executable, 'child.py'], check=True)\n")
        self.write("child.py", "print('old')\n")
        self.write("unloaded.py", "old = 1\n")
        self.write("bridge.py", "print('old')\n")
        (self.repo / "link").symlink_to("child.py")
        self.base = self.commit("base")
        self.write("child.py", "def child():\n    return 42\n\nassert child() == 42\n")
        self.write("unloaded.py", "def missing():\n    return 7\n")
        self.write("bridge.py", "import sys\nfor line in sys.stdin:\n    print(line.strip().upper())\n")
        self.candidate = self.commit("candidate")

    def write(self, path, content):
        (self.repo / path).write_text(content, encoding="utf-8")

    def commit(self, message):
        env = dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
                   GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        subprocess.run(["git", "-C", str(self.repo), "add", "--all"], check=True, env=env)
        subprocess.run(["git", "-C", str(self.repo), "-c", "core.hooksPath=/dev/null",
                        "commit", "-qm", message], check=True, env=env)
        return subprocess.check_output(["git", "-C", str(self.repo), "rev-parse", "HEAD"],
                                       text=True).strip()

    def test_subprocess_and_unloaded_negative_control(self):
        # Working-tree changes cannot change the measured committed snapshot.
        self.write("child.py", "raise RuntimeError('not the committed candidate')\n")
        report = measure.measure(self.repo, self.base, self.candidate, [sys.executable, "-B", "runner.py"])
        self.assertGreaterEqual(report["process_records"], 2)
        self.assertEqual(report["files"]["child.py"]["executed"],
                         report["files"]["child.py"]["total"])
        self.assertGreater(report["files"]["unloaded.py"]["total"], 0)
        self.assertEqual(report["files"]["unloaded.py"]["executed"], 0)
        self.assertLess(report["percent"], 100)

    def test_node_stdio_python_child(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node is not installed")
        script = ("const {spawnSync}=require('child_process');"
                  "const r=spawnSync(process.argv[1],['-B','bridge.py'],"
                  "{input:'ping\\n',encoding:'utf8',stdio:'pipe'});"
                  "process.exit(r.status === 0 && r.stdout === 'PING\\n' ? 0 : 1);")
        report = measure.measure(self.repo, self.base, self.candidate,
                                 [node, "-e", script, sys.executable])
        self.assertEqual(report["files"]["bridge.py"]["executed"],
                         report["files"]["bridge.py"]["total"])
        self.assertGreaterEqual(report["process_records"], 1)

    def test_cli_reports_exact_commit_ids(self):
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("measure.py")),
             "--repo", str(self.repo), "--base", self.base, "--candidate", self.candidate,
             "--", sys.executable, "-B", "runner.py"],
            check=True, capture_output=True, text=True,
        )
        report = json.loads(result.stdout)
        self.assertEqual((report["base"], report["candidate"]), (self.base, self.candidate))

    def test_empty_bad_or_mismatched_data_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with self.assertRaises(ValueError):
                measure.collect(path, "token")
            (path / "record.json").write_text('{"token":"wrong","pid":1,"lines":{}}')
            with self.assertRaises(ValueError):
                measure.collect(path, "token")
            (path / "record.json").write_text('{"token":"token","pid":1,"lines":{}}')
            with self.assertRaises(ValueError):
                measure.collect(path, "token")
        with self.assertRaises(ValueError):
            measure.measure(self.repo, self.base[:8], self.candidate, [sys.executable, "runner.py"])
        with self.assertRaises(ValueError):
            measure.measure(self.repo, self.candidate, self.candidate, [sys.executable, "runner.py"])
        with self.assertRaises(ValueError):
            measure.measure(self.repo, self.base, self.candidate,
                            [sys.executable, "-c", "raise SystemExit(2)"])
        with self.assertRaises(ValueError):
            measure.measure(self.repo, self.base, self.candidate,
                            [sys.executable, "-I", "-c", "print('untraced')"])

    def test_escaping_archive_symlink_is_rejected(self):
        (self.repo / "escape").symlink_to("../../outside")
        candidate = self.commit("escaping link")
        with self.assertRaises(ValueError):
            measure.measure(self.repo, self.base, candidate, [sys.executable, "-B", "runner.py"])


if __name__ == "__main__":
    unittest.main()
