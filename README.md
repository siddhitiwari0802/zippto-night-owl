# Zippto Night Owl

**Late-night delivery lost ₹6.32 lakh over eight weeks.** Each night order earned ₹48.71 before store costs. The average store charge was ₹70.23 per delivery. Restore the fee and test a smaller service area before adding stores.

[Open the Streamlit dashboard](https://zippto-night-owl-siddhi.streamlit.app/) · [Read the CFO memo and report](https://siddhitiwari0802.github.io/zippto-night-owl/Night-Owl.pdf) · [See the 12 answers and SQL](ANSWERS.md)

## What the decision rests on

| Launch period | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Gross order value | ₹475.08 | ₹575.30 |
| On time | 80.31% | 66.58% |
| GMV refunded | 2.72% | 1.81% |
| Contribution per order | −₹21.52 | ₹97.17 |

- Hyderabad lost the most per night delivery at ₹52.14. Gurugram lost the most in total at ₹265,380. Those are different operational questions.
- Free delivery increased night orders per assigned user by 14.85% (95% CI 9.99% to 19.72%). The waiver reduced variable contribution by ₹12.48 per assigned user. The last two weeks showed no clear demand gain.
- 85.72% of night buyers placed a second night order. Daytime demand was almost identical for night buyers and everyone else. The four-week forecast is 14,152 deliveries at unchanged pricing and coverage.

## Explore the dashboard

Start in **Overview** with the eight launch weeks and night orders selected. Filter by city, hour band, week and assignment, then open the store and hour drill-down. **Economics** explains the filtered cost bridge. **Experiment**, **Outlook** and **SQL answers** use fixed study populations so a buyer filter cannot silently remove people assigned to the experiment.

**Ask the data** is a local rule-based query tool. Try “Which city has the lowest night margin?”, “Mumbai night orders by week” or “Compare day and night AOV”. Every new question starts from the launch period unless it specifies a different week.

The primary deployment uses Streamlit Community Cloud. The [backup browser deployment](https://siddhitiwari0802.github.io/zippto-night-owl/) runs the [Streamlit app](app.py) via [stlite](https://github.com/whitphx/stlite). A lightweight overview reads the same data while the Python runtime downloads. If you interact with that overview first, choose **Open Streamlit** when ready. Opening the full app starts a new selection.

## Reproduce the work

From the repository root in a clean Python 3.12 or 3.13 environment, run the following for the dashboard alone.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The full analysis uses the original India AI Open, Round 2, Data Analyst ZIP. Keep it outside the repository and replace the example path below with its location.

```sh
python -m pip install -r requirements-build.txt
python build.py /path/to/1797833337810-zippto_night_owl_v1.1.zip
python verify.py /path/to/1797833337810-zippto_night_owl_v1.1.zip
python test_app.py
python report.py
```

The report is specific to v1.1. Its written interpretation is fixed, while its SQL appendix reads executed answers. Rendering uses Segoe UI and Consolas on Windows, or DejaVu Sans and DejaVu Sans Mono on Linux. The checked-in PDF was rendered on Windows.

The rebuild checks the original archive SHA-256 `51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e`. It uses a temporary extraction directory and an in-memory DuckDB connection. No API key or hosted database is needed.

| File | What to inspect |
|---|---|
| [01_clean.sql](sql/01_clean.sql) | Normalize timestamps and city names, collapse duplicate events, map refunds back to the original purchase and keep delivered orders |
| [02_economics.sql](sql/02_economics.sql) | Price orders and build all 896 enabled store-nights, including any nights with zero orders |
| [03_answers.sql](sql/03_answers.sql) | Execute all 12 queries. [answers.json](data/answers.json) stores their results and SQL |
| [04_experiment.sql](sql/04_experiment.sql) | Build the assigned-user and user-week populations with zeros |
| [analysis.py](analysis.py) | User-level tests, delta-method ratios, adjusted sensitivity analysis, novelty, daytime comparison and forecast |
| [build.py](build.py) | Load the archive, validate joins, generate [audit counts](data/audit.csv) and export [city and hour economics](data/hourly.csv) |
| [verify.py](verify.py) | Reproduce all 12 results with pandas and compare 10 dashboard measures in each city and band |
| [test_app.py](test_app.py) | Exercise six views, combined filters, store and hour selection, no-data behavior, chat and SQL |

## Definitions and limitations

The study runs from 3 August to 22 November 2026. Launch was 28 September at 00:00 IST. Night covers 00:00 inclusive to 04:00 exclusive. Refunds are positive magnitudes linked by stripping the trailing `-R` on credit IDs. Net GMV subtracts refunds. The cost sheet defines revenue as `0.22 × (GMV − discount) + delivery fee`. Reversing 22% of refunds as a sensitivity moves night contribution to −₹24.36 per order.

Each order bears its share of its own store-night before filtering. The SQL ledger separately books the expense of an empty night. The supplied data contain none. For the fee decision, compare variable contribution per assigned user because both arms share the same fixed store costs. The experiment randomized the fee. Everyone had access to night delivery after launch.

The public dataset consists of aggregates and random buyer tokens per store, week, hour and experiment group. The tokens allow exact repeat calculations across arbitrary filters. They change on rebuild, so the compressed file can differ byte-for-byte while all results agree. The raw ZIP, individual orders, timestamps, original customer IDs, rider IDs and token mapping are excluded.

AI assisted with the code, checks and writing. A direct join on refund IDs initially matched zero deliveries. Page 5 documents the correction, independent checks and remaining uncertainty.
