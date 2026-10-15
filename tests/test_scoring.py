from __future__ import annotations

from evaluation.scoring import check_case, expected_text_entities, norm_cell, rows_contain


# ---- 单元格归一 ----

def test_norm_cell_numeric_equivalence() -> None:
    assert norm_cell(332800) == norm_cell(332800.0) == "332800.00"
    assert norm_cell(" 酒店 ") == "酒店"


# ---- 结果集包含比对 ----

def test_rows_contain_ignores_column_names_and_order() -> None:
    expected = [{"category": "酒店"}]
    actual = [
        {"cat_name": "酒店", "total_gmv": 332800.0},
        {"cat_name": "餐饮", "total_gmv": 120000.0},
    ]
    assert rows_contain(expected, actual)


def test_rows_contain_numeric_normalization() -> None:
    expected = [{"total": 100}]
    actual = [{"sum_gmv": 100.0}]
    assert rows_contain(expected, actual)


def test_rows_contain_fails_on_missing_value() -> None:
    expected = [{"category": "酒店"}]
    actual = [{"category": "餐饮"}]
    assert not rows_contain(expected, actual)


def test_rows_contain_one_to_one_matching() -> None:
    # 期望两行相同值，实际只有一行——不能重复匹配同一行
    expected = [{"c": "酒店"}, {"c": "酒店"}]
    actual = [{"c": "酒店"}]
    assert not rows_contain(expected, actual)


# ---- 回答实体提取与整体判分 ----

def test_expected_text_entities_only_strings() -> None:
    assert expected_text_entities([{"city": "上海", "total": 99.0}]) == ["上海"]
    assert expected_text_entities([{"total": 99.0}]) == []


def test_check_case_pass_and_fail() -> None:
    case = {"id": "x", "question": "q", "answer_contains": []}
    expected = [{"category": "酒店"}]
    ok = {"rows": [{"category": "酒店", "total_gmv": 1.0}], "answer": "GMV 最高的是酒店"}
    assert check_case(case, ok, expected) == []

    wrong_rows = {"rows": [{"category": "餐饮"}], "answer": "最高的是酒店"}
    assert any("结果集比对" in f for f in check_case(case, wrong_rows, expected))

    wrong_answer = {"rows": [{"category": "酒店"}], "answer": "最高的是餐饮"}
    assert any("answer 缺少" in f for f in check_case(case, wrong_answer, expected))
