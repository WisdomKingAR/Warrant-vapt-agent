"""Nmap profile to fixed command mapping, docs/05 section 3 and docs/05 section 2.

The planner picks a profile name. The adapter maps it to a fixed argument list.
No flags ever come from the planner. UNVERIFIED commands: verify against real nmap
binary on first lab run and record the installed version in docs/03 section 1.1.
"""

PROFILES = {
    # Host and port discovery. -sn would be ping-only; -sV requires privileges
    # for raw packets, so discovery uses TCP SYN to open ports.
    "nmapDiscovery": ["-sn", "-oX"],
    # Service and version detection. Open ports plus service banners.
    "nmapServiceDetect": ["-sV", "-oX"],
}

TIMEOUT_SECONDS = 300  # docs/05 section 3. Tune after first real run.

