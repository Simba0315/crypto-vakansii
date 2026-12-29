"""The youngest age a posting hires at, in the employer's own words (25 Dec 2026).

Why: "jobs hiring at 16", "places that hire at 14" are searched by hundreds of thousands of people a month, and what they find is lists written from
memory ("Walmart typically hires at 16") or a keyword search. Our postings say it themselves: "Must be at least 16 years of age".

read(text) answers 14, 15, 16 or 17, or 0 where the text names no such age for the worker. Only a requirement counts: "children ages 5 to 14", "a 15-year-old
client", "15+ countries", "a vehicle 15 years old or newer", "employees 16 or older may join the 401(k)" say nothing about who is hired. A posting that also asks
for 18 without a condition ("must be 18 to use the compactor" is a condition) is left out: the employer's words disagree, and a teenager would apply for nothing.
Of two ages for two jobs the higher one is the answer. Where the words are not clear the answer is 0: a job missing from a list costs less than a wrong one on it."""
import html
import re

_WORD = {"fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty-one": 21, "twenty one": 21}
_N = r"\(?(?P<n{0}>1[4-9]|2[01]|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty[- ]one)\)?(?:\s*\((?:1[4-9]|2[01]|\w+teen)\))?(?:\s*½|\s+1/2)?"
_UNIT = r"\s*\+?[\s-]*(?:years?|yrs?\b\.?|y/?o\b)[\s-]*"
_OLD = r"(?:of\s+age|olds?\b|or\s+older|and\s+older|or\s+above|and\s+above|or\s+over|and\s+over|minimum|\+)"
_UP = r"\s*(?:\+|years?\s*\+|\(?or\s+older|(?:and|&)\s+older|(?:or|and|&)\s+above|(?:and|&)\s+up\b|(?:or|and)\s+over)"
_WHO = r"(?:applicants?|candidates?|employees?|staff|crew|team\s+members?|associates?|counselors?|lifeguards?|instructors?|workers?|helpers?|attendants?|cashiers?|trainees?|interns?)"
_RX = [re.compile(p, re.I) for p in (
    # "must be at least 16 years of age", "must be 16 or older", "be 16 years old", "you must be sixteen (16)"
    r"\b(?:must|should|shall|need(?:s|ed)?\s+to|have\s+to|required\s+to|requires?\s+(?:applicants|candidates|employees)\s+to)\s+(?:also\s+)?be\s+(?:currently\s+)?(?:of\s+(?=age))?(?:at\s+least\s+|a\s+minimum\s+(?:age\s+)?of\s+|minimum\s+(?:age\s+)?(?:of\s+)?|over\s+(?=the))?"
    r"(?:the\s+(?:legal\s+|minimum\s+)?age\s+of\s+|age\s+|aged\s+)?" + _N.format(1) + r"(?=" + _UNIT + _OLD + r"|" + _UP + r"|\s+years?\b(?!\s+(?:experience|of\s+experience))|\s+or\s+1[5-8]\s+years?\b|\s*(?:to\s+(?:apply|work\s+here|be\s+(?:hired|considered|employed))|by\s|on\s+or\s+before|at\s+(?:the\s+)?time|[.;,·()]|$|and\s+(?:have|able|be)\b))",
    # "minimum age: 15", "minimum hiring age is 16", "age requirement: 16+", "minimum age requirement of 16", "the minimum age for employment is 16"
    r"\b(?:minimum\s+(?:\w+\s+)?age|min\.?\s+age|age\s+(?:requirements?|minimum|limit)|(?:hiring|employment)\s+age|required\s+age)(?:\s+(?:requirements?|(?:for|of|to)\s+(?:apply|work(?:\s+here)?|be\s+hired|hire|employment|(?:this|the)\s+(?:position|job|role))))?"
    r"\s*(?:is|of|:|-|–|—|·|\(|must\s+be|=)*\s*(?:at\s+least\s+|a\s+minimum\s+of\s+)?" + _N.format(2) + r"(?!\d)(?!\s*(?:-|–|to)\s*\d)",
    # "at least 16 years of age", "a minimum of 15 years old", "16 years of age or older", "16 years or older"
    r"\b(?:at\s+least|minimum(?:\s+of)?|min\.?)\s+(?:the\s+age\s+of\s+)?" + _N.format(3) + r"(?=" + _UNIT + r"(?:of\s+age|olds?\b))",
    r"(?<![\w(])" + _N.format(4) + _UNIT + r"(?:(?:of\s+age|olds?)\s*)?(?:\([^)]{0,30}\)\s*)?,?\s*(?:(?:or|and)\s+(?:older|above|over)\b|(?<=old )or\s+more\b)",
    r"\b" + _N.format(5) + _UNIT + r"of\s+age\s*(?=\+|required\b|minimum\b|[.;·)]|$)",
    # "Age: 16+", "Age – 16 or older", "ages 16 and up may apply", "aged 16 or over with the right to work"
    r"\bages?\s*(?:[:\-–—·]\s*)+(?:must\s+be\s+)?(?:at\s+least\s+)?" + _N.format(6) + _UP,
    r"(?:^|[·.;:•])\s*age\s+" + _N.format(9) + _UP,
    r"(?<![\w(])" + _N.format(10) + r"\s*\+\s*(?:years?|yrs?\.?)[\s-]*(?:olds?\b|of\s+age)(?=\s*(?:[·.;,()!]|$|to\s+apply|required))",
    r"\b(?:anyone|applicants?|candidates?|employees?|staff|crew|you)\s+(?:is\s+|are\s+|must\s+be\s+)?age[ds]?\s+" + _N.format(11) + _UP,
    r"\b(?:at\s+least|be)\s+age\s+" + _N.format(7) + r"(?!\d)(?!\s*(?:-|–|to)\s*\d)",
    r"\bhave\s+(?:reached|attained)\s+the\s+age\s+of\s+" + _N.format(15) + r"(?!\d)",
    r"\b(?:ages?|teens|anyone|students)\s+(?:age[ds]?\s+)?" + _N.format(16) + _UP + r"\s+(?:are\s+)?(?:welcome|encouraged|may\s+apply|can\s+apply|to\s+apply)",
    # "we hire at 16", "hiring at age 16+", "now hiring 15 years and older"; "hiring 15 nurses" is a number of people
    r"\b(?:we\s+(?:can\s+)?hire|hiring|hires?)\s+(?:(?:people|teens|workers|team\s+members|crew|staff|anyone)\s+)?(?:(?:at|from|starting\s+at)\s+(?:ages?\s+)?|ages?\s+)" + _N.format(8) + r"(?=" + _UP + r"|" + _UNIT + _OLD + r"|\s*[!.;·])",
    r"\b(?:we\s+(?:can\s+)?hire|hiring|hires?)\s+(?:(?:people|teens|workers|team\s+members|crew|staff|anyone)\s+)?" + _N.format(17) + r"(?=" + _UNIT + _OLD + r"|\s*(?:(?:or|and|&)\s+(?:older|above|up)\b))",
    # "must be 18 years of age (or 17 with requirements)", "minimum age: 16 (or 15 with a Red Cross certificate)", "this internship for students age 16+"
    r"[(,]\s*or\s+" + _N.format(12) + r"\s+(?:with|if|w/)",
    r"\b(?:internships?|jobs?|positions?|roles?|apprenticeships?)\s+(?:is\s+|are\s+)?(?:open\s+)?(?:for|to)\s+(?:high\s+school\s+)?(?:students|teens|youth)\s+(?:who\s+are\s+)?(?:age[ds]?\s+)?" + _N.format(13) + _UP,
    # "you are between 15-18 years old", "applicants must be between 15 and 30 years of age" (Canada Summer Jobs): the last one, see said()
    r"\b(?:must\s+be(?:/have)?|be|you\s+are|you.re|applicants?|candidates?)\s*:?\s*(?:·\s*)?(?:aged\s+)?between\s+(?:the\s+)?(?:ages?\s+(?:of\s+)?)?" + _N.format(14) + r"\s*(?:-|–|and|to)\s*(?:1[6-9]|2\d|3[0-5])\b(?=\s*(?:\(inclusive\)\s*)?(?:years?|yrs?|[.;,·)]|$|at\s+the|when|as\s+of|on\s|inclusive|\())",
)]
_MUST, _BARE, _OR, _BETWEEN = {0, 9, 10, 16}, {5, 6}, 14, 16             # places in _RX: the sentence has its own verb; "Age: 16+" and no more; the lower age in "(or 15 with ...)"; "between"
_CARE = re.compile(r"(?i)\b(?:therap\w+|patients?|clinic\w*|caseload|counsell?ing|psych\w+|tutor\w*|class(?:es)?|lessons?|support\s+worker|supported|provision|u1\d|coach(?:es|ing)?)\b")          # where "Age: 14+" may be the people served

# Whose age it is, when it is not the worker's: the last of these words before the figure, in its own sentence. The first group counts from anywhere in the sentence.
_THEM = (r"children|child|kids?|clients?|patients?|youths?(?!\s+(?:sports?|basketball|soccer)\b)|students?|learners?|mentees?|participants?|campers?|guests?|members?|dependents?|residents?|customers?|shoppers?|visitors?|attendees?|riders?|passengers?|users?|renters?|donors?|"
         r"subjects?|recipients?|consumers?|minors?|girls?|boys?|males?|females?|m[ae]n|women|scouts?|players?|swimmers?|swampers?|hunters?|teens?|teenagers?|adolescents?|adults|infants?|famil(?:y|ies)|parents?|guardians?|sons?|daughters?|population|caseload|volunteers?|referrals?|group\s+home|"
         r"company|firm|business|buildings?|boiler|roofs?|furniture|equipment|vehicles?|cars?|trucks?|trailers?|vans?|motorcycles?|bikes?|dogs?|cats?|pets?|horses?|whisk\w+|wine|cheese|scores?|level|size|grade\w*|shifts?|class(?:es)?|tests?|experience|licen[cs]es?|we\s+are|program")
_NEAR = (r"individuals|people|persons|under|below|younger\s+than|not|unless|serving|serve[sd]?|teach(?:es|ing)?|supervis\w+|work(?:s|ing)?\s+with|help(?:s|ing)?|vaccinate|enrol\w*|eligible(?:\s+for)?|checks?|verify|ensures?|needed\s+by|required\s+(?:for|of)|benefits?|plan\s+for|leave\s+for|paid\s+to|"
         r"confirm|certify|agree|acknowledge|consent|committed|offen[cs]es?|state\s+law|anyone(?=\W*$)|guest\s+who")
_THEM, _NEAR = re.compile(rf"(?i)\b(?:{_THEM})\b"), re.compile(rf"(?i)\b(?:{_NEAR})\b")
_WORKER = re.compile(rf"(?i)\b(?:(?:crew|staff|team)\s+members?|{_WHO}|you)\b")
_NEVER = re.compile(r"(?i)\b(?:verify|ensure|check|manage|if\s+you\s+are\s+not|unless|they|ages?\s+range|ages?\s+served|when\s+you\s+were)\b|\b(?:under|below|younger\s+than|over\s+the\s+age\s+range)\W*$|^\W*to\s+(?:view|enter|buy|use|ride|rent|play|attend|consent)\b")
_SUBJECT = re.compile(rf"(?i)^\W*(?:(?:all|our|the|any|new|prospective|successful|summer|part[- ]time|paid|seasonal|head|swim)\s+){{0,3}}(?:(?:crew|staff|team)\s+members?|{_WHO})\b")
_LABEL = re.compile(r"(?i)\b(?:patients?|clients?|population|served|serving|students?|children|kids|campers?|participants?|learners?|members|caseload|volunteers?|classes|programs?)\b[^.;!?]{0,20}[:·]\s*$")
# what follows the age: a right, a duty or a thing, not the job
_AFTER = re.compile(r"(?i)^[^.;·!?]{0,34}?\b(?:to\s+(?:use|rent|ride|enter|consent|create|receive|attend|enroll|participate|view|check\s+in|be\s+left|buy|purchase|hold|get|play|swim|register)|or\s+newer|or\s+less|and\s+growing|equipment|building|provision|learners|population|residing|with\s+learning|need\s+a\s+dbs"
                    r"|(?:must|shall|will)\s+(?:complete|consent|be\s+(?:fingerprinted|checked))|may\s+(?:enter|be\s+\w+|join|participate|enroll)|(?:are|is)\s+(?:eligible|enrolled|entitled|covered))\b"
                    r"|^\W*(?:(?:or|and)\s+(?:above|over|older|more)\s+)?(?:minutes?|hours?|hrs|words?|feet|ft|inches|lbs|pounds|miles|people|positions?|nurses|on\s+the|in\s+the\s+pay|of\s+experience)\b|^\s*,\s*1\d|^\W*(?:[£$€]|\d+[.]\d\d)")
_APPLY = re.compile(r"(?i)^[^.;·!?]{0,40}?\bto\s+(?:apply|work\s+(?:here|for|at)|be\s+(?:hired|employed|considered))\b")
_BENEFIT = re.compile(r"(?i)\b(?:401\s*\(?k|kiwisaver|superannuation|pension|dental|sick\s+leave|discount|privacy|sms|text\s+messages?|gdpr|dbs|sector\s+check|immunization|child\s+labor|selective\s+service)\b")

# an adult age with a condition: for one duty, some of the places or a part of the pay
_IF = re.compile(r"(?i)[(,]\s*or\s+1[4-7]\s+(?:with|if)\b|\b(?:to\s+(?:sell|serve|operate|use|drive|handle|work\s+(?:the|in|on|with|as|closing|overnight|past|late)|close|run|clean|deliver|be\s+(?:a\s+)?(?:driver|key|shift)|prepare|cut|slice|bake|make|bartend|ride|supervise)|for\s+(?:delivery|driv\w+|overnight|closing|some|certain|"
                 r"specific|key|bar\w*|shift|kitchen|night|management|cook\w*|those|all\s+other|supervis\w+|alcohol|positions?\s+(?:that|which|requiring|involving))|if\b|when\b|unless|alcohol|liquor|beer|wine|tobacco|compactor|baler|slicer|fryer|forklift|machin\w+|equipment|deli\b|bakery|driver|"
                 r"driving|vehicle|some\s+(?:positions|locations|jobs|roles|stores|shifts|states)|certain\s+(?:positions|locations|jobs|roles|stores|shifts|states|duties)|in\s+order\s+to|or\s+older\s+(?:to|for|if|in\s+(?!compliance|accordance|order))|background\s+check|401\(?k|benefits?|eligible|scholarship|tuition|insurance|"
                 r"high\s+school|diploma|ged|enrolled|permit|parent\w*|guardian|minors?|depending|varies|state\s+law|except|prefer(?:red|ably|ence))\b")
_ADULT = re.compile(r"(?i)\b(?:must|need|required|requires?|only|at\s+least|minimum|min\.?|age[ds]?:?|be|over|under|reached|turned)\b[^.;·!?\d$£€]{0,40}\b(?:1[89]|2[0-5]|eighteen|twenty[- ]one)s?\b(?!\s*(?:-|–)?\s*(?:hours?|hrs|days?|weeks?|months?|minutes?|miles|lbs?|pounds|inches|feet|%|:|/|\.\d|(?:years?\s+(?:of\s+)?(?:\w+\s+)?experience)))"
                    r"|\b(?:1[89]|2[0-5]|eighteen|twenty[- ]one)\s*(?:\+|(?:years?|yrs?)?\s*(?:of\s+age\s*|old\s*)?(?:or|and|&)\s*(?:older|over|above|up)\b)|\b(?:1[89]|21)\s*years?\s*(?:old\s*)?minimum|\blegally\s+an\s+adult\b")
_NOT_ADULT = re.compile(r"(?i)\b(?:not?\s+(?:be\s+)?older\s+than|up\s+to|until|upon|maximum(?:\s+age)?(?:\s+of)?)\W*(?:\w+\W+){0,2}$")          # "may not be older than 18", "upon reaching eighteen"
_PAID = re.compile(r"^[^.;!?a-zA-Z]{0,8}[£$€]")                                              # "21+: £12.75" is a pay band: they hire below it


_NUM = re.compile(r"1[4-7](?![\d%:/]|[.,]\d|\s*(?:months?|weeks?|days?|hours?|hrs?|minutes?|miles?|lbs?|pounds?|million|billion|countries|locations|offices|people)\b)")
_TEEN = re.compile(r"(?i)\b(?:four|fif|six|seven)teen\b")
_INLINE = re.compile(r"(?i)</?(?:b|strong|i|em|u|span|font|a|sup|mark|small)\b[^>]*>")


def may(text):
    """read() is worth asking only where this finds something: one of the four ages, in figures or in words. (A search that starts from a fixed letter is ten times
    faster than one with a choice in front.)"""
    for m in _NUM.finditer(text):
        a = m.start()
        if not a or text[a - 1] not in "0123456789$.,:/" and not (text[a - 1] == "-" and a > 1 and text[a - 2].isdigit()): return True
    return "teen" in text and bool(_TEEN.search(text)) or "TEEN" in text and bool(_TEEN.search(text))


def plain(text):
    """The words of the posting, " · " where a line or a bullet ends. Bold and links are inside a sentence: "Must be <b>18</b> or older"."""
    t = html.unescape(text or "").replace("\u2011", "-")
    t = _INLINE.sub(lambda m: " " if m.start() and m.end() < len(t) and t[m.start() - 1].isalnum() and t[m.end()].isalnum() else "", t)
    t = html.unescape(re.sub(r"<[^>]+>", " · ", t))
    return re.sub(r"(?: ·)+", " ·", re.sub(r"\s+", " ", t))


def _own(t, a):
    """The words of the sentence that stand before place a, and the ones before that sentence."""
    s = max(t.rfind(c, max(0, a - 160), a) for c in ".;·!?•") + 1 or max(0, a - 160)
    return t[s:a], t[max(0, s - 60):s]


def _sentence(t, a, b):
    s = max(t.rfind(c, 0, a) for c in ".;·!?") + 1
    return t[s:min([x for x in (t.find(c, b) for c in ".;·!?") if x >= 0] or [len(t)])]


def _said(t):
    out, seen = [], set()
    for k_, rx in enumerate(_RX):
        for m in rx.finditer(t):
            key, g = next((k, v) for k, v in m.groupdict().items() if v)
            n, at, end = int(g) if g.isdigit() else _WORD[re.sub(r"\s+", " ", g.lower())], m.start(key), m.end(key)
            if at in seen: continue
            if k_ != _BETWEEN and re.match(r"\)?\s*(?:-|–|to|through)\s*\d", t[end:end + 12]): continue            # "ages 14 to 17"
            if n < 18:
                own, before = _own(t, m.start())
                after = t[end:end + 90]
                if k_ in _MUST and own.rstrip().endswith(":") and "olunteer" not in own: own = ""                            # "For members of the crew: must be 16"
                if _AFTER.search(after) or _BENEFIT.search(_sentence(t, m.start(), m.end())): continue
                if _NEVER.search(own): continue
                if k_ in _BARE and _CARE.search(t[max(0, m.start() - 200):end + 200]): continue
                if not _SUBJECT.search(own) and not _APPLY.search(after):
                    them = max([m_.start() for m_ in _THEM.finditer(own)] + [m_.start() for m_ in _NEAR.finditer(own) if len(own) - m_.end() <= 34] + [-1])
                    if them >= 0 and them > max([m_.start() for m_ in _WORKER.finditer(own) if len(own) - m_.end() <= 30] + [-1]): continue
                if k_ not in _MUST and _LABEL.search(before + own if own.rstrip().endswith(":") else "" if own.strip(" -–—") else before): continue                           # "Patients: 16 years and older"
            seen.add(at); out.append((n, k_, m.start(), m.end()))
    return out


def said(text):
    """[(age, the words around it)] of every requirement in the text."""
    t = plain(text)
    return [(n, t[max(0, a - 90):b + 110]) for n, _, a, b in _said(t)]


def _free(t, a, b): return not _IF.search(_sentence(t, a, b))


def _adult(t):
    for m in _ADULT.finditer(t):
        at = re.search(r"(?i)(?:1[89]|2[0-5]|eighteen|twenty[- ]one|adult)\D*$", m.group())
        if _free(t, m.start(), m.end()) and not _PAID.search(t[m.end():m.end() + 12]) and not _NOT_ADULT.search(t[max(0, m.start() - 20):m.start() + (at.start() if at else 0)]): return True
    return False


def names(text):
    """Whether the text says any age for the worker, 18 included: a kept text that was cut and says none leaves the answer of the whole one (collect.mend_age)."""
    t = plain(text)
    return bool(_said(t)) or _adult(t)


def read(text):
    if not text or not may(text): return 0
    t = plain(text)
    got = _said(t)
    young = [x for x in got if x[0] < 18]
    if not young: return 0
    if _adult(t) or any(x[0] >= 18 and _free(t, x[2], x[3]) for x in got): return 0
    if (alt := [x[0] for x in young if x[1] == _OR]): return min(alt)                               # "16 (or 15 with a certificate)"
    if len({x[0] for x in young}) == 1: return young[0][0]
    return max([x[0] for x in young if _free(t, x[2], x[3])] or [x[0] for x in young])              # two jobs, two ages: the higher one, unless it is for one duty


for _t, _a in (("Must be at least 16 years old.", 16), ("Requirements · Must be 16 or older to apply.", 16), ("Minimum age: 15 years old. Note: A valid work permit is required for applicants under 16 years of age.", 15),
               ("Must be 16 years of age; (18 to use compactor) Complete training", 16), ("Qualifications · Age – · 16 years or older", 16), ("Sixteen (16) years of age or older required", 16), ("Be 16 years of age or older", 16),
               ("Must be at least 16 years of age. Must be at least 18 years of age to sell alcohol.", 16), ("You must be at least 14 years old", 14), ("Minimum of 15 years of age on date of employment.", 15), ("Need · Age 16 or older · Background check", 16),
               ("working with children ages 5 to 14", 0), ("operating across 14+ countries", 0), ("Part-time (16+ hours)", 0), ("Clients are at least 16 years old", 0), ("a 15-year-old client", 0), ("at least 15 years of experience", 0),
               ("Must be at least 18 years of age. We serve youth 14 years and older.", 0), ("Must be at least 16 years of age. Applicants must be 18 years or older.", 0), ("must be at least 15 miles away", 0), ("must have 16 years of experience", 0),
               ("Must be 16+", 16), ("your whole shift · ✔️ 16+ years old · ✔️ Can lift", 16), ("None. Anyone aged 16 or over with the right to live and work in New Zealand", 16), ("a 14+ year old company", 0), ("Youth must be 16 years or older", 0), ("Minimum age requirement: 16", 16), ("We hire at 16!", 16), ("ages 16-17 must apply elsewhere", 0), ("must be 17 or older", 17), ("must be at least sixteen years old", 16),
               ("open to all qualified applicants 16 years of age (as of June 1, 2027) and older. Experience working with children", 16), ("Qualifications · 15 years old or more", 15), ("15 years or more of experience", 0), ("open to all qualified applicants 16+ years of age (as of June 1, 2027).", 16),
               ("Must meet minimum age requirements (16+; 18+ for alcohol-related responsibilities where applicable).", 16), ("Recreation -- Youth Sports (must be age 16+)", 16), ("Must be 18 years of age (or 17 with requirements)", 17), ("Minimum age: 16 years old (or 15 with valid Red Cross or similar certification).", 15),
               ("This paid internship for students age 16+ offers a front-row seat", 16), ("You are between 15-18 years old.", 15), ("Applicants must be/have: · Between 15 and 30 years of age (funding eligibility requirement).", 15), ("mentor clients between 14 and 18 years old", 0), ("Clients must be between 14 and 18 years old", 0),
               ("must be between 15 and 30 minutes away", 0), ("Preference will be given to candidates aged 15-30 years, however candidates outside of this age", 0),
               # what the second reader found (25 Dec 2026): an 18 that was missed, ages that are not the worker's, two ages for two jobs
               ("Must be at least 18 years of age. High school diploma or GED. Hosts must be 16 or older.", 0), ("<li>Must be <b>18</b> or older</li><p>Our crew must be 16 or older.</p>", 0), ("<p>Must be at least <strong>16</strong> years of age</p>", 16),
               ("18+ only. Our crew must be 16 or older.", 0), ("Applicants under 18 will not be considered. Our crew must be 16 or older.", 0), ("Individuals must be 18 years of age or older. Our crew must be 16 or older.", 0),
               ("Registered Nurse. Patient population: 16 years and older.", 0), ("Psychiatrist · Patients: 16 years and older", 0), ("Outpatient therapist. Ages: 14+", 0), ("Patients admitted to the behavioral health unit must be at least 16 years of age.", 0),
               ("Volunteers must be at least 14 years old. The Volunteer Manager recruits and trains them.", 0), ("Volunteers must be 14 years or older. Paid counselors must be at least 16 years of age.", 16),
               ("Vehicle must be 15 years old or newer, with proof of insurance.", 0), ("Our company is at least 15 years old", 0), ("Employees 16 years or older are eligible for the 401(k)", 0), ("Passengers must be at least 16 years of age", 0), ("Your referral must be at least 16 years old", 0),
               ("By applying you confirm that you are at least 16 years of age and agree to our privacy policy.", 0), ("Under state law, all employees 16 years of age or older must complete harassment training.", 0), ("Must be 16 or older to use the gym alone.", 0),
               ("Your ACT score must be 16 or above.", 0), ("Hiring 15+ nurses", 0), ("We're hiring 15!", 0), ("Must be 15+ minutes early.", 0), ("Pay: Age 16+: £8.00 an hour, Age 18+: £10.85", 0), ("You must be age 16 or over. Base Hourly Rate: Under 18: £8:40 · 18-20: £10.90 · 21+: £12.75", 16),
               ("Assistant Coach I: Must be at least 16 years of age. Assistant Coach II: Must be at least 17 years of age.", 17), ("Must be at least 14 years of age. Must be 16 to operate the golf cart.", 14), ("Must be at least 15 by June 1 and may not be older than 18 years old before August 31", 15),
               ("16 years of age or older, preferably 18 years of age or older.", 16), ("Crew members must be at least 16 years of age", 16), ("Individuals must be at least 16 years of age to apply.", 16), ("Ages 16+ welcome", 16), ("Must have reached the age of 16.", 16), ("Minimum age for employment is 16", 16),
               ("Must be 16 (18 to operate slicer)", 16), ("Must be at least 15 1/2 years old", 15), ("Must be 16 or 17 years old for this role", 16), ("Must be 16 or older (18 or older in Alaska).", 16)):
    _g = read(_t)
    assert _g == _a, (_t, _g, _a)
assert names("Must be 18 years or older.") and names("Must be 16+") and not names("We serve 15+ countries and children ages 5 to 14.")
if __name__ == "__main__": print("min_age.py: ok")
