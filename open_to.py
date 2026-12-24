"""The countries a remote posting says it is open to, read from its own text: "Location: Remote (US only)", "must reside in Canada" (24 Dec 2026).

11,232 open remote jobs had a place line that said "Remote" and nothing more, so they had no JobPosting markup (Google reads a remote job only with the countries
it is open to) and stood in "Remote, open to my country" for everybody. The text of one in eight names the country in so many words. Only such words count: where the
company, the manager or the customers are, a time zone, a pay range, a benefit, a wish ("preferred") say nothing. A second reader answered the same question for 140
postings without seeing these answers: 125 the same, none with a country that the posting does not name for the person hired (24 Dec 2026).

    python3 open_to.py          # its own tests
"""
import html, itertools, re

# a place line that says "remote" and names no place at all
BARE_REMOTE = re.compile(r"(?i)\b(?:fully|100%|remote(?:ly)?|work(?:ing)? from home|home|home[- ]?based|office|based|virtual|telecommute|jobs?|positions?|roles?|flexible|nationwide|location|hq|or|and|n/?a)\b|[\W_]")
_BR = re.compile(r"</?(?:p|li|br|h\d|div|ul|ol|tr)\b[^<>]*>", re.I)
_NAMES = {"United States": r"(?:the )?(?:(?:continental|contiguous|lower 48|mainland) )?(?-i:U\.? ?S\.?+(?: ?A\.?+)?|(?<!Latin )(?<!North )(?<!South )(?<!Central )America)(?![\w-]*[a-z])|(?:the )?(?:(?:continental|contiguous|mainland) )?united states(?: of america)?|(?:the )?conus\b", "United Kingdom": r"(?:the )?(?-i:U\.? ?K\.?+)(?![a-z])|(?:the )?united kingdom|great britain|england|scotland|wales",
          "United Arab Emirates": r"(?:the )?(?-i:UAE)|(?:the )?united arab emirates|dubai|abu dhabi", "Czech Republic": r"(?:the )?czech republic|czechia", "Netherlands": r"(?:the )?netherlands", "Philippines": r"(?:the )?philippines", "South Korea": r"south korea|korea", "Turkey": r"turkey|türkiye",
          "Mexico": "(?<!new )mexico", **{n: n.lower() for n in ("Canada Brazil Argentina Colombia Chile Peru Uruguay Ecuador Guatemala Panama Honduras Nicaragua Bolivia Paraguay Venezuela Jamaica India Pakistan Bangladesh Nepal Vietnam Indonesia Malaysia Singapore Thailand Japan China Taiwan Australia Germany France Spain Portugal "
                                    "Italy Poland Ukraine Romania Moldova Belgium Ireland Switzerland Austria Sweden Norway Denmark Finland Iceland Greece Israel Egypt Nigeria Kenya Ghana Uganda Rwanda Ethiopia Morocco Tunisia Lebanon Kazakhstan Armenia Azerbaijan Serbia Croatia Bulgaria Hungary Slovakia Slovenia Estonia Latvia Lithuania Cyprus Malta Albania Kosovo Luxembourg Zambia Zimbabwe Tanzania Namibia Botswana Mozambique Malawi Madagascar Cameroon Senegal Angola Kuwait Qatar Bahrain Iraq Cambodia Mongolia Uzbekistan").split()},
          "Hong Kong": "hong kong", "New Zealand": "new zealand", "South Africa": "south africa", "Saudi Arabia": "saudi arabia", "Sri Lanka": "sri lanka", "Costa Rica": "costa rica", "Dominican Republic": "(?:the )?dominican republic", "El Salvador": "el salvador", "DR Congo": "(?:the )?(?:democratic republic of (?:the )?congo|dr congo|drc)", "Bosnia and Herzegovina": "bosnia(?: and herzegovina)?", "North Macedonia": "north macedonia",
          "Latin America": r"(?-i:L[Aa][Tt][Aa][Mm]|LAC)|latin america(?:n countr\w+)?|south america|central america", "EU": r"(?:(?:the |an? |any )?(?:(?-i:EU)|european union) member (?:countr\w+|states?)|(?:the )?(?-i:E\.?U\.?+)(?![a-z]))|(?:the )?european union(?: countr\w+)?", "EEA": r"(?:the )?(?:(?-i:EEA)(?![a-z])|european economic area)", "Europe": r"europe(?:an countr\w+)?(?! union| economic)", "Eastern Europe": r"(?:central and )?eastern europe", "North America": "north america",
          "EMEA": r"(?-i:EMEA)", "APAC": r"(?-i:APAC)|(?:the )?asia[- ]pacific(?: region)?", "Southeast Asia": "south[- ]?east asia", "Africa": "(?<!South )africa", "Asia": r"(?<!southeast )(?<!south-east )(?<!south east )asia(?![- ]pacific)", "Middle East": r"(?:the )?middle east|(?-i:MENA)"}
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
_WHO = "(?:candidates|applicants|applications|talent|residents|individuals|people|contractors|freelancers|employees)"
_FORMS = [re.compile("(?i)" + r) for r in (
    rf"\b(?:must|should|needs? to|required to|requires (?:you|that you|candidates) to|have to|will need to|expected to)\s+(?:currently |also |already |either )?{_BE}{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:open|available|offered|limited|restricted)\s+(?:only |exclusively )?(?:to|for)\s+(?:all |any |remote |qualified |independent |us |u\.s\. )*(?:candidates?|applicants?|people|professionals|residents|individuals|freelancers?|contractors?|talent|those|employees)?(?:\s+(?:who are |who |that are |currently |physically )?(?:based|located|living|residing|reside|live|working))?(?:\s+remotely)?{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:fully |100% |completely |entirely )?(?:remote|work[- ]from[- ]home)(?:[- ]first)?,?(?:\s+(?:role|position|job|opportunity|work|contract|contractor|full[- ]time|part[- ]time|and|is|can be|may be|based|located|performed|open|available|to|candidates|remotely|eligible|for|full|exempt|non-exempt|salaried|permanent|temporary)\b,?)*{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:role|position|job|opportunity|candidate|hire)\s+(?:that |which |who )?(?:is|can be|may be|must be|will be)\s+(?:fully |100% )?(?:remote(?:ly)?,? )?(?:and )?(?:being |currently )?(?:based|located|performed|done|filled|worked|hired)(?: remotely)?{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\bwork(?:ing)? (?:remotely |from home )?(?:from )?anywhere (?:in|within|across)\s+(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:work(?:ing)? remotely|remote[- ]friendly) (?:in|within|across)\s+(?P<l>{_LIST}){_AFTER}",
    rf"\brequires? (?:permanent |current |legal )?residenc[ey] (?:in|within)\s+(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:we (?:can |are |will )?(?:only |currently )*(?:hire|hiring|consider|considering|accept|accepting|recruit|recruiting))(?:\s+(?:only|candidates|applicants|applications|people|talent|employees|remote|remotely|for|from|located|based|residing|living|who|reside|live|are))*{_IN}(?P<l>{_LIST}){_AFTER}",
    rf"\b(?:candidates|applicants|employees|contractors|freelancers)\s+(?:who are |currently |physically )?(?:based|located|living|residing|reside|live|must reside|must live){_IN}(?P<l>{_LIST}){_AFTER}(?=[^.;]*\b(?:only|will be considered|are (?:welcome|eligible)|considered)\b)",
    rf"(?:^|[(,\s])(?P<l>{_LIST})[\s-]*(?:only|[- ]?based (?:candidates|applicants|only)(?: only)?|(?:candidates|applicants|residents) only)\b",
    rf"\b(?:an?|our) (?:fully |100% )?(?P<l>(?-i:U\.?S\.?(?:A\.?)?)|{_ONE})[\s-]based,? (?:and )?(?:fully |100% )?(?:remote|work[- ]from[- ]home) (?:position|role|job|opportunity)\b",
    # "open to US-based candidates only": "US-" is no name in _NAMES ("our US-based team"), so it has forms of its own
    rf"\b(?P<l>(?-i:U\.?S\.?(?:A\.?)?))-based (?:remote )?{_WHO} only\b",
    rf"\b(?:only|exclusively|limited to|restricted to|(?:role|position|job|opportunity) is (?:open|available) to)\s+(?:open to |available to |considering |consider |accepting |accept |hiring |hire )*(?P<l>(?-i:U\.?S\.?(?:A\.?)?))-based (?:remote )?{_WHO}\b",
)]
# a whole line that gives the place: "Location: Remote (US)", "Remote - United States", "USA (Remote)"
_REM = r"(?:(?:100% |fully |full |completely |us |permanent |home )?(?:remote(?:ly)?|work from home|wfh|home[- ]based|virtual|telecommute|telework)(?: (?:position|role|job|work|opportunity|within|in|from|anywhere in|only|nationwide))*)"
_WHOLE = re.compile(rf"(?i)^\W*(?:(?:job |work |position |primary |office |role )?locations?(?: type| requirements?| & eligibility)?\s*[:–—-]\s*)?(?:{_REM}[\s,:;/|(\[–—-]*(?:anywhere |within |across |in |from |based in |must be |must be based in )*(?P<l>{_LIST}(?:\s*\({_LIST}\))?)(?:[\s-]*(?:only|based|based only|residents only|nationwide|remote))?|(?P<m>{_LIST})[\s,:;/|(\[–—-]*(?:{_REM}))[\s)\].]*$")
_LOCL = re.compile(rf"(?i)^\W*(?:job |work |position |candidate |role )?location(?: requirements?)?\s*[:–—-]\s*(?P<l>{_LIST})[\s)\].]*(?:\(?{_REM}\)?)?\W*$")
_ONLY = re.compile(rf"(?i)^\W*{_LIST}\W*$")
_NO = re.compile(r"(?i)\b(?:outside|except|excluding|exclud\w+|not|no longer|unable|cannot|can[’']?t|don[’']t|won[’']t|prefer\w*|ideally|ideal|hybrid|on-?site|in-person|in office|relocat\w*|other than|unless|e\.g\.|such as|like|if you|our (?:team|clients|customers|offices?)|a plus)\b")


def open_to(desc, right=True):
    """The countries and regions a remote posting says it is open to, by their names here, one state of the US alone as "Florida, United States"; [] when it does not
    say, or says it with a "not", a "preferred" or an office. right=False: the right to work it asks for is left out (a job the employer calls worldwide)."""
    text = html.unescape(re.sub(r"<[^<>]+>", " ", _BR.sub("\n", desc or "")))
    out = []
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) < 5: continue
        if len(line) < 150 and (m := _WHOLE.match(line) or _LOCL.match(line)):
            if not _NO.search(line): return _which(m["l"] or m.groupdict().get("m"))
            continue
        if len(line) < 300 and " | " in line:          # "Job Type: Full-Time | Location: Remote (United States)"; "Location: Remote - US | Canada"
            bits = line.split(" | ")
            for i, x in enumerate(bits):
                if re.match(r"(?i)\W*(?:job |work )?location", x) and not _NO.search(x) and (m := _WHOLE.match(x) or _LOCL.match(x)):
                    rest = [y for y in itertools.takewhile(_ONLY.match, bits[i + 1:])]
                    return _which(", ".join([m["l"] or m.groupdict().get("m"), *rest]))
        if not _QUICK.search(line): continue
        for s in re.split(r"(?<=[a-z)\]”\"0-9])[.!?](?=\s+[A-Z•(])|[•●▪■·]|;\s+(?=(?:this|we|no|not|you|candidates|applicants|visa|sponsorship|please|must)\b)|,\s+(?=This )|(?<=[.!?])\s+(?=[A-Z])(?!(?:Eastern|Central|Pacific|Mountain|East|West|Midwest|Citizen|Government)\b)", line):
            if len(s) > 400 or _NO.search(s) or _PART.search(s): continue
            for i, r in enumerate(_FORMS):
                if i and _MONEY.search(s): break
                if not (m := r.search(s)) or re.match(r"\s*(?:candidates?)?\s*(?::|(?:may|might|can|receive)\b)", s[m.end():]): continue
                if not _MORE.match(s[m.end("l"):]): out += [n for n in _which(m["l"]) if n not in out]
                break
    for line in () if out or not right else text.split("\n"):
        for m in _RIGHT.finditer(re.sub(r"\s+", " ", line)) if _RIGHT_QUICK.search(line) else ():
            if not _RIGHT_NO.search(m.string[:m.start()][-70:]) and not _MORE.match(rest := m.string[m.end("l"):]) and not _RIGHT_NOT.match(rest): out += [n for n in _which(m["l"]) if n not in out]
    if len(out) > 1: out = list(dict.fromkeys("United States" if n.endswith(", United States") else n for n in out))
    return out


# With nothing said about where, the right to work that it asks for: "must be authorized to work in the United States", "right to work in the UK or Ireland" (24 Dec 2026:
# one in eighteen of the remote postings that name no country)
_RIGHT_QUICK = re.compile(r"(?i)\bto (?:legally |lawfully )?work\b|\bwork (?:authori|permit|eligib)")
_RIGHT = re.compile(rf"(?i)\b(?:(?:authori[sz]ed|eligible|entitled|permitted|authori[sz]ation|eligibility|rights?|ability|able|permission)\s+to\s+(?:legally |lawfully )?(?:live and )?work|work (?:authori[sz]ation|permit|eligibility))"
                    rf"(?:\s+(?:permanently|indefinitely|lawfully|legally|remotely|full[- ]time|for any (?:u\.?s\.? )?(?:employer|company)|without (?:visa |employer )?sponsorship))*\s+(?:in|within)\s+(?:(?:any |one )?(?:of )?(?:the )?following (?:us |u\.s\. )?(?:states?|countries|locations)\s*[:(–-]*\s*)?(?P<l>{_LIST}){_AFTER}")
# "For US based roles, candidates must ...", "US applicants must ...": said of some of the employer's jobs or of some applicants
_RIGHT_NOT = re.compile(r"\s*(?:(?:is|are|will be|would be)\s+(?:[a-z]+\s+){0,2}?(?:not|no longer|optional|preferred|a plus)|isn[’']t|aren[’']t|preferred|optional|a plus)\b")          # "the right to work in the UK is not required"
_RIGHT_NO = re.compile(rf"(?i)\b(?:(?-i:U\.?S\.?(?:A\.?)?)-|{_ONE}(?![\w])[\s-]*)(?:based )?(?:applicants|candidates|employees|hires|(?:job )?(?:roles?|jobs?|positions?|openings?))\b(?! only)(?![^.]*[.;])|\b(?:if|whether|unless|regardless|not|don[’']t|doesn[’']t|isn[’']t|prefer\w*|no need|help\w*|obtain\w*|credentials)\b(?![^.]*[.;:])")
# "(U.S. only) 100% coverage of medical and dental", "the salary range is for residents of the United States only": who gets it, not who may apply
_MONEY = re.compile(r"(?i)\b(?:insurance|medical|dental|vision|401\(?k|coverage|premiums?|benefits?|perks?|stipend|reimburse\w*|pto|paid time off|holidays|parental|privacy|notice to|salary|pay (?:range|scale|transparency)|compensation|wages?|base pay|bonus|equity)\b|(?:[$€£]|\b(?:CAD|USD|EUR|GBP|AUD))\s?\d|\b(?:managers?|supervisor|leader|team lead|recruiter)\b[^.;,]{0,30}\b(?:is|are) (?:located|based)")
# half an answer is none: "the Philippines or in other countries", "U.S. Eastern Time Zone or Europe", "candidates in the UK will also be considered"; and a team that works from somewhere
_MORE = re.compile(rf"(?i)\.?[^.;]{{0,45}}?\b(?:or|and)\s+(?:(?:candidates|applicants|those|people|residents) )?(?:(?:based |living |located )?in |from |within )?(?:the )?(?:(?:an)?other(?:\s+[\w-]+){{0,3}}?\s+(?:countr\w+|locations?|regions?|places|markets?)|elsewhere|countries|anywhere|worldwide|globally|remotely|{_ONE}(?![\w])(?!\s+(?:hours|time|business|zone)))")
_PART = re.compile(r"(?i)\balso be (?:considered|open)\b|\bteam\b[^.;]{0,40}\bworking remotely\b")
_QUICK = re.compile(r"(?i)\b(?:remote|remotely|anywhere|must|should|reside|residing|based|located|living|live|open to|available to|only|hiring|hired?|performed|consider\w*|residenc[ey]|needs? to|required to|have to)\b")


_ABBR = dict(zip("AL AK AZ AR CA CO CT DE FL HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NC ND OH OK OR PA RI SC SD TN TX UT VT VA WV WI WY".split(),
                 (x.replace("_", " ") for x in ("Alabama Alaska Arizona Arkansas California Colorado Connecticut Delaware Florida Hawaii Idaho Illinois Indiana Iowa Kansas Kentucky Louisiana Maine "
                  "Maryland Massachusetts Michigan Minnesota Mississippi Missouri Montana Nebraska Nevada New_Hampshire New_Jersey New_Mexico North_Carolina North_Dakota Ohio Oklahoma Oregon "
                  "Pennsylvania Rhode_Island South_Carolina South_Dakota Tennessee Texas Utah Vermont Virginia West_Virginia Wisconsin Wyoming").split())))
_FULL = {n.lower(): n for n in _ABBR.values()}         # without New York, Washington and Georgia: a city, a capital and a country have these names too
_ST_RX = re.compile(rf"(?<![\w-])(?:(?i:{_STATES})|{_ST2})(?![\w])")


def _which(s):
    """The names in a piece of text that is a list of places, in its order."""
    s = re.sub(r"(?<=[\w.)])(?<!\band) (?:OR|IN) (?=[\w(])", " or ", s or "")          # "Germany OR France", "Remote IN Spain": no state
    names = [n for _, n in sorted((m.start(), n) for n, rx in _LANDRX for m in [rx.search(s)] if m)]
    if "Eastern Europe" in names and "Europe" in names: names.remove("Europe")
    if "Europe" in names: names = [n for n in names if n not in ("EU", "EEA")]
    if "EEA" in names and "EU" in names: names.remove("EU")          # the EU and Norway, Iceland and Liechtenstein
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
        ("*This position is for U.S.-based candidates only", US),
        ("We are only considering US-based applicants at this time.", US),
        ("You will support our US-based employees and only US customers.", []),
        ("This role is open to US-based candidates and candidates in Canada.", []),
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
        ("Location: Remote - US | Canada", ["United States", "Canada"]),
        ("Location: Remote - US | Full-time | Canada office", US),
        ("Remote within the EEA", ["EEA"]),
        ("legally authorized to work in one of the following countries: United States, Canada, Zambia, Democratic Republic of the Congo, Namibia, Finland", ["United States", "Canada", "Zambia", "DR Congo", "Namibia", "Finland"]),
        ("This is a remote role that can be based in Singapore, the UK, or remotely.", []),
        ("Job Type: Full-Time | Location: Remote (United States)", US),
        ("Must be authorized to work and physically located within the United States ; this role is not available to candidates working from outside the U.S.", US),
        ("**Must reside in California for consideration, This position is not eligible for visa sponsorship or transfers.*", ["California, United States"]),
        ("Candidates must be physically located and legally authorized to work in one of the following states: AZ, AR, CA, CO, WA, and WI.", US),
        ("This role is being hired within the United States.", US),
        ("This is a U.S. based remote position. While this role does not require in-person attendance, we meet.", US),
        ("This is a remote, exempt, full time position based in the United States.", US),
        ("This is a remote position that must be performed from an EU member country.", ["EU"]),
        ("The successful candidate will be based in the UK or Europe as part of the Alpaca Legal team", ["United Kingdom", "Europe"]),
        ("This is a remote position based in the Asia-Pacific region.", ["APAC"]),
        ("We verify work eligibility including work-related licenses, credentials, training, and eligibility to work in the United States or in Vietnam.", []),
        ("The candidate will be based in our US office", []),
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
        ("Remote in Poland OR Germany.", ["Poland", "Germany"]),
        ("Must reside in WA, OR, or CA.", US),
        ("Must reside in Oregon or Washington.", US),
        ("Must be located in OR.", ["Oregon, United States"]),
        ("Remote in Southeast Asia.", ["Southeast Asia"]),
        ("Remote in the EU.", ["EU"]),
        ("Remote (EU/EEA)", ["EEA"]),
        ("Must be based in Europe (EU)", ["Europe"]),
        ("Remote (U.S.A.)", US),
        ("Open to candidates in the U.S. A great team awaits.", US),
    ):
        assert open_to(x) == w, (x, open_to(x), w)
    for x, w in (
        ("Candidates must be authorized to work in the United States without employer sponsorship.", US),
        ("Applicants must be authorized to work for any employer in the U.S. We are unable to sponsor.", US),
        ("eligibility to work in the United States or in Vietnam", ["United States", "Vietnam"]),
        ("You must have the right to work in the UK or Ireland.", ["United Kingdom", "Ireland"]),
        ("You must be based in Canada. US applicants must be authorized to work in the United States.", ["Canada"]),
        ("If you are not authorized to work in the United States, we will help.", []),
        ("We help you obtain authorization to work in Germany.", []),
        ("Ability to work in a fast-paced environment", []),
        ("Ability to work in US hours", []),
        ("Ability to work in U.S. business hours", []),
        ("The right to work in the UK is not required.", []),
        ("Candidates must be authorized to work for any employer in the U.S. This role is not eligible for visa sponsorship.", US),
        ("For US-based roles, candidates must be authorized to work in the US.", []),
        ("Authorized to work in the US. Applicants from abroad are welcome too.", US),
        ("Eligible to work in the EU", ["EU"]),
        ("***For US based roles, candidates must have unrestricted authorization to work in the United States.", []),
        ("All applicants applying for U.S. job openings must be legally authorized to work in the United States.", []),
        ("For U.S. candidates: eligibility to work in the United States", []),
        ("Ability to work within US/Europe timezones.", []),
    ):
        assert open_to(x) == w, (x, open_to(x), w)
    import time
    for x in ("Remote, " + "U.S.," * 400 + "invalid", "We " + "currently only " * 400 + "hire accountants.", "<" * 60000, "Remote " * 9000, "Remote in " + "CA or " * 60 + "x", "open to " + "remote us " * 40 + "in", "authorized to work " + "legally " * 7000 + "in the", "right to work in " * 3500, "Remote, " + "US, " * 30 + "invalid"):
        t = time.time(); open_to(x + "\n"); t = time.time() - t
        assert t < 1, (x[:30], t)
    print("ok")
