"""The words that name a license or a certificate in a posting, one pattern each (25 Dec 2026).

The names, the full names and who gives them are in certs.json, the count behind /certifications/ (24 Dec 2026); these are the patterns that made it,
checked then by a second reader on 120 postings. build.py hands them to the browser as data/licenses.json, where tools.js compares a resume with the
licenses a posting asks for (T.licenseGap). A pattern reads one line; abbreviations are matched as written, words in (?i:...) in either case.
"""
import re

RX = {
    "bls": r"\bBLS\b|(?i:\bbasic (?:cardiac )?life support\b)",
    "cpr": r"\bCPR\b|(?i:\bfirst[- ]aid (?:certif\w+|card|training certif\w+)\b)",
    "acls": r"\bACLS\b|(?i:\badvanced (?:cardiac|cardiovascular) life support\b)",
    "pals": r"\bPALS\b|(?i:\bpediatric advanced life support\b)",
    "nrp": r"\bNRP\b|(?i:\bneonatal resuscitation\b)",
    "tncc": r"\bTNCC\b|(?i:\btrauma nurs\w+ core course\b)",
    "rn": r"(?i:\b(?:registered nurse|RN)(?:'s)?(?: \(RN\))?[^.;]{0,25}\blicen[sc]\w*|\blicen[sc]\w*[^.;]{0,30}\b(?:registered nurse|registered professional nurse)\b)|\blicen[sc]\w* (?:as an? )?RN\b|(?i:\bregistered nurse\b[^.;]{0,25}(?:department of|board of nursing|division of professional))",
    "lpn": r"\b(?:LPN|LVN)\b[^.;]{0,25}(?i:\blicen[sc]\w*)|(?i:\blicensed (?:practical|vocational)(?: ?/ ?(?:practical|vocational))? nurse\b)",
    "cna": r"\bCNA\b|(?i:\bcertified nurs(?:ing|e.?s?) (?:assistant|aide)\b)",
    "ccrn": r"\bCCRN\b",
    "cma-aama": r"\b(?:RMA|CCMA|NCMA|NCRMA)\b|(?i:\bcertified (?:clinical )?medical assistant\b|\bmedical assistant certif\w+)",
    "cphT": r"\bCPhT\b|\bPTCB\b|\bExCPT\b|(?i:\bcertified pharmacy tech\w*)",
    "arrt": r"\bARRT\b|(?i:\bamerican registry of radiologic\b)",
    "ardms": r"\bA?RDMS\b|(?i:\bamerican registry (?:for|of) diagnostic medical sonograph\w+)",
    "emt": r"\bNREMT\b|\bEMT(?:-?[BPI])?\b[^.;]{0,20}(?i:certif\w*|licen\w*)|(?i:\bcertified emergency medical tech\w*)",
    "cst": r"\bCST\b(?=[^.;]{0,50}(?i:certif|surgical|NBSTSA|TS-C|scrub))|(?i:(?:surgical|scrub)[^.;]{0,50})\bCST\b|(?i:\b(?:certified|cert\.?) surgical tech\w*|\bNBSTSA\b)",
    "cpc": r"\bCPC(?:-A)?\b(?=[^.;]{0,60}(?i:cod|AAPC|CCS|RHI|certif))|\bAAPC\b|(?i:\bcertified professional coder\b)",
    "rhit": r"\bRHI[TA]\b",
    "bcba": r"\bBCBA(?:-D)?\b|(?i:\bboard[- ]certified behavior analyst\b)",
    "rbt": r"\bRBT\b|(?i:\bregistered behavior tech\w*)",
    "lcsw": r"\bLCSW(?:-?[A-Z])?\b|(?i:\blicensed (?:independent )?clinical social worker\b)",
    "security-plus": r"(?i:\bsecurity ?\+|\bsecurity plus\b|\bsec ?\+)",
    "a-plus": r"\bA\+(?=\W|$)(?! rat)(?=[^.;]{0,40}(?i:certif|network|security|comptia|CCNA|Net\+))|(?i:(?:comptia|certif\w*|network\+|security\+)[^.;]{0,30}?)\bA\+(?! rat)|(?i:\bcomptia a plus\b)",
    "network-plus": r"(?i:\bnetwork ?\+|\bnetwork plus\b|\bnet\+)",
    "cissp": r"\bCISSP\b",
    "cism": r"\bCISM\b",
    "cisa": r"\bCISA\b(?=[^.;]{0,80}(?i:CISSP|CISM|CIA|CPA|CRISC|certif|or |,))|(?:\b(?:CISSP|CISM|CRISC|CIA|CPA)\b[^.;]{0,40})\bCISA\b",
    "ceh": r"(?<![/.])\bC\|?EH\b(?!/)(?=[^.;]{0,80}(?:CISSP|OSCP|GIAC|GPEN|CISM|Security\+|(?i:certif|hacker)))|(?:\b(?:CISSP|OSCP|GIAC|GPEN|CISM|Security\+)[^.;]{0,60})\bC\|?EH\b|(?i:\bcertified ethical hacker\b)",
    "ccna": r"\bCCNA\b",
    "ccnp": r"\bCCNP\b",
    "aws": r"(?i:\baws[- ]certif\w+\b(?! weld)|\baws (?:(?!weld)\w+ ){0,3}certification|\bcertifi\w+ (?:in|from) aws\b|\baws (?:certified )?solutions? architect (?:associate|professional|certif\w+)|\bcertified solutions architect)",
    "azure": r"(?i:\bazure (?:\w+ ){0,3}certif\w+|\bmicrosoft certified:? azure)|\bAZ-\d{3}\b",
    "itil": r"\bITIL\b(?=[^.;]{0,60}(?i:certif|foundation))|(?i:certif\w+[^.;]{0,40})\bITIL\b",
    "cka": r"\bCKA[DS]?\b|(?i:\bcertified kubernetes\b)",
    "salesforce": r"(?i:\bsalesforce (?:certified|(?:\w+ ){0,3}certif\w+))",
    "pmp": r"\bPMP\b|(?i:\bproject management professional\b)",
    "scrum": r"\b(?:CSM|PSM|CSPO|PSPO)\b(?=[^.;]{0,50}(?:PMP|SAFe|PSM|CSPO|(?i:certif|scrum|agile)))|(?i:(?:scrum|agile|PMP)[^.;]{0,40})\b(?:CSM|PSM|CSPO|PSPO)\b|(?i:\bcertified scrum ?master\b|\bprofessional scrum master\b|\bscrum (?:master )?certif\w+)",
    "safe": r"\bSAFe\b[^.;]{0,30}(?i:certif\w*|agilist|POPM|practitioner)|(?i:certif\w+[^.;]{0,30})\bSAFe\b",
    "six-sigma": r"(?i:\b(?:green|black|yellow) belt\b|\bsix sigma certif\w+|\bcertified (?:lean )?six sigma)",
    "shrm": r"\bSHRM[- ]?(?:S?CP)\b|\bS?PHR\b|(?i:\bshrm certif\w+)",
    "cpsm": r"\bCPSM\b",
    "cscp": r"\bCSCP\b|\bCPIM\b|(?i:\bapics certif\w+)",
    "cpa": r"\bCPA\b(?!s? (?:firm|campaign|network|target|exam review|office))(?!,? (?:CPC|CPM|CPL|CTR|ROAS|CAC|LTV))(?<!CPC, CPA)(?<!CPM, CPA)|(?i:\bcertified public accountant\b)",
    "cfa": r"\bCFA\b(?=[^.;]{0,60}(?:CPA|CFP|CAIA|FRM|MBA|(?i:charter|designation|certif|level|candidate|progress)))|(?:\b(?:CPA|CFP|CAIA|FRM|MBA)\b[^.;]{0,30})\bCFA\b|(?i:\bchartered financial analyst\b)",
    "cma": r"(?:\bCPA\b[^.;]{0,20}|\bCFA\b[^.;]{0,20})\bCMA\b|\bCMA\b(?=[^.;]{0,20}\b(?:CPA|CFA|CIA)\b)|(?i:\bcertified management accountant\b)",
    "cia": r"(?:\b(?:CPA|CISA|CFE)\b[^.;]{0,20})\bCIA\b|\bCIA\b(?=[^.;]{0,20}\b(?:CPA|CISA|CFE)\b)|(?i:\bcertified internal auditor\b)",
    "cfp": r"\bCFP®?\b|(?i:\bcertified financial planner\b)",
    "cfe": r"\bCFE\b(?!-)(?=[^.;]{0,50}(?:CPA|CIA|CISA|CAMS|(?i:certif|examiner|designation)))|(?:\b(?:CPA|CIA|CISA|CAMS)\b[^.;]{0,30})\bCFE\b(?!-)|(?i:\bcertified fraud examiner\b)",
    "ea": r"(?i:\benrolled agent\b)|\bEA\b(?=[^.;]{0,20}\bCPA\b)|(?:\bCPA\b[^.;]{0,20})\bEA\b",
    "series-7": r"(?i:\bseries (?:6, ?|63, ?|65, ?|66, ?|24, ?)*7\b)|(?i:\bfinra\b[^.;]{0,30}\b7\b)",
    "series-66": r"(?i:\bseries [\d, /and&or]{0,20}\b6[356]\b)",
    "sie": r"\bSIE\b(?=[^.;]{0,60}(?i:series|exam|licen|finra|\b7\b|,|or ))|(?i:(?:finra|series|exam)[^.;]{0,40})\bSIE\b|(?i:\bsecurities industry essentials\b)",
    "life-health": r"(?i:\blife (?:and|&|/) ?(?:accident (?:and|&) )?health (?:insurance )?licen\w+|\blife,? (?:accident,? )?(?:and|&) health insurance licen\w+|\blife insurance licen\w+|\bhealth insurance licen\w+)",
    "property-casualty": r"(?i:\b(?:property (?:and|&|/) ?casualty|P ?& ?C)\b[^.;]{0,20}\blicen\w+|\blicen\w+[^.;]{0,30}\bproperty (?:and|&) casualty\b)",
    "real-estate": r"(?i:\breal estate (?:\w+ ){0,2}licen[sc]\w+|\blicensed real estate\b)",
    "cdl-a": r"(?i:\b(?:class[ -]a[ -](?:cdl|commercial)|cdl[ -](?:class[ -])?a\b|class a license|cdl \(?class a))",
    "cdl-b": r"(?i:\b(?:class[ -]b[ -](?:cdl|commercial)|cdl[ -](?:class[ -])?b\b|cdl \(?class b|class (?:a or b|a/b|a or class b)))",
    "hazmat": r"(?i:\b(?:hazmat|haz-mat|hazardous materials?)\b[^.;]{0,20}\bendors\w+|\bendors\w+[^.;]{0,30}\bhaz-?mat\b)",
    "twic": r"\bTWIC\b",
    "osha-10": r"(?i:\bosha[- ]?10\b|\b10[- ]hour osha\b|\bosha (?:\w+ )?10[- ]h)",
    "osha-30": r"(?i:\bosha[- ]?30\b|\b30[- ]hour osha\b|\bosha (?:\w+ )?30[- ]h|\bosha 10 ?(?:/|or|and) ?30\b)",
    "epa-608": r"(?i:\bepa(?: section)?(?: type)?[^.;]{0,12}\b608\b|\b608 certif\w+|\bepa (?:universal|refrigerant|cfc)[^.;]{0,12}certif\w+|\buniversal epa\b|\bepa certif\w+)",
    "journeyman": r"(?i:\bjourney(?:man|person|worker)[^.;]{0,25}\b(?:licen\w+|card)|\blicensed journey\w+)",
    "forklift": r"(?i:\bfork ?lift (?:\w+ ){0,2}(?:certif\w+|licen\w+)|\bcertified (?:forklift|fork lift))",
    "aws-weld": r"(?i:\baws d1\.\d\b|\bcertified weld\w+\b|\bweld\w* certif\w+)",
    "ase": r"\bASE\b(?=[^.;]{0,50}(?i:certif|master|technician|automotive|test|A[1-9]|G1|T[1-8]))|(?i:(?:certif\w*|automotive|master)[^.;]{0,40})\bASE\b",
    "ap": r"(?i:\bA ?& ?P\b[^.;]{0,30}(?:certif\w+|licen\w+)|\bairframe (?:and|&|/) ?power ?plant\b)",
    "pe": r"(?i:\bprofessional engineer(?:ing)?(?: \(PE\))?[^.;]{0,25}(?:licen\w+|registr\w+)|\blicensed professional engineer\b|\bregistered professional engineer\b)|\bP\.?E\.? (?i:licen\w+|registration)",
    "eit": r"\bE\.?I\.?T\b\.?(?=[^.;]{0,60}(?i:certif|PE|FE|licen|engineer|or ))|(?i:\bengineer[- ]in[- ]training\b|\bfundamentals of engineering\b)|\bFE exam\b",
    "leed": r"\bLEED\b[^.;]{0,20}(?:\bAP\b|\bGA\b|(?i:accredit\w+|certif\w+|green associate))",
    "csp": r"\bCSP\b(?=[^.;]{0,60}(?i:ASP|CIH|CHST|safety|certif))|(?i:\bcertified safety professional\b)",
    "servsafe": r"(?i:\bserv ?safe\b)",
    "food-handler": r"(?i:\bfood[- ]handler.?s?\b[^.;]{0,20}\b(?:card|permit|certif\w+|licen\w+)|\bfood handling certif\w+)",
    "alcohol": r"\bTIPS\b[^.;]{0,20}(?i:certif\w+|training)|(?i:\b(?:alcohol|liquor) (?:server|service|awareness|handling)?[^.;]{0,15}(?:certif\w+|permit|card|licen\w+)|\bresponsible beverage\b)|\bTABC\b",
    "guard-card": r"(?i:\bguard card\b|\bsecurity (?:guard|officer) (?:\w+ ){0,2}(?:licen\w+|registr\w+)|\bunarmed (?:security )?(?:guard )?licen\w+)",
    "cda": r"\bCDA\b(?=[^.;]{0,60}(?i:credential|certif|child|early|degree|associate|or ))|(?i:\bchild development associate\b)",
    "teaching": r"(?i:\b(?:teacher|teaching) (?:\w+ ){0,2}(?:licen[sc]\w*|certif\w*|credential\w*)|\bcertified teacher\b|\bstate (?:teaching )?certification\b[^.;]{0,30}\bteach\w*)",
    "personal-trainer": r"\bNASM\b|\bNSCA\b|\bACSM\b|(?i:\bcertified personal trainer\b|\bpersonal train(?:er|ing) certif\w+)",
    "cosmetology": r"(?i:\b(?:cosmetolog\w+|esthetician|aestheti\w+|barber)[^.;]{0,20}\blicen\w+|\blicensed (?:cosmetolog\w+|esthetician|barber))",
    "notary": r"(?i:\bnotary (?:public|commission|certif\w+|licen\w+))",
}


def js(p):
    """The pattern for a browser. (?i:...) inside a pattern is new there (Safari has it since 2025), so its letters become [aA] and the group a plain one."""
    out, i, low, cls = [], 0, [], False
    while i < len(p):
        c = p[i]
        if c == "\\" and not cls and p[i:i + 3] in (r"\w+", r"\w*"): out.append(r"\w{1,20}" if p[i + 2] == "+" else r"\w{0,20}"); i += 3; continue      # a resume line of 10,000 letters took seconds
        if c == "\\": out.append(p[i:i + 2]); i += 2; continue
        if cls:
            if c == "]": cls = False
            elif c.isalpha() and low and low[-1]:
                assert p[i + 1] != "-" or p[i + 2] == "]", p          # a range of letters: none is needed so far
                out.append(c.lower() + c.upper()); i += 1; continue
        elif c == "[": cls = True
        elif p.startswith("(?i:", i): low.append(True); out.append("(?:"); i += 4; continue
        elif c == "(":
            low.append(bool(low and low[-1]))
            m = re.match(r"\((?:\?(?::|=|!|<=|<!))?", p[i:]); out.append(m[0]); i += len(m[0]); continue
        elif c == ")": low.pop()
        elif c.isalpha() and low and low[-1]: out.append(f"[{c.lower()}{c.upper()}]"); i += 1; continue
        out.append(c); i += 1
    assert not low and not cls, p
    return "".join(out)


# /certifications/ counts some of them together ("SHRM-CP or PHR"); a resume names the one a person holds. Each part: name, full name, pattern (the
# bracketed words of a longer pattern are the name itself), as a resume writes it, what else in a resume says so.
_SCR = r"(?=[^.;]{0,50}(?:PMP|SAFe|CSM|PSM|CSPO|PSPO|(?i:certif|scrum|agile)))"
_ANY_SCR = r"\b(?:CSM|PSM|CSPO|PSPO)\b"
def _scrum(x, full, rx): return (x, full, rf"\b({x})\b{_SCR}|(?:(?i:scrum|agile|PMP)|{_ANY_SCR})[^.;]{{0,40}}\b({x})\b" + (f"|(?i:{rx})" if rx else ""), f"{full} ({x})", rx)
_WITH = r"(?:(?!\b(?:or|OR|[rR]equired|[pP]refer\w*|[pP]lus)\b)[^.;]){0,25}"          # "CPR and First Aid", not "CPR or First Aid"
PARTS = {
    "cpr": [("CPR and First Aid", "CPR and First Aid certification", rf"\bCPR\b{_WITH}(?i:\bfirst[- ]aid\b)|(?i:\bfirst[- ]aid\b){_WITH}\bCPR\b", "CPR and First Aid certification", ""),
            ("CPR", "CPR certification", r"\bCPR\b", "CPR certification", ""),
            ("First Aid", "First Aid certification", r"(?i:\b(first[- ]aid) (?:certif\w+|card|training certif\w+)\b|\b(first[- ]aid)\b)(?=[^.;]{0,30}\bCPR\b)|(?i:\b(first[- ]aid) (?:certif\w+|card|training certif\w+)\b)|\bCPR\b[^.;]{0,30}(?i:\b(first[- ]aid)\b)", "First Aid certification", r"\bfirst[- ]aid\b")],
    "lpn": [("LPN license", "Licensed Practical Nurse license", r"\b(LPN)\b[^.;]{0,25}(?i:\blicen[sc]\w*)|(?i:\blicensed (?:vocational ?/ ?)?(practical)(?: ?/ ?vocational)? nurse\b)", "Licensed Practical Nurse (LPN) license", r"\bL[PV]N\b|\blicensed (?:practical|vocational) nurse\b"),
            ("LVN license", "Licensed Vocational Nurse license", r"\b(LVN)\b[^.;]{0,25}(?i:\blicen[sc]\w*)|(?i:\blicensed (?:practical ?/ ?)?(vocational)(?: ?/ ?practical)? nurse\b)", "Licensed Vocational Nurse (LVN) license", r"\bL[PV]N\b|\blicensed (?:practical|vocational) nurse\b")],
    "cma-aama": [("Certified Medical Assistant", "Certified Medical Assistant", r"(?i:\bcertified medical assistant\b)", "Certified Medical Assistant (CMA)", r"\b(?:CMA|RMA|CCMA|NCMA|NCRMA)\b"),
                 ("CCMA", "Certified Clinical Medical Assistant", r"\bCCMA\b|(?i:\bcertified clinical medical assistant\b)", "Certified Clinical Medical Assistant (CCMA)", ""),
                 ("RMA", "Registered Medical Assistant", r"\bRMA\b|(?i:\bregistered medical assistant\b)", "Registered Medical Assistant (RMA)", ""),
                 ("NCMA", "National Certified Medical Assistant", r"\bNCMA\b", "National Certified Medical Assistant (NCMA)", ""),
                 ("Medical assistant certification", "Medical assistant certification", r"(?i:\bmedical assistant certif\w+)", "Medical assistant certification", r"\b(?:CMA|RMA|CCMA|NCMA|NCRMA)\b|\bcertified (?:clinical )?medical assistant\b")],
    "rhit": [("RHIT", "Registered Health Information Technician", r"\bRHIT\b", "Registered Health Information Technician (RHIT)", r"\bregistered health information technician\b"),
             ("RHIA", "Registered Health Information Administrator", r"\bRHIA\b", "Registered Health Information Administrator (RHIA)", r"\bregistered health information administrator\b")],
    "cka": [("CKA", "Certified Kubernetes Administrator", r"\bCKA\b|(?i:\bcertified kubernetes administrator\b)", "Certified Kubernetes Administrator (CKA)", ""),
            ("CKAD", "Certified Kubernetes Application Developer", r"\bCKAD\b|(?i:\bcertified kubernetes application developer\b)", "Certified Kubernetes Application Developer (CKAD)", ""),
            ("CKS", "Certified Kubernetes Security Specialist", r"\bCKS\b|(?i:\bcertified kubernetes security specialist\b)", "Certified Kubernetes Security Specialist (CKS)", "")],
    "scrum": [_scrum("CSM", "Certified ScrumMaster", r"\bcertified scrum ?master\b"), _scrum("PSM", "Professional Scrum Master", r"\bprofessional scrum master\b"),
              _scrum("CSPO", "Certified Scrum Product Owner", r"\bcertified scrum product owner\b"), _scrum("PSPO", "Professional Scrum Product Owner", r"\bprofessional scrum product owner\b"),
              ("Scrum certification", "Scrum certification", rf"(?i:\bscrum (?:master )?certif\w+)(?![^.;]{{0,60}}{_ANY_SCR})", "Scrum certification", _ANY_SCR + r"|\b(?:certified|professional) scrum\b")],
    "six-sigma": [("Six Sigma Green Belt", "Lean Six Sigma Green Belt", r"(?i:\b(green) ?(?:(?:/|or|and|&) ?black )?belt\b)", "Six Sigma Green Belt", r"\bblack belt\b"),
                  ("Six Sigma Black Belt", "Lean Six Sigma Black Belt", r"(?i:\b(black) ?(?:(?:/|or|and|&) ?green )?belt\b)", "Six Sigma Black Belt", ""),
                  ("Six Sigma Yellow Belt", "Lean Six Sigma Yellow Belt", r"(?i:\b(yellow) ?(?:(?:/|or|and|&) ?green )?belt\b)", "Six Sigma Yellow Belt", r"\b(?:green|black) belt\b"),
                  ("Six Sigma certification", "Lean Six Sigma certification", r"(?i:\b(?:six sigma certif\w+|certified (?:lean )?six sigma)\b(?![^.;]{0,60}\bbelt))", "Six Sigma certification", r"\bsix sigma\b")],
    "shrm": [("SHRM-CP", "SHRM Certified Professional", r"\bSHRM[- ]?CP\b", "SHRM Certified Professional (SHRM-CP)", r"\bSHRM[- ]?SCP\b"),
             ("SHRM-SCP", "SHRM Senior Certified Professional", r"\bSHRM[- ]?SCP\b", "SHRM Senior Certified Professional (SHRM-SCP)", ""),
             ("PHR", "Professional in Human Resources", r"\bPHR\b", "Professional in Human Resources (PHR)", r"\bSPHR\b|\bprofessional in human resources\b"),
             ("SPHR", "Senior Professional in Human Resources", r"\bSPHR\b", "Senior Professional in Human Resources (SPHR)", r"\bsenior professional in human resources\b"),
             ("SHRM certification", "SHRM certification", r"(?i:\bshrm certif\w+)(?![^.;]{0,60}\bSHRM[- ]?S?CP\b)", "SHRM certification", r"\bSHRM[- ]?S?CP\b")],
    "cscp": [("CSCP", "Certified Supply Chain Professional", r"\bCSCP\b", "Certified Supply Chain Professional (CSCP)", r"\bcertified supply chain professional\b"),
             ("CPIM", "Certified in Planning and Inventory Management", r"\bCPIM\b", "Certified in Planning and Inventory Management (CPIM)", r"\bcertified in (?:planning|production) and inventory management\b"),
             ("APICS certification", "APICS (ASCM) certification", r"(?i:\bapics certif\w+)(?![^.;]{0,60}\b(?:CSCP|CPIM|CLTD)\b)", "APICS certification", r"\b(?:CSCP|CPIM|CLTD)\b")],
    "aws": [("AWS Certified Solutions Architect", "AWS Certified Solutions Architect", r"(?i:\baws (?:certified )?solutions? architect (?:associate|professional|certif\w+)|\bcertified solutions architect\b)", "AWS Certified Solutions Architect", r"\bsolutions? architect\b.{0,12}\b(?:associate|professional)\b"),
            ("AWS certification", "AWS Certified (Cloud Practitioner, Solutions Architect and others)", RX["aws"], "AWS certification", r"\baws certified\b(?! weld)|\bcertified (?:cloud practitioner|solutions? architect)\b")],
    "azure": [(f"AZ-{n}", f"Microsoft Certified: {full}", rf"\bAZ[- ]?{n}\b", f"Microsoft Certified: {full} (AZ-{n})", rf"\bAZ[- ]?{n}\b|\b{full.lower()}\b|\bcertif\w*:? (?:in |as )?(?:an? )?{full.replace(' Associate', '').replace(' Expert', '').lower()}\b|\b{full.replace(' Associate', '').replace(' Expert', '').lower()}\b[^.;,]{{0,12}}\bcertif\w+") for n, full in (          # "Azure Administrator, 2023-2024" is a job, not the exam
                (900, "Azure Fundamentals"), (104, "Azure Administrator Associate"), (204, "Azure Developer Associate"), (305, "Azure Solutions Architect Expert"),
                (400, "DevOps Engineer Expert"), (500, "Azure Security Engineer Associate"), (700, "Azure Network Engineer Associate"))]
             + [("Azure certification", "Microsoft Azure certifications", RX["azure"], "Microsoft Azure certification", r"\bAZ-\d{3}\b|\bmicrosoft certified\b.{0,3}\b(?:azure|devops)\b")],
    "aws-weld": [(f"AWS D1.{n}", f"American Welding Society D1.{n} welding certification", rf"(?i:\b(?:aws ?|ansi/aws ?)?d1\.{n}\b)(?!\d)", f"AWS D1.{n} welding certification", rf"\bD1\.{n}\b") for n in (1, 2, 3, 5, 6, 8)]
                + [("CWI", "Certified Welding Inspector", r"\bCWI\b|(?i:\b(?:aws )?certified welding inspector\b)", "Certified Welding Inspector (CWI)", ""),
                   ("Certified Welder", "Certified Welder (American Welding Society and others)", r"(?i:\b(?:aws )?certified welder\b)", "Certified Welder", r"\bD1\.\d\b|\bweld\w* certif"),
                   ("Welding certification", "Welding certification", r"(?i:\b(?:aws )?certified welding\b(?! inspector)|\b(?:aws |american welding society (?:\(aws\) )?)?weld\w* certif\w+|\bamerican welding society(?: \(aws\))? certif\w+|\bcertif\w+ (?:\w+ ){0,2}american welding society(?: \(aws\))?)", "Welding certification", r"\bcertified weld(?:er|ing)\b(?! inspector)|\bD1\.\d\b|\bweld\w* certif")],
    "life-health": [("Life and health insurance license", "State life and health insurance license", r"(?i:\blife ?(?:and|&|/|,) ?(?:accident,? ?(?:and|&|/)? ?)?health (?:insurance )?licen\w+)", "Life and health insurance license", ""),
                    ("Life insurance license", "State life insurance license", r"(?i:\blife insurance licen\w+)", "Life insurance license", r"\blife\b.{0,20}\bhealth\b.{0,20}\blicen\w+"),
                    ("Health insurance license", "State health insurance license", r"(?i:(?:^|[(:] ?|\b(?!and\b)\w+ )(health insurance licen\w+))", "Health insurance license", r"\blife\b.{0,20}\bhealth\b.{0,20}\blicen\w+")],
    "cosmetology": [(f"{n} license", f"State {n.lower()} license", rf"(?i:\b({w})\b[^.;]{{0,30}}\blicen\w+|\blicensed (?:\w+(?:/| or |, ?(?:or )?)){{0,2}}({w})\b)", f"{n} license", rf"\blicensed .{{0,30}}\b{w}\b|\b{w}\b.{{0,30}}\blicen\w+")
                    for n, w in (("Cosmetology", r"cosmetolog(?:y|ist|ists)"), ("Esthetician", r"(?:esthetician|aesthetician|esthetics|aesthetics)s?"), ("Barber", r"barber(?:ing|s)?"))],
    "series-66": [(f"Series {n}", f"NASAA Series {n}", rf"(?i:\bseries [\d, /and&or]{{0,20}})\b({n})\b", f"Series {n}", rf"\bseries [\d, /and&or]{{0,20}}\b{n}\b") for n in (63, 65, 66)],
    "osha-30": [("OSHA 30", "OSHA 30-hour card", r"(?i:\bosha[- ]?30\b|\b30[- ]hour osha\b|\bosha (?:\w+ )?30[- ]h|\bosha 10 ?(?:/|or|and) ?(30)\b)", "OSHA 30", r"\bOSHA\b.{0,12}\b30\b|\b30[- ]hour OSHA\b")],
    "eit": [("EIT", "Engineer in Training", r"\bE\.?I\.?T\b\.?(?=[^.;]{0,60}(?i:certif|PE|FE|licen|engineer|or ))|(?i:\bengineer[- ]in[- ]training\b)", "Engineer in Training (EIT)", r"\bE\.?I\.?T?\b|\bengineer[- ]in[- ]training\b|\bengineer intern\b|\bFE exam\b|\bfundamentals of engineering\b"),
            ("FE exam", "Fundamentals of Engineering exam", r"\bFE exam\b|(?i:\bfundamentals of engineering\b)", "Fundamentals of Engineering (FE) exam", r"\bE\.?I\.?T\b|\bengineer[- ]in[- ]training\b|\bFE\b")],
}
# how a resume writes one, where neither "Full Name (ABBR)" nor the short name will do
WRITE = {"rn": "Registered Nurse (RN) license", "ccrn": "Critical Care Registered Nurse (CCRN)", "emt": "Emergency Medical Technician (EMT)", "arrt": "ARRT registration", "ardms": "ARDMS registration",
         "sie": "Securities Industry Essentials (SIE) exam", "ase": "Automotive Service Excellence (ASE) certification", "cda": "Child Development Associate (CDA) credential", "safe": "SAFe certification",
         "ap": "FAA Airframe and Powerplant (A&P) certificate", "notary": "Notary public commission", "pe": "Professional Engineer (PE) license", "twic": "Transportation Worker Identification Credential (TWIC)"}
# what else in a resume says a person has one, in either case; its full name counts too, but not where that is a job title or a line of work
ALSO = {"cdl-a": r"\bcommercial driver\W?s?\W? licen[sc]e\b.{0,20}\bclass a\b|\bCDL\b.{0,12}\bclass a\b|\bclass a\b.{0,15}\b(?:CDL|commercial)\b",
        "cdl-b": r"\bcommercial driver\W?s?\W? licen[sc]e\b.{0,20}\bclass [ab]\b|\bCDL\b.{0,12}\bclass [ab]\b|\bclass [ab]\b.{0,15}\b(?:CDL|commercial)\b|\bCDL[- ]a\b",
        "osha-10": r"\bOSHA\b.{0,12}\b[13]0\b|\b[13]0[- ]hour OSHA\b", "bls": r"\bbasic (?:cardiac )?life support\b", "acls": r"\badvanced cardiac life support\b",
        "rn": r"\b(?:compact|multi-?state) (?:rn |nurs\w+ |registered nurse )?licen[sc]e\b|\bnursing licen[sc]e\b|\blicensed (?:as an? )?(?:rn|registered nurse)\b"}
# Where a pattern reads the words around a name ("CPA or CFA"), the browser needs the name itself in brackets: it says what a line offers as a choice
NAMED = {"cisa": "CISA", "cfa": "CFA", "cma": "CMA", "cia": "CIA", "cfe": "CFE", "ea": "EA", "ceh": r"C\|?EH", "ase": "ASE", "cst": "CST", "a-plus": r"A\+", "sie": "SIE", "itil": "ITIL", "safe": "SAFe", "emt": r"EMT(?:-?[BPI])?"}
_CAB = r"\b(?:cdl|commercial|driver|drivers|driving|licen[sc]e|licenses|endorsements?)\b"          # "Class A or B office space" is no license
OWN = {"cdl-a": RX["cdl-a"] + rf"|(?i:\bclass (a)(?=(?:/| or | or class )b\b[^.;]{{0,40}}{_CAB})|{_CAB}[^.;]{{0,25}}\bclass (a)(?=(?:/| or | or class )b\b))",
       "cdl-b": rf"(?i:\b(?:class[ -]b[ -](?:cdl|commercial)|cdl[ -](?:class[ -])?b\b|cdl \(?class b)|\bclass a(?:/| or | or class )(b)\b(?=[^.;]{{0,40}}{_CAB})|{_CAB}[^.;]{{0,25}}\bclass a(?:/| or | or class )(b)\b)",
       "rn": r"(?i:\b(registered nurse|RN)(?:'s)?(?: \(RN\))?[^.;]{0,25}\blicen[sc]\w*|\blicen[sc]\w*[^.;]{0,30}\b(registered nurse|registered professional nurse)\b)|\blicen[sc]\w* (?:as an? )?(RN)\b|(?i:\b(registered nurse)\b[^.;]{0,25}(?:department of|board of nursing|division of professional))"}
NOT_BY_NAME = {"ccrn", "life-health", "property-casualty"}          # "sold life and health insurance"


def write(c):
    """The certificate of certs.json as a line of a resume: "Basic Life Support (BLS)", "CDL Class A"."""
    short = re.sub(r" \(.*\)$", "", c["name"])
    return WRITE.get(c["s"]) or (f"{c['full']} ({short})" if re.fullmatch(r"[A-Za-z]*[A-Z]\S*", short) and re.search(r"[A-Z].*[A-Z]", short) and short not in c["full"] else short)


def also(c):
    """A pattern (either case) for what else in a resume says so; "" when there is nothing."""
    words = re.sub(r"\(.*?\)", " ", re.sub(r"^State ", "", c["full"])).split()
    while words and words[-1].lower() in ("certification", "certifications", "certificate", "license", "credential", "exam", "commission"): words.pop()
    name = r"\b" + r"\W+".join(re.escape(w.strip(",")) for w in words) + r"\b" if len(words) >= 3 and c["s"] not in NOT_BY_NAME and " or " not in c["full"] else ""
    return "|".join(x for x in (ALSO.get(c["s"], ""), name) if x)


def for_browser(certs):
    """[[short name, full name, pattern, as a resume writes it, what else says so]] for the licenses and certificates of certs.json."""
    out = []
    rx = lambda s: js(OWN.get(s) or (RX[s].replace("\\b" + NAMED[s], f"\\b({NAMED[s]})") if s in NAMED else RX[s]))
    for c in certs:
        if c["s"] in PARTS: out += [[n, full, js(rx), line, more] for n, full, rx, line, more in PARTS[c["s"]]]
        elif c["s"] in RX: out.append([c["name"], c["full"], rx(c["s"]), write(c), also(c)])
    return out


assert js(r"\bA?B\b|(?i:\bfork ?lift (?:\w+ )?cert[sc]\w+)(?=[^.;]{0,9}(?i:ab))") == r"\bA?B\b|(?:\b[fF][oO][rR][kK] ?[lL][iI][fF][tT] (?:\w{1,20} )?[cC][eE][rR][tT][sScC]\w{1,20})(?=[^.;]{0,9}(?:[aA][bB]))"
assert all(RX[s].count("\\b" + n) for s, n in NAMED.items())
for _p in [*RX.values(), *OWN.values(), *(x[2] for v in PARTS.values() for x in v)]: re.compile(_p); re.compile(js(_p))
assert not any(re.compile(p).groups for p in RX.values()) and set(PARTS) <= set(RX)
