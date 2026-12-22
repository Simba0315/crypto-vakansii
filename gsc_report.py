"""A daily Search Console record: how Google shows and indexes the site, readable without a browser (17 Dec 2026).

Why: on 17 Dec 2026 Search Console showed 45K pages indexed, 812K "Discovered - currently not indexed", the Jobs enhancement report
down from about 1.1K valid items (5 Dec) to 8, and job addresses sent with the Indexing API on 10 Dec still "URL is unknown to Google".
Until then all of that was seen only in the browser, now and then. This script asks Google once a day (.github/workflows/gsc.yml):

  1. Search Analytics (searchanalytics.query), sc-domain:jobseveryhour.com, web search: clicks, impressions, CTR and position per day
     for the last 28 days; the same split by search appearance (Google Jobs: JOB_LISTING, JOB_DETAILS); the top 25 pages and the top
     25 queries of the last 7 days.
  2. URL Inspection (urlInspection.index.inspect), at most 100 calls a day: the hubs, 4 addresses from each sitemap that is not a job
     list (since 22 Dec 2026, section_sample: which kinds of pages Google leaves out), then a sample of the job addresses the Indexing API
     was sent 3 to 10 days ago (data/indexing_sent.json, the Actions cache record of indexing.py): coverage state, last crawl, Google's
     canonical, indexing state and the JobPosting rich result verdict of each.
  3. data/gsc/YYYY-MM-DD.json (all of it) and one line a day in data/gsc/summary.tsv; gsc.yml keeps both on the data branch
     (gscstore.sh, folder gsc/) and in the Actions cache. Nothing here reaches the public pages.

The key is the Indexing API's (repository secret GOOGLE_INDEXING_KEY, signed by indexing.py's helpers) with the read-only Search Console
scope. Its account owns the domain property, but the Search Console API must also be enabled in its Google Cloud project; when it is
not, or anything else stops the record, the run prints one line saying why and ends without an error. The key is never printed.

    python3 gsc_report.py                  the day's record (needs GOOGLE_INDEXING_KEY)
    python3 gsc_report.py --from DIR       the same, first merging the record kept elsewhere (the data branch's gsc/) into data/gsc
    python3 gsc_report.py --test           checks on made-up answers, no network
"""
import datetime, json, os, random, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import indexing

ROOT = Path(__file__).parent
OUT = Path(os.environ.get("HRN_GSC_DIR") or ROOT / "data" / "gsc")
SITE = indexing.SITE                                   # https://jobseveryhour.com
PROPERTY = os.environ.get("HRN_GSC_PROPERTY") or "sc-domain:" + urllib.parse.urlparse(SITE).netloc
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
API = "https://searchconsole.googleapis.com"
INSPECT_MAX = 100                                      # URL Inspection calls a day (Google allows 2,000 a property)
PER_SECTION = 4                                        # 22 Dec 2026: addresses inspected from each sitemap that is not a job list
HUBS = ["/", "/jobs/", "/remote/", "/entry-level/", "/internships/", "/locations/united-states/"]
SENT_FROM, SENT_TO = 3, 10                             # job addresses the Indexing API was sent this many days ago
COLUMNS = ["date", "clicks", "impressions", "job_listing_impressions", "job_details_impressions",
           "inspected", "indexed_of_inspected", "unknown_of_inspected", "data_day"]


class Stop(Exception):
    """A reason the record cannot be made, said in one line."""


def hint(code, body):
    """One line for a refusal of Google's API: the owner's to-do when the API is off in the key's Cloud project."""
    try: err = json.loads(body).get("error") or {}
    except ValueError: err = {}
    msg = " ".join(((err.get("message") if isinstance(err, dict) else str(err)) or body[:300]).split())   # one line
    low = msg.lower()
    if code == 403 and ("has not been used" in low or "is disabled" in low or "service_disabled" in body.lower()):
        return ("the Search Console API is not enabled in the Google Cloud project of the GOOGLE_INDEXING_KEY account "
                "(owner to-do: enable 'Google Search Console API' there, then wait a few minutes). Google said: " + msg)
    if code == 403 and ("permission" in low or "not have" in low):
        return f"the key's account has no access to {PROPERTY} in Search Console. Google said: " + msg
    if code in (401, 400) and "scope" in low:
        return "the key is not allowed the Search Console scope. Google said: " + msg
    return f"Google answered {code}: " + msg


def call(bearer, method, path, body=None):
    """JSON answer of Google's API; an HTTP error raises urllib's HTTPError with its body read into .text."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Authorization": f"Bearer {bearer}", "Content-Type": "application/json", "User-Agent": indexing.UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        e.text = e.read()[:50000].decode("utf-8", "replace")
        raise


def sign_in():
    raw = os.environ.get("GOOGLE_INDEXING_KEY", "").strip()
    if not raw: raise Stop("no GOOGLE_INDEXING_KEY secret")
    try: key = json.loads(raw)
    except ValueError: raise Stop("the GOOGLE_INDEXING_KEY secret is not the JSON key file's text") from None
    if not key.get("client_email") or not key.get("private_key"): raise Stop("the GOOGLE_INDEXING_KEY secret lacks client_email or private_key")
    indexing.SCOPE = SCOPE                             # indexing.jwt signs whatever scope the module names
    try: return indexing.token(key)
    except urllib.error.HTTPError as e:
        body = e.read()[:500].decode("utf-8", "replace")
        try: why = json.loads(body).get("error_description") or json.loads(body).get("error") or body
        except ValueError: why = body
        raise Stop(f"Google refused the key for the Search Console scope ({e.code}): {why}") from None
    except Exception as ex:                            # noqa: BLE001  (openssl or the network)
        raise Stop(f"could not sign in to Google ({type(ex).__name__})") from None


# ---- 1. Search Analytics ----

def query(api, body):
    site = urllib.parse.quote(PROPERTY, safe="")
    return api("POST", f"/webmasters/v3/sites/{site}/searchAnalytics/query", {"type": "web", "dataState": "all", **body}).get("rows") or []


def row(r, *names):
    out = {n: k for n, k in zip(names, r.get("keys") or [])}
    out.update(clicks=int(r.get("clicks") or 0), impressions=int(r.get("impressions") or 0),
               ctr=round(float(r.get("ctr") or 0), 4), position=round(float(r.get("position") or 0), 2))
    return out


def analytics(api, today):
    start, week = (today - datetime.timedelta(days=27)).isoformat(), (today - datetime.timedelta(days=6)).isoformat()
    end = today.isoformat()
    out = {"from": start, "to": end, "top_from": week}
    out["days"] = [row(r, "date") for r in query(api, {"startDate": start, "endDate": end, "dimensions": ["date"], "rowLimit": 100})]
    out["appearance_total"] = [row(r, "appearance") for r in query(api, {"startDate": start, "endDate": end, "dimensions": ["searchAppearance"], "rowLimit": 100})]
    try:
        by_day = [row(r, "date", "appearance") for r in query(api, {"startDate": start, "endDate": end, "dimensions": ["date", "searchAppearance"], "rowLimit": 1000})]
    except urllib.error.HTTPError as e:
        if e.code != 400: raise
        by_day = []                                    # Google does not group search appearance with another dimension: one call a day
        for i in range(28):
            d = (today - datetime.timedelta(days=27 - i)).isoformat()
            by_day += [{"date": d, **row(r, "appearance")} for r in query(api, {"startDate": d, "endDate": d, "dimensions": ["searchAppearance"], "rowLimit": 100})]
    out["appearance_days"] = by_day
    out["top_pages"] = [row(r, "page") for r in query(api, {"startDate": week, "endDate": end, "dimensions": ["page"], "rowLimit": 25})]
    out["top_queries"] = [row(r, "query") for r in query(api, {"startDate": week, "endDate": end, "dimensions": ["query"], "rowLimit": 25})]
    return out


# ---- 2. URL Inspection ----

def sample(sent, now, n, seed):
    """Up to n job addresses the Indexing API was sent SENT_FROM to SENT_TO days before now, chosen at random (the same each day's seed)."""
    lo, hi = indexing.iso(now - SENT_TO * 86400), indexing.iso(now - SENT_FROM * 86400)
    pool = sorted((u, t) for u, t in (sent or {}).items() if isinstance(t, str) and lo <= t <= hi)
    return sorted(random.Random(seed).sample(pool, min(n, len(pool))), key=lambda x: x[1])


def section_sample(seed, per=PER_SECTION, get=None):
    """[(address, "sec:<sitemap>", None)]: per addresses chosen at random (the same each day's seed) from each sitemap the index names
    that is not a job list (the resume pages, salaries, companies, places, the other pages), so the record shows which part of the site
    Google leaves out (22 Dec 2026: 42.4K of 890K addresses indexed, and nothing said which kinds)."""
    import re as re_
    get = get or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": indexing.UA}), timeout=60).read().decode("utf-8", "replace"))
    locs = lambda xml: re_.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
    out, rnd = [], random.Random(seed)
    try: kids = locs(get(f"{SITE}/sitemap.xml"))
    except Exception: return out                       # noqa: BLE001  (no index today: the hubs and jobs are still inspected)
    for k in kids:
        name = k.rsplit("/", 1)[-1].removesuffix(".xml").removeprefix("sitemap-")
        if name.startswith("jobs"): continue
        try: urls = locs(get(k))
        except Exception: continue                     # noqa: BLE001
        out += [(u, f"sec:{name}", None) for u in rnd.sample(urls, min(per, len(urls)))]
    return out


def inspected(url, kind, sent_at, answer):
    res = answer.get("inspectionResult") or {}
    ix, rich = res.get("indexStatusResult") or {}, res.get("richResultsResult") or {}
    jobs = [d for d in rich.get("detectedItems") or [] if "job" in str(d.get("richResultType", "")).lower()]
    issues = sorted({f"{i.get('severity', '')}: {i.get('issueMessage', '')}" for d in jobs for it in d.get("items") or [] for i in it.get("issues") or []})
    return {"url": url, "kind": kind, "sent_at": sent_at, "verdict": ix.get("verdict"), "coverageState": ix.get("coverageState"),
            "indexingState": ix.get("indexingState"), "lastCrawlTime": ix.get("lastCrawlTime"), "pageFetchState": ix.get("pageFetchState"),
            "robotsTxtState": ix.get("robotsTxtState"), "googleCanonical": ix.get("googleCanonical"), "userCanonical": ix.get("userCanonical"),
            "crawledAs": ix.get("crawledAs"), "sitemap": ix.get("sitemap"),
            "rich_verdict": rich.get("verdict"), "rich_types": [d.get("richResultType") for d in rich.get("detectedItems") or []],
            "jobposting": ("found" if jobs else "not found") + (f", {rich.get('verdict')}" if jobs and rich.get("verdict") else ""),
            "jobposting_issues": issues}


def inspect_all(api, targets, pause=0.3):
    out, error = [], None
    for url, kind, sent_at in targets[:INSPECT_MAX]:
        try:
            a = api("POST", "/v1/urlInspection/index:inspect", {"inspectionUrl": url, "siteUrl": PROPERTY, "languageCode": "en-US"})
        except urllib.error.HTTPError as e:
            if not out and e.code in (401, 403): raise
            error = hint(e.code, getattr(e, "text", "")); break
        except (urllib.error.URLError, OSError) as ex:
            error = f"inspection stopped: {type(ex).__name__}"; break
        out.append(inspected(url, kind, sent_at, a))
        if pause: time.sleep(pause)
    return out, error


def is_indexed(r):
    return r.get("verdict") == "PASS" or "indexed" in str(r.get("coverageState", "")).lower() and "not indexed" not in str(r.get("coverageState", "")).lower()


def is_unknown(r):
    return "unknown to google" in str(r.get("coverageState", "")).lower()


# ---- 3. the record ----

def summary_line(today, a, ins):
    days = sorted(a.get("days") or [], key=lambda r: r["date"])
    cut = (today - datetime.timedelta(days=2)).isoformat()   # the newest day at least two days old: Google's figures settle by then
    pick = [r for r in days if r["date"] <= cut] or days
    d = pick[-1] if pick else {}
    day = d.get("date", "")
    app = {r["appearance"]: r["impressions"] for r in a.get("appearance_days") or [] if r.get("date") == day}
    return {"date": today.isoformat(), "clicks": d.get("clicks", ""), "impressions": d.get("impressions", ""),
            "job_listing_impressions": app.get("JOB_LISTING", 0) if day else "", "job_details_impressions": app.get("JOB_DETAILS", 0) if day else "",
            "inspected": len(ins), "indexed_of_inspected": sum(map(is_indexed, ins)), "unknown_of_inspected": sum(map(is_unknown, ins)),
            "data_day": day}


def read_tsv(p):
    try: lines = Path(p).read_text().splitlines()
    except OSError: return {}
    if not lines: return {}
    head = lines[0].split("\t")
    return {r[0]: dict(zip(head, r)) for r in (ln.split("\t") for ln in lines[1:] if ln.strip())}


def write_tsv(p, rows):
    text = "\t".join(COLUMNS) + "\n" + "".join("\t".join(str(rows[k].get(c, "")) for c in COLUMNS) + "\n" for k in sorted(rows))
    Path(p).write_text(text)


def merge_from(src, out=OUT):
    """The record kept elsewhere (the data branch's gsc/) into out: day files it lacks, and summary lines by date (out's win)."""
    src, out = Path(src), Path(out)
    if not src.is_dir(): return 0
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in src.glob("????-??-??.json"):
        if not (out / f.name).exists(): (out / f.name).write_bytes(f.read_bytes()); n += 1
    rows = {**read_tsv(src / "summary.tsv"), **read_tsv(out / "summary.tsv")}
    if rows: write_tsv(out / "summary.tsv", rows)
    return n


def save(today, report, line, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{today.isoformat()}.json").write_text(json.dumps(report, indent=1, sort_keys=True))
    rows = read_tsv(out / "summary.tsv")
    rows[line["date"]] = line
    write_tsv(out / "summary.tsv", rows)


def show(a, ins, line, error):
    print(f"gsc: {PROPERTY}, web search, {a['from']} to {a['to']} (newest days are still incomplete)")
    print("  day         clicks  impressions   ctr    position   job_listing  job_details")
    app = {}
    for r in a.get("appearance_days") or []: app.setdefault(r["date"], {})[r["appearance"]] = r["impressions"]
    for r in sorted(a["days"], key=lambda r: r["date"]):
        j = app.get(r["date"], {})
        print(f"  {r['date']}  {r['clicks']:6}  {r['impressions']:11}  {r['ctr'] * 100:5.2f}%  {r['position']:8.1f}   {j.get('JOB_LISTING', 0):11}  {j.get('JOB_DETAILS', 0):11}")
    print("  by search appearance, 28 days: " + (", ".join(f"{r['appearance']} {r['impressions']} impr / {r['clicks']} clicks" for r in a["appearance_total"]) or "none"))
    print("  top pages, 7 days: " + "; ".join(f"{r['page'].replace(SITE, '') or '/'} {r['clicks']}c/{r['impressions']}i" for r in a["top_pages"][:10]))
    print("  top queries, 7 days: " + "; ".join(f"{r['query']} {r['clicks']}c/{r['impressions']}i" for r in a["top_queries"][:10]))
    states = {}
    for r in ins: states[str(r.get("coverageState"))] = states.get(str(r.get("coverageState")), 0) + 1
    print(f"  inspected {len(ins)}: indexed {line['indexed_of_inspected']}, unknown to Google {line['unknown_of_inspected']}; "
          + ", ".join(f"{k} {v}" for k, v in sorted(states.items(), key=lambda x: -x[1])))
    for r in ins:
        if r["kind"] == "hub":
            print(f"    {r['url'].replace(SITE, '') or '/'}: {r['coverageState']}, crawled {r['lastCrawlTime'] or '-'}, canonical {r['googleCanonical'] or '-'}")
    secs = {}
    for r in ins:
        if r["kind"].startswith("sec:"): secs.setdefault(r["kind"][4:], []).append(r)
    if secs:
        print("    by sitemap: " + "; ".join(f"{k} {sum(map(is_indexed, v))} of {len(v)} indexed" + (f", {sum(map(is_unknown, v))} unknown" if any(map(is_unknown, v)) else "")
                                         for k, v in sorted(secs.items())))
    jobs = [r for r in ins if r["kind"] == "job"]
    if jobs:
        print(f"    jobs sent {SENT_FROM}-{SENT_TO} days ago: {len(jobs)} inspected, crawled {sum(1 for r in jobs if r['lastCrawlTime'])}, "
              f"JobPosting found {sum(1 for r in jobs if r['jobposting'].startswith('found'))}")
    if error: print("  inspection stopped early: " + error)
    print("  summary: " + " ".join(f"{c}={line[c]}" for c in COLUMNS))


def run(api, now, sent, out=OUT, sections=None):
    today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    a = analytics(api, today)
    targets = [(SITE + h, "hub", None) for h in HUBS]
    targets += (section_sample(today.isoformat()) if sections is None else sections)[:INSPECT_MAX // 2]
    targets += [(u, "job", t) for u, t in sample(sent, now, INSPECT_MAX - len(targets), today.isoformat())]
    ins, error = inspect_all(api, targets, pause=0 if out != OUT else 0.3)
    line = summary_line(today, a, ins)
    save(today, {"property": PROPERTY, "made": indexing.iso(now), "analytics": a, "inspections": ins, "inspection_error": error,
                 "summary": line}, line, out)
    show(a, ins, line, error)
    return line


def main(argv):
    if "--test" in argv: return test()
    if "--from" in argv:
        i = argv.index("--from")
        if i + 1 < len(argv): print(f"gsc: {merge_from(argv[i + 1])} day files restored from the kept record")
    try:
        bearer = sign_in()
        api = lambda m, p, b=None: call(bearer, m, p, b)
        run(api, time.time(), indexing.load_state().get("sent"))
    except Stop as s:
        print("gsc: no record today: " + str(s)); return 0
    except urllib.error.HTTPError as e:
        print("gsc: no record today: " + hint(e.code, getattr(e, "text", ""))); return 0
    except (urllib.error.URLError, OSError) as ex:
        print(f"gsc: no record today: could not reach Google ({type(ex).__name__})"); return 0
    return 0


# ---- checks on made-up answers ----

def test_sections():
    pages = {f"{SITE}/sitemap.xml": f"<sitemapindex><sitemap><loc>{SITE}/sitemaps/resume.xml</loc></sitemap><sitemap><loc>{SITE}/sitemap-jobs-1.xml</loc></sitemap>"
                                    f"<sitemap><loc>{SITE}/sitemaps/salaries.xml</loc></sitemap></sitemapindex>",
             f"{SITE}/sitemaps/resume.xml": "".join(f"<url><loc>{SITE}/resume/examples/r{i}/</loc></url>" for i in range(10)),
             f"{SITE}/sitemaps/salaries.xml": f"<url><loc>{SITE}/salaries/a/</loc></url>"}
    got = section_sample("2026-12-22", get=lambda u: pages[u])
    assert [k for _, k, _ in got] == ["sec:resume"] * 4 + ["sec:salaries"], got
    assert got == section_sample("2026-12-22", get=lambda u: pages[u]) and all(u.startswith(SITE) for u, _, _ in got)
    assert section_sample("x", get=lambda u: 1 / 0) == []


def test():
    test_sections()
    import calendar, contextlib, io, tempfile
    now = calendar.timegm((2026, 12, 17, 0, 0, 0))     # 17 Dec 2026 00:00 UTC
    today = datetime.date(2026, 12, 17)
    sent = {f"{SITE}/jobs/a{i}/": indexing.iso(now - d * 86400 - 3600) for i, d in enumerate([1, 2, 4, 5, 6, 9, 11, 20])}
    s = sample(sent, now, 54, "2026-12-17")
    assert [u for u, _ in s] == [f"{SITE}/jobs/a{i}/" for i in (5, 4, 3, 2)], s   # 4 to 9 days ago; 1, 2, 11, 20 left out
    assert len(sample(sent, now, 2, "x")) == 2 and sample(sent, now, 2, "x") == sample(sent, now, 2, "x")

    calls = []
    def api(method, path, body=None):
        calls.append((path, body))
        if path.endswith("searchAnalytics/query"):
            dims = body["dimensions"]
            if dims == ["date"]:
                return {"rows": [{"keys": [f"2026-12-{d:02}"], "clicks": d, "impressions": 100 * d, "ctr": d / 100 / d, "position": 9.5} for d in range(1, 18)]}
            if dims == ["date", "searchAppearance"]:
                raise urllib.error.HTTPError(path, 400, "bad", {}, io.BytesIO(b'{"error":{"message":"searchAppearance cannot be grouped"}}'))
            if dims == ["searchAppearance"]:
                return {"rows": [{"keys": ["JOB_LISTING"], "clicks": 1, "impressions": 7}, {"keys": ["JOB_DETAILS"], "clicks": 0, "impressions": 3}]}
            if dims == ["page"]: return {"rows": [{"keys": [SITE + "/jobs/"], "clicks": 5, "impressions": 50, "ctr": 0.1, "position": 4}]}
            if dims == ["query"]: return {"rows": [{"keys": ["remote jobs"], "clicks": 2, "impressions": 40, "ctr": 0.05, "position": 12}]}
        if path == "/v1/urlInspection/index:inspect":
            u = body["inspectionUrl"]
            assert body["siteUrl"] == PROPERTY
            if u.endswith("/a2/"): return {"inspectionResult": {"indexStatusResult": {"verdict": "NEUTRAL", "coverageState": "URL is unknown to Google"}}}
            return {"inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted and indexed", "indexingState": "INDEXING_ALLOWED",
                                                               "lastCrawlTime": "2026-12-15T10:00:00Z", "googleCanonical": u},
                                         "richResultsResult": {"verdict": "PASS", "detectedItems": [{"richResultType": "Job posting", "items": [{"name": "x", "issues": [{"issueMessage": "Missing field \"baseSalary\"", "severity": "WARNING"}]}]}]}}}
        raise AssertionError(path)

    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "gsc"
        with contextlib.redirect_stdout(io.StringIO()) as shown: line = run(api, now, sent, out, sections=[])
        assert "unknown to Google 1" in shown.getvalue() and "jobs sent 3-10 days ago: 4 inspected" in shown.getvalue()
        assert line["data_day"] == "2026-12-15" and line["clicks"] == 15 and line["impressions"] == 1500, line
        assert line["job_listing_impressions"] == 7 and line["job_details_impressions"] == 3, line   # from the one-call-a-day fallback
        assert line["inspected"] == 6 + 4 and line["unknown_of_inspected"] == 1 and line["indexed_of_inspected"] == 9, line
        n_insp = sum(1 for p, _ in calls if "urlInspection" in p)
        assert n_insp == 10 <= INSPECT_MAX
        rec = json.loads((out / "2026-12-17.json").read_text())
        job = next(r for r in rec["inspections"] if r["url"].endswith("/a3/"))
        assert job["jobposting"] == "found, PASS" and job["jobposting_issues"] == ['WARNING: Missing field "baseSalary"'] and job["sent_at"]
        assert len(rec["analytics"]["appearance_days"]) == 56 and rec["analytics"]["top_pages"][0]["clicks"] == 5
        # a second run the same day replaces its line; another day adds one
        with contextlib.redirect_stdout(io.StringIO()):
            run(api, now + 3600, sent, out, sections=[])
            run(api, now + 86400, sent, out, sections=[])
        rows = read_tsv(out / "summary.tsv")
        assert list(rows) == ["2026-12-17", "2026-12-18"] and rows["2026-12-18"]["inspected"] == "10", rows
        # the kept record merged in: missing days come back, lines of both kept
        other = Path(d) / "branch"; other.mkdir()
        (other / "2026-12-10.json").write_text("{}")
        write_tsv(other / "summary.tsv", {"2026-12-10": {"date": "2026-12-10", "clicks": 3}, "2026-12-17": {"date": "2026-12-17", "clicks": 999}})
        assert merge_from(other, out) == 1 and (out / "2026-12-10.json").exists()
        rows = read_tsv(out / "summary.tsv")
        assert list(rows) == ["2026-12-10", "2026-12-17", "2026-12-18"] and rows["2026-12-17"]["clicks"] == "15", rows

    # refusals: one clear line, the owner's to-do when the API is off
    off = json.dumps({"error": {"code": 403, "status": "PERMISSION_DENIED", "message": "Google Search Console API has not been used in project 123 before or it is disabled. Enable it by visiting https://console.developers.google.com/apis/api/searchconsole.googleapis.com/overview?project=123 then retry."}})
    assert hint(403, off).startswith("the Search Console API is not enabled") and "project=123" in hint(403, off)
    assert "no access" in hint(403, json.dumps({"error": {"message": "User does not have sufficient permission for site 'sc-domain:x'."}}))
    assert hint(500, "oops") == "Google answered 500: oops"
    def refused(m, p, b=None):
        raise urllib.error.HTTPError(p, 403, "Forbidden", {}, io.BytesIO(off.encode()))
    try:
        with contextlib.redirect_stdout(io.StringIO()): run(lambda m, p, b=None: call_fake(refused, m, p, b), now, sent, Path(tempfile.mkdtemp()), sections=[])
    except urllib.error.HTTPError as e: assert "not enabled" in hint(e.code, e.text)
    else: raise AssertionError("a refusal must stop the run")
    old = os.environ.pop("GOOGLE_INDEXING_KEY", None)
    try:
        try: sign_in(); raise AssertionError
        except Stop as s: assert str(s) == "no GOOGLE_INDEXING_KEY secret"
        os.environ["GOOGLE_INDEXING_KEY"] = "not json"
        try: sign_in(); raise AssertionError
        except Stop as s: assert "not the JSON" in str(s)
    finally:
        os.environ.pop("GOOGLE_INDEXING_KEY", None)
        if old is not None: os.environ["GOOGLE_INDEXING_KEY"] = old
    print("gsc_report: all checks passed")
    return 0


def call_fake(fn, m, p, b):
    """call()'s handling of an HTTP error (its body kept in .text), around a made-up answer."""
    try: return fn(m, p, b)
    except urllib.error.HTTPError as e:
        e.text = e.read()[:2000].decode("utf-8", "replace"); raise


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
