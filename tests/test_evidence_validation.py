from __future__ import annotations

import pytest

from backend.validators.evidence_validator import (
    EvidenceStore,
    EvidenceValidator,
    safe_eval_calculation,
)


def _store() -> EvidenceStore:
    store = EvidenceStore()
    store.add(
        query="SELECT SUM(gmv), 1000 FROM daily_metrics",
        rows=[{"gmv": 880, "baseline": 1000}],
        observed_value=880,
        baseline_value=1000,
        metric="gmv",
        time_range={"start": "2026-09-08", "end": "2026-09-14"},
        dimensions=["city"],
        filters={"city": "天津"},
    )
    return store


def test_claim_without_evidence_needs_review() -> None:
    claim = EvidenceValidator(EvidenceStore()).new_claim(
        "GMV 下降 12%", observed_value=880, baseline_value=1000
    )
    EvidenceValidator(EvidenceStore()).verify_claim(claim)
    assert claim.claim_verified is False
    assert claim.status == "needs_review"
    assert any("未绑定" in r for r in claim.reasons)


def test_missing_evidence_id_is_rejected() -> None:
    validator = EvidenceValidator(EvidenceStore())
    claim = validator.new_claim("GMV 下降 12%", evidence_ids=["EV-999"])
    validator.verify_claim(claim)
    assert claim.evidence_matched is False
    assert any("不存在" in r for r in claim.reasons)


def test_correct_claim_is_verified() -> None:
    validator = EvidenceValidator(_store())
    claim = validator.new_claim(
        "天津 GMV 下降 12.0%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
        time_range={"start": "2026-09-08", "end": "2026-09-14"},
    )
    validator.verify_claim(claim)
    assert claim.evidence_matched is True
    assert claim.calculation_verified is True
    assert claim.claim_verified is True
    assert claim.status == "verified"


def test_wrong_metric_context_is_rejected() -> None:
    validator = EvidenceValidator(_store())
    claim = validator.new_claim(
        "GMV 下降 12%",
        evidence_ids=["EV-001"],
        metric="orders",
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
    )
    validator.verify_claim(claim)
    assert claim.claim_verified is False
    assert any("指标" in r for r in claim.reasons)


def test_wrong_time_range_is_rejected() -> None:
    validator = EvidenceValidator(_store())
    claim = validator.new_claim(
        "GMV 下降 12%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
        time_range={"start": "2026-01-01", "end": "2026-01-07"},
    )
    validator.verify_claim(claim)
    assert claim.claim_verified is False
    assert any("时间范围" in r for r in claim.reasons)


def test_observed_value_must_match_evidence() -> None:
    validator = EvidenceValidator(_store())
    claim = validator.new_claim(
        "GMV 下降 12%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=999,
        baseline_value=1000,
        calculation="(999 - 1000) / 1000",
    )
    validator.verify_claim(claim)
    assert claim.evidence_matched is False
    assert any("观测值" in r for r in claim.reasons)


def test_baseline_value_must_match_evidence() -> None:
    validator = EvidenceValidator(_store())
    claim = validator.new_claim(
        "GMV 下降 12%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=880,
        baseline_value=500,
        calculation="(880 - 500) / 500",
    )
    validator.verify_claim(claim)
    assert claim.claim_verified is False
    assert any("基线值" in r for r in claim.reasons)


def test_wrong_percentage_and_direction_are_rejected() -> None:
    validator = EvidenceValidator(_store())
    wrong_magnitude = validator.new_claim(
        "GMV 下降 40%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
    )
    validator.verify_claim(wrong_magnitude)
    assert wrong_magnitude.claim_verified is False
    assert any("按证据计算" in r for r in wrong_magnitude.reasons)

    wrong_direction = validator.new_claim(
        "GMV 上升 12%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
    )
    validator.verify_claim(wrong_direction)
    assert wrong_direction.claim_verified is False
    assert any("按证据计算" in r for r in wrong_direction.reasons)


def test_percent_and_decimal_are_both_accepted() -> None:
    store = EvidenceStore()
    store.add(query="q", rows=[{"rate": 0.412}], metric="ctr")
    validator = EvidenceValidator(store)
    claim = validator.new_claim(
        "CTR 为 41.2%", evidence_ids=["EV-001"], metric="ctr", observed_value=0.412
    )
    validator.verify_claim(claim)
    assert claim.claim_verified is True


def test_heuristic_text_match_never_marks_verified() -> None:
    report = EvidenceValidator(_store()).claims_from_text(
        "天津 GMV 为 880，较上期下降 12%。", metric="gmv"
    )
    assert report["passed"] is False
    assert report["verified"] == 0
    assert report["unverified"] == report["total"]
    assert report["evidence_match_rate"] >= 0
    assert all(c["status"] == "needs_review" for c in report["claims"])
    assert any("启发式" in r for c in report["claims"] for r in c["reasons"])


def test_ambiguous_number_match_is_flagged() -> None:
    store = EvidenceStore()
    store.add(query="q1", rows=[{"gmv": 880}], metric="gmv")
    store.add(query="q2", rows=[{"gmv": 880}], metric="gmv")
    report = EvidenceValidator(store).claims_from_text("GMV 为 880。", metric="gmv")
    claim = report["claims"][0]
    assert claim["evidence_matched"] is True
    assert claim["evidence_ids"] == ["EV-001", "EV-002"]
    assert any("无法唯一绑定" in r for r in claim["reasons"])


def test_evidence_serialization_roundtrip_keeps_context() -> None:
    store = _store()
    restored = EvidenceStore.from_dict(store.to_dict())
    item = restored.get("EV-001")
    assert item is not None
    assert item.metric == "gmv"
    assert item.time_range == {"start": "2026-09-08", "end": "2026-09-14"}
    assert item.dimensions == ["city"]
    assert 880.0 in item.numbers

    validator = EvidenceValidator(restored)
    claim = validator.new_claim(
        "GMV 下降 12%",
        evidence_ids=["EV-001"],
        metric="gmv",
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
        time_range={"start": "2026-09-08", "end": "2026-09-14"},
    )
    validator.verify_claim(claim)
    assert claim.claim_verified is True


def test_recommendation_is_supported_not_verified() -> None:
    validator = EvidenceValidator(_store())
    claim = validator.new_claim(
        "建议优化天津酒店供给", evidence_ids=["EV-001"], assertion_type="recommendation"
    )
    report = validator.verify_claims([claim])
    assert claim.status == "recommendation_supported"
    assert claim.claim_verified is False
    assert report["passed"] is True
    assert report["recommendation_supported"] == 1


@pytest.mark.parametrize(
    "expression",
    [
        "2 ** 100",
        "9 ** 999",
        "1e999",
        "1 / 0",
        "__import__('os').system('echo hacked')",
        "(1 + 1) * " + "(" * 40 + "1" + ")" * 40,
        "x + 1",
        "1" * 300,
    ],
)
def test_unsafe_calculations_are_rejected(expression: str) -> None:
    assert safe_eval_calculation(expression) is None


def test_safe_calculation_returns_finite_value() -> None:
    assert safe_eval_calculation("(880 - 1000) / 1000") == pytest.approx(-0.12)
