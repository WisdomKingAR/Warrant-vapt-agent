def test_risk_priority_calculation():
    from app.features.risk.schemas import compute_priority
    # info severity (base 0) -> priority 0 regardless of other factors
    priority = compute_priority(base=0, exposure="unauthenticated",
                                exploitability="exploit_referenced",
                                asset_impact="high", confidence="confirmed")
    assert priority == 0.0


def test_risk_priority_with_full_factors():
    from app.features.risk.schemas import compute_priority
    # medium severity (base 5) x unauth (1.0) x exploit ref (1.0) x high asset (1.0) x confirmed (1.0) = 5.0
    priority = compute_priority(base=5, exposure="unauthenticated",
                                exploitability="exploit_referenced",
                                asset_impact="high", confidence="confirmed")
    assert priority == 5.0


def test_risk_priority_capped_at_10():
    from app.features.risk.schemas import compute_priority
    # Even with max factors, priority caps at 10
    priority = compute_priority(base=100, exposure="unauthenticated",
                                exploitability="exploit_referenced",
                                asset_impact="high", confidence="confirmed")
    assert priority == 10.0


def test_risk_validate_invalid_exposure():
    from app.features.risk.schemas import validate_risk_inputs
    result = validate_risk_inputs(base=5, exposure="invalid",
                                  exploitability="exploit_referenced",
                                  asset_impact="high", confidence="confirmed")
    assert "errors" in result
    assert any("unknown exposure" in e.lower() for e in result["errors"])


def test_risk_validate_invalid_confidence():
    from app.features.risk.schemas import validate_risk_inputs
    result = validate_risk_inputs(base=5, exposure="unauthenticated",
                                  exploitability="exploit_referenced",
                                  asset_impact="high", confidence="unknown")
    assert "errors" in result
    assert any("unknown confidence" in e.lower() for e in result["errors"])


def test_risk_validate_valid_inputs():
    from app.features.risk.schemas import validate_risk_inputs
    result = validate_risk_inputs(base=5, exposure="unauthenticated",
                                  exploitability="exploit_referenced",
                                  asset_impact="high", confidence="confirmed")
    assert "errors" not in result or len(result.get("errors", [])) == 0


def test_risk_default_factors_default_to_one():
    from app.features.risk.schemas import compute_priority
    # All default factors multiply to 1.0, so priority = min(10, base)
    priority = compute_priority(base=8, exposure="unauthenticated",
                                exploitability="exploit_referenced",
                                asset_impact="high", confidence="confirmed")
    assert priority == 8.0