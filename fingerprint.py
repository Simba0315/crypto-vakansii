"""A public daily fingerprint of the list of open jobs (ROADMAP, section 20, "Проверяемая история", 17 Dec 2026).

Once per UTC day, at the first rebuild of that day, the open jobs are written as one plain text list, a line per job:

    id <TAB> url <TAB> title <TAB> company

Tabs, line breaks and runs of spaces inside a field become one space, the ends are trimmed, the lines are sorted (by Unicode code
point, which is the order of their UTF-8 bytes) and each ends with "\\n". The SHA-256 of that text in UTF-8 is the day's fingerprint.
{date, count, sha256, at} is added to an append-only history: a day that is already there is never computed again or changed.

Where it is kept between runs (.github/workflows/update.yml):
  data/fingerprints.json   the history; on the data branch next to reports.json, saved by the same steps that save that file
  data/fp/                 the Actions cache (like data/lastmod.json): the history as the last rebuild left it, and today's list
                           gzipped, so every later rebuild of the day publishes the very file whose fingerprint was logged
Both copies are read and merged; for a day in both, the entry recorded first wins.

    python3 fingerprint.py --test      checks the functions on made-up jobs
"""
import gzip, hashlib, json, re, sys
from pathlib import Path

SPACE = re.compile(r"\s+")


def clean(v):
    return SPACE.sub(" ", str(v or "")).strip()


def lines(jobs):
    """The sorted canonical lines (str, each ending in a newline) of an iterable of job records."""
    return sorted(f'{clean(j.get("id") or j.get("slug"))}\t{clean(j.get("url"))}\t{clean(j.get("title"))}\t{clean(j.get("company"))}\n' for j in jobs)


def write_list(jobs, gz_path):
    """Writes the canonical list gzipped (no time or name in the gzip header, so the same list gives the same file) and returns
    (count, sha256 of the plain text). The text is hashed and compressed line by line: it is never held as one string."""
    h, n = hashlib.sha256(), 0
    gz_path = Path(gz_path)
    gz_path.parent.mkdir(parents=True, exist_ok=True)
    with open(gz_path, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as gz:
        for ln in lines(jobs):
            b = ln.encode("utf-8")
            h.update(b); gz.write(b); n += 1
    return n, h.hexdigest()


def sha256_of_gz(gz_path):
    """The fingerprint of a published list: SHA-256 of its plain text, what a reader gets with `gunzip | sha256sum`."""
    h = hashlib.sha256()
    with gzip.open(gz_path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(*paths):
    """{date: entry} from every history file that exists; for a day in several, the entry recorded first ("at") wins."""
    hist = {}
    for p in paths:
        p = Path(p)
        if not p.exists():
            continue
        try:
            rows = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        for r in rows if isinstance(rows, list) else []:
            if not (isinstance(r, dict) and r.get("date") and r.get("sha256")):
                continue
            old = hist.get(r["date"])
            if old is None or (r.get("at") or "~") < (old.get("at") or "~"):
                hist[r["date"]] = {"date": r["date"], "count": int(r.get("count") or 0), "sha256": r["sha256"], "at": r.get("at") or ""}
    return hist


def save(hist, *paths):
    """The history, oldest day first, one entry per line (small, and readable as plain text)."""
    text = "[\n" + ",\n".join(json.dumps(hist[d], ensure_ascii=False) for d in sorted(hist)) + "\n]\n"
    for p in paths:
        p = Path(p)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return text


def daily(hist, day, at, jobs, fp_dir):
    """Logs `day` if it is not in the history yet. Returns (entry, path of the day's gzipped list or None).
    The list is kept in fp_dir as open-jobs-<day>.txt.gz; lists of earlier days there are removed (only today's is published).
    A day already logged keeps its entry; its list is returned only if the file there still matches the logged fingerprint."""
    fp_dir = Path(fp_dir)
    gz = fp_dir / f"open-jobs-{day}.txt.gz"
    for old in fp_dir.glob("open-jobs-*.txt.gz"):
        if old != gz:
            old.unlink()
    if day not in hist:
        n, sha = write_list(jobs, gz)
        hist[day] = {"date": day, "count": n, "sha256": sha, "at": at}
        return hist[day], gz
    if gz.exists() and sha256_of_gz(gz) == hist[day]["sha256"]:
        return hist[day], gz
    if gz.exists():
        gz.unlink()
    return hist[day], None


def _test():
    import tempfile
    jobs = [{"id": "b-2", "url": "https://x/2", "title": "Data\tEngineer\n ", "company": "Beta  Inc"},
            {"id": "a-1", "url": "https://x/1", "title": "Écrivain", "company": "Alpha"}]
    want = "a-1\thttps://x/1\tÉcrivain\tAlpha\nb-2\thttps://x/2\tData Engineer\tBeta Inc\n"
    assert "".join(lines(jobs)) == want
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        hist = load(t / "missing.json")
        assert hist == {}
        e1, gz1 = daily(hist, "2026-12-17", "2026-12-17T03:40:00Z", jobs, t / "fp")
        assert e1["count"] == 2 and e1["sha256"] == hashlib.sha256(want.encode()).hexdigest()
        assert gzip.decompress(gz1.read_bytes()).decode() == want and sha256_of_gz(gz1) == e1["sha256"]
        b1 = gz1.read_bytes()
        # a later rebuild the same day: nothing is recomputed, the same file is kept even though the jobs changed
        e2, gz2 = daily(hist, "2026-12-17", "2026-12-17T09:00:00Z", jobs + [{"id": "c"}], t / "fp")
        assert e2 == e1 and gz2.read_bytes() == b1
        # the same list gives the same bytes (no time in the gzip header)
        n_, s_ = write_list(list(reversed(jobs)), t / "again.gz")
        assert (t / "again.gz").read_bytes() == b1 and s_ == e1["sha256"]
        save(hist, t / "a.json", t / "fp" / "fingerprints.json")
        # a tampered file is not published under the logged fingerprint
        (t / "fp" / "open-jobs-2026-12-17.txt.gz").write_bytes(gzip.compress(b"x\n"))
        e3, gz3 = daily(hist, "2026-12-17", "", jobs, t / "fp")
        assert gz3 is None and e3 == e1
        # next day: a new entry, yesterday's list is removed, the history only grows
        e4, gz4 = daily(hist, "2026-12-18", "2026-12-18T03:30:00Z", jobs[:1], t / "fp")
        assert e4["count"] == 1 and sorted(hist) == ["2026-12-17", "2026-12-18"]
        assert [p.name for p in (t / "fp").glob("*.gz")] == ["open-jobs-2026-12-18.txt.gz"]
        # merging two copies: the entry recorded first wins, days of both are kept
        save({"2026-12-17": dict(e1, sha256="f" * 64, at="2026-12-17T05:00:00Z")}, t / "b.json")
        m = load(t / "b.json", t / "a.json")
        assert m["2026-12-17"]["sha256"] == e1["sha256"] and "2026-12-18" not in m
        save(hist, t / "a.json")
        m = load(t / "a.json", t / "b.json")
        assert sorted(m) == ["2026-12-17", "2026-12-18"] and m["2026-12-17"] == e1
        assert load(t / "a.json") == hist
    print("fingerprint.py: all checks passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        _test()
