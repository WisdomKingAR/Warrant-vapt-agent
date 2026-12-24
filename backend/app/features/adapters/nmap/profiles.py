"""Nmap profile to fixed command mapping, docs/05 section 3 and docs/05 section 2.

The planner picks a profile name. The adapter maps it to a fixed argument list.
No flags ever come from the planner. UNVERIFIED commands: verify against real nmap
binary on first lab run and record the installed version in docs/03 section 1.1.
"""

PROFILES = {
    # Host and port discovery. TCP connect scan needs no raw packet privileges,
    # -Pn skips the ping step (localhost and Docker targets often drop it).
    # Without an explicit port list the runner adds -F (the 100 most common ports).
    "nmapDiscovery": ["-sT", "-Pn", "-oX"],
    # Service and version detection. Open ports plus service banners.
    # -sT: raw packet (SYN) scans do not pass through Docker Desktop networking
    # and report open ports as filtered.
    "nmapServiceDetect": ["-sT", "-sV", "-Pn", "-oX"],
}


def build_args(profile: str, ports: "str | None") -> list:
    """Return the flags for a profile, inserting -p or -F before -oX."""
    flags = list(PROFILES[profile])
    assert flags[-1] == "-oX"
    extra = ["-p", ports] if ports else (["-F"] if profile == "nmapDiscovery" else [])
    return flags[:-1] + extra + ["-oX"]

TIMEOUT_SECONDS = 300  # docs/05 section 3. Tune after first real run.



