"""Integration checks for the GitTrace command-line entry point."""

import subprocess
import sys
import tempfile
import unittest
import json
import os
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CLI_EXECUTABLE = None
PROJECT_ROOT = None


class GitTraceCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executable = Path(CLI_EXECUTABLE).resolve()
        cls.project_root = Path(PROJECT_ROOT).resolve()

    def run_cli(self, *args, env=None):
        return subprocess.run(
            [str(self.executable), *map(str, args)],
            cwd=self.project_root,
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )

    def make_repository(self, root):
        repository = root / "sample-repository"
        repository.mkdir()
        commands = [
            ["git", "-C", str(repository), "init", "-q"],
            ["git", "-C", str(repository), "config", "user.name", "CLI Test"],
            ["git", "-C", str(repository), "config", "user.email", "cli-test@example.invalid"],
        ]
        for command in commands:
            subprocess.run(command, check=True, capture_output=True, text=True)

        (repository / "probe.txt").write_text("known CLI fixture content\n", encoding="utf-8")
        subprocess.run(
            ["git", "-C", str(repository), "add", "probe.txt"],
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            ["git", "-C", str(repository), "commit", "-q", "-m", "CLI fixture"],
            check=True,
            capture_output=True,
            text=True,
        )
        return repository

    def test_help_shows_cli_options(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--repo PATH", result.stdout)
        self.assertIn("--top-k N", result.stdout)
        self.assertIn("--retrieval-mode M", result.stdout)
        self.assertIn("--query-expansion", result.stdout)
        self.assertIn("--rerank", result.stdout)
        self.assertIn("--scope S", result.stdout)
        self.assertIn("--type T", result.stdout)
        self.assertIn("--gemma-query", result.stdout)
        self.assertIn("--query TEXT", result.stdout)
        self.assertIn("--profile PATH", result.stdout)
        self.assertIn("--rebuild-index", result.stdout)
        self.assertIn("--index-status", result.stdout)
        self.assertIn("--index PATH", result.stdout)

    def test_rejects_invalid_top_k_before_scanning(self):
        result = self.run_cli("--top-k", "0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--top-k requires a positive integer", result.stderr)

    def test_rejects_invalid_scope_before_scanning(self):
        result = self.run_cli("--scope", "unknown")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--scope must be current, head, or history", result.stderr)

    def test_rejects_invalid_file_type_before_scanning(self):
        for option in (("--type", "markdown"), ("--type=",)):
            result = self.run_cli(*option)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--type must be all, code, or file", result.stderr)

    def test_code_filter_across_scopes_and_ignore_rules(self):
        with tempfile.TemporaryDirectory(prefix="gittrace-code-filter-") as temp_dir:
            repository = self.make_repository(Path(temp_dir))
            for name, content in {
                "main.cpp": "int main() { return 0; }\n", "logic.py": "def run(): pass\n",
                "ignored.py": "def ignored(): pass\n", "README.py": "documentation\n",
                "manual.md": "# Documentation\n", "page.html": "<p>Documentation</p>\n",
                "settings.json": "{}\n", "Makefile": "all:\n\ttrue\n",
                "CMakeLists.txt": "project(example)\n", ".gittraceignore": "ignored.py\n",
            }.items():
                (repository / name).write_text(content)
            (repository / "docs").mkdir()
            (repository / "docs" / "example.cpp").write_text("int documentation_example;\n")
            subprocess.run(["git", "-C", str(repository), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(repository), "commit", "-qm", "code and docs"], check=True)
            (repository / "draft.cpp").write_text("int draft() { return 0; }\n")
            log = self.project_root / "dev.log"
            for scope, option in (("current", "--type=code"), ("head", "--type=file"),
                                  ("history", "--type=code")):
                offset = log.stat().st_size if log.exists() else 0
                profile = Path(temp_dir) / (scope + ".json")
                result = self.run_cli("--repo", repository, "--scope", scope, option,
                                      "--no-embeddings", "--list", "--profile", profile)
                self.assertEqual(result.returncode, 0, result.stderr)
                with log.open("r", encoding="utf-8", errors="replace") as handle:
                    handle.seek(offset)
                    output = handle.read()
                self.assertEqual(json.loads(profile.read_text())["file_type"], "code")
                for path in ("main.cpp", "logic.py", "Makefile", "CMakeLists.txt"):
                    self.assertIn("  " + path + "  ", output)
                for path in ("probe.txt", "ignored.py", "README.py", "manual.md", "page.html",
                             "settings.json", "docs/example.cpp"):
                    self.assertNotIn("  " + path + "  ", output)
                self.assertEqual("  draft.cpp  " in output, scope == "current")

    def test_current_head_and_history_select_distinct_files(self):
        with tempfile.TemporaryDirectory(prefix="gittrace-scope-test-") as temp_dir:
            root = Path(temp_dir)
            repository = self.make_repository(root)
            (repository / "old.txt").write_text("old version\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repository), "add", "old.txt"], check=True)
            subprocess.run(["git", "-C", str(repository), "commit", "-qm", "add old"], check=True)
            (repository / "old.txt").unlink()
            (repository / "committed.txt").write_text("committed\n", encoding="utf-8")
            (repository / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repository), "add", "-A"], check=True)
            subprocess.run(["git", "-C", str(repository), "commit", "-qm", "replace old"], check=True)
            (repository / "committed.txt").unlink()
            (repository / "untracked.txt").write_text("untracked\n", encoding="utf-8")
            (repository / "ignored.txt").write_text("ignored\n", encoding="utf-8")
            (repository / "link.txt").symlink_to(repository / "probe.txt")
            log = self.project_root / "dev.log"
            outputs = {}
            for scope in ("current", "head", "history"):
                offset = log.stat().st_size if log.exists() else 0
                profile = root / (scope + ".json")
                result = self.run_cli("--repo", repository, "--scope", scope,
                                      "--no-embeddings", "--list", "--profile", profile)
                self.assertEqual(result.returncode, 0, result.stderr)
                with log.open("r", encoding="utf-8", errors="replace") as handle:
                    handle.seek(offset)
                    outputs[scope] = handle.read()
                metrics = json.loads(profile.read_text())
                self.assertEqual(metrics["repository_scope"], scope)
                self.assertEqual(metrics["commits_visited"], {"current": 0, "head": 1, "history": 3}[scope])
            self.assertIn("untracked.txt", outputs["current"])
            for name in ("old.txt", "committed.txt", "ignored.txt", "link.txt"):
                self.assertNotIn(name, outputs["current"])
            self.assertIn("committed.txt", outputs["head"])
            self.assertNotIn("untracked.txt", outputs["head"])
            self.assertNotIn("old.txt", outputs["head"])
            self.assertIn("old.txt", outputs["history"])
            self.assertNotIn("untracked.txt", outputs["history"])

    def test_current_scope_excludes_cli_log_inside_repository(self):
        with tempfile.TemporaryDirectory(prefix="gittrace-log-test-") as temp_dir:
            repository = self.make_repository(Path(temp_dir))
            result = subprocess.run(
                [str(self.executable), "--scope", "current", "--no-embeddings", "--list"],
                cwd=repository, text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            log = (repository / "dev.log").read_text(encoding="utf-8", errors="replace")
            self.assertIn("probe.txt", log)
            self.assertNotIn("  dev.log  ", log)

    def test_rejects_invalid_retrieval_mode_before_scanning(self):
        result = self.run_cli("--retrieval-mode", "unknown")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--retrieval-mode must be vector, keyword, or hybrid", result.stderr)

    def test_rejects_query_when_embeddings_are_disabled(self):
        result = self.run_cli("--no-embeddings", "--query", "find an implementation")
        self.assertEqual(result.returncode, 2)
        self.assertIn("--query requires embeddings to be enabled", result.stderr)

    def test_scans_explicit_custom_repository(self):
        with tempfile.TemporaryDirectory(prefix="gittrace-cli-test-") as temp_dir:
            repository = self.make_repository(Path(temp_dir))
            log_path = self.project_root / "dev.log"
            log_offset = log_path.stat().st_size if log_path.exists() else 0
            result = self.run_cli(
                "--repo", repository,
                "--no-embeddings",
                "--no-interactive",
                "--list",
            )
            with log_path.open("r", encoding="utf-8", errors="replace") as log_file:
                log_file.seek(log_offset)
                initialization_log = log_file.read()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Loading...", result.stdout)
        self.assertIn("Loading complete. See dev.log", result.stdout)
        self.assertNotIn("Opening repository:", result.stdout)
        self.assertIn("Opening repository:", initialization_log)
        self.assertIn("probe.txt", initialization_log)
        self.assertIn("Indexed 1 unique text file state(s)", initialization_log)
        self.assertIn("Embeddings were skipped", initialization_log)

    def test_writes_machine_readable_profile(self):
        with tempfile.TemporaryDirectory(prefix="gittrace-profile-test-") as temp_dir:
            root = Path(temp_dir)
            repository = self.make_repository(root)
            profile = root / "profile.json"
            result = self.run_cli(
                "--repo", repository,
                "--no-embeddings",
                "--no-interactive",
                "--profile", profile,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(profile.read_text(encoding="utf-8"))

        self.assertEqual(report["unique_file_versions"], 1)
        self.assertEqual(report["commits_visited"], 1)
        for field in ("init_ms", "history_walk_ms", "grammar_prepare_ms", "parsing_ms"):
            self.assertGreaterEqual(report[field], 0)
        self.assertEqual(report["query_total_ms"], [])

    def test_index_status_does_not_build_or_load_the_model(self):
        with tempfile.TemporaryDirectory(prefix="gittrace-index-status-test-") as temp_dir:
            repository = self.make_repository(Path(temp_dir))
            index_path = Path(temp_dir) / "custom-index.sqlite"
            result = self.run_cli("--repo", repository, "--index-status", "--index", index_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No local index", result.stdout)
        self.assertIn(str(index_path), result.stdout)

    def test_code_index_cache_tracks_code_and_separates_filters(self):
        model = self.project_root / "GitTrace/chunkdb/embedder/jina-embeddings-v2-base-code-Q4_K_M.gguf"
        if not model.is_file():
            self.skipTest("Jina model is not installed")
        with tempfile.TemporaryDirectory(prefix="gittrace-code-cache-") as temp_dir:
            root = Path(temp_dir)
            repository = self.make_repository(root)
            source = repository / "code.cpp"
            source.write_text("int answer() { return 42; }\n")
            docs = repository / "notes.md"
            docs.write_text("# Documentation\n")
            base = ("--repo", repository, "--scope", "current", "--type", "code")
            result = self.run_cli(*base, "--no-interactive")
            self.assertEqual(result.returncode, 0, result.stderr)
            status = self.run_cli(*base, "--index-status")
            self.assertIn("Index ready", status.stdout)
            self.assertIn("index-current-code.sqlite", status.stdout)
            docs.write_text("# Updated documentation\n")
            self.assertIn("Index ready", self.run_cli(*base, "--index-status").stdout)
            custom = root / "shared.sqlite"
            shutil.copy2(repository / ".gittrace/index-current-code.sqlite", custom)
            other_filter = self.run_cli("--repo", repository, "--scope", "current", "--type", "all", "--index-status")
            self.assertIn("No local index", other_filter.stdout)
            custom_status = self.run_cli("--repo", repository, "--scope", "current", "--type", "all",
                                         "--index", custom, "--index-status")
            self.assertIn("Index stale", custom_status.stdout)
            source.write_text("int answer() { return 43; }\n")
            self.assertIn("Index stale", self.run_cli(*base, "--index-status").stdout)

    def test_translation_and_optional_reranking(self):
        model = self.project_root / "GitTrace/chunkdb/embedder/jina-embeddings-v2-base-code-Q4_K_M.gguf"
        if not model.is_file():
            self.skipTest("Jina model is not installed")

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self.server.requests.append((self.path, payload))
                if self.path == "/chat":
                    response = {"message": {"content": "" if self.server.empty_gemma else "needle"}}
                else:
                    ids = [candidate["id"] for candidate in payload["candidates"]]
                    if self.server.duplicate and len(ids) > 1:
                        ids[-1] = ids[0]
                    response = {"results": [{"id": item, "relevance": "direct",
                                               "confidence": 0.9, "accepted": True} for item in ids]}
                data = json.dumps(response).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        try:
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        except PermissionError:
            self.skipTest("Local socket binding is unavailable")
        server.requests = []
        server.duplicate = False
        server.empty_gemma = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory(prefix="gittrace-service-test-") as temp_dir:
            repository = self.make_repository(Path(temp_dir))
            (repository / "alpha.txt").write_text("needle alpha implementation\n")
            (repository / "beta.txt").write_text("needle beta implementation\n")
            url = f"http://127.0.0.1:{server.server_port}"
            env = {**os.environ, "GITTRACE_LAYA_URL": url + "/rerank"}
            args = ("--repo", repository, "--scope", "current", "--retrieval-mode", "keyword",
                    "--top-k", "2", "--query", "Where is needle handled?")
            baseline = self.run_cli(*args, env=env)
            self.assertEqual(baseline.returncode, 0, baseline.stderr)
            self.assertFalse(server.requests, "Reranker should be opt-in even when endpoint is configured")

            result = self.run_cli(*args, "--gemma-query", "--gemma-url", url + "/chat", "--rerank", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Generated search query:\nneedle", result.stdout)
            self.assertIn("Reranker accepted 2/2", result.stdout)
            self.assertEqual([path for path, _ in server.requests], ["/chat", "/rerank"])
            self.assertEqual(server.requests[0][1]["messages"][1]["content"], "Where is needle handled?")
            self.assertEqual(server.requests[1][1]["query"], "Where is needle handled?")

            server.requests.clear()
            server.empty_gemma = True
            fallback = self.run_cli(*args, "--gemma-query", "--gemma-url", url + "/chat", env=env)
            self.assertEqual(fallback.returncode, 0, fallback.stderr)
            self.assertIn("Gemma query transformation failed", fallback.stderr)
            self.assertIn("searching the original query", fallback.stderr)
            self.assertIn("alpha.txt", fallback.stdout)
            self.assertEqual([path for path, _ in server.requests], ["/chat"])

            server.requests.clear()
            server.duplicate = True
            duplicate = self.run_cli(*args, "--laya-url", url + "/rerank", env=env)
            self.assertEqual(duplicate.returncode, 0, duplicate.stderr)
            self.assertIn("duplicate candidate ID", duplicate.stderr)
            self.assertIn("Showing keyword results without reranking", duplicate.stderr)
            self.assertIn("alpha.txt", duplicate.stdout)
            self.assertIn("beta.txt", duplicate.stdout)

            server.requests.clear()
            disabled = self.run_cli(*args, "--laya-url", url + "/rerank", "--no-laya", env=env)
            self.assertEqual(disabled.returncode, 0, disabled.stderr)
            self.assertFalse(server.requests)


if __name__ == "__main__":
    # unittest treats command-line arguments as its own options; keep only the
    # two arguments used to locate the built executable and project root.
    CLI_EXECUTABLE, PROJECT_ROOT = sys.argv[1:3]
    sys.argv = [sys.argv[0]]
    unittest.main()
