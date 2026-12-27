import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

spec = importlib.util.spec_from_file_location("local", Path(__file__).parents[1] / "scripts/local.py")
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)


class LocalGuards(unittest.TestCase):
    def test_remote_docker_host_is_rejected(self):
        with patch.dict(os.environ, {"DOCKER_HOST": "ssh://server.example.test"}):
            with self.assertRaises(ValueError):
                local.ensure_local_engine()

    def test_local_unix_socket_is_accepted(self):
        with patch.dict(os.environ, {"DOCKER_HOST": "unix:///tmp/docker.sock"}):
            local.ensure_local_engine()

    def test_remote_context_is_rejected(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(local, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, stdout="ssh://example.test\n")
            with self.assertRaises(ValueError):
                local.ensure_local_engine()

    def test_nonlocal_env_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / ".env"
            path.write_text("APP_ENV=production\n")
            with patch.object(local, "ENV_FILE", path):
                with self.assertRaises(ValueError):
                    local.read_env()

    def test_reset_requires_explicit_flag(self):
        values = {"APP_ENV": "local"}
        with patch("sys.argv", ["local.py", "reset"]), patch.object(local, "read_env", return_value=values), patch.object(local, "ensure_local_engine"), patch.object(local, "run") as run:
            with self.assertRaises(ValueError):
                local.main()
            run.assert_not_called()

    def test_init_preserves_existing_secrets_and_key(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            env = root / ".env"
            env.write_text("APP_ENV=local\nCOMPOSE_PROJECT_NAME=turmabolao-local\n" + "".join(k + "=" + "a"*64 + "\n" for k in ("TB_ROOT_DB_PASSWORD", "TB_MIGRATION_DB_PASSWORD", "TB_APP_DB_PASSWORD")))
            certs = root / ".local/certs"
            certs.mkdir(parents=True)
            (certs / "localhost.key").write_text("existing-key")
            (certs / "localhost.crt").write_text("existing-certificate")
            original = env.read_bytes()
            with patch.object(local, "ROOT", root), patch.object(local, "ENV_FILE", env), patch.object(local, "run") as run:
                local.initialize()
                run.assert_not_called()
            self.assertTrue(env.read_bytes().startswith(original))
            self.assertIn("TB_ADDRESS_KEY_SECRET=", env.read_text())
            updated = env.read_bytes()
            with patch.object(local, "ROOT", root), patch.object(local, "ENV_FILE", env), patch.object(local, "run"):
                local.initialize()
            self.assertEqual(env.read_bytes(), updated)
            self.assertEqual((certs / "localhost.key").read_text(), "existing-key")

    def test_integrated_reset_includes_applications(self):
        values = {"TB_BACKEND_IMAGE": "backend", "TB_FRONTEND_IMAGE": "frontend"}
        with patch("sys.argv", ["local.py", "reset", "--confirm-local-reset"]), patch.object(local, "read_env", return_value=values), patch.object(local, "ensure_local_engine"), patch.object(local, "run") as run:
            local.main()
            command = run.call_args.args[0]
            self.assertIn(str(local.ROOT / "compose.apps.yaml"), command)
            self.assertEqual(command[-2:], ["down", "--volumes"])
            self.assertNotIn("--remove-orphans", command)


if __name__ == "__main__":
    unittest.main()
