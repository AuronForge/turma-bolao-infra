"""CI-only checks for the preview Compose foundation; no tunnel is opened."""
import importlib.util
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location("preview", ROOT / "scripts" / "preview.py")
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


def request(url):
    try:
        response = urllib.request.urlopen(url, timeout=10)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read()


def main():
    if os.environ.get("GITHUB_ACTIONS") != "true":
        raise ValueError("This foundation check is restricted to isolated CI resources.")
    values = preview.read_env()
    resolved = preview.run(preview.command() + ["config", "--format", "json"],
                           capture_output=True, text=True)
    config = json.loads(resolved.stdout)
    services = config["services"]
    assert "frontend" not in services
    for name in ("backend", "database", "mailpit", "migration-source", "migrate", "tunnel"):
        assert not services[name].get("ports"), "Only the gateway may publish host ports."
    assert all(p["host_ip"] == "127.0.0.1" for p in services["gateway"]["ports"])
    assert {p["target"] for p in services["gateway"]["ports"]} == {8080, 8081}
    assert config["networks"]["app"]["internal"] and config["networks"]["data"]["internal"]
    assert not config["networks"]["edge"].get("internal", False)
    assert set(services["backend"]["networks"]) == {"app", "data"}
    assert set(services["mailpit"]["networks"]) == {"app"}
    env = services["backend"]["environment"]
    assert env["APP_ENV"] == "local" and env["MAIL_PROVIDER"] == "smtp" and env["SMTP_HOST"] == "mailpit"
    assert "BREVO_API_KEY" not in env and "SMTP_PASSWORD" not in env
    assert services["backend"]["image"] == services["migration-source"]["image"]
    assert services["migrate"]["volumes"][0]["read_only"]
    base = "http://127.0.0.1:" + values["TB_PREVIEW_HTTP_PORT"]
    status, _, body = request(base + "/healthz")
    assert status == 200 and json.loads(body) == {"gateway": "ready"}
    for path in ("/", "/mailpit", "/mailpit/", "/api/v1", "/api/v1/auth", "/api/v2/health"):
        assert request(base + path)[0] == 404, "Non-API services must not be exposed by the tunnel."
    status, headers, body = request(base + "/api/v1/health")
    assert status == 503 and json.loads(body)["code"] == "COMPONENT_UNAVAILABLE"
    assert headers["Cache-Control"] == "no-store"
    assert request("http://127.0.0.1:" + values["TB_PREVIEW_MAILPIT_PORT"])[0] == 200
    sql = 'MYSQL_PWD="$TB_APP_DB_PASSWORD" exec mariadb --user=tb_app --host=127.0.0.1 --batch --skip-column-names turmabolao_preview -e '
    result = preview.run(preview.command() + ["exec", "-T", "database", "sh", "-c", sql + "'SELECT DATABASE();'"],
                         capture_output=True, text=True)
    assert result.stdout.strip() == "turmabolao_preview"
    denied = preview.run(preview.command() + ["exec", "-T", "database", "sh", "-c",
                          sql + "'SHOW GRANTS FOR CURRENT_USER();'"], capture_output=True, text=True)
    assert "SELECT, INSERT, UPDATE, DELETE" in denied.stdout and "ALL PRIVILEGES" not in denied.stdout
    print("Preview foundation validated: isolation, local mailbox, gateway routes and restricted database account. No tunnel or real email used.")


if __name__ == "__main__":
    main()
