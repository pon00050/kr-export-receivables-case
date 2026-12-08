# Data

- `dart_figures.csv`: every figure quoted from Moneual's audited filings, with fiscal year, DART receipt number,
  location in the filing, value in thousands of won and unit. "Receivables transferred" are receivables the company
  sold to financial institutions and removed from its balance sheet; they are not additional revenue.
- `ratios.csv`: each ratio, computed from those figures, with the share the filing states where it states one.
- `headline.csv`: every number quoted on the site and its source.
- `comtrade_queries.csv`: every UN Comtrade query used, with its exact address and the SHA-256 fingerprint of the
  response as retrieved on 8 December 2026.

The filings and the Comtrade responses themselves are not redistributed here. Recompute every number with
`python3 code/verify_public.py --fetch` from the repository root.

Source credit: DART, Financial Supervisory Service (Republic of Korea); UN Comtrade Database, United Nations
Statistics Division.
