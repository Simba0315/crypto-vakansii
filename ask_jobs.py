"""What an AI assistant asks through our connector (/mcp, serve.py), turned into the search page's own search.

Until 23 Dec 2026 the tool search_jobs took words and "remote only". An assistant asked for "marketing jobs in Lisbon posted this week that
state the pay" could only put all of it into the words, and the list came back by how well the texts matched them. Now it can name the
place, the field, the level, the hours, the pay and the age, the same filters as /jobs/ has (search_engine.listing), and the answer carries
the address of that list on the site, so the person can be sent to all of it.

params(args) -> the parameters of search_engine.listing; address(p) -> /jobs/?...; text(...) -> the answer in words.

    python3 ask_jobs.py --test
"""
import re, sys, urllib.parse

import search_engine

FIELDS = {"engineering": "Engineering", "data-research": "Data & Research", "product": "Product", "design": "Design", "security": "Security", "finance": "Finance & Trading",
          "marketing": "Marketing & Community", "sales-bd": "Sales & Business Development", "support": "Customer Service & Support", "people": "HR & Recruiting",
          "compliance-legal": "Compliance & Legal", "operations": "Operations", "consulting": "Consulting & Solutions", "healthcare": "Healthcare", "education": "Education & Training",
          "manufacturing": "Manufacturing & Trades", "supply-chain": "Supply Chain & Logistics", "retail": "Retail & Hospitality"}
TYPES = ("Full-time", "Part-time", "Contract", "Internship")
SCHEDULES = {"day": "day", "evening": "evening", "night": "night", "weekend": "weekend", "weekdays": "monday to friday", "flex": "flexible", "rotating": "rotating", "long": "10 or more hours a shift", "oncall": "on call"}
SORTS = {"best": "rel", "newest": "new", "pay": "sal"}
MOST = 20                       # jobs in one answer
WITHOUT = {"q": "the words", "cat": "the field", "loc": "the place", "city": "the city", "sal": "the pay", "age": "the posting date", "etype": "the job type", "shift": "the schedule",
           "remote": "remote only", "entry": "entry level", "real": "the limit of 90 days"}
REMOTE = re.compile(r"\(?\b(?:fully |100% )?remote\b(?: only)?\)?", re.I)


def place(text):
    """{"loc", "city", "remote"} from a place as a person writes it: "Germany", "TX", "Dallas, Texas, United States", "Munich, Germany", "remote (US)"."""
    out = {"loc": "", "city": "", "remote": False}
    t = " ".join(str(text or "").split())[:80].lower()
    if REMOTE.search(t): out["remote"], t = True, REMOTE.sub(" ", t)
    parts = [" ".join(x.split()).removeprefix("the ") for x in re.split(r"[,()/;]| - ", t)]
    parts = [x for x in parts if x and x not in ("anywhere", "worldwide", "global", "in")]
    if not parts: return out
    g = search_engine.geo()
    names = g["names"]
    page = lambda x: names.get(x) or ("united-states" if x in ("us", "u.s", "u.s.") else "")
    state = lambda x: search_engine.state_of(x)
    if len(parts) > 1 and page(parts[-1]) == "united-states": parts = parts[:-1] if state(parts[-2]) else parts      # "Dallas, Texas, United States"
    last = parts[-1]
    if len(parts) > 1:
        if state(last): out["city"] = f"{parts[0]}, {state(last).lower()}"
        elif page(last): out["loc"], out["city"] = page(last), parts[0]
        else: out["city"] = parts[0]
    elif page(last): out["loc"] = page(last)
    elif state(last): out["loc"] = names.get(g["name_of"].get(state(last), "").lower(), "")
    if not (out["loc"] or out["city"]): out["city"] = last
    if out["loc"] and page(out["city"]) == out["loc"]: out["city"] = ""                     # "Singapore, Singapore"
    return out


def number(v, low, high):
    """A whole number from what an assistant sent (90000, "90,000", 90000.0), within its limits; 0 for anything else."""
    try: n = int(float(str(v).replace(",", "").replace("$", "").strip()))
    except (ValueError, OverflowError): return 0
    return 0 if n < low else min(n, high)


def params(args):
    """search_engine.listing's parameters. Fresh openings only (no talent pools, nothing open over 90 days), as the page itself does.
    A field or a job type we do not have raises ValueError with the ones we have."""
    a = {k: v for k, v in (args or {}).items() if v not in (None, "", [], False)}
    q = " ".join(str(a.get("query") or "").split())[:200]
    where = place(a.get("location"))
    field = " ".join(str(a.get("field") or "").lower().split())
    field = next((s for s, name in FIELDS.items() if field in (s, name.lower())), "") if field else ""
    if a.get("field") and not field: raise ValueError(f"No field “{str(a['field'])[:40]}”. The fields: {', '.join(FIELDS)}.")
    kind = re.sub(r"[ _]", "-", str(a.get("job_type") or "").strip().lower())
    etype = next((t for t in TYPES if t.lower() == kind), "") if kind else ""
    if kind and not etype: raise ValueError(f"No job type “{str(a['job_type'])[:40]}”. The types: {', '.join(TYPES)}.")
    said = re.sub(r"[ _-]+", " ", str(a.get("schedule") or "").strip().lower()).removesuffix(" shift").removesuffix(" shifts")
    shift = next((k for k, v in SCHEDULES.items() if said in (k, v)), "") if said else ""
    if said and not shift: raise ValueError(f"No schedule “{str(a['schedule'])[:40]}”. The schedules: {', '.join(SCHEDULES.values())}.")
    pay = number(a.get("min_salary"), 1000, 10_000_000)
    size = number(a.get("limit"), 1, MOST) or 10
    sort = SORTS.get(str(a.get("sort") or "").lower(), "rel" if q else "new")
    qs = {"q": q, "cat": field, "loc": where["loc"], "city": where["city"], "remote": "1" if a.get("remote_only") or where["remote"] else "", "entry": "1" if a.get("entry_level") else "",
          "etype": etype, "shift": shift, "age": str(number(a.get("posted_within_days"), 1, 90) or ""), "sal": str(pay) if pay else "1" if a.get("pay_stated") else "",
          "sort": sort, "real": "1", "limit": str(size), "offset": str((max(number(a.get("page"), 1, 100), 1) - 1) * size)}
    return search_engine.params({k: [v] for k, v in qs.items() if v})


def address(p):
    """The same list on the site: /jobs/?q=...&loc=... ("" when nothing was asked but an order)."""
    keep = [("q", p["q"]), ("cat", ",".join(p["cat"])), ("loc", p["loc"]), ("city", p["city"]), ("sal", str(p["sal"] or "")), ("age", str(p["age"] or "")),
            ("remote", "1" if p["remote"] else ""), ("entry", "1" if p["entry"] else ""), ("etype", p["etype"]), ("shift", p["shift"])]
    keep = [(k, v) for k, v in keep if v]
    if keep and p["sort"] != ("rel" if p["q"] else "new"): keep.append(("sort", p["sort"]))
    return "/jobs/?" + urllib.parse.urlencode(keep) if keep else "/jobs/"


def line(i, x):
    """One job in words. "Not confirmed since" comes with the day its employer's list was last read with the job on it (build.unseen_since)."""
    bits = [x["location"], "remote" if x["remote"] else "", x["salary"], f"posted {x['posted']}" if x["posted"] else "",
            f"not confirmed since {x['not_confirmed_since']}, may have closed" if x.get("not_confirmed_since") else "",
            f"{x['other_places']} more opening{'' if x['other_places'] == 1 else 's'} of this role in other places" if x.get("other_places") else ""]
    return f"{i}. {x['title']} — {x['company']}" + "".join(f" · {b}" for b in bits if b) + f"\n   {x['url']}"


def close(near, items, start=0):
    """The closest jobs after an answer of fewer than five (search_engine.listing, near), in words; [] without them."""
    if not near or not items: return []
    return ["", f"Close matches, the same search without {WITHOUT.get(near['drop'], 'one filter')} ({near['total']:,} open):"] + [line(i, x) for i, x in enumerate(items, start + 1)]


def text(p, total, items, without, url, fuzzy=False, near=None, others=(), found=0, more=None):
    """The answer in words: how many, the jobs, and where all of them are; with none, which filter stands in the way. near, others: the
    closest search and its jobs, when this one found fewer than five. found: the rows of this page before those we may not hand on went. more: the list goes on
    after this page (None: the total says so)."""
    whole = f"The whole list, to open or share: {url}"
    if not total and others: return "\n".join(["No open jobs match."] + close(near, others) + [whole])
    if not total:
        ways = [(v, k) for k, v in (without or {}).items() if v and k in WITHOUT][:3]      # in search_engine.RELAX's order: the closest search first
        return "No open jobs match." + (" Without " + "; without ".join(f"{WITHOUT[k]}: {v:,}" for v, k in ways) + "." if ways else " Try fewer or other words.")
    start = p["offset"]
    if not items and (found or not start):                      # closed a moment ago, or not ours to hand on
        on = f" None of this page can be listed here; page {start // p['limit'] + 2} goes on." if (total > start + p["limit"] if more is None else more) else ""
        return "\n".join([f"{total:,} open job{' matches' if total == 1 else 's match'}{';' if not on else '.'}{on or ' see the list on the site.'}"] + close(near, others) + [whole])
    if not items: return f"{total:,} open jobs match; there is no page {start // p['limit'] + 1}."
    head = f"{total:,} open job{' matches' if total == 1 else 's match'}" + (" (spelling forgiven)" if fuzzy else "") + (f", {start + 1} to {start + len(items)}:" if start or total > len(items) else ":")
    return "\n".join([head] + [line(i, x) for i, x in enumerate(items, start + 1)] + close(near, others, start + len(items)) + [whole])


def _test():
    P = lambda **a: {k: v for k, v in params(a).items() if v and k not in ("real", "limit")}
    for t, want in (("Germany", ("germany", "", False)), ("Dallas, Texas, United States", ("", "dallas, tx", False)), ("Dallas, TX", ("", "dallas, tx", False)), ("TX", ("texas", "", False)),
                    ("Texas", ("texas", "", False)), ("Munich, Germany", ("germany", "munich", False)), ("remote", ("", "", True)), ("Remote (US)", ("united-states", "", True)),
                    ("United States", ("united-states", "", False)), ("the UK", ("united-kingdom", "", False)), ("Singapore, Singapore", ("singapore", "", False)), ("Anywhere", ("", "", False)),
                    ("", ("", "", False)), ("Fargo, North Dakota", ("", "fargo, nd", False)), ("Springfield", ("", "springfield", False)), ("Boise, United States", ("united-states", "boise", False))):
        got = place(t); assert (got["loc"], got["city"], got["remote"]) == want, (t, got)
    assert P(query="Marketing manager", location="Lisbon, Portugal", posted_within_days=7, pay_stated=True)["age"] == 7
    a = P(query="nurse", location="Dallas, TX", entry_level=True, job_type="part time", min_salary="60,000", field="Healthcare")
    assert (a["q"], a["city"], a["entry"], a["etype"], a["sal"], a["cat"], a["sort"]) == ("nurse", "dallas, tx", True, "Part-time", 60000, ["healthcare"], "rel"), a
    assert P(location="Kenya", remote_only=True)["sort"] == "new" and P(query="x", sort="pay")["sort"] == "sal"
    assert params({"query": "nurse", "limit": 500})["limit"] == MOST and params({"query": "nurse"})["limit"] == 10 and params({"query": "a", "limit": 5, "page": 3})["offset"] == 10
    assert params({"query": "a", "limit": "x", "page": -4, "min_salary": "lots", "posted_within_days": None})["offset"] == 0
    for bad in ({"field": "astrology"}, {"job_type": "gig"}, {"schedule": "lunar"}):
        try: params(bad); raise AssertionError(bad)
        except ValueError as err: assert "have" not in str(err) and ":" in str(err)
    assert [P(schedule=x)["shift"] for x in ("night", "Night shift", "Monday to Friday", "flexible", "on-call", "weekdays")] == ["night", "night", "weekdays", "flex", "oncall", "weekdays"] and list(SCHEDULES) == sorted(search_engine.SHIFTS, key=list(SCHEDULES).index)
    assert address(params({"query": "nurse", "schedule": "night"})) == "/jobs/?q=nurse&shift=night"
    p = params({"query": "data analyst", "location": "Munich, Germany", "remote_only": True, "min_salary": 50000})
    assert address(p) == "/jobs/?q=data+analyst&loc=germany&city=munich&sal=50000&remote=1", address(p)
    assert address(params({})) == "/jobs/" and address(params({"query": "nurse", "sort": "newest"})) == "/jobs/?q=nurse&sort=new"
    # what the address says is what was asked: read back by the page's own reader, it is the same search
    import search_page
    for x in (p, params({"query": "nurse", "location": "TX", "entry_level": True, "posted_within_days": 7, "job_type": "Contract", "schedule": "weekend"}), params({"field": "design", "location": "Lisbon", "sort": "pay"})):
        back = search_page.params(urllib.parse.parse_qs(address(x).partition("?")[2]))
        assert all(back[k] == x[k] for k in x if k not in ("limit", "offset", "sum", "near")), {k: (back[k], x[k]) for k in x if back[k] != x[k]}
    job = {"title": "Data Analyst", "company": "Acme", "location": "Munich", "remote": True, "salary": "", "posted": "2026-12-20", "url": "https://x/job/a/", "not_confirmed_since": "2026-12-01", "other_places": 1}
    t = text(p, 31, [job], {}, "https://x" + address(p))
    assert t.startswith("31 open jobs match, 1 to 1:\n1. Data Analyst — Acme · Munich · remote · posted 2026-12-20 · not confirmed since 2026-12-01, may have closed · 1 more opening of this role"), t
    x_ = {"title": "Nurse", "company": "Acme", "location": "Dallas, TX", "remote": False, "salary": "", "posted": "", "url": "https://x/1"}
    few = text(p, 0, [], {"age": 67}, "u", near={"drop": "age", "total": 67}, others=[x_])
    assert few.startswith("No open jobs match.\n\nClose matches, the same search without the date filter (67 open):\n1. Nurse — Acme · Dallas, TX") or few.startswith("No open jobs match.\n\nClose matches"), few
    few = text(p, 1, [x_], {}, "u", near={"drop": "age", "total": 67}, others=[x_])
    assert "\n2. Nurse" in few and few.endswith("share: u"), few
    assert "page 3 goes on" in text({**p, "offset": 1, "limit": 1}, 2, [], {}, "u", found=1, more=True) and "goes on" not in text({**p, "offset": 1, "limit": 1}, 2, [], {}, "u", found=1)      # the closed ones of a page are out of the number already
    assert text(p, 0, [], {"loc": 21, "q": 3350, "xl": 9}, "") == "No open jobs match. Without the place: 21; without the words: 3,350."
    assert text(p, 1, [job], {}, "u").startswith("1 open job matches:") and "no page 2" in text({**p, "offset": 10, "limit": 10}, 7, [], {}, "u")
    import build
    assert FIELDS == {k: v for k, v in build.CAT.items() if k != build.OTHER[0]}, build.CAT
    print("ask_jobs: ok")


if __name__ == "__main__" and "--test" in sys.argv: _test()
