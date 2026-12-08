#!/usr/bin/env python3
"""Recompute every number this site publishes. Standard library only (Python 3.8+). Exit 1 on any difference.

    python3 code/verify_public.py                  # offline: file fingerprints, and every ratio from data/dart_figures.csv
    python3 code/verify_public.py --fetch          # also download each UN Comtrade query (no key needed) into source_cache/
                                                   # and recompute the trade figures quoted on the site
    python3 code/verify_public.py --from-dir DIR   # same, reading saved responses named q_<first 16 hex of sha1(url)>.json
    OPENDART_KEY=... python3 code/verify_public.py --fetch
                                                   # also re-download the five audited filings from OpenDART (free key:
                                                   # https://opendart.fss.or.kr) and re-extract every filing figure

The Comtrade responses are not redistributed here (permission pending). A changed byte in a re-downloaded response
is reported for information only: the source revises data and reorders rows. Only a changed figure fails.
"""
import csv, hashlib, io, json, os, pathlib, re, sys, time, urllib.request, zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
UA = "verify_public.py (independent research; https://github.com/pon00050/kr-export-receivables-case)"
FAILS = []


def check(ok, label, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + label + (f"  [{detail}]" if detail else ""))
    if not ok:
        FAILS.append(label)


def guard(label, fn):
    try:
        fn()
    except (KeyError, ValueError, TypeError, ZeroDivisionError, IndexError, AttributeError) as e:
        check(False, label, f"{type(e).__name__}: {e}")


def rows(name):
    return list(csv.DictReader((DATA / name).open(encoding="utf-8")))


# ------------------------------------------------------------------ 1. fingerprints
def fingerprints():
    sums = ROOT / "SHA256SUMS.txt"
    if not sums.exists():
        check(False, "SHA256SUMS.txt present")
        return
    bad = []
    for ln in sums.read_text(encoding="utf-8").splitlines():
        h, rel = ln.split("  ", 1)
        p = ROOT / rel
        if rel.startswith("data/") and (not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != h):
            bad.append(rel)
    check(not bad, "data/ files match SHA256SUMS.txt", ", ".join(bad))


# ------------------------------------------------------------------ 2. arithmetic from the filing figures
def arithmetic():
    F = rows("dart_figures.csv")
    H = {r["id"]: r["value"] for r in rows("headline.csv")}

    def fig(fy, start):
        xs = [int(r["value_krw_thousand"]) for r in F if int(r["fiscal_year"]) == fy and r["item"].startswith(start)]
        if len(xs) != 1:
            raise ValueError(f"{start} FY{fy}: {len(xs)} rows")
        return xs[0]

    cases = {
        "receivables transferred / revenue, FY2013": (fig(2013, "trade receivables"), fig(2013, "revenue")),
        "receivables transferred / revenue, FY2012": (fig(2012, "trade receivables"), fig(2012, "revenue")),
        "customers A-D (as listed in the note) / revenue, FY2013": (sum(fig(2013, f"sales to customer {c}") for c in "ABCD"), fig(2013, "revenue")),
        "suppliers E-F (as listed in the note) / purchases, FY2013": (fig(2013, "purchases from supplier E") + fig(2013, "purchases from supplier F"),
                                                    fig(2013, "total purchases")),
        "supplier E / purchases, FY2012": (fig(2012, "purchases from supplier E"), fig(2012, "total purchases")),
    }
    for name, (n, d) in cases.items():
        got = f"{100 * n / d:.1f}"
        check(got == H["ratio: " + name], name, f"recomputed {got}%, published {H['ratio: ' + name]}%")
    check(fig(2013, "sales to customers A-D") == sum(fig(2013, f"sales to customer {c}") for c in "ABCD"),
          "customers A-D add to the note's own subtotal")
    g = f"{fig(2013, 'product sales') / fig(2008, 'product sales'):.1f}"
    check(g == H["product sales FY2013 / FY2008"], "product sales growth FY2008-FY2013", f"{g} times")
    for r in rows("ratios.csv"):
        if r["stated_in_filing_pct"]:
            check(abs(float(r["computed_pct"]) - float(r["stated_in_filing_pct"])) <= 0.5,
                  f"agrees with the share the filing itself states: {r['ratio']}", f"{r['computed_pct']} vs {r['stated_in_filing_pct']}")


# ------------------------------------------------------------------ 3. UN Comtrade (no key)
def get(url, dst, tries=4):
    if dst.exists():
        return dst.read_bytes()
    for t in range(tries):
        try:
            body = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90).read()
            dst.write_bytes(body)
            time.sleep(1.1)
            return body
        except OSError as e:
            print(f"    retry {t + 1}/{tries} {type(e).__name__}")
            time.sleep(6 * (t + 1))
    raise ValueError(f"could not download {url}")


def comtrade(cache):
    Q = rows("comtrade_queries.csv")
    H = {r["id"]: r["value"] for r in rows("headline.csv")}
    check(len(Q) > 50 and all(q["query_url"].startswith("https://comtradeapi.un.org/public/v1/preview/") for q in Q),
          f"{len(Q)} query addresses listed")
    vals, changed = {}, 0
    for i, q in enumerate(Q, 1):
        dst = cache / ("q_" + hashlib.sha1(q["query_url"].encode()).hexdigest()[:16] + ".json")
        body = get(q["query_url"], dst) if FETCH else dst.read_bytes()
        changed += hashlib.sha256(body).hexdigest() != q["raw_sha256"]
        tot = [x for x in json.loads(body).get("data") or []
               if x.get("partner2Code") in (0, None) and x.get("motCode") in (0, None) and x.get("customsCode") in ("C00", None)]
        if len(tot) > 1:
            raise ValueError(f"several total rows in {q['query_url']}")
        vals[(q["reporter"], q["partner"], q["flow"], q["hs"], int(q["year"]))] = tot[0]["primaryValue"] if tot else 0
        if i % 20 == 0:
            print(f"    {i}/{len(Q)} responses read")
    print(f"  info  {changed} of {len(Q)} responses differ byte-for-byte from the retrieval fingerprint (revisions are normal)")
    Y = range(2010, 2015)
    c = lambda r, p, f, h, y: vals[(r, p, f, h, y)]

    def same(hid, got, fmt=None):
        pub = H[hid]
        ok = (fmt and fmt.format(got) == pub) or (not fmt and abs(float(pub) - got) <= 1)
        check(bool(ok), hid, f"recomputed {fmt.format(got) if fmt else got:}, published {pub}")

    hk = [c("410", "344", "X", "8471", y) for y in Y]
    same("Korea->Hong Kong HS 8471, lowest year 2010-2014", min(hk))
    same("Korea->Hong Kong HS 8471, highest year 2010-2014", max(hk))
    same("Korea->Hong Kong HS 847141/847149/847150, highest single line-year 2010-2014",
         max(c("410", "344", "X", h, y) for h in ("847150", "847149", "847141") for y in Y))
    w = [c("410", "0", "X", "8471", y) for y in Y]
    same("Korea->World HS 8471, lowest year 2010-2014", min(w))
    same("Korea->World HS 8471, highest year 2010-2014", max(w))
    ctl = [c("842", "410", "M", "8471", y) / c("410", "842", "X", "8471", y) for y in Y]
    same("control: US imports from Korea / Korea exports to US, HS 8471, lowest year 2010-2014", min(ctl), "{:.2f}")
    same("control: US imports from Korea / Korea exports to US, HS 8471, highest year 2010-2014", max(ctl), "{:.2f}")
    check(all(c("410", "344", "X", "8471", y) <= c("410", "0", "X", "8471", y) for y in Y),
          "coherence: each year, exports to Hong Kong are within exports to the world")
    check(all(c("410", "344", "X", h, y) <= c("410", "344", "X", "8471", y) for h in ("847150", "847149", "847141") for y in Y),
          "coherence: each subheading is within its heading, every year")


# ------------------------------------------------------------------ 4. OpenDART (optional, needs the reader's own key)
def dart(key, cache):
    F = rows("dart_figures.csv")
    pats = {"product sales": r"제품매출 ([\d,]{9,}) ", "revenue": r"총 매출액 ([\d,]{9,}) ",
            "trade receivables transferred": r"금융기관에 ([\d,]+)백만원\(전기"}
    units = {"20100405000321": 1000, "20110331002502": 1000, "20120402000083": 1000, "20130401001062": 1, "20140407000329": 1}
    for rno, div in units.items():
        dst = cache / f"dart_{rno}.zip"
        body = get(f"https://opendart.fss.or.kr/api/document.xml?crtfc_key={key}&rcept_no={rno}", dst)
        z = zipfile.ZipFile(io.BytesIO(body))
        txt = re.sub(r"\s+", " ", " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "replace")) for n in z.namelist()))
        for start, rx in pats.items():
            pub = [r for r in F if r["receipt_no"] == rno and r["item"].startswith(start) and "prior-year" not in r["location"]]
            if not pub:
                continue
            m = re.findall(rx, txt)
            mult = 1000 if start.startswith("trade") else 1
            got = round(int(m[0].replace(",", "")) * mult / div) if len(m) == 1 else None
            check(got == int(pub[0]["value_krw_thousand"]), f"OpenDART {rno}: {start}", f"re-extracted {got}, published {pub[0]['value_krw_thousand']}")


if __name__ == "__main__":
    FETCH = "--fetch" in sys.argv
    src = sys.argv[sys.argv.index("--from-dir") + 1] if "--from-dir" in sys.argv else None
    print("1. fingerprints"); fingerprints()
    print("2. arithmetic from the audited-filing figures"); guard("arithmetic", arithmetic)
    if FETCH or src:
        cache = pathlib.Path(src) if src else ROOT / "source_cache"
        cache.mkdir(exist_ok=True)
        print("3. UN Comtrade"); guard("comtrade", lambda: comtrade(cache))
        key = os.environ.get("OPENDART_KEY")
        if key and FETCH:
            print("4. OpenDART"); guard("dart", lambda: dart(key, cache))
        else:
            print("4. OpenDART: not re-fetched (set OPENDART_KEY and use --fetch to re-extract the filing figures)")
    else:
        print("3-4. sources not re-fetched (use --fetch)")
    print("RESULT:", "ALL CHECKS PASS" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)
