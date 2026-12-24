"""The spoken languages a posting asks for, read from its words: {"Russian": 2, "Ukrainian": 1}: 2 asked, 3 one of several asked
("Spanish, Russian or Arabic"), 1 a plus.
24 Dec 2026. The pages "Russian speaking jobs", "Arabic speaking jobs" (where most people sent by ChatGPT land) took every title that named a
country ("Affiliate Manager, Remote - Armenia") and missed the postings that ask for the language in their text. English is not read here.
A bare word is no language: "German market", "French fries", "polish the floor", "E-Verify (Spanish)", "translate this page to Spanish"."""
import re

WORDS = {"German": "german|deutsch|deutschkenntnisse|allemand|niemiecki", "French": "french|français|francais|française|französisch|francés|francuski", "Spanish": "spanish|español|espanol|castilian|spanisch|espagnol|espanhol", "Japanese": "japanese|日本語",
         "Portuguese": "portuguese|português|portugues|portugués", "Chinese": "chinese|mandarin|putonghua|中文|普通话", "Cantonese": "cantonese", "Italian": "italian|italiano|italienisch", "Dutch": "dutch|flemish|nederlands", "Korean": "korean|한국어",
         "Arabic": "arabic|arabe|árabe", "Polish": "polish|polski|polskiego|polnisch", "Turkish": "turkish|türkçe|turkce", "Russian": "russian|русский|русского|русским", "Hebrew": "hebrew", "Thai": "thai", "Vietnamese": "vietnamese",
         "Indonesian": "indonesian|bahasa indonesia|bahasa", "Malay": "malay|bahasa malaysia|bahasa melayu", "Swedish": "swedish|svenska", "Norwegian": "norwegian|norsk", "Danish": "danish|dansk", "Finnish": "finnish|suomi", "Icelandic": "icelandic",
         "Ukrainian": "ukrainian|українська|української|українською", "Filipino": "tagalog|filipino", "Czech": "czech|česky|čeština|českém|českého", "Slovak": "slovak|slovakian", "Hungarian": "hungarian|magyar", "Romanian": "romanian|română", "Bulgarian": "bulgarian",
         "Croatian": "croatian", "Serbian": "serbian", "Slovenian": "slovenian|slovene", "Estonian": "estonian", "Latvian": "latvian", "Lithuanian": "lithuanian", "Greek": "greek", "Hindi": "hindi", "Urdu": "urdu", "Bengali": "bengali|bangla",
         "Punjabi": "punjabi", "Tamil": "tamil", "Telugu": "telugu", "Marathi": "marathi", "Gujarati": "gujarati", "Kannada": "kannada", "Malayalam": "malayalam", "Persian": "farsi|persian|dari", "Pashto": "pashto", "Somali": "somali", "Swahili": "swahili",
         "Amharic": "amharic", "Armenian": "armenian", "Georgian": "georgian", "Azerbaijani": "azerbaijani|azeri", "Kazakh": "kazakh", "Uzbek": "uzbek", "Albanian": "albanian", "Macedonian": "macedonian", "Bosnian": "bosnian", "Catalan": "catalan",
         "Haitian Creole": "haitian creole|haitian|creole", "Cape Verdean Creole": "cape verdean creole|cape verdean|cabo verdean creole|kriolu", "Nepali": "nepali", "Burmese": "burmese", "Khmer": "khmer", "Lao": "lao|laotian", "Mongolian": "mongolian", "Afrikaans": "afrikaans",
         "Hmong": "hmong", "Tigrinya": "tigrinya", "Oromo": "oromo|oromiffa|oromifa|afaan oromo", "Lingala": "lingala", "Yoruba": "yoruba", "Hausa": "hausa", "Igbo": "igbo", "Kurdish": "kurdish|sorani|kurmanji", "Kyrgyz": "kyrgyz", "Tajik": "tajik", "Belarusian": "belarusian",
         "Sinhala": "sinhala|sinhalese", "Odia": "odia|oriya", "Assamese": "assamese", "Cebuano": "cebuano", "Samoan": "samoan", "Sindhi": "sindhi", "Yiddish": "yiddish", "Navajo": "navajo"}
NAME = {w: n for n, ws in WORDS.items() for w in ws.split("|")}


def _name(w):
    """The language a found word stands for. A search without case takes "İ", "ı" and "ſ" for i and s: "İTALİAN" is no key of NAME as it stands."""
    return NAME.get(w.lower().replace("\u0307", "").replace("ı", "i").replace("ſ", "s"))


# written with a small letter these are other words ("polish the floors", "lao", "dari"); their own spelling in their own language is small
_SMALL_OK = {w for w in NAME if not w.isascii()} | {"deutsch", "deutschkenntnisse", "español", "espanol", "italiano", "polski", "polskiego", "svenska", "norsk", "dansk", "suomi", "magyar", "nederlands", "türkçe", "francais", "spanish", "french", "german", "mandarin", "arabic",
                                                     "japanese", "chinese", "korean", "russian", "portuguese", "italian", "dutch", "tagalog", "hindi", "urdu", "vietnamese", "ukrainian", "cantonese", "turkish", "hebrew", "farsi", "allemand", "niemiecki", "francuski", "espagnol", "espanhol", "arabe", "árabe"}
_W = "|".join(sorted(map(re.escape, NAME), key=len, reverse=True))
WORD = re.compile(rf"(?<![\w-])(?:{_W})(?![\w])|(?<=[-/–])(?:{_W})(?![\w])|(?:日本語|中文|普通话|한국어)", re.I)
_ANY = rf"(?:{_W}|english|englisch|inglés|anglais|asl|sign language|another language|other languages?|a second language|local languages?)"

# a line that is no wish of the employer's: notices, translations of the page, right-to-work posters, sister pages
_NOTICE = re.compile(r"(?i)e-?verify|right to work|hablamos|se habla|details in |(?:to )?translat\w* (?:this|the) (?:web ?)?(?:page|site|posting|website|text|job)|(?:version|copy|poster|notice|flyer|information|form|document|application|page|posting|statement|supplement|rights)s?\b[^.;]{0,40}\b(?:available |also |is |details )?(?:in|\()\s*(?:english (?:and|or|&|/) )?(?:"
                     + _W + r")|para (?:ver|traducir|leer|solicitar)|haga clic|click here|workplace (?:rights|discrimination)|know your rights|equal (?:employment )?opportunity (?:is|poster)|labor laws? (?:poster|notice)|privacy (?:policy|notice)|(?:"
                     + _W + r") (?:version|translation) (?:of (?:this|the)|below|follows|available)|pay transparency (?:non|policy)|affirmative action")
# what follows the word when it is a nationality, a market, a dish, a dog, a place
_THING = (r"(?:\s+|-)(?:(?:(?!language|speaking)\w+\s+)?markets?|(?:public|bank|national) holidays?|programmes|ingredients?|agency|agencies|pioneer|leader|law|laws|company|companies|firms?|government|embassy|consulate|customers?|clients?|office|offices|entity|entities|subsidiar\w+|headquarters|hq|team|teams|border|citizens?|citizenship|nationals?|nationality|passport|residents?|bros|brothers|fish|fries|fry|press|"
          r"doors?|drains?|restaurants?|cuisine|cooking|kitchen|food|foods|dishes|dining|bakery|bistro|cafe|café|style|styles|wines?|beer|tea|massage|shepherds?|quarter|fork|springs?|lake|open|army|navy|military|armed|industry|industrial|automotive|manufactur\w+|brand|brands|"
          r"startup|start-up|holidays?|tax|gaap|accounting|regulat\w+|legislation|labou?r|economy|history|art|design|furniture|retail|bank|banks|banking|banker|railways?|football|soccer|league|state|parliament|police|dollars?|yen|won|lira|riviera|polynesia|guiana|town|village|new year|medicine|"
          r"american|americans|heritage|descent|origin|community college|university|universities|school|schools|competitors?|suppliers?|vendors?|factor(?:y|ies)|plant|plants|site|sites|investors?|founders?|parent|owned|based|born|made|built|engineering|tech|technology|healthcare|pharma\w*|energy|"
          r"grid|electricity|real estate|media|television|tv|games?|gaming|anime|manga|cars?|vehicles?|oems?|car|society|people|population|workforce|employees?|colleagues?|partners?|stakeholders?|time|hours|mustard|toast|bread|cheese|chocolate|pastry|pastries|desserts?|onion|bulldogs?|terrier|works|act|code|standard|standards|"
          r"council|ministry|authority|authorities|federal|national|region|regions|territory|coast|islands?|alps|hospital|hospitals|operations|business(?! (?:level|proficien|fluen|language|communicat|english|japanese))|businesses|organi[sz]ations?|group|sector|landscape|audiences?|users|consumers?|shoppers?|travell?ers|guests|gamers?|players?|teachers|students|children|parents|artists?|creators?|influencers?|housing|chapters?|life|letters?|organisations?|republic|medical cent\w+|hospital|health|wonderland|canadians?|immigrants?|refugees?|culinary|techniques?|speaking (?:country|countries)|security|clearance|csd|infrastructure|courts?|teeth|restorations?|surfaces?|floors?|edges|nails|silverware|glassware|dentures?)\b")
_ASK_BEFORE = re.compile(r"(?i)\b(?:fluen\w+|fließend\w*|proficien\w+|bi-?lingual\w*|bi-?litera\w+|multi-?lingual\w*|tri-?lingual\w*|(?:near[- ])?nativ\w+|native[- ]level|mother[- ]tongue|conversational\w*|conversant|converse|business[- ]level|working (?:knowledge|proficiency)|knowledge|command|mastery|speak|speaks|spoken|speaker|speaking|"
                         r"read|reading|write|writes|writing|written|oral|orally|verbal|verbally|communicat\w+|litera\w+|interpret\w*|translat\w*|language|languages|linguistic|lingual|skills?|competen\w+|level|understand\w*|comprehension|expertise|ability|able|good|strong|excellent|solid|advanced|intermediate|basic|sehr|gute|teach\w*|"
                         r"tutor\w*|learn\w*|study|studied|transcri\w+|locali[sz]\w+|annotat\w+|voice|c1|c2|b1|b2|a1|a2|jlpt|n1|n2|n3|sprichst|sprechen|spricht|beherrsch\w+|verhandlungssicher\w*|parl\w+|habla\w*|domluv\w+|ovlád\w+|dominio|maîtrise|znajomość|kenntnisse|sprach\w+|idioma\w*|langues?|język\w*|native-level|required|must|preferr?ed|plus|desired|asset|advantage|nivel|bilingüe|bilingue)\b")
_LIST_REST = re.compile(r"(?i)(?:[\s,)–—:/(&-]+|(?:" + _W + r"|english|other|further|additional|multiple|european|asian|regional|indian|african|foreign|local|international|(?:and|or) an? \w+ languages?|(?-i:(?:and|or) [A-Z][a-z]+)|and|or)\b)*")          # what may stand between the language and the word that asks for it
_ASK_AFTER = re.compile(r"(?i)(?:languages?|skills?|fluen\w+|proficien\w+|speak\w*|spoken|native\w*|mother tongue|litera\w+|comprehension|required|mandatory|must|preferr?ed|prefered|essential|necessary|needed|desired|desirable|highly|strongly|is|are|as|a plus|plus|"
                        r"would|will|may|can|could|preferable|proficient|an? (?:asset|advantage|bonus|benefit|must|big|strong|huge|nice)|nice|bonus|advantage\w*|asset|beneficial|helpful|optional|c1|c2|b1|b2|a1|a2|c ?1|n1|n2|n3|l1|l2|level|business|professional|conversational|intermediate|advanced|basic|written|verbal|oral|interpret\w*|translat\w*|linguists?|transcri\w+|"
                        r"teachers?|tutors?|instructors?|lessons?|classes|class|course|locali[sz]\w+|copywrit\w+|editors?|proofread\w*|voice|annotat\w+|evaluat\w+|content|bilingual|incentive|differential|at (?:an? |least )?(?:\w+ )?(?:c1|c2|b1|b2|level|native)|kenntnisse|fließend|verhandlungssicher|erforderlich|sprach\w*|jazy[kc]\w*)\b")
_PLUS = re.compile(r"(?i)\b(?:(?:big|strong|huge|definite|major|real|great|added|considered|is|are|as|be|an?)?\s*(?:a )?plus(?:es)?(?! (?:commission|bonus|benefits|equity|tips|an?|another|one|any|either)\b)\b|preferr?ed|preferably|preference|prefer|advantage\w*|asset|bonus(?! (?:plan|pay|program|structure|opportunit|eligib))|nice[- ]to[- ]haves?|desirable|desired|beneficial|priorit\w+|(?:will|would) enhance|additional compensation|if (?:you(?:[’']re| are) )?(?:bilingual|fluent)|"
                   r"helpful|ideally|optional|not (?:required|mandatory|necessary|essential|needed)|would be (?:great|good|nice|fantastic|awesome|amazing|brilliant|an?|ideal|useful|considered|valued|appreciated|welcome)|(?<!to )welcome(?! to\b| an?\b)|a benefit|useful|valued|appreciated|von vorteil|wünschenswert|(?:encouraged|invited) to apply|incentive|differential|un (?:plus|atout)|deseable|mile widzian\w+)\b|\ba\+|\(\+\)")
_MUST = re.compile(r"(?i)\b(?<!not )(?:required|requirement|requires?|must(?! pass)|mandatory|essential|necessary|needed|need to|a must|erforderlich|obligatoire|indispensable|imprescindible|obligatorio|wymagan\w+)\b")
_WISH_HEAD = re.compile(r"(?i)^\W*(?:.{3,40} [–—-] (?:(?:nice|good|great) to have|(?:desirable|desired|preferred)(?: \w+){0,4})|nice[- ]to[- ]haves?|(?:strongly |highly )?preferred(?: \w+){0,4}|valued(?: \w+){0,2}|not (?:a must|required|mandatory),? but .*|recommended(?: \w+){0,2}|(?:ways to |how to )?stand out.*|(?:strong|ideal|great|the best|successful)? ?candidates? (?:may|might|would) .*|(?:(?:any of )?the following|these|this|it|any of these)\b.{0,30}\b(?:would|will|is|are|considered)(?: be)?(?: also)? (?:an? )?(?:advantage\w*|plus|asset|bonus|beneficial|desirable|preferred)|bonus(?: points?| skills?)?(?: (?:if|for).*)?|desired(?: \w+){0,4}|desirable(?: \w+){0,4}|(?:it'?s )?a plus(?: if.*)?|pluses|what would (?:be|make).*|good to have|great to have|extra credit|ideal(?:ly)?.*|optional|additional (?:skills|qualifications)|"
                        r"we(?:'d| would) love.*|even better.*|(?:it |that )?(?:would|will) be (?:great|nice|good|fantastic|awesome|amazing|brilliant|perfect|ideal|a plus).*|standout.*|assets?|advantageous.*|we prefer.*|preferences?)(?:\s*\([^)]*\))?\W*$")
_WISH_ANY = re.compile(r"(?i)\b(?:bonus|(?:nice|good|great)[- ]to[- ]haves?|preferr?ed|desired|desirable|a plus|pluses|(?:it |that )?helps? if|extra (?:points|credit)|put you (?:forward|ahead)|set you apart|stand ?out|may also|advantage\w*|not (?:required|mandatory|necessary|a must|essential)|would love|[’']d love|"
                       r"even better|ideally|valued|recommended|optional|beneficial|an asset|makes? you (?:a )?(?:great|special|shine))\b")
_ASK_HEAD = re.compile(r"(?i)^\W*(?:(?:minimum|basic|required|key|job|essential|core|mandatory|must[- ]have|your|the|our)?\s*(?:requirements?|qualifications?|skills?|experience|must[- ]haves?|languages?(?: skills?| requirements?)?|what (?:you|we).*|who you are.*|you (?:have|are|bring).*|about you.*|education.*|responsibilities|duties.*|(?:\w+ ){0,2}standards))\W*$")
_SAME_LIST = re.compile(r"(?i)(?:\s*\([^)]*\))?(?:[\s,/&+;()–-]|(?:and|or|to|addition|either|both|also|any|in|plus|y|et|und|other|another|languages?|speaking|speakers?|english|asl|a|second|local)\b|(?<=[,\s])(?-i:[A-Z][a-z]{2,})(?=\s*,|\s+(?:and|or)\b))*")          # a language not in WORDS stands between commas as well: "Farsi, Karen, Pashto"
# "Support customers by phone and email in English and Spanish": the work is done in it
_SERVE = re.compile(r"(?i)\b(?:support\w*|service|serv(?:e|ing)|assist\w*|help\w*|respond\w*|answer\w*|customers?|clients?|callers?|calls?|emails?|correspond\w*|content|cop(?:y|ies)|documents?|reports?|conduct\w*|deliver\w*|work(?:ing)?)\b[^.;:]{0,60}\bin (?:both )?(?:english(?:,| and| &|/) ?(?:and )?)?$")
_FREE = re.compile(r"(?i)^(?:[\s,)(–—:-]|\b(?:languages?|skills?|speaking|populations?|proficiency|fluency|knowledge|level|is|are|but|though|although|however|it|also|this|strictly|absolutely)\b)*\bnot (?:be )?(?:a )?(?:required|requirement|necessary|needed|mandatory|must|essential)\b")
_LEAD = re.compile(r"(?i)^\W*(?:bonus|nice[- ]to[- ]haves?|preferred|desired|desirable|optional)\b(?: \w+){0,3} (?:include\w*|are)\b")          # "Bonus qualifications include ... Spanish or Japanese"
_PATHS = re.compile(r"(?i)\b(?:pathways?|immersion|programs?|programmes?|tracks?|degrees?|majors?|minors?) in $")          # what a school teaches
_NATION = re.compile(rf"(?i)(?:{_W})-?(?:\s*(?:,|/|and|or|&)\s*(?:and\s+)?(?:{_W}|(?-i:[A-Z][a-z]+)))*{_THING}")
_LESSONS = re.compile(r"(?i)\b(?:free|complimentary|access to|we (?:offer|pay|cover|provide)|nurture|improve|enhance|learn(?:ing)?|subsidi[sz]ed|company[- ]paid|weekly|online|in-house)\b[^.]{0,90}\b(?:lessons|class|classes|courses?|training|tuition)\b|\bcourse support\b|deep[- ]tissue|coronal")          # a benefit, a massage, a dental polish
_CROWD = re.compile(r"(?i)^[- ]speaking (?:customers?|clients?|patients?|famil\w+|communit\w+|populations?|countr\w+|markets?|regions?|audiences?|users?|members?|individuals|people|consumers?|partners?|residents|students|guests|teams?|territor\w+|world|callers)")
_TITLE_NOT = re.compile(rf"(?i)(?:{_W})(?:\s+|-)(?:bros|fries|fry|press|restaurants?|cuisine|kitchen|bakery|bistro|market|markets|shepherd|quarter|fork|springs?|massage|food|foods|chef|cook|grill|open|army|town|bank|garden|wines?|specialty|fine dining|concept|labou?r law|tax|gaap|law|payroll|accounting|region|territory|office|branch|wonderland|republic|american school|american international|toast|laundry|riviera|heritage|studies)\b|(?:nail|floor|car|metal|shoe|silver|hand) polish|polish(?:er|ing)")


def _caps(w):
    return w.lower() in _SMALL_OK or w[:1].isupper()


def in_title(title):
    """The languages a title names: "Armenian Interpreter", "Customer Support (Russian-speaking)", never "Dutch Bros" or "Italian Restaurant Manager"."""
    t = _TITLE_NOT.sub(lambda m: " " * len(m[0]), title or "")
    if re.search(r"(?i)\b(?:sand(?:er|ing)?|buff\w*|deburr\w*|finish\w*|grind\w*|weld\w*|lapp\w*|optic\w*|glass|stone|tile|concrete|machin\w*|metal\w*|silicon|wafer|cmp|water|beauty|cosmetic\w*)\b", t): t = re.sub("Polish", " ", t)
    return [n for n in dict.fromkeys(_name(m[0]) for m in WORD.finditer(t) if m[0][:1].isupper() or not m[0].isascii() or m[0].lower() != "polish") if n]


def tongues(title, text):
    """{language: 2 asked, 1 a plus} for a posting: its title, then every line of its text."""
    out, wish = {n: 1 if _TITLE_PLUS.search(title) else 3 if _TITLE_OR.search(title) else 2 for n in in_title(title)}, False
    own = set(out)
    if (w_ := written(text)): out[w_] = 2
    # a list broken over lines, as in a pasted PDF: "such as Arabic, Burmese, Dari, Farsi,<br>Karen, Pashto ... or<br>Ukrainian is preferred"
    text = re.sub(r"(?<=[a-z,]),[ \t]*\n[ \t]*(?=[A-Za-z])|(?<= or)[ \t]*\n[ \t]*(?=[A-Za-z])|(?<= and)[ \t]*\n[ \t]*(?=[A-Za-z])", lambda m: ", " if m[0][0] == "," else " ", text or "")
    for line in text.split("\n"):
        s = line.strip()
        if not s: continue
        if not _named(s):
            if len(s) < 70:
                if _WISH_HEAD.match(s): wish = True
                elif _ASK_HEAD.match(s): wish = False
            if len(s) < 120 and s.endswith(":") and _WISH_ANY.search(s): wish = True          # "It helps if you:", "Bonus points for:", "Preferred education, skills and experience:"
            continue
        here = wish or bool(_LEAD.match(s)) or bool((h_ := _HEAD.match(s)) and _WISH_HEAD.match(h_[1]))          # "Nice to have: luxury experience; bilingual English and French"
        for part in re.split(r"(?<=[a-z)\]”\"0-9])[.!?](?=\s+[A-Z•\-*])|[•●▪■·]|\s\*\s|;(?=\s)", s):
            if not _named(part) or _NOTICE.search(part) or _LESSONS.search(part): continue
            for n, v in _part(part, here).items(): out[n] = max(out.get(n, 0), v, key=_RANK.index)
    # "Telugu Language Specialist" whose text lists the fifteen languages the project is open in: the one in the title is asked of this person
    if own and len(out) - len(own) >= MANY: return {n: v for n, v in out.items() if n in own}
    return {n: 3 if v == 2 else v for n, v in out.items()} if not own and sum(v >= 2 for v in out.values()) >= MANY else out          # one language of a long list, not all of them


MANY, _RANK = 5, (0, 1, 3, 2)
_TITLE_PLUS = re.compile(r"(?i)\b(?:preferr?ed|a plus|desired|desirable|an? (?:asset|advantage)|nice to have|optional)\b")
_TITLE_OR = re.compile(rf"(?i)\b(?:{_W})(?:[- ]speaking)?(?:\s*[,/]\s*(?:{_W}))*,? or (?:{_W})\b")          # "French or German Support Agent"
_NO_NEED = re.compile(r"(?i)\b(?:(?:do|does|did|will)(?: not|n[’']t) (?:need|have|require)|no need)\b(?: to)?(?:(?!\b(?:but|if|unless)\b)[^,.;:]){0,30}$")          # "You do not need to speak German."
_NONE = re.compile(r"(?i)\bno (?:prior |previous )?(?:(?:knowledge|command|fluency|proficiency) (?:of|in) )?$")          # "No German required"
_ENGLISH_PLUS = re.compile(r"(?i)\benglish\b(?:\s+(?:language|skills?|proficiency|knowledge|fluency|is|are|would|will|be|considered|also|as|strongly|highly))*\s+(?:a (?:big |strong |huge )?plus|an? (?:asset|advantage|bonus)|preferred|desirable|helpful|not (?:required|necessary|needed|mandatory|a must)|nice to have|optional)\b")


def english(tags, text):
    """Is English asked? The skill "English" says only that the posting speaks of it: "Must speak Spanish. English is a plus."."""
    return "English" in tags and not _ENGLISH_PLUS.search(text or "")


_HEAD, _MORE = re.compile(r"([^:]{4,60}):\s"), re.compile(r"(?i)\b(?:other|further|additional|another|any|local|more|third|second)\b(?: \w+){0,2} languages?\b")
_WITH = re.compile(r"(?i)[\s,/&)(]*(?:and|or|and/or|/|&)[\s/]*(?:an)?(?:other|additional|any)\b")          # "Spanish or other language skills are a plus": the plus is Spanish too
_TOKEN, _KEYS = re.compile(r"[^\W\d_]+"), {w.split()[0] for w in NAME}


def words(langs, english=False):
    """The line on the job's page: "English, Russian; Ukrainian a plus", "One of: Spanish, Russian, Arabic"."""
    of = lambda k: [n for n, v in langs.items() if v == k]
    must, one, plus = (["English"] if english else []) + of(2), of(3), of(1)
    say = [", ".join(must)] if must else []
    if one: say.append(("one of " if must else "One of ") + ", ".join(one[:8]) + (f" and {len(one) - 8} more" if len(one) > 8 else ""))
    if plus: say.append(", ".join(plus[:8]) + (f" and {len(plus) - 8} more" if len(plus) > 8 else "") + " a plus")
    return "; ".join(say)


def _named(s):
    """A quick look before the slow one: does the line hold a language's name at all?"""
    return not _KEYS.isdisjoint(_TOKEN.findall(s.lower())) or bool(re.search("日本語|中文|普通话|한국어", s))


# A posting written in another language asks for that language. Words that no English text uses often; scripts of their own come first.
_SCRIPTS = (("Japanese", r"[\u3040-\u30ff]", .08), ("Korean", r"[\uac00-\ud7af]", .4), ("Chinese", r"[\u4e00-\u9fff]", .4), ("Ukrainian", r"[іїєґІЇЄҐ]", .01), ("Russian", r"[ыэъЫЭЪ]", .01), ("Greek", r"[\u0370-\u03ff]", .4),
            ("Thai", r"[\u0e00-\u0e7f]", .4), ("Hebrew", r"[\u0590-\u05ff]", .4), ("Arabic", r"[\u0600-\u06ff]", .4))
_FOREIGN = re.compile(r"[\u0370-\u03ff\u0400-\u04ff\u0590-\u05ff\u0600-\u06ff\u0e00-\u0e7f\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]")
_SMALL = {"German": "und der die das für mit wir ist ein eine von den auf sie bei", "French": "de la le et les des vous nous une pour dans avec sur est votre du au", "Spanish": "de la y los las del para una con por que el en tu nuestro", "Portuguese": "de e os as para uma com você não do da em seu nossa",
          "Italian": "la e di per il con della nel che una dei delle sono", "Dutch": "de en het van een voor met je wij de zijn bij ons", "Polish": "oraz się na w z do dla jest nie pracy", "Swedish": "och att som för med av är en vi du", "Danish": "og til af med som er du vi på", "Norwegian": "og til av med som er du vi på",
          "Finnish": "ja on sekä että olet meillä työ", "Czech": "a na se pro v nebo že jsme je s do k z i od vám ve jste máte", "Romanian": "la și de în cu la pentru sau să", "Hungarian": "és a az egy hogy van", "Turkish": "ve bir için ile olarak bu", "Indonesian": "dan yang untuk dengan di dalam", "Vietnamese": "và các cho của trong với"}
_SMALL = {k: set(v.split()) for k, v in _SMALL.items()}


def written(text):
    """The language the posting itself is written in, when it is not English."""
    text = text or ""
    other = len(_FOREIGN.findall(text))
    if other >= 300 or other >= 40 and other >= .5 * len(re.findall(r"[A-Za-z]", text)): return next((n for n, rx, k in _SCRIPTS if len(re.findall(rx, text)) >= other * k), None)
    low = text.lower(); size = low.count(" ")
    if size < 60 or low.count(" the ") + low.count(" and ") > size / 60: return None
    t = _TOKEN.findall(low); best = max(((sum(w in ws for w in t), n) for n, ws in _SMALL.items()))
    if best[0] < .16 * len(t): return None
    if best[1] in ("Danish", "Norwegian"): return "Danish" if t.count("af") > t.count("av") else "Norwegian"
    return best[1]


def _part(s, wish):
    got, ms = {}, [m for m in WORD.finditer(s) if _caps(m[0])]
    if not ms: return got
    runs = []                                   # neighbours that are one list: "Russian, Ukrainian or Kazakh"
    for m in ms:
        gap = s[runs[-1][-1].end():m.start()] if runs else ""
        if runs and len(gap) < 60 and _SAME_LIST.fullmatch(gap): runs[-1].append(m)
        else: runs.append([m])
    only = len(re.sub(rf"(?i){_ANY}|[\W\d_]|\band\b|\bor\b", "", s)) < 14          # the line is the language: "- Russian", "Languages: Russian, English"
    for i, run in enumerate(runs):
        a, b = run[0].start(), run[-1].end()
        left, right = s[runs[i - 1][-1].end() if i else 0:a], s[b:runs[i + 1][0].start() if i + 1 < len(runs) else len(s)]
        if _NATION.match(s, run[-1].start()): continue                      # the German market, a French company
        crowd = _CROWD.match(right)
        before, after = _ASK_BEFORE.search(left[-70:]), _ASK_AFTER.match(right, _LIST_REST.match(right).end())
        if not (before or after or only or _SERVE.search(left[-120:])) or _PATHS.search(left): continue
        if re.search(r"(?i)\b(?:learn|study|studying) $", left) and not after or re.search(r"(?i)\b(?:non|other than)[\s-]*$", left): continue
        near_r, near_l = right[:90], left[-90:]
        if (f_ := _FREE.match(right)) and not _PLUS.search(right[f_.end():][:60]) and not _PLUS.search(near_l): continue          # "Dutch is not required."
        plus_r, must_r = _PLUS.search(near_r), _MUST.search(near_r)
        if not plus_r and (_NO_NEED.search(near_l) or _NONE.search(near_l) and re.match(r"(?i)(?:\s+(?:language|skills?|knowledge|fluency|proficiency|is|are))*\s+(?:required|needed|necessary)\b", right)): continue
        if plus_r and not _WITH.match(right) and _MORE.search(near_r[:plus_r.start()]): plus_r = None          # "fluent in German, further languages are an advantage"
        if not plus_r and not must_r and i + 1 < len(runs) and len(right) < 30 and "." not in right: plus_r = _PLUS.search(s[runs[i + 1][-1].end():][:60]); must_r = _MUST.search(s[runs[i + 1][-1].end():][:60])          # "(Mandarin, Bahasa Malaysia or Indonesia, Korean) is a plus"
        plus_l, must_l = _PLUS.search(near_l), _MUST.search(near_l)
        if plus_r and (not must_r or plus_r.start() <= must_r.start()): v = 1
        elif must_r: v = 2
        elif plus_l and (not must_l or plus_l.start() > must_l.start()): v = 1
        elif must_l: v = 2
        else: v = 1 if wish or crowd else 2
        # "Spanish, Russian or Arabic", "one of: French, German, Italian": any one of them
        names = {_name(m[0]) for m in run} - {None}
        if v == 2 and len(names) > 1 and (len(names) >= MANY or re.search(r"(?i)\bor\b", s[a:b]) or re.search(r"(?i)\b(?:one|any|either|at least one) (?:of|or more)\b", near_l)): v = 3
        # "German, or a southern European language such as French": either will do
        if v == 2 and any(len(g_) < 60 and re.search(r"(?i)(?:^|[\s,])or\b[^.;]*\blanguage", g_) for g_ in (right if i + 1 < len(runs) else "", left if i else "")): v = 3
        for n in names: got[n] = max(got.get(n, 0), v, key=_RANK.index)
    return got


if __name__ == "__main__":
    for t, x, w in (("Armenian Interpreter", "Language: Lao", {"Armenian": 2, "Lao": 2}), ("Berater", "Wir suchen für unser Team eine Person mit Freude an der Arbeit und an den Kunden. Du bist gut mit Menschen und arbeitest gern bei uns. " * 5, {"German": 2}), ("Agent", "Fluent in Spanish, Russian or Arabic", {"Spanish": 3, "Russian": 3, "Arabic": 3}), ("Affiliate Manager (Remote - Armenia)", "You run partners in the Armenian market.", {}),
                    ("Broista", "At Dutch Bros Coffee we make a difference.", {}), ("Engineer", "E-Verify (Spanish and English)\nRight to Work (English) / Right to Work (Spanish)", {}),
                    ("Groomer", "To translate this webpage to Spanish or other languages on your internet browser click the translate button", {}),
                    ("Support Agent", "Fluent Russian and English; Ukrainian is a plus", {"Russian": 2, "Ukrainian": 1}), ("Clerk", "Bilingual in Spanish is a plus.", {"Spanish": 1}),
                    ("Banker", "Spanish Speaking - Required", {"Spanish": 2}), ("Counsel", "Bilingualism in English and French (spoken and written) is mandatory", {"French": 2}),
                    ("Janitor", "Polish floors and clean glass. Polishes brass.", {}), ("Warehouse", "makers of Oreo, Triscuit, Sour Patch and Swedish Fish to name a few.", {}),
                    ("Dev", "Nice to have\nGerman (B2)\nRequirements\nPython", {"German": 1}), ("Dev", "Knowledge of German labour law", {}), ("PA", "Preferred Qualifications\nBilingual (English/Spanish or other relevant languages).", {"Spanish": 1}),
                    ("AE", "Fluency in Thai and strong professional English\nExisting relationships within the Thai partner ecosystem", {"Thai": 2}), ("Teacher", "Languages: Russian, Uzbek, English", {"Russian": 2, "Uzbek": 2}),
                    ("Banker II - Spanish Speaking Preferred", "", {"Spanish": 1}), ("Polisher, Deburr, Polish", "", {}), ("Dutch Wonderland Manager", "", {}), ("Rater (Czech Republic)", "", {}), ("Support Specialist Toronto", "French may be considered an asset", {"French": 1}),
                    ("CSM", "Nurture your language skills with real-life English, Spanish, and Catalan lessons.", {}), ("Marketer", "Additional Asian languages, such as Mandarin, Cantonese, Bahasa, Thai, Vietnamese, Korean, or Japanese.", dict.fromkeys(("Chinese", "Cantonese", "Indonesian", "Thai", "Vietnamese", "Korean", "Japanese"), 3)),
                    ("Telugu Specialist", "Arabic (Egypt) — Egypt\nBengali — India\nFrench — France\nHindi — India\nItalian — Italy\nKorean — South Korea", {"Telugu": 2}), ("CSM", "Harvey already works with leading Japanese firms.", {})):
        g = tongues(t, x); assert g == w, (t, x, g, w)
    assert words({"Russian": 2, "Ukrainian": 1}, True) == "English, Russian; Ukrainian a plus" and words({"Spanish": 3, "Arabic": 3}) == "One of Spanish, Arabic", words({"Spanish": 3, "Arabic": 3})
    for x, w in (("Fluent in English and German (spoken and written), knowledge of further languages is an advantage", {"German": 2}), ("Fluent in Spanish, other languages also beneficial.", {"Spanish": 2}),
                 ("The following would be an advantage:\nSwedish and/or French language skills.", {"Swedish": 1, "French": 1}), ("Nice to have: experience in luxury; bilingual English and French or Spanish.", {"French": 1, "Spanish": 1}),
                 ("Ways to stand out from the crowd:\nBilingual Chinese, Korean, or Japanese.", {"Chinese": 1, "Korean": 1, "Japanese": 1}), ("Bilingual English and Spanish encouraged to apply", {"Spanish": 1}), ("Spanish Speaking Incentive", {"Spanish": 1}), ("Fluency in English is a requirement; Spanish, Creole, and other languages a plus.", {"Spanish": 1, "Haitian Creole": 1}),
                 ("Ability to speak fluent English; Spanish or other bilingual language skills are a plus.", {"Spanish": 1}), ("Bilingual English/Spanish or another language will be considered an asset.", {"Spanish": 1}),
                 ("German at C1 level or above, and fluent English.", {"German": 2}), ("Spanish and Karen bilingual applicants encouraged to apply", {"Spanish": 1}), ("Du sprichst verhandlungssicher Deutsch, gut Englisch", {"German": 2}),
                 ("Classical French culinary training is highly preferred.", {}), ("Language learning support: English and Spanish lessons.", {}), ("Nice to have\nRomanian and other European languages.", {"Romanian": 1}), ("Hmong or Somali speaker required", {"Hmong": 3, "Somali": 3}),
                 ("regional language proficiency (e.g., Mandarin, Bahasa Malaysia or Indonesia, Korean, Japanese, or Hindi) is a plus", dict.fromkeys(("Chinese", "Malay", "Korean", "Japanese", "Hindi"), 1))):
        g = tongues("Analyst", x); assert g == w, (x, g, w)
    for x, w in (("Bonus Points For:\nBilingual in English and Mandarin, Punjabi, or French.", {"Chinese": 1, "Punjabi": 1, "French": 1}), ("Nice to Haves (not mandatory)\nFrench or Spanish language skills.", {"French": 1, "Spanish": 1}),
                 ("It helps if you:\nSpeak Swedish or Danish", {"Swedish": 1, "Danish": 1}), ("Strong candidates may also have:\nfluency in French or German", {"French": 1, "German": 1}), ("What will put you forward:\n• Fluent Portuguese", {"Portuguese": 1}),
                 ("PREFERRED/DESIRED QUALIFICATIONS:\nBilingual, Spanish/English", {"Spanish": 1}), ("Language proficiency is a plus, particularly Chinese (Mandarin), Korean, or German.", {"Chinese": 1, "Korean": 1, "German": 1}),
                 ("Dutch or a Nordic language is a strong plus.", {"Dutch": 1}), ("Knowledge of a language other than French is required", {}), ("must be submitted in English for our non-French speaking teams", {}), ("the French agency for development", {}),
                 ("EMEA South: Italian, Iberian and Israeli markets", {}), ("learn the German legal market fast", {}), ("communicating across our UK, German and Swiss programmes", {}), ("Details in English and Spanish.", {}), ("28 days off plus Dutch public holidays", {}),
                 ("Our company is hiring a bilingual (English/Spanish) teacher and we are happy to welcome a bilingual (English/Spanish) pathologist", {"Spanish": 2}), ("Professional fluency in Korean and English will be prioritised", {"Korean": 1}),
                 ("Domluvíte se česky alespoň na úrovni B2", {"Czech": 2}), ("GMP experience is preferred\nFluent in both Dutch and English", {"Dutch": 2}), ("Strong candidates may also have\nfluency in Italian", {"Italian": 1}), ("Requirements:\nFluent in Polish\nExperience with Excel a plus\nNative German", {"Polish": 2, "German": 2})):
        g = tongues("Analyst", x); assert g == w, (x, g, w)
    for x, w in (("English is our main language. Dutch is not required.", {}), ("Opportunity to work with the Spanish speaking population, but not required.", {}), ("Spanish is not required but a plus.", {"Spanish": 1}), ("Bilingual Spanish preferred, not required", {"Spanish": 1}),
                 ("Support customers by phone and email in English and Spanish, explaining what happens next", {"Spanish": 2}), ("Provide local client support in both Chinese and English", {"Chinese": 2}), ("Bilingual proficiency in another language such as Arabic, Dari, Farsi,\nPashto, Russian, Somali, or\nUkrainian is preferred.", dict.fromkeys(("Arabic", "Persian", "Pashto", "Russian", "Somali", "Ukrainian"), 1)),
                 ("It would be fantastic if you:\nAre proficient in additional languages such as French or German.", {"French": 1, "German": 1}), ("Bonus qualifications include a network at a Web3 company, proficiency with analytics and performance advertising tools, or additional language skills such as Spanish or Japanese.", {"Spanish": 1, "Japanese": 1}),
                 ("Desirable Skills and Experience\nFluent in Mandarin and English", {"Chinese": 1}), ("Fluent in English and Marathi (essential).\nFluency in one or more of Hindi, Telugu, Tamil or Malayalam is highly preferred.", {"Marathi": 2, "Hindi": 1, "Telugu": 1, "Tamil": 1, "Malayalam": 1}),
                 ("Fluent English plus a Nordic language, German, or a southern European language such as French", {"German": 3, "French": 3}), ("fluency in English; German and additional languages are an advantage", {"German": 1}), ("must be able to attain Greek Security Clearance", {}), ("Polish teeth.", {}), ("Harborside offers three language pathways in French, Spanish, and Mandarin", {})):
        g = tongues("Analyst", x); assert g == w, (x, g, w)
    for x, w in (("Languages: Proficiency in Oromiffa, Harari, and Amharic.", {"Oromo": 2, "Amharic": 2}), ("Native-level Japanese proficiency, spoken and written: able to interpret labor laws", {"Japanese": 2}), ("Fluent in Farsi, Karen, Pashto or Russian is preferred", {"Persian": 1, "Pashto": 1, "Russian": 1})):
        g = tongues("Analyst", x); assert g == w, (x, g, w)
    import time
    for t, x, w in (("İTALİAN SPEAKER", "", {"Italian": 2}), ("French or German Support Agent", "Fluent in French or German.", {"French": 3, "German": 3}), ("Support Agent, German or Dutch", "", {"German": 3, "Dutch": 3}), ("Agent", "You do not need to speak German.", {}), ("Agent", "No German required.", {}),
                    ("Agent", "You don't need to speak German, but it is a plus.", {"German": 1}), ("Agent", "No prior experience needed. German required.", {"German": 2}), ("Agent", "Please do not apply if you do not speak German fluently", {"German": 2})):
        g = tongues(t, x); assert g == w, (t, x, g, w)
    assert english(["English"], "Must speak Spanish and English.") and not english(["English"], "Must speak Spanish. English is a plus.") and english(["English"], "Fluent in English, Spanish is a plus") and not english([], "")
    # a text made to be slow (a second developer's, 24 Dec 2026): dashes, brackets and commas between two languages took minutes
    for c in ("-", ", ", "(", " and ", "/ ", "– "):
        t0 = time.time(); tongues("Agent", ("German " + c * 40 + " required, French preferred.\n").ljust(60000, "a")); assert time.time() - t0 < 1.5, (c, time.time() - t0)
    print("ok")
