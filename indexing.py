"""Google's Indexing API for the job pages: tells Google about new jobs, so they reach Google Jobs sooner.

Why (owner, 20 Nov 2026, after adding the site to Search Console): Google reads the sitemaps on its own schedule; for job postings it
offers this API, the only pages besides live streams it accepts there. Its quota is 200 notifications a day by default (a day that ends
at midnight Pacific time), against tens of thousands of new jobs a day, so only the best few are sent. The sitemaps stay the way every
other job reaches Google.

Two senders, one record of what was sent (data/indexing_sent.json, carried from run to run in the Actions cache):
  - the hourly workflow (.github/workflows/indexing.yml, --live): the newest jobs of the live site, those posted in the last 48 hours
    first, never a talent pool or a posting 90+ days old (build.stale), each page opened first: it must answer 200 under its own address
    and carry valid JobPosting markup. It spreads the day's 200 evenly over Google's day, about 8 or 9 an hour; what a start GitHub
    skipped would have sent goes with the next one.
  - the collecting run (update.yml, after its upload): the best jobs new in that run, but only when the hourly workflow has not run for
    two hours (its fallback), and never more than the day has left.
An address sent once is not sent again for 30 days, by either of them.
Since 22 Dec 2026 the hourly sender puts the jobs in the United States first among the fresh ones, skips a page whose board no longer
confirms the job ("Not confirmed since"), and with every round also sends IndexNow (Bing, and the assistants that search through it)
every job posted in the last 48 hours it has not sent before (indexnow_send).
Since 23 Dec 2026 it also forms up to 10 pairs of new jobs a day for gsc_report.py's control groups: of two matched pages a coin
sends one, and the other is held out of the Indexing API for 17 days (pair_up, held).
Until 27 Nov 2026 only the second one existed: it sent 20 a run, and only runs that collected and uploaded reached it (about 5 a day,
pushes cancel the rest), so Google got 20 to 100 a day of its 200 (380 in the week of 20 to 26 Nov).

The key is a Google Cloud service account's JSON key, kept by the owner as the repository secret GOOGLE_INDEXING_KEY; that account is
an owner of the site in Search Console. Without the secret nothing is sent.

    python3 indexing.py --snapshot          before collecting: the ids of the open jobs (data/indexing_prev.txt)
    python3 indexing.py                     after the upload: notify Google of the best new jobs (fallback, see above)
    python3 indexing.py --live              the hourly sender: the newest jobs of the live site, each page checked first
    python3 indexing.py --live --dry-run    the same, printing what it would send; needs no key and changes nothing
    python3 indexing.py --dry-run           the collecting run's choice, printed instead of sent
    python3 indexing.py --validate URL...   the JobPosting markup of these pages against Google's required and recommended fields
    python3 indexing.py --test              checks the signing, the choice, the markup reader and the day's budget on made-up data
    python3 indexing.py --check             with the key: is it right, and is the site ours in Search Console (nothing is sent)
"""
import base64, datetime, html.parser, json, math, os, random, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
JOBS = ROOT / "data" / "jobs.json"
PREV = ROOT / "data" / "indexing_prev.txt"
STATE = Path(os.environ.get("HRN_INDEXING_STATE") or ROOT / "data" / "indexing_sent.json")
SITE = json.loads((ROOT / "config.json").read_text()).get("base_url", "https://jobseveryhour.com").rstrip("/")
PER_RUN = int(os.environ.get("HRN_INDEXING_PER_RUN") or 20)     # the collecting run's most, when it sends at all (fallback)
# Google's default: publish requests a day per Cloud project. When Google grants more, the owner sets the repository variable
# HRN_INDEXING_DAILY (Settings > Secrets and variables > Actions > Variables) to the new number; both workflows pass it here.
DAILY = int(os.environ.get("HRN_INDEXING_DAILY") or 200)
LIVE_MAX = max(50, DAILY // 4)   # the hourly sender's most in one run, after skipped starts (normally 8 or 9 an hour at 200)
KEEP_DAYS = 30                 # an address sent is not sent again for this long
FRESH_H = 48                   # "fresh": posted in the last 48 hours
LONG_OPEN = 90                 # build.LONG_OPEN: a posting its employer dated this many days ago or more is stale (build.stale)
LIVE_GAP = 2 * 3600            # the collecting run sends only when the hourly sender has not run for this long
UA = "jobseveryhour-indexing/1.0 (+https://jobseveryhour.com/)"
SCOPE = "https://www.googleapis.com/auth/indexing"
TOKEN_URL = "https://oauth2.googleapis.com/token"
PUBLISH = "https://indexing.googleapis.com/v3/urlNotifications:publish"
try:
    from zoneinfo import ZoneInfo
    PACIFIC = ZoneInfo("America/Los_Angeles")      # Google's daily quotas end at midnight Pacific time
except Exception:                                  # no time zone data: Pacific standard time all year
    PACIFIC = datetime.timezone(datetime.timedelta(hours=-8))


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def jwt(key, now=None):
    """A JSON Web Token signed with the service account's private key (RS256), by openssl: the runner has no crypto package."""
    now = int(now or time.time())
    head = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = b64(json.dumps({"iss": key["client_email"], "scope": SCOPE, "aud": TOKEN_URL, "iat": now, "exp": now + 3600}).encode())
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(key["private_key"]); pem = f.name
    try:
        os.chmod(pem, 0o600)
        sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", pem], input=f"{head}.{claims}".encode(), capture_output=True, check=True).stdout
    finally:
        os.unlink(pem)
    return f"{head}.{claims}.{b64(sig)}"


def token(key):
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": jwt(key)}).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=body), timeout=30) as r:
        return json.loads(r.read())["access_token"]


# ---- what was sent: one record for both senders ----

def iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


def quota_day(now):
    """The day of Google's quota: it starts at midnight Pacific time (08:00 UTC in winter)."""
    return datetime.datetime.fromtimestamp(now, PACIFIC).date().isoformat()


def hours_left(now):
    """Whole hours, at least 1, until Google's quota day ends."""
    local = datetime.datetime.fromtimestamp(now, PACIFIC)
    end = datetime.datetime.combine(local.date() + datetime.timedelta(days=1), datetime.time(), PACIFIC)
    return max(1, math.ceil((end.timestamp() - now) / 3600))


def load_state(path=None):
    """{"sent": {address: when}, "days": {quota day: how many}, "full": the quota day Google said was used up, "live_at": the hourly
    sender's last run}. Missing or unreadable: an empty record."""
    try: s = json.loads(Path(path or STATE).read_text())
    except (OSError, ValueError): s = {}
    if not isinstance(s, dict): s = {}
    s["sent"] = s.get("sent") if isinstance(s.get("sent"), dict) else {}
    s["days"] = s.get("days") if isinstance(s.get("days"), dict) else {}
    return s


def save_state(s, now, path=None):
    cut, cut_day = iso(now - KEEP_DAYS * 86400), quota_day(now - 7 * 86400)
    s["sent"] = {u: t for u, t in s["sent"].items() if t >= cut}
    if isinstance(s.get("inow"), dict): s["inow"] = {u: t for u, t in s["inow"].items() if t >= iso(now - 7 * 86400)}
    if isinstance(s.get("pairs"), list): s["pairs"] = [p for p in s["pairs"] if isinstance(p, dict) and str(p.get("cohort") or "") >= iso(now - PAIR_KEEP * 86400)[:10]]
    s["days"] = {d: n for d, n in s["days"].items() if d >= cut_day}
    p = Path(path or STATE)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(s, sort_keys=True, separators=(",", ":")))


def left_today(s, now):
    """How many the quota day has left by our own count (0 once Google answered "quota exceeded")."""
    day = quota_day(now)
    return 0 if s.get("full") == day else max(0, DAILY - int(s["days"].get(day) or 0))


def hourly_share(s, now, cap=LIVE_MAX):
    """What is due by an hour from now, the day's DAILY spread evenly over Google's day, less what either sender sent this day: about 9
    an hour at 200. A start GitHub skipped (it skips many scheduled starts) leaves its part to the next one, so a day of few runs still
    uses the quota; the second start of an hour sends only the few that came due since the first."""
    left = left_today(s, now)
    if not left: return 0
    local = datetime.datetime.fromtimestamp(now, PACIFIC)
    start = datetime.datetime.combine(local.date(), datetime.time(), PACIFIC).timestamp()
    end = datetime.datetime.combine(local.date() + datetime.timedelta(days=1), datetime.time(), PACIFIC).timestamp()
    due = math.ceil(DAILY * min(1.0, (now - start + 3600) / (end - start)))
    return max(0, min(cap, left, due - (DAILY - left)))


def publish(urls, raw, s):
    """Sends the addresses one by one and notes each one sent in the record. Stops at "quota exceeded" (429, the day is marked used up),
    at a refused key or permission (401, 403: the next ones would fail too) and when Google cannot be reached."""
    bearer, sent, codes = token(json.loads(raw)), [], {}
    for u in urls:
        req = urllib.request.Request(PUBLISH, data=json.dumps({"url": u, "type": "URL_UPDATED"}).encode(),
                                     headers={"Authorization": f"Bearer {bearer}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r: code = r.status
        except urllib.error.HTTPError as e:
            codes[e.code] = codes.get(e.code, 0) + 1
            if e.code == 429:
                s["full"] = quota_day(time.time())
                print("indexing: Google's daily quota is used up (429), the rest wait for its next day (midnight Pacific time)"); break
            print(f"indexing: {u} answered {e.code}: {e.read()[:200]!r}")
            if e.code in (401, 403): break
            continue
        except (urllib.error.URLError, OSError) as ex:
            print(f"indexing: Google could not be reached ({type(ex).__name__}), stopping"); break
        codes[code] = codes.get(code, 0) + 1
        now = time.time()
        s["sent"][u] = iso(now)
        day = quota_day(now)
        s["days"][day] = int(s["days"].get(day) or 0) + 1
        sent.append(u)
        print(f"indexing: sent {u}")
    print("indexing: Google answered " + ", ".join(f"{n} x {c}" for c, n in sorted(codes.items())) if codes else "indexing: nothing was sent")
    return sent


# ---- the collecting run's choice (update.yml) ----

def eligible(j):
    """A job whose page carries Google's job markup, in the main: open, with its full text and a place (build.job_page's rule)."""
    return j.get("active") and not j.get("tg") and bool(j.get("desc")) and bool(j.get("location"))


def rank(j):
    """Best first: a stated salary, then an exact posting time, then the newest."""
    return (bool(j.get("salary")), bool(j.get("posted_at")), j.get("posted_at") or j.get("posted") or "", j.get("first_seen") or "")


def choose(jobs, prev, n=PER_RUN, skip=(), today=None):
    """The best n new jobs, one per company and title (a role posted in five cities is one notification), none of the addresses in skip,
    no talent pool and no posting its employer dated 90+ days ago (build.stale)."""
    old = ((today or datetime.date.today()) - datetime.timedelta(days=LONG_OPEN)).isoformat()
    out, seen = [], set()
    for j in sorted((j for j in jobs if j.get("id") not in prev and eligible(j) and not j.get("pool") and not (j.get("posted") or "9")[:10] < old
                     and f"{SITE}/job/{j.get('slug')}/" not in skip), key=rank, reverse=True):
        k = (j.get("company"), (j.get("title") or "").lower())
        if k in seen: continue
        seen.add(k); out.append(j)
        if len(out) >= n: break
    return out


def load():
    import jobsdb                                  # one record at a time, see jobsdb.py
    db = jobsdb.load(JOBS)
    return list(db.values()) if isinstance(db, dict) else db


# ---- the markup of a page: JSON-LD and microdata (build.job_page writes microdata when the page carries the full text) ----

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Tree(html.parser.HTMLParser):
    """The page as nested {"tag", "a" (attributes), "kids"}; enough of HTML for the site's own pages."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = {"tag": "", "a": {}, "kids": []}
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = {"tag": tag, "a": dict(attrs), "kids": []}
        self.stack[-1]["kids"].append(n)
        if tag not in VOID: self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1]["kids"].append({"tag": tag, "a": dict(attrs), "kids": []})

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i]["tag"] == tag:
                del self.stack[i:]; break

    def handle_data(self, d):
        self.stack[-1]["kids"].append(d)


def _text(n, sep=""):
    return "".join(k if isinstance(k, str) else sep + _text(k, sep) + sep for k in n["kids"])


def _value(n):
    a, t = n["a"], n["tag"]
    if "itemscope" in a: return _item(n)
    if t == "meta": return a.get("content") or ""
    if t in ("a", "link", "area"): return a.get("href") or ""
    if t in ("img", "audio", "video", "source", "embed", "iframe", "track"): return a.get("src") or ""
    if t == "time" and a.get("datetime"): return a["datetime"]
    if t in ("data", "meter"): return a.get("value") or ""
    return " ".join(_text(n, " ").split())


def _props(n, out):
    for k in n["kids"]:
        if isinstance(k, str): continue
        for p in (k["a"].get("itemprop") or "").split(): out.setdefault(p, []).append(_value(k))
        if "itemscope" not in k["a"]: _props(k, out)


def _item(n):
    props = {}
    _props(n, props)
    return {"@type": (n["a"].get("itemtype") or "").rstrip("/").rsplit("/", 1)[-1], **{k: v[0] if len(v) == 1 else v for k, v in props.items()}}


def _kind(x):
    t = x.get("@type") if isinstance(x, dict) else None
    return [str(v).rsplit("/", 1)[-1] for v in (t if isinstance(t, list) else [t]) if v]


def job_items(page):
    """Every JobPosting of a page, from its JSON-LD blocks and its microdata, as JSON-LD-like dicts."""
    t = Tree()
    t.feed(page); t.close()
    found = []

    def walk(n):
        for k in n["kids"]:
            if isinstance(k, str): continue
            if k["tag"] == "script":
                if (k["a"].get("type") or "").strip().lower() == "application/ld+json":
                    try: todo = [json.loads(_text(k))]
                    except ValueError: continue
                    while todo:
                        x = todo.pop()
                        if isinstance(x, list): todo += x
                        elif isinstance(x, dict):
                            if isinstance(x.get("@graph"), list): todo += x["@graph"]
                            found.append(x)
            elif "itemscope" in k["a"] and "itemprop" not in k["a"]: found.append(_item(k))
            else: walk(k)
    walk(t.root)
    return [x for x in found if "JobPosting" in _kind(x)]


SALARY_UNITS = {"HOUR", "DAY", "WEEK", "MONTH", "YEAR"}
EMPLOYMENT = {"FULL_TIME", "PART_TIME", "CONTRACTOR", "TEMPORARY", "INTERN", "VOLUNTEER", "PER_DIEM", "OTHER"}


def _day(v):
    try: return datetime.date.fromisoformat(str(v)[:10])
    except ValueError: return None


def problems(ld, today=None):
    """(errors, warnings) of one JobPosting against Google's job posting documentation: errors for the required properties (title,
    description, datePosted, hiringOrganization with its name, jobLocation, or for a remote job jobLocationType TELECOMMUTE with
    applicantLocationRequirements) and for values Google cannot use (an expired validThrough, a salary without currency or unit);
    warnings for the recommended ones it lacks (baseSalary, employmentType, identifier, directApply, the logo)."""
    today = today or datetime.date.today()
    err, warn = [], []
    many = lambda v: v if isinstance(v, list) else [v] if v not in (None, "") else []
    text = lambda v: v.strip() if isinstance(v, str) else ""
    if not text(ld.get("title")): err.append("title is missing")
    d = ld.get("description")
    d = d if isinstance(d, str) else ""
    if not d.strip(): err.append("description is missing")
    elif len(re.sub(r"<[^>]+>", " ", d).split()) < 30: warn.append("description is very short: Google wants the full text of the job")
    posted = _day(ld.get("datePosted") or "")
    if not ld.get("datePosted"): err.append("datePosted is missing")
    elif not posted: err.append(f"datePosted is no ISO 8601 date: {ld['datePosted']!r}")
    elif posted > today + datetime.timedelta(days=1): err.append(f"datePosted is in the future: {ld['datePosted']}")
    org = ld.get("hiringOrganization")
    org = org[0] if isinstance(org, list) and org else org
    if not org: err.append("hiringOrganization is missing")
    elif isinstance(org, dict):
        if not text(org.get("name")): err.append("hiringOrganization.name is missing")
        if not org.get("logo"): warn.append("hiringOrganization.logo is missing")
        if not org.get("sameAs"): warn.append("hiringOrganization.sameAs is missing")
    remote = "TELECOMMUTE" in [str(x).upper() for x in many(ld.get("jobLocationType"))]
    places = many(ld.get("jobLocation"))
    lands = many(ld.get("applicantLocationRequirements"))
    if remote and not lands: err.append("a remote job (jobLocationType TELECOMMUTE) needs applicantLocationRequirements")
    if not places and not remote: err.append("jobLocation is missing (or jobLocationType TELECOMMUTE for a remote job)")
    for p in places:
        a = p.get("address") if isinstance(p, dict) else None
        a = a[0] if isinstance(a, list) and a else a
        if not isinstance(a, dict): err.append("jobLocation has no address"); continue
        if not a.get("addressCountry"): warn.append("jobLocation.address.addressCountry is missing")
        if not (a.get("addressLocality") or a.get("addressRegion")): warn.append("jobLocation.address has neither addressLocality nor addressRegion")
    for c in lands:
        if not (isinstance(c, dict) and text(c.get("name"))): err.append("applicantLocationRequirements without a name")
    if ld.get("validThrough"):             # left out on purpose when nobody has named the last day (build.job_page, 24 Dec 2026)
        until = _day(ld["validThrough"])
        if not until: err.append(f"validThrough is no ISO 8601 date: {ld['validThrough']!r}")
        elif until < today: err.append(f"validThrough is past ({ld['validThrough']}): Google treats the job as expired")
    pay = ld.get("baseSalary")
    if not pay: warn.append("baseSalary is missing")
    else:
        pay = pay[0] if isinstance(pay, list) else pay
        val = pay.get("value") if isinstance(pay, dict) else None
        if not (isinstance(pay, dict) and re.fullmatch(r"[A-Z]{3}", str(pay.get("currency") or ""))): err.append("baseSalary.currency is no ISO 4217 code")
        if isinstance(val, dict):
            num = lambda k: float(val[k]) if str(val.get(k, "")).replace(".", "", 1).isdigit() else None
            lo, hi, one = num("minValue"), num("maxValue"), num("value")
            if one is None and lo is None: err.append("baseSalary.value has neither value nor minValue")
            if lo is not None and hi is not None and lo > hi: err.append("baseSalary minValue is above maxValue")
            if str(val.get("unitText") or "").upper() not in SALARY_UNITS: err.append(f"baseSalary unitText is not one of {sorted(SALARY_UNITS)}")
        elif not str(val or "").replace(".", "", 1).isdigit(): err.append("baseSalary.value is missing")
    kinds = [str(x).upper() for x in many(ld.get("employmentType"))]
    if not kinds: warn.append("employmentType is missing")
    elif not set(kinds) <= EMPLOYMENT: err.append(f"employmentType {kinds} is not Google's")
    if not ld.get("identifier"): warn.append("identifier is missing")
    if ld.get("directApply") in (None, ""): warn.append("directApply is missing")
    return err, warn


def fetch(url, timeout=30):
    """(status, final address, headers, text) of a GET; HTTP errors raise."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/json;q=0.9,*/*;q=0.5"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.geturl(), r.headers, r.read(4_000_000).decode("utf-8", "replace")


def job_id(ld):
    """The job's id in its markup's identifier (build.job_page: {"name": company, "value": id}), or ""."""
    x = ld.get("identifier")
    x = x[0] if isinstance(x, list) and x else x
    return str((x.get("value") if isinstance(x, dict) else x) or "").strip()


def page_check(url, today=None, about=None):
    """None when the job page is fit to be sent to Google, else why not: it must answer 200 under its own address (no redirect, canonical
    itself, no noindex) and carry JobPosting markup with nothing required missing. about (a dict): given the job's id from its markup and
    its hiring system (the id's first part), for the control pairs (23 Dec 2026)."""
    try:
        code, final, head, page = fetch(url)
    except urllib.error.HTTPError as e:
        return f"answered {e.code}"
    except (urllib.error.URLError, OSError) as ex:
        return f"did not answer ({type(ex).__name__})"
    if code != 200: return f"answered {code}"
    if final != url: return f"redirects to {final}"
    if "noindex" in (head.get("X-Robots-Tag") or "").lower() or re.search(r'<meta[^>]+name="robots"[^>]+noindex', page, re.I): return "noindex"
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', page)
    if canon and canon.group(1) != url: return f"names {canon.group(1)} as its canonical page"
    if "Not confirmed since" in page: return "not confirmed by its board lately"     # build.py: a Workday job the last reading missed (22 Dec 2026)
    items = job_items(page)
    if not items: return "no JobPosting markup (closed, or no full text or country)"
    err = problems(items[0], today)[0]
    if err: return "markup: " + "; ".join(err)
    if about is not None:
        about["id"] = job_id(items[0])
        about["ats"] = about["id"].split("-", 1)[0] if "-" in about["id"] else ""
    return None


# ---- the hourly sender: the newest jobs of the live site ----

def candidates(get=None, want=250):
    """The newest open jobs: /api/latest (those live.py found since the last upload first, then the record's newest), then pages of the
    search list of jobs posted in the last two days, newest first (/api/search?list=1, rows as search_engine.row writes them), until
    there are `want`. As [{slug, title, company, salary, posted, t, pool}]; a source that fails is left out."""
    get = get or (lambda u: json.loads(fetch(u)[3]))
    out, errors = [], []
    try:
        out += [{"slug": j.get("slug"), "title": j.get("title") or "", "company": j.get("company") or "", "salary": j.get("salary") or "",
                 "posted": j.get("posted") or "", "t": int(j.get("t") or 0), "pool": bool(j.get("pool")), "cc": list(j.get("cc") or []),
                 "found": str(j.get("found_at") or "")}
                for j in get(f"{SITE}/api/latest?limit=100").get("jobs") or [] if j.get("slug")]
    except Exception as ex:                         # noqa: BLE001  (any failure of one source: the other may still answer)
        errors.append(f"/api/latest: {type(ex).__name__}")
    for off in range(0, 5000, 50):
        if len(out) >= want: break
        try:
            rows = get(f"{SITE}/api/search?list=1&sort=new&age=2&offset={off}").get("jobs") or []
        except Exception as ex:                     # noqa: BLE001
            errors.append(f"/api/search: {type(ex).__name__}"); break
        for r in rows:
            if not isinstance(r, list) or len(r) < 15: continue
            p = str(r[9] or "")
            out.append({"slug": r[0], "title": r[1] or "", "company": r[2] or "", "salary": r[8] or "", "pool": bool(int(r[4] or 0) & 16),
                        "posted": f"{p[:4]}-{p[4:6]}-{p[6:8]}" if len(p) == 8 else "", "t": int(r[14] or 0) * 60,
                        "cc": list(r[15] or []) if isinstance(r[15], list) else [],
                        "found": iso(int(r[18]) * 60) if len(r) > 18 and isinstance(r[18], int) and r[18] > 0 else ""})
        if not rows: break
    return out, errors


def live_rank(j, now):
    """None for a job not to send (a talent pool, a posting dated 90+ days ago: build.stale), else its order, best first: posted in the last
    48 hours, in the United States (22 Dec 2026, search teardown: Google Jobs' largest market and the site's own; most of the 200 a day went
    to jobs abroad that Google Jobs shows less), a stated salary (Google Jobs shows it), an exact posting time, the newest."""
    if j["pool"]: return None
    today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date()
    day = _day(j["posted"]) if j["posted"] else None
    if day and day < today - datetime.timedelta(days=LONG_OPEN): return None
    fresh = now - j["t"] <= FRESH_H * 3600 if j["t"] else bool(day and day >= today - datetime.timedelta(days=FRESH_H // 24))
    return (fresh, "US" in (j.get("cc") or ()), bool(j["salary"]), bool(j["t"]), j["t"] or (day.toordinal() if day else 0))


def live_choose(jobs, skip, now):
    """In order, the jobs worth sending: not sent in the last 30 days, one per company and title, at most two per company a run."""
    ranked = sorted(((r, j) for j in jobs for r in [live_rank(j, now)] if r is not None and f"{SITE}/job/{j['slug']}/" not in skip),
                    key=lambda x: x[0], reverse=True)
    out, roles, per = [], set(), {}
    for _, j in ranked:
        k = (j["company"].lower(), j["title"].lower())
        if k in roles or per.get(k[0], 0) >= 2: continue
        roles.add(k); per[k[0]] = per.get(k[0], 0) + 1; out.append(j)
    return out


# ---- the control groups of gsc_report.py (23 Dec 2026) ----
# Whether a job sent through this API reaches Google's index sooner was never measured: the daily Search Console record inspected only
# jobs that had been sent, with nothing to set them against. So each UTC day the hourly sender forms up to PAIRS_DAY pairs (PAIRS_ROUND a
# round, spread over the day): a page it picked to send and another new job fit to be sent, of the same hiring system (the id in its
# markup), the same market (its first country) and the same posting day, not the same role of the same company. A coin decides which of
# the two is sent; the other is held: neither sender gives Google a notice for it for HOLD_DAYS, while gsc_report.py inspects both 2, 7 and
# 14 days after the pair was formed. A held job stays in the sitemaps and in IndexNow (Bing, not Google) like every other job, and nothing
# here sends a notice of a closed job, so a hold never delays one. A pair is kept only when its sent page went out (pairs_done).
PAIRS_DAY = 10
PAIRS_ROUND = 2
PAIR_TRIES = 20                # other pages opened in one round to find the twins
HOLD_DAYS = 17                 # day 14, and the two days gsc_report.py may make it up late (its PAIR_LATE)
PAIR_KEEP = 30                 # days a pair stays in the record (its day 14, and the days gsc_report.py may make up)


def utc_day(now):
    return datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date().isoformat()


def held(s, now):
    """The addresses held out of the notices as the unsent half of a pair formed in the last HOLD_DAYS days."""
    cut = utc_day(now - HOLD_DAYS * 86400)
    return {p["held"]["url"] for p in s.get("pairs") or [] if isinstance(p, dict) and str(p.get("cohort") or "") > cut
            and isinstance(p.get("held"), dict) and p["held"].get("url")}


def pairs_left(s, now):
    """How many pairs this UTC day may still form."""
    day = utc_day(now)
    return max(0, PAIRS_DAY - sum(1 for p in s.get("pairs") or [] if isinstance(p, dict) and p.get("cohort") == day))


def pair_up(pick, about, rest, check, room, rnd=None):
    """Up to room pairs: for each page picked to send (pick: [(address, job)], about: {address: page_check's about}), the first job of rest
    (the other candidates, best first, none opened yet) with its posting day and first country that check(address) -> (why not, about) finds
    fit and of the same hiring system; at most PAIR_TRIES pages opened. The coin (rnd) may send the twin instead: it takes the picked page's
    place in pick. Returns (pick, the pairs, not recorded yet)."""
    rnd, pick, pairs, used, seen = rnd or random.SystemRandom(), list(pick), [], {u for u, _ in pick}, {}     # seen: each page opened once
    arm = lambda u, j, a: {"url": u, "id": a.get("id", ""), "found": j.get("found", ""), "posted": j.get("posted", ""), "t": j.get("t", 0)}
    for i, (u, j) in enumerate(list(pick)):
        a = about.get(u) or {}
        if len(pairs) >= room or len(seen) >= PAIR_TRIES: break
        if not a.get("ats") or not j.get("posted"): continue
        cc = (j.get("cc") or [""])[0]
        for o in rest:
            ou = f"{SITE}/job/{o['slug']}/"
            if ou in used or o.get("posted") != j["posted"] or (o.get("cc") or [""])[0] != cc: continue
            if (o["company"].lower(), o["title"].lower()) == (j["company"].lower(), j["title"].lower()): continue
            if ou not in seen:
                if len(seen) >= PAIR_TRIES: break
                seen[ou] = check(ou)
            bad, oa = seen[ou]
            if bad or oa.get("ats") != a["ats"]: continue
            used.add(ou)
            two = [(u, j, a), (ou, o, oa)]
            rnd.shuffle(two)
            pick[i] = two[0][:2]
            pairs.append({"ats": a["ats"], "cc": cc, "posted": j["posted"], "sent": arm(*two[0]), "held": arm(*two[1])})
            break
    return pick, pairs


def pairs_done(s, pairs, sent, now):
    """Into the record: the pairs whose sent page went out, each with its UTC day (cohort), an id and when it was sent."""
    if not isinstance(s.get("pairs"), list): s["pairs"] = []
    day = utc_day(now)
    k = sum(1 for p in s["pairs"] if isinstance(p, dict) and p.get("cohort") == day)
    for p in pairs:
        if p["sent"]["url"] not in sent: continue
        k += 1
        s["pairs"].append({**p, "id": f"{day}-{k}", "cohort": day, "sent_at": s["sent"].get(p["sent"]["url"]) or iso(now)})


# ---- IndexNow for the new jobs, with every round of the hourly sender (22 Dec 2026) ----
# Until now Bing (and the assistants that search through it) heard of new jobs once a day, from update.yml's list, and only from the
# runs that got as far as an upload. IndexNow is meant for "URLs added, updated or removed" as they happen: every round now sends the
# jobs posted in the last 48 hours that it has not sent before (one notification per address, kept 7 days in the same record).
INDEXNOW = "https://api.indexnow.org/indexnow"
INOW_MAX = 2000


def indexnow_send(jobs, s, now, dry=False, post=None, key=None):
    """Send the fresh jobs not sent before to IndexNow; returns how many were sent (or would be, with dry). key: config.json's indexnow_key
    unless given (the checks give their own, 23 Dec 2026: with a config that had none, the first check stopped on a KeyError)."""
    key = (json.loads((ROOT / "config.json").read_text()).get("indexnow_key") or "") if key is None else key
    if not key: return 0
    if not isinstance(s.get("inow"), dict): s["inow"] = {}
    done = s["inow"]
    urls = []
    for j in jobs:
        r = live_rank(j, now)
        u = f"{SITE}/job/{j['slug']}/"
        if r is None or not r[0] or u in done or u in urls: continue
        urls.append(u)
        if len(urls) >= INOW_MAX: break
    if not urls: return 0
    if dry:
        print(f"indexnow: would send {len(urls)} new job pages"); return len(urls)
    body = json.dumps({"host": SITE.split("//", 1)[-1], "key": key, "keyLocation": f"{SITE}/{key}.txt", "urlList": urls}).encode()
    post = post or (lambda data: urllib.request.urlopen(urllib.request.Request(INDEXNOW, data=data, method="POST",
                                                                              headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA}), timeout=30).status)
    try:
        code = post(body)
    except urllib.error.HTTPError as ex:
        code = ex.code
    except (urllib.error.URLError, OSError) as ex:
        print(f"indexnow: did not answer ({type(ex).__name__})"); return 0
    print(f"indexnow: {len(urls)} new job pages, IndexNow answered {code}" + ("" if code in (200, 202) else ": kept for the next round"))
    if code in (200, 202):
        for u in urls: done[u] = iso(now)
        return len(urls)
    return 0


def live(argv):
    dry = "--dry-run" in argv
    raw = os.environ.get("GOOGLE_INDEXING_KEY", "").strip()
    if not raw and not dry:
        print("indexing: no GOOGLE_INDEXING_KEY secret, nothing sent"); return 0
    now = time.time()
    s = load_state()
    n = hourly_share(s, now)
    day = quota_day(now)
    print(f"indexing: Google's day {day} (Pacific time), {hours_left(now)} h left: {s['days'].get(day, 0)} of {DAILY} sent so far"
          + (", Google said the quota is used up" if s.get("full") == day else "") + f"; this run's share: {n}"
          + f" ({len(s['sent']):,} addresses sent in the last {KEEP_DAYS} days are skipped)")
    jobs, errors = candidates(want=max(250, 10 * n))
    if errors: print("indexing: could not read " + ", ".join(errors))
    try:
        indexnow_send(jobs, s, now, dry)              # Bing and the assistants: every new job, whatever Google's share this round
    except Exception as ex:                           # noqa: BLE001  (IndexNow never stops the Google notifications)
        print(f"indexnow: failed ({type(ex).__name__})")
    if not n:
        if not dry:
            s["live_at"] = iso(now); save_state(s, now)
        print("indexing: nothing is due yet, nothing sent"); return 0
    if not jobs:
        if not dry: save_state(s, now)
        print("indexing: the live site gave no jobs, nothing sent"); return 0
    if not dry:
        s["live_at"] = iso(now)                   # the collecting run's fallback stays out while this one works
    pick, why, about, tried = [], {}, {}, set()
    today = datetime.date.fromtimestamp(now)
    ranked = live_choose(jobs, set(s["sent"]) | held(s, now), now)       # the held half of a pair gets no notice (control groups above)
    for j in ranked[:3 * n + 10]:
        u = f"{SITE}/job/{j['slug']}/"
        tried.add(u)
        bad = page_check(u, today, about.setdefault(u, {}))
        if bad:
            why[bad.split(":")[0]] = why.get(bad.split(":")[0], 0) + 1
            print(f"indexing: skipped {u}: {bad}")
            continue
        pick.append((u, j))
        if len(pick) >= n: break
    pairs = []
    if pick and (room := min(PAIRS_ROUND, pairs_left(s, now))):
        def check(u):
            a_ = {}
            return page_check(u, today, a_), a_
        pick, pairs = pair_up(pick, about, [j for j in ranked if f"{SITE}/job/{j['slug']}/" not in tried], check, room)
        print(f"indexing: {len(pairs)} control pairs formed this round (one page sent, its twin held for {HOLD_DAYS} days)")
    fresh = sum(1 for j in jobs if (live_rank(j, now) or (False,))[0])
    print(f"indexing: {len(jobs)} newest jobs read ({fresh} posted in the last {FRESH_H} h), {len(pick)} pages checked good"
          + (" (skipped: " + ", ".join(f"{k} {v}" for k, v in why.items()) + ")" if why else ""))
    if dry:
        for u, j in pick: print(f"would send {u}   [{j['posted'] or 'no date'}{', ' + j['salary'] if j['salary'] else ''}]")
        for p in pairs: print(f"would hold {p['held']['url']}, the twin of {p['sent']['url']} ({p['ats']}, {p['cc'] or 'no country'}, posted {p['posted']})")
        return 0
    try:
        sent = publish([u for u, _ in pick], raw, s) if pick else []
        pairs_done(s, pairs, sent, now)
    finally:
        save_state(s, now)
    print(f"indexing: {len(sent)} of {len(pick)} sent to Google; {s['days'].get(day, 0)} of {DAILY} today")
    return 0


def main(argv):
    if argv[:1] == ["--snapshot"]:
        if JOBS.exists(): PREV.write_text("\n".join(j["id"] for j in load() if j.get("active")))
        print(f"indexing: {sum(1 for _ in PREV.open()) if PREV.exists() else 0:,} open jobs noted before collecting")
        return 0
    if argv[:1] == ["--test"]: return test()
    if argv[:1] == ["--check"]: return check()
    if argv[:1] == ["--validate"]: return validate(argv[1:])
    if "--live" in argv: return live(argv)
    raw = os.environ.get("GOOGLE_INDEXING_KEY", "").strip()
    if not raw and "--dry-run" not in argv:
        print("indexing: no GOOGLE_INDEXING_KEY secret, nothing sent"); return 0
    if not PREV.exists():
        print("indexing: no snapshot from before collecting (a run that did not collect), nothing new to send"); return 0
    now = time.time()
    s = load_state()
    if s.get("live_at") and s["live_at"] >= iso(now - LIVE_GAP):
        print(f"indexing: the hourly sender (indexing.yml) last ran at {s['live_at']}: it sends the new jobs, this run sends none"); return 0
    n = min(PER_RUN, left_today(s, now))
    if not n:
        print(f"indexing: Google's day {quota_day(now)} has no notifications left ({DAILY} a day), nothing sent"); return 0
    prev = set(PREV.read_text().split())
    urls = []
    for j in choose(load(), prev, 3 * n + 10, skip=set(s["sent"]) | held(s, now)):       # each page opened first, as the hourly sender does; no held twin
        u = f"{SITE}/job/{j['slug']}/"
        bad = page_check(u)
        if bad: print(f"indexing: skipped {u}: {bad}"); continue
        urls.append(u)
        if len(urls) >= n: break
    if "--dry-run" in argv:
        print("\n".join(urls)); return 0
    try:
        sent = publish(urls, raw, s) if urls else []
    finally:
        save_state(s, now)
    print(f"indexing: {len(sent)} of {len(urls)} new jobs sent to Google ({len(prev):,} were open before this run)")
    return 0


def validate(urls):
    """The markup of each page, against Google's required (errors) and recommended (warnings) fields. Exit 1 on any error."""
    bad = 0
    for u in urls:
        try:
            code, final, _, page = fetch(u)
        except Exception as ex:                   # noqa: BLE001
            print(f"{u}\n  could not be read: {type(ex).__name__} {getattr(ex, 'code', '')}"); bad += 1; continue
        items = job_items(page)
        print(f"{u}\n  {code}{'' if final == u else ' -> ' + final}, {len(items)} JobPosting")
        for ld in items:
            err, warn = problems(ld)
            org = ld.get("hiringOrganization") if isinstance(ld.get("hiringOrganization"), dict) else {}
            print(f"  title: {ld.get('title')!r}; datePosted {ld.get('datePosted')}; validThrough {ld.get('validThrough')}; organization {org.get('name')!r}; "
                  f"jobLocationType {ld.get('jobLocationType', '-')}; employmentType {ld.get('employmentType', '-')}")
            print(f"  baseSalary: {json.dumps(ld.get('baseSalary')) if ld.get('baseSalary') else '-'}")
            print(f"  jobLocation: {json.dumps(ld.get('jobLocation'), ensure_ascii=False)}")
            if ld.get("applicantLocationRequirements"): print(f"  applicantLocationRequirements: {json.dumps(ld['applicantLocationRequirements'], ensure_ascii=False)}")
            print(f"  description: {len((ld.get('description') or '').split())} words")
            for x in err: print(f"  ERROR    {x}")
            for x in warn: print(f"  warning  {x}")
            bad += bool(err)
        bad += not items
    return 1 if bad else 0


def check():
    """Is the key right, and is its account an owner of the site in Search Console? Asks Google what it knows of one address,
    which uses no publishing quota: 404 (never notified) or 200 mean yes; 403 means the Search Console permission is missing."""
    raw = os.environ.get("GOOGLE_INDEXING_KEY", "").strip()
    if not raw: print("check: no GOOGLE_INDEXING_KEY secret"); return 1
    try: key = json.loads(raw)
    except ValueError: print("check: the secret is not the JSON key file's text"); return 1
    if not key.get("client_email") or not key.get("private_key"): print("check: the secret lacks client_email or private_key"); return 1
    try: bearer = token(key)
    except Exception as ex: print(f"check: Google refused the key ({type(ex).__name__}: {getattr(ex, 'code', '')}); is the Indexing API enabled?"); return 1
    url = "https://indexing.googleapis.com/v3/urlNotifications/metadata?url=" + urllib.parse.quote(SITE + "/", safe="")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": f"Bearer {bearer}"}), timeout=30) as r:
            print("check: OK, the key works and the site is ours (200)"); return 0
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf-8", "replace")
        if e.code == 404: print("check: OK, the key works and the site is ours (404: nothing sent for this address yet)"); return 0
        if e.code == 403: print("check: the key works, but the account is not an owner of the site in Search Console: " + body); return 1
        print(f"check: {e.code} {body}"); return 1


def test():
    d = Path(tempfile.mkdtemp())
    subprocess.run(["openssl", "genrsa", "-out", str(d / "k.pem"), "2048"], capture_output=True, check=True)
    subprocess.run(["openssl", "rsa", "-in", str(d / "k.pem"), "-pubout", "-out", str(d / "p.pem")], capture_output=True, check=True)
    key = {"client_email": "jobs-indexing@example.iam.gserviceaccount.com", "private_key": (d / "k.pem").read_text()}
    t = jwt(key, now=1_800_000_000)
    head, claims, sig = t.split(".")
    pad = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    c = json.loads(pad(claims))
    assert json.loads(pad(head)) == {"alg": "RS256", "typ": "JWT"} and c["scope"] == SCOPE and c["exp"] - c["iat"] == 3600
    (d / "sig").write_bytes(pad(sig))
    ok = subprocess.run(["openssl", "dgst", "-sha256", "-verify", str(d / "p.pem"), "-signature", str(d / "sig")], input=f"{head}.{claims}".encode(), capture_output=True)
    assert ok.returncode == 0, ok.stdout
    jobs = [{"id": "a", "active": True, "desc": "<p>x</p>", "location": "Austin, TX", "salary": "$90K", "posted": "2026-11-20", "slug": "a", "company": "Beta", "title": "Nurse"},
            {"id": "b", "active": True, "desc": "<p>x</p>", "location": "Austin, TX", "posted": "2026-11-20", "slug": "b", "company": "Beta", "title": "Driver"},
            {"id": "c", "active": True, "desc": "", "location": "Austin, TX", "slug": "c"},
            {"id": "d", "active": True, "desc": "<p>x</p>", "location": "Remote", "salary": "$1", "slug": "d"},
            {"id": "e", "active": False, "desc": "<p>x</p>", "location": "Austin, TX", "slug": "e"},
            {"id": "f", "active": True, "desc": "<p>x</p>", "location": "Dallas, TX", "salary": "$90K", "posted": "2026-11-19", "slug": "f", "company": "Acme", "title": "Cook"},
            {"id": "g", "active": True, "desc": "<p>x</p>", "location": "Austin, TX", "salary": "$90K", "posted": "2026-11-19", "slug": "g", "company": "Acme", "title": "Cook"}]
    day = datetime.date(2026, 11, 27)
    assert [j["id"] for j in choose(jobs, {"d"}, 5, today=day)] == ["a", "f", "b"], [j["id"] for j in choose(jobs, {"d"}, 5, today=day)]
    assert [j["id"] for j in choose(jobs, {"d"}, 5, skip={f"{SITE}/job/a/"}, today=day)] == ["f", "b"]
    jobs[0]["pool"], jobs[5]["posted"] = True, "2026-08-01"                                  # a talent pool, a posting 90+ days old
    assert [j["id"] for j in choose(jobs, {"d"}, 5, today=day)] == ["g", "b"]

    # the day's budget: Google's day ends at midnight Pacific time; what is due an hour from now, 200 spread evenly, less what was sent
    now = datetime.datetime(2026, 11, 27, 8, 30, tzinfo=datetime.timezone.utc).timestamp()      # 00:30 in Los Angeles (PST)
    assert quota_day(now) == "2026-11-27" and quota_day(now - 3600) == "2026-11-26" and hours_left(now) == 24
    s = {"sent": {}, "days": {}}
    assert hourly_share(s, now) == 13                                  # ceil(200 * 1.5 / 24)
    s["days"]["2026-11-27"] = 13
    assert hourly_share(s, now) == 0 and hourly_share(s, now + 1800) == 4                      # the hour's second start: what came due since
    assert hourly_share(s, now + 3600) == 8 and hourly_share(s, now + 4 * 3600) == 33          # an hour on; four hours of skipped starts
    assert hourly_share(s, now + 23 * 3600) == 50                                              # the day's last hour: the rest, at most 50 a run
    s["full"] = "2026-11-27"
    assert hourly_share(s, now + 3600) == 0 and left_today(s, now + 24 * 3600) == 200          # 429: nothing until Google's next day
    s = {"sent": {"old": iso(now - 31 * 86400), "new": iso(now - 86400)}, "days": {"2026-11-01": 5, "2026-11-26": 3}}
    save_state(s, now, d / "st.json")
    s = load_state(d / "st.json")
    assert list(s["sent"]) == ["new"] and list(s["days"]) == ["2026-11-26"], s
    assert load_state(d / "missing.json") == {"sent": {}, "days": {}}

    # the hourly choice: no talent pool, nothing 90+ days old, fresh first, then a salary; one per role, two per company
    now = datetime.datetime(2026, 11, 27, 12, tzinfo=datetime.timezone.utc).timestamp()
    J = lambda slug, co, title, posted="2026-11-27", t=0, salary="", pool=False: {"slug": slug, "company": co, "title": title, "posted": posted, "t": t, "salary": salary, "pool": pool}
    jobs = [J("pool", "A", "Pool", pool=True), J("old", "B", "Old", posted="2026-08-01"), J("week", "C", "Week", posted="2026-11-20"),
            J("fresh", "D", "Fresh"), J("paid", "E", "Paid", salary="$90K"), J("exact", "F", "Exact", t=int(now) - 3600),
            J("e2", "E", "Paid"), J("e3", "E", "Other"), J("e4", "E", "Third"), J("sent", "G", "Sent")]
    got = [j["slug"] for j in live_choose(jobs, {f"{SITE}/job/sent/"}, now)]
    assert got == ["paid", "exact", "fresh", "e3", "week"], got

    # the markup reader: microdata as build.job_page writes it, and JSON-LD
    micro = ('<div itemscope itemtype="https://schema.org/JobPosting"><meta itemprop="title" content="Nurse &amp; Aide"><meta itemprop="datePosted" content="2026-11-27">'
             '<span itemprop="hiringOrganization" itemscope itemtype="https://schema.org/Organization"><meta itemprop="name" content="Beta"></span>'
             '<span itemprop="jobLocation" itemscope itemtype="https://schema.org/Place"><span itemprop="address" itemscope itemtype="https://schema.org/PostalAddress">'
             '<meta itemprop="addressLocality" content="Austin"><meta itemprop="addressRegion" content="TX"><meta itemprop="addressCountry" content="US"></span></span>'
             '<span itemprop="baseSalary" itemscope itemtype="https://schema.org/MonetaryAmount"><meta itemprop="currency" content="USD">'
             '<span itemprop="value" itemscope itemtype="https://schema.org/QuantitativeValue"><meta itemprop="minValue" content="90000"><meta itemprop="maxValue" content="110000">'
             '<meta itemprop="unitText" content="YEAR"></span></span><meta itemprop="validThrough" content="2026-12-27"><h2>About</h2>'
             '<div class="prose desc" itemprop="description"><p>' + "Care for patients on the ward. " * 8 + '<br>More.</p><ul><li>One</li></ul></div></div>')
    ld = job_items(f'<html><body><p>Open<p>{micro}<script type="application/ld+json">{{"@type":"BreadcrumbList"}}</script></body></html>')
    assert len(ld) == 1 and ld[0]["title"] == "Nurse & Aide" and ld[0]["hiringOrganization"]["name"] == "Beta", ld
    assert ld[0]["jobLocation"]["address"]["addressRegion"] == "TX" and ld[0]["baseSalary"]["value"]["unitText"] == "YEAR"
    assert ld[0]["description"].startswith("Care for patients") and ld[0]["description"].endswith("More. One"), ld[0]["description"]
    err, warn = problems(ld[0], datetime.date(2026, 11, 27))
    assert not err and "employmentType is missing" in warn and "baseSalary is missing" not in warn, (err, warn)
    assert "validThrough is past" in problems(ld[0], datetime.date(2027, 1, 2))[0][0]
    remote = {"@context": "https://schema.org", "@type": "JobPosting", "title": "Dev", "description": "<p>x</p>", "datePosted": "2026-11-27",
              "hiringOrganization": {"@type": "Organization", "name": "Acme"}, "jobLocationType": "TELECOMMUTE", "validThrough": "2026-12-27"}
    page = f'<script type="application/ld+json">{json.dumps({"@graph": [remote]})}</script>'
    assert job_items(page)[0]["title"] == "Dev"
    assert problems(remote, datetime.date(2026, 11, 27))[0] == ["a remote job (jobLocationType TELECOMMUTE) needs applicantLocationRequirements"]
    remote["applicantLocationRequirements"] = {"@type": "Country", "name": "Canada"}
    remote["baseSalary"] = {"@type": "MonetaryAmount", "currency": "usd", "value": {"@type": "QuantitativeValue", "value": 40, "unitText": "HOURLY"}}
    assert problems(remote, datetime.date(2026, 11, 27))[0] == ["baseSalary.currency is no ISO 4217 code", "baseSalary unitText is not one of ['DAY', 'HOUR', 'MONTH', 'WEEK', 'YEAR']"]
    assert not job_items('<div itemscope itemtype="https://schema.org/Organization"><meta itemprop="name" content="x"></div>')

    # the sources: /api/latest's records and the search list's rows
    feed = {f"{SITE}/api/latest?limit=100": {"jobs": [{"slug": "a", "title": "A", "company": "X", "posted": "2026-11-27", "t": 5, "pool": False, "salary": ""}]},
            f"{SITE}/api/search?list=1&sort=new&age=2&offset=0": {"jobs": [["b", "B", "Y", "Austin", 16, "eng", "", [], "$1", 20261126, 0, [], [], "", 7, ["US"], 0, 0]]},
            f"{SITE}/api/search?list=1&sort=new&age=2&offset=50": {"jobs": []}}
    got, errs = candidates(lambda u: feed[u])
    assert not errs and got[0]["slug"] == "a" and got[1] == {"slug": "b", "title": "B", "company": "Y", "salary": "$1", "pool": True, "posted": "2026-11-26", "t": 420, "cc": ["US"], "found": ""}, got
    # 22 Dec 2026: of two fresh jobs, the one in the United States goes first, even without pay; an older one in the US stays behind both
    now_ = datetime.datetime(2026, 11, 27, 12, tzinfo=datetime.timezone.utc).timestamp()
    jb = lambda sl, cc, sal, age: {"slug": sl, "title": sl, "company": sl, "salary": sal, "posted": "", "t": int(now_ - age * 3600), "pool": False, "cc": cc}
    order = [j["slug"] for j in live_choose([jb("de", ["DE"], "$9", 2), jb("us", ["US"], "", 3), jb("us-old", ["US"], "$9", 72)], set(), now_)]
    assert order == ["us", "de", "us-old"], order
    # IndexNow: the fresh ones only, each once; a failed answer leaves them to the next round. 23 Dec 2026: the checks give a key of their
    # own (with a config.json that had none, the first one stopped on a KeyError); without a key nothing is posted and the record is left as it was
    st_, got_ = {"sent": {}, "days": {}}, []
    jobs_ = [jb("de", ["DE"], "$9", 2), jb("us", ["US"], "", 3), jb("us-old", ["US"], "$9", 72)]
    assert indexnow_send(jobs_, st_, now_, post=lambda d: 1 / 0, key="") == 0 and "inow" not in st_
    assert indexnow_send(jobs_, st_, now_, post=lambda d: got_.append(json.loads(d)) or 500, key="k1") == 0 and not st_["inow"]
    assert indexnow_send(jobs_, st_, now_, post=lambda d: got_.append(json.loads(d)) or 202, key="k1") == 2 and len(st_["inow"]) == 2
    assert got_[-1]["urlList"] == [f"{SITE}/job/de/", f"{SITE}/job/us/"] and got_[-1]["keyLocation"] == f"{SITE}/k1.txt", got_[-1]
    assert indexnow_send(jobs_, st_, now_, post=lambda d: 1 / 0, key="k1") == 0          # nothing new: nothing posted

    # the control pairs (23 Dec 2026): the twin has the same hiring system, posting day and first country, and is not the same role
    assert job_id(ld[0]) == "" and job_id({"identifier": {"@type": "PropertyValue", "name": "Acme", "value": "lever-acme-7"}}) == "lever-acme-7"
    tw = lambda sl, co, cc="US", posted="2026-11-27": {"slug": sl, "company": co, "title": "Nurse", "posted": posted, "cc": [cc], "t": 0, "found": "2026-11-27T01:00:00Z"}
    pk = [(f"{SITE}/job/a/", tw("a", "A")), (f"{SITE}/job/b/", tw("b", "B"))]
    ab = {f"{SITE}/job/a/": {"id": "greenhouse-a-1", "ats": "greenhouse"}, f"{SITE}/job/b/": {"id": "lever-b-1", "ats": "lever"}}
    rest = [tw("a2", "A"), tw("de", "C", cc="DE"), tw("old", "D", posted="2026-11-26"), tw("lv", "E"), tw("gh", "F"), tw("gh2", "G")]
    sys_ = {"a2": "greenhouse", "lv": "lever", "gh": "greenhouse", "gh2": "greenhouse"}
    opened = []
    def chk(u):
        opened.append(u); sl = u.rstrip("/").rsplit("/", 1)[-1]
        return ("" if sl in sys_ else "no markup"), {"id": f"{sys_.get(sl)}-x-1", "ats": sys_.get(sl, "")}
    class Coin:
        def __init__(self, swap): self.swap = swap
        def shuffle(self, x):
            if self.swap: x.reverse()
    p2, prs = pair_up(pk, ab, rest, chk, 2, Coin(False))
    assert p2 == pk and [(p["sent"]["url"], p["held"]["url"], p["ats"]) for p in prs] == [(f"{SITE}/job/a/", f"{SITE}/job/gh/", "greenhouse"), (f"{SITE}/job/b/", f"{SITE}/job/lv/", "lever")], prs
    assert opened == [f"{SITE}/job/lv/", f"{SITE}/job/gh/", f"{SITE}/job/a2/"], opened    # each page once (lv, seen for A, is B's twin); not A's own
    # other "Nurse" for A, the job abroad or the one posted a day before
    p2, prs = pair_up(pk, ab, rest, chk, 1, Coin(True))
    assert p2[0][0] == f"{SITE}/job/gh/" and p2[1] == pk[1] and prs[0]["held"]["url"] == f"{SITE}/job/a/" and prs[0]["held"]["found"] == "2026-11-27T01:00:00Z"
    assert pair_up(pk, ab, rest, chk, 0)[1] == [] and pair_up(pk, {}, rest, chk, 2)[1] == []
    st_ = {"sent": {f"{SITE}/job/gh/": iso(now_)}, "days": {}}
    pairs_done(st_, prs + [{**prs[0], "sent": {"url": f"{SITE}/job/never/"}}], [f"{SITE}/job/gh/"], now_)
    assert [(p["id"], p["cohort"], p["sent_at"]) for p in st_["pairs"]] == [("2026-11-27-1", "2026-11-27", iso(now_))], st_["pairs"]
    assert held(st_, now_) == {f"{SITE}/job/a/"} and held(st_, now_ + HOLD_DAYS * 86400) == set() and pairs_left(st_, now_) == PAIRS_DAY - 1
    assert [j["slug"] for j in live_choose([jb("a", ["US"], "", 2), jb("z", ["US"], "", 2)], set(st_["sent"]) | held(st_, now_), now_)] == ["z"]
    save_state(st_, now_ + 29 * 86400, d / "pairs.json")
    assert len(load_state(d / "pairs.json")["pairs"]) == 1
    save_state(st_, now_ + 31 * 86400, d / "pairs.json")
    assert load_state(d / "pairs.json")["pairs"] == []
    print("indexing.py: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
