
"""Credential-safe wake-up ping.

Design rules (docs/protocols/WEBHOOK_DESIGN.md):

* The secret is never in the file, the arguments or the logs. It is fetched at
  call time from a *token provider* (default: an environment variable) and is
  attached only after the host passes the allow-list.
* Redirects are refused. A redirect is how a scoped credential ends up on a host
  it was never meant for.
* HTTPS only, except plain HTTP to localhost for tests.
* Retry once immediately; if both attempts fail, call the fallback (for
  example, send the fallback email) in the same run instead of waiting.
* The ping is only a wake-up. Substance lives on the board.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable, Optional
from urllib.parse import urlparse

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


class RedirectRefused(urllib.error.HTTPError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RedirectRefused(req.full_url, code, f"redirect to {urlparse(newurl).hostname} refused", headers, fp)


def env_token(var: str = "HUB_WEBHOOK_TOKEN") -> Callable[[], str]:
    def provider() -> str:
        value = os.environ.get(var, "")
        if not value:
            raise RuntimeError(f"credential not configured (set {var}); value is never printed")
        return value
    return provider


@dataclass
class PingResult:
    ok: bool
    status: Optional[int]
    attempts: int
    detail: str
    fallback_used: bool = False


def redact(text: str, secret: str) -> str:
    return text.replace(secret, "[REDACTED]") if secret else text


def send_ping(url: str, message: str, *, allowed_hosts: list[str], token_provider: Callable[[], str],
              source: str = "checker", timeout: float = 30, fallback: Callable[[str], None] | None = None,
              log: Callable[[str], None] = lambda s: None) -> PingResult:
    parsed = urlparse(url)
    host = parsed.hostname or ""
    if host not in allowed_hosts:
        raise ValueError(f"host '{host}' is not on the allow-list")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and host in LOCAL_HOSTS):
        raise ValueError("https is required (plain http allowed only for localhost tests)")

    body = json.dumps({"message": message, "source": source}).encode("utf-8")
    opener = urllib.request.build_opener(_NoRedirect())
    secret = ""
    last = PingResult(False, None, 0, "not attempted")
    for attempt in (1, 2):
        try:
            secret = token_provider()
            req = urllib.request.Request(url, data=body, method="POST", headers={
                "Content-Type": "application/json",
                "Authorization": secret if secret.lower().startswith("bearer ") else f"Bearer {secret}",
            })
            with opener.open(req, timeout=timeout) as resp:
                last = PingResult(True, resp.status, attempt, "delivered")
                log(f"ping attempt {attempt}: HTTP {resp.status}")
                return last
        except RedirectRefused as e:
            last = PingResult(False, e.code, attempt, "redirect refused; verify the endpoint")
        except urllib.error.HTTPError as e:
            hint = " (check the stored value has the 'Bearer ' prefix)" if e.code == 401 else ""
            last = PingResult(False, e.code, attempt, f"HTTP {e.code}{hint}")
        except (urllib.error.URLError, OSError, RuntimeError) as e:
            last = PingResult(False, None, attempt, redact(str(e), secret))
        log(redact(f"ping attempt {attempt} failed: {last.detail}", secret))
    if fallback is not None:
        fallback(message)
        last.fallback_used = True
    return last

