"""What Google knows of our job pages by the day we found the job (23 Dec 2026): a question asked by hand, not a daily record.

Why: the server's log of 9-23 Dec showed Googlebot opening 15 to 84 of every 1,000 jobs found up to 23 Nov 2026 and fewer than one of
every 1,000 found since. Whether Google has never heard of the later addresses ("URL is unknown to Google") or knows them and does not
read them ("Discovered - currently not indexed") are two different troubles, and only URL Inspection can tell them apart.

    python3 gsc_cohorts.py FILE            FILE: lines "2026-11-14<tab>job-slug"; needs GOOGLE_INDEXING_KEY (gsc-cohorts.yml)
    python3 gsc_cohorts.py --test          checks on made-up answers, no network

Read only. URL Inspection allows 2,000 calls a day and 600 a minute for a property; gsc_report.py uses 100 a day. MAX keeps this under
what is left, and WORKERS under the calls a minute.
"""
import collections, concurrent.futures, json, re, sys, time, urllib.error

import gsc_report as G

MAX, WORKERS = 600, 6
LINE = re.compile(r"^(\d{4}-\d\d-\d\d)\t([a-z0-9][a-z0-9-]*)(?:\t.*)?$")


def read(text):
    return [m.groups() for m in map(LINE.match, text.splitlines()) if m][:MAX]


def state(ix):
    """One word for Google's coverage state."""
    s = str(ix.get("coverageState") or "").lower()
    if "unknown to google" in s: return "unknown"
    if "discovered" in s: return "discovered"
    if "crawled" in s and "not indexed" in s: return "crawled"
    if "indexed" in s and "not indexed" not in s: return "indexed"
    return "other" if s else "no answer"


def ask(api, jobs, workers=WORKERS):
    """[(day, slug, state, what Google said, last crawl, the sitemaps it names)] in the order asked. The first refusal stops the rest."""
    stop = []

    def one(j):
        day, slug = j
        if stop: return (day, slug, "not asked", "", "", "")
        try:
            a = api("POST", "/v1/urlInspection/index:inspect",
                    {"inspectionUrl": f"{G.SITE}/job/{slug}/", "siteUrl": G.PROPERTY, "languageCode": "en-US"})
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429): stop.append(G.hint(e.code, getattr(e, "text", "")))
            return (day, slug, "error", str(e.code), "", "")
        except (urllib.error.URLError, OSError) as ex: return (day, slug, "error", type(ex).__name__, "", "")
        ix = (a.get("inspectionResult") or {}).get("indexStatusResult") or {}
        maps = " ".join(x.rsplit("/", 1)[-1] for x in ix.get("sitemap") or [])
        # what Google made of the markup (24 Dec 2026: thousands of open jobs crawled, six in its "Job postings" report), and whose address it kept
        rich = (a.get("inspectionResult") or {}).get("richResultsResult") or {}
        sees = "+".join(x.get("richResultType") or "?" for x in rich.get("detectedItems") or []) or "none"
        own = ix.get("googleCanonical") or ""
        return (day, slug, state(ix), ix.get("coverageState") or "", (ix.get("lastCrawlTime") or "")[:16], maps, f"{rich.get('verdict') or '-'} {sees}",
                "" if not own or own == ix.get("userCanonical") else own)

    with concurrent.futures.ThreadPoolExecutor(workers) as ex: out = list(ex.map(one, jobs))
    return out, (stop[0] if stop else None)


STATES = ["unknown", "discovered", "crawled", "indexed", "other", "no answer", "error", "not asked"]


def table(rows):
    c = collections.defaultdict(collections.Counter)
    for day, _, st, *_ in rows: c[day][st] += 1
    use = [s for s in STATES if any(c[d][s] for d in c)]
    return "\n".join(["\t".join(["found", "asked", *use])] + ["\t".join([d, str(sum(c[d].values())), *(str(c[d][s]) for s in use)]) for d in sorted(c)])


def main(argv):
    if "--test" in argv: return test()
    jobs = read(open(argv[0], encoding="utf-8").read())
    if not jobs: print("no jobs to ask about"); return 1
    try: bearer = G.sign_in()
    except G.Stop as s: print(f"not asked: {s}"); return 1
    t = time.time()
    rows, why = ask(lambda m, p, b=None: G.call(bearer, m, p, b), jobs)
    print(table(rows)); print("\nmarkup, by state:")
    for (st, sees), n in collections.Counter((r[2], r[6]) for r in rows if len(r) > 6).most_common(20): print(f"  {n}\t{st}\t{sees}")
    print("\n--- rows ---")
    for r in rows: print("\t".join(r))
    print(f"--- end: {len(rows)} jobs, {time.time() - t:.0f} s" + (f"; stopped: {why}" if why else ""))
    return 0


def test():
    assert read("2026-11-14\ta-b\t42\nnot a line\n2026-11-15\tc\n2026-11-15\t$(x)\n") == [("2026-11-14", "a-b"), ("2026-11-15", "c")]
    said = {"a": "URL is unknown to Google", "b": "Discovered - currently not indexed", "c": "Crawled - currently not indexed",
            "d": "Submitted and indexed", "e": "Page with redirect", "f": None}

    def api(m, p, b):
        s = b["inspectionUrl"].split("/")[-2]
        assert b["siteUrl"] == G.PROPERTY
        return {"inspectionResult": {"indexStatusResult": {"coverageState": said[s], "lastCrawlTime": "2026-12-01T01:02:03Z" if s == "c" else None,
                                                           "sitemap": ["https://x.test/sitemap-jobs-1.xml"] if s == "b" else None}}}
    rows, why = ask(api, [("2026-11-14", s) for s in "abcdef"])
    assert [r[2] for r in rows] == ["unknown", "discovered", "crawled", "indexed", "other", "no answer"] and why is None
    assert rows[2][4] == "2026-12-01T01:02" and rows[1][5] == "sitemap-jobs-1.xml" and rows[0][6:] == ("- none", "")
    assert table(rows).splitlines()[1].startswith("2026-11-14\t6\t1\t1\t1\t1\t1\t1")

    def refuse(m, p, b):
        e = urllib.error.HTTPError("u", 429, "", {}, None); e.text = json.dumps({"error": {"message": "Quota exceeded"}}); raise e
    rows, why = ask(refuse, [("2026-11-14", "a"), ("2026-11-14", "b")], workers=1)
    assert [r[2] for r in rows] == ["error", "not asked"] and "Quota" in why
    print("gsc_cohorts.py: the checks passed")
    return 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
