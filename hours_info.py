"""The hours and shifts a posting names, in its own words (the top of a job page; 23 Dec 2026).

A nurse, a driver or a store worker decides by the shift, and that stood somewhere under "About us". hours_lines(text, title) gives up to three
short lines of the posting that name its schedule: "Schedule: Mon-Fri, 8:00 AM - 5:00 PM", "Weekends and holidays are required". The lines are
quoted as they are, never reworded or turned into a mark, so nothing is claimed that the employer did not write ("no weekends" stays "no
weekends"). Lines about benefits, pay rules, other people's shifts or the opening hours of a shop are left out. On 14,740 postings of 23 Dec
2026 with a text, 29% name their hours; 95 of those were read by hand.
"""
import html, re

_DAY = r"(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?s?\b\.?"
# a line that is the schedule itself: "Shift: Nights", "Work hours: 7:00 AM to 3:30 PM", "Schedule: Monday - Friday"
LABEL = re.compile(r"^(?:(?:work|job|position|primary|typical|regular|assigned|scheduled|standard|expected|daily|weekly|shift)\s+)?(?:shifts?|schedules?|(?:work(?:ing)?\s+)?hours|hours of work|"
                   r"shift\s*/\s*hours|shift (?:times?|details?|hours|schedule|type|length)|work (?:schedule|days|shift)|days?\s*(?:/|and|&)\s*hours|hours per week|weekly hours)"
                   r"(?:\s*\([^)]{1,30}\))?\s*[:–—-]\s*(?=\S)", re.I)
VALUE = re.compile(r"\d|day|night|evening|weekend|rotat|flex|varie|variable|first|second|third|full|part", re.I)          # what a label's line must go on to say
SAYS = re.compile(r"\b(?:1st|2nd|3rd|first|second|third|day|night|evening|overnight|swing|graveyard|weekend|rotating|split|\d{1,2}[- ]?(?:hour|hr))[- ]shifts?\b"
                  r"|\b(?:nights|evenings|overnights?)\b(?=[^.]{0,40}\b(?:weekends?|shifts?|required|as needed|holidays?)\b)"
                  r"|\b(?:three|four|3|4)\s?(?:x|×|-|\()\s?(?:3\)?\s?|4\)?\s?)?(?:10|12)s?\b(?:[- ]?(?:hour|hr))?"
                  r"|\bon[- ]call\b(?=[^.]{0,60}\b(?:shift|rotation|weekend|night|required|duty|schedule|hours)\b)|\b(?:shift|rotation|rotating|weekend|night)\b[^.]{0,40}\bon[- ]call\b"
                  r"|\bweekends?\b(?=[^.]{0,60}\b(?:required|as needed|availab|rotation|shifts?|holidays?|evenings?|nights?|may be|work)\b)"
                  r"|\b(?:availab\w+|able|ability|willing\w*|required?|may|must|expected) (?:to )?(?:work )?[^.]{0,40}\bweekends?\b"
                  r"|\bovertime\b(?=[^.]{0,40}\b(?:as needed|required|may be|weekends?|mandatory|available|when)\b)|\b(?:work|mandatory|some|occasional) overtime\b"
                  r"|\bno (?:nights|weekends|evenings|holidays|on[- ]call)\b"
                  rf"|\b{_DAY}\s?(?:-|–|—|to|through|thru)\s?{_DAY}"
                  r"|\b\d{1,2}(?::\d{2})?\s?[ap]\.?m\.?\s?(?:-|–|—|to|until)\s?\d{1,2}(?::\d{2})?\s?[ap]\.?m\b"
                  r"|\b\d{2}(?:\.\d+)?\s?(?:\+\s?)?(?:hours?|hrs)\s?(?:per|a|/|each)\s?(?:week|wk|pay period)\b", re.I)
# the words that make it something else: benefits, the law's overtime lines, extra pay, a duty over other people's shifts, a shop's opening hours
NOT = re.compile(r"\b(?:compensation|salary|pay (?:range|rate)|time away|leadership|direct the|lead(?:s|ing)? (?:the|a)|serve as|escalation|coach\w*|mentor\w*|double-check|ideal for|perks?|work[- ]life|step away|"
                 r"paid (?:time off|holidays?|sick|vacation)|pto|holiday pay|401|insurance|dental|benefits?|eligib\w+|exempt|flsa|employees? who|applicants?|accommodat\w*|equal opportunity|time and a half|1\.5|"
                 r"differentials?|allowance|premium pay|incentive|bonus|discount|customer support|open (?:to|for)|store hours|hours of operation|our (?:store|clinic|office)s?|visit|call us|phone|email|contact|recruit\w*|interview\w*|"
                 r"patients? (?:are|who)|clients? who|guests? who|service member|supervis\w+ (?:the|all|a team|staff)|manage (?:the|all|staff|a team)|"
                 r"schedul(?:e|es|ing) (?:staff|employees|appointments|patients|interviews|of)|payroll|timekeep\w*|coverage for (?:staff|employees)|ensure\w* (?:adequate|proper|appropriate|shift)|oversee|assign\w* )\b|\bextra \$", re.I)
HINT = re.compile(r"shift|sched|hour|hrs|weekend|night|evening|overtime|on[- ]call|monday|mon\b|m-f|rotat|[34]\s?x\s?1[02]|\d\s?[ap]\.?m\b", re.I)          # a line with none of these is not looked at
SENTENCE = re.compile(r"(?<=[.!?;])\s+(?=[A-Z(\d])")
PICTURES = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]+")
FIRST_WEEKS = re.compile(r"(?i)(?:initial|training|orientation|onboarding|introductory|probation\w*|first \w+(?:[–-]\w+)? (?:days?|weeks?|months?))\b")          # the hours of the start only: said after the ones that stay
FIRST_LABEL = re.compile(r"(?i)(?<!after )(?<!after the )(?<!after your )(?<!post[- ])(?<!following )\b(?:training|orientation|onboarding|probation\w*)\b")          # "Hours (training): ...", "Schedule during orientation: ..."
GLUED = re.compile(r"(?<=[a-z0-9)])(?=[A-Z][a-z]+(?: [\w-]+){0,3}:)")          # "1st Shift/DaysSecurity Clearance required: No": two fields the feed ran together


def hours_lines(text, title="", most=3):
    """Up to `most` short lines of a posting that name its hours or shifts, those that start with a label first."""
    out, seen, first, title_ = [], [], [], re.sub(r"\W+", "", title.lower())
    def take(s, rank):
        key, words = re.sub(r"\W+", "", s.lower()), set(re.findall(r"[a-z]{4,}|\d+", s.lower()))
        if title_ and (key in title_ or title_ in key) or any(len(words & x) >= .6 * min(len(words), len(x)) for x in seen if x and words): return
        seen.append(words); out.append((rank, len(out), s))
    for whole in text.split("\n"):
        if len(whole) > 900 or not HINT.search(whole): continue
        for part in PICTURES.split(whole):
            part = re.sub(r"\s+", " ", part.replace("\u200b", "")).strip(" •·*-–—▪●◦➢✓|")
            label = LABEL.match(part)
            for s in ([part] if label and len(part) <= 150 else SENTENCE.split(part)):
                s = GLUED.split(s)[0].strip(" ;•·*-–—,|")
                if not 8 <= len(s) <= 150 or s.count("(") != s.count(")") or s.endswith(":"): continue
                label_ = LABEL.match(s)
                if label_ and not VALUE.search(s, label_.end()) or not (label_ or SAYS.search(s)) or NOT.search(s): continue
                if FIRST_WEEKS.match(s) or label_ and FIRST_LABEL.search(s[:label_.end()]): first.append(s)          # last, so that the hours of the training never stand for the regular ones
                else: take(s, 0 if label_ else 1)
    for s in first: take(s, 2)
    return [s for _, _, s in sorted(out)[:most]]


_LINE, _TAG = re.compile(r"</?(?:p|li|ul|ol|br|div|h[1-6]|tr|td)\b[^>]*>", re.I), re.compile(r"<[^>]+>")


def of_html(desc, title="", most=3):
    """hours_lines() of a stored description (HTML): each paragraph and list item is a line."""
    return hours_lines(html.unescape(_TAG.sub("", _LINE.sub("\n", desc))), title, most) if desc and HINT.search(desc) else []


assert of_html("<p>Nurse</p><ul><li><strong>Schedule:</strong> Monday&ndash;Friday, 8&nbsp;AM - 5 PM</li><li>No weekends</li></ul>") == ["Schedule: Monday–Friday, 8 AM - 5 PM", "No weekends"]
for _t, _w in (("About us\nAvailability to work overtime/weekends as needed\nPaid holidays and weekends off", ["Availability to work overtime/weekends as needed"]),
               ("Weekends and holidays are required.\nShift: Nights, 7pm to 7am", ["Shift: Nights, 7pm to 7am", "Weekends and holidays are required."]),
               ("There are no weekends and no call.", ["There are no weekends and no call."]), ("Our store hours are Monday - Friday 9am - 6pm", []),
               ("Eligible for a night shift differential of $3 an hour", []), ("Lead the night shift team", []), ("Schedule: to be discussed", []),
               ("Shift Type: 1st Shift/DaysSecurity Clearance required: No", ["Shift Type: 1st Shift/Days"]),
               ("📍 Location: Jasper, AL 🕗 Schedule: Monday–Friday | 8:00 AM–5:00 PM", ["Schedule: Monday–Friday | 8:00 AM–5:00 PM"])):
    assert hours_lines(_t) == _w, (_t, hours_lines(_t))
assert hours_lines("Initial Period (First 4–6 Months): Monday–Friday, 9:00 AM – 5:00 PM EST\nOngoing Schedule: Friday–Tuesday, 7:00 PM – 3:00 AM EST")[0].startswith("Ongoing Schedule")
assert hours_lines("Training: Monday-Friday 9 AM - 5 PM\nRegular hours: Monday-Friday 9 AM - 6 PM")[0].startswith("Regular hours")
assert hours_lines("Training: Monday-Friday 9 AM - 5 PM\nHours (post-training): Monday-Friday 9 AM - 6 PM")[0].startswith("Hours (post")
assert hours_lines("Hours (training): Monday-Friday 9 AM - 5 PM\nRegular hours: Monday-Friday 9 AM - 6 PM")[0].startswith("Regular hours")
assert hours_lines("Maintenance Mechanic (Night Shift)", "Maintenance Mechanic (Night Shift)") == []
