#!/usr/bin/env python3
"""The open jobs an employer lists on its own careers site, as the check of the jobs we read from Workday.

Workday refuses most of what we ask (22 Dec 2026: 671 employers, 257,000 open jobs not confirmed since 1 to 19 December). Many of the same
employers run a careers site of their own in front of it (Phenom, Radancy, Jibe and others), and its sitemap, which robots.txt names for
every reader, holds the address of every open posting with Workday's requisition number in it:
    https://jobs.parsons.com/jobs/acquisition-specialist-...-r-184117-jobs--project-prog...
    https://careers.truist.com/us/en/job/TBJTBFUSR0122820EXTERNALENUS/Universal-Banker-Southaven
own_sites.json holds the employers it was tried with: {company: {"maps": [sitemap addresses], "why": what the trial showed}}.

confirm(): a job of ours whose number is on the employer's list today was open today (last_seen, checked_at). A job that is not on it is
closed only when the list has shown in this same reading that it holds all of them: nearly every job Workday itself confirmed in the last two
days is there (WHOLE), or, where Workday told us of none, the list names jobs of every place and every country we know the employer hires in
(23 Dec 2026: the share named is much the same from one state to the next, 96% at J.B. Hunt, 51% at Sutter Health; where a site leaves a
country out, as Walmart's leaves out Canada, all of its jobs are missing) and the job has not been confirmed for GONE_FAR days.
"Closed" jobs that a list still names were open again when looked at (16 of 17 pages, posted anew in December), so a few of them are no
sign of an old list; more than STALE of them are, and such a list is not believed.

No list proves itself: what this check confirmed is not counted as confirmed by Workday ("own" keeps both days), or a list with a part missing would be
whole on the next day. And a job closes only on the second day the list leaves it out ("miss").

look(): most of these sites answer for one posting too ("page": its address by the number): 200 while it is open, 404 or 410 once it is closed.
There a job the list does not name is asked for by itself, and only that answer closes it (23 Dec 2026: 28 of 32 such jobs had closed, and
four were open at PNC, Sutter Health and U.S. Bank, whose sitemaps leave some out). Two jobs the list does name are asked first, and when
they do not answer as open ones nothing is closed there.

read_new(): most of these sites run on Phenom, whose page of a posting holds its text, its date, its places and its address on Workday. So
the postings on the list that we do not have are read there ("read": true), under the id and the address Workday itself gives them, and
nothing changes for them on the day Workday answers again.

learn(): other careers sites (Radancy and others) number their addresses in their own way, but the page of a posting names its address on Workday,
and mostly holds its text and date for search engines (JSON-LD). There ("jobs": how the address of a posting looks) each page is read once and
the number it names is kept (PAGES_OF), so that from then on the sitemap alone tells what is open. Nothing is closed before nearly all of the
list has been read.

Only what robots.txt leaves open is read, one request at a time for each site. The sites on Phenom stand behind one guard, which counts the
requests of an address at all of them together (23 Dec 2026: at about eight a second it shut the door), so they share one pace (Gate, "guard")
and are left alone for the rest of the run after a few refusals; the sites on Radancy share another. gather() reads while collect.py reads the boards, apply() writes what it found
into the database at the end. python3 own_sites.py: the tests."""
import collections, concurrent.futures, datetime, gzip, html, json, os, random, re, subprocess, threading, time, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAPS, PAUSE, SECONDS = 90, .4, 150      # sitemaps of one employer read in one run at most, seconds between two of them, and for all of them
STALE, STALE_OF = .3, 25                # a list with more than this share of the jobs that closed 3 to 45 days ago is not believed; judged on this many at least
WHOLE, WHOLE_OF = .97, 20               # a list with this share of the jobs confirmed in the last two days holds all of them; judged on this many at least
GONE_DAYS, GONE_FAR = 5, 14             # and only then a job it does not name, not confirmed for so many days, has closed; so many when Workday told us nothing lately
                                        # It closes on the second day the list leaves it out ("miss" holds the first), so that one bad copy of a list closes nothing
REST = 3                                # a job that closed less than so many days ago is not opened again by a careers site, which is often a day or two behind
NAMED, PLACE_OF, PLACE_NAMED, HOLES = .4, 8, .15, .02      # there: the share of our jobs the list names at least; a place with so many jobs of which under
                                        # so many are named is one the site leaves out, and with more than HOLES of the jobs in such places it closes nothing
DATED = 420                             # requests in one run at all the sites on Eightfold together: on 24 Dec 2026 they began to refuse after some 1,500 in an hour, one in .7 s
READS = 1500                            # pages read at one site in one run at most to learn their numbers
ASK, PAGES, MOST = 300, 300, 3000       # jobs asked for by themselves and new postings read at one employer's site in one run at most; and none of these for an employer with so many open jobs
MINUTES = float(os.environ.get("HRN_OWN_MINUTES") or 35)     # for both at all of them together, while collect.py reads the boards (HRN_COLLECT_MINUTES, 40)
GAP, REFUSALS = .7, 3                   # seconds between two requests to any of the sites on Phenom, and refusals in a row after which none is asked again in this run
GUARDS = {"phenom": GAP, "radancy": .5, "paradox": .5, "eightfold": 1.5}; ALONE = 1.0          # the pace of each guard, and of a site that stands alone
READ_OF = .98                           # the share of a list's postings whose pages have been read before it closes anything (learn)
PAGES_OF = ROOT / "data" / "own_sites_pages.json"            # {company: {address: [Workday's id or "", day read, 1 when the posting is not for us and is not to be read again, 2 when the page is gone]}}, kept by update.yml too
SKIP = ROOT / "data" / "own_sites_skip.json"                 # postings read and left out (not in English, no text): {address: day}, kept between runs by update.yml
LOC = re.compile(r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]\s]+)")
NUMBER = re.compile(r"(?i)(?<![A-Z0-9])(?:JR|REQ|RQ|R|P|J)?[-_ ]?\d{2,8}(?:-\d{4,8})?(?![0-9])")
PHENOM = re.compile(r"/job/([A-Za-z0-9]+?)EXTERNAL[A-Z]{2,}/")
PAGE = re.compile(r"(?i)^https://[^?#]+/job/([A-Za-z0-9_.-]*\d[A-Za-z0-9_.-]*)/[^/?#]+/?$")
WORKDAY = re.compile(r"(https://(?:[\w-]+\.wd\d+\.myworkdayjobs\.com|wd\d+\.myworkdaysite\.com/recruiting)/[^?#]+?/job/[^?#]+?)(?:/apply(?:/.*)?)?/?(?:[?#].*)?$")
WHOLE_MAP = re.compile(r"(?s)(?:</(?:\w+:)?(?:urlset|sitemapindex)>|<(?:urlset|sitemapindex)[^<>]*/>)\s*(?:<!--.*?-->\s*)*$")
OVER = re.compile(r"(?i)no longer (?:available|accepting|open|active)|(?:job|position|posting|requisition|role) (?:has been|is|was) (?:filled|closed|removed|expired)|not found")
JOB_URL = re.compile(r"(?i)job|career|position|requisition|opening|vacanc|req")


# what collect.COUNTRY_CODES does not write out: read as they are, most of these would be a US state's
LANDS = {"AL": "Albania", "AZ": "Azerbaijan", "BD": "Bangladesh", "BG": "Bulgaria", "BH": "Bahrain", "BN": "Brunei", "BO": "Bolivia", "CY": "Cyprus", "DO": "Dominican Republic", "DZ": "Algeria",
         "EC": "Ecuador", "EE": "Estonia", "GA": "Gabon", "GE": "Georgia (country)", "GH": "Ghana", "GT": "Guatemala", "HN": "Honduras", "HR": "Croatia", "IQ": "Iraq", "IS": "Iceland", "JO": "Jordan", "KW": "Kuwait", "KZ": "Kazakhstan",
         "LA": "Laos", "LB": "Lebanon", "LK": "Sri Lanka", "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "ME": "Montenegro", "MN": "Mongolia", "MO": "Macao", "MT": "Malta", "NP": "Nepal", "OM": "Oman",
         "PK": "Pakistan", "PY": "Paraguay", "RS": "Serbia", "SD": "Sudan", "SI": "Slovenia", "SK": "Slovakia", "SV": "El Salvador", "TN": "Tunisia", "TZ": "Tanzania", "UG": "Uganda", "UY": "Uruguay", "UZ": "Uzbekistan", "VE": "Venezuela", "ZM": "Zambia"}


def norm(x):
    return re.sub(r"[^A-Za-z0-9]", "", x).upper()


def number(jid, slugs):
    """Workday's requisition number of one of our ids (workday-<company>-JR100023-1): JR100023, without the count Workday adds when it posts
    the same requisition again; "" when it is too short to be told from other numbers in an address."""
    for s in slugs:
        if jid.startswith(f"workday-{s}-"):
            n = jid[len(s) + 9:]; n = re.sub(r"(?<=\d{4})-\d{1,2}$", "", n)
            return norm(n) if len(re.sub(r"\D", "", n)) >= 5 else ""
    return ""


def found(url, want):
    """The numbers of want (normalised) that an address of a sitemap names."""
    path = urllib.parse.unquote(url.split("://", 1)[-1].partition("/")[2])
    if not JOB_URL.search(url): return set()
    if not JOB_URL.search(path): want = {n for n in want if not n.isdigit()}      # "job" only in the name of the site (jobs.x.com/location/75201): a bare number may be anything there
    out = set()
    for code in PHENOM.findall("/" + path):             # Phenom: the site's code, then the number: ROURSAUS R188625 EXTERNAL ENUS
        code = code.upper()
        for i in range(max(0, len(code) - 16), len(code) - 4):
            if code[i:] in want and not (code[i].isdigit() and i and code[i - 1].isdigit()): out.add(code[i:]); break      # JR12345, not R12345 in it
    for part in re.split(r"[/?=&]", path):
        if norm(part) in want: out.add(norm(part)); continue
        for m in NUMBER.finditer(part):
            if norm(m[0]) in want: out.add(norm(m[0]))
    return out


def get(url, timeout=40, most=60_000_000):
    """(status, where it led, text) with the pace of one reader."""
    import net
    time.sleep(PAUSE)
    try:
        r = subprocess.run(["curl", "-s", "-4", "-L", "--compressed", "--max-time", str(timeout), "--max-filesize", str(most), "-A", net.UA, "-w", "\n%{http_code} %{url_effective}", url],
                           capture_output=True, timeout=timeout + 5)
    except Exception:
        return 0, "", ""
    if r.returncode: return 0, "", ""                    # broken off, too large, too slow: half a list with "200" on it is worse than none
    body, _, tail = r.stdout.rpartition(b"\n")
    code, _, at = tail.decode("utf-8", "replace").partition(" ")
    if body[:2] == b"\x1f\x8b":                          # sitemap.xml.gz
        try: body = gzip.decompress(body)
        except Exception: body = b""
    return int(code) if code.isdigit() else 0, at, body.decode("utf-8", "replace")


class Gate:
    """One pace for the sites that stand behind the same guard."""
    def __init__(self, get, gap=GAP, most=0):
        self.get, self.gap, self.lock, self.next, self.no, self.shut, self.asked, self.most = get, gap, threading.Lock(), 0.0, 0, False, 0, most

    def __call__(self, url, *a):
        with self.lock:
            if self.shut or self.most and self.asked >= self.most: return 0, "", ""       # refused, or as much as one run may ask
            at = self.next = max(time.monotonic(), self.next + self.gap); self.asked += 1
        time.sleep(max(0, at - time.monotonic()))
        if self.shut: return 0, "", ""
        got = self.get(url, *a)
        with self.lock:
            self.no = self.no + 1 if got[0] in (403, 429) else 0
            if self.no >= REFUSALS: self.shut = True
        return got


class Robots:
    """robots.txt as RFC 9309 reads it: of the lines that fit an address the longest decides, Allow when two are as long; * and $ as written there. The reader in
    Python before 3.14 takes the first line that fits, and "Disallow: /" above "Allow: /careers" (every site on Eightfold) closed to it what is open."""
    def __init__(self, text):
        self.groups, names, fresh = collections.defaultdict(list), [], True
        for line in text.splitlines():
            k, _, v = line.split("#", 1)[0].partition(":"); k, v = k.strip().lower(), v.strip()
            if k == "user-agent":
                if not fresh: names = []
                names.append(re.split(r"[/\s]", v.lower())[0]); self.groups[names[-1]]; fresh = True
            elif k in ("allow", "disallow"):
                fresh = False
                for n in names if v else ():
                    self.groups[n].append((len(v), k == "allow", re.compile("".join(".*" if c == "*" else re.escape(c) for c in v.removesuffix("$")) + ("$" if v.endswith("$") else ""))))

    def open(self, agent, url):
        path = "/" + url.split("://", 1)[-1].partition("/")[2].split("#")[0]; agent = re.split(r"[/\s]", agent.lower())[0]
        fit = [(n, yes) for n, yes, rx in self.groups.get(agent if agent in self.groups else "*", ()) if rx.match(path)]
        return max(fit)[1] if fit else True


def allowed(rules, url):
    """Whether robots.txt of the site, read before, leaves the address open to every reader and to us by name."""
    import net
    r = rules.get("/".join(url.split("/")[:3]))
    return bool(r) and r.open("*", url) and r.open(net.UA, url)


def addresses(maps, get=get, clock=time.monotonic, rules=None, seconds=SECONDS):
    """rules: a dict that receives what robots.txt of each site allows. Every address in the sitemaps, those of an index included (the ones that say job first); None when one could not be read: a list with
    a part missing says nothing of the jobs in that part. robots.txt of each site is asked first."""
    rules = {} if rules is None else rules
    t0, seen, todo, out = clock(), set(), [(m, 0) for m in maps], []
    while todo:
        url, depth = todo.pop(0)
        if url in seen: continue
        if len(seen) >= MAPS or clock() - t0 > seconds: return None
        seen.add(url)
        site = "/".join(url.split("/")[:3])
        if site not in rules:
            code, _, text = get(site + "/robots.txt", 20, 500_000)
            if code in (401, 403, 429) or code == 0 or code >= 500: return None
            rules[site] = Robots(text if code == 200 and "<html" not in text[:400].lower() else "")
        if not allowed(rules, url): return None
        code, _, text = get(url)
        if code != 200 or "<urlset" not in text[:6000] and "<sitemapindex" not in text[:6000] or not WHOLE_MAP.search(text[-3000:]): return None
        L = LOC.findall(text)
        if "<sitemapindex" in text[:6000]:
            if depth >= 2: return None
            todo += [(u.replace("&amp;", "&"), depth + 1) for u in sorted(L, key=lambda u: "job" not in u.lower()) if u.startswith("http")]
        else: out += L
    return out


def boarded(j):
    """The day Workday itself last confirmed a job: last_seen, or what it was before this check moved it ("own": [the day this check confirmed it, Workday's])."""
    seen, own = str(j.get("last_seen") or ""), j.get("own") or ["", ""]
    return own[1] if own[0] == seen else seen


def judge(jobs, slugs, urls, today, names=None):
    """What an employer's own list (urls, or the numbers themselves in names) says of our jobs of that employer: {"open": the jobs it names, "gone": those it shows to have closed,
    "ask": those it does not name and nobody confirmed for GONE_DAYS, "why": in words}. jobs: our records of the employer, the closed ones too."""
    day = lambda n: (datetime.date.fromisoformat(today) - datetime.timedelta(days=n)).isoformat()
    num = {j["id"]: n for j in jobs if (n := number(j["id"], slugs))}
    want = set(num.values())
    if names is None:
        names = set()
        for u in urls: names |= found(u, want)
    live = [j for j in jobs if j.get("active") and j["id"] in num]
    open_n = {num[j["id"]] for j in live}
    back = {num[j["id"]]: j for j in jobs if not j.get("active") and j.get("own_shut") and j["id"] in num and num[j["id"]] in names - open_n}      # closed by this very check
    shut = {num[j["id"]] for j in jobs if not j.get("active") and not j.get("own_shut") and j["id"] in num and day(45) <= str(j.get("closed") or "") <= day(3)} - open_n
    late = [j for j in live if boarded(j) >= day(1)]             # by Workday itself: what this check confirmed proves nothing of the list, or a list with a part
                                                                                                       # missing would be its own proof on the next day (found by a second reader, 23 Dec 2026)
    on = [j for j in live if num[j["id"]] in names]
    stale = len(shut & names) / len(shut) if shut else 0
    whole = sum(num[j["id"]] in names for j in late) / len(late) if late else 0
    unnamed = [j for j in live if num[j["id"]] not in names and str(j.get("last_seen") or "9999") <= day(GONE_DAYS)]
    say = f"{len(on)} of {len(live)} open jobs named, {len(shut & names)} of {len(shut)} closed ones still there, {round(100 * whole)}% of {len(late)} confirmed lately"
    if len(shut) >= STALE_OF and stale > STALE: return {"open": [], "gone": [], "ask": unnamed, "why": "not believed: " + say}
    gone, seen = [], lambda j: str(j.get("last_seen") or "9999")
    if len(late) >= WHOLE_OF:
        if whole >= WHOLE: gone = [j for j in live if num[j["id"]] not in names and seen(j) <= day(GONE_DAYS)]
    elif len(live) >= WHOLE_OF and len(on) >= NAMED * len(live):
        at = collections.defaultdict(list)
        for j in live: at[str(j.get("location") or "").split(";")[0].split(",")[-1].strip().lower()].append(num[j["id"]] in names)
        rest = lambda x: (len(on) - sum(x)) / max(1, len(live) - len(x))      # the share it names elsewhere: seven jobs in Canada, none of them named, are no accident where it names six of ten
        holes = sum(len(x) for x in at.values() if len(x) >= PLACE_OF and sum(x) < PLACE_NAMED * len(x) or 3 <= len(x) < PLACE_OF and not any(x) and (1 - rest(x)) ** len(x) < .002)
        if holes <= HOLES * len(live):
            gone = [j for j in live if num[j["id"]] not in names and seen(j) <= day(GONE_FAR)]
        else: say += f", {holes} in places the site leaves out"
    return {"open": on, "gone": gone, "ask": unnamed, "why": say, "back": list(back.values())}


def posting_ld(page, at=""):
    """The same as posting() from a page that names its address on Workday and holds the posting for search engines (JSON-LD); without the latter only
    "url" and "id". A page that names several postings (others like it) is believed for the one its own address (at) or its Job ID names."""
    from collect import jazz_pay, wp_place
    flat = html.unescape(page).replace("\\/", "/")
    ids = {}
    for x in re.findall(r"(?:[\w-]+\.wd\d+\.myworkdayjobs|wd\d+\.myworkdaysite)\.com/[^\"'\\&\s<>]+/job/[^\"'\\&\s<>]+", flat):
        m = WORKDAY.match("https://" + x); tail = urllib.parse.unquote(m[1].rstrip("/").rsplit("/", 1)[-1]) if m else ""
        if "_" in tail: ids.setdefault(tail.rsplit("_", 1)[-1], re.sub(r"(?<=\.com)/[a-z]{2}-[A-Z]{2}(?=/)", "", m[1]))
    if len(ids) > 1:
        named = norm(at) + " " + " ".join(norm(x) for x in re.findall(r'"identifier"\s*:\s*(?:"([^"]*)"|\{[^{}]*?"value"\s*:\s*"([^"]*)")', flat) for x in x)
        ids = {k: u for k, u in ids.items() if norm(re.sub(r"(?<=\d{4})-\d{1,2}$", "", k)) in named}
    if len(ids) != 1: return {}
    out = {"url": next(iter(ids.values())), "id": next(iter(ids))}
    posts = []
    for raw in re.findall(r"(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>", page):
        try: d = json.loads(raw, strict=False)
        except ValueError: continue
        d = d.get("@graph", d) if isinstance(d, dict) else d
        posts += [x for x in (d if isinstance(d, list) else [d]) if isinstance(x, dict) and x.get("@type") == "JobPosting"]
    if len(posts) == 1 and posts[0].get("title") and posts[0].get("description"):
        j = posts[0]; ref = j.get("identifier"); ref = str(ref.get("value") or "") if isinstance(ref, dict) else str(ref or "")
        if re.fullmatch(r"(?i)(?:JR|REQ|RQ|R)[-_ ]?\d{4,}(?:-\d{1,2})?", ref.strip()) and norm(re.sub(r"(?<=\d{4})-\d{1,2}$", "", ref.strip())) != norm(re.sub(r"(?<=\d{4})-\d{1,2}$", "", out["id"])): return {}      # the text of one job beside the address of another
        for a in (x.get("address") for x in (j.get("jobLocation") if isinstance(j.get("jobLocation"), list) else [j.get("jobLocation")]) if isinstance(x, dict)):
            if isinstance(a, dict):                                  # a country in two letters is written out; a state (GA) stays as it is
                c = a.get("addressCountry"); c = c.get("name") if isinstance(c, dict) else c
                if str(c).upper() in LANDS: a["addressCountry"] = LANDS[str(c).upper()]
        desc = str(j["description"])
        if "<" not in desc and "&lt;" in desc: desc = html.unescape(desc)
        place = wp_place(j)
        if re.search(r"/job/Remote\b(?![^/]*(?i:hybrid))", out["url"]) and "remote" not in place.lower(): place = ", ".join(x for x in ("Remote", place) if x)
        kind = j.get("employmentType"); kind = ", ".join(map(str, kind)) if isinstance(kind, list) else str(kind or "")
        far = j.get("jobLocationType"); far = "TELECOMMUTE" in (far if isinstance(far, list) else [far]) and "hybrid" not in f"{out['url']} {j['title']}".lower()
        return {**out, "remote": far, "pay": jazz_pay(j) or "", "until": str(j.get("validThrough") or "")[:10], "title": re.sub(r"\s+", " ", html.unescape(str(j["title"]))).strip(), "desc": desc, "place": place, "posted": d_ if re.fullmatch(r"20\d\d-\d\d-\d\d", d_ := str(j.get("datePosted") or "")[:10]) else "",
                "type": kind.replace("_", " ").capitalize(), "dept": str(j.get("occupationalCategory") or j.get("industry") or "") if not isinstance(j.get("occupationalCategory") or j.get("industry"), (list, dict)) else ""}
    return out


def posting(page):
    """What a Phenom page shows of its posting: {"title", "desc", "place", "posted", "at", "type", "dept", "url" (its address on Workday), "id" (Workday's,
    as collect.fetch_feed takes it from the address)}, or {}."""
    from collect import phenom_job, strip_html
    j = phenom_job(page)
    m = WORKDAY.match(str(j.get("applyUrl") or "").strip())
    title = re.sub(r"\s+", " ", str(j.get("title") or "")).strip()
    main, more = str(j.get("description") or ""), str(j.get("externalDescription") or "")
    desc = main + (more if strip_html(more).strip()[:200] not in strip_html(main) else "")
    if not m or not title or not strip_html(desc).strip(): return {}
    tail = m[1].rstrip("/").rsplit("/", 1)[-1]
    if "_" not in tail: return {}
    locs = [l for l in (j.get("multi_location") if isinstance(j.get("multi_location"), list) else []) if isinstance(l, dict)]
    place = "; ".join(dict.fromkeys(p for p in ([str(l.get("location") or l.get("cityStateCountry") or "").strip() for l in locs[:3]] or [str(j.get("location") or "").strip()]) if p))
    posted = str(j.get("postedDate") or j.get("dateCreated") or "")
    return {"title": title, "desc": desc, "place": place, "posted": posted[:10], "type": str(j.get("type") or ""), "dept": str(j.get("category") or ""),
            "url": m[1], "id": tail.rsplit("_", 1)[-1]}


def look(page, jobs, named, slugs, rules, stop, get=get):
    """(closed, open) of the jobs the list does not name, by the answer of each one's own page. page: the address, with {n} for the number as
    Workday writes it, {c} without its dashes; named: jobs the list names, two of which are asked first."""
    from collect import strip_html
    refused = []
    def at(j):
        n = next(j["id"][len(s) + 9:] for s in slugs if j["id"].startswith(f"workday-{s}-"))
        return list(dict.fromkeys(page.format(n=x, c=norm(x)) for x in (re.sub(r"(?<=\d{4})-\d{1,2}$", "", n), n)))      # R10002-1 stands under R10002 at some, under itself at others
    def ask(j):
        gone = 0
        for u in at(j):
            if refused or time.monotonic() > stop or not allowed(rules, u): return None
            code, _, text = get(u, 30, 8_000_000)
            if code in (404, 410): gone += 1; continue
            if code in (401, 403, 429): refused.append(code)
            if code != 200: return None                              # refused, or out of order: no answer
            if "phApp.ddo" in text: return True if norm(re.sub(r"(?<=\d{4})-\d{1,2}$", "", posting(text).get("id", ""))) == number(j["id"], slugs) else None
            words = strip_html(text)
            return True if number(j["id"], slugs) in norm(words + text) and not OVER.search(words) else None
        return False if gone else None
    shut, opened, silent = [], [], 0
    two = {number(j["id"], slugs): j for j in named}
    if not jobs or len(two) < 2 or not all(ask(j) for j in random.sample(list(two.values()), 2)): return shut, opened
    for j in random.sample(jobs, min(ASK, len(jobs))):
        if time.monotonic() > stop or refused or silent >= 5: break
        a = ask(j)
        if a is None: silent += 1
        else: (opened if a else shut).append(j)
    return shut, opened


def unknown(urls, have, skip=(), one=PAGE):
    """The addresses of the postings on the list that we do not have open, the newest numbers first; one address a posting, the English one when there is one. one: how
    the address of a posting looks, with the part that names it in brackets."""
    todo = {}
    for u in urls:
        m = one.search(u)
        if not m or u in skip: continue
        k = re.sub(r"(?i)EXTERNAL[A-Z]{2,}$", "", m[1]).upper()
        if k in todo and not ("/en/" in u and "/en/" not in todo[k]): continue
        if k in todo or not found(u, have): todo[k] = u
    return [todo[k] for k in sorted(todo, key=lambda k: int(re.findall(r"\d+", k)[-1]), reverse=True)]


def board(url):
    """The Workday site a posting stands on: its address up to /job/, without the language and the data centre (wd1, wd115: employers are moved)."""
    return re.sub(r"\bwd\d+\.", "", re.sub(r"/[a-z]{2}-[A-Z]{2}(?=/|$)", "", str(url or "").split("/job/")[0])).lower() if "/job/" in str(url or "") else ""


def read_new(company, urls, jobs, slugs, rules, stop, skip, today, get=get, crypto=False, one=PAGE):
    """(records of the postings on the list that we do not hold as open, read on the employer's own pages; the addresses to leave alone from now on)."""
    from collect import english, parse, strip_html
    have = {number(j["id"], slugs) for j in jobs if j.get("active")} - {""} | lately(jobs, slugs, today)
    ours = {board(j.get("url")) for j in jobs} - {""}            # only these: a posting on another of the employer's Workday sites would be closed by the next full read of our board
    out, left, dead = [], [], 0
    room = min(PAGES, MOST - sum(bool(j.get("active")) for j in jobs))
    for u in unknown(urls, have, skip, one)[:max(0, room)]:
        if time.monotonic() > stop or dead >= 10 and dead > len(out): break      # pages that hold no posting: the site has changed, or the list is old
        if not allowed(rules, u): continue
        code, _, text = get(u, 30, 8_000_000)
        if code in (0, 401, 403, 429) or code >= 500: break                       # refused or out of order: left alone until the next run
        p = (posting(text) or posting_ld(text, u)) if code == 200 else {}
        if not p.get("title") or today > p.get("until", "") > "2": dead += 1; continue
        words = strip_html(p["desc"])
        n = number(f"workday-{slugs[0]}-{p['id']}", slugs)
        if n in have: continue
        if n and not found(u, {n}): dead += 1; continue              # the page of another posting
        if not p["place"] or ours and board(p["url"]) not in ours or not n or not english(f"{p['title']}\n{words}"): left.append(u); continue
        rec = parse(company, "workday", p["id"], p["title"], p["url"], p["place"], p.get("remote", False), p["dept"], p["posted"] if p["posted"] <= today else "", words, p.get("pay", ""), p["type"], p["desc"], False)
        if rec: rec["crypto"] = crypto; out.append(rec); have.add(number(rec["id"], slugs))
        else: left.append(u)
    return out, left


def lately(jobs, slugs, today):
    """The numbers of the jobs that closed in the last REST days: a careers site that still lists one is behind."""
    day = (datetime.date.fromisoformat(today) - datetime.timedelta(days=REST)).isoformat()
    return {number(j["id"], slugs) for j in jobs if not j.get("active") and str(j.get("closed") or "") > day} - {""}


def learn(company, look_, urls, known, jobs, slugs, rules, stop, today, get=get, crypto=False, new=True):
    """(the numbers of the postings on the list, the share of the list whose pages have been read, new records, known as it is now). look_: how the address of
    a posting looks; known: what earlier runs read, PAGES_OF of this employer."""
    from collect import english, parse, slugify, strip_html
    urls = list(dict.fromkeys(u for u in urls if re.search(look_, u)))
    have = {number(j["id"], slugs) for j in jobs if j.get("active")} - {""}
    ours = {board(j.get("url")) for j in jobs} - {""}; far = (datetime.date.fromisoformat(today) - datetime.timedelta(days=7)).isoformat()
    out, dead, asked, room = [], 0, 0, min(PAGES, MOST - sum(bool(j.get("active")) for j in jobs)); quiet = have | lately(jobs, slugs, today)
    old_ = (datetime.date.fromisoformat(today) - datetime.timedelta(days=30)).isoformat(); tenants = {o.split("/")[2] for o in ours}
    # not read again, for a month: a page without a number for a week, a posting we hold or that closed just now, one that is not for us, and any of them while there is no room for new ones
    now = {u: known[u] for u in urls if u in known and (known[u][1] > far if not known[u][0] else known[u][1] > old_ and (known[u][2] or not new or room <= 0 or number(f"workday-{slugs[0]}-{known[u][0]}", slugs) in quiet))}
    waits = {slugify(str(j.get("title") or "")) for j in jobs if j.get("active") and str(j.get("last_seen") or "") < today} - {""}
    # first the ones with the title of a job of ours that waits for a check (in any order: the newest of them are rarely ours), then the newest
    todo = sorted((u for u in urls if u not in now), key=lambda u: (0, random.random()) if waits & set(urllib.parse.unquote(u).lower().split("/")) else (1, -int((re.findall(r"\d+", u) or ["0"])[-1][:15])))
    for u in todo:
        if len(out) >= room and (known.get(u) or [""])[0]: continue             # its number is known, and there is no room for it today
        if time.monotonic() > stop or asked >= READS or dead >= 15 and dead > asked * .7: break
        if not allowed(rules, u): continue
        code, _, text = get(u, 30, 8_000_000)
        if code in (0, 401, 403, 429) or code >= 500: break                       # refused or out of order: left alone until the next run
        asked += 1; p = (posting(text) or posting_ld(text, u)) if code == 200 else {}
        n = number(f"workday-{slugs[0]}-{p['id']}", slugs) if p and (not tenants or board(p["url"]).split("/")[2] in tenants) else ""
        now[u] = [p["id"] if n else "", today, 2 if code in (404, 410) else 0]
        if not n: dead += 1; continue
        if n in quiet or not new or len(out) >= room: continue
        words = strip_html(p.get("desc") or ""); now[u][2] = 1
        if not p.get("title") or today > p.get("until", "") > "2" or ours and board(p["url"]) not in ours or not words.strip() or not p["place"] or not english(f"{p['title']}\n{words}"): continue
        rec = parse(company, "workday", p["id"], p["title"], p["url"], p["place"], p.get("remote", False), p["dept"], p["posted"] if p["posted"] <= today else "", words, p.get("pay", ""), p["type"], p["desc"], False)
        if rec: rec["crypto"] = crypto; out.append(rec); now[u][2] = 0; quiet.add(n)
    now.update({u: known[u] for u in todo if u not in now and u in known and known[u][0]})      # not read again this time: still on the list under its number
    names = {number(f"workday-{slugs[0]}-{v[0]}", slugs) for v in now.values() if v[0]} - {""}
    # a page that named no job may stand for one of ours: it is not counted as read, and the words of its address keep the jobs of that title open
    blind = [u for u in urls if not (now.get(u) or [""])[0] and (now.get(u) or [0, 0, 0])[2] != 2]
    return names, 1 - len(blind) / len(urls) if urls else 0, out, now, {x for u in blind for x in urllib.parse.unquote(u).lower().split("/")}


def words_of(url):
    """The title and the place in the address of one of our jobs on Workday, letters and figures alone: .../job/Israel-Yokneam/Chip-Designer_JR2009084 is ("chipdesigner", "israelyokneam")."""
    m = re.search(r"/job/(?:([^/]+)/)?([^/]+)_[^/_]+/?$", urllib.parse.unquote(str(url or "")).split("?")[0]); flat = lambda s: re.sub(r"[\W_]+", "", s or "").lower()
    return (flat(m[2]), flat(m[1])) if m else ("", "")


WIDE = set("""alabama alaska arizona arkansas california colorado connecticut delaware florida georgia hawaii idaho illinois indiana iowa kansas kentucky louisiana maine maryland massachusetts
michigan minnesota mississippi missouri montana nebraska nevada hampshire jersey mexico york carolina dakota ohio oklahoma oregon pennsylvania rhode island tennessee texas utah vermont virginia
washington wisconsin wyoming united states america kingdom china india japan korea taiwan singapore malaysia germany france italy spain poland ireland israel canada australia brazil netherlands
remote hybrid virtual home field office offices site main campus building plant multiple various locations location anywhere other north south east west central saint santa fort port lake mount
beach city park point springs grand long national region area county province greater metro district""".split())


def near(ours, theirs):
    """Whether the place in the address of our job on Workday may be the one in the address of a page: a town that the other does not name is another town; "2-Locations" or "Remote" names none."""
    m = re.search(r"/job/([^/]+)/[^/]+_[^/_]+/?$", urllib.parse.unquote(str(ours or "")).split("?")[0]); words = lambda s: set(re.findall(r"[^\W\d_]{4,}", s.lower()))
    town = words(m[1]) - WIDE if m else set()
    return not town or bool(town & words(urllib.parse.unquote(theirs).split("?")[0].rsplit("/", 1)[-1]))


def dated(urls, known, jobs, slugs, rules, stop, today, get=get):
    """(the numbers of our jobs whose posting is on the list, known as it is now, pages read) for a careers site on Eightfold. Its addresses hold the title and the place in the
    words Workday's address has them, and no number: /careers/job/893398072067-chip-designer-israel-yokneam. Its page holds the day of the posting. A page is one of our jobs when it names the
    number itself ("Req. ID: JR120451", Micron), when title, place and day are the same, or title and day where no other job of ours and no other page has both and the places do not differ.
    24 Dec 2026, at Applied Materials, whose other careers site gives the numbers: by title and place alone 61 of 1,007 were jobs that had closed and were posted anew; with
    the day 356 of 364 were right and none of 273 closed ones came up.
    These sites only confirm that a job is open. They close nothing and nothing new is taken from them: a second reader closed open jobs in eleven ways through each rule that tried (a page
    in another form, a new address, a refusal, a twin), and without the number a new posting would stand here twice once Workday answers again. What is not found is left as it is.
    known: {address: [the number the page names, or "", day read, 1 a posting, 2 none there, the day of the posting, its title]}. Which job a page is, is never kept: it is worked out anew
    each time from the jobs of the day, so a twin that comes later, or a page that now shows another posting, is not taken for the old one."""
    flat = lambda s: re.sub(r"[\W_]+", "", html.unescape(urllib.parse.unquote(str(s or "")))).lower()
    day = lambda n: (datetime.date.fromisoformat(today) - datetime.timedelta(days=n)).isoformat()
    page = lambda u: m[1] if (m := re.search(r"/careers/job/(\d+)", u)) else ""
    key = {u: flat(m[1]) for u in urls if (m := re.search(r"/careers/job/\d+-([^/?]+)", u))}
    pool = [(j, number(j["id"], slugs), *words_of(j.get("url"))) for j in jobs if j.get("active") or str(j.get("closed") or "") >= day(45)]
    pool = [x for x in pool if x[1] and x[2]]
    wait = {x[2] for x in pool if x[0].get("active")}; sure = {x[2] + x[3] for x in pool if x[0].get("active") and str(x[0].get("last_seen") or "") < today}; sizes = sorted({len(x) for x in wait})
    # a page is believed for three weeks (an address may come to hold another posting), an empty one for three days; the ones to read again go first
    now = {u: known[u] for u in key if u in known and known[u][1] > day(21 if known[u][2] == 1 else 3)}; asked = dead = 0
    todo = [u for u in key if u not in now and any(key[u][:n] in wait for n in sizes)]; todo.sort(key=lambda u: (u not in known, key[u] not in sure, random.random()))
    for u in todo:
        if time.monotonic() > stop or asked >= READS or dead >= 15 and dead > asked * .7: break
        if not allowed(rules, u): continue
        code, at, text = get(u, 30, 8_000_000)
        if code in (0, 401, 403, 429) or code >= 500: break                       # refused, out of order, or the day's share is used up: left alone until the next run
        asked += 1; all_ = []
        for raw in re.findall(r"(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>", text) if code == 200 and page(at or u) == page(u) else ():
            try: x = json.loads(raw, strict=False)
            except ValueError: continue
            if isinstance(x, dict) and x.get("@type") == "JobPosting" and x.get("title"): all_.append(x)
        if not all_: dead += 1; now[u] = ["", today, 2, "", ""]; continue
        d = next((x for x in all_ if str(x.get("inLanguage") or "").lower().startswith("en")), all_[0])           # the same posting stands there once for each language
        named = re.match(r"\W*Req(?:uisition)?\.?\s*(?:ID|Number|No\.?)\W{1,4}((?:JR|REQ|RQ|R)?[-_ ]?\d{5,})(?:-\d{1,2})?\b", str(d.get("description") or ""))
        now[u] = [norm(named[1]) if named else "", today, 1, str(d.get("datePosted") or "")[:10], flat(d["title"])]
    names = {v[0] for v in now.values() if v[0]}; free = [u for u, v in now.items() if v[2] == 1 and not v[0] and v[3]]; used = set()
    for exact in (True, False):
        pages, ours = collections.defaultdict(list), collections.defaultdict(list)
        for u in free:
            if u not in used: pages[(key[u] if exact else now[u][4], now[u][3])].append(u)
        for j, n, title, place in pool:
            if n not in names: ours[(title + place if exact else title, str(j.get("posted") or "")[:10])].append((n, j))
        for k, us in pages.items():
            mine = dict(ours[k])
            # alike in all three: open while there are as many pages as jobs; with fewer it cannot be told which has closed
            if exact and mine and len(us) >= len(mine): names |= set(mine); used |= set(us)
            elif not exact and len(us) == len(mine) == 1 and near(next(iter(mine.values())).get("url"), us[0]): names |= set(mine)
    return names & {x[1] for x in pool}, now, asked


def add(db, recs, used, today, at):
    """New records into the database, as collect.main() adds those of a board: a posting that was closed opens again under its old address."""
    from collect import RULES, change_day, note_changes, slugify
    new = again = 0
    for j in recs:
        j.pop("_crypto", None)
        old = db.get(j["id"])
        if not j.get("title") or not j.get("url") or old and old.get("active"): continue
        if old:
            j.update(slug=old["slug"], first_seen=old["first_seen"]); again += 1
            if old.get("first_seen_at"): j["first_seen_at"] = old["first_seen_at"]
            if ch := change_day(old, j): j["changed"] = ch
            note_changes(old, j)
        else:
            base = f"{slugify(j['title'])}-{slugify(j['company'])}"; slug, i = base, 2
            while slug in used: slug, i = f"{base}-{i}", i + 1
            used.add(slug); new += 1
            j.update(slug=slug, first_seen=today, first_seen_at=at, rv=RULES[:4])
        j.update(last_seen=today, checked_at=at, active=True, own=[today, ""]); j.pop("closed", None); j.pop("miss", None); j.pop("own_shut", None)
        db[j["id"]] = j
    return new, again


def gather(db, today, sites=None, workers=120, get=get, minutes=None, new=True):
    """What the employers' own sites say of our jobs: [(company, judge()'s verdict or None, new records, addresses to leave alone)]. Changes nothing.
    sites: own_sites.json, by the name in the sources files."""
    from collect import slugify
    if sites is None:
        try: sites = json.loads((ROOT / "own_sites.json").read_text())
        except (OSError, ValueError): return []
    try: skip = json.loads(SKIP.read_text())
    except (OSError, ValueError): skip = {}
    old = (datetime.date.fromisoformat(today) - datetime.timedelta(days=60)).isoformat(); skip = {u: d for u, d in skip.items() if d >= old}
    try: known = json.loads(PAGES_OF.read_text())
    except (OSError, ValueError): known = {}
    sites = {c: s for c, s in sites.items() if not s.get("off")}
    jobs = collections.defaultdict(list)
    for j in list(db.values()):
        if j.get("company") in sites and str(j.get("id") or "").startswith("workday-"): jobs[j["company"]].append(j)
    minutes = MINUTES if minutes is None else minutes
    stop, half, gates = time.monotonic() + minutes * 60, time.monotonic() + minutes * 30, {g: Gate(get, gap, DATED if g == "eightfold" else 0) for g, gap in GUARDS.items()}
    was = {j["id"]: str(j.get("last_seen") or "") for x in jobs.values() for j in x}            # the records go on changing while we read
    def done(c, r, recs, left):
        r["gone"] = [{"id": j["id"], "last_seen": was[j["id"]]} for j in r["gone"]]; return c, r, recs, left
    def one(c):
        try:
            site, rules, slugs = sites[c], {}, [slugify(c)]
            ask = gates.get(site.get("guard")) or (Gate(get, ALONE) if site.get("jobs") or site.get("read") or site.get("dated") else get)
            urls = addresses(site["maps"], ask, rules=rules, seconds=SECONDS if ask is get else 1200)      # at a gate most of the time is waiting for a turn
            if not urls: return c, None, [], []
            if site.get("dated"):
                names, now, n = dated(urls, known.get(c) or {}, jobs[c], slugs, rules, stop, today, ask)
                r = judge(jobs[c], slugs, (), today, names=names); r["pages"] = now; r["why"] += f"; {n:,} pages read, {sum(v[2] == 1 for v in now.values()):,} known of {len(urls):,}"
                r["gone"] = r["ask"] = []
                return done(c, r, [], [])
            if site.get("jobs"):
                names, share, recs, now, blind = learn(c, site["jobs"], urls, known.get(c) or {}, jobs[c], slugs, rules, stop, today, ask, any(j.get("crypto") for j in jobs[c]), new)
                r = judge(jobs[c], slugs, (), today, names=names); r["pages"] = now; r["why"] += f"; {round(100 * share)}% of the pages read"
                r["gone"] = [j for j in r["gone"] if slugify(str(j.get("title") or "")) not in blind] if share >= READ_OF else []
                return done(c, r, [] if r["why"].startswith("not believed") else recs, [])
            r = judge(jobs[c], slugs, urls, today); recs = left = ()
            if page := site.get("page"):
                r["gone"], more = look(page, r["ask"], r["open"], slugs, rules, half, ask)      # the second half of the time is for the new postings
                r["sure"] = True; r["why"] += f"; {len(r['gone']) + len(more)} asked for by themselves, {len(more)} of them open"; r["open"] = r["open"] + more
            if new and site.get("read") and not r["why"].startswith("not believed"):
                gone = {j["id"] for j in r["gone"]}
                recs, left = read_new(c, urls, [{**j, "active": False, "closed": today} if j["id"] in gone else j for j in jobs[c]], slugs, rules, stop, skip, today, ask, any(j.get("crypto") for j in jobs[c]), re.compile(site["one"]) if site.get("one") else PAGE)
            return done(c, r, recs, left)
        except Exception as ex:                          # one site never stops the others
            return c, {"open": [], "gone": [], "why": f"{type(ex).__name__}: {ex}"}, [], []
    order = list(jobs); random.shuffle(order)            # a thread for each site: nearly all of them stand waiting for their turn at a gate
    with concurrent.futures.ThreadPoolExecutor(min(workers, len(order) or 1)) as ex: got = list(ex.map(one, order))
    for g, gate in gates.items():
        if gate.asked: print(f"employers' own sites on {g.capitalize()}: {gate.asked:,} requests" + (", then refused" if gate.shut else ""))
    return got


def apply(db, got, today, at, read=(), used=None, log=print):
    """Writes what gather() found: marks the jobs the employers' own sites show as open today, closes those that are gone, and adds the ones we did not
    have. read: companies this run read to the end on Workday, which need no check; used: the job addresses taken (None: nothing is added). The records
    are looked up again: the run may have changed them since. Returns (confirmed, closed, added)."""
    n = shut = silent = new = again = 0; skip, pages = {}, {}
    for c, r, recs, left in got:
        if r is None: silent += 1; continue
        if r.get("pages"): pages[c] = r["pages"]
        if c in read: continue
        for j in (db.get(j["id"]) for j in r["open"]):
            if not j or not j.get("active"): continue
            if today > str(j.get("last_seen") or ""): n += 1; j["own"] = [today, boarded(j)]
            j.pop("miss", None)
            j["last_seen"], j["checked_at"] = max(today, str(j.get("last_seen") or "")), max(at, str(j.get("checked_at") or ""))
        k = wait = healed = 0
        for j, was in ((db.get(j["id"]), j) for j in r["gone"]):
            if not j or not j.get("active") or str(j.get("last_seen") or "") > str(was.get("last_seen") or ""): continue
            if r.get("sure") or str(j.get("last_seen") or "") < str(j.get("miss") or "") < today: j.update(active=False, closed=today, **({} if r.get("sure") else {"own_shut": today})); j.pop("miss", None); k += 1
            elif not str(j.get("last_seen") or "") < str(j.get("miss") or ""): j["miss"] = today; wait += 1
        for j in (db.get(j["id"]) for j in r.get("back", ())):
            if j and not j.get("active") and j.pop("own_shut", None): j.update(active=True, last_seen=today, checked_at=at, own=[today, boarded(j)]); j.pop("closed", None); healed += 1
        a, b = add(db, recs, used, today, at) if recs and used is not None else (0, 0)
        shut += k; new += a; again += b; skip.update({u: today for u in left})
        log(f"own site, {c}: {r['why']}" + (f", {k} closed" if k else "") + (f", {wait} left out for the first day" if wait else "") + (f", {healed} on the list again" if healed else "") + (f", {a} new and {b} open again" if a or b else ""))
    if skip:
        try: skip = {**json.loads(SKIP.read_text()), **skip}
        except (OSError, ValueError): pass
        old = (datetime.date.fromisoformat(today) - datetime.timedelta(days=60)).isoformat()
        SKIP.parent.mkdir(exist_ok=True); SKIP.write_text(json.dumps({u: d for u, d in skip.items() if d >= old}))
    if pages:
        try: pages = {**json.loads(PAGES_OF.read_text()), **pages}
        except (OSError, ValueError): pass
        PAGES_OF.parent.mkdir(exist_ok=True); PAGES_OF.write_text(json.dumps(pages))
    log(f"employers' own sites: {len(got)} asked, {silent} gave no whole list; {n:,} jobs confirmed open today, {shut:,} closed, {new:,} new, {again:,} open again")
    return n, shut, new + again


def test():
    S = ["republic-services", "republic"]
    assert number("workday-republic-services-R-188625", S) == "R188625" and number("workday-republic-JR100023-1", S) == "JR100023"
    assert number("workday-republic-2026-0037149", S) == "20260037149" and number("workday-republic-1101", S) == "" and number("greenhouse-republic-12345678", S) == ""
    W = {"R188625", "20260036792", "R184117", "R1323987", "REQ178480", "2635843", "R0151692", "99991", "88625"}
    f = lambda u: found(u, W)
    assert f("https://jobs.republicservices.com/us/en/job/ROURSAUSR188625EXTERNALENUS/Driver-CDL-B") == {"R188625"}
    assert f("https://careers.usbank.com/global/en/job/UBNAGLOBAL20260036792EXTERNALENGLOBAL/Wealth-Management-Advisor") == {"20260036792"}
    assert f("https://jobs.parsons.com/jobs/acquisition-specialist-secret-required-aberdeen-r-184117-jobs--project-prog") == {"R184117"}
    assert f("https://jobs.tjx.com/ca/fr/job/REQ178480/Early-Morning") == {"REQ178480"} and f("https://careers.labcorp.com/de/x/job/2635843") == {"2635843"}
    assert f("https://careers.hitachi.com/bg/%D0%BC/job/R0151692") == {"R0151692"} and not f("https://x.com/location/a-jobs/47428/6252001-499991-4221552/4")
    assert not f("https://www.x.com/news/r-184117") and not f("https://x.com/job/ABCUSR1886259EXTERNALENUS/t")
    idx, one = '<sitemapindex><sitemap><loc>https://a.com/s1.xml</loc></sitemap></sitemapindex>', "<urlset>" + "".join(f"<url><loc>https://a.com/job/R{n}/t</loc></url>" for n in range(10000, 10100)) + "</urlset>"
    pages = {"https://a.com/robots.txt": (200, "User-agent: *\nDisallow: /apply\nSitemap: https://a.com/s.xml"), "https://a.com/s.xml": (200, idx), "https://a.com/s1.xml": (200, one)}
    def get_(u, *a): return (*pages.get(u, (404, ""))[:1], u, pages.get(u, (404, ""))[1])
    U = addresses(["https://a.com/s.xml"], get_); assert len(U) == 100
    assert addresses(["https://a.com/apply/s.xml"], get_) is None and addresses(["https://a.com/s.xml", "https://a.com/s2.xml"], get_) is None      # closed by robots.txt; a part missing
    J = lambda n, **k: {"id": f"workday-acme-R{n}", "company": "Acme", "active": True, "last_seen": "2026-12-01", **k}
    db = {j["id"]: j for j in [J(n) for n in range(10000, 10040)] + [J(n, last_seen="2026-12-22") for n in range(10040, 10070)] + [J(n) for n in range(20000, 20010)]
          + [J(20010, last_seen="2026-12-20")] + [J(n, active=False, closed="2026-12-10") for n in range(30000, 30040)]}
    log = []; next_ = "2026-12-24"; confirm = lambda d, today, at, sites, get, log, used=None: apply(d, gather(d, today, sites, get=get, new=used is not None), today, at, used=used, log=log)
    run = lambda d, day="2026-12-23": confirm(d, day, day + "T10:00:00Z", sites={"Acme": {"maps": ["https://a.com/s.xml"]}}, get=get_, log=log.append)
    g = Gate(lambda u, *a: (403, u, "")); g.gap = 0; assert [g("x")[0] for _ in range(5)] == [403, 403, 403, 0, 0] and g.asked == 3
    assert apply(d_ := {"workday-acme-R1": {"id": "workday-acme-R1", "active": True, "last_seen": "2026-12-23"}}, [("Acme", {"open": [], "gone": [{"id": "workday-acme-R1", "last_seen": "2026-12-01"}], "why": ""}, [], [])], "2026-12-23", "", log=log.append) == (0, 0, 0)      # confirmed since it was asked
    import copy
    d = copy.deepcopy(db); assert run(d) == (70, 0, 0) and run(d) == (0, 0, 0) and all(j["active"] for j in d.values() if "R2" in j["id"]), log      # off the list for the first day
    assert "10 left out for the first day" in log[2] and d["workday-acme-R10041"]["own"] == ["2026-12-23", "2026-12-22"] and boarded(d["workday-acme-R10041"]) == "2026-12-22" and run(d, next_) == (70, 10, 0), log
    assert "miss" not in d["workday-acme-R20000"] and d["workday-acme-R20000"]["closed"] == next_
    # a list with a part missing never becomes its own proof: 20 of 60 jobs on it, day after day
    d = {j["id"]: j for j in [J(n) for n in range(10000, 10020)] + [J(n) for n in range(20000, 20040)]}; full = pages["https://a.com/s1.xml"]
    pages["https://a.com/s1.xml"] = (200, "<urlset>" + "".join(f"<url><loc>https://a.com/job/R{n}/t</loc></url>" for n in range(10000, 10020)) + "</urlset>")
    assert [run(d, f"2026-12-{n}") for n in (23, 24, 25, 26)] == [(20, 0, 0)] * 4, log[-8:]; pages["https://a.com/s1.xml"] = full
    d = copy.deepcopy(db); run(d)
    d["workday-acme-R20000"].update(last_seen="2026-12-24"); run(d, "2026-12-25"); assert d["workday-acme-R20000"]["active"] and not d["workday-acme-R20001"]["active"]      # Workday named it meanwhile
    d = copy.deepcopy(db); run(d); run(d, next_)
    assert d["workday-acme-R10000"]["last_seen"] == next_ and not d["workday-acme-R20000"]["active"] and d["workday-acme-R20010"]["active"]     # confirmed 3 days ago: not yet
    d = copy.deepcopy(db); [d[f"workday-acme-R{n}"].update(id=f"workday-acme-R{n - 19930}") for n in range(30000, 30014)]      # it still names fourteen of forty that closed
    assert run(d) == (0, 0, 0) and "not believed" in log[-2]
    d = copy.deepcopy(db); [d.update({f"workday-acme-R{n}": J(n, last_seen="2026-12-22")}) for n in range(40000, 40010)]             # ten confirmed yesterday are not on it: not whole
    assert run(d) == (70, 0, 0)
    # Workday told us nothing for three weeks: the unnamed ones have closed when every place is named, and none when the site leaves a country out
    P = lambda n: "Canada" if n % 5 == 0 else "Austin, TX"
    quiet = lambda miss: {j["id"]: j for j in [J(n, location=P(n)) for n in range(10000, 10060)] + [J(n, location="Toronto, Canada" if miss else P(n)) for n in range(20000, 20020)]}
    d = quiet(False); assert run(d) == (60, 0, 0) and run(d, next_) == (60, 20, 0)
    d = quiet(True); [j.update(location="Austin, TX") for i, j in d.items() if "R10" in i]; assert run(d) == run(d, next_) == (60, 0, 0) and "20 in places the site leaves out" in log[-2]
    # a site that answers for one posting: only that answer closes a job
    one_ = "https://a.com/job/{n}/"; site = lambda d: confirm(d, "2026-12-23", "2026-12-23T10:00:00Z", sites={"Acme": {"maps": ["https://a.com/s.xml"], "page": one_}}, get=get_, log=log.append)
    assert site(quiet(False)) == (0 + 60, 0, 0)                     # the two asked first do not answer (404): nothing closes
    pages.update({f"https://a.com/job/R{n}/": (200, f"<h1>Driver</h1> Job ID: R-{n}") for n in list(range(10000, 10060)) + [20001, 20002]}); pages["https://a.com/job/R20003/"] = (503, "")
    pages["https://a.com/job/R20004/"], pages["https://a.com/job/R20005/"] = (200, "<h1>Search jobs</h1>"), (200, "<p>R20005: this position is no longer available</p>")      # an answer that says nothing of the job
    assert site(quiet(False)) == (62, 15, 0) and "17 asked for by themselves, 2 of them open" in log[-2], log[-2:]
    pages["https://a.com/s1.xml"] = (503, ""); d = copy.deepcopy(db); assert run(d) == (0, 0, 0) and "1 gave no whole list" in log[-1]
    # the postings we do not have, read on the employer's own page
    en = "We are looking for a driver to join our team in Austin. You will drive the truck and help the customers with the delivery of the goods. "
    def ddo(n, text=en, **k): return "<html>phApp.ddo = " + json.dumps({"jobDetail": {"data": {"job": {"title": "Truck Driver", "description": f"<p>{text * 3}</p>", "postedDate": "2026-12-20T00:00:00.000+0000",
        "location": "Austin, Texas, United States", "type": "Full time", "applyUrl": f"https://acme.wd1.myworkdayjobs.com/Ext/job/Austin/Truck-Driver_R-{n}/apply", **k}}}}) + ";</html>"
    assert posting(ddo(5))["url"] == "https://acme.wd1.myworkdayjobs.com/Ext/job/Austin/Truck-Driver_R-5" and posting(ddo(5))["id"] == "R-5" and not posting("<html>") and not posting(ddo(5, applyUrl="https://acme.com/apply"))
    base = "https://a.com/us/en/job/"
    U = [f"{base}ACMEUSR{n}EXTERNALENUS/Truck-Driver" for n in (50001, 50002, 50003, 50004)] + ["https://a.com/ca/fr/job/ACMEUSR50001EXTERNALFRCA/Chauffeur", "https://a.com/us/en/about/job/"]
    assert unknown(U, {"R50003"}) == [U[3], U[1], U[0]] and unknown(U[4:5] + U[:1], set()) == U[:1] and unknown(U, set(), {U[3]: 1})[0] == U[2]
    far = f"{base}ACMEUSR50005EXTERNALENUS/Truck-Driver"; pages[far] = (200, ddo(50005, applyUrl="https://acme.wd1.myworkdayjobs.com/en-US/Faculty/job/Austin/Truck-Driver_R-50005"))      # on another Workday site of theirs
    assert board("https://acme.wd1.myworkdayjobs.com/en-US/Ext/job/A/B_R-1") == board("https://acme.wd1.myworkdayjobs.com/Ext/job/C/D_R-2") == board("https://acme.wd115.myworkdayjobs.com/Ext/job/C/D_R-2") != board("https://acme.wd1.myworkdayjobs.com/Faculty/job/C/D_R-2") and board("") == ""
    pages.update({"https://a.com/s1.xml": (200, "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in U[:4] + [far]) + "</urlset>"), U[0]: (200, ddo(50001)), U[1]: (200, ddo(50002)), U[3]: (200, ddo(50004, "Wir suchen einen Fahrer und die Kunden mit der Ware. "))})
    d = {j["id"]: j for j in [{**J(50003), "url": "https://acme.wd1.myworkdayjobs.com/Ext/job/Austin/Truck-Driver_R-50003"}, {"id": "workday-acme-R-50002", "company": "Acme", "active": False, "closed": "2026-12-01", "slug": "truck-driver-acme", "first_seen": "2026-11-20", "last_seen": "2026-11-30"}]}
    global SKIP, PAGES_OF, READS; keep, SKIP = SKIP, Path(os.environ.get("TMPDIR") or "/tmp") / f"own_sites_test_{os.getpid()}.json"; used = {"truck-driver-acme"}
    try:
        got = confirm(d, "2026-12-23", "2026-12-23T10:00:00Z", sites={"Acme": {"maps": ["https://a.com/s.xml"], "read": True}}, used=used, get=get_, log=log.append)
        assert got == (1, 0, 2) and json.loads(SKIP.read_text()) == {U[3]: "2026-12-23", far: "2026-12-23"}, (got, log[-2:])
    finally: SKIP.unlink(missing_ok=True); SKIP = keep
    a, b = d["workday-acme-R-50001"], d["workday-acme-R-50002"]
    assert a["active"] and a["slug"] == "truck-driver-acme-2" and a["posted"] == "2026-12-20" and "Austin" in a["location"] and a["url"].endswith("_R-50001") and "_crypto" not in a and a["crypto"] is False
    assert b["active"] and b["slug"] == "truck-driver-acme" and b["first_seen"] == "2026-11-20" and "closed" not in b
    # a site whose addresses say nothing: each page is read once and the number it names is kept
    def ld(n, text=en, **k): return ('<a href="https://acme.wd115.myworkdayjobs.com/Ext/job/Austin-TX/Truck-Driver_R-%d-1/apply?a=1">Apply</a><script type="application/ld+json">' % n) + json.dumps({"@type": "JobPosting", "title": "Truck Driver",
        "description": html.escape(f"<p>{text * 3}</p>"), "datePosted": "2026-12-20", "employmentType": "FULL_TIME", "jobLocation": {"@type": "Place", "address": {"addressLocality": "Austin", "addressRegion": "Texas", "addressCountry": {"name": "US"}}}, **k}) + "</script>"
    q = posting_ld(ld(60001)); assert q["id"] == "R-60001-1" and q["url"].endswith("wd115.myworkdayjobs.com/Ext/job/Austin-TX/Truck-Driver_R-60001-1") and q["place"] == "Austin, Texas, United States" and q["desc"].startswith("<p>") and q["type"] == "Full time", q
    away = lambda c, r="", city="", **k: posting_ld(ld(1, jobLocation=[{"address": {"addressLocality": city, "addressRegion": r, "addressCountry": c}}], **k))["place"]
    assert (away("IN", "KA", "Bengaluru"), away("CA", "BC", "Vancouver"), away("TN", city="Tunis"), away("US", "Indiana")) == ("Bengaluru, KA, India", "Vancouver, BC, Canada", "Tunis, Tunisia", "Indiana, United States")
    assert posting_ld(ld(1).replace("Austin-TX", "Remote---India"))["place"] == "Remote, Austin, Texas, United States" and posting_ld(ld(1).replace("Austin-TX", "Remote-Hybrid"))["place"] == "Austin, Texas, United States"
    two = ld(60002) + ld(60001).split("<script")[0]; assert posting_ld(two) == {} and posting_ld(two, "https://b.com/jobs/driver-r-60002/")["id"] == "R-60002-1" and posting_ld(two.replace('{"@type": "JobPosting"', '{"@type": "JobPosting", "identifier": {"@type": "PropertyValue", "value": "R-60002"}'))["id"] == "R-60002-1"
    assert unknown(["https://c.com/en/jobs/driver-r-60002/", "https://c.com/fr/jobs/chauffeur-r-60002/", "https://c.com/en/jobs/r"], set(), one=re.compile(r"/en/jobs/.*-(r-\d+)/?$")) == ["https://c.com/en/jobs/driver-r-60002/"]
    assert not posting_ld("<html>") and posting_ld(ld(60001, title=""))["id"] == "R-60001-1" and "title" not in posting_ld(ld(60001, title="")) and posting_ld(ld(1, datePosted="20.12.2026"))["posted"] == ""
    at = lambda i: f"https://b.com/job/austin/truck-driver/77/{i}"; J2 = lambda n, ls="2026-12-01": {**J(n, ls=ls), "id": f"workday-acme-R-{n}", "url": f"https://acme.wd1.myworkdayjobs.com/Ext/job/Austin/Truck-Driver_R-{n}", "title": "Truck Driver", "location": "Austin, Texas"}
    pages.update({"https://b.com/s.xml": (200, "<urlset>" + "".join(f"<url><loc>{at(i)}</loc></url>" for i in range(100, 130)) + "<url><loc>https://b.com/about</loc></url></urlset>"), **{at(i): (200, ld(60000 + i)) for i in range(100, 129)}})      # the thirtieth page is gone
    d = {j["id"]: j for j in [J2(60000 + i) for i in range(100, 125)] + [J2(70000 + i) for i in range(5)]}; keep, PAGES_OF = PAGES_OF, SKIP.with_name(f"own_sites_test_{os.getpid()}.json"); most, READS = READS, 20
    PAGES_OF = Path(os.environ.get("TMPDIR") or "/tmp") / PAGES_OF.name; far_ = {"Acme": {"maps": ["https://b.com/s.xml"], "jobs": r"/job/[^/]+/[^/]+/\d+/\d+$"}}; asked = []
    def once(u, *a): asked.append(u); return get_(u, *a)
    try:
        global ALONE; slow, ALONE = ALONE, 0
        go = lambda day="2026-12-23": confirm(d, day, day + "T10:00:00Z", sites=far_, used=used, get=once, log=log.append)
        a = go(); assert a[1] == 0 and a[0] + a[2] in (19, 20) and sum("/job/" in u for u in asked) == 20 and "67% of the pages read" in log[-2], (a, log[-2:])      # nothing closes while pages are unread
        b = go(); assert sum(d[f"workday-acme-R-{60000 + i}"]["last_seen"] == "2026-12-23" for i in range(100, 125)) == 25 and b[1] == 0 and a[2] + b[2] == 4 and sum("/job/" in u for u in asked) == 30, (a, b, log[-2:])
        c = go(next_); assert c == (29, 5, 0) and not d["workday-acme-R-70001"]["active"] and sum("/job/" in u for u in asked) == 30, (c, log[-2:])      # and no page is read twice
        # what is on the list and not open with us is read again: a run that was not saved, a job closed by mistake; one that closed yesterday is left alone
        d["workday-acme-R-60101"].update(active=False, closed="2026-12-23"); old_ = d.pop("workday-acme-R-60102"); d["workday-acme-R-60102-1"] = {**old_, "id": "workday-acme-R-60102-1", "active": False, "closed": "2026-12-10", "slug": "old-name", "first_seen": "2026-11-20"}; del d["workday-acme-R-60127-1"]
        c = go(next_); assert c == (0, 0, 2) and not d["workday-acme-R-60101"]["active"] and d["workday-acme-R-60102-1"]["active"] and d["workday-acme-R-60102-1"]["slug"] == "old-name" and d["workday-acme-R-60127-1"]["active"], (c, log[-2:])
        # more new ones than there is room for: the rest come with the next run
        global PAGES; most_, PAGES = PAGES, 2
        for i in range(120, 125): del d[f"workday-acme-R-{60000 + i}"]
        got = [go(next_)[2] for _ in range(4)]; PAGES = most_; assert got == [2, 2, 1, 0], got
    finally: PAGES_OF.unlink(missing_ok=True); PAGES_OF, READS, ALONE = keep, most, slow
    test_reader()
    test_dated()
    print("own_sites: ok")


def test_reader():
    """The twelve ways to be wrong a second reader found on 23 Dec 2026, before the first run: each one here."""
    global ALONE, PAGES_OF, SKIP; keep = ALONE, PAGES_OF, SKIP; ALONE = 0; tmp = Path(os.environ.get("TMPDIR") or "/tmp"); PAGES_OF, SKIP = tmp / f"own_a_{os.getpid()}.json", tmp / f"own_b_{os.getpid()}.json"
    web, asked = {}, []
    def get_(u, *a): asked.append(u); x = web.get(u, (404, "")); return x[0], u, x[1]
    amap = lambda urls, end="</urlset>": (200, "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + end)
    J = lambda n, seen="2026-12-01", **k: {"id": f"workday-acme-{n}", "company": "Acme", "active": True, "last_seen": seen, "title": "Driver", "slug": f"s-{n}", "first_seen": "2026-11-01", "url": f"https://acme.wd1.myworkdayjobs.com/Ext/job/TX/Driver_{n}", **k}
    def day(d, when, site, used=None, between=None):
        got = gather(d, when, {"Acme": {"maps": ["https://a.com/s.xml"], **site}}, get=get_, new=used is not None)
        if between: between()
        log = []; return apply(d, got, when, when + "T10:00:00Z", used=used, log=log.append), log
    D = lambda *jobs: {j["id"]: j for j in jobs}; en = "We are looking for a driver to join our team. You will drive the truck and help the customers with the goods. "
    def ld(n, **k): return f'<a href="https://acme.wd1.myworkdayjobs.com/Ext/job/TX/Driver_{n}">Apply</a><script type="application/ld+json">' + json.dumps({"@type": "JobPosting", "title": "Driver", "description": f"<p>{en * 3}</p>", "datePosted": "2026-12-20",
        "jobLocation": {"address": {"addressLocality": "Atlanta", "addressRegion": "GA"}}, **k}) + "</script>"
    try:
        # 1. a country the list leaves out, of seven jobs only
        web["https://a.com/s.xml"] = amap(f"https://a.com/job/R{n}/t" for n in range(10000, 10008))
        d = D(*[J(f"R{n}", location="Austin, Texas") for n in range(10000, 10013)], *[J(f"R{n}", location="Toronto, Canada") for n in range(10013, 10020)])
        assert [day(d, f"2026-12-{x}", {})[0] for x in (23, 24, 25)] == [(8, 0, 0)] * 3
        # 2. half a list
        web["https://a.com/s.xml"] = amap([f"https://a.com/job/R{n}/t" for n in range(10000, 10008)], ""); assert day(d, "2026-12-26", {})[0] == (0, 0, 0)
        run = subprocess.run
        try:
            subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 18, b"<urlset>\n200 https://a.com/s.xml", b""); assert globals()["get"]("https://a.com/s.xml") == (0, "", "")
        finally: subprocess.run = run
        assert all(WHOLE_MAP.search(x) for x in ("</urlset>\n", "</sitemapindex><!-- made at 10 -->\n", '<urlset xmlns="x"/>', "</ns:urlset>")) and not WHOLE_MAP.search("</urlset> and more")
        # 3. pages that show nothing are not read pages, and keep the jobs of their title open
        far = {"jobs": r"/p/"}; at = lambda n, t="driver": f"https://a.com/p/{t}/{n}"
        web["https://a.com/s.xml"] = amap(at(n) for n in range(100, 200)); web.update({at(n): (200, ld(f"R{10000 + n}")) for n in range(100, 199)}); web[at(199)] = (200, "<html>Loading...</html>")
        d = D(*[J(f"R{10000 + n}") for n in range(100, 200)], J("R10999", title="Welder"))
        assert [day(d, f"2026-12-{x}", far)[0] for x in (23, 24)] == [(99, 0, 0), (99, 1, 0)] and d["workday-acme-R10199"]["active"] and not d["workday-acme-R10999"]["active"]
        web[at(199)] = (404, ""); known = json.loads(PAGES_OF.read_text()); known["Acme"][at(199)] = ["", "2026-12-01", 0]; known["Acme"][at(150)] = ["R90000", "2026-11-01", 0]; PAGES_OF.write_text(json.dumps(known))      # an address that is another job's by now
        asked.clear(); day(d, "2026-12-25", far); assert at(150) in asked and at(151) not in asked and json.loads(PAGES_OF.read_text())["Acme"][at(150)][0] == "R10150"
        PAGES_OF.unlink()
        # 4. a page that stands under the whole number, and a site whose every page says the same
        one = {"page": "https://a.com/job/{n}"}; ok = lambda n: (200, f"<h1>Driver</h1><p>Job {n}</p>")
        web["https://a.com/s.xml"] = amap(f"https://a.com/job/R1000{n}/t" for n in (0, 1)); web.update({f"https://a.com/job/R1000{n}": ok(f"R1000{n}") for n in (0, 1)}); web["https://a.com/job/R10002-1"] = ok("R10002-1")
        d = D(J("R10000"), J("R10001"), J("R10002-1"), J("R10003")); assert day(d, "2026-12-23", one)[0] == (3, 1, 0) and d["workday-acme-R10002-1"]["active"]
        web.update({f"https://a.com/job/R1000{n}": (200, "Welcome") for n in (0, 1)}); d = D(J("R10000"), J("R10001"), J("R10003")); web["https://a.com/job/R10003"] = (410, ""); assert day(d, "2026-12-23", one)[0] == (2, 0, 0)
        d = D(J("R10000"), J("R10000-1"), J("R10003")); web["https://a.com/job/R10000"] = ok("R10000"); assert day(d, "2026-12-23", one)[0] == (2, 0, 0)      # two postings of one number are one example, not two
        # 5. confirmed by Workday between our reading and our writing
        web["https://a.com/job/R10001"] = ok("R10001"); d = D(J("R10000"), J("R10001"), J("R10003")); assert day(d, "2026-12-23", one, between=lambda: d["workday-acme-R10003"].update(last_seen="2026-12-23"))[0] == (2, 0, 0) and d["workday-acme-R10003"]["active"]
        # 6. numbers inside numbers, and a site with "jobs" in its name
        want = {"75201", "JR12345", "R12345", "12345"}; assert not found("https://jobs.example/location/75201", want) and found("https://a.com/job/ABCUSJR12345EXTERNALENUS/abc", want) == {"JR12345"} and found("https://jobs.example/job/75201", want) == {"75201"} and found("https://jobs.example/driver-jr12345", want) == {"JR12345"}
        # 7. an old list opens nothing again
        web["https://a.com/s.xml"] = amap(at(n) for n in range(100, 125)); d = D(*[J(f"R{10000 + n}", active=False, closed="2026-12-10") for n in range(100, 125)]); assert day(d, "2026-12-23", far, used=set())[0] == (0, 0, 0); PAGES_OF.unlink(missing_ok=True)
        web["https://a.com/s.xml"] = amap([at(100)]); web[at(100)] = (200, ld("R10100", validThrough="2026-12-09")); d = D(J("R10500")); assert day(d, "2026-12-23", far, used=set())[0] == (0, 0, 0); PAGES_OF.unlink(missing_ok=True)
        # 8. the text of one job beside the address of another; another employer's Workday
        assert posting_ld(ld("R20000", identifier="R10000")) == {} and posting_ld(ld("R20000", identifier={"value": "88123"}))["title"] == "Driver" and "title" not in posting_ld(ld("R20000") + ld("R20000"))
        web[at(100)] = (200, ld("R10100").replace("acme.wd1", "other.wd1")); d = D(J("R10100")); assert day(d, "2026-12-23", far)[0] == (0, 0, 0); PAGES_OF.unlink(missing_ok=True)
        # 9. place, remote, pay, dates, an address written in another way
        q = posting_ld(ld("R20000", jobLocationType="TELECOMMUTE", baseSalary={"currency": "USD", "value": {"minValue": 100000, "maxValue": 120000, "unitText": "YEAR"}}))
        assert q["place"].startswith("Atlanta, GA") and q["remote"] is True and "100" in q["pay"] and "120" in q["pay"], q
        assert posting_ld(ld("R%2D20000"))["id"] == "R-20000"
        # 10. the list of what was left out ends after 60 days
        U = "https://a.com/us/en/job/ACMEUSR50001EXTERNALENUS/Driver"; web["https://a.com/s.xml"] = amap([U]); web[U] = (200, ld("R50001")); SKIP.write_text(json.dumps({U: "2026-10-01"})); d = D(J("R10000")); assert day(d, "2026-12-23", {"read": True}, used=set())[0] == (0, 0, 1)
        d = D(J("R10000")); SKIP.write_text(json.dumps({U: "2026-12-01"})); assert day(d, "2026-12-23", {"read": True}, used=set())[0] == (0, 0, 0)
        # 11 and 12. robots.txt about every address; the first refusal ends it
        web["https://a.com/s.xml"] = amap(f"https://a.com/job/R1000{n}/t" for n in (0, 1)); web["https://a.com/robots.txt"] = (200, "User-agent: *\nDisallow: /job/R10003"); asked.clear()
        d = D(*[J(f"R1000{n}") for n in range(5)]); assert day(d, "2026-12-23", one)[0] == (2, 2, 0) and "https://a.com/job/R10003" not in asked and d["workday-acme-R10003"]["active"]
        web["https://a.com/robots.txt"] = (200, "User-agent: Mozilla\nDisallow: /s.xml"); assert day(d, "2026-12-24", one)[0] == (0, 0, 0); del web["https://a.com/robots.txt"]
        web.update({f"https://a.com/job/R2000{n}": (429, "") for n in range(9)}); asked.clear(); d = D(J("R10000"), J("R10001"), *[J(f"R2000{n}") for n in range(9)]); assert day(d, "2026-12-23", one)[0] == (2, 0, 0) and sum("/job/R2" in u for u in asked) == 1
        # and a job this check closed comes back when the list names it again; one that closed on Workday does not
        web["https://a.com/s.xml"] = amap(f"https://a.com/job/R{n}/t" for n in range(10000, 10030)); d = D(*[J(f"R{n}") for n in range(10000, 10031)]); assert [day(d, f"2026-12-{x}", {})[0][:2] for x in (23, 24)] == [(30, 0), (30, 1)]
        web["https://a.com/s.xml"] = amap(f"https://a.com/job/R{n}/t" for n in range(10000, 10031)); d["workday-acme-R10029"].update(active=False, closed="2026-12-24"); log = day(d, "2026-12-26", {})[1]
        assert d["workday-acme-R10030"]["active"] and "closed" not in d["workday-acme-R10030"] and not d["workday-acme-R10029"]["active"] and "1 on the list again" in log[0], log
    finally: PAGES_OF.unlink(missing_ok=True); SKIP.unlink(missing_ok=True); ALONE, PAGES_OF, SKIP = keep


def test_dated():
    """Careers sites on Eightfold (dated), and robots.txt as RFC 9309 reads it."""
    r = Robots("User-agent: *\nDisallow: /\nAllow: /$\nAllow: /careers\nDisallow: /careers/private*x\n\nUser-agent: OtherBot\nUser-agent: Third/2.0\nDisallow:\n# end")
    assert [r.open("*", "https://a.com" + p) for p in ("/", "", "/careers/job/1-x?domain=a", "/jobs", "/careers/private/ax", "/careersx")] == [True, True, True, False, False, True] and r.open("third/9", "https://a.com/jobs") and not r.open("Mozilla/5.0 (x)", "https://a.com/jobs")
    assert Robots("").open("*", "https://a.com/x") and not Robots("User-agent: *\nDisallow: /a\nUser-agent: b\nDisallow: /b").open("*", "https://a.com/a") and Robots("User-agent: a\nDisallow: /\n").open("*", "https://a.com/x")
    assert words_of("https://x.wd5.myworkdayjobs.com/en-US/Ext/job/Israel-Yokneam/Chip-Designer--Memory_JR2009084-1") == ("chipdesignermemory", "israelyokneam") and words_of("https://x.com/about") == words_of(None) == ("", "")
    global ALONE, PAGES_OF; keep = ALONE, PAGES_OF, GUARDS["eightfold"]; ALONE = GUARDS["eightfold"] = 0; PAGES_OF = Path(os.environ.get("TMPDIR") or "/tmp") / f"own_d_{os.getpid()}.json"; web, asked = {}, []
    def get_(u, *a): asked.append(u); x = web.get(u, (404, "")); return x[0], u, x[1]
    at = lambda i, title="chip-designer", place="austin-tx": f"https://a.com/careers/job/{i}-{title}-{place}?domain=a.com"
    ld = lambda title="Chip Designer", day="2026-11-05", text="We make chips.": (200, "<html>" + 2 * ('<script type="application/ld+json">' + json.dumps({"@type": "JobPosting", "title": title, "datePosted": day + "T00:00:00", "description": text}) + "</script>"))
    J = lambda n, title="Chip-Designer", place="Austin-TX", day="2026-11-05", **k: {"id": f"workday-acme-JR{n}", "company": "Acme", "active": True, "last_seen": "2026-12-01", "title": title, "posted": day, "location": place, "url": f"https://acme.wd5.myworkdayjobs.com/Ext/job/{place}/{title}_JR{n}", **k}
    def lists(*urls): web["https://a.com/s.xml"] = (200, "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    def day(d, when):
        log = []; got = gather(d, when, {"Acme": {"maps": ["https://a.com/s.xml"], "dated": True, "guard": "eightfold"}}, get=get_, new=False); return apply(d, got, when, when + "T10:00:00Z", log=log.append), log
    web["https://a.com/robots.txt"] = (200, "User-agent: *\nDisallow: /\nAllow: /careers\nAllow: /s.xml")
    try:
        lists(at(1), at(2, place="dallas-tx"), at(3, "chip-designer-ii"), at(4, "cook"), at(5, "tester", "paris-france"), at(6, "welder"), "https://a.com/careers?domain=a.com")
        web.update({at(1): ld(), at(2, place="dallas-tx"): ld(day="2026-12-10"), at(3, "chip-designer-ii"): ld("Chip Designer II", "2026-12-01"), at(5, "tester", "paris-france"): ld("Tester", "2026-10-01"), at(6, "welder"): ld("Welder", "2020-01-01", "Req. ID: JR70006 Welder")})
        d = {j["id"]: j for j in [J(70001), J(70002, place="Dallas-TX"), J(70003, "Chip-Designer-II", "Remote", "2026-12-01"), J(70005, "Tester", "2-Locations", "2026-10-01"), J(70006, "Welder"), J(70007, "Baker"), J(70008, "Tester", "Lyon", "2026-10-02")]}
        a, log = day(d, "2026-12-24"); seen = lambda: sorted(j["id"][-1] for j in d.values() if j["last_seen"] == when); when = "2026-12-24"
        assert a == (4, 0, 0) and seen() == ["1", "3", "5", "6"], (a, seen(), log)                          # posted anew in Dallas on another day: another job; nothing closes for not being found
        assert at(4, "cook") not in asked and len([u for u in asked if "/job/" in u]) == 5
        asked.clear(); when = "2026-12-25"; assert day(d, when)[0] == (4, 0, 0) and not [u for u in asked if "/job/" in u]      # no page is read twice
        # two jobs with one title and one day: neither is taken for the other when the place does not tell
        e_ = {j["id"]: j for j in [J(70001, place="Lyon"), J(70002, place="Rome")]}; PAGES_OF.rename(PAGES_OF.with_suffix(".old")); assert day(e_, when)[0] == (0, 0, 0); PAGES_OF.with_suffix(".old").rename(PAGES_OF)
        # these sites close nothing (24 Dec 2026: a second reader closed open jobs in eleven ways): half a list, stubs for pages, a page gone for days, a new address
        good = dict(web); four = (at(1), at(2, place="dallas-tx"), at(5, "tester", "paris-france"), at(6, "welder")); three = at(3, "chip-designer-ii"); fresh = lambda **k: {j["id"]: j for j in k["of"]}
        lists(*four); assert day(d, "2026-12-26")[0] == (3, 0, 0); web[three] = (404, ""); assert [day(d, x)[0] for x in ("2026-12-27", "2026-12-28")] == [(3, 0, 0)] * 2 and d["workday-acme-JR70003"]["active"] and "miss" not in d["workday-acme-JR70003"]
        web.update({u: (200, "<html>one moment</html>") for u in web if "/job/" in u}); assert [day(d, x)[0][1] for x in ("2026-12-29", "2027-01-20", "2027-01-21")] == [0, 0, 0] and all(j["active"] for j in d.values())
        assert all(j["last_seen"] < "2027-01-20" for j in d.values())                                                    # and what was read weeks ago confirms nothing either
        # a posting renamed under the same number, or one whose page shows another job by now, is not confirmed for ever; what the page names itself is
        PAGES_OF.unlink(); web.clear(); web.update(good); d = fresh(of=[J(70001), J(70005, "Tester", "2-Locations", "2026-10-01"), J(70006, "Welder")]); lists(*four); assert day(d, "2027-02-01")[0] == (3, 0, 0)
        web[at(1, "senior-chip-designer")] = web[at(1)] = ld("Senior Chip Designer"); web[at(5, "tester", "paris-france")] = ld("Tester", "2027-01-10"); lists(at(1, "senior-chip-designer"), *four[2:])
        assert day(d, "2027-02-02")[0] == (2, 0, 0) and day(d, "2027-02-23")[0] == (1, 0, 0) and d["workday-acme-JR70006"]["last_seen"] == "2027-02-23" > d["workday-acme-JR70005"]["last_seen"]
        # two jobs alike in title, place and day: both open while there are two pages; one page left, or a twin that comes later, confirms neither
        PAGES_OF.unlink(); two = fresh(of=[J(70001), J(70002)]); web[at(9)] = web[at(1)] = ld(); lists(at(1), at(9)); assert day(two, "2026-12-26")[0] == (2, 0, 0)
        lists(at(9)); assert [day(two, x)[0] for x in ("2026-12-27", "2026-12-28")] == [(0, 0, 0)] * 2
        PAGES_OF.unlink(); two = fresh(of=[J(70001)]); assert day(two, "2026-12-26")[0] == (1, 0, 0); two["workday-acme-JR70002"] = J(70002); assert day(two, "2026-12-27")[0] == (0, 0, 0)
        # the same title and day in another town is another job, also when it is the only one left
        PAGES_OF.unlink(); one = fresh(of=[J(70001, place="Austin-TX")]); lists(at(2, place="dallas-tx")); web[at(2, place="dallas-tx")] = ld(); assert day(one, "2026-12-26")[0] == (0, 0, 0)
        near_ = lambda a, b: near(f"https://x.wd1.myworkdayjobs.com/Ext/job/{a}/Cook_R-1", f"https://a.com/careers/job/1-cook-{b}?domain=lyon.com")
        assert [near_(*x) for x in (("US-CA-Santa-Clara", "us-ca-santa-clara"), ("2-Locations", "lyon"), ("Remote", "lyon"), ("Boise-ID---Main-Site", "boise-idaho-united-states"), ("Fort-Worth-Texas", "fort-wayne-indiana"),
                                        ("Lyon-France", "paris-france"), ("USA---New-York---Malta", "essex-junction-vermont"), ("Zürich", "z%C3%BCrich-switzerland"))] == [True, True, True, True, False, False, False, True] and near(None, at(1))
        # another job's number in the text is not this page's, a page that leads to another one says nothing of ours, and of two languages the English one is read
        PAGES_OF.unlink(); one = fresh(of=[J(70001), J(70009, "Planner", day="2026-11-01")]); web[at(9, "planner")] = ld("Planner", "2026-11-02", "Works with JR70001, our Chip Designer."); lists(at(9, "planner")); assert day(one, "2026-12-26")[0] == (0, 0, 0)
        web[at(1)] = (200, ld("Chip-Entwickler", "2026-11-05")[1].replace('"title"', '"inLanguage": "de-DE", "title"') + ld()[1].replace('"title"', '"inLanguage": "en-US", "title"')); lists(at(1)); assert day(one, "2026-12-26")[0] == (1, 0, 0)
        # one run asks no more than its share, maps and robots.txt counted; what it did not come to is read by the next ones, the pages known before first
        PAGES_OF.unlink(); global DATED; most, DATED = DATED, 12; many = [at(i, f"cook-{i}") for i in range(100, 130)]; web.update({u: ld(f"Cook {i}") for i, u in enumerate(many, 100)}); lists(*many)
        try:
            d = fresh(of=[J(70000 + i, f"Cook-{i}") for i in range(100, 130)]); got = []
            for x in ("2026-12-26", "2026-12-27", "2026-12-28"): asked.clear(); got.append(day(d, x)[0]); assert len(asked) <= 12, len(asked)
            assert got == [(10, 0, 0), (20, 0, 0), (30, 0, 0)], got
            asked.clear(); day(d, "2027-01-16"); assert all(u in many for u in asked[2:]) and sum(j["last_seen"] == "2027-01-16" for j in d.values()) == 30
        finally: DATED = most
        # a site that answers without a posting on any page teaches nothing
        PAGES_OF.unlink(); web.update({u: (200, "<html>one moment</html>") for u in list(web) if "/job/" in u}); d = fresh(of=[J(70001)]); assert day(d, "2026-12-29")[0] == (0, 0, 0) and d["workday-acme-JR70001"]["active"]
    finally: PAGES_OF.unlink(missing_ok=True); ALONE, PAGES_OF, GUARDS["eightfold"] = keep


if __name__ == "__main__":
    test()
