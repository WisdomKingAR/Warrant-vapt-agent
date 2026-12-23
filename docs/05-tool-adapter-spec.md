# Warrant Tool Adapter Spec

Warrant, an analyst led AI VAPT agent. No scan without authority, no finding without evidence.

Version: draft 0.1, 1 Nov 2026. Label key: VERIFIED, UNVERIFIED, DECISION.

Implementation status: no adapter is implemented. Every command, endpoint and output format below comes from recollection and is UNVERIFIED until captured on day one.

---

## 1. Adapter contract

DECISION. Every adapter is deterministic code with the same interface.

1. Input: an approved action (tool, target, profile, parameters) that already passed the ActionGate.
2. The adapter maps the profile to a fixed command line or API call. No flags come from the planner.
3. Output: a raw output file, its sha256, a status record, and a list of parsed findings handed to the evidence checker.
4. Status model for every run: queued, running, done, failed, timedOut, cancelled, held, denied.
5. Every run records start, end, duration, exit code or HTTP status, stderr summary, tool version and mode (LIVE, IMPORT or REPLAY).
6. Untrusted output. Raw text is stored as is. Parsed fields are length capped and control characters stripped before any LLM sees them.
7. All XML is parsed with defusedxml.

## 2. Action classes and profiles

DECISION, draft. The ActionGate classifies from the table in code, not from the planner.

| Profile | Tool | What it does | Class | Gate result |
|---|---|---|---|---|
| nmapDiscovery | Nmap | Host and port discovery | passive | ALLOW if in scope |
| nmapServiceDetect | Nmap | Service and version detection | passive | ALLOW if in scope |
| zapBaseline | ZAP | Spider plus passive rules | passive | ALLOW if in scope |
| niktoDefault | Nikto | Default web server checks | passive | ALLOW if in scope |
| zapActiveScan | ZAP | Active scan that sends attack payloads | active | HOLD until human approves |

Open item. Nikto sends many requests and some of its checks may be intrusive. Ask the organizers whether it counts as active. If unclear, reclassify niktoDefault as active so it is held. Record the answer here.

No exploit execution adapter exists in P0. Metasploit is not supported.

## 3. Nmap (live)

| Item | Detail |
|---|---|
| Run | Subprocess with a fixed argument list, XML output to a file in the run directory |
| Candidate command | `nmap -sV -oX <file> <target>` for nmapServiceDetect. UNVERIFIED, test on the lab |
| Parsed | Hosts, state, open ports, protocol, service name, product, version |
| Output format | XML, parsed with defusedxml |
| Timeout | Draft 300 seconds per run, DECISION, tune on real scans |
| Errors | Nonzero exit or unreadable XML marks the action failed. Raw file kept |
| Status label | LIVE |
| Known limits | Version detection can be wrong. Service banners are untrusted text. Scan speed depends on the lab network |

Fixture to capture: one real XML file from each Nmap profile, plus the installed version string.

## 4. OWASP ZAP (live)

| Item | Detail |
|---|---|
| Run | HTTP calls to the ZAP daemon REST API with the API key parameter |
| Candidate calls | Spider start, spider status, passive scan queue status, alerts view. For zapActiveScan: active scan start and status. Endpoint paths are UNVERIFIED, verify against the running daemon |
| Parsed | Alerts with rule id, name, risk, confidence, URL, parameter, evidence, cweid, description, solution |
| Output format | JSON from the API. Saved as a raw file |
| Timeouts | Spider and active scan polled until done or a draft limit of 600 seconds. DECISION |
| Errors | Daemon unreachable, API key rejected, scan never reaches 100 percent. Mark failed or timedOut and keep partial alerts if the daemon returned them, flagged as partial |
| Status label | LIVE |
| Known limits | Active scan is slow and noisy. Alert confidence values need checking on a real run. The script exit codes I remember (0 success, 1 fail, 2 warn, 3 other) are UNVERIFIED and unused if we call the API directly |

Fixture: real alerts JSON from Juice Shop and DVWA, the installed ZAP version.

## 5. Nikto (live)

| Item | Detail |
|---|---|
| Run | Subprocess with fixed arguments and an output file |
| Candidate command | `nikto -h <target> -Format json -output <file>`. UNVERIFIED. Older versions have produced malformed JSON |
| Parsed | Items with id, method, URL, message, references where present |
| Output format | JSON if valid. Fallback: text or CSV format if JSON validation fails. DECISION |
| Timeout | Draft 600 seconds. DECISION |
| Errors | Invalid JSON is a parser error. Keep raw file, create no findings from it, try the fallback format on the next run |
| Status label | LIVE |
| Known limits | No per finding severity to my knowledge (UNVERIFIED), so findings default to info or low and the analyst can override. Many results are generic and prone to false positives, so they are marked suspected |

Fixture: one valid output and one failure case if it occurs.

## 6. Import adapters (P1, import only)

DECISION. Imported files are labelled IMPORT everywhere. They are not live scans. The integration matrix says so.

| Tool | Format | Parsing notes |
|---|---|---|
| OpenVAS or Greenbone | XML report | Structure notes are UNVERIFIED. Download a public sample, write the parser against it |
| Nessus | .nessus v2 XML | Commercial. Not run live. UNVERIFIED structure, test with a public sample |
| Burp Suite | XML export | Commercial. UNVERIFIED structure, test with a public sample |

Import rules:

1. defusedxml for every file. Reject files above a size cap (draft 20 MB).
2. Store the original file and its sha256 as the raw output.
3. Imported targets must still be inside registered scope. A finding on an out of scope host is dropped and logged.
4. Evidence checker rules apply to imports in the same way.
5. If a sample file cannot be found, say so in the matrix and do not claim the importer works.

## 7. Reference data for CVE and CVSS

1. P0 rule. A CVE id may appear only if it appears in the raw tool output.
2. Scores come from the tool output. Where the tool gives none, use the tool risk level mapping from the Architecture document.
3. The cvss Python package computes a score from a vector deterministically. It is never used to invent a vector.
4. P1. NVD lookup with local caching, used only to validate and enrich CVE ids that already came from tool output. If the lookup fails, the finding keeps its tool derived data and no enrichment.
5. An AI estimated CVSS is P1 and always labelled AI estimated.

## 8. Fixtures to capture on day one

Save in a fixtures folder, with the tool version in the file name or a sidecar note.

1. Nmap XML for discovery and service detection against the lab.
2. ZAP alerts JSON after a baseline run and after an active scan.
3. Nikto output, valid or not.
4. One public Greenbone, one Nessus and one Burp sample file.
5. One recorded planner response for REPLAY testing, redacted.

Fixtures from the organizer lab may be confidential. Keep them out of git until the organizers confirm what may be shared.

## 9. Not implemented

All adapters, parsers and fixtures are unbuilt. The integration matrix in the README must be updated last and must match what is demonstrated.

## ZAP evidence, added 23 Dec 2026

Each ZAP finding quotes the request line, the response headers and any matched text of the alert it was built from. The adapter reads them from ZAP's message view, replaces cookie and authorization values, and stores them in the raw alert file, where the evidence checker looks for each excerpt.

## WhatWeb, testssl.sh and Nuclei, added 23 Dec 2026

| Profile | Class | What it runs |
|---|---|---|
| whatwebIdentify | passive | Aggression level 1, JSON log |
| testsslCheck | passive | Protocols, certificate and headers on HTTPS only. No vulnerability probes |
| nucleiScan | active, held | Templates tagged dos, intrusive, fuzz or bruteforce are left out, as are dns, file, headless and code types. No out of band server. 100 requests a second, 900 second limit |

None of the three has a recorded result, so REPLAY fails with a plain message. Cookie and authorization values are removed from Nuclei output before it is saved. A scan stopped at its limit keeps the findings written so far and is marked timedOut.
