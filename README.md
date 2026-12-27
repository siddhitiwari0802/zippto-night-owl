# Zippto Night Owl

**Night deliveries lost ₹21.52 per order in the first eight weeks.** Day orders contributed ₹97.17. The waiver led to 14.85% more night orders per assigned user, but variable contribution fell by ₹12.48 per assigned user.

[Live Streamlit dashboard](https://siddhitiwari0802.github.io/zippto-night-owl/) · [12 answers with SQL](ANSWERS.md) · [SQL models](sql)

## Run locally

With Python 3.12 or 3.13, run `python -m pip install -r requirements.txt` and `python -m streamlit run app.py`. The repository includes the processed dashboard data. The original archive stays local.

## Rebuild the analysis

Use `python -m pip install -r requirements-build.txt`, then `python build.py /path/to/1797833337810-zippto_night_owl_v1.1.zip`. This runs the SQL, checks the data and rebuilds the answer table, experiment and forecast.

Source: India AI Open, Data Analyst (Gen AI), Round 2, Zippto Night Owl v1.1. Study window 3 August through 22 November 2026. All times are IST. All currency is INR.

Expected SHA-256 `51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e`.
