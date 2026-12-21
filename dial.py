# -*- coding: utf-8 -*-
"""The dial of the home page (21 Dec 2026): the last 24 hours on a clock face, a dot for every new job (or every k jobs) at the quarter of
an hour we first saw it. 96 bins of 15 minutes, a tick each, so every time zone is a whole number of them away. build.py draws the face
with the jobs known at the build, in UTC; assets/day.js turns it to the visitor's own clock, asks the server for the last hours
(/api/search?list=1&hours=1, search_engine.day) and lists the jobs of the hour the visitor picks. The sizes below are day.js's too."""
import math

C, R0, STEP, ROWS, BINS, BIN = 300, 134, 7.7, 15, 96, 900


def bins_of(times, now):
    """(the second the first bin starts, 96 counts, the last time) from the seconds since 1970 at which jobs were first seen."""
    start = (now // BIN + 1) * BIN - BINS * BIN
    bins, last = [0] * BINS, 0
    for t in times:
        if start <= t <= now: bins[(t - start) // BIN] += 1; last = max(last, t)
    return start, bins, last


def dots(bins, start, now):
    """(k, the dots as SVG paths by age): one dot stands for k jobs, so that the busiest quarters fit the face."""
    top = sorted(bins)[-3] if len(bins) > 3 else max(bins or [0])
    k = next((k for k in (1, 2, 5, 10, 20, 50, 100) if top / k <= ROWS), 200)
    out = {0: [], 1: [], 2: [], 3: []}
    for i, n in enumerate(bins):
        if not n: continue
        mid = start + i * BIN + BIN / 2
        a = (mid % 86400) / 86400 * 2 * math.pi
        age = (now - mid) / 3600
        g = 0 if age <= 1 else 1 if age <= 6 else 2 if age <= 14 else 3
        for j in range(min(ROWS, max(1, round(n / k)))):
            r = R0 + j * STEP
            out[g].append(f"M{C + r * math.sin(a):.1f} {C - r * math.cos(a):.1f}h0")
    return k, "".join(f'<path class="d{g}" d="{"".join(p)}"/>' for g, p in out.items() if p)


def ticks():
    big, small = [], []
    for i in range(96):
        a = i / 96 * 2 * math.pi; r1 = 279 if i % 4 == 0 else 284
        (big if i % 4 == 0 else small).append(f"M{C + r1 * math.sin(a):.1f} {C - r1 * math.cos(a):.1f}L{C + 290 * math.sin(a):.1f} {C - 290 * math.cos(a):.1f}")
    nums = "".join(f'<text x="{C + 264 * math.sin(h / 24 * 2 * math.pi):.1f}" y="{C - 264 * math.cos(h / 24 * 2 * math.pi) + 5:.1f}">{h:02d}</text>' for h in range(0, 24, 3))
    return f'<path class="tk" d="{"".join(small)}"/><path class="tk b" d="{"".join(big)}"/><g class="nm">{nums}</g>'


def svg(bins, start, now):
    k, d = dots(bins, start, now)
    hand = (now % 86400) / 240
    return k, (f'<svg viewBox="0 0 600 600" role="img" aria-label="New jobs found in each part of the last 24 hours"><circle class="face" cx="300" cy="300" r="296"/>'
               f'<path class="wdg" d=""/>{ticks()}<g class="tz"><g class="dts">{d}</g><path class="ds" d=""/><g class="hnd" transform="rotate({hand:.2f} 300 300)"><path class="arc" d="M{C + 296 * math.sin(-math.pi / 12):.1f} {C - 296 * math.cos(math.pi / 12):.1f}A296 296 0 0 1 300 4"/><path d="M300 176V22"/><circle cx="300" cy="4" r="9"/></g></g></svg>')


# ---- The age of a posting (21 Dec 2026), at the top of a job page: a ring of 60 dots, a dot a day, clockwise from the top like the minutes of a
# clock. Green: the days it has been open. Pale: the days until half of similar postings are closed. The words stand beside the picture.
LIFE = 60


def life(days, half=0, state=""):
    """The ring as SVG. days: how long the posting has been open; half: the median life of similar ones in days, 0 when not known;
    state: "" for an open job, "old" for one open far longer than most (every dot, in the warning colour), "off" for a closed one."""
    at = lambda i, r: (100 + r * math.sin(i / LIFE * 2 * math.pi), 100 - r * math.cos(i / LIFE * 2 * math.pi))
    run = lambda cls, a, b: f'<path class="{cls}" d="{"".join("M%.1f %.1fh0" % at(i, 88) for i in range(a, b))}"/>' if b > a else ""
    on = min(LIFE, max(1, days)); pale = max(on, min(LIFE, half)) if state == "" else on
    x, y = at(on - 1, 88)
    return (f'<svg class="{state or "on"}" viewBox="0 0 200 200" aria-hidden="true">{run("lr", pale, LIFE)}{run("lh", on, pale)}{run("ld", 0, on)}'
            + (f'<circle class="ln" cx="{x:.1f}" cy="{y:.1f}" r="5.2"/>' if state == "" else "") + '</svg>')


def _test():
    a = life(1, 39)
    assert a.count("h0") == LIFE and a.count("<path") == 3 and 'cx="100.0" cy="12.0"' in a and life(0) == life(1)
    assert life(200, 39, "old").count("<path") == 1 and "<circle" not in life(12, 0, "off") and life(70, 66).count("<path") == 1
    now = 1797830000
    start, bins, last = bins_of([now, now - 60, now - 3600, now - 86400 * 2, now + 5], now)
    assert start % BIN == 0 and start + BINS * BIN > now and sum(bins) == 3 and last == now
    k, out = svg(bins, start, now)
    assert k == 1 and out.count("h0") == 3 and out.count("<path") >= 6 and "rotate(" in out
    assert svg([400] * BINS, start, now)[0] == 50 and svg([0] * BINS, start, now)[0] == 1


if __name__ == "__main__": _test(); print("dial: ok")
