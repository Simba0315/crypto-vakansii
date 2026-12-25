"""Jobs Every Hour, live: reads employers' boards around the clock on our server and puts a new job on the site within seconds of
seeing it (the owner, 15 Nov 2026: "check 20k+ companies every hour, de-duplicate and publish, ideally within a minute; later every
5 minutes").

How it fits with the hourly build:
- GitHub Actions still reads every board once an hour, builds the site and uploads it with data/jobs.db: the full record.
- Between those uploads this program re-reads the boards on its own schedule. A job it has not seen before goes into the live store
  (HRN_LIVE_DB, outside the uploaded folder) at once, and its page (serve.py), the site's search (OpenSearch) and /api/latest show it
  within seconds. A job that left its board is marked closed the same way.
- When the next upload brings a jobs.db that has the job, the live entry is dropped: the hourly record wins, and if it gave the job
  another address, the live address sends visitors there.

Schedule: every board is read at least once an hour, spread over the hour; a board that changed in the last day every 10 minutes
(on Workday and SmartRecruiters, which take many requests a board, never more than once an hour: SLOW); a board that fails waits
longer each time (up to 6 hours). Duplicates: a job that is already on the site under another source or address (dedupe.py: same
company, same role, same place) is not added twice.

Every hiring system collect.py reads is read here too (collect.fetch). A posting the site already has is not parsed again (skip_known),
and on Workday and SmartRecruiters its text is not asked for again; no more boards of one system are read at once than
collect.ATS_LIMIT allows.

    python3 live.py                 run (on the server: systemd unit server/hosting/hrn-live.service)
    python3 live.py --once 50       read 50 boards once and print what would change, writing nothing (a dry run)
"""
import concurrent.futures as cf
import collections, ctypes, datetime, gc, hashlib, json, os, sqlite3, sys, time, zlib
from pathlib import Path

# Memory (18 Nov 2026: this program held 1.9 GB of its 3 GB at 275,000 jobs, and the boards on hold wait for room). Two malloc arenas instead
# of one per thread: answers of many megabytes pass through 24 threads, and each thread's arena kept its high-water mark.
try:
    LIBC = ctypes.CDLL("libc.so.6")
    LIBC.mallopt(-8, 2)                                  # M_ARENA_MAX
except (OSError, AttributeError):
    LIBC = None                                          # not Linux with glibc: nothing to tune


def give_back():
    """Hand memory that is free inside this program back to the system."""
    gc.collect()
    if LIBC: LIBC.malloc_trim(0)

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))
import build, collect, dedupe, net, search_engine, texts     # noqa: E402
import threading                                        # noqa: E402

JOBS_DB = ROOT / "data" / "jobs.db"
LIVE_DB = Path(os.environ.get("HRN_LIVE_DB") or ROOT.parent / "live.db")
HOUR, BUSY = 3600, 600                                   # quiet boards every hour, boards that changed in the last day every 10 minutes
SLOW = collect.SLOW_ATS                                  # one request per 20 or 100 postings plus one per new posting: once an hour at most
# Workday and SmartRecruiters: the text of at most this many postings new to the site per board and read. Their lists are newest first,
# so these are the jobs just published; the backlog of a newly added board is the hourly run's to fill (collect.DETAILS), not ours.
# 15 since 17 Nov 2026 (5 before): GitHub starts the hourly run only 4 or 5 times a day, so the backlog of a newly added board was
# filled mostly from here, 5 texts an hour: a board with 1,000 jobs took a week. 15 an hour is still one request every few minutes
# to an employer's site.
# Full texts for every job page's Google markup (texts.py, 19 Nov 2026). Here every posting keeps its whole text, whenever it was
# published: the 14-day limit (collect.DESC_SINCE) is for the data file of the hourly run on GitHub, not for our server.
collect.DESC_SINCE = ""
# For a job the site has without its text, the text is read on the next read of its board: at most TEXTS_SLOW of them per read on
# Workday, SmartRecruiters and JazzHR (one request each, after the postings new to the site; 891 Workday boards lacked 103,000 texts
# on 19 Nov 2026, at most 905 on one board: a day and a half of hourly reads), at most TEXTS_LIST elsewhere (the text is in the list
# already; only the parsing costs, so a board of thousands is spread over a few reads).
# 15, not 40 as on the first day: a Workday posting's page takes two or three seconds to answer, so with 40 a board took about three
# minutes to read, Workday boards held every thread, and the other boards waited (60 to 70 boards read in five minutes instead of
# about a thousand). LIVE_CAP keeps such systems to two thirds of the threads.
TEXTS_SLOW, TEXTS_LIST = 15, 500
# A board with a backlog: more than TEXTS_BACKLOG of its open jobs without their text gets TEXTS_BIG of them a read, and at most
# BIG_AT_ONCE such boards are read at a time, so their longer reads (two minutes, not twenty seconds) hold six threads at most.
# Since 20 Nov 2026: 105 Workday boards held 31,247 of the 34,799 Workday jobs without text (Wendy's 750, Dutch Bros 688), and at 15
# a read that was a day or more of hourly reads; the other 309 boards with gaps had a few each and keep the 15.
TEXTS_BIG, TEXTS_BACKLOG, BIG_AT_ONCE = 45, 100, 6
# Employers edit their postings. A text was kept once and never looked at again: on 24 Dec 2026 seven in a hundred of the kept texts were no longer
# the employer's (Ashby 15, Greenhouse 11): "3+ years" where it now says "10+", last month's pay range under this month's pay. Where the text comes
# with the board's list, so with no request more, each posting is parsed again once in TEXTS_AGAIN days, on a day its id gives it (texts_due).
TEXTS_AGAIN = 7


def texts_due(ids, day, done=()):
    """Which of these jobs have their text read again today. day: the number of the day."""
    return {i for i in ids if (zlib.crc32(i.encode()) + day) % TEXTS_AGAIN == 0 and i not in done}


class PerRead:
    """collect.DETAILS here: how many posting pages one read of a board may ask for. Each thread reads one board at a time, so the
    number is kept per thread (timed() sets it from what skip_known() decided); collect only compares with it ("asked < DETAILS")."""

    def __init__(self, default):
        self.default, self.local = default, threading.local()

    def set(self, n):
        self.local.n = n or self.default

    def n(self):
        return getattr(self.local, "n", self.default)

    def __gt__(self, other): return self.n() > other
    def __ge__(self, other): return self.n() >= other
    def __lt__(self, other): return self.n() < other
    def __le__(self, other): return self.n() <= other
    def __eq__(self, other): return self.n() == other
    def __int__(self): return self.n()
    __index__ = __int__
    __hash__ = None


NEW_DETAILS = int(os.environ.get("HRN_LIVE_DETAILS") or 15)
collect.DETAILS = PerRead(NEW_DETAILS + TEXTS_SLOW)
# 36 threads since 19 Nov 2026 (24 before): the reading is waiting on answers, not work, and the slow systems below now keep a third
# of the threads free for the quick boards.
# 48 since 20 Nov 2026, with about 8,000 more boards on BambooHR and Paylocity: the loop no longer reads its store whole for each
# board (the company index), so more threads go to waiting on answers, not to waiting for the loop.
WORKERS = int(os.environ.get("HRN_LIVE_WORKERS") or 48)
# Boards of these systems read at once here, at most: their reads take long (a request per posting's text), and without a cap they
# can hold every thread while the quick boards of the other systems wait (the loop keeps WORKERS * 2 reads queued, WORKERS run).
LIVE_CAP = {"workday": 8, "smartrecruiters": 2, "jazzhr": 4, "breezy": 4, "bamboohr": 8, "paylocity": 8, "rippling": 4, "icims": 4,
            "phenom": 2, "oracle": 4, "taleo": 2, "wpjm": 1}
# And these systems together at most HEAVY_MAX of the reads queued, so at most that many threads: a third of the threads is always
# free for the quick boards. (20 Nov 2026: the caps above added up to 40 of 36 threads; the slow boards held every thread, and
# 1,800 Greenhouse and 1,800 Ashby boards were read seven or eight hours late instead of every hour.)
HEAVY = {"workday", "smartrecruiters", "jazzhr", "breezy", "bamboohr", "paylocity", "rippling", "icims", "usajobs", "phenom", "oracle", "taleo", "wpjm"}
HEAVY_MAX = WORKERS * 2 // 3
# Workday (21 Dec 2026). Each of its data centres counts all our requests together, whichever customer's address they go to, and refuses a
# reader that is too quick (net.WORKDAY keeps the pace each allows): the requests are what is scarce, not the threads, so no more than WD_NODE
# boards of one data centre are read at once and none while it refuses. And a board is read in two ways. Whole, every page of its list, once in
# WD_FULL (a board of WD_SMALL jobs every time, one of WD_LARGE every second day): that is where a job that left the board is seen. In between
# only its newest pages: the list is newest first, so the reading ends at the first page with nothing new on it. One request then says
# whether anything changed at all: no new posting on the first page and the same total as at the last reading means the same board.
WD_FULL, WD_SMALL, WD_LARGE, WD_NODE = 24 * HOUR, 100, 1000, 2
WD_DETAILS = 120                                                 # posting pages one read may ask for (each read already costs its list)
WD_TWICE, WD_PASSED = 2, 30 * 86400                              # a posting whose page gave no job twice (it is not in English) is not asked for again for a month
TECH = ("engineering", "data-research", "security", "product", "design")       # the owner's order (18 Dec 2026): tech employers first


class Listing:
    """One read of a Workday board, as its list pages come in (wd_post): what is new on them, and whether the reading may stop early."""

    def __init__(self, name, have, whole, total):
        self.prefix, self.have, self.whole, self.was = f"workday-{collect.slugify(name)}-", have, whole, total
        self.total, self.fresh, self.cut, self.read = None, 0, False, set()          # read: the postings whose own page came (wd_get)

    def id(self, p):
        """The id collect.fetch_feed gives this posting."""
        tail = str(p.get("externalPath") or "").rstrip("/").rsplit("/", 1)[-1]
        return self.prefix + (tail.rsplit("_", 1)[-1] if "_" in tail else collect.slugify(tail)[:40])

    def page(self, offset, d):
        """The answer as the reader gets it: unchanged, or the end of the list when nothing on this page is new."""
        posts = [p for p in d["jobPostings"] if isinstance(p, dict)]
        if offset == 0: self.total = int(d.get("total") or 0)
        fresh = sum(1 for p in posts if p.get("externalPath") and not self.have(self.id(p)))
        self.fresh += fresh
        if self.whole or fresh or offset + len(posts) >= (self.total or 0): return d
        if offset == 0 and self.was is not None and self.total != self.was and self.total <= WD_SMALL * 5:
            self.whole = True                                     # nothing new, another total: jobs left a board that is quick to read whole
            return d
        self.cut = True
        return dict(d, total=len(posts)) if offset == 0 else dict(d, jobPostings=[])

    def same(self):
        """Cut at the first page, with nothing new and the total of the last reading: the board is as it was."""
        return self.cut and not self.fresh and self.total == self.was


LISTING = threading.local()


def wd_node(src):
    """The data centre of a Workday board: wd5 for nvidia.wd5/NVIDIAExternalCareerSite."""
    return src["token"].split("/")[0].rsplit(".", 1)[-1].lower()


def wd_post(url, data, timeout=30, **k):
    d, w = net.post_json(url, data, timeout, **k), getattr(LISTING, "now", None)
    if (data or {}).get("appliedFacets"): return d      # one part of a list Workday will not give whole (collect.wd_list): not a page of the board's own list
    return w.page(data.get("offset") or 0, d) if w is not None and isinstance(d, dict) and isinstance(d.get("jobPostings"), list) else d


def wd_get(url, timeout=30):
    d, w = net.get_json(url, timeout), getattr(LISTING, "now", None)
    if w is not None and isinstance(d, dict): w.read.add(w.id({"externalPath": url}))
    return d


collect.post_json, collect.get_json = wd_post, wd_get
SCHEMA = """
CREATE TABLE IF NOT EXISTS live (id TEXT PRIMARY KEY, slug TEXT UNIQUE, company TEXT, rec TEXT, descr TEXT, seen_at REAL, closed TEXT DEFAULT '');
-- one company's rows, asked for four times a board read (skip_known, apply). Without it every one of those read the whole table:
-- 450 MB once the live rows carried full texts, 500 MB a second, and the loop handed out 60 to 250 boards in five minutes (20 Nov 2026).
CREATE INDEX IF NOT EXISTS live_company ON live (company, closed);
-- the newest open rows, for /api/latest (records.Store.latest): without it every call read the whole table (1.9 GB on 25 Nov 2026)
CREATE INDEX IF NOT EXISTS live_new ON live (closed, seen_at);
CREATE TABLE IF NOT EXISTS moved (slug TEXT PRIMARY KEY, to_slug TEXT);
CREATE TABLE IF NOT EXISTS boards (key TEXT PRIMARY KEY, next_due REAL, last_change REAL DEFAULT 0, fails INTEGER DEFAULT 0);
-- when a company's board was last read to the end here: every job that had left it closed, the others still on it. A job page shows
-- this day as "Last checked" when it is later than the hourly record's (records.Store.page; 26 Nov 2026: the pages showed the day of
-- the last full rebuild, one to eight days back for 70% of the open jobs, while this program read the boards around the clock)
CREATE TABLE IF NOT EXISTS read_ok (company TEXT PRIMARY KEY, at REAL);
-- how each of Workday's data centres answers (net.WORKDAY): requests and refusals since this program started, seconds between two requests
CREATE TABLE IF NOT EXISTS pace (node TEXT PRIMARY KEY, asked INTEGER, refused INTEGER, gap REAL, at REAL);
-- Workday postings that were asked for and gave no job (not in English): how often, and when last (Listing, WD_TWICE)
CREATE TABLE IF NOT EXISTS passed (id TEXT PRIMARY KEY, n INTEGER, at REAL);
-- jobs the hourly record holds as closed that their board lists again: the next hourly run opens them (records.live_rows, live_take.py)
CREATE TABLE IF NOT EXISTS again (id TEXT PRIMARY KEY, company TEXT, at REAL);
-- a hiring system that is offline for everyone (offline()): since when, when last looked at, and when it came back (0 while it is off)
CREATE TABLE IF NOT EXISTS down (ats TEXT PRIMARY KEY, since REAL, at REAL, back REAL DEFAULT 0);
"""


def log(*a):
    print(datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M:%S"), *a, flush=True)


DIRECT_EVERY = 120          # seconds between reads of the jobs employers posted on the site itself

# 21 Dec 2026: iCIMS had taken all its products offline on 17 Dec at 16:00 UTC (a possible security incident, its status page says). For
# four days 1,248 employers' boards failed here one by one, nobody was told, and "Apply" on some 135,000 jobs led to an address that does
# not exist. A system whose boards have no address left in the DNS is offline for every visitor, not refusing us: the pages of its jobs
# say so (build.down_note), and when it answers again its boards are read at once instead of after their six hours of waiting.
OFF_AFTER, OFF_EVERY, OFF_ASK = 2 * HOUR, 600, 5           # none of its boards read for this long; looked at this often; this many addresses
BOARD_HOST = {"icims": "{}.icims.com", "jazzhr": "{}.applytojob.com", "bamboohr": "{}.bamboohr.com", "breezy": "{}.breezy.hr", "pinpoint": "{}.pinpointhq.com",
              "teamtailor": "{}.teamtailor.com", "recruitee": "{}.recruitee.com", "workday": "{}.myworkdayjobs.com", "greenhouse": "boards-api.greenhouse.io",
              "ashby": "api.ashbyhq.com", "lever": "api.lever.co", "smartrecruiters": "api.smartrecruiters.com", "paylocity": "recruiting.paylocity.com"}


def has_address(host):
    """True when the name has an address, False when it has none, None when the name service itself did not answer (nothing is known then)."""
    import socket
    try:
        return bool(socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP))
    except socket.gaierror as ex:
        return None if ex.errno == socket.EAI_AGAIN else False
    except OSError:
        return None


def sources():
    """Every board the hourly collector reads (all sources*.json but the candidate list), each once, and one board for each company
    name: the one collect.main reads, its files taken in its order. (26 Nov 2026: four companies had two boards here, Aurelian on Ashby
    and on Gem among them. A read of one closed the other's jobs, which belong to the same company, and the next read of the other
    opened them again as new, around the clock; the hourly record reads only the first board of a name.)"""
    seen, names, out = set(), set(), []
    crypto = {s["name"] for s in json.loads((ROOT / "sources.json").read_text())} if (ROOT / "sources.json").exists() else set()
    first = ["sources.json", "sources_tech.json", *collect.ROTATING]
    files = [ROOT / f for f in first if (ROOT / f).exists()] + [f for f in sorted(ROOT.glob("sources*.json")) if f.name not in first]
    for f in files:
        if "candidates" in f.name: continue
        for s in json.loads(f.read_text()):
            k = (s.get("ats"), s.get("token"))
            if not s.get("token") or not s.get("name") or k in seen or str(s["name"]).lower() in names or s["name"] in collect.EXCLUDE or s.get("hold"): continue
            seen.add(k); names.add(str(s["name"]).lower())
            out.append(dict(s, crypto=s["name"] in crypto))
    return out


class Live:
    def __init__(self, write=True):
        self.write = write
        self.con = sqlite3.connect(LIVE_DB if write else ":memory:", isolation_level=None)
        self.con.executescript(SCHEMA)
        for col in ("full_at REAL DEFAULT 0", "total INTEGER"):   # Workday: when the board was last read whole, and Workday's own count of its jobs then
            try: self.con.execute(f"ALTER TABLE boards ADD COLUMN {col}")
            except sqlite3.OperationalError: pass                 # it is there already
        for col in ("until REAL DEFAULT 0", "pause REAL DEFAULT 0"):   # Workday: when a data centre's pause ends (seconds since 1970), the next pause (22 Dec 2026)
            try: self.con.execute(f"ALTER TABLE pace ADD COLUMN {col}")
            except sqlite3.OperationalError: pass
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.execute("PRAGMA synchronous=NORMAL")     # in WAL mode still safe from corruption; a power cut may lose the last few rows, read again
        self.stamp, self.alias, self.idx = None, None, None
        self.known, self.by_co, self.slugs = {}, {}, set()
        self.texts = texts.Keeper(texts.DB if write else ":memory:")
        self.tech = {}                                         # company: the share of its open jobs in tech (TECH)
        self.textless = set()                                  # open jobs whose text the hourly record lacks
        self.big = set()                                         # boards being read now with the larger text budget (TEXTS_BIG)
        self.again_day, self.again_done = 0, set()               # the jobs whose text was read again today (texts_due)

    def edited_texts(self):
        """texts.Keeper.take_edits in a thread of its own, with its own connection: comparing its part of the record takes a minute or two, and the boards go on being read."""
        try:
            t0, n = time.time(), texts.Keeper(texts.DB).take_edits(JOBS_DB)
            log(f"texts: {n:,} edited by their employers written over the kept ones ({time.time() - t0:.0f} s)")
        except sqlite3.Error as ex:
            log(f"texts edited: {type(ex).__name__}: {ex}")

    # --- the hourly record ---------------------------------------------------------------------------------------------------
    def reload(self):
        """Read data/jobs.db when the upload brought a new one: the ids and addresses we know, the open jobs of each company, and the
        duplicate index. Live entries the hourly record now has are dropped (its address wins)."""
        st = JOBS_DB.stat().st_mtime_ns
        if st == self.stamp: return False
        first = self.stamp is None                       # this program has just started, perhaps with newer rules (build.junk_reason below)
        # The old tables go first: built beside them, the new ones doubled what this program needed at every upload. Nothing reads them
        # meanwhile (apply runs in this same thread), and if reading the file fails the program stops and systemd starts it again.
        self.known, self.by_co, self.slugs, self.idx, self.stamp, self.textless = {}, {}, set(), None, None, set()
        give_back()
        con = sqlite3.connect(f"file:{JOBS_DB}?mode=ro", uri=True)
        known, by_co, slugs, textless = {}, {}, set(), set()
        idx = dedupe.Index(lambda loc: {c for c, _ in build.countries_of(loc)})
        still_open = set()
        # 23 Dec 2026: the day of each closing noted here, and the open jobs the hourly record read on its board on a later day (its
        # last_seen, or first seen after it): such a closing is out of date. Kept "until the record catches up", one closing of 18 Nov stayed
        # for good: the record carried the job open from 29 Nov on, its page in the sitemaps, and the page said "closed Nov 18" under "Posted
        # Nov 29" (breakfast-cook-hy-vee-4), and every hourly run was handed that closing again (live_take.py).
        shut_day, later = dict(self.con.execute("SELECT id, closed FROM live WHERE closed != ''").fetchall()), set()
        fields = ", ".join(f"CASE WHEN active THEN {f} END" for f in dedupe.JOB_FIELDS)
        rows = (f"SELECT id, slug, company, active, CASE WHEN active THEN {texts.BYTES}(descr) = 0 END, cat, {fields},"
                f" CASE WHEN active THEN max(coalesce(json_extract(rec, '$.last_seen'), ''), first_seen) END FROM jobs")
        if texts.has_brief(con): rows = "SELECT id, slug, company, active, bare, cat, title, location, remote, url, seen FROM brief"
        n_of, tech_of = collections.Counter(), collections.Counter()
        for jid, slug, company, active, bare, cat, title, location, remote, url, seen_day in con.execute(rows):
            known[jid] = slug
            slugs.add(slug)
            if active:
                still_open.add(jid)
                by_co.setdefault(company, set()).add(jid)
                n_of[company] += 1
                if cat in TECH: tech_of[company] += 1
                idx.add(slug, company, title or "", location or "", bool(remote), url or "", {"id": jid})
                if bare: textless.add(jid)
                if jid in shut_day and str(seen_day or "") > shut_day[jid]: later.add(jid)
        self.tech = {c: t / n_of[c] for c, t in tech_of.items()}
        con.close()
        self.known, self.by_co, self.slugs, self.idx, self.stamp, self.textless = known, by_co, slugs, idx, st, textless
        dropped, junk, today = 0, 0, datetime.date.today().isoformat()
        for jid, slug, closed in self.con.execute("SELECT id, slug, closed FROM live").fetchall():
            if jid in known and closed and jid in still_open and jid not in later:
                continue                                         # we saw it close; the hourly record has not yet: keep it closed
            if jid in known:
                if known[jid] != slug: self.con.execute("INSERT OR REPLACE INTO moved VALUES (?, ?)", (slug, known[jid]))
                self.con.execute("DELETE FROM live WHERE id = ?", (jid,))
                dropped += 1
            else:
                try: r = json.loads(self.con.execute("SELECT rec FROM live WHERE id = ?", (jid,)).fetchone()[0])
                except (TypeError, ValueError): r = None
                if not isinstance(r, dict) or r.get("closed_only") or not r.get("title"):
                    # A closing noted here for a job the hourly record no longer has at all (its company was renamed, which changes its
                    # id, or the record dropped it): there is no page left to mark closed. Kept, such a row ("closed_only", no title)
                    # stopped this program at every start: from the upload of 25 Nov 2026 21:02 UTC on, 176 restarts in a row with
                    # "KeyError: 'title'" here, and no board was read live for over six hours.
                    self.con.execute("DELETE FROM live WHERE id = ?", (jid,))
                    dropped += 1
                    continue
                if first and build.junk_reason(r):
                    # Not a job (a test posting, a person's name as the title). The hourly record leaves these out (build.sift), so an entry taken here before the
                    # rule existed was never replaced by the record's and stayed open for good: "(TEST JOB) DO NOT USE" (posted in March), "Beth" and "TiffanyKnaul"
                    # at $650K - $900K were still at the head of the search by pay on 21 Dec 2026. Asked once a start (58,000 entries, some seconds): a new rule
                    # comes with a restart, and apply() asks the same of every job it takes after that.
                    self.con.execute("DELETE FROM live WHERE id = ?", (jid,))
                    if not closed: self.search_put({"slug": slug}, "", today)
                    junk += 1
                    continue
                self.slugs.add(slug)
                idx.add(slug, r.get("company") or "", r["title"], r.get("location") or "", bool(r.get("remote")), r.get("url") or "", {"id": jid})
        idx.done()
        if self.write:                                          # the new record has these open again, or they are gone from it
            self.con.executemany("DELETE FROM again WHERE id = ?", [(i,) for (i,) in self.con.execute("SELECT id FROM again").fetchall() if i in still_open or i not in known])
        if self.write:
            try:
                copied = self.texts.take_from(JOBS_DB)
                if self.texts.pruned_on() != today:
                    gone = self.texts.prune(still_open | {i for (i,) in self.con.execute("SELECT id FROM live WHERE closed = ''")})
                    if gone: log(f"texts: {gone:,} of jobs closed for {texts.KEEP_CLOSED} days dropped")
                log(f"texts: {copied:,} copied from the hourly record, {self.texts.count():,} kept; {len(textless):,} open jobs lack theirs in the record")
            except sqlite3.Error as ex:
                log(f"texts: {type(ex).__name__}: {ex}")
        del still_open
        give_back()
        log(f"hourly record: {len(known):,} jobs, {idx.size:,} open; {dropped} live entries now in it" + (f", {junk} that are not jobs taken out" if junk else "")
            + (f", {len(later):,} closings older than the record's last reading of the job dropped" if later else ""))
        return True

    def resync_search(self):
        """After the hourly index load moves the search alias to a new index, put the live jobs into it again."""
        if not search_engine.URL or not self.write: return
        try:
            target = next(iter(search_engine.call("GET", f"/_alias/{search_engine.ALIAS}", timeout=5)))
        except Exception:
            return
        if target == self.alias: return
        self.alias = target
        # In batches (OpenSearch's _bulk), not one request a job: one by one, 58,000 live jobs took five minutes after every upload, and
        # this loop read no boards meanwhile (19 Nov 2026).
        batch, failed, n, again = [], 0, 0, []
        def put(body):
            r = search_engine.call("POST", f"/{target}/_bulk", body, timeout=120, ndjson=True)
            return sum(1 for it in r.get("items", []) for v in it.values() if v.get("error") and v.get("status") != 404)
        def flush():
            nonlocal failed
            if not batch: return
            try: bad = put("".join(batch))
            except Exception as ex:
                bad = len(batch); log(f"search: a batch of {bad} not put back ({type(ex).__name__}: {ex})")
            if bad and len(again) < 20: again.append(("".join(batch), len(batch)))       # the whole batch once more: putting a job in twice changes nothing
            else: failed += bad
            batch.clear()
        for slug, rec, descr, closed in self.con.execute("SELECT slug, rec, descr, closed FROM live"):    # row by row: the texts are 450 MB
            n += 1
            if closed: batch.append(json.dumps({"delete": {"_id": slug}}) + "\n")
            else: batch.append(json.dumps({"index": {"_id": slug}}) + "\n" + json.dumps(search_engine.doc(json.loads(rec), descr, build.PLACE_CODE, build.TODAY), ensure_ascii=False) + "\n")
            if len(batch) >= 500: flush()
        flush()
        for i, (body, size) in enumerate(again):                 # a second try (25 Dec 2026): without it the closed jobs of a lost batch stood in the search until the next upload
            if not i: time.sleep(5)
            try: failed += put(body)
            except Exception as ex: log(f"search: a batch of {size} lost twice ({type(ex).__name__}: {ex})"); failed += size
        if n: log(f"search index {target}: {n} live jobs put back" + (f", {failed} failed" if failed else ""))

    def search_put(self, rec, descr, closed=""):
        if not search_engine.URL or not self.write: return
        try:
            if closed: search_engine.call("DELETE", f"/{search_engine.ALIAS}/_doc/{rec['slug']}", timeout=5)
            else: search_engine.call("PUT", f"/{search_engine.ALIAS}/_doc/{rec['slug']}", search_engine.doc(rec, descr, build.PLACE_CODE, build.TODAY), timeout=5)   # the place codes: flags and "remote open to my country"
        except Exception as ex:
            if closed and " 404" in str(ex): return                 # already gone from the index (a new index was loaded): nothing to remove
            log(f"search: {rec['slug']}: {type(ex).__name__}: {ex}")

    # --- one board -----------------------------------------------------------------------------------------------------------
    def skip_known(self, src):
        """For collect.fetch (its "reuse"): a posting the site already has, in the hourly record or open in the live store, needs no
        parsing and, on Workday and SmartRecruiters, no request for its text. apply() only needs its id. Made in the main thread,
        because the live store's connection belongs to it.

        The exception is a job whose full text neither the record nor texts.db has (texts.py): a few of those each read (TEXTS_SLOW,
        TEXTS_LIST) are read in full, and apply() keeps their text. Workday's reader asks twice before it reads a posting's page
        (details_from), so such a job gets "nothing kept" twice; a third question means its page was not read this time, and the
        stand-in keeps the job open (a job missing from what a read returns is closed)."""
        known, name = self.known, src["name"]
        if src.get("was") and src["was"] != name: self.rename(src["was"], name)
        live_ids = {jid for (jid,) in self.con.execute("SELECT id FROM live WHERE company = ? AND closed = ''", (name,))}
        need = (self.open_ids(src) & self.textless) | {jid for (jid,) in self.con.execute(
            f"SELECT id FROM live WHERE company = ? AND closed = '' AND {texts.BYTES}(descr) = 0", (name,))}
        if need: need -= self.texts.have(name)
        again = set()
        if src.get("ats") not in SLOW:
            if (day := int(time.time() // 86400)) != self.again_day: self.again_day, self.again_done = day, set()
            again = texts_due(self.open_ids(src), day, self.again_done)
            need = need | again
        w, order = None, []                                       # order: the postings new to the site, as the list has them
        if src.get("ats") == "workday":
            key, now, pre = f"workday:{src['token']}", time.time(), f"workday-{collect.slugify(name)}-"
            full_at, total = self.con.execute("SELECT full_at, total FROM boards WHERE key = ?", (key,)).fetchone() or (0, None)
            passed = {i for (i,) in self.con.execute("SELECT id FROM passed WHERE id > ? AND id < ? AND n >= ? AND at > ?", (pre, pre + "~", WD_TWICE, now - WD_PASSED))}
            whole = total is None or total <= WD_SMALL or now - (full_at or 0) >= WD_FULL * (2 if total >= WD_LARGE else 1)
            w = Listing(name, lambda i: i in known or i in live_ids or i in passed, whole, total)
        budget, asked = TEXTS_SLOW if src.get("ats") in SLOW else TEXTS_LIST, {}
        big = src.get("ats") in SLOW and len(need) > TEXTS_BACKLOG and len(self.big) < BIG_AT_ONCE
        if big: budget = TEXTS_BIG; self.big.add(name)

        done, redo = self.again_done, set()

        def reuse(jid, h=None):
            if jid in need:
                n = asked.get(jid, 0)
                if n < 2 and (n or len(asked) < budget):
                    asked[jid] = n + 1
                    if jid in again: done.add(jid); redo.add(jid)
                    return None
            if jid in known or jid in live_ids: return {"id": jid, "title": "-", "url": "-"}
            if w is not None:
                if jid in passed: return {"id": jid, "title": "", "url": ""}      # apply() leaves it out
                if h is not None: order.append(jid)
            return None
        reuse.details = (WD_DETAILS if w is not None else NEW_DETAILS) + (TEXTS_BIG if big else TEXTS_SLOW) if big or w is not None else None      # read by timed(), in the thread that reads the board
        reuse.listing, reuse.order, reuse.redo = w, order, redo
        return reuse

    def open_ids(self, src):
        """The company's open jobs in the hourly record, also under the name it had before it was renamed (src["was"]): the record
        takes the new name only at its next collecting run. The build writes some names another way than the sources file does
        (build.CO_RENAME: "Goteleport" is Teleport there, 22 Dec 2026), and one such name can gather several boards, so under it only
        the jobs of this board count, by the start of their ids: another board's jobs are not on this one and would be closed."""
        ids = self.by_co.get(src["name"], set())
        if src.get("was") in self.by_co: ids = ids | self.by_co[src["was"]]
        shown = build.CO_RENAME.get(src["name"])
        if shown and shown != src["name"] and self.by_co.get(shown):
            pre = f"{src.get('ats')}-{collect.slugify(src['name'])}-"
            ids = ids | {i for i in self.by_co[shown] if i.startswith(pre)}
        return ids

    def rename(self, old, new):
        """A company renamed in its sources file ("was": the old name; 20 Nov 2026, names given in capitals): its live rows and kept
        texts take the new name, so they are found under it. The jobs keep their ids and addresses (both are in lower case)."""
        n = self.con.execute("UPDATE live SET company = ?, rec = json_set(rec, '$.company', ?) WHERE company = ?", (new, new, old)).rowcount
        self.texts.con.execute("UPDATE texts SET company = ? WHERE company = ?", (new, old))
        if n: log(f"{old}: renamed {new}, {n} live jobs")

    def slug_for(self, j):
        base = f"{collect.slugify(j['title'])}-{collect.slugify(j['company'])}"
        slug, i = base, 2
        while slug in self.slugs:
            slug, i = f"{base}-{i}", i + 1
        self.slugs.add(slug)
        return slug

    def apply(self, src, jobs, part=False):
        """What one read of a board changes: new jobs in, gone jobs closed. Returns (new, closed, duplicates skipped). part: only the newest
        pages of the board were read (Listing), so a job that is not among them may well be on it: nothing is closed."""
        name, now = src["name"], time.time()
        today = datetime.date.today().isoformat()
        live_ids = {jid for (jid,) in self.con.execute("SELECT id FROM live WHERE company = ? AND closed = ''", (name,))}
        shut = {jid for (jid,) in self.con.execute("SELECT id FROM live WHERE company = ? AND closed != ''", (name,))}     # closed on an earlier read
        seen, new, dup, back, keep, again = set(), 0, 0, [], [], []        # keep: texts to store, in one transaction at the end
        listed = self.open_ids(src)                              # open in the hourly record
        box = build.sandbox(j.get("title") for j in jobs)       # a hiring system's sandbox (build.sift leaves out all its postings, 27 Nov 2026)
        for j in jobs:
            j.pop("_crypto", None)
            if not j.get("title") or not j.get("url"): continue
            seen.add(j["id"])
            if j["id"] in shut and j["id"] in self.known:
                back.append(j["id"]); continue          # we closed it and the board lists it again
            if j["id"] in self.known or j["id"] in live_ids:
                if j["id"] not in listed and j["id"] not in live_ids: again.append((j["id"], name, now))
                if j.get("desc"): keep.append((j["id"], name, j["desc"]))      # a text skip_known asked for
                continue
            # not a job, or not an employer's name (build.sift, teardown 26 Nov 2026): the hourly record leaves these out, so they would
            # otherwise come back here as "new" on every read; a placeholder board known to be an employer's takes the employer's name
            if box or build.junk_reason(j): continue
            j["company"] = build.CO_RENAME.get(j["company"], j["company"])
            build.set_place(j)                   # "Vero Beach" is "Vero Beach, FL" (whereis.py), as in the build's records
            build.mend_practice_tags(j)          # a surgeon's "hip, knee" is not GPU programming, as in the build's records (22 Dec 2026)
            build.mend_hire_tags(j)              # "apply through the Workday system" makes no nurse a Workday user (22 Dec 2026)
            # remote or not as in the build's records (build.main): a title that says hybrid or on site wins over the board's "Remote", then
            # a text that asks for days in the office. Without it, "Board Certified Behavior Analyst (In-home/Hybrid)" read here stood on
            # /remote/ and in remote searches until the next build mended it (23 Dec 2026).
            if j.get("remote") and build.title_says_hybrid(j["title"]): j.update(remote=False, hybrid=True, anywhere=False)
            elif j.get("remote") and build.title_says_onsite(j["title"]): j.update(remote=False, anywhere=False)
            elif j.get("remote") and j.get("desc") and collect.says_hybrid(build.TAG_RX.sub(" ", j["desc"])): j.update(remote=False, hybrid=True)
            if build.COPY_OF.match(j["title"]): j["title"] = build.COPY_OF.sub("", j["title"]).strip() or j["title"]
            typed = j["title"]                   # the page's address is made from the title as typed, here and in the collector
            j["title"] = build.titles.show_title(typed, j["company"])       # no shouting, no internal numbers, as in the build's records (25 Dec 2026)
            ats = j["id"].split("-", 1)[0]
            if any(m.get("id") != j["id"] and (m.get("id", "").split("-", 1)[0] != ats or m["why"] == "the same link to apply")
                   for m in self.idx.find(j["company"], j["title"], j["location"], j["remote"], j["url"], limit=3)):
                dup += 1; continue          # the same job from another source (or the same link): two postings on one board are two jobs
            desc = j.pop("desc", "") or ""
            if desc: keep.append((j["id"], name, desc))       # kept beyond the live entry, which the next record replaces
            j["cat"] = build.job_field(j["title"], j.get("cat"), j.get("company") or "")   # the field as the build mends it (build.FIELD_FIX: "Patient Care Technician" is Healthcare)
            build.mend_level(j)                  # an apprentice is no intern, "Associate Counsel" no junior: the build's own rule (23 Dec 2026)
            said = dict(j, desc=desc)
            build.read_pay(said)                 # no "$90K - $1,100K" in a live entry either (25 Nov 2026), and no pesos read as dollars (21 Dec 2026)
            j.update(salary=said["salary"], usd=said["usd"], usd_h=said["usd_h"])
            j.update(slug=self.slug_for(dict(j, title=typed)), crypto=bool(src.get("crypto")), first_seen=today, first_seen_at=collect.utc_now(), checked_at=collect.utc_now(), last_seen=today,
                     active=True, pinned=False, featured=False, entry=j["level"] in ("Junior", "Intern"), pool=bool(build.POOL_RX.search(j["title"])),
                     places=build.places_of(j["location"]) if j["location"] else [], live=True)
            j["t"], j["ts"] = build.exact(j), build.stamp(j)
            if self.write:
                self.con.execute("INSERT OR REPLACE INTO live VALUES (?,?,?,?,?,?, '')",
                                 (j["id"], j["slug"], name, json.dumps(j, ensure_ascii=False), desc, now))
            self.idx.add(j["slug"], name, j["title"], j["location"], j["remote"], j["url"], {"id": j["id"]})
            self.search_put(j, desc)
            new += 1
        if keep and self.write: self.texts.put_many(keep)
        if back: self.reopen(name, back)
        if again and self.write: self.con.executemany("INSERT OR IGNORE INTO again VALUES (?, ?, ?)", again)
        closed = 0
        # without the ones already closed here: after every new hourly record they are "open" in it again until it catches up, and
        # closing them a second time only repeats the work (one board was "closed" 1,548 jobs at a time, three times, on 17 Nov 2026)
        was_open = (self.open_ids(src) | live_ids) - shut
        if part: pass
        elif jobs or len(was_open) < 20:                            # a board that suddenly shows nothing waits for the hourly collector
            for jid in was_open - seen:
                slug = self.known.get(jid) or (self.con.execute("SELECT slug FROM live WHERE id = ?", (jid,)).fetchone() or [None])[0]
                if not slug: continue
                if self.write:
                    if self.con.execute("UPDATE live SET closed = ? WHERE id = ?", (today, jid)).rowcount == 0:
                        self.con.execute("INSERT OR REPLACE INTO live VALUES (?,?,?,?,?,?,?)",
                                         (jid, slug, name, json.dumps({"slug": slug, "id": jid, "company": name, "closed_only": True}), "", now, today))
                self.search_put({"slug": slug}, "", today)
                for nm in (name, src.get("was"), build.CO_RENAME.get(name)): self.by_co.get(nm, set()).discard(jid)
                closed += 1
            if self.write: self.con.execute("INSERT OR REPLACE INTO read_ok VALUES (?, ?)", (name, now))
        return new, closed, dup

    def reopen(self, name, ids):
        """Jobs closed here on an earlier read that the board lists again: it had dropped them for one reading, or put them back.
        While the hourly record still has such a job open, its entry there is used again and the search gets the job back.
        (Before 17 Nov 2026 it stayed closed for good: 61 jobs closed on 15 and 16 Nov were still open in the record of the 17th.)"""
        if not self.write or not JOBS_DB.exists(): return
        rec, n = sqlite3.connect(f"file:{JOBS_DB}?mode=ro", uri=True), 0
        for i in range(0, len(ids), 400):
            part = ids[i:i + 400]
            for jid, r_, descr in rec.execute(f"SELECT id, rec, descr FROM jobs WHERE active AND id IN ({','.join('?' * len(part))})", part).fetchall():
                self.con.execute("DELETE FROM live WHERE id = ?", (jid,))
                self.by_co.setdefault(name, set()).add(jid)
                self.search_put(json.loads(r_), descr or "")
                n += 1
        rec.close()
        if n: log(f"{name}: {n} listed again, reopened")

    # --- the loop ------------------------------------------------------------------------------------------------------------
    # --- jobs posted on the site itself --------------------------------------------------------------------------------------------
    def direct(self, indexed):
        """Jobs employers posted in their account (our own API, /api/public/export.json), by company. A job a person has just approved
        is on the site within minutes instead of waiting for the next hourly build. None: no API, or it did not answer (nothing changes)."""
        api = (os.environ.get("HRN_API_URL") or json.loads((ROOT / "config.json").read_text()).get("api_url", "")).rstrip("/")
        if not api: return None
        exp = collect.get_json(api + "/api/public/export.json", 20)
        if not isinstance(exp, dict) or not isinstance(exp.get("jobs"), list): return None
        by = {}
        for d in exp["jobs"]:
            if not isinstance(d, dict): continue
            company = str(d.get("company", "")).strip()
            if not company or company.lower() in indexed: continue      # as in collect.direct_and_paid: a posting may not pass itself off as an indexed company
            if collect.not_words(d.get("text")): continue               # as there: a text that is mostly not words is held back (25 Nov 2026)
            j = collect.norm(company, "direct", d.get("id", ""), d.get("title"), d.get("url"), d.get("location"), bool(d.get("remote")), "", d.get("posted"),
                             str(d.get("text") or ""), str(d.get("salary") or ""), str(d.get("etype") or ""), hybrid=bool(d.get("hybrid")))
            if not j["title"] or not str(j["url"]).startswith("https://"): continue
            j["direct"], j["desc"] = True, collect.direct_desc(d.get("text"))
            by.setdefault(company, []).append(j)
        return by

    def due(self, srcs):
        now = time.time()
        rows = {k: (nd, lc, f) for k, nd, lc, f in self.con.execute("SELECT key, next_due, last_change, fails FROM boards")}
        out = []
        for s in srcs:
            k = f"{s['ats']}:{s['token']}"
            if k not in rows:                                       # a board seen for the first time: a place in the coming hour
                nd = now + int(hashlib.md5(k.encode()).hexdigest(), 16) % HOUR
                self.con.execute("INSERT OR IGNORE INTO boards (key, next_due) VALUES (?, ?)", (k, nd))
                rows[k] = (nd, 0, 0)
            if rows[k][0] <= now: out.append((rows[k][0], s))
        self.late = sum(1 for nd, _ in out if nd < now - HOUR)
        # the longest overdue first: in the order of the sources file, the boards at its end waited whenever the threads were short
        out.sort(key=lambda x: x[0])
        # and in Workday's places in that order the employers the site has no job of first, then tech employers, by their share of tech jobs
        shown = lambda s: s["name"] if s["name"] in self.by_co else build.CO_RENAME.get(s["name"], s["name"])      # as the record writes it
        first = lambda s: self.tech.get(shown(s), 0) if self.by_co.get(shown(s)) else 1
        wd = iter(sorted((x for x in out if x[1]["ats"] == "workday"), key=lambda x: x[0] - 2 * 86400 * first(x[1])))
        return [next(wd)[1] if s["ats"] == "workday" else s for _, s in out]

    def done(self, src, ok, changed):
        k, now = f"{src['ats']}:{src['token']}", time.time()
        row = self.con.execute("SELECT last_change, fails FROM boards WHERE key = ?", (k,)).fetchone() or (0, 0)
        last_change = now if changed else row[0]
        fails = 0 if ok else row[1] + 1
        wait = min(HOUR * 2 ** fails, 6 * HOUR) if not ok else (BUSY if now - last_change < 86400 and src["ats"] not in SLOW else HOUR)
        # Where every board of a system is on one service (JazzHR, Breezy, BambooHR, Paylocity: one request every collect.ATS_GAP
        # seconds in all), its boards are read no more often than lets their lists take half of those requests; the other half is
        # for the texts of new postings. (20 Nov 2026: 8,000 Paylocity boards read hourly would have taken nine requests in ten.)
        if ok and src["ats"] != "workday":
            wait = max(wait, getattr(self, "per_system", {}).get(src["ats"], 0) * collect.ATS_GAP.get(src["ats"], 0) * 2)
        self.con.execute("UPDATE boards SET next_due = ?, last_change = ?, fails = ? WHERE key = ?", (now + wait, last_change, fails, k))

    def pace(self, start=False):
        """Keeps the pace each Workday data centre allows (table pace: serve.py shows it, and a restart goes on from there): the gap and, since
        22 Dec 2026, the pause a refusal began and the length of the next one. Before, a restart (every upload that changes collect.py, net.py or
        build.py) asked a refusing data centre again at once, after a pause of 2 minutes instead of the 30 it had reached."""
        if not self.write: return
        if start:
            for node, gap, until, pause in self.con.execute("SELECT node, gap, until, pause FROM pace WHERE at > ?", (time.time() - 2 * 86400,)):
                p = net.WORKDAY.of(node); p.gap = min(p.most, max(p.least, gap))
                if pause: p.pause = min(p.longest, max(p.first, pause))
                if until and until > time.time(): p.until = p.clock() + min(until - time.time(), p.longest)
            return
        now, rows = time.time(), []
        for node, asked, refused, gap in net.WORKDAY.state():
            p = net.WORKDAY.by.get(node)
            left = max(0.0, p.until - p.clock()) if p is not None else 0.0
            rows.append((node, asked, refused, gap, now, now + left if left else 0.0, p.pause if p is not None else 0.0))
        self.con.executemany("INSERT OR REPLACE INTO pace (node, asked, refused, gap, at, until, pause) VALUES (?, ?, ?, ?, ?, ?, ?)", rows)

    def workday_read(self, src, reuse, jobs):
        """After a read of a Workday board: what is kept about it for the next one. Returns whether only its newest pages were read."""
        w, now = reuse.listing, time.time()
        # a reading of only the newest pages of a list Workday stops at 2,000 is not a whole one, even when it goes to the end (collect.OVERFLOW,
        # 22 Dec 2026): it would put off the reading in parts by two days, again and again
        full = not w.cut and (w.whole or src["name"] not in collect.OVERFLOW)
        self.con.execute("UPDATE boards SET total = ?" + (", full_at = ?" if full else "") + " WHERE key = ?",
                         (w.total if w.same() or not w.cut else w.was, *((now,) if full else ()), f"workday:{src['token']}"))
        if w.same(): self.con.execute("INSERT OR REPLACE INTO read_ok VALUES (?, ?)", (src["name"], now))
        got = {j["id"] for j in jobs}
        gave_none = [(i, now) for i in reuse.order if i in w.read and i not in got]         # its page came and holds no job for us; a page that did not come says nothing
        if gave_none: self.con.executemany("INSERT INTO passed VALUES (?, 1, ?) ON CONFLICT (id) DO UPDATE SET n = n + 1, at = excluded.at", gave_none)
        return w.cut

    def offline(self, srcs, look=has_address, now=None):
        """Which hiring systems are offline for everyone: no board of the system read for OFF_AFTER, and none of OFF_ASK of their
        addresses exists. One address that exists ends it: the system is back, and its boards are due within the next half hour."""
        now, by = now or time.time(), {}
        for s in srcs:
            if s["ats"] in BOARD_HOST: by.setdefault(s["ats"], []).append(s)
        read = {c: at for c, at in self.con.execute("SELECT company, at FROM read_ok")}
        was = {a: (since, back) for a, since, back in self.con.execute("SELECT ats, since, back FROM down")}
        for ats, xs in by.items():
            last = max((read.get(s["name"]) or 0 for s in xs), default=0)
            gone = ats in was and not was[ats][1]
            if not gone and (len(xs) < 20 or not last or now - last < OFF_AFTER): continue
            step = max(1, len(xs) // OFF_ASK)
            said = [look(BOARD_HOST[ats].format(str(s["token"]).split("/")[0])) for s in xs[::step][:OFF_ASK]]
            if any(said):
                if gone:
                    self.con.execute("UPDATE down SET back = ?, at = ? WHERE ats = ?", (now, now, ats))
                    self.con.execute("UPDATE boards SET fails = 0, next_due = ? + abs(random() % 1800) WHERE key LIKE ?", (now, ats + ":%"))
                    log(f"{ats}: back online, its {len(xs):,} boards are read again within the half hour")
            elif None not in said:
                if not gone: log(f"{ats}: offline for everyone: its {len(xs):,} boards have no address, none read for {(now - last) / 3600:.0f} hours")
                self.con.execute("INSERT OR REPLACE INTO down VALUES (?, ?, ?, 0)", (ats, was[ats][0] if gone else last, now))

    def run(self):
        srcs, srcs_at = sources(), time.time()
        self.per_system = collections.Counter(s["ats"] for s in srcs)
        log(f"live: {len(srcs):,} boards, {WORKERS} at a time; store {LIVE_DB}")
        tally, tally_at = [0, 0, 0, 0, 0], time.time()          # boards read, failed, new jobs, closed, duplicates skipped
        took = {}                                               # system: [reads, seconds], for the five-minute line
        direct_at, direct_seen = 0, set()                       # jobs posted on the site itself: read every DIRECT_EVERY seconds
        try: self.pace(start=True)
        except Exception as err: log(f"Workday's pace: starts anew ({type(err).__name__}: {err})")
        off_at = 0                                              # hiring systems that are offline for everyone: looked at every OFF_EVERY seconds
        with cf.ThreadPoolExecutor(WORKERS) as ex:
            running, reading = {}, {}                           # reading: {company: skip_known's answers} for the Workday boards being read
            while True:
                if time.time() - tally_at >= 300:
                    log(f"last 5 min: {tally[0]} boards read, {tally[1]} did not answer, +{tally[2]} new, {tally[3]} closed, {tally[4]} duplicates skipped;"
                        f" {getattr(self, 'late', 0):,} boards more than an hour late; thread time: {thread_time(took)}")
                    tally, tally_at, took = [0, 0, 0, 0, 0], time.time(), {}
                    try: self.pace()
                    except Exception as err: log(f"Workday's pace: not kept ({type(err).__name__}: {err})")
                    give_back()
                if self.reload():
                    srcs = sources()
                    if not any(t.name == "edited texts" for t in threading.enumerate()): threading.Thread(target=self.edited_texts, name="edited texts", daemon=True).start()
                if time.time() - srcs_at > 600: srcs, srcs_at = sources(), time.time()
                self.per_system = collections.Counter(s["ats"] for s in srcs)
                self.resync_search()
                if time.time() - off_at >= OFF_EVERY:
                    off_at = time.time()
                    try: self.offline(srcs)
                    except Exception as err: log(f"offline systems: not looked at ({type(err).__name__}: {err})")
                if time.time() - direct_at >= DIRECT_EVERY:
                    direct_at = time.time()
                    try: posted = self.direct({s["name"].lower() for s in srcs})
                    except Exception as err: posted = None; log(f"posted jobs: not read ({type(err).__name__})")
                    if posted is not None:
                        for company in sorted(set(posted) | direct_seen):
                            new, closed, dup = self.apply({"name": company, "crypto": False}, posted.get(company, []))
                            tally = [tally[0], tally[1], tally[2] + new, tally[3] + closed, tally[4] + dup]
                            if new or closed: log(f"{company} (posted here): +{new} new, {closed} closed")
                        direct_seen = set(posted)
                busy = {f"{s['ats']}:{s['token']}" for s in running.values()}
                per_ats = {}
                for s in running.values(): per_ats[s["ats"]] = per_ats.get(s["ats"], 0) + 1
                heavy = sum(n for a, n in per_ats.items() if a in HEAVY)
                nodes = collections.Counter(wd_node(s) for s in running.values() if s["ats"] == "workday")
                for s in self.due(srcs):
                    if len(running) >= WORKERS * 2: break
                    if f"{s['ats']}:{s['token']}" in busy: continue
                    # no more boards of one system than it allows at once: the others would only hold workers while they wait
                    if per_ats.get(s["ats"], 0) >= min(collect.ATS_LIMIT.get(s["ats"], WORKERS * 2), LIVE_CAP.get(s["ats"], WORKERS * 2)): continue
                    if s["ats"] == "workday" and (nodes[wd_node(s)] >= WD_NODE or net.WORKDAY.paused(wd_node(s))): continue
                    if s["ats"] in HEAVY:
                        if heavy >= HEAVY_MAX: continue
                        heavy += 1
                    if s["ats"] == "workday": nodes[wd_node(s)] += 1
                    per_ats[s["ats"]] = per_ats.get(s["ats"], 0) + 1
                    reuse = self.skip_known(s)
                    running[ex.submit(timed, s, reuse)] = s
                    if getattr(reuse, "listing", None) is not None: reading[s["name"]] = reuse
                if not running:
                    time.sleep(2); continue
                finished, _ = cf.wait(running, timeout=5, return_when=cf.FIRST_COMPLETED)
                for fut in finished:
                    s = running.pop(fut)
                    self.big.discard(s["name"]); wd = reading.pop(s["name"], None)
                    (_, jobs), secs = fut.result()
                    t = took.setdefault(s["ats"], [0, 0.0]); t[0] += 1; t[1] += secs
                    if jobs is None:
                        self.done(s, False, False); tally[1] += 1; continue
                    part = s["name"] in collect.OVERFLOW          # the list was longer than the reading covered (collect.wd_list, 22 Dec 2026): nothing closed
                    if wd:
                        try: part = self.workday_read(s, wd, jobs) or part
                        except Exception as err:                    # what is kept for the next read is never a reason to stop the program
                            part = True; log(f"{s['name']}: the reading was not noted ({type(err).__name__}: {err})")
                    new, closed, dup = self.apply(s, jobs, part=part)
                    tally = [tally[0] + 1, tally[1], tally[2] + new, tally[3] + closed, tally[4] + dup]
                    self.done(s, True, bool(new or closed))
                    if new or closed: log(f"{s['name']}: +{new} new, {closed} closed" + (f", {dup} duplicates skipped" if dup else ""))


def timed(src, reuse):
    """collect.fetch, and how many seconds it held its thread."""
    t = time.time()
    if isinstance(collect.DETAILS, PerRead): collect.DETAILS.set(getattr(reuse, "details", None))
    LISTING.now = getattr(reuse, "listing", None)
    try: got = collect.fetch(src, reuse)
    finally: LISTING.now = None
    return still_listed(got, getattr(reuse, "redo", ())), time.time() - t


def still_listed(got, redo):
    """What a read of a board returned, with a stand-in for each posting whose text was read again (texts_due) and that the reader did not make a record of
    this time: it was asked for because the board lists it, and a job missing from what a read returns is closed."""
    name, jobs = got
    if jobs is not None and redo and (gone := set(redo) - {j["id"] for j in jobs}): jobs = jobs + [{"id": i, "title": "-", "url": "-"} for i in gone]
    return name, jobs


def thread_time(took):
    """The systems that held the threads longest in the last five minutes: "workday 61% (80 reads, 41 s each), ..."."""
    total = sum(sec for _, sec in took.values()) or 1
    top = sorted(took.items(), key=lambda x: -x[1][1])[:5]
    return ", ".join(f"{a} {round(100 * sec / total)}% ({n} reads, {sec / n:.0f} s each)" for a, (n, sec) in top) or "none"


def once(n):
    """A dry run: read n boards and say what would change."""
    lv = Live(write=False)
    lv.reload()
    srcs = sources()[:n]
    t0, tot = time.time(), [0, 0, 0]
    with cf.ThreadPoolExecutor(WORKERS) as ex:
        for s, (_, jobs) in zip(srcs, ex.map(collect.fetch, srcs, [lv.skip_known(s) for s in srcs])):
            if jobs is None: print(f"  {s['name']}: did not answer"); continue
            got = lv.apply(s, jobs)
            tot = [a + b for a, b in zip(tot, got)]
            if any(got): print(f"  {s['name']}: +{got[0]} new, {got[1]} closed, {got[2]} duplicates skipped")
    print(f"{len(srcs)} boards in {time.time() - t0:.0f} s: {tot[0]} new, {tot[1]} closed, {tot[2]} duplicates skipped")


CODE = [ROOT / f for f in ("live.py", "collect.py", "net.py", "build.py", "whereis.py", "places_known.json", "dedupe.py", "search_engine.py", "texts.py")]


def watch(seen):
    """New code arrives with the hourly upload: stop, and systemd starts the program again with it."""
    while True:
        time.sleep(30)
        if [f.stat().st_mtime_ns for f in CODE] != seen:
            log("the code changed: restarting"); os._exit(3)


def workday_test():
    """A Workday board read again and again: whole at first, then only its newest pages, with a made-up careers site instead of the network."""
    asked, silent = [], set()
    page_of = lambda i: {"title": "SENIOR FIELD ENGINEER - 90177" if i == 901 else f"Engineer {i}", "externalPath": f"/job/Austin/Engineer-{i}_R{i}", "locationsText": "Austin, TX", "postedOn": "Posted Today"}
    board = [page_of(i) for i in range(900, 0, -1)]
    def post(url, data, timeout=30, **k):
        asked.append(data["offset"])
        return {"total": len(board), "jobPostings": board[data["offset"]:data["offset"] + 20]}
    def get(url, timeout=30, **k):
        asked.append(url.rsplit("_", 1)[-1])
        n = int(url.rsplit("_R", 1)[-1])
        if n in silent: return None
        text = "Nous recherchons une personne motivée pour rejoindre notre équipe et travailler avec nos clients dans toute la France, vous serez responsable de la qualité " * 5 if n == 77777 else \
            "You will build the systems our customers use every day, and you will work with the whole team on them from our office. " * 8
        return {"jobPostingInfo": {"title": "Ingénieur logiciel" if n == 77777 else "SENIOR FIELD ENGINEER - 90177" if n == 901 else f"Engineer {n}", "jobDescription": f"<p>{text}</p>", "location": "Austin, TX", "startDate": "2026-12-20",
                                   "externalUrl": f"https://acme.wd1.myworkdayjobs.com/jobs/{n}"}}
    keep = net.post_json, net.get_json, collect.ATS_GAP
    net.post_json, net.get_json, collect.ATS_GAP = post, get, {}
    try:
        lv, src = Live(write=False), {"name": "Acme", "ats": "workday", "token": "acme.wd1/jobs"}
        lv.idx = dedupe.Index(lambda loc: set()); lv.write = True; lv.texts.put_many = lambda rows: None
        lv.known = {f"workday-acme-R{i}": f"engineer-{i}-acme" for i in range(1, 881)}; lv.by_co["Acme"] = set(lv.known)
        lv.con.execute("INSERT INTO boards (key, next_due) VALUES ('workday:acme.wd1/jobs', 0)")
        def read():
            asked.clear()
            reuse = lv.skip_known(src)
            (_, jobs), _ = timed(src, reuse)
            assert jobs is not None
            part = lv.workday_read(src, reuse, jobs)
            return part, lv.apply(src, jobs, part)[:2], len([a for a in asked if isinstance(a, int)]), [a for a in asked if not isinstance(a, int)]
        assert read() == (False, (20, 0), 45, [f"R{i}" for i in range(900, 880, -1)])                        # whole, the twenty new postings read
        lv.con.execute("DELETE FROM read_ok")
        assert read() == (True, (0, 0), 1, []) and lv.con.execute("SELECT count(*) FROM read_ok").fetchone()[0] == 1     # as it was: one request, and it counts as a check
        board.insert(0, page_of(901)); lv.con.execute("DELETE FROM read_ok")
        assert read() == (True, (1, 0), 2, ["R901"]) and not lv.con.execute("SELECT count(*) FROM read_ok").fetchone()[0]  # a new one: its page, one page more, nothing closed
        slug_, rec_ = lv.con.execute("SELECT slug, rec FROM live WHERE id = 'workday-acme-R901'").fetchone()        # shown tidied, at the address of the title as typed (titles.py)
        assert (slug_, json.loads(rec_)["title"]) == ("senior-field-engineer-90177-acme", "Senior Field Engineer"), (slug_, rec_)
        del board[500]                                                                                       # one leaves far down: seen at the next whole reading
        assert read()[:2] == (True, (0, 0))
        lv.con.execute("UPDATE boards SET full_at = ?", (time.time() - WD_FULL - 1,))
        assert read()[:3] == (False, (0, 1), 45)
        board.insert(0, page_of(77777))                                                                      # in French: asked for twice, then never
        assert [read()[3] for _ in range(3)] == [["R77777"], ["R77777"], []]
        assert read()[:3] == (True, (0, 0), 1)
        del board[200:]; lv.con.execute("UPDATE boards SET total = 201")
        assert read()[:3] == (False, (0, 701), 10)                                                           # a small board with another total is read whole at once
        board.insert(0, page_of(1002)); silent.add(1002)                                                     # its page does not come: asked for on every read
        assert [read()[3] for _ in range(4)] == [["R1002"]] * 4
        silent.clear(); assert read()[1] == (1, 0)
        lv.by_co.update({"Shop": {"a"}, "Soft": {"b"}}); lv.tech = {"Soft": 0.9}
        srcs = [{"name": n, "ats": a, "token": n} for n, a in (("Quick", "greenhouse"), ("Shop", "workday"), ("Late", "greenhouse"), ("Soft", "workday"), ("None", "workday"))]
        for i, s in enumerate(srcs): lv.con.execute("INSERT INTO boards (key, next_due) VALUES (?, ?)", (f"{s['ats']}:{s['token']}", time.time() - 9000 + i))
        assert [s["name"] for s in lv.due(srcs)] == ["Quick", "None", "Late", "Soft", "Shop"]
        assert wd_node(src) == "wd1" and wd_node({"token": "nvidia.wd5/NVIDIAExternalCareerSite"}) == "wd5"
        kept, net.WORKDAY = net.WORKDAY, net.Paces(gap=2.0, least=1.0, most=8.0)
        try:
            net.WORKDAY.of("wd5").turn(); net.WORKDAY.of("wd5").refuse(); lv.pace()
            net.WORKDAY = net.Paces(gap=2.0, least=1.0, most=8.0); lv.pace(start=True)          # started again: as slow as before, and still waiting
            p5 = net.WORKDAY.of("wd5")
            assert p5.gap == 3.0 and net.WORKDAY.paused("wd5") and 100 < p5.until - p5.clock() <= 120 and p5.pause == 240
            assert net.WORKDAY.of("wd1").gap == 2.0 and not net.WORKDAY.paused("wd1")
        finally: net.WORKDAY = kept
        w_ = LISTING.now = Listing("Acme", lambda i: False, False, 900)                                       # a part of a list Workday will not give whole
        try: assert wd_post("u", {"appliedFacets": {"jobFamilyGroup": ["x"]}, "offset": 0})["total"] == len(board) and w_.total is None and not w_.cut
        finally: LISTING.now = None
    finally: net.post_json, net.get_json, collect.ATS_GAP = keep


def test():
    """The scheduler, with boards that answer at once and nothing written: the slow systems together never hold more than HEAVY_MAX
    threads, the quick boards are all read while the slow ones are busy, and the longest overdue board goes first."""
    workday_test()                                               # first: the rest puts stand-ins in the place of collect's functions
    global sources
    # one board per company name, the one collect.main reads (it takes a name once, in the order of its files)
    got, taken, want = sources(), set(), {}
    for f in ["sources.json", "sources_tech.json", *collect.ROTATING]:
        for s in (json.loads((ROOT / f).read_text()) if (ROOT / f).exists() else []):
            if s.get("hold") or not s.get("token") or not s.get("name") or s["name"] in collect.EXCLUDE: continue
            if (s["ats"], s["token"]) in taken or s["name"].lower() in taken: continue
            taken |= {(s["ats"], s["token"]), s["name"].lower()}
            want[s["name"].lower()] = (s["ats"], s["token"])
    names = [s["name"].lower() for s in got]
    assert len(names) == len(set(names)), [n for n, c in collections.Counter(names).items() if c > 1][:5]
    assert all(want.get(s["name"].lower(), (s["ats"], s["token"])) == (s["ats"], s["token"]) for s in got)
    assert set(want) <= set(names), sorted(set(want) - set(names))[:5]
    import threading
    srcs = [{"name": f"{a}{i}", "ats": a, "token": f"{a}{i}"} for a, n in (("workday", 60), ("jazzhr", 20), ("breezy", 20), ("paylocity", 20), ("greenhouse", 80))
            for i in range(n)]
    lock, now_heavy, max_heavy, order = threading.Lock(), [0], [0], []

    def fake(src, reuse=None):
        heavy = src["ats"] in HEAVY
        with lock:
            order.append(src["name"])
            if heavy: now_heavy[0] += 1; max_heavy[0] = max(max_heavy[0], now_heavy[0])
        time.sleep(3 if heavy else 0.02)
        with lock:
            if heavy: now_heavy[0] -= 1
        return src["name"], []
    sources, collect.fetch = (lambda: srcs), fake           # for the rest of this process: the loop below never stops

    def go():
        lv = Live(write=False)                                  # sqlite3 objects stay in the thread that made them
        lv.reload = lambda: False; lv.resync_search = lambda: None; lv.direct = lambda idx: None
        lv.apply = lambda s, jobs, part=False: (0, 0, 0); lv.skip_known = lambda s: None
        t = time.time()
        for i, s in enumerate(srcs):                            # all overdue; the Greenhouse boards, last in the file, the longest
            late = 7200 + i * 10 if s["ats"] == "greenhouse" else 600 + i
            lv.con.execute("INSERT INTO boards (key, next_due) VALUES (?, ?)", (f"{s['ats']}:{s['token']}", t - late))
        lv.run()
    threading.Thread(target=go, daemon=True).start()
    time.sleep(2.5)
    gh = [n for n in order if n.startswith("greenhouse")]
    assert 0 < max_heavy[0] <= HEAVY_MAX, max_heavy
    assert len(gh) == 80, len(gh)
    assert order[0] == "greenhouse79", order[:3]
    lv = Live(write=False)
    lv.per_system = {"paylocity": 8000, "greenhouse": 8000, "workday": 8000}
    for ats, want in (("paylocity", 8000 * collect.ATS_GAP["paylocity"] * 2), ("greenhouse", BUSY), ("workday", HOUR)):
        lv.con.execute("INSERT INTO boards (key, next_due, last_change) VALUES (?, 0, ?)", (f"{ats}:t", time.time() - 3600 * (1 if ats == "greenhouse" else 48)))
        t = time.time(); lv.done({"ats": ats, "token": "t"}, True, False)
        got = lv.con.execute("SELECT next_due FROM boards WHERE key = ?", (f"{ats}:t",)).fetchone()[0] - t
        assert abs(got - want) < 2, (ats, got, want)
    lv.con.execute("INSERT INTO live VALUES ('paylocity-arc-1', 'dsp-arc', 'ARC OF CARROLL COUNTY', ?, '<p>Text.</p>', 0, '')",
                   (json.dumps({"id": "paylocity-arc-1", "company": "ARC OF CARROLL COUNTY"}),))
    lv.by_co["ARC OF CARROLL COUNTY"] = {"paylocity-arc-2"}
    src = {"name": "ARC of Carroll County", "was": "ARC OF CARROLL COUNTY", "ats": "paylocity", "token": "t"}
    r = lv.skip_known(src)
    assert r("paylocity-arc-1") is not None and lv.open_ids(src) == {"paylocity-arc-2"}
    assert lv.con.execute("SELECT company, json_extract(rec, '$.company') FROM live").fetchone() == ("ARC of Carroll County",) * 2
    # a name the build writes another way can gather several boards (22 Dec 2026): each board answers for its own jobs only
    two = {"Acme US Jobs": "Acme Corp", "Acme Intl Jobs": "Acme Corp"}
    build.CO_RENAME.update(two)
    lv.by_co["Acme Corp"] = {"paylocity-acme-us-jobs-1", "paylocity-acme-intl-jobs-2"}
    assert [lv.open_ids({"name": n_, "ats": "paylocity", "token": "a"}) for n_ in two] == [{"paylocity-acme-us-jobs-1"}, {"paylocity-acme-intl-jobs-2"}]
    for n_ in two: del build.CO_RENAME[n_]
    # a text is read again on its day, once, and only where it comes with the list
    ids_ = [f"greenhouse-acme-{i}" for i in range(700)]
    days_ = [texts_due(ids_, 20000 + i) for i in range(TEXTS_AGAIN)]
    assert set().union(*days_) == set(ids_) and sum(map(len, days_)) == 700 and min(map(len, days_)) > 50
    lv.by_co["Acme"] = set(ids_) | {f"workday-acme-{i}" for i in range(50)}
    lv.known.update(dict.fromkeys(lv.by_co["Acme"], 1)); lv.con.execute("DELETE FROM live")
    r = lv.skip_known({"name": "Acme", "ats": "greenhouse", "token": "acme"})
    first_ = [i for i in ids_ if r(i) is None]
    assert first_ and set(first_) == texts_due(ids_, int(time.time() // 86400)) == {i for i in lv.again_done if i.startswith("greenhouse")}
    assert r.redo == set(first_)
    assert still_listed(("Acme", [{"id": first_[0]}]), {first_[0], "x"}) == ("Acme", [{"id": first_[0]}, {"id": "x", "title": "-", "url": "-"}]) and still_listed(("Acme", None), {"x"}) == ("Acme", None)
    r = lv.skip_known({"name": "Acme", "ats": "greenhouse", "token": "acme"})
    assert all(r(i) is not None for i in ids_) and not r.redo
    d = PerRead(30)
    assert 29 < d and not 30 < d and d == 30 and int(d) == 30
    d.set(60); assert 59 < d and not 60 < d
    seen = []
    th = threading.Thread(target=lambda: seen.append(29 < d and not 30 < d)); th.start(); th.join()
    assert seen == [True]                                           # another thread keeps the default
    d.set(None); assert int(d) == 30
    lv.textless = {f"workday-big-{i}" for i in range(TEXTS_BACKLOG + 1)} | {"workday-small-1"}
    lv.by_co.update({"Big": set(lv.textless) - {"workday-small-1"}, "Small": {"workday-small-1"}})
    lv.known = dict.fromkeys(lv.textless, 1)
    r = lv.skip_known({"name": "Big", "ats": "workday", "token": "big"})
    assert r.details == WD_DETAILS + TEXTS_BIG and lv.big == {"Big"}
    assert sum(r(f"workday-big-{i}") is None for i in range(TEXTS_BACKLOG + 1)) == TEXTS_BIG
    r = lv.skip_known({"name": "Small", "ats": "workday", "token": "small"})
    assert r.details == WD_DETAILS + TEXTS_SLOW and lv.big == {"Big"}
    assert lv.skip_known({"name": "Other", "ats": "jazzhr", "token": "other"}).details is None
    lv.big = {f"b{i}" for i in range(BIG_AT_ONCE)}
    assert lv.skip_known({"name": "Big", "ats": "workday", "token": "big"}).details == WD_DETAILS + TEXTS_SLOW     # six at once at most
    assert thread_time({"workday": [2, 80.0], "greenhouse": [10, 20.0]}) == "workday 80% (2 reads, 40 s each), greenhouse 20% (10 reads, 2 s each)"
    assert thread_time({}) == "none"
    # a system offline for everyone: noted once none of its boards was read for two hours and none has an address; back at the first address
    off = Live(write=False)
    srcs_off = [{"name": f"I{i}", "ats": "icims", "token": f"careers-{i}"} for i in range(30)] + [{"name": f"B{i}", "ats": "breezy", "token": f"b{i}"} for i in range(30)]
    t_ = time.time()
    off.con.executemany("INSERT INTO read_ok VALUES (?, ?)", [(f"I{i}", t_ - 4 * 86400 + i) for i in range(30)] + [(f"B{i}", t_ - 60) for i in range(30)])
    off.con.executemany("INSERT INTO boards (key, next_due, fails) VALUES (?, ?, 7)", [(f"icims:careers-{i}", t_ + 6 * HOUR) for i in range(30)])
    rows = lambda: off.con.execute("SELECT ats, since, back FROM down").fetchall()
    off.offline(srcs_off, look=lambda h: None); assert rows() == []                                     # the name service did not answer: nothing is known
    off.offline(srcs_off, look=lambda h: h.startswith("careers-0")); assert rows() == []                # one address is there: it is only refusing us
    asked_ = []
    off.offline(srcs_off, look=lambda h: asked_.append(h)); assert all(h.endswith(".icims.com") for h in asked_), asked_      # Breezy was read a minute ago
    off.offline(srcs_off, look=lambda h: False); assert rows() == [("icims", t_ - 4 * 86400 + 29, 0)], rows()
    off.offline(srcs_off, look=lambda h: False); assert rows()[0][1] == t_ - 4 * 86400 + 29              # still off: since the same moment
    off.offline(srcs_off, look=lambda h: True)
    assert rows()[0][2] and off.con.execute("SELECT max(next_due) - ?, max(fails) FROM boards WHERE key LIKE 'icims:%'", (t_,)).fetchone()[0] < 2000
    print(f"live.py: all checks passed (slow reads at once at most {max_heavy[0]} of {WORKERS} threads)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]:
        test()
        sys.stdout.flush(); os._exit(0)                         # the test's loop never ends: leave without waiting for its threads
    elif sys.argv[1:2] == ["--once"]:
        once(int(sys.argv[2]) if len(sys.argv) > 2 else 30)
    else:
        import threading
        if os.environ.get("HRN_WATCH") == "1":
            threading.Thread(target=watch, args=([f.stat().st_mtime_ns for f in CODE],), daemon=True).start()
        Live().run()
