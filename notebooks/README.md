# Notebooks

The analysis is script-based (`src/`) so every number reproduces
from the command line. If you want to explore interactively, start
Jupyter from the repo root and load the aggregated CSVs in
`outputs/` -- they are small:

```python
import pandas as pd
daily = pd.read_csv("outputs/daily_by_class.csv", parse_dates=["trip_date"])
monthly = pd.read_csv("outputs/monthly_series.csv")
did = pd.read_csv("outputs/did_estimates.csv")
```

Good first explorations: trips by hour (`monthly_by_hour_class.csv`),
pickup-zone changes (`zone_change.csv`), and the monthly series
before/after 5 Jan 2025.
