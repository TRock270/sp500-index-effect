# The disappearing index effect

*Student research project, Lehigh University, Fall 2026. Not affiliated with S&P Dow Jones Indices.*

When a company is added to the S&P 500, every index fund that tracks it has to buy the stock at the same closing price. Shleifer (1986) found that stocks jumped when they were added. Greenwood and Sammon (*The Disappearing Index Effect*) find that the jump has mostly gone. We measured it for S&P 500 additions from 2001 to October 2026, 478 after our sample rules, and for the recent ones we looked at two dates: the day S&P announces the addition and the day it takes effect.

The short answer: the jump is still there, but it has moved. Since 2022 it happens overnight after S&P's press release, before anyone can trade on it. On the effective date, when the funds actually buy, there is nothing left.

Dashboard: `streamlit run dashboard/app.py` (see [Run it yourself](#run-it-yourself)).

![Mean cumulative abnormal return around day 0](outputs/fig_mean_car_by_era.png)

## Results

For the 69 additions announced between January 2022 and October 2026 (`outputs/car_summary.csv`, `results/magnitudes.csv`, `results/dollar_car_by_era.csv`):

| | Mean CAR[0,+1] | t | n |
|---|---|---|---|
| Around the announcement | +4.46% | 6.13 | 69 |
| Around the effective date | -1.02% | -1.90 | 69 |

CAR[0,+1] is the stock's return over day 0 and day +1 minus what a market model against SPY predicts. Additions announced together share their day 0, so we also ran the test with one average per announcement date. It gives the same picture (t = 5.49 over 43 dates for the announcement, t = -1.24 over 42 dates for the effective date).

The announcement jump is worth about $2.4 billion in market value per addition on average (median $1.5 billion). The two largest jumps were Coinbase in May 2025 (+23.9%) and Super Micro Computer in March 2024 (+22.1%). Without Coinbase the mean is +4.18%, so one stock does not drive it.

Most of that move is out of reach for a trader. S&P publishes after the 4 pm close, so the day 0 return of +4.68% starts from a price set before the news. Someone who bought at the first close after the release and sold to the index funds at the rebalance close made +0.22% on average, and money on only 36 of the 69 additions. The price adjusts almost at once, and index-fund investors pay for the jump.

Before 2022 we only have effective dates. CAR[0,+1] around them, by era:

| Era | Mean CAR[0,+1] | t | n |
|---|---|---|---|
| 2001-2007 | +0.81% | 2.59 | 142 |
| 2008-2014 | -0.56% | -1.78 | 127 |
| 2015-2021 | -0.10% | -0.50 | 140 |

Only 2001-2007 is significant, and we don't trust that number much. In those years Capital IQ sometimes records the announcement instead of the effective date, and 152 of the 167 additions from 2001 to 2007 have no second source to check the date against. If we keep only the additions whose trading volume peaks on our rebalance day, the mean drops to +0.31% (t = 0.93, `outputs/car_summary_history_dates.csv`).

## How it works

`run_all.py` runs nine steps in order. Everything in `outputs/` and `results/` comes from them.

| Step | Script | What it does |
|---|---|---|
| 01 | `code/01_download_index_changes.py` | Wikipedia's S&P 500 change log, pinned to revision 1368675864 (the live page dropped the table in August 2026) |
| 02 | `code/02_download_announcements.py` | Searches the S&P DJI newsroom, caches each release page, reads its summary table and its Eastern-time publication stamp |
| 03 | `code/03_build_additions.py` | One row per 2022+ addition with both dates. Drops five Wikipedia "additions" that were ticker changes or a merger (CPAY, DAY, EG, WTW, WBD) |
| 03b | `code/03b_build_history_additions.py` | 2001-2021 additions from Capital IQ Key Developments, each effective date checked against Wikipedia and, where they disagree, S&P's own releases |
| 04 | `code/04_download_returns.py` | Daily returns: CRSP through 2025 (with delisting returns), yfinance after that. One source per addition |
| 05 | `code/05_build_event_panel.py` | Market model against SPY over trading days -250 to -30, abnormal returns for days -10 to +10 around each day 0 |
| 06 | `code/06_hand_check.py` | Recomputes numbers with separate code: Coinbase's CAR from raw CRSP, CRSP against yfinance, Tesla's rebalance day, the release time stamps, eight history dates against S&P's releases, and Ensco's 2012 CAR across three CRSP identifiers |
| 07 | `code/07_summarize.py` | Mean CARs and t-tests by era and anchor, and the figure above |
| 08 | `code/08_magnitudes.py` | CARs in dollars and the part of the announcement jump a trader could have captured |
| 09 | `code/09_public_tables.py` | Writes the shareable copies in `results/` without licensed fields (see Data and rights) |

Two choices matter most. Announcement day 0 is the first trading day after S&P's release, because every release since 2022 came out after the close. Effective day 0 is the rebalance close, the last close before the change takes effect, because that is when index funds buy (`docs/effective_day_convention.md`). Every specification we ran, including the ones we dropped, is in `docs/specs_tried.md`.

## Sample

The 2022+ sample comes from S&P's own press releases: 84 additions in 53 releases. We drop 14 spin-offs and new listings that have fewer than 200 days of returns before the announcement (GE Vernova, Kenvue and others), and one release (VYLR, October 2026) that reported an addition after its rebalance day. That leaves 69 (`outputs/dropped_short_history.csv`).

The 2001-2021 sample starts from the 555 additions in Capital IQ Key Developments. 36 are a Key Dev backfill dated January 29, 2005, which re-lists long-time members. Others repeat a firm, were already in the index, or were removed again within ten trading days. 77 are spin-offs or mergers that only started trading after the rebalance day, so index funds got their shares without buying them. 12 lack enough return history. That leaves 409 (`outputs/history_date_check.csv`, `results/history_dropped.csv`).

Additions come from S&P's announcements and Key Dev, not from today's member list, and CRSP keeps firms that were later delisted. So firms that left the index later are still in the sample.

## Limits

- 51 of the 84 recent additions were announced in the same release as another one. They share market news, and the by-date tests above handle that only roughly.
- S&P announces at most ten trading days before the rebalance, so the effective [-10,+10] window always contains the announcement. That is why the results above use the two-day window.
- The long windows pick up other news. Marvell's +32% abnormal return four trading days before its June 2026 announcement moves the 2022+ announcement CAR[-10,+10] mean from +3.0% to +3.6%. We don't flag earnings or other news in the data.
- We have no announcement dates before 2022, so we can't separate the two effects in the history sample.
- Market values are approximate. CRSP counts only listed share classes (Coinbase's class B shares are missing) and has no share counts for 2026 yet, so 2026 additions use year-end 2025 counts.
- Index-fund ownership is not in the data. The WRDS account could not read the mutual fund tables.

## Data and rights

| Source | Files | Rights |
|---|---|---|
| S&P Dow Jones Indices press releases (press.spglobal.com) | `data/raw/spdji_release_list.csv`, `data/raw/spdji_releases/*.html`, `data/clean/spdji_sp500_actions.csv` | Public press releases, © S&P Dow Jones Indices. The pages are cached so the announcement times can't change on a rerun |
| Wikipedia, List of S&P 500 companies, revision 1368675864 | `data/raw/wiki_sp500_changes.csv` | CC BY-SA 4.0 |
| Yahoo Finance through yfinance 1.7.0 | `data/raw/prices.csv` | Adjusted closes for SPY and the 2022+ additions, pulled 2026-11-22. Yahoo revises adjusted prices, so a new pull can move the 2026 numbers slightly |
| CRSP daily stock file and Capital IQ Key Developments, through WRDS | not in the repo | Licensed through WRDS, which does not allow redistributing the data |

CRSP and Capital IQ are why some pipeline files are git-ignored. `results/` has copies of them with the licensed columns removed: daily returns, market values, bid-ask spreads, CRSP and Compustat identifiers, and Key Dev headlines. Per addition we publish what an event-study appendix usually shows: the window CARs, the day-0 abnormal return and the beta. Dollar CARs are published only as era averages (`results/dollar_car_by_era.csv`), because the dollar CAR of one addition divided by its CAR is its CRSP market value. Daily CAR paths of single additions are published only where the returns come from yfinance (`results/car_path_yfinance.csv`). Step 09 stops with an error if a licensed column ends up in a committed table.

## Run it yourself

The dashboard needs only the files in this repo:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r dashboard/requirements.txt
.venv/bin/streamlit run dashboard/app.py
```

The full pipeline needs WRDS access. Put three files in `data/raw/wrds/outputs/`:

- `crsp_daily_sp500_ever.parquet`: CRSP daily stock file (`crsp.dsf_v2`), 2000-01-03 to 2025-12-31, for every permno that was ever in the S&P 500. The code reads `permno`, `date`, `ticker`, `comnam`, `ret_adj` (return including delisting returns), `retx`, `vol`, `prc`, `shrout`, `mktcap`, `bid` and `ask`
- `keydev_sp500_events.parquet`: Capital IQ Key Developments, S&P 500 additions and deletions (event types 95 and 75), linked to permno, with `permno`, `action`, `announcedate`, `gvkey`, `headline`, `link_source`, `peak_volume_date` and `trading_days_to_peak`
- `market_daily.parquet`: CRSP market returns, with a `date` column (only the dates are used, as the trading calendar)

Then:

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/python run_all.py          # about 45 seconds on a laptop, uses the cached raw files
.venv/bin/python run_all.py --fresh  # downloads Wikipedia, S&P releases and yfinance again
```

`code/config.py` has the pinned sources, windows and sample rules.

## Team

Built by four students in FIN 331, Data Science and AI for Finance, taught by Prof. Don Bowen at Lehigh University in Fall 2026. The course repo with the full history is [dao528/Dream-Team-Final-Project](https://github.com/dao528/Dream-Team-Final-Project).

- Daniel Outkou ([dao528](https://github.com/dao528)): project lead, the full 2022+ run, the dollar magnitudes (step 08)
- Tom Sickert ([TRock270](https://github.com/TRock270)): the data pipeline (steps 02 to 06): S&P releases, CRSP and Key Dev, the date rules, the 2001-2021 sample
- Karthik Sekhar ([kartsekhar](https://github.com/kartsekhar)): the dashboard, the handling of overlapping windows, the release-page fixes
- Manuel Casanova Jr ([macq28](https://github.com/macq28)): the responses to the instructor's audits

Prof. Bowen and AI agents audited the repo twice in November 2026, at Checkpoints 2 and 3. They reran the code, recomputed the numbers and looked for look-ahead bias, survivorship and broken merges. Each finding was either fixed or is described under Limits above. We used Claude Code while building the pipeline, as the course taught, and step 06 checks the key numbers with separate code.

## License

The code is MIT licensed (see `LICENSE`). The data keeps the rights of its sources (see Data and rights). The slides in `slides/` are the team's December 1, 2026 class presentation.
