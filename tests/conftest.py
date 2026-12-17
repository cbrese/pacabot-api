"""Every test runs against an empty, throwaway data folder: no accounts, no keys, no network.
PACABOT_DATA must be set before pacabot_core is imported (paths.py reads it at import)."""
import os
import tempfile

_DATA = tempfile.mkdtemp(prefix="pacabot-test-")
os.environ["PACABOT_DATA"] = _DATA
os.environ.setdefault("PACABOT_PLUGINS", "none")  # the reference server without extensions
with open(os.path.join(_DATA, "dashboard.env"), "w") as f:
    f.write("DASHBOARD_TRUST=local\nDASHBOARD_LOCAL_USER=test@example.com\nSHARE_PORT=0\n")
