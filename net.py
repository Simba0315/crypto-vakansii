import json, re, subprocess, threading, time

UA = "Mozilla/5.0 (job-board aggregator)"


class Pace:
    """One pace for every request to one machine of a service, whichever customer's address they go to, and that keeps to what the service
    allows: a refusal (429) stops our requests to it for a while and makes the pace slower, two hundred answers in a row make it a little
    quicker again."""

    def __init__(self, gap, least, most, pause=120, longest=1800, streak=200, clock=time.monotonic, sleep=time.sleep, stop=None):
        self.gap, self.least, self.most, self.first, self.longest, self.streak = gap, least, most, pause, longest, streak
        self.stop = stop                        # after this many refusals, when they are most of what was asked, nothing is asked any more (collect.main; live.py sets none)
        self.clock, self.sleep, self.lock = clock, sleep, threading.Lock()
        self.next, self.until, self.pause, self.good = 0.0, 0.0, pause, 0
        self.asked = self.refused = 0
        self.deadline = None                    # after this moment nothing is asked any more (the hourly run has a budget, collect.main)

    def turn(self):
        """Waits for this request's turn. False when there will be none: the deadline comes first."""
        while True:
            with self.lock:
                now = self.clock()
                at = max(now, self.next, self.until)
                if self.deadline is not None and at >= self.deadline or self.stopped(): return False
                self.next = at + self.gap
            if at > now: self.sleep(at - now)
            with self.lock:
                if self.clock() >= self.until and not self.stopped():       # no pause began while this one was waiting
                    self.asked += 1
                    return True

    def stopped(self):
        return self.stop is not None and self.refused >= self.stop and 2 * self.refused > self.asked      # wd501 refusing 2 of 30 goes on

    def answered(self):
        with self.lock:
            self.good += 1
            if self.good >= self.streak:
                self.good, self.gap, self.pause = 0, max(self.least, self.gap * 0.9), self.first

    def refuse(self):
        with self.lock:
            now = self.clock()
            self.refused += 1
            self.good = 0
            if now < self.until: return                     # sent before the pause began: one refusal, not another
            self.gap = min(self.most, self.gap * 1.5)
            self.until, self.pause = now + self.pause, min(self.longest, self.pause * 2)


class Paces:
    """A pace of its own for each of Workday's data centres (wd1, wd5, wd3, …: the second word of a careers site's address).

    21 Dec 2026: 24 boards were read at a time by our server and 48 by the hourly run, a third of a second apart on each address, and most of
    the requests were refused: of 1,003 boards 366 were read in a day, 477 not once in eight days, and of the 110 largest (NVIDIA, Cisco,
    Intel, HP, Boeing) four, since one refusal in the fifty pages of a board threw the whole reading away. A refusal is Workday's check
    whether a person is asking. It comes and goes by data centre: while wd5 refused every request, wd1, wd3 and wd503 answered all of them. So
    one that refuses is left alone for a while and asked more slowly afterwards, and the others go on. The check itself is never answered."""

    def __init__(self, **how):
        self.how, self.by, self.lock, self.deadline = how, {}, threading.Lock(), None

    def of(self, node):
        with self.lock:
            p = self.by.get(node) or self.by.setdefault(node, Pace(**self.how))
        p.deadline = self.deadline
        return p

    def paused(self, node):
        p = self.by.get(node)
        return p is not None and p.clock() < p.until

    def shut(self, node):
        """Nothing is asked of this data centre now: it is paused, or it refused us as often as its pace allows (stop)."""
        p = self.by.get(node)
        return p is not None and (p.clock() < p.until or p.stopped())

    def state(self):
        """[(data centre, asked, refused, seconds between requests)], the busiest first."""
        with self.lock: ps = list(self.by.items())
        return sorted(((n, p.asked, p.refused, round(p.gap, 2)) for n, p in ps), key=lambda x: -x[1])


WORKDAY = Paces(gap=2.5, least=0.8, most=15.0)
WORKDAY_URL = re.compile(r"https://[a-z0-9-]+\.(wd\d+)\.myworkdayjobs\.com/", re.I)


def _workday(url, timeout, data=None):
    """The body of one Workday answer, or None. A refused request is asked again after the pause, at most three times."""
    pace = WORKDAY.of(WORKDAY_URL.match(url)[1].lower())
    for _ in range(4):
        if not pace.turn(): return None
        got = _curl(url, timeout, data)
        if got is None: return None                         # no answer at all
        code, body = got
        if code == 429:
            pace.refuse(); continue
        pace.answered()
        return body if 200 <= code < 300 else None
    return None


def _curl(url, timeout, data=None):
    """(status, body) of a JSON request, or None when no answer came."""
    cmd = ["curl", "-s", "-4", "-L", "--max-time", str(timeout), "-H", "Accept: application/json", "-A", UA, "-w", "\n%{http_code}"]
    if data is not None: cmd += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(data)]
    try:
        r = subprocess.run(cmd + [url], capture_output=True, timeout=timeout + 5)
        body, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
        return (int(code), body) if r.returncode == 0 and code.isdigit() else None
    except Exception:
        return None


def get_text(url, timeout=30, accept="application/json", data=None, compressed=False, headers=()):
    """Fetch a URL with curl and return the body as text, or None on any failure (a network error or an HTTP error status).
    With data (a dict) the request is a POST of that JSON, the way Workday's job lists are asked for. compressed asks for a gzip
    answer (HTML pages: about a quarter of the bytes for both sides). headers: more request headers, "Name: value" (Taleo's job list
    wants the visitor's time zone, as its own page sends it)."""
    cmd = ["curl", "-s", "-4", "-L", "--fail", "--max-time", str(timeout), "-H", f"Accept: {accept}", "-A", UA]
    for h in headers: cmd += ["-H", h]
    if compressed: cmd.append("--compressed")
    if data is not None: cmd += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(data)]
    try:
        r = subprocess.run(cmd + [url], capture_output=True, timeout=timeout + 5)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    except Exception:
        return None


def get_bytes(url, timeout=30):
    """Fetch a URL with curl and return the body as bytes (a picture), or None on any failure."""
    try:
        r = subprocess.run(["curl", "-s", "-4", "-L", "--fail", "--max-time", str(timeout), "--max-filesize", "700000", "-A", UA, url], capture_output=True, timeout=timeout + 5)
        return r.stdout if r.returncode == 0 and r.stdout else None
    except Exception:
        return None


def get_json(url, timeout=30):
    """Fetch a URL with curl and return parsed JSON, or None on any failure."""
    if WORKDAY_URL.match(url):
        try: return json.loads(_workday(url, timeout) or "")
        except ValueError: return None
    try:
        out = subprocess.run(
            ["curl", "-s", "-4", "-L", "--max-time", str(timeout), "-H", "Accept: application/json",
             "-A", UA, url],
            capture_output=True, timeout=timeout + 5,
        ).stdout
        return json.loads(out.decode("utf-8", "replace"))
    except Exception:
        return None


def probe(url, timeout=30, data=None):
    """(HTTP status, the address the answer finally came from, the first 2,000 characters of the body) for a GET, or a POST of data
    (a dict, as JSON), following redirects; None when no answer came at all (a network error or a timeout). collect.board_gone uses it
    to tell "this board does not exist" (404, or a hiring system sending the address to its own home page) from "no answer"."""
    cmd = ["curl", "-s", "-4", "-L", "--max-time", str(timeout), "-H", "Accept: application/json", "-A", UA, "-w", "\n%{http_code} %{url_effective}"]
    if data is not None: cmd += ["-H", "Content-Type: application/json", "--data-binary", json.dumps(data)]
    try:
        r = subprocess.run(cmd + [url], capture_output=True, timeout=timeout + 5)
        if r.returncode != 0: return None
        body, _, tail = r.stdout.decode("utf-8", "replace").rpartition("\n")
        code, _, final = tail.partition(" ")
        return (int(code), final.strip(), body[:2000]) if code.isdigit() and int(code) > 0 else None
    except Exception:
        return None


def post_json(url, data, timeout=30, headers=()):
    """POST a JSON body and return the parsed JSON answer, or None on any failure."""
    if WORKDAY_URL.match(url):
        try: return json.loads(_workday(url, timeout, data) or "")
        except ValueError: return None
    try:
        return json.loads(get_text(url, timeout, data=data, headers=headers) or "")
    except Exception:
        return None


def test():
    """The pace, on a clock of its own: nothing is asked during a pause, a refusal slows it once, a run of answers quickens it again."""
    t = [0.0]
    def sleep(x): t[0] += x
    p = Pace(gap=2.0, least=1.0, most=8.0, pause=100, longest=400, streak=10, clock=lambda: t[0], sleep=sleep)
    for _ in range(5): assert p.turn()
    assert t[0] == 8.0 and p.asked == 5                     # five requests, two seconds apart
    p.refuse(); p.refuse()                                  # two that were on their way together
    assert p.gap == 3.0 and p.until == 108.0 and p.refused == 2
    assert p.turn() and t[0] == 108.0                       # the next one waits for the end of the pause
    p.refuse(); assert p.until == 308.0 and p.gap == 4.5    # refused again at once: twice as long
    p.turn(); p.refuse(); p.turn(); p.refuse(); assert p.pause == 400 and p.gap == 8.0       # never longer or slower than the limits
    for _ in range(10): p.turn(); p.answered()
    assert p.gap == 7.2 and p.pause == 100
    for _ in range(400): p.turn(); p.answered()
    assert p.gap == 1.0
    p.deadline = t[0] + 5
    assert sum(p.turn() for _ in range(20)) <= 6 and not p.turn()
    assert WORKDAY_URL.match("https://nvidia.wd5.myworkdayjobs.com/wday/cxs/nvidia/X/jobs")[1] == "wd5" and not WORKDAY_URL.match("https://www.workday.com/")
    t[0] = 0.0
    ps = Paces(gap=2.0, least=1.0, most=8.0, pause=100, clock=lambda: t[0], sleep=sleep)
    ps.of("wd5").turn(); ps.of("wd5").refuse()
    assert ps.paused("wd5") and not ps.paused("wd1") and ps.of("wd1").turn() and t[0] == 0.0          # the others go on
    ps.deadline = 50.0
    assert ps.of("wd1").turn() and not ps.of("wd5").turn() and ps.state() == [("wd1", 2, 0, 2.0), ("wd5", 1, 1, 3.0)]
    t[0] = 0.0
    s = Pace(gap=2.0, least=1.0, most=8.0, pause=10, clock=lambda: t[0], sleep=sleep, stop=1)
    assert s.turn(); s.refuse(); t[0] += 50
    assert not s.turn() and s.asked == 1                    # one refusal is the limit: no more requests, also after the pause
    ps = Paces(gap=2.0, least=1.0, most=8.0, pause=10, clock=lambda: t[0], sleep=sleep, stop=1)
    ps.of("wd9").turn(); ps.of("wd9").refuse(); t[0] += 50
    assert ps.shut("wd9") and not ps.paused("wd9") and not ps.shut("wd1") and not ps.of("wd9").turn()
    s = Pace(gap=2.0, least=1.0, most=8.0, pause=10, clock=lambda: t[0], sleep=sleep, stop=1)
    for _ in range(9): s.turn()
    s.refuse(); t[0] += 50
    assert s.turn() and not s.stopped()                     # one refusal in nine: it goes on
    s.refuse(); s.refuse(); t[0] += 500
    for _ in range(7): s.refuse()
    assert s.stopped() and not s.turn()                     # ten refusals in ten requests: no more
    print("net.py: the pace checks passed")


if __name__ == "__main__": test()
