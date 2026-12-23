"""The hours a posting offers, read from its own words: full-time, part-time, or either (24 Dec 2026).

260,000 of 890,000 open jobs named no job type: their hiring systems have no field for it, or the employer left it empty. The "Part-time" filter
and the lists of part-time jobs passed them by, though one text in six says it plainly ("Job Type: Full-Time / Part-Time", "This is a part-time
position"), and a job offered either way was listed under one of the two. collect.mend_hours() puts the answer into the record.

Only words about this job count, never "benefits for full-time employees", "including full-time or part-time status" or "convert to full-time".
The rules were set on 144 postings and checked on others that a second reader had judged without seeing the answers."""
import re
from itertools import chain

_EF, _EP = r"(?:full[\s-]*time)", r"(?:part[\s-]*time)"
_EPAIR = re.compile(r"\bF/?T\b\s*(?:/|&|,|or|and)\s*\bP/?T\b|\bP/?T\b\s*(?:/|&|,|or|and)\s*\bF/?T\b")
_EO = r"(?:contract(?:or)?(?![\w-])|temporary|fixed[\s-]term|seasonal|freelance|internship|per[\s-]?diem|prn)"
_EM = r"(?:permanent|regular|exempt|non[\s-]?exempt|salaried|hourly|w-?2|on[\s-]?site|hybrid|remote|in[\s-]?person|day|days|night|nights|evening|weekends?|shifts?|benefit(?:s|ed)?[\s-]?eligible|employee|direct hire|(?:\d{1,2}|one|two|three|four|five|six|twelve)[\s-](?:year|month)s?(?:[\s-]term)?|\d{1,2}(?:\.\d+)? ?(?:hours|hrs)(?: ?(?:/|per|a) ?(?:week|wk))?)"
_ES = r"[\s,;/|&()·•+–-]*(?:(?:and|or|to)\b[\s,;/|&()·•+–-]*)?"
# "Job Type: Full-time", "Employment Status - Regular Full Time", "Schedule: Full or Part Time"
_E_LABEL = re.compile(r"(?i)\b(?:(?:employment|job|position|work|role|worker|time|contract|engagement|employee|appointment|schedule|shift|assignment|hiring|pay|fte|class)[ _/-]?(?:type|status|schedule|category|classification|basis|class|term)|schedule|status|hours|commitment|"
                      r"type of (?:employment|position|work|job|contract)|employment|full[- ]time ?/ ?part[- ]time|(?:FT/PT|PT/FT))\s*(?:\([^)\n]{0,30}\)\s*)?[:–-]\s*\n?(?P<v>[^\n.;]{2,90})")
# a line that says nothing else: "Full-time", "Regular Full Time, Days", "Full-time or part-time"
_E_LINE = re.compile(rf"(?im)^[\s•*·-]*(?P<v>(?:(?:{_EM}|{_EF}|{_EP}|full|part|{_EO}){_ES}){{1,7}})(?:positions?|roles?|jobs?|opportunit(?:y|ies)|employment|schedule|available|hours|status|work)?[\s.!)]*$")
# "[Full Time]", "General Laborers - Service Department (Full-Time)" at the end of a line
_E_TAIL = re.compile(r"(?im)[\[(](?P<v>(?:full|part)[\s-]*time(?:\s*(?:/|&|,|and|or)\s*(?:full|part)[\s-]*time)?)[\])][\s.!]*$")
# "This is a full-time position", "We are hiring a part-time cook", "Full-time and part-time positions available"
_ENOUN = r"(?:positions?|roles?|jobs?|opportunit(?:y|ies)|openings?|schedules?|shifts?|hours|employment|availability|appointment|vacanc(?:y|ies)|contract|work)"
_E_SAYS = re.compile(rf"(?i)\b(?P<v>(?:(?:full|part)[\s-]*(?:time)?{_ES}(?:full|part)[\s-]*time|(?:full|part)[\s-]*time|FT ?/ ?PT|PT ?/ ?FT))\b(?:,?\s*\(?{_EM}\)?){{0,4}},?\s+(?:[\w/&-]+\s+){{0,3}}?{_ENOUN}\b")
_E_SEEK = re.compile(rf"(?i)\b(?:(?:is|are)\s+(?:now\s+|currently\s+|actively\s+)?(?:seeking|hiring|looking for|recruiting(?: for)?)|seeks|we need|join (?:us|our team) as)\s+(?:an?\s+|for\s+)?(?:[\w'’-]+,?\s+){{0,4}}?(?P<v>(?:full|part)[\s-]?time(?:{_ES}(?:full|part)[\s-]?time)?)\b")
_E_WHOSE = re.compile(r"(?i)\b(?:employees?|team members?|associates?|staff|colleagues|workers|teammates|caregivers|crew|equivalent|student|study|enrolled|benefits?|only|eligib\w*|status|degree|years?|experience|faculty and|other|some|our|all|many|most|any|convert\w*|transition\w*|lead(?:ing)? to|potential|possib\w+|may|if|when|prior|previous|current|for)\b")
# "(full-time, part-time, day, evening, and weekend shifts)", "FT/PT, weekdays"
_E_BOTH = re.compile(r"(?i)\b(?P<v>full[\s-]*(?:time)?\s*(?:/|&|,|\band\b|\bor\b)\s*part[\s-]*time|part[\s-]*(?:time)?\s*(?:/|&|,|\band\b|\bor\b)\s*full[\s-]*time|(?-i:FT ?/ ?PT|PT ?/ ?FT))\b")


_E_NOT = re.compile(r"(?i)\b(?:for|to|into|all|our|other|any|than|as|if|not|no|may|might|could|become|prior|previous|benefits?|eligib\w+|offer(?:s|ed)?|after|of|in|per|years?|only|on|based on|with|by|than|includ(?:es|ing)|an internship, co-op,|majority of|vs\.?|versus|e\.g\.,?)\s+(?:an?\s+|the\s+)?$")


def _e_kinds(v, short=False):
    """{"F", "P"} of the words of a label, a line or a sentence (short: "FT" and "PT" count too)."""
    v = re.sub(r"(?i)\bfull(?=[\s/&,-]*(?:and|or|&|/)[\s-]*part[\s-]*time)", "full-time", v); v = re.sub(r"(?i)\bpart(?=[\s/&,-]*(?:and|or|&|/)[\s-]*full[\s-]*time)", "part-time", v)
    if _EPAIR.search(v): return {"F", "P"}
    if short and "PT" in v: v = re.sub(r"(?i)(\d(?::\d\d)?\s*(?:[ap]\.?m\.?)?|\bnoon|\bmidnight)\s*\(?(?-i:PT)\b", r"\1", v)          # "9am-5pm PT": a time zone
    return ({"F"} if re.search(r"(?i)full[\s-]*time", v) or short and re.search(r"\bF/?T\b", v) else set()) | ({"P"} if re.search(r"(?i)part[\s-]*time", v) or short and re.search(r"\bP/?T\b", v) else set())


# "Ability to work full-time", "Full-time, in person from our London office"
_E_ABLE = re.compile(r"(?im)(?:\b(?:ability|able|availab(?:le|ility)|willing(?:ness)?|commit(?:ted|ment)?) to work (?P<v>(?:full|part)[\s-]*time)\b|^[\s•*·-]*(?P<w>(?:full|part)[\s-]*time)\s*[,|·•(–-])")
_E_FIELD = re.compile(r"(?im)^\W*full(?:[- ]time)? ?(?:/|or) ?part[- ]time(?:\W*\n+|[ \t]*:[ \t]*)(?=\W*(?:full|part)[- ]time\W*$)")          # a field's name over or before its value
# "Provide full-time services. (Part-time availability would also be considered)": either; "a fulfilling career, whether full-time or part-time" of the firm's
# clients and "has been covered part-time" of the past say nothing of this job; "Full time (Benefits-Eligible)" and "Part-Time Position" as two headings: either
_E_ALSO = re.compile(r"(?i)\b(?P<v>(?:full|part)[\s-]?time)\b[^.\n]{0,40}\b(?:(?:would|will|can|may) (?:also )?be considered|(?:is|are) also (?:available|considered|possible|an option|welcome)|also (?:available|considered|welcome))\b")
_E_ASIDE = re.compile(r"(?i)\bwhether (?:it['’]s |that['’]s )?(?:full|part)[\s-]?time or (?:full|part)[\s-]?time\b(?=[^.\n]{0,3}(?:[.\n]|$))|\b(?:historically|previously) (?:been )?[^.\n]{0,40}\bpart[\s-]?time\b")
_E_TWO = re.compile(r"(?im)^[\s•*·-]*(?P<v>(?:full|part)[\s-]*time)(?:\s*\([^)\n]{0,30}\)|\s+(?:position|role|option|schedule|track))?\s*:?\s*\n[\s•*·-]*(?:hours|schedule|commitment|availability)\b")


# "Job Type: Contract" and below it "Schedule: Full-time": a contract, whose hours are no job type (its mark and filter are "Contract", build.etype_ld)
_E_KIND = re.compile(r"(?i)\b(?:employment|job|position|contract|engagement|work(?:er)?)[ _-]?type\s*[:–-]\s*\n?[ \t]*(?P<v>[^\n.;]{2,60})")
_E_CONTRACT = re.compile(r"(?i)^\W*(?:contract(?:or)?|independent contractor|freelance(?:r)?|intern(?:ship)?|co-?op|1099)\b(?![\w-]*\s*(?:to|-)\s*(?:hire|perm))")
_E_TO = re.compile(r"(?i)\bpart[\s-]*time (?:to|transitioning to|leading to|with (?:the )?potential (?:for|to)(?: become)?) full[\s-]*time\b")          # as in a title: the job starts part-time
_E_NONE = re.compile(r"(?i)\b(?:no|not(?: an?)?|without) (?:(?:full|part)[\s-]*time)\b(?:\s+(?:positions?|roles?|jobs?|work|openings?|opportunit(?:y|ies)|hours))?(?:\s+(?:is|are))?(?:\s+(?:available|offered))?")


def hours_offered(text, title=""):
    """What a posting says of its hours: "F", "P", "FP" (it offers both), or "" when it does not say. Only its own words for this job count, never
    "benefits for full-time employees"; the title comes first. (the kinds, whether one phrase names both)."""
    ti = re.sub(r"(?i)part[\s-]*time to full[\s-]*time", "part-time", re.split(r"(?i)\b(?:potential|possib\w+|opportunity to|leading to|converting|transition\w*)\b", title)[0])
    k = _e_kinds(ti, not re.search(r"(?i)time", title)) if re.search(r"(?i)time|\bF/?T ?[/&] ?P/?T|\bP/?T ?[/&] ?F/?T|[(,/-] ?(?-i:FT|PT)\)?$", title) else set()
    if k and not re.search(r"(?i)\b(?:physical therap|\bPTA?\b.*therap|therapist)", title if not re.search(r"(?i)time", title) else ""): return "".join(sorted(k)), len(k) == 2
    low = text.lower()
    if "time" not in low and "FT" not in text and not ("PT" in text and re.search(r"(?i:type|status|schedule)\s*[:–-]\s*PT\b", text)): return "", False
    if (kinds := [m["v"] for m in _E_KIND.finditer(text)]) and all(_E_CONTRACT.match(v) and not _e_kinds(v, True) for v in kinds): return "", False
    text = _E_ASIDE.sub(" ", _E_FIELD.sub("", text))
    if "part" in low and "full" in low: text = _E_NONE.sub(" ", _E_TO.sub("part-time", text))
    if (two := set().union(*(_e_kinds(m["v"]) for m in _E_TWO.finditer(text)))) == {"F", "P"}: return "FP", True
    got, lines = [], []
    for m in _E_LABEL.finditer(text):
        k = _e_kinds(m["v"], True)
        if k and not re.search(r"(?i)\b(?:employees|team members|associates|staff|benefits?|eligible|colleagues)\b", m["v"]): got.append(k)
    for m in _E_LINE.finditer(text):
        if (k := _e_kinds(m["v"], True)): lines.append(k)
    if not got and not lines: lines = [_e_kinds(m["v"]) for m in _E_TAIL.finditer(text) if not re.search(r"(?i)\b(?:benefits?|insurance|dental|medical|vision|pto|401|leave|vacation|holidays?|reimburse\w*|discount\w*|only|bonus)\b", text[text.rfind("\n", 0, m.start()) + 1:m.start()])]
    if any(len(k) == 2 for k in lines) or len(set(map(frozenset, lines))) == 1: got += lines          # "Regular Full-Time" and "Temporary or Part-Time" as two headings: whose benefits
    if not got:
        for m in chain(_E_SAYS.finditer(text), _E_BOTH.finditer(text), _E_SEEK.finditer(text)):
            k = _e_kinds(m["v"])
            if not k: continue
            if m.re is _E_SEEK: got.append(k); continue
            if m.re is _E_BOTH and _E_WHOSE.match(text[m.end():m.end() + 40].lstrip(" ,-–/")): continue
            a = text.rfind("\n", 0, m.start()) + 1
            before = re.split(r"(?<!\bvs)(?<!\be\.g)[.!?;]\s", text[max(a, m.start() - 70):m.start()])[-1]
            if re.match(r"[^.\n]{0,40}\b(?:is|are) (?:only |not |also )?eligible", text[m.end():m.end() + 70]) or re.search(r"(?i)\bexperience\b|\bcalculated\b|\beligib|\bpackage\b|\bflexible work schedules? and", text[a:m.start()][-150:]): continue
            if _E_WHOSE.search(m.group(0)[len(m["v"]):]) or _E_NOT.search(before): continue
            got.append(k)
        if not got: got = [_e_kinds(m["v"] or m["w"]) for m in _E_ABLE.finditer(text) if not re.match(r"\s*(?:-|–)?\s*\w*\s*(?:employees|team members|associates|staff|benefit)", text[m.end():m.end() + 40], re.I)][:1]
    if got and len(set().union(*got)) == 1 and (m := _E_ALSO.search(text)) and not _E_NOT.search(text[max(text.rfind("\n", 0, m.start()) + 1, m.start() - 40):m.start()]): got.append({"F", "P"})
    return "".join(sorted(set().union(*got))), any(len(k) == 2 for k in got)


for _t, _ti, _w in (("Job Type: Full-Time / Part-Time", "", "FP"), ("We are looking for a Full-Time Night Janitor to join", "", "F"), ("PT Solutions is hiring for full-time Physical Therapists", "", "F"),
                    ("Benefits for full-time employees and part-time associates", "", ""), ("(based on a full time schedule of 40 hours per week)", "", ""), ("This is a part-time position", "", "P"),
                    ("Flexible scheduling (full-time, part-time, day, evening, and weekend shifts).", "", "FP"), ("Full-time\n", "", "F"), ("FT/PT, weekdays", "", "FP"), ("the majority of full time offers", "", ""),
                    ("We hire full-time and part-time cooks", "", "FP"), ("job-related factors permitted by law, including full-time or part-time status.", "", ""), ("* Based on eligibility of tenure and full-time vs. part-time employment.", "", ""),
                    ("FULL TIME/PART TIME \nFull time \nFILL DATE", "", "F"), ("Benefits are based on full-time work status; part-time and contingent positions are only eligible based on hours", "", ""),
                    ("Regular Full-Time \nWe offer excellent benefits.\nTemporary or Part-Time \nIn geographic areas with statutory paid sick leave", "", ""), ("Ability to work full-time, minimum of five (5) days per week", "", "F"),
                    ("Great pay", "Retail Sales Associate - Feed & Hardware (Full-Time)", "F"), ("Great pay", "Cashier FT/PT", "FP"), ("Great pay", "Outpatient PT", ""),
                    ("Great pay", "Physical Therapist (PT) - Home Health - Full Time", "F"), ("Great pay", "Part Time Housekeeper with Potential for Full Time", "P"), ("This is a full-time, NYC-Hybrid position.", "", "F"),
                    ("Full/Part-Time \nFull time \nJob Type", "", "F"), ("Now hiring: laborers (Full-Time) \nSt. Louis, MO", "", "F"), ("Dental insurance (full-time)\nPaid leave", "", ""),
                    ("Position: Director\nFull-Time or Part-Time : Full-Time\nReports to: CEO", "", "F"), ("Provide full-time therapy services, Monday-Friday. (Part-time availability would also be considered)", "", "FP"),
                    ("We help travel entrepreneurs turn their love into a career, whether full-time or part-time. \nWe are mission-driven", "", ""),
                    ("This is a newly approved, full-time role: support has historically been covered informally and part-time, and this role", "", "F"),
                    ("Full time (Benefits-Eligible) \nHours: Provide 25+ hours\nPart-Time Position \nHours: Provide 15+ hours", "", "FP"),
                    ("Your first exposure to the field through an internship, co-op, part-time job, or project", "", ""),
                    ("Job Type: Contract\nSchedule: Full-time", "", ""), ("Job Type: Full-time, Contract", "", "F"), ("Job Type: Contract\nJob Type: Full-time", "", "F"), ("This is a part-time to full-time position.", "", "P"),
                    ("Job Type: Part-time, no full-time positions available", "", "P"), ("Job Type: PT", "", "P"), ("Hours: 9am-5pm PT\nPlenty of time off", "", ""), ("Employment type: Contract-to-hire\nSchedule: Full time", "", "F")):
    assert hours_offered(_t, _ti)[0] == _w, (_t, _ti, hours_offered(_t, _ti), _w)
del _t, _ti, _w
