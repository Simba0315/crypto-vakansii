"""Mends the stored records in several processes (collect.mend_stored for each part of them), 24 Dec 2026.

Each change of a reading rule makes the build read 1.3 million records again, 20 minutes in one process. A mend reads one record and changes one record, so four processes share the work:
each has its own view of the records by fork, and sends back only what it changed. A worker that dies costs only time: its part is done here.

Memory: a page of the records is copied as soon as a worker looks at a record on it. So the work goes in rounds of neighbouring records (ROUND), and each round's copies are gone when its workers end.
Used by build.sift(). It is not part of collect.mends(): the rules stay the same whoever applies them."""
import gc, os, pickle, sys, tempfile, threading, traceback

import collect

LEAST = 20000                                 # fewer records than this are done here at once
ROUND = 240000                                # records in one round of workers: about 1.4 GB of copies at 5.5 KB a record
BATCH = 500                                   # records whose old state a worker holds at a time


def changes(old, new):
    """What makes the old record the new one: ({field: value}, [fields that went])."""
    return {k: v for k, v in new.items() if k not in old or old[k] != v or type(old[k]) is not type(v)}, [k for k in old if k not in new]


def mend_part(part):
    """collect.mend_stored on these records: its counts, and what it changed by the place in the part (without the mark "mv" that every one of them gets)."""
    n, out = {}, []
    for at in range(0, len(part), BATCH):
        some = part[at:at + BATCH]
        was = [pickle.dumps(j, 5) for j in some]
        add(n, collect.mend_stored(some))
        for i, (w, j) in enumerate(zip(was, some), at):
            put, gone = changes(pickle.loads(w), j)
            put.pop("mv", None)
            if put or gone: out.append((i, put, gone))
    return n, out


def add(n, more):
    for k, x in more.items(): n[k] = n.get(k, 0) + x


def one_round(jobs, workers, total):
    """These records in this many processes, this one among them; returns how many workers died."""
    size = -(-len(jobs) // workers)
    parts = [jobs[i:i + size] for i in range(0, len(jobs), size)]
    kids, dead = [], 0
    try:
        for part in parts[1:]:
            f = tempfile.TemporaryFile()
            pid = os.fork()
            if not pid:
                try: pickle.dump(mend_part(part), f, 5); f.flush()
                except BaseException: traceback.print_exc(); sys.stderr.flush(); os._exit(1)
                os._exit(0)
            kids.append([pid, f, part, 1])
        add(total, collect.mend_stored(parts[0]))
    finally:
        for k in kids: k[3] = os.waitpid(k[0], 0)[1]
    v = collect.mends()
    for _, f, part, died in kids:
        if died: dead += 1; add(total, collect.mend_stored(part)); f.close(); continue
        f.seek(0)
        n, out = pickle.load(f); f.close()
        add(total, n)
        for at, put, gone in out:
            part[at].update(put)
            for k in gone: del part[at][k]
        for j in part: j["mv"] = v
    return dead


def mend(jobs, workers=None):
    """collect.mend_stored(jobs), in several processes where that pays; the same records and the same counts come out."""
    v = collect.mends()
    todo = [j for j in jobs if j.get("mv") != v]
    workers = workers or min(4, os.cpu_count() or 1)
    if len(todo) < LEAST or workers < 2 or not hasattr(os, "fork"): return collect.mend_stored(todo)
    if threading.active_count() != 1:                                      # never fork beside another thread
        print("mend_fork: one process, because another thread runs: " + ", ".join(t.name for t in threading.enumerate()))
        return collect.mend_stored(todo)
    total = dict(collect.mend_stored(todo[:200]))                          # the tables of stored answers are read once, before the first fork
    dead, was_on = 0, gc.isenabled()
    gc.disable()                                                           # a collection walks through every record, and every page of them would be copied
    sys.stdout.flush(); sys.stderr.flush()
    try:
        for at in range(200, len(todo), ROUND): dead += one_round(todo[at:at + ROUND], workers, total)
    finally:
        if was_on: gc.enable()
    print(f"mend_fork: {len(todo):,} records read again by {workers} processes" + (f"; {dead} workers died, their records were mended in one process" if dead else ""))
    return total


def test():
    import contextlib, copy, io
    global LEAST, ROUND, BATCH, mend_part
    jobs = [{"id": f"t-{i}", "title": ("Clinic Lead", "Cook", "Clerk")[i % 3], "years": i % 5, "remote": i % 2 == 0, "perks": ["Visa sponsorship", "4-day week"] if i % 4 == 0 else [], "tags": ["Go", "Rails"],
             "desc": ("<p>At least 1 year here.</p><p>3+ years of healthcare experience required</p>", "<p>Work model: On-site</p><p>We do not sponsor visas for this role.</p>", "<p>Filing. Night shift, 11 pm - 7 am.</p>", "")[i % 4]} for i in range(900)]
    a, b, c = (copy.deepcopy(jobs) for _ in range(3))
    want = collect.mend_stored(a)
    keep, whole = (LEAST, ROUND, BATCH), mend_part
    LEAST, ROUND, BATCH = 100, 260, 40

    def dies(part):
        if part[0]["id"] == "t-287": os._exit(1)
        return whole(part)
    try:
        with contextlib.redirect_stdout(io.StringIO()): got = mend(b, 3)
        mend_part = dies
        with contextlib.redirect_stdout(io.StringIO()) as said: other = mend(c, 3)
    finally: LEAST, ROUND, BATCH = keep; mend_part = whole
    assert a == b and got == want, (want, got, next(((x, y) for x, y in zip(a, b) if x != y), None))
    assert a == c and other == want and "1 workers died" in said.getvalue(), (want, other, said.getvalue())
    assert mend(b, 3) == {} and changes({"a": 1, "b": [1]}, {"b": [2], "c": True}) == ({"b": [2], "c": True}, ["a"])
    print(f"mend_fork.py: {len(jobs)} records come out of three processes as out of one, also when a worker dies ({', '.join(sorted(want))})")


if __name__ == "__main__": test()
