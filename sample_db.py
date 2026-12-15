"""A small copy of the jobs database for a quick local build and check.

The full record (data branch, 6 parts, about 3 GB unpacked in December 2026) takes over an hour to build, longer than one improvement run
can wait. This keeps about one record in K, picked by a hash of its key (so the same records each time, spread over every source), and
writes data/jobs.json in collect.save_db's shape. Pages of jobs, companies and places not in the sample are not built, so check.py names
links to them as broken: compare check.py on the sample before and after a change, not against zero.

    git fetch origin data
    for p in $(git ls-tree --name-only FETCH_HEAD | grep -E '^jobs\\.json\\.gz\\.[0-9][0-9]$' | sort); do git show FETCH_HEAD:$p; done \\
      | gunzip | python3.13 sample_db.py 40 > /tmp/sample.json && mv /tmp/sample.json data/jobs.json
"""
import io, json, sys, zlib

import jobsdb


def main():
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    src = io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8")
    out, n, kept = sys.stdout, 0, 0
    out.write("{")
    for key, rec in jobsdb._records(src):
        n += 1
        if zlib.crc32(key.encode("utf-8")) % k:
            continue
        out.write(("," if kept else "") + "\n" + json.dumps(key, ensure_ascii=False) + ": " + json.dumps(rec, ensure_ascii=False, indent=0))
        kept += 1
    out.write("\n}" if kept else "}")
    print(f"sample_db: kept {kept:,} of {n:,} records (one in {k})", file=sys.stderr)


if __name__ == "__main__":
    main()
