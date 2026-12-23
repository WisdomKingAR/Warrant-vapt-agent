"""The scan order is fixed rules. No model, prompt or key is involved."""

from app.features.planner.api import PlannerInput, get_next_proposal

PROFILES = {"nmap": ["nmapDiscovery", "nmapServiceDetect"],
            "zap": ["zapBaseline", "zapActiveScan"], "nikto": ["niktoDefault"]}


def _walk(targets, inventory=(), tools=("nmap", "zap", "nikto"), status="done"):
    """Take proposals until stop. Inventory appears once Nmap has run."""
    history, steps = [], []
    for _ in range(40):
        found = list(inventory) if history else []
        proposal = get_next_proposal(PlannerInput(
            scope={"targets": list(targets), "exclusions": []}, allowedTools=list(tools),
            profiles=PROFILES, inventory=found, findings=[], history=history, budgets={}))
        if proposal.decision == "stop":
            return steps, proposal
        steps.append((proposal.profile, proposal.target))
        assert proposal.rationale
        history.append({"id": f"A-{len(history)}", "tool": proposal.tool, "target": proposal.target,
                        "profile": proposal.profile, "status": status})
    raise AssertionError("the rules never stopped")


def _port(port, service, host="localhost"):
    return {"id": f"F-{port}", "host": host, "port": port, "service": service}


def test_nmap_then_passive_checks_then_the_held_attack():
    steps, stop = _walk(["http://localhost:3001"])
    url = "http://localhost:3001"
    assert steps == [("nmapServiceDetect", url), ("zapBaseline", url),
                     ("niktoDefault", url), ("zapActiveScan", url)]
    assert stop.stopReason == "scanComplete"


def test_a_bare_host_gets_web_checks_on_the_web_ports_nmap_found():
    found = [_port(22, "ssh"), _port(8080, "http-proxy"), _port(9443, "ssl/https")]
    steps, _ = _walk(["localhost"], found, tools=("nmap", "zap"))
    assert steps == [("nmapServiceDetect", "localhost"),
                     ("zapBaseline", "http://localhost:8080"),
                     ("zapBaseline", "https://localhost:9443"),
                     ("zapActiveScan", "http://localhost:8080"),
                     ("zapActiveScan", "https://localhost:9443")]


def test_a_typed_url_is_not_widened_to_other_ports():
    steps, _ = _walk(["http://localhost:3001"], [_port(80, "http")], tools=("nmap", "zap"))
    assert {target for _, target in steps} == {"http://localhost:3001"}


def test_a_failed_step_is_not_tried_again():
    steps, _ = _walk(["http://localhost:3001"], status="failed")
    assert len(steps) == len(set(steps)) == 4


def test_a_single_address_range_is_scanned_as_that_address():
    steps, _ = _walk(["192.168.1.1/32"], tools=("nmap",))
    assert steps == [("nmapServiceDetect", "192.168.1.1")]


def test_a_wider_range_is_refused_with_a_reason():
    steps, stop = _walk(["192.168.1.0/24"])
    assert steps == [] and stop.stopReason == "noSingleHostTarget"
