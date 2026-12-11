# InvestHub

One home for our market research: criticality gauges, the aftershock clock, volatility forecasting and sizing, fat-tail option pricing, the strategy scorecard null, the Little Big Short engine and a quantum sandbox. Each piece has a written IFF gate, and nothing touches a live decision until its gate passes.

The plan behind it, with every finding and gate verdict, is in [`docs/InvestHub_Integration_Plan.md`](docs/InvestHub_Integration_Plan.md) (version 2, 11 December 2026).

Research, not financial advice.

## Setup

```bash
pip install numpy pandas scipy numba matplotlib powerlaw pytest   # qiskit is optional
```

## Everyday commands

```bash
python3 -m investhub refresh          # rebuild cards, gates, regime tags and dashboard/data.js
python3 -m investhub gates            # print every gate verdict
python3 -m investhub card GFI.csv --name "Gold Fields" --stock   # card for any daily price CSV
python3 -m investhub clock 45         # activity left 45 minutes after a BTC shock
pytest tests                          # 27 Python tests
cd js && npm test                     # 13 JavaScript tests (Node 18+)
```

Open `dashboard/index.html` in a browser for the risk desk. It reads `dashboard/data.js`, which `refresh` writes.

`card` accepts Yahoo Finance downloads, Bloomberg exports and Sharenet CSVs (it detects day-first dates); it needs at least 300 rows.

## Simmer Mode

`js/simmerMode.js` replaces Simmer Mode's fixed sit-out timers with the aftershock clock (gate signed off 11 Dec 2026):

```js
import { createSimmerClock, legacyLevels } from './simmerMode.js';
const simmer = createSimmerClock({ table: INVESTHUB.clock.table, omori: INVESTHUB.clock.omori, maxActivity: 2 });
simmer.onBar(candle.closeTime, candle.close);          // every closed 1-minute candle
if (simmer.canTrade(Date.now())) { /* existing entry logic */ }
simmer.recordShock({ time: fomcTime, kind: 'fomc' });  // scheduled news
simmer.setThreshold(legacyLevels(simmer.clock)[30]);   // same wait as the old 30-minute timer
```

`simmer.status(now).label` gives the line to show, and `simmer.journal(now, decision)` gives a row for the paper journal. The clock decides when Simmer Mode may trade, not whether a trade has an edge.

## Data

The zip includes the daily CSVs in `data/` but not the 1-minute files (`data/*.npz`), which are large. Rebuild them from the public Bitstamp minute data (github.com/ff137/bitstamp-btcusd-minute-data):

```bash
python3 -I studies/prep_btc.py <historical.csv.gz> <updates.csv> data
python3 -I studies/prep_btc_1min.py <historical.csv.gz> <updates.csv> data
```

The S&P 500 monthly file (Shiller, via datahub) goes in `data/spx_monthly.csv`, and the VIX daily file in `data/vix_daily.csv`.

## Studies

Each script prints its usage in its header. Outputs go to `results/`, charts to `assets/`.

| Script | Section of the plan |
|---|---|
| `run_btc_study.py data/btc_daily.csv results` | 2.3, 6.3: BTC tails and LPPLS back-test |
| `run_spx_monthly.py data/spx_monthly.csv results` | 6.4: S&P 500 monthly |
| `run_omori.py data/btc_1min_2023.npz results` | 6.5: aftershock decay |
| `run_aftershock_gate.py data/btc_1min_2023.npz results` | 6.6: clock gate on measured activity, the superseded Omori-exponent test, n tercile test |
| `run_lognormal.py data/btc_1min_2019.npz data/vix_daily.csv results` | 2.5: volatility is log-normal |
| `run_sandpile.py results` | 4: sandpile and forced sellers |
| `run_fragility.py data/btc_1min_2019.npz results` | 6.7: fragility gauges |
| `run_volatility.py data/btc_1min_2019.npz data/btc_daily.csv results` | Log-volatility forecaster and floor gates |
| `run_desk_tools.py data/btc_daily.csv data/btc_1min_2019.npz results` | Pricing panels, Kelly, scorecard, quantum, game checks |
| `make_charts.py`, `make_charts2.py`, `make_charts3.py` | The charts in `assets/` |

## Layout

```
investhub/   the package (one module per plan item; see the kit table in the plan, section 11)
js/          browser modules for the terminal: aftershockClock, simmerMode, sizing, fatTail, littleBigShort
studies/     research scripts that produce results/ and assets/
tests/       pytest suite and the JS fixture builder
results/     JSON and CSV outputs; investhub_state.json holds the latest state
dashboard/   the risk desk page
labs/        offline copy of the Sandpile criticality lab
docs/        the plan (v2) and v1 for reference
```

## Gate status (11 December 2026)

| Gate | Verdict |
|---|---|
| LPPLS gauge into the live risk dial | FAIL (held-out lift 0.84, needed 1.5) |
| Aftershock clock, measured-activity test | PASS, signed off 11 Dec 2026 |
| Aftershock clock, original Omori-exponent test | SUPERSEDED (failed: p ranges 0.68 to 1.75 by year) |
| Log-volatility forecaster | PASS |
| Volatility floor in sizing | PASS |
| JSE run-up check | BLOCKED (needs JSE CSVs) |
| Fragility card | BLOCKED (needs positioning feeds) |
