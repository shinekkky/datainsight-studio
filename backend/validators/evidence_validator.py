from __future__ import annotations

import ast
import hashlib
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
# 日期、版本号不是业务事实数字，启发式抽取前先移除（5.8）。
_DATE_LIKE = re.compile(
    r"\d{4}\s*[-/年]\s*\d{1,2}\s*[-/月]\s*\d{1,2}\s*日?"
    r"|\d{1,2}\s*月\s*\d{1,2}\s*日"
    r"|\d{4}\s*年"
    r"|v?\d+(?:\.\d+){2,}"
)

_MAX_EXPRESSION_LENGTH = 200
_MAX_AST_NODES = 50
_MAX_ABS_NUMBER = 1e12
_MAX_EXPONENT = 64
_MAX_SERIALIZED_NUMBERS = 500


@dataclass
class Evidence:
    evidence_id: str
    query: str = ""
    query_hash: str = ""
    result_summary: str = ""
    observed_value: float | None = None
    baseline_value: float | None = None
    row_count: int = 0
    numbers: list[float] = field(default_factory=list)
    # 字段名 → 数值，保留数值的字段语义（5.1）。
    field_values: dict[str, float] = field(default_factory=dict)
    step_id: int | None = None
    metric: str | None = None
    time_range: dict[str, Any] | None = None
    dimensions: list[str] = field(default_factory=list)
    filters: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "query": self.query,
            "query_hash": self.query_hash,
            "result_summary": self.result_summary,
            "observed_value": self.observed_value,
            "baseline_value": self.baseline_value,
            "row_count": self.row_count,
            "step_id": self.step_id,
            "metric": self.metric,
            "time_range": self.time_range,
            "dimensions": self.dimensions,
            "filters": self.filters,
            # 保留字段→数值映射，验证时可以按字段精确匹配而不是全局数字搜索。
            "field_values": dict(list(self.field_values.items())[:_MAX_SERIALIZED_NUMBERS]),
            # numbers 保留作为兼容；不是强验证依据。
            "numbers": self.numbers[:_MAX_SERIALIZED_NUMBERS],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Evidence":
        raw_field_values = data.get("field_values") or {}
        field_values = {
            str(k): float(v) for k, v in raw_field_values.items() if _is_number(v)
        }
        return cls(
            evidence_id=str(data.get("evidence_id") or ""),
            query=str(data.get("query") or ""),
            query_hash=str(data.get("query_hash") or ""),
            result_summary=str(data.get("result_summary") or ""),
            observed_value=_optional_float(data.get("observed_value")),
            baseline_value=_optional_float(data.get("baseline_value")),
            row_count=int(data.get("row_count") or 0),
            numbers=[float(n) for n in (data.get("numbers") or []) if _is_number(n)],
            field_values=field_values,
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
    # 定义性数字（如「前 20% 商家」的 20），允许出现在文本中但不参与证据匹配。
    allowed_text_numbers: list[float] = field(default_factory=list)
    verified: bool = False  # 兼容字段，等于 claim_verified
    evidence_linked: bool = False  # 绑定证据是否真实存在（不等同于建议被证明）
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
            "allowed_text_numbers": self.allowed_text_numbers,
            "verified": self.verified,
            "evidence_linked": self.evidence_linked,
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
        # 保留字段→数值的映射，而不是把所有数字压平成一个列表。
        # numbers 仍保留作为兼容（向后序列化），但强验证使用 field_values。
        numbers: list[float] = []
        field_values: dict[str, float] = {}
        for row in rows or []:
            for key, value in row.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    number = float(value)
                    if math.isfinite(number):
                        numbers.append(number)
                        # 记录字段名→数值，用于精确匹配而非全局数字搜索。
                        field_values[str(key)] = number
        evidence = Evidence(
            evidence_id=eid,
            query=query,
            query_hash=hashlib.sha256((query or "").encode("utf-8")).hexdigest()[:16],
            result_summary=result_summary or (f"返回 {len(rows or [])} 行" if rows else ""),
            observed_value=observed_value,
            baseline_value=baseline_value,
            row_count=len(rows or []),
            numbers=numbers,
            field_values=field_values,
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
    """检查数值是否出现在证据的数值集合中。

    单位转换严格化（5.5）：只尝试原始值和百分数/小数互换（×100 / ÷100），
    不再对任意数值做宽泛匹配。比率指标内部用 0-1，展示用 0-100，
    两种口径都应能匹配，但货币、人数等不做单位转换。
    """
    if not math.isfinite(value):
        return False
    for candidate in (value, value / 100.0, value * 100.0):
        if any(_close(candidate, n, rel_tol=rel_tol, abs_tol=abs_tol) for n in numbers):
            return True
    return False


def _matches_evidence_fields(
    value: float, field_values: dict[str, float], metric: str | None
) -> bool:
    """按字段名精确匹配数值，避免不同字段的相同数字误匹配（5.1）。

    如果指标有已知的字段名（如 gmv 对应 gmv/total_amount），只在这些字段中匹配。
    没有已知字段名时退回到所有字段值。
    """
    if not math.isfinite(value) or not field_values:
        return False
    # 指标→候选字段名映射
    metric_fields: dict[str, tuple[str, ...]] = {
        "gmv": ("gmv", "total_amount", "pay_amount", "amount", "current", "change"),
        "orders": ("orders", "order_id", "order_count"),
        "clicks": ("clicks",),
        "impressions": ("impressions",),
        "ctr": ("ctr", "rate"),
        "aov": ("aov",),
        "arpu": ("arpu",),
        "ab_lift": ("lift_relative", "relative", "lift"),
        "revenue": ("revenue", "pay_amount", "total_amount"),
    }
    candidates = metric_fields.get(metric or "", None)
    # 只有比率类指标才允许百分数/小数互换（5.5）。
    # 货币、人数等指标不做 ×100/÷100，避免不同单位误匹配。
    ratio_metrics = {"ctr", "order_cvr", "repurchase_rate", "retention", "ab_lift"}
    allow_percent_conversion = (metric or "") in ratio_metrics
    if candidates:
        for field in candidates:
            fv = field_values.get(field)
            if fv is not None and _close(value, fv, rel_tol=1e-4, abs_tol=0.01):
                return True
        if allow_percent_conversion:
            for field in candidates:
                fv = field_values.get(field)
                if fv is not None:
                    if _close(value, fv / 100.0, rel_tol=1e-4, abs_tol=0.01) or _close(
                        value, fv * 100.0, rel_tol=1e-4, abs_tol=0.01
                    ):
                        return True
        return False
    # 无已知字段名：检查所有字段值
    for fv in field_values.values():
        if _close(value, fv, rel_tol=1e-4, abs_tol=0.01):
            return True
    return False


def _unexplained_text_numbers(
    text: str,
    *,
    observed: float,
    baseline: float | None,
    computed_pct: float | None,
    evidence_numbers: list[float],
) -> list[float]:
    """找出文本中无法由 observed/baseline/证据/系统计算解释的显著数字。

    这不是完整语义解析，而是防止「observed=880、文本写 999」被误判为 verified。
    日期/版本号先移除；比率允许百分数/小数互换。
    """
    numeric_text = _DATE_LIKE.sub(" ", text or "")
    # 逐 token 判断显著性：金额/大数/带小数/百分数/货币；避免 case id "-01"
    # 因为同一句里出现小数就被当成业务数值。
    numbers: list[float] = []
    for match in _NUMBER.finditer(numeric_text):
        raw = match.group(0)
        try:
            value = float(raw.replace(",", ""))
        except ValueError:
            continue
        if not math.isfinite(value):
            continue
        tail = numeric_text[match.end(): match.end() + 2]
        head = numeric_text[max(0, match.start() - 1): match.start()]
        if abs(value) >= 100 or "." in raw or "%" in tail or "¥" in head:
            numbers.append(value)
    allowed = list(evidence_numbers)
    allowed.append(observed)
    if baseline is not None:
        allowed.append(baseline)
        allowed.append(observed - baseline)
        allowed.append(abs(observed - baseline))
    if computed_pct is not None:
        allowed.append(computed_pct)
        allowed.append(abs(computed_pct))
    unexplained: list[float] = []
    for number in numbers:
        if any(_close(number, v, rel_tol=1e-3, abs_tol=0.5) for v in allowed):
            continue
        # 比率类百分数/小数互换
        if any(
            _close(number, v / 100.0, rel_tol=1e-3, abs_tol=0.5)
            or _close(number, v * 100.0, rel_tol=1e-3, abs_tol=0.5)
            for v in allowed
        ):
            continue
        unexplained.append(number)
    return unexplained


def _evidence_values(evidence: Evidence) -> list[float]:
    values = list(evidence.numbers)
    if evidence.observed_value is not None:
        values.append(evidence.observed_value)
    if evidence.baseline_value is not None:
        values.append(evidence.baseline_value)
    return values


def _context_matches(claim: Claim, evidence: Evidence, reasons: list[str]) -> bool:
    """校验指标 / 时间范围 / 维度 / 过滤条件是否一致。

    严格策略：claim 声明了上下文而 evidence 没有对应信息时，不能判定为已验证。
    双方都有值时必须一致；一方有值另一方为空则标记信息不足。
    """
    ok = True
    # 指标：claim 和 evidence 都应该有值。如果 claim 声明了指标但 evidence 没有，不通过。
    if claim.metric and not evidence.metric:
        reasons.append(
            f"证据 {evidence.evidence_id} 缺少指标标记，无法校验结论指标 {claim.metric}"
        )
        ok = False
    elif claim.metric and evidence.metric and claim.metric != evidence.metric:
        reasons.append(
            f"证据 {evidence.evidence_id} 的指标 {evidence.metric} 与结论 {claim.metric} 不一致"
        )
        ok = False
    # 时间范围：claim 声明了就必须匹配
    if claim.time_range and not evidence.time_range:
        reasons.append(f"证据 {evidence.evidence_id} 缺少时间范围，无法校验")
        ok = False
    elif claim.time_range and evidence.time_range and claim.time_range != evidence.time_range:
        reasons.append(f"证据 {evidence.evidence_id} 的时间范围与结论不一致")
        ok = False
    # 维度
    if claim.dimensions and not evidence.dimensions:
        reasons.append(f"证据 {evidence.evidence_id} 缺少维度信息，无法校验")
        ok = False
    elif claim.dimensions and evidence.dimensions and set(claim.dimensions) != set(evidence.dimensions):
        reasons.append(f"证据 {evidence.evidence_id} 的维度与结论不一致")
        ok = False
    # 过滤条件
    if claim.filters and not evidence.filters:
        reasons.append(f"证据 {evidence.evidence_id} 缺少过滤条件，无法校验")
        ok = False
    elif claim.filters and evidence.filters and claim.filters != evidence.filters:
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
        allowed_text_numbers: list[float] | None = None,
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
            allowed_text_numbers=list(allowed_text_numbers or []),
        )

    def verify_claim(self, claim: Claim) -> Claim:
        # 每次验证都重新计算，不沿用旧 reasons（5.6）。
        # 人工备注如需保留应存在单独字段，不与自动校验结果混在一起。
        reasons: list[str] = []
        claim.evidence_matched = False
        claim.evidence_linked = False
        claim.calculation_verified = None
        claim.claim_verified = False
        claim.status = "needs_review"

        if claim.assertion_type == "recommendation":
            # 行动建议不是事实断言：只要求确实绑定了存在的证据。
            # 但「有证据关联」不等于「证据证明了建议方向」——语义区分见
            # evidence_matched / claim_verified / recommendation_supported。
            missing_ids = [eid for eid in claim.evidence_ids if self.store.get(eid) is None]
            if not claim.evidence_ids:
                reasons.append("行动建议未绑定数据依据")
            if missing_ids:
                reasons.append(f"引用了不存在的证据：{', '.join(missing_ids)}")
            claim.evidence_linked = bool(claim.evidence_ids) and not missing_ids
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
        claim.evidence_linked = bool(claim.evidence_ids) and not missing

        # 上下文校验（5.2）：claim 声明上下文时，evidence 必须有对应信息。
        context_ok = True
        for ev in evidence_objs:
            context_ok = _context_matches(claim, ev, reasons) and context_ok

        # observed 和 baseline 必须来自同一条有效证据（5.4）。
        # 不再把所有证据的数字混在一起匹配——按字段精确比对。
        # 先找到包含 observed_value 的那条证据。
        matched_evidence: Evidence | None = None
        observed_matched = False

        if claim.observed_value is not None:
            for ev in evidence_objs:
                field_values = ev.field_values
                # observed_value 首先检查证据的 observed_value 字段
                if ev.observed_value is not None and _close(
                    ev.observed_value, claim.observed_value, rel_tol=0.001, abs_tol=0.5
                ):
                    matched_evidence = ev
                    observed_matched = True
                    break
                # 然后检查字段值映射（精确字段匹配）
                if _matches_evidence_fields(claim.observed_value, field_values, claim.metric):
                    matched_evidence = ev
                    observed_matched = True
                    break
            claim.evidence_matched = observed_matched
            if not observed_matched:
                # 退回到旧 numbers 列表（兼容无 field_values 的旧证据）
                all_values = [v for ev in evidence_objs for v in _evidence_values(ev)]
                observed_matched = _matches_evidence(claim.observed_value, all_values)
                claim.evidence_matched = observed_matched
                if not observed_matched:
                    reasons.append("结论观测值未能在绑定证据中找到")
        elif evidence_objs:
            # 无 observed_value 时，检查文本中的数字是否出现在证据中
            significant = [
                n for n in _numbers(claim.text)
                if abs(n) >= 100 or "%" in claim.text or "¥" in claim.text
            ]
            all_values = [v for ev in evidence_objs for v in _evidence_values(ev)]
            if significant and all_values:
                observed_matched = any(_matches_evidence(n, all_values) for n in significant)
                claim.evidence_matched = observed_matched
                if not observed_matched:
                    reasons.append("结论中的数值未能在绑定证据中找到")
            elif significant and not all_values:
                reasons.append("绑定证据没有可用于比对的数值")

        # baseline 也必须来自同一条证据（优先匹配 matched_evidence）
        if claim.baseline_value is not None:
            baseline_matched = False
            if matched_evidence is not None:
                # 先检查同一条证据的 baseline_value
                if matched_evidence.baseline_value is not None and _close(
                    matched_evidence.baseline_value, claim.baseline_value, rel_tol=0.001, abs_tol=0.5
                ):
                    baseline_matched = True
                else:
                    field_values = matched_evidence.field_values
                    if _matches_evidence_fields(claim.baseline_value, field_values, claim.metric):
                        baseline_matched = True
            if not baseline_matched:
                # 不允许从其他证据拼接 baseline
                reasons.append("结论基线值未能在同一证据中找到，不允许跨证据拼接")
                if matched_evidence is None:
                    reasons.append("（无匹配证据可校验基线）")

        # 计算过程复现（5.3）：不是检查表达式安全，而是检查计算结果正确。
        # 系统根据 observed/baseline 和指标类型计算变化，与 claim 文本比对。
        if claim.observed_value is not None:
            if claim.baseline_value is not None:
                if claim.baseline_value == 0:
                    reasons.append("基线为 0，无法计算相对变化")
                elif matched_evidence is None:
                    reasons.append("未找到匹配证据，无法复算")
                else:
                    # 系统计算相对变化，不信任 LLM 提供的 calculation 字符串。
                    # calculation 仍可选提供，但只作为「计算关系说明」，不作为验证依据。
                    computed = (
                        claim.observed_value - claim.baseline_value
                    ) / claim.baseline_value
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
                        # 无百分比文本：只要 observed/baseline 来自同一证据就标记计算已验证
                        claim.calculation_verified = True
            else:
                # 直接指标值：observable 必须来自证据
                claim.calculation_verified = claim.observed_value is not None and observed_matched

        # 如果 claim 提供了 calculation 字符串，检查它是否与系统计算一致（不信任但比对）
        if claim.calculation and claim.calculation_verified is True:
            user_computed = safe_eval_calculation(claim.calculation)
            if user_computed is not None and claim.baseline_value and claim.baseline_value != 0:
                system_computed = (
                    claim.observed_value - claim.baseline_value
                ) / claim.baseline_value
                if not _close(user_computed, system_computed, rel_tol=0.01, abs_tol=0.001):
                    reasons.append("claim 提供的计算式与系统按 observed/baseline 计算的结果不一致")
                    claim.calculation_verified = False

        # 文本中的数字必须能由证据/observed/baseline/系统计算解释。
        # 否则会出现「observed=880，文本写 999」却 verified 的漏洞。
        if claim.observed_value is not None:
            evidence_numbers = [v for ev in evidence_objs for v in _evidence_values(ev)]
            computed_pct = None
            if claim.baseline_value not in (None, 0):
                computed_pct = (
                    (claim.observed_value - claim.baseline_value) / claim.baseline_value
                ) * 100
            unexplained = _unexplained_text_numbers(
                claim.text,
                observed=claim.observed_value,
                baseline=claim.baseline_value,
                computed_pct=computed_pct,
                evidence_numbers=evidence_numbers + list(claim.allowed_text_numbers),
            )
            if unexplained:
                reasons.append(f"结论文本中的数值无法由证据解释：{unexplained[:3]}")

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
            # 去掉日期/版本号后再抽数字，避免把 2026、v1.2.3 当作业务数值。
            numeric_text = _DATE_LIKE.sub(" ", sentence)
            nums = _numbers(numeric_text)
            significant = [
                n
                for n in nums
                if abs(n) >= 100 or "." in numeric_text or "%" in numeric_text or "¥" in numeric_text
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
