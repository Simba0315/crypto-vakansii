"""The full text of every open job, kept on our server (texts.db, beside live.db), so that every job page can carry Google's job markup.

Why (owner, 19 Nov 2026: "every job should have the markup"): Google shows a job in its job search only when the page's JobPosting
markup holds the whole description, "a complete representation of the job"; build.job_page() leaves the markup out when it has only
the opening lines. The hourly collection on GitHub keeps the text only of postings published in the last 14 days (collect.DESC_SINCE),
because with every text data/jobs.json would pass GitHub's limit of 100 MB for one file. On 19 Nov 2026 that left 271,724 of the
398,621 open jobs on the server without their text, so without the markup.

So the server keeps the texts itself, and nothing about the hourly collection changes:
- every text the hourly record brings is copied here before it can drop out of the record (Keeper.take_from, at each upload);
- live.py reads the same boards around the clock. For a job the site has whose text is not here, it reads the text too and keeps it
  here: on Greenhouse, Ashby, Lever, Workable, Recruitee, Teamtailor and Personio the text comes with the board's list (no extra
  request); on Workday and SmartRecruiters it costs one request a posting, so only a few each read of a board (live.TEXTS_SLOW);
- records.Store builds a job page with the text from here when its record has none.
A text is stored compressed (zlib, about a quarter of its size). The texts of jobs closed more than KEEP_CLOSED days ago are dropped.

    python3 texts.py --test          checks this file on a temporary database
"""
import datetime, os, sqlite3, sys, threading, time, zlib
from pathlib import Path

ROOT = Path(__file__).parent
DB = Path(os.environ.get("HRN_TEXTS_DB") or ROOT.parent / "texts.db")
KEEP_CLOSED = 60
PARTS = 8                # take_edits: the record is compared in so many parts, one at each upload
# octet_length() gives the length of a stored value without reading the value (SQLite 3.43 and later; our server has 3.45)
BYTES = "octet_length" if sqlite3.sqlite_version_info >= (3, 43) else "length"
SCHEMA = """
CREATE TABLE IF NOT EXISTS texts (id TEXT PRIMARY KEY, company TEXT NOT NULL, body BLOB NOT NULL, at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS texts_company ON texts (company);
CREATE TABLE IF NOT EXISTS seen (id TEXT PRIMARY KEY, at TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
"""

_lock, _con = threading.Lock(), None


def get(jid, db=None):
    """The kept text of one job, or "" (also where no texts are kept: a build on GitHub, a laptop). db: another file, for the test."""
    global _con
    path = db or DB
    if not jid or not path.exists(): return ""
    if db:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try: row = con.execute("SELECT body FROM texts WHERE id = ?", (jid,)).fetchone()
        finally: con.close()
    else:
        with _lock:
            try:
                if _con is None: _con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
                row = _con.execute("SELECT body FROM texts WHERE id = ?", (jid,)).fetchone()
            except sqlite3.Error:
                _con = None
                return ""
    return zlib.decompress(row[0]).decode() if row else ""


def has_brief(con):
    """Does this data/jobs.db have the narrow table live.py starts from (records.brief)?"""
    return bool(con.execute("SELECT 1 FROM sqlite_master WHERE name = 'brief'").fetchone())


class Keeper:
    """The writing side, used by live.py (one thread)."""

    def __init__(self, path=None):
        self.con = sqlite3.connect(str(path or DB), isolation_level=None)
        self.con.execute("PRAGMA journal_mode=WAL")
        self.con.execute("PRAGMA journal_size_limit=134217728")      # one large write left a log of 3 GB beside the base for good (23 Dec 2026)
        # Not every write waits for the disk: a text lost to a power cut is read again from its board. (19 Nov 2026: each text written
        # as its own waited-for transaction made a board of 500 texts take seconds, and live.py's loop stood still meanwhile.)
        self.con.execute("PRAGMA synchronous=NORMAL")
        self.con.execute("PRAGMA journal_size_limit=67108864")    # the write-ahead file goes back to 64 MB once its rows are in the store (23 Dec 2026: 3 GB)
        self.con.executescript(SCHEMA)

    def have(self, company):
        """The ids of one company's jobs whose text is kept."""
        return {i for (i,) in self.con.execute("SELECT id FROM texts WHERE company = ?", (company,))}

    def put(self, jid, company, text):
        if not jid or not text: return
        today = datetime.date.today().isoformat()
        self.con.execute("INSERT OR REPLACE INTO texts VALUES (?, ?, ?, ?)", (jid, company, zlib.compress(text.encode(), 6), today))
        self.con.execute("INSERT OR REPLACE INTO seen VALUES (?, ?)", (jid, today))

    def put_many(self, rows):
        """[(id, company, text)] in one transaction: what one read of a board brought. Returns how many were new or changed."""
        rows = [(jid, company, zlib.compress(text.encode(), 6)) for jid, company, text in rows if jid and text]
        # most of the texts read again are as they were (live.TEXTS_AGAIN): only what is new or changed is written
        kept = {}
        for i in range(0, len(rows), 500):
            part = [r[0] for r in rows[i:i + 500]]
            kept.update(self.con.execute(f"SELECT id, body FROM texts WHERE id IN ({','.join('?' * len(part))})", part))
        same = [r[0] for r in rows if kept.get(r[0]) == r[2]]
        rows = [r for r in rows if kept.get(r[0]) != r[2]]
        day = datetime.date.today(); today, week = day.isoformat(), (day - datetime.timedelta(days=7)).isoformat()
        if same: self.con.executemany("UPDATE seen SET at = ? WHERE id = ? AND at < ?", [(today, jid, week) for jid in same])          # still there, so still needed
        if not rows: return 0
        self.con.execute("BEGIN")
        try:
            self.con.executemany("INSERT OR REPLACE INTO texts VALUES (?, ?, ?, ?)",
                                 [(jid, company, body, today) for jid, company, body in rows])
            self.con.executemany("INSERT OR REPLACE INTO seen VALUES (?, ?)", [(jid, today) for jid, _, _ in rows])
            self.con.execute("COMMIT")
        except BaseException:
            self.con.execute("ROLLBACK")
            raise
        return len(rows)

    def take_from(self, jobs_db):
        """Copy the texts an hourly record (data/jobs.db) holds and this store does not yet. The first time every text; then only those
        of jobs first seen in the last three days, the only ones that can be new (reading every text of the record takes a minute).
        Returns how many were copied."""
        since = self.con.execute("SELECT v FROM meta WHERE k = 'copied'").fetchone()
        since = (datetime.date.fromisoformat(since[0]) - datetime.timedelta(days=3)).isoformat() if since else ""
        src = sqlite3.connect(f"file:{jobs_db}?mode=ro", uri=True)
        try:
            rows = src.execute("SELECT slug, id FROM brief WHERE first_seen >= ? AND NOT bare" if has_brief(src)
                               else f"SELECT slug, id FROM jobs WHERE first_seen >= ? AND {BYTES}(descr) > 0", (since,)).fetchall()
            n = 0
            for i in range(0, len(rows), 500):
                part = rows[i:i + 500]
                have = {x for (x,) in self.con.execute(f"SELECT id FROM texts WHERE id IN ({','.join('?' * len(part))})", [jid for _, jid in part])}
                want = [slug for slug, jid in part if jid not in have]
                if not want: continue
                self.con.execute("BEGIN")
                for jid, company, descr in src.execute(f"SELECT id, company, descr FROM jobs WHERE slug IN ({','.join('?' * len(want))})", want):
                    self.put(jid, company, descr); n += 1
                self.con.execute("COMMIT")
        finally:
            src.close()
        self.con.execute("INSERT OR REPLACE INTO meta VALUES ('copied', ?)", (datetime.date.today().isoformat(),))
        return n

    def take_edits(self, jobs_db, rest=0.05):
        """The record's own texts (postings of the last two weeks, read again whenever their employer edits them) against the kept ones: a text that
        changed is written over the kept one, which is the text the page shows once the record drops its own. One part in PARTS of the record at each upload,
        so the whole record in a day or two; rest: seconds of quiet after each thousand rows. A text cut by the record (collect.clean_html) is left out. Returns how many were changed."""
        part = int((self.con.execute("SELECT v FROM meta WHERE k = 'edits'").fetchone() or ("0",))[0]) % PARTS
        src, n = sqlite3.connect(f"file:{jobs_db}?mode=ro", uri=True), 0
        try:
            last = src.execute("SELECT max(rowid) FROM jobs").fetchone()[0] or 0
            a, b = last * part // PARTS + 1, last * (part + 1) // PARTS
            for i in range(a, b + 1, 1000):
                rows = src.execute(f"SELECT id, company, descr FROM jobs WHERE rowid BETWEEN ? AND ? AND active = 1 AND {BYTES}(descr) BETWEEN 1 AND 11500",
                                   (i, min(b, i + 999))).fetchall()
                n += self.put_many(rows)
                time.sleep(rest)
        finally:
            src.close()
        self.con.execute("INSERT OR REPLACE INTO meta VALUES ('edits', ?)", (str(part + 1),))
        return n

    def pruned_on(self):
        """The day of the last prune(), kept in the store: this program starts again at every upload."""
        return (self.con.execute("SELECT v FROM meta WHERE k = 'pruned'").fetchone() or ("",))[0]

    def prune(self, open_ids):
        """Once a day: the jobs still open (open_ids: the record's and the live store's) are marked as seen today, and the texts of
        jobs not seen open for KEEP_CLOSED days are dropped. Returns how many were dropped.

        The marks have a table of their own (24 Dec 2026). In the row of the text they stood behind its body, so asking 900,000 jobs for the day of their mark read
        the whole store of 4 GB, over seven minutes at every start of live.py, in which no board was read. A text not marked yet counts as seen today."""
        day = lambda back: (datetime.date.today() - datetime.timedelta(days=back)).isoformat()
        c = self.con
        c.execute("CREATE TEMP TABLE IF NOT EXISTS still (id TEXT PRIMARY KEY) WITHOUT ROWID")
        c.execute("BEGIN")
        try:
            c.execute("DELETE FROM still")
            c.executemany("INSERT OR IGNORE INTO still VALUES (?)", ((i,) for i in open_ids))
            c.execute("INSERT OR IGNORE INTO seen SELECT id, ? FROM texts", (day(0),))
            c.execute("UPDATE seen SET at = ? WHERE at < ? AND id IN (SELECT id FROM still)", (day(0), day(2)))          # a mark is written again after three days, not every day
            gone = [i for (i,) in c.execute("SELECT id FROM seen WHERE at < ?", (day(KEEP_CLOSED),))]
            n = sum(c.execute("DELETE FROM texts WHERE id = ?", (i,)).rowcount for i in gone)
            c.execute("DELETE FROM seen WHERE at < ?", (day(KEEP_CLOSED),))
            c.execute("DELETE FROM still")
            c.execute("INSERT OR REPLACE INTO meta VALUES ('pruned', ?)", (day(0),))
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        return n

    def count(self):
        return self.con.execute("SELECT count(*) FROM texts").fetchone()[0]


def test():
    import tempfile
    d = Path(tempfile.mkdtemp())
    jobs = sqlite3.connect(d / "jobs.db")
    jobs.executescript("CREATE TABLE jobs (slug TEXT PRIMARY KEY, id TEXT NOT NULL, active INTEGER NOT NULL, company TEXT NOT NULL, cat TEXT NOT NULL,"
                       " first_seen TEXT NOT NULL, rec TEXT NOT NULL, descr TEXT NOT NULL)")
    jobs.executemany("INSERT INTO jobs VALUES (?, ?, 1, ?, 'x', ?, '{}', ?)",
                     [("a-acme", "greenhouse-acme-1", "Acme", "2026-11-01", "<p>Build things.</p>" * 50),
                      ("b-acme", "greenhouse-acme-2", "Acme", "2026-11-18", ""),
                      ("c-beta", "lever-beta-3", "Beta", "2026-11-18", "<p>Sell things.</p>")])
    jobs.commit(); jobs.close()
    k = Keeper(d / "texts.db")
    assert k.take_from(d / "jobs.db") == 2 and k.take_from(d / "jobs.db") == 0
    assert k.have("Acme") == {"greenhouse-acme-1"}
    k.put_many([("greenhouse-acme-2", "Acme", "<p>Test things.</p>"), ("", "Acme", "x"), ("y", "Acme", "")])
    assert get("greenhouse-acme-2", d / "texts.db") == "<p>Test things.</p>"
    assert get("greenhouse-acme-1", d / "texts.db") == "<p>Build things.</p>" * 50
    assert get("nope", d / "texts.db") == "" and get("x", d / "none.db") == ""
    # an edited posting: the record's newer text takes the place of the kept one, whichever part of the record it stands in
    jobs = sqlite3.connect(d / "jobs.db")
    jobs.execute("UPDATE jobs SET descr = '<p>Build better things.</p>' WHERE slug = 'a-acme'"); jobs.commit(); jobs.close()
    assert sum(k.take_edits(d / "jobs.db") for _ in range(PARTS)) == 1 and get("greenhouse-acme-1", d / "texts.db") == "<p>Build better things.</p>"
    assert sum(k.take_edits(d / "jobs.db") for _ in range(PARTS)) == 0
    assert k.pruned_on() == "" and k.prune({"lever-beta-3"}) == 0 and k.pruned_on() == datetime.date.today().isoformat() and k.count() == 3          # no mark yet: seen today
    k.con.execute("UPDATE seen SET at = '2020-01-01'")
    assert k.prune({"lever-beta-3", "greenhouse-acme-2"}) == 1 and k.count() == 2 and get("greenhouse-acme-1", d / "texts.db") == ""
    k.con.execute("UPDATE seen SET at = '2020-01-01'"); k.put_many([("lever-beta-3", "Beta", "<p>Sell other things.</p>")]); k.put("greenhouse-acme-2", "Acme", "<p>Test all things.</p>")
    assert k.prune(set()) == 0 and k.count() == 2, "a text written today was dropped for its old mark"
    k.con.execute("UPDATE seen SET at = '2020-01-01'"); assert k.put_many([("lever-beta-3", "Beta", "<p>Sell other things.</p>")]) == 0; k.put("greenhouse-acme-2", "Acme", "<p>Test all things.</p>")
    assert k.prune(set()) == 0 and k.count() == 2, "a text read again as it was, today, was dropped for its old mark"
    assert k.con.execute("SELECT count(*), min(at) FROM seen").fetchone() == (2, datetime.date.today().isoformat())
    print("texts.py: all checks passed")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]: test()
    else: print(f"{Keeper().count():,} texts in {DB}")
