"""ZAP profile to fixed API parameters mapping, docs/05 section 3 and docs/12 step A2.

The planner picks a profile name. The adapter maps it to fixed ZAP API parameters.
No raw flags come from the planner. Profile names map to ZAP scan policy names.

REPLAY mode: when ZAP_FIXTURE_DIR env var is set, the runner reads JSON from that
directory instead of calling a live ZAP instance. Labelled REPLAY per docs/05 section 1.
"""

ZAP_BASE_URL_ENV = "ZAP_BASE_URL"   # e.g. http://localhost:8090
ZAP_API_KEY_ENV = "ZAP_API_KEY"     # loaded from env, never hardcoded

# Profile name -> ZAP scan type and policy
PROFILES = {
    # Passive scan only. Safe for production targets per docs/02 section 3.
    "zapBaseline": {
        "type": "passive",
        "policy": "Default Policy",
    },
    # Active scan with Default Attack Mode policy.
    "zapActive": {
        "type": "active",
        "policy": "Default Policy",
    },
}
# The gateway and planner know this profile as zapActiveScan. Both names work.
PROFILES["zapActiveScan"] = PROFILES["zapActive"]

TIMEOUT_SECONDS = 600  # ZAP scans can be slow. Tune after first lab run.
POLL_INTERVAL = 5       # seconds between progress polls



