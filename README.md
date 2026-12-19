# Hino Motors | When did the market learn of the misconduct?

Yumi Itagaki · [Research overview](https://yumi-itagaki.github.io/#car)

This Python replication covers **one case** from a five-case pilot. The research sample reports Hino Motors and Kobe Steel. The code here tests how the choice of event date changes the Hino estimates.

| Day 0 (JST) | [0,0] | [−1,+1] | [−3,+3] |
|---|---:|---:|---:|
| 4 March 2022 · public news | −13.4 | −27.0 | −43.2 |
| 7 March 2022 · first session after company release | −14.7 | −38.6 | −40.5 |

Cumulative abnormal log returns in percentage points. The windows overlap. Do not add the rows or interpret their difference as the effect of the wording. News, the announcement and regulatory developments overlap.

## Run without vendor data

Download the repository and run these commands from its root with Python 3.10 or later. Only the standard library is required.

    python check.py
    python -m unittest discover -s tests -v

**Precision.** `check.py` prints each CAR to four decimal places for inspection. The table above, `events.csv` and my research sample (v3) report one decimal place. The script sums the unrounded daily abnormal returns first, then compares `round(car, 1)` with the reference value. For example, the 4 March event-day estimate prints as −13.3884 and is checked against −13.4 log-return percentage points. The sample cannot establish agreement at finer precision.

**Scope.** The public check aggregates eight daily abnormal returns into six windows. The tests also recover known model parameters from synthetic prices and reject missing inputs and insufficient history. This step does not refit the Hino model.

## Refit from closing prices

Obtain the series independently. Vendor price histories are excluded. Create three CSV files under data/ with ISO dates, decimal points and these headers:

| File | Header | Series |
|---|---|---|
| HIN22.csv | date,adjusted_close | Hino Motors (7205), TSE close. The input field name follows the script convention. No split or consolidation in this interval, so the close equals the split-adjusted close. Exclude cash dividends. |
| topix.csv | date,close | TOPIX price index |
| sessions.csv | date | Unique JPX trading sessions, ascending |

Use 24 February 2021 through 10 March 2022 inclusive, or a wider range covering at least 251 sessions before 4 March and three sessions after 7 March. Check the calendar independently. Missing paired closes stop the calculation. Do not interpolate.

    python src/car.py --data data --out results

Inspect coverage.csv, car.csv, daily_ar.csv and inputs_sha256.json. The price-based script checks each estimate against the one-decimal reference with an absolute tolerance of 0.050001 percentage points. A mismatch exits with an error. Inspect price conventions, session alignment and data revisions before changing any inputs.

Fit the OLS market model to 221 daily log returns from 25 February 2021 to 19 January 2022 (−250 through −30 relative to 4 March). Hold the model fixed for both dates. Expected intercept ≈ −0.00031080 and TOPIX slope ≈ 1.29043. Subtract fitted from realised log returns, sum across each inclusive window and multiply by 100. The indicative t-statistic ignores prediction uncertainty and is descriptive only.

## Timing and provenance

- [Reuters report republished by Newsweek Japan](https://www.newsweekjapan.jp/articles/-/203568) establishes public reporting by 12:33 JST on 4 March, before the close. It does not establish the first minute of public knowledge.
- [Hino investor releases](https://www.hino.co.jp/corp/for_investors/disclosure/2022.html) — 4 March at 16:00 JST, after the close. The next trading session was Monday 7 March.
- [Transport ministry](https://www.mlit.go.jp/report/press/jidosha08_hh_004379.html) — same-day disclosure. Exact sequence relative to the issuer remains uncertain.
- The research sample used Yahoo! Finance Japan. The replication used [96ut 2021](https://96ut.com/stock/jikei.php?code=7205&year=2021) and [2022](https://96ut.com/stock/jikei.php?code=7205&year=2022) and a [secondary TOPIX archive](https://github.com/MaxBous/DATA3888_Project_fork/blob/main/TOPIX%20Historical%20Data.csv). The six rounded outputs agree. Independent human review is pending.

## Test scope and reuse

GitHub Actions runs the six window calculations and the test suite on push. Without private inputs, three tests run and one refit is skipped. With all three original CSV files under data/, repeat the test command to include the price-based refit. The public reference values are rounded to one decimal place as in the research sample. The local test also checks the eight unrounded daily residuals against the replication snapshot. AI tools assisted with code preparation and testing. The MIT license covers the code only. No rights to third-party data are granted.
