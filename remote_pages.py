"""Two pages about remote work, counted from the open postings of the build (22 Dec 2026).

/remote/companies/          the 100 best companies for remote jobs. The searches for it bring FlexJobs' yearly list (a hundred names without a figure, ranked by the
                            volume of last year's postings) and articles written by hand. This one is recounted with every build, shows the figures behind each
                            place, and leaves out recruiters and employers that put one ad up again for every town.
/how-many-jobs-are-remote/  the share of remote jobs: by month, by week, by field, by country, by level. For the current month nobody gives a figure (web search,
                            22 Dec 2026), and the figures of others differ because each counts something else: they stand beside ours with what they count.

build.py hands over its own functions (ctx); nothing here reads a file. python3 remote_pages.py runs the checks at the end.
"""
import math
import os
import re
from collections import Counter, defaultdict

TOP, FEW = 100, 20                        # places in the ranking; under FEW employers there is no page today
LEAST = int(os.environ.get("HRN_REMOTE_LEAST", 10))      # the different remote roles an employer needs (fewer only for a trial build of the sample)
FRESH = 60                                # days: an older posting does not count as fresh
WEIGHTS = (("roles", 30), ("share", 30), ("pay", 20), ("reach", 10), ("fresh", 10))
MANY_ROLES, MANY_COUNTRIES = 60, 8        # what gives all the points for the number of roles and for the countries

PROJECT = {"Contract", "Freelance", "Temporary", "Volunteer"}          # more than half of its remote postings of these kinds: work by the project, not an employer

AWAY = re.compile(r"\b(?:remote(?:ly)?|hybrid|work from home|wfh|anywhere|nationwide|virtual|telecommute|us|usa|u\.s\.|uk|eu|emea|apac|latam|worldwide|global)\b", re.I)
SEP = re.compile(r"\s+[-–—|•·/@]\s+|\s*[|•·]\s*|\s+[-–—]\s*(?=[A-Z])")
IN_BRACKETS = re.compile(r"\s*[(\[]([^)\]]*)[)\]]")


def kind(title, is_place):
    """The role a title names, without the town it repeats: "Software Engineer, AI Data - Austin, TX, USA" and "... - Miami, FL, USA" are one role."""
    place = lambda s: bool(AWAY.search(s)) or is_place(s)
    t = IN_BRACKETS.sub(lambda m: "" if place(m.group(1).strip()) else m.group(0), title)
    parts = [p.strip() for p in SEP.split(t) if p.strip()]
    t = " - ".join(p for i, p in enumerate(parts) if i == 0 or not place(p))
    for _ in range(3):                                    # "Staff Psychiatrist, Texas", "Therapist, Austin, TX"
        head, comma, tail = t.rpartition(",")
        if not (comma and head.strip() and place(tail.strip())): break
        t = head.strip()
    return " ".join(t.lower().split()) or title.lower()


def facts(jobs, is_place, countries_of, day_from):
    """What the open postings of one employer say about its remote work."""
    rem = [j for j in jobs if j["remote"]]
    cc = {c for j in rem for c, _ in countries_of(j.get("location") or "")}
    return {"open": len(jobs), "remote": len(rem), "kinds": len({kind(j["title"], is_place) for j in rem}), "paid": sum(bool(j["salary"]) for j in rem),
            "any": sum(bool(j.get("anywhere")) for j in rem), "cc": cc, "fresh": sum((j.get("posted") or j.get("first_seen") or "")[:10] >= day_from for j in rem),
            "cats": Counter(j["cat"] for j in rem), "project": sum((j.get("etype") or "") in PROJECT for j in rem)}


def points(f):
    """The score of an employer, 0 to 100, as the points of each part (WEIGHTS)."""
    r = max(1, f["remote"])
    part = {"roles": min(1, math.log(1 + f["kinds"]) / math.log(1 + MANY_ROLES)), "share": f["remote"] / max(1, f["open"]), "pay": f["paid"] / r,
            "reach": 1 if f["any"] * 10 >= r else min(1, len(f["cc"]) / MANY_COUNTRIES), "fresh": f["fresh"] / r}
    return {k: w * part[k] for k, w in WEIGHTS}


def rank(by_company, ok, is_place, countries_of, day_from):
    """[(score, company, facts, points)], the best first. ok(company): False for a recruiter, a careers board, one ad put up for every town, or an employer
    whose hiring system is offline. Out as well: remote work that is mostly contracts (PROJECT; 10x Team, Volga Partners and Productive Playhouse pay for
    single tasks of AI training). Also returned: how many employers had enough remote postings and were left out for these reasons."""
    out, left = [], 0
    for c, js in by_company.items():
        if sum(1 for j in js if j["remote"]) < LEAST: continue
        if not ok(c):
            left += 1
            continue
        f = facts(js, is_place, countries_of, day_from)
        if f["project"] * 2 > f["remote"]:
            left += 1
            continue
        if f["kinds"] < LEAST: continue
        p = points(f)
        out.append((round(sum(p.values())), c, f, p))
    out.sort(key=lambda x: (-sum(x[3].values()), -x[2]["kinds"], x[1].lower()))
    return out, left


def reach_text(f, name):
    """Where the people it hires may live, as its postings say: "Any country", "12 countries", "United States"."""
    if f["any"] * 10 >= max(1, f["remote"]): return "Any country"
    if len(f["cc"]) > 1: return f"{len(f['cc'])} countries"
    return name(next(iter(f["cc"]))) if f["cc"] else "Not said"


def companies_page(X, ranked, left, before=None):
    """/remote/companies/. X: build.py's functions and values by name; ranked, left: rank(); before: {slug: place} of last month, when there is one."""
    e, P, FULL, SITE, slugify, ava, section = X["e"], X["P"], X["FULL"], X["SITE"], X["slugify"], X["ava"], X["section"]
    top = ranked[:TOP]
    n, jobs, kinds = len(top), sum(f["remote"] for _, _, f, _ in top), sum(f["kinds"] for _, _, f, _ in top)
    paid, anyc = sum(f["paid"] for _, _, f, _ in top), sum(1 for _, _, f, _ in top if f["any"] * 10 >= f["remote"])
    all_remote = sum(1 for _, _, f, _ in top if f["remote"] >= .95 * f["open"])
    co = lambda c: f'<a href="{P}/companies/{slugify(c)}/">{e(c)}</a>'
    pc = lambda a, b: round(100 * a / max(1, b))
    cname = X["country_name"]

    def moved(c, i):
        if not before: return ""
        was = before.get(slugify(c))
        if was is None: return '<small class="rk-new">new</small>'
        return "" if was == i else f'<small class="rk-{"up" if was > i else "dn"}">{"▲" if was > i else "▼"} {abs(was - i)}</small>'

    head = ["#", "Employer", "Score", "Remote roles", "Share of its jobs", "State the pay", "You can live in", "Mostly"]
    row = lambda i, s, c, f: X["trow"]([f"<strong>{i}</strong>{moved(c, i)}", f'<span class="rk-co">{ava(c, "sm", max(f["cats"], key=f["cats"].get))}{co(c)}</span>',
                                        f'<span class="rk-s" style="--v:{s}"><b>{s}</b><i></i></span>', f'<span><strong>{f["kinds"]:,}</strong>' + (f' <small>in {f["remote"]:,} postings</small>' if f["remote"] > f["kinds"] * 1.15 else "") + "</span>",
                                        f'{pc(f["remote"], f["open"])}%', f'{pc(f["paid"], f["remote"])}%', e(reach_text(f, cname)), e(X["cat_name"](max(f["cats"], key=f["cats"].get)))])
    rows = [row(i, s, c, f) for i, (s, c, f, _) in enumerate(top, 1)]
    more_ = X["kmore"](f"Places 41 to {n}", X["ttable"](head, rows[40:], cls="rkt rk1")) if n > 40 else ""

    # the best of each field: the same employers and the same score; an employer needs five different remote roles in the field
    by_field = defaultdict(list)
    for s, c, f, _ in ranked:
        for k, c_ in f["cats"].items():
            if c_ >= 5: by_field[k].append((s, c, c_))
    cards = "".join(
        f'<section class="rf-c"><h3><a href="{P}/remote/{k}/">{e(X["cat_name"](k))}</a><span>{len(xs):,} employers</span></h3><ol>'
        + "".join(f'<li>{ava(c, "sm", k)}{co(c)}<span>{c_:,} remote</span></li>' for s, c, c_ in xs[:5]) + "</ol></section>"
        for k, xs in sorted(by_field.items(), key=lambda kv: -sum(x[2] for x in kv[1])) if k in X["field_pages"] and len(xs) >= 3)
    free = [(s, c, f) for s, c, f, _ in ranked if f["any"] * 4 >= f["remote"]][:12]
    s1, c1, f1, _ = top[0]
    first = ", ".join(e(c) for _, c, _, _ in top[1:3])
    month, day = X["month"], X["day"]
    lead = (f'{e(c1)} is first in {month} with {s1} points of 100: {f1["kinds"]:,} different remote roles, {pc(f1["remote"], f1["open"])}% of its openings, the pay stated in {pc(f1["paid"], f1["remote"])}% of them. '
            f"Then {first.replace(', ', ' and ', 1)}. The places come from the employers’ own open postings, not from votes, reviews or payments.")
    cells = [("Employers compared", f"{len(ranked) + left:,}", ""), (f"Roles at the {n}", f"{kinds:,}", ' class="g"'), ("State the pay", f"{pc(paid, jobs)}%", ""),
             ("Almost only remote", f"{all_remote}", "")]
    pic = ('<div class="frows rk-top">' + "".join(f'<a href="{P}/companies/{slugify(c)}/"><span>{e(c)}</span><i style="--n:{max(1, round(s / 5))}"></i><b>{s}</b></a>' for s, c, _, _ in top[:9])
           + '</div><p class="ld-n">The first nine, in points out of 100; each dot is 5</p>')
    how = ('<dl class="qa one">'
           f'<div><dt>How many different remote roles are open: up to 30 points</dt><dd>{MANY_ROLES} or more give all 30. One role posted for forty towns counts once.</dd></div>'
           "<div><dt>How much of its hiring is remote: up to 30 points</dt><dd>The share of remote jobs among everything the employer has open today.</dd></div>"
           "<div><dt>Whether it says the pay: up to 20 points</dt><dd>The share of its remote postings that state a salary or an hourly rate.</dd></div>"
           f"<div><dt>Where you may live: up to 10 points</dt><dd>All 10 when at least one remote posting in ten names no country at all, or when the postings name {MANY_COUNTRIES} countries or more.</dd></div>"
           f"<div><dt>How fresh the postings are: up to 10 points</dt><dd>The share of its remote postings that are younger than {FRESH} days.</dd></div></dl>")
    out_ = (f'<p>An employer needs {LEAST} different remote roles open today. {left:,} employers with enough postings are not in the comparison: recruiters who hire for clients, sales agencies that look for self-employed agents, employers whose remote postings are mostly contracts and freelance tasks, '
            "companies that take down and repost most of their list every week or put one ad up again for every town, and employers whose hiring system is offline at the moment.</p>"
            f'<p>The score says nothing about what it is like to work there. It measures what an employer offers to people who look for remote work today. <a href="{P}/methodology/">How we read the postings</a></p>')
    qa, qld = X["qa_sec"]("Questions about [[remote employers]]", [
        ("What is the best company for remote jobs right now?", f"By our count of {day}: {c1}, with {f1['kinds']:,} different remote roles open and {pc(f1['remote'], f1['open'])}% of its openings remote. Next come {top[1][1]} and {top[2][1]}. The ranking is recounted several times a day from the employers’ own postings."),
        ("Which companies hire only remote workers?", f"{all_remote} of the {n} employers here have remote jobs only, or nearly so (95% of their openings or more). Among them: " + ", ".join(c for _, c, f, _ in top if f["remote"] >= .95 * f["open"])[:260].rsplit(",", 1)[0] + ".") if all_remote >= 3 else None,
        ("Which remote companies hire in any country?", "These have remote postings that name no country: " + ", ".join(c for _, c, _ in free[:8]) + ". Read each posting all the same: some name time zones or countries further down.") if len(free) >= 4 else None,
        ("Do these companies pay to be on the list?", "No. Nobody can pay for a place. The score is arithmetic on the employers’ open postings, and the formula is on this page."),
        ("How often does the ranking change?", "The figures are recounted several times a day. The places move when employers open or close remote jobs; the arrow beside a place shows the change against the end of last month." if before else
         "The figures are recounted several times a day, and the places move when employers open or close remote jobs. From next month an arrow beside each place will show the change."),
        ("How do I find out whether a remote job is real?", "Apply on the employer’s own careers page: every job on this site links there. A real employer does not ask for money, bank details or a chat in a messenger before an interview.")],
        label="Short answers", sid="questions")
    ld = X["ld"]({"@context": "https://schema.org", "@type": "ItemList", "name": f"The {n} best companies for remote jobs, {month}", "numberOfItems": n, "itemListOrder": "https://schema.org/ItemListOrderDescending",
                  "itemListElement": [{"@type": "ListItem", "position": i, "name": c, "url": f"{FULL}/companies/{slugify(c)}/"} for i, (_, c, _, _) in enumerate(top, 1)]})
    s_ = slugify(c1)
    lab = f"Best remote employers {X['mon']}"
    code = e(f'<a href="{FULL}/remote/companies/"><img src="{FULL}/badge/remote/{s_}.svg" alt="{lab}, {SITE}" height="28"></a>')
    badge = (f'<p>Every employer among the {n} has a picture with its place today. It changes by itself. For a careers page, a footer or a post:</p>'
             f'<p><img src="{P}/badge/remote/{s_}.svg" alt="{e(lab)}: number 1, {e(c1)}" width="{X["badge_w"](lab, f"#1 of {n}")}" height="28" loading="lazy"></p><pre><code>{code}</code></pre>'
             f'<p class="note">This is the one of {e(c1)}. For another employer replace <code>{e(s_)}</code> with the last part of the address of its page on this site.</p>')
    body = (X["hub_head"]((("Remote jobs", "remote/"), ("Best companies", "")), f'The {n} best companies for <span class="hl">remote jobs</span>', lead, cells, pic)
            + section(f"The [[{n} employers]], {month}", X["ttable"](head, rows[:40], cls="rkt rk1") + more_, ("remote/", "All remote jobs"), sid="ranking", label="The ranking",
                      sub="A remote role posted for many towns counts once.")
            + (section("The best [[in each field]]", f'<div class="rf">{cards}</div>', sid="fields", label="By field", sub="The same score; an employer needs five remote jobs in the field.") if cards else "")
            + (section("Hire [[in any country]]", '<ul class="tiles">' + "".join(X["tile"](f"companies/{slugify(c)}/", c, f["any"], True) for _, c, f in free) + "</ul>", ("work-from-anywhere/", "All such jobs"), sid="anywhere",
                       label="No country named", sub="The number is their remote postings that name no country.") if len(free) >= 4 else "")
            + section("How the score [[is counted]]", f'<div class="ktwo"><div>{how}</div><div class="oknow"><h3>Who is not here</h3>{out_}</div></div>', sid="score", label="The method")
            + qa + section("For the [[employers on the list]]", badge, sid="badge", label="A badge")
            + X["cite"]("remote/companies/", f"The {n} best companies for remote jobs, {month}",
                        f"{c1}, {top[1][1]} and {top[2][1]} are the best companies for remote jobs in {month}, by a count of the open postings of {len(ranked) + left:,} employers.")
            + f'<p class="note">Related: <a href="{P}/insights/companies-hiring-remotely/">who has the most remote jobs</a>, <a href="{P}/how-many-jobs-are-remote/">how many jobs are remote</a>, '
              f'<a href="{P}/insights/highest-paying-remote-jobs/">the best paid remote jobs</a>, <a href="{P}/remote/map/">remote jobs on the world map</a>.</p>')
    title = f"{n} Best Companies for Remote Jobs, Hiring Now ({X['mon']})"
    X["page"]("remote/companies/", title if len(title) + len(SITE) > 57 else f"{title} | {SITE}",
              f"{c1}, {top[1][1]}, {top[2][1]} and {n - 3} more, ranked by their own open postings: {kinds:,} different remote roles, who states the pay, who hires in any country. Recounted daily.", body, head=ld + qld, cls="hub dh rkp")
    for i, (_, c, _, _) in enumerate(top, 1):
        X["write"](f"badge/remote/{slugify(c)}.svg", X["badge_svg"](lab, f"#{i} of {n}"), sitemap=False)
    return {slugify(c): i for i, (_, c, _, _) in enumerate(top, 1)}


# ---- /how-many-jobs-are-remote/ ------------------------------------------------------------------------------------------------------------------
# What others count, read on their own pages on 22 Dec 2026. Each line: who, the figure, what it counts, the address.
OTHERS = (
    ("CodeSignal", "5%", "of about 81 million postings worldwide that name a location, May 15 to December 4, 2026", "https://codesignal.com/blog/late-2026-hiring-trends/"),
    ("Robert Half", "4%", "fully remote among US postings for the professional jobs it recruits for, July to September 2026; another 11% are hybrid", "https://www.roberthalf.com/us/en/insights/research/remote-work-statistics-and-trends"),
    ("Federal Reserve Bank of Dallas", "9–10%", "of US postings in mid-2026 say that new employees can work from home at least one day a week, so hybrid jobs count", "https://www.dallasfed.org/research/papers/2026/wp2629"),
)
FIRST_WEEK = "2026-11-16"                 # the first Monday after the site began to read careers pages: older weeks hold only the postings that stayed open


def share_counts(active, archived, countries_of, today, monday):
    """The figures of the page. monday(day): the Monday of its week, as "2026-12-21"."""
    n, r = len(active), sum(1 for j in active if j["remote"])
    out = {"n": n, "r": r, "hybrid": sum(1 for j in active if j.get("hybrid")), "any": sum(1 for j in active if j["remote"] and j.get("anywhere"))}
    week, level, cat, country = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0, [], []]), defaultdict(lambda: [0, 0])
    this = monday(today)
    for js in (active, archived):
        for j in js:
            d = (j.get("posted") or "")[:10]
            if FIRST_WEEK <= d <= today:
                w = week[monday(d)]
                w[0] += 1; w[1] += bool(j["remote"])
    for j in active:
        rem = bool(j["remote"])
        lv = level[j["level"] or "Not said"]; lv[0] += 1; lv[1] += rem
        c = cat[j["cat"]]; c[0] += 1; c[1] += rem
        c[2 if rem else 3].append(j)
        for cc in {k for k, _ in countries_of(j.get("location") or "")}:
            x = country[cc]; x[0] += 1; x[1] += rem
    out.update(week={k: v for k, v in sorted(week.items())}, now=week.get(this, [0, 0]), level=dict(level), cat=dict(cat), country=dict(country))
    out["paid"] = (sum(1 for j in active if j["remote"] and j["salary"]), sum(1 for j in active if not j["remote"] and j["salary"]))
    return out


def share_page(X, S, months):
    """/how-many-jobs-are-remote/. S: share_counts(); months: [(name of the month, open jobs, remote jobs, whether it is still running)], the newest first."""
    e, P, FULL, SITE, section, ttable, trow = X["e"], X["P"], X["FULL"], X["SITE"], X["section"], X["ttable"], X["trow"]
    n, r, month, day = S["n"], S["r"], X["month"], X["day"]
    p1 = lambda a, b: f"{100 * a / max(1, b):.1f}%"
    week_n, week_r = S["now"] if S["now"][0] >= X["least_week"] else (0, 0)
    weeks = [(k, a, b) for k, (a, b) in S["week"].items() if a >= X["least_week"]]
    lead = (f'{r:,} of the {n:,} open jobs that employers show on their own careers pages today can be done from home. ' + (f'Another {p1(S["hybrid"], n)} are hybrid: some days at home, some in the office. ' if S["hybrid"] else "")
            + (f'Among the jobs posted this week the share is {p1(week_r, week_n)}. ' if week_n else "") + "Counted several times a day, with no survey in between.")
    cells = [("Remote", p1(r, n), ' class="g"'), ("Hybrid", p1(S["hybrid"], n), ""), ("Remote jobs open", f"{r:,}", ""), ("Name no country", f"{S['any']:,}", "")]
    pic = ""
    if len(weeks) >= 3:
        top = max(b / a for _, a, b in weeks)
        pic = ('<div class="rwk" role="img" aria-label="' + e("Remote share of new jobs by week: " + ", ".join(f"{X['fdate'](k, False)} {p1(b, a)}" for k, a, b in weeks[-10:])) + '"><p>Remote share of the jobs posted each week</p><div>'
               + "".join(f'<span title="{e(X["fdate"](k, False))}: {b:,} of {a:,} new jobs"><b>{p1(b, a)}</b><i style="--h:{round(100 * b / a / top)}%"></i><small>{e(X["fdate"](k, False))}</small></span>' for k, a, b in weeks[-7:])
               + "</div></div>")
    cat_rows = sorted(((k, a, b) for k, (a, b, _, _) in S["cat"].items() if a >= X["least_cat"] and k in X["cat_ok"]), key=lambda x: -x[2] / x[1])
    by_cat = X["bars"]([(X["cat_name"](k), b / a, p1(b, a), f"remote/{k}/" if k in X["field_pages"] else f"jobs/{k}/") for k, a, b in cat_rows])
    co_rows = sorted(((k, a, b) for k, (a, b) in S["country"].items() if a >= X["least_place"]), key=lambda x: -x[1])[:30]
    co_rows.sort(key=lambda x: -x[2] / x[1])
    place = lambda k: (f'<a href="{P}/{X["place_page"](k)}">{e(X["country_name"](k))}</a>' if X["place_page"](k) else e(X["country_name"](k)))
    by_co = ttable(["Country", "Remote", "Remote jobs", "Open jobs"], [trow([place(k), f"<strong>{p1(b, a)}</strong>", f"{b:,}", f"{a:,}"]) for k, a, b in co_rows], cls="rkt")
    lv = [(nm, *S["level"][k]) for k, nm in (("Intern", "Internships"), ("Junior", "Junior"), ("Senior", "Senior"), ("Lead", "Lead and above"), ("", "Level not named"), ("Not said", "Level not named")) if S["level"].get(k, (0, 0))[0] >= X["least_level"]]
    by_lv = X["bars"]([(nm, b / a, p1(b, a), {"Internships": "internships/", "Junior": "entry-level/"}.get(nm, "jobs/")) for nm, a, b in lv])
    pay = []
    for k, (a, b, rem_, on_) in S["cat"].items():
        if k not in X["cat_ok"]: continue
        rem_, on_ = X["posted_pay"](rem_), X["posted_pay"](on_)        # hourly rates count too, or the shops' managers would stand for the shops
        if rem_.n >= 30 and on_.n >= 30: pay.append((k, rem_.med, on_.med, rem_.n))
    pay.sort(key=lambda x: -x[3])
    m = X["money"]
    pay_t = ttable(["Field", "Remote", "Not remote", "Difference"], [trow([e(X["cat_name"](k)), f"<strong>{m(a)}</strong>", m(b), f"{100 * (a - b) / b:+.0f}%"]) for k, a, b, _ in pay[:14]], cls="rkt")
    higher = sum(1 for _, a, b, _ in pay if a > b)
    mo = ttable(["Month", "Remote", "Remote jobs", "Open jobs"], [trow([f'<a href="{P}/reports/{k}/">{e(nm)}</a>' + (" <small>so far</small>" if runs else ""), f"<strong>{p1(b, a)}</strong>", f"{b:,}", f"{a:,}"]) for k, nm, a, b, runs in months], cls="rkt")
    ot = ttable(["Who", "Remote", "What it counts"], [trow([f"<strong>{e(SITE)}</strong>", f"<strong>{p1(r, n)}</strong>", f"of all jobs open today at {X['employers']:,} employers whose careers pages we read, in every country; hybrid jobs are not counted"])]
                + [trow([f'<a href="{e(u)}" rel="nofollow noopener" target="_blank">{e(w)}</a>', e(v), e(t)]) for w, v, t, u in OTHERS], cls="rkt rk-ot")
    hi, lo = cat_rows[:3], cat_rows[-3:]
    nm_ = lambda xs: ", ".join(f"{X['cat_name'](k).lower() if not X['cat_name'](k).split()[0].isupper() else X['cat_name'](k)} ({p1(b, a)})" for k, a, b in xs)
    us = S["country"].get("US")
    paid_r, paid_o = S["paid"]
    qa, qld = X["qa_sec"]("Questions about the [[share of remote jobs]]", [
        (f"What percentage of jobs are remote in {month}?", f"{p1(r, n)} of the open jobs we read, {r:,} of {n:,} on {day}. " + (f"In the United States it is {p1(us[1], us[0])}. " if us and us[0] >= X["least_place"] else "") + "Hybrid jobs are not in this figure" + (f"; they are another {p1(S['hybrid'], n)}." if S["hybrid"] else ".")),
        ("Why do other sources give 4% or 10%?", "They count something else. One takes US postings for office professions, another every posting in the world that names a location, a third counts a job as remote when it allows one day a week at home. The table on this page names what each of them counts."),
        ("Which kinds of work are remote most often?", f"Today: {nm_(hi)}. Least often: {nm_(lo)}.") if len(cat_rows) >= 8 else None,
        ("Are remote jobs disappearing?", f"The share among new postings is the figure to watch, because old postings change it slowly. In the last full week it was {p1(weeks[-2][2], weeks[-2][1])}; in the week of {X['fdate'](weeks[0][0])}, the first we counted, {p1(weeks[0][2], weeks[0][1])}.") if len(weeks) >= 4 else None,
        ("Do remote jobs pay less?", f"In {higher} of the {len(pay)} fields we can compare, the middle advertised pay of remote jobs is higher than that of jobs on site. It is not the same work, though: remote jobs hold more senior and more software roles.") if len(pay) >= 5 else None,
        ("Do remote jobs state the pay more often?", f"{p1(paid_r, r)} of remote jobs state it, against {p1(paid_o, n - r)} of the others.") if r >= 100 else None],
        label="Short answers", sid="questions")
    csv = "group,name,open_jobs,remote_jobs,remote_share_percent\n" + "".join(f'{g},"{nm}",{a},{b},{100 * b / max(1, a):.2f}\n' for g, nm, a, b in
        [("all", "All open jobs", n, r)] + [("month", nm, a, b) for _, nm, a, b, _ in months] + [("week of posting", k, a, b) for k, a, b in weeks]
        + [("field", X["cat_name"](k), a, b) for k, a, b in cat_rows] + [("country", X["country_name"](k), a, b) for k, a, b in co_rows] + [("level", nm, a, b) for nm, a, b in lv])
    X["write"]("data/remote-share.csv", csv, sitemap=False)
    path = "how-many-jobs-are-remote/"
    ld = X["ld"]({"@context": "https://schema.org", "@type": "Dataset", "name": f"Share of remote jobs among open jobs, {month}", "description": f"How many open jobs are remote, by month, week of posting, field, country and level, counted from the careers pages of {X['employers']:,} employers.",
                  "url": f"{FULL}/{path}", "dateModified": X["today"], "creator": {"@type": "Organization", "name": SITE, "url": FULL + "/"}, "isAccessibleForFree": True, "license": "https://creativecommons.org/licenses/by/4.0/",
                  "temporalCoverage": f"{FIRST_WEEK}/{X['today']}", "spatialCoverage": {"@type": "Place", "name": "Worldwide"}, "variableMeasured": ["share of remote jobs", "number of remote jobs", "number of open jobs"],
                  "keywords": ["remote jobs", "remote work", "job postings", "hybrid work"], "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{FULL}/data/remote-share.csv"}]})
    body = (X["hub_head"]((("Remote jobs", "remote/"), ("How many jobs are remote", "")), f'How many jobs are remote? <span class="hl">{p1(r, n)}</span> in {month}', lead, cells, pic)
            + section("Why others say [[4% or 10%]]", ot + '<p class="note">Their figures were read on their own pages on December 22, 2026.</p>', sid="others", label="Side by side", sub="Each count is right about what it counts.")
            + section("Which work is [[remote most often]]", by_cat, ("remote/", "All remote jobs"), sid="fields", label="By field", sub="Remote jobs among all open jobs of the field; a name opens its remote jobs.")
            + (section("Which countries offer [[the most remote work]]", by_co, ("remote/map/", "On the world map"), sid="countries", label="By country", sub=f"Countries with {X['least_place']:,} open jobs or more here.") if len(co_rows) >= 4 else "")
            + (section("Who gets to [[work from home]]", by_lv, ("remote/entry-level/", "Remote jobs for beginners") if X["has"]("remote/entry-level/") else None, sid="levels", label="By level", sub="The level as the posting or its title names it.") if len(lv) >= 3 else "")
            + (section("Remote and on-site pay, [[field by field]]", pay_t + '<p class="note">The middle of the pay that postings state, in US dollars a year, an hourly rate counted at 2,080 hours; fields with 30 such postings on each side.</p>', ("salaries/", "Salary data"), sid="pay", label="Pay") if len(pay) >= 4 else "")
            + section("The share, [[month by month]]", mo + '<p class="note">We began to read careers pages in November 2026. A month’s figure stops changing on its last day.</p>', ("reports/", "Monthly reports"), sid="months", label="The record")
            + section("How we [[count]]", f'<div class="ktwo"><div><p>A job is remote here when the employer’s own hiring system or the location line says so, and the text of the posting does not ask for days in the office. Such jobs count as hybrid.</p>'
                      f'<p>The {n:,} jobs are the ones open today at {X["employers"]:,} employers. A role posted in several towns counts as many times as the employer shows it.</p></div><div class="oknow"><h3>What this is not</h3><p>It is not a survey of all employers. Small firms without a careers page and employers whose '
                      f'pages we cannot read are missing, so a national statistic will differ.</p><p>The figures are free to use with a link: <a href="{P}/data/remote-share.csv">the table as CSV</a>. <a href="{P}/methodology/">How we read postings</a></p></div></div>', sid="method", label="The method")
            + qa + X["cite"](path, f"How many jobs are remote, {month}", f"{p1(r, n)} of {n:,} open jobs were remote on {day}, by a count of the careers pages of {X['employers']:,} employers.")
            + f'<p class="note">Related: ' + (f'<a href="{P}/remote/companies/">the best companies for remote jobs</a>, ' if X["has"]("remote/companies/") else "") + f'<a href="{P}/hybrid/">hybrid jobs</a>, <a href="{P}/reports/">monthly hiring reports</a>, <a href="{P}/how-long-job-postings-stay-open/">how long postings stay open</a>.</p>')
    X["page"](path, f"How Many Jobs Are Remote? {p1(r, n)} in {month}", f"{p1(r, n)} of {n:,} open jobs are remote in {month}: {r:,} jobs. By field, country, level and week, remote and on-site pay, and why other counts say 4% or 10%.", body, head=ld + qld, cls="hub dh rkp")


def _checks():
    towns = {"austin, tx, usa", "miami, fl, usa", "texas", "tx", "austin", "san francisco, ca", "berlin", "united states"}
    at = lambda s: s.strip().lower() in towns
    assert kind("Software Engineer, AI Data - Austin, TX, USA", at) == kind("Software Engineer, AI Data - Miami, FL, USA", at) == "software engineer, ai data"
    assert kind("Staff Psychiatrist, Texas", at) == "staff psychiatrist" and kind("Therapist, Austin, TX", at) == "therapist"
    assert kind("Account Executive (Remote, US)", at) == "account executive" and kind("Software Engineer (Go), Security Platform: Secrets Manager", at) == "software engineer (go), security platform: secrets manager"
    assert kind("Product Manager - Payments", at) == "product manager - payments" and kind("Remote", at) == "remote"
    job = lambda t, rem=True, pay="", loc="United States", any_=False, posted="2026-12-20", cat="engineering", et="Full-time": {"etype": et, "title": t, "remote": rem, "salary": pay, "location": loc, "anywhere": any_, "posted": posted, "cat": cat, "level": "", "usd": None}
    cc = lambda loc: [("US", "United States")] if "States" in loc else []
    good = [job(f"Role {i}", pay="$100K - $120K") for i in range(20)]
    town = [job(f"Nurse - {t}") for t in ("Austin", "Berlin", "Texas") * 10]
    few = [job(f"Role {i}") for i in range(9)] + [job("Cook", rem=False)] * 30
    tasks = [job(f"Reviewer {i}", et="Contract") for i in range(15)]
    out, left = rank({"Good": good, "Town": town, "Few": few, "Agency": list(good), "Tasks": tasks}, lambda c: c != "Agency", at, cc, "2026-10-23")
    assert [c for _, c, _, _ in out] == ["Good"] and left == 2 and out[0][2]["kinds"] == 20
    p = out[0][3]
    assert p["share"] == 30 and p["pay"] == 20 and p["fresh"] == 10 and round(p["reach"], 2) == 1.25 and 0 < p["roles"] < 30
    assert reach_text(out[0][2], {"US": "United States"}.get) == "United States" and reach_text({"any": 1, "remote": 5, "cc": {"US"}}, str) == "Any country"
    assert sum(w for _, w in WEIGHTS) == 100
    s = share_counts(good + [job("Cook", rem=False)], [job("Old", posted="2026-11-20")], cc, "2026-12-22", lambda d: "2026-12-21" if d >= "2026-12-21" else "2026-11-16")
    assert s["n"] == 21 and s["r"] == 20 and s["country"]["US"] == [21, 20] and s["week"]["2026-11-16"][0] == 22


if __name__ == "__main__":
    _checks()
    print("remote_pages.py: all checks passed")
