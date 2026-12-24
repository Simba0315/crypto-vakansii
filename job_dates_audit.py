"""Where the two dates of a job's JobPosting markup and of its job feed row come from: counts for the build log, nothing else (23 Dec 2026).

Why: a product audit (23 Dec 2026) found that the dates the site gives Google are not always the ones Google's job posting
documentation asks for. datePosted there is the day the employer first posted the job; build.job_page writes the posting's
"posted", or the day we first read it (first_seen) when it has none, and "posted" is sometimes the day the posting last changed:
the iCIMS sites that write a stand-in datePosted give the sitemap's lastmod (collect.icims_placeholder, posted_from "lastmod"), and
a Greenhouse posting without first_published gives updated_at, which moves with every edit (collect.fetch_feed; such a record has
no posted_at). validThrough, which the documentation asks to leave out when the end of a job is not known, was 30 days after the
build or after the day a job was last found on its employer's list (build.valid_to, also the feed's expirationdate); since 23 Dec 2026
it is the employer's own last day to apply where the posting names one ("closes", collect.closes_on). Since 24 Dec 2026 the markup carries an end date
only for the last two of these ("sliding" below is the feed's date alone). This counts them, by hiring system, with 5 job pages of each group to open.

Not told apart, because the record does not say: a WordPress board's posting without its own date takes the sitemap's lastmod
(collect.fetch_wpjm), and Workday's "Posted 30+ Days Ago" is counted back from the day it was read (collect.wd_date).

Where the numbers appear: the log of every build (GitHub Actions, workflow update.yml, step "Build site"; or the terminal of a local
python3 build.py), the lines that start with "job dates audit:", printed after the job pages (build.main, stage "Job pages +
archive"). Read-only: nothing on the site changes, and a failure while counting never stops the build.

    python3 job_dates_audit.py        the checks on made-up records (they also run when build.py imports this file)
"""
import heapq, re, zlib
from collections import Counter, defaultdict

POSTED = {"employer": "the employer's own date", "changed": "the day the posting last changed", "first_read": "the day we first read it",
          "none": "no date"}
ENDS = {"sliding": "30 days after this build", "last_found": "30 days after the day it was last found on its employer's list",
        "employer": "the employer's own end date"}
CLOSE_RX = re.compile(r"Applications close on (\d{4}-\d{2}-\d{2})")       # collect.fetch_usajobs writes the announcement's closing day so


def posted_from(j):
    """Where build.job_page's datePosted of j (its "posted", else its first_seen) comes from: a key of POSTED."""
    if j.get("posted"):
        if j.get("posted_from") == "lastmod": return "changed"
        if str(j.get("id") or "").startswith("greenhouse-") and not j.get("posted_at"): return "changed"       # updated_at, not first_published
        return "employer"
    return "first_read" if j.get("first_seen") else "none"


def audit(jobs, valid_to, sliding, base, per=5):
    """The open jobs (not the Telegram posts, which carry neither markup nor a feed row) by where their datePosted and validThrough come
    from, in all and by hiring system (the first part of the id), with the per job pages of each group whose ids hash lowest (the same
    jobs from build to build while they stay open).
    valid_to(j): the validThrough build.job_page writes; sliding: the one of a job found lately (build.VALID_TO); base: build.FULL."""
    r = {"n": 0, "posted": Counter(), "ends": Counter(), "ats": defaultdict(lambda: {"n": 0, "posted": Counter(), "ends": Counter()}),
         "close_named": 0, "close_before": 0}
    keep = defaultdict(list)                     # group -> a heap of (-hash, slug): the per lowest hashes
    for j in jobs:
        if not j.get("active") or j.get("tg"): continue
        ats, end = str(j.get("id") or "").split("-", 1)[0], valid_to(j)
        p, v = posted_from(j), "employer" if j.get("closes") and end == j["closes"] else "sliding" if end == sliding else "last_found"
        r["n"] += 1
        a = r["ats"][ats]
        a["n"] += 1
        for d in (r, a):
            d["posted"][p] += 1; d["ends"][v] += 1
        if ats == "usajobs" and (m := CLOSE_RX.search(j.get("desc") or j.get("excerpt") or "")):
            r["close_named"] += 1
            r["close_before"] += m.group(1) < end
        h = -zlib.crc32(str(j.get("id") or "").encode())
        for g in ("posted:" + p, "ends:" + v):
            k = keep[g]
            if len(k) < per: heapq.heappush(k, (h, j.get("slug") or ""))
            elif h > k[0][0]: heapq.heapreplace(k, (h, j.get("slug") or ""))
    r["samples"] = {g: [f"{base}/job/{sl}/" for _, sl in sorted(x, reverse=True)] for g, x in keep.items()}
    return r


def lines(r):
    """The audit as lines of the build's log, each starting "job dates audit:"."""
    n = r["n"]
    pct = lambda k: f"{k:,} ({100 * k / n:.1f}%)" if n else f"{k:,}"
    out = [f"job dates audit: {n:,} open jobs; their JobPosting markup (on the pages that carry it) and their job feed rows take these dates",
           "job dates audit: datePosted from " + ", ".join(f"{w} {pct(r['posted'][k])}" for k, w in POSTED.items()),
           "job dates audit: end date (sliding: the feed's alone) " + ", ".join(f"{w} {pct(r['ends'][k])}" for k, w in ENDS.items())
           + f"; {r['close_named']:,} USAJOBS postings name their closing day in their text, "
             f"{r['close_before']:,} of them before the validThrough we write"]
    for ats, a in sorted(r["ats"].items(), key=lambda x: (-x[1]["n"], x[0])):
        out.append(f"job dates audit:   {ats or '(no id)'} {a['n']:,}: datePosted employer {a['posted']['employer']:,}, changed {a['posted']['changed']:,}, "
                   f"first read {a['posted']['first_read']:,}, none {a['posted']['none']:,}; validThrough sliding {a['ends']['sliding']:,}, "
                   f"last found {a['ends']['last_found']:,}, employer {a['ends']['employer']:,}")
    for g, urls in sorted(r["samples"].items()):              # the short names of the lines by hiring system
        kind, k = g.split(":", 1)
        out.append(f"job dates audit: pages to open, {'datePosted' if kind == 'posted' else 'validThrough'} {k.replace('_', ' ')}: " + " ".join(urls))
    return out


# made-up records: one of each source of datePosted, one job found lately and two not found for a week, one closed, one Telegram post
_J = [{"id": "lever-a-1", "slug": "a", "active": True, "posted": "2026-12-20", "posted_at": "2026-12-20T09:00:00Z", "first_seen": "2026-12-20"},
      {"id": "icims-b-2", "slug": "b", "active": True, "posted": "2026-12-17", "posted_from": "lastmod", "first_seen": "2026-11-26"},
      {"id": "greenhouse-c-3", "slug": "c", "active": True, "posted": "2026-12-01", "posted_at": "", "first_seen": "2026-11-20"},
      {"id": "greenhouse-c-4", "slug": "d", "active": True, "posted": "2026-12-02", "posted_at": "2026-12-02T10:00:00Z", "first_seen": "2026-12-02"},
      {"id": "workday-e-5", "slug": "e", "active": True, "posted": "", "first_seen": "2026-12-10", "last_seen": "2026-12-10"},
      {"id": "usajobs-f-6", "slug": "f", "active": True, "posted": "2026-12-05", "first_seen": "2026-12-05", "last_seen": "2026-12-10",
       "desc": "<p>Full-time position. Applications close on 2026-12-31. The full announcement is on USAJOBS.</p>"},
      {"id": "lever-g-7", "slug": "g", "active": False, "posted": "2026-10-01", "first_seen": "2026-10-01"},
      {"id": "x-8", "slug": "h", "active": True}, {"id": "tg-9", "slug": "i", "active": True, "tg": "somechannel", "first_seen": "2026-12-20"}]
_ends = lambda j: "2027-01-09" if j.get("last_seen") == "2026-12-10" else "2027-01-22"
_r = audit(_J, _ends, "2027-01-22", "https://example.com")
assert _r["n"] == 7 and _r["posted"] == Counter(employer=3, changed=2, first_read=1, none=1), _r["posted"]
assert _r["ends"] == Counter(sliding=5, last_found=2) and _r["close_named"] == 1 and _r["close_before"] == 1
assert _r["ats"]["greenhouse"]["posted"] == Counter(changed=1, employer=1) and _r["ats"]["workday"]["ends"] == Counter(last_found=1)
assert sorted(_r["samples"]["posted:changed"]) == ["https://example.com/job/b/", "https://example.com/job/c/"]
assert all(len(v) <= 2 for v in audit(_J * 3, _ends, "2027-01-22", "", per=2)["samples"].values())
assert audit(_J, _ends, "2027-01-22", "", per=1)["samples"] == audit(list(reversed(_J)), _ends, "2027-01-22", "", per=1)["samples"]   # not the order read
_l = lines(_r)
assert all(x.startswith("job dates audit:") for x in _l) and "the employer's own end date 0 (0.0%); 1 USAJOBS" in _l[2] and "1 of them before the validThrough" in _l[2], _l
assert "greenhouse 2: datePosted employer 1, changed 1" in "\n".join(_l) and lines(audit([], _ends, "", ""))[1].endswith("no date 0")


if __name__ == "__main__":
    print("job_dates_audit: all checks passed")
