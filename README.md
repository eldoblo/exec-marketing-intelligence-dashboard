# Marketing Intelligence Desk

One executive view over marketing automation, mobile attribution, media monitoring, competitor activity and compliance, plus an assistant that answers from that same view and drafts the weekly brief.

Marketing leaders rarely have one place to see whether the week is on track. Campaign numbers, app acquisition, coverage, competitor moves and claim reviews live in different tools, and the weekly brief is still assembled by hand. This desk is that page: filters for brand, market and date, a scorecard against goal, and a plain-language assistant that will only use figures from the data in view.

It is a reference build with synthetic data and placeholder names, inspired by real executive marketing reporting needs, including marketing intelligence work I led at Beyond ONE (Virgin Mobile, Friendi and Friendi Pay). It is not that company's system, and it does not contain the company's data. No figure here is a commercial result.

## Features

- One dashboard for five sources: marketing automation, mobile attribution, media monitoring, a competitor log and a compliance register. The default run labels the first three with the vendor names a live connector would replace. A neutral mode, below, hides those names.
- Global filters for brand, market and date. An unseeded brand-market pair shows an empty state instead of zeros.
- Scorecard of actuals versus goal: on track, watch, or off track. Counts are period totals. Rates are weighted. For cost per install, lower than the goal is better.
- Competitor notes for offers, pricing, campaigns and social activity. The competitor brands are fictional (Competitor A Telecom, and so on).
- An exec assistant that answers questions, summarises competitor activity, and writes a one-page brief you can download as Markdown or PDF.
- Runs locally with no API key. The assistant is deterministic. An optional model can rephrase a draft only when a key is set, and a rewrite that adds a figure is discarded.

The screenshots below use the neutral labels, so no real brand, company or vendor name is on the page.

![Overview for Brand A (Telecom) in the UAE](docs/screenshots/neutral-overview.png)

![Brand C (Fintech) in KSA, with the date filter on the fourth quarter of the demo clock](docs/screenshots/neutral-friendi-pay-ksa.png)

![The assistant drafting a weekly brief for Brand A (Telecom)](docs/screenshots/neutral-weekly-brief.png)

## Quick start

Python 3.11 or newer, from the repository root:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens with a visible **Synthetic demo data** badge. No API key is required.

Neutral labels, for sharing a screenshot. This changes display text only. The default run is unchanged.

```bash
DEMO_NEUTRAL_BRANDING=1 streamlit run app.py
```

Brands then show as Brand A (Telecom), Brand B (Mobile) and Brand C (Fintech). The three vendor connectors show as marketing automation, mobile attribution and media monitoring.

Tests, also what GitHub Actions runs:

```bash
pip install -r requirements-dev.txt
pytest
```

## How the assistant works

The assistant is a tool-using desk, not a free-form chatbot. It does not invent figures.

1. A deterministic planner reads the question and chooses tools: scorecard, demand, acquisition, media, competitors, risks. "Friendi Pay" is not read as "Friendi". In neutral mode, "Brand C (Fintech)" maps back to the same series. A named brand or market overrides the sidebar. "This quarter" uses a fixed demo clock, 29 Nov 2026, so the answer does not move with the wall clock. A weekly brief with no date uses the latest seeded week.
2. Each tool calls the mock connectors and returns only rows inside that scope.
3. A template writes the brief from those payloads. If nothing is seeded for the pair, the reply says so and does not fill in zeros.
4. If `OPENAI_API_KEY` or `EMI_OPENAI_API_KEY` is set, a model may rephrase the draft. It is told not to add numbers. If the rewrite contains a number that was not already in the draft, the rewrite is thrown away and the template answer is shown. `OPENAI_MODEL` overrides the default (`gpt-4o-mini`).
5. Every answer can be downloaded as Markdown or PDF. The PDF carries a synthetic-data banner.

With no key, step 4 is skipped. The demo always runs.

Try:

- How is Friendi Pay doing vs goal in KSA this quarter?
- What are competitors doing in Mexico?
- Give me a one-page weekly report for Virgin Mobile UAE

## Architecture

```mermaid
flowchart TB
  GEN["Seeded generator<br/>synthetic facts only"]
  STORE["In-memory store"]
  GEN --> STORE
  subgraph connectors [Connector interface]
    MK["MarketoConnector.fetch"]
    AD["AdjustConnector.fetch"]
    MW["MeltwaterConnector.fetch"]
    CP["CompetitorConnector.fetch"]
    RK["ComplianceConnector.fetch"]
  end
  STORE --> connectors
  DASH["Exec dashboard<br/>filters, scorecard, charts"]
  TOOLS["Agent tools"]
  connectors --> DASH
  connectors --> TOOLS
  PLAN["Deterministic planner"]
  RENDER["Template brief"]
  LLM["Optional phrasing<br/>OPENAI_API_KEY"]
  PLAN --> TOOLS
  TOOLS --> RENDER
  RENDER -.-> LLM
  CHAT["Exec assistant"]
  RENDER --> CHAT
  LLM -.-> CHAT
  CHAT --> FILES["Markdown and PDF"]
```

The generator stands in for the APIs. The dashboard and the assistant never read past the connectors. A live connector would implement the same `fetch(scope)` method and map a vendor response onto these tables. This repository does not call those APIs.

```
app.py                         Streamlit entry
src/emi/generate.py            Seeded synthetic series
src/emi/store.py               Filters over that series
src/emi/connectors/            Mock connector interface
src/emi/kpis.py                Actuals, goals, status bands
src/emi/agent/                 Planner, tools, brief, optional phrasing
src/emi/ui.py                  Dashboard
src/emi/branding.py            Neutral display labels
tests/                         Data layer, connectors, agent, UI smoke
```

## What the pages show

The same filters apply on every page.

- **Brand:** Virgin Mobile, Friendi, Friendi Pay, or all seeded brands. Neutral mode shows Brand A, Brand B and Brand C instead.
- **Market:** UAE, KSA, Kuwait, Oman, Mexico, Colombia, Chile, GCC, or all seeded markets.
- **Date range:** weeks from 2 Jun 2025 through 23 Nov 2026.

The seeded footprint is illustrative, so the filters have something to show. It is not a statement of where those brands operate.

| Page | What you are looking at | Connector |
| --- | --- | --- |
| Overview | Scorecard versus goal, with on track / watch / off track | All five |
| Demand | Leads, MQLs, SQLs, email, programs | Marketing automation (mock) |
| Acquisition | Installs, CPI, retention, channels, onboarded-to-transacting | Mobile attribution (mock) |
| Reputation | Mentions, tone, share of voice, outlets | Media monitoring (mock) |
| Competitors | Offers, pricing notes, campaigns, social activity | Fictional research log |
| Risk | Ad-claim, regulatory and brand-safety items | Fictional register |
| Assistant | Natural-language questions and a downloadable brief | The same connectors |

Status bands, applied to the achievement ratio: **on track** is at least 97% of the goal, **watch** is at least 90%, and **off track** is below that. New customers are the first revenue event in the synthetic app funnel: onboarded users who go on to transact. Campaign rows are program extracts. They are not meant to tie out to the weekly email totals, which include always-on sends.

The default run, with the real brand names used as portfolio labels:

![Overview for Virgin Mobile in the UAE](docs/screenshots/overview.png)

![Friendi Pay in KSA, filters applied](docs/screenshots/friendi-pay-ksa.png)

![Weekly brief for Virgin Mobile UAE](docs/screenshots/weekly-brief.png)

## Data sources and the mock connectors

The series is built in memory at startup from `emi.generate` with seed `20261129`. There is no data file to download and no key to configure.

```bash
PYTHONPATH=src python -m emi.generate
```

| Connector | What the mock returns | What a live connector would use, in general |
| --- | --- | --- |
| Marketing automation | Weekly lead, MQL, SQL and email totals, plus program rows | A marketing-automation REST or bulk API for programs, leads, activities and email performance, with client credentials |
| Mobile attribution | Weekly installs, cost, retention, events and onboarded-to-transacting, plus a channel split | An attribution report API, queried by app, network and period |
| Media monitoring | Weekly mentions, sentiment and share of voice, plus an outlet split | A listening export for a saved search: mentions, sentiment and sources |
| Competitor log | Share of voice, social counts, and notes on offers, pricing, campaigns and social | A research log an analyst maintains. Not a scraper. Brands are placeholders such as Competitor A Telecom |
| Compliance register | Ad-claim, regulatory and brand-safety items with a status | The register kept with legal and communications. The items here are fictional |

In the default interface the first three connectors are labelled Marketo, Adjust and Meltwater, which is how a production `fetch` would be named. Neutral mode replaces those labels. Either way, nothing in this repo calls them.

## Synthetic data

All data is synthetic, generated by a seeded script. It is not a Beyond ONE extract and it is not real Virgin Mobile, Friendi or Friendi Pay figures, customers, budgets or confidential material. Competitor brands are fictional. Outlet names are fictional. The compliance items are fictional. Do not cite any figure in this app as a company result.

The badge on the dashboard, the first line of every assistant answer, and the banner on every PDF say the same thing.

## Deploy

The app can be hosted on [Streamlit Community Cloud](https://streamlit.io/cloud) from this repository. Deployment is optional. There is no public homepage for this repo until that exists.

1. Push the repository.
2. Create a new app. Main file: `app.py`. Python version is set in `runtime.txt`.
3. Leave secrets empty. The app runs on the deterministic agent.
4. To enable the optional phrasing pass, add `OPENAI_API_KEY` in the app's secrets. Do not commit the key.

## License

[MIT](LICENSE). Copyright 2026 Ahmed Abdelghani.
