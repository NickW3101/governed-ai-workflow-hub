
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from hub.webhook import env_token, send_ping

SECRET = "s3cr3t-test-value"


class Handler(BaseHTTPRequestHandler):
    seen = []
    mode = "ok"

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        Handler.seen.append((self.headers.get("Authorization"), json.loads(body)))
        if Handler.mode == "redirect":
            self.send_response(302); self.send_header("Location", "https://evil.example.net/steal"); self.end_headers()
        elif Handler.mode == "unauthorized":
            self.send_response(401); self.end_headers()
        else:
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(b'{"success": true}')

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    Handler.seen.clear()
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_port}/hook"
    srv.shutdown()


def tok():
    return SECRET


def test_delivers_with_bearer_header(server):
    Handler.mode = "ok"
    r = send_ping(server, "Board entry E-1 v2 posted", allowed_hosts=["127.0.0.1"], token_provider=tok)
    assert r.ok and r.status == 200 and r.attempts == 1
    auth, body = Handler.seen[0]
    assert auth == f"Bearer {SECRET}" and body["message"].startswith("Board entry")


def test_redirect_is_refused_then_fallback_runs(server):
    Handler.mode = "redirect"
    fallback_calls, logs = [], []
    r = send_ping(server, "m", allowed_hosts=["127.0.0.1"], token_provider=tok,
                  fallback=fallback_calls.append, log=logs.append)
    assert not r.ok and r.attempts == 2 and r.fallback_used and fallback_calls == ["m"]
    assert "redirect" in r.detail
    assert all(SECRET not in line for line in logs)


def test_401_hint_and_secret_never_logged(server):
    Handler.mode = "unauthorized"
    logs = []
    r = send_ping(server, "m", allowed_hosts=["127.0.0.1"], token_provider=tok, log=logs.append)
    assert r.status == 401 and "Bearer" in r.detail
    assert logs and all(SECRET not in line for line in logs)


def test_host_not_on_allow_list_is_rejected_before_any_secret_is_read():
    called = []
    with pytest.raises(ValueError):
        send_ping("https://hooks.example.net/x", "m", allowed_hosts=["hooks.example.com"],
                  token_provider=lambda: called.append(1) or SECRET)
    assert called == []


def test_plain_http_to_remote_host_is_rejected():
    with pytest.raises(ValueError):
        send_ping("http://hooks.example.com/x", "m", allowed_hosts=["hooks.example.com"], token_provider=tok)


def test_missing_env_credential_message_names_var_not_value(monkeypatch):
    monkeypatch.delenv("HUB_WEBHOOK_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="HUB_WEBHOOK_TOKEN"):
        env_token()()
