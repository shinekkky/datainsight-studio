from __future__ import annotations

import ast
import math
import re
from dataclasses import dataclass, field
from typing import Any

"""结论证据校验（模块一 · 可信度的最后一关）。

普通 LLM 数据分析 Demo 的典型问题是：结论写得很像真的，但没有任何一条
结论能对应到某次查询。这里把「结论」和「证据」做成两个显式实体，并把
验证过程拆成四个层次，避免把「数字碰巧相同」当成「结论正确」：

    evidence_matched      —— 找到了候选证据（数值/指标/上下文）
    calculation_verified  —— observed / baseline / calculation 可以复现
    claim_verified        —— 指标、数值、维度、时间、计算关系全部一致
    needs_review          —— 证据不足、上下文不符或只能做启发式数字匹配

自然语言启发式抽取（claims_from_text）只做兜底：它命中数字后最高只能到
evidence_matched，不能把 claim 标成 verified。
"""

_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_PERCENT = re.compile(r"(-?\d[\d,]*(?:\.\d+)?)\s*%")
_CLAIM_SPLIT = re.compile(r"[。！？!?；;\n]+")

_MAX_EXPRESSION_LENGTH = 200
_MAX_AST_NODES = 50
_MAX_ABS_NUMBER = 1e12
_MAX_EXPONENT = 64
_MAX_SERIALIZED_NUMBERS = 500


@dataclass
class Evidence:
    evidence_id: str
    query: str = ""
    result_summary: str = ""
    observed_value: float | None = None
    baseline_value: float | None = None
    row_count: int = 0
    numbers: list[float] = field(default_factory=list)
    step_id: int | None = None
    metric: str | None = None
    time_range: dict[str, Any] | None = None
    dimensions: list[str] = field(default_factory=list)
    filters: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "query": self.query,
            "result_summary": self.result_summary,
            "observed_value": self.observed_value,
            "baseline_value": self.baseline_value,
            "row_count": self.row_count,
            "step_id": self.step_id,
            "metric": self.metric,
            "time_range": self.time_range,
            "dimensions": self.dimensions,
            "filters": self.filters,
            # 保留有限数量的原始数值，便于恢复后重新校验；不是完整结果集。
            "numbers": self.numbers[:_MAX_SERIALIZED_NUMBERS],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Evidence":
        return cls(
            evidence_id=str(data.get("evidence_id") or ""),
            query=str(data.get("query") or ""),
            result_summary=str(data.get("result_summary") or ""),
            observed_value=_optional_float(data.get("observed_value")),
            baseline_value=_optional_float(data.get("baseline_value")),
            row_count=int(data.get("row_count") or 0),
            numbers=[float(n) for n in (data.get("numbers") or []) if _is_number(n)],
            step_id=data.get("step_id"),
            metric=data.get("metric"),
            time_range=data.get("time_range"),
            dimensions=list(data.get("dimensions") or []),
            filters=dict(data.get("filters") or {}),
        )


@dataclass
class Claim:
    claim_id: str
    text: str
    evidence_ids: list[str] = field(default_factory=list)
    metric: str | None = None
    observed_value: float | None = None
    baseline_value: float | None = None
    calculation: str | None = None
    time_range: dict[str, Any] | None = None
    dimensions: list[str] = field(default_factory=list)
    filters: dict[str, Any] = field(default_factory=dict)
    assertion_type: str = "fact"  # fact | recommendation
    verified: bool = False  # 兼容字段，等于 claim_verified
    evidence_matched: bool = False
    calculation_verified: bool | None = None
    claim_verified: bool = False
    status: str = "needs_review"  # verified | needs_review | recommendation_supported
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "claim": self.text,
            "evidence_ids": self.evidence_ids,
            "metric": self.metric,
            "observed_value": self.observed_value,
            "baseline_value": self.baseline_value,
            "calculation": self.calculation,
            "time_range": self.time_range,
            "dimensions": self.dimensions,
            "filters": self.filters,
            "assertion_type": self.assertion_type,
            "verified": self.verified,
            "evidence_matched": self.evidence_matched,
            "calculation_verified": self.calculation_verified,
            "claim_verified": self.claim_verified,
            "status": self.status,
            "reasons": self.reasons,
        }


class EvidenceStore:
    """一次分析任务内的证据集合（内存态，可序列化恢复）。"""

    def __init__(self) -> None:
        self._items: dict[str, Evidence] = {}

    def add(
        self,
        *,
        query: str,
        rows: list[dict[str, Any]] | None = None,
        result_summary: str = "",
        observed_value: float | None = None,
        baseline_value: float | None = None,
        step_id: int | None = None,
        evidence_id: str | None = None,
        metric: str | None = None,
        time_range: dict[str, Any] | None = None,
        dimensions: list[str] | None = None,
        filters: dict[str, Any] | None = None,
    ) -> Evidence:
        eid = evidence_id or f"EV-{len(self._items) + 1:03d}"
        numbers: list[float] = []
        for row in rows or []:
            for value in row.values():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    number = float(value)
                    if math.isfinite(number):
                        numbers.append(number)
        evidence = Evidence(
            evidence_id=eid,
            query=query,
            result_summary=result_summary or (f"返回 {len(rows or [])} 行" if rows else ""),
            observed_value=observed_value,
            baseline_value=baseline_value,
            row_count=len(rows or []),
            numbers=numbers,
            step_id=step_id,
            metric=metric,
            time_range=time_range,
            dimensions=list(dimensions or []),
            filters=dict(filters or {}),
        )
        self._items[eid] = evidence
        return evidence

    def get(self, evidence_id: str) -> Evidence | None:
        return self._items.get(evidence_id)

    def all(self) -> list[Evidence]:
        return list(self._items.values())

    def __len__(self) -> int:
        return len(self._items)

    def to_dict(self) -> dict[str, Any]:
        return {"count": len(self._items), "items": [e.to_dict() for e in self._items.values()]}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "EvidenceStore":
        store = cls()
        for item in (data or {}).get("items") or []:
            evidence = Evidence.from_dict(item)
            if evidence.evidence_id:
                store._items[evidence.evidence_id] = evidence
        return store


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _optional_float(value: Any) -> float | None:
    if _is_number(value):
        return float(value)
    return None


def safe_eval_calculation(expression: str) -> float | None:
    """只允许数值常量的四则运算 / 乘方，并限制复杂度、数值大小与指数。

    拒绝变量、函数调用、属性访问、超长表达式、超大数字与非有限结果。
    """
    text = str(expression).strip()
    if not text or len(text) > _MAX_EXPRESSION_LENGTH:
        return None
    # 括号不产生 AST 节点，但可以构造极深嵌套；单独限制括号数量。
    if text.count("(") > 20 or text.count(")") > 20:
        return None
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        return None
    if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
        return None

    def _check_number(value: float) -> float:
        if not math.isfinite(value) or abs(value) > _MAX_ABS_NUMBER:
            raise ValueError("数值越界")
        return value

    def _ev(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(
            node.value, bool
        ):
            return _check_number(float(node.value))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = _ev(node.operand)
            return _check_number(-value if isinstance(node.op, ast.USub) else value)
        if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
        ):
            left, right = _ev(node.left), _ev(node.right)
            if isinstance(node.op, ast.Add):
                return _check_number(left + right)
            if isinstance(node.op, ast.Sub):
                return _check_number(left - right)
            if isinstance(node.op, ast.Mult):
                return _check_number(left * right)
            if isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("除数为 0")
                return _check_number(left / right)
            if abs(right) > _MAX_EXPONENT or abs(left) > 1e6:
                raise ValueError("乘方超出安全范围")
            return _check_number(left**right)
        raise ValueError("不支持的表达式")

    try:
        return _ev(tree)
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


def _numbers(text: str) -> list[float]:
    out: list[float] = []
    for match in _NUMBER.finditer(text or ""):
        try:
            value = float(match.group(0).replace(",", ""))
            if math.isfinite(value):
                out.append(value)
        except ValueError:
            continue
    return out


def _percent(text: str) -> float | None:
    match = _PERCENT.search(text or "")
    if not match:
        return None
    try:
        value = float(match.group(1).replace(",", ""))
        return value if math.isfinite(value) else None
    except ValueError:
        return None


def _close(a: float, b: float, *, rel_tol: float = 0.01, abs_tol: float = 0.01) -> bool:
    if not (math.isfinite(a) and math.isfinite(b)):
        return False
    return abs(a - b) <= max(abs_tol, rel_tol * max(abs(a), abs(b)))


_NEGATIVE_WORDS = ("下降", "减少", "下滑", "降低", "负增长", "拖累")
_POSITIVE_WORDS = ("增长", "上升", "提升", "增加", "上涨")


def _direction_ok(text: str, actual_pct: float) -> bool:
    """「下降 -12%」在中文里说得通，「下降 +12%」则是结论与证据方向相反。"""
    if any(w in text for w in _NEGATIVE_WORDS) and actual_pct > 0:
        return False
    if any(w in text for w in _POSITIVE_WORDS) and actual_pct < 0:
        return False
    return True


def _matches_evidence(
    value: float, numbers: list[float], *, rel_tol: float = 1e-4, abs_tol: float = 0.01
) -> bool:
    """结论写 41.2% / 0.412 两种口径，都应该能对上证据里的比率。

    容差必须足够紧：证据里同时有 880 和 1000 时，999 不能因为 1% 的相对
    容差被误判为匹配基线。精确数值来自同一次计算，1e-4 足够覆盖浮点误差。
    """
    if not math.isfinite(value):
        return False
    for candidate in (value, value / 100.0, value * 100.0):
        if any(_close(candidate, n, rel_tol=rel_tol, abs_tol=abs_tol) for n in numbers):
            return True
    return False


def _evidence_values(evidence: Evidence) -> list[float]:
    values = list(evidence.numbers)
    if evidence.observed_value is not None:
        values.append(evidence.observed_value)
    if evidence.baseline_value is not None:
        values.append(evidence.baseline_value)
    return values


def _context_matches(claim: Claim, evidence: Evidence, reasons: list[str]) -> bool:
    """校验指标 / 时间范围 / 维度 / 过滤条件是否一致。"""
    ok = True
    if claim.metric and evidence.metric and claim.metric != evidence.metric:
        reasons.append(
            f"证据 {evidence.evidence_id} 的指标 {evidence.metric} 与结论 {claim.metric} 不一致"
        )
        ok = False
    if claim.time_range and evidence.time_range and claim.time_range != evidence.time_range:
        reasons.append(
            f"证据 {evidence.evidence_id} 的时间范围与结论不一致"
        )
        ok = False
    if claim.dimensions and evidence.dimensions and set(claim.dimensions) != set(evidence.dimensions):
        reasons.append(f"证据 {evidence.evidence_id} 的维度与结论不一致")
        ok = False
    if claim.filters and evidence.filters and claim.filters != evidence.filters:
        reasons.append(f"证据 {evidence.evidence_id} 的过滤条件与结论不一致")
        ok = False
    return ok


class EvidenceValidator:
    def __init__(self, store: EvidenceStore | None = None) -> None:
        # 注意：不能用 `store or EvidenceStore()`——EvidenceStore 定义了 __len__，
        # 空集合是 falsy，会把调用方传入的空 store 替换掉，导致后续证据绑定全部失败。
        self.store = store if store is not None else EvidenceStore()
        self._claim_seq = 0

    def new_claim(
        self,
        text: str,
        *,
        evidence_ids: list[str] | None = None,
        metric: str | None = None,
        observed_value: float | None = None,
        baseline_value: float | None = None,
        calculation: str | None = None,
        time_range: dict[str, Any] | None = None,
        dimensions: list[str] | None = None,
        filters: dict[str, Any] | None = None,
        assertion_type: str = "fact",
    ) -> Claim:
        self._claim_seq += 1
        return Claim(
            claim_id=f"CL-{self._claim_seq:03d}",
            text=text,
            evidence_ids=list(evidence_ids or []),
            metric=metric,
            observed_value=observed_value,
            baseline_value=baseline_value,
            calculation=calculation,
            time_range=time_range,
            dimensions=list(dimensions or []),
            filters=dict(filters or {}),
            assertion_type=assertion_type,
        )

    def verify_claim(self, claim: Claim) -> Claim:
        reasons: list[str] = list(claim.reasons)
        claim.evidence_matched = False
        claim.calculation_verified = None
        claim.claim_verified = False
        claim.status = "needs_review"

        if claim.assertion_type == "recommendation":
            # 行动建议不是事实断言：只要求确实绑定了存在的证据，不宣称数值已验证。
            missing_ids = [eid for eid in claim.evidence_ids if self.store.get(eid) is None]
            if not claim.evidence_ids:
                reasons.append("行动建议未绑定数据依据")
            if missing_ids:
                reasons.append(f"引用了不存在的证据：{', '.join(missing_ids)}")
            claim.reasons = reasons
            if not reasons:
                claim.status = "recommendation_supported"
            return claim

        if not claim.evidence_ids:
            reasons.append("结论未绑定任何数据证据")
        missing = [eid for eid in claim.evidence_ids if self.store.get(eid) is None]
        if missing:
            reasons.append(f"引用了不存在的证据：{', '.join(missing)}")

        evidence_objs = [self.store.get(eid) for eid in claim.evidence_ids]
        evidence_objs = [e for e in evidence_objs if e is not None]

        context_ok = True
        for ev in evidence_objs:
            context_ok = _context_matches(claim, ev, reasons) and context_ok

        all_values = [v for ev in evidence_objs for v in _evidence_values(ev)]
        significant = [
            n
            for n in _numbers(claim.text)
            if abs(n) >= 100 or "%" in claim.text or "¥" in claim.text
        ]

        # 1) observed / baseline 与证据逐项比对
        observed_matched = False
        if claim.observed_value is not None:
            observed_matched = _matches_evidence(claim.observed_value, all_values)
            claim.evidence_matched = observed_matched
            if not observed_matched:
                reasons.append("结论观测值未能在绑定证据中找到")
            for ev in evidence_objs:
                if ev.observed_value is not None and not _close(
                    ev.observed_value, claim.observed_value, rel_tol=0.001, abs_tol=0.5
                ):
                    reasons.append(
                        f"证据 {ev.evidence_id} 观测值 {ev.observed_value:g} "
                        f"与结论 {claim.observed_value:g} 不一致"
                    )
                    break
        elif significant and all_values:
            observed_matched = any(_matches_evidence(n, all_values) for n in significant)
            claim.evidence_matched = observed_matched
            if not observed_matched:
                reasons.append("结论中的数值未能在绑定证据中找到")
        elif significant and not all_values:
            reasons.append("绑定证据没有可用于比对的数值")

        if claim.baseline_value is not None:
            if not _matches_evidence(claim.baseline_value, all_values):
                reasons.append("结论基线值未能在绑定证据中找到")
            for ev in evidence_objs:
                if ev.baseline_value is not None and not _close(
                    ev.baseline_value, claim.baseline_value, rel_tol=0.001, abs_tol=0.5
                ):
                    reasons.append(
                        f"证据 {ev.evidence_id} 基线值 {ev.baseline_value:g} "
                        f"与结论 {claim.baseline_value:g} 不一致"
                    )
                    break

        # 2) 计算过程复现（仅当有 observed；可选 baseline）
        if claim.observed_value is not None:
            if claim.baseline_value is not None:
                if claim.baseline_value == 0:
                    reasons.append("基线为 0，无法计算相对变化")
                else:
                    computed = None
                    if claim.calculation:
                        computed = safe_eval_calculation(claim.calculation)
                        if computed is None:
                            reasons.append("计算式无法安全复算")
                    if computed is None and not claim.calculation:
                        computed = (
                            claim.observed_value - claim.baseline_value
                        ) / claim.baseline_value
                    if computed is not None:
                        claimed_pct = _percent(claim.text)
                        if claimed_pct is not None:
                            actual_pct = computed * 100
                            magnitude_ok = _close(
                                abs(actual_pct), abs(claimed_pct), rel_tol=0.01, abs_tol=0.6
                            )
                            if not magnitude_ok or not _direction_ok(claim.text, actual_pct):
                                reasons.append(
                                    f"结论声称 {claimed_pct:g}%，按证据计算为 {actual_pct:.2f}%"
                                )
                            else:
                                claim.calculation_verified = True
                        else:
                            claim.calculation_verified = True
            else:
                # 直接指标值：observable 必须来自证据；无相对变化计算需求。
                claim.calculation_verified = claim.observed_value is not None and observed_matched

        claim.reasons = reasons
        claim.claim_verified = (
            not reasons
            and bool(claim.evidence_ids)
            and claim.evidence_matched
            and context_ok
            and claim.calculation_verified is True
        )
        claim.verified = claim.claim_verified
        claim.status = "verified" if claim.claim_verified else "needs_review"
        return claim

    def verify_claims(self, claims: list[Claim]) -> dict[str, Any]:
        verified = [self.verify_claim(c) for c in claims]
        facts = [c for c in verified if c.assertion_type == "fact"]
        recommendations = [c for c in verified if c.assertion_type == "recommendation"]
        passed_facts = sum(1 for c in facts if c.claim_verified)
        supported_recs = sum(1 for c in recommendations if c.status == "recommendation_supported")
        needs_review = len(facts) - passed_facts
        return {
            "passed": needs_review == 0,
            "total": len(verified),
            "fact_total": len(facts),
            "verified": passed_facts,
            "unverified": needs_review,
            "recommendation_total": len(recommendations),
            "recommendation_supported": supported_recs,
            "verified_rate": round(passed_facts / len(facts), 4) if facts else 1.0,
            "claims": [c.to_dict() for c in verified],
        }

    def claims_from_text(
        self,
        text: str,
        *,
        metric: str | None = None,
        evidence_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """从自然语言回答中抽取「带数字的结论句」，再逐条对照证据。

        这是启发式兜底：LLM 没有按结构化格式提交 claims 时使用。它只回答
        「这句话里的数字有没有出现在真实结果里」，无法验证指标口径、时间范围
        和计算关系，因此即使 evidence_matched=True 也一律标记 needs_review。
        """
        all_ids = evidence_ids or [e.evidence_id for e in self.store.all()]
        claims: list[Claim] = []
        for sentence in _CLAIM_SPLIT.split(text or ""):
            sentence = sentence.strip()
            if not sentence:
                continue
            nums = _numbers(sentence)
            significant = [
                n
                for n in nums
                if abs(n) >= 100 or "." in sentence or "%" in sentence or "¥" in sentence
            ]
            if not significant:
                continue
            matched: list[str] = []
            ambiguous: list[str] = []
            for ev in self.store.all():
                if metric and ev.metric and ev.metric != metric:
                    continue
                if any(_close(n, v) for n in significant for v in _evidence_values(ev)):
                    matched.append(ev.evidence_id)
            if len(matched) > 1:
                ambiguous = list(matched)
            claim = self.new_claim(
                sentence,
                evidence_ids=matched or all_ids,
                metric=metric,
            )
            claim.evidence_matched = bool(matched)
            claim.calculation_verified = False
            claim.claim_verified = False
            claim.status = "needs_review"
            if not matched:
                claim.reasons.append("结论中的数值未能在本次查询结果中找到")
            else:
                claim.reasons.append(
                    "启发式数字匹配：未验证指标口径、时间范围与计算关系，需人工复核"
                )
                if ambiguous:
                    claim.reasons.append(
                        f"多个证据均含相同数值，无法唯一绑定：{', '.join(ambiguous)}"
                    )
            claims.append(claim)
        total = len(claims)
        matched_count = sum(1 for c in claims if c.evidence_matched)
        return {
            # passed 表示「claim 已验证」，不是「数字碰巧命中」；启发式永远不通过。
            "passed": total == 0,
            "method": "heuristic_text_match",
            "total": total,
            "verified": 0,
            "unverified": total,
            "evidence_matched": matched_count,
            "evidence_match_rate": round(matched_count / total, 4) if total else 0.0,
            "verified_rate": 0.0 if total else 1.0,
            "note": "启发式抽取无法验证结论正确性；verified 恒为 0，请以 claim_verified 为准。",
            "claims": [c.to_dict() for c in claims],
        }


def validate_report_evidence(
    claims: list[Claim], store: EvidenceStore
) -> dict[str, Any]:
    return EvidenceValidator(store).verify_claims(claims)
