"""Hand every sitemap of the site to Search Console, by itself, once a day (21 Dec 2026).

Search Console showed sitemap.xml (the index) as "Success" with 0 pages found for weeks, and none of the files it names under it,
while each of those files submitted by hand was read at once (core 880, pages 40,000, jobs-N 20,000). So the index alone is not
trusted: this script submits the index and every file it names through the Search Console API (sitemaps.submit), and prints what
Google says of each (last read, pages found, errors). A new jobs-N file of a bigger build is submitted the day it appears, so nobody
adds files by hand. It uses the Indexing API's key (GOOGLE_INDEXING_KEY), whose account owns the domain property, with the
read-and-write Search Console scope. It never removes a sitemap.

    python3 sitemap_submit.py            # submit, then print the table
    python3 sitemap_submit.py --list     # only print the table
"""
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

import gsc_report
import indexing

SCOPE = "https://www.googleapis.com/auth/webmasters"
INDEX = indexing.SITE + "/sitemap.xml"


def names_in_index():
    req = urllib.request.Request(INDEX, headers={"User-Agent": indexing.UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode("utf-8", "replace")
    return [INDEX] + re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)


def main(argv):
    gsc_report.SCOPE = SCOPE                     # sign_in signs the scope gsc_report names
    try:
        bearer = gsc_report.sign_in()
    except gsc_report.Stop as e:
        print(f"sitemaps not submitted: {e}"); return 0
    site = urllib.parse.quote(gsc_report.PROPERTY, safe="")
    api = lambda method, path: gsc_report.call(bearer, method, path)
    if "--list" not in argv:
        ok = bad = 0
        for u in names_in_index():
            try:
                api("PUT", f"/webmasters/v3/sites/{site}/sitemaps/{urllib.parse.quote(u, safe='')}"); ok += 1
            except urllib.error.HTTPError as e:
                bad += 1
                print(f"submit {u}: {gsc_report.hint(e.code, getattr(e, 'text', ''))}")
                if e.code in (401, 403): break       # no right to submit: saying it once is enough
        print(f"submitted {ok} sitemaps to {gsc_report.PROPERTY}" + (f", {bad} refused" if bad else ""))
    try:
        rows = api("GET", f"/webmasters/v3/sites/{site}/sitemaps").get("sitemap") or []
    except urllib.error.HTTPError as e:
        print(f"list: {gsc_report.hint(e.code, getattr(e, 'text', ''))}"); return 0
    total = 0
    for r in sorted(rows, key=lambda r: r.get("path", "")):
        found = sum(int(c.get("submitted") or 0) for c in r.get("contents") or [])
        total += 0 if r.get("isSitemapsIndex") else found
        kind = "index" if r.get("isSitemapsIndex") else "file"
        pend = "\tpending" if r.get("isPending") else ""
        print(f"{r.get('path')}\t{kind}\tread {str(r.get('lastDownloaded') or '-')[:10]}"
              f"\tfound {found:,}\terrors {r.get('errors') or 0}\twarnings {r.get('warnings') or 0}{pend}")
    print(f"{len(rows)} sitemaps in Search Console, {total:,} pages found in the files")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
