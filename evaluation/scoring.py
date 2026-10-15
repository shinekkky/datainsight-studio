from __future__ import annotations

from typing import Any

"""评测判分：结果集比对（execution accuracy）。

每条 case 配一条「期望 SQL」（ground truth），运行时执行它拿到期望结果集，
再和 agent 实际查到的 rows 比对——不再硬编码期望答案文本，种子数据变了评测依然成立。

比对规则（宽松包含，适配 LLM SQL 形态可变）：
- 列名无关、列序无关：只比单元格的值
- 行序无关：期望结果的每一行，能在实际结果中找到一行「包含它全部单元格值」即算命中
- 数值按两位小数归一（SUM(gmv) 的 332800 与 332800.0 视为相等）

这样「期望 SQL 返回 top-1 行」既能匹配 v1 的全量排序结果（期望行 ⊆ 实际行），
也能匹配 LLM 直接 LIMIT 1 的结果。
"""


def norm_cell(value: Any) -> str:
    """把单元格值归一成可比较的字符串：数值取两位小数，其余 strip 后转 str。"""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return f"{float(value):.2f}"
    return str(value).strip()


def rows_contain(
    expected: list[dict[str, Any]], actual: list[dict[str, Any]]
) -> bool:
    """期望结果的每一行，都能在实际结果中找到一行包含它全部单元格值（一对一匹配）。"""
    used: set[int] = set()
    for erow in expected:
        evals = [norm_cell(v) for v in erow.values()]
        hit = None
        for i, arow in enumerate(actual):
            if i in used:
                continue
            avals = {norm_cell(v) for v in arow.values()}
            if all(ev in avals for ev in evals):
                hit = i
                break
        if hit is None:
            return False
        used.add(hit)
    return True


def expected_text_entities(expected: list[dict[str, Any]]) -> list[str]:
    """从期望结果第一行提取文本单元格（如品类名/城市名），用于校验回答里提到了关键实体。

    数值不参与回答校验——回答里的 ¥332,800.00 等格式多变，交给结果集比对兜底。
    """
    if not expected:
        return []
    return [str(v).strip() for v in expected[0].values() if isinstance(v, str) and str(v).strip()]


def check_case(case: dict[str, Any], result: dict[str, Any], expected_rows: list[dict[str, Any]]) -> list[str]:
    """返回失败原因列表；空列表表示通过。

    1. 结果集比对（主指标）：agent 查到的 rows 必须包含期望结果集
    2. 回答实体校验（辅指标）：期望结果中的文本实体 + case 自带关键词必须出现在回答里
    """
    failures: list[str] = []
    if not expected_rows:
        failures.append("期望 SQL 返回 0 行——case 配置有误")
        return failures

    rows = result.get("rows") or []
    if not rows_contain(expected_rows, rows):
        failures.append("结果集比对未通过：实际 rows 不包含期望结果")

    answer = result.get("answer", "") or ""
    for needle in expected_text_entities(expected_rows) + list(case.get("answer_contains", [])):
        if needle not in answer:
            failures.append(f"answer 缺少「{needle}」")
    return failures
