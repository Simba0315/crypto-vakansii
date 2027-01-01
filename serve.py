"""The site with job pages built from records: every job page comes from its row in data/jobs.db at the moment it is asked for, the
rest of the site from the files in site/. Nothing to install: Python's own web server and SQLite.

    HRN_RECORDS=1 python3 build.py      # the site without job pages, and data/jobs.db
    python3 serve.py                    # http://localhost:8790/crypto-vakansii/   (PORT=..., HOST=... to change)

On the server nginx hands out the files itself, keeps each job page for a few minutes and asks this program only for /job/...
(server/hosting/nginx-hrn.conf). A job page is built in a few milliseconds; the page of a job that is not in the records is a 404.

Two more addresses, both read-only and public:
  /api/search?q=python+berlin&remote=1&limit=20&offset=0   word search over every open job, as JSON: Lucene (OpenSearch, see
                                                           search_engine.py) when HRN_OPENSEARCH is set, else SQLite FTS5
  /api/search?list=1&q=nurse&loc=texas&sort=rel            the search page's list: its own address in, 50 rows out, with every
                                                           filter of /jobs/ (search_engine.listing; Lucene only, 503 without it)
  /jobs/?q=nurse&loc=texas                                 the search page with that search's own jobs in its HTML (search_page.py), for
                                                           readers that run no scripts: AI assistants, text browsers
  /mcp                                                     the connector an AI assistant adds by address (Model Context Protocol):
                                                           tools search_jobs and get_job
  /api/check-duplicate?company=Stripe&title=Senior+Engineer&location=London&url=…
                                                           is this job already on the site? (dedupe.py) The matching open jobs,
                                                           read from the records of that company when it is asked
"""
import collections, json, os, re, socket, sys, threading, time, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import ask_jobs, build, dedupe, lanes, records, search_engine, search_page, spare_search             # noqa: E402  (build.py is only read here: its main() does not run)

SITE, P = ROOT / "site", build.P
STORE = records.Store(ROOT / "data" / "jobs.db", build, live=os.environ.get("HRN_LIVE", "1") != "0")
JOB = re.compile(r"^" + re.escape(P) + r"/job/([a-z0-9-]+)(/?)$")
SEARCH, MCP, DUPE, LATEST = P + "/api/search", P + "/mcp", P + "/api/check-duplicate", P + "/api/latest"
TAG = re.compile(r"<[^>]+>")


def late(err):
    """Did the search engine not answer in time, rather than being away? Then the server has too much to do already, and the slow search of the
    records file would only add to it (records.Scan): the one who asked is told to ask again in a few seconds."""
    return "timed out" in str(err).lower() or "no time left" in str(err)


assert late(TimeoutError("timed out")) and late(OSError("OpenSearch POST /jobs/_search: URLError(TimeoutError('timed out'))")) and not late(OSError("no index"))


def find(q, remote=False, limit=20, offset=0):
    """Search: Lucene (OpenSearch) when it is set up and answers, otherwise SQLite FTS5 in the records file.
    Returns (total, records, facets, engine)."""
    try:
        total, slugs, facets = search_engine.search(q, remote=remote, limit=limit, offset=offset)
        return total, STORE.records(slugs), facets, "lucene"
    except OSError as err:
        if late(err): raise records.Busy("the search engine is slow") from err
        total, js = STORE.search(q, remote=remote, limit=limit, offset=offset)
        return total, js, {}, "sqlite"


# Is this job already on the site? Asked only when an employer posts a job here: read from the records then, nothing kept (dedupe.Lookup)
DUPES = dedupe.Lookup(ROOT / "data" / "jobs.db", lambda loc: {c for c, _ in build.countries_of(loc)})
JOB_MAX = int(os.environ.get("HRN_JOB_PAGES") or 24)
JOB_SLOTS = threading.BoundedSemaphore(JOB_MAX)
FIRST_SLOTS, FIRST_WAIT = threading.BoundedSemaphore(lanes.FIRST_MAX), 2.0         # people, the assistants they talk to, Google and Bing: places of their own (lanes.py)
MCP_SLOTS, MCP_WAIT = threading.BoundedSemaphore(4), 3.0                           # searches for the assistants' connector at once: its programs send thirty in one second
MASKED_SLOTS, MASKED_N = threading.BoundedSemaphore(lanes.MASKED_MAX), [0, 0]      # programs signed as Chrome: their few places; asked, answered busy (lanes.py)
# A request for a job page waits this long for a slot: a moment, so that a flood of a crawler is refused at once. But in the first minute after a
# start the requests of the 13 seconds it took have piled up on the socket, and all but 24 of them were answered "busy": 955 job pages on
# 23 Dec 2026, in bursts of 40 to 200 right after each of the twelve restarts, 39 of them to ChatGPT. They are drawn in two seconds, so they wait.
START_AT, SLOT_WAIT, SLOT_WAIT_START = [0.0], 0.05, 5.0
slot_wait = lambda now=None: SLOT_WAIT_START if (time.monotonic() if now is None else now) - START_AT[0] < 60 else SLOT_WAIT
BUSY_N = [0]            # requests answered 503 Busy by a handler (for the log line of report())
LATEST_ANSWER = {}      # /api/latest: (limit, for the home window or not) -> (when, answer)
DAY_ANSWER = [0.0, None]       # /api/search?list=1&hours=1: (when, answer), kept 45 seconds
CHECKED_ANSWER = [0.0, None]   # /api/latest?checked=1: (when, answer), kept 5 minutes
# /api/search?list=1, the rows of the search page: the newest answers, by the search written one way (a few hundred, under 10 MB)
LIST_CACHE, LIST_LOCK, LIST_TTL, LIST_KEEP = collections.OrderedDict(), threading.Lock(), 60, 400
LIST_STALE = 1800       # an answer up to 30 minutes old is sent when the search engine fails or is busy, rather than an error (27 Nov 2026)
LIST_HEADERS = [("Cache-Control", "public, max-age=60")]


JOBS = P + "/jobs/"
PAGE_SLOTS = threading.BoundedSemaphore(int(os.environ.get("HRN_SEARCH_PAGES") or 4))
TEMPLATE = [None]       # (the file's time and size, the built search page, the words of its menus)


def search_template():
    """The built search page and the words of its menus, read again when an upload has put a new one in place."""
    f = SITE / "jobs" / "index.html"
    st = f.stat()
    kept = TEMPLATE[0]
    if not kept or kept[0] != (st.st_mtime_ns, st.st_size):
        page = f.read_text(encoding="utf-8")
        kept = TEMPLATE[0] = ((st.st_mtime_ns, st.st_size), page, search_page.menus(page))
    return kept


def brief(j):
    """A job as the search answer gives it: what a list of results shows, and the address of its page."""
    return {"slug": j["slug"], "title": j["title"], "company": j["company"], "location": j.get("location") or "", "remote": bool(j.get("remote")),
            "salary": j.get("salary") or "", "posted": j.get("posted") or "", "last_checked": j.get("last_seen") or "", "url": f"{build.FULL}/job/{j['slug']}/",
            "found_at": j.get("first_seen_at") or ""}


def brief_card(j):
    """brief() plus what a row in a list of jobs shows: t, the exact posting time in seconds (0 when the employer gave only the day), ts,
    the time lists sort by (t, or the start of the posting day: build.stamp), the field (its icon stands where a logo is missing), the level, the first skills, the
    flags of the place, the logo, and whether it is a standing "talent pool" posting (the home window leaves those out)."""
    b = brief(j)
    co = build.slugify(j["company"])
    late = lambda v: min(v or 0, max(int(time.time()), 0))       # an employer's clock ahead of ours (Workday, 21 Dec 2026) is not the future
    b.update({"t": late(j.get("t")), "ts": late(j.get("ts")), "cat": j.get("cat") or "", "level": j.get("level") or "", "tags": list(j.get("tags") or [])[:3],
              "cc": [c for c, _ in (build.countries_of(b["location"]) or build.markup_lands(b["location"]))[:3]] if b["location"] else [],
              "logo": co if co in build.LOGOS else "", "pool": bool(j.get("pool")), "featured": bool(j.get("featured")), "urgent": bool(j.get("urgent")),
              "anywhere": bool(j.get("anywhere")), "hybrid": bool(j.get("hybrid"))})
    return b


def newest(limit, home=False):
    """The rows of /api/latest: the newest open jobs, or with home=1 those of the build.HOME_POOL newest that may stand in the home page's window, with what
    its order compares: the group (g: IT, other desk work, the rest) and the marks of the vacancy (k). 21 Dec 2026: the plain newest 30 replaced the window's
    rows within a second of the page opening, whatever order the build had given them, so it began with a care partner and an accountant."""
    if not home: return [brief_card(j) for j in STORE.latest(limit)]
    return [{**brief_card(j), "g": r["g"], "k": r["k"]} for j, r in build.home_feed(STORE.latest(build.HOME_POOL), limit, int(time.time()))]


# ---- MCP: the connector an AI assistant (Claude, ChatGPT and others) adds by its address, then searches our jobs in plain words. ----
# Model Context Protocol over plain HTTP: one POST per JSON-RPC message, the answer in the same response, no session and no stream.
# Read-only and public, like the site: no account and nothing about the person asking is kept.
MCP_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
# What the jobs are, said the same way in the instructions and in search_jobs (27 Nov 2026: both said "open tech jobs" while the site has
# every field; the Claude and ChatGPT directories turn down a connector whose words do not match what it does).
MCP_COVERAGE = ("open jobs in every field: healthcare, engineering, sales, skilled trades, retail, office, education, government and more, "
                "mostly in the United States, plus remote jobs and jobs in many other countries")
MCP_SOURCE = ("Every job is read from the employer's own careers page (US federal jobs from USAJOBS), and most lists are read again every day, "
              "so a job the employer takes down leaves the results.")
# Read-only, never destructive; open world because the jobs are public postings of thousands of employers, not one closed account.
# annotations.title as well as the tool's own title: the Claude directory reads the name from the annotations (27 Nov 2026).
MCP_READ = {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True}
MCP_TOOLS = [
    {"name": "search_jobs", "title": "Search open jobs",
     "description": f"Search {build.SITE}: {MCP_COVERAGE}. {MCP_SOURCE} "
                    "Put the role, skill or company in query and use the filters for the rest: location, field, entry_level, job_type, schedule, remote_only, min_salary, "
                    "posted_within_days. Every argument is optional: location 'Kenya' with remote_only lists every remote job there. "
                    "Jobs open for more than 90 days are left out. Each result has the place, the pay when the posting states it, the posting date and the job's page; "
                    "'not confirmed since' marks a job we could not see on the employer's list lately. The answer ends with the address of the whole list.",
     "inputSchema": {"type": "object", "properties": {
         "query": {"type": "string", "description": "A role, skill or company, e.g. 'registered nurse', 'python developer', 'warehouse associate'"},
         "location": {"type": "string", "description": "One city, state, region or country, e.g. 'Dallas, TX', 'California', 'Berlin', 'United Kingdom', 'Europe'"},
         "field": {"type": "string", "enum": list(ask_jobs.FIELDS), "description": "Only jobs of this field"},
         "remote_only": {"type": "boolean", "description": "Only remote jobs", "default": False},
         "entry_level": {"type": "boolean", "description": "Only internships and entry-level jobs", "default": False},
         "job_type": {"type": "string", "enum": list(ask_jobs.TYPES), "description": "Only postings that state this type"},
         "schedule": {"type": "string", "enum": list(ask_jobs.SCHEDULES.values()), "description": "Only postings that name this shift or schedule. Many postings name none and are left out by this"},
         "min_salary": {"type": "integer", "description": "US dollars a year: only jobs whose stated pay reaches it. Many postings state no pay and are left out by this"},
         "pay_stated": {"type": "boolean", "description": "Only jobs that state the pay", "default": False},
         "posted_within_days": {"type": "integer", "minimum": 1, "maximum": 90, "description": "Only jobs posted in the last so many days, e.g. 7"},
         "sort": {"type": "string", "enum": list(ask_jobs.SORTS), "description": "best: best match first (with a query); newest; pay: highest stated pay first"},
         "page": {"type": "integer", "minimum": 1, "description": "The next page of the same search", "default": 1},
         "limit": {"type": "integer", "minimum": 1, "maximum": ask_jobs.MOST, "default": 10}}},
     "annotations": {**MCP_READ, "title": "Search open jobs"}},
    {"name": "get_job", "title": "Read one job",
     "description": "The full posting of one job: the employer's own text, place, pay, when it was posted, when it was last seen open, and the link to apply on the employer's site.",
     "inputSchema": {"type": "object", "properties": {
         "job": {"type": "string", "description": "The job's slug or its page address, as search_jobs gives them"}}, "required": ["job"]},
     "annotations": {**MCP_READ, "title": "Read one job"}},
]


def told(j, unseen, extra=0):
    """brief() for an assistant, with the day since which the job has not been confirmed, and how many more openings the role has."""
    return brief(j) | ({"not_confirmed_since": unseen} if unseen else {}) | ({"other_places": extra} if extra else {})


# The search page's filters in the plain answer of /api/search (24 Dec 2026): it knew the words, remote and limit alone, so "?q=nurse&loc=india", an address an assistant
# builds from the page's own, gave 54,614 nursing jobs of the whole world with nothing said, and "?loc=india" none.
PLAIN = ("loc", "location", "country", "city", "cat", "lvl", "sal", "age", "hybrid", "entry", "any", "kind", "shift", "etype", "perk", "skills", "co")


def plain_params(qs):
    """search_engine.listing's parameters for that answer: the page's own names, and a place as people write it ("India", "Austin, TX") in loc, location or country."""
    one = lambda k: ((qs.get(k) or [""])[0] or "").strip()
    p = search_engine.params({**qs, "real": ["1"], "sort": [one("sort") or ("rel" if one("q") else "new")], "limit": [one("limit") or "20"]})
    said = one("location") or one("country") or one("loc")
    if said and (one("loc").lower() != said.lower() or said.lower() not in set(search_engine.geo()["names"].values())):
        w = ask_jobs.place(said.replace("-", " ") if said == said.lower() and "-" in said else said)
        p["loc"], p["city"], p["remote"] = w["loc"], w["city"] or p["city"], p["remote"] or w["remote"]
    return p


def plain_list(qs):
    p = plain_params(qs)
    got = search_engine.listing(p) if search_engine.ready() else spare_jobs(p)
    used = {k: p[k] for k in ("loc", "city", "cat", "lvl", "sal", "age", "kind", "shift", "etype", "perk", "skills", "co") if p[k]} | {k: True for k in ("remote", "hybrid", "entry", "any") if p[k]}
    return {"q": p["q"], "total": got["total"], "jobs": [brief(j) for j, _ in STORE.told([h["slug"] for h, _ in got["hits"]])], "facets": {}, "engine": "lucene" if "part" not in got else "sqlite", "filters": used, **({"part": True} if got.get("part") else {}),
            "list_url": build.FULL + ask_jobs.address(p)}


def spare_jobs(p):
    """The same list from the records file while there is no search engine (spare_search.py): of the newest matches only when "part" is true. OSError when
    it cannot say: the jobs of one hour (the dial), a bare number that would be too small, or a filter it does not know."""
    if p.get("seen"): raise OSError("no index")
    try: got = spare_search.listing(STORE, p, build.PLACE_CODE)
    except ValueError as err: raise OSError(f"no index, and the spare search: {err}") from err
    if p["count"] and got["part"]: raise OSError("no index to count with")
    shut = STORE.shut([h["slug"] for h, _ in got["hits"]])
    hits = [x for x in got["hits"] if x[0]["slug"] not in shut]
    return {**got, "hits": hits, "total": got["total"] - len(got["hits"]) + len(hits)}


def open_jobs(p, until=None):
    """The search engine's list (search_engine.listing) without the jobs that live.py has seen leave their employer's list since the index was loaded
    (25 Dec 2026). live.py takes a closed job out of the index itself (search_put), so one can stand here only for the few minutes between a new index
    and live.py's next round. Then the engine is asked once more without them: an open posting of the same role takes the row, and the numbers are of
    open jobs. What is still closed after that, or when there is no time to ask, goes from the page; a row that speaks for more postings of its role
    stays, for they may be open. "next": the row the page after this one begins with, the ones just taken out counted."""
    until = min(until or 1e18, time.monotonic() + search_engine.LOOKS)
    if not search_engine.ready(): return spare_jobs(p)
    def closed(got):
        near = got.get("near")
        try: return STORE.shut([h["slug"] for h, _ in got["hits"] + (near["hits"] if near else [])]) if time.monotonic() < until else set()
        except records.FAULTS as err: sys.stderr.write(f"open jobs: {err!r}\n"); return set()
    got = search_engine.listing(p, until=until)
    shut, gone = closed(got), set()
    while shut - gone and len(gone) < 60 and until - time.monotonic() > 1.5:       # again while a closed posting only made room for the next closed one of its role
        gone |= shut
        try: got = search_engine.listing({**p, "gone": sorted(gone)}, until=until); shut = closed(got)
        except records.FAULTS as err: sys.stderr.write(f"open jobs, second look: {err!r}\n"); break
    near, end = got.get("near"), p["offset"] + len(got["hits"])
    if shut:
        left = lambda hits: [x for x in hits if x[0]["slug"] not in shut or x[1]]
        hits = left(got["hits"])
        got = {**got, "hits": hits, "total": got["total"] - len(got["hits"]) + len(hits)}
        if near:
            some = left(near["hits"]); off = len(near["hits"]) - len(some)
            got["near"] = {**near, "hits": some, "total": near["total"] - off}
            got["without"] = {**got["without"], near["drop"]: got["without"].get(near["drop"], near["total"]) - off}
            if not some: del got["near"]
    return {**got, "next": end}


def mcp_search(args):
    """search_jobs: (the answer in words, the same as data). The search page's own search with its filters (ask_jobs.params); while the search
    engine does not answer, the words alone in the records file, and the answer says that the filters were not applied."""
    if not MCP_SLOTS.acquire(timeout=MCP_WAIT): raise records.Busy("too many searches of the connector at once")
    try: return mcp_found(args)
    finally: MCP_SLOTS.release()


PART = " The full search is being restarted: these are from the newest matches only, and there are more open jobs than the number given here."


def mcp_found(args):
    p = ask_jobs.params(args)
    url = build.FULL + ask_jobs.address(p)
    try:
        got = open_jobs({**p, "near": True})
        more = {h["slug"]: extra for h, extra in got["hits"]}
        tell = lambda more: [told(j, day, more.get(j["slug"], 0)) for j, day in STORE.told(list(more)) if not j.get("tg")]       # Telegram's terms forbid handing channel posts to AI: those stay on the site only
        items, near = tell(more), got.get("near")
        try: others = tell({h["slug"]: extra for h, extra in near["hits"]}) if near else []         # fewer than five jobs: the closest others too (25 Dec 2026)
        except records.FAULTS as err: others = []; sys.stderr.write(f"mcp search, close matches: {err!r}\n")
        return ask_jobs.text(p, got["total"], items, got["without"], url, got["fuzzy"] or got.get("begun"), near, others, got["next"] - p["offset"], got["more"]) + (PART if got.get("part") else ""), {
            "total": got["total"], "page": p["offset"] // p["limit"] + 1, "more": got["more"], "jobs": items, "list_url": url,
            **({"close_matches": {"without": ask_jobs.WITHOUT.get(near["drop"], "one filter"), "total": near["total"], "jobs": others}} if others else {})}
    except records.Busy:
        raise
    except records.FAULTS as err:
        sys.stderr.write(f"mcp search: {err!r}\n")
        if late(err): raise records.Busy("the search engine is slow") from err
    total, js = STORE.search(" ".join(x for x in (p["q"], str(args.get("location") or "")) if x), remote=p["remote"], limit=p["limit"], offset=p["offset"])
    items = [told(j, day) for j, day in STORE.told([j["slug"] for j in js if not j.get("tg")])]
    left = [k for k in ("field", "entry_level", "job_type", "schedule", "min_salary", "pay_stated", "posted_within_days") if args.get(k)]
    note = f" The search is being reloaded: only the words were matched, not {', '.join(left)}." if left else ""
    return ask_jobs.text(p, total, items, {}, url, found=len(js)) + note, {"total": total, "page": p["offset"] // p["limit"] + 1, "more": total > p["offset"] + len(js), "jobs": items, "list_url": url}


def mcp_call(name, args):
    if name == "search_jobs": return mcp_search(args)
    if name == "get_job":
        slug = str(args.get("job") or "").strip().rstrip("/").rsplit("/", 1)[-1]
        j = STORE.record(slug) if re.fullmatch(r"[a-z0-9-]+", slug or "-") else None
        if j is None or j.get("tg"): raise LookupError("No job with that slug or address. Use search_jobs to find one.")
        text = re.sub(r"\s*\n\s*", "\n", build.html.unescape(TAG.sub("\n", j.get("desc") or j.get("excerpt") or ""))).strip()
        kept = STORE.told([slug]) if j["active"] else []
        unseen = kept[0][1] if kept else ""
        if kept: j = {**j, "last_seen": kept[0][0].get("last_seen")}
        x = told(j, unseen) | {"open": bool(j["active"]), "closed_on": j.get("closed") or "", "apply_url": (j.get("url") or "") if j["active"] else "", "text": text[:8000]}
        head = (f"{x['title']} — {x['company']}" + (f" · {x['location']}" if x["location"] else "") + (f" · {x['salary']}" if x["salary"] else "") + "\n"
                + ((f"Not confirmed since {unseen}: we could not see it on the employer's list after that day, so it may have closed. Check it on the employer's site: {x['apply_url']}" if unseen else
                    f"Open: last seen on the employer's careers page on {x['last_checked']}. Apply on the employer's site: {x['apply_url']}") if x["open"]
                   else f"Closed{' on ' + x['closed_on'] if x['closed_on'] else ''}: it no longer takes applications.") + f"\nPage: {x['url']}\n\n")
        return head + (x["text"] or "The posting has no text here; it is on the employer's page."), x
    raise KeyError(name)


def mcp(msg):
    """One JSON-RPC message in, its answer out (None for a notification, which gets no answer)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}}
    mid, method, prm = msg.get("id"), msg["method"], msg.get("params") or {}
    if "id" not in msg: return None
    ok = lambda r: {"jsonrpc": "2.0", "id": mid, "result": r}
    if method == "initialize":
        want = prm.get("protocolVersion")
        return ok({"protocolVersion": want if want in MCP_VERSIONS else MCP_VERSIONS[0], "capabilities": {"tools": {"listChanged": False}},
                   "serverInfo": {"name": "jobs", "title": build.SITE, "version": "1.1.0"},
                   "instructions": f"{build.SITE}: {MCP_COVERAGE}. {MCP_SOURCE} search_jobs finds jobs by words (role, skill, company) "
                                   "and by place, field, level, job type, pay and posting date; get_job reads one posting in full. "
                                   "Always give the person the job's page or apply link; people apply on the employer's site."})
    if method == "ping": return ok({})
    if method == "tools/list": return ok({"tools": MCP_TOOLS})
    if method == "tools/call":
        try:
            text, data = mcp_call(prm.get("name"), prm.get("arguments") or {})
            return ok({"content": [{"type": "text", "text": text}], "structuredContent": data, "isError": False})
        except KeyError:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": f"Unknown tool: {prm.get('name')}"}}
        except (LookupError, ValueError, TypeError) as err:
            return ok({"content": [{"type": "text", "text": str(err)}], "isError": True})
        except records.Busy:                                     # nothing is broken: too much at once (records.Scan)
            BUSY_N[0] += 1
            return ok({"content": [{"type": "text", "text": "The server is busy for a moment. Ask again in a few seconds."}], "isError": True})
        except records.FAULTS as err:                            # the store did not answer either
            sys.stderr.write(f"mcp {prm.get('name')}: {err!r}\n")
            return ok({"content": [{"type": "text", "text": "The jobs are being reloaded. Try again in a minute."}], "isError": True})
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown method: {method}"}}


class Handler(SimpleHTTPRequestHandler):
    server_version = "HRN"
    sys_version = ""
    timeout = 30            # a connection that sends nothing for 30 s is closed: it no longer keeps a thread and an open file (26 Nov 2026)

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(SITE), **kw)

    def send(self, code, body, kind="text/html; charset=utf-8", extra=()):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for k, v in extra: self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(data)

    def not_found(self):
        f = SITE / "404.html"
        self.send(404, f.read_text(encoding="utf-8") if f.is_file() else "Not found")

    def send_json(self, code, obj, extra=()):
        self.send(code, json.dumps(obj, ensure_ascii=False, separators=(",", ":")), "application/json; charset=utf-8", extra)

    def do_POST(self):
        if self.path.split("?", 1)[0] != MCP: return self.send(405, "", extra=[("Allow", "GET, HEAD")])
        n = int(self.headers.get("Content-Length") or 0)
        if not 0 < n <= 65536: return self.send_json(413, {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Body too large or empty"}})
        try:
            msg = json.loads(self.rfile.read(n))
        except ValueError:
            return self.send_json(400, {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
        out = [r for r in map(mcp, msg) if r] if isinstance(msg, list) else mcp(msg)
        if not out: return self.send(202, "")
        self.send_json(200, out)

    def do_GET(self):
        try:
            return self.get()
        except records.Busy:                             # all the job page slots taken, or the page lock busy for Guard.WAIT s: say so at once
            BUSY_N[0] += 1
            if self.path.startswith(P + "/api/"): return self.send_json(503, {"error": "busy for a moment, try again in a few seconds"}, [("Retry-After", "5"), ("Cache-Control", "no-store")])
            return self.send(503, lanes.page(P), extra=[("Retry-After", "5"), ("Cache-Control", "no-store")])

    def get(self):
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path == MCP: return self.send(405, "This is an MCP server: add its address as a connector in your AI assistant.", "text/plain; charset=utf-8", [("Allow", "POST")])
        if path == LATEST:
            # The newest open jobs, those live.py found since the last upload first: "found 3 minutes ago" is the real time we saw them
            qs = urllib.parse.parse_qs(self.path.partition("?")[2])
            if (qs.get("down") or [""])[0] == "1":
                # which hiring systems our server cannot reach, and which came back, for the open page of /insights/hiring-systems/ (25 Dec 2026).
                # No answer when the store has not been read in the last ten minutes: an empty one would read as "nothing is down"
                read_ = records.live_down_at()
                if time.time() - read_ > 600: return self.send_json(503, {"error": "not known at the moment"}, [("Cache-Control", "no-store")])
                return self.send_json(200, {"at": read_, "down": {a: int(s_) for a, s_ in records.live_down().items()}, "back": {a: int(b_) for a, b_ in records.live_back().items()}},
                                      [("Cache-Control", "public, max-age=60")])
            if (qs.get("checked") or [""])[0] == "1":
                # When live.py last read each company's board to the end (its table read_ok), for the build's "re-checked on the employer's
                # own list in the last 24 hours" (build.py FACTS), which counted only the hourly collector's reads and said 57% while this
                # server re-reads the boards all day (owner's yes, 8 Dec 2026). Served here because nginx passes only named addresses to
                # this program and this one is passed already; one answer for 5 minutes, the last 8 days only.
                if not CHECKED_ANSWER[1] or time.monotonic() - CHECKED_ANSWER[0] > 300:
                    now_ = time.time()
                    rows_ = records.live_row("SELECT company, at FROM read_ok WHERE at >= ?", (now_ - 8 * 86400,)) or []
                    CHECKED_ANSWER[:] = [time.monotonic(), {"at": int(now_), "read_ok": {str(c): int(a) for c, a in rows_ if c and a}, "pace": records.live_pace()}
                                         # left out when it cannot be read: the build then takes what outages.json knows (build.live_read_ok)
                                         | ({"down": {a: int(s_) for a, s_ in records.live_down().items()}, "back": {a: int(b_) for a, b_ in records.live_back().items()}, "down_at": records.live_down_at()} if records.live_down_at() else {})]
                return self.send_json(200, CHECKED_ANSWER[1], [("Cache-Control", "public, max-age=300")])
            if (qs.get("found") or [""])[0] == "1":
                # What live.py found and closed since the last upload, for the hourly record (live_take.py). The same jobs stand on their own
                # pages and in the search; here with their text, a few hundred at a time, in the order of their ids.
                return self.send_json(200, records.live_rows((qs.get("after") or [""])[0][:300]), [("Cache-Control", "no-store")])
            try: limit = max(1, min(int((qs.get("limit") or ["30"])[0]), 100))
            except ValueError: limit = 30
            # every open home page asks once a minute: one answer serves them all for 15 seconds
            home = (qs.get("home") or [""])[0] == "1"
            hit = LATEST_ANSWER.get((limit, home))
            if not hit or time.monotonic() - hit[0] > 15:
                hit = LATEST_ANSWER[(limit, home)] = (time.monotonic(), newest(limit, home))
            return self.send_json(200, {"jobs": hit[1]}, [("Cache-Control", "public, max-age=20"), ("Access-Control-Allow-Origin", "*")])
        if path == DUPE:
            qs = urllib.parse.parse_qs(self.path.partition("?")[2])
            one = lambda k: (qs.get(k) or [""])[0][:300]
            if not (one("url") or (one("company") and one("title"))):
                return self.send_json(400, {"error": "give company and title, or url"})
            t0 = time.perf_counter()
            hits, compared = DUPES.find(one("company"), one("title"), one("location"), one("remote") in ("1", "true"), one("url"))
            ms = (time.perf_counter() - t0) * 1000
            return self.send_json(200, {"duplicate": bool(hits), "checked": compared, "ms": round(ms, 3),
                                        "matches": [{"title": h["title"], "company": h["company"], "location": h["location"], "why": h["why"],
                                                     "page": f"{build.FULL}/job/{h['slug']}/"} for h in hits]},
                                  [("Cache-Control", "no-store"), ("Access-Control-Allow-Origin", "*")])
        if path == SEARCH:
            qs = urllib.parse.parse_qs(self.path.partition("?")[2])
            one = lambda k, d="": (qs.get(k) or [d])[0]
            if one("list") == "1": return self.send_list(qs)
            if one("all") == "1":
                # For the site's own search box: every match, best first, as slugs only (up to 5,000); the page applies its
                # filters to them. Lucene only: without it the page keeps its own word matching.
                try:
                    total, slugs, facets = search_engine.search(one("q"), limit=5000, cap=5000, timeout=3, facets=False)
                except OSError:
                    return self.send_json(503, {"error": "search engine unavailable"})
                return self.send_json(200, {"q": one("q"), "total": total, "slugs": slugs, "fuzzy": bool(facets.get("fuzzy")), "exact": facets.get("exact", total), "engine": "lucene"},
                                      [("Cache-Control", "public, max-age=120")])
            if any(one(k).strip() for k in PLAIN):
                try: return self.send_json(200, plain_list(qs), [("Cache-Control", "public, max-age=120"), ("Access-Control-Allow-Origin", "*")])
                except (OSError, KeyError) as err:
                    self.log_error("plain list: %r", err)
                    return self.send_json(503, {"error": "search is being reloaded; try again in a few minutes"}, [("Cache-Control", "no-store"), ("Retry-After", "60")])
            try:
                total, js, facets, engine = find(one("q"), remote=one("remote") in ("1", "true"), limit=int(one("limit", "20")), offset=int(one("offset", "0")))
            except ValueError:
                return self.send_json(400, {"error": "limit and offset are numbers"})
            return self.send_json(200, {"q": one("q"), "total": total, "jobs": [brief(j) for j in js], "facets": facets, "engine": engine},
                                  [("Cache-Control", "public, max-age=120"), ("Access-Control-Allow-Origin", "*")])
        m = JOB.match(path)
        if m:
            if not m.group(2):                           # /job/<slug> -> /job/<slug>/, as on GitHub Pages
                return self.send(301, "", extra=[("Location", path + "/" + self.path[len(path):])])
            # at most JOB_MAX job pages at once: drawing is one at a time, so more would only wait, and the slots left keep the search,
            # the newest jobs and the assistants' connector answering while a crawler asks for thousands of job pages (27 Nov 2026)
            last_ = lanes.masked(self.headers, self.path)            # a program signed as Chrome has a few places of its own (lanes.py)
            if last_:
                MASKED_N[0] += 1
                if not MASKED_SLOTS.acquire(timeout=SLOT_WAIT):
                    MASKED_N[1] += 1
                    raise records.Busy("too many job pages for one program")
            slots = FIRST_SLOTS if not last_ and lanes.first(self.headers, self.path) and FIRST_SLOTS.acquire(timeout=FIRST_WAIT) else JOB_SLOTS
            if slots is JOB_SLOTS and not JOB_SLOTS.acquire(timeout=slot_wait()):
                if last_: MASKED_SLOTS.release()
                raise records.Busy("too many job pages at once")
            try:
                html, kept, ms = STORE.page_bytes(m.group(1))
            except records.Busy:
                raise
            except Exception as err:                     # a broken record must not take the server down; nginx serves its last copy
                self.log_error("job page %s: %r", m.group(1), err)
                return self.send(500, "This page could not be built. Try again in a minute.")
            finally:
                slots.release()
                if last_: MASKED_SLOTS.release()
            if html is None:
                to = STORE.moved(m.group(1))                 # published live under one address, the hourly record chose another
                return self.send(301, "", extra=[("Location", f"{P}/job/{to}/")]) if to else self.not_found()
            # X-Render: "kept" (records.Pages) or the milliseconds the page took to draw, so the time can be read from outside (curl -I)
            return self.send(200, html, extra=[("Cache-Control", "public, max-age=300"), ("X-Render", "kept" if kept else f"{ms:.1f} ms")])
        if path == JOBS:
            qs = urllib.parse.parse_qs(self.path.partition("?")[2][:2000])
            if to := search_page.placed(qs): return self.send(302, "", extra=[("Location", P + to), ("Cache-Control", "public, max-age=300")])
            if search_page.asked(qs) and (html := self.search_page(qs)):
                return self.send(200, html, extra=[("Cache-Control", "public, max-age=60")])
        if P and not (path == P or path.startswith(P + "/")): return self.not_found()
        self.path = self.path[len(P):] or "/"
        if not os.path.exists(self.translate_path(self.path)): return self.not_found()
        return super().do_HEAD() if self.command == "HEAD" else super().do_GET()

    do_HEAD = do_GET

    def search_page(self, qs):
        """The search page for one search, its jobs in the HTML (search_page.draw), or None: then the page goes out as built and app.js
        asks for the list, as every search did until 23 Dec 2026. At most PAGE_SLOTS at once: assistants' crawlers open 18,000 a day."""
        until = time.monotonic() + search_engine.LOOKS           # the wait for a slot counts: nginx gives up after eight seconds
        if not PAGE_SLOTS.acquire(timeout=1): return None
        try:
            if not search_engine.ready(): return None
            built = search_template()
            p = search_page.params(qs)
            got = open_jobs(p, until)
            rows = STORE.cards(got["hits"], until)
            if got["hits"] and not rows: return None
            try: near = STORE.cards(got["near"]["hits"], until) if got.get("near") else []
            except records.FAULTS as err: near = []; self.log_error("search page, close matches %s: %r", self.path[:200], err)
            return search_page.draw(built[1], qs, p, got, rows, built[2], build.SITE, build.FULL, near)
        except records.FAULTS as err:
            self.log_error("search page %s: %r", self.path[:200], err)
            return None
        finally:
            PAGE_SLOTS.release()

    def send_list(self, qs):
        """/api/search?list=1&<the search page's own address>: one page of 50 rows for /jobs/ (search_engine.listing). The answer for a
        search, written one way (search_engine.params), is kept LIST_TTL seconds, here and in nginx (2 minutes, by address).
        Rows past the engine's limit (search_engine.DEEPEST) are a 400 that says what to do; they were a 503 "search engine unavailable"
        until 26 Nov 2026, which the page took for the search being down. assets/app.js no longer asks for them."""
        if search_engine.too_deep(qs):
            return self.send_json(400, {"error": f"only the first {search_engine.DEEPEST:,} matches can be listed; add a filter or a place to see the rest",
                                        "deepest": search_engine.DEEPEST}, [("Cache-Control", "public, max-age=300")])
        if (qs.get("hours") or [""])[0] == "1": return self.send_day()
        p = search_engine.params(qs)
        if p["co"]: p["co"] = build.CO_RENAME.get(p["co"], p["co"])          # a company followed under a name we have mended since
        key = json.dumps(p, sort_keys=True, ensure_ascii=False)
        now = time.monotonic()
        with LIST_LOCK:
            hit = LIST_CACHE.get(key)
            if hit and now - hit[0] < LIST_TTL:
                LIST_CACHE.move_to_end(key)
                return self.send(200, hit[1], "application/json; charset=utf-8", LIST_HEADERS)
        # 26 Nov 2026: "search is being reloaded" for minutes at a time. ready() said no whenever one look at the index took over a second
        # (OpenSearch loading the next index after an upload, or this program busy) and kept saying it for a minute; and after a change
        # of the index's version it said no until the new index was loaded (6.5 minutes on 25 Nov). Now it says no only when there is
        # no index at all, an older index answers with the filters it has (search_engine.fit), and when the engine fails, the last
        # answer to the same search is sent if it is under LIST_STALE old.
        # 1 Jan 2027: and then the records file answers (spare_jobs, in open_jobs): OpenSearch had not started for three days
        if p["seen"] and not search_engine.has("fs"):            # an index loaded before the hour could be asked for: not every job instead
            return self.send_json(503, {"error": "not known yet; try again after the next update"}, [("Cache-Control", "no-store"), ("Retry-After", "600")])
        try:
            got = open_jobs({**p, "limit": search_engine.PAGE} if p["seen"] else p)
        except records.FAULTS as err:
            self.log_error("list %s: %r", key[:200], err)
            return self.list_stale(key) or self.send_json(503, {"error": "search engine unavailable"}, [("Cache-Control", "no-store"), ("Retry-After", "30")])
        stamp = int(time.time())
        if p["seen"]:                                            # one hour of the dial: the employers whose logo we have come first
            got["hits"] = sorted(got["hits"], key=lambda h: build.slugify(h[0].get("company") or "") not in build.LOGOS)[:p["limit"]]
        if p["ids"]: STORE.read_days([h[0] for h in got["hits"]])       # the jobs a person saved (My jobs): the day each was last on its employer's list
        rows = lambda hits: [search_engine.row(src, extra, build.slugify(src.get("company") or "") in build.LOGOS, stamp) for src, extra in hits]
        body = json.dumps({"total": got["total"], "offset": p["offset"], "next": got["next"], "more": got["more"], "fuzzy": got["fuzzy"], "exact": got["exact"], **({"begun": True} if got.get("begun") else {}), **({"part": True} if got.get("part") else {}),
                           "without": got["without"], **({"sum": got["sum"]} if "sum" in got else {}),
                           **({"near": {"drop": got["near"]["drop"], "total": got["near"]["total"], "jobs": rows(got["near"]["hits"])}} if got.get("near") else {}), "jobs": rows(got["hits"])},
                          ensure_ascii=False, separators=(",", ":"))
        with LIST_LOCK:
            LIST_CACHE[key] = (now, body)
            LIST_CACHE.move_to_end(key)
            while len(LIST_CACHE) > LIST_KEEP: LIST_CACHE.popitem(last=False)
        return self.send(200, body, "application/json; charset=utf-8", LIST_HEADERS)

    def send_day(self):
        """/api/search?list=1&hours=1: when the jobs of the last 24 hours were first seen, 96 counts of a quarter of an hour, for the dial
        on the home page (search_engine.day). Every open home page asks once a minute: one answer a minute serves them all."""
        hit = DAY_ANSWER[1]
        if not hit or time.monotonic() - DAY_ANSWER[0] > 45:
            try:
                got = search_engine.day() if search_engine.ready() else None
            except (OSError, ValueError, KeyError, TypeError) as err:
                self.log_error("day: %r", err)
                got = None
            if got: DAY_ANSWER[:] = [time.monotonic(), got]
            elif hit and time.monotonic() - DAY_ANSWER[0] > 900: hit = None      # an answer over 15 minutes old says nothing about the hour
            hit = got or hit
        if not hit: return self.send_json(503, {"error": "not known yet; try again after the next update"}, [("Cache-Control", "no-store"), ("Retry-After", "600")])
        return self.send_json(200, hit, [("Cache-Control", "public, max-age=30"), ("Access-Control-Allow-Origin", "*")])

    def list_stale(self, key):
        """The last answer to this search, when it is under LIST_STALE seconds old: sent (kept 30 s by nginx and browsers) instead of an
        error while the search engine cannot answer. None when there is none."""
        with LIST_LOCK:
            hit = LIST_CACHE.get(key)
        if not hit or time.monotonic() - hit[0] > LIST_STALE: return None
        return self.send(200, hit[1], "application/json; charset=utf-8", [("Cache-Control", "public, max-age=30"), ("X-Stale", f"{time.monotonic() - hit[0]:.0f} s")]) or True

    def log_message(self, fmt, *args):
        if os.environ.get("HRN_QUIET") != "1": super().log_message(fmt, *args)


BUSY = lanes.whole(P)


class Server(ThreadingHTTPServer):
    """The standard threaded server with two limits (27 Nov 2026). On 26 Nov, from 06:50 UTC, a crawler that spread over about 200,000
    addresses asked for job pages some 400 times a second; this program started a thread for every connection, each one waited for the
    page lock, and by 07:00 nginx had used its 768 connections on them and answered 500 to every job page and search; serve.py stood at
    its 1 GB memory limit and stopped taking connections until it was restarted at 08:09.
      - At most MAX requests are worked on at once, and of them at most JOB_MAX job pages (more would not make pages faster: drawing
        a page is one at a time). Another one is answered at once, 503 with Retry-After, and its connection is closed: nginx then sends
        the copy it keeps of a job page, and a crawler slows down. The threads, the open files and the memory stay bounded however
        many connections come, and a search is answered while job pages are refused.
      - The queue of connections not yet taken (listen's backlog) is QUEUE instead of Python's 5, so a burst waits a moment instead of
        nginx's connect timing out ("upstream timed out while connecting", 58,468 times that morning)."""
    daemon_threads = True
    request_queue_size = QUEUE = 512
    MAX = int(os.environ.get("HRN_MAX_REQUESTS") or 128)

    def __init__(self, *a, **kw):
        self.working, self.refused, self.count_lock = 0, 0, threading.Lock()
        super().__init__(*a, **kw)

    def process_request(self, request, client_address):
        with self.count_lock:
            full = self.working >= self.MAX
            if full: self.refused += 1
            else: self.working += 1
        if not full:
            try:
                return super().process_request(request, client_address)
            except BaseException:                        # no thread could be started: the place it took is given back
                with self.count_lock: self.working -= 1
                raise
        try:
            request.settimeout(0.05)
            try: request.recv(65536)                     # nginx has sent the request already: read it, so closing sends no reset
            except (socket.timeout, OSError): pass
            request.sendall(BUSY)
        except OSError:
            pass
        self.shutdown_request(request)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self.count_lock: self.working -= 1

    def handle_error(self, request, client_address):
        """A visitor who left before the page was sent (BrokenPipe, ConnectionReset) is not an error worth a traceback in the log."""
        if isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError, socket.timeout)): return
        super().handle_error(request, client_address)


def report(server):
    """Once every 10 minutes, a line in the log when anything was refused or kept: requests refused for being too many, job pages
    sent from the copy kept (records.Pages) and drawn."""
    seen = (0, 0, 0, 0, 0, 0)
    while True:
        time.sleep(600)
        now_ = (server.refused, BUSY_N[0], STORE.pages.hits, STORE.pages.misses, *MASKED_N)
        d = [a - b for a, b in zip(now_, seen)]
        if d[0] or d[1] or d[2]:
            print(f"last 10 min: {d[0]:,} connections refused (at most {server.MAX} requests at once), {d[1]:,} answered busy (at most {JOB_MAX} job pages at once), "
                  f"job pages {d[2]:,} from the copy kept, {d[3]:,} drawn; "
                  f"{len(STORE.pages.d):,} pages kept, {STORE.pages.size / 2**20:.1f} MB; asked by programs signed as Chrome {d[4]:,}, of them answered busy {d[5]:,}", flush=True)
        seen = now_


CODE = [ROOT / f for f in ("build.py", "records.py", "serve.py", "lanes.py", "search_engine.py", "spare_search.py", "dedupe.py", "config.json", "texts.py", "outages.json") if (ROOT / f).exists()]


def watch(seen):
    """The hourly upload brings new code now and then. The page code is read once, at start, so when a file of it changes the program
    stops and systemd starts it again (Restart=always): about a second, during which nginx serves the copies it keeps."""
    while True:
        time.sleep(30)
        if [f.stat().st_mtime_ns for f in CODE] != seen:
            print("the page code changed: restarting", flush=True)
            os._exit(3)


def main():
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8790"))
    STORE.page("")                                       # opens the records once, so the first visitor does not wait for it
    print(f"{STORE.count:,} job records; site on http://{host}:{port}{P}/", flush=True)
    if os.environ.get("HRN_WATCH") == "1":
        threading.Thread(target=watch, args=([f.stat().st_mtime_ns for f in CODE],), daemon=True).start()
    server = listening_server(host, port)
    START_AT[0] = time.monotonic()
    threading.Thread(target=report, args=(server,), daemon=True).start()
    threading.Thread(target=search_engine.read_query, args=("nurse in texas",), daemon=True).start()      # the place and role names are read before the first search needs them
    server.serve_forever()


def listening_server(host, port):
    """The server on the socket systemd holds for it (hrn-site.socket, 2 Dec 2026), or on its own when started by hand.
    Before, the port was closed from the moment the old program stopped until the new one had read the records (9 to 14 seconds),
    and nginx answered 502 to every job page and search it had no copy of. With socket activation the socket stays open across a
    restart: the kernel keeps the connections in its queue and they are answered as soon as the new program starts. Owner's
    go-ahead for the server change: «да», 2 Dec 2026."""
    if os.environ.get("LISTEN_PID") == str(os.getpid()) and int(os.environ.get("LISTEN_FDS") or 0) >= 1:
        server = Server((host, port), Handler, bind_and_activate=False)
        server.socket.close()
        server.socket = socket.socket(fileno=3)          # SD_LISTEN_FDS_START: the first socket systemd passes
        server.server_address = server.socket.getsockname()
        print(f"listening on the socket from systemd, {server.server_address[0]}:{server.server_address[1]}", flush=True)
        return server
    return Server((host, port), Handler)


if __name__ == "__main__":
    main()
