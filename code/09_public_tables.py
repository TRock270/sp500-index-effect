"""Step 9: the public copies of the outputs, without licensed CRSP and Capital IQ fields.

CRSP and Capital IQ come from WRDS under Lehigh's license, so raw values from them may not be
published: daily returns, market values, quoted spreads, permnos, gvkeys and Key Dev headlines.
Steps 1-8 need those fields, so the files that carry them are git-ignored (see .gitignore), and
this step writes what can be shared to results/:

  results/<name>.csv            the same table as outputs/<name>.csv or data/clean/<name>.csv,
                                minus the columns in LICENSED_COLUMNS
  results/car_path_mean.csv     one row = sample x anchor x era x event_day (-10..+10): mean CAR
                                to date over the additions, n, and a 95% band (mean +- 1.96 se)
  results/car_path_yfinance.csv one row = addition x anchor x event_day, only for additions whose
                                returns come from yfinance (public data, see ret_source)
  results/dollar_car_by_era.csv one row = sample x anchor x era: mean and median dollar CAR[0,+1]

Per addition we publish what an event-study appendix usually shows: the window CARs, the day-0 AR
and the beta. Daily CAR paths of single CRSP additions are left out, and so is the dollar CAR per
addition, because dollar CAR / CAR gives the CRSP market value back.
"""
import pandas as pd

from config import CLEAN, OUTPUTS, ROOT

RESULTS = ROOT / "results"
RESULTS.mkdir(exist_ok=True)

LICENSED_COLUMNS = {
    "ret", "ret_day0", "alpha", "expected_ret",        # CRSP daily returns, or what gives them back
    "market_value_bn", "quoted_spread",                 # CRSP prices x shares, CRSP bid/ask
    "permno", "predecessor_permno", "gvkey",            # CRSP and Compustat identifiers
    "headline",                                         # Capital IQ Key Dev text
    "dollar_car_0_p1_bn", "market_value_source",        # dollar CAR / CAR = CRSP market value
}
SANITIZE = [
    OUTPUTS / "car_windows.csv",
    OUTPUTS / "magnitudes.csv",
    OUTPUTS / "history_dates.csv",
    OUTPUTS / "history_dropped.csv",
    OUTPUTS / "history_predecessors.csv",
    OUTPUTS / "yfinance_fallback.csv",
    CLEAN / "events.csv",
    CLEAN / "history_additions.csv",
]
# Pipeline files that are committed as they are; checked below like the results/ files.
COMMITTED = [
    OUTPUTS / "announce_effective_gap.csv",
    OUTPUTS / "car_summary.csv",
    OUTPUTS / "car_summary_history_dates.csv",
    OUTPUTS / "dropped_short_history.csv",
    OUTPUTS / "history_date_check.csv",
    OUTPUTS / "history_date_rules.csv",
    OUTPUTS / "sample_counts.csv",
    CLEAN / "additions.csv",
    CLEAN / "spdji_sp500_actions.csv",
]

for path in SANITIZE:
    table = pd.read_csv(path)
    table.drop(columns=sorted(LICENSED_COLUMNS & set(table.columns))).to_csv(RESULTS / path.name, index=False)
    print(f"saved {path.name} without {sorted(LICENSED_COLUMNS & set(table.columns))}")

panel = pd.read_csv(CLEAN / "event_panel.csv")

paths = (panel.groupby(["sample", "anchor", "era", "event_day"])["car_to_date"]
         .agg(n="count", mean_car="mean", sd="std").reset_index())
half_width = 1.96 * paths["sd"] / paths["n"] ** 0.5
paths["low_95"] = paths["mean_car"] - half_width
paths["high_95"] = paths["mean_car"] + half_width
paths.drop(columns="sd").to_csv(RESULTS / "car_path_mean.csv", index=False)
print(f"saved car_path_mean.csv ({len(paths)} rows)")

yfinance = panel.loc[panel["ret_source"] == "yfinance",
                     ["event_id", "ticker", "sample", "era", "anchor", "day0", "event_day", "date",
                      "beta", "ar", "car_to_date"]]
yfinance.to_csv(RESULTS / "car_path_yfinance.csv", index=False)
print(f"saved car_path_yfinance.csv ({yfinance['event_id'].nunique()} additions)")

dollars = (pd.read_csv(OUTPUTS / "magnitudes.csv")
           .groupby(["sample", "anchor", "era"])
           .agg(n=("event_id", "nunique"), mean_car_0_p1=("car_0_p1", "mean"),
                mean_dollar_car_bn=("dollar_car_0_p1_bn", "mean"),
                median_dollar_car_bn=("dollar_car_0_p1_bn", "median"))
           .reset_index())
dollars.to_csv(RESULTS / "dollar_car_by_era.csv", index=False)
print(f"saved dollar_car_by_era.csv ({len(dollars)} rows)")

# Nothing that gets committed may carry a licensed column.
for path in sorted(RESULTS.glob("*.csv")) + COMMITTED:
    leaked = LICENSED_COLUMNS & set(pd.read_csv(path, nrows=0).columns)
    assert not leaked, f"{path.relative_to(ROOT)} has licensed columns {sorted(leaked)}"
print("no licensed columns in results/ or the committed outputs")
