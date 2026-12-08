# Export receivables case: what Moneual's audited filings disclosed, FY2008–2013

In FY2013 the Korean exporter Moneual transferred **₩1,058,056 million** of trade receivables to financial
institutions, **92.7%** of its audited revenue of ₩1,140,985 million, and its audited notes said so. The same notes show
**89.1%** of sales going to four listed customers and **92.3%** of purchases coming from two listed suppliers. The company's fake
exports were announced by the Korea Customs Service in 2014. This repository shows what the public filings disclosed,
why national trade statistics cannot pick out the company, and what that does not show.

**Site:** https://pon00050.github.io/kr-export-receivables-case/

- **Findings in five lines:** the [home page](https://pon00050.github.io/kr-export-receivables-case/).
- **Conditions, not accusations.** It names one company, as the subject of public filings and of a criminal case that
  ended in a first-instance conviction (reported in the press), and makes no claim about any person or other firm.

## Check it

```
python3 code/verify_public.py --fetch
```

(`python` on Windows.) Python 3.8 or newer, standard library only, a few minutes. It downloads every UN Comtrade query
listed in `data/` onto your own computer (into `source_cache/`) and recomputes every number. Set `OPENDART_KEY` to a
free OpenDART key to re-extract the filing figures too. Without `--fetch` it checks every file against
`SHA256SUMS.txt` and the arithmetic, offline.

## Related

- [Virginia By the Books](https://pon00050.github.io/va-by-the-books/): Virginia local-government finances, read the
  way an accountant reads them.
- [China–Malaysia crude oil trade gap](https://pon00050.github.io/cn-my-crude-mirror/): a mirror-statistics gap and the
  controls that make it meaningful.
- [Korea–Iran condensate](https://pon00050.github.io/kr-ir-condensate-closure/): how much of South Korea's oil from Iran
  was condensate.

## This repository

| path | contents |
|---|---|
| `data/` | the data files (see `data/README.md`) |
| `code/verify_public.py` | the check script |
| `docs/` | the published site, generated and never edited by hand; `docs/SHA256SUMS.txt` fingerprints it |

## Contact and corrections

Open an issue in this repository. Corrections are listed on the site's Corrections page.

## License

Text and data compiled here: [CC BY 4.0](LICENSE). Code: [MIT](LICENSE-CODE). Third-party records remain under their
own terms (see the Sources page).

## Citation

See `CITATION.cff`.
