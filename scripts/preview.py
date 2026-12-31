#!/usr/bin/env python3
"""Isolated Docker preview with synthetic data and capture-only email."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import urllib.request
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".preview" / ".env"
HEX = re.compile(r"[0-9a-f]{64}")
IMAGE = re.compile(r"ghcr\.io/auronforge/turma-bolao-backend@sha256:[0-9a-f]{64}")
SECRET_KEYS = (
    "TB_PREVIEW_ROOT_DB_PASSWORD", "TB_PREVIEW_MIGRATION_DB_PASSWORD",
    "TB_PREVIEW_APP_DB_PASSWORD", "TB_PREVIEW_ADDRESS_KEY_SECRET",
)
CONFIG_KEYS = {
    "APP_ENV", "COMPOSE_PROJECT_NAME", "TB_PREVIEW_APP_ORIGIN",
    "TB_PREVIEW_BACKEND_IMAGE", "TB_PREVIEW_BACKEND_REVISION",
    "TB_PREVIEW_HTTP_PORT", "TB_PREVIEW_MAILPIT_PORT", *SECRET_KEYS,
}


def run(argv, **kwargs):
    if argv[:2] == ["docker", "compose"]:
        kwargs["env"] = {**os.environ, **kwargs.get("env", {}), **read_env()}
    return subprocess.run(argv, check=True, cwd=ROOT, **kwargs)


def validate_origin(value):
    try:
        url = urlsplit(value)
        valid = (url.scheme == "https" and url.hostname and not url.username and
                 not url.password and not url.path and not url.query and not url.fragment and
                 re.fullmatch(r"[A-Za-z0-9.-]+", url.hostname) and
                 value == "https://" + url.netloc)
        _ = url.port
    except ValueError:
        valid = False
    if not valid:
        raise ValueError("Use the exact frontend HTTPS origin, without path or trailing slash.")


def read_env():
    if not ENV_FILE.is_file() or ENV_FILE.is_symlink():
        raise ValueError("Run python scripts/preview.py init --app-origin HTTPS_ORIGIN first.")
    values = {}
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator or key in values:
            raise ValueError("Malformed or duplicate preview configuration field.")
        values[key] = value
    if set(values) != CONFIG_KEYS:
        raise ValueError("Unexpected or missing preview configuration fields; do not add provider credentials.")
    if values["APP_ENV"] != "local" or values["COMPOSE_PROJECT_NAME"] != "turmabolao-preview":
        raise ValueError("Only the isolated local turmabolao-preview project is allowed.")
    validate_origin(values["TB_PREVIEW_APP_ORIGIN"])
    if not IMAGE.fullmatch(values["TB_PREVIEW_BACKEND_IMAGE"]):
        raise ValueError("Use a verified TurmaBolao backend image pinned by digest.")
    if not re.fullmatch(r"[0-9a-f]{40}", values["TB_PREVIEW_BACKEND_REVISION"]):
        raise ValueError("The backend image must have an identified source revision.")
    for key in SECRET_KEYS:
        if not HEX.fullmatch(values[key]):
            raise ValueError("Preview credentials must contain 64 hexadecimal characters.")
    ports = [values[key] for key in ("TB_PREVIEW_HTTP_PORT", "TB_PREVIEW_MAILPIT_PORT")]
    if any(not re.fullmatch(r"[0-9]{4,5}", port) or not 1024 <= int(port) <= 65535 for port in ports):
        raise ValueError("Preview ports must be between 1024 and 65535.")
    if int(ports[0]) == int(ports[1]):
        raise ValueError("Gateway and mailbox must use different ports.")
    return values


def initialize(origin):
    if ENV_FILE.exists():
        existing = read_env()
        if origin and origin != existing["TB_PREVIEW_APP_ORIGIN"]:
            raise ValueError("Existing configuration preserved. Edit .preview/.env explicitly to change the origin.")
        print("Existing preview configuration preserved.")
        return
    if not origin:
        raise ValueError("Provide --app-origin with the Vercel preview HTTPS origin.")
    validate_origin(origin)
    receipt = json.loads((ROOT / "examples" / "preview-backend.json").read_text())
    if (receipt.get("repository") != "AuronForge/turma-bolao-backend" or
            receipt.get("event") != "push" or not IMAGE.fullmatch(receipt.get("image", "")) or
            not re.fullmatch(r"[0-9a-f]{40}", receipt.get("revision", ""))):
        raise ValueError("Invalid versioned backend image receipt.")
    values = {
        "APP_ENV": "local", "COMPOSE_PROJECT_NAME": "turmabolao-preview",
        "TB_PREVIEW_APP_ORIGIN": origin, "TB_PREVIEW_BACKEND_IMAGE": receipt["image"],
        "TB_PREVIEW_BACKEND_REVISION": receipt["revision"],
        "TB_PREVIEW_HTTP_PORT": "9080", "TB_PREVIEW_MAILPIT_PORT": "9081",
        **{key: secrets.token_hex(32) for key in SECRET_KEYS},
    }
    ENV_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if ENV_FILE.parent.is_symlink():
        raise ValueError("Preview configuration directory must not be a symbolic link.")
    fd = os.open(ENV_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
        stream.write("".join(key + "=" + value + "\n" for key, value in values.items()))
    read_env()
    print("Preview configuration ready. Generated credentials remain in .preview/.env.")


def command():
    return ["docker", "compose", "--project-name", "turmabolao-preview", "--project-directory", str(ROOT),
            "--env-file", str(ENV_FILE), "-f", str(ROOT / "compose.preview.yaml"),
            "--profile", "tools", "--profile", "tunnel"]


def ensure_local_engine():
    endpoint = os.environ.get("DOCKER_HOST")
    if not endpoint:
        endpoint = run(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
                       capture_output=True, text=True).stdout.strip()
    if not endpoint.startswith(("unix://", "npipe://")):
        raise ValueError("Use the local Docker Desktop/Unix context, not a remote Docker host.")


@contextmanager
def operation_lock():
    lock = ENV_FILE.parent / "operation.lock"
    try:
        fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise ValueError("A preview operation is in progress, or its lock needs manual review.") from exc
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        lock.unlink()


def verify_backend(values):
    image = values["TB_PREVIEW_BACKEND_IMAGE"]
    run(["docker", "pull", image])
    result = run(["docker", "image", "inspect", image, "--format",
                  '{{index .Config.Labels "org.opencontainers.image.revision"}}'],
                 capture_output=True, text=True)
    if result.stdout.strip() != values["TB_PREVIEW_BACKEND_REVISION"]:
        raise ValueError("The pulled image revision differs from the configured receipt.")


def smoke(values):
    url = "http://127.0.0.1:" + values["TB_PREVIEW_HTTP_PORT"] + "/api/v1/health"
    with urllib.request.urlopen(url, timeout=10) as reply:
        if reply.status != 200 or json.load(reply) != {"status": "ready"}:
            raise ValueError("Preview API is not ready.")
    print("Preview API ready. Email is captured by Mailpit; no real delivery is configured.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "config", "up", "status", "smoke", "tunnel", "down"])
    parser.add_argument("--app-origin")
    args = parser.parse_args()
    if args.action == "init":
        initialize(args.app_origin)
        return
    values = read_env()
    if args.action == "config":
        run(command() + ["config", "--quiet"])
        return
    ensure_local_engine()
    if args.action == "status":
        run(command() + ["ps", "--all"])
    elif args.action == "smoke":
        smoke(values)
    elif args.action == "tunnel":
        smoke(values)
        print("Temporary public API for synthetic tests only. Stop this command to close the tunnel.", flush=True)
        run(command() + ["run", "--rm", "-T", "--no-deps", "tunnel"])
    elif args.action == "down":
        with operation_lock():
            run(command() + ["down"])
    elif args.action == "up":
        with operation_lock():
            verify_backend(values)
            run(command() + ["up", "-d", "--wait", "--wait-timeout", "180", "database", "mailpit"])
            run(command() + ["run", "--rm", "-T", "--no-deps", "migration-source"])
            run(command() + ["run", "--rm", "-T", "--no-deps", "migrate", "up"])
            run(command() + ["up", "-d", "--wait", "--wait-timeout", "120", "backend", "gateway"])
            smoke(values)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Preview command interrupted.", file=sys.stderr)
        sys.exit(130)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
