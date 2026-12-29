"""/insights/hiring-systems/ (25 Dec 2026): which hiring systems our server could read in the last day, and which one an employer's careers
page runs on.

Why: in the week iCIMS was offline its page became the one that AI assistants quoted most, and people asked search engines "is it down".
A careers page that does not open looks like a fault of one's own browser; in truth hundreds of employers' pages fail together, with the
system behind them.

What the page may say. Our server reads job lists; it does not open application pages. So a system is "read" or "not read", with the hour of
the last reading, and "offline" stands only where the company behind the system has said so itself (outages.json). Every figure is counted
from the open jobs and from the server's own readings (build.READ_AT, DOWN, BACK). The addresses were read off 985,000 open jobs on
25 Dec 2026; the companies' own status pages were each opened the same day."""
import datetime
import json
from collections import Counter, namedtuple
from pathlib import Path

PATH = "insights/hiring-systems/"
FRESH = 24 * 3600                    # a system read within this time counts as read
# system: (its addresses: a host and everything under it, or after "~" a pattern for the whole host; how such an address looks; its public status page)
SYSTEMS = {
    "workday": (("myworkdayjobs.com", "myworkdaysite.com"), "company.wd1.myworkdayjobs.com", ""),
    "icims": (("icims.com",), "careers-company.icims.com", "https://icimsstatuspage.statuspage.io/"),
    "greenhouse": (("greenhouse.io",), "job-boards.greenhouse.io/company", "https://status.greenhouse.io/"),
    "paylocity": (("recruiting.paylocity.com",), "recruiting.paylocity.com", ""),
    "jazzhr": (("applytojob.com",), "company.applytojob.com", "https://status.jazzhr.com/"),
    "ashby": (("jobs.ashbyhq.com",), "jobs.ashbyhq.com/company", "https://status.ashbyhq.com/"),
    "bamboohr": (("bamboohr.com",), "company.bamboohr.com/careers", "https://status.bamboohr.com/"),
    "workable": (("workable.com",), "apply.workable.com/company", "https://status.workable.com/"),
    "breezy": (("breezy.hr",), "company.breezy.hr", "https://status.breezy.hr/"),
    "rippling": (("ats.rippling.com",), "ats.rippling.com/company", "https://status.rippling.com/"),
    "smartrecruiters": (("smartrecruiters.com",), "jobs.smartrecruiters.com/company", "https://status.smartrecruiters.com/"),
    "usajobs": (("usajobs.gov",), "usajobs.gov/job", ""),
    "lever": (("lever.co",), "jobs.lever.co/company", "https://status.lever.co/"),
    "oracle": ((r"~\.fa\.([a-z0-9-]+\.)*oraclecloud\.com$",), "company.fa.us2.oraclecloud.com", "https://saasstatus.oracle.com/"),
    "pinpoint": (("pinpointhq.com",), "company.pinpointhq.com", ""),
    "gem": (("jobs.gem.com",), "jobs.gem.com/company", "https://status.gem.com/"),
    "taleo": (("taleo.net",), "company.taleo.net", ""),
    "trakstar": (("hire.trakstar.com",), "company.hire.trakstar.com", ""),
    "phenom": ((), "the employer’s own address", "https://status.phenom.com/"),
    "recruitee": (("recruitee.com",), "company.recruitee.com", "https://status.tellent.com/"),
    "personio": (("jobs.personio.com", "jobs.personio.de"), "company.jobs.personio.com", "https://status.personio.de/"),
    "teamtailor": (("teamtailor.com",), "company.teamtailor.com", "https://status.teamtailor.com/"),
}
NAMES = {"icims": "iCIMS", "usajobs": "USAJOBS", "breezy": "Breezy HR", "oracle": "Oracle Recruiting"}          # where build.SOURCE_NAME has another form or none
# systems we do not read: the box can still name them, and says that we cannot tell whether they are up
OTHERS = {"SAP SuccessFactors": ("successfactors.com", "successfactors.eu", "sapsf.com"), "ADP": ("workforcenow.adp.com", "myjobs.adp.com", "recruiting.adp.com"), "UKG": ("ultipro.com", "ukg.net"),
          "Dayforce": ("dayforcehcm.com",), "Paycom": ("paycomonline.net",), "Paycor": ("recruitingbypaycor.com",), "Jobvite": ("jobvite.com",), "Avature": ("avature.net",),
          "Eightfold": ("eightfold.ai",), "NEOGOV": ("governmentjobs.com",), "Zoho Recruit": ("zohorecruit.com",), "ApplicantPro": ("applicantpro.com",), "Cornerstone": ("csod.com",),
          "ClearCompany": ("clearcompany.com",)}
# D: every system we know, with its state in this build (s: off, back, on or ""), a: announced by the company behind it; O: the others; A: when the
# server said all this. A later answer of the server is read whole first; then it changes the row, the count, the dated sentence and the shown answer together, or nothing.
JS = """(function(){var D=%s,O=%s,P=%s,A=%s,$=function(i){return document.getElementById(i)},f=$('hsf'),q=$('hsq'),o=$('hso');
function host(t){t=t.trim();if(!t||/\\s/.test(t))return'';if(/^\\/\\//.test(t))t='https:'+t;else if(!/^[a-z][a-z0-9+.-]*:\\/\\//i.test(t))t='https://'+t;
try{var u=new URL(t)}catch(x){return''}if(!/^https?:$/.test(u.protocol)||u.username||u.password)return'';
var h=u.hostname.toLowerCase().replace(/\\.+$/,'');return /^[a-z0-9-]+(\\.[a-z0-9-]+)+$/.test(h)&&/[a-z]{2}$/.test(h)?h:''}
function runs(h,xs){return xs.some(function(x){return x.charAt(0)==='~'?new RegExp(x.slice(1)).test(h):h===x||h.slice(-x.length-1)==='.'+x})}
function say(h,a,k){o.hidden=false;o.textContent='';var b=document.createElement('b');b.textContent=h;o.appendChild(b);o.appendChild(document.createTextNode(' '+a));
if(k&&$('s-'+k)){var l=document.createElement('a');l.href='#s-'+k;l.textContent='See its line';o.appendChild(document.createTextNode(' '));o.appendChild(l)}}
function look(){var h=host(q.value),k,d;if(!q.value.trim()){o.hidden=true;return}
if(!h){say('That is not a web address.','Copy it from the address bar, for example jobs.lever.co/company.');return}
for(k in D)if(runs(h,D[k].h)){d=D[k];say('It runs on '+d.n+'.',d.s==='off'?(d.a?d.n+' is offline, by its own announcement. Save the job and come back when it answers again.':'Our server cannot reach '+d.n+' at the moment, so this page may not open for you either. Save the job and try again later.')
:d.s==='back'?d.n+' is coming back, employer by employer. If this page does not open yet, try again in a few hours.'
:d.s==='on'?'Our server read job lists on '+d.n+' in the last 24 hours. If only this page does not open, the posting may be closed, or its address may have changed.':'We have too few readings of it from the last 24 hours to say whether it is up.',k);return}
for(k in O)if(runs(h,O[k])){say('It runs on '+k+'.','We do not read this system, so we cannot say whether it is up. Open the page of another employer on it: if that one opens, only this employer’s page has a problem.');return}
say('This is the employer’s own address, or a system we do not know.','Press Apply on the job and look at the address that opens then: it often names the hiring system.')}
f.addEventListener('submit',function(e){e.preventDefault();look()});q.addEventListener('input',function(){if(!q.value.trim())o.hidden=true});q.addEventListener('paste',function(){setTimeout(look,0)});
var M='January February March April May June July August September October November December'.split(' '),z=function(n){return(n<10?'0':'')+n};
function day(t){var d=new Date(t*1e3);return M[d.getUTCMonth()]+' '+d.getUTCDate()}
function at(t){var d=new Date(t*1e3);return M[d.getUTCMonth()].slice(0,3)+' '+d.getUTCDate()+', '+z(d.getUTCHours())+':'+z(d.getUTCMinutes())+' UTC'}
function ok(t){return typeof t==='number'&&t>16e8&&t<1e10}
if(window.fetch)fetch(P+'/api/latest?down=1',{cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(x){
if(!x||!ok(x.at)||x.at<A||!x.down||!x.back)return;var off=[],put=[],now={},k,d,s,t;
for(k in D){d=D[k];s=d.s;t=0;if(k in x.down){if(!ok(t=x.down[k]))return;s='off'}else if(s==='off'){if(!ok(t=x.back[k]))return;s='back'}
now[k]=s;if(!$('s-'+k))continue;if(s==='off')off.push(d.n);if(s!==d.s)put.push([$('s-'+k),$('c-'+k),s,s==='off'?'Not reached':'Coming back',s==='off'?'last read '+day(t):'since '+at(t)])}
t=at(x.at);s=off.length?(off.length<2?off[0]+' is':off.slice(0,-1).join(', ')+' and '+off[off.length-1]+' are')+' offline or cannot be reached':'no system is known to be offline';
put.forEach(function(p){var h=p[0].querySelector('.hs');h.className=p[1].className='hs '+p[2];h.textContent=p[3];p[0].querySelector('.hst').textContent=p[4]});
for(k in now)D[k].s=now[k];$('hsw').textContent=t;if(put.length){$('hsn').textContent=off.length;$('hsk').textContent=s}
if(!o.hidden)look()}).catch(function(){})})();"""
# sole: employers whose every open job runs on this system; of them fresh were read in the last 24 hours, and since: since the system came back
Row = namedtuple("Row", "ats name jobs employers big at state fresh sole since")


def name_of(b, a):
    return NAMES.get(a) or b.SOURCE_NAME.get(a, a.title())


def own_hosts(b):
    """Employers' own addresses that a system runs, from our source files (Phenom gives an employer no address of its own)."""
    f = Path(b.ROOT) / "sources_phenom.json"
    return {"phenom": sorted({s["token"].split("/")[0] for s in json.loads(f.read_text(encoding="utf-8"))})} if f.exists() else {}


def asked(b):
    """When the server said what it had read, in seconds since 1970."""
    return b.DOWN_ASKED[0] if b.DOWN_ASKED and b.DOWN_ASKED[0] else b.NOW


def count(b, active):
    """[Row], the system with the most open jobs first. state: off (the server cannot reach it), back (it answers again, a tenth of its employers or more
    have not been read since), on (read in the last 24 hours) or "" (too few readings to say).

    The server notes its readings by employer, not by system: an employer with jobs in two systems says nothing about either, and one
    reading alone could still belong to an empty board elsewhere, so "on" takes three employers, or all where there are fewer."""
    jobs, by, of = Counter(), {}, {}
    for j in active:
        a = str(j.get("id") or "").split("-", 1)[0]
        of.setdefault(j["company"], set()).add(a)
        if a in SYSTEMS: jobs[a] += 1; by.setdefault(a, Counter())[j["company"]] += 1
    now, out = asked(b), []
    for a, n in jobs.most_common():
        back = b.BACK.get(a) or 0
        if not 0 <= now - back < b.BACK_DAYS * 86400: back = 0
        ats = sorted((b.READ_AT.get(c) or 0 for c in by[a] if len(of[c]) == 1), reverse=True)
        fresh, since = sum(1 for t in ats if t > max(now - FRESH, back)), sum(1 for t in ats if back and t > back)
        state = "off" if a in b.DOWN else "back" if back and since < .9 * len(ats) else "on" if ats and fresh >= min(3, len(ats)) else ""
        out.append(Row(a, name_of(b, a), n, len(by[a]), [c for c, _ in by[a].most_common(12) if b.name_weight(c) > 0][:3], ats[0] if ats else 0, state, fresh, len(ats), since))
    return out


def utc(t):
    d = datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
    return f"{d.strftime('%b')} {d.day}, {d.strftime('%H:%M')} UTC"


def day(t):
    d = datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
    return f"{d.strftime('%B')} {d.day}"


def lands(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def page(b, active, written=()):
    """Writes the page; False when there is nothing to say (no reading of the server in this build, or few systems). written: the systems whose
    outage has a page of its own in this build."""
    rows, e, P = count(b, active), b.e, b.P
    if len(rows) < 5 or not any(r.state == "on" for r in rows): return False
    off, on, now = [r for r in rows if r.state == "off"], [r for r in rows if r.state == "on"], asked(b)
    n_on, n_off, looked = len(on), len(off), utc(now)
    told = {a: o for a, o in ((a, b.announced(a)) for a in b.DOWN) if o}          # offline by its own announcement
    since = lambda o: datetime.datetime.fromisoformat(o["since"].replace("Z", "+00:00"))

    def state(r):
        if r.state == "off":
            return (f'<span class="hs off">Offline</span><small class="hst">since {day(since(told[r.ats]).timestamp())}, it says</small>' if r.ats in told else
                    f'<span class="hs off">Not reached</span><small class="hst">last read {day(b.DOWN[r.ats])}</small>')
        if r.state == "back": return f'<span class="hs back">Coming back</span><small class="hst">{r.since:,} of {r.sole:,} employers read since {utc(b.BACK[r.ats])}</small>'
        if r.state == "on": return f'<span class="hs on">Read</span><small class="hst">last {utc(r.at)}</small>'
        return f'<span class="hs">Too few readings</span><small class="hst">{"last one " + utc(r.at) if r.at else "we cannot say"}</small>'

    def row(r):
        out_ = b.OUTAGES[r.ats]["page"] if r.ats in written and r.state in ("off", "back") else ""
        st = SYSTEMS[r.ats][2]
        return (f'<tr id="s-{r.ats}"><td><b>{e(r.name)}</b><small>{", ".join(f"""<a href="{P}/companies/{b.slugify(c)}/">{e(c)}</a>""" for c in r.big)}</small></td>'
                f'<td>{state(r)}{f"""<small><a href="{P}/{out_}">Who is affected</a></small>""" if out_ else ""}</td>'
                f'<td><code>{e(SYSTEMS[r.ats][1])}</code></td><td data-l="Employers">{r.employers:,}</td><td data-l="Open jobs">{r.jobs:,}</td><td>'
                + (f'<a href="{e(st)}" rel="nofollow noopener" target="_blank">Status page</a>' if st else '<span class="nst">—</span>') + "</td></tr>")
    chips = '<ul class="hsys">' + "".join(f'<li><a href="#s-{r.ats}"><i class="hs {r.state}" id="c-{r.ats}"></i>{e(r.name)}</a></li>' for r in rows) + "</ul>"
    table = ('<div class="tablewrap"><table class="hst-t"><thead><tr><th>Hiring system</th><th>Our last reading</th><th>Its addresses look like</th><th>Employers we read</th><th>Their open jobs</th><th>Its own word</th></tr></thead><tbody>'
             + "".join(map(row, rows)) + "</tbody></table></div>"
             f'<p class="note hsl"><span class="hs on">Read</span> our server read job lists there in the 24 hours before {looked}. <span class="hs off">Offline or not reached</span> the company behind the system says it is offline, or our server cannot find its addresses. '
             '<span class="hs">Too few readings</span> we cannot say.</p>'
             '<p class="note">We read job lists, not application forms, so a form can fail while the list opens. The employers and jobs are those this site follows, not the system’s share of the market. Small systems and employers’ own sites are left out. '
             'A dash: we know of no status page open to the public.</p>')
    lis = lambda xs: "".join(f'<li><b>{e(t_)}{"" if t_.endswith("?") else "."}</b> {e(x_)}</li>' for t_, x_ in xs)
    steps = [("Read the address", "It often names the hiring system: jobs.lever.co is Lever, company.applytojob.com is JazzHR. The box at the top does it for you."),
             ("See whether the whole system is offline", "If the table says so, save the job and come back to it later."),
             ("Open another employer on the same system", "If that page opens, the problem is likely with this one employer: the posting may be closed, or its address may have changed."),
             ("Look for the job by its title", "Search the title on the employer’s careers page. The job’s page on this site says on which day we last found it on the employer’s list."),
             ("You cannot sign in?", "Workday sign-ins can be separate for different employers. Try signing in or resetting your password on this careers site."),
             ("The deadline is today?", "Take a screenshot that shows the time and the address, and write to the recruiting team through the contact page of the employer’s website.")]
    by = {r.ats: r for r in rows}

    def down_q(a):
        r = by.get(a)
        if not r or not r.state: return None
        if r.state == "off":
            o = b.OUTAGES.get(a) or {}
            said = (f"Yes, as of {looked}. {r.name} says it has been offline since {day(since(o).timestamp())}. {o.get('back_text', '') + ' ' if b.TODAY <= (o.get('back') or '') else ''}" if a in told else
                    f"It may be. As of {looked} our server could not reach it; the last job list we read there was on {day(b.DOWN[a])}. ")
        elif r.state == "back": said = f"It is coming back. As of {looked} our server had read {r.since:,} of {r.sole:,} employers there since it answered again on {utc(b.BACK[a])}. "
        else: said = f"Not that we can see: our server last read a job list there on {utc(r.at)}. The page of one employer can still fail on its own. "
        return f"Is {r.name} down right now?", said + f"We follow {r.employers:,} employers whose jobs are on it."
    qa = [down_q(a) for a in ("workday", "icims", "greenhouse", "paylocity", "lever")] + [
        ("How can I tell which hiring system a company uses?", "Open one of its jobs, press Apply and read the address. myworkdayjobs.com is Workday, icims.com is iCIMS, greenhouse.io is Greenhouse, lever.co is Lever, ashbyhq.com is Ashby, "
         "applytojob.com is JazzHR and taleo.net is Taleo."),
        ("Does an outage mean that the job is closed?", "An outage alone doesn’t tell us whether the job is still open. Check the listing again when the site returns."),
        ("Why does Workday ask me for a new account?", "Workday sign-ins can be separate for different employers. Try signing in or resetting your password on this careers site, and create an account there if it does not know you."),
        ("How do you tell an outage from one broken page?", "When none of a system’s employers could be read for two hours, our server checks whether the addresses it reads there still exist. If none does, the table says that we cannot reach the system. "
         "It says “offline” only when the company behind the system has said so itself. A system that fails in another way keeps its addresses; then the time of our last reading grows old.")]
    qh, qld = b.qa_sec("Questions about [[careers pages that do not open]]", qa, label="Short answers", sid="questions")
    names = lambda rs: lands([r.name for r in rs])
    n_told = [r for r in off if r.ats in told]; n_dark = [r for r in off if r.ats not in told]
    dark = "; ".join(x for x in ((f"{names(n_told)} {'is' if len(n_told) == 1 else 'are'} offline, by {'its' if len(n_told) == 1 else 'their'} own announcement" if n_told else ""),
                                 (f"our server cannot reach {names(n_dark)}" if n_dark else "")) if x) or "no system is known to be offline"
    lead = ("Most careers pages are run by a few hiring systems. When one of them fails, hundreds of employers’ pages stop opening together, and it looks like a fault of your browser. "
            f'Our server reads job lists on these systems all day: in the 24 hours before {looked} it read {n_on} of the {len(rows)}. As of <span id="hsw">{looked}</span>, <span id="hsk">{e(dark)}</span>.')
    cells = [("Systems we read", f"{len(rows)}", ""), ("Read in 24 hours", f"{n_on}", ""), ("Offline or not reached", f'<span id="hsn">{n_off}</span>', "")]
    box = ('<form class="hsf" id="hsf" role="search"><label for="hsq">Paste the address of a careers page</label><span><input type="text" id="hsq" inputmode="url" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="company.wd1.myworkdayjobs.com/…">'
           '<button class="btn primary">Which system is it?</button></span><p class="hso" id="hso" role="status" hidden></p></form>')
    others = [r.name for r in on][:2]
    desc = ((f"{names(n_told)} {'is' if len(n_told) == 1 else 'are'} offline. " if n_told else f"We cannot reach {names(n_dark)}. " if n_dark else "")
            + f"{', '.join(others)} and {n_on - len(others)} more hiring systems were read in the last 24 hours. Paste an address to see which system a careers page runs on.")
    title = f"Is {lands([r.name for r in off][:1] + ['Workday'] if off and off[0].ats != 'workday' else ['Workday', 'iCIMS']).replace(' and ', ' or ')} Down? {len(rows)} Hiring Systems, Checked"
    own = own_hosts(b)
    known = {a: {"n": name_of(b, a), "h": list(SYSTEMS[a][0]) + own.get(a, []), "s": by[a].state if a in by else "", "a": int(a in told)} for a in SYSTEMS}
    js = JS % tuple(json.dumps(x, ensure_ascii=False).replace("</", "<\\/") for x in (known, OTHERS, P, int(now)))
    past = [(a, b.OUTAGES[a]) for a in written if (b.OUTAGES.get(a) or {}).get("since")]
    b.page(PATH, title, desc,
           b.hub_head((("Insights", "insights/"), ("Hiring systems", "")), 'Careers page not opening? <span class="hl">See which hiring system</span> is down', lead, cells, chips, box)
           + b.section("Every system [[we read]], and when we last read it", table, sid="systems", label=f"As of {looked}")
           + b.section("A careers page does not open: [[what to check]]", f'<ol class="steps wide">{lis(steps)}</ol>', sid="check", label="For applicants")
           + (b.section("Outages [[on record]]", '<ul class="olast">' + "".join(
               f'<li><a href="{P}/{o["page"]}">{e(name_of(b, a))}, from {since(o).strftime("%B")} {since(o).day}, {since(o).year}</a>: {"still offline as of " + looked if a in b.DOWN else "coming back" if by.get(a) and by[a].state == "back" else "over" if by.get(a) and by[a].since else "no reading of it since"}, with the full list of employers and what happened day by day</li>'
               for a, o in past) + "</ul>", sid="record", label="The record") if past else "")
           + qh + b.cite(PATH, "Which hiring systems could be read", f"{b.SITE} read job lists on {n_on} of the {len(rows)} hiring systems it follows in the 24 hours before {looked}, {datetime.datetime.fromtimestamp(now, datetime.timezone.utc).year}.") + f"<script>{js}</script>",
           head=qld, cls="hub dh")
    return True


def _checks():
    hosts = [x for s in SYSTEMS.values() for x in s[0]] + [x for xs in OTHERS.values() for x in xs]
    assert len(hosts) == len(set(hosts))
    import re
    for a, (hs, looks, st) in SYSTEMS.items():
        h = looks.split("/")[0]
        assert not hs or any(re.search(x[1:], h) if x[0] == "~" else h == x or h.endswith("." + x) for x in hs), a
        assert not st or st.startswith("https://") and st.endswith("/"), a


_checks()
