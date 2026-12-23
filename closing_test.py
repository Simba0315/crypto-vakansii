"""Checks for how jobs close and what a job page says about the last check, without the network and without the real stores:
boards that no longer exist (collect.board_gone, collect.close_gone), the day live.py last read a board to the end (live.Live.apply,
table read_ok) and the "Last checked" day a job page takes from it (records.live_checked).

    python3 closing_test.py            must end with "0 failed" (about 15 seconds: it imports live.py, which imports build.py)
    python3 closing_test.py --live     also asks the real hiring systems about a few boards (one request each)
"""
import datetime, os, sys, tempfile, time
from pathlib import Path

TMP = tempfile.mkdtemp(prefix="hrn_closing_test_")
os.environ["HRN_LIVE_DB"], os.environ["HRN_TEXTS_DB"] = os.path.join(TMP, "live.db"), os.path.join(TMP, "texts.db")
os.environ.pop("HRN_OPENSEARCH", None)
sys.path.insert(0, str(Path(__file__).parent))
import collect, net                     # noqa: E402

failed = 0


def ok(cond, what):
    global failed
    if not cond:
        failed += 1
        print("FAILED:", what)


# --- board_gone: what counts as "no such board" ------------------------------------------------------------------------------------
answers = {}
asked = []
real_probe = net.probe


def fake_probe(url, timeout=30, data=None):
    asked.append(url)
    return answers.get(url.split("/")[2], None)


net.probe = fake_probe
collect.ATS_GAP = {}                    # no pauses in the test
for ats, tok, host, got, want in [
    ("greenhouse", "acme", "boards-api.greenhouse.io", (404, "https://boards-api.greenhouse.io/v1/boards/acme/jobs", '{"status":404,"error":"Job not found"}'), True),
    ("greenhouse", "acme", "boards-api.greenhouse.io", (200, "https://boards-api.greenhouse.io/v1/boards/acme/jobs", '{"jobs":[]}'), False),
    ("greenhouse", "acme", "boards-api.greenhouse.io", (403, "https://boards-api.greenhouse.io/v1/boards/acme/jobs", "Forbidden"), False),
    ("greenhouse", "acme", "boards-api.greenhouse.io", (500, "https://boards-api.greenhouse.io/v1/boards/acme/jobs", ""), False),
    ("greenhouse", "acme", "boards-api.greenhouse.io", None, False),
    ("greenhouse", "acme", "boards-api.greenhouse.io", (404, "https://elsewhere.example/oops", ""), False),
    ("ashby", "acme", "api.ashbyhq.com", (404, "https://api.ashbyhq.com/posting-api/job-board/acme", "Not Found"), True),
    ("lever", "acme", "api.lever.co", (404, "https://api.lever.co/v0/postings/acme?mode=json&limit=1", '{"ok":false}'), True),
    ("bamboohr", "acme", "acme.bamboohr.com", (200, "https://www.bamboohr.com/", "<html>"), True),
    ("bamboohr", "acme", "acme.bamboohr.com", (200, "https://acme.bamboohr.com/careers/list", '{"result":[]}'), False),
    ("bamboohr", "acme", "acme.bamboohr.com", (404, "https://acme.bamboohr.com/careers/list", ""), False),
    ("bamboohr", "acme", "acme.bamboohr.com", (200, "https://acme.bamboohr.com/settings/account/expired.php", "<html>"), True),
    ("bamboohr", "acme", "acme.bamboohr.com", (200, "https://acme.bamboohr.com/login.php?r=%2Fsettings%2Faccount%2Fsuspended", "<html>"), True),
    ("bamboohr", "acme", "acme.bamboohr.com", (200, "https://acme.bamboohr.com/login.php?r=%2Fcareers", "<html>"), False),
    ("jazzhr", "acme", "acme.applytojob.com", (200, "https://www.jazzhr.com/job-seekers", "<html>"), True),
    ("jazzhr", "acme", "acme.applytojob.com", (200, "https://acme.applytojob.com/apply", "resumator-jobboard"), False),
    ("paylocity", "0000", "recruiting.paylocity.com", (200, "https://recruiting.paylocity.com/Recruiting/jobs/JobNotFound", "<html>"), True),
    ("paylocity", "0000", "recruiting.paylocity.com", (200, "https://recruiting.paylocity.com/recruiting/jobs/All/0000/jobs", "pageData"), False),
    ("trakstar", "acme", "jsapi.recruiterbox.com", (400, "https://jsapi.recruiterbox.com/v1/openings", '{"client_name": "Invalid client name"}'), True),
    ("trakstar", "acme", "jsapi.recruiterbox.com", (400, "https://jsapi.recruiterbox.com/v1/openings", '{"limit": "bad"}'), False),
    ("workday", "acme.wd5/Careers", "acme.wd5.myworkdayjobs.com", (404, "https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/Careers/jobs",
                                                                  '{"errorCode":"S21","httpStatus":404}'), True),
    ("workday", "acme.wd5/Careers", "acme.wd5.myworkdayjobs.com", (404, "https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/Careers/jobs", "<html>maintenance"), False),
    ("workday", "acme.wd5/Careers", "acme.wd5.myworkdayjobs.com", (503, "https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/Careers/jobs", '{"errorCode":"X"}'), False),
    ("icims", "careers-acme", "careers-acme.icims.com", (404, "https://careers-acme.icims.com/sitemap.xml", "<title>gone: careers-acme.icims.com : dc409</title>"), True),
    ("icims", "careers-acme", "careers-acme.icims.com", (404, "https://careers-acme.icims.com/sitemap.xml", "<title>Not found</title>"), False),
    ("rippling", "acme", "api.rippling.com", (404, "https://api.rippling.com/platform/api/ats/v1/board/acme/jobs", '{"error_code":"RESOURCE_NOT_FOUND"}'), True),
    ("gem", "acme", "api.gem.com", (404, "https://api.gem.com/job_board/v0/acme/job_posts/", '{"code":404}'), True),
]:
    answers.clear(); answers[host] = got
    ok(collect.board_gone({"name": "Acme", "ats": ats, "token": tok}) is want, f"board_gone {ats} {got and got[:2]} -> {want}")
asked.clear()
for src in ({"ats": "teamtailor", "token": "careers.acme.com"}, {"ats": "personio", "token": "jobs.acme.de"}, {"ats": "usajobs", "token": "AF"},
            {"ats": "greenhouse", "token": ""}, {"ats": "greenhouse", "token": "a/b"}, {"ats": "nosuch", "token": "x"}, {}):
    ok(collect.board_gone(src) is False, f"board_gone {src} -> False")
ok(not asked, f"no request for boards without a clear answer ({asked})")
net.probe = real_probe

# --- close_gone: which jobs close -------------------------------------------------------------------------------------------------
TODAY = "2026-11-26"


def job(company, n, seen, **kw):
    return {f"x-{company}-{n}": dict({"company": company, "active": True, "last_seen": seen, "id": f"x-{company}-{n}"}, **kw)}


def setup():
    db = {}
    for n in range(3): db.update(job("Gone", n, "2026-11-16"))
    for n in range(2): db.update(job("Recent", n, "2026-11-25"))                 # failed, but read yesterday: not asked yet
    db.update(job("Alive", 0, "2026-11-20"))                                       # failed long, but its system does not say "gone"
    db.update(job("Gone", 9, "2026-11-10", direct=True))                           # posted here: never closed by a board
    db.update(job("NoDate", 0, None))                                              # no last_seen at all: counts as long unseen
    sources = [{"name": n, "ats": "ashby", "token": n.lower()} for n in ("Gone", "Recent", "Alive", "NoDate", "Fine")]
    open_by_co = {}
    for jid, j in db.items(): open_by_co.setdefault(j["company"], []).append(jid)
    return db, sources, open_by_co


db, sources, open_by_co = setup()
stats = {"failed": ["Gone", "Recent", "Alive", "NoDate", "Renamed"], "closed": 7}
asked = []
n = collect.close_gone(db, sources, list(stats["failed"]), open_by_co, stats, gone=lambda s: asked.append(s["name"]) or s["name"] in ("Gone", "NoDate", "Recent"), today=TODAY)
ok(n == 4, f"4 jobs closed, got {n}")
ok(all(not db[f"x-Gone-{i}"]["active"] and db[f"x-Gone-{i}"]["closed"] == TODAY for i in range(3)), "the gone board's jobs are closed today")
ok(db["x-Gone-9"]["active"], "a job posted here stays open")
ok(all(db[f"x-Recent-{i}"]["active"] for i in range(2)), "a board read in the last GONE_DAYS days is not closed")
ok("Recent" not in asked, "a board read in the last GONE_DAYS days is not even asked")
ok(db["x-Alive-0"]["active"], "a failed board that still exists keeps its jobs")
ok(not db["x-NoDate-0"]["active"], "a job without last_seen counts as long unseen")
ok(stats["failed"] == ["Recent", "Alive", "Renamed"], f"gone boards leave the failed list: {stats['failed']}")
ok(stats["gone"] == ["Gone (3)", "NoDate (1)"], f"stats gone: {stats.get('gone')}")
ok(stats["closed"] == 11, f"closed count added: {stats['closed']}")

# a hiring system that says "no such board" for many boards at once: nothing closes
db = {}
sources = [{"name": f"B{i}", "ats": "greenhouse", "token": f"b{i}"} for i in range(20)]
for i in range(20): db.update(job(f"B{i}", 0, "2026-11-01"))
open_by_co = {j["company"]: [jid] for jid, j in db.items()}
stats = {"failed": [f"B{i}" for i in range(6)], "closed": 0}
n = collect.close_gone(db, sources, list(stats["failed"]), open_by_co, stats, gone=lambda s: True, today=TODAY)
ok(n == 0 and all(j["active"] for j in db.values()) and "gone" not in stats, "a storm of 'no such board' closes nothing")
stats = {"failed": ["B1"], "closed": 0}
ok(collect.close_gone(db, sources, ["B1"], open_by_co, stats, gone=lambda s: True, today=TODAY) == 1, "one gone board among many closes")

# empty and missing data never crash
ok(collect.close_gone({}, [], [], {}, {"failed": [], "closed": 0}, gone=lambda s: True, today=TODAY) == 0, "nothing at all")
ok(collect.close_gone({}, [], ["X"], {"X": ["x-1"]}, {"failed": ["X"]}, gone=lambda s: True, today=TODAY) == 0, "ids not in the record")
ok(collect.close_gone({"x-1": {"company": "X", "active": False}}, [{"name": "X", "ats": "ashby", "token": "x"}], ["X"], {"X": ["x-1"]}, {"failed": ["X"]},
                      gone=lambda s: True, today=TODAY) == 0, "already closed jobs")
st = {"failed": ["X"]}
ok(collect.close_gone({"x-1": {"company": "X", "active": True}}, [{"name": "X", "ats": "ashby", "token": "x"}], ["X"], {"X": ["x-1"]}, st,
                      gone=lambda s: True, today=TODAY) == 1 and st["closed"] == 1, "stats without a closed count")

# --- live.py: a board read to the end is noted (read_ok), and a job page's "Last checked" day comes from it ------------------------------
import live, records                    # noqa: E402
ok(str(live.LIVE_DB).startswith(TMP) and str(records.LIVE_DB).startswith(TMP), "the test uses its own live store")
ok(records.live_checked("Acme") == "", "no live store yet: no day")
lv = live.Live(write=True)
lv.known = {"greenhouse-acme-1": "a-1", "greenhouse-acme-2": "a-2"}
lv.by_co = {"Acme": {"greenhouse-acme-1", "greenhouse-acme-2"}, "Big": {f"greenhouse-big-{i}" for i in range(25)}}
lv.known.update({f"greenhouse-big-{i}": f"b-{i}" for i in range(25)})
src = {"name": "Acme", "ats": "greenhouse", "token": "acme"}
got = lv.apply(src, [{"id": "greenhouse-acme-1", "title": "-", "url": "-"}])
ok(got == (0, 1, 0), f"one job left the board and closed: {got}")
row = lv.con.execute("SELECT company, at FROM read_ok").fetchall()
ok(len(row) == 1 and row[0][0] == "Acme" and abs(row[0][1] - time.time()) < 60, f"read_ok noted for Acme: {row}")
ok(records.live_checked("Acme") == datetime.date.today().isoformat(), f"live_checked gives today: {records.live_checked('Acme')!r}")
ok(records.live_checked("Nobody") == "" and records.live_checked(None) == "", "a company never read: no day")
got = lv.apply({"name": "Big", "ats": "greenhouse", "token": "big"}, [])
ok(got == (0, 0, 0) and records.live_checked("Big") == "", "an empty answer from a board of 25 open jobs closes nothing and is not a check")
lv.con.execute("INSERT OR REPLACE INTO read_ok VALUES ('Odd', 'not a time')")
ok(records.live_checked("Odd") == "", "a bad value in the store gives no day")
dry = live.Live(write=False)
dry.known, dry.by_co = {"greenhouse-c-1": "c-1"}, {"C": {"greenhouse-c-1"}}
dry.apply({"name": "C", "ats": "greenhouse", "token": "c"}, [{"id": "greenhouse-c-1", "title": "-", "url": "-"}])
ok(records.live_checked("C") == "", "a dry run (live.py --once) writes nothing")

# --- live.py reload: a closing noted for a job the new hourly record no longer has must not stop the program -------------------------
import json, sqlite3                     # noqa: E402
jdb = os.path.join(TMP, "jobs.db")
con = sqlite3.connect(jdb)
con.execute("CREATE TABLE jobs (slug TEXT PRIMARY KEY, id TEXT, active INTEGER, company TEXT, cat TEXT, first_seen TEXT, rec TEXT, descr TEXT)")
for jid, slug, act in (("greenhouse-acme-1", "a-1", 1), ("greenhouse-acme-2", "a-2", 1), ("greenhouse-acme-3", "a-3", 0)):
    con.execute("INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?)", (slug, jid, act, "Acme", "engineering", "2026-11-20",
                                                         json.dumps({"title": "Engineer " + slug, "location": "Berlin", "remote": False, "url": "https://x/" + slug}), "<p>t</p>"))
con.commit(); con.close()
live.JOBS_DB = Path(jdb)
lv = live.Live(write=False)
rows = [("greenhouse-old-9", "old-9", "Old", {"slug": "old-9", "id": "greenhouse-old-9", "company": "Old", "closed_only": True}, "2026-11-25"),   # the crash of 25 Nov
        ("greenhouse-acme-2", "a-2", "Acme", {"slug": "a-2", "id": "greenhouse-acme-2", "company": "Acme", "closed_only": True}, "2026-11-25"),  # closed here, open in the record
        ("greenhouse-acme-3", "a-3", "Acme", {"slug": "a-3", "id": "greenhouse-acme-3", "company": "Acme", "closed_only": True}, "2026-11-25"),  # the record closed it too
        ("ashby-new-1", "new-1", "New", {"title": "Designer", "company": "New", "location": "Paris", "remote": True, "url": "https://y/1"}, ""),   # found here
        ("ashby-odd-1", "odd-1", "Odd", "not json", ""), ("ashby-odd-2", "odd-2", "Odd", ["a", "list"], ""),
        # taken before build.junk_reason knew them, and never in the hourly record: open in the search for good until 21 Dec 2026
        ("icims-ars-7", "test-job-do-not-use-ars", "ARS-Rescue Rooter", {"slug": "test-job-do-not-use-ars", "title": "(TEST JOB) DO NOT USE", "company": "ARS-Rescue Rooter", "location": "Austin, TX", "url": "https://z/7"}, ""),
        ("jazzhr-bct-1", "beth-bct", "Business Contract Technologies", {"slug": "beth-bct", "title": "Beth", "company": "Business Contract Technologies", "location": "Remote", "url": "https://z/1"}, ""),
        ("jazzhr-bct-2", "tiffanyknaul-bct", "Business Contract Technologies", {"slug": "tiffanyknaul-bct", "title": "TiffanyKnaul", "company": "Business Contract Technologies", "location": "Remote", "url": "https://z/2"}, ""),
        ("icims-ars-8", "penetration-test-lead-ars", "ARS-Rescue Rooter", {"slug": "penetration-test-lead-ars", "title": "Penetration Test Lead", "company": "ARS-Rescue Rooter", "location": "Austin, TX", "url": "https://z/8"}, "")]
taken_out = []
lv.search_put = lambda rec, descr, closed="": taken_out.append(rec["slug"]) if closed else None
for jid, slug, co, rec, closed in rows:
    lv.con.execute("INSERT INTO live VALUES (?,?,?,?,?,?,?)", (jid, slug, co, rec if isinstance(rec, str) else json.dumps(rec), "", 0, closed))
try:
    did = lv.reload()
except Exception as ex:
    did = f"{type(ex).__name__}: {ex}"
ok(did is True, f"reload with odd live rows works: {did}")
left = {jid for (jid,) in lv.con.execute("SELECT id FROM live")}
ok(left == {"greenhouse-acme-2", "ashby-new-1", "icims-ars-8"}, f"kept: the closing the record has not caught up with, and the jobs found here; got {sorted(left)}")
ok(taken_out == ["test-job-do-not-use-ars", "beth-bct", "tiffanyknaul-bct"], f"test postings and people's names as titles leave the live store and the search; got {taken_out}")
ok("new-1" in lv.slugs and lv.by_co.get("Acme") == {"greenhouse-acme-1", "greenhouse-acme-2"}, "the job found here keeps its address; the record's open jobs are known")
ok(lv.reload() is False, "the same record is not read twice")
asked, real_reason = [], live.build.junk_reason
live.build.junk_reason = lambda r: asked.append(r.get("slug")) or real_reason(r)
os.utime(jdb, ns=(1, 1))
ok(lv.reload() is True and not asked, f"a new record: the live entries are not asked again whether they are jobs; asked {asked}")
live.build.junk_reason = real_reason
# a closing older than the record's own reading of the job is out of date (23 Dec 2026: closed here on 18 Nov, read open by the hourly run
# from 29 Nov on, its page said "closed Nov 18" under "Posted Nov 29" while the sitemaps listed it): dropped at the next upload
con = sqlite3.connect(jdb)
con.execute("UPDATE jobs SET rec = json_set(rec, '$.last_seen', '2026-12-22') WHERE id = 'greenhouse-acme-1'")
con.commit(); con.close()
lv.con.execute("INSERT INTO live VALUES ('greenhouse-acme-1', 'a-1', 'Acme', '{}', '', 0, '2026-11-18')")
os.utime(jdb, ns=(2, 2))
lv.reload()
left = {jid for (jid,) in lv.con.execute("SELECT id FROM live")}
ok(left == {"greenhouse-acme-2", "ashby-new-1", "icims-ars-8"}, f"a closing before the record's last reading of the job goes, one after it stays; got {sorted(left)}")
ok(not records.live_closed("2026-11-18", {"last_seen": "2026-12-22", "first_seen": "2026-11-29"}) and records.live_closed("2026-11-25", {"first_seen": "2026-11-20"}),
   "a job page leaves out a closing older than the record's last reading of the job")

# --- Workday lists it will not give whole (collect.wd_list, 22 Dec 2026) ------------------------------------------------------------
# NVIDIA: 2,675 open jobs, a list that says "total": 2,000 and whose posting 2,001 is its first again; read in parts, one job family each.
import collections                      # noqa: E402


def wd_board(n, cap, fams, no_family=0, fail_at=None):
    """A made-up Workday board of n postings, newest first; any list of it stops at cap and then starts again from its first page."""
    jobs = [{"title": f"Engineer {i}", "externalPath": f"/job/Austin/Engineer_R{i}", "locationsText": "Austin, TX",
             "postedOn": ["Posted Today", "Posted Yesterday"][d] if d < 2 else f"Posted {d}{'+' if d == 30 else ''} Days Ago",
             "fam": None if i < no_family else fams[i % len(fams)], "time": "part" if i % 700 == 1 else "full"}
            for i in range(n) for d in [i * 31 // n]]
    asked = []
    def keep(j, p, v):
        return (j["fam"] == v if p == "jobFamilyGroup" else j["time"] == v if p == "timeType" else
                (v == "office" or int(j["externalPath"].rsplit("R", 1)[1]) % 5 == 0))
    def facets(rows):
        fc, tc = collections.Counter(j["fam"] for j in rows if j["fam"]), collections.Counter(j["time"] for j in rows)
        return [{"facetParameter": "jobFamilyGroup", "values": [{"descriptor": f, "id": f, "count": fc[f]} for f in fams if fc[f]]},
                {"facetParameter": "timeType", "values": [{"descriptor": k, "id": k, "count": c} for k, c in tc.items()]},
                {"facetParameter": "locationMainGroup", "values": [{"facetParameter": "locationHierarchy2", "values": [
                    {"id": "office", "count": len(rows)}, {"id": "remote", "count": sum(1 for j in rows if keep(j, "", "remote"))}]}]}]
    def post(url, data, timeout=30, **k):
        a, off = data["appliedFacets"], data["offset"]
        asked.append((tuple(sorted((p, v[0]) for p, v in a.items())), off))
        if fail_at is not None and len(asked) == fail_at: return None
        rows = [j for j in jobs if all(keep(j, p, v[0]) for p, v in a.items())]
        shown = rows[:cap]
        page = shown[off:off + 20] if off < len(shown) else shown[:20]
        return {"total": len(shown), "jobPostings": [{k: v for k, v in j.items() if k not in ("fam", "time")} for j in page], "facets": facets(rows)}
    return jobs, post, asked


def wd_read(post, first=True):
    d = post("u", {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": ""})
    return collect.wd_list("https://acme.wd5.myworkdayjobs.com/wday/cxs/acme/Ext", "acme.wd5", {}, first=d)


keep_net = collect.post_json, collect.get_json, collect.ATS_GAP, collect.LIST_MAX, collect.DETAILS
collect.ATS_GAP = {}
try:
    jobs, post, asked = wd_board(2675, 2000, ["Engineering", "Sales", "University", "Operations"])
    collect.post_json = post
    got = wd_read(post)
    paths = [x["externalPath"] for x in got[0]]
    ok(got[1] is True and len(paths) == 2675 and len(set(paths)) == 2675, f"a list stopped at 2,000 is read whole in parts: {got[1]}, {len(paths)}")
    ok([collect.wd_age(x["postedOn"]) for x in got[0]] == sorted(collect.wd_age(x["postedOn"]) for x in got[0]), "newest first, as Workday lists them")
    ok({a[0] for a in asked} == {(), (("jobFamilyGroup", "Engineering"),), (("jobFamilyGroup", "Sales"),), (("jobFamilyGroup", "University"),), (("jobFamilyGroup", "Operations"),)},
       f"read by job family, the facet with the fewest parts that need no further split; asked {sorted({a[0] for a in asked})}")
    ok(len(asked) <= 2675 // 20 + 6, f"about one request per 20 jobs: {len(asked)}")

    jobs, post, asked = wd_board(2675, 2000, ["Engineering", "Sales"], no_family=100)
    collect.post_json = post
    got = wd_read(post)
    paths = [x["externalPath"] for x in got[0]]
    ok(got is not None and got[1] is False and len(paths) == len(set(paths)) >= 2000, f"100 jobs with no family: not whole, nothing twice ({got and got[1]}, {len(paths)})")

    jobs, post, asked = wd_board(2675, 2000, ["Engineering", "Sales"], fail_at=9)
    collect.post_json = post
    ok(wd_read(post) is None, "a request that fails in a part: the whole reading fails (a list cut short would close jobs)")

    collect.LIST_MAX = 300
    jobs, post, asked = wd_board(450, 10 ** 6, ["Engineering", "Sales"])
    collect.post_json = post
    got = wd_read(post)
    ok(got[1] is True and len({x["externalPath"] for x in got[0]}) == 450, f"a list longer than LIST_MAX is read whole in parts: {got[1]}, {len(got[0])}")
    collect.LIST_MAX = keep_net[3]

    jobs, post, asked = wd_board(150, 2000, ["Engineering", "Sales"])
    collect.post_json = post
    got = wd_read(post)
    ok(got[1] is True and len(got[0]) == 150 and len(asked) == 8 and all(a[0] == () for a in asked), f"a short list is read as before: {len(got[0])} jobs, {len(asked)} requests")

    fam = lambda *cs: {"facetParameter": "jobFamilyGroup", "values": [{"id": f"f{i}", "count": c} for i, c in enumerate(cs)]}
    stores = {"facetParameter": "locations", "values": [{"id": f"s{i}", "count": 10} for i in range(300)]}
    ok(collect.wd_split([fam(1571, 292, 242, 570), {"facetParameter": "timeType", "values": [{"id": "full", "count": 2671}, {"id": "part", "count": 4}]}],
                        2675, {}, 2000)[0] == "jobFamilyGroup", "the facet that asks the fewest requests: job family, not full/part time")
    ok(collect.wd_split([fam(2500, 500), stores], 3000, {}, 2000)[0] == "jobFamilyGroup", "a family of 2,500 split again costs less than 300 stores")
    ok(collect.wd_split([{"facetParameter": "locations", "values": [{"id": f"s{i}", "count": 3} for i in range(1000)]}], 2675, {}, 2000) is None,
       "a thousand stores as the only facet: no split (more than twice a plain reading)")
    ok(collect.wd_split([fam(1000, 900)], 2675, {}, 2000) is None, "a facet that does not cover every job is not used")

    # fetch_feed: a list stopped at 2,000 that cannot be split (no facets) closes none of the board's jobs (OVERFLOW); a whole one clears it
    text = "<p>" + "You will build the systems our customers use every day, and you will work with the whole team on them from our office. " * 8 + "</p>"
    collect.get_json = lambda url, timeout=30, **k: {"jobPostingInfo": {"title": "Engineer", "jobDescription": text, "location": "Austin, TX",
                                                                        "startDate": "2026-12-20", "externalUrl": url}}
    collect.DETAILS = 5000
    jobs, post, asked = wd_board(2675, 2000, ["Engineering"])
    collect.post_json = lambda url, data, timeout=30, **k: dict(post(url, data), facets=[])
    name, got = collect.fetch_feed({"name": "Acme Capped", "ats": "workday", "token": "acme.wd5/Ext"})
    ok(got is not None and len(got) == 2000 and "Acme Capped" in collect.OVERFLOW, f"cannot be split: the 2,000 it gives, and none closed ({got and len(got)}, {collect.OVERFLOW})")
    jobs, post, asked = wd_board(2675, 2000, ["Engineering", "Sales", "University"])
    collect.post_json = post
    name, got = collect.fetch_feed({"name": "Acme Capped", "ats": "workday", "token": "acme.wd5/Ext"})
    ok(got is not None and len(got) == 2675 and "Acme Capped" not in collect.OVERFLOW, f"split: all 2,675, and its jobs close again ({got and len(got)})")
    ok(got is not None and len(got) == 2675 and "Acme Capped" not in collect.OVERFLOW, f"split: all 2,675, and its jobs close again ({got and len(got)})")
    # the review of 22 Dec 2026: what made a reading in parts close jobs that are open, or ask without end
    def wd_board2(n, cap, attrs, ignore=False):
        """n postings, newest first; attrs {facet: i -> its value, or None}; a list stops at cap and starts again; ignore: filters ignored."""
        rows_ = [{"title": f"Nurse {i}", "externalPath": f"/job/Austin/Nurse_R{i}", "postedOn": "Posted Today" if i < 50 else "Posted 30+ Days Ago",
                  "_a": {p_: f_(i) for p_, f_ in attrs.items()}} for i in range(n)]
        asked_ = []
        def post_(url, data, timeout=30, **k):
            a_, off = data["appliedFacets"], data["offset"]
            asked_.append((tuple(sorted((p_, v_[0]) for p_, v_ in a_.items())), off))
            rows = rows_ if ignore else [j for j in rows_ if all(j["_a"].get(p_) == v_[0] for p_, v_ in a_.items())]
            shown = rows[:cap]
            fc = {p_: collections.Counter(j["_a"][p_] for j in rows if j["_a"].get(p_) is not None) for p_ in attrs}
            return {"total": len(shown), "jobPostings": [{k_: v_ for k_, v_ in j.items() if k_ != "_a"} for j in (shown[off:off + 20] if off < len(shown) else shown[:20])],
                    "facets": [{"facetParameter": p_, "values": [{"id": v_, "count": c_} for v_, c_ in fc[p_].items()]} for p_ in attrs]}
        return post_, asked_

    fam2 = lambda i: ["Nursing", "Therapy"][i % 2]
    post, asked = wd_board2(2675, 2000, {"jobFamilyGroup": lambda i: None if i >= 2649 else fam2(i), "locations": lambda i: f"L{i % 10}"})
    collect.post_json = post
    got = wd_read(post)
    ok(got[1] is False and len(got[0]) == 2000 and all(a[0] == () for a in asked),
       f"only one facet to count by, 26 jobs with no family: not split, the 2,000 Workday gives, none closed ({got[1]}, {len(got[0])})")
    post, asked = wd_board2(2675, 2000, {"jobFamilyGroup": lambda i: None if i < 10 else fam2(i), "timeType": lambda i: None if i < 10 else "full"})
    collect.post_json = post
    got = wd_read(post)
    ok(got[1] is False and len({x["externalPath"] for x in got[0]}) == 2675,
       f"10 of the newest jobs in no part: taken from the list's first page, and the reading is not whole ({got[1]}, {len(got[0])})")
    post, asked = wd_board2(4000, 2000, {"jobFamilyGroup": lambda i: "Sales" if i % 4 == 3 else "Engineering", "timeType": lambda i: "full" if i % 2 == 0 else "part"})
    collect.post_json = post
    got = wd_read(post)
    ok(got[1] is True and len({x["externalPath"] for x in got[0]}) == 4000 and len(asked) <= 2 * 200 + 61,
       f"a part that Workday also stops at 2,000 (3,000 engineers): its count from the list above, split again, all 4,000 ({got[1]}, {len(got[0])}, {len(asked)} requests)")
    post, asked = wd_board2(2675, 2000, {"jobFamilyGroup": fam2, "timeType": lambda i: "full"}, ignore=True)
    collect.post_json = post
    got = wd_read(post)
    ok(got[1] is False and len(asked) <= 2 * 134 + 61, f"a Workday that ignores the filters: at most twice a plain reading and 60 more ({len(asked)} requests)")
    odd = {"total": 2000, "jobPostings": [], "facets": [{"facetParameter": "jobFamilyGroup", "values": [{"id": "a", "count": "1,338"}, {"id": "b", "count": 662}]},
                                                       {"facetParameter": "timeType", "values": 5}, {"facetParameter": "x", "values": [{"id": "c", "count": {"n": 1}}]}, "y", None]}
    ok(collect.wd_facets(odd["facets"]) == [] and collect.wd_size(2000, odd["facets"]) is None, "counts that are not numbers, values that are not a list: left out, no error")
    post, asked = wd_board2(2675, 2000, {"jobFamilyGroup": fam2, "timeType": lambda i: "full" if i % 3 else "part"})
    collect.post_json = post
    keep_deadline = collect._net.WORKDAY.deadline
    collect._net.WORKDAY.deadline = collect._net.WORKDAY.of("wd5").clock() + 30
    try: got = wd_read(post)
    finally: collect._net.WORKDAY.deadline = keep_deadline
    ok(got[1] is False and len(got[0]) == 2000 and all(a[0] == () for a in asked),
       f"the hourly run with too little Workday time left: read as before, closing nothing ({got[1]}, {len(got[0])})")
    class ShortRead:                                                     # our server, looking only at a board's newest pages (live.Listing)
        listing = type("L", (), {"whole": False})()
        def __call__(self, jid, fp=None): return None
    post, asked = wd_board2(2675, 2000, {"jobFamilyGroup": fam2, "timeType": lambda i: "full"})
    collect.post_json = post
    name, got = collect.fetch_feed({"name": "Acme Short", "ats": "workday", "token": "acme.wd5/Ext"}, ShortRead())
    ok(got is not None and "Acme Short" in collect.OVERFLOW and all(a[0] == () for a in asked),
       f"the server's reading of only the newest pages of such a list: no parts, and none of its jobs closed ({collect.OVERFLOW})")
    collect.OVERFLOW.add("Acme Moved")
    collect.get_json = lambda url, timeout=30, **k: {"jobs": []}
    collect.fetch({"name": "Acme Moved", "ats": "greenhouse", "token": "acme-moved"})
    ok("Acme Moved" not in collect.OVERFLOW, "a board read again, now on another hiring system: the old mark goes")
finally:
    collect.post_json, collect.get_json, collect.ATS_GAP, collect.LIST_MAX, collect.DETAILS = keep_net
    collect.post_json, collect.get_json, collect.ATS_GAP, collect.LIST_MAX, collect.DETAILS = keep_net

if "--live" in sys.argv:
    for src, want in (({"ats": "ashby", "token": "klaviyo"}, True), ({"ats": "greenhouse", "token": "headoutcareers"}, True),
                      ({"ats": "lever", "token": "1inch"}, False), ({"ats": "greenhouse", "token": "anthropic"}, False)):
        got = collect.board_gone(src)
        print(f"live: {src['ats']} {src['token']}: gone={got}")
        ok(got is want, f"live {src} -> {want}")

import shutil
shutil.rmtree(TMP, ignore_errors=True)
print(f"closing_test: {failed} failed")
sys.exit(1 if failed else 0)
