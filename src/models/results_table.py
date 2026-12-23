import pandas as pd

MODEL_ORDER = ["seasonal_naive", "last_24h", "lightgbm_default", "lightgbm"]
MONTH_ORDER = ["2025-09", "2025-10", "2025-11", "2025-12", "overall"]


def build_metric_table(results: pd.DataFrame, metric: str) -> pd.DataFrame:
    """Pivot long results into a table with one row per model and one column per month.

    Rows and columns follow `MODEL_ORDER` and `MONTH_ORDER`. Names not in those
    lists are kept at the end, and names missing from `results` are skipped.

    Args:
        results (pd.DataFrame): long table with `model`, `test_month` and the metric.
        metric (str): column to show, for example `"mae"` or `"wape"`.

    Raises:
        ValueError: if `metric` is not a column of `results`.
        ValueError: if a model and month appear more than once.

    Returns:
        pd.DataFrame: table indexed by model, with months (and `overall`) as columns.
    """
    if metric not in results.columns:
        raise ValueError(f"{metric} metric not in `results`")

    wide = results[["model", "test_month", metric]].pivot(
        index="model", columns="test_month", values=metric
    )

    months = [m for m in MONTH_ORDER if m in wide.columns]
    months += [m for m in wide.columns if m not in MONTH_ORDER]

    models = [m for m in MODEL_ORDER if m in wide.index]
    models += [m for m in wide.index if m not in MODEL_ORDER]

    return wide.loc[models, months]


def improvement_vs(table: pd.DataFrame, model: str, reference: str) -> pd.Series:
    """Compute how much a model improves on a reference model, in percent.

    A positive value means `model` has less error than `reference`.

    Args:
        table (pd.DataFrame): table from `build_metric_table`.
        model (str): model to evaluate.
        reference (str): model to compare against, for example `"seasonal_naive"`.

    Raises:
        ValueError: if `model` or `reference` is not in the table.

    Returns:
        pd.Series: improvement by month and overall, named `"<model> vs <reference>"`.
    """
    if model not in table.index:
        raise ValueError(f"{model} not found in `table`")
    elif reference not in table.index:
        raise ValueError(f"{reference} not found in `table`")

    result = (1 - table.loc[model] / table.loc[reference]) * 100
    result.name = f"{model} vs {reference}"

    return result


def to_markdown(table: pd.DataFrame, fmt: str) -> str:
    """Convert a table into Markdown text.

    Args:
        table (pd.DataFrame): table to convert. The index becomes the first column.
        fmt (str): format of each value, for example `"{:.2f}"` or `"{:.1%}"`.

    Returns:
        str: Markdown table with a header row, a separator row and one row per
        index entry. Missing values are written as `-`.
    """
    header = [table.index.name or "model", *map(str, table.columns)]
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join(["---"] * len(header)) + "|",
    ]

    for name, row in table.iterrows():
        cells = ["-" if pd.isna(value) else fmt.format(value) for value in row]
        lines.append("| " + " | ".join([str(name), *cells]) + " |")

    return "\n".join(lines)
