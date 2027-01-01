"""The list of the search page while OpenSearch is away: read from the records file, with the page's own filters.

1 Jan 2027: after a restart of the server OpenSearch did not start for three days. /jobs/ said "our search is not answering" to everyone, and the
search of the records file, which should have answered instead, counted and ranked every match first (half a million for "manager") and was stopped
after three seconds. Here the newest matches are read one by one until there are POOL of them: 0.1 to 0.8 seconds on the server for any words. The
answer says "part": true when there may be more than were read, and the page tells the visitor so.

    python3 spare_search.py --test
"""
import datetime, json, re, sys, time

import search_engine as se

POOL = 400               # matches read for one list
WORDS = re.compile(r"[^\W_]+", re.U)


def holds(d, c):
    """Does this job (search_engine.doc) pass this clause of search_engine.list_filters? The few kinds of clause it writes; another one is a ValueError."""
    if isinstance(c, list): return all(holds(d, x) for x in c)
    (k, v), = c.items()
    if k == "bool":
        some = v.get("should") or []
        some = some if isinstance(some, list) else [some]
        return (all(holds(d, v[x]) for x in ("filter", "must") if x in v) and not any(holds(d, x) for x in _list(v.get("must_not")))
                and (sum(holds(d, x) for x in some) >= int(v.get("minimum_should_match", 1)) if some else True))
    if k == "exists": return d.get(v["field"]) not in (None, "", [])
    (f, want), = v.items()
    got = _list(d.get(f.removesuffix(".raw")))
    if k == "term": return (want["value"] if isinstance(want, dict) else want) in got
    if k == "terms": return any(x in want for x in got)
    if k == "range":
        return any(x is not None and all({"gte": x >= y, "gt": x > y, "lte": x <= y, "lt": x < y}[op] for op, y in want.items()) for x in got)
    if k in ("match_phrase", "match"):
        say = want["query"] if isinstance(want, dict) else want
        need, text = WORDS.findall(say.lower()), WORDS.findall(" ".join(map(str, got)).lower())
        if k == "match": return any(w in text for w in need)
        return bool(need) and any(text[i:i + len(need)] == need for i in range(len(text) - len(need) + 1))
    raise ValueError(f"a filter the spare search does not know: {k}")


def _list(x): return x if isinstance(x, list) else [] if x is None else [x]


def phrase(s): return '"' + " ".join(WORDS.findall(s)) + '"'


def place_match(p, read):
    """The words index's condition for the place, where the place line of a job names it ("Dallas, TX"), or "": then the filter alone decides."""
    g, said = se.geo(), (p["city"] or read.get("city") or "")
    slug = p["loc"] or read.get("place") or ""
    if said:
        m = g["state_rx"].search(said) if g["state_rx"] else None
        name = said[:m.start()] if m and se.state_of(m.group(1)) else said
        return f"place : {phrase(name)}" if WORDS.search(name) else ""
    for name, code in g["states"].items():                                 # a state: its name or its two letters
        if name.replace(" ", "-") == slug: return f"place : ({phrase(name)} OR {phrase(code)})"
    name = next((n for n, s in g["city_slug"].items() if s == slug), "")   # a city page: the city itself here, without the towns around it
    return f"place : {phrase(name)}" if WORDS.search(name) else ""


def match(p, read, spell=lambda s: s):
    """The words index's request for this search, "" when no words or place narrow it. The same words as the engine's, each of them needed."""
    words = [f'"{w}"' for w in WORDS.findall(spell(" ".join(read["words"])).lower())]
    parts = ([("title : " if p.get("ti") else "") + "(" + " AND ".join(words) + ")"] if words else []) + [x for x in (place_match(p, read), f"company : {phrase(p['co'])}" if WORDS.search(p["co"]) else "") if x]
    return " AND ".join(parts)


def listing(store, p, codes=None, today=None, seconds=2.0):
    """One page of the list, as search_engine.listing answers it, and "part": whether only some of the matches were read.
    store: records.Store (newest_match). ValueError when a filter cannot be told from the record."""
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    read = se.read_query(p["q"])
    yes, no = se.list_filters(p, today, said_remote=read["remote"], read=read)
    want, found, seen, part = match(p, read, store.spell), [], set(), False
    until, remote = time.monotonic() + seconds, bool(p["remote"] or read["remote"]) and not p["hybrid"]      # the clock starts here: the first reading of the place names takes longer
    heads = [w.lower() for w in read["words"]]
    # first the jobs with every word in the title, then the others; without words, the newest of all
    asks = ([want.replace("(", "title : (", 1)] if heads and not p.get("ti") else []) + [want]
    for ask in asks:
        if p["ids"]: rows, whole = store.records(p["ids"]), True                                   # the jobs a person saved are read by their addresses
        elif found and time.monotonic() > until - 0.3: rows, whole = [], False
        else: rows, whole = store.newest_match(ask, POOL, until, remote, p["cat"])
        part = part or not whole
        for rec in rows:
            if rec["slug"] in seen: continue
            seen.add(rec["slug"])
            d = se.doc(rec, "", codes)
            if holds(d, yes) and not any(holds(d, c) for c in no): found.append((ask is not asks[-1] or len(asks) == 1, d))
    key = ((lambda x: (-x[0], -(x[1]["pay_hi"] or 0), -x[1]["ts"])) if p["sort"] == "sal" else (lambda x: (-x[0], -x[1]["ts"])))
    found.sort(key=key)
    groups = {}
    for _, d in found: groups.setdefault(d["slug"] if p["ids"] else d["ckey"], []).append(d)           # one row per role, "+N more locations"
    rows = [(ds[0], len(ds) - 1) for ds in groups.values()]
    hits = rows[p["offset"]:p["offset"] + p["limit"]]
    return {"total": len(found), "hits": [] if p["count"] else hits, "fuzzy": False, "exact": 0, "without": {}, "begun": False,
            "more": len(rows) > p["offset"] + len(hits), "next": p["offset"] + len(hits), "part": part}


def _test():
    day = datetime.date(2027, 1, 1)
    base = {"active": 1, "company": "Acme", "posted": "2026-12-30", "excerpt": "", "cat": "healthcare", "last_seen": "2026-12-31"}
    jobs = [{**base, "slug": "a", "title": "Registered Nurse", "location": "Dallas, TX", "places": ["dallas", "texas"], "ts": 30, "salary": "$40 an hour", "usd_h": [40, 44]},
            {**base, "slug": "b", "title": "Night Nurse", "location": "Boise, ID", "places": ["united-states"], "ts": 40, "shift": "night"},
            {**base, "slug": "c", "title": "Recruiter", "location": "Remote", "remote": 1, "places": ["united-states"], "ts": 50},
            {**base, "slug": "d", "title": "Charge Nurse", "location": "Boise, ID", "places": ["united-states"], "ts": 20, "posted": "2026-01-02"},
            {**base, "slug": "e", "title": "Night Nurse", "location": "Salem, OR", "places": ["united-states"], "ts": 10, "active": 0}]

    class Store:
        asked = []
        spell = staticmethod(lambda s: s)
        def records(self, slugs): return [j for j in jobs if j["slug"] in slugs]
        def newest_match(self, m, n, until, remote=False, cats=()):
            self.asked.append(m)
            return [j for j in jobs if "title :" not in m or "nurse" in j["title"].lower()], True
    ask = lambda **k: listing(Store(), se.params({a: [b] for a, b in k.items()}), today=day)
    slugs = lambda got: [d["slug"] for d, _ in got["hits"]]
    assert slugs(ask(q="nurse")) == ["b", "a", "d", "c"] and not ask(q="nurse")["part"]          # the title first, then the newest; a closed job never
    assert slugs(ask(q="nurse", remote="1")) == ["c"] and slugs(ask(q="nurse", loc="texas")) == ["a"]
    assert slugs(ask(q="nurse", sal="80000")) == ["a"] and slugs(ask(q="nurse", sal="99000")) == []
    assert slugs(ask(q="nurse", age="7")) == ["b", "a", "c"] and slugs(ask(q="nurse", shift="night")) == ["b"]
    assert slugs(ask(q="nurse", city="boise, id")) == ["b", "d"] and slugs(ask(q="nurse", xc="Acme")) == []
    assert slugs(ask(q="nurse", xw="night")) == ["a", "d", "c"] and slugs(ask(q="nurse", limit="1", offset="1")) == ["a"] and ask(q="nurse", limit="1")["more"]
    p = se.params({"q": ["registered nurse"], "city": ["boise, id"]})
    assert match(p, se.read_query(p["q"])) == '("registered" AND "nurse") AND place : "boise"', match(p, se.read_query(p["q"]))
    p = se.params({"loc": ["texas"]}); assert match(p, se.read_query("")) in ('place : ("texas" OR "tx")', 'place : ("texas" OR "TX")'), match(p, se.read_query(""))
    jobs.append({**jobs[0], "slug": "f", "location": "Austin, TX", "places": ["austin", "texas"], "ts": 5})
    assert [(d["slug"], n) for d, n in ask(q="nurse", loc="texas")["hits"]] == [("a", 1)]; jobs.pop()                     # the same role in two towns is one row
    for k in (dict(hybrid="1", remote="1"), dict(entry="1"), dict(crypto="1"), dict(any="1"), dict(perk="401k"), dict(kind="night-shift"), dict(etype="Part-time"), dict(real="1"), dict(sal="1"),
              dict(sal="50000", nosal="1"), dict(skills="Excel"), dict(sk="Excel"), dict(times="day"), dict(np="1", onsite="1"), dict(co="Acme"), dict(after="20261201"), dict(rc="DE"), dict(xl="Senior"),
              dict(lvl="Exec"), dict(cat="healthcare"), dict(ids="a,b"), dict(city="dallas, tx"), dict(seen="1798761600"), dict(q="part-time night nurse in dallas tx")): ask(**k)        # every filter of the page is known
    assert slugs(ask(ids="a,d")) == ["a", "d"]
    assert ask(sort="sal")["hits"][0][0]["slug"] == "a"
    print("spare_search: checks passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]: _test()
    else: print(__doc__)
