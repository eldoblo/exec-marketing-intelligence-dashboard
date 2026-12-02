"""Seeded synthetic generator.

Running this module prints a short integrity summary. The dashboard calls
``generate`` at startup and keeps the frames in memory. Nothing here is a
real extract from Marketo, Adjust, Meltwater or any company system.

Numbers are shaped so a walkthrough has something to say (a market ahead on
installs, another behind on first-transaction conversion). They are still
fully synthetic.
"""

from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pandas as pd

from emi.catalog import (
    AS_OF,
    BRANDS,
    COMPETITORS_BY_MARKET,
    COVERAGE,
    DATA_START,
    DATA_THROUGH,
    MARKETS,
    OUTLETS_BY_MARKET,
    RISKS,
    SEED,
)

CHANNELS = (
    "Paid Social",
    "Google App",
    "Apple Search Ads",
    "Programmatic",
    "Referral",
    "Organic",
)

CHANNEL_MIX = {
    "Virgin Mobile": {
        "Paid Social": 0.24,
        "Google App": 0.20,
        "Apple Search Ads": 0.18,
        "Programmatic": 0.10,
        "Referral": 0.08,
        "Organic": 0.20,
    },
    "Friendi": {
        "Paid Social": 0.34,
        "Google App": 0.22,
        "Apple Search Ads": 0.06,
        "Programmatic": 0.16,
        "Referral": 0.06,
        "Organic": 0.16,
    },
    "Friendi Pay": {
        "Paid Social": 0.30,
        "Google App": 0.18,
        "Apple Search Ads": 0.12,
        "Programmatic": 0.08,
        "Referral": 0.14,
        "Organic": 0.18,
    },
}

# Relative cost weight used only to split a blended paid CPI across channels.
CPI_WEIGHT = {
    "Paid Social": 1.08,
    "Google App": 0.95,
    "Apple Search Ads": 1.15,
    "Programmatic": 1.22,
    "Referral": 0.55,
    "Organic": 0.0,
}

RETENTION_WEIGHT = {
    "Organic": 1.30,
    "Referral": 1.15,
    "Apple Search Ads": 1.05,
    "Google App": 0.95,
    "Paid Social": 0.85,
    "Programmatic": 0.75,
}

EVENTS_PER_INSTALL = {
    "Virgin Mobile": 1.3,
    "Friendi": 1.1,
    "Friendi Pay": 2.4,
}

# Weekly targets at scale 1. Volume targets are multiplied by the pair scale
# and by a seasonal wave. Rate targets stay flat.
BASE = {
    "Virgin Mobile": {
        "installs": 3200,
        "mqls": 260,
        "mentions": 48,
        "cpi": 4.40,
        "ctr": 0.046,
        "open": 0.34,
        "d7": 0.30,
        "o2t": 0.18,
        "onboard": 0.66,
        "sov": 0.28,
        "sent": 24,
        "mql_rate": 0.44,
        "sql_rate": 0.40,
    },
    "Friendi": {
        "installs": 5600,
        "mqls": 340,
        "mentions": 40,
        "cpi": 1.65,
        "ctr": 0.033,
        "open": 0.28,
        "d7": 0.25,
        "o2t": 0.12,
        "onboard": 0.60,
        "sov": 0.17,
        "sent": 14,
        "mql_rate": 0.40,
        "sql_rate": 0.34,
    },
    "Friendi Pay": {
        "installs": 2600,
        "mqls": 190,
        "mentions": 24,
        "cpi": 2.90,
        "ctr": 0.039,
        "open": 0.31,
        "d7": 0.28,
        "o2t": 0.24,
        "onboard": 0.52,
        "sov": 0.13,
        "sent": 18,
        "mql_rate": 0.38,
        "sql_rate": 0.32,
    },
}

SCALE = {
    ("Virgin Mobile", "UAE"): 1.00,
    ("Virgin Mobile", "KSA"): 1.30,
    ("Virgin Mobile", "Oman"): 0.24,
    ("Friendi", "UAE"): 1.15,
    ("Friendi", "KSA"): 1.55,
    ("Friendi", "Kuwait"): 0.38,
    ("Friendi", "Oman"): 0.26,
    ("Friendi Pay", "UAE"): 0.85,
    ("Friendi Pay", "KSA"): 1.05,
    ("Friendi Pay", "Kuwait"): 0.22,
    ("Friendi Pay", "Mexico"): 1.20,
    ("Friendi Pay", "Colombia"): 0.52,
    ("Friendi Pay", "Chile"): 0.36,
}

# Actual / target. For CPI, above 1 means more expensive than the goal.
PRESETS = {
    "strong": dict(installs=1.05, mql=1.06, ctr=1.07, cpi=0.93, d7=1.04, o2t=1.05, sov=1.04, sent=1.08),
    "mixed": dict(installs=0.94, mql=0.96, ctr=1.01, cpi=1.05, d7=0.97, o2t=0.95, sov=0.96, sent=0.92),
    "watch": dict(installs=0.92, mql=0.93, ctr=0.91, cpi=1.07, d7=0.93, o2t=0.92, sov=0.90, sent=0.88),
    "value": dict(installs=1.10, mql=1.03, ctr=0.96, cpi=0.84, d7=0.95, o2t=1.01, sov=0.90, sent=0.90),
    "volume_sentiment_watch": dict(installs=1.12, mql=1.09, ctr=0.94, cpi=0.82, d7=0.92, o2t=0.99, sov=1.05, sent=0.68),
    "conversion_watch": dict(installs=1.02, mql=1.00, ctr=1.03, cpi=1.04, d7=0.98, o2t=0.89, sov=0.97, sent=1.01),
    "conversion_off": dict(installs=1.04, mql=0.94, ctr=1.02, cpi=1.15, d7=0.96, o2t=0.68, sov=0.95, sent=0.93),
    "growth_conversion_watch": dict(installs=1.15, mql=1.07, ctr=1.00, cpi=0.96, d7=0.95, o2t=0.86, sov=0.94, sent=1.03),
}

QUALITY = {
    ("Virgin Mobile", "UAE"): "strong",
    ("Virgin Mobile", "KSA"): "mixed",
    ("Virgin Mobile", "Oman"): "strong",
    ("Friendi", "UAE"): "value",
    ("Friendi", "KSA"): "volume_sentiment_watch",
    ("Friendi", "Kuwait"): "strong",
    ("Friendi", "Oman"): "mixed",
    ("Friendi Pay", "UAE"): "conversion_watch",
    ("Friendi Pay", "KSA"): "conversion_off",
    ("Friendi Pay", "Kuwait"): "strong",
    ("Friendi Pay", "Mexico"): "growth_conversion_watch",
    ("Friendi Pay", "Colombia"): "mixed",
    ("Friendi Pay", "Chile"): "strong",
}

CAMPAIGN_TEMPLATES = {
    "Virgin Mobile": (
        ("Email", "{market} plan refresh"),
        ("Lifecycle", "{market} welcome series"),
        ("Nurture", "{market} upgrade considerers"),
        ("Email", "{market} retention save"),
        ("Nurture", "{market} device-bundle interest"),
        ("Email", "{market} referral push"),
    ),
    "Friendi": (
        ("Email", "{market} recharge reminder"),
        ("Lifecycle", "{market} new-SIM welcome"),
        ("Nurture", "{market} data-pack education"),
        ("Email", "{market} weekend offer"),
        ("Nurture", "{market} winback"),
        ("Email", "{market} app adoption"),
    ),
    "Friendi Pay": (
        ("Lifecycle", "{market} onboarding completion"),
        ("Email", "{market} first-transaction nudge"),
        ("Nurture", "{market} rewards explainer"),
        ("Email", "{market} dormant wallet"),
        ("Nurture", "{market} transfer education"),
        ("Email", "{market} referral wallet"),
    ),
}

MOVE_LINES = {
    "Offer": (
        "A limited prepaid data bonus on the entry bundle.",
        "Fee-free first wallet transfer for new sign-ups in this demo set.",
        "A handset bundle advertised at a lower demo price index.",
        "A student plan with an extra social bundle.",
        "A referral credit denominated in demo points.",
    ),
    "Pricing": (
        "Entry bundle demo index moved from 100 to 94.",
        "Top-up fee demo index held flat.",
        "Roaming day-pass demo index cut from 100 to 88.",
        "A promotional price index extended by two weeks.",
        "Transfer-fee demo index introduced at 100 on one corridor.",
    ),
    "Campaign": (
        "Short-video series on a youth offer.",
        "Always-on search around a savings message.",
        "A one-city out-of-home burst in the demo plan.",
        "Creator seeding, with disclosure called out in the scenario notes.",
        "An app-store feature push during a ratings week.",
    ),
    "Social": (
        "Posting cadence up on short video.",
        "Community replies slower than the prior month in this demo.",
        "Pinned post switched to a price message.",
        "Comment tone mixed on a service topic.",
        "A new always-on content theme around fees.",
    ),
}


def mondays(start: date = DATA_START, end: date = DATA_THROUGH) -> list[date]:
    days = []
    cursor = start
    while cursor <= end:
        days.append(cursor)
        cursor += timedelta(days=7)
    return days


def seasonal(week: date) -> float:
    doy = week.timetuple().tm_yday
    return 1 + 0.06 * math.sin(2 * math.pi * (doy - 40) / 365)


def allocate(total: int, weights: list[float]) -> list[int]:
    """Largest-remainder split so integer parts sum to ``total``."""
    if total <= 0 or not weights:
        return [0 for _ in weights]
    safe = [max(0.0, w) for w in weights]
    weight_sum = sum(safe)
    if weight_sum <= 0:
        safe = [1.0 for _ in weights]
        weight_sum = float(len(safe))
    raw = [total * w / weight_sum for w in safe]
    floors = [math.floor(x) for x in raw]
    remainder = int(total - sum(floors))
    order = sorted(range(len(raw)), key=lambda i: (raw[i] - floors[i], -i), reverse=True)
    for i in range(remainder):
        floors[order[i % len(order)]] += 1
    return floors


def allocate_capped(total: int, caps: list[int], weights: list[float]) -> list[int]:
    """Split ``total`` across buckets without exceeding each cap."""
    assigned = allocate(min(total, sum(caps)), weights)
    assigned = [min(caps[i], assigned[i]) for i in range(len(caps))]
    short = min(total, sum(caps)) - sum(assigned)
    guard = 0
    while short > 0 and guard < 10:
        guard += 1
        room = [caps[i] - assigned[i] for i in range(len(caps))]
        if sum(room) <= 0:
            break
        extra = allocate(short, [room[i] * max(weights[i], 0.01) for i in range(len(caps))])
        for i, value in enumerate(extra):
            assigned[i] += value
        assigned = [min(caps[i], assigned[i]) for i in range(len(caps))]
        short = min(total, sum(caps)) - sum(assigned)
    return assigned


def _pairs() -> list[tuple[str, str]]:
    pairs = []
    for brand in BRANDS:
        for market in MARKETS:
            if market in COVERAGE[brand]:
                pairs.append((brand, market))
    return pairs


def _sov_target(brand: str, market: str) -> float:
    base = BASE[brand]["sov"]
    if brand == "Friendi Pay" and market in {"Mexico", "Colombia", "Chile"}:
        return 0.18
    return base


def generate(seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = random.Random(seed)
    color = random.Random(seed + 99)
    weeks = mondays()
    pairs = _pairs()

    weekly_rows: list[dict] = []
    channel_rows: list[dict] = []
    desired_sov: dict[tuple[str, date], dict[str, float]] = {}

    for brand, market in pairs:
        preset = PRESETS[QUALITY[(brand, market)]]
        base = BASE[brand]
        scale = SCALE[(brand, market)]
        mix = CHANNEL_MIX[brand]
        for week in weeks:
            wave = seasonal(week)
            n_installs = rng.uniform(0.985, 1.015)
            n_mql = rng.uniform(0.985, 1.015)
            n_ctr = rng.uniform(0.99, 1.01)
            n_cpi = rng.uniform(0.99, 1.01)
            n_d7 = rng.uniform(0.99, 1.01)
            n_o2t = rng.uniform(0.99, 1.01)
            n_sov = rng.uniform(-0.008, 0.008)
            n_sent = rng.uniform(0.99, 1.01)
            n_mentions = rng.uniform(0.985, 1.015)
            n_onboard = rng.uniform(0.99, 1.01)
            n_open = rng.uniform(0.99, 1.01)

            installs_target = max(20, round(base["installs"] * scale * wave))
            installs = max(10, round(installs_target * preset["installs"] * n_installs))
            mqls_target = max(8, round(base["mqls"] * scale * wave))
            mqls = max(4, round(mqls_target * preset["mql"] * n_mql))
            leads_target = max(mqls_target, round(mqls_target / base["mql_rate"]))
            leads = max(mqls, round(mqls / base["mql_rate"]))
            sqls_target = min(mqls_target, round(mqls_target * base["sql_rate"]))
            sqls = min(mqls, round(mqls * base["sql_rate"]))

            ctr_target = base["ctr"]
            ctr = min(0.12, max(0.01, ctr_target * preset["ctr"] * n_ctr))
            open_rate = min(0.55, max(0.12, base["open"] * n_open))
            sends = max(mqls * 12, round(mqls * 38))
            clicks = min(sends, round(sends * ctr))
            opens = min(sends, max(clicks, round(sends * open_rate)))
            unsubscribes = min(sends - clicks, round(sends * 0.0018))

            cpi_target = base["cpi"]
            cpi = max(0.2, cpi_target * preset["cpi"] * n_cpi)
            d7_target = base["d7"]
            d7 = min(0.6, max(0.05, d7_target * preset["d7"] * n_d7))
            d1 = min(0.75, d7 + 0.15)
            d30 = max(0.03, d7 - 0.11)
            o2t_target = base["o2t"]
            o2t = min(0.75, max(0.04, o2t_target * preset["o2t"] * n_o2t))
            onboard_rate = min(0.85, max(0.25, base["onboard"] * n_onboard))

            shares = [mix[name] for name in CHANNELS]
            channel_installs = allocate(installs, shares)
            caps = channel_installs
            onboarded_target_count = min(installs, round(installs * onboard_rate))
            transacting = min(onboarded_target_count, round(onboarded_target_count * o2t))
            d7_retained = min(installs, round(installs * d7))
            d1_retained = min(installs, max(d7_retained, round(installs * d1)))
            d30_retained = min(d7_retained, round(installs * d30))

            onboarded_parts = allocate_capped(onboarded_target_count, caps, shares)
            # Transacting cannot exceed onboarded in a channel.
            transacting_parts = allocate_capped(transacting, onboarded_parts, shares)
            d7_parts = allocate_capped(d7_retained, caps, [RETENTION_WEIGHT[c] * caps[i] for i, c in enumerate(CHANNELS)])
            d1_parts = allocate_capped(
                d1_retained,
                caps,
                [max(d7_parts[i], 1) * RETENTION_WEIGHT[c] for i, c in enumerate(CHANNELS)],
            )
            d30_parts = allocate_capped(d30_retained, d7_parts, [RETENTION_WEIGHT[c] for c in CHANNELS])

            paid_index = [i for i, name in enumerate(CHANNELS) if name != "Organic"]
            paid_installs = sum(channel_installs[i] for i in paid_index)
            spend_total = round(paid_installs * cpi, 2)
            spend_weights = [channel_installs[i] * CPI_WEIGHT[CHANNELS[i]] for i in paid_index]
            spend_parts_raw = allocate(int(round(spend_total * 100)), spend_weights)
            spend_by_channel = {CHANNELS[i]: 0.0 for i in range(len(CHANNELS))}
            for offset, channel_i in enumerate(paid_index):
                spend_by_channel[CHANNELS[channel_i]] = spend_parts_raw[offset] / 100

            events_total = 0
            for i, name in enumerate(CHANNELS):
                inst = channel_installs[i]
                events = int(round(inst * EVENTS_PER_INSTALL[brand]))
                events_total += events
                channel_rows.append(
                    {
                        "brand": brand,
                        "market": market,
                        "week_start": week,
                        "channel": name,
                        "installs": inst,
                        "spend": spend_by_channel[name],
                        "onboarded": onboarded_parts[i],
                        "transacting": transacting_parts[i],
                        "d1_retained": d1_parts[i],
                        "d7_retained": d7_parts[i],
                        "d30_retained": d30_parts[i],
                        "inapp_events": events,
                    }
                )

            mentions_target = max(4, round(base["mentions"] * scale * wave))
            mentions = max(1, round(mentions_target * n_mentions))
            sent_target = base["sent"]
            sent_index = sent_target * preset["sent"] * n_sent
            neu_share = 0.42
            sum_pn = (1 - neu_share) * mentions
            diff = max(-sum_pn, min(sum_pn, sent_index / 100 * mentions))
            positive = (sum_pn + diff) / 2
            negative = (sum_pn - diff) / 2
            neutral = mentions - positive - negative
            pos_i, neg_i, neu_i = allocate(mentions, [max(0.0, positive), max(0.0, negative), max(0.0, neutral)])

            sov_target = _sov_target(brand, market)
            desired = max(0.02, min(0.55, sov_target * preset["sov"] + n_sov))
            desired_sov.setdefault((market, week), {})[brand] = desired

            new_customers = transacting
            new_target = max(1, round(installs_target * base["onboard"] * o2t_target))

            weekly_rows.append(
                {
                    "brand": brand,
                    "market": market,
                    "week_start": week,
                    "leads": leads,
                    "leads_target": leads_target,
                    "mqls": mqls,
                    "mqls_target": mqls_target,
                    "sqls": sqls,
                    "sqls_target": sqls_target,
                    "sends": sends,
                    "opens": opens,
                    "clicks": clicks,
                    "unsubscribes": unsubscribes,
                    "email_ctr_target": ctr_target,
                    "installs": installs,
                    "installs_target": installs_target,
                    "paid_installs": paid_installs,
                    "spend": spend_total,
                    "cpi_target": cpi_target,
                    "onboarded": onboarded_target_count,
                    "transacting": transacting,
                    "o2t_target": o2t_target,
                    "d1_retained": d1_retained,
                    "d7_retained": d7_retained,
                    "d30_retained": d30_retained,
                    "d7_target": d7_target,
                    "inapp_events": events_total,
                    "mentions": mentions,
                    "mentions_target": mentions_target,
                    "positive": pos_i,
                    "neutral": neu_i,
                    "negative": neg_i,
                    "sentiment_target": sent_target,
                    "sov": desired,  # replaced after normalisation
                    "sov_target": sov_target,
                    "new_customers": new_customers,
                    "new_customers_target": new_target,
                }
            )

    competitor_rows: list[dict] = []
    sov_lookup = {(row["brand"], row["market"], row["week_start"]): row for row in weekly_rows}
    for market in MARKETS:
        competitors = COMPETITORS_BY_MARKET[market]
        weights = [1.2 if "Telecom" in name else 1.0 if "Mobile" in name else 0.85 for name in competitors]
        for week in weeks:
            desired = desired_sov.get((market, week), {})
            total_desired = sum(desired.values())
            scale_down = 0.72 / total_desired if total_desired > 0.72 else 1.0
            for brand, value in desired.items():
                sov_lookup[(brand, market, week)]["sov"] = value * scale_down
            used = sum(sov_lookup[(brand, market, week)]["sov"] for brand in desired)
            remainder = max(0.0, 1.0 - used)
            parts = allocate(1000, weights)
            running = 0.0
            for i, name in enumerate(competitors):
                if i == len(competitors) - 1:
                    share = remainder - running
                else:
                    share = remainder * (parts[i] / 1000)
                    running += share
                week_index = weeks.index(week)
                posts = 5 + (week_index + i * 3) % 10
                engagement = posts * (90 + (week_index * 13 + i * 17) % 260)
                competitor_rows.append(
                    {
                        "market": market,
                        "week_start": week,
                        "competitor": name,
                        "sov": max(0.0, share),
                        "social_posts": posts,
                        "social_engagement": engagement,
                    }
                )

    campaigns = _campaigns(weeks, color)
    outlets = _outlets(weekly_rows, color)
    moves = _moves(weeks)
    risks = pd.DataFrame(list(RISKS))
    risks["opened_on"] = pd.to_datetime(risks["opened_on"])
    risks["updated_on"] = pd.to_datetime(risks["updated_on"])

    frames = {
        "weekly": pd.DataFrame(weekly_rows),
        "channels": pd.DataFrame(channel_rows),
        "campaigns": pd.DataFrame(campaigns),
        "outlets": pd.DataFrame(outlets),
        "competitor_sov": pd.DataFrame(competitor_rows),
        "moves": pd.DataFrame(moves),
        "risks": risks,
    }
    for name, frame in frames.items():
        for column in frame.columns:
            if column in {"week_start", "start_date", "end_date", "opened_on", "updated_on"}:
                frame[column] = pd.to_datetime(frame[column])
        frames[name] = frame
    _assert_integrity(frames)
    return frames


def _campaigns(weeks: list[date], color: random.Random) -> list[dict]:
    rows = []
    serial = 1
    for brand, market in _pairs():
        scale = SCALE[(brand, market)]
        base_ctr = BASE[brand]["ctr"]
        templates = CAMPAIGN_TEMPLATES[brand]
        anchors = (4, 18, 32, 48, 64, 74)
        for index, (program_type, name_tpl) in enumerate(templates):
            start_date = weeks[min(len(weeks) - 1, anchors[index])]
            end_date = start_date + timedelta(days=28)
            if end_date < AS_OF - timedelta(days=7):
                status = "Completed"
            elif start_date > AS_OF:
                status = "Scheduled"
            else:
                status = "Live"
            sends = int(round(16000 * scale * color.uniform(0.75, 1.25)))
            ctr = min(0.12, max(0.008, base_ctr * color.uniform(0.72, 1.28)))
            open_rate = min(0.6, max(0.12, BASE[brand]["open"] * color.uniform(0.85, 1.15)))
            clicks = min(sends, int(round(sends * ctr)))
            opens = min(sends, max(clicks, int(round(sends * open_rate))))
            unsubscribes = int(round(sends * 0.0016))
            mqls = max(1, int(round(sends * color.uniform(0.004, 0.012))))
            leads = max(mqls, int(round(mqls / BASE[brand]["mql_rate"])))
            sqls = min(mqls, int(round(mqls * BASE[brand]["sql_rate"])))
            rows.append(
                {
                    "campaign_id": f"C-{serial:03d}",
                    "brand": brand,
                    "market": market,
                    "name": name_tpl.format(market=market),
                    "program_type": program_type,
                    "status": status,
                    "start_date": start_date,
                    "end_date": end_date,
                    "sends": sends,
                    "opens": opens,
                    "clicks": clicks,
                    "unsubscribes": unsubscribes,
                    "leads": leads,
                    "mqls": mqls,
                    "sqls": sqls,
                }
            )
            serial += 1
    return rows


def _outlets(weekly_rows: list[dict], color: random.Random) -> list[dict]:
    rows = []
    for row in weekly_rows:
        outlets = OUTLETS_BY_MARKET[row["market"]]
        weights = [0.46, 0.33, 0.21]
        parts = allocate(int(row["mentions"]), weights)
        tone = (row["positive"] - row["negative"]) / row["mentions"] * 100 if row["mentions"] else 0
        for outlet, mentions in zip(outlets, parts):
            if mentions <= 0:
                continue
            rows.append(
                {
                    "brand": row["brand"],
                    "market": row["market"],
                    "week_start": row["week_start"],
                    "outlet": outlet,
                    "mentions": mentions,
                    "sentiment": tone + color.uniform(-4, 4),
                }
            )
    return rows


def _moves(weeks: list[date]) -> list[dict]:
    rows = []
    serial = 1
    kinds = ("Offer", "Pricing", "Campaign", "Social")
    for market in MARKETS:
        competitors = COMPETITORS_BY_MARKET[market]
        for ci, competitor in enumerate(competitors):
            for index, week in enumerate(weeks):
                if (index + ci * 2) % 6 != 0:
                    continue
                kind = kinds[(index // 6 + ci) % len(kinds)]
                lines = MOVE_LINES[kind]
                line = lines[(index // 6 + ci) % len(lines)]
                rows.append(
                    {
                        "move_id": f"M-{serial:03d}",
                        "market": market,
                        "week_start": week,
                        "competitor": competitor,
                        "kind": kind,
                        "headline": line,
                        "detail": f"{line} Placeholder activity for {competitor} in {market}.",
                    }
                )
                serial += 1
    return rows


def _assert_integrity(frames: dict[str, pd.DataFrame]) -> None:
    weekly = frames["weekly"]
    channels = frames["channels"]
    if weekly.empty:
        raise RuntimeError("Generator produced no weekly rows.")
    if (weekly["leads"] < weekly["mqls"]).any():
        raise RuntimeError("Leads fell below MQLs.")
    if (weekly["mqls"] < weekly["sqls"]).any():
        raise RuntimeError("MQLs fell below SQLs.")
    if (weekly["sends"] < weekly["opens"]).any() or (weekly["opens"] < weekly["clicks"]).any():
        raise RuntimeError("Email funnel is out of order.")
    if (weekly["installs"] < weekly["onboarded"]).any() or (weekly["onboarded"] < weekly["transacting"]).any():
        raise RuntimeError("App funnel is out of order.")
    if (weekly["d1_retained"] < weekly["d7_retained"]).any() or (weekly["d7_retained"] < weekly["d30_retained"]).any():
        raise RuntimeError("Retention counts are out of order.")
    grouped = channels.groupby(["brand", "market", "week_start"], as_index=False)[
        ["installs", "onboarded", "transacting", "d1_retained", "d7_retained", "d30_retained", "spend"]
    ].sum()
    merged = weekly.merge(grouped, on=["brand", "market", "week_start"], suffixes=("", "_ch"))
    for column in ("installs", "onboarded", "transacting", "d1_retained", "d7_retained", "d30_retained"):
        if not (merged[column] == merged[f"{column}_ch"]).all():
            raise RuntimeError(f"Channel {column} does not roll up to the weekly total.")
    our = weekly.groupby(["market", "week_start"])["sov"].sum()
    comp = frames["competitor_sov"].groupby(["market", "week_start"])["sov"].sum()
    totals = our.add(comp, fill_value=0)
    if ((totals - 1).abs() > 0.02).any():
        raise RuntimeError("Share of voice does not sum to about 100%.")
    names = set(frames["competitor_sov"]["competitor"].unique())
    allowed = set()
    for group in COMPETITORS_BY_MARKET.values():
        allowed.update(group)
    if names - allowed:
        raise RuntimeError("Unexpected competitor name in the synthetic set.")
    # Campaign-level funnel order.
    campaigns = frames["campaigns"]
    if (campaigns["leads"] < campaigns["mqls"]).any() or (campaigns["mqls"] < campaigns["sqls"]).any():
        raise RuntimeError("Campaign funnel is out of order.")


def summary(frames: dict[str, pd.DataFrame] | None = None) -> str:
    frames = frames or generate()
    weekly = frames["weekly"]
    pairs = weekly[["brand", "market"]].drop_duplicates().shape[0]
    return (
        f"Synthetic series, seed {SEED}. "
        f"{pairs} brand-market pairs, {weekly['week_start'].nunique()} weeks, "
        f"{DATA_START.isoformat()} to {DATA_THROUGH.isoformat()}. "
        f"Campaigns {len(frames['campaigns'])}, competitor moves {len(frames['moves'])}, "
        f"risk items {len(frames['risks'])}."
    )


if __name__ == "__main__":
    print(summary())
