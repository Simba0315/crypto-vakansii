"""The search page for one search (/jobs/?q=nurse&loc=texas), drawn on the server with its own jobs, title and count.

Until 23 Dec 2026 every such address answered with the same file: "All jobs", "Loading…" and the newest 50 jobs of the whole site, which
app.js then replaced in the browser. Programs that read a page without running its scripts saw that and nothing else. On 22 Dec 2026 they
opened 17,518 different searches: ChatGPT for a person who had asked it (474), and the crawlers of ChatGPT, Claude and Perplexity. For
"Solidity, remote" and for "Accounts payable, Germany" alike the first job they read was a Direct Support Professional in Tennessee.

draw(template, ...) takes the built page (site/jobs/index.html) and changes what depends on the search: the title, the description, the
heading, the count, the list. The words are app.js's own (headline()), so the page does not change its heading when the script starts.
serve.py asks for it; nginx sends /jobs/ here only when the address holds a search, and keeps the file for everything else and for the
moments this program does not answer (server/hosting/nginx-hrn.conf).

    python3 search_page.py --test
"""
import html, re, sys, urllib.parse

import search_engine, share_pics

# the names app.js reads and writes (query()), in its order; "salary" is the short form our own lists link with (Pay stated: ?salary=1)
NAMES = ("q", "co", "cat", "lvl", "loc", "city", "rc", "sal", "salary", "age", "remote", "hybrid", "xl", "entry", "crypto", "any", "old", "ti", "nosal", "perk", "kind", "shift",
         "etype", "skills", "sort")
FLAG = re.compile("^[\U0001F1E6-\U0001F1FF]{2}\\s*")
THE = re.compile(r"^(?=United |Netherlands|Philippines|Czech Republic|Dominican Republic|San Francisco Bay|Middle East|UAE\b|UK\b|US\b)")
LIST = re.compile(r'<ul class="jobs" id="results"[^>]*>.*?</ul>(?:<script>\(function\(u\)\{.*?</script>)?', re.S)
WITHOUT = {"q": "the words", "co": "the company", "cat": "the category", "lvl": "the level", "loc": "the place", "city": "the city", "sal": "the pay filter", "age": "the date filter", "perk": "the perk", "kind": "the kind of work", "shift": "the schedule",
           "etype": "the job type", "remote": "“Remote”", "hybrid": "“Hybrid”", "xl": "the levels left out", "entry": "“Entry-level”", "crypto": "“Crypto & web3”",
           "any": "“Work from anywhere”", "real": "“Last 90 days only”", "skills": "the skills"}


def one(qs, k):
    return ((qs.get(k) or [""])[0] or "").strip()


def asked(qs):
    """Does the address hold a search? An order alone, a tracking parameter or an empty box does not: that is the page as built."""
    return any(one(qs, k) for k in NAMES if k not in ("sort", "rc", "old"))


def params(qs):
    """The list's parameters (search_engine.params) as app.js asks for them: fresh openings only unless the address says old, "salary=1" as
    the pay filter, and no country of our own guess (the visitor's is known only to the browser)."""
    q = {k: qs[k] for k in NAMES if one(qs, k) and k not in ("salary", "old")}
    if not one(qs, "sal") and one(qs, "salary") not in ("", "0"): q["sal"] = ["1"]
    if not one(qs, "old"): q["real"] = ["1"]
    if one(qs, "rc") == "0": q.pop("rc", None)
    if one(qs, "q") and not one(qs, "sort"): q["sort"] = ["rel"]             # app.js: words typed, best match first
    q["sum"], q["near"] = ["1"], ["1"]
    return search_engine.params(q)


def address(qs):
    """The page's own address: the names in app.js's order, nothing else (no utm_, no gclid)."""
    keep = [(k, one(qs, k)) for k in NAMES if one(qs, k)]
    return "/jobs/?" + urllib.parse.urlencode(keep)


def placed(qs):
    """The address of the same search with its place written as this page writes it, or "" when it already is. An assistant, or a link on another
    site, says ?loc=Saudi+Arabia, ?loc=Dallas,+TX or ?location=Berlin: the page drawn here dropped the place without a word and listed the jobs of
    the whole world (29 Dec 2026; app.js has read such a place since 2 Dec, but only in a browser). serve.py sends the reader to this address."""
    import ask_jobs
    import build
    g = search_engine.geo()
    known = {slug for _, slug, _ in build.PLACES} | set(g["names"].values())
    if one(qs, "loc") in known or not one(qs, "loc") and one(qs, "city"): return ""
    k = next((k for k in ("loc", "location", "l", "country") if one(qs, k)), "")
    if not k: return ""
    said = " ".join(one(qs, k).split())[:60]
    if k == "loc" and said == said.lower(): said = said.replace("-", " ")
    if k == "country" and re.fullmatch(r"[A-Za-z]{2}", said):                # the code of a country, never of a state: CA is Canada here
        w = {"loc": next((slug for _, slug, rule in build.PLACES if rule == said.upper()), ""), "city": "", "remote": False}
    else: w = ask_jobs.place(said)
    town = w["city"]
    if town:                                                                 # in the reader's own letters: the page's heading shows them
        name, _, state = town.partition(", ")
        i = said.lower().find(name)
        name = said[i:i + len(name)] if i >= 0 else name
        town = (name.title() if name == name.lower() else name) + (", " + state.upper() if state else "")
    q = {k_: v for k_, v in qs.items() if k_ in NAMES and k_ not in ("loc", "city")}
    if w["loc"]: q["loc"] = [w["loc"]]
    if town or one(qs, "city"): q["city"] = [town or one(qs, "city")]
    if w["remote"]: q["remote"] = ["1"]
    return address(q)


def menus(template):
    """The words of the menus in the built page: {"loc": {"germany": "🇩🇪 Germany"}, "cat": {...}, "lvl": {...}, "etype": {...}}."""
    out = {}
    for k in ("loc", "cat", "lvl", "etype", "age", "sal", "kind", "shift"):
        m = re.search(rf'<select id="{"f-shift" if k == "shift" else k}".*?</select>', template, re.S)
        out[k] = {}
        for attrs, text in re.findall(r"<option([^>]*)>([^<]*)</option>", m.group(0) if m else ""):
            v = re.search(r'value="([^"]*)"', attrs)
            v = html.unescape(v.group(1) if v else text)
            if v: out[k].setdefault(v, html.unescape(text))
    return out


def shift_words(k):
    """"night shift", "weekdays", "shifts of 10+ hours": a schedule after a comma."""
    s = search_engine.SHIFTS[k]
    return s[:1].lower() + s[1:]


def headline(qs, p, menu):
    """What is listed, in words: app.js headline(), word for word. "" when nothing can be said better than "All jobs"."""
    w = " ".join(one(qs, "q").split())
    flag = lambda t: THE.sub("the ", re.sub(r"\s*\((?!country).*\)$", "", FLAG.sub("", t)))
    where = one(qs, "city") or (flag(menu["loc"].get(p["loc"], "")) if p["loc"] else "")
    pre, tail, noun = [], "", "jobs"

    def put(x):
        if not re.search(r"\b" + re.escape(x) + r"\b", w, re.I): pre.append(x)
    if p["remote"] or p["any"]: put("remote")
    elif p["hybrid"]: put("hybrid")
    if p["etype"] == "Internship" or p["lvl"] == "Intern": noun = "internships"
    if p["etype"] and p["etype"] != "Internship": put(p["etype"].lower())
    if p["lvl"] in ("Lead", "Exec"): tail = ", " + menu["lvl"].get(p["lvl"], p["lvl"]).lower()
    elif p["lvl"] and p["lvl"] != "Intern": put(p["lvl"].lower())
    elif p["entry"]: put("entry-level")
    if p["crypto"]: put("crypto")
    if p["kind"] and (k := menu.get("kind", {}).get(p["kind"], "")):
        k = k[:1].lower() + k[1:] if k[1:2].islower() else k
        if re.match(r"internships-|new-grad", p["kind"]) and not w and noun != "internships": noun = k          # "Summer 2027 internships in Texas"
        else: tail += ", " + k
    if p["shift"]: tail += ", " + shift_words(p["shift"])
    cat = menu["cat"].get(p["cat"][0], "") if len(p["cat"]) == 1 else ""
    field = (re.sub(r"\b[A-Z][a-z]+", lambda m: m.group(0).lower(), cat) if pre else cat) + " " if cat else ""
    what = field + noun if not w else w if noun != "internships" or re.search(r"\bintern(?:s|ships?)?\b", w, re.I) else w + " internships"
    sk = asked_skills(qs, p)
    ask = " that ask for " + (sk[0] if len(sk) == 1 else ", ".join(sk[:-1]) + " and " + sk[-1]) if sk else ""
    t = (" ".join(pre) + " " if pre else "") + what + (" at " + p["co"] if p["co"] else "") + (" in " + where if where else "") + tail + ask
    return "" if t == "jobs" else t[:1].upper() + t[1:]


def said(got, p, menu):
    """The line under the heading: how many, and of them how many state the pay and are new. With none, what stands in the way."""
    n = got["total"]
    if not n:
        ways = [(v, k) for k, v in (got.get("without") or {}).items() if v and k in WITHOUT][:3]      # the closest search first (search_engine.RELAX)
        return "No jobs match." + (" Without " + "; without ".join(f"{WITHOUT[k]}: {v:,}" for v, k in ways) + "." if ways else "")
    s = got.get("sum") or {}
    more = [f"{s['pay']:,} state{'s' if s['pay'] == 1 else ''} the pay"] if s.get("pay") and p["sal"] != 1 else []
    if s.get("fresh") and not 0 < p["age"] <= 7: more.append(f"{s['fresh']:,} posted in the last 7 days")
    limits = [t for t in (menu["age"].get(str(p["age"]), "") if p["age"] else "", "pay stated" if p["sal"] == 1 else "") if t]
    return f"{n:,} job{'' if n == 1 else 's'}" + "".join(f", {t[:1].lower() + t[1:]}" for t in limits) + ("; " + ", ".join(more) if more else "")


def asked_skills(qs, p):
    """The skills in the order of the address, as app.js holds them; params() sorts them."""
    return [s for s in (x.strip() for x in one(qs, "skills").split(",")) if s in p["skills"]]


def named(k, qs, p, menu):
    """A filter as the visitor set it, for "without …": “Last 7 days”, “Dallas, TX”, the words “…”. app.js dropNames(), word for word."""
    plain = lambda t: re.sub(r"\s*\((?!country).*\)$", "", FLAG.sub("", t))
    if k == "q": return f"the words “{' '.join(one(qs, 'q').split())}”"
    if k in ("xl", "real"): return {"xl": "the levels left out", "real": "the 90-day limit"}[k]
    t = {"city": one(qs, "city"), "co": p["co"], "perk": p["perk"], "skills": " + ".join(asked_skills(qs, p)), "remote": "Remote", "hybrid": "Hybrid", "entry": "Entry-level", "crypto": "Crypto & web3",
         "any": "Work from anywhere", "cat": ", ".join(menu["cat"].get(c, c) for c in p["cat"]), "shift": search_engine.SHIFTS.get(p["shift"], ""),
         "sal": "Pay stated" if p["sal"] == 1 else menu.get("sal", {}).get(str(p["sal"]), "")}.get(k) or plain(menu.get(k, {}).get(str(p.get(k) or ""), ""))
    return f"“{t}”" if t else WITHOUT.get(k, "one filter")


# nginx sends /jobs/ to this program for these names (server/hosting/nginx-hrn.conf, $hrn_search); with others alone the page of all jobs comes back
SENT = {"q", "cat", "lvl", "loc", "city", "sal", "salary", "age", "remote", "hybrid", "xl", "entry", "crypto", "any", "nosal", "perk", "etype", "skills"}


def lighter(qs, k):
    """The address of the same search without the filter k, taken out of the words too ("remote nurse"); "" when no address of ours says it."""
    keys, q = {"sal": ("sal", "salary"), "real": ()}.get(k, (k,)), one(qs, "q")
    words = search_engine.unsaid(q, k)
    if k != "real" and words == q and not any(one(qs, x) for x in keys): return ""
    left = {**{x: v for x, v in qs.items() if x not in keys}, **({"q": [words]} if words != q else {}), **({"old": ["1"]} if k == "real" else {})}
    return address(left) if any(one(left, x) for x in SENT) else ""


def near_head(got, qs, p, menu):
    """The line between the few jobs found and the closest others (search_engine.listing, near): what was left out to find them."""
    e, n = lambda s: html.escape(s, quote=True), got["near"]
    link = lambda k, words: f'<a href="{e(a)}">{words}</a>' if (a := lighter(qs, k)) else words
    jobs = lambda v: f"{v:,} job{'' if v == 1 else 's'}"
    more = [link(k, f"Without {e(named(k, qs, p, menu))}: {jobs(v)}") for k, v in got["without"].items() if k != n["drop"]][:3]
    return (f'<li class="sx-near"><b>Close matches</b> <span>The same search without {e(named(n["drop"], qs, p, menu))}: ' + link(n["drop"], jobs(n["total"])) + "</span>"
            + (f' <span class="sx-or">{" ".join(more)}</span>' if more else "") + "</li>")


def draw(template, qs, p, got, rows, menu, site, full, near=()):
    """The page: template is site/jobs/index.html, rows the list's rows as HTML in the order of got["hits"], near those of got["near"]."""
    e = lambda s: html.escape(s, quote=True)
    t, n = headline(qs, p, menu) or "All jobs", got["total"]
    title = f"{t}{f': {n:,} open' if n else ''} | {site}"
    first = [f"{h[0].get('title')} at {h[0].get('company')}" for h in got["hits"][:3]]
    desc = (f"{t}: {said(got, p, menu)}." if n else f"{t}: no open jobs match right now.") + (f" The first: {'; '.join(first)}." if first else "") + " Read from employers' own career pages."
    desc = desc if len(desc) <= 300 else desc[:299].rsplit(" ", 1)[0].rstrip(",;.") + "…"
    url = e(full + address(qs))
    out = template

    def put(rx, new):
        nonlocal out
        out, k = re.subn(rx, lambda m: new, out, count=1, flags=re.S)
        return k
    put(r"<title>.*?</title>", f"<title>{e(title)}</title>")
    put(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(desc)}">')
    put(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">')
    put(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{e(title)}">')
    put(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{e(desc)}">')
    put(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">')
    # a search sent in a chat shows the picture of its field or its place ("Jobs in India"); without one, the picture of the search page stays
    if n_ := share_pics.name(f"jobs/{[*p['cat']][0]}/") if len(p["cat"]) == 1 else share_pics.name(f"locations/{p['loc']}/") if p["loc"] else "":
        put(r'<meta property="og:image" content="[^"]*">', f'<meta property="og:image" content="{e(share_pics.url("", full, "", n=n_))}">')
    if one(qs, "q"): put(r'<input type="search" id="q" ', f'<input type="search" id="q" value="{e(one(qs, "q"))}" ')
    # data-was, data-title: what app.js goes back to when the visitor clears the search
    was = re.search(r"<title>(.*?)</title>", template, re.S)
    ok = put(r'id="sx-h1">[^<]*', f'id="sx-h1" data-was="All jobs" data-title="{was.group(1) if was else ""}">{e(t)}') and put(r'(?<=id="count">)[^<]*', e(said(got, p, menu)))
    m = LIST.search(out)
    if not ok or not m: return None                 # the built page has changed: better the file as it is than half a page
    return out[:m.start()] + '<ul class="jobs" id="results">' + "".join(rows) + (near_head(got, qs, p, menu) + "".join(near) if near else "") + "</ul>" + out[m.end():]


def _test():
    q = lambda s: urllib.parse.parse_qs(s)
    menu = {"loc": {"germany": "🇩🇪 Germany", "united-states": "🇺🇸 United States", "new-york": "🇺🇸 New York (city and state)", "georgia-country": "Georgia (country)"},
            "cat": {"engineering": "Engineering", "people": "HR & Recruiting"}, "lvl": {"Lead": "Lead and above", "Senior": "Senior"}, "etype": {}, "age": {"7": "Last 7 days"}, "sal": {}, "kind": {"night-shift": "Night shift", "prn-jobs": "PRN and per diem"}}
    h = lambda s: headline(q(s), params(q(s)), menu)
    for s, want in (("remote=1&skills=Solidity", "Remote jobs that ask for Solidity"), ("loc=germany&remote=1&skills=Figma,CSS", "Remote jobs in Germany that ask for Figma and CSS"),
                    ("q=Data scientist&entry=1&age=7", "Entry-level Data scientist"), ("loc=united-states&salary=1", "Jobs in the United States"), ("cat=people&loc=new-york", "HR & Recruiting jobs in New York"),
                    ("cat=engineering&remote=1", "Remote engineering jobs"), ("etype=Internship&loc=germany", "Internships in Germany"), ("q=remote nurse&remote=1", "Remote nurse"),
                    ("lvl=Lead&cat=engineering", "Engineering jobs, lead and above"), ("kind=night-shift", "Jobs, night shift"), ("co=Tyson Foods&loc=united-states", "Jobs at Tyson Foods in the United States"), ("kind=prn-jobs&loc=germany", "Jobs in Germany, PRN and per diem"), ("q=Nurse&shift=night&loc=germany", "Nurse in Germany, night shift"),
                    ("shift=weekdays", "Jobs, weekdays"), ("shift=nonsense", ""), ("age=7", ""), ("city=Del Mar, CA", "Jobs in Del Mar, CA"), ("loc=georgia-country", "Jobs in Georgia (country)")):
        assert h(s) == want, (s, h(s), want)
    p = params(q("loc=germany&salary=1"))
    assert p["sal"] == 1 and p["real"] and p["sort"] == "new" and not params(q("old=1&loc=germany"))["real"] and params(q("q=nurse"))["sort"] == "rel"
    assert params(q("rc=0&remote=1"))["rc"] == "" and params(q("rc=us&remote=1"))["rc"] == "US"
    assert asked(q("loc=germany")) and not asked(q("utm_source=x&gclid=1")) and not asked(q("sort=sal")) and not asked(q("q=")) and not asked({})
    assert address(q("utm_source=x&skills=C%2B%2B&loc=germany")) == "/jobs/?loc=germany&skills=C%2B%2B"
    import build
    for s, want in (("q=nurse&loc=Saudi+Arabia", "/jobs/?q=nurse&loc=saudi-arabia"), ("loc=Dubai", "/jobs/?loc=uae"), ("loc=Qatar&utm_source=x", "/jobs/?city=Qatar"), ("loc=riyadh", "/jobs/?city=Riyadh"),
                    ("loc=Dallas,+TX", "/jobs/?city=Dallas%2C+TX"), ("location=Munich, Germany&remote=1", "/jobs/?loc=germany&city=Munich&remote=1"), ("country=SA", "/jobs/?loc=saudi-arabia"), ("loc=United+Arab+Emirates", "/jobs/?loc=uae"),
                    ("country=ca&q=x", "/jobs/?q=x&loc=canada"), ("l=Remote", "/jobs/?remote=1"), ("loc=Remote (US)", "/jobs/?loc=united-states&remote=1"), ("loc=Germany&city=Bonn", "/jobs/?loc=germany&city=Bonn"),
                    ("loc=germany", ""), ("city=Riyadh", ""), ("city=Riyadh&country=SA", ""), ("q=nurse", ""), ("where=Chicago, IL", ""), ("loc=", "")):
        assert placed(q(s)) == want, (s, placed(q(s)), want)
        assert not want or not placed(q(want.partition("?")[2])), want       # never a second turn
    assert not any(placed({"loc": [slug]}) for _, slug, _ in build.PLACES)
    hit = ({"title": "Nurse <b>", "company": "A & B"}, 0)
    got = {"total": 1234, "hits": [hit], "sum": {"pay": 310, "fresh": 52}, "without": {}}
    assert said(got, p, menu) == "1,234 jobs, pay stated; 52 posted in the last 7 days", said(got, p, menu)
    few = {"total": 1, "hits": [hit], "without": {"age": 67, "loc": 3120, "q": 900}, "near": {"drop": "age", "total": 67, "hits": [hit]}}
    s = "age=7&loc=germany&q=Project+coordinator&utm_source=x"
    assert near_head(few, q(s), params(q(s)), menu) == ('<li class="sx-near"><b>Close matches</b> <span>The same search without “Last 7 days”: <a href="/jobs/?q=Project+coordinator&amp;loc=germany">67 jobs</a></span> '
        '<span class="sx-or"><a href="/jobs/?q=Project+coordinator&amp;age=7">Without “Germany”: 3,120 jobs</a> <a href="/jobs/?loc=germany&amp;age=7">Without the words “Project coordinator”: 900 jobs</a></span></li>'), near_head(few, q(s), params(q(s)), menu)
    assert lighter(q("salary=1&loc=germany"), "sal") == "/jobs/?loc=germany" and lighter(q("q=x"), "real") == "/jobs/?q=x&old=1" and lighter(q("q=x"), "remote") == ""
    assert lighter(q("q=remote nurse&remote=1"), "remote") == lighter(q("q=Remote nurse"), "remote") == "/jobs/?q=nurse" and lighter(q("q=part time nurse&etype=Part-time"), "etype") == "/jobs/?q=nurse"
    assert lighter(q("age=7&co=Acme"), "age") == "" and lighter(q("co=Acme&loc=x"), "real") == "/jobs/?co=Acme&loc=x&old=1"          # an address of ?co= alone comes back as the page of all jobs
    assert named("skills", q("skills=Python,Excel"), params(q("skills=Python,Excel")), menu) == "“Python + Excel”"
    assert named("sal", q("salary=1"), params(q("salary=1")), menu) == "“Pay stated”" and named("skills", q("skills=CSS,Figma"), params(q("skills=CSS,Figma")), menu) == "“CSS + Figma”"
    assert said({"total": 0, "without": {"remote": 120, "skills": 45}}, p, menu) == "No jobs match. Without “Remote”: 120; without the skills: 45."
    page = ('<title>All</title><meta name="description" content="x"><link rel="canonical" href="https://s/jobs/"><meta property="og:url" content="https://s/jobs/"><meta property="og:image" content="https://s/og.jpg">'
            '<input type="search" id="q" list="sugg"><h1 class="h1s" id="sx-h1">All jobs</h1><p class="note" id="count">Loading…</p>'
            '<ul class="jobs" id="results"><li>old</li></ul><script>(function(u){x})(1)</script><p>after</p>')
    s = 'q=a"><script>&loc=germany'
    out = draw(page, q(s), params(q(s)), got, ["<li>new</li>"], menu, "Jobs", "https://s")
    assert "<li>new</li></ul><p>after</p>" in out and "<li>old" not in out and "Loading" not in out and '<script>&' not in out and out.count("<script>") == 0, out
    assert 'href="https://s/jobs/?q=a%22%3E%3Cscript%3E&amp;loc=germany"' in out and "Nurse &lt;b&gt; at A &amp; B" in out, out
    assert 'id="sx-h1" data-was="All jobs" data-title="All">' in out, out
    share_pics.HAVE.update({"in-germany": "1", "design": "2"})
    pic = lambda s: re.search(r'og:image" content="([^"]*)"', draw(page, q(s), params(q(s)), got, [], menu, "Jobs", "https://s")).group(1)
    assert [pic(s) for s in ("loc=germany", "loc=germany&cat=design", "cat=design,nosuch&loc=germany", "q=nurse", "loc=nosuch")] == [
        "https://s/share/in-germany.png?v=1", "https://s/share/design.png?v=2", "https://s/share/in-germany.png?v=1", "https://s/og.jpg", "https://s/og.jpg"]
    s = "age=7&loc=germany&q=nurse"
    assert '<li>new</li><li class="sx-near">' in (out := draw(page, q(s), params(q(s)), few, ["<li>new</li>"], menu, "Jobs", "https://s", ["<li>near</li>"])) and "</li><li>near</li></ul>" in out, out
    assert draw("<title>x</title>", q(s), params(q(s)), got, [], menu, "Jobs", "https://s") is None
    print("search_page: ok")


if __name__ == "__main__" and "--test" in sys.argv: _test()
