#!/usr/bin/env python3
"""What our server found and closed between two hourly runs, taken into the hourly record.

live.py reads the boards around the clock; the hourly run (collect.py on GitHub) reads a share of them a few times a day. Until 21 Dec 2026
the two never met: what the server found stayed in its own store until the hourly run happened to read the same board and read the posting
itself. That day the search held 890,405 open jobs and the record 858,508: 32,000 open jobs were on no list, in no sitemap and on no company
page, and on Workday, which refuses most of what the hourly run asks, they would have stayed out for good.

The server answers /api/latest?found=1 (serve.py) with the rows of live.py's store, a few hundred at a time. take() puts the open jobs the
record does not have into it, closes those the server saw leave their board, and opens again those it saw come back. A company this same run
has read to the end is newer here than there: only its new jobs are taken.

The server's check of the jobs the record already has comes too (22 Dec 2026, confirm): it read a company's board to the end at a time it
answers at /api/latest?checked=1 (live.py's table read_ok), and a job of it that it did not close was on that board then. Until then such a
job kept the day the hourly run itself last read the board: on Workday, which refuses most of the hourly run's requests, 3 weeks ago."""
import datetime, json, os, re, sys, time

FOUND = "/api/latest?found=1"
CHECKED = "/api/latest?checked=1"
MOST = int(os.environ.get("HRN_TAKE_MAX") or 40000)        # new jobs taken in one run; the newest first, the rest in the next run
# what live.py adds for its own pages and the build makes anew for every job
OWN = ("live", "t", "ts", "places", "usd", "usd_h", "entry", "pool", "pinned", "featured", "closed_only", "_crypto")


def rows(ask):
    """Every row of the server's store. ask(after) gives {"rows": [...], "next": the last id, "" at the end}."""
    after, n = "", 0
    while True:
        got = ask(after)
        if not isinstance(got, dict) or not isinstance(got.get("rows"), list): raise OSError(f"no answer after {n:,} rows")
        for r in got["rows"]:
            if isinstance(r, dict) and r.get("id"): n += 1; yield r
        last, after = after, str(got.get("next") or "")
        if not after or after == last: return


def asker(base):
    """ask() for the live site: three tries a page."""
    import net, urllib.parse
    def ask(after):
        for wait in (0, 5, 20):
            time.sleep(wait)
            text = net.get_text(f"{base}{FOUND}&after={urllib.parse.quote(after)}", 90, compressed=True)
            try: got = json.loads(text) if text else None
            except ValueError: got = None
            if isinstance(got, dict): return got
        return None
    return ask


def checks(base):
    """What our server says of its own reading (serve.py, /api/latest?checked=1): {"read_ok": {company: when it last read the company's board
    to the end, seconds since 1970, the last 8 days}, "pace": [[Workday data centre, asked, refused, gap, when]], ...}; {} when it does not
    answer. Three tries."""
    import net
    for wait in (0, 5, 20):
        time.sleep(wait)
        text = net.get_text(base + CHECKED, 60, compressed=True)
        try: got = json.loads(text) if text else None
        except ValueError: got = None
        if isinstance(got, dict) and isinstance(got.get("read_ok"), dict): return got
    return {}


def confirm(db, read_ok, read, today, held=86400):
    """The record's open jobs of each company our server read to the end (read_ok: {company: seconds since 1970}) were on its board then: that
    time becomes their last check (checked_at, last_seen) when it is later than the record's. Not for a company this run read itself (read: its
    own reading counts, and the server's closures were not taken for it), not for jobs posted in the account or taken from Telegram, and only
    for jobs the record held `held` seconds before that reading: the server knows the record of the last upload, so a job it did not know yet
    could have left the board without the server closing it. Returns how many jobs it changed."""
    when, n = {}, 0
    for c, a in (read_ok or {}).items():
        try: t_ = datetime.datetime.fromtimestamp(float(a), datetime.timezone.utc)
        except (TypeError, ValueError, OverflowError, OSError): continue
        when[str(c)] = (t_.strftime("%Y-%m-%dT%H:%M:%SZ"), min(t_.date().isoformat(), today), (t_ - datetime.timedelta(seconds=held)).strftime("%Y-%m-%dT%H:%M:%SZ"))
    if not when: return 0
    for j in db.values():
        w = when.get(j.get("company"))
        if w is None or not j.get("active") or j.get("direct") or j.get("tg") or j.get("company") in read: continue
        at, day_, before = w
        if str(j.get("first_seen_at") or j.get("first_seen") or "9999") > before: continue
        if at > str(j.get("checked_at") or ""):
            j["checked_at"] = at; n += 1
        if day_ > str(j.get("last_seen") or ""): j["last_seen"] = day_
    return n


def take(db, used, names, read, stats, ask, today, desc_since, most=MOST, read_ok=None):
    """db: the record, {id: job}; used: the addresses taken; names: every company with a source, resting or not; read: the companies this run
    read to the end; read_ok: when the server read each company's board to the end (checks), for confirm. Returns (new, closed, opened again)."""
    found, closed, again, day, got, whole = [], 0, 0, re.compile(r"\d{4}-\d\d-\d\d$"), [], [True]
    def coming():
        """The rows; when the server stops answering half way, what came before that still counts."""
        try:
            for r_ in rows(ask): got.append(1); yield r_
        except OSError as ex:
            if not got: raise
            whole[0] = False                                    # some closures may not have come: no job is confirmed this run
            print(f"found by the server: {ex}; the rest waits for the next run", flush=True)
    for r in coming():
        jid, old = r["id"], db.get(r["id"])
        if old is not None and (old.get("direct") or old.get("tg")): continue          # these have their own ways into the record
        if r.get("closed"):
            if old is not None and old.get("active") and old["company"] not in read:
                old.update(active=False, closed=min(r["closed"], today) if day.match(str(r["closed"])) else today)
                closed += 1
        elif r.get("again"):
            if old is not None and not old.get("active") and old["company"] in names and old["company"] not in read:
                old.update(active=True, last_seen=today, changed=today); old.pop("closed", None)
                again += 1
        elif old is None:
            j = r.get("rec")
            if not isinstance(j, dict) or j.get("direct") or j.get("id") != jid or r.get("company") not in names: continue
            if not all(isinstance(j.get(k), str) and j[k].strip() for k in ("title", "url", "slug")) or not j["url"].startswith(("https://", "http://")): continue
            j = {k: v for k, v in j.items() if k not in OWN}
            j["company"] = r["company"]                                  # the source's name; the build gives the name people know (CO_RENAME)
            j["desc"] = r.get("desc") or "" if (j.get("posted") or "")[:10] >= desc_since else ""       # as collect.norm keeps it; the server has the text
            found.append(j)
    found.sort(key=lambda j: str(j.get("first_seen_at") or j.get("first_seen") or ""), reverse=True)
    for j in found[:most]:
        base, i = j["slug"], 2
        while j["slug"] in used: j["slug"], i = f"{base}-{i}", i + 1
        used.add(j["slug"])
        j.update(active=True, last_seen=max(str(j.get("last_seen") or ""), str(j.get("first_seen") or "")) or today)
        j.setdefault("first_seen", today)
        db[j["id"]] = j
    n = min(len(found), most)
    sure = confirm(db, read_ok, read, today) if read_ok and whole[0] else 0
    stats["new"] += n; stats["closed"] += closed
    print(f"found by the server: {n:,} new jobs taken" + (f" ({len(found) - n:,} left for the next run)" if len(found) > n else "")
          + f", {closed:,} closed, {again:,} opened again" + (f", {sure:,} open jobs checked by its reading of their whole board" if read_ok else ""), flush=True)
    return n, closed, again


def test():
    job = lambda i, co="Acme", **k: dict({"id": f"workday-acme-{i}", "company": co, "title": f"Engineer {i}", "url": f"https://acme.example/{i}", "slug": f"engineer-{i}-acme",
                                          "posted": "2026-12-20", "first_seen": "2026-12-20", "first_seen_at": f"2026-12-20T0{i}:00:00Z", "last_seen": "2026-12-20", "active": True}, **k)
    db = {j["id"]: j for j in (job(1), job(2), job(3, active=False, closed="2026-12-19"), job(4, "Read"), job(5, direct=True))}
    pages = {"": {"rows": [{"id": "workday-acme-1", "company": "Acme", "closed": "2026-12-20"}, {"id": "workday-acme-3", "again": 1, "company": "Acme"},
                           {"id": "workday-acme-4", "company": "Read", "closed": "2026-12-20"}, {"id": "workday-acme-5", "company": "Acme", "closed": "2026-12-20"}], "next": "m"},
             "m": {"rows": [{"id": f"workday-acme-{i}", "company": "Acme", "rec": job(i, live=True, t=1, usd=[1, 2], company="ACME Inc"), "desc": "<p>Text</p>"} for i in (6, 7, 8)]
                           + [{"id": "workday-acme-9", "company": "Nobody", "rec": job(9)}, {"id": "workday-acme-2", "company": "Acme", "rec": job(2, title="Not taken: it is here already")},
                              {"id": "x", "company": "Acme", "rec": job(1)}, {"id": "workday-acme-10", "company": "Acme", "rec": job(10, url="javascript:x")},
                              {"id": "workday-acme-11", "company": "Acme", "rec": job(11, posted="2026-11-01", first_seen_at="2026-12-19T00:00:00Z"), "desc": "old"}], "next": ""}}
    stats, used = {"new": 0, "closed": 0}, {"engineer-7-acme"}
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        got = take(db, used, {"Acme", "Read"}, {"Read"}, stats, lambda after: pages[after], "2026-12-21", "2026-12-07", most=3)
    assert got == (3, 1, 1) and stats == {"new": 3, "closed": 1}, (got, stats)
    assert not db["workday-acme-1"]["active"] and db["workday-acme-1"]["closed"] == "2026-12-20" and db["workday-acme-2"]["title"] == "Engineer 2"
    assert db["workday-acme-3"]["active"] and "closed" not in db["workday-acme-3"] and db["workday-acme-4"]["active"] and db["workday-acme-5"]["active"]
    assert {i for i in db if i not in {f"workday-acme-{n}" for n in range(1, 6)}} == {"workday-acme-6", "workday-acme-7", "workday-acme-8"}     # 11, the oldest find, waits
    j = db["workday-acme-7"]
    assert j["slug"] == "engineer-7-acme-2" and j["company"] == "Acme" and j["desc"] == "<p>Text</p>" and not set(OWN) & set(j)
    with contextlib.redirect_stdout(io.StringIO()):
        take(db, used, {"Acme"}, set(), stats, lambda after: pages[after], "2026-12-21", "2026-12-07")
    assert db["workday-acme-11"]["desc"] == ""                                   # older than the record keeps texts
    before = json.dumps(db, sort_keys=True)
    try: take(db, used, {"Acme"}, set(), stats, lambda after: None, "2026-12-21", "2026-12-07"); assert False
    except OSError: assert json.dumps(db, sort_keys=True) == before              # no answer: nothing changed
    db2 = {}
    with contextlib.redirect_stdout(io.StringIO()):                              # it stops after the second page: what came is kept
        got = take(db2, set(), {"Acme"}, set(), {"new": 0, "closed": 0}, lambda after: dict(pages["m"], next="z") if not after else None, "2026-12-21", "2026-12-07")
    assert got[0] == len(db2) == 5, (got, sorted(db2))
    # the server's whole readings: a job the record held a day before is checked then; not one that is newer, closed, posted in the account,
    # of a company this run read itself, or already checked later
    T = datetime.datetime(2026, 12, 21, 12, tzinfo=datetime.timezone.utc).timestamp()
    old = dict(job(1), first_seen_at="2026-12-01T00:00:00Z", checked_at="2026-12-01T22:08:00Z", last_seen="2026-12-01")
    db3 = {"a1": dict(old, id="a1"), "a2": dict(old, id="a2", first_seen_at="2026-12-21T05:00:00Z"), "a3": dict(old, id="a3", active=False),
           "a4": dict(old, id="a4", direct=True), "a5": dict(old, id="a5", checked_at="2026-12-21T13:00:00Z", last_seen="2026-12-21"),
           "b1": dict(old, id="b1", company="Read"), "c1": dict(old, id="c1", company="Nobody"), "a6": dict(old, id="a6", first_seen_at=None, first_seen="2026-11-20")}
    assert confirm(db3, {"Acme": T, "Read": T}, {"Read"}, "2026-12-22") == 2
    assert db3["a1"]["checked_at"] == "2026-12-21T12:00:00Z" and db3["a1"]["last_seen"] == "2026-12-21" and db3["a6"]["last_seen"] == "2026-12-21"
    assert all(db3[i]["checked_at"] == old["checked_at"] for i in ("a2", "a3", "a4", "b1", "c1")) and db3["a5"]["checked_at"] == "2026-12-21T13:00:00Z"
    db4 = {"a1": dict(old, id="a1")}
    with contextlib.redirect_stdout(io.StringIO()):                              # the rows stop half way: some closures may be missing, nothing is confirmed
        take(db4, set(), {"Acme"}, set(), {"new": 0, "closed": 0}, lambda after: dict(pages["m"], next="z") if not after else None, "2026-12-22", "2026-12-07", read_ok={"Acme": T})
    assert db4["a1"]["checked_at"] == old["checked_at"]
    db5 = {"a1": dict(old, id="a1"), "workday-acme-1": dict(old, id="workday-acme-1")}
    with contextlib.redirect_stdout(io.StringIO()):                              # closed by the server on the same feed: not confirmed
        take(db5, set(), {"Acme"}, set(), {"new": 0, "closed": 0}, lambda after: pages[after], "2026-12-22", "2026-12-07", read_ok={"Acme": T})
    assert db5["a1"]["checked_at"] == "2026-12-21T12:00:00Z" and not db5["workday-acme-1"]["active"] and db5["workday-acme-1"]["checked_at"] == old["checked_at"]
    print("live_take.py: all checks passed")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]: test()
    else:                                                   # what a run would take, from the live site or another address
        n = {"open": 0, "closed": 0, "again": 0}; t0 = time.time()
        for r_ in rows(asker(sys.argv[1] if len(sys.argv) > 1 else "https://jobseveryhour.com")):
            n["closed" if r_.get("closed") else "again" if r_.get("again") else "open"] += 1
        print(n, f"{time.time() - t0:.0f} s")
