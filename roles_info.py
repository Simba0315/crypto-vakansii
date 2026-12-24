"""Job categories and the roles inside them, in words a person outside tech understands.

The owner's request (2026-11-13): "I cannot see where to pick a category. Our goal is traffic: every category needs its own page
with text, or we have nothing to rank for." So the site has a two-level directory, like the big job sites:

    category (FAMILIES, page /categories/<slug>/)  ->  roles (ROLES in build.py + MORE_ROLES here, page /roles/<slug>/)

A role is a set of job titles: the pattern is matched against the title of a posting. Roles may overlap (a "Staff Backend Engineer"
is both a backend engineer and a staff engineer); categories are only a way to browse, so a role may sit in two of them.
Every role has one plain line (what a person in this job does) and a plural for sentences ("jobs for accountants").
A role gets a page when at least 20 open jobs match it; add a role here and the build does the rest.
A role named after a field ("Customer support") also needs the word for the person who does it: PERSON, near the end of this file.
"""
import re

# (name, slug, pattern matched against the job title, plural for sentences, what a person in this job does[, "nt"])
# "nt": a field of work whose word also appears in engineering and sales titles ("Software Engineer, Tax Platform",
# "Account Executive, Insurance"); such titles are left out, so the page lists the people who do the work itself.
NOT_TECH_CORE = (r"engineer|developer|architect|product manager|product design|product marketing|account executive|account manager|data scientist|research scientist|"
                 r"customer success|recruiter|machine learning|\bswe\b|member of technical staff")
NOT_TECH = NOT_TECH_CORE + r"|\bsales\b|solutions"
# "Financial Solutions Advisor" and "Sales Store Checker" contain words normally kept off these pages.
NOT_ADVISOR = r"^(?!.*(?:" + NOT_TECH_CORE + r"|\bsales\b|solutions(?! advis[eo]rs?\b)))"
NOT_CASHIER = r"^(?!.*(?:" + NOT_TECH_CORE + r"|\bsales\b(?! store checker)|solutions))"
# Titles a role's generic word takes from another trade (audit of the live site, 26 Nov 2026), kept out at the start of the pattern so the
# role page and the "For you" picker (assets/site.js reads these patterns) agree. Board certified behaviour analysts (ABA therapy) are
# not analysts; "User Behavior Analyst" and "Behavioral Data Analyst" are.
NOT_ABA = (r"^(?!.*\b(?:bcba|bcaba)\b)(?!(?!.*\b(?:user|customer|consumer|shopper|buyer|market(?:ing)?|fraud|threat|insider|network|cyber|security|player|trading|"
           r"credit|data|digital|online|web|product|financial)\s+behaviou?r).*\bbehaviou?r(?:al)?\s+analy)")
# recruiters, sellers and lawyers of a clinical trade ("Nurse Recruiter", "Medical Device Sales") are not its clinicians
NOT_CLINICIAN = (r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|"
                 r"sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)")
# the teachers of a trade ("Phlebotomy Instructor", "Adjunct Faculty - Respiratory Therapy") are not its workers (2 Dec 2026)
NOT_TEACHING = r"(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)"
# a camp, admissions, college, career, money or security counselor gives no therapy (unless the title says so)
NOT_THERAPY_COUNSELOR = (r"(?!(?=.*\bcounsel+or)(?!.*\b(?:mental|behaviou?ral|substance|addiction|crisis|clinical|licensed|therap\w*|psych\w*|lpc|lmhc|lcsw|trauma|grief)\b)"
                         r"(?=.*\b(?:camp|admissions?|enrol+ment|college|academic|career|financial|debt|credit|mortgage|loan|retirement|security|child ?watch|before|"
                         r"after[- ]?school|summer|sales|leasing|beauty|travel|benefits)\b))")
# a role about equipment ("builds, installs, repairs and maintains equipment by hand") is not a behaviour, pharmacy or clinic technician
NOT_ABA_TECH = (NOT_ABA + r"(?!.*\b(?:behaviou?r(?:al)?|rbt|pharmacy|veterinary|vet|medical|patient care|surgical|surgery|scrub|sterile processing|dialysis|ekg|ecg|eeg|"
                r"telemetry|psychiatric|mental health|ophthalmic|optometric|emergency room|er|ed|anesthesia|radiology|radiologic|x-?ray|mri|cardiovascular|cardiac|"
                r"orthopa?edic|histology|phlebotomy|animal care|medication|rehab\w*|physical therapy|occupational therapy|respiratory|ultrasound|sonography|endoscopy|"
                r"nail|dental|lab(?:oratory)?|research|clinical|nursing|monitor|optical|eye|sleep|polysomnograph\w*|neurodiagnostic)\s+tech)(?!.*\b(?:rbt|bcba)\b)")
# The sports a coach is named by ("Head Volleyball Coach", "Coach - Track & Field"): a coach with none of them is a life, career,
# health, job or instructional coach. The second list is for titles where the sport comes after the word coach.
COACH_SPORTS = (r"basketball|football|soccer|baseball|softball|volleyball|tennis|golf|track(?: and field| & field)?|cross[- ]country|wrestling|lacrosse|"
                r"(?:ice |field )?hockey|gymnastics?|cheer(?:leading)?|swim(?:ming)?|diving|water polo|rowing|ski(?:ing)?|snowboard(?:ing)?|(?:figure )?skating|climbing|"
                r"pickleball|padel|squash|badminton|fencing|archery|bowling|martial arts|karate|judo|jiu[- ]?jitsu|taekwondo|boxing|ninja|rugby|cycling|triathlon|"
                r"running|e-?sports|equestrian|sailing|dance|athletics?|sports?|strength (?:and|&) conditioning|varsity|jv|junior varsity|head|assistant|pitching|"
                r"hitting|throws|throwing|jumps|sprints?|goalkeeper|goalie|quarterbacks?|linebackers?|offensive line|defensive line")
COACH_SPORTS_ONLY = (r"basketball|football|soccer|baseball|softball|volleyball|tennis|golf|track (?:and|&) field|cross[- ]country|wrestling|lacrosse|hockey|gymnastics|"
                     r"cheer(?:leading)?|swim(?:ming)?|diving|water polo|rowing|pickleball|fencing|rugby|esports|athletics|sports")
# 21 Dec 2026: the live role pages were read title by title. A language's name alone is not a programmer: nurses of J.W. Ruby Memorial Hospital
# and "Ales on Rails" stood on Ruby on Rails, baristas of Bongo Java on Java, salespeople in Goiânia/GO on Go, "Order to Cash" clerks on Trader (OTC).
# Such a word counts next to one of these. The browser reads the same patterns (site.js), so only what JavaScript understands too.
CODER = r"\b(?:engineer\w*|developers?|d[ée]veloppeu\w*|desarrollador\w*|desenvolvedor\w*|entwickler\w*|programm(?:er|ers|ing|ierer\w*)|software|full[- ]?stack|back[- ]?end|front[- ]?end|sre|devops|architects?)\b"
# "Part-Time Assistant Manager" and "Shop Assistant Store Manager" describe managers, even when the first words match a sales assistant.
MANAGER_TITLE = (r"(?:(?:retail store|store|restaurant|general|retail|shop|branch|kitchen|club|operations|sales|front office|fitness|kids club|property|community|"
                 r"site|service|department|boutique|facilities|office) )?(?:managers?|mgrs?)")
MORE_ROLES = [
    # software
    ("Web developer", "web-developer", r"web (developer|engineer|designer|design|master|producer)|wordpress|webflow|shopify (developer|engineer|expert)|html|javascript (developer|engineer)|php (developer|engineer)|website",
     "web developers", "builds and maintains websites: the pages people see and the code behind them"),
    ("Product engineer", "product-engineer", r"product engineer", "product engineers", "is a software engineer who works close to users and owns a feature from the idea to the release"),
    ("AI engineer", "ai-engineer", r"\bai (engineer|developer|software)|\bllm\b|generative ai|gen ?ai\b|prompt engineer|agent(ic)? (engineer|developer|systems)|ai agents?\b|applied ai (engineer|research)",
     "AI engineers", "builds products on top of language models: chat assistants, agents, search over documents"),
    ("Forward deployed engineer", "forward-deployed-engineer", r"forward[- ]deployed|deployed engineer|deployment strategist|\bfde\b",
     "forward deployed engineers", "is an engineer who works inside a customer’s team and adapts the product to their problem on the spot"),
    ("Applied AI and AI adoption", "applied-ai", r"applied ai|ai (outcomes|transformation|deployment|strategist|solutions|consultant|architect|success|enablement|adoption|native|program|operations|lead|specialist)|\bgtm engineer|ai (product|go-to-market)",
     "applied AI specialists", "helps companies put AI to work: finds where it pays off, sets it up, teaches people to use it"),
    ("Computer vision engineer", "computer-vision", r"computer vision|perception|\bcv (engineer|scientist)|image processing|vision (engineer|scientist|systems)|\bslam\b",
     "computer vision engineers", "teaches machines to understand photos and video, for cars, robots, cameras and medical scans"),
    ("ML infrastructure and MLOps", "mlops", r"mlops|ml (infrastructure|platform|ops|systems)|machine learning (infrastructure|platform|systems)|ai (infrastructure|platform|compute)|model (serving|deployment|performance)|inference|training (infrastructure|platform)|\bgpu\b",
     "ML infrastructure engineers", "builds the computers and pipelines AI models are trained and run on"),
    ("Systems software engineer", "systems-software", r"distributed systems|storage (engineer|systems|software)|database (internals|kernel|engine)|systems software|\bkernel\b|operating systems?|compiler|runtime|low[- ]latency|performance engineer|\bhpc\b|systems programmer|virtuali[sz]ation",
     "systems software engineers", "writes the deep layers other software stands on: databases, operating systems, compilers, networks"),
    ("Graphics and rendering engineer", "graphics-engineer", r"graphics|rendering|shader|\b3d\b|simulation (engineer|software)|physics (engineer|programmer)|\bvfx\b|\bxr\b|\bar/vr\b|virtual reality",
     "graphics engineers", "makes computers draw: 3D scenes, effects, simulations, virtual reality"),
    ("Game developer", "game-developer", r"game(play)? (developer|engineer|programmer|designer|producer|artist|director)|unity (developer|engineer)|unreal|level designer|technical artist|game (design|economy)|concept artist|3d artist|character artist|environment artist",
     "game developers", "designs, draws and programs video games"),
    ("Architect (software and systems)", "software-architect", r"^(?!.*\b(?:licensed|registered|landscape|interior|naval|project|aia)\s+architect)(?!.*\b(?:revit|autocad|ncarb|architectural)\b).*\barchitect\b", "software and systems architects", "decides how a large system is put together, so that many teams can build parts that fit"),
    ("Solutions architect", "solutions-architect", r"solutions? architect|solution architecture", "solutions architects", "designs how a customer’s systems and the product fit together before a deal and after it"),
    ("Sales engineer", "sales-engineer", r"sales engineer|pre-?sales|solutions? engineer|solutions? consultant|technical sales|demo engineer",
     "sales engineers", "is the technical person in a sales team: runs the demo, answers the hard questions, proves the product works for this customer"),
    ("Staff and principal engineer", "staff-engineer", r"\b(staff|principal|distinguished)\b.*\b(engineer|developer|scientist|architect)|\b(engineer|developer|scientist|architect)\b.*\b(staff|principal)\b",
     "staff and principal engineers", "is one of the most senior engineers without managing people: sets technical direction and solves the hardest problems"),
    ("Tech lead and team lead", "tech-lead", r"\b(?:tech(?:nical)? lead|lead (?:software )?(?:engineer|developer)|engineering lead)\b|\b(?:engineer\w*|developer|development|software|devops|sre|platform|web|mobile|backend|frontend|scrum|data|infrastructure|cloud|network|qa|dft)\b.*\bteam lead\b|\bteam lead\b.*\b(?:engineer\w*|developer|development|software|web|openstack|devops|platform|infrastructure|cloud)\b",
     "tech leads and team leads", "leads a small team of engineers while still writing code: plans the work, reviews it and unblocks people"),
    ("Founding team", "founding-team", r"founding", "founding hires", "joins a startup among its first employees and builds the product, or a whole function, from nothing"),
    ("Developer relations and experience", "developer-advocate", r"developer (advocate|relations|evangelist|experience|educator|community|productivity|tools|platform)|devrel|technical evangelist|\bdevx\b|developer tooling",
     "developer advocates", "makes life easier for other programmers: explains a technical product through talks, tutorials and sample code, or builds the tools they work with"),
    ("Systems engineer", "systems-engineer", r"systems? engineer", "systems engineers", "makes sure the parts of a complex product, hardware or software, work together as one"),
    ("Integration and automation engineer", "automation-engineer", r"integration engineer|automation engineer|build engineer|tooling engineer|release engineer|integrations? (developer|specialist|manager|lead)|test automation|\brpa\b",
     "integration and automation engineers", "connects systems to each other and automates work that people did by hand"),
    ("Cloud engineer", "cloud-engineer", r"cloud (engineer|architect|infrastructure|security|operations|platform|developer|consultant)|\baws\b(?! heat)|\bazure\b|\bgcp\b|kubernetes|platform engineer|"
     r"^(?=.*\b(?:software|engineer\w*|developers?|technical staff|sre|site reliability|devops|architects?|administrators?|it|i\.t|cloud|platform|operations|support|specialist|technician|security|network|systems?|iaas|compute|gpu)\b)"
     r"(?!.*\b(?:civil|(?:storm|waste)?water|transport\w*|highways?|rail\w*|bridges?|roads?|tunnels?|utilit\w+|venues?|facilit\w+|electricians?|electrical|mechanical|structural|geotechnical|invest\w*|financ\w+|"
     r"debt|funds?|equity|account\w+|supply chain|entity|construction|estimat\w+|superintendent|foreman|real estate|energy|power|gas|nuclear|telecom\w*|fib(?:er|re)|survey\w*|planning|inspect\w+|counsel|"
     r"capital|tax|valuation|airports?|public works|environmental|ev|charging|cooling|plumb\w+|welder|labou?rer|maintenance|building|landscape|procurement|buyer|sourcing|product (?:manag\w+|lead|owner|marketing|counsel)|sales|marketing|business|"
     r"content|learning|underwriting|proposal|advis\w+)\b).*\binfrastructure\b",
     "cloud engineers", "sets up and runs software on rented servers at Amazon, Google or Microsoft, and keeps the bill and the uptime in check"),
    ("Network engineer", "network-engineer", r"^(?!.*\b(?:caregiver|nurse|nursing|rn|lvn|lpn|cna|aide|patient|medication|memory care|care partner|med tech|resident\w*)\b).*(?:network (engineer|architect|administrator|operations|technician|specialist|security|development)|\bnoc\b(?! shift)|networking (engineer|software))",
     "network engineers", "builds and looks after the networks that connect offices, data centers and the internet"),
    ("Database administrator", "database-administrator", r"database (administrator|engineer|reliability|developer|architect|engineering)|\bdba\b|postgres(ql)? (engineer|dba)|sql (developer|dba)",
     "database administrators", "keeps a company’s databases fast, backed up and safe"),
    ("Data center operations", "data-center", r"data cent(er|re)|datacenter", "data center staff", "installs, repairs and runs the servers and equipment inside a data center"),
    ("Business systems", "business-systems", r"salesforce (developer|administrator|admin|engineer|architect|consultant)|\bsap\b|\berp\b|netsuite|workday (analyst|consultant|administrator|developer|engineer)|servicenow|business systems|(crm|hris) (administrator|analyst|manager|developer)|business applications|enterprise applications",
     "business systems specialists", "sets up and runs the software a company works in every day, such as Salesforce, SAP, NetSuite or Workday"),
    ("Technical support engineer", "support-engineer", r"support engineer|technical support|product support (engineer|specialist)|escalation engineer|customer (support|success) engineer|technical (services|success|specialist|consultant|customer)",
     "technical support engineers", "solves the technical problems customers cannot solve themselves, often by reading logs and reproducing the fault"),
    ("Security engineer", "security-engineer", r"security (engineer|architect|developer|researcher)|application security|appsec|product security|cloud security|\bdevsecops\b",
     "security engineers", "builds protection into software and infrastructure, and fixes the weak points before attackers find them"),
    ("Security analyst and incident response", "security-analyst", r"\bsoc\b (analyst|engineer|manager)|security (analyst|operations|incident)|incident respon|detection (and|&) response|threat (hunt|intel|detection|analyst|research)|\bdfir\b|cyber (defen[cs]e|threat|operations|analyst)",
     "security analysts", "watches for break-ins, investigates alerts and leads the response when something happens"),
    ("Penetration tester", "penetration-tester", r"penetration|pentest|red team|offensive security|bug bounty|vulnerability (research|management)|ethical hack|security research",
     "penetration testers", "attacks a company’s own systems, with permission, to find the holes first"),
    # data and AI
    ("Analytics engineer", "analytics-engineer", r"analytics engineer", "analytics engineers", "prepares clean, well-named tables of data so that analysts and dashboards can trust the numbers"),
    ("Research scientist", "research-scientist", r"research (scientist|engineer|fellow|lead|manager)|\bresearcher\b|applied scientist|member of research staff|research,",
     "research scientists", "runs experiments and publishes or ships new methods, most often in AI"),
    ("AI trainer and data annotation", "ai-trainer", r"ai (trainer|tutor)|data annotat|annotat(or|ion)|labell?(er|ing)|ai (content|data) (specialist|reviewer|writer)|"
     r"model evaluat|human data|"
     r"\bai training contributors?\b",
     "AI trainers and data annotators", "checks, labels and writes examples that AI models learn from; often contract work done from home"),
    ("Business analyst", "business-analyst", NOT_ABA + r".*(?:business (systems )?analyst|systems analyst|business intelligence|process analyst|operations analyst|insights (analyst|manager|lead)|\banalyst\b$)",
     "business analysts", "studies how a business works, in numbers and in processes, and says what to change"),
    ("Quantitative researcher", "quant", r"quant(itative)? (research|develop|trad|analyst|engineer|strateg)|\bquant\b",
     "quants", "uses maths and code to find and test trading strategies or to price risk"),
    ("Pricing and economics", "pricing", r"economist|econometric|pricing (analyst|manager|strategy|scientist|lead|specialist|director)|monetization|revenue management|yield",
     "pricing specialists and economists", "works out what to charge and how customers and markets react to it", "nt"),
    # security and risk
    ("Security compliance (GRC)", "security-compliance", r"\bgrc\b|security (compliance|governance|risk|assurance|audit)|\bit (audit|risk|compliance)|(soc ?2|iso ?27001|fedramp)|technology risk|third[- ]party risk",
     "security compliance specialists", "proves to customers and auditors that a company handles data safely, and gets it through checks such as SOC 2"),
    ("Fraud and risk analyst", "fraud-risk", r"fraud|(credit|market|operational|enterprise|financial|model|liquidity|counterparty|payments?) risk|risk (manager|analyst|officer|management|lead|director|associate|specialist|operations|strategy)|chargeback|disputes",
     "fraud and risk analysts", "spots fraud and measures financial risk, then sets the rules that stop losses", "nt"),
    ("Trust and safety", "trust-safety", r"trust (and|&) safety|content moderat|\bmoderator\b|policy enforcement|integrity (operations|analyst|specialist)|platform integrity|abuse (analyst|operations)|user safety",
     "trust and safety specialists", "keeps harmful content and bad actors off a platform: reviews reports, writes the rules, handles appeals", "nt"),
    ("Physical security", "physical-security", r"^(?!.*\b(?:information|cyber\w*|it|cloud|network|product|application|software|endpoint|identity|iam|isso|devsecops|data security|attack monitoring|threat hunt\w*|"
     r"(?:child|adult|elder|family) protective|personal protective|protective (?:relay\w*|coating\w*|order|communication|and marine))\b)"
     r"(?!(?!.*physical security).*\b(?:(?:security|software|systems|network|cloud) engineer\w*|engineering manager|developer)\b)"
     r".*(?:security (?:officer|guard|supervisor)|physical security|executive protection|protective|\bgsoc\b|corporate security|security specialist)",
     "security officers", "protects buildings, people and events: guards, control rooms, travel safety"),
    # product and projects
    ("Technical program manager", "technical-program-manager", r"technical program manager|\btpm\b|technical project manager|engineering program manager",
     "technical program managers", "runs engineering projects that cut across many teams: plans, dependencies, risks, dates"),
    ("Project manager", "project-manager", r"project manager|project management|\bpmo\b|project (coordinator|lead|director|engineer)", "project managers", "plans a project, keeps it inside its time and budget, and reports where it stands"),
    ("Product operations", "product-operations", r"product operations|product ops|product specialist|product support", "product operations managers", "keeps product teams running: launches, tooling, feedback from customers and support"),
    ("Scrum master and delivery manager", "scrum-master", r"scrum master|agile (coach|delivery|lead)|release manager|(engineering|technical|software|project|program|service) delivery (manager|lead)|delivery manager",
     "scrum masters and delivery managers", "keeps a team’s work moving: plans the sprints, removes blockers, makes sure releases go out"),
    ("Strategy and business operations", "business-operations", r"business operations|bizops|strategy (and|&) operations|strategic (planning|initiatives|operations|programs|projects)|corporate strategy|strategy (manager|lead|associate|analyst|director)|head of strategy",
     "strategy and business operations staff", "works on the questions that belong to no single team: where to grow, what to fix, how to measure it"),
    ("Chief of staff", "chief-of-staff", r"chief of staff", "chiefs of staff", "is the right hand of an executive: runs priorities, meetings and special projects"),
    ("Consulting", "consulting", r"^(?!.*\b(?:sales|wine|beauty|customer|service|parts|showroom|home comfort|financial|wealth|insurance|banking|bank|mortgage|loan|lending|investment|"
     r"leasing|admissions?|academic|enrol+ment|student|career|travel|fashion|style|retail|store|treatment|residential|youth|family|benefits|lactation|real estate|property|rental|"
     r"energy|mattress|furniture|bridal|cosmetics?|skin ?care|makeup|jewel\w*|fragrance|camping|merchant|member|client)\s+(?:\w+\s+)?(?:consultants?|advisors?|advisers?)\b)"
     r"(?!.*\b(?:advisory agent|consultant pharmacist)\b).*(?:consultant|consulting|advisory|advisor\b)", "consultants", "advises customers, as an outside expert, on how to solve a problem or use a product"),
    # design and creative
    ("UX and market researcher", "ux-researcher", r"(ux|user|design|product|customer|market|consumer) research|researcher,? (ux|design|product)|research operations",
     "UX and market researchers", "interviews and observes people to find out what they need and where a product confuses them"),
    ("Graphic and brand designer", "graphic-designer", r"graphic design|visual design|brand design|marketing design|creative design|illustrator|art director|creative director|communication design|presentation design|\bdesigner\b.*\b(brand|marketing|creative)\b|creative (lead|manager|strategist)",
     "graphic and brand designers", "makes the visual side of a company: logos, ads, illustrations, slides and web pages"),
    ("Content designer and UX writer", "content-designer", r"content design|ux writ|content strateg|conversation design",
     "content designers and UX writers", "writes the words inside a product, the buttons, hints and error messages, so people know what to do"),
    ("Video and motion", "video-motion", r"video (editor|producer|production|lead|creator|content|specialist|strategist|manager)|motion (design|graphics)|animator|videograph|multimedia|podcast|(creative|content|media|broadcast|studio) producer|cinematograph",
     "video and motion specialists", "films, edits and animates video for marketing, training and social media"),
    # marketing
    ("Product marketing manager", "product-marketing", r"product marketing", "product marketing managers", "explains what a product is for and why it is better: positioning, launches, sales materials"),
    ("Growth and performance marketing", "growth-marketing", r"growth (marketing|marketer)|performance market|paid (media|social|acquisition|marketing)|user acquisition|lifecycle market|crm market|email market|demand gen|marketing (ops|operations|automation|analyst|analytics|technolog)|acquisition market|digital market",
     "growth and performance marketers", "brings in customers through ads, email and experiments, and measures what each channel returns"),
    ("Content writer and editor", "content-writer", r"^(?!.*\bservice (?:clerk/)?writer)(?!.*\banalyst reporter).*(?:content (marketing|marketer|writer|manager|lead|creator|editor|specialist|producer)|copywrit|\beditor\b|editorial|\bwriter\b|journalist|reporter)",
     "content writers and editors", "writes and edits articles, guides, newsletters and web copy"),
    ("SEO and paid search", "seo", r"\bseo\b|search engine (optimi|market)|\bsem\b|paid search|\bppc\b|organic growth|\baeo\b", "SEO and paid search specialists", "gets a site found in Google, through better pages or through search ads"),
    ("Advertising and ad operations", "advertising", r"\bad (operations|ops|sales|tech|product|platform)|\bads\b|advertising|media (buyer|planner|planning|buying)|campaign (manager|specialist)|programmatic",
     "advertising specialists", "plans, buys and runs ad campaigns, or works on the systems that sell and show ads"),
    ("Social media manager", "social-media", r"social media|social (strategist|content|lead|manager)|influencer|creator (partnerships|marketing|relations|success)", "social media managers", "runs a company’s accounts on social networks and works with creators"),
    ("Community manager", "community-manager", r"community (manager|lead|specialist|associate|moderator|operations|marketing|builder|growth|engagement)|head of community", "community managers", "looks after a product’s users where they gather, such as Discord, forums and events, and keeps the conversation useful"),
    ("Communications and PR", "communications", r"\bpr\b|public relations|communications (manager|lead|director|specialist|associate|partner|coordinator)|corporate communications|internal communications|media relations|brand (manager|marketing|strategist|lead|director)|head of (communications|brand)|\bcomms\b|analyst relations",
     "communications and PR specialists", "manages what a company says in public and to its own staff: press, announcements, brand"),
    ("Events manager", "events", r"event(s)? (manager|marketing|coordinator|lead|specialist|planner|producer|operations|associate)|field marketing|experiential", "events managers", "plans and runs conferences, meetups and trade-show stands"),
    ("E-commerce and merchandising", "ecommerce", r"e-?commerce|merchandis|marketplace (manager|operations|lead)|amazon (specialist|manager)|catalog|online (store|shop)",
     "e-commerce and merchandising specialists", "runs an online shop or marketplace: what is listed, how it is priced and shown, what sells"),
    # sales
    ("Sales development representative", "sales-development", r"\bsdr\b|\bbdr\b|(sales|business|account) development representative|sales development|lead generation|"
     r"outbound|account development|"
     r"^(?!.*\b(?:healthcare|medical|patient|engineers?|install\w*|technicians?|mechanics?|repair|maintenance)\b).*\b(?:appointment setters?|lead generators?)\b",
     "sales development representatives", "makes the first contact with possible customers and books meetings for the sales team; a common first job in sales"),
    ("Account manager", "account-manager", r"account (manager|director|management)|client (partner|manager|director|success|services|relationship)|relationship manager",
     "account managers", "looks after existing customers: renewals, questions, and selling them more when it helps them"),
    ("Sales manager", "sales-manager", r"sales (manager|director|lead|leader)|head of sales|vp,? (of )?sales|regional (sales|vice president)|area sales|chief revenue|country manager|sales vp|director,? (of )?sales|sales leadership",
     "sales managers", "leads a team of salespeople: hires, coaches, sets targets and forecasts revenue"),
    ("Sales representative", "sales-representative", r"sales (representative|rep\b|associate|specialist|executive|consultant|advisor|professional|agent)|inside sales|"
     r"field sales|territory (manager|sales)|\bseller\b|enterprise sales|mid[- ]market|commercial sales|agente di commercio|commercial(e)? terrain|vendas|vendedor|vertrieb|ventas|"
     r"\b(?:salespersons?|salespeople|sales counsell?ors?|sales closers?|wine consultants?|medical sales repres\u200b?entatives?|loan sales officers?|specialty representatives?)\b",
     "sales representatives", "sells a product directly to customers, by phone, online or in person"),
    ("Sales and revenue operations", "sales-operations", r"(sales|revenue|gtm|deal|go-to-market) (operations|ops|strategy|enablement|planning|analyst|analytics)|revops|deal desk|sales compensation",
     "sales and revenue operations staff", "runs the machinery behind a sales team: the CRM, the forecasts, territories and commissions"),
    ("Business development and partnerships", "business-development", r"business development|\bbd\b|partnerships?|partner (manager|development|sales|success|marketing|engineer|solutions)|alliances|channel (manager|sales|partner)|ecosystem",
     "business development and partnerships managers", "finds other companies to work with and negotiates the deals: resellers, integrations, joint offers"),
    ("Technical account manager", "technical-account-manager", r"technical account manager|\btam\b|technical customer success|customer (solutions|technical) (manager|architect)",
     "technical account managers", "is a customer’s named technical contact after the sale: knows their setup, plans upgrades, chases fixes"),
    ("Retail and store", "retail", r"retail|store (manager|associate|lead|leader|supervisor)|key holder|sales floor|brand ambassador|cashier|boutique|showroom|"
     r"\b(?:store workers?|fuel associates?|donation attendants?|beauty counter managers?|dispensary associates?|bud[- ]?tenders?)\b",
     "retail and store staff", "works in a shop or showroom: serves customers, runs the floor, opens and closes the store"),
    # support
    ("Customer support", "customer-support", r"^(?!.*\b(?:peer|direct|family|community|behaviou?r(?:al)?|clinical|recovery|disability|personal|residential|housing|nursing|"
     r"mental health|individual)\s+support\b).*(?:customer (support|service|care|experience|advocate|happiness|operations)|support (specialist|agent|associate|representative|"
     r"analyst|advisor|lead|manager|operations|team)|help ?cent(er|re)|call cent(er|re)|contact cent(er|re)|client (support|service)|service (desk|advisor)|"
     r"\b(?:member services? (?:reps?|representatives?)|customer advis[oe]rs?(?=.*\b(?:service|claims|support|remote|loss|contact cent(?:er|re)|call cent(?:er|re))\b))\b)",
     "customer support specialists", "answers customers by chat, email or phone and solves their problems with the product"),
    ("Implementation and onboarding", "implementation", r"implementation|onboarding (manager|specialist|consultant|lead|associate)|professional services|deployment (manager|specialist|engineer)|customer (onboarding|implementation)",
     "implementation and onboarding specialists", "gets a new customer set up: connects their systems, moves their data, trains their people"),
    # finance
    ("Accounting", "accounting", r"^(?!.*\b(?:document|inventory|stock|traffic|production|materials?|security|cctv|alarm|game|access|flight|quality|motion|robot|plc|logic)\s+controllers?\b).*(?:accountant|accounting|accounts (payable|receivable)|bookkeep|controller|general ledger|\bcpa\b|financial reporting|revenue (accountant|recognition)|billing (specialist|analyst|manager|operations)|reconciliation)",
     "accountants", "keeps a company’s books: records what is earned and spent, closes each month, prepares the reports", "nt"),
    ("Financial analyst (FP&A)", "financial-analyst", r"financial (analyst|planning|analysis)|fp&a|finance (manager|analyst|business partner|associate|lead|director|partner|operations|systems|specialist|coordinator|transformation)|strategic finance|corporate finance|head of finance|\bcfo\b|vp,? (of )?finance",
     "financial analysts", "plans the money: budgets, forecasts, and what each decision will cost or earn", "nt"),
    ("Tax", "tax", r"\btax\b", "tax specialists", "works out what a company owes in taxes in each country and files the returns", "nt"),
    ("Treasury", "treasury", r"treasury|cash management|liquidity (manager|analyst)", "treasury specialists", "manages a company’s cash: where it is held, how it moves, and the risk on currencies and interest", "nt"),
    ("Payroll", "payroll", r"payroll", "payroll specialists", "makes sure every employee is paid the right amount on time, with the right taxes withheld", "nt"),
    ("Internal audit", "audit", r"^(?!.*\b(?:night|hotel|energy|recycling|inventory)\s+audit).*\baudit", "auditors", "checks that a company’s numbers and controls can be trusted", "nt"),
    ("Investment and corporate development", "investment", r"investment|m&a|corporate development|venture|private equity|portfolio (manager|analyst|management)|investor relations|capital markets|asset management|wealth|fund (accountant|manager|operations)",
     "investment and corporate development staff", "decides where money is invested: buying companies, managing funds, talking to investors", "nt"),
    ("Trader", "trader", r"^(?!.*\b(?:trader joe|programmatic|acquisition|affiliates?)\b).*(?:\btrader\b|trading (analyst|associate|operations|desk|strategist|support)|market mak|(?:asset|metals|equit\w+|fx) execution|"
     r"\botc (?:trad\w+|deriv\w+|desk|sales trader)|(?:deriv\w+|\btrad\w+).*\botc\b)",
     "traders and trading staff", "buys and sells assets for a firm or its clients"),
    ("Insurance", "insurance", r"underwrit|actuar|claims|insurance (analyst|specialist|manager|agent|operations|advisor|broker|producer)",
     "underwriters, actuaries and claims staff", "prices insurance risk and settles claims", "nt"),
    ("Lending and mortgage", "lending", r"mortgage|loan (officer|processor|specialist|originat|servic|operations|closer)|lending|credit (analyst|underwrit|operations|manager)|collections",
     "lending and mortgage staff", "checks borrowers, prepares loans and looks after them until they are repaid", "nt"),
    ("Procurement", "procurement", r"^(?!.*\b(?:media|digital|programmatic|tv|ad|advertising|paid social|paid search)\s+buy).*(?:procurement|purchasing|\bbuyer\b|sourcing (manager|specialist|lead|analyst)|category manager|vendor manag|supplier (manager|development)|commodity manager|supply manager)",
     "procurement specialists", "buys what a company needs, from laptops to components, and negotiates with suppliers"),
    # legal, compliance, policy
    ("Legal counsel", "legal-counsel", r"\bcounsel\b|attorney|lawyer|legal (director|manager|lead|officer|advisor)|solicitor|head of legal",
     "lawyers and legal counsel", "advises a company on the law: contracts, products, disputes, regulators"),
    ("Paralegal and legal operations", "paralegal", r"paralegal|legal (assistant|operations|ops|analyst|specialist|coordinator|associate|intern|secretary|engineer|project|program)|contracts? (manager|specialist|administrator|analyst)",
     "paralegals and legal operations staff", "supports lawyers: prepares documents, tracks contracts and deadlines, runs the legal team’s tools"),
    ("Compliance", "compliance", r"compliance|\baml\b|\bkyc\b|\bbsa\b|sanctions|financial crime|regulatory (affairs|compliance|reporting|operations)|\bmlro\b",
     "compliance officers", "makes sure a company follows the rules that apply to it, such as anti-money-laundering checks, licenses and reporting to regulators", "nt"),
    ("Privacy", "privacy", r"privacy|data protection|\bdpo\b", "privacy specialists", "makes sure personal data is collected and used within the law", "nt"),
    ("Policy and government affairs", "policy", r"public policy|government (affairs|relations)|policy (manager|lead|analyst|director|advisor|counsel|specialist|associate)|regulatory (policy|strategy)|public affairs|head of policy",
     "policy and government affairs specialists", "follows new laws and talks to regulators and governments on a company’s behalf"),
    # people
    ("Technical recruiter", "technical-recruiter", r"technical (recruiter|sourcer|recruiting)|engineering recruiter|recruiter,? (engineering|technical|tech|product|research|ai|ml)|tech recruiter",
     "technical recruiters", "hires engineers: knows the roles well enough to find the right people and tell a strong candidate from a weak one"),
    ("Human resources", "human-resources", r"human resources|\bhr\b|\bhrbp\b|people (operations|partner|business partner|experience|programs|manager|lead|team|analytics|ops)|employee (relations|experience)|head of people|chief people|people & culture|people and culture",
     "HR specialists", "looks after a company’s employees: contracts, policies, disputes, and how people are managed", "nt"),
    ("Compensation and benefits", "compensation-benefits", r"compensation|benefits|total rewards|equity (administrator|analyst|operations)", "compensation and benefits specialists", "decides how pay, bonuses, shares and benefits are set and keeps them fair", "nt"),
    ("Training and enablement", "training", r"^(?!.*\b(?:dog|pet|canine|k-?9|animal|horse|equine|athletic|personal|fitness|strength|yoga|pilates|gym|ai|stretch|sports|swim|boxing|golf|tennis|driving|cdl)\s+trainers?\b).*(?:learning (and|&) development|\bl&d\b|learning (designer|experience|program|specialist|partner)|instructional design|training (manager|specialist|coordinator|lead|program)|enablement|\btrainer\b|curriculum|facilitator)",
     "trainers and enablement specialists", "teaches employees or customers how to do their work or use a product, and builds the courses for it"),
    # operations and administration
    ("Operations manager", "operations-manager", r"operations (manager|lead|associate|specialist|analyst|coordinator|director|supervisor|partner)|head of operations|\bcoo\b|general manager|director,? (of )?operations",
     "operations managers", "keeps a business running day to day: people, processes, suppliers and costs"),
    ("Administrative and executive assistant", "executive-assistant", r"executive (assistant|business partner|administrator)|administrative|personal assistant|admin assistant|team assistant|secretary|office administrator",
     "executive and administrative assistants", "organizes an executive’s or a team’s work: calendars, travel, meetings and paperwork"),
    # "data entry jobs" (owner's Reddit keyword file, 21 Nov 2026): the live site had thousands of Data Entry titles and no page for them
    ("Data entry specialist", "data-entry", r"data[- ]entry|data input|typist|keypunch|\bdata (clerk|processor)\b",
     "data entry specialists", "types information from forms, files and recordings into a company’s systems and checks it for mistakes", "nt"),
    ("Office and workplace", "workplace", r"workplace|office (manager|coordinator|administrator|assistant|operations)|facilities|receptionist|front desk|real estate|mailroom|janitor|custodian",
     "office and workplace staff", "runs the office: the space, supplies, visitors, safety and moves"),
    ("Supply chain and logistics", "supply-chain", r"supply chain|logistics|warehouse|fulfil?ment|inventory|materials? (manager|planner|handler|specialist|coordinator)|demand plann|shipping|distribution cent(er|re)|(production|material|supply|demand|logistics) planner|fleet|trade compliance|\bimport\b|\bexport\b|global supply",
     "supply chain and logistics staff", "gets parts and products made, stored and delivered on time"),
    ("Environment, health and safety", "ehs", r"\behs\b|\bhse\b|environmental(?! services?\b| svcs\b| specialist \(housekeeping)|health (and|&|,) safety|occupational(?! therap)|industrial hygien|safety (manager|coordinator|officer|technician|supervisor|specialist|engineer)|sustainability",
     "health and safety specialists", "keeps workplaces safe and inside environmental rules: inspections, training, permits, incident reports"),
    ("Civil engineering and construction", "construction", r"civil engineer|construction|superintendent|structural engineer|estimator|permitting|land (acquisition|development)|surveyor|site development|\bmep\b",
     "civil engineers and construction staff", "plans and builds sites and buildings: factories, data centers, launch pads"),
    ("Bilingual", "bilingual", r"bilingual|multilingual|\b(german|french|spanish|japanese|korean|portuguese|italian|dutch|mandarin|chinese|arabic|polish|turkish|hebrew|hindi|swedish|nordic|cantonese|thai|vietnamese|indonesian|russian|ukrainian|czech|danish|norwegian|finnish|greek)[- ]?(speaking|speaker|language)|fluent (in )?(german|french|spanish|japanese|korean|portuguese|italian|dutch|mandarin|arabic)|\((german|french|spanish|japanese|korean|portuguese|italian|dutch|mandarin|arabic|polish|turkish)\)|with (german|french|spanish|japanese|korean|portuguese|italian|dutch|mandarin)\b",
     "people who work in two languages", "works in a second language besides English, most often in sales or support"),
    ("Localization and translation", "localization", r"locali[sz]ation|translat|linguist|interpreter|language (specialist|expert|lead|quality|manager|operations|services)|internationali[sz]ation|globali[sz]ation|\bl10n\b|transcreation",
     "translators and localization specialists", "adapts a product and its texts to other languages and countries"),
    ("Technical writer", "technical-writer", r"technical writ|documentation (engineer|manager|specialist|writer|lead)|\bdocs\b|api writer|knowledge (base|manager|management)",
     "technical writers", "writes the manuals, help pages and API guides that explain how a product works"),
    # hardware and physical engineering
    ("Hardware engineer", "hardware-engineer", r"hardware (engineer|design|development|architect)|\basic\b|\bfpga\b|\brtl\b|silicon (design|engineer|architect|validation|verification|photonics)|chip design|physical design|design verification|\bdft\b|analog|mixed[- ]signal|\bpcb\b|\bsoc\b (design|architect|verification)|circuit|\brfic\b|design engineer",
     "hardware engineers", "designs chips, circuit boards and the electronics inside devices"),
    ("Mechanical engineer", "mechanical-engineer", r"mechanical (engineer|design)|thermal engineer|\bstructur(es|al) engineer|mechatronics|\bcad\b|mechanical",
     "mechanical engineers", "designs the physical parts of a product: housings, mechanisms, cooling"),
    ("Electrical engineer", "electrical-engineer", r"electrical (engineer|design)|electronics engineer|power electronics|power systems engineer|\brf\b (engineer|systems|design)|battery (engineer|systems)|high voltage|harness|electrical",
     "electrical engineers", "designs power systems, wiring, batteries and radio parts"),
    ("Optics and photonics", "optics", r"optic|photonic|laser|lidar", "optics and photonics engineers", "designs lenses, lasers and light sensors for cameras, satellites and chips"),
    ("Materials and process engineer", "materials-engineer", r"materials? (engineer|scientist)|metallurg|composites?|chemical engineer|process (engineer|development|technician)|equipment engineer|semiconductor",
     "materials and process engineers", "chooses the materials a product is made of and designs the steps that make it"),
    # 22 Dec 2026: "controls? engineer" brought plant automation here ("SCADA/Controls Engineer", "Instrumentation & Controls Engineer") and even "Project
    # Controls Engineer", who keeps a budget; they have a page of their own (controls-engineer). Guidance and flight control of craft stay.
    ("Robotics and autonomy", "robotics", r"robotic|autonomy|autonomous|self-driving|motion planning|mechatronic|humanoid|\bgnc\b|guidance,? navigation|flight controls? engineer|robot (?:software|perception|learning|control)",
     "robotics and autonomy engineers", "builds machines that sense the world and move by themselves, from warehouse robots to self-driving cars"),
    ("Manufacturing and quality", "manufacturing", r"manufacturing|production (engineer|technician|operator|supervisor|manager|planner|associate|lead)|industrial engineer|quality (engineer|technician|inspector|manager|specialist)|assembl(y|er)|machinist|\bcnc\b|weld",
     "manufacturing and quality staff", "turns a design into products made in numbers, and checks that each one is built right"),
    ("Test and validation engineer", "test-engineer", r"test engineer|validation engineer|hardware test|systems test|test (technician|operator|development)|(?<!site )(?<!database )reliability engineer|verification engineer",
     "test and validation engineers", "proves that hardware works as designed, under heat, vibration and long use"),
    ("Aerospace engineer", "aerospace", r"aerospace|propulsion|avionics|\bgnc\b|flight (software|dynamics|test|controls|operations|safety)|spacecraft|satellite|launch (engineer|operations|vehicle)|aerodynamic|orbital|mission (operations|manager)",
     "aerospace engineers", "designs and operates aircraft, rockets and satellites"),
    ("Technician", "technician", NOT_ABA_TECH + r".*(?:technician|\btech\b (i|ii|iii|1|2|3)\b|mechanic\b|electrician|\bhvac\b|maintenance|installer)",
     "technicians", "builds, installs, repairs and maintains equipment by hand"),
    ("Field service and operations", "field-service", r"field (service|technician|engineer|operations|support|application|applications)|service (technician|engineer)|site (manager|lead|leader|supervisor|operations|engineer)|commissioning|applications? engineer",
     "field service staff", "works at customer sites: installs, starts up and repairs equipment where it is used"),
    # science, health, education, hospitality
    ("Life sciences and lab", "life-sciences", r"biolog|chemist|bioinformat|computational (biology|chemistry)|lab(oratory)? (technician|manager|assistant|operations|associate)|research associate|genomic|protein|assay|immunolog|physicist|cell (culture|line|therapy)|molecular|pharmacolog",
     "life scientists and lab staff", "does laboratory research in biology, chemistry or physics", "nt"),
    ("Healthcare and clinical", "healthcare", NOT_CLINICIAN + NOT_THERAPY_COUNSELOR + r".*(?:nurse|\brn\b|physician|clinical|medical (director|assistant|scribe|coder|writer|science|affairs|device|officer)|therapist|pharmac|(?<!customer )care (coordinator|manager|navigator|advocate|team|partner)|health coach|dietitian|psychiatr|psycholog|counselor|patient|veterinar|dental|optometr|caregiver)",
     "healthcare and clinical staff", "treats patients or supports those who do, at health-tech and biotech companies"),
    ("Teaching and education", "education", r"teacher|\btutor\b|instructor|professor|lecturer|education (specialist|manager|consultant|lead|program)|academic|teaching|"
     r"\bteach english from home\b",
     "teachers and education specialists", "teaches or builds teaching materials, often for online courses and education products"),
    ("Food and hospitality", "hospitality", r"\bchef\b|\bcook\b|kitchen|barista|restaurant|hospitality|concierge|culinary|food (service|safety|program)|catering|dishwasher|bartender|hotel|travel (manager|coordinator|specialist)",
     "kitchen and hospitality staff", "cooks, serves and looks after guests, in company kitchens, restaurants and travel teams", "nt"),
    # leadership and early career
    ("Executive and VP", "executive", r"\bchief\b|\bc[eftpmio]o\b|vice president|\bvp\b|\bsvp\b|\bevp\b|managing director|\bpresident\b",
     "executives and vice presidents", "runs a company or one of its functions"),
    ("Director and head of department", "director", r"\bhead of\b|\bdirector\b", "heads of department and directors", "leads a department: its people, plans and budget"),
    ("Intern and new grad", "intern", r"\bintern(ship)?\b|co-op|apprentice|working student|werkstudent|graduate (program|scheme|trainee|engineer|analyst)|new grad|early career|university grad|campus (hire|hiring|grad\w*|ambassador|intern\w*|talent|program\w*)|trainee|stagiaire|praktik|accelerator program",
     "interns and new graduates", "takes a first job or a placement during studies: fixed-term, with training on the job"),
    # crypto and markets
    ("Research analyst", "research-analyst", r"(?<!clinical )research (analyst|associate|lead)|market (research|intelligence|analyst)|(crypto|token|defi|protocol|on-?chain|equity|investment|industry|competitive) (research|analyst|intelligence)|tokenomics|insights (analyst|manager|lead)",
     "research analysts", "studies markets, companies or crypto protocols and writes up what the numbers say"),
    ("Smart contract engineer", "smart-contract-engineer", r"smart contract|solidity|\bevm\b|protocol engineer|\bdefi\b|web3 (engineer|developer)|\bzk\b|zero[- ]knowledge|cryptograph",
     "smart contract engineers", "writes the programs that hold and move money on a blockchain, where a mistake cannot be undone"),
    # added after comparing with the category lists of the big job sites
    ("System administrator and IT operations", "system-administrator", r"systems? administrator|sysadmin|system admin|linux (administrator|engineer)|windows (administrator|engineer)|\bit (administrator|engineer|operations|infrastructure|manager|director)|identity (and|&) access|\biam\b|endpoint",
     "system administrators", "runs a company’s own servers, accounts and devices, and decides who may open what"),
    ("Analyst", "analyst", NOT_ABA + r".*\banalyst\b", "analysts", "studies numbers or documents in one area, such as finance, risk, operations or data, and reports what they show"),
    ("Coordinator", "coordinator", r"\bcoordinator\b", "coordinators", "keeps a team’s schedules, orders, events and paperwork in order; often a first office job"),
    ("Growth", "growth", r"\bgrowth\b", "growth specialists", "finds ways to get more users or revenue, across marketing, product and sales, and tests them one by one"),
    ("Payments", "payments", r"payments?\b|settlement|card (operations|network|issuing)|acquiring|money movement", "payments specialists", "works on how money moves between people, shops and banks: cards, transfers, settlement"),
    ("Data governance and quality", "data-governance", r"data (governance|steward|management|quality)|master data", "data governance specialists", "makes sure a company’s data is correct, described and used by the rules"),
    ("Government and defense", "government", r"government|federal|public sector|\bdod\b|defen[cs]e|military|national security|clearance|\bsled\b|state (and|&) local|classified|army|navy|air force",
     "people who work with government and defense", "sells to, builds for or deals with governments and the armed forces; some roles need a security clearance"),
    ("Energy and sustainability", "energy", r"sustainab|climate|carbon|renewable|solar|\bwind\b|energy|\besg\b|battery storage|\bgrid\b|utility|power (generation|plant|systems|delivery)|nuclear|turbine",
     "energy and sustainability staff", "works on power: generating it, storing it, and using less of it"),
    ("Audio and music", "audio", r"\bmusic\b|\baudio\b|sound (design|engineer)|composer", "audio and music specialists", "records, designs and programs sound, for games, video and music products"),
    ("Operator and driver", "operators", r"operator\b|\bdriver\b(?! (monitoring|response|experience|assist))|\bporter|courier|delivery (associate|driver)|forklift|crane",
     "operators and drivers", "runs machines, vehicles or a control room, usually in shifts", "nt"),
    ("Nursing", "nursing", NOT_CLINICIAN + r"(?!.*\bnursing (?:home|facility|center|and rehab)\b(?!.*\b(?:nurses?|rn|lpn|lvn|cna|nursing assistants?|director of nursing)\b)).*(?:nurse|\brn\b|\blpn\b|nursing)", "nurses", "cares for patients, in person or by video, and coordinates their treatment"),
    ("Mental health and therapy", "mental-health", r"^(?!.*\b(?:physical|occupational|respiratory|speech|massage|recreation(?:al)?|radiation|athletic|infusion|vision|dental|manual|hand|pelvic|aquatic|sports)\s+therap)"
     + NOT_THERAPY_COUNSELOR + r".*(?:therapist|psychiatr|psycholog|counselor|\bmental health|behavioral health|social worker|\blcsw\b|\blmft\b|\bpeer (?:support|recovery))",
     "therapists and mental health professionals", "treats people for anxiety, depression and other conditions, often online"),
    ("Clinical research and medical affairs", "clinical-research", r"clinical (research|trial|operations|data|science|development|program)|medical (affairs|science liaison|writer|director)|regulatory affairs|pharmacovigilance|biostat|drug (safety|discovery|development)",
     "clinical research staff", "runs the studies that test whether a treatment works and is safe, and deals with the regulators"),
    # 24 Dec 2026: the language alone. These rules took every title with the country too: of 1,115 "Arabic speaking" jobs 234 named Arabic, of 283 "Russian speaking" 188
    # ("Affiliate Manager, Remote - Armenia"), and most people whom ChatGPT sends land here. The jobs that ask for the language in their text come from tongues.py (build.roles_for).
    ("German speaking", "german-speaking", r"\bgerman\b|\bdeutsch",
     "German speakers", "works in German: the posting asks for the language or names it as a plus"),
    ("French speaking", "french-speaking", r"\bfrench\b|fran[cç]ais",
     "French speakers", "works in French: the posting asks for the language or names it as a plus"),
    ("Spanish speaking", "spanish-speaking", r"\bspanish\b|espa[nñ]ol",
     "Spanish speakers", "works in Spanish: the posting asks for the language or names it as a plus"),
    ("Japanese speaking", "japanese-speaking", r"\bjapanese\b|日本語",
     "Japanese speakers", "works in Japanese: the posting asks for the language or names it as a plus"),
    ("Portuguese speaking", "portuguese-speaking", r"\bportuguese\b|portugu[eê]s\b",
     "Portuguese speakers", "works in Portuguese: the posting asks for the language or names it as a plus"),
    ("Chinese speaking", "chinese-speaking", r"\bchinese\b|mandarin|cantonese|中文|普通话",
     "Chinese speakers", "works in Mandarin or Cantonese: the posting asks for the language or names it as a plus"),
    ("Italian speaking", "italian-speaking", r"\bitalian\b|\bitaliano\b",
     "Italian speakers", "works in Italian: the posting asks for the language or names it as a plus"),
    ("Dutch speaking", "dutch-speaking", r"\bdutch\b|\bflemish\b",
     "Dutch speakers", "works in Dutch: the posting asks for the language or names it as a plus"),
    ("Korean speaking", "korean-speaking", r"\bkorean\b|한국어",
     "Korean speakers", "works in Korean: the posting asks for the language or names it as a plus"),
    # 2026-11-15: the wider directory, across all professions (benchmark: Teal’s 703 career paths). Each role below matched at least
    # 5 open titles in the local copy of data/jobs.db when it was added; candidates with fewer were left out.
    # software: languages, platforms and specialties
    ("Java developer", "java-developer", r"^(?!.*\b(?:barista|coffee|caf[ée]|joy|roast\w*|cashier|crew|indonesia|jawa|(?:central|east|west|north|south) java)\b).*(?:\bjava\b(?!script)|\bj2ee\b|spring boot|\bjvm\b)",
     "Java developers", "writes server software in Java, the language behind many banks’ and large companies’ systems"),
    ("Python developer", "python-developer", r"\bpython\b|\bdjango\b|\bfastapi\b|\bflask\b",
     "Python developers", "writes software in Python: web backends, data pipelines, automation scripts and AI tools"),
    ("Go developer", "go-developer", r"\bgolang\b|\bgo (developer|engineer|backend|programmer)\b|engineer,? go\b(?![- ]to\b)|^(?=.*" + CODER + r").*\(go\)|"
     r"(?:python|java|rust|c\+\+|c#|node(?:\.?js)?|ruby|php|typescript|scala|kotlin|elixir|react|aws|k8s|kubernetes) ?/ ?go\b|\bgo ?/ ?(?:python|java|rust|c\+\+|c#|node|ruby|php|typescript|scala|kotlin|elixir|react|aws|k8s|kubernetes)",
     "Go developers", "writes fast server software and cloud tools in Go, the language Google made for networked services"),
    ("Rust developer", "rust-developer", r"\brust\b(?![- ]?(?:proof\w*|belt|oleum|remov\w*|prevent\w*|repair|inhibit\w*|college))",
     "Rust developers", "writes fast and memory-safe software in Rust: systems tools, trading engines, blockchains"),
    ("C++ developer", "cpp-developer", r"c\+\+|\bcpp\b",
     "C++ developers", "writes C++ where speed matters most: games, trading systems, browsers, robots and devices"),
    (".NET and C# developer", "dotnet-developer", r"\.net\b|\bc#|\bdotnet\b|asp\.net",
     ".NET developers", "builds business applications and services on Microsoft’s .NET platform, mostly in C#"),
    ("Ruby on Rails developer", "ruby-developer", r"\bruby on rails\b|\bror\b|^(?=.*" + CODER + r")(?!.*\b(?:hospital|medical|memorial|tuesday|vista|falls|restaurant|(?:hand|guard|guide|bed) ?rails)\b).*\b(?:ruby|rails)\b",
     "Ruby on Rails developers", "builds web applications in Ruby on Rails, a framework many startups launched on"),
    ("Node.js developer", "nodejs-developer", r"node\.?js|\bnode\b (developer|engineer|backend)|\bnestjs\b",
     "Node.js developers", "writes the server side of web apps in JavaScript or TypeScript running on Node.js"),
    ("React developer", "react-developer", r"\breact\b(?!\s*native)|\bnext\.?js\b",
     "React developers", "builds web interfaces with React, the most used library for screens people click on"),
    ("TypeScript and JavaScript developer", "javascript-developer", r"typescript|javascript|\bjs (developer|engineer)",
     "JavaScript and TypeScript developers", "writes JavaScript or TypeScript, the languages of the web, for the browser and the server"),
    ("Kotlin developer", "kotlin-developer", r"\bkotlin\b",
     "Kotlin developers", "writes Kotlin, mostly for Android apps and for services that run on the Java platform"),
    ("Angular and Vue developer", "angular-vue-developer", r"\bangular\b|\bvue(\.?js)?\b|\bsvelte\b",
     "Angular and Vue developers", "builds web interfaces with the Angular or Vue frameworks"),
    ("iOS developer", "ios-developer", r"\bios\b|\bswiftui\b|\bvisionos\b|^(?=.*" + CODER + r")(?!.*\b(?:transportation|alliance|payments?|iso 20022|bank\w*)\b).*\b(?:swift|iphone|ipad)\b",
     "iOS developers", "builds apps for iPhone and iPad in Swift"),
    ("Android developer", "android-developer", r"android(?! police)",
     "Android developers", "builds apps for Android phones, mostly in Kotlin"),
    ("Cross-platform mobile developer", "cross-platform-mobile", r"flutter|react native|\bdart (?:developer|engineer|programmer)|xamarin|\bkmp\b|kotlin multiplatform",
     "cross-platform mobile developers", "builds one app that runs on both iPhone and Android, with React Native or Flutter"),
    ("SQL developer", "sql-developer", r"\bsql\b|t-sql|pl/sql|\bplsql\b",
     "SQL developers", "writes the database queries, reports and stored procedures that pull answers out of company data"),
    ("Desktop application developer", "desktop-developer", r"desktop (application|app|software|client|experience)|\bmacos\b|\bwin32\b|\bwpf\b|windows (app|application|client|desktop)",
     "desktop application developers", "builds programs people install on Windows or Mac computers"),
    ("Browser engineer", "browser-engineer", r"\bbrowsers?\b|chromium|webkit|firefox|\bgecko\b|javascript engine|\bv8\b",
     "browser engineers", "works on web browsers or the parts of products that run inside them: rendering, security, extensions"),
    ("Programmer", "programmer", r"\bprogrammer\b|\bprogramming\b",
     "programmers", "writes code for a living; the title is most common in games, machine tools and older companies"),
    ("Senior software engineer", "senior-software-engineer", r"\b(senior|sr\.?)\s+(software|backend|back[- ]end|frontend|front[- ]end|full[- ]?stack|mobile|ios|android|web|platform|infrastructure|systems|product|application|applications|java|python|golang|go|ruby|rust|c\+\+)\s*(software )?(engineer|developer)",
     "senior software engineers", "is an experienced software engineer who owns large features end to end and helps less experienced colleagues"),
    ("Junior software engineer", "junior-software-engineer", r"^(?!.*\b(senior|sr|staff|principal|lead|distinguished|manager)\b).*(\b(junior|jr\.?|entry[- ]level|associate|graduate|new grad)\s+(software|backend|back[- ]end|frontend|front[- ]end|full[- ]?stack|mobile|web|application|ios|android|python|java)\s*(software )?(engineer|developer|programmer)|\b(software|backend|frontend|full[- ]?stack|web|mobile) (engineer|developer)\b.*\b(new grad|new graduate|graduate|entry[- ]level|early career|junior)\b|\bsoftware (engineer|developer),? (i|1)\b(?!i))",
     "junior software engineers", "is a software engineer in the first years of the job: fixes bugs, builds smaller features and learns the codebase with a mentor"),
    ("Engineering intern", "engineering-intern", r"\b(software|engineering|swe|sde|developer|backend|frontend|full[- ]?stack|mobile|ios|android|web|ml|machine learning|ai|infrastructure|platform|security|firmware|embedded) (engineer(ing)? )?(intern|internship|co-?op)\b|\bintern(ship)?,? (software|engineering|swe|sde|developer)\b|\bengineer(ing)? intern\b",
     "engineering interns", "works as an engineer at a company for a summer or a semester during studies, with a mentor and a project of their own"),
    ("Platform engineer", "platform-engineer", r"platform (engineer|engineering|reliability)|(developer|internal|infrastructure|cloud|compute|kubernetes|build|core|runtime|container|deployment|serverless) platform\b",
     "platform engineers", "builds the internal tools and shared infrastructure other engineering teams ship their software on"),
    ("API and SDK developer", "api-developer", r"\b(apis?|sdks?|graphql|mcp)\b.*\b(engineer|developer)\b|\b(engineer|developer)\b.*\b(apis?|sdks?|graphql)\b",
     "API and SDK developers", "builds the interfaces and code libraries that let other programs connect to a product"),
    ("Payments engineer", "payments-engineer", r"\bpayments?\b.*\b(engineer|developer)\b|\b(engineer|developer)\b.*\b(payments?|billing|money movement|ledger|checkout)\b",
     "payments engineers", "builds the software that charges cards, moves money between accounts and keeps the ledger right to the cent"),
    ("Distributed systems engineer", "distributed-systems-engineer", r"distributed (systems|computing|database|storage)|\bconsensus\b",
     "distributed systems engineers", "builds software that runs on many machines at once and keeps working when some of them fail"),
    ("Storage engineer", "storage-engineer", r"(?<!battery )(?<!energy )\bstorage\b.*\b(engineer|developer|architect|sre)\b|\b(engineer|developer|architect)\b.*(?<!battery )(?<!energy )\bstorage\b|file ?systems?\b|\bflash(array|blade)\b|\bssd\b",
     "storage engineers", "builds the systems that keep data safe on disks and in the cloud and get it back fast"),
    ("Compiler engineer", "compiler-engineer", r"compiler|\bllvm\b|\bmlir\b|\btriton\b|\bxla\b",
     "compiler engineers", "builds compilers: the programs that turn code into instructions a processor or AI chip can run"),
    ("Kernel and operating systems engineer", "kernel-engineer", r"\bkernels?\b|operating systems?|\blinux kernel\b|device drivers?|driver (engineer|developer)|\bhypervisor\b|virtuali[sz]ation",
     "kernel and operating systems engineers", "works on operating systems, drivers and virtual machines: the layer between hardware and every other program"),
    ("GPU and performance engineer", "gpu-performance-engineer", r"\bgpus?\b|\bcuda\b|performance (engineer|engineering|optimi[sz]ation|architect)|\btpus?\b|\bnpu\b|\bhpc\b",
     "GPU and performance engineers", "makes software run faster on processors and graphics chips, often for training and running AI models"),
    ("Search and recommendations engineer", "search-engineer", r"\b(search|ranking|relevance|recommend\w*|personali[sz]ation|retrieval)\b.*\b(engineer|scientist|developer)\b|\b(engineer|scientist|developer)\b.*\b(search|ranking|relevance|recommend\w*|personali[sz]ation|retrieval)\b|elasticsearch|opensearch|\bsolr\b",
     "search engineers", "builds search boxes, rankings and the “you may also like” lists that decide what people see first"),
    ("Growth engineer", "growth-engineer", r"growth (engineer|engineering|software|developer)|\b(engineer|developer)\b.*(?<!crystal )\bgrowth\b",
     "growth engineers", "writes code to bring in and keep more users: sign-up flows, experiments, referral programs"),
    ("Trading systems engineer", "trading-systems-engineer", r"trading (systems|infrastructure|platform|engineer|technology|software|engine)|\b(engineer|developer)\b.*\b(trading|matching engine|market data|order management)\b|low[- ]latency|\bhft\b|matching engine|market data",
     "trading systems engineers", "builds the software that places and matches orders on exchanges and trading desks, where microseconds count"),
    ("Open source engineer", "open-source", r"open[- ]source|\boss\b",
     "open source engineers", "works on software whose code is public and built together with outside contributors"),
    ("Firmware engineer", "firmware-engineer", r"firmware|bootloader|\bbios\b|\buefi\b|\brtos\b|board support",
     "firmware engineers", "writes the low-level code stored on a chip that starts a device and controls its hardware"),
    ("Game programmer", "game-programmer", r"game(play)? (programmer|engineer|developer|software)|engine programmer|\bunity\b(?! (?:living|health|hospital|point|home|place|village|center|centre))|unreal|\bgame engine\b|tools programmer|\b(engineer|programmer)\b.*\b(gameplay|games?)\b",
     "game programmers", "writes the code of a video game: gameplay, engine, tools, online services"),
    ("Observability engineer", "observability-engineer", r"^(?!.*\b(?:nurse|nursing|rn|cna|lpn|patient|cardiac|cardiology|unit secretary|technician|med[ /-]?surg|stepdown|icu)\b).*(?:observability|monitoring (engineer|platform|systems)|telemetry|\blogging (platform|infrastructure)|opentelemetry)",
     "observability engineers", "builds the logs, metrics and alerts that show engineers what their systems are doing and when they break"),
    ("Container and Kubernetes engineer", "kubernetes-engineer", r"^(?!.*\b(?:drivers?|cdl|welder|delivery|yard|haul\w*|chassis|crane|terminal|forklift|trucking|laborer|loaders?|unloaders?)\b).*(?:kubernetes|\bk8s\b|containers?\b|\bdocker\b|\bopenshift\b|service mesh|serverless)",
     "Kubernetes engineers", "runs software in containers on Kubernetes, the system most companies use to deploy services at scale"),
    # data and AI
    ("NLP and speech engineer", "nlp-engineer", r"^(?!.*\b(?:speech[- ](?:and[- ])?language|speech[- ]?(?:therap\w*|patholog\w*)|patholog\w*|slp|audiolog\w*)\b).*(?:\bnlp\b|natural language|\bspeech\b|\basr\b|\btts\b|text[- ]to[- ]speech|conversational ai|voice (ai|engineer|assistant|agent))",
     "NLP and speech engineers", "builds software that understands and produces language: transcription, voice assistants, translation, chat"),
    ("AI safety and evaluation", "ai-safety", r"ai safety|alignment|safeguards|interpretability|responsible ai|model (behavior|welfare|policy|evaluation)|frontier red team|\bevals?\b|evaluations? (engineer|scientist|research|lead)|ai (red team|security research)",
     "AI safety and evaluation specialists", "tests what AI models can do and how they fail, and works on making them safe and honest"),
    ("Reinforcement learning researcher", "reinforcement-learning", r"reinforcement learning|\brl\b|\brlhf\b|post[- ]training|\bposttraining\b",
     "reinforcement learning researchers", "trains AI models by trial, error and reward, the step that turns a raw model into a useful assistant"),
    ("LLM researcher", "llm-researcher", r"pre[- ]?training|pretraining|foundation models?|large language models?|frontier (model|models|research)|model (training|architecture)|\b(llms?|language models?)\b.*\b(research|researcher|scientist)\b|\b(research|researcher|scientist)\b.*\b(llms?|language models?)\b",
     "LLM researchers", "designs and trains large language models, the technology behind chat assistants"),
    ("Inference engineer", "inference-engineer", r"inference|model serving|serving (infrastructure|engineer|platform|systems)|\bvllm\b|\btensorrt\b",
     "inference engineers", "makes trained AI models answer fast and cheaply for millions of users"),
    ("AI product manager", "ai-product-manager", r"\b(ai|ml|llm|genai|gen ai|generative ai|machine learning|agentic|agents?)\b.*\bproduct (manager|lead|owner)|product (manager|lead|owner)\b.*\b(ai|ml|llm|genai|generative ai|machine learning|agents?|agentic|models?|claude|chatgpt|codex)\b",
     "AI product managers", "decides what an AI product or feature should do, and how good it has to be before it ships"),
    ("Statistician", "statistician", r"statistic|biostat|survey (methodolog|scientist)",
     "statisticians", "designs studies and surveys and tells what the numbers can and cannot prove"),
    ("BI developer", "bi-developer", r"visuali[sz]ation|tableau|power ?bi|looker|\bbi (developer|engineer|analyst|lead|manager)|dashboards?\b|business intelligence",
     "BI developers", "builds the dashboards and reports managers use to follow a business, in tools such as Tableau or Power BI"),
    ("Experimentation and causal inference", "experimentation", r"experimentation|a/b test|causal inference|causal (ml|modeling)|incrementality|measurement (scientist|science|lead|manager)",
     "experimentation specialists", "runs A/B tests and measures whether a change really caused the result, not just came before it"),
    ("Product analyst", "product-analyst", r"product (analyst|analytics|data scientist|insights|data analyst)|data scientist,? (product|growth)|growth analyst",
     "product analysts", "studies how people use an app or website and tells the product team what to change", "nt"),
    ("Reporting analyst", "reporting-analyst", r"reporting (analyst|specialist|manager|lead|engineer|developer|officer)|report (developer|writer|analyst)|regulatory reporting|management reporting|transaction reporting",
     "reporting analysts", "prepares the regular reports a business or a regulator relies on, and makes sure the figures in them are right"),
    ("Head of data and analytics", "data-leader", r"(head|director|vp|vice president),? (of )?(data(?! cent)|analytics|data science|data engineering|business intelligence|insights)\b|(data(?! cent)|data science|data engineering) (director|lead|manager)\b|chief data|\bcdo\b|data science manager|(data|business) analytics manager",
     "data and analytics leaders", "leads a company’s data teams and decides which questions and systems they work on first"),
    ("GIS and mapping specialist", "gis", r"\bgis\b|geospatial|cartograph|\bmapping\b|\bmaps?\b (engineer|data|operations|quality|analyst)|geodata|\bhd maps?\b|location (data|intelligence)",
     "GIS specialists", "makes and analyzes maps and location data, for navigation, logistics, cities or self-driving cars"),
    ("Economist", "economist", r"economist|econometric|economic (analyst|research|researcher|policy|advisor|adviser|consultant|modeler|modeling|development|impact|scientist)|economics (research|team|lead|manager|director|associate)|\bmacro\b (research|strategist|analyst|economist)|market design|mechanism design",
     "economists", "studies how markets, prices and policies work and what a change will do to them"),
    # IT, cloud and enterprise systems
    ("Identity and access management", "identity-access-management", r"identity (and|&) access|identity (engineer|engineering|security|platform|management|services|infrastructure|architect|team)|\biam\b|access management|authenticat|authori[sz]ation (engineer|service|platform|systems|infrastructure)|\bauth\b|\bsso\b|\bciam\b|single sign|privileged access",
     "identity and access management specialists", "controls who can log in to what: accounts, passwords, single sign-on and permissions"),
    ("Telecommunications engineer", "telecom-engineer", r"^(?!.*\b(account executive|sales|account manager|marketing|counsel|recruiter)\b).*(telecom(munications)? (engineer|engineering|network|systems|technician|specialist|analyst|infrastructure|manager)|\b5g\b|\blte\b|\bran\b|\bvoip\b|cellular (network|connectivity|engineer|systems)|mobile network|core network)",
     "telecommunications engineers", "designs and runs phone and mobile data networks: cell towers, radio links, core switches"),
    ("Help desk technician", "help-desk", r"help ?desk|service desk|desktop support|\bit (support|technician|helpdesk)|end user (support|computing|services)|\bit (field|onsite) (support|technician)|technical support (specialist|technician|analyst)|\bit specialist",
     "help desk technicians", "answers employees’ IT problems by phone, chat or in person: logins, laptops, printers, software"),
    ("IT manager", "it-manager", r"\bit (manager|director|lead|operations manager|service manager)\b|head of (it|information technology|corporate it|enterprise technology)\b|(vp|vice president|director),? (of )?(it|information technology|enterprise technology|corporate it)\b|\bcio\b|chief information officer|information technology (manager|director)",
     "IT managers", "runs a company’s IT team: its laptops, accounts, networks, software licenses and budget"),
    ("Endpoint and device management engineer", "endpoint-engineer", r"^(?!.*\bproduct (manager|management)\b).*(endpoint|\bjamf\b|intune|mac (admin|administrator|engineer)|client (platform|engineering)|device management)",
     "endpoint engineers", "sets up and secures every laptop and phone in a company from one place, so staff get a working device on day one"),
    ("IT service management (ITSM)", "itsm", r"servicenow|\bitsm\b|\bitil\b|it service management|service management|\bitom\b",
     "ITSM specialists", "runs the ticket system and the rules by which IT requests and incidents are handled, often in ServiceNow"),
    ("Enterprise architect", "enterprise-architect", r"enterprise architect|enterprise architecture|\btogaf\b|it architect|technology architect",
     "enterprise architects", "draws the map of all of a company’s systems and decides how they should fit together over the years"),
    ("Salesforce specialist", "salesforce", r"^(?!.*\b(account executive|account manager|farm)\b).*(salesforce|\bsfdc\b|\bcpq\b|mulesoft)",
     "Salesforce specialists", "sets up, customizes and looks after Salesforce, the system most sales teams record their customers in"),
    ("SAP consultant", "sap", r"^(?!.*\b(?:cdl|truck|drivers?|dispatchers?|clinician|therapist|counsel\w+|substance|treatment|animal|veterinar\w+|nurse|rn)\b).*(?:\bsap\b|\bs/4\s?hana\b|\babap\b|successfactors|success factors|\bariba\b)",
     "SAP consultants", "sets up and supports SAP, the software large companies run their finance, purchasing and production on"),
    ("Workday specialist", "workday", r"workday",
     "Workday specialists", "configures and supports Workday, the system many companies use for HR, payroll and finance"),
    ("ERP specialist (NetSuite, Oracle)", "erp-specialist", r"netsuite|\boracle\b|\berp\b|dynamics 365|\bd365\b|microsoft dynamics|\bjd edwards\b",
     "ERP specialists", "runs the system that holds a company’s accounts, orders and stock, such as NetSuite or Oracle"),
    # security
    ("Cloud security engineer", "cloud-security", r"cloud security|security,? cloud|\bcnapp\b|\bcspm\b|(aws|azure|gcp|kubernetes|container) security|devsecops",
     "cloud security engineers", "protects the systems a company runs at Amazon, Google or Microsoft: settings, access, network rules"),
    ("Application security engineer", "application-security", r"application security|appsec|product security|software security|secure (code|coding|development|sdlc)|security code review|\bsast\b|\bdast\b",
     "application security engineers", "finds and fixes security holes in a company’s own software before it ships"),
    ("Security architect", "security-architect", r"security architect|cybersecurity architect|security architecture|zero trust (architect|engineer)",
     "security architects", "designs how a company’s systems are protected as a whole: networks, identities, data, cloud"),
    ("Detection engineer", "detection-engineer", r"detection (engineer|engineering|and response|& response|content)|threat detection|\bsiem\b|\bedr\b|\bxdr\b|\bsoar\b|security (automation|data|monitoring)",
     "detection engineers", "writes the rules and tools that spot attackers in logs and raise an alarm"),
    ("Threat intelligence analyst", "threat-intelligence", r"threat (intel|intelligence|research|hunt|hunter|hunting|analyst|analysis|investigat)|cyber threat|\bcti\b|adversary|malware|reverse engineer",
     "threat intelligence analysts", "follows hacker groups, scams and malware, and warns the company what is coming and how to stop it"),
    ("Vulnerability management specialist", "vulnerability-management", r"vulnerabilit|patch management|exposure management|attack surface|\bcve\b",
     "vulnerability management specialists", "finds known weak points across a company’s systems and makes sure they get patched in time"),
    ("Chief information security officer (CISO)", "ciso", r"\bciso\b|chief (information |cyber ?)?security officer|head of (information |cyber|product |enterprise |corporate |application |cloud |infrastructure )?security\b|(vp|vice president|director),? (of )?(information|cyber|enterprise|corporate) security\b|(vp|vice president) (of )?security\b|director of security\b|\bbiso\b",
     "security leaders", "is responsible for a company’s whole security: sets the plan, leads the teams and answers to the board when something goes wrong"),
    ("Information security analyst", "information-security", r"information security|infosec|\bisso\b|\bissm\b|\bisms\b|cyber ?security (analyst|specialist|engineer|manager|"
     r"consultant|lead|officer)|"
     r"\binformation systems? security officers?\b",
     "information security analysts", "protects a company’s information: sets the rules, checks they are followed and handles security incidents"),
    ("Security operations (SOC) analyst", "soc-analyst", r"\bsoc\b (analyst|manager|lead|operations|team|tier|shift)|\(soc\)|security operations (center|analyst|engineer)|\bsecops\b|cyber (defense|defence|operations) (analyst|center)|incident (handler|responder)",
     "SOC analysts", "watches security alerts around the clock in a security operations center and handles the real attacks"),
    ("Investigations specialist", "investigations", r"insider (risk|threat)|(?<!research )\binvestigat(or|ions?|ive)\b|forensic|\bdfir\b",
     "investigators", "looks into fraud, abuse, leaks and misconduct, collects the evidence and writes up what happened", "nt"),
    ("Cryptographer", "cryptographer", r"cryptograph|\bpqc\b|post[- ]quantum|\bmpc\b|\bhsm\b|\bpki\b|key management|\bfhe\b|homomorphic",
     "cryptographers", "designs and checks the math and code that keep data secret and prove who sent it"),
    ("Industrial security and clearance specialist", "industrial-security", r"facility security officer|\bfso\b|industrial security|personnel security|security clearance|"
     r"special security (officer|representative)|\bdcsa\b|classified (programs?|information|systems)|\bnispom\b|program security|"
     r"\bactivity security representatives?\b",
     "industrial security specialists", "handles security clearances and protects classified information at defense and government contractors"),
    ("OT and product security engineer", "ot-security", r"\bot (security|cyber)|operational technology|\bics\b|industrial (control|cyber)|scada|product cybersecurity|vehicle (security|cybersecurity)|automotive (security|cybersecurity)|embedded security|hardware security",
     "OT security engineers", "protects factories, power systems, vehicles and devices from hacking"),
    ("Intelligence analyst", "intelligence-analyst", r"^(?!.*\b(business|deal|market|competitive|threat|sales|revenue|customer) intelligence\b).*(intelligence (analyst|officer|specialist|lead|manager|operations|collection|planner|researcher)|(all[- ]source|geospatial|signals|imagery|open[- ]source|human|counter) intelligence|\bgeoint\b|\bsigint\b|\bosint\b|\bhumint\b|\bimint\b|targeting (analyst|officer|specialist)|counterintelligence|\bcounter[- ]?terror|fusion (center|analyst)|intel (analyst|specialist|operations)|geopolitical)",
     "intelligence analysts", "collects and analyzes information about threats, people and events, and writes assessments for decision makers", "nt"),
    ("Law enforcement and public safety", "law-enforcement", r"^(?!.*\b(?:nurse|rn|lpn|lvn|dental|dentist|hygienist|medical assistant|physician|psychiatr\w*|pharmac\w*|radiologic|technician|release of information|hospitality center)\b)(?!.*\bandroid police\b).*(?:law enforcement|police|sheriff|corrections (officer|specialist)|correctional|probation|parole|detective|trooper|border (patrol|protection)|customs and border|special agent|public safety|emergency (dispatch|communications)|crime scene|forensic (scientist|examiner|accountant)|court (officer|liaison))",
     "law enforcement and public safety staff", "works in policing and public safety, or for a company as the contact for police and courts"),
    ("Police officer", "police-officer", r"^(?!.*\b(?:mobile patrol|armed (?:security|patrol|vehicle)|unarmed|security patrol|security/patrol|special police)\b).*(?:police (?:officers?|recruits?|cadets?|trainees?|patrol|patrolm[ae]n|corporals?|constables?)|(?:police|certified|lateral|entry[- ]level|probationary)\s+patrol officers?|patrol officers?\s+(?:recruit|trainee)|patrol officers?\b.*\bpolice\b|patrol deput(?:y|ies)|deputy sheriffs?|sheriff'?s? (?:deput(?:y|ies)|patrol)|state (?:police )?troopers?|police troopers?|highway patrol (?:officer|trooper)s?|^troopers?\b)",
     "police officers", "patrols an area, answers emergency and other calls, enforces the law and writes up what happened", "nt"),
    # product and projects
    ("Technical product manager", "technical-product-manager", r"technical product (manager|owner|lead)|product manager,?\s*(-|–)?\s*(technical|platform|api|apis|infrastructure|developer|data platform|core|systems)|platform product manager|product manager.*\b(infrastructure|platform|apis?|developer tools|developer experience)\b",
     "technical product managers", "is a product manager for technical products such as platforms, APIs and infrastructure, whose users are often engineers"),
    ("Growth product manager", "growth-product-manager", r"growth product (manager|lead)|product manager.*\b(growth|monetization|activation|onboarding|retention|engagement|conversion)\b|product (manager|lead),? (growth|monetization)",
     "growth product managers", "runs product changes and experiments that bring in, activate and keep more paying users"),
    ("Data product manager", "data-product-manager", r"data product (manager|owner|lead)|product manager.*\b(data|analytics|insights)\b",
     "data product managers", "manages products made of data: datasets, analytics tools, data platforms and feeds"),
    ("Associate product manager", "associate-product-manager", r"associate product manager|product (manager|management) (intern|internship|rotational|new grad)|junior product manager",
     "associate product managers", "is a product manager at the start of the career, often in a rotational program, owning a small part of a product"),
    ("Group and principal product manager", "group-product-manager", r"group product manager|\bgpm\b|principal product manager|lead product manager|senior manager,? product management|product management (lead|manager)",
     "group and principal product managers", "leads a group of product managers or the most complex product area, and sets its direction"),
    ("Product owner", "product-owner", r"product owner",
     "product owners", "writes and orders the work for an agile development team and accepts it when it is done"),
    ("Head of product", "head-of-product", r"(head|director|vp|vice president|svp|evp),? (of )?product\b(?!\s*(design|marketing|security|operations|engineering|sales|analytics|counsel|partnerships|support|communications|policy|quality|compliance|legal|finance))|chief product officer|\bcpo\b|product director|director,? product management",
     "heads of product", "leads a company’s product managers and decides what the company builds next"),
    ("Project coordinator", "project-coordinator", r"project (coordinator|assistant|administrator|associate|support|scheduler|analyst|controller|specialist)|project management (associate|coordinator|specialist|analyst)|\bpmo\b (analyst|coordinator|specialist|lead|manager)",
     "project coordinators", "supports project managers: tracks tasks, books meetings, updates plans and chases what is late"),
    ("IT project manager", "it-project-manager", r"(it|technical|software|technology|infrastructure|erp|digital|data|systems|implementation|integration|cloud|network) project manager|project manager,?\s*(-|–)?\s*(it|technology|software|infrastructure|erp|digital|data|systems)\b",
     "IT project managers", "manages technology projects such as a new system, a migration or a software rollout, from plan to go-live"),
    ("Engagement manager", "engagement-manager", r"engagement (manager|lead|director|partner)|client engagement|customer engagement (manager|lead)",
     "engagement managers", "runs a client project from the vendor’s or consultancy’s side: scope, team, timeline and the client relationship"),
    ("Technology consultant", "technology-consultant", r"(technology|it|technical|erp|crm|cloud|digital|software|data|implementation|integration|ai|security|cybersecurity) consultant|consultant,? (technology|it|technical|erp|cloud|digital|data|ai|security)\b",
     "technology consultants", "advises clients on technology and helps them choose, set up and use systems"),
    ("Process improvement and Lean Six Sigma", "process-improvement", r"continuous improvement|\blean\b|six sigma|operational excellence|kaizen|process (improvement|excellence|owner|optimization|re-?engineering)|business process (improvement|management|engineer|analyst|manager|lead)|\bbpm\b",
     "process improvement specialists", "finds waste and delays in how work is done and redesigns the process, often with Lean or Six Sigma methods"),
    ("Change and transformation manager", "change-management", r"change (management|manager|lead|consultant|practitioner|analyst|specialist)|organi[sz]ational change|transformation (manager|lead|director|consultant|office|program|programme|specialist|strategist)|business transformation|digital transformation",
     "change and transformation managers", "helps a company move to a new way of working or a new system, and gets people to actually adopt it"),
    # design and creative
    ("Game designer", "game-designer", r"game designer|game design|level design|systems designer|combat designer|economy designer|narrative designer|quest designer|\bdesigner\b.*\b(game|gameplay|valorant|league|runeterra|teamfight)\b",
     "game designers", "decides how a game plays: its rules, levels, economy and story"),
    ("UX designer", "ux-designer", r"\bux\b(?!\s*(writ|research|engineer|platform))|user experience(?! research)|interaction design|experience design(er)?",
     "UX designers", "designs how a product works for the person using it: the steps, screens and flows, tested with real users", "nt"),
    ("UI and visual designer", "ui-designer", r"\bui\b (designer|design|artist)|\bui/ux\b|\bux/ui\b|visual design|interface design",
     "UI designers", "designs how screens look: layout, type, color, icons and the small details of an interface"),
    ("Brand designer", "brand-designer", r"brand design|designer,? brand|brand (identity|creative|experience design)|identity designer",
     "brand designers", "creates and looks after a company’s visual identity: logo, colors, type and how they are used everywhere"),
    ("Art director", "art-director", r"art director|art direction|associate creative director",
     "art directors", "sets the visual style of campaigns, games or publications and guides the designers and artists who make them"),
    ("Creative and design director", "creative-director", r"creative director|head of (creative|design|brand design)\b|executive creative|chief creative|(director|vp),? (of )?(creative|design)\b|design director|(product|ux|creative|brand|visual|graphic) design manager",
     "creative and design directors", "leads a creative or design team and has the final say on what goes out"),
    ("Design systems designer", "design-systems", r"design systems?",
     "design systems designers and engineers", "builds the shared library of buttons, colors and patterns that keeps every screen of a product consistent"),
    ("Motion designer and animator", "motion-designer", r"motion (design|designer|graphics|artist)|\banimat(or|ion)\b|after effects",
     "motion designers and animators", "makes graphics and characters move, for videos, apps, ads and games"),
    ("Video editor and producer", "video-editor", r"video editor|editor,? video|film editor|post[- ]production|video (production|producer|specialist|lead|creator|content)|videograph|colorist",
     "video editors and producers", "shoots, cuts and finishes videos, from social clips to documentaries"),
    ("3D artist", "3d-artist", r"\b3d (artist|generalist|modeler|modeller|designer|visuali[sz]ation)|character artist|environment artist|prop artist|technical artist|texture artist|lighting artist|vfx artist|\bvfx\b",
     "3D artists", "models, textures and lights 3D characters, objects and scenes for games, film and products"),
    ("Game and concept artist", "game-artist", r"concept artist|game artist|\bartist\b.*\b(game|valorant|league|runeterra|teamfight|monopoly)\b|\b(2d|ui|ux|vfx|cinematic|marketing|splash|key) artist|\bart (lead|manager)\b|principal artist|senior artist|\bartist\b(?! (&|and) label| relations)",
     "game and concept artists", "draws and paints the characters, worlds and art of games and other media"),
    ("Industrial designer", "industrial-designer", r"industrial design|\bcmf\b|colou?r,? material|product designer,? (hardware|physical)|softgoods design|footwear design",
     "industrial designers", "designs the shape, materials and feel of physical products, from phones to furniture"),
    ("Producer (games and media)", "producer", r"(?<!insurance )(?<!licensed )\bproducer\b(?!.*insurance)",
     "producers", "keeps a game, video, podcast or show on schedule and on budget, and gets the team what it needs"),
    # marketing
    ("Brand marketing manager", "brand-marketing", r"brand (marketing|marketer|manager|strategist|strategy|lead|director|partnerships|activation|campaigns?)|head of brand|brand (&|and) (creative|content|communications)|brand management",
     "brand marketing managers", "builds what people think and feel about a brand, through campaigns, partnerships and consistent messages"),
    ("Field marketing manager", "field-marketing", r"field marketing|regional marketing|local marketing|territory marketing|market development (manager|representative)",
     "field marketing managers", "markets to customers in one region or segment through events, local campaigns and work with the sales team"),
    ("Partner marketing manager", "partner-marketing", r"partner marketing|channel marketing|co-?marketing|alliance marketing|ecosystem marketing|reseller marketing",
     "partner marketing managers", "runs joint marketing with partner companies, resellers and marketplaces"),
    ("Lifecycle and CRM marketing manager", "lifecycle-marketing", r"lifecycle (marketing|marketer)|\bcrm (marketing|manager|lead|specialist|strategist|marketer|campaign)|email (marketing|marketer|specialist|campaign|developer)|retention (marketing|marketer)|loyalty (marketing|program|manager)",
     "lifecycle and CRM marketers", "sends the right email, push or in-app message at each stage of a customer’s life, to keep them active and buying"),
    ("Performance marketing manager", "performance-marketing", r"performance (marketing|marketer|media)|paid (media|social|acquisition|marketing|search|channels?)|user acquisition|\bua\b (manager|lead|specialist)|media buy(er|ing)|acquisition (marketing|marketer)|(user|customer|paid|growth) acquisition manager|\bppc\b|\bsem\b",
     "performance marketers", "buys online ads on Google, Meta and other channels and tunes them for the most customers per dollar"),
    ("Demand generation manager", "demand-generation", r"demand gen|pipeline (marketing|generation)|\babm\b|account[- ]based marketing|integrated (marketing|campaigns?)|campaign (manager|marketing|strategist|lead|specialist|operations)|marketing campaigns?",
     "demand generation marketers", "creates interest that turns into sales leads, through campaigns, content, webinars and ads"),
    ("Marketing operations manager", "marketing-operations", r"marketing (operations|ops|technology|technologist|automation|systems|data operations)|martech|marketo|hubspot",
     "marketing operations managers", "runs the tools and data behind marketing: email platform, lead scoring, tracking and reports"),
    ("Marketing analyst", "marketing-analyst", r"marketing (analyst|analytics|science|scientist|data|measurement|insights|mix|effectiveness)|attribution|media (analyst|analytics|measurement)|growth (analyst|analytics|data scientist)",
     "marketing analysts", "measures which campaigns and channels bring customers and money, and where the budget should go"),
    ("Industry and solutions marketing manager", "industry-marketing", r"(industry|vertical|segment|solutions?|portfolio|startup|smb|developer|technical|platform|cloud|ai|security) marketing",
     "industry marketing managers", "markets a product to one industry or audience, such as banks, developers or startups, in their own language"),
    ("Marketing coordinator", "marketing-coordinator", r"marketing (coordinator|assistant|associate|specialist|generalist|executive|intern|internship|program coordinator)|(junior|associate) marketing",
     "marketing coordinators", "supports a marketing team: schedules posts and emails, organizes events and keeps campaign materials on time"),
    ("Head of marketing and CMO", "head-of-marketing", r"\bcmo\b|chief marketing officer|(head|vp|vice president|svp|director|senior director),? (of )?(global |product |growth |brand |field |integrated |performance |demand |partner |regional |content |lifecycle |consumer |enterprise |b2b |b2c )?marketing\b|marketing director",
     "marketing leaders", "leads a company’s marketing: sets the plan and the budget and answers for the results"),
    ("Public relations specialist", "public-relations", r"public relations|\bpr\b|media relations|press (officer|secretary|relations|office)|publicist|spokesperson|external communications",
     "public relations specialists", "gets a company covered by journalists, answers press questions and handles bad news"),
    ("Internal communications manager", "internal-communications", r"internal (communications|comms)|employee (communications|comms)|executive (communications|comms)|change communications|leadership communications|speechwrit",
     "internal communications managers", "keeps a company’s staff informed: all-hands, newsletters, leadership messages and big changes"),
    ("Influencer and creator marketing", "influencer-marketing", r"influencer|creator (partnerships|marketing|relations|economy|programs?|success|growth|strategy|manager|management|lead|community)|\bugc\b|\bkol\b (manager|specialist|lead|marketing)",
     "influencer marketing managers", "finds creators and influencers, agrees the deals and runs campaigns with them"),
    ("Affiliate marketing manager", "affiliate-marketing", r"affiliate|referral (marketing|program|partnerships)",
     "affiliate marketing managers", "recruits websites and creators who earn a commission for each customer they send, and keeps the program profitable"),
    ("Digital marketing specialist", "digital-marketing", r"digital (marketing|marketer|media|campaigns?|strategist|strategy|acquisition|growth|channels?)|online marketing|web marketing|website (manager|marketing|strategist|optimization)",
     "digital marketing specialists", "markets a business online: website, search, social media, email and ads"),
    ("Customer marketing and advocacy manager", "customer-advocacy", r"customer (advocacy|reference|evidence|stories|marketing)|advocacy (manager|program|lead|specialist)|reference program|case stud(y|ies)",
     "customer marketing managers", "turns happy customers into case studies, references and speakers, and markets to existing customers"),
    ("Sponsorships manager", "sponsorships", r"^(?!.*\b(engineer|developer)\b).*((?<!visa )(?<!license )(?<!licence )(?<!dea )(?<!provide )(?<!offer )(?<!bin )sponsorships?\b(?! (eligible|available|required|not))|sports (partnerships|marketing)|athlete (partnerships|marketing|relations)|team partnerships)",
     "sponsorship managers", "sells or buys sponsorships of events, teams and athletes and makes sure both sides get what was promised"),
    ("Growth manager", "growth-manager", r"growth (manager|lead|marketing manager|strategist|operations|associate|specialist|director|pm)|head of growth|(vp|director),? (of )?growth",
     "growth managers", "looks for the fastest ways to grow users or revenue and tests them one after another"),
    ("Brand ambassador", "brand-ambassador", r"^(?!.*driver ambassador).*ambassador|\bbrand educators?\b|^(?:field |retail )?event marketers?\b|promoter|street team|"
     r"product demonstrator|demo specialist|in[- ]store (demo|promoter)",
     "brand ambassadors", "represents a brand in person, in stores, at events or on campus, and gets people to try it"),
    # sales
    ("Enterprise account executive", "enterprise-account-executive", r"enterprise (account executive|ae|sales|seller|account manager|account director|account representative)|strategic (account executive|enterprise|ae|sales executive)|named account executive|major accounts? (executive|manager)|global account executive|account executive.*\b(enterprise|strategic|majors?|named|global|large)\b",
     "enterprise account executives", "sells to the largest companies, where one deal can take months and involve dozens of people"),
    ("Mid-market account executive", "mid-market-account-executive", r"mid[- ]?market|midmarket",
     "mid-market account executives", "sells to medium-sized companies: deals bigger than small business, faster than enterprise"),
    ("SMB account executive", "smb-account-executive", r"\bsmb\b|\bsme\b|small (and|&) medium|small business|commercial account executive|account executive.*\b(commercial|startups?|emerging|corporate|scale|digital native)\b|startups? (account|sales)|emerging (enterprise|business)",
     "SMB account executives", "sells to small and medium businesses and startups, often many short deals a month"),
    ("Territory sales manager", "territory-sales", r"territory (sales|manager|account|representative|business|executive|lead)|sales territory|district sales",
     "territory sales managers", "owns sales in one geographic area: finds the customers there, visits them and hits the area’s target"),
    ("Inside sales representative", "inside-sales", r"inside sales|inbound sales|telesales|tele-?sales|phone sales|digital sales|virtual sales|online sales (representative|consultant)",
     "inside sales representatives", "sells by phone, video and email instead of visiting customers"),
    ("Field sales representative", "field-sales", r"field sales|outside sales|außendienst|terrain|door[- ]to[- ]door|direct sales|area sales (representative|executive|associate)",
     "field sales representatives", "sells in person: visits customers at their offices, shops or homes"),
    ("Channel sales manager", "channel-sales", r"channel (sales|account|partner|manager|development|director|lead|executive)|reseller|distribution (partner|channel|sales)|\bvar\b|\bmsp\b|\bgsi\b|\bisv\b|system integrators?|indirect (sales|channel)",
     "channel sales managers", "sells through partners such as resellers, distributors and consultancies, and helps them sell more"),
    ("Renewals manager", "renewals", r"renewal|retention (specialist|manager|representative|agent)|expansion (manager|specialist|account)|upsell",
     "renewals managers", "makes sure customers renew their contracts on time, and sells them more when it fits"),
    ("Key account manager", "key-account-manager", r"key account|strategic account (manager|director|lead|partner)|global account (manager|director|lead)|\bkam\b|major account manager|\bnational account",
     "key account managers", "looks after a handful of a company’s most important customers and grows the business with them"),
    ("Regional sales director", "regional-sales-director", r"regional (sales|vice president|vp|director|manager|sales director)|area (sales|vice president|vp|director)|\brvp\b|district (manager|director|sales)|regional general manager|zone (manager|director)",
     "regional sales directors", "leads the sales teams of a region and answers for its revenue"),
    ("Sales enablement manager", "sales-enablement", r"(sales|revenue|gtm|go-to-market|partner|seller|field|channel|commercial) enablement|sales (training|trainer|coach|readiness|productivity)",
     "sales enablement managers", "trains salespeople and gives them what they need to sell: playbooks, pitch decks, product training"),
    ("Proposal and capture manager", "proposal-manager", r"proposal (manager|writer|specialist|coordinator|lead|director|developer)|bid (manager|writer|coordinator|lead|desk)|\brfp\b|\brfi\b|capture (manager|director|lead|specialist)|(?<!bar )(?<!bud )\btender(?:s|ing)?\b",
     "proposal and capture managers", "writes and manages bids and proposals, often for government contracts, from the first sign of a deal to submission"),
    ("Sales coordinator and deal desk", "sales-coordinator", r"sales (coordinator|assistant|support|administrator|admin|operations associate|operations coordinator)|order (management|desk|administrator|entry|processing)|quote (specialist|desk)|deal desk",
     "sales coordinators and deal desk specialists", "handles the paperwork of selling: quotes, contracts, discounts, orders and the CRM"),
    ("Real estate and leasing agent", "real-estate-agent", r"real estate (agent|salesperson|broker|associate|advisor|consultant|sales)|realtor|estate agent|leasing (agent|"
     r"consultant|specialist|associate|professional)|property (consultant|advisor|sales)|home (advisor|consultant|specialist)|"
     r"\bshowing agents?\b",
     "real estate and leasing agents", "helps people buy, sell or rent homes and offices, shows properties and closes the deal"),
    ("Insurance agent", "insurance-agent", r"insurance (agent|sales (agent|representative|consultant|associate)|producer|broker|advisor|representative|consultant)|"
     r"licensed (insurance |life |health |p&c )?agent|supplemental (sales|insurance)|benefits (advisor|counselor|consultant)|life insurance (agent|advisor|sales)|"
     r"\b(?:insurance agency owners?|exclusive life specialists?|insurance sales producers?|insurance sales(?=\s*(?:$|/|&)))\b",
     "insurance agents", "helps people and businesses choose and buy insurance coverage"),
    ("Automotive sales consultant", "automotive-sales", r"(auto|car|vehicle|automotive|ev|dealership) (sales|advisor|consultant|specialist)|sales (consultant|advisor|specialist|associate),? (automotive|vehicle|ev)|showroom|test drive|owner advisor|vehicle (advisor|consultant)",
     "automotive sales consultants", "sells cars in a showroom or online, arranges test drives and hands over the keys"),
    ("Retail sales associate", "retail-sales-associate", r"(retail|store|seasonal|sales floor|shop|part[- ]time|full[- ]time|boutique|showroom) (sales )?(associate|"
     r"assistant(?! " + MANAGER_TITLE + r"\b)|advisor|team member|clerk)|sales associate|(?:sales|shop) assistant(?! " + MANAGER_TITLE + r"\b)|"
     r"sales advisor|retail (sales|specialist|consultant|expert)|store associate|"
     r"^(?!.*\b(?:marketing|wholesale|salon|hair|attorney|legal|lawyer|enterprise|b2b|manager|director|trainer)\b).*\b(?:brand representatives?|jd associates?|(?:sales|"
     r"retail|bridal) stylists?|stylists?(?= \(retail\))|beauty (?:sales|advis[oe]rs?|stylists?)|commission sales|wireless sales|firearms associates?|"
     r"gift (?:shop )?associates?)\b(?! (?:managers?|directors?|trainers?|leads?|executives?)\b)|"
     r"\bspecialty sales \(style\b|^key lead(?: m/w/d)?(?:$| - )",
     "retail sales associates", "helps customers in a store find what they need, takes payments and keeps the shelves in order"),
    ("VIP and institutional relationship manager", "vip-relationship", r"\bvip\b|institutional (sales|relationship|coverage|client|clients|business development|growth)|private client|prime (brokerage|services|sales)",
     "VIP and institutional relationship managers", "looks after the biggest clients of an exchange or bank, such as funds, firms and very active traders"),
    ("Partner manager", "partner-manager", r"partner (manager|management|development|success|account|lead|director|executive|sales)|partnerships? (manager|lead|director|associate|specialist|executive)|alliances? (manager|director|lead|partner)|channel partner|strategic partnerships|head of partnerships",
     "partner managers", "looks after a company’s partners, such as resellers, integrations and agencies, and grows the business done with them"),
    ("Value engineer and business value consultant", "value-engineer", r"value (engineer|engineering|consultant|advisor|realization|management|selling|strategist)|business value|value (and|&) (insights|strategy)",
     "value engineers", "works out in numbers what a product will save or earn a customer, to help close and renew deals"),
    ("Industry specialist and field CTO", "industry-specialist", r"industry (advisor|specialist|consultant|principal|lead|expert|strategist|director|solutions|cto|architect|executive)|field (cto|ciso|chief)",
     "industry specialists", "is the sales team’s expert in one industry or technology, who talks to customers as a peer"),
    ("Public sector sales", "public-sector-sales", r"^(?!.*\b(engineer|developer|architect|scientist)\b).*(public sector|\bsled\b|state (and|&) local|federal (sales|account|civilian|business|partner)|government (sales|account|business|partnerships)|civilian (agencies|sales|account)|higher education|\bk-?12\b|education (sales|account)|\bdod\b (account|sales)|national security (sales|account))",
     "public sector sales representatives", "sells to governments, schools, universities and public agencies, following their buying rules and tenders"),
    # customer service
    ("Call center representative", "call-center", r"call cent(er|re)|contact cent(er|re)|phone (support|agent|representative)|telephone (agent|operator)|inbound (call|agent)|customer care (agent|representative|officer|specialist|advisor|associate)|customer (service|support) (agent|representative|rep|associate|advisor)|\bcsr\b",
     "call center representatives", "answers customers’ calls and messages, solves their problems or passes them to the right team"),
    ("Customer experience manager", "customer-experience", r"customer experience|\bcx\b|client experience|member experience|guest experience|voice of (the )?customer|\bvoc\b|\bnps\b",
     "customer experience managers", "improves every contact a customer has with a company, from first visit to support, and measures how they feel about it", "nt"),
    ("Client services manager", "client-services", r"client (services?|relations|operations|care|onboarding|experience|support|solutions|delivery)|customer (operations|solutions) (manager|lead|specialist|associate)",
     "client services managers", "is the day-to-day contact for a company’s clients: handles requests, problems and changes to their service"),
    ("Customer support manager", "support-manager", r"(customer support|customer service|customer care|customer experience|cx|client support|player support|member support|user support|technical support|contact cent(er|re)|call cent(er|re)) (manager|lead|supervisor|director|team lead|team leader)|support (team lead|team leader|supervisor)|head of (support|customer support|customer service|customer care|cx|customer experience)\b|(vp|director),? (of )?(support|customer support|customer experience|cx|customer service)\b",
     "support managers", "leads a team of support agents: hiring, schedules, quality and response times"),
    ("Escalations and complaints specialist", "escalations", r"escalation|complaints?|customer (resolution|relations|advocate)|resolution (specialist|agent|manager)|appeals",
     "escalations specialists", "takes over the hardest customer cases and formal complaints and sees them through to a fix"),
    ("Customer education specialist", "customer-education", r"customer (education|training|enablement|academy|learning)|certification (manager|program|lead|specialist)|technical (trainer|instructor|training)|product (trainer|training|educator|education)|(?:product|software|customer|partner|platform|cloud) instructor|(customer|partner|user) educator",
     "customer education specialists", "teaches customers to use a product through courses, webinars, guides and certifications"),
    ("Professional services consultant", "professional-services", r"professional services|\bps\b (consultant|engineer|manager)|services (consultant|architect)|delivery (consultant|architect)|resident (solution|solutions) architect",
     "professional services consultants", "is paid by customers to set up, customize and integrate a product for them"),
    ("Customer success specialist", "customer-success-specialist", r"customer success (specialist|associate|representative|advisor|coordinator|analyst|operations|intern)|(associate|junior) customer success|digital customer success|scaled (customer success|cs)",
     "customer success specialists", "helps many smaller customers at once get value from a product, with emails, webinars and quick calls"),
    ("Chat and email support agent", "chat-support", r"(chat|email|live chat|messaging) (support|agent|specialist|representative|associate)|social media (support|agent|care|customer)|(customer( services?)?|client( success)?|user|player|merchant|member|seller|dealer|partner|driver|rider|courier|creator|host|guest|provider|product|technical|tech|platform|phone|online|billing|service (and|&)|speaking|level \d|tier \d) support|support (agent|representative|advisor)|^((senior|sr\.?|lead|junior|jr\.?|bilingual|advanced|remote|associate) )?support (associate|specialist)\b(?!.*\bliving\b)",
     "chat and email support agents", "answers customers in writing, by chat, email or social media, and solves their problem in one reply where possible", "nt"),
    ("Merchant and partner support", "merchant-support", r"(merchant|seller|vendor|partner|dealer|courier|rider|driver|host) (support|operations|success|onboarding|experience|care|services)|merchant (account|relationship) manager",
     "merchant support specialists", "helps the businesses that sell or deliver on a platform, such as shops, restaurants and drivers, with their accounts and problems", "nt"),
    # accounting, finance, banking and insurance
    ("Accounts payable specialist", "accounts-payable", r"accounts payable|\bap\b (specialist|clerk|analyst|accountant|lead|manager|coordinator|associate)|payables|procure[- ]to[- ]pay|invoice processing|expense (analyst|specialist|reporting|management)",
     "accounts payable specialists", "checks and pays the bills a company receives from its suppliers, on time and only once", "nt"),
    ("Accounts receivable and collections specialist", "accounts-receivable", r"accounts receivable|\bar\b (specialist|clerk|analyst|accountant|lead|manager|coordinator|associate)|receivables|collections\b|collection (specialist|analyst|agent|manager|officer)|debt collection|credit (and|&) collections|order[- ]to[- ]cash|\bo2c\b|cash application|dunning",
     "accounts receivable specialists", "sends invoices, matches the payments that come in and chases customers who pay late", "nt"),
    ("Billing specialist", "billing-specialist", r"billing|invoic",
     "billing specialists", "makes sure customers are billed the right amount, answers billing questions and fixes wrong invoices", "nt"),
    ("Revenue accountant", "revenue-accountant", r"revenue (accountant|accounting|recognition|operations accountant|assurance|controller)|rev ?rec\b|\basc 606\b|\bifrs 15\b",
     "revenue accountants", "decides when and how a company’s sales are counted as revenue under accounting rules, contract by contract", "nt"),
    ("Technical accounting and financial reporting", "financial-reporting", r"technical accounting|accounting (policy|research|standards)|sec reporting|external reporting|financial reporting|consolidation|statutory (reporting|accountant|accounting)|\bifrs\b|\bgaap\b",
     "financial reporting accountants", "prepares the official financial statements and applies the accounting rules to new and unusual deals", "nt"),
    ("Financial controller", "controller", r"(?<!flight )(?<!traffic )(?<!motor )(?<!game )(?<!air )(?<!power )(?<!battery )(?<!cell )(?<!project )\bcontroller\b|controllership|comptroller|chief accounting officer",
     "financial controllers", "runs a company’s accounting: the books, the monthly close, controls and the financial statements", "nt"),
    ("Cost accountant", "cost-accountant", r"cost (accountant|accounting|analyst|analysis|controller|modeling|model)|inventory accountant|plant accountant|manufacturing (accountant|finance)|product costing|\bfinops\b|cloud (cost|economics|financial)",
     "cost accountants", "works out what each product, factory or cloud service really costs, and where money is being wasted", "nt"),
    ("Fund accountant", "fund-accountant", r"fund (accountant|accounting|administrat|operations|controller|finance|reporting)|investment (accounting|operations)|portfolio (accounting|operations)",
     "fund accountants", "keeps the books of investment funds and calculates what each investor’s share is worth", "nt"),
    ("Bookkeeper and general ledger accountant", "bookkeeper", r"bookkeep|accounting (clerk|assistant|technician)|accounts (clerk|assistant)|ledger (clerk|specialist|accountant)|general ledger|\bgl\b (accountant|specialist|analyst)",
     "bookkeepers and general ledger accountants", "records every transaction in the books and keeps the accounts balanced and ready for the monthly close", "nt"),
    ("Senior and staff accountant", "senior-accountant", r"(senior|sr\.?|staff|general|corporate|lead|chief|intercompany|international|property|project|fixed assets?) accountant|accountant (i|ii|iii|1|2|3)\b|accounting (manager|supervisor|lead|specialist|analyst|associate)|assistant controller|\bcpa\b|chartered accountant|\bacca\b|\bcima\b",
     "senior and staff accountants", "does the core accounting work: journal entries, reconciliations, the monthly close and audit support", "nt"),
    ("Indirect tax and transfer pricing specialist", "indirect-tax", r"indirect tax|\bvat\b|\bgst\b|sales (and|&) use tax|sales tax|transfer pricing|tax (information reporting|withholding|technology|provision|operations|compliance)|\bfatca\b|\bcrs\b reporting|\bdac[78]\b|payroll tax|international tax",
     "indirect tax specialists", "handles the taxes beyond income tax, such as VAT and sales tax, and the prices one part of a company charges another", "nt"),
    ("Investment banking analyst", "investment-banking", r"investment bank|\bm&a\b (analyst|associate|advisor|lead|director|manager)|corporate finance (analyst|associate)|capital markets|\becm\b|\bdcm\b|leveraged finance|structured finance|debt (financing|capital markets)|securiti[sz]ation",
     "investment bankers", "helps companies raise money and buy or sell businesses: builds the financial models and prepares the deals", "nt"),
    ("Portfolio and investment manager", "portfolio-manager", r"(?<!enterprise )(?<!product )portfolio (manager|analyst|strateg|construction)|fund manager|investment (manager|officer|director|strategist|analyst|associate)|chief investment|allocator|multi[- ]asset",
     "portfolio managers", "decides which assets a fund buys and sells, and answers to investors for the returns", "nt"),
    ("Investor relations manager", "investor-relations", r"investor relations|\bir\b (manager|director|lead|associate|analyst|specialist)|shareholder (relations|communications)",
     "investor relations managers", "explains a company’s results and plans to its shareholders and analysts, and answers their questions"),
    ("Credit analyst", "credit-analyst", r"credit (analyst|risk|underwrit|officer|approval|review|research|investment|portfolio|strategy|policy|modeling|decisioning|manager|operations|analytics)|lending (analyst|strategy|risk)|loan (analyst|review)|counterparty (risk|credit)",
     "credit analysts", "decides whether a person or company is likely to repay a loan, and on what terms", "nt"),
    ("Risk manager", "risk-manager", r"(enterprise|operational|market|liquidity|model|third[- ]party|vendor|financial|investment|treasury|technology|non-financial|conduct|prudential|regulatory) risk|risk (manager|management|officer|lead|director|associate|analyst|specialist|strategy|operations|controls?|governance|partner|assessment|modeling)|chief risk|\berm\b",
     "risk managers", "finds what could cost a company money, such as market swings, defaults, outages or rule breaches, and sets limits and controls", "nt"),
    ("Fraud analyst", "fraud-analyst", r"fraud|chargeback|disputes? (analyst|specialist|operations|manager)|\bscams?\b|account takeover|anti[- ]abuse|payment (risk|abuse)",
     "fraud analysts", "spots and stops fraud: stolen cards, fake accounts, scams and abuse of promotions", "nt"),
    ("AML and KYC analyst", "aml-kyc", r"\baml\b|\bkyc\b|\bkyb\b|\bcdd\b|\bedd\b|anti[- ]money|money laundering|financial crimes?|fincrime|sanctions|transaction monitoring|\bbsa\b|\bmlro\b|\bamlo\b|\bctf\b|counter[- ]terrorist|customer due diligence",
     "AML and KYC analysts", "checks who customers are and watches their transactions for money laundering, sanctions breaches and other financial crime", "nt"),
    ("SOX and internal controls specialist", "internal-controls", r"\bsox\b|sarbanes|internal controls?|(financial|it|business) controls\b|\bicfr\b|control (testing|assurance|framework)|controls (testing|assurance|advisory|governance)",
     "internal controls specialists", "designs and tests the checks that stop errors and fraud in a company’s accounts, as the Sarbanes-Oxley law requires", "nt"),
    ("Actuary", "actuary", r"actuar",
     "actuaries", "uses statistics to price insurance and pensions and to work out how much money must be set aside for future claims"),
    ("Underwriter", "underwriter", r"underwrit",
     "underwriters", "decides whether to insure a person or business, or lend to them, and at what price"),
    ("Claims adjuster", "claims-adjuster", r"claims (adjuster|examiner|processor|specialist|analyst|handler|representative|associate|manager|operations|investigator|director|lead)|adjuster|loss adjust|subrogation",
     "claims adjusters", "investigates insurance claims, decides what is covered and agrees how much is paid", "nt"),
    ("Banking partnerships and operations", "banking-operations", r"banking (operations|partnerships|product|relations|services|as a service|infrastructure|compliance)|bank (partnerships|relations|relationships|operations|integrations)|sponsor bank|\bbaas\b|correspondent banking|deposit (operations|products?)|core banking|open banking",
     "banking operations specialists", "runs a company’s relationships and daily operations with its partner banks: accounts, deposits, transfers", "nt"),
    ("Bank teller", "bank-teller", r"(?<!story )(?<!fortune )\btellers?\b",
     "bank tellers", "handles customers’ cash, deposits, withdrawals and checks at a bank or credit union branch and balances the cash drawer", "nt"),
    ("Wealth management", "wealth-management", r"wealth|private (bank|banking|client|wealth)|high net worth|\bhnw\b|family office|trust (officer|administrator|services)|estate planning",
     "wealth managers", "manages and plans the money of wealthy people and families: investments, taxes, trusts and inheritance", "nt"),
    ("Mortgage loan officer", "mortgage-loan-officer", r"mortgage|loan (officer|processor|originator|closer|specialist|consultant|underwriter|servicing|operations|coordinator)|home lending|\bheloc\b|\bnmls\b",
     "mortgage loan officers", "helps people get a home loan: checks their finances, prepares the application and takes it to closing", "nt"),
    ("Finance manager", "finance-manager", r"finance (manager|director|lead|business partner|partner|associate|specialist|generalist|operations|analyst)|(head|vp|director|senior director),? (of )?finance|\bfp&a\b (manager|lead|director)|strategic finance|finance (&|and) (strategy|operations|accounting)",
     "finance managers", "runs the numbers for a business unit or a whole small company: budgets, forecasts, spending and reporting", "nt"),
    ("Procurement and spend analyst", "spend-analyst", r"spend (analyst|management|analytics|manager)|procurement (analyst|operations)|sourcing analyst|vendor management (analyst|office|specialist)|\bvmo\b|cost (reduction|optimization|savings)",
     "procurement and spend analysts", "analyzes what a company spends with its suppliers and finds where it can buy for less", "nt"),
    # legal, compliance and public sector
    ("Contract manager", "contract-manager", r"contracts? (manager|specialist|administrator|administration|negotiator|analyst|lead|director|coordinator|associate|management|officer|operations)|contracting (officer|specialist|manager)|subcontract|commercial contracts|contract (review|lifecycle)|\bclm\b",
     "contract managers", "drafts, negotiates and tracks a company’s contracts with customers and suppliers"),
    ("General counsel", "general-counsel", r"(?<!associate )(?<!assistant )general counsel|chief legal|head of legal\b(?! operations| engineering| ops)|legal director|director,? legal|(vp|vice president|svp),? (of )?legal|\bgc\b",
     "general counsels", "is a company’s top lawyer: leads the legal team and advises the CEO and board"),
    ("Commercial and product counsel", "commercial-counsel", r"(commercial|product|technology|transactions?|transactional|corporate|commercial transactions|sales|procurement|partnerships|ai|platform|marketing) (counsel|attorney|lawyer|legal)|counsel,?\s*(-|–)?\s*(commercial|product|technology|transactions?|corporate|sales|procurement|partnerships|ai|platform|marketing|go-to-market|gtm)\b",
     "commercial and product counsels", "negotiates customer and supplier contracts and advises product teams on the law before launch"),
    ("Employment lawyer", "employment-counsel", r"employment (counsel|lawyer|attorney|law|legal)|labou?r (counsel|lawyer|attorney|law)|counsel,?\s*(-|–)?\s*(employment|labor|labour|people)",
     "employment lawyers", "advises on employment law: hiring, contracts, firing, discrimination claims and staff in many countries"),
    ("Litigation", "litigation", r"litigat|disputes? (counsel|lawyer|resolution|attorney)|trial (attorney|lawyer|counsel)|investigations counsel|counsel,?\s*(-|–)?\s*(litigation|disputes|investigations|enforcement)|e-?discovery",
     "litigation lawyers and paralegals", "handles lawsuits and disputes: builds the case, manages outside law firms and tries to settle"),
    ("Intellectual property and patent specialist", "intellectual-property", r"patent|intellectual property|\bip\b (counsel|attorney|manager|paralegal|specialist|lawyer|strategy|licensing|legal)|trademark|copyright|licensing (counsel|attorney)|brand protection|anti-?counterfeit",
     "intellectual property specialists", "protects inventions, brands and content: files patents and trademarks and acts against copies"),
    ("Regulatory affairs specialist", "regulatory-affairs", r"regulatory (counsel|affairs|strategy|lawyer|attorney|manager|lead|director|specialist|associate|analyst|officer|engagement|relations|operations|intelligence|change|submissions?|cmc|program)|head of regulatory|(state|money transmitter|mtl) licens",
     "regulatory affairs specialists", "deals with the regulators that license a company and its products, and keeps it ahead of new rules", "nt"),
    ("Legal intern and trainee lawyer", "legal-intern", r"legal (intern|internship|trainee|fellow|apprentice)|law (student|intern|internship|fellow|clerk)|trainee (solicitor|lawyer|attorney)|summer associate|juris doctor|(privacy|product|policy) legal intern",
     "legal interns and trainee lawyers", "is a law student or new lawyer learning the work inside a legal team or law firm"),
    ("Corporate secretary and governance", "corporate-governance", r"corporate (secretary|governance|secretarial)|company secretary|\bentity (management|governance)|board (relations|governance|secretary)|subsidiary (governance|management)",
     "corporate governance specialists", "keeps a company’s legal entities in order: board meetings, minutes, filings and directors’ records"),
    ("Compliance officer", "compliance-officer", r"compliance (officer|manager|lead|director|associate|specialist|analyst|advisor|consultant|counsel|program|testing|monitoring|operations|partner|coordinator|executive|head)|chief compliance|head of compliance|\bcco\b|regulatory compliance",
     "compliance officers", "makes sure a company follows the laws and rules that apply to it, trains staff and reports problems to regulators", "nt"),
    ("Policy analyst", "policy-analyst", r"policy (analyst|associate|specialist|researcher|fellow|advisor|adviser|writer)|public policy (manager|lead|associate|analyst|director)|(ai|tech|technology|economic|trade|energy|health|climate|crypto|digital asset|payments|competition|content|product|satellite) policy (manager|lead|analyst|associate|specialist|advisor|director)",
     "policy analysts", "studies laws and proposed rules, writes the company’s position on them and prepares arguments for regulators", "nt"),
    ("Government contracts specialist", "government-contracts", r"government (contracts?|contracting|compliance|pricing|property)|federal (contracts?|contracting|acquisition|procurement|pricing)|contracting officer|\bdfars\b|\bdcaa\b|\bgsa\b (schedule|contracts?)|\bidiq\b|\bsbir\b|subcontracts? (administrator|manager|specialist)",
     "government contracts specialists", "handles the contracts a company signs with government agencies and the special rules that come with them"),
    ("Public administration and civil service", "public-administration", r"civil serv|public (administration|administrator|service|servant|works)|\bcity (manager|clerk|planner|administrator|council)|\bcounty (administrator|clerk|manager)|municipal|\btown (manager|clerk)|government (analyst|program|operations|services|official|administrator|officer)|legislative (aide|assistant|analyst|director)|congressional|\bsenate\b|parliament|ministry|embassy|consulate|diplomat|foreign (service|affairs)|\belections?\b",
     "public administrators and civil servants", "works for a public body, such as a city, ministry or agency, running its programs and services"),
    # people and recruiting
    ("HR business partner", "hr-business-partner", r"\bhrbp\b|hr business partner|human resources business partner|people (business )?partner|\bpbp\b|employee success partner|people (&|and) culture partner",
     "HR business partners", "is the HR adviser to one department’s leaders: org changes, performance, pay, difficult cases"),
    ("HR generalist", "hr-generalist", r"hr generalist|human resources generalist|people generalist|\bhr\b (specialist|associate|officer|advisor|adviser|representative|executive)|human resources (specialist|associate|officer|advisor|representative)|people (operations )?generalist|people (specialist|advisor|associate)",
     "HR generalists", "handles a bit of everything in HR: hiring paperwork, policies, employee questions, leave and benefits"),
    ("HR coordinator and assistant", "hr-coordinator", r"(hr|human resources|people|people operations|people ops) (coordinator|assistant|administrator|admin|associate|intern|internship|clerk)",
     "HR coordinators", "keeps HR paperwork moving: contracts, onboarding, employee files and HR systems; often a first job in HR"),
    ("People operations specialist", "people-operations", r"people operations|people ops|hr operations|hr ops|employee services|hr (service|shared services|service delivery)|people (services|support|systems)|employee (lifecycle|data|records)",
     "people operations specialists", "runs the processes of employment: onboarding, contract changes, HR data, leavers"),
    ("Employee relations specialist", "employee-relations", r"employee relations|labou?r relations|workplace investigat|\ber\b (specialist|investigator|partner|manager|consultant|lead)|industrial relations",
     "employee relations specialists", "handles complaints and conflicts at work: investigates, advises managers and keeps decisions fair and lawful"),
    ("HR director and HR manager", "hr-director", r"chief (people|human resources|hr|culture) officer|\bchro\b|head of (people|hr|human resources|people operations)\b|(vp|vice president|svp|director|senior director),? (of )?(people|hr|human resources|people operations|people (&|and) culture)\b|people director|hr director|hr manager|human resources manager|people (manager|lead)\b",
     "HR directors and HR managers", "leads a company’s HR: hiring plans, pay, policies, culture and the HR team"),
    ("HRIS and people analytics specialist", "hris", r"\bhris\b|\bhrms\b|hr (systems|technology|technologist|tech|information systems|data|analytics|reporting|applications)|people (systems|technology|tech|analytics|data|insights|science)|workforce (analytics|insights|reporting)|talent analytics|successfactors|\bukg\b",
     "HRIS and people analytics specialists", "runs the HR software and turns employee data into reports on headcount, hiring, pay and turnover"),
    ("Workforce management analyst", "workforce-management", r"workforce (management|manager|planner|planning|analyst|optimization|scheduling)|\bwfm\b|real[- ]time (analyst|adherence)|staffing (manager|analyst|coordinator|specialist)",
     "workforce management analysts", "forecasts how many people a support or operations team needs each hour and builds the schedules"),
    ("Instructional designer", "instructional-designer", r"instructional design|learning (experience )?designer|learning experience design|e-?learning|curriculum (designer|developer|design|development|writer)|course (developer|designer|creator|author|production)|training (developer|designer|content developer)",
     "instructional designers", "designs courses and training: what to teach, in what order, and how to check it was learned"),
    ("Recruiting coordinator", "recruiting-coordinator", r"recruit(ing|ment|er) (coordinator|assistant|administrator|associate|specialist|intern)|talent (acquisition )?(coordinator|assistant|associate)|interview (coordinator|scheduler|scheduling)|candidate (experience|coordinator|care|success)|hiring (coordinator|assistant)|\bta\b (coordinator|associate|specialist)",
     "recruiting coordinators", "schedules interviews, keeps candidates informed and keeps the hiring paperwork moving"),
    ("Sourcer", "sourcer", r"sourcer|talent sourc|sourcing (recruiter|partner)|talent (researcher|intelligence|scout)|headhunt",
     "sourcers", "searches for people who could fit a job, mostly ones not looking, and convinces them to talk to the recruiter"),
    ("Executive and business recruiter", "executive-recruiter", r"executive (recruiter|search|recruiting|talent|hiring)|leadership (recruiter|hiring|recruiting|talent)|recruiter,? (executive|leadership|go-to-market|gtm|sales|business|g&a|corporate)|(gtm|go-to-market|sales|business|g&a|corporate functions|finance|legal) recruiter",
     "executive and business recruiters", "hires senior leaders and people for sales, finance, legal and other business teams"),
    ("Recruiting operations specialist", "recruiting-operations", r"recruit(ing|ment) (operations|ops|systems|programs?|enablement|analytics|marketing|strategy)|talent (acquisition )?(operations|ops|systems|enablement|analytics|brand|strategy|marketing)|employer brand|\bats\b (administrator|specialist)",
     "recruiting operations specialists", "runs the systems, data and processes behind a recruiting team, and the employer brand"),
    ("University recruiter", "university-recruiter", r"university (recruit|relations|programs?|talent)|campus (recruit|programs?|relations|talent|hire|hiring)|early (career|careers|talent) (recruit|programs?|talent|partner)|emerging talent|graduate (recruit|programs?|talent)|intern(ship)? (program|programs|recruit)",
     "university recruiters", "hires students and new graduates: visits campuses, runs internship programs and graduate intakes"),
    ("Benefits specialist", "benefits-specialist", r"benefits (specialist|analyst|administrator|manager|lead|partner|coordinator|operations|director|consultant|program|advisor)|leave (of absence|administrator|specialist|management|coordinator)|wellbeing (manager|lead|program|specialist)|well-being (manager|lead|program)|wellness (manager|program|coordinator|specialist)|retirement (plan|benefits)|\b401\(?k\)?",
     "benefits specialists", "runs employee benefits such as health insurance, pensions and leave, and answers staff questions about them", "nt"),
    ("Employee experience manager", "employee-experience", r"employee (experience|engagement|programs|listening|success|journey)|people experience|culture (and|&) (engagement|experience|events)|culture (manager|lead|specialist|program|ambassador)|internal events|workplace experience",
     "employee experience managers", "makes working at a company better: onboarding, surveys, culture programs, events and the office experience", "nt"),
    ("Organizational development specialist", "organizational-development", r"organi[sz]ational (development|effectiveness|design|psycholog|learning|change)|\bod\b (partner|specialist|consultant|manager|lead)|talent (management|development|review|planning)|leadership (development|programs|coaching)|performance management|succession planning|career (development|framework|architecture)|job architecture|competenc(y|ies)|executive coach",
     "organizational development specialists", "designs how teams are structured and how people grow: leadership programs, performance reviews, career paths"),
    # operations, administration and facilities
    ("Buyer and purchasing agent", "buyer", r"(?<!media )\bbuyer\b|purchasing (agent|specialist|coordinator|manager|assistant|associate|analyst|lead|officer|clerk)|purchase (agent|specialist|coordinator|order)|\bpo\b (specialist|coordinator)|procurement (specialist|coordinator|associate|agent|officer|buyer)|commodity buyer",
     "buyers", "places orders with suppliers, gets quotes, negotiates price and delivery, and makes sure the goods arrive"),
    ("Strategic sourcing manager", "strategic-sourcing", r"strategic sourcing|sourcing (manager|specialist|lead|director|analyst|associate|strategist|engineer)|commodity (manager|lead|specialist|engineer)|category (manager|lead|specialist|director),? (procurement|sourcing|indirect|direct|it|hardware|compute|marketing|facilities|construction|services)|indirect procurement|direct procurement|global (sourcing|commodity)|supplier (manager|management|relationship|strategy)|global supply manager",
     "strategic sourcing managers", "chooses which suppliers a company buys from, negotiates long-term contracts and manages those suppliers"),
    ("Supplier quality and development engineer", "supplier-quality", r"supplier (quality|development|industrialization|readiness|engineer|engineering)|vendor quality|\bsqe\b|incoming (inspection|quality)|\bppap\b|\bapqp\b",
     "supplier quality engineers", "visits and audits suppliers so the parts they deliver meet the specification, and helps them fix their processes"),
    ("Office manager", "office-manager", r"(?<!back )office (manager|administrator|coordinator|assistant|operations|lead|services|experience|associate)|front office|office & (facilities|workplace)|workplace (coordinator|associate|assistant|specialist|operations|experience)",
     "office managers", "runs an office day to day: supplies, visitors, the space, events and the people who keep it working"),
    ("Receptionist", "receptionist", r"receptionist|front desk|\breception\b|welcome (desk|host|coordinator)|front of house|lobby (ambassador|host)",
     "receptionists", "welcomes visitors, answers the phone and keeps the front desk of an office, clinic or hotel running"),
    ("Administrative assistant", "administrative-assistant", r"administrative (assistant|associate|coordinator|specialist|support|officer|manager|professional)|"
     r"admin(istrative)? (assistant|associate|support|coordinator|specialist)|office assistant|clerical|team (assistant|coordinator|admin)|department(al)? (assistant|"
     r"administrator|coordinator)|personal assistant|virtual assistant|"
     r"^(?!.*\b(?:bagger|cashier|grocery|post office|non[- ]office)\b).*\b(?:office clerks?|general clerk (?:i{1,3}|[1-3]))\b",
     "administrative assistants", "keeps a team’s paperwork, calendars, travel and supplies in order"),
    ("Operations analyst and associate", "operations-analyst", r"^(?!.*#\s?\d).*(operations (analyst|analytics|associate|specialist|research)|ops (analyst|associate|specialist)|operational (analyst|analytics|planning))",
     "operations analysts and associates", "keeps a team’s daily processes running and finds, in the numbers, what to fix or automate"),
    ("Business continuity and emergency management", "business-continuity", r"business continuity|disaster recovery|\bbcp\b|\bbcm\b|operational resilience|crisis (management|manager|response|communications)|emergency (management|preparedness|response|manager|planner|operations)|continuity (planner|planning|manager)",
     "business continuity managers", "plans how a company keeps working through disasters, outages and crises, and runs the drills", "nt"),
    ("Facilities manager", "facilities-manager", r"facilit(y|ies) (manager|management|director|lead|supervisor|coordinator|specialist|operations|planner|planning|program|project|associate|services)|building (manager|operations|services)|site services|workplace (manager|operations|services|lead|director|strategy)|campus (operations|services|facilities)",
     "facilities managers", "looks after buildings and sites: maintenance, cleaning, security, energy, contractors and moves"),
    ("Corporate real estate manager", "real-estate", r"real estate|property (acquisition|development)|\blease (administrat|manager|analyst|negotiat)|\bleasing (manager|director|administrator|analyst)|site (selection|acquisition)|land (acquisition|agent|manager|development|rights)|right[- ]of[- ]way|\breit\b",
     "real estate managers", "finds, leases and buys the land and buildings a company needs, from offices to factories and data centers", "nt"),
    # Keep apartment staff out of community marketing (see ROLE_NOT below).
    ("Property manager", "property-manager", r"property (manager|management|operations|administrator|supervisor|coordinator|director)|(assistant )?resident manager|"
     r"leasing (manager|agent|consultant|specialist|director)|building manager|multifamily|tenant (relations|services|coordinator)|"
     r"^(?!.*\b(?:social media|social worker|digital|marketing|gaming|online|discord)\b).*\b(?:assist(?:ant)? community managers?|community association managers?|hoa managers?|"
     r"community managers?\b.*\b(?:apartments?|affordable|housing|tax credit|lihtc|hud|section 8|lease[- ]?up|residences?|residential|properties|condos?)|"
     r"(?:affordable housing|apartment|residential) community managers?)\b",
     "property managers", "runs apartment or office buildings for their owners: tenants, rent, repairs and budgets"),
    ("Travel coordinator", "travel-coordinator", r"travel (agent|coordinator|consultant|specialist|manager|advisor|counselor|operations|programs?|desk|booker|planner|lead)|corporate travel",
     "travel coordinators", "books and organizes business travel: flights, hotels, visas and changes when plans go wrong"),
    ("Supervisor", "supervisor", r"\bsupervisor\b|\bsupervising\b|shift (lead|leader|manager|coordinator)|crew (lead|leader|chief|supervisor)|foreman|forewoman|team leader",
     "supervisors", "leads a shift or a small team on the floor: assigns work, checks it and steps in when something goes wrong"),
    ("General manager", "general-manager", r"general manager|\bgm\b|managing director|business (unit|line) (lead|leader|head|manager|director)|\bp&l\b (owner|leader|lead)|country (manager|director|lead|head|general manager)|head of (country|region|business)\b|\bcity (manager|lead|launcher|general manager)|\bmarket (manager|lead|head|director|general manager)",
     "general managers", "runs a whole business unit, country or site and answers for its profit and loss"),
    ("Founder’s office and special projects", "founders-office", r"founder'?s office|office of the (ceo|founder|president|cto|cfo|coo|chairman)|special projects|special assistant|strategic projects|entrepreneur in residence|\beir\b|founder associate|founder in residence",
     "founder’s office staff", "works directly for a founder or CEO on whatever matters most this quarter, from launches to hiring to fundraising", "nt"),
    ("Program coordinator", "program-coordinator", r"program(me)? (coordinator|assistant|associate|administrator|officer)",
     "program coordinators", "organizes the day-to-day of a program, such as a grant, training or community scheme: schedules, people, paperwork"),
    ("Nonprofit, fundraising and grants", "fundraising-grants", r"fundrais|grants? (manager|officer|coordinator|writer|specialist|administrator|program|management|lead|associate|director)|grant writ|grantmaking|donor|philanthrop|major gifts|advancement (officer|director|associate|manager)|nonprofit|non-profit|social impact|\bimpact (manager|lead|program|investing)|foundation (program|officer|director|manager)",
     "fundraising and grants staff", "raises money for a cause or gives it away well: donors, grants, impact programs", "nt"),
    ("Procurement operations specialist", "procurement-operations", r"procure[- ]to[- ]pay|purchase (order|requisition)|procurement (operations|analyst|systems|coordinator|associate|specialist|officer|manager|lead|program|excellence)|purchasing (operations|coordinator|specialist|manager)",
     "procurement operations specialists", "runs the buying process day to day: requests, approvals, purchase orders and the procurement system", "nt"),
    # engineering, manufacturing and energy
    ("RF and wireless engineer", "rf-engineer", r"^(?!.*\b(account executive|sales|account manager|marketing)\b).*(\brf\b|radio frequency|antenna|wireless|microwave|\bmmwave\b|\bemc\b|\bemi\b|electromagnetic|\brfic\b|radar|phased array|\bsatcom\b)",
     "RF and wireless engineers", "designs the radio parts of devices and networks: antennas, transmitters, satellite links, radar"),
    ("Simulation engineer", "simulation-engineer", r"simulation|\bcfd\b|\bfea\b|\bfem\b|finite element|computational fluid|digital twin|modeling (and|&) simulation",
     "simulation engineers", "builds computer models of machines, vehicles or whole worlds to test designs before anything is built"),
    ("Propulsion engineer", "propulsion-engineer", r"propulsion|combustion|turbomachinery|turbopump|rocket engine|(injector|nozzle) (engineer|design)|\bthrust\b|\bengine (development|design|test|integration|systems|production)\b",
     "propulsion engineers", "designs, builds and tests the engines that push rockets, aircraft and ships"),
    ("Avionics engineer", "avionics", r"avionics|flight (computer|hardware|electronics)",
     "avionics engineers", "designs the electronics that fly an aircraft or rocket: computers, sensors, radios and wiring"),
    ("Structural engineer", "structural-engineer", r"structur(al|es) (engineer|engineering|analysis|analyst|design|designer|technician|test|lead|dynamics)|stress (engineer|analyst|analysis)|aerostructures|\bloads (engineer|and dynamics|& dynamics|analyst)|fatigue (and|&) fracture|damage tolerance",
     "structural engineers", "makes sure structures, from buildings to rocket bodies, are strong enough for every load they will meet"),
    ("Thermal and fluids engineer", "thermal-engineer", r"thermal|heat transfer|cooling (engineer|systems|design)|cryogenic|thermodynamic|fluids? (engineer|systems|design)|environmental control systems",
     "thermal and fluids engineers", "keeps machines at the right temperature and designs the systems that move liquids and gases through them"),
    ("Guidance, navigation and control engineer", "gnc-engineer", r"\bgnc\b|\bgn&c\b|guidance|navigation (engineer|systems|software|and control|& control)|flight controls?\b|attitude (determination|control)|state estimation|trajectory",
     "GNC engineers", "writes the algorithms that tell a rocket, aircraft or robot where it is and steer it where it should go"),
    ("Flight software engineer", "flight-software", r"flight software|\bfsw\b|on-?board software|spacecraft software|avionics software|safety[- ]critical software|\bdo-?178",
     "flight software engineers", "writes the software that runs on board rockets, satellites, drones and aircraft, where a bug can end a mission"),
    ("Launch and test operations", "launch-operations", r"launch (engineer|operations|pad|control|director|conductor|technician|integration|systems|support|readiness|and landing|& landing|team|infrastructure)|\bpad (technician|operations|engineer|systems)|test (stand|site|operations|conductor|director)|ground (systems|support equipment|operations engineer)|\bgse\b|recovery (operations|vessel|team|engineer)",
     "launch operations staff", "prepares rockets and hardware for tests and launches, runs the countdown and recovers what comes back"),
    ("Mission operations and flight controller", "mission-operations", r"mission (operations|operator|control|controller|specialist|manager|director|engineer|planner|planning|assurance|integration|lead|systems)|flight controller|spacecraft (operator|operations)|satellite (operations|operator)|ground (station|segment|control)|constellation (operations|management)|space operations|on[- ]orbit",
     "mission operations specialists", "flies satellites and spacecraft from the ground: plans each pass, sends commands and handles faults"),
    ("Automotive engineer", "automotive-engineer", r"vehicle dynamics|vehicle (safety|attribute) engineer|automotive (engineer|engineering|design|software|systems|electronics|grade|cybersecurity)|powertrain|drivetrain|chassis|\badas\b|\bnvh\b|homologation|crash(worthiness)?|body (in white|engineer|structures|exterior|interior)|steering|suspension|brak(e|ing) (system|engineer)|(interiors?|exteriors?|closures|trim) (engineer|design)",
     "automotive engineers", "designs and tests cars and trucks: the body, chassis, powertrain, safety systems and software"),
    ("Battery engineer", "battery-engineer", r"battery|batteries|battery cell|electrochem|energy storage|\bbms\b|lithium|anode|cathode|electrolyte|\bbess\b",
     "battery engineers", "designs, tests and manufactures batteries, from single cells to packs for cars and the power grid"),
    ("Power electronics engineer", "power-electronics", r"power electronics|inverter|converter|motor (control|drive|design|engineer)|electric (motor|machine|drive)s?|power conversion|\bdc-?dc\b|power (supply|supplies) (design|engineer)|power (delivery|integrity|stage|hardware|design)|gate driver|e-?machine|\btraction\b",
     "power electronics engineers", "designs the circuits that convert and control electric power, in chargers, motors, servers and satellites"),
    ("Power systems engineer", "power-systems", r"power systems|substation|transmission (line|engineer|planning|system)|distribution (engineer|planning|system)|\bgrid\b|protection (and|&) control|(relay|electrical|power system) protection|interconnection|high voltage|medium voltage|switchgear|electrical (power|distribution)|power (engineer|plant|generation|infrastructure|procurement|development|operations|projects?)|gas turbine|generator",
     "power systems engineers", "designs how electricity is generated and delivered to a site or a city: substations, lines, generators, the grid"),
    ("ASIC and chip design engineer", "asic-engineer", r"\basic\b|\brtl\b|chip (design|architect|lead|engineer|development)|silicon (design|engineer|architect|validation|bring[- ]up|lead)|physical design|\bvlsi\b|microarchitect|(cpu|gpu|soc|npu|accelerator) (design|architect|architecture)|\bsoc\b (design|architect|integration)|logic design|timing (engineer|closure)|\bdft\b|design for test|tapeout|\bpost[- ]silicon|\bpre[- ]silicon",
     "chip design engineers", "designs the logic and layout of computer chips, from processors to AI accelerators"),
    ("Design verification engineer", "design-verification", r"design verification|\bdv\b (engineer|lead|manager)|verification (engineer|lead|manager|architect)|\buvm\b|formal verification|emulation|\bsystemverilog\b",
     "design verification engineers", "tests a chip design in simulation before it is made, to catch bugs that would cost millions to fix in silicon"),
    ("FPGA engineer", "fpga-engineer", r"\bfpga\b|\bvhdl\b|\bverilog\b|programmable logic",
     "FPGA engineers", "designs logic for FPGAs, chips that can be reprogrammed after they are built, used in radios, satellites and trading"),
    ("Analog and mixed-signal engineer", "analog-engineer", r"analog|mixed[- ]signal|\brfic\b|\bserdes\b|\bpll\b|\bpmic\b|high[- ]speed (io|i/o|interface|design|link)|signal (chain|integrity)|\bsi/pi\b|power integrity",
     "analog and mixed-signal engineers", "designs the circuits where chips meet the real world: radio, power, sensors and high-speed links"),
    ("PCB design engineer", "pcb-engineer", r"\bpcb\b|\bpcba\b|board (design|layout|level|engineer|bring[- ]up)|layout (engineer|designer)|\becad\b|altium|schematic",
     "PCB designers", "lays out the printed circuit boards that hold a device’s electronics, and brings the first boards to life"),
    ("Electrical and electronics technician", "electrical-technician", r"electrical (technician|tech|assembl|installer|tester|inspector|apprentice|maintenance|lead|associate|specialist)|electro-?mechanical (technician|tech|assembl)|electronics? (technician|tech|assembler|assembly|repair|test technician)|\bsmt\b|soldering|solderer|rework technician|\bipc[- ]?(610|620|a-610|j-std)",
     "electrical and electronics technicians", "builds, wires, solders and tests electrical and electronic assemblies by hand", "nt"),
    ("Wire harness engineer and technician", "harness-engineer", r"(wire|wiring|cable|electrical) harness|harness (engineer|technician|design|integration|manufacturing|assembl|builder|fabricat|schematic)|harnessing|cable (design|engineer|engineering|assembly)|wiring (engineer|design)|interconnect (engineer|design)|connector (engineer|design)",
     "wire harness engineers and technicians", "designs and builds the bundles of cables and connectors that carry power and signals through a vehicle or machine"),
    ("Mechanical technician", "mechanical-technician", r"mechanical (technician|tech|assembl|associate|inspector|integration|fitter|specialist)|integration technician|vehicle integration technician|(propulsion|structures|engine|vehicle|fluids|mechanisms|valve) technician|electro-?mechanical technician",
     "mechanical technicians", "assembles, fits and tests mechanical hardware such as engines, valves and structures, working from drawings"),
    ("Controls and PLC engineer", "controls-engineer", r"\bplc\b|scada|controls (engineer|technician|specialist|integrator|lead|software|design|programmer)|automation (and|&) controls|industrial automation|\bhmi\b|\bdcs\b|instrumentation|\bi&c\b|robot programmer",
     "controls engineers", "programs the controllers that run factory lines, power plants and building systems"),
    ("Manufacturing engineer", "manufacturing-engineer", r"manufacturing (engineer|engineering|process|systems|integration|test engineer|development|technologist|lead|architect|ramp)|industrial engineer|production engineer|\bnpi\b|new product introduction|industriali[sz]ation|\bdfm\b|\bdfa\b|process engineer|yield (engineer|engineering)|\bmes\b",
     "manufacturing engineers", "designs how a product is built in the factory: the steps, tools, lines and checks, and keeps improving them"),
    ("Quality engineer", "quality-engineer", r"^(?!.*\b(software|sw|sdet|qa automation|test automation|data quality|ai)\b).*\b(quality (engineer|engineering|manager|director|systems|management|lead|specialist|operations|planner|analyst|auditor)|(manufacturing|production|hardware|process|component|launch|vehicle|materials|design|field|product|customer|incoming|supplier|cell|module|pack|weld) quality|\bqms\b|iso 9001|as9100|iatf|\bfmea\b|root cause|failure analysis|corrective action|\bcapa\b|\bmrb\b)",
     "quality engineers", "makes sure physical products are built to spec: sets the checks, investigates defects and fixes their causes"),
    ("Quality inspector", "quality-inspector", r"inspector|inspection|quality (control|technician|checker|tech\b)|\bqc\b|\bnde\b|\bndt\b|non[- ]destructive|\bcmm\b|dimensional|metrology|calibration (technician|specialist)|\bgd&t\b|first article",
     "quality inspectors", "measures and inspects parts and products, with gauges, scanners or X-rays, and stops the ones that are off"),
    ("Production supervisor and plant manager", "production-supervisor", r"production (supervisor|manager|lead|superintendent|director|team lead|leader|operations manager)|manufacturing (supervisor|manager|lead|director|team lead|leader)|(shift|line|area|cell|value stream|build|assembly) (supervisor|manager)|plant (manager|director|superintendent|operations|leader|lead)|factory (manager|director|operations|lead)",
     "production supervisors and plant managers", "runs a production shift, line or whole plant: people, output, quality and safety"),
    ("Production worker and machine operator", "production-worker", r"production (associate|operator|worker|technician|assistant|specialist|team member|crew|helper)|machine (operator|tender|setter|technician)|line (worker|operator|associate)|factory (worker|operator|associate|team member)|manufacturing (associate|operator|technician|specialist|assistant|team member|worker)|process (operator|technician)|(packaging|assembly|press|extrusion|molding|injection|plant|cell|equipment|furnace|kiln|coating|cnc|lift|crane|production) operator|general (labou?r|laborer|associate)|assembler|assembly (technician|associate|operator|worker|lead|specialist)",
     "production workers and machine operators", "builds products on a factory line: runs the machines, assembles parts and checks the work"),
    ("Production planner", "production-planner", r"(production|material|materials|master|supply|demand|inventory|build|manufacturing|factory|parts) (planner|planning|scheduler|scheduling|controller)|\bmrp\b|\bs&op\b|\bsiop\b|material control|materials? (manager|management|coordinator|specialist|analyst|lead|program|operations)",
     "production planners", "plans what a factory builds and when, and makes sure the materials are there in time"),
    ("Packaging engineer", "packaging-engineer", r"(?<!pricing and )(?<!pricing & )packaging (engineer|engineering|designer|technician|specialist|development|manager|lead|operations|operator|associate)|package (engineer|design|development)|advanced packaging",
     "packaging engineers", "designs packaging, from the box a product ships in to the package that protects a computer chip"),
    ("Tooling and molding engineer", "tooling-engineer", r"injection mold|\bmold(ing)?\b|\bmould(ing)?\b|(?<!developer )(?<!software )(?<!build )(?<!internal )(?<!dev )(?<!ai )(?<!operations )tooling (engineer|technician|designer|manager|lead|specialist|maker|coordinator)|tool (design|designer|maker|room)|die (design|maker|cast|casting)|toolmaker|\bstamping\b|\bcasting\b|\bforging\b|\bextrusion\b|\bfixture (design|engineer)",
     "tooling and molding engineers", "designs the molds, dies and fixtures used to make parts in large numbers"),
    ("Additive manufacturing engineer", "additive-manufacturing", r"additive|3d print|\bslm\b|\bdmls\b|powder bed|metal printing|rapid prototyp|prototyp(e|ing) (technician|engineer|shop|lab)|model shop",
     "additive manufacturing engineers", "makes parts with industrial 3D printers, from prototypes to rocket engine components"),
    ("Composites technician", "composites", r"composite|layup|laminat(or|ion)|fiberglass|carbon fiber|\bprepreg\b|\bautoclave\b",
     "composites technicians and engineers", "builds light, strong parts from carbon fiber and other composites, layer by layer, and cures them"),
    ("Semiconductor fab engineer", "semiconductor-fab", r"semiconductor|wafer|\bfab\b|\bfabs\b|lithograph|\betch\b|\bcvd\b|\bpvd\b|\bald\b|deposition|thin film|clean ?room|\bcmp\b|process integration|device (engineer|physics|integration)|\bmems\b",
     "semiconductor fab engineers", "runs and improves the processes that turn silicon wafers into chips in a clean room"),
    ("Drafter and CAD designer", "cad-designer", r"drafter|draft(sman|sperson|ing)|cad (designer|technician|drafter|operator|specialist|engineer|administrator|librarian)|\bbim\b|revit|autocad|solidworks|catia|creo\b|design (technician|drafter)|mechanical designer|electrical designer|piping designer",
     "drafters and CAD designers", "turns engineers’ designs into precise 3D models and drawings that a factory or builder can follow"),
    ("Mechanical design engineer", "mechanical-design", r"mechanical design|design engineer,? mechanical|mechanisms? (engineer|design)|product design engineer|actuat(or|ion) (engineer|design)|valve (engineer|design)|enclosure (engineer|design)|pressure vessel",
     "mechanical design engineers", "designs mechanical parts and mechanisms in CAD and sees them through prototypes and testing"),
    ("Fabrication technician", "fabrication-technician", r"fabricat(ion|or)|sheet ?metal|metal (fabricat|work|worker|shop)|machine shop|\bshop (technician|lead|supervisor|manager)|ironworker|boilermaker|structural steel|tube (bender|bending|fabricat)",
     "fabrication technicians", "cuts, bends, joins and finishes metal and other materials into parts and structures"),
    ("Robot operator", "robot-operator", r"robot (operator|technician|tester|trainer|pilot|handler|wrangler|fleet)|robotics (technician|operator|associate|test|field|fleet|specialist)|humanoid (robot )?(operator|technician|pilot|trainer)|teleoperat|tele-?op\b|data collect(ion|or) (operator|associate|specialist|technician|driver)",
     "robot operators", "runs, tests and teaches robots, often by remote control, to collect the data they learn from"),
    ("Autonomous vehicle operator", "av-operator", r"(?<!air )vehicle operator|test driver|safety driver|autonomous (vehicle|driving|truck|car) (operator|specialist|technician|driver|test)|\bav\b (operator|specialist|technician|test)|test operator|road test|remote (operator|assistance|guidance)",
     "autonomous vehicle operators", "rides in or remotely watches self-driving cars and trucks during tests and takes over when needed"),
    ("Drone engineer and operator", "drone", r"\bdrones?\b|\buas\b|\buav\b|\bsuas\b|unmanned|\bc-?uas\b|counter[- ]uas|air vehicle|\bevtol\b|rotorcraft|multicopter",
     "drone engineers and operators", "designs, builds or flies drones and other uncrewed aircraft"),
    ("Weapons and defense systems engineer", "defense-systems", r"weapons? (systems?|engineer|integration|development|test)|missile|munition|warhead|ordnance|interceptor|directed energy|hypersonic|ballistic|\bc4isr\b|\bisr\b|electronic warfare|combat systems|fire control|lethality|effector|counter[- ]drone|\bkinetic\b",
     "defense systems engineers", "designs and tests weapons and defense systems such as missiles, interceptors and electronic warfare"),
    ("Hardware program manager", "hardware-program-manager", r"hardware (program|product|project|technical program) (manager|lead)|\bnpi\b (program|project) manager|(product|program|project) manager,?\s*(-|–)?\s*(hardware|manufacturing|silicon|devices|mechanical|electrical)|engineering program manager|manufacturing program manager",
     "hardware program managers", "runs hardware projects from prototype to mass production, across engineering, suppliers and factories"),
    ("Construction project manager", "construction-manager", r"construction (project )?(manager|management|director|lead|engineer|coordinator|program|operations|quality|planner|scheduler|executive)|project (manager|engineer|director|executive),?\s*(-|–)?\s*(construction|data cent(er|re)|mep|electrical|mechanical|civil|facilities|infrastructure|capital projects|site)|capital projects|general contractor|owner'?s representative|commissioning (agent|manager|engineer|lead|authority)",
     "construction project managers", "plans and runs building projects: budget, schedule, contractors, permits and handover"),
    ("Cost estimator and project controls", "estimator", r"estimator|estimating|cost estimat|quantity surveyor|preconstruction|pre-construction|cost (engineer|planner|control|controller)|project controls?|\bevm\b|earned value|\bp6\b",
     "cost estimators", "works out what a project will cost before it starts and tracks cost and schedule while it runs"),
    ("Civil engineer", "civil-engineer", r"civil (engineer|engineering|design|designer|works|infrastructure|site)|bridge (?:engineer|design)|roadway (?:engineer|design)|\bresident engineer\b(?<!software resident engineer)(?<!operational resident engineer)(?!.*\b(?:electric\w*|mechanical|electromechanical|network|routing|switching|hvdc|kv|data cent(?:er|re)|marine|field service)\b)|geotechnical|geotech|transportation engineer|highway|traffic engineer|water resources|hydraulic engineer|municipal engineer|site (civil|development|engineer|design)|drainage|stormwater|earthwork|grading|survey(or|ing)\b|geomatics",
     "civil engineers", "designs roads, sites, foundations, drainage and water systems, and checks they are built right"),
    ("Environmental engineer and scientist", "environmental-engineer", r"environmental (engineer|engineering|scientist|science|specialist|consultant|compliance|permitting|manager|coordinator|analyst|technician|planner|protection|program|affairs|lead|director|management)|wastewater|water (treatment|quality|resources|rights|operator)|stormwater|remediation|hydrolog|hydrogeolog|ecolog|air (quality|permit|permitting)|\bnepa\b|\bceqa\b|permitting|biological (monitor|resources)|wildlife|conservation|natural resources",
     "environmental engineers and scientists", "protects air, water and land around a project: permits, studies, treatment systems and clean-up"),
    ("Fire protection and emergency response", "fire-protection", r"fire (protection|safety|alarm|sprinkler|fighter|marshal|suppression|prevention|inspector|engineer|life safety|captain|chief|department|rescue)|firefighter|life safety|emergency medical|\bemt\b|paramedic|rescue (technician|specialist|team)",
     "fire protection and emergency response staff", "prevents and fights fires and responds to emergencies on site: alarms, sprinklers, inspections, first aid"),
    ("Solar energy specialist", "solar", r"^(?!.*\b(?:phlebotom\w*|echo|imaging|nurse|rn|clinical|patient|solaris|solaria|solarwinds)\b).*(?:solar|photovoltaic|\bpv\b)",
     "solar energy specialists", "designs, builds or makes solar panels and solar power plants"),
    ("Oil and gas engineer", "oil-gas", r"^(?!.*\b(business development|account|sales|solutions)\b).*(oil (and|&) gas|petroleum|drilling|reservoir|\blng\b|upstream|downstream|refinery|refining|pipeline (engineer|operator|technician|integrity|inspector|construction)|offshore (platform|rig|engineer)|wellsite|natural gas|petrochemical|midstream|subsea)",
     "oil and gas engineers", "finds, produces, moves or refines oil and gas, on rigs, pipelines and plants"),
    ("EV charging specialist", "ev-charging", r"charging|chargers?\b|supercharger|charge point|\bv2g\b|\bevse\b",
     "EV charging specialists", "designs, installs and runs charging stations for electric cars and trucks"),
    ("Power plant operations", "power-plant-operator", r"power plant|plant operator|control room operator|reactor operator|substation (operator|technician|electrician)|grid operator|system operator|power (station|operations) (operator|technician)|turbine (operator|technician)|generation (operator|technician|operations)|utility (operator|technician|worker)",
     "power plant operators", "runs and maintains power plants and substations, often in shifts from a control room"),
    ("Geologist and mining engineer", "geologist-mining", r"geolog|geophysic|geoscien|geochem|mine (engineer|manager|surveyor|operations|planner|planning|geologist)|mining engineer|mineral|metallurg|exploration (geologist|manager|drilling)|quarry|seismic",
     "geologists and mining engineers", "studies rock and soil to find minerals, water or safe ground, and plans how mines are dug"),
    ("Defense and national security", "defense", r"defen[cs]e(?! center)|national security|\bdod\b|\bdow\b|military|intelligence community|\barmy\b|\bnavy\b|air force|space force|marine corps|\busmc\b|\bsocom\b|warfighter|munitions?|mission systems|command and control|\bnato\b|homeland|\bdhs\b",
     "people who work in defense and national security", "builds, sells or supports products for the armed forces and national security agencies; some roles need a clearance"),
    # skilled trades and construction
    ("Maintenance technician", "maintenance-technician", r"(facilit(y|ies)|building|plant|equipment|industrial|machine|fleet|property|site|apartment|hotel|general|preventive|preventative|on-call|line|production|launch|ground|pad) maintenance|maintenance (technician|mechanic|worker|tech|electrician|associate|specialist|supervisor|manager|lead|planner|engineer|coordinator|person|team)|millwright|handy(wo)?man|building (engineer|technician)|stationary engineer|\bcmms\b|reliability technician|facilit(y|ies) technician",
     "maintenance technicians", "keeps buildings, machines and equipment working: inspects, services and repairs them before and after they break"),
    ("Janitor and cleaner", "janitor-cleaner", r"janitor|custodian(?!.*\b(crypto|digital|asset|bank|qualified)\b)|custodial|cleaner|cleaning|housekeep|environmental services|"
     r"\bporter\b|sanitation|\bmaid\b|"
     r"\benvironmental svcs (?:workers?|wkrs?|techs?|aides?|attendants?)\b",
     "janitors and cleaners", "cleans and looks after offices, factories, hotels or homes and keeps them stocked and safe", "nt"),
    ("Electrician", "electrician", r"electrician|journeyman (electric|wireman)|wireman|\bjourneyman\b|master electrician|electrical apprentice|low voltage (technician|installer)|industrial electrician",
     "electricians", "installs, connects and repairs electrical wiring and equipment in buildings, factories and power sites"),
    ("Plumber and pipefitter", "plumber-pipefitter", r"plumb(er|ing)|pipe ?fitter|steamfitter|pipefitting|pipe (welder|fitter|installer)|sprinkler fitter|"
     r"\bpipe ?layers?\b",
     "plumbers and pipefitters", "installs and repairs pipes for water, gas, steam and process fluids"),
    ("HVAC technician", "hvac-technician", r"\bhvac|refrigeration|air conditioning|heating|chiller|\bboiler\b|building automation|\bbas\b (technician|specialist)|critical facilities technician|data cent(er|re) (facility|facilities|mechanical|critical) technician",
     "HVAC technicians", "installs and repairs heating, cooling and ventilation, from office buildings to data centers"),
    ("Welder", "welder", r"\bwelder|\bwelding\b|\bweld (technician|operator|inspector|support|lead|specialist)|\btig\b|\bmig\b|brazing|\bbrazer|orbital (tube )?weld|\bcwi\b",
     "welders", "joins metal parts by welding, from pipes and tanks to rocket structures, and checks each weld", "nt"),
    ("Machinist", "machinist", r"machinist|\bcnc\b|machining (technician|operator|lead|supervisor|specialist|manager)|lathe|milling|toolmaker|tool (and|&) die|\bedm\b|\bcam\b (programmer|engineer)|swiss (operator|machinist)",
     "machinists", "makes precise metal and plastic parts on lathes, mills and CNC machines from engineering drawings"),
    ("Automotive and diesel mechanic", "mechanic", r"mechanic\b|automotive (technician|service|repair|mechanic)|auto (technician|mechanic|service)|diesel|\b(vehicle|fleet|ev|car|truck|equipment|heavy equipment|mobile|bus|tire|collision|body ?shop) (service )?(technician|mechanic)\b|collision (repair|technician)|body (shop|repair|technician)|\bmobile service\b|\bservice (technician|tech)\b",
     "mechanics and service technicians", "diagnoses and repairs cars, trucks and machines, in a workshop or at the customer’s door"),
    ("Fiber and telecom technician", "fiber-technician", r"fiber (technician|splicer|installer|optic technician|tech|construction)|splic(er|ing)|telecom(munications)? (technician|installer|tech|field)|cable (technician|installer|splicer|puller)|lineman|line(worker| worker)|tower (technician|climber)|\bosp\b|outside plant|network infrastructure technician|structured cabling|\bcabling\b",
     "fiber and telecom technicians", "installs and splices the fiber and copper cables, towers and racks that carry internet and phone traffic"),
    ("Construction worker and equipment operator", "construction-laborer", r"laborer|labourer|general labor|construction (worker|laborer|labourer|helper|associate|crew|apprentice|technician|operator)|\bmason\b|masonry|concrete (finisher|worker|technician)|roofer|roofing|ironworker|scaffold|\briggers?\b|heavy equipment operator|equipment operator|excavat|demolition|glazier|insulator|flooring",
     "construction workers", "does the hands-on work on a building site: concrete, rigging, roofing, heavy equipment and more"),
    ("Construction superintendent", "superintendent", r"superintendent|construction (foreman|supervisor)|general foreman|field superintendent|\bmep\b (superintendent|coordinator|supervisor)",
     "construction superintendents", "runs a construction site day to day: crews, subcontractors, safety, quality and the schedule"),
    # logistics, warehouse and transport
    ("Aviation operations specialist", "aviation-operations", r"aviation (operations|specialist|safety|coordinator|manager|security|ground|services|program|operator)|airport|\bairfield|airspace|air (operations|traffic|cargo|charter)|flight (operations|dispatch(er)?|ops|scheduler|scheduling|planner|planning|attendant|crew)|cabin crew|ramp (agent|operations|lead|supervisor)|ground (handling|crew|handler)|\bfaa\b|aircraft (operations|dispatcher|scheduler|fueler|handler|marshal)|hangar|airworthiness",
     "aviation operations specialists", "keeps flights running on the ground: scheduling, dispatch, ramp work, airspace and safety rules", "nt"),
    ("Warehouse associate", "warehouse-associate", r"^(?!.*data warehouse).*warehouse|picker|packer|pick(er)? (and|&) pack|order (picker|selector|filler|fulfil?ment)|"
     r"\bstocker\b|loader|unloader|material(s)? handler|receiving (associate|clerk|specialist|lead|supervisor)|shipping (and|&) receiving|shipping (associate|clerk|"
     r"specialist|lead)|dock (worker|associate|lead)|fulfil?ment (associate|specialist|team member|operator|worker)|distribution (associate|center|centre|worker)|sortation|"
     r"sorter|parcel|package handler|inventory (associate|clerk|team member)|\boperations associate\b(?!.*barista).*#\s?\d|"
     r"^(?!.*\b(?:software|application|email|service delivery|screening|analyst|customer service|manager|planning|pharmacy|pharmacist|dispensary|"
     r"document management)\b).*\bfulfillment (?:associates?|team members?|operators?|workers?|specialists?|attendants?|staff)\b",
     "warehouse associates", "receives, stores, picks, packs and ships goods in a warehouse or distribution center", "nt"),
    ("Inventory specialist", "inventory-specialist", r"inventory (specialist|analyst|control|coordinator|manager|planner|clerk|accountant|lead|operations|management|associate|auditor|supervisor|program)|cycle count|stock (controller|control|manager)|parts (coordinator|specialist|clerk|manager|counter|associate|advisor|room)|material (control|controller|handler)|tool crib|asset (tracking|coordinator)",
     "inventory specialists", "keeps track of stock: counts it, finds what is missing and makes sure the records match the shelves"),
    ("Logistics coordinator", "logistics-coordinator", r"logistics (coordinator|specialist|associate|analyst|manager|lead|planner|operations|director|engineer|technician|supervisor|program|partner|operator|strategist)|traffic (coordinator|manager)|shipping (coordinator|specialist|manager|lead)|transportation (coordinator|manager|planner|analyst|specialist|lead|operations|director|program)|dangerous goods|hazmat|(global|inbound|outbound|reverse|international|field|mission|launch|site|hardware|spares?|service) logistics",
     "logistics coordinators", "arranges how goods move: books carriers, tracks shipments, handles paperwork and fixes delays"),
    ("Customs and trade compliance specialist", "customs-trade", r"customs|trade compliance|import (specialist|compliance|coordinator|operations|manager|analyst)|export (control|controls|compliance|specialist|coordinator|operations|manager|licens)|\bitar\b|\bear\b|tariff|classification (specialist|analyst)|global trade|trade (operations|counsel)",
     "customs and trade compliance specialists", "gets goods across borders legally: classifies them, files customs papers and checks export rules", "nt"),
    ("Freight and forwarding operations", "freight-forwarding", r"freight|forwarding|forwarder|\b3pl\b|\b4pl\b|ocean (operations|freight|products?|import|export)|air (freight|cargo|import|export)|carrier (relations|procurement|manager|operations|management|partner|development)|drayage|truckload|\bltl\b|\bftl\b|intermodal",
     "freight forwarding specialists", "books space on ships, planes and trucks for other companies’ goods and manages the shipment door to door", "nt"),
    ("Fleet manager", "fleet-manager", r"fleet (manager|management|operations|coordinator|supervisor|maintenance|specialist|lead|analyst|director|program|planning|planner|readiness|associate|services)|vehicle (operations|logistics|readiness|program) (specialist|manager|coordinator|associate|lead)|vehicle operations|motor pool|transport (manager|operations|coordinator|planner)",
     "fleet managers", "runs a company’s vehicles: buying, maintenance, drivers, fuel, safety and costs", "nt"),
    ("Delivery driver and courier", "delivery-driver", r"delivery (driver|associate|rider|courier|partner|helper|crew|operator|agent)|\bcourier\b|dasher|\bshoppers?\b|last[- ]mile|driver (helper|partner)|route (driver|sales)|package (driver|delivery)|messenger|van driver|cargo van|bike (courier|messenger)|food delivery|grocery delivery",
     "delivery drivers and couriers", "delivers parcels, groceries or meals to customers by van, car or bike", "nt"),
    ("Driver and chauffeur", "driver-chauffeur", r"(?<!device )(?<!kernel )(?<!growth )(?<!key )(?<!value )(?<!business )\bdrivers?\b(?! (monitoring|response|experience|assist|development|engineer|software|team|platform|growth|acquisition|support|operations|onboarding|engagement|product|pay|incentive|safety))|chauffeur|shuttle|bus (driver|operator)|transit (operator|driver)|rideshare|ride[- ]share|\btaxi|\bvalet\b|motor coach",
     "drivers and chauffeurs", "drives people or goods safely and on time: shuttles, executives, buses, deliveries", "nt"),
    ("Supply chain manager and planner", "supply-chain-planner", r"supply (chain )?(planner|planning|analyst|program|strategy|operations|manager|lead|specialist|engineer|risk|resilience|systems|coordinator|director|integration|architect)|demand (planner|planning|manager|analyst|forecast)|(supply|demand|inventory|network) planning|forecasting (analyst|manager|lead)|global supply|supply (&|and) demand|end[- ]to[- ]end supply",
     "supply chain managers and planners", "plans supply against demand so the right parts and products are in the right place at the right time"),
    # healthcare and science
    ("Quantum computing", "quantum", r"quantum",
     "quantum computing specialists", "builds quantum computers or writes the algorithms meant to run on them"),
    ("Nurse practitioner", "nurse-practitioner", r"nurse practitioner|\bnp\b|\baprn\b|advanced practice (provider|nurse|registered|clinician)|\bfnp\b|\bpmhnp\b|\bcrna\b|nurse anesthetist|nurse midwife|clinical nurse specialist",
     "nurse practitioners", "is an advanced nurse who examines, diagnoses and prescribes, more and more often by video", "nt"),
    ("Physician", "physician", r"physician(?! assistant)|\bmd\b|\bm\.d\.|doctor\b|hospitalist|psychiatrist|internist|pediatrician|cardiologist|radiologist|surgeon|"
     r"dermatologist|oncologist|anesthesiologist|neurologist|gastroenterologist|endocrinologist|ophthalmologist|rheumatologist|nephrologist|pulmonologist|urologist|"
     r"otolaryngologist|intensivist|neonatologist|hematologist|nocturnist|allergist|geriatrician|family medicine|internal medicine|emergency medicine|urgent care (physician|"
     r"provider|doctor)|general practitioner|"
     r"^(?!.*\b(?:nurse|rn|coordinator|assistant|recruiter|sales|instructor|professor)\b).*\b(?:gynecologists?|obstetricians?|physiatrists?)\b(?! (?:assistants?|nurses?|"
     r"office|clinic|techs?))",
     "physicians", "is a medical doctor: sees patients, diagnoses and treats them, in clinics, hospitals or online", "nt"),
    ("Physician assistant", "physician-assistant", r"physician assistant|physician associate|\bpa-c\b",
     "physician assistants", "examines, diagnoses and treats patients as part of a doctor-led team", "nt"),
    ("Pharmacist", "pharmacist", r"pharmacist|pharmd|clinical pharmacy|pharmacy (manager|director|operations|lead|supervisor|consultant|benefit|services)",
     "pharmacists", "checks and dispenses medicines, advises patients and doctors on them and runs the pharmacy", "nt"),
    ("Pharmacy technician", "pharmacy-technician", r"pharmacy (technician|tech|assistant|associate|clerk|intern)|\bcpht\b|compounding|dispensing",
     "pharmacy technicians", "prepares and packs prescriptions under a pharmacist’s supervision and helps patients with orders", "nt"),
    # 27 Nov 2026, roles added for their resume examples (each had 300 to 4,800 open postings in the full record that day)
    # CMA can also mean a medication aide or an accountant.
    ("Medical assistant", "medical-assistant", r"^(?!.*\b(?:instructor|faculty|professor|educator|program director)\b).*(?:medical (?:office )?assistants?\b|\bccmas?\b|"
     r"\bmed (?:assistants?|asst)\b|^(?!.*\b(?:medication|medicine aide|med aide|scribe|prior[- ]authorization|financial|accountant|finance|investment|certifications?|cfa|"
     r"audit|accountancy|compliance|supervisor|med tech|cna|cmt|qma|kma|caregiver|assisted living|memory care|accounting|cpa|construction|coordinator|manager)\b)"
     r"(?:cma\b(?!.*\b(?:nursing home|long[- ]term care|[1-9]p)\b)|.*\b(?:clinic|clinical|orthopedic|surgery|urgent care)\b.*\bcma\b))",
     "medical assistants", "takes patients’ vital signs and histories, helps doctors with exams and keeps a clinic’s schedule and records", "nt"),
    ("Patient care technician", "patient-care-technician", r"^(?!.*\b(?:patent|paralegal|docket\w*|trademark|instructor|educator|faculty)\b).*(?:patient care (?:technicians?|"
     r"techs?|technologists?)\b|\bpcts?\b|(?:hemo)?dialysis (?:technicians?|techs?|patient care)\b|\bccht\b|\bemergency (?:room|department) (?:technicians?|techs?)\b|"
     r"\ber (?:technicians?|techs?)\b|"
     r"\bcritical care tech(?:nician)?s?\b)",
     "patient care technicians", "cares for hospital and dialysis patients alongside nurses: vital signs, bathing, moving patients, blood draws and EKGs", "nt"),
    ("Home health aide", "home-health-aide", r"^(?!.*\b(?:therapist|therapy|patholog\w*|nurse|lpn|lvn|rn|supervisor|coordinator|manager|director|compliance|responsable|"
     r"scheduler|recruiter|instructor)\b).*(?:home health (?:aides?|assistants?|attendants?|caregivers?|care aides?|care workers?)|\bc?hhas?\b|home care (?:aides?|"
     r"assistants?|attendants?|workers?|providers?|caregivers?)|personal care (?:aides?|assistants?|attendants?|workers?)|in-?home (?:caregivers?|aides?|care (?:aides?|"
     r"workers?|providers?))|"
     r"\b(?:auxiliaires? de vie|aides? [aà] domicile)\b|^home support workers?\b)",
     "home health aides", "helps older, ill or disabled people at home with bathing, dressing, meals and reminders to take their medicines", "nt"),
    ("Physical and occupational therapist", "rehab-therapist", r"physical therap|physiotherap|\bdpt\b|occupational therap|speech(?:[- ](?:and[- ])?language)?[- ]?(?:therap|patholog)|\bslp\b|respiratory therap|rehab(ilitation)? (therapist|specialist|aide|technician)|athletic trainer|chiropract|exercise physiolog",
     "physical and occupational therapists", "helps people recover movement and everyday skills after injury, illness or surgery", "nt"),
    ("Mental health technician and counselor", "mental-health-counselor", r"mental health (technician|tech|worker|associate|counselor|specialist|clinician|professional|therapist|coach|advocate)|behavioral health (technician|tech|specialist|counselor|clinician|coach|associate|therapist)|psych(iatric)? (tech|technician|aide)|substance (use|abuse)|addiction|\blpc\b|\blmhc\b|\blcpc\b|licensed (professional |clinical |mental health )?counsel|crisis (counselor|specialist|line)|peer (support|specialist|recovery)|recovery coach",
     "mental health counselors and technicians", "supports people with mental health or addiction problems, through counseling, crisis help or care on a ward", "nt"),
    ("Care coordinator and case manager", "care-coordinator", r"(?<!customer )care (coordinator|manager|navigator|advocate|management|guide|team|specialist|partner|concierge|consultant)|case (manager|management|coordinator|worker)|patient (navigator|advocate|coordinator|care coordinator|liaison|experience|success|engagement|access|services|support|enrollment)|nurse navigator|utilization (review|management)|discharge planner|population health",
     "care coordinators and case managers", "guides patients through their care: appointments, insurance, follow-ups and the services they need", "nt"),
    ("Health coach and dietitian", "health-coach", r"health coach|dietitian|nutritionist|nutrition (coach|specialist|counselor)|wellness (coach|consultant|specialist|advisor)|diabetes (educator|coach)|lifestyle coach|weight (loss|management) coach",
     "health coaches and dietitians", "helps people change their eating, exercise and habits to manage weight or illness", "nt"),
    ("Medical coder and biller", "medical-coder", r"medical (coder|coding|billing|biller|records)|coding (specialist|auditor|analyst|manager)|revenue cycle|\brcm\b|charge (capture|entry|master)|prior authori[sz]ation|insurance verification|eligibility (specialist|verification)|health information (management|technician)|\bcpc\b|\bicd-?10\b|credentialing|payer (contracting|relations|enrollment)",
     "medical coders and billers", "turns doctors’ notes into the codes insurers pay on, sends the bills and follows up on denied claims", "nt"),
    ("Healthcare administrator", "healthcare-administrator", r"health(care)? (administrator|administration|services manager|program manager|operations manager)|practice (manager|administrator|operations)|clinic (manager|director|operations|administrator|coordinator|supervisor|lead)|hospital (administrator|operations|manager)|medical (office|practice) manager|healthcare operations|pharmacy operations",
     "healthcare administrators", "runs the business side of a clinic, practice or health service: staff, schedules, budgets and rules", "nt"),
    ("Medical director and chief medical officer", "medical-director", r"medical (director|officer|lead|advisor|monitor|reviewer|science director|expert|safety)|chief medical|clinical (director|chief)|chief (clinical|nursing|health) officer|associate medical director",
     "medical directors", "is the senior doctor who sets clinical standards and signs off on medical decisions at a health or biotech company", "nt"),
    ("Medical writer", "medical-writer", r"medical (writ|content|communications|information|editor|education)|scientific (writ|communications|content|editor)|regulatory (writ|medical writ)|clinical (writ|content)|health (writer|content|editor|communications)",
     "medical writers", "writes about medicine and science for doctors, regulators and patients: study reports, articles, training", "nt"),
    ("Clinical research coordinator", "clinical-research-coordinator", r"clinical (research|trial|study|studies) (coordinator|assistant|associate|monitor|specialist|manager|lead|scientist|nurse)|\bcrc\b|clinical trial (manager|lead|associate|administrator)|study (coordinator|manager|start[- ]up|lead)|\bctm\b|site (management|monitor|activation)|clinical (monitor|monitoring)|research nurse",
     "clinical research coordinators", "runs clinical trials day to day: enrolls patients, collects the data and keeps the study to protocol", "nt"),
    ("Medical science liaison", "medical-science-liaison", r"medical science liaison|\bmsl\b|medical affairs|field medical|scientific (liaison|affairs)|medical (information|education) (specialist|manager|lead)|key opinion leader",
     "medical science liaisons", "is a scientist who talks with doctors and researchers about a company’s medicines and the evidence behind them", "nt"),
    ("Public health and health economics", "public-health", r"public health|epidemiolog|global health|health (policy|equity|economist|economics|outcomes|services research)|\bheor\b|outcomes research|real[- ]world (evidence|data)|biosurveillance|disease (surveillance|control)|community health",
     "public health specialists", "studies the health of whole populations and what treatments are worth, to guide policy and prices", "nt"),
    ("Clinician and clinical informatics specialist", "clinical-informatics", r"clinician|clinical (informatics|quality|content|specialist|advisor|lead|excellence|governance|safety|reviewer|program manager|engagement|workflow)|informaticist|health informatics|nursing informatics|\bemr\b|\behr\b|epic (analyst|consultant|application|certified|systems)|cerner|\bhl7\b|\bfhir\b|interoperability",
     "clinicians and clinical informatics specialists", "brings clinical know-how into health technology: shapes the software doctors use and checks it is safe", "nt"),
    ("Research associate and lab technician", "lab-technician", r"research (associate|assistant|technician)|lab(oratory)? (associate|technician|assistant|specialist|manager|"
     r"operations|coordinator|tech|analyst|supervisor|support)|scientist (i|ii|iii|1|2|3)\b|associate scientist|staff scientist|senior scientist|principal scientist|bench scientist|"
     r"^(?!.*\b(?:education specialist|instructor|professor|faculty)\b).*\b(?:specimen (?:processors?|processing (?:specialists?|techs?|technicians?|assistants?)|"
     r"accessioners?)|(?:histo|cyto)(?:logy )?tech(?:nician|nologist)?s?|histology assistants?)\b",
     "research associates and lab technicians", "handles samples, runs tests or helps researchers carry out experiments and record results", "nt"),
    ("Bioinformatics scientist", "bioinformatics", r"bioinformat|computational (biolog|chemist|scientist|genomics)|genomic|biostatistic|systems biolog|\bomics\b|proteomic|transcriptomic|single[- ]cell|sequencing|\bngs\b|\bcrispr\b|gene (editing|therapy)|protein (design|engineering|science)|drug discovery|cheminformatic|structural biolog",
     "bioinformatics scientists", "analyzes biological data such as DNA, proteins and cells with code, to help find new medicines", "nt"),
    ("Chemist", "chemist", r"\bchemist\b|chemistry|analytical (chemist|scientist|development|sciences|method)|formulation|polymer|electrochemist|organic (chemist|synthesis)|synthetic chemist|materials chemist|spectroscop|chromatograph",
     "chemists", "makes and analyzes chemical compounds and materials, in a lab or on a computer", "nt"),
    ("Biologist", "biologist", r"biologist|biology|microbiolog|cell (biolog|culture|line)|molecular biolog|immunolog|virolog|genetic|neurobiolog|physiolog|zoolog|botan|ecologist|plant (biolog|scientist|breeder|breeding|pathologist)|entomolog|toxicolog|pharmacolog",
     "biologists", "studies living things, from cells and genes to animals and plants, usually through lab experiments", "nt"),
    ("Process development scientist", "process-development", r"process development|\bcmc\b|bioprocess|upstream (process|development|manufacturing)|downstream (process|development|manufacturing)|cell culture|fermentation|purification|formulation (scientist|development)|scale[- ]up|tech(nology)? transfer|\bmsat\b|biomanufacturing|\bgmp\b|cgmp|\bcqv\b",
     "process development scientists", "turns a lab recipe for a drug or material into a process that can make it reliably at scale", "nt"),
    ("PhD and doctorate", "phd", r"\bph\.?\s?d\b|doctoral|doctorate|post[- ]?doc|postdoctoral|post-doctoral",
     "PhD holders and candidates", "does research or advanced technical work that asks for a doctorate, mostly in AI, science and engineering"),
    ("Research program manager", "research-program-manager", r"research (program|project|operations|partnerships|strategy) (manager|lead|director|coordinator|specialist)|research program manager|(scientific|science) (program|project|operations|affairs|partnerships) (manager|lead|director)|\br&d\b (program|project) (manager|lead|director|coordinator)|lab (operations|program) manager",
     "research program managers", "runs research programs: plans, budgets, partners and the people and equipment the scientists need", "nt"),
    # education and training
    ("Professor and lecturer", "professor", r"professor|lecturer|faculty|adjunct|academic (director|staff|researcher)|teaching fellow|university (instructor|teacher)|tenure",
     "professors and lecturers", "teaches at a university or college and usually does research too"),
    ("Education program manager", "education-program-manager", r"(?<!nursing )(?<!clinical )(?<!rn )(?<!medical )(?<!patient )education (program|programs|manager|director|specialist|consultant|lead|coordinator|partnerships|outreach|strategy|operations|content|technologist)|\b(edtech|learning|academic|curriculum|school|stem|k-?12) (program|programs|partnerships|success|operations) (manager|lead|director|coordinator|specialist)|head of (education|learning|academics)\b",
     "education program managers", "runs learning programs for students, customers or the public: content, partners, schedules and results"),
    ("Corporate trainer", "corporate-trainer", r"\btrainer\b|training (specialist|manager|coordinator|lead|consultant|facilitator|officer|associate|program|partner|delivery|instructor|director|analyst)|facilitator|learning (and|&) development|\bl&d\b|learning (specialist|partner|consultant|manager|program|lead)|technical (instructor|trainer)",
     "corporate trainers", "teaches employees new skills and processes, in classrooms, workshops and online courses"),
    ("Preschool teacher", "preschool-teacher", r"^(?!.*\b(?:faculty|professor|lecturer|instructor)\b).*(?:(?:pre-?school|pre-?k\b(?!-?\d)|pre-?kindergarten|\bupk\b|early childhood|head start)\b.*\b(?:teachers?|educators?|teaching)\b|\b(?:teachers?|educators?)\b.*\b(?:pre-?school|pre-?k\b(?!-?\d)|pre-?kindergarten|\bupk\b|early childhood|head start)\b)",
     "preschool teachers", "teaches and cares for children under five before kindergarten: play, early reading and numbers, getting along with others", "nt"),
    ("Sports coach", "sports-coach", r"\b(?:" + COACH_SPORTS + r")\s+(?:(?:head|assistant|associate|position)\s+)?coach(?:es)?\b|\bcoach(?:es)?\b.*\b(?:" + COACH_SPORTS_ONLY + r")\b",
     "sports coaches", "trains athletes or a team in a sport: plans practices, teaches skills and tactics and leads the team in games", "nt"),
    # 2 Dec 2026: trades with thousands of open postings and no page of their own (counted on the live search that day: CNA 4,999,
    # CDL truck drivers 5,997, behavior technicians 3,624, social workers 3,120, respiratory therapists 2,099, phlebotomists 1,870, dental
    # assistants 1,537, substitute teachers 773). Instructors, faculty and recruiters of a trade are left out, as for medical assistants.
    ("Certified nursing assistant (CNA)", "certified-nursing-assistant", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\bno cna\b).*(?:\b(?:certified )?nurs(?:e|es|ing) (?:assistants?|asst\b|aides?)\b|\bc\.?n\.?a\.?s?\b|\bstnas?\b|\blnas?\b|\bgnas?\b|"
     r"state tested nurs)",
     "certified nursing assistants", "helps patients in nursing homes and hospitals with bathing, dressing, eating and moving, and takes vital signs under a nurse’s direction", "nt"),
    ("Phlebotomist", "phlebotomist", NOT_CLINICIAN + NOT_TEACHING + r".*(?:phlebotom\w*|venipunct\w*|\bspecimen collectors?\b)",
     "phlebotomists", "draws blood from patients and donors for tests, transfusions and research, and labels and handles the samples", "nt"),
    ("Respiratory therapist", "respiratory-therapist", NOT_CLINICIAN + NOT_TEACHING + r".*(?:respiratory (?:therapists?|therapy|care practitioners?|care therapists?)\b|\bresp\.? therapists?\b|\brrts?\b|\brcps?\b(?=.*\brespir))",
     "respiratory therapists", "treats patients who have trouble breathing: runs ventilators, gives breathing treatments and tests how well the lungs work", "nt"),
    ("Dental assistant", "dental-assistant", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:dentists?|hygienists?|office manager|front desk|receptionist|treatment coordinator|billing)\b).*(?:dental (?:assistants?|asst)\b|\b(?:rda|"
     r"cda|efda)s?\b(?=.*\b(?:dental|dentistry|orthodont\w*|oral|dds|dmd)\b)|^(?:rda|cda|efda)s?\b(?!.*\b(?:engineer|process|equipment|technician|operations|"
     r"nand|dram)\b)|expanded functions? dental|orthodontic (?:assistants?|technicians?)|dental (?:surgical|chairside|surgery) assistants?|"
     r"chairside assistants?|oral surgery assistants?)",
     "dental assistants", "prepares patients and instruments, hands the dentist tools during procedures, takes X-rays where allowed and keeps patient records", "nt"),
    ("Behavior technician (RBT)", "behavior-technician", r"^(?!(?=.*\b(?:bcba|bcaba|supervisor|director|manager|recruit\w*)\b)(?!.*\b(?:rbts?|registered behaviou?r)\b))(?!(?=.*behaviou?ral health (?:tech|"
     r"technician))(?!.*\b(?:rbts?|registered behaviou?r)\b)).*(?:\bregistered behaviou?r(?:al)? (?:technicians?|techs?)\b|\brbts?\b|\baba (?:therapists?|"
     r"technicians?|techs?|instructors?|providers?|interventionists?|tutors?)\b|(?<!health )\bbehaviou?r(?:al)? (?:technicians?|techs?|therapists?|"
     r"interventionists?|instructors?)\b)",
     "behavior technicians", "works one-on-one with children and adults with autism or other needs, carrying out applied behavior analysis (ABA) plans under a behavior analyst’s supervision", "nt"),
    ("Social worker", "social-worker", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\bsocial media\b).*(?:\bsocial workers?\b|\blcsw\b|\blicsw\b|\blmsw\b|\blisw\b|\blsw\b|\bmsw\b|\bsocial work\b)",
     "social workers", "helps people and families cope with illness, poverty, abuse or mental health problems and connects them to care, benefits and services", "nt"),
    ("Substitute teacher", "substitute-teacher", r"^(?!.*\b(?:custodian|custodial|bus|food|nutrition|cafeteria|nurse|secretary|clerk|maintenance|grounds)\b)(?!.*\b(?:aides?|paraprofessionals?|paras?|"
     r"assistants?|babysitter|tutor)\b(?!.*\bteachers?\b)).*(?:\bsubstitutes?\b(?=.*\b(?:teachers?|teaching|educators?|classroom|k-?12|preschool|"
     r"kindergarten|elementary|special education)\b)|\b(?:classroom|preschool|pre-?k|kindergarten|elementary) substitutes?\b|\bguest teachers?\b|"
     r"\bsupply teachers?\b|\bsub teachers?\b|\bteachers?\b.*\bsubstitutes?\b)",
     "substitute teachers", "teaches a class for a day or longer when the regular teacher is away, following the teacher’s lesson plans and school rules", "nt"),
    ("Truck driver (CDL)", "truck-driver", r"^(?!.*\bnon[- ]?cdl\b)(?!.*\bno cdl\b)(?!.*\b(?:dispatcher|dispatch|mechanic|technician|recruiter|recruiting|sales (?:representative|rep|manager|"
     r"associate|consultant)|manager|supervisor|instructor|trainer|planner|coordinator|analyst|engineer|forklift|yard (?:jockey|spotter|"
     r"hostler))\b).*(?:\bcdl\b|\bclass[- ]?(?:a|b)\b.*\bdrivers?\b|\bdrivers?\b.*\bclass[- ]?(?:a|b)\b|truck ?drivers?|tractor[- ]trailer|semi[- ]?truck|"
     r"\botr\b|over[- ]the[- ]road|line[- ]?haul|regional drivers?|flatbed|tanker (?:truck )?drivers?|dump truck|heavy truck|(?:local|regional|dedicated|"
     r"team|company) (?:truck |cdl )?drivers?\b.*\b(?:cdl|class)|(?:ready[- ]mix|mixer|roll[- ]off) (?:truck )?drivers?|garbage truck|refuse (?:truck )?drivers?)",
     "truck drivers", "drives a heavy truck or tractor-trailer with a commercial driver’s license, hauling freight locally, regionally or over the road", "nt"),
    # 2 Dec 2026, second part: more trades with thousands of open postings and no page of their own (live search that day: LPN 7,126,
    # restaurant servers 3,422, speech-language pathologists 2,978, radiologic technologists 2,527, veterinary technicians and assistants
    # 1,895, security officers 1,849, bartenders 1,797, dental hygienists 847).
    ("Licensed practical nurse (LPN)", "licensed-practical-nurse", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:lpn|lvn) to (?:rn|bsn)\b).*(?:\blicensed (?:practical|vocational) nurses?\b|\blpns?\b|\blvns?\b|\bpractical nurses?\b)",
     "licensed practical nurses", "gives basic nursing care under registered nurses and doctors: checks vital signs, gives medicines where the state allows, changes dressings and reports changes in patients", "nt"),
    ("Speech language pathologist (SLP)", "speech-language-pathologist", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:assistant|aide)\b(?!.*\bpatholog)).*(?:speech(?:\s*[-/&]?\s*(?:and\s+)?language)?[- ]?patholog\w*|speech(?:[- ]language)?[- ]?therapists?|"
     r"\bslps?\b(?!-?a\b)|\bccc-slp\b)",
     "speech-language pathologists", "assesses and treats problems with speech, language, voice, fluency and swallowing in children and adults", "nt"),
    ("Radiologic technologist (X-ray tech)", "radiologic-technologist", NOT_CLINICIAN + NOT_TEACHING + r"^(?!(?=.*\b(?:radiologists?|ultrasound|sonograph\w*|mri|nuclear|radiation therap\w*|dosimetr\w*)\b)(?!.*\b(?:x[- ]?ray|radiograph\w*|"
     r"radiolog\w* (?:technolog\w*|technician\w*|techs?))\b)).*(?:radiolog(?:ic|ical|y) (?:technologists?|technicians?|techs?)\b|"
     r"\bx[- ]?ray (?:technologists?|technicians?|techs?)\b|\brad techs?\b|\bradiographers?\b|\btechnologists?\b.*\bradiolog|\bmammograph\w* (?:technologists?|technicians?|techs?)\b)",
     "radiologic technologists", "takes X-rays and other medical images: positions patients, sets the equipment and keeps radiation doses as low as possible", "nt"),
    ("Veterinary technician and assistant", "veterinary-technician", NOT_CLINICIAN + NOT_TEACHING + r".*(?:veterinary (?:technicians?|technologists?|techs?|nurses?|assistants?)\b|\bvet (?:techs?|technicians?|assistants?|nurses?)\b|\b(?:cvt|lvt|"
     r"rvt)s?\b)",
     "veterinary technicians and assistants", "helps veterinarians care for animals: restrains and preps patients, takes samples and X-rays, assists in surgery and looks after animals in the clinic", "nt"),
    ("Dental hygienist", "dental-hygienist", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\bindustrial hygien)(?!.*\b(?:sleep|food|hand|occupational) hygien).*(?:\bdental hygienists?\b|\bhygienists?\b(?=.*\b(?:dental|dentistry|"
     r"ortho\w*|periodont\w*|dds|dmd)\b)|^hygienists?\b|\brdh\b)",
     "dental hygienists", "cleans teeth, checks patients’ gums and mouths for disease, takes X-rays and teaches patients how to care for their teeth", "nt"),
    ("Security guard and officer", "security-officer", r"^(?!.*\b(?:engineer|developer|analyst|architect|cyber|information (?:systems? )?security|it security|cloud|software|network|application|soc|recruiter|"
     r"sales|chief|isso|issm|personnel security|industrial security|program security|security clearance|clearance|data|"
     r"product)\b)(?!.*\bsocial security\b).*(?:\bsecurity (?:officers?|guards?|agents?|patrol|associates?|supervisors?|team members?)\b|\b(?:armed|"
     r"unarmed) security specialists?\b|\b(?:armed|unarmed|mobile patrol|campus|hospital|event) security\b|\bsecurity\b.*\b(?:officers?|guards?)\b)",
     "security guards and officers", "protects people and property: patrols, watches entrances and cameras, checks visitors and writes reports on what happens on shift", "nt"),
    ("Restaurant server", "restaurant-server", r"^(?!.*\b(?:sql|windows|linux|web|application|virtual|cloud|database|mail|file|dns|exchange|unix|ibm|dell|hp|game|minecraft|"
     r"discord)\s+servers?\b)(?!.*\bservers?[- ](?:side|administrator|admin|engineer|architect|support|technician|infrastructure|hardware|operations|build|"
     r"rack|room|platform|automation|virtualization|systems?|specialist|analyst|storage)\b)(?!.*\b(?:process server|engineer|developer|devops|sysadmin|it\b|"
     r"data cent(?:er|re)|network|technician|administrator|administration|storage|vmware|hardware|software|compute|manufacturing|"
     r"program manager)\b).*(?:\bservers?\b|\bwait(?:er|ress|staff)\b)",
     "restaurant servers", "takes orders, serves food and drinks, checks on guests and handles the bill at their tables", "nt"),
    ("Bartender", "bartender", r"^(?!.*\bbudtender\b).*(?:\bbar ?tenders?\b|\bbartending\b|\bbar[- ]?backs?\b|\bmixologists?\b)",
     "bartenders", "serves drinks or helps the bartender by keeping the bar clean and stocked", "nt"),
    # 2 Dec 2026, third part (live search that day: caregivers 4,063, cashiers 2,824, diagnostic medical sonographers 1,087, bus drivers
    # 974, surgical technologists 955, forklift operators 921, special education teachers 699, lifeguards 444).
    ("Cashier", "cashier", NOT_CASHIER + r"(?!.*\b(?:manager|supervisor|accountant|analyst|auditor|cash management|treasury|engineer|recruit\w*)\b).*(?:\bcashiers?\b|"
     r"\bcheckout (?:associates?|"
     r"clerks?|team members?)\b|\bfront[- ]end (?:associates?|cashiers?|clerks?)\b|\bcash office (?:associates?|clerks?)\b|\bcashier/|"
     r"\bself[- ]checkout (?:attendants?|associates?)\b|"
     r"\bstore checkers?\b)",
     "cashiers", "rings up purchases, takes payment, gives change and receipts and helps customers at the register"),
    ("Forklift operator", "forklift-operator", r"^(?!.*\b(?:technician|mechanic|instructor|trainer|sales|engineer|recruit\w*|manager)\b).*(?:\bforklift\b|\breach truck\b|\blift truck (?:operator|"
     r"driver)s?\b|\border picker\b|\bpit operator\b|\bpowered industrial truck\b)",
     "forklift operators", "moves materials around warehouses, plants and yards with forklifts and other powered industrial trucks, loading trucks and stocking racks", "nt"),
    ("Caregiver", "caregiver", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:rn|lpn|lvn|nurse|director|manager|coordinator|supervisor|scheduler|recruit\w*|trainer)\b).*(?:\bcare ?givers?\b|\bcompanion caregivers?\b|"
     r"\bpersonal care (?:assistants?|attendants?|aides?|workers?|specialists?)\b|\bresident assistants?\b(?=.*\b(?:assisted living|memory care|senior|care|alf|cna|"
     r"med tech)\b)|\bcompanions?\b(?=.*\b(?:senior|home care|in-?home|elderly)\b)|\bpersonal support workers?\b|\bpsws?\b|"
     r"\b(?:health ?care|resident care|continuing care) (?:assistants?|aides?)\b|\bresident care associates?\b|\bhealth care support workers?\b|^home support workers?\b|"
     r"^(?:(?:senior|bank|night|female|weekend|casual|part[- ]time|full[- ]time) )*care (?:assistants?|aides?)\b)",
     "caregivers", "helps people with daily needs such as washing, dressing, eating and getting around", "nt"),
    # Unqualified "Surgical Assistant" is common in dental practices too. Look for an operating room or a credential.
    ("Surgical technologist", "surgical-technologist", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|coordinator|supervisor)\b)(?!.*\bsocial worker\b).*(?:surgical (?:technologists?|technicians?|techs?)\b|\bscrub (?:techs?|"
     r"technicians?|technologists?)\b|\b(?:operating room|or) (?:technicians?|techs?)\b|\bcsts?\b(?=.*\b(?:surg\w*|operating room|or)\b)|"
     r"^(?!.*\b(?:dent\w*|oral|maxillofacial|periodont\w*|oms|omfs|orthodont\w*|implants?|physician|aprn|pa-c|veterinary|nurse|rn|med[- ]surg|training|front desk|academy)\b)"
     r"(?:.*\b(?:surg (?:techs?|technicians?|technologists?)|surgical (?:first assistants?|techn-cert))|"
     r"(?=.*\bsurgical assistants?\b).*\b(?:certified|cert|operating room|general surgery|first assistants?|first assist|cvor|transplant|csfa|lsa|csa))\b)",
     "surgical technologists", "helps the surgical team during operations and keeps instruments and the work area sterile", "nt"),
    ("Diagnostic medical sonographer", "sonographer", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:radiologist|physician|sales|clinical (?:applications|specialist)|manager|director|pricing|finance|data scientist|"
     r"instrument technician)\b).*(?:sonograph\w*|ultrasound (?:technologists?|technicians?|techs?)\b|\becho(?:cardiograph\w*)? (?:technologists?|techs?|"
     r"technicians?|sonographers?)\b|\bechocardiographers?\b|\bvascular (?:technologists?|sonographers?|techs?)\b|\btechnologist, ultrasound\b|\b(?:rdms|"
     r"rdcs|rvt)\b(?=.*\b(?:sonograph|ultrasound|echo|vascular)\w*))",
     "diagnostic medical sonographers", "uses ultrasound to make images of organs, blood vessels, the heart or a baby in the womb for doctors to read", "nt"),
    ("Bus driver", "bus-driver", r"^(?!.*\b(?:mechanic|technician|dispatcher|router|instructor|trainer|manager|supervisor|aide|monitor|"
     r"attendant)\b(?!.*\bdrivers?\b))(?!.*\bparty bus\b).*(?:\bschool bus (?:drivers?|operators?)\b|\bbus (?:drivers?|operators?)\b|"
     r"\bmotor ?coach (?:drivers?|operators?)\b|\btransit (?:bus )?(?:operators?|drivers?)\b|\bschool bus\b(?=.*\bdrivers?\b))",
     "bus drivers", "drives school, transit or charter buses on set routes, keeps passengers safe and checks the bus before each trip", "nt"),
    ("Special education teacher", "special-education-teacher", r"^(?!.*\b(?:director|coordinator|supervisor|professor|faculty|lecturer|psychologist|counselor|social worker|nurse|speech|occupational|"
     r"physical therap\w*|paraprofessional|para|aide|assistant|attorney|advocate)\b).*(?:\bspecial (?:education|ed\.?) (?:teachers?|teaching|instructors?)\b|"
     r"\bsped teachers?\b|\b(?:teachers?|teaching)\b.*\bspecial (?:education|ed\.?)\b|\bintervention specialists?\b|\bresource (?:room )?teachers?\b|"
     r"\bexceptional (?:student|children|education) (?:education )?teachers?\b|\bese teachers?\b|\bteachers?\b.*\bexceptional children\b|"
     r"\bteachers? of (?:the )?(?:deaf|visually impaired|blind)\b|\bautism (?:support )?teachers?\b)",
     "special education teachers", "teaches students with learning, emotional or physical disabilities, adapting lessons and following each student’s individualized education program (IEP)", "nt"),
    ("Lifeguard", "lifeguard", r"^(?!.*\b(?:manager|director|coordinator|engineer|technician|sales)\b).*(?:\blife ?guards?\b|\bpool (?:attendants?|guards?)\b|\bwaterfront (?:staff|"
     r"assistants?|lifeguards?)\b|\bswim (?:instructors?|coaches?) ?(?:/|and|&) ?life ?guards?\b)",
     "lifeguards", "watches swimmers at pools, beaches and water parks, enforces safety rules and rescues and gives first aid to people in trouble", "nt"),
    # hospitality and retail
    ("Barista", "barista", r"barista|\b(?:broista|brewr?ista)s?\b|coffee|café|\bcafe\b|espresso",
     "baristas", "makes coffee and drinks, serves customers and keeps the café clean and stocked"),
    ("Chef and cook", "chef-cook", r"\bchef\b|sous chef|chef de|\bcommis\b|culinary|\bcooks?\b|line cook|prep cook|pastry|\bbaker\b|bakery|kitchen (manager|lead|staff|porter|assistant|supervisor|associate|team member|helper|steward)|pizzaiolo|butcher",
     "chefs and cooks", "prepares and cooks food in restaurants, canteens and catering kitchens"),
    # Bare crew member is common in restaurants. Qualifiers also put crews on roads, lawns and aircraft.
    ("Food service worker", "food-service-worker", r"food (service|services|prep|preparation|handler|production) (worker|specialist|associate|assistant|team member|attendant|"
     r"aide|crew|lead|technician)|food services?\b|cafeteria|dining (services|room|associate|attendant|hall)|dishwasher|dish ?washer|kitchen (porter|assistant|helper|"
     r"associate|team member)|catering (assistant|associate|staff|attendant)|concession|micro[- ]?kitchen|pantry (associate|attendant|host)|"
     r"\b(?:food expedit[oe]rs?|(?:food|pizza) expo|pizza makers?|breakfast attendants?|carside specialists?|to[- ]go specialists?|panera bread associates?|"
     r"market grille clerks?|banquet captains?)\b|"
     r"\b(?:little caesars(?: pizza)?(?:\s*-\s*| )|(?:food|restaurant|kitchen|bistro|dunkin|wendy['’]s|qdoba|cinnabon|goodcents|cold stone creamery) )crew\b|"
     r"^(?!.*\b(?:flagger|traffic|cinemas?|theat(?:er|re)s?|public works|utilit\w*|road|aircraft|operations|removal|lawn|grounds?|trail|forestry|asphalt|"
     r"concrete|fence|demolition|transportation|parks|repair|pumps|construction|landscap\w*|maintenance|survey|tree|roofing|flight|conservation|cleaning|event|warehouse|"
     r"installation)\b)(?:(?:day|night) shift )?crew members?\b|"
     r"^(?:expo(?:\s*$|\s+- |\s*[/\(]|\s+food)|(?:foh|boh)(?:\s*$|/| (?:team|crew)\b))|\b(?:foh|boh)\b[) :&-]+(?:team member|staff|runner|support staff)|"
     r"\bteam members? (?:[-–] )?(?:front|back) of house\b|\b(?:front|back) of house (?:team|crew) members?\b",
     "food service workers", "helps prepare or serve meals or clean up after food service"),
    ("Hotel and guest services", "hotel-guest-services", r"^(?!.*\bmarket manager\b).*(hotel|front desk (agent|associate|manager|supervisor)|housekeep|guest (services|relations|experience|service) (agent|associate|specialist|manager|supervisor|representative|coordinator|lead|host)|concierge|bell(man|person|hop)|night audit|resort|lodging|hostel|reservations? (agent|specialist|manager|coordinator)|guest (host|ambassador))",
     "hotel and guest services staff", "looks after guests in hotels, resorts and residences: check-in, requests, rooms and reservations", "nt"),
    ("Casino and sports betting", "casino", r"casino|croupier|table games|slot (attendant|technician|machine)|poker dealer|gaming (floor|attendant|supervisor|compliance|license|licence|commission|regulat)|sportsbook|bookmaker|lottery|igaming|sports betting",
     "casino and sports betting staff", "works in casinos and betting companies: tables, odds, trading, customer support and gaming rules", "nt"),
    ("Store manager", "store-manager", r"(store|shop|boutique|showroom|outlet|branch|location|unit|department|retail|center|centre) (manager|director|leader|supervisor|lead|"
     r"operations manager)|assistant (store|shop|restaurant|retail|branch) manager|(store|shop|showroom|retail) management|key ?holder|keyholder|district (manager|leader)|"
     r"retail (operations|leader|leadership)|"
     r"^(?!.*\b(?:cold store|key lead (?:generation|generator|developer|engineer|architect|designer|analyst))\b).*\b(?:key (?:leads?|carriers?)|store team lead(?:er)?s?)\b",
     "store managers", "oversees a store or a shift and helps staff handle sales, stock and customer needs"),
    ("Grocery store associate", "grocery-associate", r"^(?!.*\b(marketing|account|sales)\b).*(grocery|supermarket|\bdeli\b|produce (associate|clerk|manager|team)|"
     r"meat (cutter|department)|bakery (associate|clerk)|liquor (store|associate)|convenience store|c-store|"
     r"\b(?:courtesy clerks?|delicatessen clerks?|cut fruit team members?|fast and fresh clerks?|beef shoppe|dairy (?:clerks?|associates?))\b)",
     "grocery store associates", "works in a grocery or liquor store: stocks shelves, serves at the counters and helps customers", "nt"),
    ("Visual merchandiser", "visual-merchandiser", r"visual merchandis|merchandiser|planogram|window dress|display (designer|specialist|coordinator)|store (design|planning|fixtures|layout)|merchandising (associate|specialist|coordinator|assistant|lead|manager|analyst|executive|planner)|allocation (analyst|specialist|manager)|assortment (planner|planning|manager|analyst)",
     "visual merchandisers", "decides what a store sells and how it is displayed, so customers find it and buy it"),
    ("Hair stylist", "hair-stylist", r"^(?!.*\b(?:3d|cg|cgi|games?|vfx|digital|animation|character|instructor|educator)\b).*(?:hair ?stylists?|hair (?:dressers?|designers?|artists?|colou?rists?|cutters?|professionals?|technicians?)|hairdressers?|cosmetologists?|salon (?:stylists?|professionals?|assistants?)|barbers?\s*/\s*stylists?|stylists?\s*/\s*barbers?|stylists?\b.*\b(?:salon|hair)\b|\b(?:salon|hair)\b.*\bstylists?)",
     "hair stylists", "cuts, colors and styles hair in a salon and builds a book of regular clients", "nt"),
    # crypto and markets
    ("Crypto custody and wallet specialist", "custody-wallets", r"custody|\bwallets?\b|safekeeping|key (ceremony|custody)|digital asset (operations|custody|safekeeping|services)|self[- ]custody",
     "custody and wallet specialists", "builds or runs the wallets and vaults that hold crypto assets safely for users and institutions"),
    ("Stablecoin and tokenization specialist", "stablecoins-tokenization", r"stablecoins?|tokeni[sz](ation|ed)|real[- ]world assets?|\brwa\b|digital (securities|bonds?)|\bcbdc\b|on-?chain (finance|assets|payments|credit|treasury)|tokenized (funds?|treasury|securities)|\busdc\b|\busdt\b",
     "stablecoin and tokenization specialists", "works on digital dollars and on putting real assets such as bonds and funds on a blockchain"),
    ("DeFi and protocol specialist", "defi", r"\bdefi\b|decentrali[sz]ed finance|\bdex\b|\bamm\b|liquidity (provider|mining|protocol|pools?)|yield (farming|strategist|protocol)|lending protocol|perpetuals?|\bperps\b|on-?chain (trading|analyst|research|data|analytics|markets|growth)|protocol (research|growth|economist|economics|specialist|analyst|strategist|lead|manager|partnerships|designer)|\bmev\b|\bdao\b",
     "DeFi specialists", "works on decentralized finance: trading, lending and other financial services run by smart contracts"),
    ("Crypto exchange operations", "exchange-operations", r"exchange (operations|ops|support|listing|listings|product|compliance|risk|surveillance|specialist|associate)|(token|asset|coin) (listing|listings|integration|review|onboarding)|listing (manager|specialist|operations|lead|analyst|coordinator)|market surveillance|trade surveillance|(spot|derivatives|futures|margin|options|otc|earn|launchpad|p2p) (operations|ops|specialist|associate)|crypto (operations|ops|specialist|analyst|associate)|digital asset (operations|specialist|analyst|associate)",
     "exchange operations specialists", "keeps a crypto exchange running: lists new tokens, watches trading for abuse, handles deposits and withdrawals"),
    ("Prediction markets", "prediction-markets", r"prediction markets?|event contracts?|forecasting markets?",
     "prediction markets staff", "works at an exchange where people trade on the outcome of events, such as elections, sports or the weather"),
    ("Market maker and liquidity manager", "market-maker", r"market[- ]?mak|liquidity (manager|management|provider|provision|analyst|lead|specialist|trader|operations|strategist|partnerships)|\botc\b (trader|desk|sales|trading|operations|associate|specialist)|execution (trader|services|desk)|prime (brokerage|services|broker)|institutional (trading|execution|liquidity)",
     "market makers and liquidity managers", "keeps buy and sell prices on an exchange so others can trade at any moment, and manages the risk of doing so"),
    # leadership
    ("Chief financial officer (CFO)", "cfo", r"^(?!.*\b(chief of staff|assistant|business partner)\b).*(chief financial officer|\bcfo\b|chief accounting officer|finance director|(vp|vice president|svp|evp|head|director),? (of )?(finance|financial planning|fp&a|accounting|treasury|tax)\b|group (cfo|finance director))",
     "chief financial officers and finance directors", "leads a company’s finance: accounts, budgets, cash, fundraising and talks with investors", "nt"),
    ("Chief operating officer (COO)", "coo", r"^(?!.*\b(assistant|business partner|chief of staff)\b).*(chief operating officer|\bcoo\b|chief (business|administrative|strategy|transformation) officer|\bcbo\b|(vp|vice president|svp|evp|head),? (of )?(operations|business operations|global operations|strategy and operations|strategy & operations)\b(?! (analytics|planning|research|engineering)))",
     "chief operating officers and operations leaders", "runs a company’s day-to-day operations and turns the CEO’s plans into results"),
    ("Sales leader and VP of sales", "vp-sales", r"(vp|vice president|svp|evp|avp|rvp|head|director|senior director|managing director),? (of )?(global |regional |enterprise |commercial |strategic |inside |field |channel |partner |public sector |international |americas |emea |apac |north america |worldwide |us |federal )?(sales|revenue|business development|partnerships|alliances|channels?)\b|chief revenue officer|chief sales officer|chief commercial officer|sales director|head of sales",
     "sales leaders", "leads a company’s or region’s sales organization and answers for the revenue number"),
    ("Director and VP of engineering", "vp-engineering", r"^(?!.*\b(assistant|chief of staff)\b).*((vp|vice president|svp|evp|head|director|senior director|managing director),? (of )?(software |hardware |platform |product |infrastructure |ai |ml |machine learning |security |data |systems |mechanical |electrical )?engineering\b|engineering director|director,? (\w+ )?engineering|senior engineering manager|head of (engineering|technology)\b|\bvpe\b)",
     "engineering directors and VPs", "leads several engineering teams and their managers, and decides how the organization builds"),
    # internships and programs
    ("Summer intern", "summer-intern", r"summer (intern|internship|analyst|associate|student|program|20\d\d)|(intern|internship|co-?op)\b.*\bsummer\b|\bsummer\b.*\b(intern|internship|co-?op)\b",
     "summer interns", "works at a company for one summer during studies, usually ten to twelve weeks, often with a job offer at the end"),
    ("Apprentice and trainee", "apprentice", r"apprentice|trainee|traineeship|\bcadet\b|learnership|ausbildung|\bazubi\b|duales studium|alternance|alternant|returnship|re-?entry program",
     "apprentices and trainees", "learns a trade or profession on the job, with pay and structured training, often alongside a school"),
    ("Fellowship and residency", "fellowship-residency", r"\bfellows?(hip)?\b|\bresidency\b|\bresident\b(?! (solution|solutions|manager|engineer|architect|support))|ai resident|scholar(ship)?\b|\bvisiting (researcher|scientist|scholar)",
     "fellows and residents", "joins a fixed-term program, often in research or public service, to work on real projects with mentors"),
    # languages
    ("Arabic speaking", "arabic-speaking", r"\barabic\b",
     "Arabic speakers", "works in Arabic: the posting asks for the language or names it as a plus"),
    ("Polish speaking", "polish-speaking", r"\bpolish\b|\bpolski",
     "Polish speakers", "works in Polish: the posting asks for the language or names it as a plus"),
    ("Turkish speaking", "turkish-speaking", r"\bturkish\b|t[uü]rk[cç]e",
     "Turkish speakers", "works in Turkish: the posting asks for the language or names it as a plus"),
    ("Russian speaking", "russian-speaking", r"\brussian\b|русск",
     "Russian speakers", "works in Russian: the posting asks for the language or names it as a plus"),
    ("Hebrew speaking", "hebrew-speaking", r"\bhebrew\b",
     "Hebrew speakers", "works in Hebrew: the posting asks for the language or names it as a plus"),
    ("Thai speaking", "thai-speaking", r"\bthai\b",
     "Thai speakers", "works in Thai: the posting asks for the language or names it as a plus"),
    ("Vietnamese speaking", "vietnamese-speaking", r"\bvietnamese\b",
     "Vietnamese speakers", "works in Vietnamese: the posting asks for the language or names it as a plus"),
    ("Indonesian and Malay speaking", "indonesian-speaking", r"\bindonesian\b|\bbahasa\b|\bmalay\b",
     "Indonesian and Malay speakers", "works in Indonesian or Malay: the posting asks for the language or names it as a plus"),
    ("Nordic languages speaking", "nordic-speaking", r"\bnordic languages?\b|\bswedish\b|\bnorwegian\b|\bdanish\b|\bfinnish\b|\bicelandic\b",
     "speakers of Nordic languages", "works in Swedish, Norwegian, Danish, Finnish or Icelandic: the posting asks for the language or names it as a plus"),
    ("Ukrainian speaking", "ukrainian-speaking", r"\bukrainian\b",
     "Ukrainian speakers", "works in Ukrainian: the posting asks for the language or names it as a plus"),
    ("Filipino speaking", "filipino-speaking", r"\btagalog\b|\bfilipino\b",
     "Filipino speakers", "works in Filipino (Tagalog): the posting asks for the language or names it as a plus"),
    ("Central and Eastern European languages", "cee-speaking", r"\bczech\b|\bslovak(?:ian)?\b|\bhungarian\b|\bromanian\b|\bbulgarian\b|\bcroatian\b|\bserbian\b|\bsloven(?:e|ian)\b|\bestonian\b|\blatvian\b|\blithuanian\b",
     "speakers of Central and Eastern European languages", "works in a language of Central or Eastern Europe, such as Czech, Romanian or Hungarian: the posting asks for the language or names it as a plus"),
    # 2 Dec 2026, fourth part (live search that day: restaurant hosts 1,874, patient access 1,792, EMTs and paramedics 1,640, assemblers
    # 1,601, dishwashers 1,468, stockers 889, carpenters 740, sterile processing technicians 502).
    ("EMT and paramedic", "emt-paramedic", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:instructor|educator|faculty|professor|manager|director|coordinator|supervisor|recruit\w*|billing|coder|dispatcher|sales)\b).*(?:\bparamedics?\b|\bemts?\b|\bemt-?[bpi]\b|\baemts?\b|\badvanced emt\b|\bemergency medical technicians?\b|\bemergency medical services? (?:technicians?|providers?)\b)",
     "EMTs and paramedics", "answers 911 and transfer calls, checks and treats sick or injured people on scene and on the way, and hands them over at the hospital", "nt"),
    ("Restaurant host", "restaurant-host", r"^(?!.*\b(?:home provider|podcast|event host\w*|party host|birthday|radio|tv|television|show|talk|webinar|live ?stream\w*|server host|hosting|hosted|engineer|developer|sales|recruit\w*|manager|director|community|ambassador|games?|casino|cruise|tour|on[- ]?air|producer|postdoc\w*|fellow|scientist|research\w*|microbiom\w*|campus|welcome|vip|museum|escape room|spa|patient|valet|luggage|passenger|airport|information desk|hms ?host|on[- ]?camera|content creator|social media|video|tiktok|gallery|streaming|defense|pathogen|microbe|immun\w*|biolog\w*|animal|shelter|foster|homestay)\b).*(?:\bhost(?:ess|esses|s)?\b(?!-\w)(?!\s*(?:family|families|home|site|agency|organization|company|institution|country|city))|\bhost/ess\b|\bgreeters?\b(?=.*\b(?:restaurant|dining|grill|bar|cafe|kitchen|bistro|tavern|steakhouse)\b))",
     "restaurant hosts", "greets guests, manages the wait list and reservations, seats parties and keeps the dining room flowing", "nt"),
    ("Patient access representative", "patient-access-representative", r"^(?!.*\b(?:title|vehicle|motor|dmv|manager|director|supervisor|team lead|lead|educator|trainer|"
     r"analyst|engineer|recruit\w*|nurse|rn|pharmacy|scheduler only)\b).*(?:\bpatient access (?:services? |acute |flex |ed )?(?:registrars?|representatives?|reps?|"
     r"specialists?|coordinators?|navigators?|associates?|clerks?|agents?|intake)\b|\bpatient (?:registration|service|services) (?:representatives?|reps?|specialists?|specs?|"
     r"clerks?|associates?|coordinators?)\b|\b(?:hospital |ed |emergency department )?registration (?:specialists?|representatives?|reps?|clerks?|associates?)\b|"
     r"\badmitting (?:representatives?|clerks?|specialists?|registrars?)\b|\bpatient registrars?\b|\bpsrs?\b(?=.*\bpatient\b)|"
     r"\bmedical support assistants?\b|\baccess services? (?:reps?|representatives?)\b)",
     "patient access representatives", "registers patients, checks insurance, collects copays and consent forms and schedules visits at hospitals and clinics", "nt"),
    ("Assembler", "assembler", r"^(?!.*\b(?:engineer|engineering|supervisor|manager|director|inspector|planner|scheduler|recruit\w*|sales|software|data|code|line lead)\b).*(?:\bassemblers?\b|\bassembly (?:technicians?|techs?|operators?|workers?|associates?|team members?|line workers?|mechanics?)\b|\b(?:general|production|electrical|mechanical|electronics?|cable|final) assembly\b)",
     "assemblers", "puts together parts, wiring and products on a production line or bench, following drawings and checking the work", "nt"),
    ("Stocker", "stocker", r"^(?!.*\b(?:trading|trader|drywall|sheetrock|lumber yard|broker|equity|engineer|developer|manager|director|supervisor|analyst|investor|options|"
     r"stock ?based|stock ?plan|stock ?admin\w*|stockholder|livestock|footage|photo|recruit\w*)\b).*(?:\bstockers?\b|\bstock (?:associates?|clerks?|crew|team members?|"
     r"unloaders?|workers?)\b|\boverni(?:ght|te) stock\b|\bmerchandise processors?\b|\breplenishment associates?\b|\bshelf stockers?\b|"
     r"^(?!.*\b(?:sales|call|contact|customer|agent|support|insurance|representative|center|centre)\b).*\b(?:inbound \(?stocking|(?:overnight|"
     r"(?:\d{1,2} ?)?am) inbound(?=\s*(?:$|\(t\d+\))))\b)",
     "stockers", "unloads deliveries, fills shelves, rotates stock and keeps store aisles and backrooms in order", "nt"),
    ("Dishwasher", "dishwasher", r"^(?!.*\b(?:engineer|technician|repair|service tech|sales|manager|appliance|installer)\b).*(?:\bdish ?washers?\b|\bdish(?:room| room) (?:clerks?|attendants?|workers?)\b|\bkitchen stewards?\b|\bstewards?\s*[/(]\s*dish\w*|\bdish\w*\s*[/&]\s*(?:kitchen )?stewards?\b|\bpot ?washers?\b|\blavaplatos\b)",
     "dishwashers", "washes and sanitizes dishes, pots and utensils, keeps the dish area clean and helps the kitchen stay supplied", "nt"),
    ("Carpenter", "carpenter", r"^(?!.*\b(?:website|designer|engineer|estimator|project manager|superintendent|instructor|recruit\w*|sales|internship)\b).*(?:\bcarpenters?\b|\bcarpentry (?:technicians?|workers?|helpers?|apprentices?|mechanics?)\b|\bframers?\b(?=.*\b(?:construction|carpent\w*|house|residential|wood|framing)\b)|\bfinish carpenters?\b|\bformwork\b)",
     "carpenters", "builds, installs and repairs wood and metal frames, forms, floors, doors, cabinets and trim on construction sites and in buildings", "nt"),
    ("Sterile processing technician", "sterile-processing-technician", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:account specialist|sales|educator|engineer|manager|director|supervisor|coordinator|pharmacy|compounding|cleanroom technician)\b).*(?:\bsterile processing (?:technicians?|techs?|technologists?|associates?|specialists?|aides?)\b|\bcentral (?:sterile|service|supply|processing) (?:technicians?|techs?)\b|\bspd (?:technicians?|techs?)\b|\b(?:certified )?sterile processing\b(?=.*\b(?:tech\w*)\b)|\bmedical supply technicians?\b(?=.*\bsterile\b)|\bcs/sterile\b|\bsterile process(?:ing|or)? (?:tech\w*|technologists?)\b|\bcentral sterile (?:processing |supply )?(?:technicians?|techs?|workers?)\b|\bsterilization techs?\b|\b(?:processing|instrument) tech\w*\b(?=.*\bsterile processing\b)|\btech\w*\b(?=.*\bcentral sterile processing\b))",
     "sterile processing technicians", "cleans, inspects, packages and sterilizes surgical instruments and equipment so they are ready and safe for each case", "nt"),
    # 2 Dec 2026, fifth part (live search that day: PTAs 2,658, housekeepers 2,116, COTAs 1,152, lab scientists 1,026, teacher
    # assistants 926, tutors 874, childcare workers 791, landscapers 583).
    ("Physical therapist assistant (PTA)", "physical-therapist-assistant", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|parent|association|student|scholarship|clinical rotation)\b).*(?:\bphysical therap(?:ist|y) (?:assistants?|asst\.?)\b|\bl?ptas?\b)",
     "physical therapist assistants", "helps patients recover movement and strength by carrying out the exercise and treatment plan a physical therapist sets, and records progress", "nt"),
    ("Housekeeper and room attendant", "housekeeper", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|"
     r"program director|sales|account|inspector|inspectress|executive housekeeper|laundry|engineer|locker room|restroom|count room|casino cage)\b).*(?:\bhousekeepers?\b|"
     r"\broom attendants?\b|\bhousekeeping (?:attendants?|aides?|associates?|room attendants?|staff|team members?|assistants?|houseperson)\b|\bhouse ?persons?\b|^housekeeping\b|"
     r"^(?!.*\b(?:scale|halfway|gate|club|field|banquet|back of|front of|pool|bath|guard|dog|animal)\b).*\b(?:house|public area) attendants?\b)",
     "housekeepers and room attendants", "cleans and resets hotel rooms, guest areas and homes: makes beds, restocks supplies, cleans bathrooms and reports damage or lost items", "nt"),
    ("Occupational therapy assistant (COTA)", "occupational-therapy-assistant", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|student|scholarship|bus|drivers?|operators?|transit|mechanic)\b).*(?:\boccupational therap(?:ist|y) (?:assistants?|asst\.?)\b|\bcotas?\b|\bcota/l\b|\bota\b(?=.*\b(?:occupational|therap\w*|rehab\w*|home health)\b))",
     "occupational therapy assistants", "helps patients regain everyday skills such as dressing, bathing and cooking by carrying out the occupational therapist's treatment plan", "nt"),
    ("Medical laboratory scientist (MLS)", "medical-laboratory-scientist", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|cath|catheter\w*|research|histotech\w*|cytotech\w*|phlebotom\w*|dental|optical|veterinary|vet|photo|librar\w*)\b).*(?:\bmedical (?:laboratory|lab) (?:scientists?|technologists?|technicians?|techs?)\b|\bmedical technologists?\b|\bclinical (?:laboratory|lab) (?:scientists?|technologists?|technicians?)\b|\bmls\b|\bmlt\b|\bcls\b(?=.*\blab\w*)|\bmt\s*\(ascp\)|\btechnologist\b(?=.*\b(?:laboratory|lab|blood bank|microbiology|chemistry|hematology)\b))",
     "medical laboratory scientists and technicians", "runs and checks tests on blood, urine and tissue samples in a clinical laboratory and reports results doctors use to diagnose and treat patients", "nt"),
    ("Teacher assistant and paraprofessional", "teacher-assistant", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|"
     r"program director|sales|account|graduate|undergraduate|student|grader|work[- ]study|fws|phd|university|college|peer specialist|group home|apprenticeship|golf|tennis|"
     r"swim\w*)\b).*(?:\bteach(?:er|ing)(?:'?s)? (?:assistants?|aides?)\b|\bteacher assistant\b|\bparaprofessionals?\b|\bpara ?educators?\b|\b(?:educational|"
     r"instructional) (?:aides?|assistants?)\b|\bclassroom (?:aides?|assistants?)\b|\bspecial education (?:aides?|assistants?|paras?)\b)",
     "teacher assistants and paraprofessionals", "supports a classroom teacher by working with small groups and individual students, including students with disabilities, and helping with routines and supervision", "nt"),
    ("Tutor", "tutor", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|ai|llm|model|annotat\w*|data|training data|rlhf|expert)\b).*(?:\btutors?\b|\btutoring (?:specialists?|staff|associates?)\b)",
     "tutors", "helps students one-on-one or in small groups with school subjects, homework and test preparation, in person or online", "nt"),
    ("Childcare worker and nanny", "childcare-worker", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|"
     r"program director|sales|account|licensing|subsidy|eligibility|nurse|consultant|dogs?|pets?|canine|kennel|animal|cats?)\b).*(?:\bnann(?:y|ies)\b|\bbaby ?sitt(?:ers?|"
     r"ing)\b|\bchild ?care (?:workers?|attendants?|assistants?|providers?|teachers?|staff|aides?|associates?|counselors?|site assistants?)\b|\bday ?care (?:teachers?|"
     r"workers?|assistants?|providers?|attendants?)\b|\binfant(?:/toddler| toddler)? teachers?\b|\btoddler teachers?\b|\bchildcare teachers?\b|"
     r"\bearly years (?:practitioners?|educators?|assistants?|workers?|apprentices?|bank staff)\b|\bqualified early years\b|\bnursery practitioners?\b|"
     r"\bkids['’]? club (?:associates?|attendants?|aides?)\b|^room leaders?\b|\b(?:nursery|pre[- ]?school|baby|babies|toddler|early years|year old) room leaders?\b|"
     r"\b(?:after school|after[- ]?care|daycare) (?:aides?|assistants?)\b)",
     "childcare workers and nannies", "looks after children at home or in a group setting, keeps them safe and leads activities", "nt"),
    ("Landscaper and groundskeeper", "landscaper", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|architect\w*|design\w*|engineer\w*|estimator|foreman|leader|lead|intern\w*|production|planner|scientist)\b).*(?:\blandscapers?\b|\bgrounds ?keepers?\b|\blawn (?:care|maintenance) (?:technicians?|specialists?|workers?|crew)\b|\bgrounds (?:maintenance|crew|workers?|technicians?|attendants?)\b|\blandscap\w* (?:crew|laborers?|maintenance|technicians?|workers?|gardeners?|crew members?)\b|\bgardeners?\b)",
     "landscapers and groundskeepers", "mows, trims, plants, waters and cleans lawns, gardens and grounds at homes, campuses, parks, cemeteries and business properties", "nt"),
    # 2 Dec 2026, sixth part (live search that day: DSPs 3,228, bussers and food runners 1,390, interpreters 1,153, personal
    # trainers and fitness instructors 855, pet groomers 561, painters 538, athletic trainers 482, dietary aides 482).
    ("Direct support professional (DSP)", "direct-support-professional", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|"
     r"instructor|faculty|professor|lecturer|educator|program director|sales|account|amazon|delivery|driver|trainer|nurse|rn|lpn|psychiatrist|therapist|clinician|qidp|"
     r"case manager|specialist ii|engineer\w*|engineering|asic|design\w*|research|vice president|vp|programmatic|advertising|ads|signal|audio|firmware|fpga|hardware|software|"
     r"comm|analyst|platform|product|marketing|trading|dsa)\b).*(?:\bdirect (?:support|care) (?:professionals?|staff|workers?|associates?|specialists?|aides?|counselors?)\b|"
     r"\bdirect care support professionals?\b|\bdsps?\b|\bresidential (?:counselors?|support (?:specialists?|staff|professionals?|workers?))\b|\bhabilitation (?:assistants?|"
     r"specialists?|technicians?|aides?)\b|\bday habilitation (?:staff|specialists?)\b|"
     r"\bdirect service workers?\b|\bresidence program specialists?\b|\b(?:disability|autism|individual|independent living|community|reablement) support workers?\b|"
     r"^(?:(?:bank|senior|relief|casual|female|part[- ]time|full[- ]time|weekend|night|waking night) )*support workers?\b(?!.*\b(?:it|technical|family|help ?desk|office|"
     r"sales|customer|transport)\b))",
     "direct support professionals", "helps people who need support with daily routines, personal care and activities in the community", "nt"),
    ("Busser and food runner", "busser", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|driver|bus (?:monitor|aide|attendant|operator|mechanic|cleaner)|school bus|transit|parts|production|warehouse|property|housekeeping|runner (?:mechanic|technician))\b).*(?:\bbussers?\b|\bbus ?(?:persons?|boys?|girls?)\b|\bfood (?:&|and )?(?:drink )?runners?\b|\b(?:drink|expo) runners?\b|\bbus/food runners?\b|\bbusser ?foodrunners?\b|\bserver assistants?\b|\bdining room attendants?\b|\bservice support\b(?=.*\bbusser)|^runners?$)",
     "bussers and food runners", "clears and resets restaurant tables, refills water and bread, and carries plates from the kitchen to guests so servers can keep up", "nt"),
    ("Interpreter", "interpreter", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|ai|llm|model|software|engineer\w*|developer|data|python|code|annotat\w*|interpreter (?:of|for) (?:code|programs?)|interpretation analyst|seismic|geolog\w*|geophysic\w*|log analyst|well log)\b).*(?:\binterpreters?\b|\binterpreting (?:specialists?|staff|associates?)\b|\bsign language (?:interpreters?|specialists?)\b|\b(?:spanish|medical|court|legal|asl|bilingual)\b.*\btranslators?\b|^translators?$)",
     "interpreters", "turns spoken or signed words from one language into another, in person, by phone or by video, often in hospitals, courts and schools", "nt"),
    ("Pet groomer and bather", "pet-groomer", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|snow|terrain|tube|park|ski|car|aircraft|vehicle|beauty|graphic|designer|brand|ambassador|female|male|grooming salon manager)\b).*(?:\b(?:dog |pet |mobile (?:dog |pet )?|junior |jr\.? |lead |senior |sr\.? |experienced |apprentice )?groomers?\b|\bgroomer apprentice\b|\b(?:dog |pet )?bathers?\b|\bbather ?/? ?brushers?\b|\bpet stylists?\b|\bgrooming (?:assistants?|bathers?|associates?)\b)",
     "pet groomers and bathers", "bathes, brushes, trims and styles dogs and cats in a salon, a pet store or a mobile van, and points out skin or health problems to the owner", "nt"),
    ("Painter", "painter", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|estimator|foreman|teller|artist|art|portrait|muralist|fine art|painting (?:teacher|class)|designer|sheet metal mechanic|fabrication specialist|subcontractor|independent contractor|matte|concept|digital|texture|vfx|game|stylized|scenic)\b).*(?:\bpainters?\b|\bpainter ?(?:/|and) ?(?:paperhanger|drywall\w*|blaster|sprayer|laborer)\b|\bpainting and paperhanging\b)",
     "painters", "prepares and paints walls, buildings, vehicles and equipment: sands, masks, primes, then sprays or rolls on paint and coatings", "nt"),
    ("Personal trainer and fitness instructor", "personal-trainer", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|faculty|professor|lecturer|educator|program director|sales|account|equipment|for service|attendant|clerk|escort|floor staff|desk|membership|consultant|studio manager|massage|physical therap\w*|athletic trainer|dog|horse|k-?9|instructor trainer|trainer of trainers|children'?s|preschool|toddler|youth|kids|multi-?sports?|early childhood)\b).*(?:\bpersonal (?:fitness )?trainers?\b|\b(?:group )?fitness (?:instructors?|trainers?|coach(?:es)?|specialists?|professionals?)\b|\bgroup (?:exercise|fitness) instructors?\b|\b(?:pilates|yoga|barre|spin(?:ning)?|cycle|aqua|water fitness|reformer) instructors?\b|\bstrength (?:and conditioning )?coach(?:es)?\b|\bcertified personal trainers?\b|\bhyrox coach\b|\b(?:sports (?:&|and) )?fitness coach(?:es)?\b|\bfitness teacher\b)",
     "personal trainers and fitness instructors", "plans workouts and coaches people one-on-one or in group classes such as Pilates, yoga or cycling, and shows them how to exercise safely", "nt"),
    ("Athletic trainer", "athletic-trainer", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|faculty|professor|lecturer|educator|program director|sales|account|physician|surgeon|radiology|surgical|residency|np/pa|physical therapist|administrator|regional sales|flexologist|substitute)\b).*(?:\bathletic trainers?\b|\bcertified athletic trainers?\b|\batc\b(?=.*\b(?:athletic|trainer|sports medicine|prn)\b)|\binjury prevention specialist\b(?=.*athletic))",
     "athletic trainers", "prevents, assesses and treats sports and work injuries in schools, colleges, clinics and workplaces, working under a physician's direction", "nt"),
    ("Dietary aide", "dietary-aide", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|cook|chef|dietitian|dietician|technician|clerk|cdm|lead|culinary)\b).*(?:\bdiet(?:ary)? (?:aides?|aids?|assistants?|workers?|associates?|attendants?|hosts?|ambassadors?|porter)\b|\bnutrition (?:aides?|attendants?|assistants?|services aides?)\b|\btray line\b|\bfood service (?:aides?|attendants?|workers?|ambassadors?)\b(?=.*\b(?:dietary|hospital|tray|patient|health|medical|rehab|nursing|prn|per diem)\b)|\bfood service aides?\b|\bpatient (?:services ambassador|dietary aide|food service)\b|^dietary$|\bdietary aide\b)",
     "dietary aides", "prepares and serves meals and snacks in hospitals, nursing homes and senior living following each resident's diet order, and cleans the kitchen and dining area", "nt"),
    # 3 Dec 2026, seventh part (live search on 2 Dec: car detailers and lot attendants 1,250, valets 655, recreation workers 600,
    # dispatchers 597, photographers 433, pest control technicians 421, pilots 415, concierges 385).
    ("Dispatcher", "dispatcher", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|paramedic|emt|engineer\w*|architect|axon|developer|software|planner|analyst|administrator)\b).*(?:\bdispatchers?\b|\bpublic safety telecommunicators?\b|\btelecommunicators?\b(?=.*\b(?:911|public safety|emergency|police|fire|sheriff|i|ii|lead)\b)|\bemergency communications (?:officers?|specialists?|operators?)\b|\b911 (?:operators?|call takers?|dispatchers?)\b|\bdispatch (?:agents?|specialists?|assistants?|clerks?|operators?)\b)",
     "dispatchers", "takes calls and sends the right driver, technician or emergency crew to each job, then follows them by radio, phone and computer until the job is done", "nt"),
    ("Valet and parking attendant", "valet", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|shuttle|cdl|driver(?!/valet)|enforcement|trash|operations|facility manager|engineer\w*)\b).*(?:\bvalets?\b|\bvalet parkers?\b|\bparking (?:valet )?(?:attendants?|cashiers?|crew members?|svcs representatives?|services representatives?|lot attendants?)\b|\bbell ?/ ?valet\b)",
     "valets and parking attendants", "parks and returns guests' cars at hotels, hospitals, restaurants and events, and directs traffic and collects fees in parking lots", "nt"),
    ("Recreation worker and activity aide", "recreation-worker", r"^(?!.*\b(?:manager|director|supervisor|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|therap\w*|therapeutic|manager|director|supervisor|lifeguard|water safety|swim\w*|cashier|bartender|golf|engineer\w*|planner|child and youth|child & youth|cyp)\b).*(?:\brecreation (?:aides?|aids?|assistants?|attendants?|leaders?|workers?|specialists?|spec|staff|counselors?)\b|\bactivit(?:y|ies) (?:aides?|assistants?|attendants?)\b|\b(?:summer |day )?camp counselors?\b|\blife (?:engagement|enrichment) assistants?\b|\bchild and youth program (?:assistants?|leaders?)\b|\bchild & youth program assistants?\b|\byouth program (?:assistants?|leaders?|aides?|staff)\b|\bprogram aides?\b)",
     "recreation workers and activity aides", "leads games, sports, crafts and outings for children, adults and seniors at camps, parks, community centers and senior living", "nt"),
    ("Concierge", "concierge", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|physician|doctor|md|nurse|rn|lpn|lvn|medical|clinical|technologist|nurse practitioner|np|pa|vacation|timeshare|manager|supervisor|software|engineer\w*|security officer|cna|fraud|travel|educational|support specialist|beauty|stock|game night|customer service)\b).*(?:\bconcierges?\b)",
     "concierges", "helps hotel guests, residents and members with requests such as reservations, directions, deliveries and tickets", "nt"),
    ("Pilot", "pilot", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|faculty|professor|lecturer|educator|program director|sales|account|plant|program|project|software|engineer\w*|driver|car|steerman|robot\w*|autonomous|study|test kitchen|simulator instructor|banquet|team|job|bell|boat|tugboat|tug|dredge|marine|port|vessel|ferry|fire|police|subject matter|ipr|clinical|knob|road|drone|uas|e-uas|fpv|remote pilot|production|operator|lga|immunization|demand generation|support)\b).*(?:\b(?:helicopter|airplane|aircraft|corporate|charter|fixed[- ]wing|rotor[- ]wing|commercial|airline|cargo|air tactical|tactical|ems|air medical|chief|line|relief|staff)? ?pilots?\b|\bfirst officers?\b|\bpilot in command\b|\bflight instructors?\b|\b(?:gulfstream|lear|global|citation|challenger|falcon|king air|pc-?12|g650\w*|embraer|cessna)\b.*\bcaptains?\b)",
     "pilots", "flies helicopters and airplanes for air medical services, charter and corporate operators, tours, surveys and airlines, and checks the aircraft and weather before every flight", "nt"),
    ("Photographer", "photographer", r"^(?!.*\b(?:manager|director|supervisor|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|account|teacher|curatorial|fellow|director of photography|editor(?! & photographer| and photographer)|camera operator|videographer only)\b).*(?:\bphotographers?\b|\bphotography (?:assistants?|specialists?|technicians?)\b|\bphoto (?:specialists?|technicians?)\b)",
     "photographers", "takes and edits photos of people, homes, products, cars and events for clients, studios, newspapers and online stores", "nt"),
    ("Car detailer and lot attendant", "car-detailer", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|pharma\w*|detail rep|steel|rebar|structural|drafting|drafter|engineer\w*|project detailer|bim|cad|precast|millwork|shop drawings?|kitchen|dietary|dishwasher|housekeeping|janitor\w*|groundskeeper|maintenance|seiu|trash|facilities|day porter|flex porter|hotel|night porter|field technician)\b).*(?:\b(?:auto(?:motive)?|car|vehicle|rv|boat|body shop|collision)? ?detailers?\b|\bdetail technicians?\b|\bcar wash (?:attendants?|team members?|associates?|workers?|crew)\b|\b(?:service|sales|lot|collision|body shop|automotive|auto) porters?\b|\b(?:service |sales )?lot attendants?\b|\bauto(?:motive)? porter\b|\bcar washers?\b)",
     "car detailers and lot attendants", "cleans, polishes and details cars inside and out at dealerships, car washes and body shops, and moves vehicles around the lot", "nt"),
    ("Pest control technician", "pest-control-technician", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|office|inside|outside|manager|engineer\w*|auditor)\b).*(?:\bpest (?:control )?(?:specialists?|technicians?|technican|service specialists?|service professionals?|management (?:professionals?|specialists?|technicians?)|apprentices?)\b|\bterm(?:ite)? (?:technicians?|inspectors?)\b|\binspector pest\b|\btechnician (?:i|ii|iii), pest\b|\bpest control\b(?=.*\b(?:technician|specialist|trainee|service)\b)|\bpest technician\b|\b(?:mosquito|tick & mosquito) (?:applicators?|technicians?)\b|\bservice (?:technician|professional) - pest control\b|\bipm technician\b|\blawn & pest care technician\b|\btermite and pest - (?:utility|route) technician\b|\bwildlife technician\b(?=.*pest))",
     "pest control technicians", "inspects homes and businesses for insects, rodents and termites, applies treatments safely and tells customers how to keep pests out", "nt"),
    # 3 Dec 2026, eighth part (live search on 2 Dec: registered nurses 16,975, physical therapists 9,098, occupational therapists 3,616,
    # veterinarians 1,454, dietitians 1,328, psychologists 1,166, dentists 1,051, diesel mechanics 934).
    ("Registered nurse (RN)", "registered-nurse", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:nurse practitioners?|np|aprn|fnp|pmhnp|crna|nurse anesthetists?|midwi\w*|cnas?|nursing assistants?|nurse aides?|patient care tech\w*|medical assistants?|students?(?!\s+loan)|externs?|externship|lpn to rn|rn to bsn|director|chief|vice president|vp|cno)\b).*(?:\bregistered nurses?\b|\brns?\b|\bstaff nurses?\b|\bcharge nurses?\b|\btravel nurses?\b|\bnurse (?:clinicians?|residents?|residency)\b)",
     "registered nurses", "cares for patients in hospitals, clinics, homes and care facilities: assesses them, gives medicines and treatments, watches for changes and teaches patients and families", "nt"),
    ("Physical therapist (PT)", "physical-therapist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:assistants?|asst\.?|aides?|aids?|l?ptas?|technicians?|techs?|students?(?!\s+loan)|director|recruit\w*|sales)\b).*(?:\bphysical therapists?\b|\bphysiotherapists?\b|\bdpt\b|\bphysical therapy\b(?=.*\b(?:pt|dpt|clinician|provider|therapist|staff|travel|home health|outpatient|inpatient|per diem|prn)\b)|\bpt\b(?=.*\b(?:physical|therap\w*|rehab\w*|outpatient|home health|dpt)\b))",
     "physical therapists", "examines people with injuries, pain or illness and treats them with exercise, hands-on therapy and equipment so they can move and function better", "nt"),
    ("Occupational therapist (OT)", "occupational-therapist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:assistants?|asst\.?|aides?|cotas?|cota/l|ota|technicians?|students?(?!\s+loan)|director|recruit\w*|sales|cdl|drivers?|truck\w*|freight|tractor|trailer|dedicated|lanes?|hazmat|flatbed|reefer)\b).*(?:\boccupational therapists?\b|\botr/l\b|\botr\b(?=.*\b(?:occupational|therap\w*|rehab\w*|ot)\b)|\bot\b(?=.*\b(?:therap\w*|rehab\w*|home health|school|outpatient|inpatient|pediatric|hand)\b)|\boccupational therapy\b(?=.*\b(?:staff|travel|per diem|prn|clinician|provider|registered|otr)\b))",
     "occupational therapists", "helps people of all ages do the everyday things they need to do, such as dressing, cooking, working and learning, after an injury, illness or disability", "nt"),
    ("Veterinarian", "veterinarian", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:technicians?|technologists?|techs?|assistants?|nurses?|receptionists?|client (?:service|care)\w*|kennel|groom\w*|practice managers?|hospital managers?|office managers?|students?(?!\s+loan)|extern\w*|intern\w*|cvt|lvt|rvt)\b).*(?:\bveterinarians?\b|\bdvms?\b|\bvmd\b|\bveterinary (?:doctors?|surgeons?|physicians?|medical officers?|dermatologists?|internists?|cardiologists?|radiologists?|dentists?|oncologists?|neurologists?|ophthalmologists?|anesthesiologists?|pathologists?|criticalists?|specialists?|(?:clinic |hospital )?medical directors?)\b|\bvets?\b(?=.*\b(?:dvm|doctor|associate|relief)\b))",
     "veterinarians", "examines, diagnoses and treats animals, performs surgery, vaccinates pets and farm animals and advises owners on their care", "nt"),
    ("Dietitian and nutritionist", "dietitian", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:dietary aides?|diet aides?|technicians?|dtr|assistants?|aides?|students?(?!\s+loan)|interns?|internship|cook|chef|animal|feed|poultry|swine|dairy|livestock|pet food|ruminant)\b).*(?:\bdietitians?\b|\bdieticians?\b|\brdns?\b|\bnutritionists?\b|\brd\b(?=.*\b(?:dietitian|nutrition\w*|clinical|ld|ldn|cdces?|renal|dialysis|wic)\b)|\bclinical nutrition (?:specialists?|managers?)\b)",
     "dietitians and nutritionists", "assesses what patients and clients eat and plans nutrition care for them, in hospitals, clinics, long-term care, public health programs and private practice", "nt"),
    ("Psychologist", "psychologist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:psychology (?:technicians?|techs?|assistants?|interns?|externs?)|students?(?!\s+loan)|practicum|intern(?:ship)?s?|psychometrists?|psychometricians?|research assistants?|undergraduate|product|ux|consumer|marketing)\b).*(?:\bpsychologists?\b|\bneuropsychologists?\b|\bpsy\.?d\.?\b)",
     "psychologists", "assesses and treats mental, emotional and behavioral problems with testing and therapy, in clinics, hospitals, schools and private practice", "nt"),
    ("Dentist", "dentist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:assistants?|asst|hygienists?|receptionists?|front desk|office managers?|treatment coordinators?|billing|lab technicians?|dental technicians?|students?(?!\s+loan)|insurance|coordinators?|dental director|veterinary|vet|equine|animal)\b).*(?:\bdentists?\b|\b(?:dds|dmd)\b(?=.*\b(?:dent\w*|oral|orthodont\w*|endodont\w*|periodont\w*|prosthodont\w*|associate|pediatric|general)\b)|^(?:dds|dmd)$|\b(?:associate|pediatric|general) (?:dds|dmd)\b|\borthodontists?\b|\bendodontists?\b|\bperiodontists?\b|\bprosthodontists?\b|\boral (?:and maxillofacial )?surgeons?\b)",
     "dentists", "examines teeth and gums, finds problems and treats them with fillings, crowns, root canals, extractions and preventive care", "nt"),
    ("Diesel mechanic and truck technician", "diesel-mechanic", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|sales|account|engineer\w*|parts|service writers?|service advisors?|dispatchers?|drivers?|electricians?|operators?|warranty|writer)\b).*(?:\bdiesel (?:mechanics?|technicians?|techs?|service technicians?|engine (?:mechanics?|technicians?))\b|\bheavy[- ]duty (?:diesel )?(?:mechanics?|technicians?|techs?|truck (?:mechanics?|technicians?))\b|\b(?:truck|trailer|fleet|bus|transit|heavy equipment|heavy truck|semi[- ]truck|tractor[- ]trailer|reefer) (?:service )?(?:mechanics?|technicians?|techs?)\b|\bdiesel\b(?=.*\b(?:mechanics?|technicians?|tech)\b)|\bdiesel (?:service )?apprentices?\b|\bheavy[- ]duty (?:field |shop |mobile )?(?:mechanics?|technicians?)\b|\bmechanics?\b.*\bdiesel\b|\bheavy (?:mobile )?equipment (?:repairers?|mechanics?)\b)",
     "diesel mechanics and truck technicians", "inspects, diagnoses and repairs diesel engines, trucks, buses and trailers, and keeps fleets on their preventive maintenance schedules", "nt"),
    # 3 Dec 2026, ninth part (live search on 2-3 Dec: K-12 teachers 2,229 titles, CT technologists 1,660, MRI technologists 888,
    # aircraft mechanics and avionics technicians 568, nurse anesthetists 534, optometrists 433, audiologists 257, massage therapists 246).
    ("Teacher (K-12)", "teacher", r"^(?=.*\b(?:grades?|elementary|middle|high school|secondary|primary|k-?12|k-?[358]|[0-9]{1,2}(?:st|nd|rd|th)?\s*-\s*[0-9]{1,2}(?:st|nd|rd|th)?|[1-9](?:st|nd|rd|th) grade|kindergarten|math\w*|science|english|ela|history|social studies|biology|chemistry|physics|spanish|french|german|latin|chinese|mandarin|arabic|art|music|band|choir|orchestra|physical education|pe|health|computer science|stem|cte|career and technical|agricultur\w*|business|reading|literacy|esl|ell|esol|eld|bilingual|world languages?|theat(?:er|re)|drama|engineering|robotics|journalism|economics|government|civics|geography|psychology|virtual|charter|classroom|certified|teacher of record|title (?:i|1)|ib|ap|humanities|special subjects?|technology education|family and consumer)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|assistants?|aides?|aids?|para\w*|substitutes?|subs?|pre-?k|pre-?school|pre-?kindergarten|early childhood|early years|infants?|toddlers?|twos|daycare|child ?care|head start|special education|sped|exceptional|yoga|swim\w*|dance|fitness|pilates|driving|ski|snowboard|golf|tennis|surf\w*|piano|guitar|vocal lessons|tutors?|nanny|camp|sunday school|religious education|ccd|student teach\w*|teacher candidates?|residency|fellows?|recruitment|hiring event|job fair|pool|after-?school|before-?school|aftercare|school[- ]age|floating|floater|associate teacher|presenter|performer|coach|mentor|development|trainers?|id)\b)(?!.*\bid[-: ]+[0-9]).*\bteachers?\b",
     "K-12 teachers", "teaches a class or a subject to students in elementary, middle or high school, plans lessons, grades work and keeps in touch with families", "nt"),
    ("MRI technologist", "mri-technologist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|assistants?|aides?|schedulers?|scheduling|transport\w*|nurses?|rn|lpn|radiologists?|physicists?|engineer\w*|field service|service engineer|students?|interns?|externs?|trainee program|clinical instructor|sonograph\w*|ultrasound)\b).*(?:\bmri (?:technologists?|techs?|technicians?|tech)\b|\bmr (?:technologists?|techs?)\b|\bmagnetic resonance (?:imaging )?technologists?\b|\btechnologists?\b.*\bmri\b|\bmri\b.*\btechnologists?\b|\b(?:mri|mr)\b(?=.*\b(?:techs?|technologists?)\b))",
     "MRI technologists", "screens patients for metal and implants, positions them in the MRI scanner and runs the scans a radiologist reads, keeping everyone safe around the magnet", "nt"),
    ("CT technologist", "ct-technologist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|assistants?|aides?|schedulers?|scheduling|transport\w*|nurses?|rn|lpn|radiologists?|physicists?|engineer\w*|field service|service engineer|students?|interns?|externs?|trainee program|clinical instructor|sonograph\w*|ultrasound)\b).*(?:\bct (?:technologists?|techs?|technicians?|tech|scan technologists?)\b|\bcat scan (?:technologists?|techs?)\b|\bcomputed tomography (?:technologists?|techs?)\b|\btechnologists?\b.*\bct\b(?=.*\b(?:scan|imaging|radiology|x-?ray|mri|registry|arrt)\b)|\bct\s*/\s*(?:x-?ray|mri|rad)\w* (?:technologists?|techs?)\b|\b(?:x-?ray|mri|rad)\w*\s*/\s*ct (?:technologists?|techs?)\b|\b(?:radiolog\w*|imaging|multimodality|diagnostic|x-?ray) (?:technologists?|techs?|technicians?)\b[^,]*?(?:\(ct\)|:\s*ct\b|/\s*ct\b|-\s*ct\b|\(computed tomography\))|\bcat scan (?:radiologic )?(?:technologists?|techs?)\b)",
     "CT technologists", "positions patients and runs CT scans, often with contrast, for emergency, inpatient and outpatient exams, keeping the radiation dose as low as the exam allows", "nt"),
    ("Nurse anesthetist (CRNA)", "nurse-anesthetist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:students?(?!\s+loan)|srnas?(?!\s+eligible)|residents?|residency|program director|recruit\w*|chief|director)\b).*(?:\bcrnas?\b|\bcertified registered nurse anesthetists?\b|\bnurse anesthetists?\b)",
     "nurse anesthetists", "is an advanced practice nurse who gives anesthesia and watches over patients before, during and after surgery, procedures and childbirth", "nt"),
    ("Optometrist", "optometrist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:assistants?|technicians?|techs?|opticians?|ophthalmic|receptionists?|students?(?!\s+loan)|liaisons?|externs?|residents?|residency|front desk|optical sales|lab)\b).*(?:\boptometrists?\b|\bdoctor of optometry\b|\boptometry physicians?\b|\bphysicians? - optometry\b)",
     "optometrists", "examines eyes, prescribes glasses and contact lenses, and finds and treats eye conditions within the scope the state allows", "nt"),
    ("Aircraft mechanic and avionics technician", "aircraft-mechanic", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|engineer\w*|inspectors?|planners?|controllers?|stores|parts|logistics|dispatchers?|pilots?|flight attendants?|students?|trainees? program|apprentice program|scheduler|buyer|analyst|writer|documentation|drone|uas|model)\b).*(?:\baircraft (?:mechanics?|maintenance technicians?|technicians?|maintenance mechanics?|structures? (?:mechanics?|technicians?)|electricians?|painters?|sheet metal (?:mechanics?|technicians?))\b|\baviation (?:maintenance )?(?:mechanics?|technicians?)\b|\ba ?& ?p (?:mechanics?|technicians?|licensed|certified)\b|\b(?:mechanics?|technicians?|amts?)\b.*\ba&p\b|\bairframe (?:and|&) powerplant\b|\bamts?\b(?=.*\b(?:aircraft|aviation|a&p|airline|helicopter|jet)\b)|\bavionics (?:technicians?|techs?|mechanics?|installers?)\b|\bhelicopter (?:mechanics?|technicians?)\b|\b(?:line|hangar|heavy|base) maintenance (?:mechanics?|technicians?)\b)",
     "aircraft mechanics and avionics technicians", "inspects, repairs and maintains airplanes and helicopters, their engines and their electronics, and signs for the work in the aircraft records", "nt"),
    ("Audiologist", "audiologist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:assistants?|technicians?|techs?|aides?|students?(?!\s+loan)|externs?|externship|receptionists?|front desk)\b).*(?:\baudiologists?\b|\bau\.?d\.?\b(?=.*\b(?:audiolog\w*|hearing|clinic)\b)|\bclinical audiology\b)",
     "audiologists", "tests hearing and balance, fits hearing aids and other devices, and helps people of all ages live with hearing loss", "nt"),
    ("Massage therapist", "massage-therapist", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|front desk|receptionists?|spa coordinators?|students?|school|chairs?|equipment)\b).*(?:\bmassage therapists?\b|\blicensed massage\b|\blmts?\b(?=.*\b(?:massage|spa|therap\w*|wellness|chiropract\w*)\b)|^lmts?\b|\bmassage (?:therapy|practitioners?)\b(?=.*\b(?:licensed|lmt|therapist|practitioner|part[- ]time|full[- ]time|spa)\b))",
     "massage therapists", "works the muscles and soft tissue of clients by hand to ease pain, help recovery and relax them, in spas, clinics and private practice", "nt"),
    # 3 Dec 2026, tenth part (live search on 3 Dec: bakers and cake decorators 768 titles, cardiovascular technologists 714,
    # ophthalmic technicians 408, nuclear medicine technologists 372, radiation therapists 323, millwrights 275, opticians 224, roofers 182).
    ("Cardiovascular technologist (Cath Lab, Echo, EKG)", "cardiovascular-technologist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|nurses?|rn|lpn|physicians?|cardiologists?|engineer\w*|field service|clinical specialists?|students?(?!\s+loan)|externs?|scheduler|secretary|aides?|assistants?)\b).*(?:\bcardiovascular (?:technologists?|technicians?|techs?|specialists?)\b|\bcardiac cath(?:eterization)?(?: lab)? (?:technologists?|technicians?|techs?|specialists?)\b|\bcath(?:eterization)? lab (?:technologists?|technicians?|techs?|specialists?)\b|\brcis\b|\binvasive cardiovascular\b|\bechocardiographers?\b|\becho (?:technologists?|techs?|sonographers?)\b|\bcardiac (?:sonographers?|ultrasound)\b|\b(?:ekg|ecg|electrocardiograph\w*) (?:technicians?|techs?|technologists?|monitor techs?)\b|\b(?:cardiac|telemetry|heart) monitor(?:ing)? (?:technicians?|techs?)\b|\bmonitor techs?\b|\b(?:technologists?|techs?)\b.*\bcath(?:eterization)? lab\b|\bcath(?:eterization)? lab\b.*\b(?:technologists?|techs?)\b|\bcardiac diagnostic (?:technicians?|techs?)\b|\((?:ekg|ecg)\))",
     "cardiovascular technologists", "helps doctors find and treat heart and blood vessel problems: assists in cardiac catheterization procedures, takes echocardiograms and runs EKG and heart monitoring", "nt"),
    ("Radiation therapist", "radiation-therapist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|nurses?|rn|physicists?|dosimetrists?|oncologists?|physicians?|students?(?!\s+loan)|externs?|aides?|assistants?|scheduler)\b).*(?:\bradiation therap(?:ists?|y technologists?)\b|\bradiation therapy (?:techs?|technicians?|technologists?)\b|\bradiation therapy\b(?=.*\b(?:rtt|technologist|therapist|staff|per diem|prn|full[- ]time|part[- ]time)\b)|\brtt\b)",
     "radiation therapists", "positions patients and gives the radiation treatments a radiation oncologist plans for cancer, checking each treatment and watching how patients do", "nt"),
    ("Nuclear medicine and PET technologist", "nuclear-medicine-technologist", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|nurses?|rn|physicists?|physicians?|radiologists?|pharmacists?|students?(?!\s+loan)|externs?|aides?|assistants?|scheduler|engineer\w*|reactor|power|plant|navy|naval)\b).*(?:\bnuc(?:lear)? med(?:icine)? (?:technologists?|technicians?|techs?)\b|\bnuclear med\w*\b.*\b(?:technologists?|techs?)\b|\bpet(?:\s*[-/]\s*ct)? (?:technologists?|techs?)\b|\bpet ct nuc med techs?\b|\bnmt\b(?=.*\b(?:nuclear|pet|technologist)\b))",
     "nuclear medicine technologists", "prepares and gives small amounts of radioactive drugs and runs the scanners, PET/CT among them, that show how organs work", "nt"),
    ("Ophthalmic technician and assistant", "ophthalmic-technician", r"^(?!.*\b(?:recruit(?:er|ers|ing)|recruitment (?:specialist|coordinator|manager|partner|consultant|lead|advisor|marketing)|sourcer|talent acquisition|sales|account (?:executive|manager)|marketing|attorney|paralegal)\b)(?!.*\b(?:instructor|faculty|professor|educator|lecturer|program director|adjunct)\b)(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|ophthalmologists?|optometrists?|physicians?|surgeons?|opticians?|students?(?!\s+loan)|externs?|receptionists?|front desk|scheduler|billing|engineer\w*|retina specialist(?! tech))\b).*(?:\bophthalmic (?:technicians?|technologists?|techs?|assistants?|medical (?:technicians?|technologists?|assistants?)|photographers?|scribes?)\b|\boptometric (?:technicians?|techs?|assistants?)\b|\beye (?:techs?|technicians?)\b|\bophthalmology (?:technicians?|techs?|assistants?)\b|\b(?:copt|coa|comt)\b(?=.*\b(?:ophthalm\w*|eye|technician|tech|assistant)\b))",
     "ophthalmic technicians and assistants", "works up patients for the eye doctor: takes the history, tests vision and eye pressure, takes eye images and helps with procedures", "nt"),
    ("Optician", "optician", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|optometrists?|ophthalmologists?|lab technicians?|optical engineer\w*|optics|photonics|optical network|fiber|laser|lens design|scientist|physicist|quantum|precision|students?(?!\s+loan)|apprentice program|warehouse|inventory)\b).*(?:\bopticians?\b|\boptical (?:associates?|assistants?|sales associates?|specialists?|consultants?|stylists?|dispensers?)\b|\boptical sales dispensers?\b|\beyewear (?:specialists?|consultants?|stylists?|associates?)\b)",
     "opticians", "helps customers choose glasses, takes measurements, orders and adjusts lenses and frames from an eye doctor's prescription, and fits contact lenses where the state allows", "nt"),
    ("Baker and cake decorator", "baker", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|account|engineer\w*|driver|delivery|merchandiser|route|sales rep\w*|cashier only|bakery manager|bakers ?field|bakersfield)\b)(?!.*\bbaker (?:county|city|hughes|tilly|mckenzie|botts|donelson|street|institute|university|college|center|act|road|rd|avenue|ave|boulevard|blvd)\b)(?!.*\b[a-z]+-baker county\b).*(?:\bbakers?\b|\bbakery (?:clerks?|associates?|team members?|production|workers?|helpers?|assistants?|crew|staff|specialists?)\b|\bpastry (?:cooks?|chefs?|assistants?|bakers?|team members?|associates?)\b|\bcake (?:decorators?|designers?)\b|\bbakery (?:department )?clerks?\b|\bdonut (?:makers?|fryers?|bakers?|finishers?)\b|\bbread (?:makers?|bakers?)\b)",
     "bakers and cake decorators", "mixes, shapes and bakes breads, pastries and cakes and decorates them, often on early morning shifts in grocery stores, bakeries and restaurants", "nt"),
    ("Millwright and industrial maintenance mechanic", "millwright", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|engineer\w*|planners?|apprentice program|inspectors?)\b).*(?:\bmillwrights?\b|\bindustrial (?:maintenance )?mechanics?\b|\bmaintenance mechanics?\b(?=.*\b(?:industrial|plant|production|manufacturing|machinery|millwright|equipment|mill|paper|food|packaging)\b)|\bmachinery (?:mechanics?|maintenance)\b)",
     "millwrights and industrial maintenance mechanics", "installs, aligns, repairs and maintains industrial machinery such as conveyors, pumps, gearboxes and turbines in plants and mills", "nt"),
    ("Roofer", "roofer", r"^(?!.*\b(?:manager|director|supervisor|coordinator|recruit\w*|instructor|faculty|professor|lecturer|educator|program director|sales|account|estimators?|inspectors?|engineer\w*|consultants?|canvass\w*|marketing|office|adjusters?|designers?|drivers?|cdl|warehouse|roofing sales|project managers?)\b).*(?:\broofers?\b|\broofing (?:technicians?|techs?|laborers?|installers?|mechanics?|crew\w*|helpers?|workers?|foreman|journeym[ae]n|apprentices?|service (?:technicians?|techs?)|repair\w*|(?:installation )?subcontractors?)\b|\broof (?:service )?specialists?\b|\broof (?:installers?|technicians?|repair technicians?|mechanics?)\b|\bshinglers?\b)",
     "roofers", "installs, repairs and replaces roofs on homes and commercial buildings, working with shingles, metal and membrane systems", "nt"),
    # 8 Dec 2026, eleventh part (titles of every open posting that no role took, read from the server's records that day: personal and
    # relationship bankers 2,877 postings, BCBAs 1,278, financial advisors 602, medication aides 514, animal caretakers 428, chaplains 417,
    # podiatrists 191, meat cutters 174). Coldwell Banker real estate agents, hospital "patient financial" staff and laboratory "med techs"
    # are kept out by each rule and held by the checks in build.py.
    ("Personal banker", "personal-banker", r"^(?!.*\b(?:coldwell|patient|recruit\w*|instructor|trainers?|managers?|directors?|supervisors?|tellers?|investment bank\w*|mortgage|loan officers?|underwriters?|analysts?|engineer\w*|developers?|software|private (?:client )?bank\w*|commercial bank\w*|corporate bank\w*|real estate|realtors?|insurance)\b)"
     r".*(?:\b(?:personal|relationship|universal|premier|consumer|retail|small business|business|branch) bankers?\b|^bankers?\b|\bbankers? (?:i{1,3}|[1-3])\b|\bfinancial services? (?:representatives?|reps?)\b|"
     r"\bbranch banking (?:client )?(?:consultants?|associates?|specialists?)\b|\b(?:personal|retail|consumer|universal|community) banking (?:associates?|specialists?|consultants?)\b)",
     "personal bankers", "opens accounts for customers at a bank or credit union branch, helps with cards, loans and money problems, and refers them to lenders and advisors", "nt"),
    ("Financial advisor", "financial-advisor", NOT_ADVISOR + r"(?!.*\b(?:patient|recruit\w*|instructor|trainers?|analysts?|assistants?|operations|client service|"
     r"service associates?|support|paraplanners?|engineer\w*|software)\b)"
     r".*(?:\bfinancial (?:(?:solutions )?advis[eo]rs?|planners?)\b|\b(?:private )?wealth (?:advis[eo]rs?|planners?)\b|\bcertified financial planners?\b|"
     r"\bpersonal financial representatives?\b|\bfinancial consultants?\b)",
     "financial advisors", "helps clients plan for financial goals and choose investments, insurance or other financial products"),
    ("Board certified behavior analyst (BCBA)", "behavior-analyst", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:students?|trainees?|interns?|fieldwork|technicians?|rbts?|registered behavior technicians?)\b)"
     r".*(?:\bbcbas?\b|\bbcba-d\b|\bbcabas?\b|\bboard certified (?:assistant )?behavio(?:u)?r analysts?\b|\b(?:licensed )?behavio(?:u)?r analysts?\b)",
     "board certified behavior analysts", "assesses behavior, writes behavior plans, and trains and supervises the technicians who carry them out, most often in ABA therapy for autistic children", "nt"),
    ("Medication aide", "medication-aide", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:managers?|directors?|supervisors?|coordinators?|pharmacists?|pharmacy|laboratory|lab|medical technologists?|mls|registered nurses?|rn|lpn|lvn)\b)"
     r".*(?:\b(?:certified |qualified |registered |licensed )?medication (?:aides?|technicians?|techs?|assistants?|administration technicians?)\b|\bmed aides?\b|\bqmaps?\b|\bqmas?\b|"
     r"\bmed techs?\b(?=.*\b(?:assisted living|memory care|senior|residential|group home|nursing home|long[- ]term|residents?|caregivers?)\b)|"
     r"\bcm[at]s?\b(?=.*\b(?:medication|assisted living|memory care|senior living|nursing home|long[- ]term care)\b))",
     "medication aides", "gives residents their routine medications on schedule in nursing homes, assisted living and group homes, under a nurse's direction, and records each dose", "nt"),
    ("Chaplain", "chaplain", r"^(?!.*\b(?:recruit\w*|instructor|faculty|professor|managers?|directors?|volunteers?)\b).*(?:\bchaplains?\b|\bchaplaincy (?:residents?|interns?|fellows?)\b|"
     r"\bspiritual care (?:providers?|practitioners?|counselors?|specialists?|coordinators?)\b|\bspiritual counselors?\b)",
     "chaplains", "gives spiritual and emotional support to patients, families and staff in hospitals, hospices and other places, to people of any faith or none", "nt"),
    ("Podiatrist", "podiatrist", r"^(?!.*\b(?:recruit\w*|assistants?|medical assistants?|technicians?|scribes?|receptionists?|billers?|coders?|front desk|sales|managers?|marketing)\b)"
     r".*(?:\bpodiatrists?\b|\bdpm\b|\bpodiatric (?:physicians?|surgeons?|medicine physicians?)\b|\bpodiatric\b.*\bsurgeons?\b|\bpodiatry (?:physicians?|doctors?|residents?|providers?)\b)",
     "podiatrists", "diagnoses and treats problems of the foot, ankle and lower leg: examines patients, prescribes care, and operates on bones and soft tissue", "nt"),
    ("Animal caretaker", "animal-caretaker", r"^(?!.*\b(?:managers?|directors?|supervisors?|recruit\w*|instructor|veterinar\w*|vet (?:techs?|technicians?|assistants?)|groomers?|bathers?|trainers?|behaviorists?|sales|account|engineer\w*|scientists?|research associates?|control officers?|coordinators?)\b)"
     r".*(?:\banimal (?:care|caretakers?|keepers?|attendants?|handlers?)\b|\banimal (?:shelter )?(?:technicians?|techs?)\b|\bkennel\b|\bdog (?:sitters?|walkers?|daycare|handlers?|care)\b|"
     r"\bpet (?:sitters?|care (?:associates?|attendants?|specialists?|team members?))\b|\bzoo ?keepers?\b|\bshelter (?:attendants?|technicians?|assistants?)\b|\bplaycare\b|"
     r"\bcat sitters?\b)",
     "animal caretakers", "feeds, waters, exercises and cleans up after animals in kennels, shelters, boarding and daycare, research labs and zoos, and watches for signs of illness", "nt"),
    ("Butcher and meat cutter", "butcher", r"^(?!.*\b(?:managers?|directors?|supervisors?|recruit\w*|instructor|sales|account|engineer\w*|buyers?|merchandisers?|drivers?|inspectors?|quality|maintenance|technicians?)\b)"
     r".*(?:\bbutchers?\b|\bmeat ?cutters?\b|\bmeat ?cutting\b|\bmeat (?:clerks?|wrappers?|associates?|team members?|department (?:associates?|clerks?|team members?)|counter (?:associates?|clerks?)|market (?:associates?|clerks?))\b)",
     "butchers and meat cutters", "cuts, trims, grinds and packages beef, pork, poultry and other meat for the case or for customers at a grocery store, meat market or plant", "nt"),
    # Roles checked against the full set of open titles on 24 Dec 2026.
    ("Assistant manager", "assistant-manager", r"^(?!.*\b(?:executive|administrative|personal) assistant\b).*\b(?:"
     r"(?:assistant|asst\.?) " + MANAGER_TITLE + r"|co(?:\s*-\s*| )managers?)\b",
     "assistant managers", "helps run a team or location, assigns work and handles day-to-day problems"),
    ("Interior designer", "interior-designer", r"^(?!.*\b(?:automotive|vehicle|car|aircraft|robot|industrial design|instructor|professor|faculty|lecturer|"
     r"teacher)\b).*\binterior (?:designers?|design (?:consultants?|interns?|assistants?|leads?))\b",
     "interior designers", "plans how rooms are laid out and chooses materials, colors and furnishings"),
    # A data center can be the building under design. A data architect works in software.
    ("Architect", "architect", r"^(?!.*\b(?:software|solutions?|data(?! cent(?:er|re)s?\b)|database|devops|infrastructure|integration|salesforce|business intelligence|cloud|"
     r"systems?|enterprise|platform|network|security|it|digital|technical architect|technology|application|azure|aws|sap|ai|landscape|naval)\b)"
     r".*\b(?:(?:project|licensed|registered|building|residential|architectural design) architects?|architectural designers?)\b",
     "architects", "designs buildings and prepares plans and drawings for construction"),
    ("Scheduler", "scheduler", r"^(?!.*\b(?:manager|director|supervisor|engineer|software|staffing|sales|automotive|production|construction|master scheduler|project scheduler)\b)"
     r"(?=.*\b(?:patients?|appointments?|surgery|surgical|procedur(?:e|al)|perioperative|medical|clinic(?:al)?|dental|hospital|imaging|radiology|oncology|cardiology|"
     r"central(?:ized)? schedul\w*|physician|primary care|outpatient|referral|endoscopy|mammography|diagnostic)\b)"
     r".*\b(?:schedulers?|(?:patient|surgery|appointment) scheduling$|scheduling (?:coordinators?|assistants?|associates?|specialists?|representatives?|reps?|clerks?|agents?))\b",
     "schedulers", "books visits or procedures, checks availability and updates schedules when plans change"),
    ("Loss prevention", "loss-prevention", r"^(?!.*\b(?:data|information|cyber\w*|dlp|engineer\w*|software|insurance|fire|safety engineer|process safety|risk control|"
     r"contact center|call center|business analyst|fraud|banking|underwriting)\b).*\b(?:loss prevention|assets? protection)\b",
     "loss prevention specialists", "helps prevent theft and investigates losses in stores and other workplaces"),
    # A house manager may also run a restaurant or a group home. Look for private household duties.
    ("Household manager", "household-manager", r"^(?!.*\b(?:front of|back of|group home|residential|shelter|recovery|sober|housing|disabilities|cila|theat(?:er|re)|program|"
     r"youth|on[- ]call|restaurant)\b)"
     r".*\b(?:household managers?|family assistants?|house managers?\b.*\b(?:family|household|personal assistant|executive assistant|meal|childcare|nanny)|(?:family|"
     r"personal assistant|nanny)\b.*\bhouse managers?)\b",
     "household managers", "keeps a household running by organizing schedules, errands and work around the home"),
    ("Tour guide", "tour-guide", r"\btour (?:guides?|leaders?)\b(?! (?:manager|coordinator|trainer|software)\b)",
     "tour guides", "leads visitors through a place, explains what they see and answers questions"),
    ("Tree trimmer", "tree-trimmer", r"^(?!.*\b(?:sales|estimator|trainer|consulting|manager)\b).*\b(?:tree (?:trimmers?|climbers?|workers?|grounds?m[ae]n|ground ?workers?|"
     r"crew)|arborists?)\b",
     "tree trimmers", "helps prune or remove trees, working aloft or supporting the crew from the ground"),
    ("Mover", "mover", r"^(?!.*\b(?:data|people|material|earth|prime|yard|bag|car|vehicle|aircraft|trailer|freight|equipment|pallet|rail|machinery|machine|container|first)\b).*\bmovers?\b",
     "movers", "loads, transports and unloads furniture and other belongings"),
    ("Librarian", "librarian", r"^(?!.*\b(?:e?cad|pcb|electronics?|configuration|config|software|component|parts|color|plm|digital asset|engineering|film|hardware|circuit|"
     r"design systems?)\b)"
     r".*\b(?:librarians?|library (?:assistants?|associates?|clerks?|aides?|aids?|technicians?|pages?|(?:media |information )?specialists?))\b",
     "librarians", "organizes library materials and helps people find and use them"),
    ("Fitness manager", "fitness-manager", r"\b(?:(?:fitness|personal training) managers?|managers?,? (?:of )?fitness)\b",
     "fitness managers", "oversees fitness programs, schedules trainers and supports gym members"),
    ("Monitor technician", "monitor-technician", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:engineer\w*|software|network|security|environmental|equipment|alarm|video|eeg|"
     r"patient safety|remote patient|veterinary|rn|nurse)\b)"
     r".*\b(?:monitor|telemetry) (?:techs?|technicians?)\b",
     "monitor technicians", "watches patients’ heart rhythms on monitors and alerts the care team to changes", "nt"),
    ("Endoscopy technician", "endoscopy-technician", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:repair|dental|veterinary|research|engineer\w*)\b)"
     r".*\b(?:(?:endo(?:scop(?:y|ic))?|gastroenterology|gi) (?:lab |lead |support |interventional |reprocessing )?tech(?:nician|nologist)?s?|(?:surgical tech|"
     r"medical instrument technician)\b.*\b(?:endoscopy|gastroenterology))\b",
     "endoscopy technicians", "prepares scopes and supplies and supports the team that performs endoscopic exams", "nt"),
    ("Anesthesia technician", "anesthesia-technician", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:veterinary|vet|animal|research|engineer\w*|manager)\b)"
     r".*\b(?:ana?esthesi(?:a|ology) (?:support )?(?:tech(?:nician|nologist)?s?|aides?|attendants?)|(?:medical instrument technician|technologist)[, (]+ana?esthesia)\b",
     "anesthesia technicians", "prepares and checks the equipment and supplies used to give anesthesia", "nt"),
    ("Sleep technologist", "sleep-technologist", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:manager|director|sales|physician|licensing board|tech assistant|nurse|engineer)\b)"
     r".*\b(?:(?:sleep (?:lab |center |study )?|polysomno(?:graphic|graphy) )tech(?:nician|nologist)?s?|rpsgt|medical instrument technician \(polysomnography)\b",
     "sleep technologists", "sets up sensors and records breathing, movement and other signals during sleep studies", "nt"),
    ("Medical records specialist", "medical-records-specialist", NOT_CLINICIAN + NOT_TEACHING + r"(?!.*\b(?:software|systems?|engineer\w*|developer|director|manager)\b)"
     r".*\b(?:medical records (?:clerks?|technicians?|techs?|specialists?|assistants?|coordinators?)|health information (?:specialists?|technicians?))\b",
     "medical records specialists", "organizes patient records, checks them for accuracy and protects confidential information", "nt"),
    ("Sustainability", "sustainability", r"^(?!.*\b(?:software|developer|product manager|product management|architect|it|ai|legal|counsel|hiv|digital|development executive|"
     r"marketing|communications?|finance|camp|electrical apprentice|origination|investment|performance engineer|hardware|practice sustainability|tooling|board member|"
     r"initiative|sales|account executive|financial|professor|faculty|lecturer|instructor|teacher|research fellow|recruiter)\b).*\bsustainability\b",
     "sustainability specialists", "helps an organization measure or improve its environmental or social impact"),
    ("Laundry attendant", "laundry-attendant", r"^(?!.*\b(?:manager|director|supervisor|maintenance|repair|engineer\w*|installer|sales|service technician)\b)"
     r".*\b(?:laundry (?:attendants?|aides?|assistants?|associates?|workers?|staff|operators?|technicians?|team members?|helpers?|persons?|folders?)|attendants?,? laundry|"
     r"linen (?:aides?|workers?|attendants?)|^laundry$)\b",
     "laundry attendants", "sorts, washes, folds or distributes clothing and linens"),
    ("Quality assurance specialist", "quality-assurance-specialist", r"^(?!.*\b(?:software|automation|testers?|testing|engineer\w*|developers?|applications?|digital|mobile|"
     r"web|games?|gaming|it|systems|linux|embedded|selenium|manual|sdet|associate manager|devops|scrum|agile|sap|cloud|ios|android|website|platform)\b)"
     r".*\b(?:quality assurance (?:specialists?|associates?|coordinators?|representatives?|techs?|technicians?)|(?:food safety |plant |manufacturing |clinical |"
     r"pharmacy )qa (?:techs?|technicians?|specialists?))\b",
     "quality assurance specialists", "checks work against quality standards, records problems and follows up on corrections"),
    ("Building engineer", "building-engineer", r"^(?!.*\b(?:software|product|marine|vessel|ship|aircraft|train|construction|structural|design|civil)\b)"
     r".*\b(?:(?:building|operating|stationary) engineers?|chief engineer\b.*\b(?:buildings?|hotel|facilities|property|maintenance|hvac|apartments?|resort)|(?:building|hotel|"
     r"facilities|property|resort) chief engineer)\b",
     "building engineers", "operates and maintains building systems such as heating, cooling and power equipment"),
    ("Bus monitor", "bus-monitor", r"\bbus (?:monitors?|attendants?|aides?|assistants?)\b",
     "bus monitors", "helps riders board and leave the bus and watches over them during the trip"),
    ("Surveyor", "surveyor", r"^(?!.*\b(?:quantity|cost|insurance|claims?|damage|desk|building surveyor|marine|health|nurse|asbestos|radiation|telephone|opinion|marketing|"
     r"market|research|hospital|gas leak|flow|valuation|energy|solar|water quality)\b)"
     r".*\b(?:(?:land|site|construction|field|mine|utility|boundary|licensed|professional|project|geodetic) surveyors?|survey (?:party chief|crew chief|technicians?|techs?|"
     r"instrument (?:operators?|persons?)|cad technicians?|field technicians?)|^surveyor)\b",
     "surveyors", "measures and maps sites, boundaries and features for property records or construction"),
    ("Document controller", "document-controller", r"^(?!.*\b(?:software|engineer|developer|financial)\b).*\bdocuments? control(?:lers?| (?:specialists?|coordinators?|"
     r"administrators?|associates?|clerks?|assistants?|leads?|managers?|technicians?|analysts?|officers?|supervisors?))\b",
     "document controllers", "keeps track of document revisions and makes sure people have the approved versions"),
]

# Categories: (slug, name, what kind of work it is, role slugs in the order shown). The first 25 role slugs come from ROLES in build.py.
FAMILIES = [
    ("software-development", "Software development", "writing the programs behind websites, apps, games and devices",
     ["software-engineer", "backend-engineer", "frontend-engineer", "full-stack-engineer", "mobile-engineer", "web-developer", "product-engineer", "game-developer", "embedded-engineer",
      "systems-software", "graphics-engineer", "qa-engineer", "automation-engineer", "software-architect", "staff-engineer", "tech-lead", "founding-team", "engineering-manager", "developer-advocate", "business-systems",
      "java-developer", "python-developer", "go-developer", "rust-developer", "cpp-developer", "dotnet-developer", "ruby-developer", "nodejs-developer", "react-developer",
      "javascript-developer", "kotlin-developer", "angular-vue-developer", "ios-developer", "android-developer", "cross-platform-mobile", "sql-developer",
      "desktop-developer", "browser-engineer", "programmer", "senior-software-engineer", "junior-software-engineer", "engineering-intern", "platform-engineer",
      "api-developer", "payments-engineer", "distributed-systems-engineer", "storage-engineer", "compiler-engineer", "kernel-engineer", "gpu-performance-engineer",
      "search-engineer", "growth-engineer", "trading-systems-engineer", "open-source", "firmware-engineer", "game-programmer", "observability-engineer",
      "kubernetes-engineer", "enterprise-architect", "flight-software", "vp-engineering"]),
    ("ai-machine-learning", "AI and machine learning", "building programs that learn from data, and putting them to work",
     ["machine-learning-engineer", "ai-engineer", "research-scientist", "computer-vision", "mlops", "applied-ai", "forward-deployed-engineer", "ai-trainer",
      "gpu-performance-engineer", "nlp-engineer", "ai-safety", "reinforcement-learning", "llm-researcher", "inference-engineer", "ai-product-manager", "phd"]),
    ("data-analytics", "Data and analytics", "collecting data and turning it into answers",
     ["data-scientist", "data-engineer", "data-analyst", "analytics-engineer", "business-analyst", "quant", "pricing", "research-analyst", "analyst", "data-governance",
      "statistician", "bi-developer", "experimentation", "product-analyst", "reporting-analyst", "data-leader", "gis", "marketing-analyst", "economist"]),
    ("cloud-devops-it", "Cloud, DevOps and IT", "keeping servers, networks and office technology running",
     ["devops-engineer", "site-reliability-engineer", "cloud-engineer", "systems-engineer", "network-engineer", "database-administrator", "it-support", "data-center", "support-engineer", "system-administrator",
      "platform-engineer", "storage-engineer", "observability-engineer", "kubernetes-engineer", "identity-access-management", "telecom-engineer", "help-desk", "it-manager",
      "endpoint-engineer", "itsm", "enterprise-architect", "salesforce", "sap", "workday", "erp-specialist", "it-project-manager", "technology-consultant"]),
    ("security", "Security", "protecting systems, buildings and users from attacks and fraud",
     ["cybersecurity", "security-engineer", "security-analyst", "penetration-tester", "security-compliance", "fraud-risk", "trust-safety", "privacy", "physical-security",
      "identity-access-management", "ai-safety", "cloud-security", "application-security", "security-architect", "detection-engineer", "threat-intelligence",
      "vulnerability-management", "ciso", "information-security", "soc-analyst", "investigations", "cryptographer", "industrial-security", "ot-security",
      "business-continuity", "fire-protection", "defense", "intelligence-analyst", "law-enforcement"]),
    ("product-project", "Product and project management", "deciding what gets built and making sure it ships",
     ["product-manager", "program-manager", "technical-program-manager", "project-manager", "product-operations", "scrum-master", "business-operations", "chief-of-staff", "consulting",
      "ai-product-manager", "technical-product-manager", "growth-product-manager", "data-product-manager", "associate-product-manager", "group-product-manager",
      "product-owner", "head-of-product", "project-coordinator", "it-project-manager", "engagement-manager", "technology-consultant", "process-improvement",
      "change-management", "professional-services", "hardware-program-manager", "construction-manager"]),
    ("design-creative", "Design and creative", "how products, brands and videos look and read",
     ["product-designer", "ux-researcher", "graphic-designer", "content-designer", "video-motion", "game-developer", "audio",
      "game-designer", "ux-designer", "ui-designer", "brand-designer", "art-director", "creative-director", "design-systems", "motion-designer", "video-editor", "3d-artist",
      "game-artist", "industrial-designer", "producer", "photographer",
      "interior-designer", "architect"]),
    ("marketing-communications", "Marketing and communications", "making a product known and bringing customers in",
     ["marketing-manager", "product-marketing", "growth-marketing", "content-writer", "seo", "advertising", "social-media", "community-manager", "communications", "events", "ecommerce", "growth",
      "brand-marketing", "field-marketing", "partner-marketing", "lifecycle-marketing", "performance-marketing", "demand-generation", "marketing-operations",
      "marketing-analyst", "industry-marketing", "marketing-coordinator", "head-of-marketing", "public-relations", "internal-communications", "influencer-marketing",
      "affiliate-marketing", "digital-marketing", "customer-advocacy", "sponsorships", "growth-manager", "brand-ambassador"]),
    ("sales", "Sales and business development", "finding customers and partners and closing deals",
     ["account-executive", "sales-development", "account-manager", "sales-representative", "sales-manager", "sales-operations", "business-development", "sales-engineer", "solutions-engineer",
      "solutions-architect", "retail", "government",
      "sponsorships", "enterprise-account-executive", "mid-market-account-executive", "smb-account-executive", "territory-sales", "inside-sales", "field-sales",
      "channel-sales", "renewals", "key-account-manager", "regional-sales-director", "sales-enablement", "proposal-manager", "sales-coordinator", "real-estate-agent",
      "insurance-agent", "automotive-sales", "retail-sales-associate", "vip-relationship", "partner-manager", "value-engineer", "industry-specialist", "public-sector-sales",
      "vp-sales"]),
    ("customer-service", "Customer service and support", "helping customers after they have bought",
     ["customer-support", "customer-success-manager", "support-engineer", "technical-account-manager", "implementation", "trust-safety", "bilingual",
      "renewals", "call-center", "customer-experience", "client-services", "support-manager", "escalations", "customer-education", "professional-services",
      "customer-success-specialist", "chat-support", "merchant-support"]),
    ("accounting-finance", "Accounting and finance", "keeping the books, planning the money and managing risk",
     ["accounting", "financial-analyst", "tax", "treasury", "payroll", "audit", "fraud-risk", "investment", "trader", "quant", "insurance", "lending", "pricing", "payments", "analyst",
      "erp-specialist", "investigations", "insurance-agent", "accounts-payable", "accounts-receivable", "billing-specialist", "revenue-accountant", "financial-reporting",
      "controller", "cost-accountant", "fund-accountant", "bookkeeper", "senior-accountant", "indirect-tax", "investment-banking", "portfolio-manager", "investor-relations",
      "credit-analyst", "risk-manager", "fraud-analyst", "aml-kyc", "internal-controls", "actuary", "underwriter", "claims-adjuster", "banking-operations",
      "wealth-management", "mortgage-loan-officer", "finance-manager", "spend-analyst", "stablecoins-tokenization", "prediction-markets", "market-maker", "cfo", "bank-teller", "personal-banker", "financial-advisor"]),
    ("legal-compliance", "Legal and compliance", "contracts, regulators and the rules a company must follow",
     ["legal-counsel", "paralegal", "compliance", "privacy", "policy", "security-compliance", "government",
      "aml-kyc", "internal-controls", "contract-manager", "general-counsel", "commercial-counsel", "employment-counsel", "litigation", "intellectual-property",
      "regulatory-affairs", "legal-intern", "corporate-governance", "compliance-officer", "policy-analyst", "government-contracts", "law-enforcement", "public-administration",
      "police-officer"]),
    ("hr-recruiting", "HR and recruiting", "hiring people and looking after them once they are in",
     ["recruiter", "technical-recruiter", "human-resources", "compensation-benefits", "training", "payroll",
      "workday", "internal-communications", "employment-counsel", "hr-business-partner", "hr-generalist", "hr-coordinator", "people-operations", "employee-relations",
      "hr-director", "hris", "workforce-management", "instructional-designer", "recruiting-coordinator", "sourcer", "executive-recruiter", "recruiting-operations",
      "university-recruiter", "benefits-specialist", "employee-experience", "organizational-development", "corporate-trainer"]),
    ("operations-administration", "Operations and administration", "keeping the business and the office running",
     ["operations-manager", "business-operations", "executive-assistant", "workplace", "supply-chain", "procurement", "ehs", "chief-of-staff", "coordinator", "operators",
      "process-improvement", "change-management", "sales-coordinator", "spend-analyst", "buyer", "strategic-sourcing", "supplier-quality", "contract-manager",
      "workforce-management", "office-manager", "receptionist", "administrative-assistant", "operations-analyst", "business-continuity", "facilities-manager", "real-estate",
      "property-manager", "travel-coordinator", "supervisor", "general-manager", "founders-office", "program-coordinator", "fundraising-grants", "procurement-operations",
      "coo",
      "assistant-manager", "scheduler", "household-manager", "sustainability", "document-controller"]),
    ("hardware-engineering", "Hardware and engineering", "designing and building physical things: chips, machines, vehicles, rockets",
     ["hardware-engineer", "electrical-engineer", "mechanical-engineer", "robotics", "aerospace", "optics", "materials-engineer", "manufacturing", "test-engineer", "technician", "field-service", "construction", "energy", "operators",
      "firmware-engineer", "rf-engineer", "quantum", "simulation-engineer", "ot-security", "industrial-designer", "supplier-quality", "propulsion-engineer", "avionics",
      "structural-engineer", "thermal-engineer", "gnc-engineer", "flight-software", "launch-operations", "mission-operations", "automotive-engineer", "battery-engineer",
      "power-electronics", "power-systems", "asic-engineer", "design-verification", "fpga-engineer", "analog-engineer", "pcb-engineer", "electrical-technician",
      "harness-engineer", "mechanical-technician", "controls-engineer", "manufacturing-engineer", "quality-engineer", "quality-inspector", "production-supervisor",
      "production-worker", "production-planner", "packaging-engineer", "tooling-engineer", "additive-manufacturing", "composites", "semiconductor-fab", "cad-designer",
      "mechanical-design", "fabrication-technician", "robot-operator", "av-operator", "drone", "defense-systems", "hardware-program-manager", "construction-manager",
      "estimator", "civil-engineer", "environmental-engineer", "fire-protection", "solar", "oil-gas", "ev-charging", "power-plant-operator", "geologist-mining", "defense",
      "architect", "surveyor", "quality-assurance-specialist"]),
    ("skilled-trades", "Skilled trades", "hands-on work with tools: wiring, pipes, welding, machining, repairs and building sites",
     ["electrician", "hvac-technician", "welder", "machinist", "mechanic", "maintenance-technician", "plumber-pipefitter", "construction-laborer", "superintendent",
      "fiber-technician", "janitor-cleaner", "technician", "construction", "electrical-technician", "production-supervisor", "production-worker", "fabrication-technician",
      "construction-manager", "assembler", "carpenter", "landscaper", "painter", "car-detailer", "pest-control-technician", "diesel-mechanic", "aircraft-mechanic", "millwright", "roofer",
      "tree-trimmer", "building-engineer"]),
    ("logistics-transport", "Logistics, warehouse and transport", "moving and storing goods and people: warehouses, freight, fleets and drivers",
     ["supply-chain", "warehouse-associate", "logistics-coordinator", "supply-chain-planner", "inventory-specialist", "freight-forwarding", "fleet-manager",
      "delivery-driver", "driver-chauffeur", "operators", "customs-trade", "aviation-operations", "production-planner", "av-operator",
      "truck-driver", "forklift-operator", "bus-driver", "dispatcher", "pilot",
      "mover", "bus-monitor"]),
    ("writing-translation", "Writing, editing and translation", "explaining things in words, in one language or several",
     ["technical-writer", "content-writer", "content-designer", "localization", "bilingual",
      "proposal-manager", "medical-writer", "interpreter"]),
    ("science-healthcare", "Science and healthcare", "laboratory research and work with patients",
     ["life-sciences", "healthcare", "research-scientist", "nursing", "mental-health", "clinical-research",
      "quantum", "environmental-engineer", "geologist-mining", "nurse-practitioner", "physician", "physician-assistant", "pharmacist", "pharmacy-technician",
      "rehab-therapist", "mental-health-counselor", "care-coordinator", "health-coach", "medical-coder", "healthcare-administrator", "medical-director", "medical-writer",
      "clinical-research-coordinator", "medical-science-liaison", "public-health", "clinical-informatics", "lab-technician", "bioinformatics", "chemist", "biologist",
      "process-development", "phd", "research-program-manager", "medical-assistant", "patient-care-technician", "home-health-aide",
      "certified-nursing-assistant", "phlebotomist", "respiratory-therapist", "dental-assistant", "behavior-technician", "social-worker",
      "licensed-practical-nurse", "speech-language-pathologist", "radiologic-technologist", "veterinary-technician", "dental-hygienist",
      "caregiver", "surgical-technologist", "sonographer", "emt-paramedic", "sterile-processing-technician", "patient-access-representative",
      "physical-therapist-assistant", "occupational-therapy-assistant", "medical-laboratory-scientist",
      "direct-support-professional", "athletic-trainer", "personal-trainer", "dietary-aide",
      "registered-nurse", "physical-therapist", "occupational-therapist", "veterinarian", "dietitian", "psychologist", "dentist",
      "mri-technologist", "ct-technologist", "nurse-anesthetist", "optometrist", "audiologist", "massage-therapist",
      "cardiovascular-technologist", "radiation-therapist", "nuclear-medicine-technologist", "ophthalmic-technician", "optician", "behavior-analyst", "medication-aide", "chaplain", "podiatrist",
      "scheduler", "monitor-technician", "endoscopy-technician", "anesthesia-technician", "sleep-technologist", "medical-records-specialist"]),
    ("education-training", "Education and training", "teaching people, in classrooms, online or at work",
     ["education", "training", "ai-trainer",
      "customer-education", "instructional-designer", "professor", "education-program-manager", "corporate-trainer", "preschool-teacher", "sports-coach", "substitute-teacher",
      "special-education-teacher", "teacher-assistant", "tutor", "childcare-worker", "personal-trainer", "recreation-worker", "teacher",
      "librarian"]),
    ("retail-hospitality", "Retail, food and facilities", "shops, kitchens, buildings and the people who run them",
     ["retail", "hospitality", "workplace", "physical-security", "technician",
      "brand-ambassador", "retail-sales-associate", "facilities-manager", "maintenance-technician", "janitor-cleaner", "property-manager", "pharmacy-technician", "barista",
      "chef-cook", "food-service-worker", "hotel-guest-services", "casino", "store-manager", "grocery-associate", "visual-merchandiser", "hair-stylist",
      "security-officer", "restaurant-server", "bartender", "cashier", "lifeguard", "restaurant-host", "stocker", "dishwasher", "housekeeper", "busser", "pet-groomer", "dietary-aide", "valet", "concierge", "baker", "animal-caretaker", "butcher",
      "assistant-manager", "loss-prevention", "tour-guide", "fitness-manager", "laundry-attendant"]),
    ("languages", "Jobs by language", "work that needs a second language besides English",
     ["bilingual", "german-speaking", "french-speaking", "spanish-speaking", "japanese-speaking", "portuguese-speaking", "chinese-speaking", "italian-speaking", "dutch-speaking", "korean-speaking", "localization",
      "arabic-speaking", "polish-speaking", "turkish-speaking", "russian-speaking", "hebrew-speaking", "thai-speaking", "vietnamese-speaking", "indonesian-speaking",
      "nordic-speaking", "ukrainian-speaking", "filipino-speaking", "cee-speaking"]),
    ("crypto-web3", "Crypto and web3", "blockchains, trading and the companies built on them",
     ["blockchain-engineer", "smart-contract-engineer", "trader", "quant", "research-analyst", "compliance", "community-manager", "payments",
      "trading-systems-engineer", "vip-relationship", "aml-kyc", "custody-wallets", "stablecoins-tokenization", "defi", "exchange-operations", "prediction-markets",
      "market-maker"]),
    ("leadership", "Leadership", "running a company, a department or a team",
     ["executive", "director", "engineering-manager", "sales-manager", "chief-of-staff",
      "it-manager", "data-leader", "ciso", "group-product-manager", "head-of-product", "creative-director", "head-of-marketing", "regional-sales-director", "support-manager",
      "controller", "general-counsel", "hr-director", "general-manager", "cfo", "coo", "vp-sales", "vp-engineering"]),
    ("internships-entry-level", "Internships and first jobs", "placements during studies and jobs that need little or no experience",
     ["intern", "sales-development", "customer-support", "ai-trainer", "retail", "coordinator",
      "junior-software-engineer", "engineering-intern", "associate-product-manager", "marketing-coordinator", "legal-intern", "hr-coordinator", "university-recruiter",
      "administrative-assistant", "summer-intern", "apprentice", "fellowship-residency"]),
]

# Hands-on work (2 Dec 2026). "Portfolio ideas for a dishwasher" and "LinkedIn profile tips for a truck driver" read oddly: work done in
# person with tools, machines, vehicles, goods, food or patients is hired on a license or card, references, a work history and the shifts a
# person can work. The how-to-become page of such work has "What to bring and show an employer as a …" and "Your profile on job sites as
# a …" in their place (build.py, built from the page's own texts and postings). Hands-on: a kind of work in any of HANDS_ON_FAMILIES (not
# only its first family), except the planners, managers and office work there (DESK_IN_HANDS_ON), plus HANDS_ON_MORE from other families:
# bedside care, technicians and licensed patient care in healthcare, technicians and operators in hardware, police, tellers. Talk therapy,
# lab science, teaching and every other kind of work are desk jobs and keep the portfolio and LinkedIn sections as they were.
HANDS_ON_FAMILIES = ("skilled-trades", "logistics-transport", "retail-hospitality")
DESK_IN_HANDS_ON = {"superintendent", "construction", "construction-manager", "production-supervisor", "production-planner", "supply-chain",
                    "logistics-coordinator", "supply-chain-planner", "freight-forwarding", "fleet-manager", "customs-trade", "aviation-operations",
                    "workplace", "brand-ambassador", "facilities-manager", "property-manager", "store-manager", "visual-merchandiser", "dispatcher",
                    "assistant-manager", "fitness-manager"}
HANDS_ON_MORE = {"nursing", "licensed-practical-nurse", "nurse-practitioner", "physician-assistant", "physician", "pharmacist", "rehab-therapist",
                 "speech-language-pathologist", "respiratory-therapist", "medical-assistant", "patient-care-technician", "home-health-aide",
                 "certified-nursing-assistant", "caregiver", "phlebotomist", "dental-assistant", "dental-hygienist", "behavior-technician",
                 "radiologic-technologist", "sonographer", "surgical-technologist", "sterile-processing-technician", "emt-paramedic",
                 "veterinary-technician", "mechanical-technician", "quality-inspector", "robot-operator", "field-service", "power-plant-operator",
                 "fire-protection", "apprentice", "police-officer", "bank-teller", "direct-support-professional", "athletic-trainer",
                 "personal-trainer", "recreation-worker", "registered-nurse", "physical-therapist", "occupational-therapist",
                 "veterinarian", "dentist", "mri-technologist", "ct-technologist", "nurse-anesthetist", "optometrist", "audiologist",
                 "massage-therapist", "cardiovascular-technologist", "radiation-therapist", "nuclear-medicine-technologist", "ophthalmic-technician",
                 "optician", "medication-aide", "podiatrist", "monitor-technician", "endoscopy-technician", "anesthesia-technician",
                 "sleep-technologist", "surveyor", "household-manager"}
_FAMS_OF = {}
for _f, _, _, _slugs in FAMILIES:
    for _s in _slugs: _FAMS_OF.setdefault(_s, set()).add(_f)


def hands_on(slug):
    """True for a kind of work done with the hands on shifts (see HANDS_ON_FAMILIES), False for a desk job."""
    return slug in HANDS_ON_MORE or (slug not in DESK_IN_HANDS_ON and bool(_FAMS_OF.get(slug, set()) & set(HANDS_ON_FAMILIES)))


# Role names whose first word is a proper name and keeps its capital inside a sentence ("jobs for a Java developer"). build.py's
# rlow() keeps these only once it reads them: KEEP_CAP |= roles_info.KEEP_CAP.
KEEP_CAP = {"Java", "Python", "Go", "Rust", "C++", "Ruby", "Node.js", "React", "Kotlin", "Angular", "Android", "Salesforce", "Workday",
            "Arabic", "Polish", "Turkish", "Russian", "Hebrew", "Thai", "Vietnamese", "Indonesian", "Nordic", "Ukrainian", "Filipino"}

# plain lines and plurals for the roles defined in build.py
BASE_INFO = {
    "software-engineer": ("software engineers", "writes and maintains the code a product is made of"),
    "backend-engineer": ("backend engineers", "writes the part of a product that runs on servers: the data, the rules, the connections to other systems"),
    "frontend-engineer": ("frontend engineers", "builds the part of a website or app that people see and click"),
    "full-stack-engineer": ("full-stack engineers", "builds both sides of a product: what people see and the server behind it"),
    "mobile-engineer": ("mobile engineers", "builds apps for iPhone and Android"),
    "devops-engineer": ("DevOps engineers", "automates how code is tested, released and run, so releases are fast and safe"),
    "site-reliability-engineer": ("site reliability engineers", "keeps a large service up and fast, and fixes it when it breaks, day or night"),
    "data-engineer": ("data engineers", "builds the pipelines that collect a company’s data and put it where analysts can use it"),
    "data-scientist": ("data scientists", "finds patterns in data and builds models that predict what will happen"),
    "data-analyst": ("data analysts", "answers business questions with numbers: reports, dashboards, experiments"),
    "machine-learning-engineer": ("machine learning engineers", "builds and runs AI models inside real products"),
    "cybersecurity": ("cybersecurity specialists", "defends systems against attackers: finds weak points, watches for break-ins, responds to incidents"),
    "qa-engineer": ("QA engineers", "tests software before users see it, by hand and with automatic tests"),
    "embedded-engineer": ("embedded engineers", "writes the software that runs inside devices, from headphones to cars"),
    "blockchain-engineer": ("blockchain engineers", "builds blockchains and the programs, called smart contracts, that run on them"),
    "engineering-manager": ("engineering managers", "leads a team of engineers: hires, plans the work, looks after people’s growth"),
    "product-manager": ("product managers", "decides what a product team builds next and why, based on what users and the business need"),
    "product-designer": ("product designers", "designs how an app or website looks and works, screen by screen"),
    "program-manager": ("program and project managers", "plans projects that involve many teams and keeps them on schedule"),
    "solutions-engineer": ("solutions engineers", "is the technical half of a sales team: shows customers how the product solves their problem and helps them set it up"),
    "it-support": ("IT support specialists", "keeps a company’s own laptops, accounts and office systems working"),
    "account-executive": ("account executives", "runs sales deals from first meeting to signed contract"),
    "customer-success-manager": ("customer success managers", "makes sure customers get value from what they bought, so they stay and renew"),
    "marketing-manager": ("marketing managers", "plans and runs campaigns that bring in customers"),
    "recruiter": ("recruiters", "finds candidates, interviews them and guides them through hiring"),
}

INFO = {r[1]: (r[3], r[4]) for r in MORE_ROLES} | BASE_INFO


def what(slug, name=""):
    """'A backend engineer writes the part of a product…' as a full sentence, or an empty string."""
    w = INFO.get(slug, ("", ""))[1]
    return (w[0].upper() + w[1:] + ".") if w else ""


# The person who does the work, for the roles whose name is a field or an activity and not a person.
#
# Most role names are a person ("Software engineer", "Account executive") and fit any sentence. More than a hundred are a field
# ("Customer support", "Accounting", "Compliance", "German speaking"), and a sentence that needs a person read wrong with them:
# "How to become a customer support", "How to hire a compliance", "Is AI replacing customer supports?". PERSON gives each of
# them the word for the person, written as it stands inside a sentence (lower case unless it starts with an acronym or a proper
# name):
#
#     PERSON[role slug] = "customer support specialist"                       # the plural adds an s
#     PERSON[role slug] = ("corporate secretary", "corporate secretaries")    # with its plural, where the plural is not regular
#
# Pages use it only where a person is meant: "How to become a customer support specialist", "What does an accountant do?",
# "years of experience as a compliance analyst". Where the field is meant, the role's name stays: "Customer support jobs",
# "Accounting interview questions", "Compliance salary". build.py reads it through person() and persons() below.
#
# How a form was chosen (checked on 17 Nov 2026 against the titles in data/jobs.json that the role's own rule matches):
# 1. the title our postings use most for that work, among the titles that name the field: "customer support specialist" (32
#    postings) before "representative" and "agent"; "compliance analyst" (48) before "compliance officer" (27);
# 2. a hands-on title before a rank, when at least five postings use the hands-on one: "tax analyst", not "tax manager",
#    because the pages also say "a beginner …" and "an entry-level …"; where the manager is the hands-on job and nobody posts
#    another title, it stays ("communications manager", "product operations manager");
# 3. never the name of another role: the "Cybersecurity" page is not headed "security engineer" and "Human resources" is not
#    "HR business partner", because those pages exist and two pages would carry one headline;
# 4. where the postings give no clear title (few postings, or many professions under one field), the singular of the plural
#    the role already had ("trust and safety specialist"), or a plain word for the people of the field ("retail worker").
# Keep a form within 31 characters: "How to Become a …" and the site name have to fit a title of 65.
# A new role named after a field needs an entry here; `python3 roles_info.py` fails without one.
PERSON = {
    "loss-prevention": "loss prevention specialist", "sustainability": "sustainability specialist",
    # the first 25 roles (ROLES in build.py)
    "cybersecurity": "cybersecurity engineer", "it-support": "IT support specialist",
    # software, data and AI
    "applied-ai": "applied AI engineer", "mlops": "ML infrastructure engineer", "founding-team": "founding hire",
    "developer-advocate": "developer advocate", "data-center": "data center technician", "business-systems": "business systems analyst",
    "system-administrator": "system administrator", "ai-trainer": "AI trainer", "ai-safety": "AI safety specialist",
    "experimentation": "experimentation specialist", "data-governance": "data governance specialist", "quantum": "quantum engineer",
    "phd": "PhD intern", "fellowship-residency": "fellow",
    # security and risk
    "security-analyst": "security analyst", "security-compliance": "GRC analyst", "trust-safety": "trust and safety specialist",
    "physical-security": "security officer", "identity-access-management": "IAM engineer", "itsm": "ITSM specialist",
    "law-enforcement": "law enforcement specialist", "pricing": "pricing analyst",
    # product, projects, design
    "product-operations": "product operations manager", "business-operations": "strategy and operations manager", "consulting": "consultant",
    "process-improvement": "process improvement specialist", "video-motion": "motion designer", "audio": "audio engineer",
    # marketing
    "growth-marketing": "growth marketer", "seo": "SEO manager", "advertising": "advertising specialist",
    "communications": "communications manager", "ecommerce": "e-commerce manager", "influencer-marketing": "influencer marketing manager",
    "growth": "growth specialist",
    # sales and customers
    "sales-operations": "sales operations analyst", "business-development": "business development manager", "retail": "retail worker",
    "sales-coordinator": "deal desk analyst", "public-sector-sales": "public sector account executive",
    "customer-support": "customer support specialist", "implementation": "implementation consultant",
    "merchant-support": "merchant support specialist",
    # finance
    "accounting": "accountant", "tax": "tax analyst", "treasury": "treasury analyst", "payroll": "payroll specialist",
    "audit": "internal auditor", "investment": "investment analyst", "insurance": "insurance specialist", "lending": "loan officer",
    "financial-reporting": "financial reporting accountant", "banking-operations": "banking operations analyst",
    "wealth-management": "wealth manager", "payments": "payments specialist", "procurement": "procurement specialist",
    # legal, compliance, policy
    "paralegal": "paralegal", "compliance": "compliance analyst", "privacy": "privacy counsel",
    "policy": "policy manager", "litigation": "litigation lawyer", "corporate-governance": ("corporate secretary", "corporate secretaries"),
    "public-administration": "public administrator",
    # people and the office
    "human-resources": "HR specialist", "compensation-benefits": "compensation analyst", "training": "trainer",
    "workplace": "workplace coordinator", "business-continuity": "business continuity manager",
    "founders-office": "special projects manager", "fundraising-grants": "fundraiser",
    # supply, hardware, building
    "supply-chain": "supply chain planner", "ehs": "safety engineer", "construction": "construction manager",
    "optics": "optical engineer", "robotics": "robotics engineer", "manufacturing": "production engineer",
    "field-service": "field service technician", "launch-operations": "launch engineer",
    "mission-operations": "mission operations engineer", "estimator": "cost estimator", "fire-protection": "fire protection engineer",
    "power-plant-operator": "power plant operator", "defense": "defense specialist", "freight-forwarding": "freight forwarding specialist",
    "energy": "energy specialist", "government": "government specialist",
    # science, health, teaching, hospitality
    "life-sciences": "life scientist", "healthcare": "healthcare worker", "nursing": "nurse", "mental-health": "therapist",
    "clinical-research": "clinical research associate", "public-health": "public health specialist", "education": "instructor",
    "hospitality": "hospitality worker", "hotel-guest-services": "guest services specialist", "casino": "casino worker",
    # crypto
    "exchange-operations": "exchange operations specialist", "prediction-markets": "prediction markets specialist",
    # languages
    "bilingual": "bilingual professional", "localization": "localization specialist",
    "german-speaking": "German speaker", "french-speaking": "French speaker", "spanish-speaking": "Spanish speaker",
    "japanese-speaking": "Japanese speaker", "portuguese-speaking": "Portuguese speaker", "chinese-speaking": "Chinese speaker",
    "italian-speaking": "Italian speaker", "dutch-speaking": "Dutch speaker", "korean-speaking": "Korean speaker",
    "arabic-speaking": "Arabic speaker", "polish-speaking": "Polish speaker", "turkish-speaking": "Turkish speaker",
    "russian-speaking": "Russian speaker", "hebrew-speaking": "Hebrew speaker", "thai-speaking": "Thai speaker",
    "vietnamese-speaking": "Vietnamese speaker", "indonesian-speaking": "Indonesian and Malay speaker",
    "nordic-speaking": ("speaker of Nordic languages", "speakers of Nordic languages"), "ukrainian-speaking": "Ukrainian speaker",
    "filipino-speaking": "Filipino speaker",
    "cee-speaking": ("speaker of Central and Eastern European languages", "speakers of Central and Eastern European languages"),
}

# The last word of a name that is a person ("Software engineer", "Chief of staff" and "Head of product" start with theirs).
# test() uses it to find the names that are not, so that a new field cannot be added without a person form.
PERSON_WORDS = ("accountant actuary adjuster administrator advisor advocate agent ambassador analyst animator architect artist assistant associate auditor "
                "banker guide librarian monitor mover scheduler surveyor trimmer butcher caretaker chaplain cutter podiatrist "
                "barista biller biologist chauffeur chemist cleaner consultant controller cook coordinator counsel counselor courier cryptographer "
                "cto designer developer dietitian director driver economist editor electrician engineer estimator executive fellow fundraiser "
                "generalist grad hire inspector instructor intern lawyer lead lecturer liaison machinist manager marketer mechanic merchandiser "
                "nurse officer operator owner paralegal partner pharmacist physician pipefitter planner practitioner producer professional "
                "programmer receptionist recruiter representative researcher scientist secretary sourcer speaker specialist statistician "
                "superintendent supervisor technician tester therapist trader trainee trainer underwriter vp welder worker writer "
                "aide coach stylist teacher teller phlebotomist pathologist technologist hygienist server bartender cashier caregiver sonographer lifeguard paramedic host assembler stocker dishwasher carpenter attendant paraprofessional tutor nanny groundskeeper runner busser interpreter groomer bather painter dispatcher concierge pilot photographer detailer valet veterinarian psychologist dentist nutritionist anesthetist optometrist audiologist optician decorator roofer").split()
PERSON_NAME = re.compile(r"\b(?:" + "|".join(PERSON_WORDS) + r")$|^(?:Head|Chief|Director) |\bVP of\b|^speaker of ", re.I)


def person(slug, name):
    """The person who does this work, in the singular: PERSON's form for a field, the name itself for a role named after a person."""
    p = PERSON.get(slug)
    return (p if isinstance(p, str) else p[0]) if p else name


def persons(slug, many):
    """The same in the plural. `many` is the role's plural for sentences (INFO); it is used for a role named after a person."""
    p = PERSON.get(slug)
    return (p + "s" if isinstance(p, str) else p[1]) if p else many


def test():
    import build                                                         # the first 25 roles are named there; build.py does not run on import
    names = {s: nm for nm, s, _ in build.ROLES}
    bare = lambda nm: re.sub(r"\s*\(.*?\)", "", nm)                      # "Financial analyst (FP&A)" is a financial analyst
    assert PERSON.keys() <= names.keys(), sorted(PERSON.keys() - names.keys())
    missing = [f"{s} ({nm})" for s, nm in names.items() if not PERSON_NAME.search(bare(nm)) and s not in PERSON]
    assert not missing, "named after a field, with no person form in PERSON: " + ", ".join(missing)
    taken, seen = {nm.lower(): s for s, nm in names.items()}, {}
    for s, p in PERSON.items():
        one, many = person(s, ""), persons(s, "")
        assert PERSON_NAME.search(one), f"{s}: “{one}” does not name a person"
        assert one == build.rlow(one) and one == one.strip(), f"{s}: “{one}” is not written as it stands inside a sentence"
        assert taken.get(one.lower(), s) == s, f"{s}: “{one}” is the name of another role ({taken.get(one.lower())})"
        assert one.lower() not in seen, f"{s} and {seen.get(one.lower())} share “{one}”"
        assert len(one) <= 31 or s.endswith("-speaking"), f"{s}: “{one}” is too long for a title ({len(one)} characters, 31 at most)"
        assert isinstance(p, str) or (len(p) == 2 and p[1] != p[0] + "s"), f"{s}: the plural is given only where it is not regular"
        assert many != one, s
        seen[one.lower()] = s
    assert person("customer-support", "Customer support") == "customer support specialist" and persons("customer-support", "") == "customer support specialists"
    assert person("software-engineer", "Software engineer") == "Software engineer" and persons("software-engineer", "software engineers") == "software engineers"
    assert persons("corporate-governance", "") == "corporate secretaries" and build.art(person("accounting", "")) == "an"
    # hands-on work: each exception stands in a hands-on family, each addition outside them, and both name a kind of work that exists
    hof = set(HANDS_ON_FAMILIES)
    assert all(_FAMS_OF.get(s, set()) & hof for s in DESK_IN_HANDS_ON), sorted(s for s in DESK_IN_HANDS_ON if not _FAMS_OF.get(s, set()) & hof)
    assert not any(_FAMS_OF.get(s, set()) & hof for s in HANDS_ON_MORE), sorted(s for s in HANDS_ON_MORE if _FAMS_OF.get(s, set()) & hof)
    assert all(s in _FAMS_OF for s in HANDS_ON_MORE), sorted(HANDS_ON_MORE - _FAMS_OF.keys())
    assert all(hands_on(s) for s in ("dishwasher", "truck-driver", "electrician", "licensed-practical-nurse", "physical-security", "technician", "retail"))
    assert not any(hands_on(s) for s in ("software-engineer", "supply-chain-planner", "store-manager", "social-worker", "lab-technician", "preschool-teacher"))
    assert all(hands_on(s) for s in ("loss-prevention", "tree-trimmer", "bus-monitor", "surveyor", "building-engineer", "monitor-technician", "household-manager"))
    assert not any(hands_on(s) for s in ("assistant-manager", "fitness-manager", "architect", "scheduler", "medical-records-specialist", "document-controller"))
    kit =sum(1 for s in PERSON if not s.endswith("-speaking"))
    print(f"roles_info.py: {len(names)} roles, {len(PERSON)} named after a field and given a person form "
          f"({kit} kinds of work, {len(PERSON) - kit} languages), all checks passed")


if __name__ == "__main__":
    test()


# 21 Dec 2026: what a title may not say to stand on a role page. Two readers went through the live titles of all 628 role pages; every line is a
# word of the pattern that also means something else ("community manager" of an apartment house, "speech" in a care home, "$32/hr" on Human
# resources). The browser reads these too (the For you page).
# 24 Dec 2026: the lists of agents and representatives held their managers: 244 of 2,246 jobs under "Chat and email support agent", 174 of 5,929 under "Call center
# representative" ("Manager, Customer Support Training & Development" stood second in Latin America). They have a page of their own (support-manager).
_BOSS = (r"^(?:(?:senior|sr\.?|associated?|assistant|regional|global|deputy|area|general|night|day|shift) )*(?:manager|director|head|supervisor|vice president|[as]?vp|chief|leader)\b"
         r"|^(?!.*\bnon[- ]?(?:manager|supervisor)).*\b(?:manager|director|supervisor|(?:team|shift|group|support|services?|center|centre|care|squad) (?:lead|leader)|teamlead|teamleiter\w*)\b(?! (?:support|assistant|associate|representative|coordinator|desk|specialist))")
ROLE_NOT = {
    # another trade under the same words (the second reader's titles, 24 Dec 2026)
    "medical-assistant": r"\b(?:income tax|tax prep\w*|cpa|cfa|accounting|accountant|certified management)\b",
    "scheduler": r"\b(?:hvac|plumbing|roofing|solar|pest|automotive|salon|electrical)\b",
    "loss-prevention": r"\b(?:attorney|lawyer|paralegal|counsel|estate planning)\b",
    "household-manager": r"\b(?:child (?:protective|welfare)|foster care|social services)\b",
    "mover": r"\btrains? movers?\b|\b(?:railroad|railway|locomotives?)\b",
    "librarian": r"\b(?:asic|vlsi|semiconductors?|ic design|cell library)\b",
    "monitor-technician": r"\b(?:satellites?|aerospace|spacecraft|missiles?|flight test)\b",
    "endoscopy-technician": r"\b(?:endodont\w*|orthodont\w*)\b",
    "building-engineer": r"\b(?:excavat\w*|cranes?|dozers?|backhoe|heavy equipment)\b",
    "bus-monitor": r"\bcan bus\b|\bsoftware\b",
    "software-engineer": r"talent acquisition|talent partner|\bsourcer\b",
    "backend-engineer": r"\brev(?:enue)?\.? cycle\b|auto body|collision|customer support|cpie\b|\bwafer",
    # 24 Dec 2026: of 1,077 jobs in this list 150 were head cashiers ("Front End Lead", "Assistant Manager Front End") and 45 chip plants and chip design
    "frontend-engineer": r"\bcdl\b|\bdrivers?\b|\bloaders?\b|\brf\b|front[- ]?end (?:supervisor|clerk|cashier)|\b(?:asic|rtl|soc|fpga|vlsi|eda|silicon|chip|wafer|cpie|cpi|analog|neuromorphic|interconnect|etch|materials|procurement|suppliers?|supply management|"
                         r"supply chain specialist|equipment maintenance|product (?:& \w+ )?integration|process integration|manufacturing (?:engineering|design|technician|alignment)|central team|expansion planning|global front end planning|front end processing|uniformity)\b|"
                         r"^(?!.*(?:engineer|develop|\bdev\b|software|\bu[ix]\b|web|react|angular|vue|architect|javascript|typescript|html|css|programmer|full.?stack|coder|entwickl|desarrol|ingenier|ingénieur|développ|tech(?:nical)? lead|\bsde\b|\bswe\b|technical staff|builder|design|\bintern|frontend\b))",
    "full-stack-engineer": r"\bdata analyst\b|\bmarketer\b",
    "machine-learning-engineer": r"talent acquisition|\bml (?:replacement|cover)\b|corporate finance|locali[sz]ation tester",
    "cybersecurity": r"underwrit|\bclaims\b|cyber insurance|threat (?:system|load)",
    "blockchain-engineer": r"\bbd\b|business development|country (?:lead|manager)|investigator|risk (?:control )?analyst",
    "product-designer": r"(?:instructional|learning|curriculum|transportation|automotive|mechanical|electrical|civil|structural|interior|solutions?|data cent(?:er|re)|policy|incentive|discipline|assistant) design lead",
    "customer-success-manager": r"\bflooring\b|\bcmdb\b|servicenow.*\bcsm\b|\bcsm\b.*servicenow",
    "recruiter": r"talent community(?! (?:manager|lead|specialist|coordinator|partner|associate))|\btutors?\b|assistant coach",
    "web-developer": r"locali[sz]ation tester|product owner",
    "ai-engineer": r"\bdesigner\b|creative lead|account director|\bauditor\b|hiring managers?\b|provider growth",
    "forward-deployed-engineer": r"deployed (?:attorney|creative)",
    "applied-ai": r"\bsales\b|account executive|\bcounsel\b|\battorney\b",
    "mlops": r"causal inference|\bmarketing\b|\bsales\b",
    "systems-software": r"\bmarketing\b|(?:energy|battery|thermal|cold|self)[- ]storage",
    "graphics-engineer": r"3d[- ]print|large[- ]format|civil 3d|\bcad\b|interior design|\bteacher\b|graphics design\b",
    "staff-engineer": r"chief of staff|chemist|biolog|biosimilar|molecular|protein|preclinical|formulation|pharma|immunolog|oncolog|genomic",
    "automation-engineer": r"\bm&a\b|merger|workforce|airspace|business integration manager",
    "network-engineer": r"memory care|senior living|care (?:associate|partner)|expert network",
    "database-administrator": r"\b(?:inc|llc|ltd|corp|co|company)\.?,? dba\b",
    "support-engineer": r"human resources|librarian|piloted aircraft|compliance manager",
    "research-scientist": r"learning and research|\battorney\b",
    "ai-trainer": r"regulatory affairs|(?:drug|package|food|nutrition) labell?ing",
    "business-analyst": r"^(?!.*\bbusiness (?:systems )?analyst).*(?:\bcyber|\bsecurity\b|\bsoc\b|\bthreat\b|incident response|\bforensic|\bintrusion\b|network defen[cs]e|\bstress analyst|\bcfd\b|\blab(?:oratory)? analyst|latent print|\bmilitary\b|\bdoctrine\b|battlespace|counterspace|precision strike|\bsigdev|\bopir\b|\bgeoint\b|\bosint\b|(?:all[- ]source|geospatial|level|fmv|counter) ?intelligence|^intelligence analyst)",
    "security-compliance": r"credit risk",
    "fraud-risk": r"executive assistant|\bnurse\b|medical coordinator",
    "trust-safety": r"(?:data|business|revenue|payment|asset|pipeline|mechanical|structural|research|academic) integrity",
    "product-operations": r"hydraulic|sales director|account executive|integrated product support",
    "scrum-master": r"logistics|feed delivery|animal nutrition|early works",
    "chief-of-staff": r"administrative assistant",
    "community-manager": r"apartment|housing|^(?!.*\b(?:games?|gaming|social media|discord|web3|crypto|esports|online)\b).*\bassist(?:ant)? community manager|residential community manager|community managers?\b.*\b(?:affordable|lease[- ]?up|residences?|residential|condos?)\b|tax credit|\blihtc\b|\bhud\b|sec(?:tion|\.)? 8|multi[- ]?(?:family|site)|leasing|propert(?:y|ies)|social worker",
    "business-operations": r"creative strategy",
    "content-writer": r"service advisor|card writer|court reporter|\bbim\b",
    "communications": r"\bvendas\b|agente stone|de contas|camp commotion|telecommunications|voice\/data|network (?:systems )?communications|procurement|pré-?venda|préparateur",
    "events": r"life skills|experiential education",
    "sales-development": r"\bdrivers?\b|fulfill?ment|logistics|consignment|warehouse|collections",
    "sales-manager": r"salesforce|chief of staff",
    "sales-representative": r"engineering manager|(?:customer|client) success|seller support|industry coverage|implementation specialist|onboarding coach|technical consultant",
    "business-development": r"software engineer|engineering manager|social worker|forest|instructor|\bparalegal\b|graphic design",
    "retail": r"\bcdl\b|retail bank|\bengineer\b|retail credit risk|retail energy|\baircraft\b|\baviation fuel",
    "customer-support": r"information system security officer|\bisso\b|preschool|home support|outreach and support team|teen support|head start|re-?entry support|reading support|student support",
    "implementation": r"procurement|category manager|implementation science|unit deployment|revenue cycle|recruit",
    "accounting": r"\bux\b|partnership manager|strategic partnerships|(?:pest|correspondence|emergency actions|electric power|hire desk|crew duty|damages) controller|(?:scheduler|operator)\/controller|flight test|malpractice",
    "financial-analyst": r"executive assistant",
    "tax": r"community manager|property manager|leasing|\bux\b|partnerships",
    "investment": r"adventure|common\w*wealth|creative portfolio|\bit (?:asset|portfolio)|a\/v asset|media investment|video and audio|safe portfolio",
    "trader": r"treatment|clinic|otc process|order[- ]to[- ]cash|programmatic trader",
    "lending": r"luxury|designer|librar|donor|\bblending\b|plasma|blood|museum",
    "procurement": r"product designer|buyer protection|recruitment sourcing",
    "compensation-benefits": r"workers?['’]?s?['’]? comp(?:ensation)?\b(?! (?:administrator|specialist|manager|coordinator|analyst))|recruitment compensation|hourly compensation|without compensation|with(?: perm)? benefits|\bw\/? ?benefits|benefits available|\*benefits|(?:great|amazing) benefits",
    "training": r"design enablement|security guard|surg(?:ical)? tech|\brn\b|labor (?:and|&) delivery|re-?enablement|settlement facilitator|account executive|personal training",
    "operations-manager": r"(?:security|soc|cyber|intelligence) operations (?:analyst|specialist)",
    "workplace": r"full[- ]?stack|\bsoftware\b|systems engineer|electrical engineer|security officer|workplace (?:investing|benefits|equity)|custodian platforms",
    "supply-chain": r"site reliability|ai infrastructure|security officer|air defense|\btaser\b|fleet (?:&|and) family|data warehous",
    "ehs": r"social worker|spacecraft|flight safety|(?:public|campus) safety|trust (?:&|and) safety|teacher|content designer|environmental designer|medical surg|therapy, occupational|environmental and food services|\bhiv\b",
    "localization": r"translational|reverse translat",
    "hardware-engineer": r"judicial|paralegal|circuit (?:court|judge|expense|delivery)|machine operator|(?:civil|geotechnical|hvac|ship|remediation) design engineer",
    "mechanical-engineer": r"dental|fashion|apparel|textile|jewel",
    "optics": r"esthetic|optician|optical (?:sales|dispens\w*|administrator|assistant|associate|retail|shop)",
    "materials-engineer": r"\bsales\b|business process",
    "aerospace": r"recruiter|launch operations associate",
    "technician": r"fire ?fighter|police officer|\battorney\b|surg(?:ical)? tech|therapeutic recreation",
    "field-service": r"back[- ]?end|cyber\w*|devsecops|armed security|child ?care|after school|talent acquisition|human resources|therapeutic recreation",
    "life-sciences": r"attorney|patent prosecution|content designer|teacher|tutor|\bdental\b|(?:robotics|hardware|automotive) lab|construction management|(?:economic|index data) research",
    "healthcare": r"security officer|correctional (?:officer|counselor)|cyber\w*|infosec|(?:style|illustration|media specialist|recruitment|student) counselor|psychology (?:teacher|item writer)",
    "hospitality": r"bath designer|kitchen design\b|interior design|security (?:officer|concierge)|kitchener|cook child|counties: cook|captain cook|kitchen install|chef\(fe\) d..quipe|primary care|patient access",
    "executive": r"border patrol|correctional program|(?:executive|administrative|personal) assistant|assistant to|personal driver|(?:section|crew|party|shop|element|canteen|dairy|battalion) chief",
    "smart-contract-engineer": r"\banalyst\b|hedge fund",
    "growth": r"crystal growth|patholog|dentist|career growth|growth (?:track|pathways)|fast-track growth",
    "audio": r"support advisor|investment lead",
    "nursing": r"accounting advisory|nursing industry|\bserver\b",
    "mental-health": r"correctional (?:officer|counselor)|\bages \d|(?:style|illustration|media specialist|woodworking|kids|student|recruitment|fitness) counselor|surgery counselor|agentic designer|sales representative|physiotherap|psychology (?:teacher|item writer)",
    "dutch-speaking": r"dutch (?:wonderland|bros)",
    "french-speaking": r"\bfrench (?:fry|fries|press|toast|laundry|quarter|bakery|bistro|american)\b",
    "italian-speaking": r"\bitalian (?:restaurant|kitchen|cuisine|bakery|market|concept|chef|cook)\b",
    "chinese-speaking": r"\bchinese (?:restaurant|kitchen|cuisine|chef|cook|medicine)\b",
    "polish-speaking": r"\b(?:nail|floor|car|metal|shoe|silver) polish\b|\bpolish.*\b(?:sand(?:er|ing)?|buff|deburr|grind|weld|finish|optics|stone|tile|concrete|machin)|\b(?:sand(?:er|ing)?|buff|deburr|grind|weld|finish|optics|stone|tile|concrete|machin).*\bpolish\b",
    "cee-speaking": r"\bczech republic\b|\bslovak republic\b",
    "programmer": r"(?:video|content|event|public|community|youth|museum|tv|music|channel) programming|community based services",
    "platform-engineer": r"\bauditor\b",
    "storage-engineer": r"tapestry|consultant.*\bssd\b",
    "open-source": r"open[- ]source (?:investigat|intelligence)|\bosint\b",
    "kubernetes-engineer": r"container (?:maintenance|repair)",
    "nlp-engineer": r"life skills|\bcna\b|security (?:representative|specialist)",
    "inference-engineer": r"\bmarketing\b|causal inference",
    "bi-developer": r"interior design|graphic design|\bartist\b|professor",
    "economist": r"paralegal|attorney|litigation|client services",
    "identity-access-management": r"prior auth|special security officer",
    "telecom-engineer": r"health education|career readiness|hours\/year|limited[- ]term",
    "endpoint-engineer": r"regulatory data|business client platforms",
    "detection-engineer": r"\bsales\b|development representative",
    "ot-security": r"trainer and instructor|electrician|mechanic\b|electronic industrial controls",
    "intelligence-analyst": r"infusion|\bnurse\b|marketing intelligence|org insights|artificial intelligence|\battorney\b",
    "law-enforcement": r"attorney|litigation|graphic design|marketing|solutions manager|billing",
    "engagement-manager": r"(?:community|neighborhood|family|employee|volunteer|student|youth|alumni|donor|patient|public|fan|member|recycling &) engagement|marketing and engagement",
    "change-management": r"graphic design",
    "ux-designer": r"learning experience|\bcdl\b|\bdrivers?\b",
    "game-artist": r"make[- ]?up|(?:retail|teaching|graphic|cake|global pro|nail|lash|tattoo) artist|artist brand|shopper|artist[- ]in[- ]residence|artist of texas|pre-?press|packaging",
    "producer": r"benefits producer|insurance|commercial (?:lines )?producer",
    "marketing-analyst": r"language-enabled|regional media analyst",
    "affiliate-marketing": r"\bcounsel\b",
    "energy": r"nuclear medicine|kitchen|utility (?:cook|associate|beverage|forklift|metal finisher)|utility-concierge|\/utility|production utility|energy drink|monster energy|solaris|grid apartments|wind tunnel|medical surg|\bhiv\b",
    "pricing": r"transfer pricing",
    "compliance": r"code enforcement|\(code compliance",
    "account-executive": r"gtm engineer",
    "demand-generation": r"data engineer",
    "coordinator": r"fire ?fighter",
    "payments": r"linguist|translat",
    "marketing-manager": r"\(account executive\)|product manager|partnership growth",
    "business-systems": r"\bcdl\b|\bdrivers?\b",
    "public-relations": r"\bvendas\b|agente stone|de contas|procurement|pré-?venda|préparateur",
    "human-resources": r"^(?!.*\bhuman resources\b).*(?:\d[\d.,]*\s?p?\s?[-\/]?\s?hr\b(?!\s*(?:asst|assistant|spec|specialist|manager|business|partner|generalist))|\bp\/ ?hr\b|\d+h hr\b|hr:tp)",
    "construction": r"\breconstruction|\bdeconstruction|collision|body shop|care facility|paramedic|home claims",
    "electrical-engineer": r"agent harness",
    "government": r"(?:insurance|liability|removal|debt|litigation|criminal|compensation|eviction|tenant|foreclosure|malpractice|immigration|deportation) defen[cs]e|defen[cs]e (?:attorney|litigation)|financial clearance|clearance center",
    "investigations": r"\bsub[- ]?investigator|principal investigator(?!, market)|investigative drug|site investigation|process investigation",
    "consulting": r"resident advis[eo]r(?!.*\bfadm)|guest advis[eo]r|sleep specialty|samsung experience|(?:branch|virtual) experience consultant|cruise consultant|moving consultant|comfort advis|drains? advis|hospice care consultant|fire ?fighter|claims advis|telesales|digestive consultants|obstetrical consultants|surgeon|graphic artist|shelter(?:ing)? advis|(?:phone|e-?mail|patient|trip) support advis|leasing and marketing",
    "digital-marketing": r"^(?!.*\bmarketing\b).*\b(?:customer service|collections)\b",
    "customer-advocacy": r"\bfamily advocacy\b|\bpartnerships and advocacy\b",
    "brand-ambassador": r"\b(?:security|front desk|customer support|customer service|member experience|food service|culinary|leasing|parking|library|fullers360)\b|\bcaf[eé]",
    "smb-account-executive": r"\bsubject matter\b|^(?!.*\b(?:smb|sales|account|small business)\b).*\bsme\b|\bsmall business (?:professional|owners?)\b|\bproduct (?:manager|tester)\b|\b(?:motion|visual) design\b|\bunderwriter\b|\baccountant\b|\bhiring managers\b",
    "field-sales": r"\bservice-?(?:ingenieur|techniker|monteur)|\b(?:techniker|monteur|mechatroniker)\b",
    "channel-sales": r"\btax examin|\brecruiter\b|\bprogram manager \(operations manager\)|\bproduct manager\b",
    "key-account-manager": r"\bunderwrit",
    "regional-sales-director": r"^(?!.*\bsales\b).*\b(?:nursing|qidp|code compliance|social insurance|family outreach|land development|operations)\b",
    "proposal-manager": r"\bdrivers?\b|\brequest for proposals?\b[^:]*:|\b(?:roll|press|machine|mason|boiler|kiln|crane) tenders?\b",
    "sales-coordinator": r"\bengineers?\b|\bproduct manager\b",
    "real-estate-agent": r"\bsports property\b|\blife production platform\b|\bon the way home\b|\bprivate equity\b",
    "automotive-sales": r"\btest drivers?\b|\bmotor vehicle specialist\b|\bhomeowner|\bporter\b",
    "retail-sales-associate": r"\b(?:fx|enterprise|inside|outside|territory|insurance|real estate) sales\b|\btelesales\b|\bteacher\b|\bbanker\b|\bretail sales (?:assistant|associate) managers?\b",
    "vip-relationship": r"\blegal\b|\bclose protection\b|\bchef\b|\bclaims\b|\bdocumentation\b",
    "partner-manager": r"\b(?:hr|human resources|people|talent)(?: business)? partners?\b|\bfp&a\b|\bproduct manager\b",
    "industry-specialist": r"\bpolice\b",
    "public-sector-sales": r"^(?!.*\b(?:sales|account)\b).*\b(?:tax|counsel|recruiter|estimator|registrar|policy advisor|government affairs|research analyst|intelligence analyst|compliance operations)\b",
    "call-center": r"\bengineer\b|" + _BOSS,
    "chat-support": _BOSS,
    "customer-experience": r"\bteller\b|\badmin(?:istrative)? assistant\b|\bdental lab\b",
    "client-services": r"\bclient care tech|\bpsych tech\b|\bproduct (?:manager|owner)\b",
    "support-manager": r"\bisso\b|\bsystems? security officer\b|\bproduct manager\b",
    "escalations": r"\bcustomer relationship (?:marketing|management)\b",
    "customer-education": r"\brecertification\b|\blihtc\b|\bhousing\b|\bcareer technical training\b",
    "professional-services": r"\bcategory manager\b",
    "customer-success-specialist": r"\bproduct (?:manager|owner)\b",
    "merchant-support": r"\bux\b|\bresearcher\b",
    "accounts-receivable": r"\bdesigner collections\b|\bspecial collections\b|\b(?:attorney|paralegal)\b",
    "billing-specialist": r"\bbillings\b|\bsap\b.*\bconsultant\b",
    "financial-reporting": r"\bforklift\b|\bdrivers?\b|\bwarehouse\b|\bfreight\b",
    "controller": r"\b(?:production|documents?|inventory|stock|quality|damages|operator|scheduler)[ /]+controller\b",
    "portfolio-manager": r"\bcreative portfolio\b|\bportfolio strategy and planning\b",
    "risk-manager": r"\bexecutive assistant\b",
    "aml-kyc": r"\bsupportive apartment|\bcdd\b.*\bmois\b",
    "underwriter": r"\bproduct (?:manager|owner|lead)\b|\bdesign lead\b",
    "claims-adjuster": r"\bwarehouse\b",
    "mortgage-loan-officer": r"\bdirector of product\b|\bproduct owner\b",
    "spend-analyst": r"\brecruit(?:ment|ing|er)\b|\bdata platforms\b",
    "general-counsel": r"\bgrowth operations\b|\btradfi\b",
    "commercial-counsel": r"\bcounsel+ors?\b",
    "intellectual-property": r"\bcamping\b|\bmarketing assistant\b",
    "legal-intern": r"^(?!.*\b(?:legal|law|litigation)\b).*\b(?:mba|finance|community engagement|corporate development|banking|consulting)\b",
    "public-administration": r"\b(?:christian|church|children[’']?s|youth|campus|worship|student|kids|catholic) ministr|\bdiplomate\b|\bbusiness development\b",
    "workforce-management": r"\bproduct (?:manager|owner)\b",
    "university-recruiter": r"^(?!.*\b(?:recruit\w*|manager|coordinator|director|lead|specialist|partner|university|campus|talent)\b).*\b(?:graduate|intern(?:ship)?) program(?:me)?s?\b",
    "benefits-specialist": r"\bstore manager\b|\bregistered representative\b|\bfitness\b",
    "organizational-development": r"\bproduct owner\b|\brevenue cycle\b|\bstudent engagement\b",
    "buyer": r"\bbuyer protection\b|\bproduct designer\b",
    "strategic-sourcing": r"\brecruit(?:ment|ing|er)\b|\bland sourcing\b",
    "office-manager": r"\baudit office\b|\bmiddle office\b",
    "receptionist": r"^(?!.*\breceptionist\b).*\bsecurity (?:officer|guard)s?\b",
    "administrative-assistant": r"\bproduct manager\b|\bsystems? admin\b|^chief .*\bofficer\b|\bdepartment assistant manager\b|\bsurgical technologist\b",
    "operations-analyst": r"\b(?:security|soc) operations\b|\bcounterintelligence\b|\bdesign system designer\b",
    "facilities-manager": r"\bproduct (?:manager|owner)\b",
    "real-estate": r"\bdesigners?\b|\bphotographer\b",
    "property-manager": r"\bproduct manager\b|\b(?:games?|gaming|social media|discord|web3|crypto|esports)\b",
    "travel-coordinator": r"\bproduct manager\b",
    "general-manager": r"\bhead of business (?:analysis|intelligence|development|operations|systems)\b|\bgo[- ]to[- ]market manager\b|\bdriver\b|\bautomotive service\b|\bhr market manager\b",
    "founders-office": r"\bforklift\b|\baccountant\b",
    "fundraising-grants": r"\bdonor (?:recruitment|collections?)\b|\bdonor\b.*\bdriver\b|^logistics coordinator, donor|\b(?:blood|plasma|organ|tissue) donors?\b|\bcase manager\b",
    "rf-engineer": r"\bambassador\b|\bwarehouse\b|\bchief of staff\b",
    "simulation-engineer": r"\bnurse\b|\btraining and development specialist\b",
    "propulsion-engineer": r"\bmarketing\b",
    "thermal-engineer": r"\bthermal spray\b|\bproduct manager\b",
    "launch-operations": r"\bnurse\b|\brn\b|\bgse mechanic\b",
    "mission-operations": r"\b(?:trans|com|sub|ad)missions?\b|\brecruiter\b",
    "automotive-engineer": r"^(?!.*\b(?:automotive|vehicles?|cars?|trucks?|cockpit)\b).*\binterior design|\bwind (?:technology|turbines?|energy|power|farms?)\b|\bpower generation\b",
    "battery-engineer": r"\bbms project\b|\bbusiness development\b|\bfinance\b|\bprocurement\b",
    "power-electronics": r"\bprocurement\b",
    "power-systems": r"lead generator\b|\bapartments\b|\bsoc\b|\bphysical design\b|\bsafety manager\b",
    "design-verification": r"\bsourcing\b",
    "controls-engineer": r"\b(?:internal|operational|operations|financial) controls\b|\bcna\b|\bpca\b|\bcell culture\b|\baccount manager\b",
    "manufacturing-engineer": r"\brecruiter\b|\bnetsuite\b|\bproduct manager\b",
    "quality-engineer": r"\bhome ?care\b|\bcare co-?ordinator\b",
    "quality-inspector": r"\binspector general\b|\baudit quality control\b|\bproduct manager\b",
    "production-supervisor": r"\b(?:creative|event|post|course) production\b|\bjanitorial\b|\bzip line\b|\bophthalmology\b|\bclinical area\b|\badmissions\b|\bretail\b|\btable games\b|\barena\b|\bresidential shift\b|\baccess to care\b",
    "production-worker": r"\b(?:creative|event|video) production\b|\bgraphic designer\b|\bstudio\b|\bmilkshake factory\b",
    "production-planner": r"\bappointment\b",
    "tooling-engineer": r"\bmoisture\b|\benvelope\b|\bmold remediation\b|\btool room officer\b",
    "semiconductor-fab": r"\bsales\b|\bproduct manager\b",
    "fabrication-technician": r"\bfuel fabrication\b.*\bengineer\b|\bsales manager\b|\brequest for proposals?\b|\bbody shop\b",
    "drone": r"\bfinance manager\b",
    "defense-systems": r"\bkinetic coalition\b",
    "civil-engineer": r"\b(?:website|composite) design|\bmember service|\binvestigators?\b|\bdesk surveyor\b",
    "environmental-engineer": r"\bcontent designer\b|\bpolice\b|gynecolog",
    "oil-gas": r"\bcounsel\b|\bdata entry\b",
    "power-plant-operator": r"\bagronomy\b|\b(?:asphalt|batch|concrete|ready[- ]?mix|feed|fertilizer) plant operator",
    "geologist-mining": r"\bmineral point\b|\btrade finance\b",
    "janitor-cleaner": r"\bcdl\b|\b(?:service|lot|sales|auto(?:motive)?) porters?\b|\b(?:hyundai|honda|toyota|nissan|ford|chevrolet|kia|bmw|mercedes|lexus|subaru|cadillac|audi|volkswagen)\b.*\bporter\b|\bparts driver\b|\bconsultant\b|\bcustomer service rep",
    "electrician": r"^(?!.*\b(?:electric\w*|wireman|low voltage)\b).*\bjourneyman\b",
    "plumber-pipefitter": r"\bsales\b|\bdispatcher\b|\bdesigner\b|\boffice manager\b|\bcsr\b",
    "hvac-technician": r"\bsales\b|\baccount manager\b|\bbusiness development\b|\bproduct manager\b|\b(?:design|mechanical) engineer\b|\bdesigner\b|\boffice manager\b|\bcsr\b|\bschiller park\b",
    "machinist": r"^(?!.*\b(?:machin|cnc|lathe|milling|tool|edm)).*\bolathe\b|\bsales engineer\b",
    "mechanic": r"^(?!.*\b(?:diesel|trucks?|trailers?|auto\w*|fleet|bus|mechanic\))).*\b(?:security|alarm|telecom\w*|communications|hvac|air conditioning|refrigeration|plumbing|roofing|elevator|recreation|medical|biomedical|propane|doors?|windows|sign service|bank equipment|sheet metal|it service|av service)\b",
    "construction-laborer": r"\b(?:roofing|flooring) sales\b|\bsales associate\b|\bhead of production\b",
    "superintendent": r"\bparamedic\b",
    "aviation-operations": r"\bbeauty\b|\b\d+hr supervisor\b|\brecycling\b|\brepair operations\b|\bstockroom\b",
    "warehouse-associate": r"\bsecurity (?:officer|guard)\b|\bhr (?:manager|systems)\b|\bcustomer service representative\b.*\btackle warehouse\b",
    "logistics-coordinator": r"\bfirefighter\b|^(?!.*\blogistics\b).*\bcdl\b",
    "customs-trade": r"\bcompensation\b|\btransmission\b|\bcdl\b",
    "freight-forwarding": r"\bcdl\b|\bcustomer service associate\b",
    "delivery-driver": r"\bshopper marketing\b|\bcounsel\b|\bcredible messenger\b|\bclient delivery\b",
    "supply-chain-planner": r"\bsoftware engineer\b|\bbudgeting\b|\bcloud cost\b",
    "physician": r"^(?!.*(?:physician|doctor|ologist|psychiatr|surg|pediatric|internist|medic|hospital|clinic|urgent care|primary care|provider|locum|\bmd ?[\/,] ?(?:do|phd)\b)).*\bmd\b|\bphysician (?:liaison|billing|recruitment|services|compensation|network)\b|\bdoctor sourcer\b|\bresearch (?:technician|assistant)\b|\bmedical assistant\b|\blvn\b|\bnursing supervisor\b|\bveterinar|\btechnologist\b",
    "pharmacy-technician": r"\bmaterial handler\b|\boptician\b",
    "mental-health-counselor": r"\bdirector of maintenance\b|\bmaintenance (?:technician|worker|director|manager|supervisor)\b|\bdata analyst\b|\bclerk\b|\bkitchen\b",
    "care-coordinator": r"\bcontent designer\b|\bproduct management\b|\bhypercare\b|\bdonor care\b|\bcare partnerships\b|\b(?:resort|consumer|user|supporter) care\b|\bparalegal\b|\blitigation\b",
    "medical-coder": r"\bcpc\b.*\bprocessor\b",
    "healthcare-administrator": r"\bwms\b|\bsupply chain\b",
    "medical-director": r"\bexecutive assistant\b",
    "lab-technician": r"\bcyber\b|\bcardiac invasive\b|\blecturer\b",
    "bioinformatics": r"\bclinical pharmacy\b",
    "chemist": r"\b(?:attorney|content designer|teacher|professor|item writer)\b",
    "biologist": r"gynecolog|\bnurse\b|\bexercise physiolog|\bgenetic counselor\b|\bitem writer\b|\b(?:teacher|professor|adjunct|lecturer|instructor)\b",
    "corporate-trainer": r"\b(?:athletic|personal|fitness) train(?:er|ing)s?\b|\bai trainer \(|\bsecurity guard\b|\bsurg(?:ical)? tech|\belementary\b",
    "restaurant-server": r"\bcyber",
    "special-education-teacher": r"\bcrisis intervention specialist\b",
    "barista": r"\brecruiter\b",
    "chef-cook": r"\bcook children|\bcounties\b|\bchef\(?(?:fe)?\)? d[’']|\bchef recruiting\b|\bbrand manager\b",
    "food-service-worker": r"\bproduct manager\b|\bcar ?wash\b|\bcrew members?\b.*\b(?:moving|movers?|landscap\w*|roofing|solar|deck|vessel)\b",
    "hotel-guest-services": r"\bsecurity (?:concierge|officer|guard|patrol)\b|\bconcierge primary care\b",
    "store-manager": r"\b(?:call|contact|execution|distribution|extension|education|emergency operations|therapy|member service) cent(?:er|re)\b|\b(?:correctional|security|attorney|tax|nurse|rn|intelligence|social insurance|land development|state government|resilience)\b|\bproduct manager\b|\blead generator\b",
    "custody-wallets": r"\bdepartment support\b|\b(?:child|inmate|detention|jail|prison) custody\b|\bcustody (?:officer|sergeant|deputy|evaluator)\b",
    "exchange-operations": r"\bwalmart\b|\bamazon\b|\bretail listing\b",
    "market-maker": r"\blegal\b|\bdocumentation\b",
    "coo": r"\b(?:specialist|representative|clerk|biller|coder|associate)\b.*\bcbo\b",
    "vp-sales": r"\brevenue (?:cycle|accounting)\b",
    "fellowship-residency": r"\bresident (?:agent|care|assistants?|services?|associate|relations|advisors?|aide|program aide|homeowner|lifestyle|transportation|valet|behavioral|camp|concierge|consultant)\b|\bscholar recruitment\b|\bscholarship fund\b",
    "restaurant-host": r"\bsecurity\b",
    "physical-therapist-assistant": r"\bmotor vehicle\b",
    "landscaper": r"\bmarketing\b",
    "car-detailer": r"\bvdc\b|\bpiping\b|\bdesigners?\b",
    "veterinarian": r"\bimplementation\b",
    "financial-advisor": r"\bproduct owner\b|\bpartnerships\b|^(?=.*\bfinancial consultants?\b).*\b(?:controller|sap|erp|oracle|workday|dynamics|implementation|corporate|healthcare)\b",
    "animal-caretaker": r"\bpolice\b|\bsecurity\b",
}
