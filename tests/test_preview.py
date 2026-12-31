import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).parents[1] / "scripts" / "preview.py"
spec = importlib.util.spec_from_file_location("preview_runtime", SCRIPT)
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)
RECEIPT = json.loads((SCRIPT.parents[1] / "examples" / "preview-backend.json").read_text())


class PreviewRuntime(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "examples").mkdir()
        (self.root / "examples" / "preview-backend.json").write_text(json.dumps(RECEIPT))
        self.env = self.root / ".preview" / ".env"
        for key, value in (("ROOT", self.root), ("ENV_FILE", self.env)):
            p = patch.object(preview, key, value)
            p.start()
            self.addCleanup(p.stop)
        preview.initialize("https://frontend.example.test")

    def change(self, key, value):
        values = preview.read_env()
        values[key] = value
        self.env.write_text("".join(k + "=" + v + "\n" for k, v in values.items()))

    def main(self, action):
        with patch("sys.argv", ["preview.py", action]):
            preview.main()

    def test_init_preserves_credentials_image_and_origin(self):
        before = self.env.read_bytes()
        preview.initialize(None)
        self.assertEqual(self.env.read_bytes(), before)
        with self.assertRaises(ValueError):
            preview.initialize("https://other.example.test")
        self.assertEqual(self.env.read_bytes(), before)
        values = preview.read_env()
        self.assertEqual(len({values[k] for k in preview.SECRET_KEYS}), len(preview.SECRET_KEYS))
        self.assertEqual(values["TB_PREVIEW_BACKEND_IMAGE"], RECEIPT["image"])
        if os.name != "nt":
            self.assertEqual(self.env.stat().st_mode & 0o777, 0o600)

    def test_origin_requires_exact_https_origin(self):
        for value in ("http://example.test", "https://example.test/", "https://example.test/path",
                      "https://user:pass@example.test", "https://example.test?token=private",
                      "https://example.test#fragment", "not-a-url", "https://example.test:bad"):
            with self.subTest(category="invalid origin"), self.assertRaises(ValueError):
                preview.validate_origin(value)

    def test_preview_cannot_become_production_or_load_provider_secrets(self):
        for key, value in (("APP_ENV", "production"), ("COMPOSE_PROJECT_NAME", "another-project"),
                           ("TB_PREVIEW_BACKEND_IMAGE", "backend:latest"),
                           ("TB_PREVIEW_BACKEND_REVISION", "unknown")):
            before = self.env.read_bytes()
            self.change(key, value)
            with self.assertRaises(ValueError):
                preview.read_env()
            self.env.write_bytes(before)
        with self.env.open("a") as f:
            f.write("BREVO_API_KEY=synthetic-forbidden\n")
        with self.assertRaises(ValueError):
            preview.read_env()

    def test_duplicate_fields_bad_credentials_and_ports_are_rejected(self):
        before = self.env.read_bytes()
        for key, value in (("TB_PREVIEW_APP_DB_PASSWORD", "weak"),
                           ("TB_PREVIEW_HTTP_PORT", "80"), ("TB_PREVIEW_HTTP_PORT", "99999"),
                           ("TB_PREVIEW_HTTP_PORT", "9081"), ("TB_PREVIEW_HTTP_PORT", "09081")):
            self.change(key, value)
            with self.assertRaises(ValueError):
                preview.read_env()
            self.env.write_bytes(before)
        with self.env.open("a") as f:
            f.write("APP_ENV=local\n")
        with self.assertRaises(ValueError):
            preview.read_env()

    def test_shell_variables_cannot_override_reviewed_image_or_project(self):
        expected = preview.read_env()
        with patch.dict(os.environ, {"COMPOSE_PROJECT_NAME": "unrelated", "TB_PREVIEW_BACKEND_IMAGE": "untrusted:latest"}), \
                patch.object(preview.subprocess, "run") as run:
            preview.run(preview.command() + ["config", "--quiet"])
            child = run.call_args.kwargs["env"]
            self.assertEqual(child["COMPOSE_PROJECT_NAME"], "turmabolao-preview")
            self.assertEqual(child["TB_PREVIEW_BACKEND_IMAGE"], expected["TB_PREVIEW_BACKEND_IMAGE"])
            self.assertIn("--project-name", run.call_args.args[0])

    def test_local_context_only(self):
        for endpoint in ("ssh://another-host", "tcp://127.0.0.1:2375"):
            with patch.dict(os.environ, {"DOCKER_HOST": endpoint}):
                with self.assertRaises(ValueError):
                    preview.ensure_local_engine()
        for endpoint in ("npipe:////./pipe/docker_engine", "unix:///var/run/docker.sock"):
            with patch.dict(os.environ, {"DOCKER_HOST": endpoint}):
                preview.ensure_local_engine()

    def test_context_probe_rejects_remote_context(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(preview, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, stdout="ssh://remote\n")
            with self.assertRaises(ValueError):
                preview.ensure_local_engine()

    def test_lock_prevents_concurrent_operations_and_releases_after_error(self):
        lock = self.env.parent / "operation.lock"
        with preview.operation_lock():
            with self.assertRaises(ValueError):
                with preview.operation_lock():
                    self.fail("concurrent operation entered")
        self.assertFalse(lock.exists())
        with self.assertRaises(RuntimeError):
            with preview.operation_lock():
                raise RuntimeError("synthetic")
        self.assertFalse(lock.exists())

    def test_image_revision_mismatch_prevents_database_and_migrations(self):
        with patch.object(preview, "ensure_local_engine"), patch.object(preview, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, stdout="wrong-revision\n")
            with self.assertRaises(ValueError):
                self.main("up")
            calls = [x.args[0] for x in run.call_args_list]
            self.assertEqual(calls[0][:2], ["docker", "pull"])
            self.assertEqual(calls[1][:3], ["docker", "image", "inspect"])
            self.assertFalse(any("compose" in x for x in calls))

    def test_up_uses_pinned_image_snapshot_before_migration_and_app(self):
        with patch.object(preview, "ensure_local_engine"), patch.object(preview, "verify_backend") as verify, \
                patch.object(preview, "smoke") as smoke, patch.object(preview, "run") as run:
            self.main("up")
            verify.assert_called_once()
            smoke.assert_called_once()
            calls = [x.args[0] for x in run.call_args_list]
            self.assertEqual(calls[0][-2:], ["database", "mailpit"])
            self.assertEqual(calls[1][-1], "migration-source")
            self.assertEqual(calls[2][-2:], ["migrate", "up"])
            self.assertEqual(calls[3][-2:], ["backend", "gateway"])
            self.assertFalse(any("tunnel" == x[-1] for x in calls))
            self.assertTrue(all("compose.preview.yaml" in " ".join(x) for x in calls))

    def test_down_preserves_volumes_and_other_projects(self):
        with patch.object(preview, "ensure_local_engine"), patch.object(preview, "run") as run:
            self.main("down")
            command = run.call_args.args[0]
            self.assertEqual(command[-1], "down")
            self.assertNotIn("--volumes", command)
            self.assertNotIn("--remove-orphans", command)
            self.assertIn(str(self.env), command)

    def test_tunnel_is_never_started_when_api_is_not_ready(self):
        with patch.object(preview, "ensure_local_engine"), patch.object(preview, "smoke", side_effect=ValueError("not ready")), \
                patch.object(preview, "run") as run:
            with self.assertRaises(ValueError):
                self.main("tunnel")
            run.assert_not_called()

    def test_config_is_quiet_and_never_prints_resolved_environment(self):
        with patch.object(preview, "run") as run:
            self.main("config")
            self.assertEqual(run.call_args.args[0][-2:], ["config", "--quiet"])


if __name__ == "__main__":
    unittest.main()
