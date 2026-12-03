from __future__ import annotations

from pathlib import Path

import pytest

from backend.services import data_loader


def test_path_traversal_and_absolute_paths_are_rejected() -> None:
    for name in ("../secrets.csv", "/etc/passwd.csv", "C:\\secret.csv", "a/b.csv"):
        with pytest.raises(ValueError):
            data_loader.read_csv(name)


def test_non_csv_and_missing_file_are_rejected() -> None:
    with pytest.raises(ValueError):
        data_loader.read_csv("notes.txt")
    with pytest.raises(FileNotFoundError):
        data_loader.read_csv("does_not_exist.csv")


def test_invalid_numeric_and_missing_values_are_reported(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path.resolve())
    (tmp_path / "sample.csv").write_text(
        "id,revenue,label\n1,10,a\n2,not-a-number,b\n3,NaN,c\n4,,d\n",
        encoding="utf-8",
    )
    rows, diag = data_loader.read_csv_with_diagnostics("sample.csv")
    assert diag.row_count == 4
    assert diag.invalid_numeric == 2  # not-a-number + NaN
    assert diag.null_cells == 1  # 空 revenue
    assert rows[1]["revenue"] is None
    assert rows[2]["revenue"] is None
    assert rows[3]["revenue"] is None


def test_required_fields_and_duplicate_keys(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path.resolve())
    (tmp_path / "products.csv").write_text(
        "product_id,product_name,cost_price,sale_price\n"
        "P1,商品一,10,20\n"
        "P1,商品一重复,10,20\n",
        encoding="utf-8",
    )
    rows, diag = data_loader.read_csv_with_diagnostics("products.csv")
    assert len(rows) == 2
    assert diag.duplicate_keys == 1
    assert any("重复" in e for e in diag.errors)
    with pytest.raises(ValueError):
        data_loader.read_csv("products.csv")

    (tmp_path / "orders.csv").write_text(
        "order_id,product_id\nO1,P1\n", encoding="utf-8"
    )
    with pytest.raises(ValueError):
        data_loader.read_csv("orders.csv")


def test_invalid_encoding_raises_clear_error(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(data_loader, "DATA_DIR", tmp_path.resolve())
    (tmp_path / "bad.csv").write_bytes(b"name\n\xff\xfe\n")
    with pytest.raises(ValueError, match="UTF-8"):
        data_loader.read_csv("bad.csv")
