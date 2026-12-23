"""A daily Search Console record: how Google shows and indexes the site, readable without a browser (17 Dec 2026).

Why: on 17 Dec 2026 Search Console showed 45K pages indexed, 812K "Discovered - currently not indexed", the Jobs enhancement report
down from about 1.1K valid items (5 Dec) to 8, and job addresses sent with the Indexing API on 10 Dec still "URL is unknown to Google".
Until then all of that was seen only in the browser, now and then. This script asks Google once a day (.github/workflows/gsc.yml):

  1. Search Analytics (searchanalytics.query), sc-domain:jobseveryhour.com, web search: clicks, impressions, CTR and position per day
     for the last 28 days; the same split by search appearance (Google Jobs: JOB_LISTING, JOB_DETAILS); the top 25 pages and the top
     25 queries of the last 7 days.
  2. URL Inspection (urlInspection.index.inspect), at most 100 calls a day, in groups that stay comparable from day to day (23 Dec 2026,
     targets): the 6 hubs; 24 fixed addresses, 4 of each family of pages (FAMILIES, kept in panel.json); up to 60 for the control pairs
     of indexing.py (a new job sent through the Indexing API and its twin held back, both inspected 2, 7 and 14 days after); 10 addresses
     an earlier day found with a problem; the rest, the jobs the Indexing API was sent 3 to 10 days ago (data/indexing_sent.json, the
     Actions cache record of indexing.py): coverage state, last crawl, Google's canonical, indexing state and the JobPosting rich result
     verdict of each.
  3. data/gsc/YYYY-MM-DD.json (all of it), one line a day in data/gsc/summary.tsv and one row per inspection in data/gsc/observations.tsv
     (OBS); gsc.yml keeps them on the data branch (gscstore.sh, folder gsc/) and in the Actions cache. Nothing here reaches the public pages.

The key is the Indexing API's (repository secret GOOGLE_INDEXING_KEY, signed by indexing.py's helpers) with the read-only Search Console
scope. Its account owns the domain property, but the Search Console API must also be enabled in its Google Cloud project; when it is
not, or anything else stops the record, the run prints one line saying why and ends without an error. The key is never printed.

    python3 gsc_report.py                  the day's record (needs GOOGLE_INDEXING_KEY)
    python3 gsc_report.py --from DIR       the same, first merging the record kept elsewhere (the data branch's gsc/) into data/gsc
    python3 gsc_report.py --test           checks on made-up answers, no network
"""
import datetime, hashlib, json, os, random, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

import indexing

ROOT = Path(__file__).parent
OUT = Path(os.environ.get("HRN_GSC_DIR") or ROOT / "data" / "gsc")
SITE = indexing.SITE                                   # https://jobseveryhour.com
PROPERTY = os.environ.get("HRN_GSC_PROPERTY") or "sc-domain:" + urllib.parse.urlparse(SITE).netloc
SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
API = "https://searchconsole.googleapis.com"
INSPECT_MAX = 100                                      # URL Inspection calls a day (Google allows 2,000 a property)
HUBS = ["/", "/jobs/", "/remote/", "/entry-level/", "/internships/", "/locations/united-states/"]
SENT_FROM, SENT_TO = 3, 10                             # job addresses the Indexing API was sent this many days ago
# 23 Dec 2026: the families of pages, 4 fixed addresses each (panel), by their path; a role in a place is one whose place has a /locations/ page
FAMILIES = {"companies": r"/companies/(?!compare/)[^/]+/", "roles_place": r"/roles/[^/]+/(?P<place>[^/]+)/",
            "resume": r"/(?:resume/examples|cv-examples|cover-letter-examples)/[^/]+/", "words": r"/resume-words/[^/]+/",
            "salaries": r"/salaries/[^/]+/", "reports": r"/(?:reports|vs|compare|companies/compare)/[^/]+/"}
FAMILY_RX = {k: re.compile(v) for k, v in FAMILIES.items()}
PANEL_PER = 4
PAIR_DAYS = (2, 7, 14)                                 # days after a control pair was formed (indexing.pair_up) that both halves are inspected
PAIR_LATE = 2                                          # a day a skipped run missed is made up this many days later at most
PAIR_MAX, PROBLEMS = 60, 10
OPEN_SECONDS = 120                                     # the most time spent opening job pages to see if they are open (gsc.yml stops at 10 minutes)
OBS = ["snapshot_id", "url", "kind", "family", "ats", "first_seen_at", "cohort", "arm", "checkpoint", "sent_at", "observed_at", "active",
       "verdict", "coverage", "user_canonical", "google_canonical", "last_crawl", "error"]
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


def sitemap_urls(get=None):
    """(every address of the sitemaps the index names that are not job lists (the resume pages, salaries, companies, places, the other
    pages), whether every one of them was read); ([], False) when the index cannot be read.
    23 Dec 2026: the second part says whether a fixed address missing today has left the sitemaps or only sat in one that did not answer
    (the reports family is in two of them, /vs/ in sitemap-pages and /companies/compare/ in sitemap-companies): panel()."""
    get = get or (lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": indexing.UA}), timeout=60).read().decode("utf-8", "replace"))
    locs = lambda xml: re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml)
    out = []
    try: kids = locs(get(f"{SITE}/sitemap.xml"))
    except Exception: return out, False                # noqa: BLE001  (no index today: the hubs and jobs are still inspected)
    whole = bool(kids)
    for k in kids:
        if k.rsplit("/", 1)[-1].removesuffix(".xml").removeprefix("sitemap-").startswith("jobs"): continue
        try: got = locs(get(k))
        except Exception: got = []                     # noqa: BLE001
        whole &= bool(got)                             # one that did not answer, or answered with no address (an error page)
        out += got
    return out, whole


def family(url, places=()):
    """The family of an address (FAMILIES), "job", or "other"."""
    path = "/" + url.split("//", 1)[-1].split("/", 1)[-1] if "//" in url else url
    if path.startswith("/job/"): return "job"
    for name, rx in FAMILY_RX.items():
        m = rx.fullmatch(path)
        if m and (name != "roles_place" or m.group("place") in places): return name
    return "other"


def panel(urls, kept=None, per=PANEL_PER, whole=True):
    """({family: [address]}, the place slugs): per addresses of each family, the same every day (22 to 23 Dec 2026: 4 random ones of each
    sitemap, drawn again every day, so a page was seldom inspected twice and no trend could be read). Those kept from earlier days stay
    while the sitemaps list them; a family the sitemaps gave nothing for today keeps its own; the rest are the first by a fixed hash of
    the address. whole: every sitemap was read today (sitemap_urls); when one was not, no kept address is dropped, since it may be in
    that one (23 Dec 2026)."""
    places = {m.group(1) for u in urls if (m := re.search(r"//[^/]+/locations/([^/]+)/$", u))}
    by = {}
    for u in urls: by.setdefault(family(u, places), set()).add(u)
    out = {}
    for f in FAMILIES:
        have, mine = by.get(f, set()), list((kept or {}).get(f) or [])[:per]
        if not have: out[f] = mine; continue
        keep = [u for u in mine if u in have or not whole]
        out[f] = keep + sorted(have - set(keep), key=lambda u: hashlib.sha1(u.encode()).hexdigest())[:per - len(keep)]
    return out, places


def earlier(out, today, days=PAIR_DAYS[-1] + PAIR_LATE + 4):
    """The inspections of the record's day files before today (a second run of a day does not count its first), oldest first."""
    rows = []
    for i in range(days, 0, -1):
        try: rows += json.loads((Path(out) / f"{(today - datetime.timedelta(days=i)).isoformat()}.json").read_text()).get("inspections") or []
        except (OSError, ValueError, AttributeError): continue
    return [r for r in rows if isinstance(r, dict)]


def pair_targets(pairs, today, seen, room=PAIR_MAX):
    """[(address, "pair", sent_at, about)]: both halves of each control pair (indexing.pair_up) whose day 2, 7 or 14 has come (up to
    PAIR_LATE days late, for a run GitHub skipped) and was not inspected yet (seen: {(pair id, "D+n")}), oldest pairs first, whole pairs,
    at most room addresses."""
    out = []
    for p in sorted((p for p in pairs or [] if isinstance(p, dict)), key=lambda p: (str(p.get("cohort")), str(p.get("id")))):
        try: age = (today - datetime.date.fromisoformat(str(p.get("cohort"))[:10])).days
        except ValueError: continue
        halves = [(arm, p.get(arm)) for arm in ("sent", "held") if isinstance(p.get(arm), dict) and p[arm].get("url")]
        if len(halves) < 2: continue
        for k in PAIR_DAYS:
            if not 0 <= age - k <= PAIR_LATE or (p.get("id"), f"D+{k}") in seen: continue
            if len(out) + 2 > room: return out
            out += [(a["url"], "pair", p.get("sent_at") if arm == "sent" else None,
                     {"family": "job", "ats": p.get("ats") or "", "first_seen_at": a.get("found") or "", "cohort": p.get("id") or "", "arm": arm, "checkpoint": f"D+{k}"})
                    for arm, a in halves]
            break                                      # one day of a pair at a time
    return out


def fetch_error(state):
    """The page fetch state of an inspection when it is an error, else "". 23 Dec 2026: PAGE_FETCH_STATE_UNSPECIFIED is "Unknown fetch
    state" in Google's URL Inspection reference, not a failed fetch, and it was written into the error column (and counted as a problem)."""
    s = str(state or "")
    return "" if s in ("", "SUCCESSFUL", "PAGE_FETCH_STATE_UNSPECIFIED") else s


def trouble(r):
    """Did an inspection find a problem: not indexed, another canonical chosen by Google, or a page Google could not fetch?"""
    g, u = r.get("googleCanonical"), r.get("userCanonical")
    return not is_indexed(r) or bool(g and u and g != u) or bool(fetch_error(r.get("pageFetchState")))


def problem_targets(rows, skip, seed, n=PROBLEMS, places=()):
    """[(address, "problem", None, about)]: n addresses, at random (the day's seed), whose latest inspection in rows found trouble(),
    none of skip and no half of a control pair (those keep their own days)."""
    last = {r["url"]: r for r in rows if r.get("url")}
    bad = sorted(u for u, r in last.items() if u not in skip and r.get("kind") != "pair" and trouble(r))
    return [(u, "problem", None, {"family": family(u, places)}) for u in sorted(random.Random(seed).sample(bad, min(n, len(bad))))]


def job_open(url, get=None):
    """Is the job still open on the live site (True), closed (False), or could its page not be read ("")?"""
    try: page = (get or (lambda u: indexing.fetch(u, timeout=10)[3]))(url)
    except Exception: return ""                        # noqa: BLE001
    return "This job closed" not in page              # build.job_page's banner of a closed job


def inspected(url, kind, sent_at, answer, about=None, at=None):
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
            "jobposting_issues": issues, **(about or {}), "observed_at": indexing.iso(at) if at else "",
            "error": fetch_error(ix.get("pageFetchState"))}


def inspect_all(api, targets, pause=0.3, clock=time.time):
    out, error = [], None
    for url, kind, sent_at, *about in targets[:INSPECT_MAX]:
        try:
            a = api("POST", "/v1/urlInspection/index:inspect", {"inspectionUrl": url, "siteUrl": PROPERTY, "languageCode": "en-US"})
        except urllib.error.HTTPError as e:
            if not out and e.code in (401, 403): raise
            error = hint(e.code, getattr(e, "text", "")); break
        except (urllib.error.URLError, OSError) as ex:
            error = f"inspection stopped: {type(ex).__name__}"; break
        out.append(inspected(url, kind, sent_at, a, about[0] if about else None, clock()))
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


def obs_row(snap, r):
    """One inspection as a row of observations.tsv (OBS)."""
    v = {"snapshot_id": snap, "url": r.get("url"), "kind": r.get("kind"), "family": r.get("family"), "ats": r.get("ats"), "first_seen_at": r.get("first_seen_at"),
         "cohort": r.get("cohort"), "arm": r.get("arm"), "checkpoint": r.get("checkpoint"), "sent_at": r.get("sent_at"), "observed_at": r.get("observed_at"),
         "active": {True: "yes", False: "no"}.get(r.get("active"), ""), "verdict": r.get("verdict"), "coverage": r.get("coverageState"),
         "user_canonical": r.get("userCanonical"), "google_canonical": r.get("googleCanonical"), "last_crawl": r.get("lastCrawlTime"), "error": r.get("error")}
    return {k: " ".join(str(v[k] if v[k] is not None else "").split()) for k in OBS}


def read_obs(p):
    """{(snapshot_id, url): row} of observations.tsv."""
    try: lines = Path(p).read_text().splitlines()
    except OSError: return {}
    head = lines[0].split("\t") if lines else []
    return {(r[0], r[1]): dict(zip(head, r)) for r in (ln.split("\t") for ln in lines[1:] if ln.strip()) if len(r) > 1}


def write_obs(p, rows):
    Path(p).write_text("\t".join(OBS) + "\n" + "".join("\t".join(rows[k].get(c, "") for c in OBS) + "\n" for k in sorted(rows)))


def merge_from(src, out=OUT):
    """The record kept elsewhere (the data branch's gsc/) into out: day files it lacks, summary lines by date and observation rows by day
    and address (out's win), and the fixed addresses (panel.json) when out has none."""
    src, out = Path(src), Path(out)
    if not src.is_dir(): return 0
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in src.glob("????-??-??.json"):
        if not (out / f.name).exists(): (out / f.name).write_bytes(f.read_bytes()); n += 1
    rows = {**read_tsv(src / "summary.tsv"), **read_tsv(out / "summary.tsv")}
    if rows: write_tsv(out / "summary.tsv", rows)
    obs = {**read_obs(src / "observations.tsv"), **read_obs(out / "observations.tsv")}
    if obs: write_obs(out / "observations.tsv", obs)
    if (src / "panel.json").exists() and not (out / "panel.json").exists(): (out / "panel.json").write_bytes((src / "panel.json").read_bytes())
    return n


def save(today, report, line, out=OUT):
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{today.isoformat()}.json").write_text(json.dumps(report, indent=1, sort_keys=True))
    rows = read_tsv(out / "summary.tsv")
    rows[line["date"]] = line
    write_tsv(out / "summary.tsv", rows)
    snap = today.isoformat()                           # a second run of a day replaces the rows of its first
    obs = {k: v for k, v in read_obs(out / "observations.tsv").items() if k[0] != snap}
    obs.update({(snap, r["url"]): obs_row(snap, r) for r in report.get("inspections") or []})
    write_obs(out / "observations.tsv", obs)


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
        if r["kind"] == "panel": secs.setdefault(r.get("family") or "", []).append(r)
    if secs:
        print("    fixed addresses by family: " + "; ".join(f"{k} {sum(map(is_indexed, v))} of {len(v)} indexed" + (f", {sum(map(is_unknown, v))} unknown" if any(map(is_unknown, v)) else "")
                                                   for k, v in sorted(secs.items())))
    prs = [r for r in ins if r["kind"] == "pair"]
    for cp in sorted({r.get("checkpoint") for r in prs}, key=lambda c: int(str(c)[2:] or 0)):
        arm = lambda a: [r for r in prs if r.get("checkpoint") == cp and r.get("arm") == a]
        print(f"    control pairs at {cp}: sent through the Indexing API {sum(map(is_indexed, arm('sent')))} of {len(arm('sent'))} indexed, "
              f"held back {sum(map(is_indexed, arm('held')))} of {len(arm('held'))}; closed since: {sum(1 for r in prs if r.get('checkpoint') == cp and r.get('active') is False)}")
    pb = [r for r in ins if r["kind"] == "problem"]
    if pb: print(f"    earlier problems inspected again: {len(pb)}, indexed now {sum(map(is_indexed, pb))}")
    jobs = [r for r in ins if r["kind"] == "job"]
    if jobs:
        print(f"    jobs sent {SENT_FROM}-{SENT_TO} days ago: {len(jobs)} inspected, crawled {sum(1 for r in jobs if r['lastCrawlTime'])}, "
              f"JobPosting found {sum(1 for r in jobs if r['jobposting'].startswith('found'))}")
    if error: print("  inspection stopped early: " + error)
    print("  summary: " + " ".join(f"{c}={line[c]}" for c in COLUMNS))


def targets(today, now, sent, out, urls, pairs, page=None, whole=True):
    """The day's addresses to inspect, in order, as (address, kind, sent_at, about): the hubs, the fixed addresses of the families (their
    choice kept in out/panel.json), the control pairs due, earlier problems, and in what is left the jobs sent 3 to 10 days ago (sample).
    urls, whole: the sitemaps' addresses and whether every sitemap was read (sitemap_urls); page(address): a job page's text, for whether
    a job of a pair or of the problems is still open."""
    try: kept = json.loads((Path(out) / "panel.json").read_text())
    except (OSError, ValueError): kept = {}
    pan, places = panel(urls, kept if isinstance(kept, dict) else {}, whole=whole)
    if any(pan.values()):
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / "panel.json").write_text(json.dumps(pan, indent=1, sort_keys=True))
    t = [(SITE + h, "hub", None, {"family": "hub"}) for h in HUBS] + [(u, "panel", None, {"family": f}) for f in FAMILIES for u in pan.get(f, [])]
    prior, t0 = earlier(out, today), time.monotonic()
    is_open = lambda u: job_open(u, page) if time.monotonic() - t0 < OPEN_SECONDS else ""
    # 23 Dec 2026: a day of a pair counts as inspected only when both halves were; an inspection stopped by an error between the two
    # left the day with one half, and it was never made up
    arms = {}
    for r in prior:
        if r.get("kind") == "pair": arms.setdefault((r.get("cohort"), r.get("checkpoint")), set()).add(r.get("arm"))
    due = pair_targets(pairs, today, {k for k, v in arms.items() if {"sent", "held"} <= v})
    for x in due: x[3]["active"] = is_open(x[0])
    t += due
    skip = {x[0] for x in t} | {(p.get(a) or {}).get("url") for p in pairs or [] if isinstance(p, dict) for a in ("sent", "held")}
    probs = problem_targets(prior, skip, today.isoformat(), places=places)
    for x in probs:
        if x[3]["family"] == "job": x[3]["active"] = is_open(x[0])
    t += probs
    skip |= {x[0] for x in t}
    return t + [(u, "job", ts, {"family": "job"}) for u, ts in sample({u: ts for u, ts in (sent or {}).items() if u not in skip}, now, INSPECT_MAX - len(t), today.isoformat())]


def run(api, now, sent, out=OUT, sections=None, pairs=None, page=None):
    """sections: the sitemaps' addresses (sitemap_urls reads them when None); pairs: indexing.py's control pairs."""
    today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    a = analytics(api, today)
    urls, whole = sitemap_urls() if sections is None else (sections, True)
    ins, error = inspect_all(api, targets(today, now, sent, out, urls, pairs, page, whole),
                             pause=0 if out != OUT else 0.3, clock=(time.time if out == OUT else lambda: now))
    line = summary_line(today, a, ins)
    save(today, {"property": PROPERTY, "made": indexing.iso(now), "snapshot_id": today.isoformat(), "analytics": a, "inspections": ins,
                 "inspection_error": error, "summary": line}, line, out)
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
        st = indexing.load_state()
        run(api, time.time(), st.get("sent"), pairs=st.get("pairs"))
    except Stop as s:
        print("gsc: no record today: " + str(s)); return 0
    except urllib.error.HTTPError as e:
        print("gsc: no record today: " + hint(e.code, getattr(e, "text", ""))); return 0
    except (urllib.error.URLError, OSError) as ex:
        print(f"gsc: no record today: could not reach Google ({type(ex).__name__})"); return 0
    return 0


# ---- checks on made-up answers ----

def test_sections():
    pages = {f"{SITE}/sitemap.xml": f"<sitemapindex><sitemap><loc>{SITE}/sitemap-resume.xml</loc></sitemap><sitemap><loc>{SITE}/sitemap-jobs-1.xml</loc></sitemap>"
                                    f"<sitemap><loc>{SITE}/sitemap-salaries.xml</loc></sitemap></sitemapindex>",
             f"{SITE}/sitemap-resume.xml": "".join(f"<url><loc>{SITE}/resume/examples/r{i}/</loc></url>" for i in range(10)),
             f"{SITE}/sitemap-salaries.xml": f"<url><loc>{SITE}/salaries/a/</loc></url>"}
    got, whole = sitemap_urls(get=lambda u: pages[u])
    assert len(got) == 11 and whole and not any("/job/" in u for u in got) and sitemap_urls(get=lambda u: 1 / 0) == ([], False)
    # one sitemap that does not answer, or answers with no address: what was read is kept, and the list is not whole
    assert sitemap_urls(get=lambda u: pages[u] if "salaries" not in u else 1 / 0) == (got[:10], False)
    assert sitemap_urls(get=lambda u: pages[u] if "salaries" not in u else "<html>Error</html>")[1] is False
    # 23 Dec 2026: the families and the fixed addresses (panel), the same whatever the day or the order of the sitemaps
    fam = lambda p: family(SITE + p, {"austin"})
    assert [fam(p) for p in ("/companies/acme/", "/companies/compare/a-vs-b/", "/roles/nurse/austin/", "/roles/nurse/remote/", "/resume/examples/nurse/",
                             "/cv-examples/nurse/", "/resume-words/led/", "/salaries/nurse/", "/vs/indeed/", "/reports/2026-12/", "/job/x/", "/")] == \
        ["companies", "reports", "roles_place", "other", "resume", "resume", "words", "salaries", "reports", "reports", "job", "other"]
    urls = [f"{SITE}/locations/austin/", f"{SITE}/roles/nurse/remote/"] + [f"{SITE}/{d}/x{i}/" for d in ("companies", "resume-words", "salaries", "vs") for i in range(9)] \
        + [f"{SITE}/roles/r{i}/austin/" for i in range(3)]
    pan, places = panel(urls)
    assert places == {"austin"} and [len(pan[f]) for f in FAMILIES] == [4, 3, 0, 4, 4, 4] and panel(list(reversed(urls)))[0] == pan
    gone = pan["salaries"][1]
    pan2 = panel([u for u in urls if u != gone], pan)[0]
    assert pan2["salaries"][:1] + pan2["salaries"][1:3] == [pan["salaries"][0]] + pan["salaries"][2:] and gone not in pan2["salaries"] and len(pan2["salaries"]) == 4
    assert panel([u for u in urls if "/vs/" not in u], pan)[0]["reports"] == pan["reports"]      # nothing of a family read today: it keeps its own
    assert panel([], pan)[0] == pan
    assert panel([u for u in urls if u != gone], pan, whole=False)[0] == pan      # a sitemap not read today: the one missing may be in it


def test_groups():
    """The control pairs due, the earlier problems and the rows of observations.tsv (23 Dec 2026)."""
    import tempfile
    today = datetime.date(2026, 12, 17)
    P = lambda pid, cohort, ats="greenhouse": {"id": pid, "cohort": cohort, "ats": ats, "sent_at": cohort + "T09:00:00Z",
                                                "sent": {"url": f"{SITE}/job/{pid}-s/", "found": cohort + "T01:00:00Z"}, "held": {"url": f"{SITE}/job/{pid}-h/", "found": ""}}
    pairs = [P("p2", "2026-12-15"), P("p7", "2026-12-10"), P("p14", "2026-12-03"), P("p3", "2026-12-14"), P("late", "2026-12-13"), P("done", "2026-12-14"),
             P("new", "2026-12-17"), {"id": "half", "cohort": "2026-12-15", "sent": {"url": f"{SITE}/job/half/"}}, "junk"]
    got = pair_targets(pairs, today, {("done", "D+2")})
    assert [(u.rsplit("/", 2)[1], m["arm"], m["checkpoint"]) for u, _, _, m in got] == [
        ("p14-s", "sent", "D+14"), ("p14-h", "held", "D+14"), ("p7-s", "sent", "D+7"), ("p7-h", "held", "D+7"), ("late-s", "sent", "D+2"),
        ("late-h", "held", "D+2"), ("p3-s", "sent", "D+2"), ("p3-h", "held", "D+2"), ("p2-s", "sent", "D+2"), ("p2-h", "held", "D+2")], got
    assert got[0][2] == "2026-12-03T09:00:00Z" and got[1][2] is None and got[0][3]["first_seen_at"] == "2026-12-03T01:00:00Z" and got[0][3]["ats"] == "greenhouse"
    assert len(pair_targets(pairs, today, set(), room=5)) == 4                                   # whole pairs only
    rows = [{"url": f"{SITE}/a/", "kind": "panel", "verdict": "PASS", "coverageState": "Submitted and indexed"},
            {"url": f"{SITE}/job/gone/", "kind": "job", "verdict": "NEUTRAL", "coverageState": "Crawled - currently not indexed"},
            {"url": f"{SITE}/b/", "kind": "panel", "verdict": "NEUTRAL", "coverageState": "Discovered - currently not indexed"},
            {"url": f"{SITE}/c/", "kind": "job", "verdict": "PASS", "coverageState": "Submitted and indexed", "googleCanonical": f"{SITE}/d/", "userCanonical": f"{SITE}/c/"},
            {"url": f"{SITE}/e/", "kind": "job", "verdict": "PASS", "coverageState": "Submitted and indexed", "pageFetchState": "SOFT_404"},
            {"url": f"{SITE}/b/", "kind": "panel", "verdict": "PASS", "coverageState": "Submitted and indexed"},          # indexed since: no problem now
            {"url": f"{SITE}/job/p2-h/", "kind": "pair", "verdict": "NEUTRAL", "coverageState": "URL is unknown to Google"}]
    assert [(u, m["family"]) for u, _, _, m in problem_targets(rows, {f"{SITE}/e/"}, "x")] == [(f"{SITE}/c/", "other"), (f"{SITE}/job/gone/", "job")]
    assert len(problem_targets(rows, set(), "x", n=1)) == 1 and len(problem_targets(rows, set(), "x")) == 3
    assert job_open("u", lambda u: "<p>Hiring now</p>") is True and job_open("u", lambda u: '<div class="banner">This job closed on Dec 1') is False
    assert job_open("u", lambda u: 1 / 0) == ""
    # 23 Dec 2026: Google's "Unknown fetch state" is not a failed fetch, a soft 404 is
    assert [fetch_error(x) for x in (None, "SUCCESSFUL", "PAGE_FETCH_STATE_UNSPECIFIED", "SOFT_404")] == ["", "", "", "SOFT_404"]
    assert not trouble({"verdict": "PASS", "coverageState": "Submitted and indexed", "pageFetchState": "PAGE_FETCH_STATE_UNSPECIFIED"})
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "2026-12-15.json").write_text(json.dumps({"inspections": rows}))
        # p2's D+2: both halves inspected on 16 Dec; "done": only its sent half (an inspection stopped between the two), so it is due again
        (Path(d) / "2026-12-16.json").write_text(json.dumps({"inspections": [{"url": f"{SITE}/job/{x}/", "kind": "pair", "cohort": c, "checkpoint": "D+2", "arm": a}
                                                                             for x, c, a in (("p2-s", "p2", "sent"), ("p2-h", "p2", "held"), ("done-s", "done", "sent"))]}))
        (Path(d) / "2026-12-17.json").write_text(json.dumps({"inspections": [{"url": f"{SITE}/job/p7-s/", "kind": "pair", "cohort": "p7", "checkpoint": "D+7"}]}))
        sent = {f"{SITE}/job/p14-s/": "2026-12-12T00:00:00Z", f"{SITE}/job/old/": "2026-12-12T00:00:00Z"}
        t = targets(today, datetime.datetime(2026, 12, 17, 2, tzinfo=datetime.timezone.utc).timestamp(), sent, d,
                    [f"{SITE}/salaries/s{i}/" for i in range(6)], pairs, lambda u: "This job closed" if "p7-h" in u else "open")
        kinds = [k for _, k, _, _ in t]
        assert kinds == ["hub"] * 6 + ["panel"] * 4 + ["pair"] * 10 + ["problem"] * 3 + ["job"], kinds   # p2's D+2 was inspected on 16 Dec; today's file is not counted
        assert [u.rsplit("/", 2)[1] for u, k, _, _ in t if k == "pair"][::2] == ["p14-s", "p7-s", "late-s", "done-s", "p3-s"]
        assert [m.get("active") for _, k, _, m in t if k == "pair"] == [True] * 3 + [False] + [True] * 6
        assert [(u, m.get("active")) for u, k, _, m in t if k == "problem"] == [(f"{SITE}/c/", None), (f"{SITE}/e/", None), (f"{SITE}/job/gone/", True)]
        assert t[-1][0] == f"{SITE}/job/old/" and json.loads((Path(d) / "panel.json").read_text())["salaries"] == [u for u, k, _, _ in t if k == "panel"]
        rep_ = {"inspections": [inspected(u, k, ts, {"inspectionResult": {"indexStatusResult": {"verdict": "PASS", "coverageState": "Submitted\tand indexed",
                                                                                                 "pageFetchState": "SUCCESSFUL" if k != "problem" else "NOT_FOUND"}}}, m, 1797987600)
                                for u, k, ts, m in t]}
        save(today, rep_, {"date": "2026-12-17"}, Path(d))
        obs = read_obs(Path(d) / "observations.tsv")
        r = obs[("2026-12-17", f"{SITE}/job/p7-h/")]
        assert (r["kind"], r["family"], r["ats"], r["cohort"], r["arm"], r["checkpoint"], r["active"], r["observed_at"], r["coverage"], r["sent_at"]) == \
               ("pair", "job", "greenhouse", "p7", "held", "D+7", "no", "2026-12-23T01:00:00Z", "Submitted and indexed", ""), r
        assert obs[("2026-12-17", f"{SITE}/job/p7-s/")]["sent_at"] == "2026-12-10T09:00:00Z" and len(obs) == len(t)
        assert {r["error"] for r in obs.values() if r["kind"] == "problem"} == {"NOT_FOUND"} and list(r) == OBS
        save(today, {"inspections": rep_["inspections"][:2]}, {"date": "2026-12-17"}, Path(d))                # the day's second run replaces its rows
        assert len(read_obs(Path(d) / "observations.tsv")) == 2
        other = Path(d) / "branch"; other.mkdir()
        write_obs(other / "observations.tsv", {("2026-12-01", "x"): obs_row("2026-12-01", {"url": "x", "kind": "hub"})})
        (other / "panel.json").write_text('{"salaries": ["kept"]}')
        fresh = Path(d) / "fresh"
        merge_from(other, fresh)
        assert list(read_obs(fresh / "observations.tsv")) == [("2026-12-01", "x")] and json.loads((fresh / "panel.json").read_text()) == {"salaries": ["kept"]}


def test():
    test_sections()
    test_groups()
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
