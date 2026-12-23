"""Nikto profiles to fixed command mapping, docs/05 section 3 and docs/12 step A3.

The planner picks a profile name. The adapter maps it to fixed nikto arguments.
No raw flags come from the planner.

niktoDefault is classified as passive (no exploitation) per docs/05 section 2.
UNVERIFIED: verify args against real nikto binary on first lab run.
"""

PROFILES = {
    # Default scan: checks for common issues without exploitation.
    # Classified passive per docs/05 section 2 until organizers say otherwise.
    # Tuning x6 leaves out denial of service checks. maxtime ends the scan
    # before TIMEOUT_SECONDS does.
    "niktoDefault": ["-Tuning", "x6", "-maxtime", "540s", "-nointeractive",
                     "-ask", "no", "-Format", "json", "-o"],
}

TIMEOUT_SECONDS = 600   # Nikto scans can be slow. Tune after first lab run.

