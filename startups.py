"""Startups: employers whose own postings say they are venture-backed (Wellfound's "startup jobs", read 7 Dec 2026).

A company counts when one of its postings says, in a sentence about the company itself, that it is venture-backed, that investors back
it, which funding round it raised (seed, Series A and on), or that it is a startup:
  "We're backed by Accel, CRV and Insight", "Chainguard is venture-backed by ...", "Mercor ... recently raised a $750 million Series D",
  "Backed by Adams Street, Alkeon, ... Zip has raised $371 million", "Maze is a well-funded Series A startup".
Not counted (all seen in the postings of 7 Dec 2026):
  - words about customers or past jobs: "selling to high-growth, venture-backed companies" (Databricks, Stripe, Cloudflare, MongoDB,
    Braze, Airwallex), "5+ years of recruiting in venture-backed tech companies" (Brex);
  - "backed by" with no investor or funding word after it: "Backed by strong analytical skills" (Duolingo), "Backed by Amazon" (Zoox, a
    subsidiary), "backed by an external immigration partner" (Instacart), "Backed by a $100 million commitment" (a programme);
  - "startup" that is not the company: "Startup Account Executives" (Vercel), "a passion for early-stage startup growth", "a startup
    within Figma", "a top American startup employer".
A company whose postings give its stock ticker ("(NYSE: NET)") is listed on an exchange and is left out, and so are universities,
hospitals, public bodies and nonprofits (build.py passes those).
"""
import re

MONEY = (r"(?:investors?|investment|ventures\b|venture capital|capital\b|funding|financing|raised|series [a-h]\b|seed\b|"
         r"Y ?Combinator|a16z|Andreessen|Sequoia|Accel\b|Benchmark\b|Lightspeed|Greylock|Kleiner|Khosla|Founders Fund|Index Ventures|"
         r"General Catalyst|Coatue|Tiger Global|Insight Partners|Thrive Capital|Bessemer|Redpoint|Spark Capital|Felicis|First Round|Ribbit|"
         r"Haun|Pantera|Multicoin|Polychain|Dragonfly|Lux Capital|Balderton|Atomico|Northzone|Creandum|NEA\b|CRV\b|IVP\b|ICONIQ)")
BACKED = r"backed by\b(?=[^.]{0,140}?" + MONEY + r")"
ROUND = r"(?:pre-?seed|seed|series [a-h])"
NOT_CO = r"(?! (?:studio|accelerator|incubator|program|programme|account|founder|team|ecosystem|space|world|scene|employer|within|growth))"

FIRST = re.compile(
    r"\bwe(?:'re|’re| are)(?: (?:proud(?:ly)?|also|well|generously|fortunate)(?: to be)?)? " + BACKED
    + r"|\bwe(?:'re|’re| are)\b[^.<]{0,100}?, " + BACKED
    + r"|\bwe(?:'re|’re| are) an? (?:[\w-]+ ){0,4}?(?:venture|vc)[- ]backed\b"
    + r"|\bwe(?:'re|’re| are) an? (?:[\w-]+ ){0,3}?" + ROUND + r"[- ](?:stage|funded)\b"
    + r"|\bwe(?:'re|’re| are) an? (?:[\w-]+ ){0,3}?start-?up\b" + NOT_CO
    + r"|\bwe(?: have| recently| just| also)*(?: raised| closed| announced| secured| completed)\b[^.]{0,80}?\b" + ROUND + r"\b"
    + r"|\bwe\b[^.<]{0,100}? and (?:have |recently |just )*(?:raised|closed)\b[^.]{0,60}?\b" + ROUND + r"\b", re.I)
LEAD = re.compile(r"^\s*(?:proud(?:ly)? )?" + BACKED, re.I)
PUBLIC = re.compile(r"\((?:NYSE|NASDAQ|Nasdaq|LSE|TSX|ASX)\s*:\s*[A-Z.]{1,6}\)|\b(?i:we are|we're|we’re|is) an? publicly[- ](?:traded|listed)\b|\b(?:NYSE|Nasdaq|NASDAQ)[- ]listed\b")
STAGE = re.compile(r"\b(pre-?seed|seed|series ([a-h]))\b", re.I)
STAGE_CTX = re.compile(r"round|funding|financing|raise|raised|closed|stage|backed|led by|valuation|investment", re.I)
KEYS = ("backed", "series ", "seed", "startup", "start-up", "(yc ", "(y combinator")      # a sentence with none of these cannot match


CO = r"\bZZCOZZ\b(?:,[^.]{0,80},)?(?: Inc\.?| Labs| AI)?"      # the company's own name, put in place of it in the sentence (one pattern for all)
SELF = re.compile(
    CO + r" (?:is|has been)(?: proudly| also)? (?:(?:venture|vc)[- ]backed\b|" + BACKED + r")"
    + r"|" + CO + r" is an? (?:[\w-]+ ){0,4}?(?:venture|vc)[- ]backed\b"
    + r"|" + CO + r" is an? [^.<]{0,80}? " + BACKED
    + r"|" + CO + r"(?: has| recently| just| also)*(?: raised| closed| announced| secured)\b[^.]{0,80}?\b" + ROUND + r"\b"
    + r"|" + CO + r" (?:is|has|was)\b[^.<]{0,60}? and (?:has |recently |just )*(?:raised|closed)\b[^.]{0,60}?\b" + ROUND + r"\b"
    + r"|" + CO + r" is an? (?:[\w-]+ ){0,3}?" + ROUND + r"[- ](?:stage|funded)\b"
    + r"|" + CO + r" is an? (?:[\w-]+ ){0,3}?start-?up\b" + NOT_CO
    + r"|" + CO + r"\s*\((?:YC|Y Combinator) ?[SWFX]\d{2}\)", re.I)
SENT = re.compile(r"(?<=[.!?])(?<!\b[A-Z]\.)\s+(?=[A-Z0-9“\"'(])|\s+[-•–]\s+(?=[A-Z])")      # sentences ("J.P. Morgan" is not two), and the items of a list written with dashes


def _quote(t, m, room=240):
    """The sentence t, or the part of it around the match m when it is long, cut at whole words and marked with "…"."""
    if len(t) <= room: return t
    a = 0 if m.end() <= room - 10 else t.rfind(" ", 0, max(0, m.start() - 40)) + 1
    b = a + room if a + room < len(t) else len(t)
    if b < len(t): b = t.rfind(" ", a, b)
    return ("… " if a else "") + t[a:b].rstrip(",;: ") + (" …" if b < len(t) else "")


def listed(texts):
    """True when a posting gives the company's stock ticker ("(NYSE: NET)"): a listed company, not a startup."""
    return any(tx and any(w in tx for w in ("NYSE", "Nasdaq", "NASDAQ", "LSE", "TSX", "ASX", "publicly")) and PUBLIC.search(tx) for tx in texts)


def startup_sign(company, texts):
    """The sentence of the first posting (texts: the company's posting texts) that says the company is a venture-backed startup, or None.
    None as well when any posting gives a stock ticker. Only the sentences holding one of the KEYS words are read."""
    if listed(texts): return None
    n = re.sub(r"\s*\(.*$", "", company).strip()
    name = re.compile(r"\b" + re.escape(n) + r"\b", re.I) if len(n) >= 2 else None
    for tx in texts:
        if not tx: continue
        low = tx.lower()
        if not any(k in low for k in KEYS): continue
        plain = re.sub(r"<(?:p|li|h\d|br|div)\b[^>]*>", ". ", tx)
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", plain))
        for sent in SENT.split(plain):
            ls = sent.lower()
            if not any(k in ls for k in KEYS): continue
            sent = sent.lstrip(". ")
            t = name.sub("ZZCOZZ", sent) if name else sent
            m = FIRST.search(sent) or LEAD.search(sent) or name and SELF.search(t)
            if m: return _quote(t if m.re is SELF else sent, m).replace("ZZCOZZ", n)
    return None


def funding_stage(texts):
    """The latest funding round a company's postings name: -1 pre-seed, 0 seed, 1 Series A, 2 Series B ... or None."""
    best = None
    for tx in texts:
        if not tx or "seed" not in tx.lower() and "series" not in tx.lower(): continue
        for m in STAGE.finditer(tx):
            if not STAGE_CTX.search(tx[max(0, m.start() - 60):m.end() + 40]): continue
            k = m.group(1).lower()
            v = -1 if k.startswith("pre") else 0 if k == "seed" else ord(m.group(2).lower()) - 96
            best = v if best is None else max(best, v)
    return best


def stage_name(v):
    return "Pre-seed" if v == -1 else "Seed" if v == 0 else f"Series {chr(96 + v).upper()}"


# the cases above, so a change to the patterns cannot bring them back
assert startup_sign("Tailscale", ["Founded in 2019 and fully distributed, we're backed by Accel, CRV, Insight, Heavybit and Uncork Capital."])
assert startup_sign("Chainguard", ["<p>Chainguard is venture-backed by leading investors, including Amplify, IVP and Kleiner Perkins.</p>"])
assert startup_sign("Mercor", ["<p>Mercor is profitable and recently raised a $750 million Series D at a $20 billion valuation.</p>"])
assert startup_sign("Zip", ["<p>Backed by Adams Street, Alkeon, BOND, CRV, DST, Tiger Global, and Y Combinator, Zip has raised $371 million.</p>"])
assert startup_sign("Maze", ["<p>Maze is a well-funded Series A startup using AI agents to fix vulnerabilities.</p>"])
assert startup_sign("Grafana Labs", ["We are a 100% remote company with team members across 40+ countries, backed by leading investors including Lightspeed."])
assert not startup_sign("Databricks", ["As an Account Executive at Databricks, you are passionate about selling to high-growth, venture-backed companies."])
assert not startup_sign("Stripe", ["<li>Experience selling to early-stage or venture-backed startups, ideally in the EMEA region</li>"])
assert not startup_sign("Brex", ["<li>5+ years of technical recruiting experience in high-growth or venture-backed tech companies</li>"])
assert not startup_sign("Duolingo", ["Backed by strong analytical skills and business acumen, our PMs develop insights."])
assert not startup_sign("Zoox", ["Backed by Amazon and founded to make transportation safer, Zoox designs its vehicles around the rider."])
assert not startup_sign("Anthropic", ["Build deep, hands-on skills with Claude. Backed by a $100 million commitment, Anthropic is investing in partners."])
assert not startup_sign("Vercel", ["We're looking for a leader to build, coach, and scale a team of senior Startup Account Executives."])
assert not startup_sign("Figma", ["Figma Weave is a startup within Figma, and you will play a key role."])
assert not startup_sign("Cloudflare", ["Cloudflare (NYSE: NET) ... we are backed by leading investors"])
assert startup_sign("Shield AI", ["Shield AI is a venture-backed defense-tech company.", "<li>FP&A experience in a publicly traded company</li>"])
assert not startup_sign("Acme", ["Acme is a venture-backed company.", "We are a publicly traded company."])
assert "Morgan" in startup_sign("Grafana Labs", ["We are a remote company, backed by leading investors including Sequoia Capital, J.P. Morgan and Coatue. We hire."])
assert funding_stage(["We recently closed $50M in Series C funding.", "Our seed round was led by Sequoia."]) == 3
