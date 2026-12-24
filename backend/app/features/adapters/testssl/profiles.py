"""testssl.sh profile to fixed arguments.

Protocols, certificate and headers only. The vulnerability probes are left out,
so this stays a passive check.
"""

PROFILES = {"testsslCheck": ["--quiet", "--color", "0", "--warnings", "batch",
                             "--protocols", "--server-defaults", "--headers"]}
TIMEOUT_SECONDS = 600
