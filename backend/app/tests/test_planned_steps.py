"""The step list behind the progress bar."""

from app.features.planner.api import PlannerInput, list_steps
from app.features.runs.adapters import ADAPTERS, TIMEOUTS


def _state(tools, inventory=()):
    return PlannerInput(scope={"targets": ["http://localhost:3001"], "exclusions": []}, profiles={},
                        inventory=list(inventory), findings=[], allowedTools=tools, history=[], budgets={})


def test_a_typed_web_address_has_its_whole_list_from_the_start():
    steps = list_steps(_state(["nmap", "zap", "nikto", "testssl"]))
    assert [p for _, p, _ in steps] == ["nmapServiceDetect", "zapBaseline", "niktoDefault", "zapActiveScan"]


def test_another_web_port_found_later_adds_its_steps():
    found = {"id": "I-1", "host": "localhost.test", "port": 8080, "service": "http"}
    assert len(list_steps(_state(["nmap", "zap"], [found]))) > len(list_steps(_state(["nmap", "zap"])))


def test_every_tool_has_a_time_limit():
    assert set(TIMEOUTS) == set(ADAPTERS) and all(v > 0 for v in TIMEOUTS.values())
