from datetime import date

import pandas as pd

from emi.catalog import COMPETITORS, COVERAGE, DATA_THROUGH, OUTLETS_BY_MARKET, SEED
from emi.generate import generate
from emi.kpis import rag, scorecard
from emi.scope import Scope


def test_seed_is_deterministic():
    first = generate(SEED)
    second = generate(SEED)
    for name in first:
        pd.testing.assert_frame_equal(first[name], second[name])


def test_only_covered_pairs_have_rows(store):
    pairs = set(zip(store.weekly_all["brand"], store.weekly_all["market"]))
    expected = {(brand, market) for brand, markets in COVERAGE.items() for market in markets}
    assert pairs == expected


def test_uncovered_pair_is_empty(store):
    scope = Scope(brands=("Virgin Mobile",), markets=("Mexico",), start=date(2026, 1, 1), end=DATA_THROUGH)
    assert store.weekly(scope).empty


def test_email_and_app_funnels_are_ordered(store):
    weekly = store.weekly_all
    assert (weekly["leads"] >= weekly["mqls"]).all()
    assert (weekly["mqls"] >= weekly["sqls"]).all()
    assert (weekly["sends"] >= weekly["opens"]).all()
    assert (weekly["opens"] >= weekly["clicks"]).all()
    assert (weekly["installs"] >= weekly["onboarded"]).all()
    assert (weekly["onboarded"] >= weekly["transacting"]).all()
    assert (weekly["new_customers"] == weekly["transacting"]).all()


def test_channel_installs_match_weekly(store):
    rolled = store.channels_all.groupby(["brand", "market", "week_start"])["installs"].sum()
    weekly = store.weekly_all.set_index(["brand", "market", "week_start"])["installs"]
    pd.testing.assert_series_equal(rolled.sort_index(), weekly.sort_index(), check_names=False)


def test_share_of_voice_sums_to_one(store):
    ours = store.weekly_all.groupby(["market", "week_start"])["sov"].sum()
    theirs = store.competitor_sov_all.groupby(["market", "week_start"])["sov"].sum()
    total = ours.add(theirs, fill_value=0)
    assert ((total - 1).abs() < 0.02).all()


def test_competitor_and_outlet_names_are_placeholders(store):
    assert set(store.competitor_sov_all["competitor"]) <= set(COMPETITORS)
    assert set(store.moves_all["competitor"]) <= set(COMPETITORS)
    allowed_outlets = {name for names in OUTLETS_BY_MARKET.values() for name in names}
    assert set(store.outlets_all["outlet"]) <= allowed_outlets


def test_date_filter_is_inclusive(store):
    scope = Scope(brands=("Friendi",), markets=("UAE",), start=date(2026, 11, 16), end=date(2026, 11, 23))
    weeks = set(pd.to_datetime(store.weekly(scope)["week_start"]).dt.date)
    assert weeks == {date(2026, 11, 16), date(2026, 11, 23)}


def test_rag_bands():
    assert rag(100, 100, True) == "on_track"
    assert rag(97, 100, True) == "on_track"
    assert rag(96.9, 100, True) == "watch"
    assert rag(90, 100, True) == "watch"
    assert rag(89.9, 100, True) == "off_track"
    assert rag(90, 100, False) == "on_track"
    assert rag(110, 100, False) == "watch"
    assert rag(120, 100, False) == "off_track"


def test_friendi_pay_ksa_story(store):
    scope = Scope(brands=("Friendi Pay",), markets=("KSA",), start=date(2026, 10, 1), end=DATA_THROUGH)
    metrics = {item.key: item for item in scorecard(store.weekly(scope), store.history(scope))}
    assert metrics["o2t"].status == "off_track"
    assert metrics["installs"].status == "on_track"
    assert metrics["new_customers"].status == "off_track"


def test_goal_chart_includes_both_series(store):
    from emi.charts import line_vs_goal

    scope = Scope(brands=("Friendi Pay",), markets=("KSA",), start=date(2026, 10, 1), end=DATA_THROUGH)
    fig = line_vs_goal(store.weekly(scope), "new_customers", "new_customers_target", "New customers vs goal")
    low, high = fig.layout.yaxis.range
    actual = list(fig.data[0].y)
    goal = list(fig.data[1].y)
    assert min(actual) >= low and max(actual) <= high
    assert min(goal) >= low and max(goal) <= high


def test_friendi_ksa_sentiment_story(store):
    scope = Scope(brands=("Friendi",), markets=("KSA",), start=date(2026, 10, 1), end=DATA_THROUGH)
    metrics = {item.key: item for item in scorecard(store.weekly(scope), store.history(scope))}
    assert metrics["sentiment"].status == "off_track"
    assert metrics["installs"].status == "on_track"
