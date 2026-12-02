"""KPI maths: period rollups, goals and RAG status."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from emi.format import achievement


@dataclass(frozen=True)
class Metric:
    key: str
    label: str
    unit: str
    higher_is_better: bool
    actual: float
    target: float
    status: str
    wow: float | None


def rag(actual: float, target: float, higher_is_better: bool = True) -> str:
    ratio = achievement(actual, target, higher_is_better)
    if ratio >= 0.97:
        return "on_track"
    if ratio >= 0.90:
        return "watch"
    return "off_track"


def scorecard(in_range: pd.DataFrame, history: pd.DataFrame) -> list[Metric]:
    if in_range.empty:
        return []
    metrics = [
        _volume(in_range, history, "new_customers", "new_customers", "new_customers_target", "New customers", "count"),
        _volume(in_range, history, "mqls", "mqls", "mqls_target", "MQLs", "count"),
        _volume(in_range, history, "installs", "installs", "installs_target", "Installs", "count"),
        _rate(
            in_range,
            history,
            key="cpi",
            label="Blended CPI",
            unit="money",
            higher_is_better=False,
            numerator="spend",
            denominator="paid_installs",
            target_col="cpi_target",
        ),
        _rate(
            in_range,
            history,
            key="o2t",
            label="Onboarded → transacting",
            unit="rate",
            higher_is_better=True,
            numerator="transacting",
            denominator="onboarded",
            target_col="o2t_target",
        ),
        _rate(
            in_range,
            history,
            key="d7",
            label="D7 retention",
            unit="rate",
            higher_is_better=True,
            numerator="d7_retained",
            denominator="installs",
            target_col="d7_target",
        ),
        _rate(
            in_range,
            history,
            key="email_ctr",
            label="Email CTR",
            unit="rate",
            higher_is_better=True,
            numerator="clicks",
            denominator="sends",
            target_col="email_ctr_target",
        ),
        _rate(
            in_range,
            history,
            key="sentiment",
            label="Net sentiment",
            unit="index",
            higher_is_better=True,
            numerator=None,
            denominator="mentions",
            target_col="sentiment_target",
            sentiment=True,
        ),
    ]
    if in_range["brand"].nunique() == 1:
        metrics.insert(
            7,
            _rate(
                in_range,
                history,
                key="sov",
                label="Share of voice",
                unit="share",
                higher_is_better=True,
                numerator="sov_weighted",
                denominator="mentions",
                target_col="sov_target",
                weighted_value="sov",
            ),
        )
    return [metric for metric in metrics if metric is not None]


def _volume(in_range, history, key, actual_col, target_col, label, unit) -> Metric:
    # target_col and actual_col are named explicitly; key is the public id.
    actual = float(in_range[actual_col].sum())
    target = float(in_range[target_col].sum())
    return Metric(
        key=key,
        label=label,
        unit=unit,
        higher_is_better=True,
        actual=actual,
        target=target,
        status=rag(actual, target, True),
        wow=_wow_volume(history, in_range, actual_col),
    )


def _rate(
    in_range,
    history,
    *,
    key,
    label,
    unit,
    higher_is_better,
    numerator,
    denominator,
    target_col,
    sentiment=False,
    weighted_value=None,
) -> Metric | None:
    actual = _period_rate(in_range, numerator, denominator, sentiment, weighted_value)
    target = _weighted_mean(in_range, target_col, denominator if not sentiment else "mentions")
    if actual is None or target is None:
        return None
    return Metric(
        key=key,
        label=label,
        unit=unit,
        higher_is_better=higher_is_better,
        actual=actual,
        target=target,
        status=rag(actual, target, higher_is_better),
        wow=_wow_rate(history, in_range, numerator, denominator, sentiment, weighted_value),
    )


def _period_rate(frame, numerator, denominator, sentiment, weighted_value) -> float | None:
    if frame.empty or frame[denominator].sum() == 0:
        return None
    if sentiment:
        return float((frame["positive"].sum() - frame["negative"].sum()) / frame["mentions"].sum() * 100)
    if weighted_value:
        weight = frame[denominator].sum()
        return float((frame[weighted_value] * frame[denominator]).sum() / weight)
    return float(frame[numerator].sum() / frame[denominator].sum())


def _weighted_mean(frame, column, weight) -> float | None:
    if frame.empty:
        return None
    total = frame[weight].sum()
    if total == 0:
        return float(frame[column].mean())
    return float((frame[column] * frame[weight]).sum() / total)


def _last_two_weeks(history: pd.DataFrame, in_range: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame] | None:
    if in_range.empty:
        return None
    last = in_range["week_start"].max()
    prev = last - pd.Timedelta(days=7)
    last_rows = history[history["week_start"] == last]
    prev_rows = history[history["week_start"] == prev]
    if last_rows.empty or prev_rows.empty:
        return None
    return last_rows, prev_rows


def _wow_volume(history, in_range, column) -> float | None:
    pair = _last_two_weeks(history, in_range)
    if pair is None:
        return None
    last_rows, prev_rows = pair
    return float(last_rows[column].sum() - prev_rows[column].sum())


def _wow_rate(history, in_range, numerator, denominator, sentiment, weighted_value) -> float | None:
    pair = _last_two_weeks(history, in_range)
    if pair is None:
        return None
    last_rows, prev_rows = pair
    last_value = _period_rate(last_rows, numerator, denominator, sentiment, weighted_value)
    prev_value = _period_rate(prev_rows, numerator, denominator, sentiment, weighted_value)
    if last_value is None or prev_value is None:
        return None
    return float(last_value - prev_value)
