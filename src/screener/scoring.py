from __future__ import annotations

import numpy as np
import pandas as pd


# Metric weights total 100.
METRIC_WEIGHTS = {
    "return_on_equity_pct": 20,
    "roce_percentage": 15,
    "net_profit_margin_pct": 15,
    "revenue_cagr_5yr": 15,
    "pat_cagr_5yr": 10,
    "fcf_margin_pct": 10,
    "debt_to_equity": 10,
    "interest_coverage": 5,
}

LOWER_IS_BETTER = {
    "debt_to_equity",
}

COLUMN_ALIASES = {
    "return_on_equity_pct": [
        "return_on_equity_pct",
        "roe",
        "roe_pct",
    ],
    "roce_percentage": [
        "roce_percentage",
        "roce",
        "roce_pct",
    ],
    "net_profit_margin_pct": [
        "net_profit_margin_pct",
        "net_profit_margin",
        "npm",
    ],
    "revenue_cagr_5yr": [
        "revenue_cagr_5yr",
        "revenue_cagr",
    ],
    "pat_cagr_5yr": [
        "pat_cagr_5yr",
        "pat_cagr",
    ],
    "debt_to_equity": [
        "debt_to_equity",
        "de_ratio",
    ],
    "interest_coverage": [
        "interest_coverage",
        "interest_coverage_ratio",
        "icr",
    ],
}


def _find_column(df: pd.DataFrame, candidates: list[str]):
    for column in candidates:
        if column in df.columns:
            return column
    return None


def _prepare_scoring_data(df: pd.DataFrame) -> pd.DataFrame:
    data = df.copy()

    # Derive FCF margin when the required inputs are available.
    if "fcf_margin_pct" not in data.columns:
        fcf_col = _find_column(
            data,
            ["free_cash_flow_cr", "fcf_cr", "free_cash_flow"]
        )
        sales_col = _find_column(
            data,
            ["sales", "revenue", "sales_cr"]
        )

        if fcf_col and sales_col:
            sales = pd.to_numeric(data[sales_col], errors="coerce")
            fcf = pd.to_numeric(data[fcf_col], errors="coerce")

            data["fcf_margin_pct"] = np.where(
                sales > 0,
                fcf / sales * 100,
                np.nan
            )

    for metric, aliases in COLUMN_ALIASES.items():
        source = _find_column(data, aliases)

        if source and source != metric:
            data[metric] = data[source]

        if metric in data.columns:
            data[metric] = pd.to_numeric(
                data[metric],
                errors="coerce"
            )

    for metric in METRIC_WEIGHTS:
        if metric in data.columns:
            data[metric] = pd.to_numeric(
                data[metric],
                errors="coerce"
            ).replace([np.inf, -np.inf], np.nan)

    return data


def _percentile_scores(
    values: pd.Series,
    lower_is_better: bool = False
) -> pd.Series:
    """
    Winsorise values at the 5th/95th percentiles and
    convert them into percentile scores from 0 to 100.
    """
    values = values.astype(float)

    if values.notna().sum() < 2:
        return pd.Series(np.nan, index=values.index)

    lower = values.quantile(0.05)
    upper = values.quantile(0.95)

    clipped = values.clip(lower=lower, upper=upper)

    scores = clipped.rank(
        method="average",
        pct=True
    ) * 100

    if lower_is_better:
        scores = 100 - scores

    return scores


def calculate_composite_quality_score(
    df: pd.DataFrame,
    minimum_coverage: float = 80.0,
    minimum_sector_size: int = 5,
) -> pd.DataFrame:
    """
    Calculate a 0-100 composite quality score.

    Uses sector-relative percentile scores when a sector
    has at least minimum_sector_size companies. Otherwise,
    uses the full eligible universe for that metric.

    Missing metric values are not treated as zero.
    Available metric weights are rescaled proportionally.
    Companies with less than minimum_coverage receive
    a NULL composite score.
    """
    if not 0 <= minimum_coverage <= 100:
        raise ValueError("minimum_coverage must be between 0 and 100")

    data = _prepare_scoring_data(df)

    total_weight = sum(METRIC_WEIGHTS.values())

    score_columns = []

    for metric, weight in METRIC_WEIGHTS.items():
        score_column = f"{metric}_percentile"

        if metric not in data.columns:
            data[score_column] = np.nan
            score_columns.append((score_column, weight))
            continue

        values = data[metric]

        # Sector-relative scoring, with global fallback.
        sector_col = _find_column(
            data,
            ["broad_sector", "sector"]
        )

        if sector_col:
            sector_sizes = data.groupby(
                sector_col,
                dropna=False
            )[metric].transform("count")

            sector_scores = pd.Series(
                np.nan,
                index=data.index,
                dtype=float
            )

            eligible = (
                data[sector_col].notna()
                & (sector_sizes >= minimum_sector_size)
            )

            if eligible.any():
                sector_scores.loc[eligible] = (
                    data.loc[eligible]
                    .groupby(sector_col)[metric]
                    .transform(
                        lambda x: _percentile_scores(
                            x,
                            metric in LOWER_IS_BETTER
                        )
                    )
                )

            global_scores = _percentile_scores(
                values,
                metric in LOWER_IS_BETTER
            )

            data[score_column] = sector_scores.fillna(
                global_scores
            )

        else:
            data[score_column] = _percentile_scores(
                values,
                metric in LOWER_IS_BETTER
            )

        score_columns.append((score_column, weight))

    # Calculate available weight coverage for every company.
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

    data["composite_quality_score"] = np.where(
        data["score_coverage_pct"] >= minimum_coverage,
        weighted_score / available_weight,
        np.nan
    )

    data["composite_quality_score"] = (
        data["composite_quality_score"].round(2)
    )

    return data
