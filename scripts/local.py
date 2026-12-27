#!/usr/bin/env python3
"""Local infrastructure commands. Requires Python 3, OpenSSL and Docker Compose v2."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import ssl
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"


def run(argv, **kwargs):
    return subprocess.run(argv, check=True, cwd=ROOT, **kwargs)


def read_env(require_address_key=True):
    if not ENV_FILE.exists():
        raise ValueError("Run python scripts/local.py init first.")
    values = {}
    for line in ENV_FILE.read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            values[key] = value
    if values.get("APP_ENV") != "local":
        raise ValueError("This command operates only on APP_ENV=local.")
    if not re.fullmatch(r"turmabolao-local(?:-[a-z0-9][a-z0-9_-]*)?", values.get("COMPOSE_PROJECT_NAME", "")):
        raise ValueError("Use a dedicated turmabolao-local project name.")
    for key in ("TB_ROOT_DB_PASSWORD", "TB_MIGRATION_DB_PASSWORD", "TB_APP_DB_PASSWORD"):
        if not re.fullmatch(r"[0-9a-f]{64}", values.get(key, "")):
            raise ValueError(key + " must contain 64 hexadecimal characters.")
    if require_address_key and not re.fullmatch(r"[0-9a-f]{64}", values.get("TB_ADDRESS_KEY_SECRET", "")):
        raise ValueError("Run init to add TB_ADDRESS_KEY_SECRET without changing existing passwords.")
    port = int(values.get("TB_HTTPS_PORT", "8443"))
    if not 1024 <= port <= 65535:
        raise ValueError("TB_HTTPS_PORT must be between 1024 and 65535.")
    return values


def compose_prefix():
    return ["docker", "compose", "--project-directory", str(ROOT),
            "--env-file", str(ENV_FILE), "-f", str(ROOT / "compose.yaml")]


def ensure_local_engine():
    endpoint = os.environ.get("DOCKER_HOST")
    if not endpoint:
        result = run(["docker", "context", "inspect", "--format",
                      "{{.Endpoints.docker.Host}}"], capture_output=True, text=True)
        endpoint = result.stdout.strip()
    if not endpoint.startswith(("unix://", "npipe://")):
        raise ValueError("Use a local Unix socket or Windows named-pipe Docker context.")


def initialize():
    if not ENV_FILE.exists():
        lines = [
            "APP_ENV=local", "COMPOSE_PROJECT_NAME=turmabolao-local",
            "TB_HTTPS_PORT=8443", "TB_BACKEND_PATH=../turma-bolao-backend",
        ]
        lines += [key + "=" + secrets.token_hex(32) for key in
                  ("TB_ROOT_DB_PASSWORD", "TB_MIGRATION_DB_PASSWORD", "TB_APP_DB_PASSWORD")]
        fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as stream:
            stream.write("\n".join(lines) + "\n")
    values = read_env(require_address_key=False)
    if not values.get("TB_ADDRESS_KEY_SECRET"):
        with ENV_FILE.open("a") as stream:
            stream.write("\nTB_ADDRESS_KEY_SECRET=" + secrets.token_hex(32) + "\n")
    read_env()
    certdir = ROOT / ".local" / "certs"
    certdir.mkdir(parents=True, exist_ok=True)
    key, cert = certdir / "localhost.key", certdir / "localhost.crt"
    if key.exists() != cert.exists():
        raise ValueError("Partial TLS files found; resolve .local/certs before retrying.")
    if not key.exists():
        if not shutil.which("openssl"):
            raise ValueError("Install OpenSSL on PATH to generate local TLS.")
        old_umask = os.umask(0o077)
        try:
            run(["openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes",
                 "-days", "30", "-subj", "/CN=localhost",
                 "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1",
                 "-keyout", str(key), "-out", str(cert)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finally:
            os.umask(old_umask)
    print("Local configuration ready. Secrets and TLS files remain outside Git.")


def backend_path(values):
    path = (ROOT / values.get("TB_BACKEND_PATH", "../turma-bolao-backend")).resolve()
    if not (path / "db" / "migrations").is_dir():
        raise ValueError("TB_BACKEND_PATH must point to the backend checkout with db/migrations.")
    return path


def run_migrations(command, values):
    backend_path(values)
    lock = ROOT / ".local" / "migrate.lock"
    lock.parent.mkdir(exist_ok=True)
    fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(str(os.getpid()))
        run(command + ["run", "--rm", "migrate", "up"])
    finally:
        lock.unlink()


def smoke(values):
    port = int(values.get("TB_HTTPS_PORT", "8443"))
    context = ssl.create_default_context(cafile=str(ROOT / ".local/certs/localhost.crt"))
    url = "https://localhost:" + str(port)
    with urllib.request.urlopen(url + "/healthz", context=context, timeout=10) as reply:
        assert json.load(reply) == {"gateway": "ready"}
    with urllib.request.urlopen(url + "/mailpit/", context=context, timeout=10) as reply:
        assert reply.status == 200
    print("Gateway TLS and local mailbox are reachable. Application journeys are not tested.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "config", "up", "apps-up", "status", "migrate",
                                          "test-db", "smoke", "down", "reset"])
    parser.add_argument("--confirm-local-reset", action="store_true",
                        help="Explicitly remove this local project's database/mailbox volumes.")
    args = parser.parse_args()
    if args.action == "init":
        initialize()
        return
    values = read_env()
    command = compose_prefix()
    if args.action in ("up", "apps-up", "status", "migrate", "test-db", "down", "reset"):
        ensure_local_engine()
    if args.action in ("status", "down", "reset") and values.get("TB_BACKEND_IMAGE") and values.get("TB_FRONTEND_IMAGE"):
        command += ["-f", str(ROOT / "compose.apps.yaml")]
    if args.action == "config":
        run(command + ["config", "--quiet"])
    elif args.action == "up":
        if not (ROOT / ".local/certs/localhost.crt").exists():
            raise ValueError("Run init to generate local TLS.")
        run(command + ["up", "-d", "--wait", "--wait-timeout", "120",
                       "database", "mailpit", "gateway"])
    elif args.action == "status":
        run(command + ["ps"])
    elif args.action == "apps-up":
        backend_path(values)
        if not values.get("TB_BACKEND_IMAGE") or not values.get("TB_FRONTEND_IMAGE"):
            raise ValueError("Set TB_BACKEND_IMAGE and TB_FRONTEND_IMAGE to the verified images.")
        run_migrations(command, values)
        overlay = command + ["-f", str(ROOT / "compose.apps.yaml")]
        run(overlay + ["up", "-d", "--wait", "--wait-timeout", "120", "backend", "frontend", "gateway"])
    elif args.action == "migrate":
        run_migrations(command, values)
    elif args.action == "test-db":
        backend = backend_path(values)
        client = command + [
            "exec", "-T", "database", "sh", "-c",
            'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" exec mariadb --user=root --batch --skip-column-names'
        ]
        env = os.environ.copy()
        env["MARIADB_TEST_COMMAND_JSON"] = json.dumps(client)
        run([sys.executable, str(backend / "db/tests/test_schema.py")], env=env)
    elif args.action == "smoke":
        smoke(values)
    elif args.action == "down":
        run(command + ["down"])
    elif args.action == "reset":
        if not args.confirm_local_reset:
            raise ValueError("reset removes local data. Add --confirm-local-reset explicitly.")
        run(command + ["down", "--volumes"])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, subprocess.CalledProcessError, OSError, AssertionError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
