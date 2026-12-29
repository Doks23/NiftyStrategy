# Yearly winners study

A deep dive into NSE stocks that gained 200%+ in a calendar year. For each stock, the study:

- finds its low, breakout, 52-week-high reclaim and top;
- scores the setup on a 9-point checklist;
- compares every day with the Nifty Smallcap 250;
- builds an interactive report with candlestick charts and bar replay.

On each chart you can show or hide EMA 10, EMA 20, the 50 DMA and the 200 DMA. **⎙ Print** saves the chart as it is on screen (zoom, replay position, lines and measure box) as an A4 landscape PDF, in light colours, with a title strip and the key dates. The **Measure %** tool (shortcut: M) works like TradingView's ruler: click two points and it shows the % move, the price change, and the bars and days between them.

The output is one self-contained HTML file: `reports/winners_<year>.html`.

## Run

```bash
# credentials: env vars, or DHAN_CLIENT_ID=... / DHAN_ACCESS_TOKEN=... in ./.env.dhan (gitignored)
export DHAN_CLIENT_ID=...
export DHAN_ACCESS_TOKEN=...      # Dhan tokens are valid for 24h

python -m winners_study.run --year 2025                          # fetch + analyse + build
python -m winners_study.run --year 2025 --steps analyze,build    # rebuild from cache only
python -m winners_study.pipeline.rebuild_page --year 2025        # page-only change, no cache needed (re-uses the data embedded in the report)
python -m winners_study.run --year 2025 --refresh                # re-download everything

# PP VOL (1-minute algorithm): run after the steps above, then rebuild the page
python -m winners_study.pipeline.corp_actions --year 2025        # NSE splits/bonuses -> inputs/corp_actions_2025.json
python -m winners_study.pipeline.fetch_intraday --year 2025      # Dhan 1-min bars -> cache/intraday/<SYM>.npz (restartable)
python -m winners_study.pipeline.ppvol --year 2025               # trades -> inputs/ppvol_2025.json (committed)
python -m winners_study.tests.test_ppvol                         # rule-by-rule checks of the engine
```

Downloads are incremental: Dhan and Screener data already in `cache/` is reused, so adding names only fetches the new ones.

Run it from the repo root. Requires `pandas`, `numpy`, `requests`, `beautifulsoup4` and `lxml`.

| Step | What it does | Output |
|---|---|---|
| `dhan` | Daily OHLCV for each stock and the benchmark index (Dhan, split-adjusted). Covers 1 Jan of the year before to 31 Mar of the year after. | `cache/<year>/dhan/*.csv` |
| `screener` | Quarterly sales, net profit and EPS from Screener.in. Uses the consolidated page, or standalone if consolidated is stale. | `cache/<year>/screener.json` |
| `results` | Actual quarterly-result dates: NSE board meetings whose purpose includes "Financial Results", matched to the quarter they report. | `cache/<year>/result_dates.json` |
| `analyze` | Finds the move and its dates, computes setup metrics and earnings YoY, scores the checklist and builds the chart rows. | `cache/<year>/analysis.json`, `charts.json` |
| `build` | Fills `pipeline/template.html` with the data. | `reports/winners_<year>.html` |

`cache/` is gitignored. Use Dhan rather than Yahoo for prices: Yahoo's data is not split-adjusted for some stocks (JSLL and SIGMA in 2025).

## Inputs, screening and tiers

`input_csv` in the config can list several files. They are merged, and the first occurrence of a symbol wins. Only `Stock Name` and `Basic Industry` are required.

Each stock's tier comes from its actual low-to-high move in the year, measured on Dhan prices. Tier 1 is 200% or more (`tier1_min` in the config), Tier 2 is 100–200%. The report's group switch shows the summaries for Tier 1, Tier 2 or all stocks.

2025 has two input files:
- `inputs/winners_2025.csv`: the original 32.
- `inputs/winners_2025_additions.csv`: 50 names screened from `inputs/winnerdb_2025_raw.csv`.

`inputs/winnerdb_2025_screening.csv` gives the keep or remove decision and the reason for every row of the raw file. 35 were removed: 10 duplicates of names already in the study (SMLISUZU is SMLMAH), 4 that could not be verified (a rights entitlement, a missing symbol, and two whose file details don't match the NSE symbol), and 21 that moved less than 100% in 2025. That raw file's "gain from 52-week low" is measured up to the export date, not over 2025, and some figures include unadjusted splits.

## Notes

The `My notes` panel under the chart holds free text per stock and saves as you type. `T Text` (or the T key) pins a short note to a date and price on the chart; Enter saves, Shift+Enter starts a new line. Each pinned note is listed under the text box with a ✕ to delete it, and replay hides notes dated after the cursor. `╱ Line` (L) draws a line between two clicks, labelled with the % move and the number of bars; `▭ Box` (B) draws a lightly filled rectangle between two corners. Click a drawing or a text note on the chart to select it: pick a colour from the swatches (new items start in the last colour picked for that kind) or `✕ Remove` (or Delete); drawings are also listed with the notes (✕ deletes) and saved with them; Esc cancels one in progress. Stocks with notes show ✎ in the watchlist. Notes are kept in the page's shared data (collection `notes`), or in the browser when that is unavailable.

## Reviewing stocks

**✓ Mark reviewed** next to the stock name flags the stock and jumps to the next one not yet reviewed. Reviewed stocks show a ✓ in the list. "Reviewed n of m · hide reviewed" at the bottom of the list tracks progress and hides them. The flag is saved with the published page (collection `reviewed`), or in the browser for the standalone file. **Labels** and **Results** in the Stock group switch off the key-date and quarterly-result badges.

## Removing stocks from the study

On the report, **✕ Remove** next to the stock name (and in the Setup score panel) takes a stock out of the study, with a reason (default: *Illiquid / hard to replicate*) and an optional note. A removed stock leaves the stock list and every summary right away. "Show removed" at the bottom of the list brings removed stocks back, struck through, so you can undo; they are also listed under "Removed from the study".

- On the published claude.ai page, marks are saved in the page's shared data, so Claude can read them. In the standalone file from `reports/`, they are saved in the browser only; "Copy list" exports them.
- To remove marked stocks from the study for good, add them to `inputs/exclusions_<year>.csv` (`Stock Name,Reason,Note,Marked`), or ask Claude to "remove the marked stocks". The pipeline drops those names from every step. The report lists them as "already removed for good", so the decision stays visible.

## Adding a new year

1. Put the winners file at `inputs/winners_<year>.csv`. It needs the same columns as the 2025 file: `Stock Name`, `Maximum Potential Return(%) in <year>`, `Basic Industry`, and so on.
2. Copy `config/2025.json` to `config/<year>.json`. Set:
   - `return_col`: the return column's name in the new CSV;
   - `index_low_window`: the date range in which the benchmark made its main low that year;
   - `prior_low_window` and `retest_window`: the main low and the later retest.
3. Run all steps with a fresh Dhan token.
4. Optional: add a one-line read per stock in `notes/<year>.json`. The build lists any stocks without one, and the page shows a summary generated from the data for those stocks.
5. The thesis, the five-step sequence, the hit rates and the scan-rule figures are computed from the data. Only the red-flag examples and the "7-Apr" retest wording in `pipeline/template.html` are written for 2025; rewrite them for the new year.

## Definitions

- **Move**: the largest rise from a low in the year to a later high in the same year.
- **Breakout**: the first close after the low above the prior 50-session high, on at least 1.5× the 50-day average volume.
- **Reclaim**: the first close above the prior 250-session high.
- **RS**: stock close ÷ benchmark close. It is used in the checklist and the relative-strength story; the chart does not draw it.
- **Excess**: the stock's daily % change minus the benchmark's daily % change.
- **Momentum burst** (blue candle, from the VCP-Tightness TradingView script): the close is more than 4% above the previous close, volume is above 1.4× its 21-day average, and the close is in the top 30% of the open-to-high range.
- **NR7 + inside bar** (fuchsia candle): the true range is the narrowest of the last 7 bars, and the bar sits inside the previous bar.
- **Industry 1M rank** (bars right under the price, toggle `1M rank`; also beside the stock name, in the legend and under each key date): computed in `pipeline/industry_rank.py` by the rules of the owner's Lens (DhanHq `other_analysis/sector_rotation`) and embedded from `inputs/industry_rank_<year>.json`.
  - *Rank*: NSE industries ordered by the equal-weight 21-session return of their members; 1 = strongest; industries with fewer than 5 members are not ranked. Members: EQ series, 30+ sessions in a row, market cap ≥ ₹300 cr, 20-day turnover ≥ ₹2 cr.
  - *No look-ahead*: a candle shows the rank at the PREVIOUS close. Solid orange = top 5, light = top third.
  - *Against Lens*: identical on the latest day (45 of 45 ranks on 28 Dec 2026, checked with Lens's own `compute.py`). On past days stocks must pass the filters on that day, and renamed stocks are followed, so a past rank can differ by a few places from one Lens works out from today's list.
  - *Limits*: today's industry map is used throughout, and stocks delisted since are left out. RELINFRA and STLTECH have no industry in Lens.
  - *Update*: `python -m winners_study.pipeline.industry_rank --year 2025` (needs the DhanHq checkout beside this repo; market files go to `cache/market/`), then `rebuild_page`. Rules test: `python -m winners_study.tests.test_industry_rank`.
- **PP VOL** (small diamond above the bar, toggle `PP`): the owner's 1-minute pocket-pivot breakout, computed in `pipeline/ppvol.py` from Dhan 1-min bars and embedded in the page (`inputs/ppvol_<year>.json`). A diamond marks each day the buy order filled.
  - *Pocket pivot*: a green 1-min bar whose volume beats every red-bar volume of the previous 20 bars. The window carries over from the previous session. Green/red is close vs open, except 09:15, which is close vs the previous day's close. VolEMA = 50-period EMA of 1-min volume, carried over. RVOL = today's cumulative volume through the bar / the average daily volume of the previous 21 sessions × 100. Only completed bars.
  - *Signal*: PP1 = first pivot from 09:16 with RVOL ≥ 1% and volume ≥ 1.5 × VolEMA. Pivots are counted from PP1. The trigger is the first pivot numbered 3 or higher with volume ≥ 90% of PP1, ≥ 2 × VolEMA and RVOL ≥ 8%. It must start before 10:00.
  - *Day filters*: skip if the previous close is > 10% above its 10-day SMA; if the day high at the trigger is > 6% above the previous close; or if the low goes more than 1% under the previous day's low before the fill.
  - *Entry*: level = day high through the trigger bar. A later bar before 10:00 trading above it fills at max(level + 1 tick, that bar's open). The limit is level + 0.15%, on the tick grid. If that bar opens beyond it, the order rests until 10:00 and fills when price comes back: at the limit, or at the open of a later bar that opens below it (`rest: 1` in the data; the hover text says so).
  - *Stop*: the day low through the trigger bar, clamped to 1.5–2.0% below the entry, rounded down to the tick; when that would pass the 2.0% cap, the first tick inside the cap.
  - *Outcome* (daily closes): RED if the entry day or any of the next 10 sessions closes below the entry; GREEN otherwise; pending until 10 sessions exist. Replay never looks past the cursor. "SL touched" is information only.
  - *Where the spec is silent, the engine follows the owner's `pp.py`*: +1 tick on the fill, the volume the 1-min bars miss is added to the 09:15 bar, the prev-low check includes the fill bar, the stop is floored to the tick (except at the 2.0% cap). Days whose 1-min bars do not match the daily bar are not traded, but stay in the 20-bar window and VolEMA.
  - *Price/volume basis*: Dhan daily prices carry every split/bonus but daily volume carries none; the 1-min bars carry some events and not others. `ppvol.py` snaps each day to the exact product of pending factors (`inputs/corp_actions_<year>.json`), so prices are on the daily basis and volume on today's share count. Days that don't snap are reported.
  - The details panel shows the stock's trade count (green/red/open), whether the breakout day was a trade, and the last trade in the 10 sessions before it. Entry and SL lines appear only while the cursor is on a PP VOL candle.
- **Volume candles** (toolbar button): each candle's width shows its volume against the 50-day average, inside its own time slot so candles never overlap. A very quiet day is a thin line; 2.5× the average or more fills the slot. The volume and index panes are hidden, and the Smallcap 250 regime stays as a strip at the foot of the chart.
- **10/20 ribbon**: shading between EMA 10 and EMA 20, green when EMA 10 is above, red when below.
- **Market regime** (on the Smallcap 250): uptrend when the close is above both EMA 10 and EMA 20, downtrend when below both, mixed otherwise. A new regime needs 2 consecutive closes; the change is marked on the confirming close (▲ uptrend, ● mixed, ▼ downtrend), and a thin ribbon under the index shows the current regime. It is computed once from the full index history, so every stock shows the same market signals.
- **Result date**: the NSE board-meeting date for that quarter's results. Where NSE has no record (e.g. MCX, which trades on BSE), the SEBI deadline (quarter end + 45 days, +60 for March) is used and marked `~Q`. The *day* move is on the result date or the next session, whichever traded more.

Winners only: there is no comparison group, so the hit rates describe what winners looked like, not how often the setup works.

## Live scan

```bash
python -m winners_study.run --year 2025 --steps live_fetch,live_scan,build   # needs a Dhan token
```

`live_fetch` downloads the last ~45 days for every NSE equity, keeps those averaging at least `live.min_turnover_cr` (₹25 cr) of daily turnover over 30 sessions, then downloads ~20 months of history for them. `live_scan` measures each stock at the latest session:

- **Breakout**: close above the prior 50-day high on ≥2× volume, in the last 10 sessions.
- **New 52w high**: in the last 20 sessions, with close > 50-day > 200-day average.
- **RS leader**: RS at a 52-week high in the last 10 sessions while price is still ≥5% below its own high.

Stocks above their 50-day average with a stage tag are scored on 9 checks: RS high, RS ahead of price, trend, near the high, breakout volume, accumulation, recent momentum burst, earnings, and market regime. The top `live.max_candidates` (40) get Screener earnings and NSE result dates. The report shows them in a "Live scan" group and table. A study stock that also appears in the scan gets a separate "(live)" entry. This is a watchlist built from the 2025 pattern, not a recommendation.


**PP columns (live table).** `PP VOL 1y`: PP VOL trades in the last ~250 sessions (green / red / still open), the green rate and the average result. `Last PP`: the latest trade. OPEN means no close below the entry yet and fewer than 10 sessions old; the cell shows the entry and fill time, the stop and its % risk, the move so far and the session count. Otherwise the cell shows GREEN or RED with the result. The header line counts the candidates with an open PP.
## Tests

```bash
python -m winners_study.tests.run_ui --year 2025          # 21 browser checks (needs node + Playwright Chromium)
python -m winners_study.tests.run_ui --only print_pdf,groups
```

Each script in `tests/ui/` drives the built report in headless Chromium. `ref_regime.py` and `ref_signals.py` recompute the market regime and the momentum-burst/NR7 dates in Python. `ref_ppvol.py` recomputes every PP VOL outcome from `inputs/ppvol_<year>.json` and the daily closes. `test_ppvol.py` checks each rule of the 1-min engine on hand-built sessions. Without `cache/`, the runner takes the index and chart data from the page itself.
