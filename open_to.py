"""The countries a remote posting says it is open to, read from its own text: "Location: Remote (US only)", "must reside in Canada" (24 Dec 2026).

11,232 open remote jobs had a place line that said "Remote" and nothing more, so they had no JobPosting markup (Google reads a remote job only with the countries
it is open to) and stood in "Remote, open to my country" for everybody. The text of one in eight names the country in so many words. Only such words count: where the
company, the manager or the customers are, a time zone, a pay range, a benefit, a wish ("preferred") say nothing. A second reader answered the same question for 140
postings without seeing these answers: 125 the same, none with a country that the posting does not name for the person hired (24 Dec 2026).

    python3 open_to.py          # its own tests
"""
import html, re

# a place line that says "remote" and names no place at all
BARE_REMOTE = re.compile(r"(?i)\b(?:fully|100%|remote(?:ly)?|work(?:ing)? from home|home|home[- ]?based|office|based|virtual|telecommute|jobs?|positions?|roles?|flexible|nationwide|location|hq|or|and|n/?a)\b|[\W_]")
_BR = re.compile(r"</?(?:p|li|br|h\d|div|ul|ol|tr)\b[^<>]*>", re.I)
_NAMES = {"United States": r"(?:the )?(?:(?:continental|contiguous|lower 48|mainland) )?(?-i:U\.? ?S\.?(?: ?A\.?)?|(?<!Latin )(?<!North )(?<!South )(?<!Central )America)(?![\w-]*[a-z])|(?:the )?(?:(?:continental|contiguous|mainland) )?united states(?: of america)?|(?:the )?conus\b", "United Kingdom": r"(?:the )?(?-i:U\.? ?K\.?)(?![a-z])|(?:the )?united kingdom|great britain|england|scotland|wales",
          "United Arab Emirates": r"(?:the )?(?-i:UAE)|(?:the )?united arab emirates|dubai|abu dhabi", "Czech Republic": r"(?:the )?czech republic|czechia", "Netherlands": r"(?:the )?netherlands", "Philippines": r"(?:the )?philippines", "South Korea": r"south korea|korea", "Turkey": r"turkey|türkiye",
          "Mexico": "(?<!new )mexico", **{n: n.lower() for n in ("Canada Brazil Argentina Colombia Chile Peru Uruguay Ecuador Guatemala Panama Honduras Nicaragua Bolivia Paraguay Venezuela Jamaica India Pakistan Bangladesh Nepal Vietnam Indonesia Malaysia Singapore Thailand Japan China Taiwan Australia Germany France Spain Portugal "
                                    "Italy Poland Ukraine Romania Moldova Belgium Ireland Switzerland Austria Sweden Norway Denmark Finland Iceland Greece Israel Egypt Nigeria Kenya Ghana Uganda Rwanda Ethiopia Morocco Tunisia Lebanon Kazakhstan Armenia Azerbaijan Serbia Croatia Bulgaria Hungary Slovakia Slovenia Estonia Latvia Lithuania Cyprus Malta").split()},
          "Hong Kong": "hong kong", "New Zealand": "new zealand", "South Africa": "south africa", "Saudi Arabia": "saudi arabia", "Sri Lanka": "sri lanka", "Costa Rica": "costa rica", "Dominican Republic": "(?:the )?dominican republic", "El Salvador": "el salvador", "North Macedonia": "north macedonia",
          "Latin America": r"(?-i:L[Aa][Tt][Aa][Mm]|LAC)|latin america(?:n countr\w+)?|south america|central america", "EU": r"(?:the )?(?-i:E\.?U\.?|EEA)(?![a-z])|(?:the )?european union(?: countr\w+)?|(?:the )?european economic area", "Europe": r"europe(?:an countr\w+)?(?! union| economic)", "Eastern Europe": r"(?:central and )?eastern europe", "North America": "north america",
          "EMEA": r"(?-i:EMEA)", "APAC": r"(?-i:APAC)|asia[- ]pacific", "Southeast Asia": "south[- ]?east asia", "Africa": "(?<!South )africa", "Asia": r"(?<!southeast )(?<!south-east )(?<!south east )asia(?![- ]pacific)", "Middle East": r"(?:the )?middle east|(?-i:MENA)"}
_STATES = ("Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|New Hampshire|New Jersey|New Mexico|New York|North Carolina|"
           "North Dakota|Ohio|Oklahoma|Oregon|Pennsylvania|Rhode Island|South Carolina|South Dakota|Tennessee|Texas|Utah|Vermont|Virginia|Washington(?! ?,? ?D)|West Virginia|Wisconsin|Wyoming")
_ST2 = "A[LKZR]|C[AOT]|D[EC]|FL|GA|HI|I[DLNA]|K[SY]|LA|M[EDAINSOT]|N[EVHJMYCD]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[TA]|W[AVIY]"
_LANDRX = [(n, re.compile(rf"(?i)(?<![\w-])(?:{rx})(?![\w])")) for n, rx in _NAMES.items()]
_ONE = "(?:" + "|".join(sorted(_NAMES.values(), key=len, reverse=True)) + "|(?-i:" + _STATES + "|" + _ST2 + "))"
# one land or a list of them; "US-based", "US only"; what follows must not turn it into an hour, a client or an office
_LIST = rf"{_ONE}(?![\w])(?:(?:\s*(?:,|/|;|&|\+)\s*(?:and |or )?|\s+(?:and|or|and/or|plus)\s+)(?:anywhere in |in )?{_ONE}(?![\w]))*(?:\s*\((?:including|incl\.?) {_ONE}\))?"
_AFTER = rf"(?!\s*(?:,|/|&|\+|and|or|and/or|plus)\s*(?:and |or )?{_ONE}(?![\w]))" + r"(?!\s*(?:-|–)?\s*(?:hours?|time\b|time ?zones?|timezones?|business|eastern|central|pacific|mountain|est\b|east coast|west coast|working|work hours|market|markets|clients?|customers?|offices?|hq|headquarter\w*|holidays?|team|teams|compan\w+|citizen\w*|dollars?|government|federal|payroll|entity|accounting|gaap|tax|visa|passport|shifts?|overlap|based (?:company|clients?|customers?|team|employer|startup|firm|business)))"
_BE = r"(?:be (?:physically |currently |permanently )?(?:based|located|resid(?:ing|ents?)|living|domiciled|a (?:legal |permanent |current )?resident)|(?:currently |physically |legally |permanently )?(?:reside|live|be a resident)(?: and work| and be authorized to work)?|work remotely|work|(?:be )?(?:legally )?authorized to work and (?:be )?(?:physically |currently )?(?:located|based|reside|live))"
_IN = r"\s+(?:in|within|from|throughout|across|of|(?:from )?anywhere (?:in|within|across)|(?:in|within|from) (?:any (?:of )?)?(?:one of )?(?:the |these )?(?:following |listed |approved )?(?:us |u\.s\. )?(?:states?|countries|locations|regions|areas?)(?:\s*(?::|-|–|\()|\s+of)?)\s*\(?\s*"
_FORMS = [re.compile("(?i)" + r) for r in (
    rf"\b(?:must|should|needs? to|required to|requires (?:you|that you|candidates) to|have to|will need to|expected to)\s+(?:currently |also |already |either )?{_BE}{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:open|available|offered|limited|restricted)\s+(?:only |exclusively )?(?:to|for)\s+(?:all |any |remote |qualified |independent |us |u\.s\. )*(?:candidates?|applicants?|people|professionals|residents|individuals|freelancers?|contractors?|talent|those|employees)?(?:\s+(?:who are |who |that are |currently |physically )?(?:based|located|living|residing|reside|live|working))?(?:\s+remotely)?{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:fully |100% |completely |entirely )?(?:remote|work[- ]from[- ]home)(?:[- ]first)?(?:\s+(?:role|position|job|opportunity|work|contract|contractor|full[- ]time|part[- ]time|and|is|can be|may be|based|located|performed|open|available|to|candidates|remotely|eligible|for|full))*{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:role|position|job|opportunity)\s+(?:is|can be|may be|must be)\s+(?:fully |100% )?(?:remote(?:ly)?,? )?(?:and )?(?:based|located|performed|done|filled|worked)(?: remotely)?{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\bwork(?:ing)? (?:remotely |from home )?(?:from )?anywhere (?:in|within|across)\s+(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:work(?:ing)? remotely|remote[- ]friendly) (?:in|within|across)\s+(?P<l>{_LIST}){_AFTER}",
    rf"\brequires? (?:permanent |current |legal )?residenc[ey] (?:in|within)\s+(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:we (?:can |are |will )?(?:only |currently )*(?:hire|hiring|consider|considering|accept|accepting|recruit|recruiting))(?:\s+(?:only|candidates|applicants|applications|people|talent|employees|remote|remotely|for|from|located|based|residing|living|who|reside|live|are))*{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:candidates|applicants|employees|contractors|freelancers)\s+(?:who are |currently |physically )?(?:based|located|living|residing|reside|live|must reside|must live){_IN}(?P<l>{_LIST}){_AFTER}(?=[^.;]*\b(?:only|will be considered|are (?:welcome|eligible)|considered)\b)",
    rf"(?:^|[(,\s])(?P<l>{_LIST})[\s-]*(?:only|[- ]?based (?:candidates|applicants|only)(?: only)?|(?:candidates|applicants|residents) only)\b",
)]
# a whole line that gives the place: "Location: Remote (US)", "Remote - United States", "USA (Remote)"
_REM = r"(?:(?:100% |fully |full |completely |us |permanent |home )?(?:remote(?:ly)?|work from home|wfh|home[- ]based|virtual|telecommute|telework)(?: (?:position|role|job|work|opportunity|within|in|from|anywhere in|only|nationwide))*)"
_WHOLE = re.compile(rf"(?i)^\W*(?:(?:job |work |position |primary |office |role )?locations?(?: type| requirements?| & eligibility)?\s*[:–—-]\s*)?(?:{_REM}[\s,:;/|(\[–—-]*(?:anywhere |within |across |in |from |based in |must be |must be based in )*(?P<l>{_LIST}(?:\s*\({_LIST}\))?)(?:[\s-]*(?:only|based|based only|residents only|nationwide|remote))?|(?P<m>{_LIST})[\s,:;/|(\[–—-]*(?:{_REM}))[\s)\].]*$")
_LOCL = re.compile(rf"(?i)^\W*(?:job |work |position |candidate |role )?location(?: requirements?)?\s*[:–—-]\s*(?P<l>{_LIST})[\s)\].]*(?:\(?{_REM}\)?)?\W*$")
_NO = re.compile(r"(?i)\b(?:outside|except|excluding|exclud\w+|not|no longer|unable|cannot|can[’']?t|don[’']t|won[’']t|prefer\w*|ideally|ideal|hybrid|on-?site|in-person|in office|relocat\w*|other than|unless|e\.g\.|such as|like|if you|our (?:team|clients|customers|offices?)|a plus)\b")


def open_to(desc):
    """The countries and regions a remote posting says it is open to, by their names here, one state of the US alone as "Florida, United States"; [] when it does not
    say, or says it with a "not", a "preferred" or an office."""
    text = html.unescape(re.sub(r"<[^<>]+>", " ", _BR.sub("\n", desc or "")))
    out = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) < 5: continue
        if len(line) < 150 and (m := _WHOLE.match(line) or _LOCL.match(line)):
            if not _NO.search(line): return _which(m["l"] or m.groupdict().get("m"))
            continue
        if not _QUICK.search(line): continue
        for s in re.split(r"(?<=[a-z)\]”\"0-9])[.!?](?=\s+[A-Z•(])|[•●▪■·]|(?<=[.!?])\s+(?=[A-Z])(?!(?:Eastern|Central|Pacific|Mountain|East|West|Midwest|Citizen|Government)\b)", line):
            if len(s) > 400 or _NO.search(s) or _PART.search(s): continue
            for i, r in enumerate(_FORMS):
                if i and _MONEY.search(s): break
                if not (m := r.search(s)) or re.match(r"\s*(?:candidates?)?\s*(?::|(?:may|might|can|receive)\b)", s[m.end():]): continue
                if not _MORE.match(s[m.end("l"):]): out += [n for n in _which(m["l"]) if n not in out]
                break
    if len(out) > 1: out = list(dict.fromkeys("United States" if n.endswith(", United States") else n for n in out))
    return out


# "(U.S. only) 100% coverage of medical and dental", "the salary range is for residents of the United States only": who gets it, not who may apply
_MONEY = re.compile(r"(?i)\b(?:insurance|medical|dental|vision|401\(?k|coverage|premiums?|benefits?|perks?|stipend|reimburse\w*|pto|paid time off|holidays|parental|privacy|notice to|salary|pay (?:range|scale|transparency)|compensation|wages?|base pay|bonus|equity)\b|(?:[$€£]|\b(?:CAD|USD|EUR|GBP|AUD))\s?\d|\b(?:managers?|supervisor|leader|team lead|recruiter)\b[^.;,]{0,30}\b(?:is|are) (?:located|based)")
# half an answer is none: "the Philippines or in other countries", "U.S. Eastern Time Zone or Europe", "candidates in the UK will also be considered"; and a team that works from somewhere
_MORE = re.compile(rf"(?i)\.?[^.;]{{0,45}}?\b(?:or|and)\s+(?:in |from |within )?(?:the )?(?:(?:an)?other(?:\s+[\w-]+){{0,3}}?\s+(?:countr\w+|locations?|regions?|places|markets?)|elsewhere|countries|anywhere|worldwide|globally|{_ONE}(?![\w])(?!\s+(?:hours|time|business|zone)))")
_PART = re.compile(r"(?i)\balso be (?:considered|open)\b|\bteam\b[^.;]{0,40}\bworking remotely\b")
_QUICK = re.compile(r"(?i)\b(?:remote|remotely|anywhere|must|should|reside|residing|based|located|living|live|open to|available to|only|hiring|hire|consider\w*|residenc[ey]|needs? to|required to|have to)\b")


_ABBR = dict(zip("AL AK AZ AR CA CO CT DE FL HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NC ND OH OK OR PA RI SC SD TN TX UT VT VA WV WI WY".split(),
                 (x.replace("_", " ") for x in ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine "
                  "Maryland Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada New_Hampshire New_Jersey New_Mexico North_Carolina North_Dakota Ohio Oklahoma Oregon "
                  "Pennsylvania Rhode_Island South_Carolina South_Dakota Tennessee Texas Utah Vermont Virginia West_Virginia Wisconsin Wyoming").split())))
_FULL = {n.lower(): n for n in _ABBR.values()}         # without New York, Washington and Georgia: a city, a capital and a country have these names too
_ST_RX = re.compile(rf"(?<![\w-])(?:(?i:{_STATES})|{_ST2})(?![\w])")


def _which(s):
    """The names in a piece of text that is a list of places, in its order."""
    s = re.sub(r"(?<=[\w.)])(?<!and) (?:OR|IN) (?=[\w(])", " or ", s or "")          # "Germany OR France", "Remote IN Spain": no state
    names = [n for _, n in sorted((m.start(), n) for n, rx in _LANDRX for m in [rx.search(s)] if m)]
    if "Eastern Europe" in names and "Europe" in names: names.remove("Europe")
    if "Europe" in names and "EU" in names: names.remove("EU")
    if states := {_ABBR.get(x) or _FULL.get(x.lower()) or x for x in _ST_RX.findall(s)}:
        one = next(iter(states)) if len(states) == 1 else ""
        if one in _FULL.values() and names in ([], ["United States"]): return [f"{one}, United States"]
        if "United States" not in names: names.append("United States")
    return names


if __name__ == "__main__":
    US = ["United States"]
    for x, w in (
        ("Location: Remote (US Only)", US),
        ("<p>Remote - United States</p>", US),
        ("USA (Remote)", US),
        ("Remote (US or Canada)", ["United States", "Canada"]),
        ("Location: LATAM", ["Latin America"]),
        ("Remote – Eastern Europe or Latin America (LATAM)", ["Eastern Europe", "Latin America"]),
        ("You must be located in Canada or the UK.", ["Canada", "United Kingdom"]),
        ("Must reside in one of the following states: CA, CO, CT, GA.", US),
        ("This role is fully remote within Europe and requires good overlap with CET working hours", ["Europe"]),
        ("Must live and work in any of these states - Washington, Oregon, California", US),
        ("This position is fully remote and can be based anywhere in the U.S.", US),
        ("Open to freelancers based outside the U.S.", []),
        ("able to work US Eastern time (EST) hours", []),
        ("Remote, must work US hours", []),
        ("We support clients in the United States.", []),
        ("Remote within Canada, with travel for client and team meetings", ["Canada"]),
        ("This position is not available for candidates living in the following states: Alaska, California", []),
        ("Remote. Candidates in Africa or Europe preferred; North America considered", []),
        ("Our team works remotely from the US office.", []),
        ("100% remote – work from anywhere in the U.S.", US),
        ("Must be based in Turkey", ["Turkey"]),
        ("We are currently hiring candidates based in Brazil, Colombia, Mexico, and Peru for this role", ["Brazil", "Colombia", "Mexico", "Peru"]),
        ("Great team in India", []),
        ("You will help us grow", []),
        ("Contact us only", []),
        ("Remote-first company", []),
        ("Remote | US-based company", []),
        ("This is a remote role based in the Philippines.", ["Philippines"]),
        ("It's open to people in the Philippines or in other countries.", []),
        ("Fully remote from Serbia, Poland, or another Eastern European country.", []),
        ("Candidates must reside in the U.S. or Canada, or in countries within a few hours of the EST time zone.", []),
        ("Open to candidates based in the U.S. Eastern Time Zone (ET) or Europe (CET/CEST)", []),
        ("Candidates based anywhere in Europe will also be considered.", []),
        ("We're a small, cross-disciplinary team working remotely across Europe", []),
        ("Must reside in Florida.", ["Florida, United States"]),
        ("Location: Remote (Texas)", ["Texas, United States"]),
        ("Location: Remote (Must be based in the United States)", US),
        ("Must be located in RI, MA.", US),
        ("Candidates should be based in New York, San Francisco, Los Angeles, or another key wealth market.", []),
        ("This position is remote, candidates must live in the United States and work EST or CST time zones.", US),
        ("Must reside in the United States and deliver all care from within the US.", US),
        ("", []),
        ("100% remote within the United States, with travel for company retreats and other gatherings", US),
        ("Remote within the United States, with the ability to work ET or CT hours.", US),
        ("Minnesota-based candidates may travel up to 5%.", []),
        ("Must be located in Georgia.", []),
        ("Must live in New Mexico.", ["New Mexico, United States"]),
        ("Must live in Mexico or New Mexico.", ["Mexico", "United States"]),
        ("Remote in Germany OR France.", ["Germany", "France"]),
        ("Must reside in WA, OR, or CA.", US),
        ("Must reside in Oregon or Washington.", US),
        ("Must be located in OR.", ["Oregon, United States"]),
        ("Remote in Southeast Asia.", ["Southeast Asia"]),
        ("Remote in the EU.", ["EU"]),
        ("Remote (EU/EEA)", ["EU"]),
        ("Must be based in Europe (EU)", ["Europe"]),
        ("Remote (U.S.A.)", US),
        ("Open to candidates in the U.S. A great team awaits.", US),
    ):
        assert open_to(x) == w, (x, open_to(x), w)
    import time
    for x in ("Remote, " + "U.S.," * 400 + "invalid", "We " + "currently only " * 400 + "hire accountants.", "<" * 60000, "Remote " * 9000, "Remote in " + "CA or " * 60 + "x", "open to " + "remote us " * 40 + "in", "Remote, " + "US, " * 30 + "invalid"):
        t = time.time(); open_to(x + "\n"); t = time.time() - t
        assert t < 1, (x[:30], t)
    print("ok")
