"""Where a remote posting's own text says a person may live: the sentence itself, for the row "Workplace" on the job's page (24 Dec 2026). Quoted, never read into a country.
And term_says(): for how long the job is, and as what, when only the text says it ("12-month contract")."""
import re, html
_BR = re.compile(r"</?(?:p|li|br|h\d|div|ul|ol|tr)\b[^>]*>", re.I)
_LAND = (r"(?:u\.?\s?s\.?(?:a\.?)?(?![a-z])|united states|u\.?k\.?(?![a-z])|united kingdom|canada|mexico|latam|latin america|south america|central america|north america|americas|brazil|argentina|colombia|chile|peru|europe|european (?:union|economic area)|e\.?u\.?(?![a-z])|eea|emea|"
         r"apac|asia|africa|india|pakistan|philippines|vietnam|indonesia|malaysia|singapore|thailand|japan|korea|china|hong kong|taiwan|australia|new zealand|germany|france|spain|portugal|italy|poland|ukraine|romania|netherlands|belgium|ireland|switzerland|austria|sweden|norway|denmark|finland|"
         r"greece|turkey|israel|egypt|nigeria|kenya|south africa|morocco|uae|united arab emirates|dubai|saudi arabia|georgia|armenia|serbia|croatia|bulgaria|hungary|czech\w*|slovakia|slovenia|estonia|latvia|lithuania|cyprus|malta|middle east|anywhere in the world|worldwide|globally|any country|(?:the |one of the )?following (?:countries|states|locations)[^.;]{0,8}:?[^.;]{4,})")
_WHO = r"(?:candidates?|applicants?|freelancers?|contractors?|people|professionals|talent|residents|employees|team members|individuals|you|we(?:['’]re| are)?|role|position|job|opportunity)"
_SAYS = [re.compile(r, re.I) for r in (
    rf"\bopen to\b[^.;]{{0,60}}\b(?:based|located|living|residing|reside|resident\w*|in|from|across|within|outside|anywhere)\b[^.;]{{0,40}}\b{_LAND}",
    rf"\b(?:must|should|need(?:s)? to|required to|have to)\b[^.;]{{0,30}}\b(?:be (?:based|located|a resident|residing|living)|reside|live|resident)\b[^.;]{{0,60}}\b{_LAND}",
    rf"\b(?:only|currently|exclusively)?\s*(?:hiring|hire|considering|consider|accepting|accept)\b[^.;]{{0,60}}\b(?:in|from|based|located|within|residing|across)\b[^.;]{{0,40}}\b{_LAND}",
    rf"\b{_WHO}\b[^.;]{{0,40}}\b(?:based|located|living|residing|reside|live)\b (?:in|within|anywhere|outside|from|across)[^.;]{{0,40}}\b{_LAND}",
    rf"\b(?:remote|work from home)\b[^.;:]{{0,25}}\b(?:in|within|from|across|anywhere|outside)\b[^.;]{{0,30}}\b{_LAND}",
)]
_LINE = re.compile(rf"(?i)^\W*(?:job |work )?location\w*\s*[:–—-]\s*(?=.*\b{_LAND})(.{{3,130}})$")
_NOT = re.compile(r"(?i)\b(?:our (?:team|offices?|clients?|customers?|employees|people)|we (?:have|serve|operate)|headquarter\w*|founded|benefits?|insurance|401|e-?verify|equal opportunity|sponsor\w*|privacy|accommodation|pay (?:range|transparency)|salary range|customers|clients|travel|gdpr|disclos\w+|range|onboard\w*|teams? of|a team|our remote team|program|by law|competitive|market|visas?|relocat\w*|prefer\w*|hybrid|on-?site|in-person|if you|may vary|union|citizens?|clearance)\b")


def _dot(s):
    return s + "." if re.search(r"\b[A-Z]\.[A-Z]$", s) else s


def where_says(desc, most=170):
    """The sentence (at most `most` characters), "" when the text has none."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", _BR.sub("\n", desc or "")))
    best = ""
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) < 8: continue
        if (m := _LINE.match(line)): return _dot(m[1].strip(" .;"))
        if best: continue
        for s in re.split(r"(?<=[a-z)\]”\"0-9])[.!?](?=\s+[A-Z•(])|[•●▪■·]|(?<=[.!?])\s+(?=[A-Z])(?!(?:Eastern|Central|Pacific|Mountain|East|West|Midwest|Citizen|Government|Virgin|Territor(?:y|ies)|Mainland|Residents?|Persons?|Permanent|Only|Time)\b)", line):
            s = s.strip(" -–—*.;")
            if len(s) <= most and s[-1:] != ":" and not _NOT.search(s) and any(r.search(s) for r in _SAYS): best = _dot(s); break
    return best


# ---- for how long, and as what (24 Dec 2026)
# "Full-time" stood alone over "Full-time, Fixed Term Contract (International Contractor)": about one posting in a hundred is a job for a while, or for
# a contractor, and only its text says so. Read when the page is drawn; nothing is stored.
_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "nine": 9, "ten": 10, "twelve": 12, "eighteen": 18}
_N = r"(?P<n>\d{1,2}|" + "|".join(_NUM) + r")(?:\s?\(\d{1,2}\))?"
_JOBW = r"(?:contract|assignment|appointment|engagement|position|role|post|job|opportunity|secondment|(?:maternity|parental)(?! leave(?! (?:cover|replacement|contract)))|temporary|temp|fixed[- ]?term|ftc|term|placement)"
_LONG = re.compile(rf"(?i)\b{_N}[\s-]*(?P<u>months?|mths?|years?|yr)[\s,-]+(?:\w+[\s-]+){{0,2}}?{_JOBW}\b(?!\s+(?:experience|requirement))")
_LONG2 = re.compile(rf"(?i)\b(?:fixed[- ]?term|contract|temporary|temp|ftc|secondment|maternity(?: leave)? cover)\b[^.;:\n]{{0,24}}?(?:\(|:|–|-|,|\bfor\b|\bof\b|\blasting\b)\s*(?:an? |initial |a period of |approximately |approx\.? |up to )*{_N}[\s-]*(?P<u>months?|mths?|years?)\b(?!\s+(?:of )?(?:experience|probation))")
_KINDS = (("Maternity cover", re.compile(r"(?i)\b(?:maternity|parental)[- ](?:leave )?(?:cover(?:age)?|contract|replacement)\b|\b(?:maternity|parental) leave replacement\b")),
          ("Fixed-term contract", re.compile(r"(?i)\bfixed[- ]?term\b|(?-i:\bFTC\b)")), ("B2B contract", re.compile(r"(?i)\bb2b (?:contract|agreement|basis|cooperation)|\bcontract type\W{1,3}b2b\b")),
          ("Independent contractor", re.compile(r"(?i)\bindependent[- ]contractors?\b|(?<!form )(?<!forms )\b1099\b(?!\s*(?:forms?|-?(?:misc|nec|int|div|k|r)\b|and w-?2|/ ?w-?2|filing|report\w*|process\w*|prep\w*|vendors?|tax|reconcil\w*|issu\w*|statements?))")), ("Temporary", re.compile(r"(?i)\btemporary\b|\btemp\b(?! to)")))
_HOW = re.compile(r"(?i)fixed[- ]?term|\bFTC\b|\bb2b\b|independent[- ]contractor|\b1099\b|temporary|\btemp\b|maternity|parental|\b(?:months?|mths?|years?|yr)\b[^.\n]{0,24}(?:contract|term\b|appointment|assignment|placement|ftc)|(?:contract|assignment|secondment)\b[^.\n]{0,26}\b(?:months?|mths?)\b")
# the sentence is about this job: "This is a 12-month fixed term contract", "Contract type: Fixed term", "Engagement type: Independent Contractor Agreement"
_THISJOB = re.compile(r"(?i)\b(?:this|the) (?:(?:full|part)[- ]time )?(?:role|position|job|opportunity|post|vacancy|contract|appointment|engagement|assignment)\s*(?:\([^)]*\) ?)?(?:is|will be|as|has|runs|lasts|:)\b|\bthis is\b|\bthis (?:role|position) (?:is )?(?:offered|available|initially)|\boffered (?:as|on)\b|"
                      r"\b(?:we(?:[’']re| are) (?:looking|seeking|hiring|recruiting)|(?:is|are) (?:looking|seeking|recruiting)|join (?:us|our|the))\b|\bon an? (?:\w+[- ]){0,3}(?:fixed|temporary|contract|b2b)|^\W*as an? independent contractor,? (?:you|work)\b|\bin an independent contractor role\b|\breal estate agents are (?:considered )?independent contractors\b|^\W*(?:(?:full|part)[- ]time|intermittent) temporary position\W*$")
_LABEL = re.compile(r"(?i)^\W*(?:type|classification|type of (?:contract|employment|position|engagement)|(?:contract|employment|engagement|job|position|assignment|work|worker|time|appointment|hire|role)(?: (?:type|status|duration|length|term|terms|basis|classification|details|period|category|model))?|duration|term|tenure|contract)\s*(?::|–|-|—|\|)\s*(?P<v>.{2,90})$")
_BAD = re.compile(r"(?i)\b(?:(?:is|as) an? (?:(?:full|part)[- ]time,? )?permanent|not|non|no|without|excluded?|except|if you|if (?:the|this)|scam|benefits?|offer package|works|faculty|eligib\w+|former|previous\w*|experience|convert\w* from|after|probation\w*|manage\w*|hire and|supervis\w*|customers?|clients?|employees? (?:and|or)|staff (?:and|or)|visa|permit|residen\w+|licen[cs]\w*|power|storage|"
                  r"housing|accommodations?|agenc(?:y|ies)|assignments may|may be|and/or|either|regular or|permanent or|or permanent|or temporary|or independent|temporary (?:or|and)|"
                  r"warrant\w*|renewal of|contracts (?:with|for)|network|territor\w+|disab\w+|consum\w+|commission[' ’]?s? warning|must be able|equal|status|pro-rata|tax form)\b")


def term_says(desc):
    """"12-month contract", "Fixed-term contract", "Maternity cover", "Independent contractor", "B2B contract" or "Temporary" when the posting says that of the job itself; "" when it does not."""
    text = html.unescape(re.sub(r"<[^>]+>", " ", _BR.sub("\n", desc or "")))
    if not _HOW.search(text): return ""
    best = ""
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if len(line) < 6 or not _HOW.search(line): continue
        m = _LABEL.match(line) if len(line) < 130 else None
        parts = [m["v"]] if m else [s for s in re.split(r"(?<=[a-z)\]0-9])[.!?](?=\s+[A-Z•(])|[•●▪■·|]", line) if len(s) <= 260 and _HOW.search(s) and (_THISJOB.search(s) or len(line) <= 70 and re.match(r"(?i)^\W*(?:(?:full|part)[- ]time|fixed[- ]term|temporary(?=\s*(?:$|[/,|()–-]|(?:full|part)[- ]time|contract|position|role|job|assignment|employment|seasonal|cover|post)\b|\W*$)|contract|\d+[- ]months?|this is|b2b|independent contractor)\b", s))]
        for s in parts:
            if _BAD.search(s) and not re.search(r"(?i)\breal estate agents are\b", s): continue
            if (g := _LONG.search(s) or _LONG2.search(s)) and (0 < (n := int(g["n"]) if g["n"].isdigit() else _NUM.get(g["n"].lower().replace("\u0307", "").replace("ı", "i"), 0)) <= (36 if g["u"][0] in "mM" else 5)):
                return f"{n}-{'month' if g['u'][0] in 'mM' else 'year'} contract" + (" (maternity cover)" if re.search(r"(?i)\bmaternity\b", s) else "")
            k = next((nm for nm, rx in _KINDS if rx.search(s)), "")
            if k and (not best or best == "Temporary"): best = k
    return best


if __name__ == "__main__":
    for x, w in (("<p>Schedule: Flexible — work on your time</p><p>Location: Open to freelancers based outside the U.S.</p>", "Open to freelancers based outside the U.S."), ("<li>You must be located in Canada or the UK.</li>", "You must be located in Canada or the UK"),
                 ("<p>We serve customers located in the United States.</p>", ""), ("<p>Location: LATAM</p>", "LATAM"), ("<p>We build software. This role is open to candidates based in LATAM, Africa, and Eastern Europe. Apply.</p>", "This role is open to candidates based in LATAM, Africa, and Eastern Europe"), ("<p>Great team</p>", "")):
        assert where_says(x) == w, (x, where_says(x), w)
    for x, w in (("<p>This is a 12 month fixed term contract.</p>", "12-month contract"), ("This is a 1-year fixed-term contract.", "1-year contract"), ("Contract Type: Full-time, Temporary (Maternity Cover)", "Maternity cover"), ("Full-time, Fixed Term Contract (International Contractor)", "Fixed-term contract"),
                 ("Engagement type: Independent Contractor Agreement", "Independent contractor"), ("Full-time temporary position. Pay grade WG 7.", "Temporary"), ("This position is a temporary assignment with the potential to transition into a regular role", "Temporary"), ("This is a maternity cover role.", "Maternity cover"),
                 ("Contract: 1-year fixed-term (grant-funded)", "1-year contract"), ("Work Schedule: This is a 6 month appointment with an expected end date of May 20, 2027.", "6-month contract"), ("Employment Type: 1099 Independent Contractor", "Independent contractor"),
                 ("*Do not apply to fixed term and temporary roles", ""), ("learn more about the specific benefits available for any non-temporary position for which you apply", ""), ("Temporary positions in the United States are excluded", ""), ("separate maternity cover, leave encashment", ""),
                 ("The only official source is consumer.ftc.gov", ""), ("6 months of experience in a similar role", ""), ("There is a 6 month probation period for this position", ""), ("This role requires 12 months contract experience", ""), ("We operate through independent contractor territories", ""), ("This is a full-time permanent role", ""),
                 ("Duration: 6 months", ""), ("This role is a 12 month fixed term contract. The role will work within", "12-month contract"), ("Temporary Power Electrician needed", ""), ("Temporary employee offer package:", ""), ("-Temporary works & falsework calculations for launching gantries.", ""), ("Temporary Financial Assistance and Budget", ""), ("Temporary", "Temporary"), ("Joint Activities, Department of the Army. Full-time temporary position. Pay grade GS 12.", "Temporary"), ("Type: Independent Contractor – High-Standard Delivery Partner", "Independent contractor"), ("Compensation Real estate agents are independent contractors, not provided a salary or hourly wage.", "Independent contractor"),
                 ("PFH Technology are seeking an Interoperability Senior Support professional for a 24-month Contract position.", "24-month contract"), ("Real estate agents are considered independent contractors.", "Independent contractor"), ("Temporary (Summer)", "Temporary"), ("Temporary/Part time", "Temporary"), ("Temporary-Intermittent", "Temporary"), ("This is a standard nine-month faculty appointment.", ""), ("The position is a two (2) year term appointment", "2-year contract")):
        assert term_says(x) == w, (x, term_says(x), w)
    for x, w in (("THİS İS A SİX-MONTH CONTRACT.", "6-month contract"), ("This is a permanent position with 6 months maternity leave.", ""), ("We are looking for a tax analyst to prepare 1099 forms.", ""), ("This is a 1099 position.", "Independent contractor"), ("This role is a 9-month maternity leave cover.", "9-month contract (maternity cover)")):
        assert term_says(x) == w, (x, term_says(x), w)
    assert where_says("You must be located in the U.S. Virgin Islands or Puerto Rico.") == "You must be located in the U.S. Virgin Islands or Puerto Rico"
    print("ok")
