"""The people in our resume examples (23 Dec 2026).

Why: the owner, 22 Dec: "you made a template, the site looked like a template". Every example page showed "Alex Example, City, Country",
"Example Company" and a bare grey sheet, two jobs and about 160 words, while the examples Google ranks first for "registered nurse resume
example" show a whole person on a designed page: a name and a town, three jobs, licences, 300 to 450 words. Plan item 24
(STRATEGY_2026-12-22_RU.md).

What this module does:
- person(slug, level): a deterministic invented person for an example (the same every build): a name from NAMES, a US city from
  CITIES with its university and community college, an email at example.com and a phone number in the 555-01xx range, which US numbering
  keeps for fiction. The entry-level and senior examples of the same work get other people.
- orgs(slug, family): invented employers for the work, an invented place name before a kind of employer that fits the field
  ("Larkfield Regional Medical Center"). The page says under every example that the person, the employers and the numbers are invented.
- RICH (resume_examples_rich.json): the examples written out in full, kind of work by kind of work, in batches of about 50 a day (the
  rule for template changes: in batches, paused during a Google core update). A kind of work without an entry keeps its old example
  until its entry is written. Lines may say "@0" to "@3" for the lines of resume_examples.ROLE, so a line lives in one place.
- dress(d, ...): an example of resume_examples (any level) with the person, the town and the employers in place of "Example".
- full(slug, ...): the whole example of a kind of work in RICH, in the builder's own fields, so "Open this example in the builder"
  opens the same page in the same template and colour.
- TPL: the builder template and the heading colour each field's example is drawn in.

Nothing here is counted: the notes beside the example ("BLS: asked for in 62% of today's postings") are counted by build.py from the
postings of the day.
"""
import hashlib, json, re
from pathlib import Path
SLOT = re.compile(r"\{(\w+):([^}]*)\}")         # a typed place for a tool, as in resume_examples.SLOT

NAMES = ["Maria Lopez", "James Carter", "Aisha Bello", "Daniel Kim", "Sofia Rossi", "Marcus Johnson", "Priya Raman", "Ethan Walsh",
         "Grace Okafor", "Luis Hernandez", "Hannah Schultz", "Kevin Nguyen", "Fatima Haddad", "Ryan O’Brien", "Mei Chen", "Andre Williams",
         "Olivia Bennett", "Samuel Mensah", "Isabel Ortiz", "Noah Fischer", "Leila Karimi", "Tyler Brooks", "Ana Pereira", "Jamal Robinson",
         "Emily Novak", "Victor Alvarez", "Chloe Martin", "Omar Siddiqui", "Rachel Goldberg", "Diego Morales", "Naomi Tanaka", "Brian Kowalski",
         "Camila Reyes", "Joseph Adeyemi", "Laura Svensson", "Hassan Ali", "Megan Sullivan", "Arjun Mehta", "Rosa Delgado", "Patrick Doyle",
         "Yasmin Farah", "Caleb Turner", "Elena Petrova", "Darius Coleman", "Julia Weber", "Kwame Asante", "Natalie Brooks", "Mateo Silva",
         "Zoe Campbell", "Ibrahim Yusuf", "Lauren Price", "Hiro Watanabe", "Gabriela Costa", "Devon Harris", "Amira Saleh", "Connor Murphy",
         "Lucia Fernandez", "Tariq Ahmed", "Brooke Ellis", "Minh Tran"]

# city, state, area code, a university there, a community college there (real schools: an invented person's degree from a real school is
# what every example resume does; the employers are the invented part)
CITIES = [("Columbus", "OH", "614", "Ohio State University", "Columbus State Community College"),
          ("Charlotte", "NC", "704", "UNC Charlotte", "Central Piedmont Community College"),
          ("Phoenix", "AZ", "602", "Arizona State University", "GateWay Community College"),
          ("Denver", "CO", "303", "University of Colorado Denver", "Community College of Denver"),
          ("Austin", "TX", "512", "Texas State University", "Austin Community College"),
          ("San Antonio", "TX", "210", "UT San Antonio", "San Antonio College"),
          ("Atlanta", "GA", "404", "Georgia State University", "Atlanta Technical College"),
          ("Tampa", "FL", "813", "University of South Florida", "Hillsborough Community College"),
          ("Nashville", "TN", "615", "Belmont University", "Nashville State Community College"),
          ("Minneapolis", "MN", "612", "University of Minnesota", "Minneapolis College"),
          ("Seattle", "WA", "206", "University of Washington", "Seattle Central College"),
          ("Portland", "OR", "503", "Portland State University", "Portland Community College"),
          ("Sacramento", "CA", "916", "Sacramento State University", "Sacramento City College"),
          ("Indianapolis", "IN", "317", "Indiana University Indianapolis", "Ivy Tech Community College"),
          ("Milwaukee", "WI", "414", "University of Wisconsin–Milwaukee", "Milwaukee Area Technical College"),
          ("Kansas City", "MO", "816", "University of Missouri–Kansas City", "Metropolitan Community College"),
          ("Pittsburgh", "PA", "412", "University of Pittsburgh", "Community College of Allegheny County"),
          ("Raleigh", "NC", "919", "NC State University", "Wake Technical Community College"),
          ("Salt Lake City", "UT", "801", "University of Utah", "Salt Lake Community College"),
          ("Richmond", "VA", "804", "Virginia Commonwealth University", "Reynolds Community College"),
          ("Chicago", "IL", "312", "University of Illinois Chicago", "Harold Washington College"),
          ("Houston", "TX", "713", "University of Houston", "Houston Community College"),
          ("Dallas", "TX", "214", "University of North Texas at Dallas", "Dallas College"),
          ("Baltimore", "MD", "410", "Towson University", "Community College of Baltimore County"),
          ("Omaha", "NE", "402", "University of Nebraska Omaha", "Metropolitan Community College"),
          ("Boise", "ID", "208", "Boise State University", "College of Western Idaho")]
STATE = {"OH": "Ohio", "NC": "North Carolina", "AZ": "Arizona", "CO": "Colorado", "TX": "Texas", "GA": "Georgia", "FL": "Florida", "TN": "Tennessee",
         "MN": "Minnesota", "WA": "Washington", "OR": "Oregon", "CA": "California", "IN": "Indiana", "WI": "Wisconsin", "MO": "Missouri",
         "PA": "Pennsylvania", "UT": "Utah", "VA": "Virginia", "IL": "Illinois", "MD": "Maryland", "NE": "Nebraska", "ID": "Idaho"}

# invented place names for invented employers; a word of its own, not the city's name, so no real employer of that city is named
PLACES = ["Larkfield", "Cedar Hollow", "Ashby Ridge", "Kestrel Bay", "Wrenfield", "Alder Point", "Stonemill", "Juniper Falls", "Fenwick Park",
          "Brightwater", "Holloway", "Marlow Creek", "Silverbrook", "Thornbury", "Westmere", "Oakhaven", "Copper Ridge", "Birchwood", "Redfern",
          "Summit Lake", "Granite Bay", "Elm Crossing", "Northgate", "Harrow Field"]
# the kinds of employer of each field (resume_examples.FIELD keys)
KINDS = {"science-healthcare": ["Regional Medical Center", "Community Hospital", "Health System", "Family Clinic", "Rehabilitation Center", "Medical Group"],
         "software-development": ["Software", "Labs", "Systems", "Technologies", "Digital", "Cloud"],
         "ai-machine-learning": ["AI", "Labs", "Analytics", "Technologies", "Data", "Systems"],
         "data-analytics": ["Analytics", "Retail Group", "Insurance", "Health Partners", "Commerce", "Financial"],
         "cloud-devops-it": ["Systems", "Cloud", "Technologies", "Networks", "IT Services", "Software"],
         "security": ["Security", "Systems", "Financial", "Networks", "Technologies", "Health Partners"],
         "crypto-web3": ["Labs", "Protocol", "Digital", "Exchange", "Technologies", "Systems"],
         "hardware-engineering": ["Engineering", "Manufacturing", "Industries", "Automation", "Devices", "Systems"],
         "skilled-trades": ["Building Services", "Mechanical", "Electric", "Facilities Group", "Construction", "Industrial Services"],
         "logistics-transport": ["Freight Lines", "Logistics", "Distribution", "Transport", "Supply Co.", "Delivery Services"],
         "retail-hospitality": ["Market", "Outfitters", "Grill", "Hotel & Suites", "Home Center", "Supply Co."],
         "customer-service": ["Insurance", "Telecom", "Home Services", "Bank", "Energy", "Retail Group"],
         "sales": ["Industrial Supply", "Software", "Business Solutions", "Medical Devices", "Distribution", "Media"],
         "marketing-communications": ["Media", "Brands", "Creative", "Retail Group", "Health Partners", "Software"],
         "design-creative": ["Studio", "Creative", "Media", "Design Co.", "Digital", "Brands"],
         "writing-translation": ["Media", "Publishing", "Press", "Content Studio", "Software", "Health Partners"],
         "product-project": ["Software", "Technologies", "Construction", "Health Partners", "Industries", "Financial"],
         "operations-administration": ["Holdings", "Group", "Services", "Partners", "Industries", "Distribution"],
         "accounting-finance": ["Financial", "Partners", "Industries", "Holdings", "Health Partners", "Manufacturing"],
         "legal-compliance": ["Law Group", "Financial", "Partners", "Insurance", "Health System", "Bank"],
         "hr-recruiting": ["Staffing", "Health System", "Industries", "Group", "Software", "Distribution"],
         "education-training": ["School District", "Academy", "Learning Center", "Charter School", "Community College", "Elementary School"],
         "internships-entry-level": ["Software", "Group", "Partners", "Industries", "Technologies", "Services"]}

# the builder template and the heading colour of each field's examples: healthcare plain and calm, tech modern, trades simple and
# strong, sales and marketing with colour, finance and law classic (plan item 24); every one is a template the builder has
# (colours: the builder's own list, resume.js COLS, so "Open this example in the builder" keeps the colour)
TPL = {"science-healthcare": ("clean", "#0f6b6b"), "software-development": ("modern", "#2b5d8a"), "ai-machine-learning": ("modern", "#4b2a5e"),
       "data-analytics": ("modern", "#2b5d8a"), "cloud-devops-it": ("modern", "#1f3a68"), "security": ("modern", "#3b4a5a"), "crypto-web3": ("modern", "#4b2a5e"),
       "hardware-engineering": ("simple", "#3b4a5a"), "skilled-trades": ("bold", "#7a1f2b"), "logistics-transport": ("bold", "#1f3a68"),
       "retail-hospitality": ("fresh", "#7a1f2b"), "customer-service": ("fresh", "#0f6b6b"), "sales": ("accent", "#1f3a68"), "marketing-communications": ("accent", "#4b2a5e"),
       "design-creative": ("creative", "#4b2a5e"), "writing-translation": ("elegant", "#111111"), "product-project": ("professional", "#1f3a68"),
       "operations-administration": ("professional", "#3b4a5a"), "accounting-finance": ("professional", "#1d5c3a"), "legal-compliance": ("traditional", "#111111"),
       "hr-recruiting": ("accent", "#0f6b6b"), "education-training": ("elegant", "#7a1f2b"), "internships-entry-level": ("student", "#2b5d8a")}
COLS = {"#111111", "#1f3a68", "#2b5d8a", "#0f6b6b", "#1d5c3a", "#7a1f2b", "#4b2a5e", "#3b4a5a"}
SENIOR_TPL = "executive"

RICH_FILE = Path(__file__).with_name("resume_examples_rich.json")
RICH = json.loads(RICH_FILE.read_text(encoding="utf-8")) if RICH_FILE.exists() else {}


def _h(key):
    return int(hashlib.md5(key.encode()).hexdigest(), 16)


def person(slug, level="mid"):
    """The invented person of an example: name, town, email, phone, link, and the schools of that town."""
    k = _h(f"{slug}:{level}")
    name = NAMES[k % len(NAMES)]
    if level != "mid":       # never the same person at two levels of one kind of work
        main = NAMES[_h(f"{slug}:mid") % len(NAMES)]
        if name == main: name = NAMES[(k + 7) % len(NAMES)]
    city, st, area, uni, cc = CITIES[(k // 97) % len(CITIES)]
    handle = re.sub(r"[^a-z]+", ".", name.lower().replace("’", "")).strip(".")
    return {"name": name, "email": f"{handle}@example.com", "phone": f"({area}) 555-01{(k // 13) % 90 + 10:02d}", "place": f"{city}, {st}",
            "links": f"linkedin.com/in/{handle.replace('.', '-')}-example", "city": city, "state": st, "state_name": STATE[st], "uni": uni, "cc": cc}


def orgs(slug, family, n=4):
    """n invented employers for the work, each a different place name and, where the field has enough, a different kind."""
    k = _h(slug + ":orgs")
    kinds = KINDS.get(family) or KINDS["operations-administration"]
    out, used = [], set()
    for i in range(n):
        p = PLACES[(k + i * 5) % len(PLACES)]
        while p in used: p = PLACES[(PLACES.index(p) + 1) % len(PLACES)]
        used.add(p)
        out.append(f"{p} {kinds[(k // 7 + i) % len(kinds)]}")
    return out


def place_of(org):
    """The invented place name an employer of orgs() begins with: "Alder Point" of "Alder Point Regional Medical Center"."""
    return next((p for p in PLACES if org.startswith(p + " ")), org.split(" ")[0])


def _swap(s, who, org_l, family):
    """One field of an old example with its placeholders replaced: "Example University" -> the town's university, "Example Company" ->
    an invented employer, "Example Regional Medical Center" -> "Larkfield Regional Medical Center"."""
    if not isinstance(s, str) or "Example" not in s: return s
    s = (s.replace("Another Example Ltd", org_l[1]).replace("Example Company", org_l[0]).replace("Example University", who["uni"])
         .replace("Example Community College", who["cc"]))
    p1, p2 = place_of(org_l[2]), place_of(org_l[3])
    s = re.sub(r"\bAnother Example\b", p2, s)
    return re.sub(r"\bExample\b", p1, s)


def dress(d, slug, family, level="mid"):
    """An example of resume_examples.example() or one of its levels, with a person and invented employers in place of every "Example"."""
    who, org_l = person(slug, level), orgs(slug + ("" if level == "mid" else ":" + level), family)
    o = json.loads(json.dumps(d))
    o.update(name=who["name"], email=who["email"], phone=who["phone"], place=who["place"])
    for k in ("exp", "edu", "proj", "cert"):
        o[k] = [{f: _swap(v, who, org_l, family) for f, v in x.items()} for x in o.get(k) or []]
    o["summary"] = _swap(o.get("summary", ""), who, org_l, family)
    tpl, col = TPL.get(family, ("clean", "#2d3a4a"))
    o["tpl"], o["col"] = (SENIOR_TPL if level == "senior" else "student" if level == "entry" and family != "science-healthcare" else tpl), col
    return o


def has(slug):
    return slug in RICH


def full(slug, family, role_lines, skills=None, slot=None):
    """The whole example of a kind of work in RICH: a person, a summary, three jobs, school, licences, in the builder's fields."""
    r = RICH[slug]
    who, org_l = person(slug), orgs(slug, family)
    def line(x):
        m = re.fullmatch(r"@(\d)", x)
        # a typed place ({lang:JavaScript}, resume_examples.SLOT): the build's choice from today's postings, else the word after the colon
        return role_lines[int(m.group(1))] if m else SLOT.sub(slot or (lambda m_: m_.group(2)), x)
    def org(x, i):
        return org_l[i] if not x or x == "auto" else x.replace("{place}", place_of(org_l[i])).replace("{city}", who["city"])
    def fill(s):
        return (s or "").replace("{state}", who["state_name"]).replace("{city}", who["city"]).replace("{uni}", who["uni"]).replace("{cc}", who["cc"])
    tpl, col = TPL.get(family, ("clean", "#2d3a4a"))
    d = {"name": who["name"] + (r.get("suffix") and ", " + r["suffix"] or ""), "title": r["title"], "email": who["email"], "phone": who["phone"],
         "place": who["place"], "links": who["links"] if r.get("link", True) else "", "summary": fill(r["summary"]),
         "skills": r.get("skills") or skills or "",
         "exp": [{"role": j["role"], "org": org(j.get("org"), i), "dates": j["dates"], "text": "\n".join(line(x) for x in j["lines"])} for i, j in enumerate(r["exp"])],
         "edu": [{"what": x["what"], "org": {"uni": who["uni"], "cc": who["cc"]}.get(x.get("school", "uni"), fill(x.get("school", ""))), "dates": x["dates"]} for x in r["edu"]],
         "cert": [{"name": fill(x["name"]), "org": fill(x.get("org", "")), "date": x.get("date", "")} for x in r.get("cert", [])],
         "proj": [], "lang": [{"name": x[0], "level": x[1]} for x in r.get("lang", [])], "interests": "", "tpl": r.get("tpl", tpl), "col": r.get("col", col)}
    return d


def words(d):
    """The words a reader reads on the example (the same parts as the page)."""
    parts = [d["name"], d["title"], d["summary"], d["skills"]] + [f'{x["role"]} {x["org"]} {x["text"]}' for x in d["exp"]] \
            + [f'{x["what"]} {x["org"]}' for x in d["edu"]] + [f'{x["name"]} {x["org"]}' for x in d.get("cert") or []]
    return len(" ".join(parts).split())


def test(role=None, line_problem=None):
    """Every entry in RICH is whole and reads like a resume: three jobs, each line a result under the rules of resume_examples, 300 to 450
    words, no "Example" left, the dates in order."""
    assert len(NAMES) == len(set(NAMES)) and len(PLACES) == len(set(PLACES))
    js = (Path(__file__).with_name("assets") / "resume.js").read_text(encoding="utf-8")
    assert all(c in js for c in COLS) and all(f"{t}: [" in js for t, _ in TPL.values()) and f"{SENIOR_TPL}: [" in js, "a template or colour the builder lacks"
    assert all(c in COLS for _, c in TPL.values())
    for slug in ("registered-nurse", "software-engineer", "cashier"):
        a, b, c = person(slug), person(slug, "entry"), person(slug, "senior")
        assert a["name"] != b["name"] and a["name"] != c["name"] and re.fullmatch(r"\(\d{3}\) 555-01\d\d", a["phone"]), (a, b, c)
        assert len(set(orgs(slug, "science-healthcare"))) == 4
    old = {"name": "Alex Example", "title": "Registered Nurse", "email": "alex@example.com", "phone": "", "place": "City, Country", "summary": "x",
           "exp": [{"role": "RN", "org": "Example Regional Medical Center", "dates": "2022 – now", "text": "a"}, {"role": "RN", "org": "Another Example Ltd", "dates": "", "text": ""}],
           "edu": [{"what": "BSN", "org": "Example University", "dates": "2016"}]}
    dd = dress(old, "registered-nurse", "science-healthcare")
    assert "Example" not in json.dumps(dd) and dd["place"] != "City, Country", dd
    for slug, r in RICH.items():
        assert {"title", "summary", "exp", "edu"} <= r.keys() and len(r["exp"]) == 3, slug
        assert all(len(j["lines"]) >= 2 for j in r["exp"]) and sum(len(j["lines"]) for j in r["exp"]) >= 8, slug
        lines = [x for j in r["exp"] for x in j["lines"] if not re.fullmatch(r"@\d", x)]
        for x in lines:
            assert "Example" not in x and re.search(r"\d", x), (slug, x)
            if line_problem: assert not (why := line_problem(x)), (slug, why, x)
        ys = [int(re.search(r"\b((?:19|20)\d\d)\b", j["dates"]).group(1)) for j in r["exp"]]          # the year each job began
        assert ys == sorted(ys, reverse=True), (slug, "jobs newest first", ys)
        if role is not None and slug in role:
            d = full(slug, "science-healthcare", role[slug][2], role[slug][1])
            n = words(d)
            assert 280 <= n <= 470, (slug, n, "words, 300 to 450")
            assert "Example" not in json.dumps(d), slug
    print(f"resume_people.py: {len(NAMES)} names, {len(CITIES)} towns, {len(RICH)} examples written out in full, all checks passed")


if __name__ == "__main__":
    import resume_examples as R
    test(R.ROLE, R.line_problem)
