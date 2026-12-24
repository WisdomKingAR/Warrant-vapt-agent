"""Nuclei profile to fixed arguments.

Templates that can damage or flood a target are left out. No out of band server
is contacted, and nothing is sent anywhere but the target.
"""

PROFILES = {"nucleiScan": [
    "-jsonl", "-silent", "-no-color", "-disable-update-check", "-no-interactsh",
    "-exclude-tags", "dos,intrusive,fuzz,bruteforce",
    "-exclude-type", "dns,file,headless,code",
    "-rate-limit", "100",
]}
TIMEOUT_SECONDS = 900
