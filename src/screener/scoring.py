from __future__ import annotations

import numpy as np
import pandas as pd


METRIC_WEIGHTS = {
    "return_on_equity_pct": 15,
    "roce_percentage": 10,
    "net_profit_margin_pct": 10,
    "fcf_cagr_5yr": 15,
    "cfo_pat_quality_5yr": 10,
    "fcf_positive_consistency": 5,
    "revenue_cagr_5yr": 10,
    "pat_cagr_5yr": 10,
    "debt_to_equity": 10,
    "interest_coverage": 5,
}

LOWER_IS_BETTER = {"debt_to_equity"}


def _percentile_scores(
    values: pd.Series,
    lower_is_better: bool = False,
) -> pd.Series:
    """P10/P90 winsorisation followed by percentile ranking."""
    numeric = pd.to_numeric(values, errors="coerce").replace(
        [np.inf, -np.inf], np.nan
    )

    result = pd.Series(np.nan, index=values.index, dtype=float)
    valid = numeric.dropna()

    if len(valid) < 2:
        return result

    lower = valid.quantile(0.10)
    upper = valid.quantile(0.90)

    clipped = valid.clip(lower=lower, upper=upper)

    scores = clipped.rank(method="average", pct=True) * 100

    if lower_is_better:
        scores = 100 - scores

    result.loc[scores.index] = scores
    return result


def calculate_composite_quality_score(
    df: pd.DataFrame,
    minimum_coverage: float = 80.0,
    minimum_sector_size: int = 5,
) -> pd.DataFrame:
    """
    Calculate Day 17 composite quality score.

    Weights:
      ROE 15, ROCE 10, NPM 10,
      FCF CAGR 15, CFO/PAT 10, positive FCF 5,
      Revenue CAGR 10, PAT CAGR 10,
      D/E 10, ICR 5.

    Scores use sector-relative percentile ranks where
    sector sample size is sufficient, otherwise global ranks.

    Available weights are rescaled. Scores below the minimum
    metric coverage remain NaN.
    """
    if not 0 <= minimum_coverage <= 100:
        raise ValueError(
            "minimum_coverage must be between 0 and 100"
        )

    if minimum_sector_size < 2:
        raise ValueError("minimum_sector_size must be at least 2")

    data = df.copy()
    total_weight = sum(METRIC_WEIGHTS.values())

    sector_col = next(
        (c for c in ["broad_sector", "sector"] if c in data.columns),
        None,
    )

    score_columns = []

    for metric, weight in METRIC_WEIGHTS.items():
        score_column = f"{metric}_percentile"

        if metric not in data.columns:
            data[metric] = np.nan

        data[metric] = pd.to_numeric(
            data[metric], errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)

        values = data[metric]

        global_scores = _percentile_scores(
            values,
            lower_is_better=metric in LOWER_IS_BETTER,
        )

        if sector_col:
            sector_scores = pd.Series(
                np.nan, index=data.index, dtype=float
            )

            for _, indices in data.groupby(
                sector_col, dropna=True
            ).groups.items():
                sector_values = values.loc[indices].dropna()

                if len(sector_values) >= minimum_sector_size:
                    sector_scores.loc[sector_values.index] = (
                        _percentile_scores(
                            sector_values,
                            lower_is_better=metric in LOWER_IS_BETTER,
                        )
                    )

            data[score_column] = sector_scores.fillna(global_scores)
        else:
            data[score_column] = global_scores

        score_columns.append((score_column, weight))

    weighted_score = pd.Series(0.0, index=data.index)
    available_weight = pd.Series(0.0, index=data.index)

    for score_column, weight in score_columns:
        valid = data[score_column].notna()

        weighted_score.loc[valid] += (
            data.loc[valid, score_column] * weight
        )
        available_weight.loc[valid] += weight

    data["score_coverage_pct"] = (
        available_weight / total_weight * 100
    )

    data["composite_quality_score"] = np.nan

    eligible = data["score_coverage_pct"] >= minimum_coverage

    data.loc[eligible, "composite_quality_score"] = (
        weighted_score.loc[eligible]
        / available_weight.loc[eligible]
    )

    data["composite_quality_score"] = (
        data["composite_quality_score"].round(2)
    )

    return data
