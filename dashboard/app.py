"""Streamlit dashboard for the S&P 500 index-effect study.

Run it locally from the repo root:
    streamlit run dashboard/app.py

It reads only committed files, so it runs without the licensed WRDS data:
    outputs/car_summary.csv          mean CAR and t-test by sample x anchor x era x window
    outputs/announce_effective_gap.csv  trading days between announcement and rebalance (2022+)
    outputs/fig_mean_car_by_era.png
    results/car_windows.csv          one row = addition x anchor, CARs over 3 windows, day-0 AR
    results/magnitudes.csv           what was left for a trader after the news, per addition
    results/dollar_car_by_era.csv    mean and median CAR[0,+1] in dollars, by era
    results/car_path_mean.csv        mean CAR by trading day, with a 95% band
    results/car_path_yfinance.csv    daily CAR paths, only for additions with yfinance returns
    results/events.csv               company names and dates
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
RESULTS = ROOT / "results"
FIGURE = OUTPUTS / "fig_mean_car_by_era.png"
REPO = "https://github.com/TRock270/sp500-index-effect"
WINDOWS = {"car_0_p1": "CAR[0,+1]", "car_m1_p1": "CAR[-1,+1]", "car_m10_p10": "CAR[-10,+10]"}
# Same colors as outputs/fig_mean_car_by_era.png (code/07_summarize.py)
COLORS = {"announce": "#2a78d6", "effective": "#eb6834", "2001-2007": "#2a78d6", "2008-2014": "#eb6834",
          "2015-2021": "#1baf7a", "2022-2026": "#eda100"}

st.set_page_config(page_title="The Disappearing Index Effect", layout="wide")


@st.cache_data
def load():
    summary = pd.read_csv(OUTPUTS / "car_summary.csv")
    gap = pd.read_csv(OUTPUTS / "announce_effective_gap.csv")
    windows = pd.read_csv(RESULTS / "car_windows.csv")
    magnitudes = pd.read_csv(RESULTS / "magnitudes.csv")
    dollars = pd.read_csv(RESULTS / "dollar_car_by_era.csv")
    paths = pd.read_csv(RESULTS / "car_path_mean.csv")
    daily = pd.read_csv(RESULTS / "car_path_yfinance.csv")
    events = pd.read_csv(RESULTS / "events.csv")

    # One row per addition x anchor, with everything the Explore and table tabs show.
    events["company"] = events["company"].where(events["sample"] == "releases_2022on",
                                                events["company"].str.title())
    additions = (windows
                 .merge(magnitudes[["event_id", "anchor", "car_day1_to_rebalance"]],
                        on=["event_id", "anchor"], how="left")
                 .merge(events[["event_id", "company", "announce_et", "effective_date"]], on="event_id"))
    return summary, gap, additions, magnitudes, dollars, paths, daily


summary, gap, additions, magnitudes, dollars, paths, daily = load()


def stat(anchor, era, window="CAR[0,+1]"):
    return summary.query("anchor == @anchor and era == @era and window == @window").iloc[0]


def color_scale(values):
    domain = sorted(values.unique())
    return alt.Scale(domain=domain, range=[COLORS[v] for v in domain])


def path_chart(data, color_field, color_title, band=True):
    """Mean CAR by trading day, one line per group, with an optional 95% band."""
    base = alt.Chart(data).encode(
        x=alt.X("event_day:Q", title="Trading days from day 0", scale=alt.Scale(domain=[-10, 10])),
        color=alt.Color(f"{color_field}:N", title=color_title, scale=color_scale(data[color_field])),
    )
    line = base.mark_line(point=True).encode(
        y=alt.Y("mean_car:Q", title="Mean cumulative abnormal return", axis=alt.Axis(format="%")),
        tooltip=[color_field, "event_day", "n",
                 alt.Tooltip("mean_car:Q", format="+.2%", title="mean CAR"),
                 alt.Tooltip("low_95:Q", format="+.2%"), alt.Tooltip("high_95:Q", format="+.2%")],
    )
    zero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(strokeDash=[4, 4], color="gray").encode(x="x:Q")
    layers = [line, zero]
    if band:
        layers.insert(0, base.mark_area(opacity=0.15).encode(y="low_95:Q", y2="high_95:Q"))
    return alt.layer(*layers)


ann, eff, old = stat("announce", "2022-2026"), stat("effective", "2022-2026"), stat("effective", "2001-2007")
recent = magnitudes.query("sample == 'releases_2022on' and anchor == 'announce'")
recent_dollars = dollars.query("sample == 'releases_2022on' and anchor == 'announce'").iloc[0]

st.title("The Disappearing Index Effect")
st.caption("What happens to a stock's price when it joins the S&P 500? 478 additions, 2001 to 2026. "
           f"Student research project, Lehigh University, Fall 2026. Code and data: {REPO}")

overview, results, explore, table_tab, method = st.tabs(
    ["Overview", "Results", "Explore an addition", "All additions", "Method and limits"])

# ---------------------------------------------------------------- Overview
with overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jump after the announcement", f"{ann['mean']:+.2%}",
              help=f"Mean CAR[0,+1] around S&P's announcement, {ann['n']:.0f} additions 2022-2026, "
                   f"t = {ann['t_stat']:.1f}")
    c2.metric("Move around the effective date", f"{eff['mean']:+.2%}",
              help=f"Mean CAR[0,+1] around the rebalance, same additions, t = {eff['t_stat']:.1f} "
                   "(not significant at 5%)")
    c3.metric("Value added per addition", f"${recent_dollars['mean_dollar_car_bn']:.1f}B",
              help=f"Mean CAR[0,+1] in dollars; the median is ${recent_dollars['median_dollar_car_bn']:.1f}B")
    c4.metric("Left for a trader after the news", f"{recent['car_day1_to_rebalance'].mean():+.2%}",
              help="Mean abnormal return from the close of announcement day 0 to the rebalance close")

    st.markdown(
        f"""
When S&P adds a company to the S&P 500, every index fund that tracks it has to buy the stock at
the close of the effective date. Shleifer (1986) found a large price jump when stocks joined the
index. Greenwood and Sammon (*The Disappearing Index Effect*) find that it has mostly vanished.

We measured it for 478 additions since 2001. Three results:

- The jump now comes with the announcement. For the 69 additions since
  2022, the stock rises {ann['mean']:+.1%} on average in the two days after S&P's press release
  (t = {ann['t_stat']:.1f}). Around the effective date, when the funds actually buy, the move is
  {eff['mean']:+.1%} and not significant.
- It is worth a lot, and almost none of it can be traded. The average two-day jump adds
  about ${recent_dollars['mean_dollar_car_bn']:.1f} billion in market value. S&P publishes after the
  close, so the price has moved before anyone can trade. Buying at the next close and holding to
  the rebalance earned {recent['car_day1_to_rebalance'].mean():+.1%} on average.
- At the effective date the old effect is gone. Only 2001-2007 shows a significant move
  ({old['mean']:+.2%}), and even that number may include some announcement jumps (see Method and limits).
"""
    )
    st.caption("CAR = cumulative abnormal return: the stock's return minus what the market alone would "
               "predict (a market model against SPY), added up over the days in brackets. CAR[0,+1] covers "
               "day 0 and the day after. t is the t-statistic of the mean; above about 2 the mean is "
               "significantly different from zero.")
    if FIGURE.exists():
        st.image(str(FIGURE), caption="Mean cumulative abnormal return around day 0 (outputs/fig_mean_car_by_era.png)")

# ---------------------------------------------------------------- Results
with results:
    st.header("Mean cumulative abnormal return, day by day")
    view = st.radio("Compare", ["2022+ additions: announcement vs. effective date",
                                "Effective date, by era (2001-2026)"], horizontal=True)
    show_band = st.checkbox("Show 95% band", value=True)
    if view.startswith("2022+"):
        data, field, title = paths.query("sample == 'releases_2022on'"), "anchor", "Day 0 is the"
    else:
        data, field, title = paths.query("anchor == 'effective'"), "era", "Era"
    st.altair_chart(path_chart(data, field, title, show_band), width="stretch")
    st.caption("Announcement day 0 is the first trading day after S&P's release (it comes out after the "
               "close). Effective day 0 is the rebalance close, when index funds buy.")

    st.subheader("Tests by era")
    window = st.radio("Window", list(WINDOWS.values()), horizontal=True)
    tests = summary[summary["window"] == window][["sample", "anchor", "era", "n", "mean", "t_stat", "p_value",
                                                  "n_dates", "t_stat_by_date"]]
    st.dataframe(tests, hide_index=True, column_config={
        "mean": st.column_config.NumberColumn("mean CAR", format="percent"),
        "t_stat": st.column_config.NumberColumn(format="%.2f"),
        "p_value": st.column_config.NumberColumn(format="%.3f"),
        "t_stat_by_date": st.column_config.NumberColumn(format="%.2f"),
    })
    st.caption("n counts additions. Additions announced together share their day 0, so n_dates and "
               "t_stat_by_date repeat the test with one average per day 0.")
    if window == "CAR[-10,+10]":
        st.warning("For every 2022+ addition the effective [-10,+10] window also contains the announcement "
                   "day, and long windows pick up other news such as earnings. Read it as both moves together.")

    st.subheader("In dollars")
    st.dataframe(dollars, hide_index=True, column_config={
        "n": st.column_config.NumberColumn("additions"),
        "mean_car_0_p1": st.column_config.NumberColumn("mean CAR[0,+1]", format="percent"),
        "mean_dollar_car_bn": st.column_config.NumberColumn("mean, $ bn", format="%.2f"),
        "median_dollar_car_bn": st.column_config.NumberColumn("median, $ bn", format="%.2f"),
    })
    st.caption("CAR[0,+1] times the market value on the day before day 0. Market values are approximate "
               "(CRSP leaves out Coinbase's class B shares and has year-end 2025 share counts for 2026 additions). "
               "Only era averages are shown, because the dollar amount per addition would give CRSP's market "
               "value back.")

# ---------------------------------------------------------------- Explore
with explore:
    st.header("Explore one addition")
    choices = (additions[["event_id", "company", "ticker", "effective_date", "sample"]].drop_duplicates()
               .sort_values("effective_date", ascending=False))
    labels = {r.event_id: f"{r.company} ({r.ticker}), effective {r.effective_date}"
              for r in choices.itertuples()}
    options = list(labels)
    pick = st.selectbox("Pick an addition (type to search)", options, format_func=labels.get,
                        index=options.index("COIN_2025") if "COIN_2025" in options else 0)
    mine = additions[additions["event_id"] == pick].set_index("anchor")
    first = mine.iloc[0]

    cols = st.columns(4)
    if "announce" in mine.index:
        a = mine.loc["announce"]
        cols[0].metric("CAR[0,+1] after the announcement", f"{a['car_0_p1']:+.2%}")
        cols[1].metric("Day-0 abnormal return", f"{a['ar_day0']:+.2%}")
        cols[2].metric("CAR[0,+1] around the rebalance", f"{mine.loc['effective', 'car_0_p1']:+.2%}")
        gap_row = gap[gap["event_id"] == pick]
        if not gap_row.empty:
            cols[3].metric("Trading days to the rebalance", int(gap_row["gap_trading_days"].iloc[0]))
        others = int(first["batch_size"]) - 1
        together = f"Announced together with {others} other addition{'s' if others > 1 else ''}. " if others else ""
        st.caption(f"Announced {first['announce_et']} ET (after the close), effective {first['effective_date']}. "
                   f"{together}Market beta {first['beta']:.2f}.")
    else:
        e = mine.loc["effective"]
        cols[0].metric("CAR[0,+1] around the effective date", f"{e['car_0_p1']:+.2%}")
        cols[1].metric("Day-0 abnormal return", f"{e['ar_day0']:+.2%}")
        cols[2].metric("CAR[-1,+1]", f"{e['car_m1_p1']:+.2%}")
        cols[3].metric("Market beta", f"{e['beta']:.2f}")
        st.caption(f"Effective {first['effective_date']}. Additions before 2022 have no announcement date "
                   "in our data, so only the effective date is measured.")

    st.subheader("Its CARs over three windows")
    shown = mine.reset_index()[["anchor", "day0", *WINDOWS, "ret_source"]].rename(columns=WINDOWS)
    st.dataframe(shown, hide_index=True, column_config={
        name: st.column_config.NumberColumn(format="percent") for name in WINDOWS.values()})

    st.subheader(f"Compared with the average {first['era']} addition")
    group = paths.query("sample == @first['sample'] and era == @first['era']")
    own = daily[daily["event_id"] == pick]
    if not own.empty:
        own_line = alt.Chart(own).mark_line(strokeDash=[2, 2], point=True).encode(
            x="event_day:Q",
            y=alt.Y("car_to_date:Q", axis=alt.Axis(format="%")),
            color=alt.Color("anchor:N", scale=color_scale(group["anchor"])),
            tooltip=["anchor", "event_day", "date", alt.Tooltip("ar:Q", format="+.2%"),
                     alt.Tooltip("car_to_date:Q", format="+.2%")],
        )
        st.altair_chart(path_chart(group, "anchor", "Day 0 is the") + own_line, width="stretch")
        st.caption(f"Solid lines and bands: mean of all {first['era']} additions. Dotted: {first['ticker']} "
                   "(its returns come from yfinance).")
    else:
        st.altair_chart(path_chart(group, "anchor", "Day 0 is the"), width="stretch")
        st.caption(f"Mean of all {first['era']} additions, with a 95% band. Daily paths of single additions "
                   "are shown only where the returns come from yfinance; CRSP's licence does not allow "
                   "publishing daily returns, so for this addition the three window CARs above are shown.")

# ---------------------------------------------------------------- All additions
with table_tab:
    st.header("All additions")
    f1, f2, f3 = st.columns(3)
    eras = f1.multiselect("Era", sorted(additions["era"].unique()), default=sorted(additions["era"].unique()))
    anchor = f2.radio("Day 0", ["announce", "effective"], horizontal=True)
    query = f3.text_input("Ticker or company contains")
    rows = additions[additions["era"].isin(eras) & (additions["anchor"] == anchor)]
    if query:
        hit = (rows["ticker"].str.contains(query, case=False, na=False)
               | rows["company"].str.contains(query, case=False, na=False))
        rows = rows[hit]
    rows = rows[["company", "ticker", "era", "announce_et", "effective_date", "car_0_p1", "car_m1_p1",
                 "car_m10_p10", "ar_day0", "beta", "batch_size", "ret_source"]]
    st.dataframe(rows.sort_values("car_0_p1", ascending=False), hide_index=True, column_config={
        "car_0_p1": st.column_config.NumberColumn("CAR[0,+1]", format="percent"),
        "car_m1_p1": st.column_config.NumberColumn("CAR[-1,+1]", format="percent"),
        "car_m10_p10": st.column_config.NumberColumn("CAR[-10,+10]", format="percent"),
        "ar_day0": st.column_config.NumberColumn("AR day 0", format="percent"),
        "beta": st.column_config.NumberColumn(format="%.2f"),
        "batch_size": st.column_config.NumberColumn("added together", format="%d"),
    })
    st.caption(f"{len(rows)} additions shown. Click a column header to sort. The announcement anchor exists only for "
               "2022+ additions.")
    st.download_button("Download these rows (CSV)", rows.to_csv(index=False), "sp500_additions.csv", "text/csv")

# ---------------------------------------------------------------- Method and limits
with method:
    st.header("Method")
    st.markdown(
        """
1. List the additions. S&P's own press releases give every addition since 2022 with its announcement
   time and effective date. For 2001-2021, Capital IQ Key Developments gives the effective dates, checked
   against Wikipedia's change log and S&P's releases.
2. Daily returns: CRSP through 2025, yfinance after that. One source per addition, never mixed.
3. Two day 0s. Announcement: the first trading day after S&P's release. Effective: the rebalance
   close, when index funds buy.
4. Abnormal return: the stock's return minus what a market model against SPY predicts, estimated
   over trading days -250 to -30 before the announcement.
5. Add up and test. CARs over [0,+1], [-1,+1] and [-10,+10], averaged by era with plain t-tests,
   repeated with one average per day 0 because additions come in batches.
"""
    )
    st.header("Limits")
    st.markdown(
        """
- 51 of the 84 additions since 2022 were announced together with another one, so they share
  market news. The by-date tests above handle this only roughly.
- S&P announces at most 10 trading days before the rebalance, so the effective
  [-10,+10] window always contains the announcement. The headline numbers use the short windows.
- Before 2022, Key Dev sometimes records the announcement instead of the effective date,
  especially in 2005-2007. Only 2001-2007 has a significant effective-date CAR, and with a stricter date
  filter (volume peak on the rebalance day) it falls to +0.31% (t = 0.93). We do not read it as an
  effective-date effect.
- Spin-offs and IPOs without 200 days of return history are dropped and listed
  (outputs/dropped_short_history.csv).
- Additions come from S&P's announcements and Key Dev, not from today's member list, and
  CRSP keeps delisted firms.
"""
    )
    st.header("Data")
    st.markdown(
        f"""
S&P Dow Jones Indices press releases, Wikipedia's S&P 500 change log, yfinance, and CRSP and Capital IQ
through WRDS. CRSP and Capital IQ are licensed. Per addition this app shows what an event-study appendix
usually shows (window CARs, the day-0 abnormal return and the beta); dollar amounts only as era averages;
never CRSP's daily returns, market values or identifiers. The full pipeline, with a description of
every file, is on [GitHub]({REPO}).

Team: Daniel Outkou, Tom Sickert, Karthik Sekhar, Manuel Casanova Jr. FIN 331, Data Science and AI for
Finance, Lehigh University, Fall 2026. Not affiliated with S&P Dow Jones Indices.
"""
    )
