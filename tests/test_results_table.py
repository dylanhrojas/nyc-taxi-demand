import pandas as pd
import pytest

from src.models.results_table import build_metric_table, improvement_vs, to_markdown


def _make_results() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "model": ["lightgbm"] * 3 + ["seasonal_naive"] * 3,
            "test_month": ["overall", "2025-10", "2025-09"] * 2,
            "mae": [45.0, 60.0, 50.0, 90.0, 80.0, 100.0],
            "wape": [0.45, 0.60, 0.50, 0.90, 0.80, 1.00],
        }
    )


def test_build_metric_table_orders_rows_and_columns():
    results = _make_results()
    table = build_metric_table(results, "mae")

    assert table.index.tolist() == ["seasonal_naive", "lightgbm"]
    assert table.columns.tolist() == ["2025-09", "2025-10", "overall"]
    assert table.loc["lightgbm", "2025-09"] == 50
    assert table.loc["seasonal_naive", "overall"] == 90


def test_build_metric_table_rejects_duplicates():
    results = _make_results()
    duplicated = pd.concat([results, results.iloc[[0]]], ignore_index=True)

    with pytest.raises(ValueError):
        build_metric_table(duplicated, "mae")


def test_improvement_vs_computes_percentage():
    table = build_metric_table(_make_results(), "mae")
    result = improvement_vs(table, "lightgbm", "seasonal_naive")

    assert result.tolist() == pytest.approx([50.0, 25.0, 50.0])
    assert result.name == "lightgbm vs seasonal_naive"


def test_improvement_vs_rejects_unknown_model():
    table = build_metric_table(_make_results(), "mae")

    with pytest.raises(ValueError, match="unknown"):
        improvement_vs(table, "unknown", "seasonal_naive")

    with pytest.raises(ValueError, match="unknown"):
        improvement_vs(table, "lightgbm", "unknown")


def test_to_markdown_has_header_separator_and_rows():
    table = build_metric_table(_make_results(), "mae")
    text = to_markdown(table, "{:.2f}")
    lines = text.split("\n")

    assert len(lines) == 4
    assert lines[0] == "| model | 2025-09 | 2025-10 | overall |"
    assert lines[1] == "|---|---|---|---|"
    assert lines[2] == "| seasonal_naive | 100.00 | 80.00 | 90.00 |"
    assert lines[3] == "| lightgbm | 50.00 | 60.00 | 45.00 |"


def test_to_markdown_writes_missing_values_as_dash():
    table = build_metric_table(_make_results(), "mae")
    table.loc["lightgbm", "2025-10"] = float("nan")
    text = to_markdown(table, "{:.2f}")
    lines = text.split("\n")

    assert lines[3] == "| lightgbm | 50.00 | - | 45.00 |"
    assert "nan" not in text
