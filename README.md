# Marketing Intelligence Desk

A reference build inspired by marketing intelligence work I led at Beyond ONE (Virgin Mobile, Friendi and Friendi Pay). It is not the company's system, and it does not contain the company's data.

I am Ahmed Abdelghani, a marketing, PR and social leader based in Dubai, with 13+ years in the field. Most recently I was Head of Marketing, Social Media & PR at Beyond ONE. This desk is a portfolio piece: one executive view over the sources a marketing leader actually has to hold together, plus an assistant that answers from that same view.

Every number in the app is **synthetic**, produced by a seeded generator. Competitor names are fictional placeholders. Nothing here is a commercial result.

![Overview for Virgin Mobile in the UAE](docs/screenshots/overview.png)

## What it shows

One dashboard, with the same filters on every page:

- **Brand:** Virgin Mobile, Friendi, Friendi Pay, or all seeded brands
- **Market:** UAE, KSA, Kuwait, Oman, Mexico, Colombia, Chile, GCC, or all seeded markets
- **Date range:** weeks from 2 Jun 2025 through 23 Nov 2026

The seeded footprint is illustrative, so the filters have something to show. It is not a statement of where those brands operate. A brand-market pair with no series shows an empty state instead of zeros.

| Page | What you are looking at | Connector |
| --- | --- | --- |
| Overview | Scorecard versus goal, with on track / watch / off track | All five |
| Demand | Leads, MQLs, SQLs, email, programs | Marketo (mock) |
| Acquisition | Installs, CPI, retention, channels, onboarded-to-transacting | Adjust (mock) |
| Reputation | Mentions, tone, share of voice, outlets | Meltwater (mock) |
| Competitors | Offers, pricing notes, campaigns, social activity | Fictional research log |
| Risk | Ad-claim, regulatory and brand-safety items | Fictional register |
| Assistant | Natural-language questions and a downloadable brief | The same connectors |

![Friendi Pay in KSA, fourth quarter of the demo clock, filters applied](docs/screenshots/friendi-pay-ksa.png)

## Screenshots

1. Overview for Virgin Mobile in the UAE, the default range.
2. The same overview with Friendi Pay, KSA and Q4 2026 selected.
3. The assistant writing a one-page weekly brief for Virgin Mobile UAE, with Markdown and PDF downloads.

![Assistant generating a weekly brief](docs/screenshots/weekly-brief.png)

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

The generator stands in for the APIs. The dashboard and the assistant never read past the connectors. A live connector would implement the same `fetch(scope)` method and map the vendor response onto these tables. This repository does not call Marketo, Adjust or Meltwater.

## Data sources and the mock connectors

The series is built in memory at startup from `emi.generate` with seed `20261129`. There is no data file to download and no key to configure.

To print a one-line integrity summary:

```bash
PYTHONPATH=src python -m emi.generate
```

| Connector | What the mock returns | What a live connector would use, in general |
| --- | --- | --- |
| Marketo | Weekly lead, MQL, SQL and email totals, plus program rows | Marketo's REST API for programs, leads and activities, or Bulk Extract for larger pulls, with client credentials |
| Adjust | Weekly installs, cost, retention, events and onboarded-to-transacting, plus a channel split | Adjust's Report Service API, queried by app, network and period |
| Meltwater | Weekly mentions, sentiment and share of voice, plus an outlet split | Meltwater listening and export APIs for a saved search |
| Competitor log | Share of voice, social counts, and notes on offers, pricing, campaigns and social | A research log an analyst maintains. Not a scraper. Brands are placeholders such as Competitor A Telecom |
| Compliance register | Ad-claim, regulatory and brand-safety items with a status | The register kept with legal and communications. The items here are fictional |

Goals sit next to the actuals. Counts are period totals. Rates are weighted. Share of voice is mention-weighted and is only collapsed to one number when a single brand is in view. For cost per install, lower than the goal is better.

Status bands, applied to the achievement ratio:

- **On track:** at least 97% of the goal
- **Watch:** at least 90%
- **Off track:** below 90%

New customers are the first revenue event in the synthetic app funnel: onboarded users who go on to transact. Campaign rows are program extracts. They are not meant to tie out to the weekly email totals, which include always-on sends.

## Run it locally

From the repository root, with Python 3.11 or newer:

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens with a visible **Synthetic demo data** badge. No API key is required.

To share screenshots without real brand, company or vendor names, set `DEMO_NEUTRAL_BRANDING=1`. That switch changes display labels only. The default run is unchanged. Brands show as Brand A (Telecom), Brand B (Mobile) and Brand C (Fintech). The three connectors show as marketing automation, mobile attribution and media monitoring.

```bash
DEMO_NEUTRAL_BRANDING=1 streamlit run app.py
```

Tests:

```bash
pip install -r requirements-dev.txt
pytest
```

GitHub Actions runs the same `pytest` command on every push and pull request.

## How the assistant works

The assistant is a tool-using desk agent, not a free-form chatbot.

1. A deterministic planner reads the question and picks tools: scorecard, demand, acquisition, media, competitors, risks. "Friendi Pay" is not read as "Friendi". A named brand or market overrides the sidebar. "This quarter" and similar phrases use a fixed demo clock, 29 Nov 2026, so the answer does not change when the wall clock moves. A weekly brief with no date uses the latest seeded week.
2. Each tool calls the mock connectors and returns only rows inside that scope.
3. A template writes the brief from those payloads. If the pair is not seeded, the reply says so and does not invent zeros.
4. If `OPENAI_API_KEY` or `EMI_OPENAI_API_KEY` is set, a model may rephrase the draft. The model is instructed not to add figures. If the rewrite contains a number that was not in the draft, the rewrite is discarded and the template answer is shown. `OPENAI_MODEL` overrides the default model (`gpt-4o-mini`).
5. Every answer can be downloaded as Markdown or PDF.

With no key, step 4 is skipped. The demo always runs.

Try:

- How is Friendi Pay doing vs goal in KSA this quarter?
- What are competitors doing in Mexico?
- Give me a one-page weekly report for Virgin Mobile UAE

## Synthetic data

All data is synthetic, generated by a seeded script. It is not a Beyond ONE extract and it is not real Virgin Mobile, Friendi or Friendi Pay figures, customers, budgets or confidential material. Competitor brands are fictional. Outlet names are fictional. The compliance items are fictional. Do not cite any figure in this app as a company result.

The badge on the dashboard, the first line of every assistant answer, and the banner on every PDF say the same thing.

## Deploy

The app can be hosted on [Streamlit Community Cloud](https://streamlit.io/cloud) from this repository. Deployment is optional.

1. Push the repository.
2. Create a new app. Main file: `app.py`. Python version is set in `runtime.txt`.
3. Leave secrets empty. The app runs on the deterministic agent.
4. To enable the optional phrasing pass, add `OPENAI_API_KEY` in the app's secrets. Do not commit the key.

## License

[MIT](LICENSE). Copyright 2026 Ahmed Abdelghani.
