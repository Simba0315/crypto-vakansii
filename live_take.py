#!/usr/bin/env python3
"""What our server found and closed between two hourly runs, taken into the hourly record.

live.py reads the boards around the clock; the hourly run (collect.py on GitHub) reads a share of them a few times a day. Until 21 Dec 2026
the two never met: what the server found stayed in its own store until the hourly run happened to read the same board and read the posting
itself. That day the search held 890,405 open jobs and the record 858,508: 32,000 open jobs were on no list, in no sitemap and on no company
page, and on Workday, which refuses most of what the hourly run asks, they would have stayed out for good.

The server answers /api/latest?found=1 (serve.py) with the rows of live.py's store, a few hundred at a time. take() puts the open jobs the
record does not have into it, closes those the server saw leave their board, and opens again those it saw come back. A company this same run
has read to the end is newer here than there: only its new jobs are taken."""
import json, os, re, sys, time

FOUND = "/api/latest?found=1"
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


def take(db, used, names, read, stats, ask, today, desc_since, most=MOST):
    """db: the record, {id: job}; used: the addresses taken; names: every company with a source, resting or not; read: the companies this run
    read to the end. Returns (new, closed, opened again)."""
    found, closed, again, day, got = [], 0, 0, re.compile(r"\d{4}-\d\d-\d\d$"), []
    def coming():
        """The rows; when the server stops answering half way, what came before that still counts."""
        try:
            for r_ in rows(ask): got.append(1); yield r_
        except OSError as ex:
            if not got: raise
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
    stats["new"] += n; stats["closed"] += closed
    print(f"found by the server: {n:,} new jobs taken" + (f" ({len(found) - n:,} left for the next run)" if len(found) > n else "")
          + f", {closed:,} closed, {again:,} opened again", flush=True)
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
    print("live_take.py: all checks passed")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--test"]: test()
    else:                                                   # what a run would take, from the live site or another address
        n = {"open": 0, "closed": 0, "again": 0}; t0 = time.time()
        for r_ in rows(asker(sys.argv[1] if len(sys.argv) > 1 else "https://jobseveryhour.com")):
            n["closed" if r_.get("closed") else "again" if r_.get("again") else "open"] += 1
        print(n, f"{time.time() - t0:.0f} s")
