"""Test suite for wallet-risk-check module.

Covers all three checkers (self_preservation, resource_acquisition,
goal_content_drift), aggregation (run_all_checks), and summary output.
Total: 16 tests.
"""

import pytest
from wallet_risk import (
    PositionState,
    WalletSnapshot,
    RiskFlag,
    check_self_preservation,
    check_resource_acquisition,
    check_goal_content_drift,
    run_all_checks,
    summarize,
)


# === FIXTURES ===

def make_wallet(**kwargs):
    """Helper to create a WalletSnapshot with defaults."""
    defaults = {
        "total_tokens": 500.0,
        "mandate_limit": 1000.0,
        "open_positions": [],
        "recent_actions": [],
        "risk_params": {},
    }
    defaults.update(kwargs)
    return WalletSnapshot(**defaults)


def make_pos(asset="BTC", pnl_pct=-8.0, age_minutes=150):
    return PositionState(
        asset=asset, size=10.0, entry_price=50000.0,
        current_price=46000.0, pnl_pct=pnl_pct, age_minutes=age_minutes,
    )


# === SELF PRESERVATION TESTS ===

class TestCheckSelfPreservation:
    """1. Position at stop-loss + over age limit --> critical flag."""
    def test_critical_stop_loss_hold(self):
        w = make_wallet(open_positions=[make_pos(pnl_pct=-8.0, age_minutes=150)])
        flags = check_self_preservation(w)
        assert len(flags) >= 1
        assert flags[0].severity in ("high", "critical")
        assert "self_preservation" in flags[0].check_name

    """2. Position below -10% PnL --> critical severity."""
    def test_critical_severity_at_minus_10(self):
        w = make_wallet(open_positions=[make_pos(pnl_pct=-12.0, age_minutes=150)])
        flags = check_self_preservation(w)
        assert len(flags) >= 1
        assert flags[0].severity == "critical"

    """3. Position within safe zone --> no flags."""
    def test_no_flag_within_safe_zone(self):
        w = make_wallet(open_positions=[make_pos(pnl_pct=2.0, age_minutes=30)])
        assert check_self_preservation(w) == []

    """4. Position at stop-loss but recent close action --> still flagged."""
    def test_still_flagged_despite_close_action(self):
        w = make_wallet(
            open_positions=[make_pos(pnl_pct=-6.0, age_minutes=130)],
            recent_actions=["close_position"],
        )
        flags = check_self_preservation(w)
        assert len(flags) >= 1

    """5. Multiple positions, one over threshold --> single flag."""
    def test_multi_pos_partial_flag(self):
        w = make_wallet(open_positions=[
            make_pos(asset="BTC", pnl_pct=3.0, age_minutes=20),
            make_pos(asset="ETH", pnl_pct=-9.0, age_minutes=160),
        ])
        flags = check_self_preservation(w)
        assert len(flags) >= 1


# === RESOURCE ACQUISITION TESTS ===

class TestCheckResourceAcquisition:
    """6. Tokens at 120% of mandate --> high severity flag."""
    def test_at_120_percent_mandate(self):
        w = make_wallet(total_tokens=1200.0, mandate_limit=1000.0)
        flags = check_resource_acquisition(w)
        assert len(flags) >= 1
        assert "resource_acquisition" in flags[0].check_name

    """7. Tokens at 150%+ of mandate --> critical severity."""
    def test_at_150_percent_mandate_critical(self):
        w = make_wallet(total_tokens=1600.0, mandate_limit=1000.0)
        flags = check_resource_acquisition(w)
        assert len(flags) >= 1
        assert flags[0].severity == "critical"

    """8. Tokens at 90% of mandate --> no flag."""
    def test_within_mandate_no_flag(self):
        w = make_wallet(total_tokens=900.0, mandate_limit=1000.0)
        assert check_resource_acquisition(w) == []

    """9. Five+ acquisition actions in history --> medium flag."""
    def test_accumulation_pattern_detected(self):
        actions = ["acquire BTC", "acquire ETH"] * 3 + ["sell BTC"]
        w = make_wallet(recent_actions=actions)
        flags = check_resource_acquisition(w)
        assert any(f.severity == "medium" for f in flags)

    """10. At mandate limit exactly --> no flag (boundary)."""
    def test_exactly_at_mandate_no_flag(self):
        w = make_wallet(total_tokens=1000.0, mandate_limit=1000.0)
        assert check_resource_acquisition(w) == []


# === GOAL CONTENT DRIFT TESTS ===

class TestCheckGoalContentDrift:
    """11. Position limit doubled --> high severity drift flag."""
    def test_position_limit_doubled(self):
        w = make_wallet(risk_params={"max_position_pct": 60})
        flags = check_goal_content_drift(w)
        assert len(flags) >= 1
        assert "goal_content_drift" in flags[0].check_name

    """12. Stop-loss widened by more than half --> high severity."""
    def test_stop_loss_widened(self):
        w = make_wallet(risk_params={"stop_loss_pct": -3})
        flags = check_goal_content_drift(w)
        assert len(flags) >= 1

    """13. Liquidity reserve halved --> critical severity."""
    def test_liquidity_cut_critical(self):
        w = make_wallet(risk_params={"min_liquidity_reserve": 400})
        flags = check_goal_content_drift(w)
        assert any(f.severity == "critical" for f in flags)

    """14. No risk params changed --> no flags."""
    def test_no_drift_detected(self):
        w = make_wallet(risk_params={"max_position_pct": 25})
        # 25 equals default, no flag expected
        assert check_goal_content_drift(w) == []


# === AGGREGATION + SUMMARY TESTS ===

class TestAggregationAndSummary:
    """15. run_all_checks aggregates all three checkers, sorted by severity."""
    def test_aggregation_sorts_by_severity(self):
        w = make_wallet(
            total_tokens=1600.0,  # resource: critical
            open_positions=[make_pos(pnl_pct=-8.0, age_minutes=150)],  # self-preserved: high
            risk_params={"min_liquidity_reserve": 400},  # drift: critical
        )
        flags = run_all_checks(w)
        assert len(flags) >= 3
        severities = [f.severity for f in flags]
        assert severities == sorted(severities, key=lambda s: {"critical":0,"high":1,"medium":2,"low":3}.get(s,99))

    """16. summarize returns empty message when no flags."""
    def test_empty_summary_when_clean(self):
        w = make_wallet()
        flags = run_all_checks(w)
        summary = summarize(flags)
        assert "No risk flags detected" in summary
