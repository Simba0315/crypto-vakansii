"""The pay a posting states in its own words, for a job whose board gives none in its pay field (25 Dec 2026).

collect.pay_from_text() of the first days reads "$120,000 - $150,000" and "$18 - $21 an hour". It does not read a range with no unit beside it ("Pay Range: $18.00 - $21.66"),
pay by the week, the day or the month, the money's code behind the figure ("118,300 USD - 224,900 USD"), a range without its commas ("$120000 - $170000", "$95-125k"), nor pounds and
euros by the hour; and it was never run over the jobs stored before it came. On 25 Dec 2026, 546,000 of the 897,000 open jobs said "not listed", and more than 80,000 of them state
their pay in the text: all of Wawa's, Target's, CarMax's, NVIDIA's and RTX's among them.

told() takes every sum of money in the text with its unit and with the words on both sides, drops what is no wage of this person (a bonus, a stipend, a deductible, the company's
funding, pay for one visit or one mile, what top performers could earn) and answers only when what is left agrees. How two blind readings by a second reader judged it is in AGENT_NOTES.md."""
import re

SIGN = {"US$": "$", "USD": "$", "$": "$", "CA$": "CA$", "C$": "CA$", "CAD": "CA$", "A$": "A$", "AU$": "A$", "AUD": "A$", "NZ$": "NZD ", "NZD": "NZD ", "£": "£", "GBP": "£", "€": "€", "EUR": "€", "CHF": "CHF "}
_CODES = r"(?:USD|CAD|AUD|NZD|GBP|EUR|CHF)"
_CUR = rf"(?:US\$|CA\$|C\$|AU\$|A\$|NZ\$|(?<![A-Za-z$])\$|£|€|\b{_CODES}\b\s?[$£€]?)"
_N = r"(?:\d{1,3}(?:[,.]\d{3})+(?:[.,]\d{1,2})?|\d{1,6}(?:\.\d{1,2})?)(?!\d|[.,]\d|['’]?[sS]\b)"                      # not "$60s"
_K = r"(?:\s?[kK]\b)?"
_TO = r"\s*(?:-\s?to\s?-|-{1,3}|–|—|−|~|to|and|through|up to|bis|à|y|et|und)\s*"
# "$18 - 40 hours a week", "EUR 14.65 per hour - 50c above": the second figure is no pay
_NOT2 = r"(?!\d[\d.,]*\s?(?:c|cents?|%|th|nd|rd|days?|hours|hrs|weeks?|months?|years?|yrs|minutes?|mins?|shifts?|positions?|openings?|people)(?![\w/]))"
_HOUR, _WEEK = r"(?:hours?|hrs?|h|stunde|std|heure|hora|uur)", r"(?:weeks?|wk|woche|semaine)"
_MONTH, _YEAR = r"(?:months?|mo|monat|mois|mes|maand|mese)", r"(?:years?|yrs?|yr|annum|annu|jahr|an|año|jaar)"
_PER = r"(?:p?/\s?(?:(?:per|an?)\s)?|(?:per|an?|each|every|p|pro|par|por|im|al)\s)\s?"
_UNIT = (rf"(?P<{{0}}>(?:[^\S\n]*\(?(?:gross|brutto|bruto|brut|netto|net)\b\)?)?(?:\s*\(?(?:{_PER}(?:{_HOUR}|{_WEEK}|day|tag|{_MONTH}|{_YEAR})|per(?:hour|week|month|year))\b\.?|[^\S\n]*\(?(?:/?\s?(?:hourly|weekly|daily|monthly|annually|annual(?:ized|ised)?|yearly)|"
         r"p\.\s?[ah]\b\.?|pa|/?\s?ph|hrs?)\b\.?)?)")
MONEY = re.compile(rf"(?P<c1>{_CUR})\s?(?P<n1>{_N})(?P<k1>{_K})\+?(?P<d1>(?:\s?\(?{_CODES}\b\)?)?)" + _UNIT.format("u1") +
                   rf"(?:{_TO}(?:(?P<c2>{_CUR})\s?|{_NOT2})(?P<n2>{_N})(?P<k2>{_K})\+?(?P<d2>(?:\s?\(?{_CODES}\b\)?)?)" + _UNIT.format("u2") + ")?", re.I)
# the sign or the code behind the figures, or on one of them only: "45.000 € - 55.000 €", "118,300 USD - 224,900 USD", "30,000-110,000 USD/Year", "108,000.00 - $151,250"
_SIGN = rf"(?:€|£|\b{_CODES}\b|(?<=\d){_CODES}\b)"
BEHIND = re.compile(rf"(?<![\w$£€.,])(?P<n1>{_N})(?P<k1>{_K})\s?(?P<d1>(?:{_SIGN})?)" + _UNIT.format("u1") + rf"(?:{_TO}(?:(?P<c2>{_CUR})\s?|{_NOT2})(?P<n2>{_N})(?P<k2>{_K})\s?(?P<d2>(?:{_SIGN})?)" + _UNIT.format("u2") + ")?", re.I)

LABEL = re.compile(r"(?i)\b(?:salar\w+|compensation|comp|pay|pay ?scale|paid|pays|paying|wages?|rates?|remuneration|r[ée]mun[ée]ration|earn(?:s|ing|ings)?|OTE|on[- ]target earnings|starting (?:at|from)|hiring range|base|package|hourly|make|stipendio|"
                   r"(?:weekly|monthly|annual|yearly) (?:range|income)|gehalts?\w*|(?:stunden)?lohn|verg[üu]tung|salaire|sueldo|(?:range|band) for this (?:role|position|job)|this (?:role |position |job )?ranges? from)\b")
LABEL_AFTER = re.compile(r"(?i)^\W*Estimated Ranges displayed are|^\W*(?:in |of |as |is )?(?:the |our |this )?(?:(?:total|base|annual|gross|yearly|hourly|starting|expected|posted) )*(?:compensation|salary|pay|wage|base|OTE)\b")
STRONG = re.compile(r"(?i)\b(?:(?:pay|salary|compensation|hiring|wage|base|hourly|rate|starting)[ \w]{0,12}(?:range|scale|band|rate|details)|salary|pay|wage|compensation|comp|hourly)\b[^\n$£€.]{0,60}$")
# a heading that ends right at the sum: whatever stands before it speaks of something else ("(overtime as needed) Salary $45-$55")
DIRECT = re.compile(r"(?i)(?:\b(training|orientation|overtime|holiday|call|weekend|bonus|incentive|commission|shift|premium|additional|extra|max\w*|differential|retention|night|sick|per diem|signing|sign[- ]on|referral|plus)\W+)?"
                    r"\b(?:pay ?scale|pay|salary|wages?|compensation|hourly|base)(?: range| rate)?(?: is)?\s*[:–-]?\s*$")
# a range of levels, and the pair "Minimum: $18 / Maximum: $29": such a line has its label a line or two above
NEXT_LEVEL = re.compile(r"(?i)^\W*(?:and|or|min(?:imum)?|max(?:imum)?|(?:and |or )?(?:levels?|grades?|tiers?|zones?|bands?|step|[A-Z][A-Z]?\d|\d+\+?(?:\s?[-–]\s?\d+)?\+?\s*(?:years?|yrs?))\b.{0,40}|\(.{0,40}\))\W*$")
RATE_AFTER = re.compile(r"(?i)^\s*(?:hourly )?(?:starting|base) (?:rate|pay|wage|salary)\b")
OTE = re.compile(r"(?i)\b(?:OTE|on[- ]target|total (?:target )?(?:cash|compensation|earnings|comp)|first[- ]year|variable)\b")
WITH_SALES = re.compile(r"(?i)\bcommissions?\b[^#]*#|# (?!and also)[^#]*\b(?:including|includes?|inclusive|combined)\b[^#]*\bcommissions?\b|# [^#]*\bcommissions? (?:combined|included)")          # a total with the commission in it
OTE_AFTER = re.compile(r"(?i)[^\w.;|]*(?:\w+ )?(?:OTE|on[- ]target|total (?:target )?(?:cash|compensation|earnings|comp)|first[- ]year|variable)\b(?![^\n.;]{0,25}[:$£€])")
MOST = re.compile(r"(?i)\bmax(?:imum)?\b[^\n$£€\d]{0,25}$")
# what others earn, or what one could at best: "helped agents earn between", "top producers earn", "the potential to earn"
DREAM = re.compile(r"(?i)\b(?:top(?! pay\b| rate| wage)|agents|reps|producers?|closers?|setters?|people|earners?|performers?|creators?|partners|earning potential|potential (?:to|of|for|earnings?|income)|opportunity|opportunities|(?:could|easily|often|typically|usually) (?:earn|make|bring|see|take)|unlimited|uncapped|"
                   r"average [\w -]{3,40} earns|earns? you|alumni|graduates|go on to)\b[^\n.]{0,60}$")
# what makes a sum something other than this person's wage: the words before it, in its own sentence ...
NOT_BEFORE = re.compile(
    r"(?i)(?:\b(?:bonus(?:es)?|differentials?|premiums?|stipends?|allowances?|incentives?|reimburse\w*|deductible|contributions?|contribute\w*|match(?:ing)?|referrals?|discounts?|vouchers?|credits?|subsid\w+|perks?|"
    r"tuition|assistance|budget|fund(?:s|ing|ed)?|grants?|insurance|coverage|401\(?k\)?|hsa|fsa|gifts?(?: cards?)?|donors?|deposit|fees?|fines?|penalt\w+|prizes?|awards?|raised|raising|series [a-f]|valuation|valued|revenues?|arr|sales of|sales volume|quota|"
    r"deals?|contracts?|projects?|portfolio|assets|aum|budgets|transactions|spend|savings?|save|worth|donat\w*|commissions?|draw|tips?|signing|sign[- ]?on|retention|relocation|moving|per diem|equity|stock|options|rsus?|"
    r"add(?:s|ed|ing)?(?: an?)?|additional|extra|plus(?: an?)?|up to(?: an?(?: additional)?)?|as much as|on top|more than|over|upwards? of|exceed\w*|minimum wage|overtime|holiday pay|on[- ]call|call pay|(?<!post-)(?<!post )(?<!after )training|orientation|probation\w*|"
    r"uniforms?|boots?|tools?|phone|internet|equipment|wellness|education|learning|childcare|parking|commut\w*|travel|mileage|meals?|lunch|housing|bill rate|charge\w*|clients? pay|customers? pay|commission[- ]based earnings[^\n]{0,60}|gross margin|"
    r"average (?:ticket|order|sale|deal)|threshold|polic(?:y|ies)|dismemberment|disability|death|poverty|exemption|ACVs?|household|loans?|debt|lawsuit|settlement|value of|cost\w*|price[sd]?|pricing|purchas\w*|less than|at least|diffs?\b|float pay|trainer|workers['’]? comp\w*))\W{0,3}(?:\w+\W{1,3}){0,3}$|\b(?:rate|pay|salary|base|wage)\s\+\s*$|\byears?\s?=\W*$")
WHOLE = re.compile(r"(?i)^\W{0,2}(?:total )?for (?:the |a |an |this )?(?:(?:\d+|six|eight|ten|twelve)[- ]weeks?\b|summer|internship|season\b|program\b)")      # "$15,384.62 for a 10-week program"
DIFF = re.compile(r"(?i)\bdifferentials?\b[^\n;]{0,60}$")                                       # "Shift Differentials: $5.00/hour from 3p-11p, $7.50/hour from 11p-7a"
FAR = re.compile(r"(?i)\b(?:insurance|AD\s?&\s?D|HSA|FSA|401\(?k|dependents|tips?|tip pool)\b[^\n:$£€]{0,60}$")
# ... and right behind it
NOT_AFTER = re.compile(
    r"(?i)^[\s-]{0,2}(?:(?:in|of|as|for|toward|towards?|worth|annual|yearly|quarterly|monthly|one[- ]time|new hire|employee|company|performance|retention|potential|guaranteed|additional|discretionary|paid|cash|night|weekend|evening|shift|holiday|overnight|recruitment|recruiting|starting|hiring|loyalty|anniversary|your|a|an|the|our)[\s-]+){0,3}"
    r"(?::\d|\W*half[- ]day|spend\b|ad spend\b|(?:(?!(?:plus|with|and)\b)[\w/-]+[\s-]+){0,3}(?:differentials?|diff)\b|(?:(?:basic|employee|company|employer|paid|group|term|voluntary|supplemental|optional|of)\s+){0,5}(?:life|AD\s?&\s?D|insurance)\b|(?:realistic|earnings?|income)\s+potential|"
    r"(?:flat )?(?:rate |pay )?for (?:any )?(?:weekends?|over ?time|nights?|holidays?|on[- ]call|call|training|orientation|travel)\b|bonus(?:es)?|training|orientation|during training|while (?:in )?training|sign[- ]?(?:on|ing)|"
    r"premiums?(?! (?:benefits|medical|health|dental|vision))|stipends?|allowances?|incentives?|reimburse\w*|deductible|contributions?|match\b|referrals?|discounts?|vouchers?|credits?|gift|tuition|(?:(?!plus|with|and)\w+ )?(?:stipend|allowance|reimbursement)\b|over ?time\b(?! (?:as|may|avail|poss|req|when|if))|budget|fund(?:s|ing)?|grants?|coverage|deposit|fees?|revenues?|arr\b|sales\b|"
    r"assets|aum\b|million|billion|trillion|mm?\b|bn\b|b\b|commissions?|draw\b|tips?\b|gratuit\w*|raise\b|increase|more\b|off\b|value|relocation|retention|accident|business|company|compan\w+|loans?|equity|stock|options|wellness|travel|"
    r"(?:toward|towards|for (?:every|each)|per|/|each|every|a)\s?(?:mile|visit|session|shift|student|class|course|unit|load|stop|piece|order|deliver\w*|project|lesson|credit|person|lead|sale|policy|referral|diem|case|test|call|procedure|transaction|trip|run|route|"
    r"pay ?(?:check|period)|quarter|appointment|patient|client|word|page|event|game|article|video|minute|contact|encounter|door|car|vehicle|job|item|square|sq|gallon|ton|bag|room|night|weekend|family|child|dependent|ee\b|employee|user|seat|household|completed|half|"
    r"semester|trimester|term|season|installation|install|assessment|evaluation|report|read|scan|study|exam))")
HEADING = re.compile(r"[\s-]*[A-Z][\w&/-]*(?: [\w&/-]+){0,4}:")                                 # "$55.00 per hour Travel: May flex between": the next heading of a text without lines
_OTHER_UNIT = re.compile(r"(?i)^[^\w\n]{0,2}(?:(?:per|each|every|an?)\s+|/\s?)(?!hour|hr|h\b|week|wk|day|month|mo\b|year|yr|annu|part|full|based|plus)[a-z]")
# "$101,333 - $150,750 MXN/monthly", "MXN $156,000": a money these bounds do not fit
OTHER_MONEY = re.compile(r"(?i)^\W{0,2}(?:MXN|MXP|ISK|UYU|CRC|GTQ|DOP|EGP|PKR|BDT|KES|NGN|UAH|RUB|PLN|BRL|ARS|CLP|COP|SGD|HKD|TWD|NTD|INR|PHP|THB|IDR|VND|MYR|JPY|CNY|RMB|KRW|CZK|HUF|RON|SEK|NOK|DKK|ZAR|AED|SAR|TRY|ILS|JMD|TTD|pesos?|reais|rupees)\b")
MEXICO = re.compile(r"(?i)(?<!new )\bm[eé]xico\b(?!, ?(?:MO|ME|NY|IN|PA)\b)|\bMEX\b")
LATIN = re.compile(MEXICO.pattern + r"|\bargentina\b|\bchile\b|\bcolombia\b|\buruguay\b|dominican republic")
PESOS = re.compile(r"(?i)\b(?:sueldo|salario|mensual(?:es)?|quincenal|brutos|MX|pesos?)\b")
OTHER_BEFORE = re.compile(r"(?i)\b(?:MXN?|PLN|BRL|ARS|CLP|COP|SGD|HKD|TWD|NTD?|INR|PHP|THB|IDR|VND|MYR|JPY|CNY|RMB|KRW|ZAR|JMD|TTD|R|S)\s?$")
CUT_LOW = re.compile(r"[$£€]\s?\d[\d.,]*\s?[kK]?\+?\s*(?:-|–|—|to|and)\s*$")                      # "$115,00 to $130,000"
PIECE = re.compile(r"(?i)[$£€]\s?\d[\d,.]*\s?(?:usd)?\s*(?:per|/|for each|an?|each)\s?(?:\w+[ -]){0,2}(?:order|delivery|drop|inspection|report|assignment|visit|session|student|encounter|evaluation|appointment|patient|class|course|credit|lesson|mile)\b")
# work nobody does at these rates in the US: what the text names is an extra, a bonus or a slip ("Additional $8.00 per hour!", "a $15,000.00 starting bonus")
CLINIC = re.compile(r"(?i)\b(?:RN|R\.N\.|registered nurse|nurse practitioner|physician|surgeon|respiratory therapist|physical therapist|occupational therapist|pharmacist|nurse anesthetist|CRNA|dentist)\b")
NO_CLINIC = re.compile(r"(?i)\b(?:assistant|aide|tech\w*|scribe|student|extern\w*|intern\w*|resident|fellow\w*|liaison|recruiter|clerk|coordinator|secretary|relations|support|trainee|sales|volunteer|instructor|faculty)\b")
SENIOR = re.compile(r"(?i)\b(?:senior|sr|principal|director|engineer|attorney|superintendent|architect|scientist|controller)\b")
JUNIOR = re.compile(r"(?i)\b(?:intern\w*|co-?op|trainee|apprentice\w*|student|assistant|fellow\w*|part[- ]time|volunteer|junior|jr)\b")


def too_low(sym, hi, unit, title):
    """Whether a sum in US dollars is below what this title is ever paid by its unit."""
    if sym != "$": return False
    if CLINIC.search(title or "") and not NO_CLINIC.search(title): return hi < {"hour": 14, "year": 30000}.get(unit, 0)
    return unit == "year" and hi < 24000 and bool(SENIOR.search(title or "")) and not JUNIOR.search(title)


HIGH = re.compile(r"(?i)physician|doctor|\bM\.?D\b|\bD\.?O\b|surg|an[a]?esthe|crna|psychiatr|dent|\w+ologist|locum|hospitalist|radiolog|attorney|counsel|lawyer|expert|consult|advisor|partner|pilot|optomet|podiat|medic|engineer|developer|architect|scientist|director|designer|executive")

BY_HOUR = re.compile(r"(?i)\b(?:pay|pay ?scale|wages?|rate|salary|compensation|hiring|starting)\b[^$£€]{0,75}$")
_BEFORE_UNIT = re.compile(r"(?i)\b(hourly|weekly|daily|monthly|annual(?:ized|ly)?|yearly|(?:per|an|/)\s?hour|(?:per|a|/)\s?(?:week|day|month|year)|per annum)\b[^\n.;!?$£€]{0,70}$")
_HOURS = re.compile(r"(?i)\b\d+(?:\.\d+)?(?:\s?(?:-|–|to)\s?\d+)?\+?[ -]*(?:hours?|hrs?|days?|shifts?|nights?)[ /]*(?:per |a |each )?\s*(?:work ?)?(?:week|day|month)\b")
AFTER_UNIT = re.compile(r"(?i)^\s*(?:on )?(?:average |avg\.? |gross |base |estimated )*(hourly|weekly|monthly|annual(?:ly)?|yearly|per annum) (?:average|pay|wages?|salary|gross|earnings|compensation|rate|base)\b")
UNITS = (("hour", re.compile(r"(?i)hour|\bhrs?\b|\bstd\b|stunde|heure|hora|uur|(?<![a-z])h\b|\bph\b")), ("week", re.compile(r"(?i)week|\bwk\b|woche|semaine")), ("day", re.compile(r"(?i)day|daily|\btag\b")),
         ("month", re.compile(r"(?i)month|\bmo\b|monat|mois|\bmes\b|maand|mese")), ("year", re.compile(r"(?i)year|\byrs?\b|annu|p\.?\s?a\b|jahr|\ban\b|año|jaar")))
# what one person earns, in the unit; dollars, pounds and euros are close enough for these bounds
BOUNDS = {"hour": (7.25, 400), "day": (60, 3000), "week": (290, 9000), "month": (900, 30000), "year": (15000, 900000)}
SPREAD = 5

# whose dollar a bare "$" is: a job in Canada or Australia is paid in its own; everywhere else outside the US build.own_dollars() decides by the amount
_US = re.compile(r"\bU\.?S\.?A?\b|\bUnited States\b")
_CANADA = re.compile(r"(?i)\bcanada\b|(?<!CA-)(?<!CA - )\bontario\b(?!, ?(?:CA|california)\b)|\bbritish columbia\b|\bqu[eé]bec\b|\balberta\b|\bmanitoba\b|\bsaskatchewan\b|\bnova scotia\b|\bnew brunswick\b|\btoronto\b(?!, ?OH)|\bvancouver\b(?!, ?W)|"
                     r"\bmontr[eé]al\b|\bottawa\b(?!, ?(?:IL|KS|OH))|\bcalgary\b|(?:^|[,(-] ?)(?-i:ON|BC|QC|AB|MB|SK|NS|NB|NL)(?![\w-])")
_AUSTRALIA = re.compile(r"(?i)\baustralia\b|\bsydney\b|\bmelbourne\b(?!, ?FL)|\bbrisbane\b(?!, ?CA)")
_OWN = re.compile(r"(?i)new zealand|auckland|singapore|hong kong|\btaiwan\b|(?<!new )\bm[eé]xico\b(?!, ?(?:MO|ME|NY|IN|PA)\b)|\bbra[sz]il\b|\bargentina\b|\bchile\b|\bcolombia\b|\buruguay\b|\bjamaica\b(?!, ?(?:NY|new york))|\btrinidad\b|dominican republic")


def dollar(place, code="", title=""):
    """The sign for a "$" in the posting of a job at `place`; code: the letters the text puts beside the figure ("USD")."""
    if re.fullmatch(r"(?i)\W*(?:remote|hybrid)?\W*", place or ""): place = title
    ca, au, us = _CANADA.search(place or ""), _AUSTRALIA.search(place or ""), _US.search(place or "")
    if code and code != "USD": return SIGN.get(code, "")
    if us or not (ca or au or _OWN.search(place or "")): return "$"
    return "US$" if code else "CA$" if ca else "A$" if au else "$"


def _num(n, k):
    m = re.fullmatch(r"(\d{1,3}(?:[.,]\d{3})+)(?:[.,](\d{1,2}))?", n)                              # 45.000,00 and 45,000.00
    v = float(re.sub(r"[.,]", "", m[1]) + "." + (m[2] or "0")) if m else float(n)
    return v * (1000 if k.strip() else 1)


def _unit(s): return next((u for u, rx in UNITS if rx.search(s)), "") if s and s.strip() else ""


def _c(v): return f"{v:,.0f}" if v == int(v) else f"{v:,.2f}"


def write(sym, lo, hi, unit):
    """As collect.tidy_pay() writes it: "$85K - $110K", "$18 - $21.66 an hour", "$1,500 - $2,000 a week"."""
    if unit == "year": return f"{sym}{lo / 1000:,.0f}K - {sym}{hi / 1000:,.0f}K" if round(hi / 1000) > round(lo / 1000) else f"{sym}{lo / 1000:,.0f}K"
    if unit in ("month", "week", "day"): lo, hi = round(lo), round(hi)
    w = "an hour" if unit == "hour" else f"a {unit}"
    return f"{sym}{_c(lo)} - {sym}{_c(hi)} {w}" if hi > lo else f"{sym}{_c(lo)} {w}"


def _tidy(text):
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]", "", re.sub(r"[\xa0\u202f\u2009]", " ", text or ""))
    text = re.sub(r"\((?:[$£€]|USD|GBP|EUR|CAD)\)", " ", text)                                       # "Salary Min ($)"
    text = re.sub(r"(?<=\d)['’](?=\d{3}(?!\d))", ",", text)                                             # "$60'000"
    text = re.sub(r"(?<![\d.,])(\d{1,3}\.\d{4,6})(?!\d)", lambda m: f"{float(m[1]):.2f}", text)               # "$21.7125"
    text = re.sub(r"(?<![\d.,])(\d{1,2}\.\d{3})(?!\d)(?=(?:\s?(?:-|–|to|and)\s?\$\s?\d+\.\d+)?\s*(?:per|an|/)\s?(?:hour|hr))", lambda m: f"{float(m[1]):.2f}", text)
    text = re.sub(r"(?<![\d.,])(\d{2,3},\d{3})0(?!\d)", r"\1", text)                                    # "$190,0000"
    text = re.sub(rf"([$£€]\s?{_N}{_K}\s?(?:-|–|—|to)\s?[$£€]\s?)(\d{{2,3}},\d0)(?=(?:\.00?)?(?![\d,]))", r"\g<1>\g<2>0", text)      # "$89,000 - $118,00"
    text = re.sub(rf"([$£€]\s?{_N}{_K})\s?(?:-|–|—|\|)\s?[$£€]\s?{_N}{_K}\s?(?:-|–|—|\|)\s?([$£€]\s?{_N})", r"\1 - \2", text)         # the lowest, the middle and the highest
    text = re.sub(r"([\dkK])\.(?=\s?(?:/|-|–))", r"\1", text)                                            # "$88,126./yr. - ", "$90K. - $130K"
    text = re.sub(r"([$£]\s?\d{1,3}) (\d[05]0)(?![\w(%.,-])", r"\1,\2", text)                             # "$120 000"
    text = re.sub(r"(\d)\+([kK]\b)", r"\1\2", re.sub(r"(\d)(?:, | ,)(\d{3}\b)", r"\1,\2", text))                                                # "$48, 000"
    text = re.sub(r"(?<=€)\s?(\d{1,3}),(\d{2})(?![\d,.])|(?<![\d.,])(\d{1,3}),(\d{2})(?=\s?(?:€|EUR\b))", lambda m: f"{m[1] or m[3]}.{m[2] or m[4]}", text)      # "€12,31"
    text = re.sub(r"(?<![\d.,])(\d{1,3}) (\d{3})[.,](\d\d)(?=\s?(?:€|EUR\b)|\s?(?:-|–|—|to|bis)\s?\d{1,3} \d{3}[.,]\d\d\s?(?:€|EUR\b))", r"\1\2.\3", text)                 # "33 520.00 - 46 090.00 EUR"
    return re.sub(r"(?<![\d.,])(\d{1,3}) (\d{3})(?=\s?(?:€|EUR\b)|\s?(?:-|–|—|to|bis)\s?\d{1,3} \d{3}\s?(?:€|EUR\b))|(?<=€)\s?(\d{1,3}) (\d{3})(?!\d)", lambda m: (m[1] or m[3]) + (m[2] or m[4]), text)      # "46 100 EUR"


LIST = re.compile(r"(?i)(?:\s*(?:\+|&|and|,)\s*(?:benefits|equity|bonus|stock|commissions?|incentives?)\b(?:\s*\([^)]*\))?)+\s*:?\s*$")                # "Salary + Benefits + Equity (if applicable)"
RANGES = re.compile(r"(?i)\b(?:pay|salary|compensation|wage|hiring|rate)s? ranges?\W*\n")


def _before(text, a):
    """The words before a sum: of its own sentence, and (looser) of the heading or line over it when it opens its line."""
    line = text[max(0, a - 160):a]
    head, _, own = line.rpartition("\n")
    own = re.split(r"[.!?;]\s+|•", own)[-1] if own.strip(" -–•*·:\t") else ""
    if own: return own, own
    head = head.rstrip().split("\n")[-1]
    if re.search(r"[:]\s*\S.*\w\W*$", head) and not re.search(r":\s*$", head) and not LABEL.search(head): return "", ""              # "Hours: Per Diem": a line of its own, no heading
    head = LIST.sub("", head)
    last = re.split(r"[.!?;]\s+|•", head)[-1]
    return ("" if re.search(r"[.!?]$", head) else last), last


def sums(text):
    """Every sum in the text: (start, end, match, low, high, unit, whether the unit stands beside it, words before, looser words before, words after, whether it is a line of its own)."""
    found = [(m.start(), -m.end(), m) for m in MONEY.finditer(text)]
    for m in BEHIND.finditer(text):
        if not (m["d1"] or m["c2"] or m["d2"]): continue
        if not (m["d1"] or m["d2"]) and not ("," in m["n1"] or "." in m["n1"] or m["k1"].strip()): continue        # "Grade 12 - $15.50"
        found.append((m.start(), -m.end(), m))
    out, end, last = [], -1, None
    for a, b, m in sorted(found, key=lambda f: f[:2]):
        b = -b
        if a < end: continue
        end = b
        before, loose = _before(text, a)
        after = ("." if m[0].rstrip().endswith(".") else "") + text[b:b + 90].split("\n¶")[0]
        alone = bool(m["n2"]) and not text[:a].rpartition("\n")[2].strip(" -–•*·:\t") and (m[0].endswith("\n") or not text[b:].partition("\n")[0].strip(" .*"))
        starts = bool(m["n2"]) and not text[:a].rpartition("\n")[2].strip(" -–•*·:\t")
        k1, k2 = m["k1"] or "", m["k2"] or ""
        lo = _num(m["n1"], k1); hi = _num(m["n2"], k2) if m["n2"] else lo
        if m["n2"] and not k1.strip() and lo < 1000 and (k2.strip() or hi >= 15000 and lo * 1000 <= hi): lo *= 1000                    # "$95-125k", "$190-225,000"
        if m["n2"] and k1.strip() and not k2.strip() and hi < 1000: hi *= 1000
        unit = _unit(m["u2"]) or _unit(m["u1"])
        said = bool(unit)
        if not unit:
            u = AFTER_UNIT.match(after) or _BEFORE_UNIT.search(_HOURS.sub(" ", loose))
            if u: unit = _unit(u[1])
        if not unit and re.match(r"(?i)\W*Estimated Ranges displayed are Monthly for Salaried roles OR Hourly", after): unit, said = ("month" if lo >= 900 else "hour"), True
        if unit == "month" and 15000 <= lo <= hi <= 30000 and not said and re.search(r"(?i)\bmonthly (?:base )?(?:salary|pay|stipend|compensation|rate|wage)(?: range)?(?: of| is)?\W*$", loose): said = True      # "Monthly Salary of $16,500"
        if lo >= 15000 and not said: unit = "year"
        if unit == "year" and 7.25 <= lo <= hi <= 150: unit = "hour" if (m["n2"] or "." in m["n1"]) and (STRONG.search(loose) or m["n2"] and LABEL.search(loose) or re.search(r"(?i)\b(?:min|max)\W*(?:USD)?\W*$", loose)) else ""                 # "Annual Salary $36.63 - $57.49", "USD $23.50 - USD $29.00 /Yr."
        if not unit and 7.25 <= lo <= hi <= 150 and not k1.strip() and (
                alone and "." in m["n1"] and "." in m["n2"] or (m["n2"] or "." in m["n1"] or re.search(r"(?i)rate|hour|wage", loose[-45:])) and (BY_HOUR.search(loose) or LABEL_AFTER.match(after))): unit = "hour"
        if not unit and m["n2"] and "." in m["n1"] and "." in m["n2"] and 7.25 <= lo <= hi <= 150 and RANGES.search(text[max(0, a - 260):a]): unit, alone = "hour", True
        near = last and a - last[0] < 60 and last[1] and last[2] / 3 <= lo <= last[2] * 3 and not re.search(r"(?i)[a-z]{4}|[.;!?]\s", re.sub(r"(?i)minimum|maximum|salary|range", "", text[last[0]:a]))
        if not unit and near: unit = last[1]
        last = (b, unit, lo)
        out.append((a, b, m, lo, hi, unit, said, before, loose, after, alone or bool(near) or starts and said))
    return out


ANY = re.compile(rf"[$£€]|{_CODES}")


def told(text, place="", title=""):
    """The pay the posting states, as collect.tidy_pay() writes it, or ""."""
    if re.search(r"(?i)owner[- ]?operator|lease[- ]purchase", title): return ""             # what a truck brings in, not a wage
    if not ANY.search(text or ""): return ""
    if _OWN.search(place or "") and re.search(r"\$\s?\d{1,3}(?:[.,]\d{3}){2}", text): return ""             # millions of pesos
    text = _tidy(text)
    got, piece = [], bool(PIECE.search(text))
    all_ = sums(text)
    towns = sum(1 for f in all_ if f[2]["n2"] and f[5] == "year" and 25000 <= f[3] < f[4] <= 2 * f[3]) > 1             # "Los Angeles - $89,100 to $124,800 - Boston - $93,000 to $130,200"
    for a, b, m, lo, hi, unit, said, before, loose, after, alone in all_:
        if not unit or hi < lo: continue
        line = after.split("\n")[0]
        low, top = BOUNDS[unit]
        if not (low <= lo and hi <= top and hi <= SPREAD * lo): continue
        if unit == "hour" and (piece and not said or hi > 150 and not HIGH.search(title)): continue        # "Most surveys pay $9.50"; "$223 per hour" for a sales specialist is a slip of the hand
        head = DIRECT.search(before)
        if NOT_BEFORE.search(before) and not (head and not head[1]) and not RATE_AFTER.match(after) and not (m["n2"] and re.search(r"(?i)\b(?:make|earn|pays?) up to\W*$", before)): continue
        if DIFF.search(before) and not head or unit != "hour" and not said and WHOLE.match(line) or not m.groupdict().get("c1") and re.search(r"\d $", text[max(0, a - 2):a]): continue                  # "1 300 000 - 1 630 000 EUR"
        if FAR.search(before) or NOT_AFTER.search(line) and not HEADING.match(line) or _OTHER_UNIT.search(after) or OTHER_MONEY.match(after) or OTHER_BEFORE.search(text[max(0, a - 5):a]) or CUT_LOW.search(text[max(0, a - 25):a]): continue
        label = bool(LABEL.search(loose)) or bool(LABEL_AFTER.match(after)) or alone or bool(NEXT_LEVEL.match(loose) and LABEL.search(text[max(0, a - 260):a]))
        if not label and not (said and (unit == "hour" and not piece or unit == "year" and m["n2"] and not before)) and not (towns and m["n2"] and unit == "year"): continue
        dream = bool(DREAM.search(before)) or bool(re.search(r"(?i)\btop (?:perf|earn|produc|sales|rep)", line)) or bool(re.match(r"\W*(?:potential|possible)", line))
        if dream and unit != "hour": continue
        code = re.sub(r"[\s()]", "", m["d2"] or m["d1"] or "").upper()
        if not code and re.match(r"(?i)^[\s(]*(?:gross |net )?(?:in )?(?:USD|US dollars)\b", line): code = "USD"                                    # "$5,000 - $9,500 per month (Gross in USD)"
        raw = re.sub(r"\s", "", m.groupdict().get("c1") or m["c2"] or code).upper(); raw = raw if raw in SIGN else raw.rstrip("$£€")
        sym = dollar(place, code if code in SIGN else "USD" if raw in ("USD", "US$") else "", title) if raw in ("$", "US$", "USD") else SIGN.get(raw, "")
        # a "$" in Mexico or Colombia is a peso unless the sum makes sense in US dollars only
        if raw == "$" and code != "USD" and LATIN.search(place or title or "") and not _US.search(place or "") and not re.search(r"\bUSD?\b", line[:40]) and (
                MEXICO.search(place or title) and (unit == "month" and hi > 6500 or unit == "week" and hi > 1500) or unit == "year" and (lo < 24000 or hi > 160000) or PESOS.search(before[-60:] + " " + line[:40])): continue
        if too_low(sym, hi, unit, title): continue
        if sym: got.append((sym, lo, hi, unit, 2 if STRONG.search(loose) else int(label), a, bool(MOST.search(loose)) and hi == lo, dream or bool(OTE.search(loose[-45:]) or OTE_AFTER.match(line) or unit != "hour" and not re.search(r"(?i)\bbase\b", before[-60:]) and WITH_SALES.search(before[-60:] + " # " + line[:60]))))
    if any(not g[7] for g in got): got = [g for g in got if not g[7]]                        # the basic pay beside the hoped-for total
    if not got or all(g[6] for g in got): return ""                                           # a maximum alone is no pay
    # the first labelled one decides; a figure of the same unit outside of it means the text holds several rates: the widest range when they lie close or overlap, nothing when they do not
    got.sort(key=lambda g: (g[6], -g[4], g[5]))
    sym, lo, hi, unit = got[0][:4]
    same = sorted({g[1:3] for g in got if g[0] == sym and g[3] == unit})
    a_, z_ = same[0][0], max(g[1] for g in same)
    if a_ < lo * .985 or z_ > hi * 1.015:
        joined, top = True, same[0][1]
        for x, y in same[1:]: joined, top = joined and x <= top, max(top, y)
        if z_ > (2.5 if joined or any(g[6] for g in got) else 1.5) * a_: return ""
        lo, hi = a_, z_
    return write(sym, lo, hi, unit)


for _t, _p, _j, _w in (
        # how employers write it (each line is a posting of 24 Dec 2026)
        ("Pay Range: $18.00 - $21.66", "", "", "$18 - $21.66 an hour"), ("Hourly Range\n$19.37 to $21.13", "", "", "$19.37 - $21.13 an hour"), ("Compensation Range:\n118,300 USD - 224,900 USD", "", "", "$118K - $225K"),
        ("Salary Min ($) USD $108.72 Salary Max ($) USD $239.93", "Camden, NJ", "Psychiatrist PRN", "$108.72 - $239.93 an hour"), ("Min\nUSD $18.00/Yr.\nMax\nUSD $23.98/Yr.", "", "", "$18 - $23.98 an hour"),
        ("The base salary is $95-125k", "", "", "$95K - $125K"), ("base pay range for this role is $190-225,000 annually", "", "", "$190K - $225K"), ("Compensation: $120000 - $170000", "", "", "$120K - $170K"),
        ("Drivers are paid $1,500-$1,600 per week", "", "", "$1,500 - $1,600 a week"), ("Salary: €4,170–€5000 gross/month", "Kaunas", "", "€4,170 - €5,000 a month"), ("Salario: 45.000 € - 55.000 € brutos", "Madrid", "", "€45K - €55K"),
        ("The expected hourly rate for this position is 20 USD – 71 USD.", "", "", "$20 - $71 an hour"), ("Base Hourly Wage Range : Hourly: $21.00 $26.00", "", "", "$21 - $26 an hour"), ("SALARY RANGE : $89,000 - $118,00 (to be determined", "", "", "$89K - $118K"),
        ("The pay range for this role is $22.74--$37.93.", "", "", "$22.74 - $37.93 an hour"), ("Pay info: MSP1 $65,000-$80,000-$95,000", "", "", "$65K - $95K"), ("SALARY: £36,500 PLUS BONUS", "", "", "£36K"),
        ("base salary ranges are:\n165,000 - 225,000 USD\nall other states: 146,000 - 206,000 USD", "", "", "$146K - $225K"), ("Pay: $15 per hour plus $2.50/hour shift differential", "", "", "$15 an hour"),
        ("Competitive pay: $18.50 per hour, plus a $5,000 sign-on bonus", "", "", "$18.50 an hour"), ("OUR HELPERS CAN MAKE UP TO: $18.00-$20.00 per hour", "", "", "$18 - $20 an hour"), ("Base salary: $57,000. On-target earnings: $75,000", "", "", "$57K"),
        # whose dollar it is
        ("Pay: $25.50 per hour", "Vancouver, WA", "", "$25.50 an hour"), ("Pay: $25.50 per hour", "Vancouver, British Columbia", "", "CA$25.50 an hour"), ("Pay: $16.50 per hour", "Albuquerque, New Mexico", "", "$16.50 an hour"),
        ("Pay: $16.50 per hour", "Ontario, CA, USA", "", "$16.50 an hour"), ("Pay: $30 per hour", "Melbourne, FL", "", "$30 an hour"), ("Pay: $35 per hour", "Melbourne, Australia", "", "A$35 an hour"), ("Rate: $28.29-$30.29 USD per hour", "Remote - Canada", "", "US$28.29 - US$30.29 an hour"),
        # what is no pay of this person
        ("Expected base: $101,333 - $150,750 MXN/monthly", "Mexico", "", ""), ("We raised $116M and pay for lunch", "", "", ""), ("Pay: a $5,000 sign-on bonus", "", "", ""), ("Our average reps earn $190K in their first full year", "", "", ""),
        ("$100 annual Wellness Reimbursement", "", "", ""), ("Willingness to pay a $30 annual DME fee", "", "", ""), ("Most surveys pay $9.50 to $50 per completed order", "", "", ""), ("capacity to make major gifts of $25,000 or more", "", "", ""),
        ("Salary: competitive. 401(k) match up to $5,000 a year", "", "", ""), ("up to $1,000,000 in life insurance; pay every Friday", "", "", ""), ("ANNUAL GROSS SALARY IN THE UPPER $50S", "", "", ""), ("Pay: $1.05 per mile", "", "", ""),
        # found among the highest and the lowest sums of the first run (25 Dec 2026)
        ("WEEKENDER DIFF - $8/hr. STACKED ON TOP OF BASE PAY.", "Etters, PA", "ER Registered Nurse", ""), ("**PRN RN Rate + $8.00 per hour**", "Savannah, TN", "Med/Surg", ""), ("will receive float pay of $9.00 per hour", "Springfield, MO", "", ""),
        ("Shift Differentials: $5.00/hour from 3p-11p, $7.50/hour from 11p-7a", "Waterloo, IA", "Cook", ""), ("a competitive salary and a $15,000.00 starting bonus", "", "", ""), ("Competitive compensation including a $20k recruitment incentive", "", "", ""),
        ("loyalty bonuses along the way: 10 years = $10,000 20 years = $20,000 30 years = $30,000", "", "", ""), ("Provides own workers' comp for $500k minimum", "", "", ""), ("paid social buying, including ownership of accounts with €500k+ in monthly spend", "Berlin", "", ""),
        ("The estimated base salary for this role is $760,508 MXP annually", "Remote - Mexico", "", ""), ("MX Salary Range: $367,400 - $450,000", "Remote - Mexico", "", ""), ("the estimated pay rate is $725,000 ISK per month", "Reykjavík", "", ""),
        ("Sueldo base mensual de $15,000 brutos", "Mexico", "", ""), ("Salary Range: $8–$12 per hour", "Mexico", "", "$8 - $12 an hour"), ("Salary: $60,000 - $80,000 a year", "Remote - Mexico", "", "$60K - $80K"), ("The base salary range is 1 300 000 - 1 630 000 EUR.", "Czechia", "", ""),
        ("Internship compensation is $15,384.62 for a 10-week program", "", "", ""), ("Compensation: Monthly Salary of $16,500 plus a signing bonus", "", "", "$16,500 a month"), ("Pay: $16 per hour plus shift differential of $2", "", "", "$16 an hour"),
        ("Compensation: $20 an hour for 10 weeks at 40 hours per week", "", "Sales Internship", "$20 an hour"), ("What makes this role different: $48–$55/hour, based on experience", "", "", "$48 - $55 an hour"), ("Annual Salary Range: 33 520.00 - 46 090.00 EUR", "Athens", "", "€34K - €46K"),
        ("The salary range for this role is $5,000 - $9,500 per month (Gross in USD)", "Mexico, Remote", "", "US$5,000 - US$9,500 a month"), ("Pay: +$42.00 per hour", "", "Respiratory Therapist", "$42 an hour"), ("Monthly Base Salary: $40,000–$45,000", "", "", "$40K - $45K"),
        ("The pay range for this role is: 30.00 - 38.00 USD per hour (Pen 1808)", "Anaheim, CA", "Senior Welder", "$30 - $38 an hour"), ("Sueldo Bruto Mensual: $50, 000 - 55,000", "Mexico, MEX", "", ""),
        ("Night differential available. Pay: $34 per hour", "", "Registered Nurse", "$34 an hour"),
        ("Pay: $2,400 a week gross", "", "Owner-Operator Truck Driver", ""), ("Maximum annual salary: $120,000", "", "", ""), ("", "", "", "")):
    assert told(_t, _p, _j) == _w, (_t, _p, told(_t, _p, _j), _w)
