
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# The webhook tests run a local server on 127.0.0.1. On machines where a
# corporate proxy is configured through HTTP(S)_PROXY, keep loopback traffic
# out of the proxy so those tests pass there too.
for _var in ("NO_PROXY", "no_proxy"):
    _existing = os.environ.get(_var, "")
    _hosts = [h.strip() for h in _existing.split(",") if h.strip()]
    for _host in ("127.0.0.1", "localhost"):
        if _host not in _hosts:
            _hosts.append(_host)
    os.environ[_var] = ",".join(_hosts)
