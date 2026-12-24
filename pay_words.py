"""The hourly pay of a posting, corrected from the posting's own words (24 Dec 2026). collect.mend_wage() puts the answer into the record.

Three mistakes stood on open jobs. The boards' pay fields were rounded to whole dollars: "$8.75 per hour" showed as "$9 an hour", "$17.25 - $21.80"
as "$17 - $22 an hour" (cents(), said()). An amount paid on top of the wage was shown as the wage: a nurse's "$7.50/hour from 11 PM - 7 AM" shift
differential, "an extra $8/hour" for weekends, a union's pension contribution (extra_figures()). And pay for a finished order or a visit was shown as
pay for an hour: "$9.50 to $50 per completed order" (piece()).

Each acts only where the text itself decides: a figure that any place of the text gives as the wage stays."""
import re

_SAL = re.compile(r"^(\D{0,4}?)(\d{1,3}(?:\.\d{1,2})?)(?: - (\D{0,4}?)(\d{1,3}(?:\.\d{1,2})?))? an hour$")


def _c(v): return f"{v:,.0f}" if v == int(v) else f"{v:,.2f}"
def _whole(v): return f"{v:,.0f}"                # as tidy_pay() rounded it


def _pay(sym, lo, hi=None): return f"{sym}{_c(lo)} - {sym}{_c(hi)} an hour" if hi and hi > lo else f"{sym}{_c(lo)} an hour"


def cents(salary, field):
    """The hourly pay with the cents its board's own pay field gives: ("$17 - $22 an hour", "$17.25 - $21.80 per hour") -> "$17.25 - $21.80 an hour"."""
    m = _SAL.match(salary or "")
    if not m or "." in m[2] or "." in (m[4] or ""): return salary
    n = [float(x) for x in re.findall(r"(?<![\d.,])\d{1,3}(?:\.\d+)?(?![\d,]|\.\d|\s?[kK%])", field or "")][:2]
    if not n or _whole(n[0]) != m[2] or _whole(n[-1]) != (m[4] or m[2]): return salary
    lo, hi = round(n[0], 2), round(n[-1], 2)
    return salary if hi < lo else _pay(m[1], lo, hi)


# what stands before a figure that is not the wage: "an extra", "Shift Differentials: $5.00/hour from 3 PM ... $7.50/hour", "Call pay is", "pension contributions of"
_X_B = re.compile(r"(?:(?:\b(?:additional|extra)\b|(?:\$[\d.,]+[kK]?\b[^\n$]{0,30}|\b(?:rate|pay|wages?|base|salary)\b)\W{0,3}(?:\bplus\b|\+))\W{0,4}(?:an? |of )?(?:additional |extra )?(?:up to )?"
                  r"|\bdiff(?:erential)?s?\b(?:(?!\b(?:pay|rate|wage|salary|compensation)\b\W{0,3}(?:is|of|range|:|-|–)?\W{0,3}$)[^\n]){0,70}"
                  r"|\b(?:(?:on[- ]?)?call(?: ?back)?|stand-?by|charge(?: nurse)?|preceptor|(?:drive|travel)(?: time)?|show[- ]up) (?:pay|rate)\b\W{0,3}(?:(?:is|of|at)\W{1,3})?(?:an? )?(?:additional |extra )?(?:rate of )?"
                  r"|\b(?:allowance|contributions?|pension|401\(?k\)?)\b(?:(?!\b(?:pay|rate|wages?|salary|compensation)\b)[^$\n.]){0,25}|\b(?:incentive|bonus|raise|increase|match)(?::| of| is| at)\s{1,2}(?:up to |an? (?:additional |extra )?)?)$", re.I)
# and what stands after it
_X_A = re.compile(r"^\s?(?:raise|increase)\b|^[\s:*()–-]{0,3}(?:(?:an? |the |in )?(?:(?:additional|extra)\b(?!\s+(?:\$|benefits?|perks?|compensation|information|details|incentives?|rewards?|earning|opportunit|notes?|requirements?|duties|responsibilit))|more\b(?! than))|on top\b|stacked\b|added\b|(?:(?!with\b|and\b|plus\b|includ|or\b|eligible|start|salary|pay\b|wage|rate\b|base|competitive|attractive)[\w-]+ ){0,3}?(?:allowance|(?:location|housing|travel|relocation|weekend|night|shift|call|weekly|monthly) stipend|differentials?|diff|incentive|pension)\b(?! (?:available|may|and|is|are|eligible))"
                  r"|(?:shift |weekend |night |evening )?premium\b(?!\W+(?:benefit|health|pay))|when not\b|for (?:being|float|each|every|on[- ]?call|call|charge)\b|while on[- ]?call|(?:per )?(?:on[- ]?call|call(?: ?back)?|float)\b(?: pay| time| rate)?)", re.I)
_X_BASE = re.compile(r"\bbase\b[^$\n]{0,20}(?:\+|plus|and|with|includ\w+)[^$\n]{0,25}\bdiff(?:erential)?s?\W{0,3}$", re.I)          # "Base + Shift Differential: $27/hr" is the whole wage
_X_UNIT = re.compile(r"\s*(?:usd\s*)?(?:(?:/|per|an?)\s*(?:hour|hr|h)\b|hourly\b|p/h\b)", re.I)
_X_PIECE = re.compile(r"^\s*(?:one[- ]time\b|(?:/|per|an?|each|for (?:a|each))\s*(?:(?!hour|hr\b)[a-z]+ ){0,2}?(?:order|deliver(?:y|ies)|visit|class(?!\s?[A-D]\b)|survey|mile|piece|unit|lesson|session(?!\s+hour)|intake|report|inspection|assignment|interview|game|event|article|day|week|month|shift(?!\s+(?:diff|premium|bonus|supervisor))|start of care|recert\w*)\b(?!\s?/))", re.I)


def extra_figures(text, fig):
    """The places in a posting's text where "$fig" is not the wage of an hour: extra pay on top of it, a pension contribution, pay per order.
    None where some place states it as the wage, or none names it."""
    out = []
    for m in re.finditer(rf"\$\s?{re.escape(fig)}(?:\.0{{1,2}})?(?![\d,]|\.\d)" if "." not in fig else rf"\$\s?{re.escape(fig)}(?!\d)", text):
        ls = text.rfind("\n", 0, m.start()) + 1; le = text.find("\n", m.end()); le = len(text) if le < 0 else le
        b, a = text[max(ls, m.start() - 110):m.start()], text[m.end():min(le, m.end() + 90)]
        u = _X_UNIT.match(a); rest = a[u.end():] if u else a
        rest = re.sub(r"^\.(?=\s+[A-Z]{3})", "", rest)          # "$8/hr. STACKED ON TOP OF BASE PAY" goes on; "$40 per hour. Additional benefits may include" does not
        if not _X_BASE.search(b) and _X_B.search(b) or _X_A.match(rest) or not u and _X_PIECE.match(a): out.append((m.start(), m.end() + (u.end() if u else 0)))
        else: return None
    return out or None


_NUM = r"(\d{1,3}(?:\.\d{1,2})?)(?![\d,]*\d|\.\d|\s?[kK%]\b)"
_RNG = re.compile(rf"\$\s?{_NUM}\s?(?:usd\s?)?(?:(?:/|per|an?)\s?(?:hour|hr)\b\.?\s?|hourly\s?)?(?:-\s?to\s?-|-|–|—|to\b|and\b|up to\b)\s?(?:usd\s?)?\$?\s?{_NUM}", re.I)
_ONE = re.compile(rf"\$\s?{_NUM}", re.I)


def said(salary, text):
    """The hourly pay with the cents the posting's text gives, where the record holds whole dollars; the record's own where the text gives none, or several that round to it."""
    m = _SAL.match(salary or "")
    if not m or not m[1].endswith("$") or "$" not in (text or ""): return salary
    if m[4]:
        if "." in m[2] + m[4]: return salary
        got = {(float(x[1]), float(x[2])) for x in _RNG.finditer(text) if _whole(float(x[1])) == m[2] and _whole(float(x[2])) == m[4]}
        got = {g for g in got if g[0] != int(g[0]) or g[1] != int(g[1])} if not any(g[0] == int(g[0]) and g[1] == int(g[1]) for g in got) else set()
        return _pay(m[1], *got.pop()) if len(got) == 1 else salary
    for x in re.finditer(rf"\$\s?{re.escape(m[2])}(?:\.00)?\s?-\s?to\s?-\s?\$?\s?{_NUM}{_X_UNIT.pattern}", text, re.I):          # "$8-to- $65 per hour"
        if float(m[2]) < float(x[1]) <= 10 * float(m[2]): return _pay(m[1], float(m[2]), float(x[1]))
    if "." in m[2]: return salary
    got = {float(x[1]) for x in _ONE.finditer(text) if _whole(float(x[1])) == m[2] and (_X_UNIT.match(text, x.end()) or float(x[1]) == int(float(x[1])))}
    return _pay(m[1], got.pop()) if len(got) == 1 else salary


def piece(salary, text):
    """Is a range the pay of an order, a visit or a day, and nowhere of an hour?"""
    m = _SAL.match(salary or "")
    if not m or not m[4] or "$" not in (text or ""): return False
    f = lambda x: re.escape(x) + (r"(?:\.0{1,2})?" if "." not in x else "") + r"(?![\d,]|\.\d)"
    all_ = list(re.finditer(rf"\$\s?{f(m[2])}[^\n$]{{0,12}}\$?\s?{f(m[4])}", text))
    return bool(all_) and all(_X_PIECE.match(text[x.end():x.end() + 60]) or float(m[2]) >= 100 and re.match(r"\s*(?:/|per|an?)\s*\d+[- ]hour shift", text[x.end():x.end() + 40]) for x in all_)


def fix(salary, text, wage=None):
    """The hourly pay a record should hold, from its text: itself, the figure with its cents, the wage where the figure is extra pay (wage(text) reads it from the rest of the text), or ""."""
    m = _SAL.match(salary or "")
    if not m or "$" not in (text or ""): return salary or ""
    if not m[4] and (at := extra_figures(text, m[2])):
        full = text
        for a, z in reversed(at): text = text[:a] + " " + text[z:]
        other = "" if any(_X_PIECE.match(full[z:z + 60]) for _, z in at) or not wage else wage(text)          # beside the pay of a class or a visit, another figure is what a coach may reach one day
        o = _SAL.match(other)
        if re.match(r"\$\d+K\b", other): return other          # "$85K-$115K base salary plus $30/hr for every billable hour over 100"
        return other if o and other != salary and re.search(rf"\$\s?{re.escape(o[2])}(?:\.0{{1,2}})?(?!\d)[^\n]{{0,14}}?{_X_UNIT.pattern}|hourly[^\n$]{{0,40}}\$\s?{re.escape(o[2])}(?!\d)", text, re.I) else ""
    if piece(salary, text): return ""
    return said(salary, text)


# Some boards put an hourly amount in the day/week/month box. Even the upper end
# must be too small. A year below the weekly floor also fails this test.
_PERIOD = re.compile(r"\$(\d{1,2}(?:\.\d{1,2})?)(?: - \$(\d{1,2}(?:\.\d{1,2})?))? (?:a |per )(day|week|month|year)")
_FLOOR = {"day": 40, "week": 80, "month": 60, "year": 80}
_SMALL_OK = re.compile(r"\b(?:stipends?|allowances?|volunteers?|interns?|internships?)\b", re.I)
_HOURLY = re.compile(rf"(?<![\w$.,%])(\$?){_NUM}(?:\s*(?:-|–|—|to)\s*\$?{_NUM})?{_X_UNIT.pattern}", re.I)


def period(salary, title, etype, text):
    """A range in a title may be written without the dollar signs. Never turn the stored number itself into an hourly rate."""
    m = _PERIOD.fullmatch(salary)
    if not m or float(m[2] or m[1]) >= _FLOOR[m[3]] or _SMALL_OK.search(title + " " + etype) or _SMALL_OK.search(text):
        return salary
    lo, hi = float(m[1]), float(m[2] or m[1])
    found = set()
    for source in (title, text):
        for x in _HOURLY.finditer(source):
            if not x[1] and not x[3]: continue
            if _X_B.search(source[max(0, x.start()-90):x.start()]) or _X_A.match(source[x.end():x.end()+80]): continue
            a, b = float(x[2]), float(x[3] or x[2])
            # tidy_pay rounds the board's endpoints. A single $27.45/hr also fits a $27 - $28 field.
            if (a <= b and lo in (a, round(a)) and hi in (b, round(b))) or (not x[3] and lo <= a <= hi):
                found.add(_pay("$", a, b))
    return found.pop() if len(found) == 1 else ""


# Read adjacent form fields together, including a heading on its own line.
# A bare dollar amount says nothing about the period.
_VALUE = r"((?:\d{1,3}(?:,\d{3})+|\d{1,7})(?:\.\d{1,2})?K?)(?!\d|[.,]\d|%)"
_PER = r"(?:[ \t]*(?:USD[ \t]*)?((?:(?:/|per |an? )[ \t]*(?:hr|hour|h|year|yr)|hourly|annual(?:ly)?|yearly)\b)\.?)?"
_DOLLAR = r"(?:USD\s*\$?|\$)\s*"
_LABEL = r"(?:(?:base )?(?:pay|salary|compensation|wage)(?: range| band)?\s+)?"
_GAP = r"(?:\s*\(\$\))?(?:\s*[:–-])?\s*"
_PAIR = re.compile(rf"\b{_LABEL}min(?:imum)?\b{_GAP}{_DOLLAR}{_VALUE}{_PER}\s*(?:[/&|;,-]\s*)?"
                   rf"{_LABEL}max(?:imum)?\b{_GAP}{_DOLLAR}{_VALUE}{_PER}", re.I)
_RANGE_LINE = re.compile(r"^[ \t•*-]*(?:(?:hourly|annual|yearly) )?(?:base )?(?:pay|salary|compensation|wage) range\b(?: is)?"
                         rf"{_GAP}{_DOLLAR}{_VALUE}{_PER}(?:\s*(?:-|–|—|to)\s*(?:{_DOLLAR})?{_VALUE}{_PER})?", re.I | re.M)
_OTHER_PAY = re.compile(r"^[ \t•*-]*(?:(?:starting|base|annual|hourly|initial) )?(?:hiring range|starting range|pay(?: rate)?|salary|compensation|wage)"
                        rf"{_GAP}{_DOLLAR}\d", re.I | re.M)


def _amount(value):
    return float(value.rstrip("Kk").replace(",", "")) * (1000 if value[-1] in "Kk" else 1)


def labelled(text):
    """The unique explicitly priced range (period, low, high), or None for missing or conflicting evidence."""
    found = set()
    matches = list(_RANGE_LINE.finditer(text))
    if "max" in text.lower(): matches.extend(_PAIR.finditer(text))
    if not matches or _OTHER_PAY.search(text): return None
    for m in matches:
        a, unit_a, b, unit_b = m.groups()
        lo, hi = _amount(a), _amount(b or a)
        units = {"hour" if "h" in u.lower() else "year" for u in (unit_a, unit_b) if u}
        label = m[0].lstrip(" \t•*-").lower()
        if label.startswith("hourly "): units.add("hour")
        if label.startswith(("annual ", "yearly ")): units.add("year")
        if len(units) != 1 or hi < lo: return None
        unit = units.pop()
        if not (2 <= lo <= hi <= 999 if unit == "hour" else 15000 <= lo <= hi <= 2000000): return None
        after = text[m.end():m.end()+80].split("\n")[0]
        if _X_A.match(after) or re.match(r"\s*(?:-|–|—|to\b|CAD|AUD|per\b|/)", after, re.I): return None
        found.add((unit, lo, hi))
    return found.pop() if len(found) == 1 else None


for _t, _w in (("Min USD $18.00/Hr. Max USD $23.98/Hr.", ("hour", 18, 23.98)),
               ("Assignment at $65 per hour!\nPay Range\nUSD $60.00 - USD $60.00 /Hr.", ("hour", 60, 60)),
               ("Salary Range: $102,000.00/Yr. To $128,000.00/Yr.", ("year", 102000, 128000)),
               ("Pay Range: $18 - $25/hr\nSalary Range: $25 - $30/hr", None),
               ("Hiring Range: $56,555 - $67,870 Annually\nPay Range: $56,555 - $79,164 Annually", None),
               ("Starting Pay: $19.25 per hour\nPay Range: $18.63 - $23.62 per hour", None),
               ("Pay Range: $18 - $25/hr\nMin $18/hr Max $26/hr", None),
               ("Pay Range: $18 - $25 per visit", None), ("Weekend bonus pay range: $5 - $10/hour", None),
               ("Salary Range Minimum\nUSD $25.00/Hr.\nSalary Range Maximum\nUSD $32.00/Hr.", ("hour", 25, 32)),
               ("Pay Min: $50,000/yr / Pay Max: $61,250/year", ("year", 50000, 61250)),
               ("Annual Salary Range: $95k to $110k", ("year", 95000, 110000)),
               ("Minimum $18.00/hr Maximum $17.50/hr", None), ("Min $18/hour Max $60,000/year", None),
               ("Salary Min ($)\nUSD $21.00\nSalary Max ($)\nUSD $33.00", None),
               ("Min $18/hr. Housing stipend max $30/hour", None)):
    assert labelled(_t) == _w, (_t, labelled(_t))


for _s, _title, _text, _want in (
        ("$15 a week", "CNA / Caregiver", "Full-time nursing assistant", ""),
        ("$18 - $30 a week", "18-30/h Wheelchair Driver", "", "$18 - $30 an hour"),
        ("$27 - $28 a day", "CDL-A Local Delivery Driver – $27.45/hr", "", "$27.45 an hour"),
        ("$14 a month", "Hotel Desk Agent", "Pay is $14 per hour", "$14 an hour"),
        ("$14 a month", "Hotel Desk Agent", "Pay is $19 per hour", ""),
        ("$15 a year", "Clerk", "An extra $15/hr on weekends", ""),
        ("$400 a month", "Student Organizer", "Stipend", "$400 a month"),
        ("$35 a week", "Volunteer", "", "$35 a week"), ("$30 a day", "Intern", "", "$30 a day"),
        ("$15 a week", "Organizer", "Weekly allowance", "$15 a week"),
        ("$40 a day", "Cook", "", "$40 a day"), ("$80 a week", "Cook", "", "$80 a week"), ("$60 a month", "Cook", "", "$60 a month")):
    assert period(_s, _title, "", _text) == _want, (_s, _title)


for _f, _w in (("$8.75 per hour", "$8.75 an hour"), ("$9/hr", "$9 an hour"), ("", "$9 an hour"), ("8.75 USD hourly", "$8.75 an hour"), ("$9.00", "$9 an hour"), ("$18,200", "$9 an hour")):
    assert cents("$9 an hour", _f) == _w, (_f, cents("$9 an hour", _f))
assert cents("$17 - $22 an hour", "$17.25 - $21.80 per hour") == "$17.25 - $21.80 an hour" and cents("CA$17 - CA$22 an hour", "17.25 - 21.80 CAD") == "CA$17.25 - CA$21.80 an hour" and cents("$9 - $9 an hour", "$8.75 - $9.10") == "$8.75 - $9.10 an hour"
assert cents("$90K - $110K", "$90,000.50") == "$90K - $110K" and cents("", "$9") == ""

for _s, _t, _w in (
        ('$7.50 an hour', 'Additional Shift Differentials: $5.00/hour from 3 PM – 11 PM $7.50/hour from 11 PM – 7 AM Additional $7.50/hour on weekends', "@"),
        ('$8 an hour', 'Weekend shifts pay an extra $8/Hour! At PAM Health', "@"),
        ('$8 an hour', 'PRN RN Rate + $8.00 per hour** Hardin', "@"),
        ('$7 an hour', 'This role receives a $7/hour allowance per West Penn CBA.', "@"),
        ('$9 an hour', 'This role has an additional $9 an hour for being a weekend shift role', "@"),
        ('$9.14 an hour', 'The hourly rate for this role is up to $21.10 + $9.14 location stipend.', "@"),
        ('$7 an hour', 'Call pay is $7/hr when NOT working.', "@"),
        ('$7.85 an hour', 'Union pension contributions of $7.85 per hour worked', "@"),
        ('$7.50 an hour', '$7.50/hr Shift Differential for Evenings\nOccasional Saturday shifts $7.50/hour shift differential for hours worked after 5:30', "@"),
        ('$8 an hour', 'WEEKENDER DIFF - $8/hr. STACKED ON TOP OF BASE PAY.', "@"),
        ('$7 an hour', 'This position will receive an additional $7.00 per hour for float pay', "@"),
        ('$9.50 an hour', 'Pay: $9.50 per completed order. Most residential exterior surveys', "@"),
        ('$7 an hour', 'Compensation $7 one-time', "@"),
        ('$9 an hour', 'This role is eligible for a $9/hour shift differential.', "@"),
        ('$8.75 an hour', 'Pay Rate: $8.75/hour', '$8.75 an hour'),
        ('$9 an hour', 'Servers: $9.00 per hour plus tips, or $15.00 per hour, whichever is higher', '$9 an hour'),
        ('$9 an hour', 'pay rate $9 per hour plus tips', '$9 an hour'),
        ('$8 an hour', 'Starting Pay: $8.00 USD per hour', '$8 an hour'),
        ('$9 an hour', 'Compensation: $9/hour (pending experience)', '$9 an hour'),
        ('$18 an hour', 'Starting pay: $18/hour\nShift differential for nights', '$18 an hour'),
        ('$25 an hour', 'Earn $25/hour plus benefits', '$25 an hour'),
        ('$22 an hour', '$22/hr + shift differential', '$22 an hour'),
        ('$20 an hour', 'Pay: $20/hour bonus eligible', '$20 an hour'),
        ('$17 an hour', 'Night shift differential $2/hr.\nHourly pay: $17.00', '$17 an hour'),
        ('$30 an hour', 'Shift differential available. Pay rate is $30/hour', '$30 an hour'),
        ('$16 an hour', 'Training rate: $15/hr. Then $16/hr', '$16 an hour'),
        ('$24 an hour', '$24 per hour with incentive for nights', '$24 an hour'),
        ('$19 an hour', 'Pay is $19 an hour and an additional $1 for nights', '$19 an hour'),
        ("$40 an hour", "The hourly rate for this internship is $40 per hour. Additional benefits may include relocation support, a housing stipend", "$40 an hour"), ("$24 an hour", "Legal interns receive a stipend amount of $24/hour (stipends are taxed)", "$24 an hour"),
        ("$34.23 an hour", "The hourly compensation for this role is: $34.23 per hour worked. This range", "$34.23 an hour"), ("$20 an hour", "Starting pay: $20/hour (can increase up to $30/hour)", "$20 an hour"), ("$2 an hour", "a $2/hour raise after 90 days", "@"),
        ("$27 an hour", "Pay: Base + Shift Differential: $27/hr", "$27 an hour"), ("$39 - $53 an hour", "The base pay range for this role is $39 - $53 per year.", "$39 - $53 an hour"), ("$23 an hour", "Part-Time | $500 Sign-On Bonus | $23.00 an Hour", "$23 an hour"),
        ("$19 an hour", "Part-Time/On-Call $19 per hour", "$19 an hour"), ("$60 an hour", "PRN Float Rate: $60.00 per hour", "$60 an hour"), ("$16 an hour", "Compensation: $16/hr (increase after trial period)", "$16 an hour"),
        ("$42 an hour", "Compensation: $42.00 per hour (Competitive shift differentials for nights)", "$42 an hour"), ("$65 an hour", "we do not cover reimbursements for travel. $65 PER HOUR.", "$65 an hour"), ("$15 an hour", "weekend - $3.00 /hr Standby Pay: $15 /hr", "@"),
        ("$500 an hour", "a referral bonus of $500 per hour", "@"), ("$407 an hour", "compensation includes $2,360/24hr shift and $407/hr call back rate", "@"),
        ("$18 - $30 an hour", "$18.00 - $30.00 per session hour trained", "$18 - $30 an hour"), ("$65 an hour", "Fee for Service- $65 per billable session hour", "$65 an hour"),
        ("$300 - $379.50 an hour", "The pay range for this position is $300.00-379.50 per 10 hour shift", "@"), ("$19 - $21 an hour", "Pay: $19.00 - $21.00 per hour plus shift differential", "$19 - $21 an hour"),
        ("$41.44 - $42.56 an hour", "Base pay is $41.44 - $42.56 / Shift differentials up to $51.56 an hour", "$41.44 - $42.56 an hour"), ("$18 an hour", "COMPENSATION: 15% Service Commission + $18.00 Hourly + Service Charge", "$18 an hour"), ("$20 an hour", "Tuition Assistance! + *$20/hr to start", "$20 an hour"),
        ("$30 an hour", "$85K-$115K base salary plus $30/hr for every billable hour over 100", "@"), ("$20 - $30 an hour", "$20-$30 / 1 hour session, based on experience", "$20 - $30 an hour"),
        ("$22 - $34 an hour", "The pay range for this position is $22 - $34 per 10 hour shift", "$22 - $34 an hour"), ("$22 - $28 an hour", "range for this position is $22.00 - $28.00per year/hour. Final", "$22 - $28 an hour"),
        ("$12 an hour", "$12 per hour starting salary- Incentive raise after completed training", "$12 an hour"), ("$22 an hour", "Starting Pay Rate: $22/ hour (additional $1/hour shift premium)", "$22 an hour"),
        ("$40 an hour", "The hourly rate for this position, which is inclusive of the potential bonus value, is $40/hr. This", "$40 an hour"), ("$20 - $26 an hour", "Compensation: $20.00-$26.00 per instructional unit", "@"),
        ("$30 an hour", "Pay: $30 Per Batch delivery", "@"), ("$20 an hour", "$20/hr. Extra shifts available", "$20 an hour"), ("$9 an hour", "Number of Positions: 1 Pay Rate: $8.75/hour Location", "$8.75 an hour"), ("$17 - $22 an hour", "Pay: $17.25 - $21.80 per hour", "$17.25 - $21.80 an hour"), ("$17 - $22 an hour", "Pay: $17.25/hr to $21.80/hr", "$17.25 - $21.80 an hour"),
        ("$17 - $22 an hour", "Days $17.25 - $21.80, nights $17.40 - $22.10", "$17 - $22 an hour"), ("$17 - $22 an hour", "Pay: $17 - $22 per hour, or $17.25 - $21.80 nights", "$17 - $22 an hour"), ("$17 - $22 an hour", "Pay $17.25 now", "$17 - $22 an hour"),
        ("$8 an hour", "We offer a pay range of $8-to- $65 per hour, with the exact rate determined", "$8 - $65 an hour"), ("$20 an hour", "a $20.15 lunch voucher", "$20 an hour"), ("$20 an hour", "Pay: $19.75 per hour, $20.25 per hour at night", "$20 an hour"),
        ("$9.50 - $50 an hour", "Pay: $9.50 to $50 per completed order.", ""), ("$20 - $50 an hour", "$20 to $50 per visit, or $20 - $50 per hour", "$20 - $50 an hour"), ("$90K - $110K", "$90,000", "$90K - $110K"), ("", "$9 an hour", "")):
    assert fix(_s, _t) == ("" if _w == "@" else _w), (_s, _t, fix(_s, _t))
assert fix("$40 an hour", "Pay Rate: $40.00/Session : $45.00/Intake", lambda t_: "$45 an hour") == "" and fix("$15 an hour", "Starting Pay: $15/per class. Advancement to earn $34/hr", lambda t_: "$34 an hour") == ""
assert fix("$9 an hour", "Pay: $45/hour plus a $9/hour shift differential", lambda t_: "$45 an hour" if "$45" in t_ and "$9" not in t_ else "?") == "$45 an hour"
