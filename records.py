"""Job records: every job is one row in a SQLite file (data/jobs.db) instead of one HTML file, the way large job sites keep postings
(Indeed's Docstore hands out job records from a store and builds the page when someone asks for it).

build.py writes the file when HRN_RECORDS is set: "1" writes the records and no job pages, "both" writes the records and the pages too,
which records_test.py uses to check that a page built from a record is the same page, byte for byte. serve.py and check.py read it.

A page needs more than its own record: the similar jobs, the open roles of the company, the medians of its field. build.py works those
out once per build; they are stored next to the records in the table ctx and loaded once, not per page.
"""
import collections, contextlib, datetime, faulthandler, hashlib, html, json, os, re, sqlite3, sys, threading, time
from pathlib import Path

import dedupe, texts

SCHEMA = """
CREATE TABLE jobs (slug TEXT PRIMARY KEY, id TEXT NOT NULL, active INTEGER NOT NULL, company TEXT NOT NULL, cat TEXT NOT NULL,
                   first_seen TEXT NOT NULL, rec TEXT NOT NULL, descr TEXT NOT NULL);
CREATE INDEX jobs_company ON jobs (company);
CREATE INDEX jobs_cat ON jobs (cat, active);
-- the newest open jobs (Store.latest, /api/latest). Without it that query read and sorted the whole file, 3.7 GB on 25 Nov 2026: over
-- 60 seconds with the store's lock held, so the home page's live list never arrived and job pages waited behind it.
CREATE INDEX jobs_new ON jobs (active, first_seen);
CREATE TABLE ctx (k TEXT PRIMARY KEY, v TEXT NOT NULL);
-- an address that is no longer a job's -> the job's address (build.MOVED_JOB: a copy the build leaves out hands over to the posting it
-- copies, 27 Nov 2026), answered with a 301 by Store.moved
CREATE TABLE moved (slug TEXT PRIMARY KEY, to_slug TEXT NOT NULL);
-- the link to apply of an open job (dedupe.url_hash) -> its row: "the same link is always the same job" for dedupe.Lookup, 23 Dec 2026
CREATE TABLE links (h INTEGER PRIMARY KEY, r INTEGER NOT NULL);
-- the open postings of one role at one employer, in the order build.RoleAt gives them (h: role_hash of the two), 23 Dec 2026: the other places on a job page
CREATE TABLE places (h INTEGER NOT NULL, place TEXT NOT NULL, slug TEXT NOT NULL, title TEXT NOT NULL, pay TEXT NOT NULL, posted TEXT NOT NULL, times TEXT NOT NULL DEFAULT '');
-- the newest open postings near a job (build.NearBy; h: role_hash of the group, n: their order, r: the row of the job), 24 Dec 2026
CREATE TABLE near (h INTEGER NOT NULL, n INTEGER NOT NULL, r INTEGER NOT NULL, PRIMARY KEY (h, n)) WITHOUT ROWID;
-- what live.py reads of every job when it starts (Live.reload), in one narrow table, 24 Dec 2026: read out of the records themselves, 5.7 GB with their texts, it
-- took 11 to 15 minutes at every upload, four to eight times a day, and no employer's list was read meanwhile. The fields past "bare" (no text here) are of open jobs only.
CREATE TABLE brief (id TEXT NOT NULL, slug TEXT NOT NULL, active INTEGER NOT NULL, company TEXT NOT NULL, first_seen TEXT NOT NULL, bare INTEGER NOT NULL,
                    cat TEXT, title TEXT, location TEXT, remote INTEGER, url TEXT, seen TEXT);
CREATE VIRTUAL TABLE jobs_fts USING fts5 (title, company, place, tags, body, content='', tokenize='porter unicode61 remove_diacritics 2');
"""
# Word search over every job, the kind of index Lucene keeps (Lucene is what Elasticsearch, Solr and the search of large job sites are
# built on): for each word, the jobs it is in. SQLite's FTS5 keeps one inside the same file, ranks by BM25 as Lucene does, and costs
# nothing. "content=''" stores only the index, not a second copy of the text; a hit is joined to its job by rowid.
# Weights for the rank: a word in the title counts most, then the company, the skills, the place, then the text of the posting.
RANK = "bm25(jobs_fts, 10.0, 5.0, 3.0, 4.0, 1.0)"
TAGS = re.compile(r"<[^>]+>")
WORD = re.compile(r"[^\W_]+(?:[+#]+|\.(?=net\b))?", re.U)
# The tokenizer drops "+" and "#", so C++ and C# would both be "c": they are written as one word on both sides, in the index and in a query.
SPELL = [("++", re.compile(r"(?<![\w.])c\+\+", re.I), " cplusplus "),
         ("#", re.compile(r"(?<![\w.])c#", re.I), " csharp "),
         (".", re.compile(r"\.(?<!\w\.)net\b", re.I), " dotnet "),
         ("#", re.compile(r"(?<![\w.])f#", re.I), " fsharp ")]
SKIP = {"a", "an", "and", "or", "not", "the", "of", "in", "at", "for", "to", "with", "on", "job", "jobs", "role", "roles", "position", "positions",
        "vacancy", "vacancies", "opening", "openings", "career", "careers", "hiring", "work"}       # words that say nothing about which job


def spell(t):
    for literal, rx, to in SPELL:
        if literal in t: t = rx.sub(to, t)
    return t
SEP = "\x1f"        # joins the parts of a tuple key, (company, field) and the like, so the shared data can be stored as JSON


def role_hash(key):
    """(employer, role) as a whole number, the same in every run: the key of the table places."""
    return int.from_bytes(hashlib.blake2b(SEP.join(key).encode(), digest_size=8).digest(), "big", signed=True)


def _plain(v):
    if isinstance(v, (set, frozenset)): return sorted(v)
    raise TypeError(f"cannot store {type(v).__name__} in a job record")


def brief(j):
    """The row of the table brief for one job."""
    first = j.get("first_seen") or ""
    row = (j["id"], j["slug"], int(bool(j["active"])), j["company"], first, int(not j.get("desc")))
    if not j["active"]: return row + (None,) * 6
    return row + (j["cat"], j.get("title") or "", j.get("location") or "", int(bool(j.get("remote"))), j.get("url") or "", max(j.get("last_seen") or "", first))
def _passing(t):
    # sqlite3 caches a UTF-8 copy on each non-ASCII string it is handed. Give it a
    # temporary string so the copy (2.4 GB over all descriptions) dies with the row.
    return t if t.isascii() else t[:1] + t[1:]


def save(path, jobs, b):
    """Write every job and the shared data its page needs into a new file, then put it in place of the old one in one step, so a
    server reading the old file never sees half a file. b is the build module, whose globals job_page() reads."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    con.executescript(SCHEMA)
    dumps = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"), default=_plain)
    # A slug shared by two jobs gets the later one, as the files do: the later page is written over the earlier one.
    con.executemany("INSERT OR REPLACE INTO jobs VALUES (?,?,?,?,?,?,?,?)",
                    ((j["slug"], j["id"], int(bool(j["active"])), j["company"], j["cat"], j.get("first_seen") or "",
                      dumps({k: v for k, v in j.items() if k != "desc"}), _passing(j.get("desc") or "")) for j in jobs))
    # This is a fresh table. Unless a slug was replaced, rowids are exactly 1..N in input order.
    # Use those rows directly instead of probing the slug index and decoding every record we just encoded.
    unique = con.execute("SELECT count(*) FROM jobs").fetchone()[0] == len(jobs)
    if unique:
        con.executemany("INSERT OR REPLACE INTO links VALUES (?, ?)",
                        ((dedupe.url_hash(j["url"]), i) for i, j in enumerate(jobs, 1) if j["active"] and j.get("url")))
    else:
        con.executemany("INSERT OR REPLACE INTO links SELECT ?, rowid FROM jobs WHERE slug = ?", ((dedupe.url_hash(j["url"]), j["slug"]) for j in jobs if j["active"] and j.get("url")))
    con.executemany("INSERT INTO brief VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", map(brief, jobs))
    if not unique:          # the earlier of two jobs with one address is not in the record
        con.execute("DELETE FROM brief WHERE rowid IN (SELECT b.rowid FROM brief b JOIN jobs j ON j.slug = b.slug WHERE j.id != b.id)")
    index(con, jobs if unique else None)
    con.executemany("INSERT OR REPLACE INTO moved VALUES (?, ?)", sorted((getattr(b, "MOVED_JOB", None) or {}).items()))
    con.executemany("INSERT INTO places VALUES (?,?,?,?,?,?,?)", ((role_hash(k), *r) for k, rows in b.SIM["role"].items() for r in rows))
    con.execute("CREATE INDEX places_h ON places (h)")
    row_of = ({j["slug"]: i for i, j in enumerate(jobs, 1) if j["active"]} if unique else
              dict(con.execute("SELECT slug, rowid FROM jobs WHERE active = 1")))
    con.executemany("INSERT OR REPLACE INTO near VALUES (?,?,?)", ((role_hash(k), i, row_of[x["slug"]]) for k, xs in b.SIM["near"].items() for i, x in enumerate(xs) if x["slug"] in row_of))
    del row_of
    key = lambda k: SEP.join(k)
    ctx = {
        "now": b.NOW, "today": b.TODAY, "v": b.V,
        "sim_cat": {c: [x["slug"] for x in xs] for c, xs in b.SIM["cat"].items()},
        "sim_comp": {key(k): [x["slug"] for x in xs] for k, xs in b.SIM["comp"].items()},
        "churn": sorted(getattr(b, "CHURN", ())),      # boards that repost most of their jobs every week: not in the home window's live rows either
        "open": dict(b.OPEN), "fact": b.FACT, "tb": b.TB, "catmed": b.CATMED, "est": {key(k): v for k, v in b.EST.items()},
        "close_days": b.CLOSE_DAYS, "co_close": b.CO_CLOSE, "repost": {key(k): v for k, v in b.REPOST.items()}, "perk_ok": sorted(b.PERK_OK),
        # 25 Nov 2026 (records_test found them): the count of open jobs the header's jobs menu shows (nav data-n) and the median
        # hourly pay per field the hourly pay line compares with; pages built from records had neither
        "all_open": b.ALL_OPEN[0], "hmed": b.HMED,
        # 26 Nov 2026 (data teardown): the pay of the same work (build.FAM), which the salary estimate of a job page without pay reads
        "fam": getattr(b, "FAM", {}),
        # 22 Dec 2026: an employer's own pay for the same work (build.EMP_FAM), which the estimate reads first
        "emp_fam": getattr(b, "EMP_FAM", {}),
        # 26 Nov 2026 (records_test): the pages that keep a search (build.same_as, CAT_HOME): the built job page links its field's page
        # (/categories/product-project/) where a page built from a record linked /jobs/product/, which gives its search to that page
        "cat_home": dict(getattr(b, "CAT_HOME", {}) or {}),
        # 27 Nov 2026: the figures the site states about itself (build.FACTS); the header's jobs menu shows the share re-checked in 24 hours
        "facts": dict(getattr(b, "FACTS", {}) or {}),
    }
    con.executemany("INSERT INTO ctx VALUES (?, ?)", ((k, dumps(v)) for k, v in ctx.items()))
    con.commit()
    con.close()
    os.replace(tmp, path)
    return path.stat().st_size


def put_ctx(path, items):
    """Add or replace shared data in a store written by save() (build.py, at the sitemaps: "more_ok" and "role_n", 22 Dec 2026)."""
    con = sqlite3.connect(path)
    try:
        con.executemany("INSERT OR REPLACE INTO ctx VALUES (?, ?)", ((k, json.dumps(v, ensure_ascii=False, separators=(",", ":"))) for k, v in items.items()))
        con.commit()
    finally:
        con.close()


def index(con, jobs=None):
    """Fill the word index from the jobs table (the text without its few tags)."""
    def rows():
        if jobs is None:
            for rid, company, rec, body in con.execute("SELECT rowid, company, rec, descr FROM jobs ORDER BY rowid"):
                yield rid, company, json.loads(rec), body
        else:
            for rid, j in enumerate(jobs, 1):
                yield rid, j["company"], j, _passing(j.get("desc") or "")
    con.execute("DELETE FROM jobs_fts")
    con.executemany("INSERT INTO jobs_fts (rowid, title, company, place, tags, body) VALUES (?,?,?,?,?,?)",
                    ((rid, spell(r["title"]), company, r.get("location") or "", spell(" ".join(r.get("tags") or [])), spell(html.unescape(TAGS.sub(" ", body))))
                     for rid, company, r, body in rows()))
    con.execute("INSERT INTO jobs_fts (jobs_fts) VALUES ('optimize')")


LIVE_DB = Path(os.environ.get("HRN_LIVE_DB") or Path(__file__).parent.parent / "live.db")     # live.py: jobs seen since the last upload


def live_row(sql, args):
    """One query against the live store (live.py), or None when there is none yet."""
    if not LIVE_DB.exists(): return None
    try:
        con = sqlite3.connect(f"file:{LIVE_DB}?mode=ro", uri=True)
    except sqlite3.Error:            # 26 Nov 2026, 06:58 UTC: "unable to open database file" when serve.py had no file left: no live row, not a 500
        return None
    try:
        return con.execute(sql, args).fetchall()
    except sqlite3.Error:
        return None
    finally:
        con.close()


def live_checked_at(company, was=()):
    """When live.py last read the company's board to the end (live.py, table read_ok), in seconds since 1970, or 0 when it has not, or
    there is no live store. was: the names its boards stand under in the sources files, where the build writes the name another way
    (build.CO_WAS); of several boards the one read longest ago counts."""
    names = [company or "", *was]
    got = live_row(f"SELECT MIN(at) FROM read_ok WHERE at > 0 AND company IN ({','.join('?' * len(names))})", names)
    try:
        return float(got[0][0]) if got and got[0][0] else 0
    except (TypeError, ValueError):
        return 0


def live_closed(closed, j):
    """Does a closing live.py noted (its day) still hold for the record j? Not when the record read the job on its board on a later day
    (last_seen) or first saw it after that day. 23 Dec 2026: a closing of 18 Nov stayed in the live store while the record carried the job
    open from 29 Nov on, so its page said "Posted Nov 29" and "closed Nov 18" while the sitemaps listed it as open."""
    return bool(closed) and str(closed) >= max(str(j.get("last_seen") or ""), str(j.get("first_seen") or ""))


assert live_closed("2026-12-20", {"last_seen": "2026-12-20", "first_seen": "2026-12-01"})        # closed the day the record last read it
assert not live_closed("2026-11-18", {"last_seen": "2026-12-22", "first_seen": "2026-11-29"})     # the record read it open since
assert live_closed("2026-12-20", {}) and not live_closed("", {"last_seen": "2026-12-01"})


def live_rows(after="", limit=400, most=3_000_000):
    """The rows of live.py's store after the given id: {"rows": [...], "next": the last id, "" when there are no more}. An open job comes with
    its record and its text, a closed one with its day, one that its board lists again (table again) with again: 1. At most `most` characters."""
    got = live_row("SELECT id, company, rec, descr, closed FROM live WHERE id > ? ORDER BY id LIMIT ?", (after, limit)) or []
    out, size, last = [], 0, ""
    for jid, company, rec, descr, closed in got:
        if size > most: break
        last = jid
        if closed: out.append({"id": jid, "company": company, "closed": closed}); size += 90; continue
        try: j = json.loads(rec)
        except (TypeError, ValueError): continue
        if not isinstance(j, dict) or j.get("closed_only") or not j.get("title"): continue
        out.append({"id": jid, "company": company, "rec": j, "desc": descr or texts.get(jid) or ""})
        size += len(rec) + len(out[-1]["desc"])
    more = last if last and (len(got) == limit or last != got[-1][0]) else ""
    if not after: out += [{"id": jid, "company": company, "again": 1} for jid, company in live_row("SELECT id, company FROM again", ()) or []]
    return {"rows": out, "next": more}


DOWN_KEPT = [0.0, [], 0]            # when last asked, the rows of the last reading that worked, and the time of that reading (0: none yet)


def live_downs():
    """live.py's table down, kept a minute: [(hiring system, offline since, back at or 0)], in seconds since 1970."""
    if time.monotonic() - DOWN_KEPT[0] > 60 or not DOWN_KEPT[0]:
        got = live_row("SELECT ats, since, back FROM down", ())
        # a reading that fails is no news of a recovery: what was known stays, and it is tried again in ten seconds (25 Dec 2026)
        if got is None: DOWN_KEPT[0] = time.monotonic() - 50
        else: DOWN_KEPT[:] = [time.monotonic(), [(a, s, b or 0) for a, s, b in got if a and s], int(time.time())]
    return DOWN_KEPT[1]


def live_down_at():
    """When live_downs() last could read the table, in seconds since 1970, or 0: only then its answer says anything about the hiring systems."""
    live_downs()
    return DOWN_KEPT[2]


def live_down():
    """{hiring system: since when} for those live.py finds offline for everyone at the moment."""
    return {a: s for a, s, b in live_downs() if not b}


def live_back():
    """{hiring system: when it answered again} for those that were offline for everyone and are back."""
    return {a: b for a, _, b in live_downs() if b}


GONE_KEPT, GONE_LOCK = [0.0, {}], threading.Lock()


def live_gone():
    """{address: the day live.py saw the job leave its board}, of the last two weeks, kept a minute (24 Dec 2026: "More like this" named jobs that had closed
    since the last upload)."""
    old = lambda: time.monotonic() - GONE_KEPT[0] > 60 or not GONE_KEPT[0]
    if old() and GONE_LOCK.acquire(blocking=not GONE_KEPT[0]):       # one request reads it anew, the others go on with what is kept
        try:
            if old():
                got = live_row("SELECT slug, closed FROM live WHERE closed >= ?", ((datetime.date.today() - datetime.timedelta(days=14)).isoformat(),))
                # a reading that fails leaves the days known so far and is tried again in ten seconds
                GONE_KEPT[:] = [time.monotonic() - (50 if got is None else 0), GONE_KEPT[1] if got is None else dict(got)]
        finally: GONE_LOCK.release()
    return GONE_KEPT[1]


def live_pace():
    """[[Workday data centre, requests, refusals, seconds between two requests, when kept]] since live.py started (its table pace)."""
    return [list(r) for r in live_row("SELECT node, asked, refused, gap, CAST(at AS INTEGER) FROM pace ORDER BY asked DESC", ()) or []]


def live_checked(company):
    """The day live.py last read the company's board to the end, or "" (live_checked_at)."""
    try:
        at = live_checked_at(company)
        return datetime.date.fromtimestamp(at).isoformat() if at else ""
    except (ValueError, OverflowError, OSError):
        return ""


class Cards:
    """The other open jobs of the same company in the same field, for the "similar jobs" block of a job page: read from the records
    when a page asks for them. (18 Nov 2026: they were held in memory as whole records, up to four for every company and field, about
    100,000 records at 225,000 jobs. That was most of the page service's 900 MB, and every upload loaded a second set beside the old
    one, so the service hit its 1 GB limit and was killed several times a day.) job_page() asks with .get() while Store.page() holds
    the store's lock, so the connection of the file these slugs came from is used as it is, by one page at a time."""

    def __init__(self, con, slugs):
        self.con, self.slugs = con, slugs                   # {(company, category): [slug, ...]}

    def get(self, key, default=()):
        xs = self.slugs.get(key)
        if not xs: return default
        got = {s_: json.loads(r) for s_, r in self.con.execute(f"SELECT slug, rec FROM jobs WHERE slug IN ({','.join('?' * len(xs))})", xs)}
        return [got[s_] for s_ in xs if s_ in got]


class Places:
    """The other places of a role, read from the table places when a job page asks for them, by the same rule as Cards: under the store's lock,
    on the connection of the file they came from. A file written before 23 Dec 2026 has no such table: no list then."""

    def __init__(self, con):
        self.con = con

    def get(self, key, default=()):
        # "times" (the schedule, "night,weekend") came on 24 Dec 2026: a file written before that has five columns, and its rows go without it
        for times in ("times", "''"):
            try:
                return self.con.execute(f"SELECT place, slug, title, pay, posted, {times} FROM places WHERE h = ? ORDER BY rowid", (role_hash(key),)).fetchall() or default
            except sqlite3.OperationalError:
                continue
        return default


class Near:
    """The postings near a job (build.NearBy), read when a job page asks for them, by the same rule as Cards. A file written before 24 Dec 2026 has no such
    table: no list then, and the block falls back to the field's newest."""

    def __init__(self, con):
        self.con = con

    def get(self, key, default=()):
        try:
            return [json.loads(r) for r, in self.con.execute("SELECT j.rec FROM near n JOIN jobs j ON j.rowid = n.r WHERE n.h = ? ORDER BY n.n", (role_hash(key),))] or default
        except sqlite3.OperationalError:
            return default


class Busy(RuntimeError):
    """The store's lock stayed taken for WAIT seconds: the request is answered at once instead of joining the queue."""


FAULTS = (OSError, ValueError, KeyError, sqlite3.Error, Busy)      # what a reading of the store can end with: the caller goes on without it


class Guard:
    """The lock a job page is drawn under, taken for at most WAIT seconds. 26 Nov 2026, 06:57-08:09 UTC: one request held the plain lock and
    every other job page and search queued behind it, one thread and one socket each, until serve.py reached its 1,024 open files and
    answered 500 to everything but the static pages. Now a request that cannot have the lock in WAIT seconds fails fast (Busy), and a
    watchdog writes every thread's stack to the log once when the lock has been held for STUCK seconds, so the cause can be read the next
    time. Since 27 Nov only the drawing of a page takes it (a few milliseconds): reading rows, a search and the records a search names do
    not (Store.reading), and serve.py lets at most a few dozen requests in at once, so a queue here is short by construction."""
    WAIT, STUCK = 5, 30

    def __init__(self):
        self.lock, self.since, self.told = threading.Lock(), 0.0, False
        threading.Thread(target=self.watch, daemon=True).start()

    def __enter__(self):
        if not self.lock.acquire(timeout=self.WAIT): raise Busy("the job store is busy")
        self.since, self.told = time.monotonic(), False
        return self

    def __exit__(self, *exc):
        self.since = 0.0
        self.lock.release()

    @contextlib.contextmanager
    def by(self, until):
        """The same lock for a caller who has only until this moment (time.monotonic()): a search page, which nginx gives up on after eight seconds."""
        if not self.lock.acquire(timeout=max(0.0, min(until - time.monotonic(), self.WAIT))): raise Busy("the job store is busy")
        self.since, self.told = time.monotonic(), False
        try: yield self
        finally: self.__exit__()

    def watch(self):
        while True:
            time.sleep(5)
            t = self.since
            if t and not self.told and time.monotonic() - t > self.STUCK:
                self.told = True
                print(f"records: the store's lock is held for {time.monotonic() - t:.0f} s; every thread:", file=sys.stderr, flush=True)
                faulthandler.dump_traceback(file=sys.stderr, all_threads=True)


class Scan:
    """At most `seconds` for the reading of one connection, and one such reading at a time: Store.search. 25 Dec 2026, 06:25-07:38 UTC: an assistant's
    program sent its searches in bursts, OpenSearch did not answer fifteen of them in time, and each went on as a search of the records file, which
    takes 15 seconds of the processor for a rare pair of words and minutes for "manager". Together they held the server's share of the processor for
    seventy minutes, until the next upload started it anew: 2,700 job pages drawn in ten minutes instead of 11,000, 556 of 1,458 asked for by
    ChatGPT refused."""

    def __init__(self, seconds=3.0):
        self.seconds, self.one = seconds, threading.Lock()

    @contextlib.contextmanager
    def of(self, con, wait=0.0, seconds=0.0):
        if not (self.one.acquire(timeout=wait) if wait else self.one.acquire(blocking=False)): raise Busy("another search of the records file is running")
        end = time.monotonic() + (seconds or self.seconds)
        con.set_progress_handler(lambda: time.monotonic() > end, 5000)
        try:
            yield con
        except sqlite3.OperationalError as err:
            if "interrupt" in str(err): raise Busy("the search of the records file takes too long") from err
            raise
        finally:
            con.set_progress_handler(None, 0)
            self.one.release()


class Readers:
    """Read-only connections to one records file, lent to the requests that only read rows: a search, the records it names, the row of a
    job page, the newest jobs. SQLite lets any number of readers in at once, so none of them waits for a page being drawn (26 Nov 2026:
    /api/search waited behind the job pages' lock and failed with them). A few connections are kept for the next request; when the
    hourly upload brings a new file, the set of the old one is retired and each of its connections closes when it is given back."""
    KEEP = 6

    def __init__(self, path):
        self.path, self.free, self.lock, self.retired = path, [], threading.Lock(), False

    @contextlib.contextmanager
    def borrow(self):
        with self.lock:
            con = self.free.pop() if self.free else None
        if con is None:
            con = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, check_same_thread=False)
            con.execute("PRAGMA cache_size = -512")      # 512 KB of pages each (SQLite's default is 2 MB): serve.py lives under a 1 GB limit
        try:
            yield con
        finally:
            with self.lock:
                if not self.retired and len(self.free) < self.KEEP: self.free.append(con); con = None
            if con is not None: con.close()

    def retire(self):
        with self.lock:
            self.retired, old, self.free = True, self.free, []
        for c in old: c.close()


SCAN = Scan()
MANY, SOME = 1000, 300        # Store.search: a search with more matches than MANY reads only the newest SOME of them


def _scan_test():
    con, s = sqlite3.connect(":memory:"), Scan(0.05)
    long_ = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 200000000) SELECT COUNT(*) FROM n"
    for _ in range(2):                   # stopped in time, and the next one is let in
        t = time.monotonic()
        try:
            with s.of(con): con.execute(long_).fetchone()
            raise AssertionError("not stopped")
        except Busy: assert time.monotonic() - t < 5
    with s.of(con):
        assert con.execute("SELECT 1").fetchone() == (1,)
        try:
            with s.of(con): raise AssertionError("two at once")
        except Busy: pass
    time.sleep(0.06); assert con.execute("SELECT COUNT(*) FROM (WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 20000) SELECT i FROM n)").fetchone() == (20000,)
    con.close()


_scan_test()


class Pages:
    """Finished job pages, kept TTL seconds and at most MAX bytes in all, by slug and the records file they were drawn from: a crawler that
    comes back, our own checks and a link shared in a chat ask for the same page within minutes, and nginx keeps a copy only per exact
    address (a page asked with ?utm_source=... or any other query is drawn again). The oldest go first when it is full."""
    TTL, MAX = 90, 24 << 20

    def __init__(self):
        self.d, self.size, self.lock, self.hits, self.misses = collections.OrderedDict(), 0, threading.Lock(), 0, 0

    def get(self, key):
        with self.lock:
            hit = self.d.get(key)
            if hit and time.monotonic() - hit[0] < self.TTL:
                self.d.move_to_end(key); self.hits += 1
                return hit[1]
            if hit:
                del self.d[key]; self.size -= len(hit[1])
            self.misses += 1
            return None

    def put(self, key, data):
        if len(data) > self.MAX // 16: return               # a page over 1.5 MB is not kept: it would push out a hundred others
        with self.lock:
            old = self.d.pop(key, None)
            if old: self.size -= len(old[1])
            self.d[key] = (time.monotonic(), data); self.size += len(data)
            while self.size > self.MAX:
                _, (_, gone) = self.d.popitem(last=False); self.size -= len(gone)


class Store:
    """Reads data/jobs.db and builds job pages from it. When the hourly build puts a new file in place, the store reads it in the
    background while the old one keeps answering (Store._load), then swaps the two in a moment."""

    def __init__(self, path, b, live=False):
        self.path, self.b, self.live = Path(path), b, live
        self.lock = Guard()                      # the drawing of a page: job_page() reads and sets the build module's globals
        self.loading = threading.Lock()          # one reading of a new file at a time
        self.stamp, self.looked, self.con, self.readers, self.when = None, 0.0, None, None, {}
        self.pages = Pages()

    def _fresh(self):
        if self.con is not None and time.monotonic() - self.looked < 20: return
        self.looked = time.monotonic()
        try:
            st = self.path.stat().st_mtime_ns
        except OSError:
            if self.con is not None: return      # the file is being put in place: the one already open answers
            raise
        if st == self.stamp: return
        if self.con is None:                     # the first opening: every request waits for it
            with self.loading:
                if self.con is None: self._load(st)
            return
        if not self.loading.acquire(blocking=False): return     # another request is reading the new file; the old one answers meanwhile
        try:
            if st != self.stamp: self._load(st)
        finally:
            self.loading.release()

    def _load(self, st):
        """Read a new records file (its shared data and the cards of the similar jobs) without the page lock, then put it in place of
        the old one under the lock, in well under a millisecond. Until 27 Nov 2026 the reading itself held the lock: every job page
        and search waited for it after each hourly upload."""
        con = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, check_same_thread=False)
        ctx = {k: json.loads(v) for k, v in con.execute("SELECT k, v FROM ctx")}
        tup = lambda k: tuple(k.split(SEP))
        want = sorted({s for xs in ctx["sim_cat"].values() for s in xs})        # a dozen jobs for each field: these few stay in memory
        cards = {}
        for i in range(0, len(want), 900):                      # the similar jobs are shown as cards, which need the record without the text
            part = want[i:i + 900]
            cards.update((s, json.loads(r)) for s, r in con.execute(f"SELECT slug, rec FROM jobs WHERE slug IN ({','.join('?' * len(part))})", part))
        new = {"SIM": {"cat": {c: [cards[s] for s in xs if s in cards] for c, xs in ctx["sim_cat"].items()},
                       "comp": Cards(con, {tup(k): xs for k, xs in ctx.pop("sim_comp").items()}), "role": Places(con), "near": Near(con)},
               "CHURN": set(ctx.get("churn", ())),      # absent in a store built before 21 Dec 2026
               "OPEN": collections.Counter(ctx["open"]), "FACT": ctx["fact"], "CATMED": ctx["catmed"], "CLOSE_DAYS": ctx["close_days"],
               "CO_CLOSE": {c: tuple(v) for c, v in ctx.get("co_close", {}).items()},   # how long each employer's closed roles stayed open (absent before 21 Nov)
               "TB": ctx.get("tb", {}),                 # the employers' trust marks (absent in a store built before 15 Nov)
               "EST": {tup(k): v for k, v in ctx["est"].items()},
               "REPOST": {tup(k): v for k, v in ctx["repost"].items()},
               "PERK_OK": set(ctx["perk_ok"]),
               "V": ctx["v"],                           # the stylesheet and scripts the pages link to are the ones built with the records
               "HMED": ctx.get("hmed", {})}
        count = con.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        when = {"now": ctx["now"], "today": ctx["today"]}       # only these are read later; the rest of ctx is let go here
        b = self.b
        try:
            guard = self.lock if self.con is not None else contextlib.nullcontext()
            with guard:
                for k, v in new.items(): setattr(b, k, v)
                b.ALL_OPEN[0] = ctx.get("all_open", 0)          # absent in a store built before 25 Nov 2026
                if hasattr(b, "FACTS"):                          # absent in a store built before 27 Nov 2026: no figure rather than an old one
                    b.FACTS.clear(); b.FACTS.update(ctx.get("facts") or {})
                if hasattr(b, "FAM"):                            # absent in a store built before 26 Nov 2026: no estimate rather than the old one
                    b.FAM.clear(); b.FAM.update(ctx.get("fam") or {})
                if hasattr(b, "EMP_FAM"):                        # absent in a store built before 22 Dec 2026: the median of the employers only
                    b.EMP_FAM.clear(); b.EMP_FAM.update(ctx.get("emp_fam") or {})
                if hasattr(b, "MORE_OK"):                        # the pages the "More on this work" row may link (absent before 22 Dec 2026: no row)
                    b.MORE_OK.clear(); b.MORE_OK.update(ctx.get("more_ok") or ())
                    b.ROLE_N.clear(); b.ROLE_N.update(ctx.get("role_n") or {})
                if hasattr(b, "same_as"):                        # the links to the page that keeps each search, as the build had them
                    b.CAT_HOME.clear(); b.CAT_HOME_RX[0] = None; b.CAT_HOME_PRE[0] = ()     # absent in a store built before 26 Nov 2026: none
                    for src_, dst_ in sorted((ctx.get("cat_home") or {}).items()):
                        if src_ and dst_: b.same_as(src_, dst_)
                old, old_readers = self.con, self.readers
                self.con, self.when, self.stamp, self.count, self.readers = con, when, st, count, Readers(self.path)
        except Busy:                                             # pages are being drawn without pause: try again at the next request
            con.close(); self.looked = 0.0
            return
        if old_readers is not None: old_readers.retire()
        if old is not None: old.close()

    @contextlib.contextmanager
    def reading(self):
        """A read-only connection to the current records file, without the page lock."""
        self._fresh()
        with self.readers.borrow() as con:
            yield con

    def slugs(self):
        with self.reading() as con:
            return {s for (s,) in con.execute("SELECT slug FROM jobs")}

    def search(self, q, remote=False, limit=20, offset=0):
        """Open jobs that have every word of q, best first: the title counts most, the text of the posting least. The last word also
        matches as the start of a word, so "devo" finds "DevOps" while it is being typed. Returns (total, [records])."""
        words = WORD.findall(spell(q).lower())[:12]
        if "remote" in words:                                   # "kubernetes remote": the remote filter, not a word to find in the text
            remote, words = True, [w for w in words if w != "remote"]
        words = [w for w in words if w not in SKIP]
        if not words: return 0, []
        last = words[-1]
        match = " ".join(f'"{w}"' for w in words) + ("*" if last.isalpha() and len(last) >= 3 else "")
        where = "jobs_fts MATCH ? AND j.active = 1" + (" AND json_extract(j.rec, '$.remote')" if remote else "")
        limit, offset = max(1, min(int(limit), 50)), max(0, min(int(offset), 1000))
        with self.reading() as con, SCAN.of(con, wait=1.5):
            # CROSS JOIN: the words first, then the jobs they name. Left to choose, SQLite counted by going through all 900,000 open jobs, asking of each whether it
            # has the words (1 Jan 2027: "forklift boise", 39 jobs, was stopped after three seconds; in this order it takes a hundredth).
            # a common word ("nurse": 83,000 postings) cannot be counted and ranked in the time there is (1 Jan 2027: every such search was refused for three
            # days while OpenSearch was down): the newest SOME of its matches, those with every word in the title first; the total is of these
            if con.execute("SELECT COUNT(*) FROM (SELECT 1 FROM jobs_fts WHERE jobs_fts MATCH ? LIMIT ?)", (match, MANY)).fetchone()[0] >= MANY:
                few = []
                try:
                    for rec in self._newest(con, "title : (" + match.replace('" "', '" AND "') + ")", SOME, remote): few.append(rec)
                    if len(few) < SOME:
                        for rec in self._newest(con, match, SOME, remote): few.append(rec)
                except sqlite3.OperationalError as err:              # out of time (Scan): what was found is the answer
                    if not few or "interrupt" not in str(err): raise
                rows = list({r["slug"]: r for r in few}.values())[:SOME]
                return len(rows), rows[offset:offset + limit]
            total = con.execute(f"SELECT COUNT(*) FROM jobs_fts CROSS JOIN jobs j ON j.rowid = jobs_fts.rowid WHERE {where}", (match,)).fetchone()[0]
            rows = con.execute(f"SELECT j.rec FROM jobs_fts CROSS JOIN jobs j ON j.rowid = jobs_fts.rowid WHERE {where} ORDER BY {RANK} LIMIT ? OFFSET ?",
                               (match, limit, offset)).fetchall()
        return total, [json.loads(r) for (r,) in rows]

    spell = staticmethod(spell)

    def _newest(self, con, match, n, remote=False, cats=()):
        """"+": no index for these tests, the rows are to be read from the last one back."""
        src = "jobs_fts CROSS JOIN jobs j ON j.rowid = jobs_fts.rowid" if match else "jobs j"
        where = ("jobs_fts MATCH ? AND " if match else "") + "+j.active = 1" + (f" AND +j.cat IN ({','.join('?' * len(cats))})" if cats else "") + (" AND json_extract(j.rec, '$.remote')" if remote else "")
        for (r,) in con.execute(f"SELECT j.rec FROM {src} WHERE {where} ORDER BY {'jobs_fts' if match else 'j'}.rowid DESC LIMIT ?", ([match] if match else []) + [*cats, n]):
            yield json.loads(r)

    def newest_match(self, match, n, until, remote=False, cats=()):
        """(the open jobs last added to the records file that match this request of the words index ("" for any), at most n; whether these are all): read one
        by one from the end, so a word that stands in half the postings costs no more than a rare one (spare_search.py). What was found by `until` is the
        answer; Busy only when that is nothing."""
        left, out = until - time.monotonic(), []
        if left <= 0.1: raise Busy("no time left to search the records file")
        try:
            with self.reading() as con, SCAN.of(con, wait=left / 2, seconds=left):
                for rec in self._newest(con, match, n, remote, cats): out.append(rec)
        except Busy:
            if not out: raise
            return out, False
        return out, len(out) < n

    def records(self, slugs):
        """The stored records of these jobs, in the order given (a slug with no record is skipped)."""
        if not slugs: return []
        with self.reading() as con:
            got = {s: json.loads(r) for s, r in con.execute(f"SELECT slug, rec FROM jobs WHERE slug IN ({','.join('?' * len(slugs))})", list(slugs))}
        return [got[s] for s in slugs if s in got]

    def cards(self, hits, until=None):
        """The rows of a list, [HTML], for the search engine's hits [(its _source, other postings of the role)], as a list page draws them
        (build.card), as of now. A job live.py found since the last upload is read from its store; one that has closed since the index
        was loaded is left out. The duties line is the index's own (sum): build.duty() keeps every line it has read, for a build.
        until: the moment (time.monotonic()) by which the rows are needed; Busy when the page lock is not free by then."""
        if not hits: return []
        if until and time.monotonic() > until: raise Busy("no time left to read the rows")
        got = {j["slug"]: j for j in self.records([h["slug"] for h, _ in hits])}
        for h, _ in hits:
            if h["slug"] in got: continue
            if until and time.monotonic() > until - 0.5: raise Busy("no time left to read the rows")          # drawing them takes the rest
            if j := self.record(h["slug"]): got[h["slug"]] = j
        with self.lock.by(until) if until else self.lock:
            b = self.b
            if self.live: b.NOW, b.TODAY = int(time.time()), datetime.date.today().isoformat()
            else: b.NOW, b.TODAY = self.when["now"], self.when["today"]
            out, was = [], b.DUTY
            b.DUTY = {h["slug"]: h.get("sum") or "" for h, _ in hits}
            try:
                for h, extra in hits:
                    j = got.get(h["slug"])
                    if j and j.get("active"): out.append(b.card(j, extra, True))
            finally:
                b.DUTY = was
        return out

    def moved(self, slug):
        """The address a job has now, for one that is no longer a job's, or None: a copy the build left out hands over to the posting it
        copies (table moved of the records file, build.MOVED_JOB; 27 Nov 2026, Search Console found such addresses answering 404), and a
        job first published live under one address keeps the one the hourly record gave it (live.py's table moved)."""
        try:
            with self.reading() as con:
                got = con.execute("SELECT to_slug FROM moved WHERE slug = ?", (slug,)).fetchone()
            if got: return got[0]
        except sqlite3.Error:                    # a records file written before 27 Nov 2026 has no such table
            pass
        got = live_row("SELECT to_slug FROM moved WHERE slug = ?", (slug,))
        return got[0][0] if got else None

    def latest(self, limit=30):
        """The newest open jobs, those found live first: [record], newest first by the time we first saw them."""
        now = int(time.time())
        rows = [json.loads(r) for (r,) in (live_row("SELECT rec FROM live WHERE closed = '' ORDER BY seen_at DESC LIMIT ?", (limit,)) or [])]
        rows = [r for r in rows if not r.get("closed_only")]
        with self.reading() as con:
            rows += [json.loads(r) for (r,) in con.execute("SELECT rec FROM jobs WHERE active = 1 ORDER BY first_seen DESC, rowid DESC LIMIT ?", (limit,))]
        # newest posting first; a job we only now noticed but posted in August is not "new". A posting time ahead of the clock counts as now
        rows.sort(key=lambda r: (min(r.get("ts") or 0, now), r.get("first_seen_at") or ""), reverse=True)
        seen, out = set(), []
        for r in rows:
            if r["slug"] not in seen: seen.add(r["slug"]); out.append(r)
        return out[:limit]

    def record(self, slug):
        """One job as stored, with its text, or None. Like page(): a job live.py found after the last upload is read from the live
        store, and one live.py saw leave its board is closed now (2 Dec 2026: get_job on /mcp and the apps answered "no such job" for
        most of the newest jobs, whose pages opened)."""
        live = live_row("SELECT rec, descr, closed FROM live WHERE slug = ?", (slug,)) if slug else None
        with self.reading() as con:
            row = con.execute("SELECT rec, descr FROM jobs WHERE slug = ?", (slug,)).fetchone()
        if row is None and live and not json.loads(live[0][0]).get("closed_only"):
            row = live[0][:2]
        if row is None: return None
        j = json.loads(row[0])
        text = row[1] or (texts.get(j.get("id")) if self.live else "")
        if text: j["desc"] = text
        if live and live_closed(live[0][2], j) and j.get("active"):
            j.update(active=False, closed=live[0][2])
        return j

    def page_bytes(self, slug):
        """page() as UTF-8, kept for a moment (Pages): (bytes or None, whether it came from the copy kept, milliseconds it took to draw)."""
        self._fresh()
        key = (slug, self.stamp)
        got = self.pages.get(key)
        if got is not None: return got, True, 0.0
        t0 = time.perf_counter()
        html_ = self.page(slug)
        ms = (time.perf_counter() - t0) * 1000
        if html_ is None: return None, False, ms
        data = html_.encode("utf-8")
        self.pages.put(key, data)
        return data, False, ms

    def _read_on(self, j):
        """When live.py last read the job's board to the end, in seconds since 1970 (0: it has not, or this is no live server), stamped on the
        record when that is later than the reading it carries."""
        if not (self.live and j.get("active") and not j.get("tg")): return 0
        # live.py read the company's whole board later than the hourly record did, and this job was on it (one that had left it
        # would be closed just above): "Last checked" is that day, not the day of the last full rebuild
        was = self.b.CO_WAS.get(j.get("company"), [])
        own = [n for n in was if f"-{self.b.slugify(n)}-" in str(j.get("id"))]          # of an employer's several boards, the job's own
        at = live_checked_at("" if own else j.get("company"), own or was)
        try:
            day = datetime.date.fromtimestamp(at).isoformat() if at else ""
        except (ValueError, OverflowError, OSError):
            day = ""
        if day > str(j.get("last_seen") or ""): j["last_seen"] = day
        # and the time of that reading, which the page shows as "checked 12 minutes ago" (teardown, 26 Nov 2026)
        if at and datetime.datetime.fromtimestamp(at, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") > str(j.get("checked_at") or ""):
            j["checked_at"] = datetime.datetime.fromtimestamp(at, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return at

    def shut(self, slugs):
        """Those of the jobs that live.py saw close in the last two weeks and that no later reading found open again (live_gone, live_closed)."""
        gone = live_gone() if slugs else {}
        some = [s for s in slugs if gone.get(s)]
        if not some: return set()
        kept = {j["slug"]: j for j in self.records(some)}
        return {s for s in some if s not in kept or live_closed(gone[s], kept[s])}

    def told(self, slugs):
        """[(record, the day it was last found on its employer's list when that is long ago, else "")] of these jobs, in the order given, for an
        assistant (serve.mcp_call): a job found live is read from the live store, a closed one is left out, and the day of the last
        reading is the one its page shows (23 Dec 2026: the connector gave the day of the last rebuild)."""
        got, out = {j["slug"]: j for j in self.records(slugs)}, []
        for s in slugs:
            j = self.record(s) if s not in got or live_row("SELECT 1 FROM live WHERE slug = ? AND closed != ''", (s,)) else got[s]
            if not j or not j.get("active"): continue
            at = self._read_on(j)
            with self.lock:
                b = self.b
                if self.live: b.NOW, b.TODAY = int(time.time()), datetime.date.today().isoformat()
                else: b.NOW, b.TODAY = self.when["now"], self.when["today"]
                b.READ_AT = {j.get("company"): at} if at else {}
                out.append((j, b.unseen_since(j)))
        return out

    def read_days(self, srcs):
        """The rows of a list with "ck" (the day a job was last found on its employer's list, 20261217) raised to the day live.py last read the employer's
        whole board, as the job's own page shows it. The index knows the day of the last rebuild alone (a visitor's walk, 24 Dec 2026: My jobs said
        "On the employer's list on Dec 9", the page "Checked Dec 17")."""
        at = {}
        for s in srcs if self.live else ():
            co = s.get("company") or ""
            if not s.get("ck") or not co or self.b.CO_WAS.get(co): continue        # an employer of several boards: which of them held the job is not known here
            if co not in at: at[co] = live_checked_at(co)
            if at[co]: s["ck"] = max(int(s["ck"]), int(time.strftime("%Y%m%d", time.gmtime(at[co]))))
        return srcs

    def page(self, slug):
        """The finished HTML of a job page, or None when there is no such job.

        Built as of the build that wrote the records (records_test.py compares it with that build's file), or, for a live server, as of
        now: the age of a posting and "posted 20 minutes ago" are then right when the page is opened, not when the site was built.
        Everything that is read (the record, the live store, the kept text) is read before the page lock is taken; only the drawing
        holds it."""
        live = live_row("SELECT rec, descr, closed FROM live WHERE slug = ?", (slug,)) if slug else None
        with self.reading() as con:
            row = con.execute("SELECT rec, descr FROM jobs WHERE slug = ?", (slug,)).fetchone()
        if row is None and live and not json.loads(live[0][0]).get("closed_only"):
            row = live[0][:2]                           # a job live.py found after the last upload
        if row is None: return None
        j = json.loads(row[0])
        # the record's own text, else on our server the one texts.py kept (the record keeps texts of recent postings only)
        text = row[1] or (texts.get(j.get("id")) if self.live else "")
        if text: j["desc"] = text
        if live and live_closed(live[0][2], j) and j.get("active"):      # live.py saw it leave its board: closed now, not at the next upload
            j.update(active=False, closed=live[0][2])
        at = self._read_on(j)
        down, back = (live_down(), live_back()) if self.live else ({}, {})
        gone = live_gone() if self.live else {}
        with self.lock:
            b, out = self.b, {}
            if self.live:
                b.NOW = int(time.time())
                b.TODAY = datetime.date.today().isoformat()
                b.VALID_TO = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
                b.DOWN, b.BACK, b.READ_AT = down, back, {j.get("company"): at}      # the note on a job whose employer's site is offline (build.down_note)
                b.GONE = lambda x: live_closed(gone.get(x.get("slug")), x)
            else:
                b.NOW, b.TODAY = self.when["now"], self.when["today"]
                b.VALID_TO = (datetime.date.fromisoformat(b.TODAY) + datetime.timedelta(days=30)).isoformat()
                b.DOWN = b.known_outages()
            if hasattr(b, "STALE_DAY"):                  # "Hiring now" or "Posted Jan 2023" as of the day the page is drawn (build.stale)
                b.STALE_DAY = (datetime.date.fromisoformat(b.TODAY) - datetime.timedelta(days=b.LONG_OPEN)).isoformat()
            keep = b.write
            b.write = lambda path, content, sitemap=True: out.__setitem__("html", b.finish_html(content) if hasattr(b, "finish_html") else content)       # page() hands the page to write(); keep it instead, with the same last touches
            try:
                b.job_page(j, {})
            finally:
                b.write = keep
            return out.get("html")
