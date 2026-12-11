# InvestHub: power laws, criticality and the integration plan

Prepared 10 December 2026 for Melusi; **version 2, 11 December 2026.** Research, a working package, and the plan for plugging it into our market projects. Version 1 added the log-normal, sandpile and fragility research (sections 2.5, 4.1 to 4.3 and 6.7) and the [Sandpile criticality lab](https://claude.ai/artifact/TodGBKcvt6RyfNSFV5UgY9); the [Criticality lab](https://claude.ai/artifact/Qt8CXXjY3UmcYtyR3tLgqg) followed for Sasol on the JSE.

**What changed in version 2.** InvestHub is now a real Python package with JavaScript ports for the terminal (section 0.5). Every study was rerun on fresh Bitstamp data to 10 December 11:35 UTC and reproduces version 1. Every gate in section 6.6 was run: three pass, two fail, two are blocked on data, and one failure led to a replacement gate that passes; you signed it off on 11 December, so the aftershock clock is cleared to replace Simmer Mode's fixed timers. Two ideas from version 1 were tested and dropped: stretching Simmer Mode's wait when n is high (section 6.7), and the claim that normal t-tests let lucky strategies through (section 0.5). The duplicate rows in section 7 are merged, and every row now has a status. The latest numbers are on the [InvestHub risk desk](https://claude.ai/artifact/BvSqVF9E5e4qNu5jsLtTpA) page.

**How I read "InvestHub".** I couldn't find InvestHub by that name in our past chats, memory, Drive or repos. So this plan treats InvestHub as the one home for all our market work: the BTC trading terminal (the V8.x detector, Greeks Desk and Simmer Mode), the quantum tool, the JSE studies, the momentum acceleration work, the strategy scorecard, Little Big Short and the macro frameworks. If InvestHub means something narrower, tell me and I'll re-point the plan.

This is research, not financial advice. I'm not a licensed advisor, and none of the gauges below says what to buy or sell.

---

## 0. The one-page version

**Prices don't move on a bell curve, and the fix isn't log-normal.** Finance already treats prices as log-normal: that's the Black-Scholes assumption. Where it breaks is one level down. The *changes* in log prices (returns) are not normal. Their tails follow a power law: the chance of a move bigger than *k* standard deviations falls roughly like *k*⁻³ (the "cubic law"), while the bell curve says it falls like e^(−k²/2). Far out in the tail, that gap is thousands to millions of times.

**Our own measurement.** On BTC since 2015 the tail exponent comes out at about 3.1: the same cubic law found in stocks. Days beyond four standard deviations happened 26 times, where a normal curve expects 0.3. Days beyond five: 8 against 0.0025, a factor of about 3,200. Daily falls of 15% or more: 8 against 0.008.

**The industry already prices some of this.** The options "smile" is the market patching Black-Scholes: out-of-the-money puts trade at higher implied volatility to pay for fat left tails. In September 2026 the Cboe SKEW index sat at 148 to 154 while the VIX was near 15. In plain terms, traders were paying for roughly a 15% chance of a two-sigma drop within a month, against 2.3% under log-normal, while ordinary at-the-money volatility was cheap. Banks moved their capital rules from 99% Value at Risk to 97.5% Expected Shortfall for the same reason.

**Where the normal curve still rules, and fails.** Retail tools, portfolio maths built on the Sharpe ratio, correlation models that assume calm, long-horizon compounding, single-stock upside tails, leverage cascades, and markets with thin options (most JSE names and the rand). Those gaps are where InvestHub can be useful.

**Criticality.** Near a phase change, physical systems show power laws everywhere. Sornette's LPPLS model reads a bubble the same way: price grows faster than exponentially, with speeding-up wiggles, toward a critical time *t_c*. We built that gauge and tested it.

**Where the log-normal really fits: volatility.** On Bitcoin from 2019 to 2026, daily *volatility* is almost exactly log-normal, and once you divide each day's return by that day's volatility the fat tails disappear: excess kurtosis drops from 21 to about zero, and days beyond four standard deviations go from 16 to none. So your instinct holds, one layer down. Prices are log-normal, volatility is log-normal, returns are normal *given* the volatility, and mixing those last two creates the fat tails. A normal-log-normal mixture fits BTC's daily returns better than a Student-t, and in the far tail the data bend away from a pure power law toward a log-normal (p < 0.001 on the Clauset test). Treat the cubic law as a strong working range, not an infinite law.

**Criticality as a sandpile.** In our sandpile, one grain dropped on the same spot did nothing 55% of the time and toppled more than 1,000 cells 12.5% of the time. The average damage of a single grain rose from 0.04 cells to 720 as the pile loaded up. Markets have the same structure through forced sellers (stops, margin calls, liquidations): a push gets multiplied by about 1/(1 − n), where n is how many new forced sales each forced sale sets off. The [Sandpile criticality lab](https://claude.ai/artifact/TodGBKcvt6RyfNSFV5UgY9) lets you play with both.

**When does a little move do a lot of damage?** On Bitcoin, price-only fragility gauges didn't tell us in advance. The self-excitation number n mostly describes shaking already under way, and price impact and follow-through added nothing. What held in both halves of the sample is the volatility paradox: after the calmest fifth of weeks, the next week's biggest move topped twice what volatility implied 24% of the time, against 4% after the wildest weeks. Calm is where risk models under-size the danger. The pile's real load sits in positioning data (open interest, funding, liquidation levels, options gamma), which is the next feed to add.

**Today's answer to "has anything hit criticality?"** The big one already happened. The AI trade's critical point looks to have been early October 2026. Our monthly LPPLS read on the S&P 500 sat between 0.40 and 0.48 from May to October, with the predicted critical time closing in on September and October. The index made its record on 7 October. Reuters' Jamie McGeever dates the boom's peak to early October and flags a break below the 200-day average on 17 November, and by 1 December the semiconductor index was about 45% off its high and Nvidia about 40%. Bitcoin peaked earlier, on 6 October 2025 near $126,000, without the bubble signature: our gauge never saw a faster-than-exponential path into that top. It bottomed at $41,067 on 5 December, 67% down, and the gauges now show a weak capitulation pattern rather than a bubble. Its self-excitation number n was 0.87 on 9 December and 0.86 on 10 December, in the 93rd to 94th percentile since 2019: the pile is still avalanching after the 3 to 5 December crash.

Among the names I could check, nothing large is in a clean faster-than-exponential climb today. The live movers are news shocks from the 2 December encryption warning: cybersecurity names up 15 to 16% in a day, and Anthropic's new shares up 48% from their listing price in two weeks. They're too young for LPPLS and behave more like aftershocks than slow-building bubbles, so they go on the watchlist.

**Does the gauge work?** Partly. On BTC it flagged the 2017 and early-2021 blow-offs months ahead but missed both peaks of this cycle, and overall its warnings were followed by big falls no more often than BTC's (high) base rate. On the S&P 500 the monthly read looks more useful. So it goes in as one input to a risk dial, behind a test, not as a timing signal.

**The quickest win is Simmer Mode.** After 248 large BTC shocks since 2023, excess volatility died away like Omori's aftershock law for earthquakes (exponent about 0.94). Waiting 30 minutes still leaves activity at 2.6 times normal; 90 minutes leaves 1.8 times. Each doubling of the wait cuts the excess by roughly a third to a half, and there's no point where it suddenly goes quiet. That turns Simmer Mode's sit-out window into a dial with a known price. *Version 2:* the measured curve is steady from year to year, but the fitted Omori exponent is not (0.68 to 1.75), so the original gate fails. The clock now runs on the measured curve, under a replacement gate that passes and was signed off on 11 December (section 6.6).

---

## 0.5 What's built, and what the gates say (11 December 2026)

**The package.** `investhub/` holds one module per piece of the plan; `js/` holds the parts the browser terminal needs; `python3 -m investhub refresh` rebuilds every card, gate and the dashboard data in one go. There are 27 Python tests and 9 JavaScript tests, and all of them pass. The kit table in section 11 lists every file.

| Plan item | Module | State |
|---|---|---|
| Criticality gauges (6.1) | `investhub/tails.py`, `lppls.py`, `gauges.py` | Built; the kit's `criticality.py` now just re-exports them |
| Aftershock clock (6.5) | `investhub/aftershock.py`, `js/aftershockClock.js` | Built; runs on the measured curve; **gate passes, signed off 11 Dec**: cleared to replace the fixed timers |
| Aftershock intensity n (6.7) | `investhub/hawkes.py` | Built; live n is on the card |
| Log-volatility forecaster | `investhub/volatility.py`, `js/sizing.js` | Built; **gate passes** |
| Volatility floor in sizing | `investhub/volatility.py`, `investhub/sizing.py`, `js/sizing.js` | Built; **gate passes** |
| Tail-aware Kelly | `investhub/sizing.py` | Built |
| Fat-tail pricing panel (Greeks Desk) | `investhub/pricing.py`, `js/fatTail.js` | Built: Black-Scholes, Student-t, Merton jumps, log-normal volatility, BTC history |
| Strategy scorecard null | `investhub/scorecard.py` | Built; still needs the company list and annual reports |
| Regime tags (V8.x, no-gap) | `investhub/regime.py` | Built; still needs the V8.x trade log to tag |
| Criticality and trading cards | `investhub/card.py` | Built; BTC and S&P 500 cards in `results/cards.md`; any CSV with `python3 -m investhub card file.csv` |
| Little Big Short engine | `investhub/game.py`, `investhub/sandpile.py`, `js/littleBigShort.js` | Built and checked against real BTC statistics |
| Quantum sandbox | `investhub/quantum.py` | Built; Qiskit simulator matches theory; IBM hardware needs your account |
| IFF gates (6.6) | `investhub/gates.py` | All run; see below |
| Dashboard | `dashboard/index.html` | [InvestHub risk desk](https://claude.ai/artifact/BvSqVF9E5e4qNu5jsLtTpA) |

**Gate verdicts.**

| Gate (section 6.6) | Verdict | Evidence |
|---|---|---|
| LPPLS gauge into the live risk dial | **FAIL** | Held-out weeks (2021 on): 33 signal weeks, followed by a 20%+ fall 33% of the time against a 40% base rate (lift 0.84; needed 1.5). Before 2021 the lift was 1.08. The gauge stays on the card as description only. |
| Original clock gate: Omori p between 0.8 and 1.1 everywhere | **FAIL; superseded 11 Dec** | p = 1.75 in 2023, 0.68 in 2024, 0.79 in 2025, 0.95 in 2026; 1.40 for the 17 scheduled releases. Bootstrap ranges are wide (2026: 0.61 to 1.71), much wider than the standard errors suggested. |
| Aftershock clock replaces fixed timers, on measured activity (activity after 30, 60, 90 and 240 minutes within ±20% of the pooled curve, every year) | **PASS, signed off 11 Dec** | Largest yearly gaps: 2023 +11%, 2024 −13%, 2025 +10%, 2026 +7%. The exponent wanders because p and c trade off in the fit, not because the decay itself changes. |
| Log-volatility forecaster scales signals | **PASS** | Out of sample from 2023: R² in logs 0.34 against 0.09 for a 30-day standard deviation; QLIKE 0.30 against 0.42; days beyond four forecast standard deviations 0.42% against 0.97% |
| Volatility floor in sizing | **PASS** | Calm weeks whose result topped twice the risk budget: 37% → 9%. Every week: 16% → 8%. Realized risk against target: 1.82× → 1.15× |
| Run-up check on the JSE screen | **BLOCKED** | Needs daily JSE CSVs and the list of blow-up dates |
| Fragility card in the risk dial | **BLOCKED** | Needs positioning feeds (open interest, funding, liquidations, options by strike); Deribit and the exchanges aren't reachable from this workspace |
| Retirement rule | **Too few signals** | No LPPLS signal weeks in the last 52; the rule needs at least 8 before it can judge |

**New findings from the build.**

- **Today's volatility forecast:** 4.8% a day for BTC (94% a year), against a long-run median of 2.9%. The HAR weights are 0.48 on yesterday, 0.35 on the past week and 0.08 on the past month.
- **Stretching the sit-out when n is high doesn't help.** We split the 248 shocks by n at the time. High-n shocks didn't decay any slower (activity after 60 minutes 2.13 against 2.18 for low n; after 240 minutes 1.33 against 1.46). The idea is dropped; n stays on the card as a label.
- **Deep BTC puts are worth several times their Black-Scholes price.** With every model held to the same variance (63% a year, 30 days, spot $48,123), a put struck at 60% of spot is worth $4.40 by Black-Scholes, $20.0 by BTC's own history (4.6×), $19.1 under a Student-t and $9.8 with Merton jumps. At 70% of spot, history is worth 59% more. At the money, Black-Scholes slightly *over*-prices (about 3 to 4%). At today's forecast volatility, the 60% put is $115 by Black-Scholes against $159 by history.
- **Tail-aware Kelly roughly halves leverage.** On the 200-day-average rule (2,603 days since 2015), normal Kelly says 2.23×; on the lower confidence bound with fat-tailed draws, 1.46×. Odds of halving the account within 500 days: 41% at capped normal Kelly, 22% at tail-aware, 3% at half tail-aware.
- **Normal t-tests weren't fooled by lucky strategies here.** Of 200 random-sign strategies on BTC, 1.5% passed a t-test at 5% and 1% passed the block bootstrap. The bootstrap is still the honest null for overlapping or fat-tailed returns, but version 1 overstated the gap. The 200-day rule itself passes both (Sharpe 1.48, 90% range 0.80 to 2.17).
- **Quantum amplitude estimation beats Monte Carlo per oracle call, on a simulator.** For P(BTC daily drop > 10%) = 1.03%, with 13,300 oracle calls, the error was 0.00034 against 0.00083 for Monte Carlo; classical sampling needed about 86,800 draws to match. Qiskit's circuits agree with the numpy simulation exactly. On today's real hardware, noise would erase the edge: this is a learning bench.
- **The Little Big Short engine produces the real statistics without scripted events:** tail exponent 3.4, kurtosis 5.3, about 9 days beyond four standard deviations per decade (a normal curve expects 0.16), and the volatility paradox (48% surprise after calm weeks, 5% after wild ones, against 51% and 5% on real BTC by the same measure).
- **Regimes since 2015:** normal 49% of days, calm 20%, bubble up 13%, wild 8%, after a shock 6% (minute data only from 2023), bubble down 5%. The latest tag is *wild*.

![The decay curve is steady; the fitted exponent is not](../assets/aftershock_stability.png)

![Volatility forecast and the floor backtest](../assets/vol_forecast_floor.png)

---

## 1. What sits inside InvestHub

| Component | What it is | Where it stands | From |
|---|---|---|---|
| BTC 5-minute detector | Browser signal detector and simulator on 5-minute candles | V8.7 live on paper; V8.8 planned around the successive-prediction effect | BTC project, Sep to Dec 2026 |
| Greeks Desk | Delta, gamma and vega replay of a short-call book | Built; delta-gamma-vega hedge gave about a 10× flatter P&L path | BTC project |
| Simmer Mode | Post-news trading once volatility settles | Spec, JavaScript module and 28 tests delivered 8 Dec; nothing has shown an edge yet; paper call planned around the 9 Dec Fed decision | 8 Dec chat |
| No-gap candles study | Whether open = previous close carries signal | Small-gap sign predicted direction in 2025–26 (51.4%, z = 7.8) but barely in 2023–24; three questions still open | 28 Nov chat |
| Determinism framework | Rules for using signals: predict the shape, not the path; gate on local predictability; size for one path | Saved; V8.8 experiment queue lives in the project doc | 1 Dec chat |
| Quantum tool | IBM Quantum free plan plus an MCP wrapper so Claude can call it | Planned | 4 Dec chat |
| Triangular arbitrage scanner | Paper logger of FX triangle gaps via the IBKR API | Suggested; not started | 29 Nov chat |
| Overnight effect ("vampire method") | Close-to-open returns on the JSE Top 40 / STX40, in R | Starter script exists; costs only applied to one leg; Bloomberg CSV loader still to write | 7 Oct chat |
| Momentum acceleration | MACD histogram, 50/200-day gap and its first and second derivatives | Method taught; waiting on a Gold Fields CSV | 17 Nov chat |
| Golden streak distribution | Whether up/down streak lengths follow a geometric law | Built as a widget; waiting on a JALSH CSV to fit *p* | 29 Nov chat |
| JSE performance study | Growth vs value on the JSE, 31 Jul 2023 to 31 Jul 2026 | Value screen plus quality filter chosen; portfolio construction was the last open section | Group project |
| Strategy scorecard | Score annual-report strategies as hit or miss, then test against noise | Idea stage | 17 Nov chat |
| Little Big Short | Market game with fat tails, foreshadowed black swans, index raids | Design notes | 17 Nov chat |
| Bitcoin Cycle Check | Four-year cycle, bottom window, scenarios | Doc dated 3 Dec | 3 Dec doc |
| SA macro landscape and budgeting tool | Tax CDF against indices; log-scale income tiers | Waiting on SARS bracket tables and the Stats SA IES PDF | Nov chats |

---

## 2. Power laws in prices: what's actually true

### 2.1 Three shapes, in plain words

- **Normal (bell curve).** Big surprises are vanishingly rare. A five-sigma fall should happen about once in 14,000 years of trading days.
- **Log-normal.** Take a normal variable and exponentiate it. Prices can't go below zero and can double or triple. Black-Scholes assumes prices are log-normal, which means it assumes returns are normal. All its moments are finite.
- **Power law.** P(move > x) ≈ C·x^(−α). There's no typical scale: a move twice as big is only 2^α times rarer. With α near 3, the variance exists but the fourth moment (kurtosis) does not, which is why kurtosis estimates on market data never settle down.

So your instinct is right, with one adjustment: life moves on log-normal *levels* driven by power-law *shocks*.

### 2.2 The facts that hold up across markets

| Regularity | What it says | Evidence |
|---|---|---|
| Cubic law of returns | Tail exponent of returns α ≈ 3, from minutes to a few days, for individual stocks and indices | Gabaix, Gopikrishnan, Plerou and Stanley (2003) |
| Volume and trades | Trading volume tail α ≈ 1.5; number of trades α ≈ 3.4 | Gabaix et al. (2003) |
| Volatility clustering | Big moves follow big moves; the memory in absolute returns decays slowly, like a power law | Cont (2001) |
| Aftershocks | After a crash, the rate of large moves fades like Omori's law for earthquakes, as a power of time (we measure p ≈ 0.94 on BTC below) | Lillo and Mantegna (2003) |
| Leverage effect | Falls raise volatility more than rises do | Cont (2001) |
| Slow return to normal | Monthly returns look more normal than daily ones, but slowly | Cont (2001) |
| Winner-take-most | About 4% of US listed stocks created all the net wealth over T-bills from 1926 to 2016; most single stocks lost to T-bills | Bessembinder (2018) |

A warning on method: telling a power law apart from a log-normal in the tail takes care. Clauset, Shalizi and Newman (2009) show that fitting a straight line on a log-log plot is not enough; you need maximum likelihood, a chosen cut-off and a comparison test. InvestHub should do it their way.

### 2.3 Our own measurement on BTC (Bitstamp, daily, 2015 to 9 Dec 2026)

4,361 daily log returns; daily volatility 3.5%.

| Measure | BTC, observed | What a normal curve expects |
|---|---|---|
| Tail exponent, both tails (Hill, top 5% of days) | 3.1 (rough 90% range 2.8 to 3.4) | No power tail at all |
| Falls tail / rises tail | 2.8 / 3.5 | Equal |
| Days beyond 3σ | 78 | 11.8 |
| Days beyond 4σ | 26 | 0.28 |
| Days beyond 5σ | 8 | 0.0025 |
| Days beyond 6σ | 3 | 0.0000086 |
| Daily falls of 10% or more | 45 | 5.6 |
| Daily falls of 15% or more | 8 | 0.008 |
| Daily falls of 20% or more | 2 | 0.0000005 |

Three things stand out. BTC's exponent of about 3 is the cubic law, the same number as stocks, which hints that the law comes from how markets work rather than from what's traded. The falls tail (2.8) is fatter than the rises tail (3.5): crashes are more extreme than melt-ups. And the estimate wobbles between 2.6 and 4.1 depending on how many extreme days you include, which is normal for the Hill method and why InvestHub should show the whole Hill plot rather than one number. (The 90% range comes from a simple bootstrap, which understates the real uncertainty because big days cluster.)

![How often BTC moves k standard deviations in a day](../assets/btc_tails.png)

### 2.4 What the cubic law does to the odds

Probability of a move larger than *k* standard deviations, either direction, normal against a Student-t with three degrees of freedom (a clean stand-in for the cubic law), both scaled to the same volatility:

| Move bigger than | Normal | Cubic-law tail | Times more likely |
|---|---|---|---|
| 2σ | 4.6% | 4.1% | 0.9× |
| 3σ | 0.27% | 1.4% | 5× |
| 4σ | 0.0063% | 0.62% | 97× |
| 5σ | 0.000057% | 0.32% | about 5,600× |
| 6σ | 0.0000002% | 0.19% | about 960,000× |

Look at the 2σ row: the fat-tailed curve has slightly *fewer* moderate moves. The probability shifts to the quiet middle and to the extremes, which is exactly why fat tails hide in calm data.

That's the whole story of 1987, 2008 and 3 December 2026 in one table: a model can match the everyday volatility perfectly and still be wrong by a factor of thousands on the days that matter.

### 2.5 Where the log-normal fits better: volatility

Your question was whether a log-normal describes fluctuations better than the normal curve. The useful answer: yes, but in the volatility, not in the returns. We measured each day's realized volatility from 5-minute BTC returns (2,899 full days, 1 January 2019 to 8 December 2026) and tested four things.

![Daily volatility is log-normal, and returns are normal once divided by it](../assets/lognormal.png)

**1. Volatility is log-normal.**

| Measure | Skew | Excess kurtosis | Jarque-Bera (0 = normal) |
|---|---|---|---|
| Raw daily returns | −1.17 | 21.1 | 54,347 |
| Daily realized volatility | 3.73 | 31.1 | 123,679 |
| Log of daily realized volatility | 0.04 | 0.89 | 96 |
| Daily return ÷ that day's realized volatility | 0.15 | −0.15 | 13 |

Take logs and volatility becomes nearly a bell curve. The same holds for the US market's fear gauge: from 1990 to 2026 the VIX has skew 2.2 and excess kurtosis 8.8, while log VIX has 0.67 and 0.54.

**2. Returns are normal once you divide by the day's volatility.** Raw BTC returns had 16 days beyond four standard deviations and 4 beyond five; a normal curve expects 0.2 and 0.002. After dividing each day by its own volatility there were none. The tails come out slightly *thinner* than normal, an expected side effect of measuring volatility on the same day. Andersen, Bollerslev, Diebold and Ebens (2001) found the same for US stocks.

**3. A normal-log-normal mixture fits best.** This is Clark's (1973) idea: returns are normal shocks whose size is set by a log-normally varying volatility.

| Model for daily returns | Log-likelihood | AIC (lower is better) |
|---|---|---|
| Normal | 5,799 | −11,595 |
| Student-t (2.5 degrees of freedom) | 6,222 | −12,437 |
| Normal-log-normal mixture | 6,241 | −12,476 |
| Normal, if you knew each day's volatility in advance | 6,907 | (a ceiling, not a forecast) |

The mixture beats the Student-t by 39 AIC points with the same number of parameters. Its fitted spread of log-volatility (0.63) sits close to what we measure directly (0.55). And the last row shows the prize: almost all the non-normality is volatility, so a good volatility forecast is worth more than any fat-tailed distribution.

**4. The far tail bends like a log-normal.** Following Clauset, Shalizi and Newman (2009), we fitted a power law to the largest moves and tested it against alternatives:

| Data | Power-law exponent (tail size) | Against a log-normal | Against a power law with a cut-off |
|---|---|---|---|
| Daily absolute returns | 2.99, above 3.2% (628 days) | Log-normal fits better (R = −3.8, p = 0.0001) | Cut-off fits better (R = −2.9, p < 0.001) |
| Hourly absolute returns | 2.96, above 0.72% (10,015 hours) | Log-normal fits better (R = −10.0, p < 0.001) | Cut-off fits better (R = −8.6, p < 0.001) |

The exponent of about 3 is the cubic law again, but statistically the tail curves away from a pure power law. A sensible split of duties: describe and forecast with the log-normal-volatility model, and stress-test with the power law, because it is the more conservative way to extrapolate beyond the worst day on record.

**Bonus: volatility is "rough".** Changes in log-volatility scale with a Hurst exponent H ≈ 0.09 (0.08 to 0.10 across moments), close to the 0.1 that Gatheral, Jaisson and Rosenbaum (2018) found for equity indices. Rough means volatility jitters violently at short horizons yet remembers for a long time: the correlation of log-volatility with itself is 0.71 a day apart, 0.38 twenty days apart and still 0.15 a year apart. That's why vol clusters, and it's the property the newest option-pricing models (rough volatility) are built on.

**What to do with it:** model returns as normal shocks times a log-normal, rough, persistent volatility; forecast volatility in logs; and keep the power law for stress tests.

---

## 3. How the industry already prices power laws

**1. The volatility smile.** After the 1987 crash, S&P 500 options stopped fitting one Black-Scholes volatility. Traders kept the formula as a quoting language and let the volatility number vary by strike: out-of-the-money puts carry higher implied volatility (Rubinstein, 1994). The smile is the market's patch for fat tails and the leverage effect.

**2. The SKEW index.** Cboe's SKEW reads the S&P 500 tail from out-of-the-money options. 100 means log-normal tails. Cboe's own mapping:

| SKEW | Priced chance of a 2-sigma fall in 30 days | Priced chance of a 3-sigma fall |
|---|---|---|
| 100 | 2.30% | 0.15% |
| 115 | 6.35% | 1.04% |
| 130 | 10.40% | 1.92% |
| 145 | 14.45% | 2.81% |

What it read around this year's peak (Saxo options briefs):

| Date | SKEW | VIX | S&P 500 20-day realised vol | The brief's words |
|---|---|---|---|---|
| 11 Sep 2026 | 154.49 | 15.84 | 8.8% | "Vol collapses, skew climbs" |
| 18 Sep 2026 | 148.10 | 14.81 | 9.1% | "Cheap at the money, dear in the tail" |
| 30 Nov 2026 | 148.46 | 21.96 | 31.27% | "One-day fear fades, the week stays priced" |

Calm surface, nervous wings: about three weeks before the 7 October record, the options market was already paying up for a crash while everyday volatility was cheap. Since then realised volatility has blown past implied.

**3. Models built for fat tails.** Jump-diffusion (Merton, 1976), stochastic volatility (Heston, 1993), local volatility and Lévy-process models are the industrial versions of "returns have fat tails and clustering". Desks calibrate them to the smile.

**4. Risk rules.** Basel's market-risk standard replaced 99% Value at Risk with 97.5% Expected Shortfall, which averages the losses beyond the cut-off instead of ignoring how bad they get (Basel Committee, 2019). Extreme value theory, the Hill estimator included, is standard kit in bank risk teams.

**5. The insurance premium.** Index puts are, on average, *expensive*: they lose money most of the time and pay hugely in crashes (Coval and Shumway, 2001; Bondarenko, 2014). So on the S&P 500 the tail isn't ignored. It's priced, often richly. The mispricing hunt has to happen elsewhere.

### Where the normal curve still fails to price it

| Gap | Why it's mispriced | What InvestHub can do |
|---|---|---|
| Retail tools and robo-advisers | Mean-variance, Sharpe ratios and "95% VaR" on normal assumptions understate drawdowns | Show the fat-tail version next to every normal number |
| Single-stock upside tails | Momentum, meme and new-listing names can run far past what a normal model allows | Right-tail and run-up gauges per stock |
| Correlation in a crash | Assets that look independent fall together; the Gaussian copula behind 2008's CDO models missed this | Measure tail dependence, not just correlation |
| Long-horizon compounding | Fat tails plus compounding make the typical outcome worse than the average; most single stocks lose to T-bills (Bessembinder) | Median-path projections, not mean-path |
| Leverage cascades | Forced selling turns a fall into a crash: on 3 Dec 2026, $1.79 bn of crypto positions were liquidated in 24 hours, 90% of them longs, $944 m in one hour | Liquidation-aware stops and size limits |
| Thin options markets | Most JSE single stocks and the rand have few listed options, so nobody publishes a tail price | A tail-price estimate from history: a product idea for Melusi Brokerage |
| Position sizing | Kelly on normal assumptions oversizes | Size on the lower confidence bound with fat-tailed returns (already a determinism rule) |

---

## 4. Criticality: reading a bubble as a critical point

In physics, as a system nears a phase change (water to steam, a magnet losing its field), small local influences line up, the reach of those links grows without limit, and power laws show up everywhere. Markets have the same ingredients: imitation, trend following, leverage and new issuance feed on themselves. Sornette and colleagues model the result as a **log-periodic power law singularity (LPPLS)**:

```
ln p(t) = A + B·(tc − t)^m + C1·(tc − t)^m·cos(ω·ln(tc − t)) + C2·(tc − t)^m·sin(ω·ln(tc − t))
```

- **tc** is the critical time, where the fitted path would blow up. It's the most likely end of the regime, not a crash date.
- **m** (between 0 and 1) sets how sharply growth accelerates. **B < 0** means a bubble going up; **B > 0** means an accelerating fall (a "negative bubble", often near a capitulation low).
- **ω** sets the speed of the wiggles, which bunch up as tc nears.

One fit means little. The **confidence indicator** fits many windows that all end today and reports the share that pass sanity filters (Sornette et al., 2015; Shu and Zhu, 2019).

Three companion gauges come from the same physics:

- **Faster-than-exponential growth.** Exponential growth is a straight line on a log chart. Curving upward means the growth rate itself is rising, which is the bubble signature and the formal version of your "acceleration" idea.
- **Critical slowing down.** Near a tipping point, systems bounce back from small shocks more slowly, so autocorrelation and variance creep up (Scheffer et al., 2009).
- **Reflexivity.** Filimonov and Sornette (2012) used Hawkes processes to measure what share of price moves are triggered by earlier moves rather than by news. A share near 1 means the market is close to critical.

And one from economics: Greenwood, Shleifer and You (2019) found that price run-ups of 100% or more over two years carry a much higher chance of a crash, especially with rising volatility, heavy share issuance, young firms and an accelerating path, though they don't reliably predict lower average returns.

**Honest limits.** LPPLS fits are noisy and tc estimates jump around. Shu and Zhu found daily LPPLS on Bitcoin gave no useful read through the 2017–18 swings, and reported no out-of-sample hit rates. Outside shocks (Covid in 2020, the April 2025 tariff crash, this month's encryption scare) aren't bubbles bursting from inside, so no bubble model sees them coming.

### 4.1 Self-organized criticality: the sandpile

LPPLS treats a bubble as a run-up to one critical moment. Per Bak's sandpile describes a second kind of criticality, one a system drifts into by itself and then lives in (Bak, Tang and Wiesenfeld, 1987). Drop sand grain by grain on a table. Each cell holds up to three grains; a cell with four topples, passing one grain to each neighbour, which can make them topple too, and grains falling off the edge are lost. Fed slowly, the pile organises itself into a critical state where one more grain can do anything from nothing to a pile-wide avalanche.

![Sandpile avalanches and damage per grain](../assets/sandpile.png)

What our 64×64 run shows:

- **Avalanches of every size, with no typical one.** Over 200,000 grains in the critical state, 56% caused no avalanche at all. When one happened, the median size was 29 cells; 1% of grains toppled more than 3,000 cells, and the biggest toppled 21,629. Sizes follow a power law with slope about −1.07 across nearly three orders of magnitude, until the table's edges cut it off.
- **The same action, completely different results.** We dropped one grain on the same centre cell in 400 different moments of the same critical pile: 55% did nothing, 23% toppled more than 100 cells, 12.5% toppled more than 1,000 and the worst toppled 9,635. Nothing about the grain differed. Only the pile's hidden state did.
- **The state decides the damage.** On piles loaded to different levels, the average damage of one added grain was 0.04 cells at one grain per cell, 6.2 at two, 38 at 2.125 and 720 at 2.2. A slowly fed pile settles right at the steep part of that curve, around 2.1. The share of cells one grain from toppling (the red cells in the lab) is the visible meter: about 43% in the critical state.

The lesson for InvestHub is the one you put into words: the question isn't how hard the push is, it's how loaded the system is. And because the critical state is where the system ends up on its own, calm stretches aren't safe stretches. They're often where the load builds.

### 4.2 The market sandpile: forced sellers and the 1/(1 − n) multiplier

In markets the grains are positions that must be sold if the price reaches a level: stop losses, margin calls, crypto liquidations, covenant breaches, risk-limit cuts. A small fall triggers some forced sales; each sale pushes the price down a little more, which triggers more. If each forced sale sets off n more on average, the total move is the push times about 1/(1 − n), and n itself is roughly:

```
n ≈ (forced selling triggered per 1% fall) × (price impact per unit of selling)
  = how crowded the positions are near the price × how thin the market is
```

The same 0.5% push in our toy (200,000 traders, thresholds spread below the price):

| Branching number n | Total fall | Multiplier |
|---|---|---|
| 0.3 | 0.7% | 1.4× |
| 0.5 | 1.0% | 2.0× |
| 0.8 | 2.2% | 4.4× |
| 0.9 | 3.2% | 6.4× |
| 0.95 | 4.0% | 8.0× |
| 1.05 | 6.2% | 12.3× |

The multipliers sit a little under 1/(1 − n) at the high end because the crowd of thresholds thins out as the price falls. Now bunch a fifth of the stops just under a round number 2% below the price, with a modest n of 0.5: a 0.5% push becomes a 1.0% fall, but a 1.0% push becomes a 6.2% fall, because the doubled move reaches the cluster and sets it all off. The same kind of push, a completely different result, depending on where the thresholds sit.

### 4.3 Where to expect criticality in markets

Put the two ideas together and the places to watch are wherever forced, one-directional selling clusters and liquidity is thin:

- **Leverage and liquidation levels.** Crypto perpetuals, margin loans and leveraged ETFs. The 3 December BTC drop saw $1.79 bn liquidated in 24 hours, $944 m of it in one hour.
- **Stops bunched at round numbers and recent lows.** The 2% cluster above, in real life.
- **Options dealers who are short gamma.** They hedge by selling into falls and buying into rises, which amplifies moves.
- **Volatility-targeting and risk-parity money.** These funds cut exposure as volatility rises, which is forced selling triggered by the move itself.
- **Crowded trades.** Everyone in the same position shares the same exit.
- **Thin hours.** Weekends, holidays and late-night sessions, when the same order moves the price more.
- **Long calm.** Low volatility invites leverage, and leverage loads the pile: Brunnermeier and Sannikov's (2014) "volatility paradox". Our BTC test in section 6.7 supports it.

---

## 5. Today's scan, 10 December 2026

### 5.1 The backdrop

| Item | Reading | Source |
|---|---|---|
| S&P 500 record | 7 October 2026, on AI optimism | Al Jazeera |
| Trend break | The AI boom "peaked in early October"; a break below the 200-day average on 17 November (index not named) | Reuters (McGeever), 1 Dec |
| Damage since the peak | Philadelphia semiconductor index about −45%; Nvidia about −40%; Oracle about −70% from its peak a year earlier | Reuters (McGeever), 1 Dec |
| Earlier read | Alphabet −30%, Meta nearly −20%, Intel −55% from peaks; Nvidia lost $2 trillion in just over a month | Reuters (McGeever), 18 Nov |
| Breadth before the peak | The median stock was up to 16% below its high while indices made records: the weakest breadth since the dot-com bubble | Reuters (McGeever), 18 Nov |
| Issuance | $2.4 trillion net US stock issuance in the 12 months to 12 Nov ($192 bn excluding SpaceX's listing); Lamont puts a 70% chance on an AI bubble | Fortune, 18 Nov |
| Bubble model from news text | 97% bubble probability at the end of September in the "Crying Wolf" index | Computing, 26 Nov |
| Valuation | Shiller CAPE 38.3 in December, from 41.1 earlier this year (dot-com peak 44.2) | Shiller data (datahub) |
| Volatility | VIX 20.7 on 9 Dec and 26.2 on 10 Dec, against 14.8 on 18 Sep | Cboe data (datahub) |
| Bitcoin | Peak $126,202 on 6 Oct 2025; low $41,067 on 5 Dec 2026 (−67%); closed $50,431 on 9 Dec; $48,123 at 11:35 UTC on 10 Dec | Bitstamp minute data |
| The December shock | On 2 Dec US security agencies urged a faster move to quantum-resistant encryption after AI labs disclosed maths results touching some cryptography in use | BabyPips, 3 Dec |
| JSE All Share | 109,827 on 7 Dec | Mansa Markets |

### 5.2 Where things stand

**A. Peaked: now in the aftershock phase**

| Name | The peak | What followed | Gauge read |
|---|---|---|---|
| US AI and semiconductor complex | S&P 500 record on 7 Oct 2026 | Semiconductor index about −45%, Nvidia about −40%, Oracle about −70% (1 Dec) | A critical point by the gauge: monthly S&P 500 LPPLS 0.40 to 0.48 from May to October with t_c closing in; now 0.28 |
| Bitcoin | 6 Oct 2025, $126,202 intraday | −67% to $41,067 on 5 Dec 2026; $48,123 on 10 Dec (11:35 UTC) | No bubble signature into the top. Now (10 Dec): up-bubble 0.00, down-bubble 0.06 (2 of 34 windows, t_c about 8 days out); the last 180 days curve sharply downward (t = −16.4) |
| Quantum computing | 2026 highs (Quantinuum's came in July) | Quantinuum 41% below its high; D-Wave about 70% below its 52-week high even after the 3 Dec jump | Needs daily data |
| Gold | Record highs early in 2026 | About 7% down for the year by late August (World Gold Council figure) | Needs daily data |

**B. Live spikes: watch, too young to fit**

| Name | Move | Why it isn't a criticality call yet |
|---|---|---|
| Anthropic (ANT) | Listed at $83 on 19 Nov; record $123.20 on 3 Dec, up 48% | Two weeks of trading; LPPLS needs at least 60 days, so mid-February at the earliest |
| Cybersecurity (Palo Alto, Cloudflare and peers) | Up about 15 to 16% on 3 Dec | A one-day news shock: the aftershock clock applies, not LPPLS |
| Quantum names on the encryption news | IBM +5.5%, IonQ +8.4%, D-Wave +10.3%, Quantinuum +12.8% on 3 Dec | Jumps inside downtrends |

A disclosure: Anthropic makes Claude, the model writing this, so weigh the ANT line with that in mind. I'm reporting price facts only. Claude also sits inside the December shock itself: the Motley Fool reported that earlier that week Claude "solved long-standing math problems critical to post-quantum cryptography", ahead of the agencies' warning.

**C. Not near criticality**

| Name | Reading |
|---|---|
| SpaceX (SPCX) | $138.74 on 3 Dec against its $135 listing price in June: flat |
| S&P 500 index | Two-year gain about 23% on monthly averages; no run-up flag; past its peak |
| JSE All Share | 109,827 on 7 Dec, about 4% below the roughly 114,850 of 20 December 2025 |

**D. The first screen to run (send me daily CSVs)**

- The thematic list from May: SOXL, AVGO, NVDA, SNDK, MU, APP, Samsung (005930), VLO, TTWO.
- The AI infrastructure fund names: TOTO (5332), NuScale (SMR), The Metals Company (TMC), Eaton (ETN).
- JSE: Gold Fields, Harmony, Sibanye-Stillwater, plus the names your value and quality screen picked.
- ANT and SPCX once they have 60 trading days.
- US defensive sectors (staples, healthcare, utilities), where long-dated put buying showed up in September.

**Bottom line for today:** no stock I could verify sits at a fresh critical point. This cycle's main critical moment looks to have been early October, and we're in the aftershock phase. Right now the useful tools are the down-bubble gauge and the aftershock clock, not the crash alarm.

---

## 6. The InvestHub criticality indicator

### 6.1 The gauges

| Gauge | Question it answers | How it's computed | Reads as |
|---|---|---|---|
| Tail exponent | How fat are the tails right now? | Hill estimator on the top 5% of absolute daily returns over a rolling three years (about 38 days in the tail), with a Hill plot to check stability | α below 3 = fatter than a typical stock; falling α = tails getting fatter |
| LPPLS confidence, up | Is the price on a bubble path toward a critical time? | Fit 34 windows of 60 to 720 days ending today; share passing the filters with B < 0 | 0 = no sign; above 0.2 = worth a look; above 0.4 = strong (descriptive labels, not tested thresholds) |
| LPPLS confidence, down | Is the fall accelerating like a capitulation? | Same fits, B > 0 | Rising near lows = possible capitulation |
| Median days to tc | When does the fitted regime end? | Median of tc − today across passing fits | Shrinking toward 0 = the end is near (in the model) |
| Super-exponential score | Is growth itself speeding up? | t-statistic on the squared term of ln p = a + bt + ct² over 180 and 365 days | Above +2 = curving up |
| Critical slowing down | Is the price taking longer to recover from small knocks? | Lag-1 autocorrelation and variance of detrended log price, with their Kendall trend over a year | Both trends positive = closer to a tipping point |
| Run-up check | Does it match the Greenwood-Shleifer-You danger pattern? | 100%+ in two years, faster in the last six months, volatility rising | 3 of 3 = high crash risk (not a timing signal) |
| Options tail price | Is the market paying up for crash cover? | SKEW for the US index; 25-delta skew and implied vs realised where options exist; Deribit DVOL and skew for BTC | Rising while at-the-money vol falls = "calm surface, nervous wings" |
| Aftershock clock | After a shock, how much excess volatility is left? | Omori fit, excess ∝ 1/(t + c)^p, from our event library | Minutes until excess drops below a chosen level |
| Aftershock intensity n | Are big moves setting off big moves right now? | Hawkes branching ratio of extreme 1-minute moves over 14 days (section 6.7) | Near 1 = the pile is still avalanching; a description, not a warning |
| Calm-market surprise | Is volatility understating the risk? | This week's volatility against its own history (section 6.7) | Calmest fifth = surprises beyond volatility six times likelier than in the wildest fifth |
| Positioning load (planned) | How many forced sellers sit near the price? | Open interest, funding, liquidation levels, options gamma; for stocks, margin debt and short interest | The sandpile's real height, once the feeds exist |

**LPPLS details.** Linear parameters are solved by least squares inside a coarse-to-fine grid over (tc, m, ω), the Filimonov and Sornette (2013) trick. Search space: tc from one day to a third of the window ahead, m from 0.01 to 1, ω from 1 to 40. Filters follow Shu and Zhu (2019): m between 0.01 and 0.99, ω between 2 and 25, tc no more than a fifth of the window ahead, at least 2.5 oscillations, and a maximum price error of 15%. Two changes: the error bar is scaled up by the asset's daily volatility relative to a 1%-a-day stock index (so BTC, at about 3.5% a day, is judged on the same footing, capped at 50%), and damping must be at least 0.5 rather than 1. We skip their periodogram and unit-root tests for now.

### 6.2 How it feeds decisions

Following the determinism framework, the indicator is a **risk dial, not a direction signal**:

- **Up-bubble gauges high** (LPPLS up above 0.2 plus a positive super-exponential score): shrink position size and tighten stops; if options exist, consider cheap convexity. Never short on the signal alone: bubbles can run for months past the first warning, and tc is a probability, not a date.
- **Down-bubble gauge high** near a low: stop adding to shorts; consider small, defined-risk entries for a rebound; wait for the aftershock clock.
- **Right after a shock:** Simmer Mode waits on the aftershock clock, not a fixed timer.
- **Everything quiet:** run the normal strategies at normal size.

### 6.3 Does it work? The BTC back-test, 2015 to 2026

![BTC price and LPPLS bubble confidence](../assets/btc_lppls.png)

Seven BTC peaks since mid-2015 were followed by a fall of 40% or more within a year. The gauge's best reading in the 90 days before each (daily closing prices):

| Peak | Price | Fall within a year | Best up-confidence, prior 90 days | First warning (0.1 or more) |
|---|---|---|---|---|
| 16 Dec 2017 | $19,188 | −83% | 0.50 | 90 days before |
| 26 Jun 2019 | $12,921 | −63% | 0.18 | 38 days before |
| 14 Feb 2020 | $10,364 | −53% | 0.06 | None (Covid) |
| 13 Apr 2021 | $63,564 | −53% | 0.32 | 86 days before |
| 8 Nov 2021 | $67,559 | −73% | 0.06 | None |
| 6 Oct 2025 | $124,728 | −53% | 0.06 | None |
| 21 Sep 2026 | $86,587 | −50% | 0.06 | None |

It caught the two classic blow-off bubbles (2017 and early 2021) with months of warning, half-caught 2019, and missed the rest, including both peaks of this cycle. Those were slow grinds, a double top and an outside shock (Covid), not super-exponential runs, so a bubble model shouldn't see them.

The harder test is precision. BTC falls 20% or more within 120 days in 37% of all weeks, so a warning has to beat that. Weeks with up-confidence of 0.1 or more were followed by such a fall 38% of the time (128 weeks); at 0.2 or more, 35% (85 weeks); at 0.3 or more, 39% (56 weeks). **That's no better than the base rate.** The down-bubble gauge did a little better: 59% of its 32 signal weeks were followed by a 30%+ rebound within 120 days, against 52% for all weeks. That's too few weeks to trust.

What this means: on BTC daily data, LPPLS describes bubbles well and sometimes early, but it isn't a timing tool. That matches Shu and Zhu's finding on daily BTC, and it's why section 6.6 gates it. Its likely value is as one input to the risk dial, and on slower, less noisy series such as indices and JSE large caps, where the S&P 500 check below looks more promising.

### 6.4 The S&P 500, monthly (coarse look)

![S&P 500 and LPPLS bubble confidence](../assets/spx_lppls.png)

Using Shiller's monthly averages from 2015, the up-bubble confidence rose above 0.4 three times before this year: late 2017 into January 2018 (0.60, followed by the February 2018 drop and the 20% fall in late 2018), September 2018 (0.68, before that same fall) and late 2021 (0.56, before the 2022 bear market). There was one false start, early 2017 (0.36 with no fall for a year). It missed the two outside shocks, March 2020 and April 2025, as a bubble model should.

In 2026 it sat between 0.36 and 0.48 from January to October, and the median critical time closed in month by month, from about four months ahead in May to one month ahead (the earliest the search allows) by September and October. The reading has since eased to 0.28. Monthly averages smooth the path and give only 25 windows, so treat this as supporting colour, not proof.

### 6.5 The aftershock clock (for Simmer Mode)

![How BTC simmers down after big shocks](../assets/btc_omori.png)

We took every 15-minute BTC move since January 2023 of at least 1.5% and at least six times the normal 15-minute noise, kept the largest per day (248 shocks), and tracked minute-by-minute activity (the size of each 1-minute move against the previous day's average) for the next 24 hours.

| Wait after the shock | Activity vs a normal day | Milestone from the fit (excess vs its 5-minute level) |
|---|---|---|
| 15 minutes | 3.0× | |
| 30 minutes | 2.6× | Half gone after about 34 minutes |
| 60 minutes | 2.1× | |
| 90 minutes | 1.8× | Three quarters gone after about 93 minutes |
| 120 minutes | 1.6× | |
| 240 minutes | 1.4× | Nine tenths gone after about 4.7 hours |

The decay fits Omori's law with exponent p = 0.94 (standard error 0.06) and a "c" of 21 minutes, the early stretch before the power-law fade takes hold. Lillo and Mantegna found the same kind of power-law fading after a stock market crash, and seismologists see exponents near 1 after earthquakes. Two practical readings for Simmer Mode:

- **There's no "all clear" minute.** A power-law decay has no natural time scale, so any fixed sit-out is a trade-off: wait longer and you trade calmer, but more of the move has gone.
- **The cost of each extra wait is now known.** Simmer Mode can show "excess activity left: 1.6×" live and let you choose your own threshold, instead of guessing 15, 30, 60 or 90 minutes.

**Version 2: what the clock runs on.** The gate below asked for a stable exponent, and it isn't stable (section 0.5). The curve is. So the clock in `investhub/aftershock.py` and `js/aftershockClock.js` reads the measured activity curve up to 12 hours, then hands over to the Omori tail. From the pooled curve: activity drops below 3× normal after 22 minutes, below 2× after 79, below 1.5× after 239 (about 4 hours) and below 1.25× after 453 (about 7.5 hours). Shocks are classed as FOMC, 8:30 New York releases (CPI, jobs) or unscheduled; only 17 of the 248 are scheduled, too few to fit on their own yet.

The two December shocks in the library: 3 Dec at 09:53 UTC (−4.3% in 15 minutes, about 12 times normal noise) and 4 Dec at 22:48 UTC (−6.6%, about 9 times). The rise in activity after about 1,000 minutes in the chart is the daily cycle, not a second shock.

### 6.6 Gates before anything goes live (IFF)

- **Ship the LPPLS gauge into the terminal's live risk dial IFF** walk-forward tests on held-out data show that weeks with up-confidence of 0.2 or more are followed by a 20%+ fall within 120 days at least 1.5 times as often as the base rate, on at least 30 signal weeks.
- **Replace Simmer Mode's fixed timers with the aftershock clock IFF** the Omori exponent stays between 0.8 and 1.1 when fitted separately on 2023, 2024, 2025 and 2026, and separately on scheduled releases (FOMC, CPI, jobs) and unscheduled shocks.
- **Add the run-up check to the JSE screen IFF** it flags at least two of the known JSE blow-ups in our sample period before they happen, using only data available at the time.
- **Add a fragility card to the risk dial IFF** a positioning-based load measure (section 6.7) predicts next-week moves beyond what volatility implies, out of sample, better than the calm-market rule alone.
- **Retire any gauge** whose rolling 52-week precision falls below its base rate (the determinism rule: every edge gets a retirement rule).
- **Amended in version 2, signed off 11 December:** the exponent test above is superseded by a test on the curve itself. **Replace Simmer Mode's fixed timers with the aftershock clock IFF** measured activity after 30, 60, 90 and 240 minutes stays within ±20% of the pooled curve in every year. Because it was written after seeing the data, it needed your sign-off, which is recorded in `investhub/gates.py` (`SIGN_OFFS`). The exponent test still runs as a diagnostic and reports SUPERSEDED.

**Verdicts, 11 December:** LPPLS fails, the amended clock gate passes and is signed off (the original exponent test failed and is superseded), the forecaster and the volatility floor pass, and the JSE and fragility gates are blocked on data. Details in section 0.5; rerun them any time with `python3 -m investhub gates`.

![Same variance, different tails: BTC put prices](../assets/tail_premium.png)

### 6.7 The fragility gauge: when does a little move do a lot of damage?

You asked for criticality, not just volatility. So we built three sandpile-style gauges from BTC price and volume alone and tested whether they warn that the next small move will do outsized damage, after allowing for volatility.

**The gauges** (each known at the start of the day, using only the past):

- **Aftershock intensity n.** A Hawkes model fitted to extreme 1-minute moves over the previous 14 days estimates what share of big moves were set off by earlier big moves. In sandpile terms it is the branching number, and 1/(1 − n) is the average cascade size per shock. Big moves are defined against the time of day and the previous 30 days, so busy US hours don't count as extra clustering.
- **Price impact.** How far the price moves per dollar traded over the previous 7 days, relative to its own past year: a thin-market measure.
- **Follow-through.** Whether moderate 1-minute pushes kept going over the next 30 minutes or got absorbed, over the previous 7 days.

**The test.** For every day from February 2019 to November 2026 (2,848 days), we took the largest move from the starting price over the next 7 days and divided it by what the past week's volatility implied. That ratio is "damage beyond volatility". We checked each gauge against it separately in 2019 to 2022 and 2023 to 2026, with block-bootstrap ranges because the windows overlap.

| Gauge | Rank correlation with damage beyond volatility, 2019 to 2022 | 2023 to 2026 | Verdict |
|---|---|---|---|
| Aftershock intensity n | −0.16 (−0.25 to −0.08) | −0.20 (−0.28 to −0.11) | Points the wrong way: high n means the shaking is already under way |
| Price impact | −0.01 (−0.10 to 0.08) | −0.02 (−0.11 to 0.07) | Nothing (and Bitstamp is a small slice of BTC volume) |
| Follow-through | 0.05 (−0.03 to 0.15) | −0.02 (−0.10 to 0.06) | Nothing |
| This week's volatility | −0.25 (−0.35 to −0.16) | −0.30 (−0.38 to −0.22) | Calm weeks bring the biggest surprises |

Adding n or price impact to volatility didn't give a useful out-of-sample forecast of the size of next week's move either (trained on 2019 to 2022, tested on 2023 to 2026): every version explained none of the variation, with R² at or below zero. And the famous crashes weren't flagged: FTX (8 November 2022) and the 10 October 2025 liquidation crash both arrived out of calm weeks (volatility in the 22nd and 12th percentiles), with n near its median.

![Low volatility is not low fragility](../assets/fragility.png)

**What did hold, in both halves of the sample, is the volatility paradox.** After the calmest fifth of weeks, the next week's biggest move topped twice what volatility implied 24% of the time; after the wildest fifth, 4%. Plain crash odds go the other way (a 10% fall followed 6% of calm weeks and 30% of wild ones), because volatility already prices the danger in wild weeks. In calm weeks it doesn't. Part of this is volatility drifting back to normal, which is exactly why a model that trusts today's calm under-sizes tomorrow's risk.

**What it means for InvestHub:**

1. **Size with a volatility floor.** Never let the risk dial assume less than the long-run median volatility. That's the most robust "little move, big damage" protection we found, and it's simple.
2. **Read n as an aftershock state, not a crash alarm.** Use it to label the regime, not to predict crashes. *Version 2:* we tested using it to stretch Simmer Mode's wait, and high-n shocks decay no slower than low-n ones, so that use is dropped.
3. **Measure the pile, not the avalanches.** Price-only data records avalanches after they happen; the load lives in positioning. The next feeds: crypto open interest against market value, funding rates, estimated liquidation levels near the price, and options open interest by strike (to estimate dealer gamma); for stocks, margin debt, short interest and how crowded the main trades are. With those, n can be estimated forward-looking as crowding × thinness, as in section 4.2.

**Bitcoin right now** (to 10 December, 11:35 UTC): n = 0.86, the 93rd percentile since 2019, with excitement fading on a time scale of about 25 minutes, and 7-day volatility at 7.1% a day, in the wildest fifth of weeks (9 December: n = 0.87, 94th percentile, half-life about 18 minutes, 7.2% a day). Read with the test above: the pile is still avalanching after the 3 to 5 December crash, plain crash odds are high, and the volatility number already reflects most of the danger. Note too that Hawkes estimates near 1 can be inflated by changing activity levels (Filimonov and Sornette, 2015), so treat the level as approximate.

---

## 7. Integration plan: where each piece plugs in, and why it pays

Version 2 merges the duplicate Simmer Mode and Little Big Short rows and adds a status column.

| Project | Hook | What changes | Why it's worth it | Status, 11 Dec |
|---|---|---|---|---|
| **Simmer Mode** | Aftershock clock | Swap the fixed 15/30/60/90-minute sit-outs for "wait until expected activity is below X"; show the level left live, with n beside it as a label | Turns guesswork into a measured trade-off between missing the move and trading in chaos | `js/aftershockClock.js` built and tested; **gate passed and signed off 11 Dec**, so it replaces the fixed timers. `js/simmerMode.js` is the drop-in: feed it 1-minute closes, ask `canTrade()`; it detects shocks, takes scheduled news by hand, maps each old timer to its activity level (15 min = 3.3×, 30 = 2.8×, 60 = 2.2×, 90 = 1.8×) and writes journal rows. Hooking it into the Simmer Mode file is the last step. Simmer Mode's trades stay on paper until Simmer Mode itself shows an edge. Stretching the wait by n was tested and dropped |
| **BTC detector (V8.8 / V8.9)** | Criticality card as a regime gate | Gate or down-weight signals when a bubble gauge is high or an aftershock is fresh | The determinism framework says edges are regime-conditional; this gives the regime a measurement | `investhub/regime.py` tags every day with no look-ahead; waiting on the V8.x trade log |
| **No-gap candles** | Same regime tags | Test whether the 2025–26 small-gap signal lives in particular regimes | Explains why it vanished in 2023–24 instead of guessing | Tags ready (`results/btc_regimes.csv`); waiting on the trades |
| **Greeks Desk** | Fat-tail pricing panel | Price the same option under Black-Scholes, a Student-t, Merton jumps and BTC's own history; show the gap as the tail premium | Shows when the market pays more, or less, for tails than history justifies | `investhub/pricing.py` and `js/fatTail.js` built. Deribit DVOL and skew still blocked (not reachable) |
| **Bankroll and sizing** | Tail-aware Kelly and the volatility floor | Size from fat-tailed draws on the lower confidence bound; never assume volatility below its long-run median | Cuts ruin risk; the floor is the one fragility rule that held in both halves of the sample | Built; **floor gate passes** |
| **Volatility forecasts** | Log-normal, rough volatility | Forecast tomorrow's volatility in logs from daily, weekly and monthly realized volatility; scale signals by it | Almost all of the fat tails are volatility | Built; **forecaster gate passes** |
| **Quantum tool** | Tail-probability sandbox | Quantum amplitude estimation of tail probabilities against classical Monte Carlo | A real quantum-finance use case, honestly framed as a learning bench | Simulator done (numpy and Qiskit agree); `run_on_ibm` waits on your IBM account |
| **Momentum acceleration (Gold Fields)** | Super-exponential score | The second derivative of the 50/200 gap, plus the convexity test and LPPLS | Separates healthy momentum from a bubble path | `python3 -m investhub card GFI.csv --stock` is ready; waiting on the CSV |
| **JSE value + quality screen** | Criticality overlay | Check a screened name isn't mid run-up; prefer names leaving a down-bubble | Catches falling knives and crowded winners | Card and run-up check built; gate blocked on JSE data |
| **Strategy scorecard** | Fat-tailed null | Test strategies against block-bootstrapped returns as well as t-tests | Overlapping, fat-tailed returns break t-test assumptions | `investhub/scorecard.py` built; waiting on the company list |
| **Little Big Short** | Sandpile engine with realistic black swans | Leveraged players build load in calm; outside shocks from the measured power law; Omori aftershocks; the "WASTED" screen shows the odds the player ignored | Black swans emerge rather than being scripted, at the real odds | `investhub/game.py` and `js/littleBigShort.js` built and checked against real BTC |
| **Bitcoin Cycle Check** | Down-bubble gauge and aftershock clock | Add both to the "what to watch" table | Gives bottom-hunting a measurement besides the calendar | Live on the card and dashboard; refresh with `python3 -m investhub refresh` |
| **SA macro landscape and budgeting tool** | Same maths, different data | Pareto tail on the income distribution; the tax CDF as a tail fit | One toolkit serves markets and the missing-middle work | Waiting on the SARS tables |
| **Melusi Brokerage** | A product | A criticality card for JSE names where listed options are too thin | A real gap in the South African market | Card generator built; the [Criticality lab](https://claude.ai/artifact/Qt8CXXjY3UmcYtyR3tLgqg) shows it on Sasol |
| **Trading cards** | Stats on the card | Each card carries its tail exponent and criticality reading | Makes the maths collectible | `stat_lines` in `investhub/card.py` |
| **Fragility card** | Positioning load | Open interest, funding, liquidation levels and dealer gamma turned into n = crowding × thinness | The sandpile's real height | Blocked: no positioning feed reachable |

---

## 8. Synopsis: what we still have to compute

From our past chats, in rough priority order. *Version 2:* items 2, 11 (pricers), 14 and 19 are done, and 10 and 13 are built as far as they can go without your account or data; the notes after the table say what's left.

| # | Item | What to compute | Needs | From |
|---|---|---|---|---|
| 1 | Simmer Mode paper call | Log the 9 Dec Fed paper call in the journal (section 7.3 of the spec); add the result to the event library | Your journal entry | 8 Dec |
| 2 | Aftershock clock by event type | Omori fits for FOMC, CPI and jobs releases separately; stability by year | Event list from the Simmer Mode spec | New |
| 3 | V8.8 successive-prediction effect | Out-of-sample check across regime windows; 200+ trades with confidence intervals before trusting it | Fresh 5-minute data | Sep, 1 Dec |
| 4 | No-gap candles | Binance replication, walk-forward test, regime kill-switch; answer the three open questions (current or next candle; Binance or Chainlink-style settlement; fold into V8.8 or start V8.9) | Your answers; Binance data | 28 Nov |
| 5 | Criticality screen on a watchlist | All gauges on the names in section 5.2 | Daily price CSVs, or a data site allowed in settings | New |
| 6 | Gold Fields acceleration | MACD histogram, 50/200-day gap with first and second derivatives, volatility-normalised; plus the new gauges | Three years of daily GFI.JO prices | 17 Nov |
| 7 | JALSH streaks | Count up and down streaks; fit the geometric *p* at daily, weekly and monthly horizons; compare with the golden 0.382 | JALSH closes CSV | 29 Nov |
| 8 | Overnight effect on STX40 | Apply costs to both legs; load Bloomberg CSVs; significance test | Bloomberg export (UCT library) | 7 Oct |
| 9 | Triangular arbitrage logger | Stream EUR/USD, USD/JPY and EUR/JPY on IBKR paper; log gaps net of real costs | IBKR paper API | 29 Nov |
| 10 | Quantum tool | Set up the IBM Quantum free account; wrap it as an MCP tool; first experiment (section 7) | Your IBM account | 4 Dec |
| 11 | Greeks Desk fat tails | Student-t and jump pricers beside Black-Scholes; DVOL and skew from Deribit | Deribit public API | 8 Dec spec |
| 12 | JSE performance study | Portfolio construction section, if it isn't finished | Group data | Group project |
| 13 | Strategy scorecard | Pick 10 to 20 JSE companies, extract stated strategies, hit or miss table, bootstrap test | Annual reports | 17 Nov |
| 14 | Little Big Short engine | Simulation core with fat-tailed shocks and aftershocks | This plan's samplers | 17 Nov |
| 15 | SA macro landscape | Rebuild the tax CDF from SARS bracket tables; fit the Pareto tail; map onto index levels | SARS tables | 12 Nov |
| 16 | Budgeting tool | Log-scale income tiers and spending shares | Stats SA IES 2022/23 PDF | 20 Nov |
| 17 | Positioning feeds | Pull open interest, funding, liquidation estimates and options open interest by strike; for stocks, margin debt and short interest | Data sources allowed in settings, or CSVs | New |
| 18 | Fragility re-test | Re-run section 6.7 with positioning-based n; check the gate in 6.6 | Item 17 | New |
| 19 | Log-volatility forecaster | Daily, weekly and monthly realized-volatility model in logs, plus the volatility floor | The 5-minute data we already have | New |
| 20 | Stock version of the log-normal tests | Repeat section 2.5 on the S&P 500 and JSE names | Intraday or daily CSVs | New |

**Done in version 2.** Item 2: event classes and per-year fits are in (`studies/run_aftershock_gate.py`); only 17 scheduled releases so far, so the Simmer Mode spec's own event list would still help. Item 11: the Student-t and jump pricers are built; the Deribit part is blocked. Item 14: the engine is built. Item 19: the forecaster and floor are built and pass their gates. Item 10: the quantum experiment runs on a simulator; hardware needs your IBM account. Item 13: the bootstrap null is built; it needs the companies.

**The common blocker is data.** The workspace can't reach Yahoo, Stooq or similar sites. Two ways round it: drop daily CSVs into the chat (as we planned for Gold Fields), or allow a price-data site in claude.ai Settings › Capabilities so InvestHub can pull prices itself.

---

## 9. Build order

Your Money Roadmap gives Phuza Buddy first claim on your time from mid-January, so this keeps InvestHub to small blocks after that.

| When | What | Gate |
|---|---|---|
| Done (11 Dec) | Package, JS modules, cards, dashboard, all gates run; forecaster and volatility floor ready for the sizing module | Passed |
| This week | Log the Fed paper call; send the watchlist, Gold Fields and JSE CSVs (clock gate signed off 11 Dec) | None |
| Rest of December | Hook `js/simmerMode.js` into the Simmer Mode file in place of the fixed timers (module built 11 Dec), and `js/sizing.js` into the terminal; trades stay on paper until Simmer Mode shows an edge; export the V8.x trade log for regime tagging | Clock and sizing gates passed |
| January (one block a week) | Regime hit rates on V8.x and no-gap trades; the JSE run-up gate; keep LPPLS on the card as description | JSE gate |
| February onward | Fat-tail panel in the Greeks Desk UI; Little Big Short UI on the engine; IBM hardware run; Brokerage card for a JSE gold miner; first positioning feed | Each ships IFF its own test passes |

---

## 10. Glossary

- **Standard deviation (sigma, σ):** the typical size of a move. A "3-sigma day" is three times the typical move.
- **Fat tail / power law:** extreme moves are far more common than a bell curve allows, and there's no natural "maximum" size.
- **Tail exponent (α):** how fast the odds fall as moves get bigger. Smaller α means fatter tails. Stocks sit near 3.
- **Hill estimator:** a standard way to estimate α from the largest moves in a sample.
- **Log-normal:** a variable whose logarithm is normal. Prices in Black-Scholes are log-normal.
- **Implied volatility, smile and skew:** the volatility that makes Black-Scholes match an option's market price. When it differs by strike, that's the smile; when puts are dearer, that's skew.
- **SKEW index:** Cboe's gauge of how much the S&P 500 options market charges for a crash, where 100 means no extra charge.
- **Expected Shortfall:** the average loss on the worst days beyond a cut-off, rather than just the cut-off itself (VaR).
- **LPPLS:** log-periodic power law singularity, the bubble-as-critical-point model.
- **Critical time (tc):** where the fitted bubble path would blow up; the model's most likely end of the regime.
- **Confidence indicator:** the share of fitting windows that agree there's a bubble.
- **Omori law:** earthquake aftershocks fade like 1/t; market volatility after a shock does much the same.
- **Realized volatility:** volatility measured from the day's own intraday moves (here, 5-minute returns).
- **Normal-log-normal mixture:** normal shocks whose size is set by a log-normally varying volatility; Clark's model of returns.
- **Rough volatility (H):** volatility that jitters sharply at short horizons yet keeps a long memory; H near 0.1 is rough, 0.5 would be an ordinary random walk.
- **Self-organized criticality:** a system that drifts by itself into a state where small causes can have effects of any size, like the sandpile.
- **Branching number (n):** how many new events each event sets off on average; cascades multiply a push by about 1/(1 − n).
- **Volatility paradox:** calm markets invite leverage, so low volatility can hide high fragility.
- **HAR model:** a volatility forecast built from yesterday's, last week's and last month's realized volatility; here fitted in logs.
- **QLIKE:** a scoring rule for volatility forecasts that punishes under-forecasting more than over-forecasting.
- **Hawkes process:** a model where each event raises the odds of more events for a while; its branching ratio is n.
- **Kelly fraction:** the bet size that maximises long-run growth; tail-aware Kelly computes it from fat-tailed draws on a cautious estimate of the edge.
- **Amplitude estimation:** a quantum algorithm that estimates a probability with error falling like 1/calls, against 1/√calls for Monte Carlo.
- **IFF:** if and only if, our gate notation.

---

## 11. The kit

The zip that comes with this file is the whole InvestHub project, minus the large raw data (rebuild it with the prep scripts):

| Path | What it does |
|---|---|
| `README.md` | Setup, the commands and the layout |
| `investhub/` | The package: `tails`, `lppls`, `gauges` (criticality), `data` (loaders for Bitstamp, Yahoo, Bloomberg and Sharenet CSVs), `aftershock`, `hawkes`, `volatility`, `sizing`, `pricing`, `scorecard`, `regime`, `card`, `sandpile`, `game`, `quantum`, `gates`, `pipeline` |
| `python3 -m investhub` | `refresh` (all cards, gates and dashboard data), `gates`, `card <csv> [--name] [--stock]`, `clock <minutes>` |
| `js/` | `aftershockClock.js`, `simmerMode.js` (the Simmer Mode drop-in), `sizing.js`, `fatTail.js`, `littleBigShort.js` with tests (`npm test`) and fixtures generated from Python |
| `studies/` | The version 1 scripts (prep, BTC study, Omori, S&P 500, log-normal, sandpile, fragility, charts) plus `run_aftershock_gate.py`, `run_volatility.py`, `run_desk_tools.py` and `make_charts3.py` |
| `tests/` | 27 Python tests (`pytest tests`) and the fixture builder for the JavaScript tests |
| `results/` | JSON and CSV outputs, including `investhub_state.json` (everything the dashboard shows) and `cards.md` |
| `assets/` | The 11 charts used in this file |
| `dashboard/` | `index.html` and `data.js`: the risk desk page, which opens offline |
| `labs/sandpile_lab.html` | Offline copy of the Sandpile criticality lab |
| `docs/` | This plan and version 1 for reference |

Python 3.11+ with numpy, pandas, scipy, numba, matplotlib and powerlaw; Qiskit is optional. Node 18+ for the JavaScript tests.

---

## Sources

Market and news
- [Al Jazeera: US stock market hits all-time high as investors continue to bet on AI (7 Oct 2026)](https://www.aljazeera.com/economy/2026/10/7/us-stock-market-hits-all-time-high-as-investors-bet-big-on-ai)
- [Reuters, Jamie McGeever, via NST: Timing market tops is tricky, but red flags are emerging (18 Nov 2026)](https://www.nst.com.my/amp/business/corporate/2026/11/1580206/timing-market-tops-tricky-red-flags-are-emerging-mcgeever)
- [Reuters, Jamie McGeever, via bdnews24: Is the AI bubble deflating, or bursting? (1 Dec 2026)](https://bdnews24.com/business/24uz12x0rv)
- [Fortune: Owen Lamont puts 70% odds on an AI bubble (18 Nov 2026)](https://fortune.com/2026/11/18/ai-bubble-owen-lamont-70-percent-four-horsemen-stock-issuance-anthropic-ipo/)
- [Computing: Researchers put AI bubble probability as high as 97% (26 Nov 2026)](https://www.computing.co.uk/news/2026/ai/researchers-put-ai-bubble-probability-as-high-as-97)
- [Cowles Foundation: Research pinpoints AI bubble in the stock market (12 Dec 2025)](https://cowles.yale.edu/news/251212/research-pinpoints-ai-bubble-stock-market)
- [Saxo Options Brief: Vol collapses, skew climbs (14 Sep 2026)](https://www.home.saxo/content/articles/options/vol-collapses-skew-climbs---options-brief---14-september-2026-14092026)
- [Saxo Options Brief: Cheap at the money, dear in the tail (21 Sep 2026)](https://www.home.saxo/content/articles/options/cheap-at-the-money-dear-in-the-tail---options-brief---21-september-2026-21092026)
- [Saxo Options Brief: One-day fear fades, the week stays priced (1 Dec 2026)](https://www.home.saxo/content/articles/options/one-day-fear-fades-the-week-stays-priced---options-brief---1-december-2026-01122026)
- [VIX FAQ: Cboe SKEW index and its probability table](https://www.vixfaq.com/cboe-skew-index/)
- [BabyPips: Bitcoin drop on quantum encryption fears and liquidations (3 Dec 2026)](https://www.babypips.com/news/headline-bitcoin-price-drop-december-2026-quantum-encryption-liquidations)
- [StockAnalysis: Anthropic hits a record $123.20 as encryption fears lift cybersecurity stocks (3 Dec 2026)](https://stockanalysis.com/news/anthropic-stock-record-high-cybersecurity-rally/)
- [StockStory: IBM, IonQ, D-Wave, Quantinuum and Quantum Computing shares jump (3 Dec 2026)](https://stockstory.org/us/stocks/nyse/ibm/news/why-up-down/ibm-ionq-d-wave-quantum-quantinuum-and-quantum-computing-shares-skyrocket-what-you-need-to-know)
- [Motley Fool: Why D-Wave Quantum stock popped today (3 Dec 2026)](https://www.fool.com/investing/2026/12/03/why-d-wave-quantum-stock-popped-today/)
- [HeyGoTrade: SpaceX stock (SPCX) falls 0.8% to $138.74 (3 Dec 2026)](https://www.heygotrade.com/en/news/spacex-spcx-stock-news-december-4-2026/)
- [Mansa Markets: South Africa market summary (7 Dec 2026)](https://www.mansamarkets.com/south-africa/summary/2026-12-07)
- [TS2: JSE update, All Share at 114,850 (20 Dec 2025)](https://ts2.tech/en/johannesburg-stock-exchange-jse-update-all-share-at-114850-etfs-near-r250bn-and-the-2026-outlook-as-of-20-dec-2025/)
- [Crypto Briefing: Gold down 7% in 2026 (30 Aug 2026)](https://cryptobriefing.com/gold-prices-fall-amid-profit-taking-down-7-in-2026-wsj/)

Data
- [Bitstamp BTC/USD 1-minute data (GitHub, daily updates)](https://github.com/ff137/bitstamp-btcusd-minute-data)
- [datahub: Cboe VIX daily](https://github.com/datasets/finance-vix)
- [datahub: S&P 500 monthly with Shiller CAPE](https://github.com/datasets/s-and-p-500)

Research
- [Gabaix, Gopikrishnan, Plerou and Stanley (2003), A theory of power-law distributions in financial market fluctuations, Nature](https://www.nature.com/articles/nature01624)
- [Cont (2001), Empirical properties of asset returns: stylized facts and statistical issues, Quantitative Finance](https://econpapers.repec.org/RePEc:taf:quantf:v:1:y:2001:i:2:p:223-236)
- [Clauset, Shalizi and Newman (2009), Power-law distributions in empirical data](https://arxiv.org/abs/0706.1062)
- [Lillo and Mantegna (2003), Power-law relaxation in a complex system: Omori law after a financial market crash](https://arxiv.org/abs/cond-mat/0111257)
- [Bessembinder (2018), Do stocks outperform Treasury bills?, Journal of Financial Economics](https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:3:p:440-457)
- [Greenwood, Shleifer and You (2019), Bubbles for Fama, Journal of Financial Economics](https://econpapers.repec.org/RePEc:eee:jfinec:v:131:y:2019:i:1:p:20-43)
- [Filimonov and Sornette (2012), Quantifying reflexivity in financial markets](https://arxiv.org/abs/1201.3572)
- [Filimonov and Sornette (2013), A stable and robust calibration scheme of the log-periodic power law model](https://arxiv.org/abs/1108.0099)
- [Sornette et al. (2015), Real-time prediction and post-mortem analysis of the Shanghai 2015 stock market bubble and crash](https://ideas.repec.org/p/chf/rpseri/rp1531.html)
- [Shu and Zhu (2019), Real-time prediction of Bitcoin bubble crashes](https://arxiv.org/pdf/1905.09647)
- [Shu and Zhu (2019), Detection of Chinese stock market bubbles with LPPLS confidence indicator](https://pdf.arxiv.org/pdf/1905.09640)
- [Scheffer et al. (2009), Early-warning signals for critical transitions, Nature](https://ideas.repec.org/a/nat/nature/v461y2009i7260d10.1038_nature08227.html)
- [Rubinstein (1994), Implied binomial trees](https://econpapers.repec.org/RePEc:ucb:calbrf:rpf-232)
- [Bondarenko (2014), Why are put options so expensive?, Quarterly Journal of Finance](https://ideas.repec.org/a/wsi/qjfxxx/v04y2014i03ns2010139214500153.html)
- [Basel Committee (2019), Minimum capital requirements for market risk](https://bis.org/bcbs/publ/d457.htm)
- [Andersen, Bollerslev, Diebold and Ebens (2001), The distribution of realized stock return volatility, Journal of Financial Economics (NBER working paper)](https://www.nber.org/papers/w7933)
- [Clark (1973), A subordinated stochastic process model with finite variance for speculative prices, Econometrica](https://www.econometricsociety.org/publications/econometrica/1973/01/01/subordinated-stochastic-process-model-finite-variance)
- [Gatheral, Jaisson and Rosenbaum (2018), Volatility is rough, Quantitative Finance](https://arxiv.org/abs/1410.3394)
- [Bak, Tang and Wiesenfeld (1987), Self-organized criticality: an explanation of 1/f noise, Physical Review Letters](https://dx.doi.org/10.1103/PhysRevLett.59.381)
- [Filimonov and Sornette (2015), Apparent criticality and calibration issues in the Hawkes self-excited point process model](https://arxiv.org/abs/1308.6756)
- [Brunnermeier and Sannikov (2014), A macroeconomic model with a financial sector, American Economic Review](https://econpapers.repec.org/RePEc:aea:aecrev:v:104:y:2014:i:2:p:379-421)
- Textbook references, no link: Merton (1976), Option pricing when underlying stock returns are discontinuous, Journal of Financial Economics; Heston (1993), A closed-form solution for options with stochastic volatility, Review of Financial Studies; Coval and Shumway (2001), Expected option returns, Journal of Finance.

Data and methods added in version 2
- Bitstamp BTC/USD minute data (ff137/bitstamp-btcusd-minute-data on GitHub), to 10 Dec 2026 11:35 UTC
- Corsi (2009), A simple approximate long-memory model of realized volatility (HAR)
- Patton (2011), Volatility forecast comparison using imperfect volatility proxies (QLIKE)
- Politis and Romano (1994), The stationary bootstrap
- Duan and Simonato (1998), Empirical martingale simulation for asset prices
- Merton (1976), Option pricing when underlying stock returns are discontinuous
- Suzuki et al. (2020), Amplitude estimation without phase estimation (MLAE)
