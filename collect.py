"""Collect open jobs from public ATS feeds of crypto companies into data/jobs.json.

Closed jobs are never deleted: they stay in the file with active=false (archive).

Hiring systems read (fetch_feed): Greenhouse, Lever and Ashby (sources.json, sources_tech.json, sources_more.json), and since
15 Nov 2026 Workable, Recruitee, Teamtailor, Personio, Workday and SmartRecruiters (sources_ats.json). Each is asked through its own
public job feed, the one its customers' careers pages use, with the user agent in net.py and a pause between requests (ATS_GAP).

A posting that has not changed since the last run is not parsed again: every record keeps a fingerprint of the feed's own data for
it ("h"), and an unchanged posting keeps its record from the last run (reuse in fetch_feed). Parsing was most of the work of a run
(about 40 ms a posting, on one CPU, every posting every hour), so this is what keeps the hourly run short as boards are added. Any
change to this file changes every fingerprint (RULES), so new rules (a skill, a category) reach every job in the next run; what has to
be parsed is parsed in one worker process per CPU (PARSE).
"""
import datetime, email.utils, hashlib, html, json, os, re, sys, threading, time, concurrent.futures as cf
import xml.etree.ElementTree as ET
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path
from net import get_bytes, get_json, get_text, post_json
import jobsdb

ROOT = Path(__file__).parent
DATA = ROOT / "data" / "jobs.json"
TODAY = datetime.date.today().isoformat()
# Full descriptions are stored for postings newer than this. GitHub Pages' size limit is gone (the site is served by our own server),
# but data/jobs.json is pushed to the data branch every hour and every description is about 5 KB, so the old ones are still left out.
DESC_SINCE = (datetime.date.today() - datetime.timedelta(days=14)).isoformat()
# RULES is part of every fingerprint: new rules, new records. It is made from this file WITHOUT the parts between the marks
# "# >>> not rules" and "# <<< not rules": how fast and how many boards are read, the jobs posted in the account, and main().
# Before 18 Nov 2026 it was made from the whole file, so every edit of those parts made each run parse every posting again
# (107,909 postings and 47 minutes a run on that day, after five such edits). A change to how a posting is read still counts.
def _rules_text():
    return re.sub(r"(?ms)^# >>> not rules.*?^# <<< not rules[^\n]*\n", "", Path(__file__).read_text(encoding="utf-8"))


RULES = hashlib.md5(_rules_text().encode()).hexdigest()[:8]
# >>> not rules (how the boards are read, not what a record says)
# Boards read in turn rather than every hour (main): the large lists added once the 1 GB limit of GitHub Pages was gone.
ROTATING = ("sources_more.json", "sources_ats.json", "sources_gov.json", "sources_jazz.json", "sources_breezy.json", "sources_bamboo.json",
            "sources_paylocity.json", "sources_pinpoint.json", "sources_gem.json", "sources_trakstar.json", "sources_rippling.json",
            "sources_icims.json", "sources_hn.json", "sources_phenom.json", "sources_oracle.json", "sources_taleo.json", "sources_wp.json")
# Politeness per hiring system: how many of its boards are read at the same time, and the shortest gap in seconds between two of our
# requests to it (across all boards; Workday's tenants each have their own address, so there the gap is per board).
# Workday: 48 boards at a time since 18 Nov 2026 (12 before). Each tenant has its own address and still gets one request every 0.3 s.
# With 134 released boards read on every run (a list of up to 50 pages and 120 texts each, at about a second and a half a request),
# 12 at a time took 54 minutes of a run and 24 at a time about 25; the run's limit is 55.
# 8 since 21 Dec 2026: Workday does count one visitor's requests over its customers, in each of its data centres, and refused most of ours (the
# hourly run got no answer from 100 of its 125 boards), so net.WORKDAY keeps a pace for each data centre and more boards at a time would only
# wait for it. Our server reads Workday around the clock at that pace (live.py, Listing); what it finds comes into the record at the end of
# this run (live_take.py), so here Workday gets WORKDAY_MINUTES of the run, for the postings whose text or pay changed, and the rest waits.
# JazzHR (19 Nov 2026): every customer's board is a subdomain of applytojob.com, one service, so 4 boards at a time and at most four
# requests a second in all; its pages take a second or two to answer, so in practice it is two or three a second.
# Breezy and BambooHR (19 Nov 2026): one service each as well (every board a subdomain), so the same care as JazzHR.
# Paylocity (20 Nov 2026): every board on one address (recruiting.paylocity.com), its pages a second or so: the same.
# BambooHR and Paylocity 8 at a time since 20 Nov 2026: about 4,000 boards each, a read 23 to 32 s of waiting for their answers, so
# 4 at a time came round to a board every 7 to 9 hours. The gap between two requests (ATS_GAP) still caps the rate at 3 and 2.5 a second.
# Pinpoint (20 Nov 2026): every board a subdomain of pinpointhq.com, the whole board with its texts in one request: 4 at a time.
# Gem and Trakstar (20 Nov 2026): one API each for all their boards, the texts in the list: the same. Rippling the same, with one
# request a posting for its text.
# Phenom and Oracle (27 Nov 2026): a handful of large employers each, a request per posting's text; Phenom's pages take two or three
# seconds, so a read of 120 texts is about five minutes, with half a second between requests across all its sites.
# Taleo (27 Nov 2026): the same, two boards, a request per posting's text (about 1.5 seconds each), half a second apart.
# WordPress careers sites (8 Dec 2026, fetch_wpjm): each one a small company's own site, so one board at a time and a second between requests.
ATS_LIMIT = {"usajobs": 2, "workday": 8, "smartrecruiters": 2, "workable": 4, "recruitee": 6, "teamtailor": 6, "personio": 6, "jazzhr": 4,
             "breezy": 4, "bamboohr": 8, "paylocity": 8, "pinpoint": 4, "gem": 4, "trakstar": 4, "rippling": 4, "icims": 4, "phenom": 2, "oracle": 4, "taleo": 2, "wpjm": 1}
ATS_GAP = {"usajobs": 0.5, "workday": 0.3, "smartrecruiters": 0.5, "workable": 0.25, "recruitee": 0.1, "teamtailor": 0.1, "personio": 0.1, "jazzhr": 0.5,
           "breezy": 0.3, "bamboohr": 0.3, "paylocity": 0.4, "pinpoint": 0.3, "gem": 0.3, "trakstar": 0.3, "rippling": 0.3, "icims": 0.5, "phenom": 0.5, "oracle": 0.3, "taleo": 0.5, "wpjm": 1.0}
WORKDAY_MINUTES = float(os.environ.get("HRN_WORKDAY_MINUTES") or 12)
# 22 Dec 2026 (main): a Workday data centre that refused us this many times, when that is most of what it was asked, is not asked again in this
# run (0: no limit); a board whose list cannot be read before WORKDAY_MINUTES end is not started (WD_FIT). Off unless set: leaving to our
# server a board it read in the last WD_SERVER_HOURS, and starting each data centre at the gap our server found (WD_SERVER_PACE=1). The
# server's "read to the end" on Workday is often its short check (same total, nothing new on the first page), and its pace was learned from
# its own address: wd503 answered GitHub 27 times of 27 at 2.5 s on 21 Dec while the server waited 15 s there.
WD_REFUSALS = int(os.environ.get("HRN_WD_REFUSALS") or 1)
WD_SERVER_HOURS = float(os.environ.get("HRN_WD_SERVER_HOURS") or 0)
WD_SERVER_PACE = os.environ.get("HRN_WD_SERVER_PACE", "0") == "1"
WD_FIT = os.environ.get("HRN_WD_FIT", "1") != "0"
# Workday and SmartRecruiters list a board's postings without their text, which takes one more request per posting. Only new or
# changed postings are asked for, at most this many per board in one read (the newest first); the rest wait for the next read.
# 120 since 18 Nov 2026 (40 before): a board of 1,000 jobs released from hold got 40 texts on each of its reads, and its turn comes
# once in eight hourly runs, of which GitHub starts only a few a day, so the board needed weeks to fill and the record grew by a
# few thousand jobs a day instead of the 18,000 planned. At one request every 0.3 s to a board that is 36 seconds of reading.
DETAILS = int(os.environ.get("HRN_DETAILS") or 120)
# A board released from hold in the last ten days ("lifted" in the sources file) is read on every run, not only on its turn, until
# its backlog is in.
FILL_SINCE = (datetime.date.today() - datetime.timedelta(days=10)).isoformat()
# Workday, SmartRecruiters: the newest this many postings of a board (Workday lists 20 per request). 3,000 since 20 Nov 2026 (1,000
# before): 25 Workday boards stood at the limit (NVIDIA, Micron, Morgan Stanley, Northrop Grumman, the State of Georgia...); Workday
# gives their later pages too, every posting once (Morgan Stanley: 1,154 of 1,154 distinct), and a board's total (NVIDIA shows 2,000,
# Micron 2,897) ends the reading as before.
LIST_MAX = 3000
SLOW_ATS = {"workday", "smartrecruiters"}     # many requests a board: the hourly run reads them half as often as the other rotating boards
# JazzHR too: its list is one request a board, but there are thousands of boards on one service, each new posting is a page of its
# own, and live.py would otherwise read a board that changed in the last day every 10 minutes. Every 8 hours here, hourly in live.py.
SLOW_ATS |= {"jazzhr", "breezy", "bamboohr", "paylocity", "rippling", "icims", "phenom", "oracle", "taleo", "wpjm"}
# <<< not rules

# Same-name companies that are not crypto, and trading firms where most roles are not crypto.
EXCLUDE = {"Casa", "Swan", "Sei", "Safe", "Circle", "Compound", "Ramp", "Robinhood Crypto",
           "Cumberland / DRW", "Jump Crypto", "Flow Traders"}
EXCLUDE_TECH = set()  # tech-list names to skip (wrong company behind the feed)
CRYPTO_RE = re.compile(r"crypto|blockchain|bitcoin|web3|defi\b|token|ethereum|stablecoin|digital asset|on-chain|onchain|wallet", re.I)

CATS = [
    ("security", "Security", r"security|pentest|\bsoc\b|threat|infosec|\bappsec\b"),
    ("engineering", "Engineering", r"engineer|developer|devops|\bsre\b|architect|programmer|\bqa\b|sdet|frontend|backend|full.?stack|solidity|\brust\b|tech lead|\bcto\b|member of technical staff|"
                                   r"software|machine learning|firmware|hardware|embedded|robotics|\basic\b|\bfpga\b|\brtl\b|technical program manager|engineering program manager|开发|工程师"),
    ("product", "Product", r"product manager|product owner|product lead|head of product|product director|产品"),
    ("design", "Design", r"\bdesign(er|ers)?\b|\bux\b|\bui\b|creative|illustrat|motion"),
    ("sales-bd", "Sales & Business Development", r"\bsales\b|business development|\bbd\b|partnership|account (executive|manage)|institutional|relationship manager|listing"),
    ("marketing", "Marketing & Community", r"marketing|growth|content|social media|community|brand|\bpr\b|communications|\bseo\b|copywrit|\bkol\b|运营"),
    ("support", "Customer Service & Support", r"support|customer (service|success|experience)|client service|helpdesk"),
    ("compliance-legal", "Compliance & Legal", r"compliance|legal|\baml\b|\bkyc\b|counsel|attorney|\brisk\b|regulatory|fraud|investigat|mlro|audit"),
    ("finance", "Finance & Trading", r"finance|financial|account(ant|ing)|accounts? (payable|receivable)|treasury|controller|\btax\b|payroll|trader|trading|billing|\bfp&a\b"),
    ("people", "HR & Recruiting", r"recruit|talent|people (ops|partner|operations)|\bhr\b|human resources"),
    ("data-research", "Data & Research", r"analyst|\bdata\b|research|quant|scientist|economist|strategy"),
    ("operations", "Operations", r"operations|project manager|program manager|chief of staff|executive assistant|office|administrat"),
    # Added 13 Nov 2026 (the owner asked for the fields other job sites have). They stand after the older ones on purpose:
    # a title that already had a category keeps it, and only what used to fall into "Other" is sorted further.
    ("healthcare", "Healthcare", r"\bnurse|nursing|clinical|clinician|physician|\bmedical\b|therapist|pharmac|\bnp\b|dental|dentist|veterinar|care (manager|coordinator|guide|navigator|advocate)|"
                                 r"health coach|behavioral health|caregiver|\bemt\b|paramedic|optomet"),
    ("manufacturing", "Manufacturing & Trades", r"technician|manufactur|production|welder|machinist|assembl|\boperator\b|inspector|maintenance|electrician|\bmechanic\b|fabricat|tooling|\bcnc\b|"
                                                r"facilities|construction|quality (control|inspector|technician)|painter|plumber|hvac|rigger|crane|installer"),
    ("supply-chain", "Supply Chain & Logistics", r"\bsupply\b|sourcing|procurement|logistics|warehouse|fulfil+ment|\bbuyer\b|\bplanner\b|inventory|shipping|receiving|transport|\bdriver\b|"
                                                 r"materials? (handler|planner|manager|coordinator)|dispatcher|fleet"),
    ("retail", "Retail & Hospitality", r"\bretail\b|\bstore\b|key holder|cashier|barista|\bchef\b|\bcook\b|hospitality|merchandis|shift (lead|supervisor|manager)|restaurant|front desk|concierge|housekeep"),
    ("education", "Education & Training", r"teacher|instructor|\btutor|curriculum|\btrainer\b|learning (designer|specialist|experience|and development|& development)|enablement|professor|lecturer|"
                                          r"education|instructional"),
    ("consulting", "Consulting & Solutions", r"consultant|consulting|implementation|professional services|solutions? (consult|architect|specialist|manager|lead)|deployment strategist|onboarding|"
                                             r"technical account|engagement manager|delivery (manager|lead)|advisor|advisory"),
]
# When the title names no field, the department the employer filed the job under often does ("Sales", "People", "Supply Chain").
DEPT_CATS = [
    ("sales-bd", r"sales|go.to.market|\bgtm\b|revenue|commercial|business development|partnerships?|account (management|development)"),
    ("marketing", r"marketing|growth|brand|communications|community"), ("support", r"customer (success|experience|support|care)|\bsupport\b"),
    ("finance", r"finance|accounting|\bg&a\b|treasury"), ("people", r"people|talent|\bhr\b|human resources|recruit"), ("compliance-legal", r"legal|compliance|\brisk\b|policy"),
    ("supply-chain", r"supply chain|logistics|fulfil+ment|procurement|fleet"), ("manufacturing", r"manufactur|production|\bmfg\b|field service|facilities|data center"),
    ("healthcare", r"medical|clinical|\bhealth\b|care team"), ("retail", r"retail|key holders?|\bstores?\b"), ("data-research", r"\bdata\b|research|analytics"),
    ("security", r"security"), ("product", r"product"), ("design", r"design"), ("engineering", r"engineering|technology|infrastructure|\bit\b|software|hardware"),
    ("operations", r"operations|\bops\b|admin|workplace"),
]
OTHER = ("other", "Other")
# Added 16 Nov 2026 (AUDIT 62-66: "Other" held one open job in twelve, 12,575 of them). Tried last, after the title rules above and the
# department: a job that already had a category keeps it. Every pattern comes from a count of the titles that were left in "Other".
CATS_LATE = [
    ("healthcare", "Healthcare", r"surgeon|anesthesi|pathologist|psycholog|psychiatr|social worker|medication aide|respiratory|radiolog|physician|dermatolog|cardiolog|pediatric|"
                                 r"oncolog|\bcna\b|nurse aide|patient (care|access|service)|animal care|speech[- ](language )?(pathol|therap)|occupational therap|physical therap|"
                                 r"health information|\bdoctor\b|\bdentist|dental hygienist|pharmacy|phlebotom|sonograph|caregiver|home health"),
    ("retail", "Retail & Hospitality", r"\bbaker\b|\bserver\b|wait ?staff|stocker|grocery|bartender|dishwasher|\bkitchen\b(?! install)|\bhostess\b|\bdeli\b|\bbutcher|line cook|food service"),
    ("manufacturing", "Manufacturing & Trades", r"janitor|groundskeeper|custodia|landscap|\blaborer\b|install(ation)? helper|\bsuperintendent\b|\bhelper\b|\bwarehouse\b|housekeeping|\bpainter\b|roofing|carpent"),
    ("sales-bd", "Sales & Business Development", r"\bcomercial\b|\bcommerciale\b|\bcommercial (manager|executive|director|associate)|\bcanvass|vendas|\bventas\b|\bvendedor"),
    ("support", "Customer Service & Support", r"atendimento|atenci[oó]n al cliente|customer care|client care|\bcall cent(er|re)\b|servicio al cliente"),
    ("marketing", "Marketing & Community", r"paid (social|search|media)|media (activation|planner|buyer|manager)|\bcampaign|\beditor\b|\bwriter\b|journalist|\bproducer\b|public relations|\bpublicist|videograph|photograph|\bsocial\b"),
    ("education", "Education & Training", r"\bteaching\b|paraprofessional|\bschool\b|teacher|\bstudent (ambassador|success|services|affairs)|\bacademic\b|training specialist"),
    ("finance", "Finance & Trading", r"portfolio manager|\bwealth\b|valuations?|estate planning|private client|\bequit(y|ies)\b|investment|\bunderwrit|\bloan\b|\bcredit (analyst|manager|officer)|\bactuar"),
    ("operations", "Operations", r"project (coordinator|director|assistant)|(?<!technical )programme (manager|coordinator)|\bscheduler\b|general manager|office (manager|assistant)|\bexecutive assistant|\badmin\b|\bassistant manager\b"),
]
_LANGS = (r"english|german|french|spanish|portuguese|italian|dutch|japanese|korean|mandarin|chinese|cantonese|arabic|hebrew|hindi|russian|ukrainian|polish|"
          r"turkish|swedish|norwegian|danish|finnish|greek|czech|romanian|hungarian|vietnamese|thai|indonesian|malay|tagalog|bahasa")


def _spoken(lang, extra=""):
    """A spoken language the posting asks for: "fluent in German", "German (C1)", "German is a plus", "German-speaking"; never the
    bare word, which is also a nationality, a market or a place ("German law", "our German entity" are left out)."""
    L = f"(?:{lang})"
    return (rf"\b(?:fluen(?:t|cy)|proficien(?:t|cy)|bilingual|native|business[- ]level|business[- ]fluent|working proficiency|professional proficiency|"
            rf"full professional proficiency|mastery|command|speak|speaks|speaking|(?:read|write|speak)(?:s|ing)?,? (?:and )?(?:read|write|speak)(?:s|ing)?) "
            rf"(?:(?:in|of) )?(?:(?:both )?(?:{_LANGS}) ?(?:and|&|or|/) ?)?(?:the )?{L}\b(?! (?:law|market|entity|entities|subsidiar|gaap|tax|company|companies|office))"
            rf"|\b{L}(?: language)?(?: skills| fluency| proficiency| speakers?|[- ]speaking| (?:is |are )?(?:required|mandatory|essential|preferred|a must|a plus|"
            rf"a big plus|a strong plus|an advantage|a bonus|highly desirable|desirable|nice to have|beneficial))\b"
            rf"|\b{L} ?\((?:native|fluent|fluency|c1|c2|b2|business|professional|required|mandatory|written|spoken|bilingual|full professional)"
            rf"|\b{L} ?[:–-] ?(?:native|fluent|c1|c2|b2|business level)\b" + (f"|{extra}" if extra else ""))


SKILLS = [
    ("Solidity", r"solidity"), ("Rust", r"\brust\b"), ("Go", r"golang|\bgoroutines?\b|(?<!to )\bgo[,/)]|[,/(] ?go\b(?![- ](?:to|live)\b)|\b(?:python|rust|java|c\+\+|typescript|javascript|node(?:\.js)?|kotlin|scala|ruby|php|c#|elixir|swift)(?:,| and| or| &) go\b(?![- ](?:to|live|ahead|above)\b)|\bgo (?:and|or|&) (?:python|rust|java|c\+\+|typescript|javascript|node(?:\.js)?|kotlin|scala|ruby|php|c#|elixir|swift)\b|\b(?:in|using|with|know|knows|write|writing|written in) go\b(?=[.;:)]|\s+(?:and|or)\b|$)|\bgo (?:developer|engineer|programmer|programming|microservices?|services|backend|codebase|code|modules?|stdlib|runtime)\b"), ("Python", r"python"),
    ("TypeScript", r"typescript"), ("JavaScript", r"javascript"), ("React", r"(?-i:\bReact\b)(?! to\b)|\breact\.?js\b|\breact native\b"), ("Node.js", r"node\.?js"),
    ("Java", r"\bjava\b"), ("C++", r"c\+\+"), ("Kotlin", r"kotlin"), ("Swift", r"(?-i:\bSwift\b)|\bswiftui\b"), ("SQL", r"\bsql\b"),
    ("Ruby", r"\bruby\b"), ("PHP", r"\bphp\b"), ("C#", r"\bc#"), (".NET", r"(?<![\w@.-])\.net\b|\b(?:asp|vb|ado)\.net\b|\bdotnet\b"), ("Scala", r"\bscala\b"), ("Elixir", r"\belixir\b"),
    ("PostgreSQL", r"postgres"), ("Docker", r"\bdocker\b"), ("Terraform", r"terraform"), ("GCP", r"\bgcp\b|google cloud"), ("Azure", r"\bazure\b"),
    ("Machine Learning", r"machine learning"), ("LLM", r"\bllms?\b|large language model"), ("iOS", r"\bios\b"), ("Android", r"\bandroid\b"),
    ("Figma", r"\bfigma\b"), ("Salesforce", r"salesforce"),
    ("Next.js", r"next\.?js"), ("Vue", r"\bvue(\.js|js)?\b"), ("Angular", r"\bangular\b"), ("React Native", r"react native"), ("Flutter", r"\bflutter\b(?=[^.]{0,80}\b(?:dart|mobile|ios|android|apps?|widgets?|cross[- ]platform|react native)\b)|\b(?:dart|mobile|ios|android|react native|cross[- ]platform)\b[^.]{0,80}\bflutter\b|\bflutter (?:developer|engineer|framework|sdk)\b"),
    ("Django", r"\bdjango\b"), ("FastAPI", r"fastapi"), ("GraphQL", r"graphql"), ("PyTorch", r"pytorch"), ("TensorFlow", r"tensorflow"),
    ("Kafka", r"\bkafka\b"), ("Spark", r"apache spark|pyspark|spark sql"), ("Airflow", r"\bairflow\b"), ("dbt", r"\bdbt\b"), ("Snowflake", r"\bsnowflake\b"),
    ("Redis", r"\bredis\b"), ("MongoDB", r"mongodb"), ("MySQL", r"mysql"), ("Linux", r"\blinux\b"), ("CI/CD", r"ci/cd|ci cd"),
    ("Tableau", r"\btableau\b"), ("Looker", r"\blooker\b"), ("Excel", r"(microsoft|ms|advanced|proficien\w+ (in|with)) excel|excel (skills|modell?ing|models|spreadsheets)"),
    ("HubSpot", r"hubspot"), ("SEO", r"\bseo\b"), ("Jira", r"\bjira\b"), ("Agile", r"\bagile\b|\bscrum\b"),
    ("Kubernetes", r"kubernetes|\bk8s\b"), ("AWS", r"\baws\b"), ("DeFi", r"\bdefi\b"), ("Smart contracts", r"smart contract"),
    ("NFT", r"\bnfts?\b"), ("Trading", r"\btrading\b"), ("AML/KYC", r"\baml\b|\bkyc\b"), ("AI", r"\bai\b|machine learning|\bllm"),
    ("Spring", r"\bspring (boot|framework|mvc|cloud)\b|springboot"), ("Rails", r"ruby on rails|\brails\b"), ("Laravel", r"laravel"), ("Flask", r"\bflask\b"), ("Svelte", r"svelte"),
    ("Unity", r"\bunity ?3d\b|\bunity engine\b|(?-i:\bUnity\b)"), ("Unreal Engine", r"unreal engine|\bue[45]\b"), ("CUDA", r"\bcuda\b"), ("LangChain", r"langchain"),
    ("RAG", r"(?-i:\bRAG\b)|retrieval[- ]augmented"), ("Bash", r"\bbash\b"), ("Ansible", r"\bansible\b"), ("Jenkins", r"\bjenkins\b"), ("GitHub Actions", r"github actions"),
    ("Datadog", r"\bdatadog\b"), ("Prometheus", r"\bprometheus\b"), ("Grafana", r"\bgrafana\b"), ("Elasticsearch", r"elasticsearch|opensearch"), ("DynamoDB", r"dynamodb"),
    ("BigQuery", r"bigquery"), ("Redshift", r"\bredshift\b"), ("Databricks", r"\bdatabricks\b"), ("SAP", r"(?-i:\bSAP\b)"), ("MATLAB", r"\bmatlab\b"),
    ("ROS", r"(?-i:\bROS\b)|robot operating system"), ("Verilog", r"verilog"), ("Objective-C", r"objective[- ]c"), ("Perl", r"\bperl\b"), ("Power BI", r"power ?bi\b"),
    ("ClickHouse", r"clickhouse"), ("gRPC", r"\bgrpc\b"), ("WebAssembly", r"webassembly|\bwasm\b"), ("Playwright", r"\bplaywright\b"), ("Selenium", r"\bselenium\b"),
    ("Cypress", r"\bcypress\b(?! semiconductor)"), ("Pandas", r"\bpandas\b"), ("Hadoop", r"\bhadoop\b"), ("OpenTelemetry", r"opentelemetry"), ("Zendesk", r"\bzendesk\b"),
    ("NetSuite", r"netsuite"), ("Workday", r"(?-i:\bWorkday\b)(?= (?:HCM|HRIS|Financials?|Payroll|Recruiting|Studio|Integrations?|Reporting|Adaptive|Prism|Extend|implementation|configuration|security|reports?|system|experience|certification|certified|modules?|administrat\w*|consultant|analyst))|(?:HRIS|experience with|experience in|knowledge of|proficien\w* (?:in|with)|systems? (?:such as|like|including)|e\.g\.,?|SAP|Oracle|ADP|UKG|PeopleSoft|SuccessFactors|NetSuite)\W{1,4}(?:\w+\W{1,3}){0,3}(?-i:\bWorkday\b)(?! (?:careers?|site|portal|account|application|profile|candidate)\b)"), ("Shopify", r"\bshopify\b"), ("Solana", r"\bsolana\b"), ("Ethereum", r"\bethereum\b|\bevm\b(?=[- ](?:chains?|compatible|equivalent|smart|networks?|blockchains?|ecosystems?|bytecode|opcodes?|wallets?|protocols?|development|based l))|\b(?:solidity|solana|web3|blockchain|non|cosmos|move)[- ,/&]+(?:and |or )?evm\b|\bevm\b(?:,| and| or| &| /|/) ?(?:solana|solidity|non-evm|svm|move|cosmos|rust|web3|l2s?|defi)\b"),
    ("Zero-knowledge", r"zero[- ]knowledge|zk-?snarks?|\bzkp\b"), ("Embedded C", r"embedded c\b"), ("Computer Vision", r"computer vision"), ("NLP", r"(?-i:\bNLP\b)|natural language processing"),
    # added 15 Nov 2026. Certificates, licenses and spoken languages come first among the new skills: when a posting names more than MAX_TAGS,
    # the later ones are left out, and a required certificate or language says more than one more tool.
    # certificates and licenses
    ("Security clearance", r"\bsecurity clearance\b|\bts/sci\b|\b(?:top secret|secret|ts|dod|government|federal|active|current|nv[12]|baseline|sc|dv) clearances?\b"),
    ("Driver's license", r"\bvalid (?:\w+ )?driver['’]?s['’]? licen[cs]e\b|\bdriving licen[cs]e\b|\bclean driving record\b|\bdriver['’]?s licen[cs]e (?:and|with) (?:a )?(?:clean|good)\b|\bown (?:reliable )?(?:transportation|vehicle)\b"),
    ("CPA", r"\bcertified public accountant\b|\bcpa (?:licen[cs]e|certification|certificate|designation|qualification|credential|exam|candidate|eligible|required|preferred|a plus|strongly preferred|or equivalent)\b|\b(?:active|licensed|current|qualified|valid) cpa\b|\bcpa(?:,| or| and| /) ?(?:cma|cfa|acca|ca|cia|cisa|mba|chartered|aca)\b|\b(?:cma|cfa|acca|cia|cisa|mba),? (?:and |or |/)?cpa\b|\bcpa\b(?= \(|\)|/ca\b)|\bchartered professional accountant\b"),
    ("PMP", r"\bpmp\b|\bproject management professional\b|\bpmi\b(?= certif)"), ("CISSP", r"\bcissp\b|\bcertified information systems security professional\b"),
    ("CISM", r"\bcism\b|\bcertified information security manager\b"), ("CFA", r"\bcfa\b(?! institute)|\bchartered financial analyst\b"),
    ("GIAC", r"\bgiac\b|\bgcih\b|\bgcia\b|\bgpen\b|\bgsec\b|\bgcfa\b|\bgrem\b|\bgnfa\b|\bgwapt\b|\bsans\b(?= certifi|,| training| courses?)"),
    ("CISA", r"\bcisa\b(?= certif|,? (?:cism|cissp|crisc|cpa|cia|cgrc)\b| or (?:equivalent|similar))|\b(?:cissp|cism|crisc|cpa|cia|cgeit),? (?:and |or |/)?cisa\b|\bcertified information systems auditor\b"),
    ("Security+", r"\bsecurity\+|\bsec\+|\bcomptia security\b"),
    ("Six Sigma certification", r"\b(?:lean )?six sigma (?:green|black|yellow) belt\b|\b(?:green|black) belt certifi|\bcssbb\b|\bcssgb\b"),
    ("CCNA", r"\bccna\b|\bcisco certified network associate\b"), ("ITIL", r"\bitil\b"),
    ("APICS", r"\bapics\b|\bcpim\b|\bcscp\b|\bcltd\b|\bcpsm\b|\bcips\b|\bascm\b"),
    ("AWS Certified", r"\baws certifi(?:ed|cation|cations)\b|\baws (?:certified )?(?:solutions architect|developer|sysops administrator|devops engineer|security|machine learning|data engineer|cloud practitioner|advanced networking)(?: -| –)? (?:associate|professional|specialty)\b|\baws certs?\b|\baws-(?:saa|sap|dva|soa|dop|scs)\b"),
    ("CompTIA A+", r"\bcomptia a\+|\ba\+ certifi|\bcomptia (?:a|network)\+?,? (?:and |or |& |/)?a\+|\ba\+(?=,? (?:and |or |& |/)?(?:network|security|net|sec|server|linux)\+)|(?:network|security|net|sec|server|linux)\+,? ?(?:and |or |& |/ ?)?a\+"),
    ("ACCA", r"\bacca\b|\bassociation of chartered certified accountants\b"),
    ("CCSK", r"\bccsk\b"),
    ("PE license", r"\bprofessional engineer(?:ing)? licen[cs](?:e|ure)\b|\b(?:licensed |registered )professional engineer\b|\bp\.e\.(?= licen| \(|,| required| preferred)|\bpe licen[cs](?:e|ure)\b|\bpe (?:certification|stamp|registration)\b"),
    ("OSCP", r"\boscp\b"),
    ("CAMS", r"\bcams\b(?= certif|,? (?:cfe|ica|cgss|cpa)\b| or (?:equivalent|similar))|\b(?:cfe|ica|cgss),? (?:and |or |/)?cams\b|\bcertified anti-money laundering specialist\b"),
    ("CIPP", r"\bcipp(?:/(?:e|us|c|a))?\b"),
    ("Salesforce certification", r"\bsalesforce certifi(?:ed|cation|cations)\b|\bcertified salesforce\b|\bsalesforce (?:administrator|admin|platform developer|consultant|architect) certif|\bsalesforce certified\b"),
    ("CKA", r"\bcka\b|\bcertified kubernetes administrator\b"),
    ("Azure certification", r"\bazure certifi(?:ed|cation|cations)\b|\baz-\d{3}\b|\bdp-\d{3}\b|\bai-\d{3}\b|\bmicrosoft certified\b|\bazure (?:administrator|solutions architect|developer|data engineer|fundamentals|security engineer) (?:associate|expert)\b|\bmcse\b|\bmcsa\b"),
    ("CEH", r"\bceh\b|\bcertified ethical hacker\b"), ("FRM", r"\bfrm\b|\bfinancial risk manager\b(?= \(|,? certif| designation)"),
    ("SHRM certification", r"\bshrm-?(?:cp|scp)\b|\bshrm certifi"),
    ("Scrum Master certification", r"\bcertified scrum ?master\b|\bpsm ?(?:i|ii|iii|1|2|3)\b|\bprofessional scrum master\b|\bscrum master certifi(?:ed|cation)\b|\bcsm certifi|\bsafe scrum master\b"),
    ("Google Cloud certification", r"\b(?:google cloud|gcp) certifi(?:ed|cation|cations)\b|\bgoogle cloud (?:professional|associate) [a-z]+\b|\bprofessional cloud (?:architect|engineer|developer|data engineer|security engineer)\b|\bgcp certs?\b"),
    # spoken languages: only when the posting asks for the language ("fluent in German", "German (C1)"), never the bare word, which is also a nationality or a place
    ("English", _spoken(r"english")),
    ("German", _spoken(r"german", r"\bdeutschkenntnisse\b|\bflie(?:ß|ss)end(?:e|es)? deutsch\b|\bverhandlungssicher(?:e|es)? deutsch\b|\bsehr gute deutsch")),
    ("Spanish", _spoken(r"spanish", r"\bespa[nñ]ol (?:nativo|fluido|avanzado)\b|\bdominio del espa[nñ]ol\b")),
    ("Mandarin", _spoken(r"mandarin(?: chinese)?|chinese(?: \(mandarin\)| mandarin)?|putonghua", r"\bhsk ?[4-6]\b")),
    ("French", _spoken(r"french", r"\bfran[cç]ais courant\b|\bma[iî]trise du fran[cç]ais\b|\bparfaitement bilingue\b")),
    ("Japanese", _spoken(r"japanese", r"\bjlpt n[12]\b|\bbusiness japanese\b")),
    ("Portuguese", _spoken(r"portuguese|brazilian portuguese", r"\bportugu[eê]s fluente\b|\bflu[eê]ncia em portugu[eê]s\b")), ("Dutch", _spoken(r"dutch|flemish")),
    ("Arabic", _spoken(r"arabic")), ("Italian", _spoken(r"italian")), ("Korean", _spoken(r"korean", r"\btopik\b")),
    ("Polish", r"\b(?:fluen(?:t|cy)|proficien(?:t|cy)|bilingual|native|business[- ]level|speak|speaks|speaking) (?:(?:in|of) )?(?:(?:both )?english ?(?:and|&|or|/) ?)?polish\b|\bpolish(?: language)?(?: skills| fluency| speakers?|[- ]speaking| (?:is |are )?(?:a must|a plus|an advantage|mandatory|essential))\b|\bpolish ?\((?:native|fluent|c1|c2|b2)"),
    ("Swedish", _spoken(r"swedish")), ("Hebrew", _spoken(r"hebrew")), ("Thai", _spoken(r"thai")),
    # programming languages
    ("C", r"\bc ?/ ?c\+\+|\bc (?:and|or|&) c\+\+|\bc\+\+ (?:and|or|&) c\b(?![+#-])|\bc programming\b|\bprogramming in c\b(?![+#-])|\bansi c\b|\bin c\b(?= (?:and|or) (?:c\+\+|assembly|rust|python|go)\b)|\b(?:python|rust|java|assembly|go|golang|zig|fortran), c\b(?![+#\w-])|\bc, (?:python|rust|go|java|assembly|zig)\b"),
    ("R", r"\brstudio\b|\btidyverse\b|\bggplot2?\b|\b(?:python|sql|sas|stata|matlab|julia|spss),? (?:and|or|&|/) r\b(?![&'’.-]\w)|\b(?:python|sql|sas|stata|matlab) ?/ ?r\b(?![&'’.-]\w)|\br ?/ ?(?:python|sql|sas|stata)\b|\br,? (?:and|or|&) (?:python|sql|sas|stata|matlab)\b|\b(?:python|sql|sas|stata), r(?=,| (?:and|or)\b)|\br programming\b|\br (?:language|packages|shiny)\b"),
    ("PowerShell", r"\bpowershell\b"), ("Shell scripting", r"\bshell script(?:s|ing)?\b|\bunix shell\b"), ("Lua", r"\blua\b"), ("VBA", r"\bvba\b|\bvisual basic for applications\b"),
    ("Groovy", r"\bgroovy\b"), ("Haskell", r"\bhaskell\b"), ("Clojure", r"\bclojure(?:script)?\b"),
    # websites and apps
    ("REST APIs", r"\brest(?:ful)? (?:apis?|services|web services|endpoints|interfaces)\b|\brestful\b(?! (?:atmosphere|environment|sleep|nights?|places?|space|stay|setting|rest|days?|weekend|break))|\brest ?/ ?graphql\b|\bgraphql ?/ ?rest\b|\brest (?:and|or) graphql\b|\bgraphql (?:and|or) rest\b"),
    ("Microservices", r"\bmicro-?services?\b"), ("HTML", r"\bhtml5?\b"), ("CSS", r"\bcss3?\b(?!-[a-z])(?! (?:patient|billing|accounting|department|dept|unit)\b)|\bcss-in-js\b"), ("WebSockets", r"\bweb ?sockets?\b"), ("Protobuf", r"\bprotobufs?\b|\bprotocol buffers\b"),
    ("Redux", r"\bredux\b"), ("Tailwind CSS", r"\btailwind(?:css| css)?\b"), ("SwiftUI", r"\bswiftui\b"), ("Jetpack Compose", r"\bjetpack compose\b|\bcompose multiplatform\b"),
    ("Webpack", r"\bwebpack\b"), ("NestJS", r"\bnest\.?js\b"), ("WebGL", r"\bwebgl\b|\bwebgpu\b"),
    ("Vite", r"\bvite\b(?=,| or| and|/|\)| (?:build|config|plugin|dev))|\b(?:webpack|rollup|esbuild|turbopack),? (?:and |or |/)?vite\b"), ("UIKit", r"\buikit\b"),
    ("Hibernate", r"\bhibernate\b"), ("OpenGL", r"\bopengl\b"), ("Three.js", r"\bthree\.?js\b"), ("Storybook", r"\bstorybook\b"), ("Drupal", r"\bdrupal\b"), ("Vulkan", r"\bvulkan\b"),
    ("Kotlin Multiplatform", r"\bkotlin multiplatform\b|\bkmp\b|\bkmm\b"),
    # AI
    ("AI agents", r"\b(?:build(?:s|ing)?|develop(?:s|ing)?|design(?:s|ing)?|deploy(?:s|ing)?|orchestrat(?:e|es|ing)|ship(?:s|ping)?|creat(?:e|es|ing)|experience with|experience building|evaluat(?:e|ing)) (?:\w+ ){0,3}?(?:ai|llm|autonomous|coding) agents\b|\bagent(?:ic)? (?:frameworks?|orchestration|architectures?|tool ?use|evaluations?|harness(?:es)?)\b|\bagentic (?:workflows|systems|applications|ai systems|pipelines)\b|\bmulti-agent (?:systems|workflows|orchestration)\b|\bcrewai\b|\bautogen\b|\bmodel context protocol\b|\bmcp servers?\b"),
    ("Generative AI", r"\bgenerative ai\b|\bgen ?ai\b"),
    ("LLM evaluation", r"\bllm eval(?:uation)?s?\b|\bmodel evaluations?\b|\bevals\b|\bevaluation (?:frameworks?|harness(?:es)?|pipelines?) for (?:llms?|models?|ai)\b"),
    ("Prompt engineering", r"\bprompt engineering\b|\bprompt design\b|\bprompting techniques\b"),
    ("Vector databases", r"\bvector (?:databases?|dbs?|stores?|search|indexes|indices)\b|\bpinecone\b|\bweaviate\b|\bpgvector\b|\bqdrant\b|\bmilvus\b|\bchromadb\b|\bfaiss\b"),
    ("Reinforcement learning", r"\breinforcement learning\b|\brlhf\b|\brlaif\b"), ("Deep learning", r"\bdeep learning\b|\bdeep neural networks?\b"),
    ("MLOps", r"\bmlops\b|\bllmops\b|\bml ops\b"), ("LangGraph", r"\blanggraph\b"), ("Distributed training", r"\bdistributed training\b|\bdeepspeed\b|\bmegatron\b|\bfsdp\b"),
    ("Recommender systems", r"\brecommend(?:er|ation) (?:systems?|engines?|models?|algorithms?)\b|\brecsys\b"), ("JAX", r"\bjax\b"),
    ("OpenAI API", r"\bopenai(?:['’]s)? (?:api|apis|sdk|assistants|agents sdk|models|platform|realtime)\b|\b(?:openai|anthropic|claude|gemini|mistral)(?:,| and| or| /) ?(?:openai|anthropic|claude|gemini|mistral)(?: apis?| models?)\b|\bgpt-?(?:3\.5|4o?|4\.1|5)\b"),
    ("Fine-tuning", r"\bfine-?tun(?:e|ed|ing) (?:of )?(?:llms?|models?|large language models|language models|transformers|foundation models|open-source models|ai models)\b|\b(?:llm|model) fine-?tuning\b|\blora\b(?= ,|,| and| or| fine)|\bqlora\b|\bpeft\b"),
    ("vLLM", r"\bvllm\b|\bsglang\b|\btgi\b(?= ,|,| and| or)"), ("scikit-learn", r"\bscikit-?learn\b|\bsklearn\b"), ("MLflow", r"\bmlflow\b"),
    ("Speech AI", r"\bspeech recognition\b(?! ?[-–—:] ?(?:the )?ability|, speech clarity)|\bspeech-to-text\b|\btext-to-speech\b|\bautomatic speech recognition\b|\bspeech synthesis\b"), ("TensorRT", r"\btensorrt\b"),
    ("AWS Bedrock", r"\b(?:aws|amazon) bedrock\b|\bbedrock(?:,| and| or| /) ?(?:sagemaker|vertex|openai|azure openai|anthropic)\b|\b(?:sagemaker|vertex ai|openai|azure openai|anthropic),? (?:and |or |/)?bedrock\b"),
    ("NumPy", r"\bnumpy\b"), ("Vertex AI", r"\bvertex ai\b(?! platforms before)|\bvertex\b(?= pipelines| endpoints)"), ("LlamaIndex", r"\bllama ?index\b"),
    ("Hugging Face", r"\bhugging ?face (?:transformers|hub|datasets|models?|libraries|ecosystem|tokenizers|accelerate|trl|peft|spaces|inference)\b|\b(?:pytorch|tensorflow|jax|langchain|vllm|transformers),? (?:and |or |/)?hugging ?face\b|\bhugging ?face,? (?:and |or |/)?(?:pytorch|tensorflow|jax|langchain|vllm|transformers|openai|scikit)\b|\b(?:e\.g\.,?|such as) hugging ?face\b"),
    ("SageMaker", r"\bsage ?maker\b"), ("Diffusion models", r"\bdiffusion models?\b|\bstable diffusion\b|\blatent diffusion\b"), ("XGBoost", r"\bxgboost\b"),
    ("ONNX", r"\bonnx\b"), ("SciPy", r"\bscipy\b"), ("Kubeflow", r"\bkubeflow\b"), ("Keras", r"\bkeras\b"),
    ("Triton", r"\btriton (?:inference server|kernels?|language)\b|\bopenai triton\b|\bnvidia triton\b|\bcuda,? (?:and|or|/) triton\b|\btriton,? (?:and|or|/) cuda\b"),
    ("OpenCV", r"\bopencv\b"),
    # data
    ("Data quality", r"\bdata quality\b|\bdata observability\b|\bgreat expectations\b|\bmonte carlo\b(?= ,|,| and| or| data)"),
    ("Data modeling", r"\bdata model(?:l)?ing\b|\bdimensional model(?:l)?ing\b|\bstar schemas?\b|\bkimball\b"), ("Data warehousing", r"\bdata warehous(?:e|es|ing)\b|\bdata lakehouses?\b"),
    ("Data governance", r"\bdata governance\b|\bdata stewardship\b|\bdata catalogs?\b|\bcollibra\b|\balation\b|\batlan\b"),
    ("A/B testing", r"\ba/b test(?:s|ing|ed)?\b|\bab testing\b|\bsplit testing\b|\bmultivariate testing\b|\bcontrolled experiments\b"),
    ("ETL", r"\betl\b|\belt (?:pipelines?|processes|tools|workflows)\b|\bextract,? transform,? (?:and )?load\b"), ("Google Sheets", r"\bgoogle sheets\b|\bgsheets\b"),
    ("SQL queries", r"\bwrit(?:e|ing) (?:complex |advanced |efficient )?sql\b|\bsql quer(?:y|ies)\b|\badvanced sql\b|\bcomplex sql\b|\bwindow functions\b|\bctes?\b(?= ,|,| and)"),
    ("Quantitative analysis", r"\bquantitative (?:analysis|research|modell?ing|methods|finance|strategies|trading)\b|\bstochastic calculus\b|\bmonte carlo simulations?\b"),
    ("Causal inference", r"\bcausal inference\b|\bcausal (?:modell?ing|analysis|methods)\b|\bdifference[- ]in[- ]differences\b"), ("Flink", r"\bflink\b"),
    ("Time series", r"\btime[- ]series\b"), ("Pivot tables", r"\bpivot ?tables?\b|\bv-?lookups?\b|\bxlookups?\b|\bindex[/ -]match\b"),
    ("Trino", r"\btrino\b|\bprestosql\b"),
    ("Iceberg", r"\bapache iceberg\b|\biceberg (?:tables?|format|catalogs?)\b|\b(?:delta lake|delta|hudi|parquet),? (?:and |or |/)?iceberg\b|\biceberg,? (?:and |or |/)?(?:delta|hudi|parquet)\b"),
    ("Delta Lake", r"\bdelta lake\b|\bdelta tables?\b|\bdelta live tables\b"), ("Pub/Sub", r"\bpub ?/ ?sub\b|\bpubsub\b"),
    ("Amplitude", r"\bamplitude\b(?! (?:of|and phase|modulation|signals?))"), ("Hex", r"\bhex\b(?= notebooks?|,| and| or| /|\))(?! (?:key|keys|codes?|values?|string))|\bhex\.tech\b"),
    ("Kinesis", r"\bkinesis\b"), ("Dagster", r"\bdagster\b"), ("Fivetran", r"\bfivetran\b"), ("Hightouch", r"\bhightouch\b"),
    ("Pendo", r"\bpendo\b"), ("Mixpanel", r"\bmixpanel\b"), ("Metabase", r"\bmetabase\b"),
    ("Sigma Computing", r"(?<!\bat )\bsigma computing\b|\bsigma (?:bi|dashboards?|workbooks?)\b|\b(?:looker|tableau|mode|hex),? (?:and |or |/)?sigma\b|\bsigma,? (?:and |or |/)?(?:looker|tableau|mode|hex)\b"),
    ("Prefect", r"\bprefect\b"),
    ("Ray", r"\bray (?:serve|tune|train|data|cluster|core|rllib)\b|\banyscale\b|\b(?:spark|dask|kubernetes),? (?:and|or|/) ray\b|\bray,? (?:and|or|/) (?:spark|dask|kubernetes)\b"),
    ("Jupyter", r"\bjupyter(?:lab| notebooks?)?\b|\bipython\b"), ("Parquet", r"\bparquet\b(?! floor)"), ("Matplotlib", r"\bmatplotlib\b"),
    ("Hive", r"\bapache hive\b|\bhiveql\b|\bhive metastore\b|\b(?:hadoop|spark|presto|hdfs|impala|pig),? (?:and |or |/)?hive\b|\bhive,? (?:and |or |/)?(?:hadoop|spark|presto|hdfs|impala|pig)\b"),
    ("Mode", r"\bmode analytics\b|\b(?:looker|tableau|metabase|periscope|hex),? (?:and |or |/)?mode\b(?! (?:of|for|to)\b)|\bmode,? (?:and |or |/)?(?:looker|tableau|metabase|periscope|hex)\b"),
    ("Informatica", r"\binformatica\b"), ("Power Query", r"\bpower ?query\b"), ("Apache Beam", r"\bapache beam\b|\bbeam pipelines?\b|\bgoogle (?:cloud )?dataflow\b|\bcloud dataflow\b"),
    ("Superset", r"\bapache superset\b|\bsuperset(?:,| and| or| /) ?(?:metabase|tableau|looker|grafana|redash)\b|\b(?:metabase|tableau|looker|grafana|redash),? (?:and |or |/)?superset\b"),
    ("Qlik", r"\bqlik(?: ?sense| ?view)?\b"),
    # databases
    ("NoSQL", r"\bnosql\b"), ("Database administration", r"\bdatabase administration\b|\bdba\b(?! (?:name|as)\b)|\bdatabase tuning\b|\bquery optimi[sz]ation\b"),
    ("SQL Server", r"\bsql server\b|\bmssql\b|\bms sql\b|\bt-?sql\b"), ("Cassandra", r"\bcassandra\b"),
    ("Oracle Database", r"\boracle (?:database|db|dbs|sql|rac|exadata|11g|12c|19c)\b|\bpl/?sql\b|\boracle(?:,| and| or| /) ?(?:sql server|mysql|postgres(?:ql)?|db2|teradata)\b|\b(?:sql server|mysql|postgres(?:ql)?|db2|teradata|mssql),? (?:and |or |/)?oracle\b"),
    ("Graph databases", r"\bgraph databases?\b|\bgraph dbs?\b|\bneptune\b(?=,| and| or|/)"), ("Firebase", r"\bfirebase\b|\bfirestore\b"),
    ("TimescaleDB", r"\btimescale(?:db)?\b"), ("CockroachDB", r"\bcockroach ?db\b"),
    ("Druid", r"\bapache druid\b|\bdruid\b(?=,| and| or|/)"), ("Memcached", r"\bmemcached?\b"),
    ("Aurora", r"\b(?:amazon|aws|rds) aurora\b|\baurora (?:postgres(?:ql)?|mysql|serverless|db)\b"), ("Neo4j", r"\bneo4j\b|\bcypher queries\b"), ("Teradata", r"\bteradata\b"),
    ("Bigtable", r"\bbigtable\b"),
    # cloud and operations
    ("Infrastructure as code", r"\binfrastructure[- ]as[- ]code\b|\biac\b"),
    ("Observability", r"\bobservability (?:tools|tooling|stack|platforms?|practices|pipelines?|systems|solutions)\b|\b(?:monitoring|logging|metrics|alerting),? (?:and |& )?observability\b|\bobservability,? (?:and|&) (?:monitoring|alerting|logging)\b|\b(?:experience|expertise) (?:with|in) observability\b|\bdistributed tracing\b"),
    ("Git", r"\bgit\b(?![-.]?(?:hub|lab|ops))"), ("Serverless", r"\bserverless\b"), ("Load balancing", r"\bload[- ]balanc(?:ers?|ing)\b|\bf5 big-?ip\b|\bf5\b(?= ,|,| and| or| load)"),
    ("EKS", r"\beks\b"), ("GitOps", r"\bgitops\b|\bflux ?cd\b"), ("Istio", r"\bistio\b"),
    ("S3", r"\b(?:aws |amazon )?s3\b(?= buckets?|,| and| or|\)| /|/| storage| api)"),
    ("Message queues", r"\bmessage (?:queues?|brokers?|queuing|queueing|bus)\b|\bevent[- ]driven architecture\b|\bevent streaming\b"), ("GitLab", r"\bgitlab\b"),
    ("CDN", r"\bcdns?\b(?!\.\w)|\bcontent delivery networks?\b|\bfastly\b|\bakamai\b|\bcloudfront\b"), ("Argo CD", r"\bargo ?cd\b|\bargo (?:workflows|rollouts|events)\b|\bargoproj\b"),
    ("ELK stack", r"\belk(?: stack)?\b|\bkibana\b|\blogstash\b|\bfluentd\b|\bfluent ?bit\b"), ("Gradle", r"\bgradle\b"),
    ("Feature flags", r"\bfeature flags?\b|\bfeature toggles?\b|\blaunchdarkly\b|\bstatsig\b|\bgrowthbook\b|\boptimizely\b"), ("Bazel", r"\bbazel\b|\bbuck2\b|\bpants build\b"),
    ("Helm", r"\bhelm charts?\b|\bhelm(?:,| and| or| /) ?(?:kubernetes|k8s|argo ?cd|terraform|kustomize|docker)\b|\b(?:kubernetes|k8s|argo ?cd|terraform|kustomize|docker),? (?:and |or |/)?helm\b"),
    ("Puppet", r"\bpuppet\b"), ("CloudFormation", r"\bcloud ?formation\b"), ("Pulumi", r"\bpulumi\b"), ("API gateways", r"\bapi gateways?\b|\bkong (?:gateway|konnect|mesh)\b|\bapigee\b"),
    ("RabbitMQ", r"\brabbitmq\b"), ("SQS", r"\bsqs\b|\bsns\b(?=,| and| or|/|\))"), ("EC2", r"\bec2\b"),
    ("AWS Lambda", r"\baws lambda\b|\blambda functions?\b|\blambda(?:,| and| /) ?(?:dynamodb|s3|api gateway|sqs|sns|step functions|ecs|ec2)\b|\b(?:s3|ec2|dynamodb|sqs|sns|ecs|api gateway|step functions)(?:,| and| /) ?lambda\b"),
    ("ECS", r"\becs\b(?=,| and| or|/|\)| fargate| clusters?| services?| tasks?)|\bfargate\b"), ("Jaeger", r"\bjaeger\b"), ("Buildkite", r"\bbuildkite\b"),
    ("GKE", r"\bgke\b|\bgoogle kubernetes engine\b"), ("CircleCI", r"\bcircle ?ci\b"), ("Loki", r"\bloki\b"),
    ("Maven", r"\bmaven\b(?=,| or| and| /|/|\)| build| central| repositor)|\b(?:gradle|ant|sbt|npm),? (?:and |or |/)?maven\b"), ("Nginx", r"\bnginx\b"),
    ("CloudWatch", r"\bcloudwatch\b"), ("OpenShift", r"\bopenshift\b"),
    ("Cloudflare", r"\bcloudflare (?:workers|waf|dns|cdn|tunnels?|zero trust|access|r2|pages|warp|gateway)\b|\bcloudflare(?:,| or| and| /) ?(?:akamai|fastly|cloudfront|aws|gcp|azure|vercel|netlify)\b|\b(?:akamai|fastly|cloudfront|aws|gcp|azure|vercel|netlify),? (?:and |or |/)?cloudflare\b|\b(?:experience|familiarity) (?:with|using) (?:\w+ ){0,3}?cloudflare\b"),
    ("Chef", r"\b(?:puppet|saltstack|salt|ansible),? (?:and |or |/)?chef\b|\bchef(?:,| and| or| /) ?(?:ansible|puppet|salt(?:stack)?|terraform)\b|\bchef (?:cookbooks?|infra|recipes|inspec)\b"),
    ("AKS", r"\baks\b|\bazure kubernetes service\b"), ("Sentry", r"\bsentry\b"), ("PagerDuty", r"\bpagerduty\b"), ("New Relic", r"\bnew ?relic\b"),
    ("Azure DevOps", r"\bazure devops\b|\bazure pipelines\b|\bvsts\b|\btfs\b"),
    ("AWS CDK", r"\baws cdk\b|\bcdk(?:,| and| or| /) ?(?:terraform|cloudformation|pulumi)\b|\b(?:terraform|cloudformation|pulumi),? (?:and |or |/)?cdk\b|\bcdktf\b"),
    ("Bitbucket", r"\bbitbucket\b"), ("SaltStack", r"\bsalt ?stack\b|\b(?:puppet|chef|ansible),? (?:and |or |/)?salt\b|\bsalt(?:,| and| or| /) ?(?:ansible|puppet|chef)\b"),
    ("Honeycomb", r"(?<!of )\bhoneycomb(?:\.io)?\b(?! (?:structure|panel|core)|,? (?:and )?foam)"),
    # IT and networks
    ("Network engineering", r"\bnetwork(?:ing)? (?:engineering|protocols|infrastructure|administration|architecture|design|troubleshooting)\b|\blan/wan\b|\bwan/lan\b|\bvlans?\b"),
    ("DNS", r"\bdns\b"),
    ("Data centers", r"\bdata cent(?:er|re) (?:operations|infrastructure|hardware|design|facilities|environments?)\b|\brack(?:ing)? and stack(?:ing)?\b|\bstructured cabling\b"),
    ("Google Workspace", r"\bg ?suite\b|\bgoogle workspace\b"), ("TCP/IP", r"\btcp/?ip\b|\btcp/udp\b|\bosi model\b"),
    ("Windows", r"\bwindows (?:10|11|os|desktop|environments?|administration|endpoints?|devices?|pcs?)\b|\bmicrosoft windows\b|\bwindows(?:,| and| or| /) ?(?:mac ?os|linux|unix|mac)\b|\b(?:mac ?os|linux|unix|mac),? (?:and |or |/)?windows\b"),
    ("macOS", r"\bmac ?os(?: x)?\b|\bos x\b"), ("VPN", r"\bvpns?\b|\bipsec\b|\bwireguard\b"),
    ("Help desk", r"\bhelp ?desk\b|(?<!customer )\bservice desk\b|\bdesktop support\b|\btier [12] support\b|\bl[12] support\b"), ("ServiceNow", r"\bservicenow\b(?! ventures)|\bservice now\b"),
    ("Active Directory", r"\bactive directory\b|\bentra id\b|\bazure ad\b|\bazure active directory\b|\bldap\b"), ("Unix", r"\bunix\b"), ("BGP", r"\bbgp\b|\bospf\b|\bmpls (?:networks?|vpns?|circuits?|routing|backbone|l[23] ?vpn|te)\b"),
    ("SD-WAN", r"\bsd-?wan\b|\bsase\b"), ("Microsoft 365", r"\b(?:microsoft|office|ms|o) ?365\b|\bm365\b|\bexchange online\b"),
    ("Linux administration", r"\blinux (?:administration|system administration|sysadmin|admin|servers?)\b|\bred hat\b|\brhel\b|\bcentos\b|\bubuntu\b|\bdebian\b"),
    ("Cisco", r"\bcisco (?:ios|nx-os|asa|meraki|routers?|switches|catalyst|nexus|ise|networking|certifi\w*|equipment|webex|cimc|ucs)\b|\bmeraki\b|\bcisco,? (?:and |or |/)?(?:juniper|arista|palo alto|fortinet)\b|\b(?:juniper|arista|palo alto|fortinet),? (?:and |or |/)?cisco\b"),
    ("Jamf", r"\bjamf\b"), ("Intune", r"\bintune\b|\bendpoint manager\b"), ("VMware", r"\bvmware\b|\bvsphere\b|\besxi\b|\bvcenter\b"),
    ("ITSM", r"\bitsm\b|\bit service management\b"),
    ("Juniper", r"\bjuniper (?:networks|routers?|switches|srx|mx|junos)\b|\bjunos\b|\b(?:cisco|arista|palo alto),? (?:and |or |/)?juniper\b|\bjuniper,? (?:and |or |/)?(?:cisco|arista|palo alto)\b"),
    ("Windows Server", r"\bwindows server\b|\bhyper-?v\b"),
    ("Mobile device management", r"\bmobile device management\b|\bmdm (?:solutions?|platforms?|tools?|software|policies)\b|\b(?:intune|jamf|kandji|workspace one),? (?:and |or |/)?mdm\b"),
    ("Arista", r"\barista\b(?! (?:coffee|barista))"),
    ("Wi-Fi", r"\bwi-?fi (?:networks?|design|surveys?|infrastructure|standards|6e?|7)\b|\bwireless (?:networking|networks|lan)\b|\bwlan\b|\b802\.11"),
    # security
    ("Incident response", r"\bincident response\b|\bdfir\b|\bincident handling\b"),
    ("IAM", r"\biam\b|\bidentity and access management\b|\bidentity governance\b|\bprivileged access\b|\bpam\b(?= solutions?|,| and| or|/| tools?)|\bcyberark\b|\bsailpoint\b"),
    ("Application security", r"\bappsec\b|\bapplication security\b|\bproduct security\b|\bsecure code review\b|\bsecure coding\b|\bsecure sdlc\b"),
    ("Cloud security", r"\bcloud security\b|\bcspm\b|\bcnapp\b|\bcwpp\b"), ("SOC 2", r"\bsoc ?2\b|\bsoc ii\b|\bsoc 1\b"), ("SSO", r"\bsso\b|\bsingle sign-?on\b|\bsaml\b|\bscim\b"),
    ("Zero trust", r"\bzero[- ]trust\b"), ("OAuth", r"\boauth ?2?(?:\.0)?\b|\bopenid connect\b|\boidc\b"), ("ISO 27001", r"\biso[/ ]?(?:iec )?27001\b|\biso 27k\b|\biso/iec 27\d\d\d\b"),
    ("Vulnerability management", r"\bvulnerability (?:management|assessments?|scanning|remediation)\b|\bnessus\b|\btenable\b|\bqualys\b|\brapid7\b"),
    ("Threat intelligence", r"\bthreat intel(?:ligence)?\b|\bthreat hunting\b|\bcti\b(?=,| and| or|/| team| analyst)"), ("SIEM", r"\bsiem\b|\bsecurity information and event management\b"),
    ("Threat modeling", r"\bthreat model(?:l)?ing\b|\bthreat models?\b"), ("NIST", r"\bnist\b"), ("Firewalls", r"\bfirewalls?\b"),
    ("FedRAMP", r"\bfedramp\b"),
    ("EDR", r"\bedr\b|\bxdr\b|\bendpoint detection\b|\bendpoint security\b|\bendpoint protection\b|\bmicrosoft defender\b|\bdefender for (?:endpoint|cloud|office)\b|\bsentinel ?one\b"),
    ("SAST/DAST", r"\bsast\b|\bdast\b|\bsca\b(?= tools?|,| and|/)|\bstatic (?:application security|code analysis)\b|\bsnyk\b|\bsemgrep\b|\bsonarqube\b|\bcheckmarx\b|\bveracode\b"),
    ("Penetration testing", r"\bpen(?:etration)?[- ]?test(?:s|ing|ers?)?\b|\bpentest(?:s|ing|ers?)?\b|\bred team(?:ing)?\b|\bethical hacking\b"), ("Okta", r"\bokta\b"),
    ("Cryptography", r"\bcryptograph(?:y|ic|ers?)\b|\bapplied crypto\b"), ("Splunk", r"\bsplunk\b"),
    ("PCI DSS", r"\bpci[- ]?dss\b|\bpci (?:compliance|compliant|standards?|requirements|scope|audits?|level 1)\b"), ("PKI", r"\bpki\b|\bpublic key infrastructure\b|\bx\.509\b|\bhsms?\b"),
    ("OWASP", r"\bowasp\b"), ("DLP", r"\bdlp\b|\bdata loss prevention\b"),
    ("Palo Alto Networks", r"\bpalo alto networks\b|\bpan-?os\b|\bpalo alto (?:firewalls?|ngfw|panorama|prisma)\b|\bprisma (?:cloud|access|sase)\b|\b(?:fortinet|fortigate|checkpoint|check point|cisco asa),? (?:and |or |/)?palo alto\b|\bpalo alto,? (?:and |or |/)?(?:fortinet|fortigate|checkpoint|check point|cisco)\b"),
    ("MITRE ATT&CK", r"\bmitre att&ck\b|\bmitre attack\b|\batt&ck\b|\bmitre\b(?= framework)"), ("CrowdStrike", r"\bcrowdstrike\b|\bfalcon (?:edr|insight|complete)\b"),
    ("SOAR", r"\bsoar (?:platforms?|playbooks?|tools?|solutions?)\b|\bsiem(?:,| and| or| /) ?soar\b|\bsoar(?:,| and| or| /) ?(?:siem|edr|xdr)\b"),
    ("Digital forensics", r"\bdigital forensics\b|\bcomputer forensics\b|\bforensic (?:analysis|investigations?) of (?:systems|devices|computers)\b|\bencase\b|\bcellebrite\b"),
    ("Wiz", r"\bwiz\b(?=,| and| or|/|\))(?<!\bexcel wiz)|\bwiz\.io\b"), ("Metasploit", r"\bmetasploit\b"),
    ("Malware analysis", r"\bmalware analysis\b|\breverse engineering (?:of )?malware\b|\bmalware reverse\b|\bghidra\b|\bida pro\b"), ("Burp Suite", r"\bburp(?: suite)?\b"),
    ("HashiCorp Vault", r"\bhashicorp vault\b|\bvault(?:,| and| or| /) ?(?:consul|terraform|nomad|kubernetes|packer)\b|\b(?:consul|terraform|nomad|packer|hashicorp),? (?:and |or |/)?vault\b"),
    # testing
    ("Test planning", r"\bmanual (?:testing|tests|qa)\b|\bexploratory testing\b|\bregression testing\b|\btest cases?\b|\btest plans?\b"),
    ("Load testing", r"\b(?:load|performance|stress|soak) test(?:s|ing)\b|\bk6\b|\bjmeter\b|\bgatling\b|\bloadrunner\b|\blocust\b(?=,| and| or|/|\))"),
    ("Postman", r"\bpostman\b"), ("TDD", r"\btdd\b|\btest[- ]driven development\b|\btest[- ]driven\b"), ("pytest", r"\bpytest\b"),
    ("Jest", r"\bjest\b"), ("JUnit", r"\bjunit\b"),
    # design
    ("Design systems", r"\bdesign systems?\b|\bcomponent librar(?:y|ies)\b|\bdesign tokens?\b"),
    ("User research", r"\buser research\b|\bux research\b|\buser interviews?\b|\bcustomer interviews?\b|\bethnographic\b|\bdiary studies\b"),
    ("Visual design", r"\bvisual design\b|\bgraphic design\b|\blayout and composition\b"),
    ("Brand design", r"\bbrand (?:identity|guidelines|design|systems?)\b|\bvisual identity\b|\blogo design\b"),
    ("Interaction design", r"\binteraction design\b|\bixd\b|\bmicro-?interactions?\b"), ("Typography", r"\btypography\b|\btypesetting\b"),
    ("Adobe Creative Cloud", r"\badobe (?:creative )?(?:suite|cloud)\b|\bcreative (?:suite|cloud)\b|\badobe cc\b"),
    ("Usability testing", r"\busability (?:test(?:s|ing)?|studies|research)\b|\buser testing\b|\busertesting\b"),
    ("Video editing", r"\bvideo editing\b|\bedit(?:ing)? video\b|\bvideo production\b|\bpost-production\b"), ("Motion design", r"\bmotion (?:design|graphics)\b|\banimation principles\b"),
    ("Information architecture", r"\binformation architecture\b|\bcard sorting\b|\btree testing\b"), ("Wireframing", r"\bwirefram(?:e|es|ing)\b"), ("Photoshop", r"\bphotoshop\b"),
    ("WCAG", r"\bwcag\b|\bweb accessibility\b|\baccessibility standards\b|\bsection 508\b|\ba11y\b|\baria\b(?= attributes| roles| labels)"),
    ("Design thinking", r"\bdesign thinking\b|\bhuman[- ]centered design\b|\bhuman[- ]centred design\b"),
    ("3D modeling", r"\b3d model(?:l)?(?:ing|ers?)\b|\b3d art\b|\b3d assets\b|\bhard[- ]surface model"), ("After Effects", r"\bafter effects\b"),
    ("Illustration", r"\billustrations?\b(?! (?:of|purposes))|\bdigital painting\b|\bprocreate\b"),
    ("Illustrator", r"\badobe illustrator\b|\billustrator(?:,| and| or| /) ?(?:photoshop|indesign|after effects|figma|premiere|sketch|xd)\b|\b(?:photoshop|indesign|after effects|figma|premiere(?: pro)?|sketch|xd),? (?:and |or |/|&)?illustrator\b"),
    ("Photography", r"\bphotography\b|\bphoto shoots?\b|\bphoto editing\b|\blightroom\b"),
    ("Premiere Pro", r"\bpremiere pro\b|\badobe premiere\b|\bpremiere(?:,| and| or| /) ?(?:after effects|final cut|davinci)\b|\b(?:after effects|final cut(?: pro)?|davinci(?: resolve)?|photoshop),? (?:and |or |/)?premiere\b"),
    ("Blender", r"\bblender\b(?! (?:bottles?|cups?))"),
    ("Canva", r"\bcanva(?:,| or| and| /) ?(?:figma|adobe|photoshop|illustrator|capcut|premiere|indesign|google slides|powerpoint|miro)\b|\b(?:figma|adobe|photoshop|illustrator|capcut|premiere|indesign|google slides|powerpoint|miro)(?: \w+)?,? (?:and |or |/)?canva\b|\b(?:experience|proficien\w+|skills?|familiarity) (?:with|in|using) (?:\w+ ){0,3}?canva\b|\bcanva (?:pro|designs?|templates?)\b"),
    ("InDesign", r"\bindesign\b"),
    ("Maya", r"\bautodesk maya\b|\bmaya(?:,| and| or| /) ?(?:blender|houdini|3ds max|zbrush|unreal|unity|cinema 4d|substance|nuke|motionbuilder)\b|\b(?:blender|houdini|3ds max|zbrush|cinema 4d|substance painter|nuke),? (?:and |or |/)?maya\b"),
    ("Lottie", r"\blottie\b"),
    # project management and office tools
    ("Slack", r"\b(?:jira|confluence|notion|zoom|microsoft teams|teams|asana|trello|google workspace|g ?suite|github|gitlab|linear|loom|figma|discord|email|e-mail|gmail|clickup|monday\.com|airtable|hubspot|outlook|salesforce|dropbox|excel|zendesk|intercom|sharepoint|office 365|microsoft office|google docs)\s?(?:,|/|and|or|&)\s?(?:[a-z.]+\s?(?:,|/|and|or|&)\s?)?slack\b|\bslack\s?(?:,|/|and|or|&)\s?(?:jira|confluence|notion|zoom|microsoft teams|teams|asana|trello|google|github|gitlab|linear|loom|figma|discord|email|e-mail|clickup|airtable|hubspot|outlook|salesforce|dropbox|excel|zendesk|intercom|sharepoint|office|monday)\b|\bslack (?:channels?|workspaces?|apps?|bots?|integrations?|api|messages?|communities|community)\b|\b(?:via|over|using|on|through|in) slack\b(?! (?:time|off|season|period|tide)\b)"), ("PRDs", r"\bprds?\b|\bproduct requirements? documents?\b"),
    ("PowerPoint", r"\bpowerpoint\b|\bkeynote\b(?=,| and| or|/)|\bgoogle slides\b"),
    ("Microsoft Word", r"\b(?:microsoft|ms) word\b|\bword(?:,| and| /) ?(?:excel|powerpoint|outlook)\b|\b(?:excel|powerpoint|outlook),? (?:and |/)?word\b|\bgoogle docs\b"),
    ("Confluence", r"\bconfluence\b"), ("Low-code tools", r"\blow-code\b|\bno-code\b|\bretool\b|\bbubble\.io\b|\bappsmith\b"),
    ("Outlook", r"\b(?:microsoft|ms) outlook\b|\boutlook(?:,| and| or| /) ?(?:word|excel|powerpoint|teams)\b|\b(?:word|excel|powerpoint|teams),? (?:and |or |/)?outlook\b"),
    ("Technical writing", r"\btechnical writing\b|\bapi documentation\b|\bdocs-as-code\b|\bdocumentation sites?\b|\bmadcap flare\b|\bdita\b"), ("OKRs", r"\bokrs?\b"),
    ("Scrum", r"\bscrum\b"), ("Asana", r"(?<![./])\basana\b(?!\.com)"), ("Smartsheet", r"\bsmartsheets?\b"),
    ("Notion", r"\bnotion(?:,| and| or| /) ?(?:jira|confluence|asana|linear|slack|google|airtable|coda|clickup|figma|miro|loom)\b|\b(?:jira|confluence|asana|linear|slack|google docs|airtable|coda|clickup|figma|miro|loom|gsuite),? (?:and |or |/|&)?notion\b|\bnotion (?:docs|databases?|workspace|ai|pages?)\b"),
    ("Zapier", r"\bzapier\b"), ("MS Project", r"\b(?:microsoft|ms) project\b"),
    ("SharePoint", r"\bsharepoint\b(?!\.\w)|\bonedrive\b"), ("Visio", r"\bvisio\b"), ("Airtable", r"\bairtable\b"),
    ("Miro", r"(?-i:\bMiro\b)"), ("Kanban", r"\bkanban\b"), ("Monday.com", r"\bmonday\.com\b|\bmonday (?:work os|crm)\b"), ("PRINCE2", r"\bprince ?2\b"),
    ("Power Automate", r"\bpower automate\b|\bmicrosoft flow\b|\bpower platform\b"), ("Microsoft Teams", r"(?<!via )(?<!on )(?<!over )(?<!through )\b(?:microsoft|ms) teams\b"),
    ("Linear", r"\b(?:jira|asana),? (?:or |and |/)?linear\b(?! (?:algebra|regression|models?|programming|systems?|actuators?|motors?|equations?|time|scale))|\blinear(?:,| or| and| /) ?(?:jira|asana)\b|\blinear\.app\b|\blinear (?:tickets|issues)\b"),
    # sales
    ("Pipeline management", r"\bpipeline management\b|\bmanag(?:e|ing) (?:a |your |the )?(?:sales )?pipeline\b|\bsales forecasting\b|\bforecast accuracy\b"),
    ("Solution selling", r"\bsolution selling\b|\bvalue[- ]based selling\b|\bvalue selling\b|\bconsultative sell(?:ing|er)\b|\bconsultative sales\b"),
    ("MEDDIC", r"\bmeddic\b|\bmeddicc\b|\bmeddpicc\b|\bmeddpic\b"),
    ("Contract negotiation", r"\bcontract negotiations?\b|\bnegotiat(?:e|ing) contracts\b|\bdeal negotiations?\b|\bcommercial negotiations?\b"),
    ("Sales methodologies", r"\bspin selling\b|\bsandler\b|\bcommand of the message\b|\bmiller heiman\b|\bvalue selling framework\b|\bforce management\b"), ("Gong", r"\bgong(?:\.io)?\b"),
    ("ZoomInfo", r"\bzoom ?info\b"),
    ("Salesforce administration", r"\bsalesforce (?:admin|administration|administrator|development|developer|flows?|apex|lightning|reports? and dashboards|cpq|service cloud|sales cloud|experience cloud|health cloud|marketing cloud|data cloud|einstein)\b|\bapex\b(?= ,|,| triggers?| classes| code| and)|\blwc\b|\blightning web components\b|\bsoql\b|\bsales cloud\b"),
    ("Sales Navigator", r"\bsales navigator\b"),
    ("Outreach", r"\boutreach\.io\b|\boutreach(?:,| and| or| /) ?(?:salesloft|gong|apollo|zoominfo|salesforce|hubspot|linkedin sales navigator|sales navigator|clari|seamless)\b|\b(?:salesloft|gong|apollo(?:\.io)?|zoominfo|sales navigator|clari),? (?:and |or |/)?outreach\b(?! (?:to|efforts?|campaigns?|activities|and|strategies|programs?|initiatives)\b)"),
    ("CPQ", r"\bcpq\b|\bconfigure,? price,? quote\b"), ("Clari", r"\bclari\b"), ("6sense", r"\b6sense\b"), ("Salesloft", r"\bsalesloft\b"),
    ("Challenger Sale", r"\bchallenger (?:sale|selling|methodology|model|sales)\b"),
    ("Clay", r"\bclay(?:\.com)?(?:,| and| or| /) ?(?:apollo|zoominfo|outreach|hubspot|salesforce|n8n|zapier)\b|\b(?:apollo|zoominfo|outreach|hubspot|salesforce|n8n|zapier),? (?:and |or |/)?clay\b|\bclay\.com\b|\bclay tables?\b"),
    ("Highspot", r"\bhighspot\b"),
    ("Apollo.io", r"\bapollo\.io\b|\bapollo(?:,| and| or| /) ?(?:zoominfo|outreach|salesloft|clay|sales navigator|lusha|seamless)\b|\b(?:zoominfo|outreach|salesloft|clay|sales navigator|lusha|seamless(?:\.ai)?),? (?:and |or |/)?apollo\b"),
    ("DocuSign", r"\b(?:docusign|pandadoc|adobe sign)(?:,| and| or| /) ?(?:salesforce|ironclad|pandadoc|docusign|hubspot|cpq|gong)\b|\b(?:salesforce|ironclad|pandadoc|hubspot|cpq|gong|clm),? (?:and |or |/)?(?:docusign|pandadoc)\b|\bdocusign (?:clm|cpq|admin|integration)\b|\bpandadoc\b"),
    # marketing
    ("Performance marketing", r"\bperformance marketing\b|\bgrowth marketing\b|\buser acquisition\b|\bpaid acquisition\b|\bpaid media\b|\bpaid channels?\b"),
    ("Event marketing", r"\bevent marketing\b|\btrade shows?\b|\bfield marketing\b|\bconferences and events\b|\bexperiential marketing\b"),
    ("Product marketing", r"\bproduct marketing (?:experience|background|skills|expertise)\b|\b(?:experience|background|years) in (?:b2b |saas |technical )?product marketing\b|\bpositioning (?:and|&) messaging\b|\bmessaging (?:and|&) positioning\b|\bproduct positioning\b"),
    ("Marketing automation", r"\bmarketing automation\b"), ("Content marketing", r"\bcontent (?:marketing|strategy|calendar)\b|\beditorial calendar\b"),
    ("Account-based marketing", r"\baccount[- ]based (?:marketing|experience)\b|\babm\b"),
    ("Marketing attribution", r"\b(?:multi-touch )?attribution model(?:l)?(?:ing|s)?\b|\bmarketing mix model(?:l)?ing\b|\bmarketing attribution\b|\bincrementality\b|\bmmm\b"),
    ("Marketo", r"\bmarketo\b"), ("Influencer marketing", r"\binfluencer (?:marketing|partnerships|campaigns|relations|programs?)\b|\bcreator (?:partnerships|marketing|programs?)\b"),
    ("Lifecycle marketing", r"\blifecycle marketing\b|\bcrm marketing\b|\bretention marketing\b"),
    ("Copywriting", r"\bcopywriting\b|\bcopy ?editing\b|\bwriting copy\b|\bad copy\b|\bux writing\b|\bux copy\b|\bmicrocopy\b"),
    ("CMS", r"\bcontent management systems?\b|\b(?:hubspot|wordpress|headless|drupal|webflow) cms\b|\bcms (?:platforms?|tools?|experience)\b"),
    ("Google Analytics", r"\bgoogle analytics\b|\bga4\b|\buniversal analytics\b"),
    ("Email marketing", r"\bemail (?:marketing|campaigns?|automation|nurture)\b|\bnurture (?:campaigns?|streams|programs)\b|\bdrip campaigns?\b"),
    ("Paid social", r"\bpaid social\b|\bsocial ads\b|\bsocial media advertising\b"),
    ("Social media marketing", r"\bsocial media (?:marketing|management|strategy|campaigns?|content)\b|\borganic social\b"),
    ("Contentful", r"\bcontentful\b"), ("PPC", r"\bppc\b|\bpay[- ]per[- ]click\b|\bpaid search\b|\bsearch engine marketing\b"),
    ("Braze", r"\bbraze\b"), ("Google Ads", r"\bgoogle ads\b|\badwords\b|\bgoogle ad manager\b|\bsearch ads 360\b"),
    ("AppsFlyer", r"\bappsflyer\b"),
    ("Iterable", r"\biterable\b(?! (?:objects?|protocol))"),
    ("Affiliate marketing", r"\baffiliate (?:marketing|programs?|networks?|partnerships|channels?)\b|\bimpact\.com\b|\bpartnerize\b|\bcj affiliate\b|\brakuten advertising\b"),
    ("Programmatic advertising", r"\bprogrammatic (?:advertising|ads|media|buying|display|campaigns|channels|video)\b|\bdv360\b|\bthe trade desk\b"),
    ("Google Tag Manager", r"\bgoogle tag manager\b|\btag management\b|\btealium\b"), ("WordPress", r"\bwordpress\b"),
    ("Meta Ads", r"\b(?:meta|facebook|fb|instagram) ads\b|\bmeta ads manager\b|\bmeta business (?:manager|suite)\b|\bfacebook (?:and|&) instagram ads\b|\bmeta advertising\b|\bfacebook advertising\b"),
    ("Customer.io", r"\bcustomer\.io\b"),
    ("Salesforce Marketing Cloud", r"\bsalesforce marketing cloud\b|\bmarketing cloud\b(?!-native)|\bsfmc\b|\bexacttarget\b"),
    ("Segment", r"\bsegment(?:\.io|\.com| cdp)\b|\btwilio segment\b|\bsegment(?:,| and| or| /) ?(?:amplitude|mixpanel|braze|rudderstack|hightouch|census|mparticle|heap|snowplow)\b|\b(?:amplitude|mixpanel|braze|rudderstack|hightouch|census|mparticle|heap|snowplow|google analytics),? (?:and |or |/)?segment\b(?! (?:of|the|our|your|by|level|growth|strategy|leads?|owners?|marketing))"),
    ("LinkedIn Ads", r"\blinkedin ads\b|\blinkedin campaign manager\b|\blinkedin advertising\b"), ("Semrush", r"\bsem ?rush\b"),
    ("Google Search Console", r"\b(?:google )?search console\b|\bwebmaster tools\b"), ("Hootsuite", r"\bhootsuite\b"),
    ("Adobe Analytics", r"\badobe analytics\b|\bomniture\b|\badobe experience (?:platform|cloud)\b|\badobe target\b"),
    ("App store optimization", r"\bapp store optimi[sz]ation\b|\baso\b(?= (?:strategy|experience|operational|operations|assets?|campaigns|tools?|specialist|manager))|\b(?:ua|seo),? (?:and |or |/)?aso\b|\baso,? (?:and |or |/)?(?:ua|seo)\b"),
    ("Conversion rate optimization", r"\bconversion rate optimi[sz]ation\b|\blanding page optimi[sz]ation\b"),
    # customer support
    ("Customer onboarding", r"\bcustomer onboarding\b|\bclient onboarding\b|\bonboarding (?:new )?(?:customers|clients|accounts)\b"),
    ("CSAT", r"\bcsat\b|(?<!practitioners \()\bnps\b(?!/pas?\b| (?:score )?(?:of|is) \d)|\bnet promoter (?:scores?|surveys?)\b(?! (?:\(nps\) )?of \d)|\bcustomer satisfaction scores?\b|\bces\b(?=,| and| or|/)"),
    ("Ticketing systems", r"\bticketing (?:systems?|tools?|software)\b|\bticket management\b"),
    ("Escalation management", r"\bescalation management\b|\bhandl(?:e|ing) escalations\b|\bescalated (?:issues|cases|tickets)\b"),
    ("Gainsight", r"\bgainsight\b"),
    ("Contact center software", r"\bfive9\b|\btalkdesk\b|\bgenesys\b|\bnice (?:incontact|cxone)\b|\baircall\b|\bdialpad\b|\bringcentral\b|\bamazon connect\b|\bcontact cent(?:er|re) (?:software|platforms?|technology)\b|\bccaas\b"),
    ("Salesforce Service Cloud", r"\bservice cloud\b"), ("Jira Service Management", r"\bjira service (?:management|desk)\b|\bjsm\b"), ("Intercom", r"\bintercom\b(?! systems?)"),
    # business systems
    ("ERP", r"\berps?\b|\benterprise resource planning\b"),
    ("E-commerce", r"\b(?:experience|background) (?:in|with) (?:\w+ ){0,2}?e-?commerce\b|\be-?commerce (?:experience|platforms?|operations|marketing|analytics|management|merchandising|brands)\b|\bdtc\b|\bd2c\b"),
    ("SAP S/4HANA", r"\bs/?4 ?hana\b|\bsap hana\b"),
    ("Oracle NetSuite", r"\bnetsuite (?:erp|administrator|admin|suitescript|saved searches|implementation|oneworld)\b|\bsuitescript\b|\bsuiteflow\b|\bsaved searches\b"),
    # finance and accounting
    ("Reconciliations", r"(?<!medication )(?<!medicine )(?<!med )(?<!drug )(?<!allergy )\breconciliations?\b(?! loops?)|\breconcil(?:e|ing) accounts\b"),
    ("Audit", r"\b(?:external|internal|financial|statutory|it) audits?\b|\baudit (?:experience|procedures|standards|readiness|support)\b|\bpcaob\b"),
    ("Financial modeling", r"\bfinancial model(?:l)?(?:ing|s)?\b|\bexcel model(?:l)?ing\b|\b(?:three|3)[- ]statement models?\b"),
    ("FP&A", r"\bfp&a\b|\bfinancial planning (?:and|&) analysis\b|\bbudgeting (?:and|&) forecasting\b|\bvariance analysis\b"),
    ("Month-end close", r"\bmonth[- ]end close\b|\bmonth[- ]end closing\b|(?<!bonus at )\bmonth[- ]end\b(?! (?:inventor|stock|physical|counts?\b|bonus))|\bclose process\b|\bfinancial close\b|\byear[- ]end close\b"),
    ("Card payments", r"\bcard (?:payments?|issuing|processing|networks?|schemes?)\b|\b(?:visa|mastercard) (?:and|&|/) (?:mastercard|visa)\b|\binterchange (?:fees|rates)\b|\bchargebacks?\b|\bpayment processing\b"),
    ("M&A", r"\bm&a\b|\bmergers (?:and|&) acquisitions\b|\bcorporate development\b"), ("Internal controls", r"\binternal controls?\b|\bicfr\b|\bcoso\b"), ("GAAP", r"\bgaap\b"),
    ("Revenue recognition", r"\brevenue recognition\b|\basc ?606\b|\bifrs ?15\b"),
    ("Tax compliance", r"\btax (?:compliance|returns?|filings?|provisions?|planning|research)\b|\bindirect tax\b|\bsales (?:and use )?tax\b|\bvat\b|\bgst\b(?=,| and| or|/| returns?| compliance)|\basc ?740\b"),
    ("Big Four", r"\bbig (?:4|four)\b"), ("Underwriting", r"\bunderwriting\b|\bcredit (?:analysis|decisioning|underwriting|memos?)\b"), ("Derivatives", r"\bderivatives\b"),
    ("Accounts payable", r"\baccounts payable\b|\b(?<!\w)a/p\b|\bvendor payments\b|\binvoice processing\b|\bthree-way match\b|\b3-way match\b"),
    ("Treasury", r"\btreasury (?:management|operations|systems?)\b|\bcorporate treasury\b|\bcash (?:and|&) liquidity management\b|\bkyriba\b|\bfx hedging\b|\bliquidity management\b"),
    ("Payroll", r"\bpayroll (?:processing|operations|administration|systems?|experience|compliance|tax(?:es)?|software|platforms?|providers?|cycles?|reconciliations?)\b|\b(?:process|run|running|processing) payroll\b|\bmulti-country payroll\b|\bglobal payroll\b"),
    ("Investor relations", r"\binvestor relations\b|\bearnings calls?\b|\bboard materials\b|\binvestor (?:reporting|updates|presentations)\b"),
    ("Accounts receivable", r"\baccounts receivable\b|\b(?<!\w)a/r\b|\bcash application\b|\bcredit control\b|\bcollections (?:process|operations|team|specialist|management)\b"),
    ("Fixed income", r"\bfixed income\b|\bbonds? markets?\b|\bcredit markets\b|\binterest rate products\b"), ("Coupa", r"\bcoupa\b"),
    ("Consolidation", r"\bfinancial consolidation\b|\bconsolidations? (?:of|and) (?:financial|entities|subsidiaries)\b|\bintercompany (?:transactions|eliminations|accounting|reconciliations?)\b|\bmulti-entity (?:consolidation|accounting|close)\b|\bconsolidation (?:modules?|process|accounting)\b"),
    ("HFT", r"\bhft\b|\bhigh[- ]frequency trading\b|\balgorithmic trading\b|\balgo trading\b|\bsystematic trading\b"),
    ("ACH", r"\bach\b(?= (?:payments?|transfers?|transactions?|files?|network|returns|processing|debits?|credits?|rails?)|,| and| or|/|\))|\bnacha\b|\bfedwire\b|\bwire transfers?\b"),
    ("IFRS", r"\bifrs\b|\binternational financial reporting standards\b"),
    ("Oracle ERP", r"\boracle (?:fusion|ebs|e-business suite|erp|cloud erp|financials|hcm|scm|epm|cloud|r12|jd edwards)\b|\bjd edwards\b|\bpeoplesoft\b"), ("Anaplan", r"\banaplan\b"),
    ("Concur", r"\bsap concur\b|(?-i:\bConcur\b)(?! with)"), ("Adaptive Planning", r"\badaptive insights\b|\bworkday adaptive\b|(?-i:\bAdaptive Planning\b)"),
    ("Transfer pricing", r"\btransfer pricing\b"), ("Lease accounting", r"\basc ?842\b|\bifrs ?16\b|\blease accounting\b"), ("QuickBooks", r"\bquick ?books\b|\bqbo\b"),
    ("Carta", r"(?-i:\bCarta\b)(?! (?:de|di|da|do|del))"),
    ("DCF", r"\bdcf\b|\bdiscounted cash flows?\b|\bvaluation (?:methods|methodologies|models?|analysis)\b|\blbo models?\b"), ("Avalara", r"\bavalara\b"),
    ("BlackLine", r"\bblackline\b"), ("Xero", r"\bxero\b"), ("Sage Intacct", r"\bintacct\b"),
    ("SEPA", r"\bsepa\b|\bfaster payments\b|\bbacs\b|\bchaps\b"), ("OneStream", r"\bonestream\b"),
    ("SWIFT payments", r"\bswift (?:payments?|messages?|messaging|network|mt\d*|mx|codes?|gpi|transfers?)\b|\bswift ?/ ?(?:sepa|ach|iso ?20022)\b|\b(?:sepa|ach|fedwire|iso ?20022),? (?:and |or |/)?swift\b|\biso ?20022\b"),
    # HR and recruiting
    ("Performance management", r"(?<!application )\bperformance management\b(?! (?:tools|platforms?|software|solutions))"),
    ("HRIS", r"\bhris\b|\bhcm (?:systems?|platforms?|software)\b|\bhr (?:systems?|technology|tech)\b"),
    ("Workforce planning", r"\bworkforce planning\b|\bheadcount planning\b|\borg design\b|\borganizational design\b|\borganisational design\b"),
    ("Employee relations", r"\bemployee relations\b|\bworkplace investigations?\b"),
    ("Full-cycle recruiting", r"\bfull[- ]cycle recruit(?:ing|ment|er)\b|\b(?:full|end)[- ]to[- ]end recruit(?:ing|ment)\b|\b360 recruit"),
    ("Compensation", r"\bcompensation (?:design|planning|analysis|analytics|benchmarking|modell?ing|strategy|reviews?|cycles?)\b|\bsalary benchmarking\b|\bjob level(?:l)?ing\b|\bjob architecture\b|\bequity administration\b|\bstock (?:plan )?administration\b"),
    ("Greenhouse", r"\b(?:experience|familiarity|proficiency|knowledge|expertise) (?:with|in|using|of) (?:\w+(?:,| or| and|/) ?){0,4}?greenhouse\b(?![\s-]+(?:gas|gases|ghg|emissions?|effect|operations?|grow\w*|crops?|production|horticultur\w*|plants?|vegetables?|flowers?|nurser\w*|structures?|construction|climate|cultivat\w*|hemp|cannabis|produce|environments?|technicians?|workers?|crew))|\bgreenhouse(?:,| or| and| /|/) ?(?:lever|ashby|workday|icims|gem|linkedin|bamboohr|rippling|smartrecruiters|jobvite|modernloop|goodtime)\b|\b(?:lever|ashby|workday|icims|gem|bamboohr|rippling|smartrecruiters|jobvite|successfactors),? (?:and |or |/)?greenhouse\b|\b(?:ats|applicant tracking systems?)(?: platforms?| tools?)?,? (?:such as|like|e\.g\.,?|including) (?:\w+,? (?:or |and )?){0,3}?greenhouse\b|\bats: greenhouse\b|\bgreenhouse (?:ats|admin\w*|recruiting|reports?|reporting)\b"),
    ("Applicant tracking systems", r"(?<!our )(?<!its )(?<!through )\bapplicant tracking systems?\b|\b(?:recruiting|recruitment|hiring|sourcing|candidates?|talent)\b[^.\n]{0,60}(?<!our )\bats\b(?!/)|(?<!our )\bats\b(?!/)[^.\n]{0,60}\b(?:recruiting|recruitment|hiring|sourcing|candidates?|talent)\b"),
    ("LinkedIn Recruiter", r"\blinkedin recruiter\b|\blinkedin talent\b"),
    ("Technical recruiting", r"\btechnical recruit(?:ing|ment)\b|\btech(?:nical)? hiring\b|\bengineering (?:hiring|recruiting)\b"),
    ("Deel", r"\bdeel\b"),
    ("Employment law", r"\b(?:knowledge|understanding|experience|expertise|familiarity) (?:of|with|in) (?:\w+ ){0,4}?(?:employment|labou?r) laws?\b|\bemployment law (?:experience|expertise|knowledge|matters|issues|compliance|advice)\b|\bwage and hour (?:compliance|claims)\b|\b(?:knowledge|understanding|experience|expertise|familiarity) (?:of|with|in) (?:[\w,&-]+ ){0,6}?wage and hour laws?\b|\b(?:ensur\w+|maintain\w*|monitor\w*|oversee\w*) (?:\w+ )?compliance with [^.\n]{0,60}wage and hour laws?\b"),
    ("Benefits administration", r"\bbenefits administration\b|\bbenefits? (?:program|plan) (?:design|management|administration)\b|\bopen enrollment (?:process|administration|period)\b|\bleave (?:administration|management)\b|\bcobra administration\b|\b401\(k\) administration\b"),
    ("Boolean search", r"\bboolean (?:search|strings?|sourcing|logic)\b|\bx-ray search"),
    ("ADP", r"\badp (?:workforce now|payroll|vantage|celergo|globalview|run)\b|\b(?:rippling|workday|gusto|paylocity|paycom|paychex|ukg|ceridian|dayforce|bamboohr),? (?:and |or |/)?adp\b|\badp,? (?:and |or |/)?(?:rippling|workday|gusto|paylocity|paycom|paychex|ukg|ceridian|dayforce|bamboohr|successfactors)\b"),
    ("Ashby", r"\bashby(?:hq)?(?:,| and| or| /) ?(?:greenhouse|lever|workday|icims|gem)\b|\b(?:greenhouse|lever|workday|icims|gem),? (?:and |or |/)?ashby\b|\bashby (?:ats|recruiting)\b"),
    ("UKG", r"\bukg\b|\bultipro\b|\bkronos\b"),
    ("Lever", r"\blever(?:,| and| or| /) ?(?:greenhouse|ashby|workday|icims|gem|smartrecruiters|workable)\b|\b(?:greenhouse|ashby|workday|icims|gem|smartrecruiters|workable),? (?:and |or |/)?lever\b(?!age)"),
    ("BambooHR", r"\bbamboo ?hr\b"), ("SuccessFactors", r"\bsuccess ?factors\b"),
    # legal and compliance
    ("Regulatory compliance", r"\bregulatory (?:compliance|frameworks?|reporting|change|filings|submissions|affairs|examinations?|exams?)\b|\bcompliance (?:monitoring|testing)\b"),
    ("SOX", r"\bsox\b|\bsarbanes[- ]oxley\b|\bj-?sox\b"), ("HIPAA", r"\bhipaa\b"),
    ("KYC", r"\bkyc\b(?= (?:procedures|processes|checks|reviews|requirements|policies|operations|onboarding|refresh|analyst|verification|programs?|documentation)|/|,| and)|\bknow your customer\b|\bcustomer due diligence\b|\benhanced due diligence\b|\b(?:cdd)(?:,| and| or| /|/) ?(?:edd|kyc|aml)\b|\b(?:edd|kyc|aml),? (?:and |or |/ ?)?(?:cdd)\b"),
    ("Fraud prevention", r"\bfraud (?:prevention|investigations?|analytics|operations|risk|monitoring|models?|strategy|rules)\b|\banti-fraud\b|\bfraud detection (?:models?|systems?|rules)\b"),
    ("GRC", r"\bgrc\b|\bgovernance,? risk,? (?:and|&) compliance\b"),
    ("Law degree", r"\bjuris doctor(?:ate)?\b|\bj\.d\.(?= |,|\))|\bjd (?:degree|from|or|required)\b|\b(?:jd|j\.d\.|llb|ll\.b\.?|llm|ll\.m\.?) (?:or|and|/) (?:jd|llb|llm|j\.d\.|ll\.b|ll\.m)\b|\blaw degree\b|\bllb\b|\bll\.b\b|\bqualified (?:lawyer|solicitor|attorney)\b"),
    ("Contract management", r"\bcontract (?:lifecycle )?management\b|\bclm\b|\bironclad\b|\bicertis\b|\bconga\b(?=,| and| or|/)|\bagiloft\b"),
    ("GDPR", r"\b(?:knowledge|understanding|experience|familiarity|expertise|working knowledge|compliance) (?:of|with|in|under) (?:\w+ ){0,5}?gdpr\b|\bgdpr(?:,| and| or| /) ?(?:ccpa|hipaa|soc ?2|iso ?27001|pci|cpra|lgpd|dpa|eprivacy|uk gdpr)\b|\b(?:ccpa|hipaa|soc ?2|iso ?27001|pci[- ]?dss|cpra|lgpd|data protection|privacy),? (?:and |or |/)?gdpr\b|\bgdpr (?:compliance|requirements|frameworks?|programs?|audits?|expertise|knowledge)\b"),
    ("BSA/AML", r"\bbank secrecy act\b|\bbsa\b(?=/aml|,? (?:and|&) aml| compliance| officer| regulations?| requirements)|\bbsa/aml\b|\banti[- ]money laundering\b|\btransaction monitoring\b|\bsuspicious activity reports?\b|\bsars?\b(?= filings?| reports?| filing)|\bctrs?\b(?= filings?)"),
    ("Litigation", r"\blitigation\b|\bdisputes? resolution\b"),
    ("Data privacy", r"\bdata privacy (?:laws?|regulations|compliance|programs?|engineering|frameworks|requirements|expertise|experience)\b|\b(?:knowledge|understanding|experience|expertise|familiarity) (?:of|with|in) (?:\w+ ){0,3}?(?:data )?privacy (?:laws?|regulations)\b|\bprivacy (?:programs?|compliance|by design|impact assessments?|engineering|counsel)\b|\bdpias?\b|\bdata protection (?:impact|officer)\b"),
    ("Bar admission", r"\b(?:admitted|admission|licensed) to (?:practi[cs]e (?:law )?in |the )?(?:[a-z]+ ){0,3}?bar\b|\bbar (?:admission|membership|licen[cs]e)\b|\bactive (?:\w+ ){0,3}?bar (?:membership|licen[cs]e|status|admission)\b|\bmember (?:in good standing )?of (?:the|a) (?:\w+ ){0,3}?bar\b|\bin good standing (?:with|of|in) (?:the|a|at least one) (?:\w+ ){0,3}?bar\b|\bstate bar\b"),
    ("CCPA", r"\bccpa(?:,| and| or| /) ?(?:gdpr|hipaa|lgpd)\b|\b(?:gdpr|hipaa|lgpd|privacy laws? such as),? (?:and |or |/)?ccpa\b"),
    ("Contract drafting", r"\bdraft(?:ing)?,? (?:review(?:ing)?,? )?(?:and )?negotiat(?:e|ing) (?:\w+ ){0,3}?(?:contracts|agreements)\b|\bcontract drafting\b|\bdrafting (?:and reviewing )?(?:contracts|agreements)\b|\b(?:draft|review) (?:and (?:draft|review|negotiate) )?(?:commercial )?contracts\b"),
    ("Sanctions screening", r"\bofac\b|\bsanctions (?:screening|compliance|regimes?|programs?|lists?|regulations|risk|laws?)\b"),
    ("MiCA", r"(?-i:\bMiCAR?\b)|\bmarkets in crypto-?assets\b"),
    ("Corporate governance", r"\bcorporate governance\b|\bboard governance\b|\bcorporate secretar(?:y|ial)\b|\bentity management\b|\bboard minutes\b"),
    ("SEC regulations", r"\bsec (?:regulations|rules|reporting|filings|compliance|registered|registration)\b|(?<!\$)\b10-k\b|(?<!\$)\b10-q\b|\binvestment advisers act\b|\bexchange act\b|\breg (?:bi|nms|sho)\b"),
    ("FINRA", r"\bfinra\b|\bseries (?:7|24|57|63|65|66|79|82|99)\b|\bsie (?:exam|licen[cs]e)\b"),
    ("Intellectual property", r"\bintellectual property (?:law|rights|matters|portfolio|strategy|protection|counsel|litigation|licensing)\b|\bpatent (?:law|prosecution|filings?|portfolio|litigation|applications?)\b|\btrademark (?:law|prosecution|portfolio|filings|clearance)\b|\bip (?:law|portfolio|strategy|counsel|protection|licensing)\b"),
    ("Employment contracts", r"\bemployment (?:contracts|agreements|documentation)\b|\boffer letters\b"),
    ("eDiscovery", r"\be-?discovery\b|\brelativity\b(?= ,|,| and| or|/| review| one)|\blitigation support\b|\blegal holds?\b"),
    ("FCA regulations", r"\bfca\b|\bfinancial conduct authority\b|\bconsumer duty\b|\bsm&cr\b|\bprudential regulation authority\b"),
    ("Export controls", r"\b(?:knowledge|understanding|experience|familiarity|expertise) (?:of|with|in) (?:\w+ ){0,4}?(?:export controls?|itar|ear)\b|\beccns?\b|\bexport classification\b|\bexport licen[cs]ing\b"),
    ("CFTC", r"\bcftc\b|\bcommodity futures trading commission\b"),
    ("Legal research", r"\blegal research\b|\bwestlaw\b|\blexis ?nexis\b|\blexis\+?\b|\bpractical law\b"),
    ("Anti-bribery", r"\bfcpa\b|\bforeign corrupt practices act\b|\banti[- ](?:bribery|corruption)\b|\buk bribery act\b"),
    ("Licensing", r"\bmoney transmitter licen[cs](?:e|es|ing)\b|\bregulatory licen[cs](?:e|es|ing)\b|\be-?money licen[cs]e\b|\bemi licen[cs]e\b"),
    # crypto
    ("Crypto custody", r"\b(?:digital[- ]assets?|crypto\w*|bitcoin|stablecoins?) custody\b|\bcustody (?:of|for) (?:digital assets|crypto\w*)\b|\bhot wallets?\b|\bfireblocks\b|\bself-custody\b"),
    ("Staking", r"\bstaking\b|\bvalidators?\b(?= nodes?| operations| infrastructure|,| and)|\bliquid staking\b|\brestaking\b"),
    ("On-chain analytics", r"\bon-?chain (?:analytics|analysis|data|metrics|investigations?)\b|\bdune analytics\b|\bnansen\b|\bblockchain analytics\b|\bchainalysis\b|\btrm labs\b|\bsubgraphs?\b(?=[^.]{0,60}(?:chain|web3|protocol))"),
    ("DEX", r"\bdexs?\b|\bdecentrali[sz]ed exchanges?\b|\bamms?\b|\bautomated market makers?\b|\buniswap\b|\bperps?\b(?= dex|,| and| exchanges?| trading)|\bperpetual (?:futures|swaps|contracts)\b"),
    ("Market making", r"\bmarket[- ]making\b|\bliquidity provi(?:sion|ders?|ding)\b"),
    ("Wallets", r"\bwallet (?:development|infrastructure|integrations?|sdks?|security|apps?)\b|\bnon-custodial wallets?\b|\bsmart wallets?\b|\bembedded wallets?\b|\bmetamask\b|\bwalletconnect\b"),
    ("MPC", r"\bmpc\b|\bmulti-?party computation\b|\bthreshold signatures?\b|\btss\b(?=,| and| wallets?)"),
    ("Rollups", r"\brollups?\b|\blayer[- ]?2 (?:scaling|networks?|solutions?|chains?|protocols?|blockchains?|ecosystems?)\b|\bl2 (?:chains?|networks?|scaling|rollups?|solutions?|blockchains?|ecosystems?)\b|\bzk-?evm\b"),
    ("Arbitrum", r"\barbitrum\b"),
    ("Tokenomics", r"\btokenomics\b|\btoken (?:design|launches|listings?|generation event)\b|\btge\b|\bairdrops?\b"),
    ("Smart contract auditing", r"\bsmart contract (?:audit(?:s|ing|ors?)?|security|vulnerabilit(?:y|ies)|reviews?)\b|\bsecurity audits? of smart contracts\b|\bslither\b|\bechidna\b|\bcertora\b"),
    ("Web3", r"\bweb ?3\b(?!\.js|js|\.py)"), ("Blockchain", r"\bblockchains?\b"),
    # hardware and robotics
    ("Control systems", r"(?<!version )(?<!source )(?<!revision )(?<!access )(?<!vehicle safety )(?<!safety and )(?<!document )(?<!quality )(?<!inventory )(?<!cost )(?<!pest )(?<!infection )\bcontrol (?:systems|theory|loops?|algorithms|engineering)\b|\bpid (?:control|controllers?|loops?|tuning)\b|\bkalman filters?\b|\bstate estimation\b|\bmpc\b(?= control)|\bmodel predictive control\b"),
    ("Firmware", r"\bfirmware\b|\bbootloaders?\b"), ("Mechatronics", r"\bmechatronics?\b|\belectromechanical\b|\bactuators?\b|\bsensors and actuators\b|\bstepper motors?\b|\bbldc\b"),
    ("Hardware testing", r"\bhardware (?:testing|validation|verification|bring-?up|debugging|test)\b|\bhil\b|\bhardware[- ]in[- ]the[- ]loop\b|\bdvt\b|\bevt\b|\bpvt\b|\bemc (?:testing|compliance)\b|\bemi/emc\b|\bemc/emi\b"),
    ("Test equipment", r"\boscilloscopes?\b|\bspectrum analy[sz]ers?\b|\blogic analy[sz]ers?\b|\bnetwork analy[sz]ers?\b|\bfunction generators?\b|\btest equipment\b|\blab equipment\b"),
    ("High-performance computing", r"\bhpc\b|\bhigh[- ]performance computing\b|\bslurm\b|\bmpi\b|\binfiniband\b|\brdma\b|\bnccl\b"),
    ("Storage systems", r"(?<!energy )(?<!battery )(?<!file )(?<!medical )(?<!medication )(?<!material )(?<!grain )\bstorage systems?\b|\bdistributed storage\b|\bobject storage\b|\bblock storage\b|\bceph\b|\bnvme\b|\bfile systems? (?:development|design|internals)\b"),
    ("Hardware interfaces", r"\bi2c\b|\buart\b|\bpcie\b|\bjtag\b|\bgpio\b|\bmipi\b|\bddr\d?\b|\bethernet phy\b|\bspi bus\b|\busb protocols?\b|\b(?:usb|spi|ethernet)(?:,| and| or| /|/) ?(?:i2c|uart|pcie|spi|jtag|gpio|can|rs-?(?:232|485))\b|\b(?:i2c|uart|pcie|spi|jtag|gpio|can|rs-?(?:232|485)),? (?:and |or |/ ?)?(?:usb|spi|ethernet)\b"),
    ("PCB design", r"\bpcbs?\b|\bprinted circuit boards?\b|\baltium\b|\bkicad\b|\borcad\b|\ballegro\b(?= pcb)|\bpads (?:layout|pcb)\b|\b(?:altium|orcad|kicad)(?:,| and| or| /|/) ?(?:cadence )?(?:allegro|pads)\b|\b(?:allegro|pads)(?:,| and| or| /|/) ?(?:altium|orcad|kicad)\b|\bmentor (?:graphics|xpedition)\b|\bboard (?:layout|bring-?up)\b|\bcircuit board design\b"),
    ("Operating systems", r"\boperating systems? (?:internals|development|design|concepts|kernels?)\b|\bos internals\b|\bkernel internals\b|\bsystems programming\b|\bmemory management\b|\bvirtual memory\b|\b(?:kernel|cpu|os|process|thread) schedulers?\b"),
    ("Optics", r"\boptical (?:design|engineering|systems|components|metrology|testing|alignment)\b|\bphotonics\b|\bzemax\b|\bcode v\b|\boptics (?:design|engineering|experience)\b|\b(?:lasers?|optics),? (?:and|&) (?:optics|lasers?|photonics)\b"),
    ("RF engineering", r"\brf (?:design|engineering|circuits?|systems|testing|front[- ]end|hardware|ic)\b|\bradio frequency\b|\bantennas?\b|\bmicrowave (?:engineering|circuits?|design|systems|components|frequenc\w+)\b|\bbluetooth low energy\b|\bble\b|\blorawan\b|\bzigbee\b|\b5g nr\b|\blte\b"),
    ("Robotics", r"\brobotics (?:experience|software|engineering|systems|stack|background|middleware|research|frameworks?)\b|\b(?:experience|background) (?:in|with) robotics\b|\bmotion planning\b|\bpath planning\b|\binverse kinematics\b|\bgazebo\b|\bmoveit\b|\bisaac sim\b|\bmujoco\b|\brobot(?:ic)? (?:arms?|manipulators?|manipulation)\b"),
    ("Networking protocols", r"\bnetworking (?:stack|protocols)\b|\bnetwork stack\b|\bquic\b|\bhttp/?[23]\b|\bdpdk\b|\bebpf\b|\bxdp\b|\bsmartnics?\b|\btcp\b(?= ,|,| stack| and udp)"),
    ("Analog design", r"\banalog (?:design|circuits?|ic|electronics|mixed[- ]signal|front[- ]end)\b|\bmixed[- ]signal\b|\bpower electronics\b|\bpmics?\b|\bdc-dc\b"),
    ("Compilers", r"\bcompilers?\b|\bllvm\b|\bmlir\b|\bclang\b|\bjit compil\w+|\b(?:gcc)(?:,| and| or| /|/) ?(?:gdb|make|cmake|g\+\+|binutils|msvc|iar|keil)\b|\b(?:gdb|make|cmake|g\+\+|binutils|msvc|iar|keil),? (?:and |or |/ ?)?(?:gcc)\b"),
    ("ASIC", r"\basics?\b|\bsoc design\b|\bsystem[- ]on[- ]chip\b|\btape-?out\b|\bsilicon (?:validation|bring-?up|design)\b"),
    ("Computer architecture", r"\bcomputer architecture\b|\bcpu (?:architecture|design|microarchitecture)\b|\barm architecture\b|\brisc-?v\b|\bx86(?:-64)?\b|\bcache coherence\b|\binstruction sets?\b"),
    ("Embedded Linux", r"\bembedded linux\b|\byocto\b|\bbuildroot\b|\blinux kernel\b|\bkernel (?:development|drivers?|modules?)\b|\bdevice drivers?\b|\bdevice tree\b|\bu-?boot\b"),
    ("FPGA", r"\bfpgas?\b|\bxilinx\b|\bvivado\b|\bquartus\b|\bintel psg\b|\baltera\b"),
    ("RTL design", r"\brtl\b|\bregister transfer level\b|\bmicroarchitecture\b|\bstatic timing analysis\b"),
    ("AUTOSAR", r"\bautosar\b"),
    ("Microcontrollers", r"\bmicrocontrollers?\b|\bmcus?\b|\bstm32\b|\barm cortex(?:-m)?\b|\besp32\b|\bnrf52\b|\barduino\b|\braspberry pi\b|\bpic\d+\b|\bavr\b"),
    ("DSP", r"\bdigital signal processing\b|\bsignal processing\b|\bdsp (?:algorithms|firmware|programming|cores?|processors?|blocks|engineers?)\b"),
    ("GPU programming", r"\bgpu (?:programming|kernels?|architecture|computing|optimi[sz]ation|performance)\b|\bopencl\b|\brocm\b|\b(?:cuda|sycl),? (?:and |or |/ ?)?hip\b|\bhip(?:,| and| or| /|/) ?(?:cuda|sycl)\b|\bmetal shaders?\b|\bcutlass\b"),
    ("Lidar", r"\blidars?\b|\bpoint clouds?\b"), ("RTOS", r"\brtos\b|\bfreertos\b|\bzephyr\b|\bthreadx\b|\bvxworks\b|\bqnx\b|\breal-?time operating systems?\b"),
    ("CAN bus", r"\bcan bus\b|\bcan-?fd\b|\bcanopen\b|\bj1939\b|\blin bus\b|\bautomotive ethernet\b|\bflexray\b|\bvector canoe\b|\bcanoe(?:,| and| or| /|/) ?(?:canalyzer|canape|capl)\b|\bcanalyzer\b"),
    ("Sensor fusion", r"\bsensor fusion\b|\bvisual (?:slam|odometry)\b|\bslam (?:algorithms|systems|pipelines)\b|\bsimultaneous locali[sz]ation and mapping\b"),
    ("SystemVerilog", r"\bsystemverilog\b|\bsystem verilog\b"),
    ("Cadence", r"\bcadence (?:virtuoso|innovus|genus|xcelium|spectre|allegro|tools|design systems|suite|custom|pegasus|quantus|voltus|tempus|eda|pvs|conformal|incisive|and/or synopsys)\b|\b(?:cadence \(|cadence[^.\n]{0,60}[ (])virtuoso\b|\bvirtuoso (?:layout|schematic|ade)\b|(?-i:\bVirtuoso\b)(?=[^.\n]{0,40}\b(?:spectre|calibre|layout|schematics?)\b)|\b(?:cadence)(?:,| and| or| /|/) ?(?:synopsys|mentor(?: graphics)?|siemens eda|virtuoso)\b|\b(?:synopsys|mentor(?: graphics)?|siemens eda|virtuoso),? (?:and |or |/ ?)?(?:cadence)\b"),
    ("LabVIEW", r"\blabview\b|\bteststand\b|\bnational instruments\b|\bni daq\b"), ("SPICE", r"\bspice\b(?= simulations?|,| models?| and| or)|\bltspice\b|\bhspice\b|\bpspice\b|\bspectre\b"),
    ("Simulink", r"\bsimulink\b|\bstateflow\b"), ("UVM", r"\buvm\b|\buniversal verification methodology\b"), ("VHDL", r"\bvhdl\b"),
    # manufacturing, trades and logistics
    ("CAD", r"(?<![0-9] )(?<![0-9])(?<!hour )(?<!year )(?<!month )(?<!annum )\bcad\b(?! ?\$| ?\d| (?:dollars?|currency|per|salary|annually|pay|plus|base)\b|,? plus|\.? salary)|\bcomputer[- ]aided design\b"),
    ("Procurement", r"\bprocurement (?:experience|operations|processes|process|policies|systems|software|tools|strategy|strategies|best practices|function|teams?|professionals?)\b|\bstrategic sourcing\b|\bsourcing (?:and|&) procurement\b|\bprocure-to-pay\b|\bsupplier (?:negotiations?|qualification|selection|development|evaluation|onboarding)\b|\bcategory management\b"),
    ("Inventory management", r"\binventory (?:management|control|planning|accuracy|optimi[sz]ation|levels|counts?)\b|\bcycle counts?\b|\bcycle counting\b|\bstock control\b"),
    ("Aviation", r"\ba&p licen[cs]e\b|\bairframe and powerplant\b|\bfaa (?:regulations|certificates?|certification|licen[cs]e|part \d+)\b|\bpart (?:121|135|145|91)\b|\bfaa\b|\beasa\b|\bavionics\b|\baircraft maintenance\b"),
    ("Forklift", r"\bforklifts?\b|\bpower(?:ed)? industrial trucks?\b|\breach trucks?\b|\bpallet jacks?\b|\border pickers?\b(?= ,|,| and| or| equipment)|\bscissor lifts?\b|\baerial lifts?\b|\bboom lifts?\b"),
    ("Mechanical assembly", r"\bmechanical assembly\b|\belectro-?mechanical assembly\b|\bassembly (?:line|instructions|drawings|procedures)\b|\bhand tools\b|\bpower tools\b|\btorque (?:tools|wrenches?|specs?)\b"),
    ("CNC machining", r"\bcnc\b|\bg-?code\b|\bmastercam\b|\bcam programming\b|\bmachining\b(?! environment)|\blathes?\b|\bmills?\b(?=,? (?:and |or |& )?(?:lathes?|grinders?|edm|drill press\w*|routers?)\b)|\bhaas\b|\bmazak\b|\bfanuc\b|\bokuma\b"),
    ("GD&T", r"\bgd&t\b|\bgeometric dimensioning\b|\btolerance (?:analysis|stack)"),
    ("Lean manufacturing", r"\blean (?:manufacturing|principles|methodolog(?:y|ies)|six sigma|tools|practices|production|management|thinking|operations|enterprise|processes)\b|\bkaizen\b|\b5s\b|\bvalue stream mapping\b|\bkanban systems?\b|\btoyota production system\b|\bpoka[- ]yoke\b|\bgemba\b"),
    ("Electrical troubleshooting", r"\belectrical (?:troubleshooting|schematics|diagrams|drawings)\b|\btroubleshoot(?:ing)? electrical\b|\bmultimeters?\b|\bmegger\b|\bthree[- ]phase\b|\b3[- ]phase\b|\b480v\b"),
    ("Six Sigma", r"\bsix sigma\b|\b6 ?sigma\b|\bdmaic\b|\b(?:green|black|yellow) belt\b"),
    ("Blueprint reading", r"\b(?:read(?:ing)?|interpret(?:ing)?|understand(?:ing)?) (?:and interpret(?:ing)? )?(?:blueprints|schematics|technical drawings|engineering drawings|mechanical drawings|drawings|wiring diagrams)\b|\bblueprint reading\b"),
    ("Soldering", r"\bsolder(?:ing)?\b|\bipc-?a?-?6\d\d\b|\bj-std-001\b|\brework stations?\b|\bthrough[- ]hole\b|\bsmt\b|\bsurface mount\b"),
    ("Preventive maintenance", r"\bpreventive maintenance\b|\bpreventative maintenance\b|\bpredictive maintenance\b|\bcmms\b|\bmaximo\b"),
    ("FEA", r"\bfea\b|\bfinite element\b|\bansys\b|\babaqus\b|\bcomsol\b|\bnastran\b"), ("FMEA", r"\bp?d?fmea\b|\bfailure modes? and effects?\b"),
    ("HVAC", r"\bhvac(?:/?r)?\b|\bheating,? ventilation\b|\bchillers?\b|\brooftop units?\b|\bboilers?\b(?= ,|,| and| or)"),
    ("Welding", r"\bwelding\b|\bmig\b|\btig\b|\bsmaw\b|\bgmaw\b|\bgtaw\b|\bfcaw\b|\baws d1\.\d\b|\bbrazing\b"),
    ("SPC", r"\bspc\b|\bstatistical process control\b|\bcpk\b|\bmsa\b(?=,| and| or| studies| \()|\bgauge r&r\b|\bppap\b|\bapqp\b"),
    ("Hydraulics", r"\bhydraulics?\b|\bpneumatics?\b|\bhydraulic (?:systems|equipment|presses)\b"),
    ("Siemens NX", r"\bsiemens nx\b|\bunigraphics\b|\bnx cad\b|\bnx(?:,| and| or| /) ?(?:catia|creo|solidworks)\b|\b(?:catia|creo|solidworks),? (?:and |or |/)?nx\b"),
    ("Construction management", r"\bconstruction (?:management|scheduling|documents|drawings|safety|administration)\b|\bprocore\b|\bbluebeam\b|\bpunch lists?\b"),
    ("SolidWorks", r"\bsolid ?works\b"),
    ("Industrial automation", r"\bindustrial automation\b|\bindustrial controls?\b|\bcontrols engineering\b|\bmotion control\b|\bservo (?:drives?|motors?|systems)\b|\bvfds?\b|\bvariable frequency drives?\b"),
    ("Quality inspection", r"\bquality inspections?\b|\bfirst article inspections?\b|\bfai\b(?=,| and| or|/| reports?)|\bincoming inspection\b|\bcmm\b|\bcoordinate measuring\b|\bcalipers?\b|\bmicrometers?\b|\bheight gauges?\b"),
    ("Facilities management", r"\bfacilities management\b|\bfacility management\b|\bbuilding management systems?\b|\bbuilding automation\b|\bbms\b(?=/epms| and epms|,? scada)"),
    ("PLC", r"\bplcs?\b|\bprogrammable logic controllers?\b|\bladder logic\b|\ballen[- ]bradley\b|\brockwell (?:automation|studio)\b|\bstudio ?5000\b|\bsiemens (?:s7|tia portal|step 7)\b|\btia portal\b"),
    ("OSHA", r"\bosha\b"), ("ISO 9001", r"\biso ?9001\b"), ("MRP", r"\bmrp\b|\bmaterial requirements planning\b"),
    ("Low voltage", r"\blow[- ]voltage\b|\bcctv\b|\bfire alarm (?:systems?|panels?|install\w*|technicians?|wiring|devices)\b|\bstructured wiring\b|\bfiber optic\b|\bfibre optic\b"), ("AutoCAD", r"\bauto ?cad\b"),
    ("NFPA 70E", r"\bnfpa ?70e\b|\barc flash\b"),
    ("National Electrical Code", r"\bnational electric(?:al)? code\b|\bnec\b(?= code|,| and| standards| requirements| compliance)|\bjourneyman (?:electrician|licen[cs]e)\b|\bmaster electrician\b|\belectrical licen[cs]e\b"),
    ("Demand planning", r"\bdemand (?:planning|forecasting|planners?)\b|\bsupply planning\b|\bs&op\b|\bsales and operations planning\b|\bibp\b(?=,| and| process)|\bkinaxis\b|\bsap ibp\b|\bsap apo\b"),
    ("Quality management systems", r"\bqms\b|\bquality management systems?\b|\biso ?13485\b|\biso ?14971\b|\biec ?62304\b"),
    ("SCADA", r"\bscada\b|\bhmis?\b|\bdistributed control systems?\b|\bdcs systems?\b|\b(?:dcs)(?:,| and| or| /|/) ?(?:plcs?|scada|hmi)\b|\b(?:plcs?|scada|hmi),? (?:and |or |/ ?)?(?:dcs)\b|\binductive automation\b|\b(?:ignition)(?:,| and| or| /|/) ?(?:scada|hmi|plcs?|wonderware|factorytalk|aveva|wincc)\b|\b(?:scada|hmi|plcs?|wonderware|factorytalk|aveva|wincc),? (?:and |or |/ ?)?(?:ignition)\b|\bwonderware\b|\bfactorytalk\b"), ("CATIA", r"\bcatia\b|\b3dexperience\b"),
    ("CFD", r"\bcfd\b|\bcomputational fluid dynamics\b|\bstar-?ccm\b|\bopenfoam\b|\bansys,? (?:and |or |/ ?)?fluent\b|\bfluent cfd\b|\bfluent(?:,| and| or| /|/) ?(?:cfx|comsol|icepak)\b|\b(?:cfx|comsol|icepak),? (?:and |or |/ ?)?fluent\b"),
    ("Hazmat", r"\bhaz ?mat\b|(?<!bio )(?<!bio-)\bhazardous (?:materials?|waste|goods)\b|\bdangerous goods\b|\biata dgr\b|\bdot hazmat\b"),
    ("Revit", r"\brevit\b"),
    ("Additive manufacturing", r"\badditive manufacturing\b|\b3d printing\b"),
    ("Freight", r"\bfreight (?:forwarding|brokerage|operations|logistics|audit|management|experience)\b|\bltl\b|\bftl\b|\bdrayage\b|\bintermodal\b|\b(?:ocean|air) freight\b"),
    ("WMS", r"\bwms\b|\bwarehouse management systems?\b|\bmanhattan (?:associates|scale|active|wms)\b|\bblue yonder\b|\bjda\b|\bhighjump\b|\bkorber\b|\bkörber\b"),
    ("Last-mile delivery", r"\blast[- ]mile\b|\broute planning\b|\broute optimi[sz]ation\b"),
    ("Composites", r"\bcomposites?\b(?= manufacturing| layup| materials| fabrication| repair)|\bcarbon fib(?:er|re)\b|\blay-?up\b|\bautoclave (?:cur\w+|layup)\b|\bprepreg\b"),
    ("Creo", r"\bcreo\b(?! que)|\bpro/?engineer\b(?!ing)"),
    ("Cost estimating", r"\bcost estimat(?:ing|es|ion)\b|\bconstruction estimating\b|\bquantity takeoffs?\b|\bestimating (?:software|experience)\b|\bbid estimat\w+"),
    ("GMP", r"\bc?gmp\b|\bgood manufacturing practices?\b|\bglp\b(?!-)|\bgxp\b"),
    ("Customs compliance", r"\bcustoms (?:clearance|brokerage|compliance|regulations|documentation|entries|declarations)\b|\bhts codes?\b|\btariff classification\b|\bimport/export\b|\bimport and export\b"),
    ("RF scanners", r"\brf (?:scanners?|guns?)\b|\bhandheld scanners?\b|\bbarcode scanners?\b|\bscanning equipment\b"),
    ("DOT regulations", r"\bdot (?:regulations|compliance|physical|medical card|requirements|drug test(?:ing)?)\b|\bdepartment of transportation\b|\bfmcsa\b|\bhours of service\b|\beld\b"),
    ("Onshape", r"\bonshape\b"),
    ("TMS", r"\btransportation management systems?\b|\btms\b(?= systems?| software|,| and| or|/| platforms?)|\bmcleod\b|\bmercurygate\b|\boracle otm\b"),
    ("CDL", r"\bcdl\b|\bcommercial driver['’]?s licen[cs]e\b|\bclass [ab] licen[cs]e\b"),
    # healthcare
    # "Clinical trials" only from words of trials (23 Dec 2026): a clinic's "Clinical Site Supervisor" had it from "partnering with Clinical
    # Operations Manager", which at a clinic is the one who runs it; "clinical development" is also a nurse's own growth ("our Clinical
    # Development Program for new graduate nurses"), and Veeva also sells the CRM of drug makers' sales reps and a quality system (on the
    # live site that day every "Veeva CRM" sales and "Vault QMS" posting had the skill). Trial work names its trials, GCP, its CTMS, EDC or
    # Medidata, or Veeva's trial products. "Clinical study" too (review of the same day: a "Clinical Study Manager" says it, not "studies").
    ("Clinical trials", r"(?<!hundreds of )(?<!thousands of )\bclinical (?:trials?|research|stud(?:y|ies))\b|\bgood clinical practice\b|\bich[- ]gcp\b|\bctms\b|\bedc\b(?= systems?|,| and)|\bmedidata\b"
                        r"|\bveeva (?:vault )?(?:clinical|ctms|etmf|edc|cdms|study|sitevault)\b|\bvault (?:clinical|ctms|etmf|cdms)\b|\bsitevault\b"
                        r"|\b(?:early|late|global)[- ](?:stage )?clinical development\b"
                        r"|\bclinical development (?:pipeline|of (?:new |novel )?(?:drugs|therapies|therapeutics|medicines|compounds|vaccines|candidates))\b"),
    ("Medical devices", r"\bmedical devices?\b|\bmedtech\b|\bdevice (?:design|development|regulations)\b"),
    ("Behavioral health", r"\bbehaviou?ral health (?:clinicians?|settings?|services|care|treatment|providers?|experience|conditions)\b|\bcognitive behaviou?ral therapy\b|\btrauma-informed\b|\bpsychotherapy\b|\baba therapy\b|\bapplied behaviou?r analysis\b|\bsubstance use disorders?\b"),
    ("CPR", r"\bcpr\b|\bfirst aid\b"),
    ("EHR", r"\behrs?\b|\belectronic (?:health|medical|patient) records?\b|\bemrs? (?:systems?|software|platforms?|experience|integrations?)\b|\b(?:athena|epic|cerner|ehr/)emr\b|\bemr/ehr\b"),
    ("Board certification", r"\bboard[- ]certified\b|\bboard certification\b|\bboard[- ]eligible\b|\babim\b|\babfm\b|\bancc\b|\baanp\b"),
    ("FDA regulations", r"\b21 cfr\b|\bfda (?:regulations|regulatory|requirements|guidelines|guidance|submissions|compliance|approvals?|clearance|inspections?|audits)\b|\b510\(k\)|\bpma\b(?= submissions?|,)|\bde novo\b(?= submissions?|,)|\bsamd\b|\bmdr\b(?=,| and| compliance)"),
    ("Pharmacy", r"\bpharmacy (?:licen[cs]e|technician|operations|benefits?)\b|\bpharmd\b|\bptcb\b|\bcpht\b|\bpbm\b|\bformular(?:y|ies)\b"),
    ("Medicare and Medicaid", r"\bmedicare\b(?! support)|\bmedicaid\b|\bcms (?:guidelines|regulations|requirements|rules)\b"),
    ("Revenue cycle management", r"\brevenue cycle\b|\bmedical billing\b|\bclaims? (?:submission|denials?|scrubbing)\b|\bdenials? management\b|\brcm (?:collections|operations|specialist|team|and ehr)\b"),
    ("RN license", r"\b(?:rn|registered nurse|nursing) licen[cs](?:e|ure)\b|\blicen[cs]ed (?:as an? )?(?:rn|registered nurse)\b|\bactive (?:\w+ ){0,3}?(?:rn|registered nurse|nursing) licen[cs]e\b|\bcompact (?:rn |nursing |multi-?state )?licen[cs]e\b|\bnlc\b|\bmulti-?state licen[cs]e\b|\bunencumbered (?:\w+ ){0,3}?licen[cs]e\b"),
    ("BLS", r"\bbls\b(?= certif|,| and| or| /|/|\)| card| required| \()|\bbasic life support\b"), ("HL7 FHIR", r"\bfhir\b|\bhl7\b|\bdicom\b"),
    ("Medical coding", r"\bmedical coding\b|\bicd-?10(?:-cm)?\b|\bcpt(?:-4)? cod(?:es|ing)\b|\bcpt,? (?:and |/)?(?:icd|hcpcs)\b|\b(?:icd-?10(?:-cm)?|hcpcs),? (?:and |/)?cpt\b|\bhcpcs\b|\bcertified professional coder\b|\bms-drgs?\b"),
    ("Prior authorization", r"\bprior auth(?:ori[sz]ations?)?\b|\bpre-?authori[sz]ations?\b|\bbenefits? verification\b|\binsurance verification\b"),
    # retail and hospitality
    ("POS systems", r"\bpos (?:systems?|software|terminals?|hardware)\b|\bpoint[- ]of[- ]sale\b|\bsquare pos\b|\btoast pos\b|\bcash registers?\b"),
    ("Cash handling", r"\bcash handling\b|\bhandl(?:e|ing) cash\b|\bcounting cash\b|\bbalancing (?:the )?(?:cash )?drawers?\b|\bopening and closing tills\b"),
    ("Food safety", r"\bfood safety\b|\bservsafe\b|\bfood handler['’]?s?\b|\bhaccp\b|\bsqf\b|\bbrcgs?\b|\bfood hygiene\b"),
    ("Visual merchandising", r"\bvisual merchandising\b|\bplanograms?\b|\bstore displays?\b|\bmerchandising standards\b"),
    # teaching
    ("Instructional design", r"\binstructional design\b|\baddie\b|\blearning design\b|\bcurriculum (?:design|development)\b|\bblended learning\b|\be-?learning (?:design|development|modules|courses|content)\b"),
    ("LMS", r"\blearning management systems?\b|\blms (?:platforms?|administration|content|tools?)\b|\bmoodle\b|\bdocebo\b|\btalentlms\b|\bcornerstone ondemand\b|\bworkday learning\b"),
    ("Articulate 360", r"\barticulate(?: 360| storyline| rise)\b|\bstoryline 360\b"),
    # broad skills last: when a posting names more than MAX_TAGS, these are the ones left out, and job cards show the first three
    ("CRM", r"\bcrms?\b|\bcustomer relationship management\b"), ("Project management", r"\bproject management\b|\bproject planning\b|\bgantt\b"),
    ("Prospecting", r"\bprospecting\b|\blead generation\b|\boutbound sales\b"), ("Customer service", r"\bcustomer service\b"),
    ("Root cause analysis", r"\broot[- ]cause analysis\b|\brca\b|\b8d\b(?= problem|,| reports?| methodology)|\b5 whys\b|\bishikawa\b|\bfishbone\b|\bcapa\b"),
    ("Risk management", r"\brisk management\b|\brisk models?\b|\bmarket risk\b|\bcredit risk\b|\bvar\b(?= models?|,| and| calculations?)|\bvalue at risk\b"),
    ("Microsoft Office", r"\b(?:microsoft|ms) office\b|\bms office\b|\boffice suite\b|\bmicrosoft (?:word|excel|powerpoint|outlook)\b"),
    ("Statistics", r"\bstatistical (?:analysis|modell?ing|methods|techniques|inference|significance|tests|testing|models|programming)\b|\bstatistics\b"),
    ("Change management", r"\bchange management\b|\borgani[sz]ational change\b|\bprosci\b|\badkar\b"),
    ("Test automation", r"\btest automation\b|\bautomated (?:testing|tests|test suites?)\b|\bautomation testing\b|\btest frameworks?\b"),
    ("Cold calling", r"\bcold[- ]call(?:s|ing)?\b|\bcold outreach\b|\bcold email(?:s|ing)?\b"), ("Data visualization", r"\bdata visuali[sz]ations?\b|\bdata viz\b|\bvisuali[sz]ing data\b"),
    ("Spreadsheets", r"\bspreadsheets?\b"), ("Bilingual", r"\bbilingual\b"), ("Unit testing", r"\bunit test(?:s|ing)?\b"),
    ("Patient care", r"\bpatient care\b|\bdirect care\b|\bbedside\b|\bpatient education\b|\bcare coordination\b|\bcare plans?\b|\bdischarge planning\b"),
]
TITLE_ONLY = {"DeFi", "NFT", "Trading", "AML/KYC", "AI", "iOS", "Android", "Salesforce", "Blockchain", "Web3"}  # too common in company boilerplate
MAX_TAGS = 25       # was 12 with 113 skills; with 700 and more a long posting names more, and the first ones in SKILLS are kept

# Skill matching, fast and exact. Every run checks some 40,000 postings against every skill; one re.search per skill per posting
# took about 0.2 s a posting with 500 skills. Two shortcuts give exactly the same answers some ten times faster:
# - needles: plain strings read from the pattern itself, one of which every match contains ("kafka" for r"\bkafka\b"). When none
#   of them is in the lower-cased posting, the pattern cannot match and is not run;
# - windows: a pattern whose matches are at most w characters long, with lookarounds of at most a, is run only on the
#   characters around each needle found, not on the whole posting.
try:
    from re import _parser as _rp, _constants as _rc
except ImportError:                                 # Python before 3.11
    import sre_parse as _rp, sre_constants as _rc
_KNOWN = {_rc.LITERAL, _rc.NOT_LITERAL, _rc.ANY, _rc.IN, _rc.AT, _rc.SUBPATTERN, _rc.BRANCH, _rc.MAX_REPEAT, _rc.MIN_REPEAT, _rc.ASSERT, _rc.ASSERT_NOT}


def _needles(items):
    """A set of lower-case strings at least one of which is in every match of this parsed pattern; None when it cannot be told."""
    key = lambda s: (min(4, min(map(len, s))), -len(s))         # four letters are rare enough; then the fewer the better
    best, run = None, ""
    pick = lambda a, b: b if a is None or (b is not None and key(b) > key(a)) else a
    for op, av in items:
        if op is _rc.LITERAL:
            run += chr(av).lower(); continue
        alts = av[1] if op is _rc.BRANCH else av[-1][0][1][1] if op is _rc.SUBPATTERN and av[-1] and av[-1][0][0] is _rc.BRANCH else None
        if run and alts:                            # "c(?:pa|ertified)": the start the parser took out of the alternatives goes back in
            lead = []
            for a in alts:
                s = ""
                for op2, av2 in a:
                    if op2 is not _rc.LITERAL: break
                    s += chr(av2).lower()
                lead.append(run + s)
            if min(map(len, lead)) >= 3: best = pick(best, set(lead))
        if len(run) >= 2: best = pick(best, {run})
        run = ""
        if op is _rc.SUBPATTERN: best = pick(best, _needles(av[-1]))
        elif op is _rc.BRANCH:
            got = [_needles(a) for a in av[1]]
            if all(got): best = pick(best, set().union(*got))
        elif op in (_rc.MAX_REPEAT, _rc.MIN_REPEAT) and av[0] >= 1: best = pick(best, _needles(av[2]))
    return pick(best, {run}) if len(run) >= 2 else best


def _reach(items):
    """How far past a position the lookarounds of this pattern can look (None when unbounded or when the pattern has a construct
    this does not know)."""
    out = 0
    for op, av in items:
        if op not in _KNOWN: return None
        subs = [av[1]] if op in (_rc.ASSERT, _rc.ASSERT_NOT) else [av[-1]] if op is _rc.SUBPATTERN else av[1] if op is _rc.BRANCH else [av[2]] if op in (_rc.MAX_REPEAT, _rc.MIN_REPEAT) else []
        for s in subs:
            inner = _reach(s)
            if inner is None: return None
            if op in (_rc.ASSERT, _rc.ASSERT_NOT): inner += s.getwidth()[1]
            out = max(out, inner)
    return out if out <= 500 else None


class _Skill:
    def __init__(self, name, rx):
        self.name, self.title_only = name, name in TITLE_ONLY
        self.own = re.compile(r"(?<![a-z0-9])" + re.escape(name.lower()) + r"(?![a-z0-9])")   # the company's own name, as a whole word
        self.low = not re.search(r"(?<!\\)[A-Z]|\(\?-i", rx)   # no capital letter and no case-sensitive part: run on the lower-cased text
        self.rx = re.compile(rx) if self.low else re.compile(rx, re.I)
        tree = _rp.parse(rx, re.I)
        self.needles, w, a = _needles(tree), tree.getwidth()[1], _reach(tree)
        self.win = (w, a) if self.low and self.needles and w <= 500 and a is not None else None

    def found(self, text, low):
        if self.needles is None: return bool(self.rx.search(low if self.low else text))
        if self.win is None: return any(x in low for x in self.needles) and bool(self.rx.search(low if self.low else text))
        (w, a), n, search = self.win, len(low), self.rx.search
        for x in self.needles:
            i, k = low.find(x), 0
            while i >= 0:
                m = search(low, max(0, i + len(x) - w), min(n, i + w + a + 1))
                if m and m.start() <= i: return True       # a match that holds this needle; one starting later is checked at its own needle
                k += 1
                if k > 40: return bool(search(low))      # a needle this common: one search of the whole text is cheaper
                i = low.find(x, i + 1)
        return False


_SKILL_M = [_Skill(n, rx) for n, rx in SKILLS]


# What a posting says that is not about the work (data teardown, 26 Nov 2026: 10 of 91 open jobs showed a skill they do not ask for):
# e-mail and web addresses (".NET" from "MemorialTalent@mhs.net") and the equal-opportunity paragraph ("WCAG" from "an ADA compliant
# agency") are left out before the skills are read.
NOT_WORK = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+|\bhttps?://\S+|\bwww\.\S+", re.I)
EEO = re.compile(r"\bequal (?:employment )?opportunit|\baffirmative action\b|\breasonable accommodations?\b|\bwithout regard to\b|\bamericans with disabilities\b|"
                 r"\bada compliant\b|\be-?verify\b|\bdrug[- ]free workplace\b", re.I)
EEO_KEYS = ("opportunit", "affirmative", "accommodat", "without regard", "disabilities", "ada compliant", "verify", "drug")
SENTENCE = re.compile(r"(?<=[.!?\n])\s+")
EEO_NEAR = re.compile(r"[^.!?\n]{0,150}(?:" + EEO.pattern + r")[^.!?\n]{0,150}", re.I)


def work_text(blob):
    """The posting without its addresses and the sentences of its equal-opportunity paragraph."""
    blob = NOT_WORK.sub(" ", blob or "")
    low = blob.lower()
    if not any(k in low for k in EEO_KEYS): return blob
    out = []
    for x in SENTENCE.split(blob):                     # a long run without full stops loses only the words around the statement
        if not EEO.search(x): out.append(x)
        elif len(x) > 400: out.append(EEO_NEAR.sub(" ", x))
    return " ".join(out)
# Skills a kind of work does not use, whatever its text says: a nurse's "PHP" is a partial hospitalization program, a medical assistant's
# "Soldering" a word in the clinic's list of duties, a software engineer's "Accounts payable" the product's own advertising.
CLINICAL_TITLE = re.compile(r"\b(?:nurs\w*|rn|lpn|lvn|cna|medical assistant|patient|clinical|clinician|physician|therap\w*|dental|dentist|pharmac\w*|caregiver|"
                            r"phlebotom\w*|surgical|sonograph\w*|radiolog\w*|counsel+or|psychiatr\w*|psycholog\w*|social worker|home health|hospice|behavior technician|"
                            r"direct support|dsp|medication|med tech|respiratory|paramedic|emt|midwife|doula|optometr\w*|veterinar\w*|vet tech)\b", re.I)
TECH_ONLY = {"PHP", "Soldering", "Hardware testing", "Control systems", "Flutter", "Go", "CSS", "HTML", ".NET", "BGP", "Low voltage", "WCAG", "Rust", "Ruby", "Scala",
             "Elixir", "Slack", "Firmware", "Mechatronics", "Robotics", "Reconciliations", "Accounts payable", "Workday", "Data quality",
             # 23 Dec 2026: a nurse "performs variance analysis related to outcome data", keeps a "restful atmosphere" and works beside "NPs/PAs"
             "FP&A", "REST APIs", "Storage systems", "CSAT"}
SOFTWARE_TITLE = re.compile(r"\b(?:software|full[- ]?stack|back[- ]?end|front[- ]?end|web|mobile|ios|android|devops|platform|data|ml|machine learning|site reliability|sre)\b.*"
                            r"\b(?:engineer|developer|programmer|architect)s?\b|\b(?:developer|programmer)\b", re.I)
NOT_SOFTWARE = {"Accounts payable", "Reconciliations", "Soldering", "Low voltage", "Hazmat", "Forklift", "Cash handling"}


# A skill whose name is also an ordinary word (23 Dec 2026: 11 of the 13 jobs on the page of Rails jobs in Taiwan were about payment rails,
# rails of server racks and guide rails; a hospital named Ruby, paint and rust, "clean as you go, and", airflow in a duct, DBT the therapy).
# Such a word counts when the words around it speak of software: a named technology within NEAR_SPAN characters, or, for the skills marked
# soft, a posting that is about software as a whole. `sure` is a phrase that needs nothing else, `no` what stands around the other meaning.
NEAR_SPAN = 80
_STACK = (r"\b(?:python|java|javascript|typescript|golang|kotlin|php|node(?:\.?js)?|react(?:\.?js| native)|next\.?js|angular\.?js|vue\.?js|django|fastapi|postgres\w*|mysql|mongodb|redis|"
          r"graphql|docker|kubernetes|k8s|terraform|jenkins|github|gitlab|git|html5?|nosql|sql|linux|unix|aws|gcp|azure|pyspark|spark|hadoop|kafka|databricks|bigquery|redshift|snowflake|"
          r"selenium|playwright|webpack|npm|microservices|objective-c|swiftui|xcode|spring boot|sidekiq|rspec|sinatra|pandas|numpy|pytorch|svelte|laravel|elasticsearch|haskell|clojure|erlang|"
          r"powershell|bash|ansible|grafana|prometheus|datadog|opentelemetry|splunk|pytest|jest|junit|cassandra|fortran|assembly language|webassembly|solidity|rest(?:ful)? apis?)\b|"
          r"c\+\+|\bc#|\.net\b|\bc/c")
_PEERS = r"(?-i:\b(?:React|Redux|Angular|Vue|Ruby|Rails|Scala|Rust|Go|Swift|Flask|Elixir|Perl|Lua|Cypress|Sentry|Airflow|dbt|Groovy|CSS|JS|iOS|Android)\b)"


_CODE = r"\b(?:programming|coding|scripting|back-?end|front-?end|codebase|web (?:apps?|applications?|frameworks?|development|developers?|technolog\w+)|frameworks?|(?:compiled|typed|scripting|development|systems) languages?|languages (?:such|like)|hands-on)\b"


class _Near:
    def __init__(self, more="", no="", sure="", soft=True, code=False):
        self.near = re.compile("|".join(x for x in (_STACK, _PEERS, _CODE if code else "", more) if x), re.I)
        self.no, self.sure, self.soft = re.compile(no, re.I) if no else None, re.compile(sure, re.I) if sure else None, soft

    def ok(self, name, text, a, b):
        """Is the word at text[a:b] the skill `name`? None: nothing near it says so, and nothing says it is the other meaning."""
        lo = max(0, a - NEAR_SPAN); win = text[lo:b + NEAR_SPAN]; a, b = a - lo, b - lo
        if self.sure and any(x.start() < b and x.end() > a for x in self.sure.finditer(win)): return True
        if self.no and self.no.search(win): return False
        return True if any(not x.group(0).lower().startswith(name) for x in self.near.finditer(win)) else None


NEAR = {
    "Rails": _Near(sure=r"ruby on rails|\bror\b|\brails (?:developer|engineer|programmer|app|apps|applications?|api|monolith|framework|codebase|back-?end|stack|upgrades?|engines?|console|[4-8]\b)",
                   no=r"(?:payments?|financ\w*|bank\w*|crypto|blockchain|settlement|stablecoins?|cards?|money|funding|payouts?|fiat|on-?chain|messaging|identity|checkout|transfer|ach|sepa|swift|"
                      r"hand|side|guard|bed|guide|linear|slide|drawer|server|rack|mount\w*|din|power|voltage|supply|safety|crane|stairs?|steel|wooden|door|roof|train|railroad|track|freight|"
                      r"ports?|industry|compliance|data|third-party|private|loan|distribution|regulat\w*|trust|commerce|domestic) (?:and \w+ )?rails\b|\b(?:own|our|new|global|local|existing|multiple|these|those|right|same|other|core|modern) (?-i:rails)\b|"
                      r"\brails (?:up|down|that|for (?:payments?|money)|and (?:stairs|windows|doors|platforms))\b|\b(?:on|off|across|over) (?:the )?rails\b(?! (?:and|or|/))|guard ?rails"),
    "Airflow": _Near(sure=r"apache airflow", more=r"\b(?:orchestrat\w*|dagster|prefect|luigi|argo|metaflow|etl|elt|dbt|fivetran|data (?:pipelines?|engineer\w*|warehous\w*)|mlflow|kubeflow|dags?)\b", no=r"\b(?:hvac|duct\w*|cooling|coolant|fans?|cfm|ventilat\w*|aerodynam\w*|humidity|thermals?|refrigerant|filters?|filtration|blowers?|air handl\w*|static pressure|chillers?|"
                              r"temperature|heat|pneumatic\w*|combustion|breathing|patient|respiratory|vrf|vav|vents?|lasers?|pressures?|vacuum|cleanrooms?|laminar)\b"),
    "Cypress": _Near(more=r"\b(?:test\w*|automation|e2e|end-to-end|appium|qa)\b",
                     no=r"\bcypress,? (?:ca|tx|california|texas|hills?|mill|creek|trees?|pointe?|gardens?|bay|ave|avenue|street|st|blvd|lakes?|station|fairbanks|college|school|springs|road|rd|semiconductor|grove|"
                        r"village|health\w*|swamp|bend|run|park|north|south|landing|cove|office|location|store|campus|clinic|area|houston)\b|\b(?:in|near|at|of|old|lagoons and) cypress\b"),
    "Flask": _Near(no=r"\b(?:shake|spinner|erlenmeyer|cultures?|volumetric|t-?\d+|hip|cells?|beakers?|pipett\w*|media|bioreactors?|glassware)\b"),
    "ROS": _Near(more=r"\b(?:robot\w*|gazebo|autonom\w*|slam|ubuntu|embedded|perception|lidar|nav2|moveit|qnx|drones?|uavs?|simulat\w*|gstreamer|rviz|middleware|motion planning|isaac|sensors?|cameras?|px4|ardupilot|"
                      r"mavlink|protocol buffers|kinematics?|manipulation|software|agile)\b", sure=r"\bros ?[12]\b|robot operating system",
                 no=r"return on sales|review of systems|\b(?:hpi|physical exam|scribe|charting|oxidative|reactive oxygen)\b", soft=False),
    "Swift": _Near(code=True, more=r"\b(?:ios|macos|apple|xctest|uikit|mobile (?:app|dev|eng)\w*|native app\w*)\b", sure=r"\bswift (?:ui|developer|engineer|programming|concurrency|language|[3-6]\b)",
                   no=r"taylor swift|plan ?swift|swift (?:transportation|payments?|codes?|messag\w+|mt|mx|gpi|network|wires?|csp|response|action|current|river|delivery|growth)\b|"
                      r"\b(?:fedwire|sepa|ach|chaps|iso ?20022|correspondent bank\w*|wire transfers?|nostro|remittance)\b"),
    "Sentry": _Near(more=r"\b(?:monitor\w*|error tracking|alerting|observability|vercel|posthog|pagerduty|new ?relic|honeycomb|logging)\b", no=r"\b(?:roadrunner|anvil|pulsar|wisp|anduril|cyberark|art sentry|counter-?uas|missiles?|insurance|sentry (?:mode|link|safe|duty|tower|equipment)|patrol)\b"),
    "dbt": _Near(more=r"\b(?:fivetran|looker|warehous\w*|data (?:models?|modeling|modelling|transformation|pipelines?|build tool|vault|quality|stack|engineer\w*)|elt|etl|dagster|semantic layer|metabase|tableau|model(?:l)?ing|analytics engineer\w*)\b", sure=r"\bdbt[ -](?:core|cloud|models?|projects?|tests?|macros?)\b",
                 no=r"\b(?:cbt|cbt-\w+|therap\w*|dialectical|emdr|motivational|behaviou?r\w*|trauma\w*|mindfulness|psych\w*|counsel\w*|act|modalit\w*|dbt[- ](?:skills|informed|trained|a|c|group|groups|program)|crisis|self-harm|iop|php program|dearman|dbt labs)\b"),
    "Go": _Near(no=r"\b(?:as you|as we|as they|on the|pay as you|grab and|grab n|'n|n|’n|to|let|ready to|touch and|good to|wings|rx|pokemon|pok[eé]mon|cash|never|come and|stop and) go\b|\bgo[- ](?:getters?|gurt|live|paperless|kart|to|the extra|above|beyond|ahead|back|out|home|further|green|big|places?)\b|\bgo/no\b|no[- ]go\b",
                sure=r"golang|goroutine|\bgo (?:developer|engineer|programmer|programming|microservices?|backend|codebase|stdlib|runtime)\b|\b(?:experience|proficien\w+|fluen\w+|expertise|written|services|pipeline|code|coding|programming) (?:with|in) (?-i:Go)\b", soft=False, code=True),
    "Rust": _Near(code=True, sure=r"\brust (?:developer|engineer|programmer|programming|language|crates?|codebase|toolchain)\b|\b(?:tokio|cargo)\b",
                  no=r"\b(?:remov\w*|paint\w*|grease|corros\w*|dirt|sandblast\w*|inhibitors?|burrs?|debris|coatings?|stains?|dents?|weld\w*|leaks?|wear|cracks?|damage|metals?|lubricat\w*|forklift|melissa)\b|"
                     r"\brust(?:[- ](?:proof\w*|prevent\w*|belt|resistant|free|removal|spots?|bucket)|ed\b)"),
    "React": _Near(code=True, sure=r"\breact(?:\.?js| native| hooks?| components?| developer| engineer| front-?end| apps?| router| query| redux)\b",
                   no=r"\breact (?:quickly|swiftly|appropriately|promptly|calmly|immediately|rapidly|fast|accordingly|effectively|positively|as (?:needed|required)|and (?:move|respond|adapt|adjust|act)|or respond|in (?:a|an|real|emerg\w*)|under|well)\b"),
    "Vue": _Near(code=True, sure=r"\bvue(?:\.js|js| ?[23]\b)", no=r"\bhire ?vue|\b(?:point|points|prise|prises|belle|perte|garde) de vue\b|\b(?:en|à|a|la|une|de|bonne|belle) vue\b|\bvue (?:de|des|du|d['’]|sur|d’ensemble|globale|interview|system|cinemas?|entertainment)"),
    "Ruby": _Near(code=True, sure=r"ruby on rails|\bruby (?:developer|engineer|programmer|programming|gems?|language)\b",
                  no=r"\bruby(?: (?:memorial|tuesday\w*|hospital|hall|princess|falls|ridge|valley|receptionists?|mountains?|street|road|lane|life|arden|red)|['’]s)\b|\b(?:j\. ?w\.?|princess) ruby\b"),
    "Scala": _Near(code=True, sure=r"\bscala (?:developer|engineer|programmer|programming|language|play)\b",
                   no=r"\b(?:breed|brede|breder|heel|larga|vasta|su|una|ampia|grande|piccola|teatro alla|economie di) scala\b(?! (?:and|or|/))|\bscala (?:aan|van|globale|nazionale|reale|internazionale|mobile|industriale|di|de|del|salariale|rider)\b"),
    "Angular": _Near(code=True, sure=r"\bangular(?:\.?js| ?\d+\+?)\b|\bangular (?:developer|engineer|framework|material|front-?end|apps?|components?)\b",
                     no=r"\bangular (?:dimensions?|momentum|velocit\w+|measure\w*|position\w*|contact|accurac\w+|misalign\w*|rates?|displacement|resolution|geometr\w+|holes?|cuts?|motion|toleranc\w+|cheilitis|alignment|grind\w*|"
                        r"features?|surfaces?|error|deformit\w+|shapes?)\b"),
    "Amplitude": _Near(more=r"\b(?:mixpanel|segment|looker|tableau|ga4|google analytics|posthog|heap|pendo|hex|optimizely|braze|metabase|power ?bi|product analytics|analytics (?:tools?|platforms?|stack)|appsflyer|fullstory|hotjar|launchdarkly|statsig|stripe|"
                            r"behaviou?ral analytics|dashboards?|a/b|experiment\w*|funnels?)\b",
                       no=r"\b(?:high|low|large|small|vibration|wave|signal|peak|phase,?|frequency,?|frequency and|the|greater|joint|full) amplitudes?\b|\bamplitude (?:modulat\w*|and (?:phase|frequency|duration))"),
    "Honeycomb": _Near(more=r"\b(?:observability|tracing|lightstep|new ?relic|pagerduty|jaeger|honeycomb\.io|logging|telemetry|sentry|monitoring|clickhouse|quicksight)\b",
                       no=r"\b(?:carbon|fiber\w*|composites?|manufactur\w*|fiberglass|laminat\w*|adhesives?|bond\w*|panels?|cores?|sandwich|aerospace|sheet metal|blinds|shades|tile)\b", soft=False),
    "Jaeger": _Near(more=r"\b(?:tracing|zipkin|tempo|observability|telemetry|monitoring|apm|kiali|elk|loki)\b", no=r"\b(?:eyes?|vision|visual|snellen|acuity|orthorater|jaeger (?:no|number|type|test|chart|[jn]?[1-9])|nas ?-?410)\b|\bj-?[1-9]\b", soft=False),
    "Maven": _Near(more=r"\b(?:gradle|sonatype|maven central|artifactory|nexus|build tools?|ant|sbt|eclipse|intellij|hibernate|spring)\b", no=r"\b(?:mission command|palantir|tak|wintak|maven smart|clinic|warfight\w*|targeting|combatant)\b"),
    "CSS": _Near(sure=r"style ?sheets?,? \(css\)|html\d?\W{1,3}(?:and |& )?css|\bcss3?\W{1,3}(?:and |& )?html|\bcss3\b",
                 more=r"\b(?:sass|scss|tailwind\w*|bootstrap|wordpress|web (?:design\w*|develop\w*|pages?|technolog\w+)|webflow|shopify|front-?end|figma|jquery|xhtml|drupal|joomla|liquid|email templates?|style ?sheets?|responsive|landing pages?)\b",
                 no=r"\bnsa ?/ ?css\b|\(css\)|\bcss,? (?:supervisor|team|associate|manager|representative|ste|staff|role|specialist|department|employees?|division|project|program)\b|(?-i:\bCSs\b)|central security service|sewer"),
    "Elixir": _Near(code=True, sure=r"\belixir (?:developer|engineer|programmer|language)\b", more=r"\b(?:phoenix|erlang|otp|liveview|beam)\b"),
    "Lua": _Near(more=r"\b(?:roblox|scripting|luau|game (?:engine|dev\w*)|love2d|nginx|script\w*|slurm|plugins?)\b"), "Groovy": _Near(more=r"\b(?:gradle|sap cpi|cpi|script\w*|grails|spock|xslt|jira|hyperion|epm)\b"),
    "Storybook": _Near(more=r"\b(?:component\w*|design systems?|figma|front-?end|ui)\b", no=r"\b(?:children|kids|reading|read aloud|stories|fairy|characters?|disney)\b"),
    "Puppet": _Near(more=r"\b(?:chef|salt\w*|configuration management|sccm|automation)\b", no=r"\b(?:puppet (?:shows?|theat\w+|mak\w+)|puppeteer\w*|crafts?|children|kids|storytelling|animatronic\w*|costumes?)\b"),
    "Cassandra": _Near(more=r"\b(?:databases?|dynamodb|scylla\w*|hbase|couchbase|data stores?|datastax)\b"),
    "Unity": _Near(more=r"\b(?:unreal|godot|games?|gaming|gameplay|3d|shaders?|vr|ar|xr|augmented reality|virtual reality|blender|maya|simulat\w*|playable\w*|animations?)\b", sure=r"\bunity ?3d\b|\bunity (?:engine|developer|engineer|programmer|game|sdk|editor)s?\b",
                   no=r"\bunity (?:catalog|health\w*|point|place|bank|church|hospital|council|connection|and (?:diversity|inclusion|respect|integrity))\b|\b(?:community|in|of|with|and|national) unity\b(?! (?:3d|and c#|or|engine))", soft=False),
    "DEX": _Near(more=r"\b(?:crypto\w*|blockchains?|web3|defi|ethereum|solana|bitcoin|tokens?|smart contracts?|on-?chain|uniswap|cosmos|l2s?|zk|evm|rollups?|optimistic|staking|nodes?|validators?|consensus|amms?|swaps?|liquidity|perps?|wallets?)\b", no=r"\b(?:employee experience|nexthink|maintenance manual|aircraft|dexter|disaster)\b", soft=False),
    "Rollups": _Near(more=r"\b(?:crypto\w*|blockchains?|web3|defi|ethereum|solana|bitcoin|tokens?|smart contracts?|on-?chain|uniswap|cosmos|zk|evm|optimistic|staking|nodes?|validators?|consensus|amms?|swaps?|liquidity|perps?|wallets?)\b", no=r"\b(?:switch\w*|vlans?|routing|cisco|layer 3|osi|spreadsheets?|reports?|reporting|dashboards?)\b", soft=False),
    "Staking": _Near(more=r"\b(?:crypto\w*|blockchains?|web3|defi|ethereum|solana|bitcoin|tokens?|smart contracts?|on-?chain|uniswap|cosmos|l2s?|zk|evm|rollups?|optimistic|nodes?|consensus|amms?|swaps?|liquidity|perps?|wallets?)\b", no=r"\b(?:survey\w*|construction|grading|layout|wooden stakes|schema|w3c|html)\b", soft=False),
    "MPC": _Near(more=r"\b(?:crypto\w*|blockchains?|web3|defi|ethereum|solana|bitcoin|tokens?|smart contracts?|on-?chain|uniswap|cosmos|l2s?|zk|evm|rollups?|optimistic|staking|nodes?|validators?|consensus|amms?|swaps?|liquidity|perps?|wallets?|cryptograph\w*|key management|multi-?party|threshold|fhe|signatures?|custody|privacy-preserving)\b", no=r"\b(?:predictive control|robot\w*|controls?|trajector\w*|merchandise|material planning|municipal|pid|lqr|kalman)\b", soft=False),
    "Tokenomics": _Near(more=r"\b(?:crypto\w*|blockchains?|web3|defi|ethereum|solana|bitcoin|tokens?|smart contracts?|on-?chain|uniswap|cosmos|l2s?|zk|evm|rollups?|optimistic|staking|nodes?|validators?|consensus|amms?|swaps?|liquidity|perps?|wallets?)\b", soft=False),
    "TMS": _Near(more=r"\b(?:freight|logistics|wms|erp|transport\w*|dispatch\w*|carriers?|shipping|shipments?|supply chain|loads?|truck\w*|brokerage|3pl|edi|mcleod|mercurygate|fleet)\b", no=r"\b(?:transcranial|psychiat\w*|depress\w*|neurostar|magnetic|ketamine|spravato|talent management)\b", soft=False),
    "FRM": _Near(more=r"\b(?:cfa|prm|cpa|caia|cfp|cqf|fsa|acca|cera|garp|certif\w*|designations?|qualifications?|charter\w*|credentials?|professional)\b", sure=r"financial risk manager",
                 no=r"\breimbursement\b|\bmanagement \(frm\)|\bfraud\b|\bcovermymeds\b", soft=False),
    "Agile": _Near(sure=r"\bscrum\b|\bagile[ -/]+(?:method\w*|develop\w*|scrum|frameworks?|practices?|ceremon\w*|process\w*|deliver\w*|coach\w*|release|sprints?|software|projects?|product|principles?|transformation|program|approach\w*|squads?|"
                        r"tools?|planning|metrics|cadence|workflows?|backlog|life ?cycle|manifesto|models?|project|engineering|kanban|waterfall|devops|safe|lean|jira|pods?|rituals?|sdlc|collaboration|iterations?|execution|leadership|cert\w*|experience|ways? of working|teams\b|or (?:hybrid|product|lean|scrum|waterfall|kanban))\b|"
                        r"\b(?:kanban|waterfall|devops|safe|lean|jira|scaled|hybrid|using|follow\w*|experience (?:with|in)|knowledge of|familiarity with|proficien\w+ in|trained in|understanding of|principles of|working in(?: an?)?)[ ,/&]+(?:and |or )?agile\b(?! (?:and|enough|mindset))",
                   more=r"\b(?:scrum|kanban|sprints?|waterfall|methodolog\w*|backlogs?|jira|sdlc|ci/cd|user stories|product owners?|stand-?ups?|retrospectives?|software|devops|pmp|itil|prince ?2)\b",
                   no=r"\b(?:we are|we're|we’re|stay|stays|staying|remain|remains|being|be|is|are|yet|still|more|truly|enough|highly|its|nimble,|fast,|lean,|(?-i:and|but)) (?-i:agile)\b(?! (?:method|develop|scrum|team|sprint|software|project|product))|"
                      r"\bagile (?:enough|thinking|mindset|to|in|at|and (?:adapt\w*|comfortable|flexible|responsive|nimble|collaborative|fast|able|innovative|resilient)|learners?|workforce|workplace|organi[sz]ation|compan\w+|culture|combat|weapons|plm)\b|learning agile\b"),
    "Hibernate": _Near(more=r"\b(?:spring|jpa|orm|j2ee|jdbc|struts)\b"),
    # 23 Dec 2026, from 2,793 postings of the week: Banner Elk and Elk Grove are towns, "free meals in EDR" is the staff dining room, and
    # "must own hand tools" asks a plumber or a groundskeeper for tools, not for assembly work
    "ELK stack": _Near(more=r"\b(?:splunk|grafana|prometheus|datadog|kibana|logstash|fluentd|fluent ?bit|elastic\w*|opensearch|open search|logging|logs?|monitoring|observability|siem)\b", soft=False,
                       sure=r"\belk stack\b|\bkibana\b|\blogstash\b|\bfluentd\b|\bfluent ?bit\b", no=r"\belk (?:grove|river|city|creek|mountain|ridge|rapids|point|horn|run|hunting|valley|mound|park)\b|\bbanner elk\b|\b(?:deer|whitetail|antelope|moose|hunt\w*)\b"),
    "EDR": _Near(more=r"\b(?:siem|soar|soc|security|cyber\w*|threat\w*|xdr|mdr|ngav|antivirus|crowdstrike|sentinel ?one|defender|endpoints?|firewalls?|ids|ips|dlp|malware|incident\w*|detections?|forensic\w*|vulnerabilit\w*|bypass\w*|evasion|evad\w*|red[- ]team\w*|penetration|pentest\w*|offensive)\b", soft=False,
                 sure=r"\bendpoint (?:detection|security|protection)\b|\b(?:microsoft )?defender\b|\bsentinel ?one\b|\bxdr\b", no=r"\b(?:meals?|dining|parking|appraisals?|flood|dinner|lunch)\b"),
    "Mechanical assembly": _Near(more=r"\b(?:assembl\w*|sub-?assembl\w*|torque|fasten\w*|blueprints?|schematics?|rivet\w*)\b", soft=False,
                                 sure=r"\bmechanical assembly\b|\bassembly (?:line|instructions|drawings|procedures)\b|\btorque (?:tools|wrench\w*|specs?)\b"),
}
# "SAP" stands for two more things: a Special Access Program next to a clearance, and the substance abuse professional of a truck driver
SAP_NO = re.compile(r"special access|\bsci\b|\bsar\b|\bsaps\b|\bsap (?:drivers?|program (?:security|manager)|security|clearance|accounts?|facilit\w+|environments?|indoctrinat\w*|nomination)\b|substance abuse|return[- ]to[- ]duty|\bsap[- ](?:rtd|ok|violations?|friendly|welcome|accepted|allowed)\b|\brtd\b|"
                    r"\b(?:no|active) sap\b|\bcdl\b|\bdot (?:medical|physical)\b|\bpoly(?:graph)?\b|\bprogram\b[^.]{0,20}\(sap\)", re.I)
_SOFT = re.compile(_STACK, re.I)


def about_software(title, text):
    """A posting about software: its title says so, or it names three technologies."""
    if SOFTWARE_TITLE.search(title or ""): return True
    got = set()
    for m in _SOFT.finditer(text):
        got.add(m.group(0).lower())
        if len(got) >= 3: return True
    return False


def really(skill, title, text, low):
    """Does the posting mean the skill by this word (NEAR)? One match that does is enough; without a sign either way a posting about software counts."""
    near, src, hay, name = NEAR[skill.name], low if skill.low else text, text if len(text) == len(low) else low, skill.name.lower()
    open_ = False
    for m in skill.rx.finditer(src):
        got = near.ok(name, hay, m.start(), m.end())
        if got: return True
        open_ = open_ or (got is None and (skill.name == "dbt" or m.group(0) != hay[m.start():m.end()] or m.group(0) != m.group(0).lower()))      # written with a capital
    return open_ and near.soft and about_software(title, hay)


def names_skill(s, title, tl, blob, bl):
    """Does the posting ask for the skill s: its rule matches, and the word means the skill there (NEAR, SAP_NO)?"""
    if not s.found(*((title, tl) if s.title_only else (blob, bl))): return False
    if s.name in NEAR: return really(s, title, blob, bl)
    return s.name != "SAP" or any(not SAP_NO.search(blob[max(0, m.start() - 90):m.end() + 90]) for m in s.rx.finditer(blob))


def tags_of(title, blob, company):
    """The skills a posting names, in the order of SKILLS, at most MAX_TAGS. A company's own name in its postings is not a skill
    ("Gong" at Gong), and it is a whole word: the letter C inside "Coinbase" no longer hides the skill C, nor "go" in "Google" Go."""
    blob = work_text(blob)
    drop = TECH_ONLY if CLINICAL_TITLE.search(title or "") else NOT_SOFTWARE if SOFTWARE_TITLE.search(title or "") else ()
    co, out, tl, bl = company.lower(), [], title.lower(), blob.lower()
    for s in _SKILL_M:
        if s.name in drop: continue
        if names_skill(s, title, tl, blob, bl) and not s.own.search(co):
            out.append(s.name)
            if len(out) == MAX_TAGS: break
    return out


# the data teardown's false skills (26 Nov 2026), each from the text that gave it: none of them may come back
for _t, _b, _no in (("Policy Analyst Supervisor", "Policy Analyst, MPLS FRB. Supervises analysts.", "BGP"),
                    ("Dentist - Kenai Alaska", "We are an equal opportunity employer and an ADA compliant agency.", "WCAG"),
                    ("Medication Technician (Med Tech)", "Respond to fire alarms, evacuations and emergencies.", "Low voltage"),
                    ("SOS Operations Manager", "Track rework, scrap and on-time delivery.", "Soldering"),
                    ("Senior Software Engineer - Robotic Controls", "Model friction, cogging, stiffness, slack and backlash in actuators.", "Slack"),
                    ("Loads & Dynamics Engineering Intern", "Analyse aeroelastic effects such as flutter and buffet.", "Flutter"),
                    ("Physical Therapy Assistant (PT) - Days", "Send your resume to MemorialTalent@mhs.net today.", ".NET"),
                    ("Physical Therapy Assistant (PT) - Days", "Dispose of bio hazardous waste.", "Hazmat"),
                    ("Insurance Follow Up Representative", "Department: CSS-Patient Accounting", "CSS"),
                    ("Software Engineer, Full-Stack", "Experience with Git or other version control systems.", "Control systems"),
                    ("Software Engineer, Full-Stack", "Our AI agents automate invoice processing for finance teams.", "Accounts payable"),
                    ("Registered Nurse", "Our PHP and IOP programs serve adolescents.", "PHP"),
                    ("Registered Nurse - ICU", "Complete medication reconciliation at admission.", "Reconciliations"),
                    ("Nurse Extern", "Apply on Workday. Create your Workday candidate profile.", "Workday"),
                    # 23 Dec 2026: "knowledge of greenhouse gas accounting" made a climate consultant a Greenhouse (hiring system) user
                    ("Sustainability Analyst", "Knowledge of greenhouse gas accounting and the GHG Protocol.", "Greenhouse"),
                    ("Grower", "Experience in greenhouse operations and crop production.", "Greenhouse"),
                    # 23 Dec 2026: "Clinical trials" from a clinic's operations manager, a nurse's development program and Veeva's CRM
                    ("Clinical Site Supervisor", "Responsible for analyzing staffing patterns and partnering with Clinical Operations Manager to evaluate and select talent.",
                     "Clinical trials"),
                    ("Clinical Operations Manager", "Run the daily clinical operations of our three primary care clinics.", "Clinical trials"),
                    ("Registered Nurse - New Graduate", "Join our Clinical Development Program for new graduate nurses.", "Clinical trials"),
                    ("Pharmaceutical Sales Representative", "Log every call in Veeva CRM.", "Clinical trials"),
                    ("Sr Associate IS Analyst - Veeva Vault Quality", "Configure Veeva Vault QMS for our quality teams.", "Clinical trials"),
                    # 23 Dec 2026: read in 2,793 postings of the week
                    ("Registered Nurse - L&D", "Provides a calm, quiet, restful atmosphere. Performs variance analysis related to outcome data.", "REST APIs"),
                    ("Housekeeper", "Give every guest a restful stay.", "REST APIs"), ("Registered Nurse - L&D", "Performs variance analysis related to outcome data.", "FP&A"),
                    ("Sales Associate", "Be an active part of the Net Promoter System, a way of working that brings more employee feedback.", "CSAT"),
                    ("Nurse Practitioner", "Work with surgeons and nurse practitioners/physician assistants (NPs/PAs).", "CSAT"), ("Recruiter", "We have a client NPS of 80.", "CSAT"),
                    ("Truck Driver", "Orientation is in Elk Grove Village, IL.", "ELK stack"), ("Construction Inspector", "Company cabins in Red River and Banner Elk, North Carolina.", "ELK stack"),
                    ("Line Cook", "Free Meals in EDR and onsite parking.", "EDR"), ("Loan Clerk", "Review appraisals, flood determinations and EDR checks.", "EDR"),
                    ("Housekeeper", "Speech Recognition - The ability to identify and understand the speech of another person.", "Speech AI"),
                    ("Line Cook", "Assist in conducting month-end inventories of the kitchen.", "Month-end close"), ("Service Advisor", "$200-$300 bonus at month end.", "Month-end close"),
                    ("Line Cook", "Overtime is paid in accordance with applicable federal and Colorado wage and hour laws.", "Employment law"),
                    ("Truck Driver", "Must have a working knowledge of vehicle safety and control systems.", "Control systems"),
                    ("Director of Security", "Maintain door locks and access control systems.", "Control systems"), ("Generator Technician", "Service battery energy storage systems (BESS).", "Storage systems"),
                    ("Cashier", "Work the check stand or the customer service desk.", "Help desk"), ("Planer Operator", "Helps maintain a clean mill and assists with maintenance.", "CNC machining"),
                    ("Warehouse Associate", "Exposed to a machining environment with moving parts.", "CNC machining"), ("Heavy Truck Driver", "Grasp controls, hand tools and documents.", "Mechanical assembly"),
                    ("Commercial Electrician", "Install panels using hand tools and power tools.", "Mechanical assembly"), ("Truck Driver", "Benefits: wellness program and Medicare support.", "Medicare and Medicaid"),
                    ("Patient Transporter", "Our system is engaged in hundreds of clinical trials and research studies.", "Clinical trials"),
                    ("CDL A Truck Driver", "SAP RTD Status: on Step 5 and have only 1 SAP violation.", "SAP"),
                    # 23 Dec 2026: names of skills that are also ordinary words (NEAR), each from the posting that gave it
                    ("Technical Product Manager", "Licensing, compliance, and third-party rails are core product constraints.", "Rails"),
                    ("Senior Software Engineer", "Python and Go services that move money over our own rails.", "Rails"),
                    ("Emergency Department Technician", "Orient patients to call light and side rails.", "Rails"),
                    ("Mechanical Engineer", "Linear motion systems, rails, guides, and slides.", "Rails"),
                    ("GPU Server Hardware Engineer", "Understanding of server thermal management, airflow and cooling constraints. Python, SQL, Linux.", "Airflow"),
                    ("Speech Language Pathologist", "Benefits: Rx 'n Go, and Teladoc.", "Go"), ("Pizza Maker", "Food prep, clean as you go, and expo.", "Go"),
                    ("Senior Software Engineer", "Lead go/no-go reviews before each release.", "Go"), ("Data Engineer", "Mail's inbox management, and Go, the proactive assistant.", "Go"),
                    ("Warehouse Associate", "Apply paint/rust preventative.", "Rust"), ("Machine Operator", "Must be able to React quickly in an emergency.", "React"),
                    ("Physician, Neurosurgery", "J.W. Ruby Memorial Hospital welcomes you.", "Ruby"), ("Physician Recruiter", "Hiring for J.W. Ruby Memorial Hospital.", "Ruby"),
                    ("Senior Medical Coding Auditor", "We use an interviewing technology called Hire Vue.", "Vue"), ("Conseiller", "Partager votre point de vue.", "Vue"),
                    ("Claims Adjuster", "AIG biedt een breed scala aan verzekeringen.", "Scala"), ("CNC Machinist", "Check Angular dimensions on parts.", "Angular"),
                    ("Registered Behavior Technician", "Our clinics are in Cypress, Katy and Richmond, Texas.", "Cypress"), ("Mailroom Associate - Cypress, CA", "Sort the mail.", "Cypress"),
                    ("Manufacturing Associate", "Media preparation, shake flask operations and seed expansion.", "Flask"), ("Branch Manager", "Meet return on sales (ROS) goals.", "ROS"),
                    ("Driver - ROS", "Great company. Great people.", "ROS"), ("Director of Event Sales", "The museum has the Taylor Swift Education Center.", "Swift"),
                    ("IT Data Specialist", "Payment messaging formats such as Swift and systems such as ACH.", "Swift"), ("Technical Program Manager", "Roadrunner, Sentry, Anvil and Wisp.", "Sentry"),
                    ("PAM Engineer", "CyberArk Defender or Sentry certification.", "Sentry"), ("Outpatient Therapist", "Modalities: CBT, DBT, motivational interviewing.", "dbt"),
                    ("CNC Machine Operator", "The world leader in honeycomb manufacturing for aerospace.", "Honeycomb"), ("Nuclear Inspector", "Pass a Jaeger color vision eye examination.", "Jaeger"),
                    ("Software Engineer", "Use profiling and distributed tracing.", "Jaeger"), ("Kubernetes Engineer", "Run our service mesh.", "Istio"), ("Loan Originator", "In the interest of Envoy, with integrity.", "Istio"),
                    ("Customer Service Supervisor", "As a Customer Service Supervisor (CSS), you lead the team.", "CSS"), ("Systems Engineer", "Follow NSA/CSS policy.", "CSS"),
                    ("Aeronautical Engineer", "Obtain and maintain Special Access Program (SAP) clearance.", "SAP"), ("CDL-A Driver", "Valid DOT Medical Card. No SAP drivers.", "SAP"),
                    ("Welder", "Our behaviors: curious, empowered, inclusive and agile.", "Agile"), ("Mortgage Sales Manager", "We are inclusive. We are agile. We are ethical.", "Agile"),
                    ("Field Reimbursement Manager", "The Field Reimbursement Manager (FRM) manages a territory.", "FRM"), ("Fund Accountant", "CFA, CAIA or CPA preferred.", "FRM"),
                    ("Internal Auditor", "Certified Fraud Examiner (CFE) preferred.", "CAMS"), ("Tax Senior", "Chartered accountant with Big Four experience.", "ACCA"),
                    ("Head of Engineer Relations", "Build a community engineers actually turn up to.", "Unity"), ("Data Engineer", "Databricks with Unity Catalog and SQL.", "Unity"), ("Pastor", "We value Unity and service.", "Unity"),
                    # a rival's product, or a word that is something else as often: the skill's page is for the people who know that one product
                    ("Project Planner", "Schedules in Primavera P6.", "MS Project"), ("Financial Analyst", "Earned Value Management (EVM), EACs and forecasts.", "Ethereum"),
                    ("Security Officer", "CASP+, CISSP or Security+ certification.", "MiCA"), ("SOC Analyst", "Read captures in Wireshark and Nmap.", "Metasploit"),
                    ("Senior Analyst", "Fluent, highly articulate English.", "CFD"), ("Nursing Technician", "Replaces electrode pads, wires and batteries.", "PCB design"),
                    ("AI Engineer", "Fine-tuning with PEFT, LoRA, QLoRA.", "RF engineering"), ("Psychology Resident", "PhD/PsyD/EdD in Clinical Psychology.", "KYC"),
                    ("Direct Tax Lead", "Leads the tax GCC, or shared services center.", "Compilers"), ("Logistic Executive", "Warehouse operations across DCs and CFAs.", "SCADA"),
                    ("Installer", "Wiring from basic (power, ignition, ground) to complex.", "SCADA"), ("Medical Scribe", "Partners who trust in optimism, courage and care.", "Arbitrum"),
                    ("HPC Administrator", "Managing Ethernet, Fibre Channel and Infiniband networks.", "Hardware interfaces"), ("Clinic Technician", "Hiring a TMS technician for transcranial treatment.", "TMS"),
                    ("Layout Carpenter", "Grading, staking and layout of the site.", "Staking"), ("Controls Engineer", "Model predictive control (MPC) and LQR.", "MPC"),
                    ("Business Analyst", "Write user stories with acceptance criteria.", "PRDs"), ("AML Lead", "Review and concur with the case disposition.", "Concur"), ("Joint Target Analyst", "Targeting tools: NPW, MARS, MAVEN, and JTT.", "Maven")):
    assert _no not in tags_of(_t, _t + "\n" + _b, "Acme"), (_t, _no, tags_of(_t, _t + "\n" + _b, "Acme"))
for _t, _b, _yes in (("Network Engineer", "Configure BGP and OSPF on MPLS networks.", "BGP"), ("Frontend Engineer", "Build accessible UIs to WCAG 2.1 AA.", "WCAG"),
                     ("Mobile Engineer", "Ship our Flutter app on iOS and Android with Dart.", "Flutter"), ("Backend Engineer", "Services in C# on ASP.NET Core.", ".NET"),
                     ("Operations Coordinator", "Tools: Jira, Confluence and Slack.", "Slack"), ("HRIS Analyst", "Hands-on Workday HCM configuration.", "Workday"),
                     ("Controls Engineer", "Design control systems and PID loops.", "Control systems"), ("Electronics Technician", "Through-hole and SMT soldering.", "Soldering"),
                     ("Web Developer", "HTML, CSS and JavaScript.", "CSS"), ("Accounts Payable Specialist", "Process invoices; accounts payable experience.", "Accounts payable"),
                     ("Recruiting Coordinator", "Experience with Greenhouse or Lever.", "Greenhouse"),
                     ("Clinical Operations Manager", "Manage clinical trial operations under ICH-GCP.", "Clinical trials"),
                     ("Backend Engineer", "Design RESTful APIs and microservices.", "REST APIs"), ("Java Developer", "Java, Spring Boot and RESTful services.", "REST APIs"),
                     ("Support Lead", "Own CSAT and NPS targets.", "CSAT"), ("Support Lead", "Raise our Net Promoter Score every quarter.", "CSAT"),
                     ("Site Reliability Engineer", "Observability with Prometheus, Grafana, ELK.", "ELK stack"), ("Security Analyst", "Experience with SIEM, SOAR or EDR platforms.", "EDR"),
                     ("Assembler", "Use hand tools and power tools to assemble gearboxes.", "Mechanical assembly"), ("Machinist", "Run manual mills and lathes.", "CNC machining"),
                     ("Bookkeeper", "Assist with month-end and year-end close.", "Month-end close"), ("Payroll Manager", "Knowledge of federal and state wage and hour laws.", "Employment law"),
                     ("Penetration Tester", "Infrastructure testing with EDR bypasses.", "EDR"), ("Senior Payroll Manager", "Ensure compliance with the FLSA, wage and hour laws.", "Employment law"),
                     ("Storage Engineer", "Design distributed storage systems on NVMe.", "Storage systems"), ("Voice AI Engineer", "Handle latency and speech recognition errors.", "Speech AI"),
                     ("SCADA Engineer", "Tune PID loops and multi-variable control systems.", "Control systems"), ("Billing Specialist", "Bill Medicare and Medicaid claims.", "Medicare and Medicaid"),
                     ("IT Analyst", "Work the service desk queue.", "Help desk"), ("Business Analyst", "Configure SAP for the finance team.", "SAP"),
                     ("Clinical Research Associate", "Monitor sites in Medidata Rave and Veeva Vault eTMF.", "Clinical trials"),
                     ("Clinical Trial Manager", "Oversee CROs and vendors.", "Clinical trials"),
                     ("Director, Clinical Science", "Lead early-stage clinical development of our oncology portfolio.", "Clinical trials"),
                     ("Backend Engineer", "Our Rails and PostgreSQL platform.", "Rails"), ("Lead Engineer, Podcasts", "Comfortable in a large Rails codebase.", "Rails"),
                     ("Product Manager, Payments", "Card rails and settlement. Our web app is built on Ruby on Rails.", "Rails"), ("Staff Engineer", "Rails, React, Next.js and GraphQL.", "Rails"),
                     ("Data Scientist", "Model orchestration tools (e.g., Metaflow, Airflow).", "Airflow"), ("Data Engineer", "ETL with Apache Airflow.", "Airflow"),
                     ("Engineering Manager", "Systems development languages (Rust, Go, etc.).", "Go"), ("SRE", "Automation using Python, Go, or similar.", "Go"), ("Junior Backend Engineer", "Experience with Go or another language.", "Go"),
                     ("Systems Engineer", "Rust and C++ on Linux.", "Rust"), ("Graphics Journalist", "Visualisations using React or similar web frameworks.", "React"),
                     ("ASIC Engineer", "Proficiency in Python, Perl, or Ruby is preferred.", "Ruby"), ("Machine Learning Engineer", "Experience coding in Scala, Java, and/or C++.", "Scala"),
                     ("Frontend Engineer", "React, Angular, Vue or Svelte.", "Vue"), ("QA Engineer", "Test automation with Selenium or Cypress.", "Cypress"), ("Backend Developer", "FastAPI, Flask or Django.", "Flask"),
                     ("Embedded Engineer", "Experience with ROS, sensor fusion, or camera calibration.", "ROS"), ("Mobile Engineer", "Kotlin and/or Swift.", "Swift"),
                     ("Product Engineer", "Monitor system health with tools such as Sentry.", "Sentry"), ("Analytics Engineer", "Build dbt models and dashboards.", "dbt"),
                     ("SRE", "Tracing with Jaeger and OpenTelemetry.", "Jaeger"), ("Platform Engineer", "Kubernetes and Istio.", "Istio"), ("Software Engineer", "Use profiling and distributed tracing.", "Observability"),
                     ("UI Developer", "Cascading Style Sheets (CSS), React and TypeScript.", "CSS"), ("Email Marketing Specialist", "Working knowledge of HTML and CSS.", "CSS"),
                     ("Supply Chain Planner", "Experience with SAP or Oracle.", "SAP"), ("Project Manager", "Experience with Agile and Waterfall.", "Agile"), ("Software Engineer", "Git, CI/CD, and Agile.", "Agile"),
                     ("Risk Analyst", "CFA, FRM or similar certification.", "FRM"), ("Game Developer", "Ship games in Unity and C#.", "Unity"), ("Unity Developer", "Build games with the Unity engine.", "Unity"),
                     ("Project Planner", "Schedules in Microsoft Project.", "MS Project"), ("Protocol Engineer", "Smart contracts for EVM chains.", "Ethereum"), ("Product Manager", "Familiarity with EVM and Solana transactions.", "Ethereum"),
                     ("Compliance Lead", "Licensing under MiCA in the EU.", "MiCA"), ("Pentester", "Metasploit, Burp Suite and Nmap.", "Metasploit"), ("CFD Analyst", "ANSYS Fluent and STAR-CCM+.", "CFD"),
                     ("Hardware Engineer", "Schematics in Altium, OrCAD or PADS.", "PCB design"), ("Toolchain Engineer", "LLVM, GCC and GDB.", "Compilers"), ("Analog Designer", "Proficient with Cadence Suite (Virtuoso ADE Spectre).", "Cadence"),
                     ("Embedded Engineer", "Drivers for I2C, SPI and UART.", "Hardware interfaces"), ("Embedded Engineer", "Bring up USB, SPI and Ethernet.", "Hardware interfaces"), ("Controls Engineer", "HMI and DCS programming.", "SCADA"),
                     ("Validator Engineer", "Run staking and validator nodes for proof-of-stake chains.", "Staking"), ("Cryptographer", "MPC and threshold signatures for wallets.", "MPC"), ("Logistics Analyst", "Freight loads in our TMS, McLeod or MercuryGate.", "TMS"),
                     ("Product Manager", "Write PRDs with engineering.", "PRDs"), ("AP Specialist", "Expense reports in SAP Concur.", "Concur"),
                     ("Java Developer", "Build with Maven or Gradle.", "Maven")):
    assert _yes in tags_of(_t, _t + "\n" + _b, "Acme"), (_t, _yes, tags_of(_t, _t + "\n" + _b, "Acme"))
PERKS = [   # (name, page slug, pattern) detected in the posting text
    ("Visa sponsorship", "visa-sponsorship", r"visa sponsorship|sponsor (a |your )?(work )?visas?|sponsorship (is )?available|we (can|will|do) sponsor"),
    ("Relocation support", "relocation", r"relocation (assistance|support|package|bonus|allowance)|(help|support) (you )?(to |with )?relocat"),
    ("Equity", "equity", r"stock options|\brsus?\b|equity (grant|package|compensation|awards?|stake|ownership)|(company|meaningful|generous|competitive|plus|salary (and|&)|bonus (and|&|,)) equity"),
    ("4-day week", "4-day-week", r"4[- ]day (work ?)?week|four[- ]day (work ?)?week"),
    ("Unlimited PTO", "unlimited-pto", r"unlimited (pto|paid time off|vacation|holiday|time off)"),
    ("Parental leave", "parental-leave", r"parental leave|maternity leave|paternity leave"),
    ("Learning budget", "learning-budget", r"learning (budget|stipend|allowance)|education (budget|stipend|allowance)|professional development (budget|stipend|allowance)"),
    ("No degree required", "no-degree", r"no (college |university |formal )?degree (is )?(required|needed|necessary)|degree (is )?not (required|needed|necessary)|(with or )?without a (college |university )?degree|or equivalent (practical |work |professional |relevant |industry )?experience|equivalent (practical|work|professional|industry) experience"),
    ("Home office stipend", "home-office-stipend", r"home office (stipend|budget|allowance|setup)|work[- ]from[- ]home (stipend|budget|allowance)|remote (work )?(stipend|allowance)"),
]
NO_VISA = re.compile(r"(not|unable|cannot|can['’]t|can not|no|won['’]t|will not|don['’]t|do not) (\w+ ){0,5}(sponsor|sponsorship)|without (\w+ ){0,3}sponsorship|sponsorship is(n['’]t| not)", re.I)
NO_RELO = re.compile(r"relocation (assistance|support|package|benefits?|bonus|allowance) (is|are|will) not|no relocation|(not|unable to|cannot|can['’]t|don['’]t|do not|won['’]t) (\w+ ){0,4}relocation|without relocation", re.I)


def perks(text):
    out = [name for name, _, rx in PERKS if re.search(rx, text, re.I)]
    if "Visa sponsorship" in out and NO_VISA.search(text): out.remove("Visa sponsorship")
    if "Relocation support" in out and NO_RELO.search(text): out.remove("Relocation support")
    return out


def etype(title, hint=""):
    """Employment type when the feed or the title says so; empty when unknown."""
    h, t = (hint or "").lower().replace(" ", "").replace("-", "").replace("_", ""), title.lower()
    if h in ("intern", "internship") or re.search(r"\bintern(ship)?s?\b|\bco-?op\b", t): return "Internship"
    # "contract" as a kind of job, not as a subject: "Smart Contract Engineer" and "Contracts Manager" are not contract work
    if h in ("contract", "contractor", "temporary", "temp", "fixedterm") or re.search(
            r"\(contract\)|[-–,:] ?contract\b|\bcontract[- ](to[- ]hire|role|position|basis)|\bcontractor\b|\d+[- ]?(month|week)s?[- ]contract|\btemporary\b|\bfreelance\b|fixed[- ]term", t):
        return "Contract"
    if "parttime" in h or re.search(r"part[- ]time", t): return "Part-time"
    if "fulltime" in h or "permanent" in h: return "Full-time"
    return ""


ROLE_MARKERS = re.compile(
    r"(what you.ll (do|be doing)|responsibilities|about the (role|job|position|opportunity)|the role|role overview|"
    r"job description|your mission|in this role|what you will do|position overview|the opportunity|key duties|job summary)\s*:?",
    re.I)


def strip_html(s):
    s = html.unescape(s or "")
    s = re.sub(r"<(br|/p|/li|/h\d|/div)[^>]*>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return re.sub(r"[ \t\xa0]+", " ", re.sub(r"\n\s*\n+", "\n", s)).strip()


class _Clean(HTMLParser):
    """Turns a posting's HTML into a small safe subset: paragraphs, lists, headings, bold and italic. No attributes, no links, no scripts."""
    BLOCK = {"p", "div", "section", "article", "header", "footer", "table", "tr", "blockquote", "pre"}
    HEAD = {"h1", "h2", "h3", "h4", "h5", "h6"}
    SKIP = {"script", "style", "iframe", "svg", "noscript", "form", "button", "select", "textarea", "head", "title", "video", "audio", "object"}
    INLINE = {"strong": "strong", "b": "strong", "em": "em", "i": "em"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.buf, self.lists, self.inline, self.skip, self.kind, self.in_li, self.auto = [], [], [], [], 0, "p", False, False

    def end_auto(self):            # a list we opened ourselves for a stray <li> ends at the next block
        if self.auto and self.lists and not self.in_li:
            self.emit(); self.out.append(f"</{self.lists.pop()}>"); self.auto = False

    def emit(self):
        raw = "".join(self.buf) + "".join(f"</{t}>" for t in reversed(self.inline))
        text = re.sub(r"\s+", " ", raw).strip()
        plain = re.sub(r"<[^>]+>", "", text).strip()
        if plain:
            if self.lists: self.out.append(f"<li>{text}</li>")              # anything inside a list is an item
            elif self.kind == "h": self.out.append(f"<h3>{plain}</h3>")
            else: self.out.append(f"<p>{text}</p>")
        self.buf = [f"<{t}>" for t in self.inline]

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP: self.skip += 1; return
        if self.skip: return
        if tag in ("ul", "ol"):
            self.emit(); self.out.append(f"<{tag}>"); self.lists.append(tag); self.in_li = False
        elif tag == "li":
            self.emit()
            if not self.lists: self.out.append("<ul>"); self.lists.append("ul"); self.auto = True
            self.in_li = True
        elif tag in ("td", "th"):
            self.buf.append(" ")
        elif tag in self.HEAD:
            self.end_auto(); self.emit(); self.kind = "h"
        elif tag in self.BLOCK or tag == "br":
            if self.in_li: self.buf.append(" ")
            else: self.end_auto(); self.emit(); self.kind = "p"
        elif tag in self.INLINE:
            t = self.INLINE[tag]
            if t not in self.inline: self.inline.append(t); self.buf.append(f"<{t}>")

    def handle_endtag(self, tag):
        if tag in self.SKIP: self.skip = max(0, self.skip - 1); return
        if self.skip: return
        if tag in ("ul", "ol"):
            self.emit()
            if self.lists: self.out.append(f"</{self.lists.pop()}>")
            self.in_li = False
        elif tag == "li":
            self.emit(); self.in_li = False
        elif tag in self.HEAD:
            self.emit(); self.kind = "p"
        elif tag in self.BLOCK:
            if self.in_li: self.buf.append(" ")
            else: self.emit(); self.kind = "p"
        elif tag in self.INLINE and self.inline and self.inline[-1] == self.INLINE[tag]:
            self.inline.pop(); self.buf.append(f"</{self.INLINE[tag]}>")

    def handle_data(self, data):
        if not self.skip: self.buf.append(html.escape(data, quote=False))

    def result(self, limit):
        self.emit()
        while self.lists: self.out.append(f"</{self.lists.pop()}>")
        kept, size, stack = [], 0, []
        for part in self.out:                                   # cut at a block boundary and close whatever list was open
            if size + len(part) > limit and part not in ("</ul>", "</ol>"): break
            kept.append(part); size += len(part)
            if part in ("<ul>", "<ol>"): stack.append(part[1:3])
            elif part in ("</ul>", "</ol>") and stack: stack.pop()
        kept += [f"</{t}>" for t in reversed(stack)]
        return re.sub(r"<(ul|ol)></\1>", "", "".join(kept))


def clean_html(raw, limit=12000):
    """The employer's description as safe, plain HTML (see _Clean), or "" if nothing readable is left."""
    if not raw: return ""
    p = _Clean()
    try:
        p.feed(raw); p.close()
        out = p.result(limit)
    except Exception:
        return ""
    return out if len(re.sub(r"<[^>]+>", "", out)) >= 200 else ""


# >>> not rules (21 Dec 2026: how the text is shown, asked by build.py; no posting is parsed again for it)
def whole_start(s):
    """The excerpt starts after the words that name the role, so it could begin inside a sentence: ", you will lead ..." (GL Accountant at Adyen, 21 Dec 2026)
    now reads "You will lead ...". A word written its own way ("iOS") is left alone."""
    t = re.sub(r"^[^\w\"“'‘(\[$€£#@¿¡]+", "", s or "")
    return t[:1].upper() + t[1:] if re.match(r"[^\W\d_A-Z]+\b", t) and t[:1].islower() and not re.match(r"[a-z]+[A-Z]", t) else t


assert whole_start(", you will lead") == "You will lead" and whole_start(". We are") == "We are" and whole_start("iOS engineers") == "iOS engineers" and whole_start("“Best” place") == "“Best” place" and whole_start("") == "" and whole_start("$20 an hour") == "$20 an hour"
# <<< not rules
_SENT_END = re.compile(r"\n|[.!?…•]\s+(?=[\"“‘(\[]?[A-Z0-9✨])")
_HEAD_TAIL = re.compile(r"(?:the following\W*|[^.!?,;]*:|[^.!?,;:]*)$", re.I)


def role_from(text):
    """Where the words about the role begin. 23 Dec 2026: every eighth posting of 2,793 began inside a sentence, because "the role", "the
    opportunity" and "responsibilities" are looked for as headings and stand in ordinary sentences too ("Internships are offered until the
    role / is filled. To be in consideration for multiple roles ..." at Waymo, "Every team member has the opportunity / to drive our business").
    A heading: the text after it. A sentence that opens with the words ("The role reports to the Helpdesk Manager"): that sentence, whole.
    The words inside a sentence: looked for further on; with no better place, the sentence they stand in."""
    first = None
    for m in ROLE_MARKERS.finditer(text):
        if len(text) - m.end() <= 200: break
        i = 0                                            # where its sentence or line starts
        for e_ in _SENT_END.finditer(text, max(0, m.start() - 600), m.start()): i = e_.end()
        if not i and m.start() > 600: i = m.start()
        if first is None and i < len(text) * .6: first = i          # further down it is the disclaimer ("The above job description is meant to ...")
        end = m.start() + len(m[0].rstrip())             # the pattern takes the line break after the words with it
        nl = text.find("\n", end)
        before, after = text[i:m.start()].strip(), text[end:nl if nl >= 0 else len(text)].strip()
        if re.search(r"supervis", before, re.I) or re.match(r"\W*(?:none|n/?a)\b", after or text[end:end + 12], re.I): continue      # "Supervisory Responsibilities: None"
        if m[0].endswith(":") or re.match(r"[-–—|]\s", after): return m.end()                           # "Responsibilities: lead the team"
        if len(before) <= 45 and len(after) <= 45 and nl > 0 and _HEAD_TAIL.match(after) and not re.search(r"[.!?,;]", before): return nl      # a line of its own
        if re.match(r",\s*(?:you|you['’]\w+)\b", text[end:end + 12]): return m.end()                     # "As an analyst in this role, / you will ..."
        if re.search(r"\w", before): continue                                                          # inside a sentence
        return m.start() if after[:1].islower() else m.end()
    return first or 0


assert role_from("We hire interns until the role is filled. Apply to each one.\n" + "x" * 201) == 0
assert role_from("About us. We hire until the role is filled.\nThe Role\nYou will build it. " + "x" * 201) == 52
assert role_from("We are big.\nThe role reports to the CTO. " + "x" * 201) == 12 and role_from("Key Responsibilities and Duties:\nLift boxes " + "x" * 201) == 32
assert role_from("Hello.\nSupervisory Responsibilities: None.\nJob Summary: You lift. " + "x" * 201) == 55
assert role_from("Hello.\nResponsibilities: lead the team " + "x" * 201) == 24 and role_from("No such words here") == 0


def excerpt(text, n=420):
    body = text[role_from(text):]
    body = re.sub(r"\s+", " ", body).strip(" :-•\n")
    if len(body) <= n:
        return body
    cut = body[:n]
    return cut[:cut.rfind(" ")].rstrip(",.;:") + "…"


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:60].strip("-") or "job"


def classify(title, dept=""):
    got = classify_title(title)
    if got != OTHER[0] or not dept: got_ = got
    else: got_ = next((slug for slug, rx in DEPT_CATS if re.search(rx, dept, re.I)), OTHER[0])
    if got_ != OTHER[0]: return got_
    return next((slug for slug, name, rx in CATS_LATE if re.search(rx, title, re.I)), OTHER[0])


def classify_title(title):
    # what the person does comes before what the product is: "Cybersecurity Sales Specialist" is a sales job, "Senior Counsel, Security" a legal one
    if re.search(r"\b(sales|account executive|business development)\b|account manage", title, re.I) and not re.search(r"engineer|architect", title, re.I): return "sales-bd"
    if re.search(r"\bcounsel\b|\battorney\b|\bparalegal\b", title, re.I): return "compliance-legal"
    if re.search(r"recruit|talent acquisition|\bsourcer\b", title, re.I): return "people"
    if re.search(r"product marketing|marketing manager", title, re.I): return "marketing"
    if re.search(r"\bdata (engineer|scientist|analyst)|research (scientist|engineer)|machine learning|\bml\b", title, re.I) and re.search(r"scientist|analyst", title, re.I): return "data-research"
    for slug, name, rx in CATS:
        if re.search(rx, title, re.I):
            return slug
    return OTHER[0]


def level(title):
    t = title.lower()
    if re.search(r"\bintern(ship)?s?\b|\btrainee\b|\bco-?op\b|\bapprentice", t): return "Intern"
    staff = re.search(r"\bstaff\b", t) and not re.search(r"of (technical )?staff|technical staff|staff (accountant|attorney|nurse|writer|assistant|associate|counsel|auditor)", t)
    if re.search(r"head of|\bdirector\b|\bvp\b|vice president|\bchief\b(?! of staff)|\bprincipal\b|\blead\b", t) or staff: return "Lead"
    if re.search(r"\bsenior\b|\bsr\b\.?", t): return "Senior"
    # "Associate" in front of a role is a junior grade ("Associate Product Manager"); after it, it is a job noun ("Operations Associate")
    if re.search(r"\bjunior\b|\bjr\b\.?|entry[- ]level|new grad|\bgraduate\b|early[- ]career|^associate\b(?! (general counsel|director|creative director|vice president|vp|partner|principal))", t): return "Junior"
    return ""


PAY_SYM = {"US$": "$", "USD": "$", "$": "$", "CA$": "CA$", "C$": "CA$", "CAD": "CA$", "A$": "A$", "AUD": "A$", "£": "£", "GBP": "£", "€": "€", "EUR": "€"}
_CUR = r"US\$|CA\$|C\$|A\$|\$|£|€|USD|CAD|AUD|GBP|EUR"
_AMT = r"\d{2,3}(?:,\d{3})+(?:\.\d+)?|\d{2,3}(?:\.\d+)?\s?[kK]\b"
PAY_RNG = re.compile(rf"({_CUR})\s?({_AMT})\s?(?:USD|CAD|AUD|GBP|EUR)?\s?(?:-|–|—|to|and)\s?(?:{_CUR})?\s?({_AMT})(\s?(?:USD|CAD|AUD|GBP|EUR))?", re.I)
# "Hiring Range", "Pay Details", "Pay Band", "Pay Rate", "starting pay" (data teardown, 26 Nov 2026: 12 of 44 postings that state pay
# in their text showed "Not listed", 8 of them by the hour)
PAY_CTX = re.compile(r"salary|compensation|pay range|base pay|pay scale|base range|annual base|\bpay\b|\bOTE\b|on[- ]target earnings|wage|hiring range|pay band|"
                     r"pay rate|rate of pay|hourly rate|starting (?:at|rate)|\bearn\b", re.I)
PAY_NOT_YEARLY = re.compile(r"per hour|an hour|/ ?hour|hourly|/ ?hr\b|per month|a month|/ ?month|monthly|per day|/ ?day|daily|per week|weekly", re.I)
_HR = r"\d{1,3}(?:\.\d{1,2})?"
_HR_UNIT = r"\s*(?:usd\s*)?(?:/\s*(?:hour|hr|h)\b|per\s+(?:hour|hr)\b|an\s+hour\b|a\s+hour\b|hourly\b|p/h\b|/hr\b)"
# an hourly range or rate: "$20.00-$23.00 Hourly", "$18.00/hr – $21", "$30 - $50/hr", "USD $19.17/hr", "$156.00/hour"
PAY_HR = re.compile(rf"(US\$|\$|USD\s?\$?)\s?({_HR})(?:{_HR_UNIT})?\s*(?:-|–|—|to)\s*(?:US\$|\$|USD\s?\$?)?\s?({_HR})(?!\d|,\d|\s?[kK]\b)({_HR_UNIT})?|(US\$|\$|USD\s?\$?)\s?({_HR})(?!\d|,\d|\s?[kK]\b)({_HR_UNIT})?", re.I)
# what a small dollar amount near pay words is when it is not a wage: a bonus, a stipend, a discount, a sum per month or per year
PAY_HR_NOT = re.compile(r"^\s*(?:\+|plus\b|k\b|,\d|million|billion|bn\b|m\b|in\b|of\b|off\b|bonus|sign|stipend|allowance|gift|referral|credit|reimburs|discount|"
                        r"per (?:month|week|day|year|mile|visit|session|shift|diem|unit|case|delivery)|a (?:month|week|day|year)|/ ?(?:month|mo|week|wk|day|year|yr|mile)\b|"
                        r"monthly|weekly|daily|annual|yearly|tips?\b|toward|towards|match|fee|deposit|cash)", re.I)
PAY_HR_BEFORE_NOT = re.compile(r"(?:bonus|stipend|allowance|referral|reimburs\w*|up to|discount|credit|fee|tuition|deposit|gift card|incentive|differential|premium|shift diff\w*)\W{0,12}$", re.I)
# 23 Dec 2026: what an hourly figure is when the words right after it name extra pay on top of the wage. "This role is eligible for a $9/hour
# shift differential" (Hims & Hers, a pharmacist by night) was the job's pay, "$9 an hour", on its page, in its markup and in the search:
# PAY_HR_NOT was read only where no unit is written, and this one has "/hour".
# A bonus by the hour counts only with its shift ("a $2/hour night bonus"): "$20/hour bonus eligible" is a wage.
# Only on the figure's own line (strip_html ends a paragraph or a list item with a line break): "Starting pay: $18/hour", then a point
# "Shift differential for nights", is the wage; so is "$22.50 per hour" before "Premium benefits" or "Premium-free medical".
_SHIFT = r"(?:night|evening|weekend|overnight|holiday|on[- ]call|2nd|3rd|second|third)"
_SP = r"[^\S\n]"
_PREM = r"premium(?![- ]free|" + _SP + r"+(?:benefits?|health|healthcare|medical|dental|vision|insurance|coverage|plans?)\b)"
PAY_HR_EXTRA = re.compile(rf"^{_SP}*(?:(?:{_SHIFT}{_SP}+)?(?:shift{_SP}+)?(?:differential|diff\b|{_PREM})|(?:{_SHIFT}|shift){_SP}+(?:shift{_SP}+)?(?:bonus|stipend|incentive))", re.I)
PAY_MINMAX = re.compile(rf"\bmin(?:imum)?\b\W{{0,12}}(?:usd\s*)?({_CUR})\s?(\d{{2,3}}(?:,\d{{3}})+(?:\.\d+)?)[^$€£]{{0,60}}?\bmax(?:imum)?\b\W{{0,12}}(?:usd\s*)?(?:{_CUR})?\s?(\d{{2,3}}(?:,\d{{3}})+(?:\.\d+)?)", re.I)
PAY_ONE = re.compile(rf"({_CUR})\s?(\d{{2,3}},\d{{3}}(?:\.\d{{2}})?)(?!,?\d)(?!\s?(?:-|–|—|to)\s?(?:{_CUR})?\s?\d)\s?(USD|CAD|AUD|GBP|EUR)?", re.I)
PAY_ONE_NOT = re.compile(r"^\s*(?:\+|plus|bonus|sign|relocation|stipend|tuition|401|match|revenue|billion|million|in (?:funding|revenue|sales|assets)|per (?:month|week)|a month|monthly|"
                         r"/ ?mo\b|toward|of (?:funding|revenue)|signing|referral|annual bonus|budget|grant|award|loan|in )", re.I)


def pay_k(sym, lo, hi):
    return f"{sym}{lo / 1000:,.0f}K - {sym}{hi / 1000:,.0f}K"


def _cents(v):
    return f"{v:,.0f}" if v == int(v) else f"{v:,.2f}"


def _sym_for(sym, tail, location):
    """The currency of a bare dollar sign: the local dollar outside the US; None where it cannot be told."""
    if sym == "$" and tail in ("CAD", "AUD"): sym = PAY_SYM[tail]
    if sym == "$":                                       # a bare dollar sign outside the US is usually the local dollar
        if re.search(r"canada|toronto|vancouver|montr[eé]al|ontario|ottawa|calgary|waterloo|, ?(?:ON|BC|QC|AB|MB|SK|NS|NB)\b", location, re.I): sym = "CA$"
        elif re.search(r"australia|sydney|melbourne|brisbane", location, re.I): sym = "A$"
        elif re.search(r"singapore|hong kong|new zealand|auckland|mexico|philippines|argentina|colombia|chile|taiwan", location, re.I): return None
    return sym


def pay_from_text(text, location=""):
    """The pay written in the posting's own text, or "": a yearly range ("The salary range for this role is $180,000 - $240,000"),
    a yearly minimum and maximum ("Pay Band Min USD $86,450 ... Max USD $..."), a yearly figure ("Salary: $38,328.16"), then an
    hourly range or rate in US dollars ("$20.00-$23.00 Hourly", "Pay Rate: USD $19.54", "starting base pay ... is $17.00 per hour").
    Strict: the figure must sit next to a word about pay and look like one person's wage."""
    text = text or ""
    for m in PAY_RNG.finditer(text):
        # the 30 characters before the range ("hourly rate: $"), not 50: "In-Office Lunch (5 days per week) Compensation Base salary: $82,000 -
        # $107,000" is a yearly range
        if not PAY_CTX.search(text[max(0, m.start() - 220):m.end() + 60]) or PAY_NOT_YEARLY.search(text[max(0, m.start() - 30):m.start()] + text[m.end():m.end() + 40]):
            continue
        num = lambda s: float(re.sub(r"[kK\s,]", "", s)) * (1000 if s.strip()[-1] in "kK" else 1)
        lo, hi = num(m.group(2)), num(m.group(3))
        if not (20000 <= lo <= hi <= 2000000 and hi <= 4 * lo): continue
        sym = _sym_for(PAY_SYM[m.group(1).upper()], (m.group(4) or "").strip().upper(), location)
        if sym: return pay_k(sym, lo, hi)
    for m in PAY_MINMAX.finditer(text):
        if not PAY_CTX.search(text[max(0, m.start() - 160):m.start() + 20]): continue
        lo, hi = float(m.group(2).replace(",", "")), float(m.group(3).replace(",", ""))
        sym = _sym_for(PAY_SYM.get(m.group(1).upper(), "$"), "", location)
        if sym and 20000 <= lo <= hi <= 900000 and hi <= 3 * lo: return pay_k(sym, lo, hi)
    for m in PAY_ONE.finditer(text):
        before, after = text[max(0, m.start() - 70):m.start()], text[m.end():m.end() + 30]
        if not PAY_CTX.search(before) or PAY_HR_BEFORE_NOT.search(before) or PAY_ONE_NOT.search(after) or PAY_NOT_YEARLY.search(after[:20]): continue
        if re.search(r"\d\s*(?:-|–|—|to)\s*$", before): continue            # the top of a range the rules above did not take
        v = float(m.group(2).replace(",", ""))
        sym = _sym_for(PAY_SYM[m.group(1).upper()], (m.group(3) or "").strip().upper(), location)
        if sym and 20000 <= v <= 900000: return f"{sym}{v / 1000:,.0f}K"
    for m in PAY_HR.finditer(text):
        rng = m.group(2) is not None
        lo = float(m.group(2) if rng else m.group(6)); hi = float(m.group(3)) if rng else lo
        unit = (m.group(4) if rng else m.group(7)) or (re.search(_HR_UNIT, text[m.start():m.start() + 40], re.I) and "hour" if rng else None)
        before, after = text[max(0, m.start() - 90):m.start()], text[m.end():m.end() + 30]
        if PAY_HR_BEFORE_NOT.search(before) or (not unit and PAY_HR_NOT.search(after)) or PAY_HR_EXTRA.match(after) or re.match(r"\s*(?:k\b|,\d{3})", after): continue
        # without "an hour" written, a dollar figure with cents or under $150 right after a word about pay is a wage by the hour
        if not unit and not (PAY_CTX.search(before[-70:]) and (("." in m.group(0)) or hi <= 150) and re.search(r"\bpay\b|wage|rate|hourly|compensation|salary|range|earn", before[-70:], re.I)):
            continue
        if not unit and re.search(r"\b(?:salary|annual|per year|a year|yearly)\b", before[-40:], re.I): continue
        if not (7 <= lo <= hi <= 500 and hi <= 3 * lo): continue
        if re.search(r"canada|australia|new zealand|mexico|philippines|singapore|hong kong|, ?(?:ON|BC|QC|AB)\b", location, re.I) and "US" not in m.group(0).upper(): continue
        return f"${_cents(lo)} - ${_cents(hi)} an hour" if hi > lo else f"${_cents(lo)} an hour"
    return ""


for _t, _w in (("Salary Range: USD $19.17/hr The salary range above reflects", "$19.17 an hour"), ("Pay Details: $25.75 - $38.50 per hour", "$25.75 - $38.50 an hour"),
               ("Hours: 40 Pay Details: $25.75 - $38.50 The pay", "$25.75 - $38.50 an hour"), ("Compensation Range: $38.05- $75", "$38.05 - $75 an hour"),
               ("Denver, CO Pay Rate: USD $19.54 The salary range above reflects", "$19.54 an hour"), ("Starting pay range is $30 - $50/hr", "$30 - $50 an hour"),
               ("The anticipated starting base pay for this position is $17.00 per hour.", "$17 an hour"), ("The pay range for this role is $18.00/hr – $21.00/hr", "$18 - $21 an hour"),
               ("Pay: $20.00-$23.00 Hourly", "$20 - $23 an hour"), ("Rate: $156.00/hour", "$156 an hour"), ("Annual Salary: $38,328.16", "$38K"),
               ("Pay Band Min USD $86,450 Max USD $129,700", "$86K - $130K"), ("The salary range for this role is $180,000 - $240,000.", "$180K - $240K"),
               ("We offer a $500 sign-on bonus and competitive pay", ""), ("Paid volunteer hours & charity donation matching up to $2000/year", ""),
               ("revenues of more than $3 billion", ""), ("A $100 referral bonus. Competitive pay.", ""), ("Pay: $25 gift card for applying", ""),
               ("Shift differential: $2.00 per hour for nights", ""), ("Salary: competitive. Raised $25,000,000 in funding", ""),
               ("Base pay for this role is $55,000 CAD per year", "CA$55K"), ("In-Office Lunch (5 days per week) Compensation Base salary: $82,000 - $107,000 (before equity)", "$82K - $107K"),
               ("Hourly rate: $95,000 - $120,000", ""), ("This role is eligible for a $9/hour shift differential. The hours for this shift are 5:30pm-4:00am.", ""),
               ("Pay: $45/hour plus a $9/hour shift differential.", "$45 an hour"), ("Rate: $12 per hour night premium", ""),
               ("Pay: $8/hour night shift bonus", ""), ("Pay: $20/hour bonus eligible", "$20 an hour"),
               ("Starting pay: $18/hour\nShift differential for nights and weekends", "$18 an hour"), ("Pay: $22.50 per hour\nPremium benefits", "$22.50 an hour"),
               ("Pay: $25/hour Premium-free medical", "$25 an hour")):
    assert pay_from_text(_t) == _w, (_t, pay_from_text(_t), _w)
assert pay_from_text("Hiring Range: $55,062.53 – $68,828.16", "Waterloo, Ontario, Canada") == "CA$55K - CA$69K"


def pay_from_greenhouse(ranges, location=""):
    """Greenhouse's structured pay ranges (several zones are merged into one overall range). A posting with a US and a Canadian range
    shows the one of its place: a New York role read "CA$140K - CA$220K" because the Canadian range came first (data teardown, 26 Nov 2026)."""
    ok = [r for r in (ranges or []) if isinstance(r, dict) and r.get("min_cents") and r.get("max_cents")]
    if not ok: return ""
    curs = [(r.get("currency_type") or "USD").upper() for r in ok]
    canada = bool(re.search(r"canada|toronto|vancouver|montr[eé]al|ontario|ottawa|calgary|, ?(?:ON|BC|QC|AB)\b", location or "", re.I))
    cur = "CAD" if canada and "CAD" in curs else "USD" if "USD" in curs and not canada else ok[0].get("currency_type") or "USD"
    same = [r for r in ok if (r.get("currency_type") or "USD").upper() == cur.upper()]
    lo, hi = min(r["min_cents"] for r in same) / 100, max(r["max_cents"] for r in same) / 100
    if hi > 3 * lo: lo, hi = same[0]["min_cents"] / 100, same[0]["max_cents"] / 100     # zones too far apart to be one range: show the first
    return tidy_pay(f"{lo:.0f} - {hi:.0f} {cur}")


YEARS_RX = re.compile(r"(\d{1,2})\s?\+?\s?(?:(?:-|–|to)\s?\d{1,2}\s?\+?\s?)?years?[’']?\s+(?:of\s+)?(?:[\w/&-]+\s+){0,4}?experience", re.I)
# 23 Dec 2026: "Clinical Site Supervisor" (Midwest Ear, Nose & Throat Specialists, Paylocity) showed "1+ years" in its facts, card, side panel
# and filters. Its posting asks for "3+ years of healthcare experience" and "1+ year of experience using electronic medical records software",
# and under PREFERRED QUALIFICATIONS for "1+ year of clinical supervisory experience": years_asked() gave the lowest figure of all three. It
# now gives the main requirement, the largest figure the posting requires, read with its words around it (checked on 67 live postings with
# two or more figures that day; each of the 20 it changed was read by hand):
# - a preferred figure never raises it: its own words ("preferred", "is a plus", "nice to have"; "Preferred:", "ideally" or "preferably" just
#   before it) or a heading above it ("PREFERRED QUALIFICATIONS", "Nice to have:", "Bonus points") say so. "3+ years of experience, preferably
#   in SaaS" asks 3, and "Bachelor's degree preferred" is an item, not a heading;
# - routes to one requirement are one requirement, counted by its lowest route: "a Bachelor's degree and 5 years of experience, or a Master's
#   degree and 3 years" asks 3 of someone with a master's degree, so does a line that begins with "or" after the line it is a route of, and
#   the lines under "must meet one of the following";
# - an opening offered at several levels ("Basic Qualifications for ... (Level 3)" and "(Level 4)", "Engineer II: 2+ years") asks what its
#   lowest level asks;
# - years that stand in for a degree ("6 years of experience may be substituted for the degree", "or in lieu of a degree, a combined minimum
#   of 9 years"), the employer's own ("we have 15 years of experience", "With over 20 years of experience, Acme is ...") and pay steps
#   ("$20/hr with 3+ years of experience") are not a requirement; a posting with no other figure gives the lowest of these and of the
#   preferred ones, as before. A text with one figure gives that figure.
# The value stays a whole number of years (0: none named), as every list, filter and median reads it.
_YR_PREF = (r"preferred|desired|desirable|an? (?:big |strong |huge |real |definite )?(?:plus|bonus|advantage|asset)|advantageous|nice[- ]to[- ]haves?|"
            r"beneficial|helpful|not (?:required|necessary|mandatory)|optional")
# the words after a figure that make it a preference, not past "and", "but" or a comma ("3+ years of experience and a degree preferred" asks 3),
# or "is preferred" at the end of its item when the item says nothing of "required"
YEARS_PREF_AFTER = re.compile(rf"(?:(?!\b(?:and|but|as well as|along with)\b)[^;.,\n])*?\b(?:{_YR_PREF})\b|\s*[,(–-]\s*\(?(?:{_YR_PREF})\b", re.I)
YEARS_PREF_TAIL = re.compile(rf"\b(?:is|are|would be|will be)\s+(?:strongly\s+|highly\s+)?(?:{_YR_PREF})\W*$", re.I)
YEARS_REQ_TAIL = re.compile(r"\b(?:required|requires?|must|minimum|mandatory)\b", re.I)
# ... and the words right before it: "Preferred: 5+ years", "Ideally, you have 3+ years", "Preferred qualifications include 5 years"
YEARS_PREF_BEFORE = re.compile(r"\b(?:preferably|ideally|preferred|desired|desirable|nice[- ]to[- ]haves?|bonus(?: points)?|pluses|optional)\b"
                               r"(?:\s+(?:qualifications?|experience|skills|requirements?|criteria))?\W{0,3}"
                               r"(?:(?:include|includes|would be|would include|is|are|for|if you have|if you|with|you have|you(?:['’]ll| will) (?:have|bring)|you bring)\s+)?"
                               r"(?:(?:at least|a minimum of|minimum of|minimum|over|more than|approximately|about|around|roughly|some|between)\s+)?\W{0,2}$", re.I)
# headings (_years_head): of preferred things, and the others, which end a preferred part ("Desired Skills and Experience" is LinkedIn's
# heading over the requirements)
YEARS_PREF_HEAD = re.compile(r"(?:preferred|desired|desirable|bonus|nice[- ]to[- ]haves?|ideally|pluses|optional|helpful|even better|extra credit|"
                             r"(?:it(?:['’]s| is| would be) )?(?:an? )?(?:big |huge )?plus(?:es)?(?: if you(?: have| bring)?)?\W*$|"
                             r"what (?:would|will|could) (?:make you stand out|set you apart)|"
                             r"you(?:['’]ll| will| would) stand out|"
                             # the review of the same day on the stored records: Booz Allen's "Nice If You Have:" (413 postings), "Qualifications
                             # We Prefer", NVIDIA's "Ways to stand out from the crowd:", "What sets you apart:" and "Preferences:" were read as
                             # requirements, and Booz Allen's "15+ years" there beat the "10+ years" it asks
                             r"nice (?:if|when) you(?: have| bring)?\W*$|qualifications we prefer|ways to stand out|what sets you apart|preferences\W*$)", re.I)
YEARS_PREF_WORD = re.compile(r"\b(?:preferred|desired|desirable|nice[- ]to[- ]haves?|bonus|a plus|pluses|optional)\b", re.I)
YEARS_HEAD = re.compile(r"(?:(?:basic|minimum|required|key|essential|core|must[- ]have|job|position|other|additional|general)\s+)?(?:qualifications?|requirements?|skills|"
                        r"experience|education(?: and experience)?|knowledge,? skills,? (?:and|&) abilities|responsibilities|duties|benefits|about (?:you|us|the role)|"
                        r"who you are|what you(?:['’]ll)? (?:need|bring|do)|what we(?:['’]re| are) looking for|must[- ]haves?|the role|compensation|perks)", re.I)
# not a requirement: the employer's own years (no word of the candidate in its sentence), pay steps, and years that stand in for a degree
YEARS_OURS = re.compile(r"\b(?:we|we['’]ve|we['’]re|our|us)\b", re.I)
YEARS_THEIRS = re.compile(r"\b(?:you|your|you['’]ll|you['’]ve|candidates?|applicants?|individuals?|someone|person|professionals?|hire|minimum|min|required|requires?|"
                          r"must|should|looking for|seeking|need|needs|want|wants|expect\w*|asks?|hiring|welcome|qualif\w*|ideal|at least|prefer\w*)\b", re.I)
YEARS_PAY = re.compile(r"[$£€]\s?\d|\b\d+(?:\.\d{1,2})?\s?(?:/|per\s)\s?(?:hr|hour)\b", re.I)
YEARS_STAND_IN = re.compile(r"\b(?:in lieu|substitut\w*|in place of|instead of)\b", re.I)
# ... but not where the schooling stands in for the years: "4 years related work experience. May consider higher education in lieu of minimum
# requirement", "a degree may be substituted for experience" (23 Dec 2026)
_YR_KEPT = re.compile(r"\b(?:in lieu of|in place of|instead of|substitut\w*\s+for)\s+(?:(?!degree|diploma|education|schooling)[\w'’-]+\s+){0,4}?(?:experience|years?|requirements?|minimum)\b", re.I)
# a route to the requirement before it: "or" and a degree, a figure or "in lieu", with no ", and" after it ("5+ years of experience in finance
# or accounting, and 2+ years of management experience" are two requirements); "or a minimum of 7 years of experience with an advanced
# degree" is one too (RTX, review of 23 Dec 2026)
YEARS_ROUTE = re.compile(r"(?:^|[\s,;(])or[,:]?\s+(?:an?\s+|the\s+|with\s+(?:an?\s+)?)?(?:(?:minimum of|minimum|at least|min\.?)\s+)?"
                         r"(?:\d|in lieu|instead|in place|bachelor|master|associate|doctor|ph\.?\s?d|mba|"
                         r"m\.?[sa]\.?\b|b\.?[sa]\.?\b|(?:advanced|graduate|university|college|relevant|related) degree|degree|high school|hs\b|ged|diploma|certificat|licen[cs])"
                         r"(?!.*[,;]\s*(?:and|plus|as well as)\b)|\bwe (?:will|would|can|may) (?:also )?accept\b", re.I | re.S)
_YR_ACCEPT = re.compile(r"\bwe (?:will|would|can|may) (?:also )?accept\b", re.I)      # "We will also accept a Bachelors ... with 3+ years": not the employer's own years
# the levels of one opening: a heading over its lines that names a job and its level ("Basic Qualifications for a Mechanical Engineer:",
# "Required for Senior Director Level:", "Accountant II"; not "Level II Trauma Center"), or a label before the figure on its own line
_YR_JOB = (r"\b(?:associate|junior|senior|sr|jr|lead|principal|staff|chief|head|manager|director|engineer|analyst|specialist|coordinator|consultant|"
           r"officer|technician|developer|scientist|designer|accountant|nurse|assistant|representative|administrator|supervisor|architect|machinist|operator)\b")
_YR_TITLE = rf"(?:{_YR_JOB}|\b(?:level|grade|tier)\b|(?-i:\b(?:I{{1,3}}|IV|V)\b))"
_YR_LEVEL_MARK = re.compile(r"\blevel\s*(?:[1-9]|(?-i:I{1,3}|IV|V))\b|(?-i:\b(?:II|III|IV)\b)|\blevel\W*$", re.I)
# ... and, by the review of 23 Dec 2026, "Basic Qualifications Principal Aeronautical Engineer:" (Northrop Grumman), "Basic Qualifications Senior
# Customer Success Manager" (Workday) and "the minimum requirements for the Senior Engineering Specialist:" (The Aerospace
# Corporation), where the job follows at once
_YR_LEVEL_FOR = re.compile(rf"\b(?:qualifications|requirements|required)\s+for\s+(?:the\s+(?=(?:[\w&/.’'()-]+\s+){{0,1}}?{_YR_JOB}))?"
                           rf"(?!(?:this|the|our|all|these|each|every)\b)(?=.*{_YR_JOB})|\b(?:basic|minimum|required)\s+(?:qualifications|requirements)\s*[(:–-]?\s*"
                           rf"(?=(?:[\w&/.’'()-]+\s+){{0,3}}?{_YR_JOB})(?!(?:for|this|the|our|all|these|each|every|include|includes|are|you|we|and|or|preferred|desired)\b)", re.I)
_YR_LEVEL_ONLY = re.compile(r"\W*(?:level|grade|tier)\s*(?:[1-9]|(?-i:I{1,3}|IV|V))\W*", re.I)
_YR_JOB_RX = re.compile(_YR_JOB, re.I)
# ... or one named by its job alone ("Branch Operations Specialist Qualifications:" over 5 years and "Branch Operations Officer Qualifications:"
# over 8 at Poppy Bank, "(P5) Principal SDE Basic Qualifications" at Workday; review of 23 Dec 2026), not a sentence or a preferred part
_YR_LEVEL_HEAD = re.compile(rf"[\W_]*(?!(?:basic|minimum|required|preferred|desired|additional|job|position|key|general|other|education|experience|technical|"
                            rf"special|the|all|our|your)\b)(?=[^:\n]{{0,60}}?{_YR_JOB})(?:[\w&/().-]+\s+){{1,6}}(?:basic\s+)?(?:qualifications|requirements)\W*", re.I)
_YR_NOT_LEVEL = re.compile(r"\b(?:prefer\w*|desir\w*|must|following|knowledge|of)\b", re.I)


def _years_level(line):
    """True for a heading over the requirements of one level of the opening (years_asked)."""
    return len(line.split()) <= 14 and bool(_YR_LEVEL_FOR.search(line) or _YR_LEVEL_ONLY.fullmatch(line) or _YR_LEVEL_MARK.search(line) and _YR_JOB_RX.search(line)
                                            or len(line.split()) <= 8 and _YR_LEVEL_HEAD.fullmatch(line) and not _YR_NOT_LEVEL.search(line))


YEARS_LEVEL_LABEL = re.compile(rf"^[\W_]*(?=[^:\n]{{0,60}}?{_YR_TITLE})[^:\n]{{1,60}}?(?:\s*\((?:level\s*)?\w{{1,4}}\))?\s*(?::|\s[–—-])\s*"
                               r"(?:at least|a minimum of|minimum of|minimum|min\.?)?\s*$", re.I)
_YR_CUT = re.compile(r"[.;!?](?=\s|$)")                        # where a sentence ends
_YR_OR = re.compile(r"[\W_]*or\b", re.I)                       # a clause or a line that begins with "or"
_YR_LONE_OR = re.compile(r"[\W_]*or[\W_]*", re.I)              # a line that is only "OR"
_YR_TRAIL_OR = re.compile(r"\bor\W*$", re.I)                   # a line that ends with "or": the next one is its other route
_YR_OR_CUT = re.compile(r"\bor\b", re.I)                       # where the next route begins: its "in lieu of a degree" is not this figure's
_YR_WITH = re.compile(r"\W*with\s+(?:over\s+|more than\s+|nearly\s+|almost\s+)?$", re.I)
_YR_FIRM = re.compile(r"[^,\n]*,[^,\n]*\b(?:is|are|has|have|we|our|offers?|provides?|serves?|specializes?|delivers?|helps?)\b", re.I)
_YR_COMBINED = re.compile(r"\b(?:combined|collective)\b", re.I)
# ... and the employer's own years named after it, not "we" (review of 23 Dec 2026: "Join a growing U.S.-based company with 9 years of
# experience delivering custom glass" stood over the "3+ years" Crystalia Glass asks; "Acme, which has over 15 years of experience")
_YR_FIRM_BEFORE = re.compile(r"(?:\b(?:company|firm|agency|organi[sz]ation)\s+with|\b(?:company|firm|agency|organi[sz]ation),?\s+(?:has|have|had|brings|boasts)|"
                             r"\bwhich\s+(?:has|have|brings|boasts)|(?-i:\b(?!(?:Generally|Typically|Usually|Ideally|Normally|Often|Also|Must|Should|Will|Who|"
                             r"Preferably|Successful|Ideal|Candidates?|Applicants?|Incumbents?|Employees?|Individuals?|Persons?)\b)[A-Z][\w&.’'-]*(?:\s+[A-Z][\w&.’'-]*){0,3})"
                             r"\s+(?:has|brings|boasts))\s+(?:over\s+|more than\s+|nearly\s+|almost\s+|close to\s+)?$", re.I)
_YR_LIEU = re.compile(r"\b(?:in lieu of|in place of|instead of|(?<!to )be considered)\b[^.;\n)]{0,40}$|\bcombined\b[^.;\n)]{0,25}$", re.I)
_YR_PART = re.compile(r"\b(?:including|of which)\b[^.;\n]{0,30}$|,\s+with\s+(?:(?:at least|a minimum of|minimum of|minimum)\s+)?$", re.I)       # "15+ years ..., including 5+ years in a leadership role"
_YR_ONE_OF = re.compile(r"\b(?:one|any|either) of the following\b", re.I)
# Review of 23 Dec 2026, on the 23,073 stored postings that name two or more figures: about one in seven of the values the reading above
# changed came out higher than the posting asks, from the forms of a few large employers:
# - years by degree are routes of one requirement even without "or" before each: "HS diploma or GED and 9+ years ..., Associate's degree and
#   7+ years ..., or Bachelor's degree and 3+ years" (Booz Allen) asks 3, and so do the routes the figure pattern does not read as figures
#   ("12 years of relevant experience with HS" beside "3 years with PhD" at Peraton, "PhD with 2+ years, MS with 4+ years, or BS with 8+
#   years of relevant experience" at NVIDIA): a figure paired with a degree takes the other degree-paired years of its sentence as routes;
# - years that stand in for a degree: "Bachelor's degree or 4+ years of experience", "BA/BS Degree OR an associate's degree with 8+ years of
#   experience; OR a high school diploma with 10+ years" (Pfizer), "Bachelor’s degree; or 4+ years of professional experience ... in lieu of a
#   degree" (SpaceX), "With no degree, at least 10 years" (Leidos), "In lieu of Bachelors degree AND 5 years ..., High School/GED AND 9
#   years" (Duke Energy), and the routes of such a figure.
_YR_DEG = (r"(?<!\w)(?:bachelor\w*|master['’]?s\b|masters\b|master of\b|master degree\b|associate['’]?s?\s+(?:of\s+\w+\s+)?degree|associates\b|associate['’]s\b|"
           r"doctor(?:ate|al)\w*|ph\.?\s?d\b\.?|mba\b|(?<!high )degree\w*|diploma\b|ged\b|high school\b|"
           r"(?-i:(?:BA|BS|AS|AA|MS|MA)/(?:BA|BS|AS|AA|MS|MA)|BSN|MSN|AAS|HS|BA|BS|MA|MS(?!\s+(?:Office|Excel|Word|Project|SQL|Access|Teams|Outlook|Dynamics|Visio|PowerPoint|Windows|Azure|365)))(?!\w))")
# its degree just before ("Bachelor's degree and 5 years", "MS with 4+ years"), or just after ("7 years of related experience with a Bachelor's
# degree", "8 years with BS/BA")
_YR_DEG_LED = re.compile(rf"{_YR_DEG}[^\d\n]{{0,200}}?\b(?:and|with|plus)\s+(?:an?\s+)?(?:(?:minimum of|minimum|at least|min\.?|over|more than)\s+)?\W{{0,2}}$", re.I)
_YR_DEG_AFTER = re.compile(rf"['’]?\s*(?:\([^)\n]{{0,40}}\)\s*)?(?:of\s+)?(?:[\w-]+\s+){{0,3}}?,?\s*(?:with|and|plus)\s+(?:an?\s+|the\s+)?{_YR_DEG}", re.I)
_YR_NUM = re.compile(r"(?<![\d.$,/-])(\d{1,2})\s?\+?\s?(?:years?|yrs?)\b", re.I)      # any "N years", for the routes of a degree-paired figure
_YR_SENT = re.compile(r"[.!?](?=\s|$)")
# the years that stand in for a degree, by the words before the figure in its clause
_YR_DEG_OR = re.compile(rf"{_YR_DEG}[^\d\n.]{{0,100}}?\bor\s+(?:an?\s+|the\s+)?(?:equivalen(?:cy|ce|t)\s+of\s+)?(?:(?:minimum of|minimum|at least)\s+)?[(\s]{{0,2}}$", re.I)
_YR_HI_LO = re.compile(r"(?<!\w)(?:bachelor\w*|(?-i:BA|BS|BA/BS|BS/BA)(?!\w)|(?:4|four)[- ]year|college|university)[^\d\n]{0,120}?\bor\s+(?:an?\s+)?"
                       r"(?:associate|high school|(?-i:HS|AA|AS|AAS)\b|ged\b|diploma)[^\d\n;]{0,80}?\b(?:with|and|plus)\s+(?:an?\s+)?"
                       r"(?:(?:minimum of|minimum|at least|min\.?)\s+)?\W{0,2}$", re.I)
_YR_NO_DEG = re.compile(r"\b(?:with no|without an?|no|lacking an?|in the absence of an?)\s+(?:[\w’'-]+\s+){0,2}?degree\b[^.;\n)]{0,40}$", re.I)
_YR_LIEU_START = re.compile(r"[\W_]*(?:in lieu of|in place of|instead of)\b", re.I)


# 23 Dec 2026: "How many junior jobs ask for experience" was counted, and half of the postings that ask seemed to ask nothing: YEARS_RX reads
# "3 years of ... experience" with at most four words between and a figure in digits. On 14,740 texts of the data, 5,442 gave a figure; with
# the forms below 2,392 more do ("Two (2) years", "five to seven years", "5 or more years", "8+ yrs", "5+ years in sales", "at least 3 years
# working with", "2 years of critical care or emergency department experience") and none is lost. years_text() writes them the one way
# YEARS_RX reads; about 90 were read by hand. "4 years in a row", "over 40 years in business", "18 years of age" and "the past 5 years" stay.
_YW = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "twelve": "12", "fifteen": "15"}
_YN = r"(?:" + "|".join(_YW) + r")"
_YU = r"(?:years?|yrs?\b\.?)"
# "Two (2) years", "2 (two) years", "three years", "one-year", "five to seven years", "5 or more years", "3 yrs"
_YR_WORDS = re.compile(rf"\b(?P<a>{_YN}|\d{{1,2}})(?:\s?\(\s?(?P<a2>\d{{1,2}}|{_YN})\s?\+?\s?\))?(?P<p>\s?\+)?"
                       rf"(?:\s?(?:-|–|—|to|or)\s?(?P<b>{_YN}|\d{{1,2}})(?:\s?\(\s?(?:\d{{1,2}}|{_YN})\s?\+?\s?\))?(?P<p2>\s?\+)?)?"
                       rf"(?P<m>\s?(?:or more|or greater|plus|\+))?[\s-]?(?P<u>{_YU})(?=[\s'’,;:)-]|$)", re.I)
def _yr_digits(m):
    g = m.groupdict(); n = lambda x: _YW.get(x.lower(), x)
    if not (g["a2"] or g["m"] or g["a"].lower() in _YW or (g["b"] or "").lower() in _YW or g["u"].lower()[:2] == "yr"): return m.group(0)
    return n(g["a"]) + ("+" if g["p"] or g["m"] and not g["b"] else "") + (f"-{n(g['b'])}" if g["b"] else "") + ("+" if g["b"] and (g["p2"] or g["m"]) else "") + " years"
# "5+ years in sales", "at least 3 years working with", "2 years of critical care or emergency department experience"
_YR_BARE = re.compile(r"(?P<l>\b(?:at least|minimum(?: of)?|min\.?|a minimum of)\s+)?\b(?P<f>\d{1,2}\s?(?P<p>\+|(?:-|–|to)\s?\d{1,2}\s?\+?)?\s?years)(?P<q>[’'])?(?P<t>\s+(?P<w>in|as|within|"
                      r"(?!(?:running|serving|existing|following|ending|including|remaining|providing|preceding|beginning|starting|during|bring|ring|spring)\b)[a-z]{2,}ing)\b(?!\s+(?:a row|business|operation|existence|prison|the making|a career|age)\b))", re.I)
_YR_FAR = re.compile(r"\b(?P<f>\d{1,2}\s?\+?\s?(?:(?:-|–|to)\s?\d{1,2}\s?\+?\s?)?years?[’']?)(?P<t>\s+(?!(?:of\s+)?(?:age|old|service|ago)\b|in\s+(?:a\s+row|business|operation|existence)\b)(?:of\s+)?(?:[\w/&().-]+,?\s+){5,9}?experience)", re.I)
_YR_PAST = re.compile(r"\b(?:past|last|previous|preceding|prior|next|first|every|recent)\s+$", re.I)


def years_text(text):
    """The years a posting writes in another form, in the one form YEARS_RX reads (see the note above). Only a line that names years is
    read: the rest of a posting would cost four times the reading itself."""
    low = text.lower()
    if "year" not in low and "yr" not in low: return text
    return "\n".join(_years_line(x) if "year" in (l_ := x.lower()) or "yr" in l_ else x for x in text.split("\n"))


def _years_line(text):
    t = _YR_WORDS.sub(_yr_digits, text)
    t = _YR_BARE.sub(lambda m: m.group(0) if not (m["l"] or m["p"]) or _YR_PAST.search(t, max(0, m.start() - 24), m.start()) else f'{m["l"] or ""}{m["f"]} experience{m["t"]}', t)
    return _YR_FAR.sub(lambda m: m.group(0) if re.search(r"\byears?\b", m["t"][:-10], re.I) or _YR_PAST.search(t, max(0, m.start() - 24), m.start()) else f'{m["f"]} experience{m["t"]}', t)


def _years_routes(text, ls, le, m, figs):
    """The years of the degree-paired routes in the sentence of m, a degree-paired figure, that are not figures of their own (years_asked).
    Not "0 Years with Masters": years 0 are "none named", and the posting still asks the years of its other routes."""
    a, b = max(ls, m.start() - 300), min(le, m.end() + 300)
    cuts = [x.end() for x in _YR_SENT.finditer(text, a, m.start())]
    a = cuts[-1] if cuts else a
    b = (nx.start() if (nx := _YR_SENT.search(text, m.end(), b)) else b)
    starts, out, last = {f.start() for f in figs}, [], a
    for g in _YR_NUM.finditer(text, a, b):
        if g.start() not in starts and (_YR_DEG_LED.search(text, last, g.start()) or _YR_DEG_AFTER.match(text, g.end())) and 0 < int(g.group(1)) <= 20:
            out.append(int(g.group(1)))
        last = g.end()
    return out


_YR_RANK = [(re.compile(rx_, re.I), n_) for rx_, n_ in ((r"high school|\bged\b|(?-i:\bHS\b)|(?<!\w)diploma", 0), (r"associate|(?-i:\bA(?:A|S|AS)\b)", 1), (r"bachelor|(?-i:\bB(?:A|S|SN)\b)", 2),
                                                             (r"master|\bmba\b|(?-i:\bM(?:A|S|SN)\b)", 3), (r"doctor|\bph\.?\s?d", 4))]


def _years_degrees(text, m, a, b):
    """Which degrees the figure m is paired with, between a and b: a set of 0 (high school) to 4 (doctor), empty for "a degree"."""
    led, aft = _YR_DEG_LED.search(text, a, m.start()), _YR_DEG_AFTER.match(text, m.end(), b)
    said = (led.group(0) if led else "") + " " + (aft.group(0) if aft else "")
    return {n_ for rx_, n_ in _YR_RANK if rx_.search(said)}


# "Requirements & Desired Competencies:" heads both; "Demonstrated interest in U.S. military issues (preferred)" is an item, "Skills (preferred)" a heading
_YR_BOTH = re.compile(r"(?:requirements?|required)\b.*(?:\band\b|&|/)", re.I)
_YR_PAREN_PREF = re.compile(r"\s*\((?:preferred|desired|optional)\)$", re.I)
# "(experience with digital assets is a plus)" after the figure is about the assets, "(preferred, not required)" about the figure
_YR_ASIDE = re.compile(rf"\(\s*(?!(?:but|though|although|not|highly|strongly|also|this|it|that)\b|(?:{_YR_PREF})\b)(?:[^\s()]+\s+){{2,}}[^()]*\)", re.I)
# under a heading of preferred things, words that ask all the same: "Experience Requirement: 2 years", "positions at this level typically require a
# degree, with 2+ years", "10+ years ... is required"
_YR_ASKS_BEFORE = re.compile(r"\brequires?\b|\bmust have\b|\b(?:requirements?|required)\W*(?:\w+\W*)?:\s*$|\brequired (?:experience|qualifications?)\W*$", re.I)
_YR_ASKS_AFTER = re.compile(r"\b(?:is|are) required\b|(?<!not )\brequired\W*$", re.I)


def _years_head(line):
    """'pref' for a heading of preferred things, 'req' for another heading, None for any other line (years_asked)."""
    s = line.strip(" \t•*·▪●○◦-–—").rstrip(":").strip()
    if not s or ":" in s or any(c.isdigit() for c in s) or len(s.split()) > 8: return None
    colon, caps = line.rstrip().endswith(":"), s.upper() == s and any(c.isalpha() for c in s)
    if s.lower() == "desired skills and experience": return "req"
    if _YR_BOTH.match(s): return "req"
    if YEARS_PREF_HEAD.match(s) or (colon or caps or (p_ := _YR_PAREN_PREF.search(s)) and YEARS_HEAD.fullmatch(s[:p_.start()].strip())) and YEARS_PREF_WORD.search(s): return "pref"
    return "req" if colon or caps or YEARS_HEAD.fullmatch(s) else None


# 23 Dec 2026, read by hand for the table of /entry-level/: of 30 junior postings with a figure, 12 required none. A text with one figure gave it
# whatever its words: "1 or more years ... is helpful", "1-2 years preferred", "New grad or less than one year RN work experience", and "With over
# 20 years of experience ..., Charger Logistics has transformed" made a junior job ask for 20 years. One figure is now read as two are, a ceiling
# ("less than", "up to", "no more than") is no figure, and what is only preferred is told apart (years_read), not given as asked.
_YR_UNDER = re.compile(r"\b(?:less than|fewer than|under|up to|no more than|not more than|not exceeding|maximum(?: of)?|max\.?|at most)\s+(?:an?\s+)?\W{0,2}$", re.I)


def years_asked(text):
    """The years of experience a posting requires ("5+ years of experience"), read as the notes above say, or 0 when it requires none."""
    return years_read(text)[0]


def years_read(text):
    """(the years of experience a posting requires, those it only prefers when it requires none); 0 for what it does not name.
    text: the posting as plain text with a line break at the end of each paragraph and list item (strip_html)."""
    text = years_text(text or "")
    figs = [m for m in YEARS_RX.finditer(text) if 0 < int(m.group(1)) <= 20 and not _YR_UNDER.search(text, max(0, m.start() - 30), m.start())]
    if not figs: return 0, 0
    levels, liked, both = [[]], [], []          # levels: per level of the opening, its requirements, each a list of its routes' figures; liked: the preferred ones; both: of schooling and work together
    sec, near, alone_or, at, one_of = "req", False, False, 0, None
    # one degree on each line, no "or" between: "BS degree ... with 8-10 years", "An associate degree and 10-12 years", "A high school diploma
    # with at least 16 years" are routes of one requirement too (23 Dec 2026: it read 16). The last line's degree routes and their degrees
    deg_last, deg_seen = None, set()
    fi, pos = 0, 0
    for line in text.split("\n"):
        if fi == len(figs): break                                  # what follows the last figure changes nothing
        ls, le = pos, pos + len(line)
        pos = le + 1
        mine = []
        while fi < len(figs) and figs[fi].start() <= le:
            mine.append(fi); fi += 1
        if not mine:
            if len(line) > 160: near = alone_or = False            # a paragraph: no heading, no lone "or"
            elif _YR_LONE_OR.fullmatch(line): alone_or = True
            elif _YR_ONE_OF.search(line): one_of, near, alone_or = [], False, False
            elif _years_level(line):
                levels.append([]); at, sec, near, alone_or, one_of = len(levels) - 1, "req", False, False, None
            elif (h := _years_head(line)): sec, near, alone_or, one_of = h, False, False, None
            elif line.strip(): near = alone_or = False
            if line.strip(): deg_last, deg_seen = None, set()
            continue
        prev_req, had_req, here, prev_rest = None, False, at, False
        prev_other, deg_grp = None, None         # the last figure on this line that stands in for a degree; the line's degree routes
        for k in mine:
            m = figs[k]
            n = int(m.group(1))
            # its clause (the sentence or the list item), at most 200 characters on either side: what decides is near the figure, and a
            # text with no line breaks would otherwise cost a scan of the whole text for each figure
            lo, hi = max(ls, m.start() - 200), min(max(le, m.end()), m.end() + 200)
            cuts = [x.end() for x in _YR_CUT.finditer(text, lo, m.start())]
            cs, whole = (cuts[-1], True) if cuts else (lo, lo == ls)          # whole: the clause starts inside the window
            nx = _YR_CUT.search(text, m.end(), hi)
            ce = nx.start() if nx else hi
            nxt = figs[k + 1].start() if k + 1 < len(figs) and figs[k + 1].start() < ce else ce
            before, after, clause = text[cs:m.start()], _YR_ASIDE.sub(" ", text[m.end():nxt]), text[cs:ce]
            pref = (sec == "pref" and not _YR_ASKS_BEFORE.search(before) and not _YR_ASKS_AFTER.search(after) or YEARS_PREF_BEFORE.search(before) or YEARS_PREF_AFTER.match(after)
                    or YEARS_PREF_TAIL.search(after) and not YEARS_REQ_TAIL.search(after))
            ours = not YEARS_THEIRS.search(clause) and not _YR_ACCEPT.search(before) and (YEARS_OURS.search(before) or whole and _YR_WITH.match(before) and _YR_FIRM.match(text, m.end(), ce)
                                                        or _YR_FIRM_BEFORE.search(before))
            own = _YR_OR_CUT.split(after, 1)[0]                        # its words up to the next route
            subst = YEARS_STAND_IN.search(own) and not _YR_KEPT.search(own)
            # a pay step stands by its figure: "$100,000+ in monthly ad spend" at the end of the sentence and a sign-on bonus before it are none
            step = YEARS_PAY.search(before[-45:] + " " + after[:35]) and not re.search(r"\bmust\b", before, re.I)
            joint = _YR_COMBINED.search(own[:40])
            other = ours or joint or step or subst or _YR_LIEU.search(before)
            part = _YR_PART.search(before)
            # years that stand in for a degree, by the words before it, and the routes of such a figure (see the note above _years_routes)
            stand = not ours and not part and bool(
                _YR_LIEU_START.match(before) or _YR_NO_DEG.search(before) or _YR_DEG_OR.search(text, max(ls, m.start() - 200), m.start()) or _YR_HI_LO.search(before)
                or prev_other is not None and (whole and _YR_OR.match(before) or YEARS_ROUTE.search(text, figs[prev_other].end(), m.end())))
            # nor is a route of a preferred figure ("Associate degree and 2+ years of experience preferred OR 4+ years of relevant experience",
            # Cedarhurst, review of 23 Dec 2026: the 4 was read as the requirement)
            if stand or pref or subst or _YR_LIEU.search(before): prev_other = k
            other = other or stand
            # a route of the requirement before it, even the route the employer prefers ("Master's degree and 10 years of experience -
            # required, or Doctorate degree and 2 years of experience - preferred")
            route = (levels[here] and not part and not ours and (prev_req is not None and YEARS_ROUTE.search(text, figs[prev_req].end(), m.end())
                                                                 or whole and _YR_OR.match(before) and (had_req or near) or alone_or and not had_req and near))
            if route:
                levels[here][-1].append(n); prev_req, had_req, prev_rest = k, True, False; continue
            if pref or other or part and prev_rest:                  # a part of a figure that is not asked is not asked either, and no figure of its own
                if joint and not (ours or step or subst or stand or pref or _YR_LIEU.search(before)): both.append(n)
                if pref and not other and not (part and prev_rest): liked.append(n)
                prev_rest = True; continue
            prev_rest = False
            if not had_req and m.start() - ls <= 120 and YEARS_LEVEL_LABEL.search(text[ls:m.start()]):
                levels.append([]); here, deg_grp = len(levels) - 1, None          # a level of its own, for this line
            d_lo, d_hi = max(cs, figs[k - 1].end() if k and figs[k - 1].end() > ls else cs), min(len(text), m.end() + 120)
            deg = _YR_DEG_LED.search(text, d_lo, m.start()) or _YR_DEG_AFTER.match(text, m.end(), d_hi)
            kinds = _years_degrees(text, m, d_lo, d_hi) if deg else set()
            if one_of is not None:
                if not one_of: levels[here].append(one_of)
                one_of.append(n)
            elif deg and deg_grp is not None:                      # the line's degree routes are one requirement
                deg_grp.append(n); deg_seen |= kinds
            elif deg and near and deg_last is not None and kinds and not kinds & deg_seen and not YEARS_PREF_WORD.search(text, ls, m.start()):
                # ... and so is a degree of its own on the next line, but not "Preferred: Master's degree ... and 5 years"
                deg_grp = deg_last
                deg_grp += [n] + _years_routes(text, ls, le, m, figs); deg_seen |= kinds
            elif deg:
                deg_grp = [n] + _years_routes(text, ls, le, m, figs)
                levels[here].append(deg_grp); deg_seen = set(kinds)
            else:
                levels[here].append([n])
            prev_req, had_req = k, True
        near, alone_or, deg_last = had_req, bool(had_req and _YR_TRAIL_OR.search(line)), deg_grp
    got = [max(min(g) for g in reqs) for reqs in levels if reqs]
    return (min(got or both), 0) if got or both else (0, min(liked, default=0))


_t = strip_html("<p>Requirements</p><p><strong>BASIC QUALIFICATIONS</strong></p><ul><li>High School Diploma with post-secondary education</li><li>3+ years of healthcare "
                "experience</li><li>1+ year of experience using electronic medical records software</li><li>Valid Driver’s License</li></ul><p><strong>PREFERRED "
                "QUALIFICATIONS</strong></p><ul><li>Certified Medical Assistant (CMA) or Licensed Professional Nurse (LPN) strongly desired.</li><li>Experience in a "
                "specialty care clinic</li><li>1+ year of clinical supervisory experience</li></ul><p><strong>Midwest Culture</strong></p>")
assert years_asked(_t) == 3, years_asked(_t)                 # the Clinical Site Supervisor of 23 Dec 2026
for _t, _w in (("5+ years of experience in sales", 5), ("Bachelor's degree in Nursing or a related field", 0), ("", 0),
               ("Requirements:\n2+ years of experience in customer support\nPreferred Qualifications:\n5+ years of experience in SaaS", 2),
               ("2+ years of experience required; 5+ years of experience preferred.", 2), ("Minimum 2 years of experience required, 5 years of experience preferred", 2),
               ("Ideally, you have 5+ years of experience in fintech.\nYou have 2+ years of experience with Python.", 2),
               ("Bachelor's degree preferred\n3+ years of experience in retail\n1 year of experience as a key holder", 3),
               ("3+ years of experience, preferably in a hospital setting\n1+ year of Epic experience", 3),
               ("3-5 years Relevant work experience in finance, accounting, or related field is preferred\n1-3 years Relevant work experience in finance is required", 1),
               ("Bachelor's degree and 5 years of experience, or a Master's degree and 3 years of experience", 3),
               ("- Bachelor's degree and 4 years of related experience\n- OR Master's degree and 2 years of related experience\n- 1 year of supervisory experience", 2),
               ("Bachelor's degree and 4 years of related experience\nOR\nMaster's degree and 2 years of related experience", 2),
               ("Associates degree and 7 years of related experience; or, 10 years of experience in the industry.", 7),
               ("Master's degree and 10 years of experience - required, or Doctorate degree and 2 years of experience - preferred.", 2),
               ("Bachelor's degree in finance or a related field and 4+ years of accounting experience\n2+ years of experience with NetSuite", 4),
               ("5+ years of experience in finance or accounting, and 2+ years of management experience", 5),
               ("15+ years of progressive accounting experience, including 5+ years of prior experience in a leadership capacity.", 15),
               ("Bachelor's degree and a minimum of 9 years’ sales experience, or in lieu of a degree, a combined minimum of 13 years’ higher education and/or work "
                "experience, including a minimum of 5 years’ sales experience", 9),
               ("Bachelor's degree and 2 years of experience. 6 years of experience may be substituted for the degree.", 2),
               ("Must meet one of the following:\nBachelor's Degree with at least 2 years of relevant experience\nLPN with at least 4 years of relevant experience", 2),
               ("Engineer I: 1+ years of experience\nEngineer II: 3+ years of experience\nEngineer III: 6+ years of experience", 1),
               ("Basic Qualifications for Engineer (Level 3)\n5 years of experience, or Master's degree plus 3 years of experience\n"
                "Basic Qualifications for Engineer (Level 4)\n8 years of experience, or Master's degree plus 6 years of experience", 3),
               ("5+ years of experience in emergency nursing\nLevel II Trauma Center\n2+ years of experience as a charge nurse", 5),
               ("With over 20 years of experience, Acme is a leading provider of home care.\nRequirements:\n2+ years of experience as a caregiver", 2),
               ("We have 15 years of experience in the industry. You need 3 years of experience in retail.", 3),
               ("Pay: $18/hr with 1 year of experience, $20/hr with 3+ years of experience\n2 years of experience in a warehouse", 2)):
    assert years_read(_t) == (_w if isinstance(_w, tuple) else (_w, 0)), (_t, years_read(_t), _w)
# the forms of the review of 23 Dec 2026 (see the note above _years_routes), each as the stored posting says it
for _t, _w in (("You Have:\n10+ years of experience managing Navy IT services\nNice If You Have:\n15+ years of experience leading Navy IT initiatives", 10),
               ("What we need to see:\n3+ years of experience in CUDA\nWays to stand out from the crowd:\n8+ years of experience in HPC", 3),
               ("3+ years of experience with wireless LAN controllers\nHS diploma or GED and 9+ years of experience with wireless networks, Associate’s degree "
                "and 7+ years of experience with wireless networks, or Bachelor’s degree and 3+ years of experience with wireless networks", 3),
               ("10 years with AS/AA; 8 years with BS/BA; 6 years with MS/MA; 3 years with PhD; 12 years of relevant experience with HS\n"
                "At least 3 years of related experience in support of a DoD program", 3),
               ("PhD with 2+ years, MS with 4+ years, or BS (or equivalent experience) with 8+ years of relevant experience in Computer Science\n"
                "5+ years of experience with C++", 5),
               ("Typically requires a University degree and a minimum of 10 years of experience or a minimum of 7 years of experience with an advanced degree\n"
                "Minimum of 7 years’ experience leading product development programs", 7),
               ("BA/BS Degree from an accredited institution OR an associate’s degree with 8+ years of experience; OR a high school diploma (or equivalent) with "
                "10+ years of relevant experience.\nMinimum of 4 years of previous Pharmaceutical Sales experience", 4),
               ("Bachelor's in Computer Science and 6+ years of relevant experience. With no degree, at least 10 years of relevant experience is required.", 6),
               ("Bachelor’s degree in engineering required or equivalency of 12+ years prior relevant work experience\nMinimum of 3–5 years of experience in supplier quality", 3),
               ("A bachelor's degree or 4+ years commensurate experience\n3+ years experience in operations", 3),
               ("5 years related work experience\nIn lieu of Bachelors degree AND 5 years related work experience listed above, High School/GED AND 9 years related "
                "work experience", 5),
               ("• High school diploma or equivalent • 2 years of experience; 1 year of Admitting experience preferred", 2),
               ("Join a growing U.S.-based company with 9 years of experience delivering custom glass.\nRequirements\n3+ years of experience in procurement", 3),
               ("Generally has 7+ years of experience in a related field.\nPreferred Qualifications\n10+ years industry sales experience\n5+ years experience with area customers", 7),
               ("Bachelor's degree with 7 years of experience in Project Management and business related activities or Master's degree with 4 years of experience", 4),
               ("Branch Operations Specialist Qualifications:\nMinimum of 5 years banking experience\nMinimum of 2 years supervisory experience\n"
                "Branch Operations Officer Qualifications:\nMinimum of 8 years banking experience", 5),
               ("Basic Qualifications Aeronautical Engineer:\nBachelor’s Degree in a STEM discipline and 2 years of related engineering experience\n"
                "Basic Qualifications Principal Aeronautical Engineer:\nBachelor’s Degree in a STEM discipline and 5 years of related engineering experience; "
                "OR a Master’s degree in a STEM discipline and 3 years of related engineering experience.", 2),
               ("BASIC QUALIFICATIONS:\nBachelor’s degree; or 4+ years of professional experience in a sales, marketing or customer success function in lieu "
                "of a degree\n2+ years of people management experience", 2),
               ("Associate degree and 2+ years of experience preferred OR 4+ years of relevant experience.", (0, 2)),
               ("Bachelor’s Degree in a quantitative field (Statistics, Economics, Operations Research, Analytics, Mathematics, Computer Science or a related "
                "quantitative field) plus at least 7 years of experience performing data analytics, or currently has, or is in the process of obtaining a "
                "Master’s Degree plus at least 5 years of experience performing data analytics\nAt least 5 years of experience performing data analysis work", 5)):
    assert years_read(_t) == (_w if isinstance(_w, tuple) else (_w, 0)), (_t, years_read(_t), _w)
# one figure, read by its words, and the figure only preferred (23 Dec 2026; each from a stored posting)
for _t, _w in (("1 or more years minimum experience working in a customer or patient facing role is helpful", (0, 1)), ("2-4 years’ experience in kitchen operations (preferred).", (0, 2)),
               ("New grad or less than one year RN work experience", (0, 0)), ("Entry-level candidate with up to 1 year of experience", (0, 0)), ("0-2 years of experience", (0, 0)),
               ("With over 20 years of experience providing the best logistics solutions, Charger Logistics has transformed itself", (0, 0)),
               ("High School diploma and/or 1+ years of relevant experience", (0, 0)), ("Bachelor's degree or 4+ years of related experience", (0, 0)),
               ("Required Experience, Knowledge and Skills\n1+ years of relevant sales experience; preferably selling SaaS products", (1, 0)),
               ("Preferred Skills\nPositions at this level typically require a college degree, with 2+ years of relevant professional experience.", (2, 0)),
               ("Experience 4 years related work experience May consider higher education completed in lieu of minimum requirements", (4, 0)),
               ("Preferred\nExperience Requirement: 2 years of experience as an attorney at law", (2, 0)),
               ("Requirements & Desired Competencies:\nBachelor’s Degree with 3+ years of relevant quality systems experience", (3, 0)),
               ("Demonstrated interest in U.S. military issues (preferred)\nA Ph.D. and 10+ years experience in politics", (10, 0)),
               ("Experience: 4+ years of experience in compliance (experience with digital assets is a plus).", (4, 0)), ("2 years of experience (preferred, not required)", (0, 2)),
               ("PREFERRED QUALIFICATION & EXPERIENCE (NOT REQUIRED)\n1 year of experience in customer service", (0, 1)), ("We want 5+ years of experience in sales", (5, 0)),
               ("Ideal candidate has 5+ years of agency experience and has directly managed budgets of $100,000+ in monthly ad spend", (5, 0)),
               ("$1,500 Sign-On Bonus, must have 1 year of relevant experience", (1, 0)), ("you have at least 1 year of combined internship or professional experience", (1, 0))):
    assert years_read(_t) == _w, (_t, years_read(_t), _w)
for _l, _w in (("Basic Qualifications Senior Customer Success Manager", True), ("the minimum requirements for the Senior Engineering Specialist:", True),
               ("Requirements for the role of Senior Engineer:", False), ("Required Qualifications:", False), ("Basic Qualifications for the role", False),
               ("Required Qualifications Preferred Senior skills", False)):
    assert _years_level(_l) == _w, (_l, _w)                   # level headings of the review of 23 Dec 2026, and generic ones that are not


for _t, _w in (("Two (2) years of experience", 2), ("2 (two) years experience", 2), ("five to seven years of experience", 5), ("5 or more years of experience", 5), ("8+ yrs of relevant experience", 8),
               ("5+ years in sales engineering", 5), ("at least 3 years working with children", 3), ("Two (2) years of Critical Care or Emergency Department experience", 2),
               ("Voted the best place to work 4 years in a row, with some experience", 0), ("over 40 years in business", 0), ("Must be 18 years of age and have some driving experience", 0),
               ("over the past 5 years in the industry", 0), ("a four-year college", 0),
               ("BS degree in a technical discipline with 8-10 years of experience in Quality Assurance\nAn associate degree and 10-12 years of practical experience\n"
                "A high school diploma with at least 16 years of professional experience", 8),
               ("Required: Bachelor's degree in engineering and a minimum of 7 years of experience\nPreferred: Master's degree in engineering and a minimum of 5 years of experience", 7),
               ("Must have a High School Diploma or equivalent plus at least 7 years of relevant experience. We will also accept a Bachelors or Associates Degree in a scientific "
                "discipline with 3+ years of experience, or a Master’s in STEM with 1+ years of experience.", 1),
               ("Preferred Qualifications:\n5+ years in IT support or systems administration, including at least 3 years administering Microsoft Intune", (0, 5)),
               ("Preferred Qualifications:\n5+ years of progressive accounting experience, with at least 2 years in a supervisory role", (0, 5)),
               ("3+ years deploying robotic systems and automation equipment", 3), ("Family owned, 40 years running, and a place to gain experience", 0),
               ("To be considered for this position, you must have 2 years of experience in primary care\nMinimum 1 year of work experience in a public contact job", 2)):
    assert years_read(_t) == (_w if isinstance(_w, tuple) else (_w, 0)), (_t, years_read(_t), _w)


# >>> not rules (23 Dec 2026: the records stored before the new reading of years and of "Clinical trials", mended from the text they hold)
# A posting that has not changed keeps its record, and the boards whose list gives no text (detail_board: Paylocity, Breezy, BambooHR and
# the others) never parse it again: the Clinical Site Supervisor would keep "1+ years" and "Clinical trials" for as long as it is open. While
# a record holds its text (DESC_SINCE) both are read again from it, by main()'s reuse() for the record kept and by the build (build.sift) for
# the pages. Only what the old reading gave on the same text changes: years equal to its lowest figure, and the skill where the text has one of
# the words only the old rule took ("clinical operations", "clinical development", "Veeva").
TRIAL_LOOSE = re.compile(r"\bclinical (?:development|operations)\b|\bveeva\b", re.I)
_YR_ROUGH = re.compile(r"\d(?:[\s+\-–\d]|to|<[^>]{0,12}>){0,8}years?\b", re.I)    # "N years" in HTML, tags anywhere in it ("4-7</strong>+ Years"; mend_read)
# a figure of years in any of the forms years_text() reads, not "18 years" (of age), for a record that holds no years
_YR_SOME = re.compile(r"(?<![\d.$,/-])(?!1[89]\b|21\b)(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen)\b(?:[\s+()\-–\d]|to|or|more|greater|plus|one|two|three|four|five|"
                      r"six|seven|eight|nine|ten|&nbsp;|<[^>]{0,12}>){0,12}$", re.I)
_YR_WORD, _YR_EXP = re.compile(r"(?:years?|yrs?)\b"), re.compile(r"(?:years?|yrs?)\b[^<\n]{0,40}\bexp\b")


def _names_years(desc):
    """True when the HTML of a posting names a number of years and experience: a cheap look before its text is made."""
    low = desc.lower()
    return ("experience" in low or _YR_EXP.search(low) is not None) and any(_YR_SOME.search(low, max(0, m.start() - 40), m.start()) for m in _YR_WORD.finditer(low))


_TRIALS = next(s_ for s_ in _SKILL_M if s_.name == "Clinical trials")


# the ages a posting asks for: "Must be at least 18 years old" above "Previous warehouse experience is a plus" was read as 18 years of experience
AGE_YEARS = re.compile(r"\b(?:1[4-9]|2[0-5])\s?\+?\s?(?:\(?[\w-]+\)?\s?)?years?['’]?\s+(?:of age|old|or older|and older|and up|or over|or above|age)\b"
                       r"|\b(?:must be|you(?:['’]re| are)|be|are|minimum age(?: of| is|:)?|aged?|at least|age requirement:?|over)\s+(?:at least |a minimum of |minimum of |minimum |over |the age of |age )?(?:1[4-9]|2[0-5])\s?\+?\s?(?:\(\w+\)\s?)?years?\b(?=\s*(?:\n|[.;,!)]|$))|\b(?:must be|minimum age(?: of| is|:)?)\s+(?:at least |a minimum of |over )?(?:1[4-9]|2[0-5])\s?\+?\s?years?\b(?!\s+(?:of\s+)?(?:\w+\s+){0,2}experience)",re.I)
# What else the reading of years took wrong, found by a second reader in 130 postings read blind (24 Dec 2026), put right in the text before it is read:
# two items on one line parted by a bullet ("GED preferred.• Minimum 3 years carpentry experience"); "a related field (preferred) with 3 years"; an aside
# about something else ("1-3 years operating CNC machinery (Waterjet experience preferred)"); "5+years"; and the two fields of one hiring form
# ("Minimum Years of Work Experience: 3 / Preferred Years of Work Experience: 5"), which hold the figure alone
_YP_ASIDE = re.compile(r"\(([^()]*)\)(?=(\s+(?:with|and)\s)?)", re.I)
_YP_ASIDE_Y, _YP_ASIDE_P = re.compile(r"\b(?:years?|yrs?)\b", re.I), re.compile(r"\s\S*?\b(?:preferred|a plus|desired)\b", re.I)


def _yp_aside(m):
    """A bracket that names a preference and no years goes: "a degree (Engineering preferred)"; "(preferred)" only before "with" or "and"."""
    in_ = m.group(1)
    return " " if (in_.strip().lower() == "preferred" and m.group(2) or _YP_ASIDE_P.search(in_.lstrip()) and not _YP_ASIDE_Y.search(in_)) else m.group(0)


_YP_FIELD = re.compile(r"\b(minimum|preferred) years of (?:work )?experience\s*:?\s*\n?\s*(\d{1,2})\+?\s*(?:\n|$)", re.I)
_YP_GLUED = re.compile(r"\b(\d{1,2}\+)(?=years?\b)", re.I)
_YP_BACK = re.compile(r"\b(\d{1,2}\+?\s+years?)(?=\s+(?!of\s+age|ago)[^\n.;:]{0,80}\bbackground\b(?!\s+(?:check|screen|investig|report|verif)))(?![^\n.;:]{0,80}experience)", re.I)      # "5+ years consulting background"
# "Two years of experience in programming development and implementation preferred": the word stands too far from the figure for the reading's own rule
_YP_FAR = re.compile(r"^(?P<l>[^\n]{0,60}?)(?P<y>\b(?:\d{1,2}|one|two|three|four|five|six|seven|eight|ten)\+?(?:\s?\(\d+\))?(?:\s?(?:-|–|to|or)\s?(?:\d{1,2}|more)\+?)?\s+years?\b(?:[^\n,;()•:.]|\.(?!\s)){40,160}?\bpreferred)(?=\W*$)", re.I | re.M)
# Four more, from a second blind reading of 160 postings (24 Dec 2026): the same wish with a list inside ("5 years of experience in marine construction, carpentry,
# or ship repair trade preferred"); "Option 1: ... 2 years / Option 2: 4 years" are two ways in; years a degree "may be substituted for"; and the other ways in
# that follow "The right candidate could also have a different combination, such as"
_YP_LIST = re.compile(r"^\W*(?=(?:\d{1,2}|one|two|three|four|five|six|seven|eight|ten)\b)(?![^\n]*\b(?:required|must|mandatory|essential|minimum|at least)\b)(?=[^\n.;:]{40,220}?(?:,[^\n,.;:]{2,60}){0,6},\s+(?:or|and)\s+(?![^\n]*\b(?:experience|degree|knowledge|certif\w*|licen[sc]e\w*|skills?|ability)\b)[^\n,.;:]{3,60}\bpreferred\W*$|[^\n.;:]{10,160}?\bin an? [^\n,.;:]{3,40}(?:,[^\n,.;:]{3,40}){2,5}\s(?:environment|setting|industry)\s+preferred\W*$)", re.I | re.M)
_YP_OPT = re.compile(r"(?<![ \t.;])[ \t.;]*\n[ \t]*option (?:[2-5]|two|three|b|c)\b[ \t]*[:.)–-]?[ \t]*", re.I)
_YP_SUBST = re.compile(r"(?<!not be )(?<!not )(?<!never be )(?<!never )\b(?:substitut\w+|exchanged?)\s+(?:for|as)\s+(?:up to |a maximum of |the |one of |each of )*(?:\w+ ?\()?\d{1,2}\)? ?\+?\s*years?\b", re.I)
_YP_ELSE = re.compile(r"\b(?:right|ideal) candidate (?:could|may|might|can) also have a different combination\b(?:[^\n.;]|\.(?!\s))*", re.I)


# "Minimum 10 years of experience in design, preferably in EPC settings": the ten are asked; "commercial construction ($10M+)": no figure of years;
# "backed by over 15 years of industry experience": the firm's; "degree preferred2+ years" (a lost line break); "What Makes You Stand Out" heads wishes,
# and a long heading ("You will be successful in this role if you have:") ends the wishes before it
_YP_EASE = re.compile(r"(\byears?\b[^\n.;]{0,140}\bexperience\b[^\n.;(]{0,140}?),?\s*\(?\bpreferably (?:in|with|at|as|within|on|from|for)\b[^\n.;)]*\)?", re.I)
_YP_MONEY = re.compile(r"(?<!\s)\s*\((?![^()\n]*\byears?\b)[^()\n]{0,24}[$€£]\s?\d[^()\n]{0,24}\)")
_YP_FIRM = re.compile(r"\bbacked by (?:over |more than |nearly |almost |our )*\d{1,3}\+? years[^\n.,;]*", re.I)
_YP_STUCK = re.compile(r"\b(preferred|required)(?=\d{1,2}\+? ?(?:years|yrs))", re.I)
_YP_STAND = re.compile(r"(?m)^[ \t]*what (?:makes|sets|helps) you (?:stand out|shine|apart)[ \t:!?.]*$", re.I)
_YP_HEAD = re.compile(r"(?m)^(?=[^\n]{30,120}:[ \t]*$)(?!.*(?:\d|prefer|desir|bonus|nice to|plus|ideal|stand out|apart|optional|asset))[ \t]*(?=\S+(?:[ \t]+\S+){8,15}[ \t]*$)[^\n]*\b(?:you|role|must|requirements?|qualif\w+)\b[^\n]*:[ \t]*$", re.I)


# A heading over a list, not an item such as "A degree is not required" or an invitation to apply.
_YP_WISH = re.compile(
    r"^[ \t•*·▪–-]*(?:"
    r"(?:[^\n.:;!?$\d]{0,65}\b(?:things|items|qualifications|skills|experiences|extras|following|these|what) (?:that |which )?(?:are |is )?)?"
    r"(?:not|aren['’]t|isn['’]t) required(?:,? (?:but|though)[^\n.:;!?$\d]{1,55})?"
    r"|(?:highly |strongly )?(?:recommended|preferred|desired),? (?:but )?not required"
    r"|(?:(?:it|what|these|the following|things that) (?:would|will) be|would be|it['’]d be) great(?: (?:if you(?: also)?(?: have| had| bring)?|to (?:see|have)))?"
    r"|(?:what )?we(?:['’]d| would) (?:also )?love(?: to see| to have| for you to have| (?:it )?if you(?: also)?(?: have| had)?| to see (?:from you|you (?:have|bring)))?"
    r"|(?:(?:(?:it|this) (?:will|would) be )?(?:an? )?(?:added )?bonus(?: points)?|extra points)(?: for| if(?: you(?: also)?(?: have| bring| had)?)?)?"
    r")[ \t:!?.]*$", re.I | re.M)


# 24 Dec 2026, a second reader on 178 stored postings: RTX's "Security Clearance Status:" / "Not Required" made everything below it preferred, "5+ years"
# under "Qualifications You Must Have" too: the bare words are a heading only with a colon of their own. And "We'd love to see" over the one list of
# what the person brings (Vena, Dexory, DataDome) is that posting's list of requirements: preferred only beside another heading that asks.
_YP_BARE = re.compile(r"\W*(?:not|aren['’]t|isn['’]t) required[ \t!?.]*", re.I)
_YP_KIND = re.compile(r"\bgreat\b|\blove\b", re.I)
_YP_ASKED = re.compile(r"^[ \t•*·▪–-]*(?!.*(?:prefer|desir|bonus|nice|plus|optional|love|great))(?:[\w&/,'’-]+[ \t]+){0,4}?(?:requirements?|requires?|required|qualifications?|must[- ]haves?|"
                       r"must have|criteria|skills|who you are|about you|your (?:profile|background|experience)|what you(?:['’]ll| will| should)? (?:need|bring|have)|you(?:['’]ll| will)? (?:have|bring|need)|"
                       r"looking for)\b[^\n.!;\d]{0,45}$", re.I | re.M)
# "Experience: 5+ years", "Work experience required - 3 to 5 years": the label first
_YP_LABEL = re.compile(r"^([ \t•*·▪–-]*(?:(?:minimum|required|relevant|related|work|professional|job|industry|total)[ \t]+){0,3}experience(?:[ \t]+(?:required|needed|level))?[ \t]*(?::|[–—-])[ \t]*)"
                       r"((?:minimum(?:[ \t]+of)?|at least|min\.?)[ \t]+)?(\d{1,2}[ \t]?\+?(?:[ \t]?(?:-|–|to)[ \t]?\d{1,2}[ \t]?\+?)?[ \t]?(?:years?|yrs?\.?))(?=[ \t]*(?:$|required|minimum|\())", re.I | re.M)


def _yp_wish(m, alone):
    if _YP_BARE.fullmatch(m[0]): return m[0]
    return "Requirements:" if alone and _YP_KIND.search(m[0]) else "Preferred qualifications:"


# 24 Dec 2026, a visitor's walk: "Three or more years of ... experience.<br>Bachelor's degree. Seven or more years of ... experience may be accepted in lieu of the
# degree." showed 7+ years; and "4-7 years exp in ..." showed none
_YP_LIEU = re.compile(r"(?i)(?<![\w$.,-])(?:an? (?:additional|minimum of) )?(?:\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fifteen)\b(?:(?!\byears?\b)[^.;\n]){0,60}\byears?\b(?:(?!\byears?\b|(?:\bor (?:an?|other)|(?:\bor |\()(?:additional|any|relevant|equivalent|related|comparable)) \w+)(?:\([^()\n]{0,60}\)|[^.;\n()])){0,140}\b(?:may|can|could|will|might|would)\s+(?:also\s+)?(?:be\s+)?(?:accepted|considered|substituted?|used|count|taken)\b[^.;\n]{0,40}?\b(?:in lieu of|in place of|instead of|as a substitute for|for)\b[^.;\n]{0,40}\bdegree\b(?:\s+for a total of [^.;\n]{0,30}\byears?\b(?: of experience)?)?")
_YP_EXP = re.compile(r"(?i)(\d\s?\+?\s?(?:years?|yrs?)[’']?\s+(?:of\s+)?(?:[\w/&-]+\s+){0,3}?)exp\b(?!\w|\.?\s*(?:date|level|\d))")


def years_prep(text, wishes=True):
    """The posting's plain text as years_read is given it: see the notes above."""
    low = (text or "").lower()
    if "year" not in low and "yr" not in low: return text or ""
    t = _YP_STUCK.sub(r"\1\n", _YP_MONEY.sub("", _YP_FIRM.sub("backed by many of them", AGE_YEARS.sub(" ", text))))
    if wishes and _YP_WISH.search(t):
        alone = not _YP_ASKED.search(t)
        t = _YP_WISH.sub(lambda m: _yp_wish(m, alone), t)
    if "experience" in low: t = _YP_LABEL.sub(lambda m: f"{m[1]}{m[2] or ''}{m[3]} of experience", t)
    t = _YP_HEAD.sub("Requirements:", _YP_STAND.sub("Preferred qualifications", t))
    t = _YP_BACK.sub(r"\1 experience", _YP_GLUED.sub(r"\1 ", re.sub(r"(?<![ \t])[ \t]*•[ \t]*(?=\S)", "\n", t)))
    if " exp" in low: t = _YP_EXP.sub(r"\1experience", t)
    if "degree" in low and ("lieu" in low or "accepted" in low or "substitut" in low or "in place of" in low): t = _YP_LIEU.sub(" ", t)
    if "preferably" in low: t = _YP_EASE.sub(r"\1", t)
    if "option " in low: t = _YP_OPT.sub(" or ", t)
    if "substitut" in low or "exchange" in low: t = _YP_SUBST.sub("substituted for some of it", t)
    if "different combination" in low: t = _YP_ELSE.sub("", t)
    t = _YP_FIELD.sub(lambda m: f"Requirements:\nMinimum of {m[2]} years of experience is required.\n" if m[1].lower() == "minimum" else f"\n{m[2]} years of experience preferred\n", t)
    if "preferred" not in low and "plus" not in low and "desired" not in low: return t
    t = _YP_LIST.sub("Preferred: ", _YP_ASIDE.sub(_yp_aside, t))
    return _YP_FAR.sub(lambda m: m[0] if re.search(r"required|\bmust\b|minimum|at least|degree|licen[sc]e|certif", m[0], re.I) else f'{m["l"]}Preferred: {m["y"]}', t)



def mend_read(rec):
    """A stored record's years of experience and its "Clinical trials" skill, read again from the text it holds (see above). Returns the
    names of the fields it changed."""
    desc, got, text = rec.get("desc") or "", [], None
    if not desc: return got
    # ... and what is only preferred told apart from what is asked (years_read), one figure too: only a figure the stored text itself holds is
    # read again, as the years of some boards come from a field beside the text
    if rec.get("years") and _YR_ROUGH.search(desc) or _names_years(desc):
        raw = strip_html(desc); text = years_prep(raw)
        figs_of = lambda t_: [int(m.group(1)) for x_ in (t_, years_text(t_)) for m in YEARS_RX.finditer(x_) if 0 < int(m.group(1)) <= 20]
        figs = figs_of(text)
        # ... or the figure was read before the text was put in order: "Must be 18 years old. Experience required" is no 18 years of experience
        if figs and (not rec.get("years") or rec["years"] == min(figs)) or rec.get("years") and text != raw and rec["years"] in (min(figs_of(raw), default=0), years_read(raw)[0]):
            y_, p_ = years_read(text)
            if y_ != (rec.get("years") or 0): rec["years"] = y_; got.append("years")
            if p_ != (rec.get("years_pref") or 0):
                rec["years_pref"] = p_
                if not p_: del rec["years_pref"]
                if "years" not in got: got.append("years")
    tags = rec.get("tags") or []
    if "Clinical trials" in tags:
        blob = work_text(f"{rec.get('title') or ''}\n{strip_html(desc) if text is None else text}")
        if TRIAL_LOOSE.search(blob) and not _TRIALS.found(blob, blob.lower()):
            rec["tags"] = [t_ for t_ in tags if t_ != "Clinical trials"]; got.append("tags")
    return got


# The skills whose rules changed on 23 Dec 2026 (NEAR, and a rival's product no longer counts), read again in the records that no reading parses
# again: from the text a record holds; without one (14 days after posting) from its title, its first lines and its other skills, and then only
# the words that mean something else as a rule ("Rails" beside "Ruby" stays, "Rails" on a cleaner's job goes). "tv" says it is done.
TAGS_AGAIN = frozenset(NEAR) | {"SAP"} | frozenset(
    "Ethereum|PMP|CISSP|CISM|Security+|Six Sigma certification|CCNA|CompTIA A+|ACCA|CCSK|PE license|OSCP|CAMS|CIPP|CKA|SHRM certification|Scrum Master certification|XGBoost|Trino|Hightouch|Pendo|Matplotlib|"
    "TimescaleDB|Druid|Observability|Istio|RabbitMQ|Loki|Nginx|OpenShift|PagerDuty|Jamf|Intune|FedRAMP|Metasploit|Postman|pytest|JUnit|Lottie|PRDs|Zapier|MS Project|Visio|Miro|6sense|Highspot|Product marketing|"
    "Contentful|AppsFlyer|Customer.io|Semrush|Hootsuite|Gainsight|SAP S/4HANA|Treasury|Coupa|Concur|Adaptive Planning|Carta|Avalara|BlackLine|Sage Intacct|OneStream|LinkedIn Recruiter|Deel|UKG|BambooHR|KYC|MiCA|"
    "CFTC|Crypto custody|On-chain analytics|Arbitrum|Hardware interfaces|PCB design|Operating systems|RF engineering|Compilers|AUTOSAR|GPU programming|CAN bus|Cadence|Siemens NX|ISO 9001|NFPA 70E|SCADA|CFD|Revit|"
    "Last-mile delivery|Composites|Creo|Onshape|Articulate 360|"
    "REST APIs|Speech AI|Help desk|CSAT|Month-end close|Employment law|Control systems|Storage systems|CNC machining|Medicare and Medicaid|Clinical trials|FP&A".split("|"))
# without the text: a skill that the old rule gave mostly by another meaning ("fluent" English, CASP+, Earned Value Management, LoRA) stays
# only beside one of these skills or words
_CHAIN = r"\b(?:web3|blockchain|solidity|solana|smart contracts?|defi|crypto\w*|bitcoin|tokenomics|staking|wallets?|rollups|on-chain|stablecoins?|digital assets?|ethereum|l2|protocol)\b"
TAG_BESIDE = {"Rails": r"\b(?:ruby|sidekiq|rspec|rails (?:developer|engineer))\b", "PRDs": r"\bproduct (?:manage\w+|owners?|lead|director|operations|strategy|roadmap\w*)\b|\b(?:head|director|vp|chief) (?:of )?product\b|\broadmap",
              "Metasploit": r"\b(?:penetration|pen-?test\w*|red[- ]team\w*|offensive|burp suite|oscp|kali|exploit\w*|metasploit)\b", "CCSK": r"\bcloud security\b",
              "Ethereum": _CHAIN, "MiCA": _CHAIN, "Arbitrum": _CHAIN, "Crypto custody": _CHAIN, "CFD": r"\b(?:cfd|fea|ansys|cad|solidworks|matlab|simulink|aerodynamic\w*|thermal|fluids?|combustion|propulsion|simulation|gd&t|catia|creo)\b",
              "Compilers": r"\b(?:compilers?|c\+\+|c|rust|linux|embedded linux|firmware|gpu programming|computer architecture|rtos)\b", "SCADA": r"\b(?:scada|plc|industrial automation|controls?|automation|electrical|hmi|instrumentation)\b",
              "RF engineering": r"\b(?:rf|antennas?|wireless|radio|radar|microwave|fpga|analog design|dsp|pcb design|firmware|hardware|embedded|microcontrollers|test equipment|wi-fi|lidar)\b",
              "PCB design": r"\b(?:pcb|hardware|electrical|electronics?|firmware|fpga|analog design|embedded|microcontrollers|circuits?|soldering|test equipment|rf engineering|hardware interfaces)\b",
              "ELK stack": r"\b(?:kibana|elastic\w*|splunk|grafana|prometheus|datadog|kubernetes|docker|linux|terraform|devops|sre|observability|aws|azure|siem|java|python)\b",
              "EDR": r"\b(?:security|cyber\w*|siem|soc|infosec|threat\w*|endpoints?|firewalls?|intune|active directory|help ?desk|it support|systems? administrator|network\w*)\b",
              "Mechanical assembly": r"\b(?:assembl\w*|fabricat\w*|manufactur\w*|production|millwright|machinist|mechanical|cnc machining|blueprints?|soldering|gd&t)\b",
              "Concur": r"\b(?:expenses?|travel|accounts payable|accounting|executive assistant|administrative|finance|erp|quickbooks|netsuite|assistant)\b"}
_BESIDE = {k: re.compile(v, re.I) for k, v in TAG_BESIDE.items()}
_BY_NAME = {s_.name: s_ for s_ in _SKILL_M}
assert all(t_ in _BY_NAME for t_ in TAGS_AGAIN), [t_ for t_ in TAGS_AGAIN if t_ not in _BY_NAME]
TAGS_V = hashlib.md5(repr([(n_, r_) for n_, r_ in SKILLS if n_ in TAGS_AGAIN] + [(k, v.near.pattern, v.no and v.no.pattern, v.sure and v.sure.pattern) for k, v in NEAR.items()]
                          + sorted(TAG_BESIDE.items())).encode()).hexdigest()[:4]


_BROKEN = re.compile(r"(?!,\s*(?:you|the|we|your)\b)\W*[a-z]+\b")      # ", you will lead ..." is whole once its comma goes (whole_start)


def mend_lead(rec):
    """A stored record whose opening lines begin inside a sentence ("is filled. To be in consideration ...") takes them again from the text it
    holds (role_from, 23 Dec 2026); one that holds no text loses the rest of the broken sentence when enough stands after it."""
    x = rec.get("excerpt") or ""
    if not _BROKEN.match(x): return 0
    new = excerpt(strip_html(rec["desc"])) if rec.get("desc") else ""
    if not new or _BROKEN.match(new):
        m = re.search(r"[.!?]\s+(?=[\"“(]?[A-Z✨])", new or x)
        new = (new or x)[m.end():] if m and len(new or x) - m.end() >= 160 else new or x
    if new == x: return 0
    rec["excerpt"] = new
    return 1


_r = {"excerpt": "is filled. To be in consideration for multiple roles, apply to each one. " + "You will train models. " * 9}
assert mend_lead(_r) == 1 and _r["excerpt"].startswith("To be in consideration") and mend_lead(_r) == 0
assert mend_lead({"excerpt": ", you will own the close. " + "You will also train models. " * 9}) == 0 and mend_lead({"excerpt": "iOS and Android. " + "You train. " * 20}) == 0
assert mend_lead({"excerpt": "will support budgeting"}) == 0 and mend_lead({"excerpt": "You will lead"}) == 0 and mend_lead({}) == 0


def mend_tags(rec):
    """The skills of a stored record whose rules changed since it was read, asked again (see above). Returns how many it dropped."""
    tags = rec.get("tags") or []
    if rec.get("tv") == TAGS_V: return 0
    ask = [t_ for t_ in tags if t_ in TAGS_AGAIN]
    if not ask: return 0
    title, desc = rec.get("title") or "", rec.get("desc") or ""
    text = strip_html(desc) if desc else ""
    drop = set()
    if text:
        blob = work_text(f"{title}\n{text}"); tl, bl = title.lower(), blob.lower()
        cut = len(text) > 10500                            # clean_html cuts a long posting: a skill named below the cut is not in the text held
        for t_ in ask:
            s_ = _BY_NAME[t_]
            if not names_skill(s_, title, tl, blob, bl) and not (cut and not s_.found(blob, bl)): drop.add(t_)
    else:
        for t_ in ask:
            others = f"{title}. {', '.join(x for x in tags if x != t_)}. {rec.get('excerpt') or ''}"
            if t_ in _BESIDE:
                if not _BESIDE[t_].search(others): drop.add(t_)
            elif t_ in NEAR:
                word = "dialectical" if t_ == "dbt" and CLINICAL_TITLE.search(title) else ""
                blob = f"{t_}, {others} {word}"
                if not really(_BY_NAME[t_], title, blob, blob.lower()): drop.add(t_)
    if drop: rec["tags"] = [t_ for t_ in tags if t_ not in drop]
    if any(t_ in TAGS_AGAIN for t_ in rec["tags"]): rec["tv"] = TAGS_V
    else: rec.pop("tv", None)
    return len(drop)


_r = {"title": "Clinical Site Supervisor", "years": 1, "tags": ["Driver's license", "Clinical trials", "EHR"],
      "desc": "<p>Responsible for analyzing staffing patterns and partnering with Clinical Operations Manager to evaluate and select talent.</p><p>Requirements</p>"
              "<p><strong>BASIC QUALIFICATIONS</strong></p><ul><li>3+ years of healthcare experience</li><li>1+ year of experience using electronic medical records "
              "software</li></ul><p><strong>PREFERRED QUALIFICATIONS</strong></p><ul><li>1+ year of clinical supervisory experience</li></ul>"}
assert mend_read(_r) == ["years", "tags"] and _r["years"] == 3 and _r["tags"] == ["Driver's license", "EHR"], _r
assert mend_read(_r) == []                                    # read again: nothing more to change
_r = {"title": "Embedded Engineer", "years": 2, "tags": [], "desc": "<ul><li><strong>4-7</strong>+ Years of Hands-on embedded experience</li><li>2+ years of "
      "experience with RTOS</li></ul>"}                          # a tag inside the figure still passes the HTML check of mend_read
assert mend_read(_r) == ["years"] and _r["years"] == 4, _r
_r = {"title": "Clinical Research Coordinator", "years": 3, "tags": ["Clinical trials"],        # already read the new way, and a real trial job
      "desc": "<ul><li>2+ years of experience required; 3+ years of clinical research experience at a site</li><li>Report to the Clinical Operations Manager</li></ul>"}
assert mend_read(_r) == [] and _r["years"] == 3 and _r["tags"] == ["Clinical trials"], _r
_r = {"title": "Registered Nurse", "years": 0, "tags": [], "desc": "<ul><li>Two (2) years of Critical Care or Emergency Department experience</li><li>Must be 18 years old</li></ul>"}
assert mend_read(_r) == ["years"] and _r["years"] == 2 and mend_read(_r) == [], _r
_r = {"title": "Phlebotomist", "years": 1, "tags": [], "desc": "<ul><li>1 or more years minimum experience working in a customer facing role is helpful</li></ul>"}
assert mend_read(_r) == ["years"] and _r["years"] == 0 and _r["years_pref"] == 1 and mend_read(_r) == [], _r      # preferred, not asked
_r = {"title": "Dispatcher", "years": 20, "tags": [], "desc": "<p>With over 20 years of experience providing the best logistics, Charger Logistics has transformed itself.</p>"}
assert mend_read(_r) == ["years"] and _r["years"] == 0 and "years_pref" not in _r and mend_read(_r) == [], _r     # the firm's years
_r = {"title": "Driver", "years": 0, "tags": [], "desc": "<p>Must be 21 years of age and have driving experience</p>"}
assert mend_read(_r) == [] and _r["years"] == 0, _r
assert mend_read({"title": "Clinical Operations Manager", "years": 1, "tags": ["Clinical trials"], "desc": ""}) == []      # no text held: kept
del _r
# The last day to apply, where the posting's text names one ("closes": an ISO day; 23 Dec 2026). The markup of a job page said "30 days from
# today" for every job, and an internship's page did not say that its applications close on Friday. Only a day the employer ties to applying or
# to the posting counts: not the day a review begins or a bonus ends, nor "accepted at least until" (the least, not the last). A date is found
# first (a year is in every one read) and the words before it are read then: one pattern for both took seconds on a long text.
_MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
CLOSE_DAY = re.compile(rf"\b(?:(?P<m1>{_MON})\.? {{1,2}}(?P<d1>\d{{1,2}})(?:st|nd|rd|th)?,? {{1,2}}(?P<y1>20\d\d)|(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?[ -](?:of )?(?P<m2>{_MON})\.?,?[ -](?P<y2>20\d\d)"
                       r"|(?P<y3>20\d\d)-(?P<m3>\d\d)-(?P<d3>\d\d)|(?P<a4>\d{1,2})(?P<s4>[/.-])(?P<b4>\d{1,2})(?P=s4)(?P<y4>20\d\d|\d\d))(?![\d/])", re.I)
_WHAT = r"\b(?:appl(?:y|ying|ications?|icants?)|posting|posted|vacancy|advert\w*|requisition|job|position|role|opening|resumes?|submissions?|materials|candidates|window)\b"
CLOSE_WORDS = re.compile(
    rf"(?:{_WHAT}[^.;•\d]{{0,60}}\b(?:clos(?:e|es|ing|ure)|deadline|due|expir(?:es?|ation|y)|unpost\w*|end(?:s|ing)? date|ends?)\b[^.;•\d]{{0,40}}"                      # "Applications close on", "Job Posting End Date:"
    r"|\b(?:closing date|close date|closes? on|unposting date|deadline to apply|deadline for appl\w+|last (?:date|day) to apply)\b[^.;•\d]{0,60}"
    r"|\b(?:apply|applications?|resumes?|materials|submissions?|posted|posting|position|vacancy|role)\b[^.;•\d]{0,70}\b(?:by|until|through|thru|before|no later than|not later than|past)\b[^.;•\d]{0,28})$", re.I)
CLOSE_FROM = re.compile(r"\b(?:posting|application|advertis\w+) (?:dates?(?: range)?|period|window)\s*[:\-–]?\s*(?:is\s+|from\s+)?$", re.I)      # "Posting Dates: November 17, 2026 - December 2, 2026"
_NOT_LAST = re.compile(r"at least|\bafter\W*$|\breview|\bbeg[ia]n|\bstart|\bbonus|\boffers?\b|\binternal\b|\bpriority|preferred deadline|\bvisa\b|\benrol|\bbenefits?\b|scholarship|graduat|degree|\bcomplet|licens|certif|hired|original posting|"
                       r"\bholiday|offices? (?:is|are|will)|\binterview|training|\bcontract\b|\bterm\b|assignment|project|funding|\bfunded|eligib|born|orientation|onboard|vaccin|valid|event|open house|previous|\bconsideration|\bfill(?:ed)? (?:by|date)|\bintends? to fill|filled by|\b(?:position|job|role|assignment|employment) (?:has|with) an? (?:\w+ )?end date|anticipated end date|\b(?:position|job|role|employment|contract) ends?\b|date posted|posted on|posting date\W*$", re.I)
# "...by 12/05/2026 will be given priority consideration", "...is January 20, 2027; however, applications may be considered after this date"
_LAST_FIRST = re.compile(r"\W{0,3}[^.\n]{0,60}?\b(?:priority|first|full|preferential|guaranteed)\s+(?:consideration|review)", re.I)
_LAST_LATE = re.compile(r"(?=[^\n]{0,60}\b(?:applications?|applicants|candidates|submissions?|resumes?|those)\b)(?=[^\n]*\b(?:consider|accept|review|welcom|encourag|process|receiv)\w*)"
                        r"(?![^\n]*\b(?:contacted|notified|informed|review(?:ed|ing)?|select(?:ed|ing)?) (?:shortly |soon )?(?:after|past|beyond) )[^\n]{0,90}?\b(?:after|past|beyond) (?:this|that|the) (?:date|deadline|day)\b", re.I)
_LAST_NONE = re.compile(r"\b(?:no|not|cannot|can['’]t|won['’]t|never|reject\w*|declin\w*|disregard\w*|exclud\w*|ineligible)\b(?! (?:(?:yet|been|be) )*(?:filled|found|selected))", re.I)


def last_soft(said):
    """The words after a named day (up to 170 characters) make it no last day: first consideration only, or later applications are still read.
    "No applications will be accepted after this date" keeps it."""
    return bool(_LAST_FIRST.match(said) or any(_LAST_LATE.match(s_) and not _LAST_NONE.search(s_) for s_ in re.split(r"\n|[.;!]\s+", said)))


# 02/12/2027 is 12 February where the place or the text is of the United States; elsewhere it may be 2 December, and is left out
_US_DATES = re.compile(r"\bUSA?\b|United States|\b(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\b")
_US_WORDS = re.compile(r"\b401 ?\(?k\b|E-Verify|\bADA\b|Fair Labor Standards", re.I)
_MONTH3 = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def _days_of(m, us):
    """The days a match of CLOSE_DAY can mean: one, or two for 08/12/2026 outside the United States."""
    g = m.groupdict()
    try:
        if g["y1"]: return [datetime.date(int(g["y1"]), _MONTH3[g["m1"][:3].lower()], int(g["d1"]))]
        if g["y2"]: return [datetime.date(int(g["y2"]), _MONTH3[g["m2"][:3].lower()], int(g["d2"]))]
        if g["y3"]: return [datetime.date(int(g["y3"]), int(g["m3"]), int(g["d3"]))]
    except ValueError: return []
    a, b, y = int(g["a4"]), int(g["b4"]), int(g["y4"]) + (2000 if len(g["y4"]) == 2 else 0)
    out = set()
    for mo, d in ((a, b),) if us and a <= 12 else ((a, b), (b, a)):
        try: out.add(datetime.date(y, mo, d))
        except ValueError: pass
    return sorted(out)


def closes_on(text, place="", posted=""):
    """The last day to apply that a posting names in its text, as an ISO day ("" for none): the latest one when it names several."""
    if not text: return ""
    lo = max((posted or "")[:10], (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=60)).isoformat())
    hi, us = (datetime.date.fromisoformat(TODAY) + datetime.timedelta(days=400)).isoformat(), bool(_US_DATES.search(place or "") or _US_WORDS.search(text))
    best, last = "", None                              # last: where a first date of "Posting Dates: A - B" ended
    for m in CLOSE_DAY.finditer(text):
        pre = re.sub(r"\s+", " ", text[max(0, m.start() - 130):m.start()])
        pre = re.sub(r"(?:mon|tues|wednes|thurs|fri|satur|sun)day,? (?:the )?$", "", pre, flags=re.I)
        if last is not None and re.fullmatch(r"\s*(?:-|–|—|to|through|until)\s*", text[last:m.start()], re.I): said = ""
        else:
            last = m.end() if CLOSE_FROM.search(pre) else None
            w = None if last else CLOSE_WORDS.search(pre)
            if not w: continue
            lead = re.split(r"[.;)•!?*\d]", pre[max(0, w.start() - 24):w.start()])[-1]          # the words of the same phrase before it, not the sentence before
            if _NOT_LAST.search(lead + pre[w.start():]) or last_soft(text[m.end():m.end() + 170]): continue
        days = [d for d in map(datetime.date.isoformat, _days_of(m, us)) if lo <= d <= hi]
        if len(days) == 1 and days[0] > best: best = days[0]          # two: 08/12/2026 in London is 8 December or 12 August
    # "effective until 11:59:59PM on the day BEFORE the listed job posting end date" (Merck, on every posting)
    if best and re.search(r"\bday before the (?:listed |stated )?(?:job )?(?:posting )?end date", text, re.I): best = (datetime.date.fromisoformat(best) - datetime.timedelta(days=1)).isoformat()
    return best


for _t, _p, _w in (("Openings: 1. Applications close on 2027-01-15. The full announcement", "", "2027-01-15"), ("Job Posting End Date: 12/27/2026", "USA - New Jersey", "2026-12-27"),
                   ("Posting Dates: November 17, 2026 - January 30, 2027 Any offer", "", "2027-01-30"), ("eligible. Job Posting Expiration Date: 02/12/2027 KeyCorp", "Rexburg, ID", "2027-02-12"),
                   ("Closing Date (Open Until Filled if No Date Specified): March 17, 2027", "", "2027-03-17"), ("Application Closing Date: 15th January 2027", "Leeds", "2027-01-15"),
                   ("Application Window: 11/18/26-1/11/27", "Austin, TX", "2027-01-11"), ("Please apply no later than Friday, January 8, 2027.", "", "2027-01-08"),
                   ("Applications for this job will be accepted at least until January 20, 2027.", "", ""), ("The first review of applications will be on January 20, 2027", "", ""),
                   ("Bonus for offers accepted by January 31, 2027", "", ""), ("Date Posted: January 5, 2027", "", ""), ("Applications received on or before 01/20/2027 will be given priority consideration.", "Pikeville, KY", ""),
                   ("The deadline for applications is January 20, 2027; however, applications may be considered after this date until the position is filled.", "", ""),
                   ("We ask for all applications by January 20, 2027. Any applications that arrive after that date will be reviewed on a rolling basis.", "", ""),
                   ("Application deadline: January 20, 2027. Applications received after this date will not be considered.", "", "2027-01-20"), ("Application deadline: January 20, 2027. No applications will be accepted after this date.", "", "2027-01-20"),
                   ("Application deadline: January 20, 2027. Applications received after this date will be considered only if the position has not been filled.", "", ""), ("Application deadline: January 20, 2027. Candidates will be contacted after this date.", "", "2027-01-20"), ("To ensure consideration: Applications received by January 20, 2027", "", ""),
                   ("Position End Date (If applicable): 2027-10-15", "", ""), ("This position is expected to be filled by 01/16/2027", "Albany, NY", ""), ("Closing date 02/03/2027", "Leeds", ""), ("Closing date 28/02/2027", "Leeds", "2027-02-28"),
                   ("THE EMPLOYER INTENDS TO FILL THIS POSITION BY 1/30/27.", "Austin, TX", ""), ("This position has an end date of June 30, 2027, with the possibility of renewal", "", ""),
                   ("Candidates must graduate by May 15, 2027 to apply", "", ""), ("Application deadline: January 15, 2020", "", ""),
                   ("the position may close at any time after January 17, 2027 based on", "Atlanta, GA", ""), ("Job Posting End Date: 1/21/2027 *A job posting is effective until 11:59:59PM on the day BEFORE the listed job posting end date.", "Rahway, NJ", "2027-01-20")):
    if TODAY < "2027-01-05" or not _w: assert closes_on(_t, _p, "2026-11-01") == _w, (_t, closes_on(_t, _p, "2026-11-01"))      # a made-up day is soon too old to be read


# Work done with the hands at a place, which a hiring system's field calls remote (23 Dec 2026: 36 of 46 openings at a tree-care firm are marked
# "Remote" by the firm, and the remote lists showed arborists, a ship's cook, truck drivers and electricians: about 265 of 70,400 remote jobs).
# Read from the title alone, and only when neither the title, the place nor the text speaks of remote work; a word of an office role in the
# title ("Electrician Recruiter", "AI Trainer - Plumbing", "Device Driver Engineer") leaves the employer's word as it is.
HANDS_ON = re.compile(
    r"\b(?:arborists?|tree (?:climber|trimmer)s?|groundsman|(?:line|ship|prep|sous|lead|breakfast)(?:['’]s)? cooks?|cook(?! county| medical| islands?| inlet)|dishwashers?|housekeepers?|janitors?|"
    r"(?<!device )(?<!value )drivers?|box trucks?|final mile delivery|forklift|warehouse (?:associate|worker|operative|clerk|loader|picker|packer)s?|"
    r"(?:hvac|refrigeration|diesel|automotive|collision|elevator|maintenance) (?:technician|mechanic|worker)s?|(?<!game )(?<!fluid )(?<!quantum )(?<!fracture )(?<!solid )(?<!flight )mechanic|"
    r"electricians?|plumbers?|welders?|carpenters?|roofers?|installers?|direct support professionals?|home health aides?|phlebotomists?|dental (?:assistant|hygienist)s?|lifeguards?|"
    r"baristas?|bartenders?|security guards?|cashiers?|stockers?)\b", re.I)
HANDS_NOT = re.compile(
    r"\b(?:remote|virtual|tele\w*|online|home[- ]based|work from home|wfh|ai|recruit\w*|sales|estimat\w*|dispatch\w*|instructor|coach|train(?:er|ing)|teach\w*|tutor|writer|coordinat\w*|managers?|"
    r"management|specialists?|support(?! professional)|engineer\w*|design\w*|advis\w*|consult\w*|experts?|evaluat\w*|annotat\w*|analy\w*|schedul\w*|account\w*|develop\w*|marketing|software|"
    r"firmware|kernel|success|experience|growth|onboarding|partner\w*|program\w*|safety|compliance|operations|director|vp|head|research\w*|data|content|product|customer|inspector|supervisor|claims?|"
    r"insurance|license|billing|admin\w*|editor|translat\w*)\b", re.I)
REMOTE_PLACE = re.compile(r"remote|anywhere|virtual|\bhome\b|world", re.I)


def mend_hands(rec, text=None):
    """A record marked remote whose title is work done with the hands at a place: not remote from now on. Returns whether it changed."""
    if not rec.get("remote") or not HANDS_ON.search(rec.get("title") or "") or HANDS_NOT.search(rec["title"]) or REMOTE_PLACE.search(rec.get("location") or ""): return False
    said = strip_html(rec.get("desc") or "") if text is None else text
    if FULLY_REMOTE.search(said) or SAYS_REMOTE.search(said): return False
    rec["remote"] = rec["anywhere"] = False
    return True


_PLACE_LINE = re.compile(
    r"^[ \t*•-]*(?:(?:job |position |work )?location(?: (?:and|&) work arrangement)?|work(?:place|ing)? (?:arrangement|type|model)|"
    r"schedule[ \t]*/[ \t]*location|location[ \t]*/[ \t]*schedule|workplace)"
    r"[ \t]*(?:[:–—-][ \t]*\n?|\n)[ \t]*([^\n]{1,220})$", re.I | re.M)
_PLACE_KIND = re.compile(r"\b(hybrid|on[- ]?site|in[- ](?:the )?office|in[- ]person|local)\b"
                         r"(?![- ](?:cloud|systems?|events?|interviews?|training|meetings?|visits?|travel|workshops?|laws?|tax|market|clients?|eligible|benefits?|gym|parking)\b)", re.I)
_REMOTE_CHOICE = re.compile(r"\b(?:remote(?:ly)?|wfh|work(?:ing)?[- ]from[- ]home|telecommut\w*|telework\w*|home[- ]based)\b", re.I)
_NOT_REMOTE = re.compile(r"\b(?:(?:no|not|non)[ -](?:a |fully |100% )?remote|remote work is not (?:available|allowed|possible)|"
                         r"(?:[1-4]|one|two|three|four) (?:remote days|days remote))\b", re.I)


def mend_place_of_work(rec, text):
    """Only a workplace field can override the board. Even a separate offer to work remotely wins."""
    kinds = set()
    for m in _PLACE_LINE.finditer(text):
        if re.search(r"\b(?:no|not) remote\s*(?:/|or|and)|\bhybrid\s*[/&]\s*on[- ]?site", m[1], re.I): return False
        line = _NOT_REMOTE.sub("", m[1])
        if re.search(r"\b(?:no|not|non|optional|may be available|occasional on[- ]?site)\b", line, re.I): continue
        places = {p[1].lower() for p in _PLACE_KIND.finditer(line)}
        if places: kinds.add("hybrid" in places)
    if len(kinds) != 1 or _REMOTE_CHOICE.search(_NOT_REMOTE.sub("", text)): return False
    if re.search(r"\b(?:or|and|/)\s*(?:fully )?remote\b|\bremote\s*(?:/|or|and)\s*hybrid\b", rec.get("location") or "", re.I): return False
    hybrid = kinds.pop()
    if not rec.get("remote") and not rec.get("anywhere") and bool(rec.get("hybrid")) == hybrid: return False
    rec.update(remote=False, hybrid=hybrid)
    if rec.get("anywhere"): rec["anywhere"] = False
    return True


for _t, _w in (("Location: Hybrid, based in Rochester, NY", True),
               ("Location and work arrangement: Local, Washington, DC area; hybrid considered on a case-by-case basis", True),
               ("Schedule/Location: Full-time, Chicago (in office)", False), ("Work model: On-site (not remote)", False),
               ("Work arrangement:\nHybrid", True), ("Work location: Local only", False), ("Workplace type: Onsite", False)):
    _r = {"remote": True, "anywhere": True, "hybrid": not _w}
    assert mend_place_of_work(_r, _t) and _r == {"remote": False, "anywhere": False, "hybrid": _w} and not mend_place_of_work(_r, _t), _r
for _t in ("Location: New York City, Boston, or Remote", "Work model: Remote or hybrid", "Location: Hybrid or remote depending on location",
           "Location: Hybrid\nOther locations: New York City, Boston, or Remote", "Workplace type: On-site\nYou may also work remotely.",
           "Location: Hybrid cloud", "Experience with hybrid work", "Location: On-site interviews", "Work model: Not hybrid",
           "Location: Bangalore [WeWork Embassy Tech Village] (No Remote/Hybrid please)", "Work Location: this role is hybrid/onsite at our facilities",
           "Work location: Local travel", "Work location: Chicago\nOur staff uses hybrid systems."):
    assert not mend_place_of_work({"remote": True}, _t), _t


def mend_hybrid(rec):
    """A record stored as on site whose text names the job hybrid (labelled_hybrid): hybrid from now on."""
    if rec.get("remote") or rec.get("hybrid") or "ybrid" not in (rec.get("desc") or "").lower() or not labelled_hybrid(strip_html(rec["desc"])): return False
    rec["hybrid"] = True
    return True


_CLOSES_AGAIN = re.compile(r"\bday before the (?:listed |stated )?(?:job )?(?:posting )?end date|\bintends? to fill|\bfill(?:ed)? (?:by|date)|\bend date|\bends?\b|\b(?:priority|first|full|preferential|guaranteed) (?:consideration|review)"
                           r"|\b(?:after|past|beyond) (?:this|that|the) (?:date|deadline|day)\b", re.I)          # the words by which a stored day may be none (_NOT_LAST, last_soft)


def mend_closes(rec):
    """The last day to apply of a record stored before it was read ("closes" is there, empty or not, once it was looked for); of one whose text
    is gone, from YEARS_STORED (read there from its whole text, 24 Dec 2026)."""
    if not rec.get("desc"):
        if (d_ := years_stored("closes").get(rec.get("id"))) is None or d_ == (rec.get("closes") or "") or d_ and rec.get("closes"): return False          # "": the day it holds is no last day
        rec["closes"] = d_; return True
    if "closes" in rec and not (rec["closes"] and _CLOSES_AGAIN.search(rec["desc"])): return False
    was_ = rec.get("closes")
    rec["closes"] = closes_on(strip_html(rec["desc"]), rec.get("location"), rec.get("posted") or rec.get("first_seen")) if CLOSE_DAY.search(rec["desc"]) else ""
    return (rec["closes"] or "") != (was_ or "")


# <<< not rules


# >>> not rules (21 Dec 2026: whose dollar a pay is in. No posting is parsed again for this: Ashby's and Breezy's lists hold the pay, so
# add() and detail_board() mend the records already stored, and build.own_dollars() reads the others)
# "Customer Service Operations Analyst", Instructure, Mexico, stood first in the home page's "Highest paid right now" with "$600K-$815K".
# Ashby says "MX$600K - MX$815K": tidy_pay kept the "$" and lost the letters before it, as it did in "R$110,000", "NT$602,000", "HK$",
# "NZ$" and "S$", and lost a code written after the figures ("$60,000 CAD"). Read on the feeds the same day: Ashby writes US dollars as
# "$" and every other money with its letters; Breezy and BambooHR hold what the employer typed.
DOLLAR_CODES = {"USD": "$", "US": "$", "CAD": "CA$", "CA": "CA$", "C": "CA$", "CDN": "CA$", "AUD": "A$", "AU": "A$", "A": "A$", "NZD": "NZD ", "NZ": "NZD ", "SGD": "SGD ", "SG": "SGD ",
                "S": "SGD ", "HKD": "HKD ", "HK": "HKD ", "MXN": "MXN ", "MX": "MXN ", "MEX": "MXN ", "BRL": "BRL ", "R": "BRL ", "TWD": "TWD ", "NTD": "TWD ", "NT": "TWD ", "ARS": "ARS ",
                "AR": "ARS ", "CLP": "CLP ", "COP": "COP ", "COL": "COP ", "UYU": "UYU ", "DOP": "DOP ", "RD": "DOP ", "JMD": "JMD ", "J": "JMD ", "TTD": "TTD ", "TT": "TTD ", "XCD": "XCD ", "EC": "XCD "}
_CODE3 = "|".join(k for k in DOLLAR_CODES if len(k) == 3 and k not in ("MEX", "COL"))            # "$50,000 COL adjustment" is the cost of living
DOLLAR_BEFORE = re.compile(rf"(?:(?<![A-Za-z])([A-Za-z]{{1,3}})|\b({_CODE3})\s)$")          # "MX" of "MX$600K", "COP" of "COP $4,000,000"
DOLLAR_AFTER = re.compile(rf"(?<=[\d.kK\s(])({_CODE3})\b(?!\s?\$?\d)")                      # "CAD" of "$60,000 CAD", of "$60K - $80K CAD" and of "$60,000 (CAD)"
OWN_LAND = re.compile(r"\bcanad|\bontario\b|\bbritish columbia\b|\bqu[eé]bec\b|\balberta\b|\bmanitoba\b|\bsaskatchewan\b|\bnova scotia\b|toronto|vancouver|montr[eé]al|ottawa|calgary|"
                      r"waterloo|,\s?(?-i:ON|BC|QC|AB|MB|SK|NS|NB)\b|\baustralia\b|\bsydney\b|\bmelbourne\b|\bbrisbane\b|new zealand|auckland|singapore|hong kong|\btaiwan\b|taipei|"
                      r"(?<!new )\bm[eé]xico\b|guadalajara|monterrey|\bbra[sz]il\b|s[aã]o paulo|rio de janeiro|\bargentina\b|buenos aires|\bchile\b|\bcolombia\b|bogot[aá]|medell[ií]n|"
                      r"\buruguay\b|montevideo|\bjamaica\b|\btrinidad\b|dominican republic", re.I)       # the lands that write their own money with "$" (and Brazil)
FEED_SAYS_MONEY = {"ashby", "greenhouse", "lever", "recruitee", "pinpoint", "rippling", "usajobs"}      # their feeds name the currency: a bare "$" is US dollars


def dollar_said(s, at, sym):
    """The sign of a pay text whose money sign stands at `at`: for a bare "$" the letters before it or the code after the figures say
    whose it is ("MX$600K", "R$ 130,000", "$60,000 CAD"); sym when neither does."""
    if sym == "CA$" and re.search(r"(?<![A-Za-z])EC$", s[:at + 1], re.I): return "XCD "          # tidy_pay finds the "C$" of "EC$5,000"
    if sym != "$" or s[at:at + 1] != "$": return sym
    m = DOLLAR_BEFORE.search(s[:at])
    code = ((m.group(1) or m.group(2)) if m else "").upper()
    if code in DOLLAR_CODES: return DOLLAR_CODES[code]
    m = DOLLAR_AFTER.search(s, at)
    return DOLLAR_CODES[m.group(1).upper()] if m else sym


def money_said(text, pay):
    """The sign of the money a posting's own words put next to the first figure of `pay` (as tidy_pay writes it): "US$", "CA$", "MXN " ...
    or "" when the text does not hold the figure or names no currency beside it. "We raised US$25 million" says nothing of "$25 an hour"."""
    m = re.search(r"(\d[\d,]*(?:\.\d+)?)(K?)", pay or "")
    if not m or not text: return ""
    n = m.group(1).replace(",", "")
    if m.group(2):                                    # "110K" is 110,000 or a rounded 109,600
        fig = "|".join(rf"{k}(?:[., ]?\d{{3}}(?!\d)|(?:\.\d+)?\s?[kK]\b)" for k in (n, str(int(float(n)) - 1)))
    else: fig = "".join(d + (",?" if i and i % 3 == 0 else "") for i, d in zip(range(len(n) - 1, -1, -1), n)) if n.isdigit() else re.escape(n)
    for f in re.finditer(rf"(?<![\d.,])(?:{fig})(?!\d|(?:\.\d+)?\s?(?i:[mb]n?|mm|million|billion|percent)\b|\s?%)", text):
        before = re.search(rf"(?:(?<![A-Za-z])([A-Za-z]{{1,3}})\$\s?|\b({_CODE3})\s?\$?\s?)$", text[max(0, f.start() - 8):f.start()])      # not the "a" of "a $85,000 salary"
        code = ((before.group(1) or before.group(2)) if before else "").upper()
        if code not in DOLLAR_CODES:                  # the code after the figure or after the whole range: "$123,000—$197,000 USD"
            after = re.match(rf"[\d.,]*\s?[kK]?\s?(?:(?:-|–|—|to|and)\s?(?:[A-Za-z]{{0,3}}\$)?\s?[\d.,]+\s?[kK]?\s?)?\(?({_CODE3})\b", text[f.end():f.end() + 48])
            code = after.group(1).upper() if after else ""
        if code in DOLLAR_CODES: return "US$" if DOLLAR_CODES[code] == "$" else DOLLAR_CODES[code]
    return ""


def said_pay(pay, ats, said, text, place):
    """A new record's pay with the currency its posting names, where the place writes its own money with "$" (OWN_LAND): "US$95K - US$105K"
    for a job in Mexico City paid in US dollars, "TWD 602K - TWD 840K" for a text that says "NT$ 602,000 - 840,000". said: the feed's own
    pay field; text: the posting. A bare "$" stays when nothing says whose it is (build.own_dollars() decides then)."""
    if not str(pay or "").startswith(("$", "CA$", "A$")) or not OWN_LAND.search(place or "") or IN_US.search(place or ""): return pay
    if tidy_pay(said):                                # the figure is the feed's
        if not pay.startswith("$"): return pay
        if ats in FEED_SAYS_MONEY or ats in ("bamboohr", "breezy") and re.search(r"\bUSD\b|\bUS\$", said): return pay.replace("$", "US$")
    sign = money_said(text, pay)
    return re.sub(r"(?:CA|A)?\$", sign, pay) if sign else pay


def ashby_pay(j):
    """The pay in an entry of Ashby's list, as fetch_feed reads it."""
    comp = (j.get("compensation") if isinstance(j, dict) else None) or {}
    return comp.get("scrapeableCompensationSalarySummary") or comp.get("compensationTierSummary") or ""


def mend_pay(rec, ats, said):
    """A stored record of a posting that has not changed, read before 21 Dec 2026: a pay with a bare "$" is written again from what the
    board's list says of it (no request: the list holds the pay). A stand-in without a pay (live.py) stays as it is. A pay that stays in US dollars is left alone, unless the
    stored one is the list's own with its cents rounded off: "$8.75 an hour" read from the text (mend_wage) went back to the list's "$9" in every run (24 Dec 2026)."""
    if rec and str(rec.get("salary") or "").startswith("$") and (pay := pay_words.cents(tidy_pay(said), said)):
        new = said_pay(pay, ats, said, "", rec.get("location") or "")
        if not new.startswith("$") or rec["salary"] == re.sub(r"\d+\.\d\d(?!\d)", lambda m: str(round(float(m.group(0)))), new):
            p_ = {**rec, "salary": new}
            if new != rec["salary"] and not (new.startswith("$") and mend_posting(p_) and p_["salary"] == rec["salary"]):          # the text says the rounded one itself: it stays
                rec["salary"] = new; rec.pop("mv", None)          # mend_stored() reads the record again
    return rec


# The base wage of a tipped job, which pay_from_text() leaves out for being under $7 ("Competitive pay - $6.05 per hour plus tips", "a tipped position paid at the rate of $5.35/hour",
# 24 Dec 2026: 107 open jobs of servers, hosts and bartenders said "Salary: not listed"). Only with tips in the same breath, and never the tips themselves ("an average of $3.00 per hour in tips").
# The page explains such a wage (build.tip_pay_note).
TIP_WAGE = re.compile(r"\$\s?([2-6](?:\.\d{1,2})?)(?:\s?(?:-|–|to)\s?\$?\s?(\d{1,2}(?:\.\d{1,2})?))?(?![\d,.]*\d|\s?[kK%]\b)\s?(?:/\s?(?:hour|hr)\b|per hour\b|an hour\b|hourly\b)(?!\s?(?:(?:in|of|from) (?:cash )?(?:tips|gratuit)|raise|increase|more\b|bonus|premium))", re.I)
TIP_NOT = re.compile(r"(?:differential|premium|bonus|plus|average|averag\w+|additional|extra|raise|increase|tips?|\+)[^.;$]{0,25}$", re.I)


def tip_wage(text):
    """The base wage by the hour, from $2 to under $7, that a posting states beside its tips, or ""."""
    if "tip" not in (text or "").lower() and "gratuit" not in (text or "").lower(): return ""
    for m in TIP_WAGE.finditer(text):
        if TIP_NOT.search(re.sub(r"(?i)\btipped\b", " ", text[max(0, m.start() - 45):m.start()])) or PAY_HR_EXTRA.match(text[m.end():m.end() + 40]): continue
        if not re.search(r"\btip(?:s|ped)?\b|gratuit", text[max(0, m.start() - 120):m.end() + 120], re.I): continue
        lo, hi = float(m.group(1)), float(m.group(2) or m.group(1))
        if lo <= hi <= 3 * lo: return f"${_cents(lo)} - ${_cents(hi)} an hour" if hi > lo else f"${_cents(lo)} an hour"
    return ""


for _t, _w in (("Competitive pay – $6.05 per hour plus tips (pay will equal at least minimum wage)", "$6.05 an hour"), ("This is a tipped position paid at the rate of $5.35/hour.", "$5.35 an hour"), ("Pay Rate: $6.00 - $15.00 per hour plus cash tips", "$6 - $15 an hour"),
               ("SERVER - starting at $2.13/hr plus tips", "$2.13 an hour"), ("$15.00 per hour base pay + an average of $3.00 per hour in tips", ""), ("+ $2.50 - $3.00/hour in tips", ""), ("Tips and a $2/hour night differential", ""),
               ("Pay: $20 per hour. Tips for your interview", ""), ("$5 per hour shift premium plus tips", ""), ("Pay: $3,500 per hour with tips", ""), ("a $2.00 per hour raise after 90 days, tips", ""), ("Earn $5 per hour", ""), ("", "")):
    assert tip_wage(_t) == _w, (_t, tip_wage(_t), _w)


# The pay of the jobs stored before the reading of hourly pay came (26 Nov 2026) on boards whose records no reading parses again (Workday, iCIMS, JazzHR, Paylocity ...): 24 Dec 2026, 12,594 open jobs
# said "Salary: not listed" while their text, kept on our server, states it. Read there once by pay_from_text() and tip_wage() of that day; two samples (1,200 rows) read by eye. Left out: flat rate and piece pay,
# pay with commission or a differential in it, rates that differ by role, "up to" amounts, a yearly figure without its thousands.
import pay_told
PAY_STORED = Path(__file__).with_name("pay_stored.json")      # {pay: [ids]}
# 25 Dec 2026: 85,000 more, which pay_from_text() does not understand ("Pay Range: $18.00 - $21.66", pay by the week, "118,300 USD - 224,900 USD"): pay_told.py, read in the whole texts on our server
TOLD_STORED = Path(__file__).with_name("told_stored.json.gz")
_paid = None


def mend_paid(rec):
    """A stored record without pay gets the one its posting states: read in the text it holds (pay_told.py, or the base wage of a tipped job), else from the two files."""
    global _paid
    if _paid is None:
        _paid = {}
        for f_ in (TOLD_STORED, PAY_STORED):
            try: _paid.update((i_, p_) for p_, ids_ in json.loads(gzip.decompress(f_.read_bytes()) if f_.suffix == ".gz" else f_.read_text(encoding="utf-8")).items() for i_ in ids_)
            except (OSError, ValueError, EOFError): pass
    if (rec.get("salary") or "").strip(): return False
    pay, desc = "", rec.get("desc") or ""
    if pay_told.ANY.search(desc) or "&pound;" in desc or "&euro;" in desc:
        text = strip_html(desc)
        pay = pay_told.told(text, rec.get("location") or "", rec.get("title") or "") or "tip" in text.lower() and tip_wage(text)
    pay = pay or _paid.get(rec.get("id"))
    if not pay: return False
    rec["salary"] = pay
    return True


# "Staff" is a grade above senior for engineers, scientists, designers and product people ("Staff Software Engineer"); in most other titles it only says "employed here": "Floor Staff", "RN Staff - Oncology",
# "Campus Staff Minister", "Staff Physical Therapist", "Staff Accountant", and a "Staff Civil Engineer" of a design firm is a beginner. 24 Dec 2026: 2,500 of the 79,200 open jobs shown as "Lead and above" stood
# there for that word alone, so a visitor who asked for work without experience did not see a job as bar floor staff.
STAFF_TECH = re.compile(r"(?i)\b(?:software|firmware|hardware|back-?end|front-?end|full[- ]?stack|machine learning|ml|ai|data|devops|sre|sde|swe|sdet|cloud|platform|infrastructure|embedded|robotics|asic|fpga|silicon|cryptograph\w*|product (?:manage\w*|design\w*|marketing|owner)|"
                        r"program manage\w*|security (?:engineer|researcher|architect|analyst)|applied|systems? engineer)\b")
STAFF_PLAIN = re.compile(r"(?i)\b(?:rn|lpn|lvn|cna|nurse|floor|kitchen|wait|culinary|bank|barn|event|banquet|camp|student|support|teaching|medical|desk|circle|shared|visiting|maintenance|warehouse|housekeeping|security|house|talent|services)(?:[ /-]+(?:\w+[ /-]+)?)staff\b|"
                         r"\bstaff\b[ ,–-]+(?:\w+[ ,&/–-]+){0,3}?(?:civil|geotechnical|geolog\w*|environmental|structural|hydro\w*|water|wastewater|transportation|traffic|survey\w*|bridge|roadway|highway|nurs\w*|rn|lpn|cna|crna|midwi\w*|clinic\w*|therap\w*|pharmac\w*|physician|psychiatr\w*|psycholog\w*|"
                         r"veterinar\w*|\w*ologist|optometr\w*|minister|chaplain|pastor|apprais\w*|accountant|auditor|attorney|counsel|writer|interpreter|photographer|pianist|landman|assistant|associate|secretary|recruiter|teacher|instructor|tutor|technician|chef|cook|planner|engineer in training)\b")
STAFF_GRADE = re.compile(r"(?i)\b(?:engineer\w*|developer|programmer|scientist|architect\w*|designer|researcher|physicist|technolog\w*|technical|cyber\w*|network|solutions|analytics|quant\w*|mts)\b|\bstaff\b[ ,]+(?:[\w&/-]+[ ,]+){1,4}?(?:manager|strategist|analyst|partner|specialist|administrator)\b")
LEAD_WORD = re.compile(r"(?i)head of|\bdirector\b|\bvp\b|vice president|\bchief\b(?! of staff)|\bprincipal\b|\blead\b(?!(?:[ -](?:gen(?:eration|erator)?s?|qualif\w*|abatement|poison\w*|nurtur\w*))\b)")


def lead_by_word(j):
    """The level of a title that collect.level() reads as Lead for a word that is no rank there: "" or "Senior"; None when Lead stays."""
    t_ = j.get("title") or ""
    if j.get("level") != "Lead" or LEAD_WORD.search(t_): return None
    staff = re.search(r"(?i)\bstaff\b", t_)
    if not staff and not re.search(r"(?i)\blead\b", t_): return None
    if staff and (STAFF_TECH.search(t_) or not STAFF_PLAIN.search(t_) and STAFF_GRADE.search(t_)): return None
    return "Senior" if re.search(r"(?i)\bsenior\b|\bsr\b", t_) else ""


for _t, _w in (("Floor Staff - GasWerks, Columbus, OH", ""), ("RN Staff - Oncology - FT - 1st Shift", ""), ("Campus Staff Minister - Ohio", ""), ("Staff Civil Engineer", ""), ("Senior Staff Geotechnical Engineer", "Senior"), ("Staff Accountant", ""),
               ("Sales Lead Generator - Ft. Myers", ""), ("B2B Lead Generation Specialist", ""), ("Staff Software Engineer, Traffic", None), ("Senior Staff Engineer, SoC", None), ("Staff Product Designer", None), ("Staff Data Scientist", None), ("Lead Generation Team Lead", None),
               ("Director, Staff Nursing", None), ("Shift Lead", None), ("Staff Engineer", None), ("Principal Staff Accountant", None)):
    assert lead_by_word({"title": _t, "level": "Lead"}) == _w, (_t, lead_by_word({"title": _t, "level": "Lead"}), _w)
assert lead_by_word({"title": "Floor Staff", "level": "Senior"}) is None


# Senior living is a field of work. Leave ambiguous ranks such as "Senior Community Manager" alone, "Senior Care Assistant" (a grade in British care
# homes) and "Senior Retirement Analyst" too.
_SENIOR_FOR = re.compile(r"\bsenior[- ]+(?:living|care(?! (?:manage(?:r|ment)|coordinator|specialist|advisor|assistants?|first)\b)|housing|cent(?:er|re)s?|citizens?|helpers?|"
                         r"assisted living|independent living|home care(?! assistants?\b)|day care|residences?|retirement(?= (?:communit|living|homes?\b|residence|village|cent))|communities)\b", re.I)


def mend_level(rec):
    """Keep the grade in the rest of the title, including another occurrence of Senior."""
    lv = lead_by_word(rec)
    if (lv if lv is not None else rec.get("level")) == "Senior":
        title, n = _SENIOR_FOR.subn("", rec.get("title") or "")
        if n:
            lv = level(title.strip(" ,-/–—"))
            if lv == "Lead" and (plain := lead_by_word(dict(title=title, level=lv))) is not None: lv = plain
    if lv is None or lv == rec.get("level"): return False
    rec["level"] = lv
    return True


for _t, _w in (("Senior Living Caregiver", ""), ("Certified Medication Aide - Senior Living Resident Care", ""), ("Caregiver – Senior Living, Resident Care", ""),
               ("Director of Senior Living", "Lead"), ("Junior Coordinator, Senior Center", "Junior"), ("Senior Care Aide", ""), ("Cook - Senior Housing", ""),
               ("Staff Nurse - Senior Helpers", ""), ("Senior Manager, Senior Living", "Senior"), ("Senior Community Manager", "Senior"),
               ("Senior Services Engineer", "Senior"), ("Senior Resident Engineer", "Senior"), ("Senior Life Underwriter", "Senior"),
               ("Senior Transportation Planner", "Senior"), ("Senior Residential Designer", "Senior"), ("Senior Care Manager", "Senior"), ("Senior Care Assistant - Nights", "Senior"),
               ("Senior Retirement Analyst, Center of Excellence", "Senior"), ("Cook, Senior Retirement Community", ""), ("Senior Care Management Coordinator", "Senior")):
    _r = {"title": _t, "level": level(_t)}
    mend_level(_r)
    assert _r["level"] == _w and not mend_level(_r), _r


# "No degree required" is also what collect.PERKS reads from "or equivalent experience", which most postings write right after "Bachelor's degree in ...". 24 Dec 2026: of the 35,079 open jobs
# with the mark, 23,010 ask for a degree in their own text. The build took the mark off only where the record still held its text (14 days), so it came back later, and a person who
# filtered by "No degree required" met a posting that asks for one (a visitor's walk). Such a posting now carries what it says: "Degree or equivalent experience".
DEGREE_ASK = re.compile(r"\b(?:bachelor.?s?|master.?s?|b\.?[sa]\.?|m\.?[sa]\.?|ph\.?d|associate.?s?)\b[^.\n;•]{0,40}?\bdegree\b|\b(?:college|university|four-year|4-year|4 year|undergraduate|graduate|advanced|technical) degree\b|\bdegree in\b|\bbachelor.?s?\b(?= (?:in|of|or|and|required)\b)|(?-i:\bB\.?[SA]\.?(?:c\.?)?(?: ?/ ?(?:BA|BS|MS|MA|B\.[SA]\.))?(?= (?:in|or|from|required|with) ))|\bdegree or (?:\w+ ){0,2}equivalen|\b(?:relevant|related|engineering|science|stem) degree\b", re.I)
DEGREE_NONE = re.compile(r"\bno (?:college |university |formal |bachelor.?s )?degree (?:is )?(?:required|needed|necessary)|(?:^|[.;,:(•–-] *|\b(?:a|an|the|college|university|bachelor.?s|formal|four-year|4-year|though|although|but|and) )degree (?:is )?not (?:required|needed|necessary|mandatory)(?! (?:as long as|if|when|with|provided))", re.I)
# not a demand: help with a degree, the students it is for, the people who are welcome without one, what the school teaches
DEGREE_TALK = re.compile(r"\bthose (?:with|without)|\bpeople with disabilities|\btuition|\breimburse|\bpath to|\b(?:offers?|awards?|earn(?:ing)?|getting) (?:an? )?(?:bachelor|associate|master|undergraduate|graduate)|\bstudents? (?:who|pursuing)|\bprograms? (?:leading|in)\b", re.I)
DEGREE_SOFT = re.compile(r"\b(?:prefer(?:red|able|ably)|ideally|a (?:big |huge |strong )?plus|nice[- ]to[- ]have|desir(?:able|ed)|optional|helpful|an asset|not (?:required|mandatory)|advantag\w+)\b", re.I)
DEGREE_HARD = re.compile(r"\b(?:required|must|minimum)\b", re.I)
DEGREE_HEAD_SOFT = re.compile(r"\b(?:prefer\w*|desir\w+|nice[- ]to[- ]haves?|bonus|plus(?:es)?|optional|additional|helpful|stand out|sets? you apart|extra credit|good to have|even better|great to have|advantag\w+)\b", re.I)
DEGREE_HEAD_HARD = re.compile(r"\b(?:qualifications?|requirements?|required|minimum|basic|must|need|bring|looking for|education|experience|about you|who you are|benefits?|offer|responsibilities)\b", re.I)
DEGREE_EQUAL = re.compile(r"\bequivalen\w+\b|\bin lieu\b|\bsubstitut\w+|\bin place of\b|\bor (?:related|relevant|comparable|commensurate|significant|proven) (?:\w+ ){0,2}experience|\bor (?:at least |approximately |a minimum of )?(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve)\+? ?(?:(?:-|–|to) ?\d+)?(?: \(\d+\))?\+? years|\b(?:and/)?or (?:\w+ ){0,3}(?:work |professional |industry |hands-on |practical )experience|\bwithout (?:an? |the )?(?:\w+.?s? )?degree\b|\bcombination of", re.I)
DEGREE_SWAP = re.compile(r"\bexperience\b[^.\n]{0,80}\bsubstitut\w+[^.\n]{0,40}\b(?:degree|education)|\b(?:degree|education)(?: requirement)?s?\b[^.\n]{0,40}\b(?:substituted|waived)|\bin lieu of (?:an? |the )?(?:\w+.?s? ){0,2}(?:degree|education)|(?<!those )(?<!disabilities, )\bwithout (?:an? |the )(?:bachelor.?s? |\w+-year )?degree\b|\bdegree is not required (?:as long as|if|when|provided)|\bwelcom\w+ (?:\w+ )?candidates with equivalent|\bequivalent (?:\w+ ){0,2}experience (?:will be |may be |is )(?:considered|accepted)", re.I)


def degree_lines(htm):
    """The lines of a posting, a list item with a dot before it: a list item, a paragraph and a line break each end one."""
    t_ = re.sub(r"(?i)<li\b[^>]*>", "\n• ", htm)
    t_ = re.sub(r"(?i)</(?:li|p|h[1-6]|div|tr|ul|ol)>|<(?:p|h[1-6]|div|tr|br)\b[^>]*>", "\n", t_)
    out, dot = [], False
    for x_ in t_.split("\n"):
        s_ = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", x_)).split())
        if s_[:1] in "•·▪-*" and len(s_.strip("•·▪-* ")) < 2: dot = dot or bool(s_); continue      # "<li><p>…": the dot belongs to the paragraph inside
        if s_ and out and s_.strip("•·▪-* ")[:1].islower() and re.search(r"[\w,]$" if not dot and s_[0] not in "•·▪-*" else r"(?:,|\b(?:or|and|or an?|in|of))$", out[-1]): out[-1] += " " + s_.strip("•·▪-* "); dot = False; continue          # a sentence cut by a line break
        if s_: out.append(("• " if dot or s_[0] in "•·▪-*" else "") + s_.strip("•·▪-* ")); dot = False
    return out


def degree_says(htm):
    """What a posting says of a degree: "none" (none asked for, or only preferred), "equal" (a degree or the same in experience), "asks"."""
    lines, soft, hard, equal, was_soft = degree_lines(htm), False, False, False, False
    if any(DEGREE_NONE.search(s_) for s_ in lines): return "none"
    for n_, s_ in enumerate(lines):
        asks = DEGREE_ASK.search(s_)
        if not asks:            # a heading changes what follows: "Preferred qualifications", "Requirements"; a list item is none
            if (s_[0] != "•" or s_.endswith(":")) and len(s_) <= 70 and not re.search(r"\d", s_) and (s_.endswith(":") or len(s_.split()) <= 6):
                if DEGREE_HEAD_SOFT.search(s_): soft = True
                elif DEGREE_HEAD_HARD.search(s_): soft = False
            continue
        if was_soft and len(s_) <= 80 and re.match(r"(?:• )?(?:Bachelor|Master|Associate).?s? of ", s_): continue         # the fields of a degree that was only preferred, one to a line
        for part in re.split(r"(?<=[a-z)])\. (?=[A-Z])|; ", re.sub(r"\((?!(?:strongly |highly )?preferred\))[^()]*\b(?:prefer|a plus)[^()]*\)|\bMBA or equivalent[^.;]*", "", s_, flags=re.I)):        # a sentence at a time
            m = DEGREE_ASK.search(part)
            if not m or DEGREE_TALK.search(part): continue
            rest = part[m.end():]
            nxt = DEGREE_ASK.search(rest)
            own, before = rest[:nxt.start()] if nxt else rest, part[max(0, m.start() - 40):m.start()]
            if re.search(r"\b(?:high[- ]school|HS|GED)\b[^.;]*\bor\b[^.;]{0,30}$", part[:m.start()], re.I): was_soft = True; continue        # "High school diploma or associate's degree"
            w_ = DEGREE_SOFT.search(re.sub(r"\bideally\b", "", own))
            near = w_ and not DEGREE_HARD.search(own[:w_.start()]) and not re.search(r"\d|\byears?\b", own[:w_.start()])
            was_soft = bool(near or (DEGREE_SOFT.search(before) and not DEGREE_HARD.search(part)) or (soft and not re.search(r"\brequire[sd]\b", part, re.I)))
            if was_soft: continue
            hard = True
            if DEGREE_EQUAL.search(re.sub(r"\bMBA or equivalent[^.;]*", "", s_)) or (re.match(r"(?:• )?(?:and/)?or\b", s_, re.I) and n_ and not DEGREE_ASK.search(lines[n_ - 1])) or (n_ + 1 < len(lines) and re.match(r"(?:• )?(?:or|and/or|equivalent|additional)\b", lines[n_ + 1], re.I) and DEGREE_EQUAL.search("or " + lines[n_ + 1].strip("• "))) \
                    or any(re.match(r"(?:• )?(?:or )?equivalent (?:\w+ ){0,2}experience", x_, re.I) for x_ in lines[n_ + 1:n_ + 4]): equal = True
    if not hard: return "none"
    return "equal" if equal or any(DEGREE_SWAP.search(s_) and not DEGREE_TALK.search(s_) for s_ in lines) else "asks"


for _t, _w in (("Bachelor’s degree or equivalent experience. Minimum 1 year of accounting experience", "equal"), ("Bachelor's degree in computer science, engineering, or a related program; or equivalent work experience.", "equal"),
               ("No degree required. We train.", "none"), ("<li>High School Diploma or equivalent required.</li><li>Bachelor's degree a plus</li>", "none"), ("High school diploma, college degree preferred but not necessary.", "none"), ("Knows Python or equivalent experience", "none"),
               ("Bachelor’s degree in marketing, Communications, Business, or related field. 2-5 years of experience in B2B marketing", "asks"), ("<p>Requirements:</p><li>Bachelor's degree preferred or equivalent experience</li><li>Exceptional skills</li>", "none"),
               ("You hold a bachelor’s degree", "asks"), ("Minimum of a Bachelor's degree in software engineering (or related) 10+ years of experience", "asks"), ("GED accepted", "none"), ("<h3>Preferred Qualifications</h3><li>Bachelor's degree in Law, or equivalent experience</li>", "none"),
               ("Bachelor's degree in Business required, Master's degree preferred", "asks"), ("Bachelor’s degree and 5+ years of experience, or 8+ years of experience without a degree.", "equal"), ("Bachelor’s Degree in business or seven years of relevant work experience", "equal"),
               ("<p>We welcome people with disabilities, those without a college degree, and veterans.</p><p>Bachelor’s degree required</p>", "asks"), ("<p>a degree is not required as long as the candidate meets the required years.</p><p>Bachelor's degree</p>", "equal"),
               ("<p>Preferred:</p><li>Associates Degree.</li>", "none"), ("<p>Bachelors degree in Law and five years in HR.</p><p>Additional equivalent work experience may be substituted for the degree requirement.</p>", "equal")):
    assert degree_says(_t) == _w, (_t, degree_says(_t), _w)


DEGREE_STORED = Path(__file__).with_name("degree_stored.json")      # {"asks"|"equal": [ids]}: the open jobs of 24 Dec 2026, read on our server from their full texts, which the records keep for 14 days only
_degrees = None


# "High school" alone may name the workplace or its pupils. Look for an actual
# qualification, then check ALL the education clauses, even after a preferred one.
_HS = r"(?:high[ -]?school|h\.?s\.?)"
_DIPLOMA = rf"(?:{_HS} (?:diploma|degree|education|graduate|graduation|equivalen\w*|or equivalent|completion|certificate)|g\.?e\.?d\.?|general education(?:al)? (?:degree|development|diploma)|(?:completion of|graduated? from) high school)"
_SCHOOL = re.compile(rf"\b(?:{_DIPLOMA}|(?:minimum )?education(?: level)?\s*:\s*{_HS}\b|no (?:minimum |formal )?education (?:is )?(?:required|necessary|needed)|"
                     r"(?:completion of |at least )(?:8th|eighth|9th|ninth|10th|tenth|11th|eleventh) grade)\b", re.I)
_HIGHER = re.compile(
    r"\b(?:degrees?|bachelor\w*|baccalaureate|master['’]?s|doctorate|ph\.?d|mba|associate['’]s|associates? (?:of|in (?:arts|science))|"
    r"post[- ]?secondary|post[- ]high school|(?:some |accredited |two.year |four.year |[24].year )college|"
    r"(?:college|university) (?:level|courses?|coursework|credit\w*|education|graduate|diploma|student|hours)|"
    r"(?:enrolled|enrollment|pursuing|graduation from|graduate of)\b.{0,55}\b(?:university|college)|"
    r"(?:semester|quarter|credit) hours|(?-i:AA|AAS|B\.?[AS]|BSc|BBA|MSc|BFA))\b", re.I)
_NURSING = re.compile(r"\b(?:rn|r\.n\.|bsn|adn|msn|aprn|lpn|lvn|registered (?:professional )?nurse|nurse practitioner|"
                      r"practical nurse|vocational nurse|school of nursing|nursing (?:program|diploma|licen[sc]\w*))\b", re.I)
# licensed after a college program of two years or more, whatever box the posting's form ticks ("High School Diploma" for a hygienist or a social worker)
_LICENSED = re.compile(r"\b(?:respiratory (?:therapist|care practitioner)|(?:physical|occupational|speech|radiation) therapist|speech[- ]language pathologist|"
                       r"(?:radiolog\w+|radiograph\w*|x-?ray|ct|mri?|mammograph\w*|nuclear medicine|cardiovascular|ultrasound)(?:[/ &-]+\w+)?[/ -]+tech(?:nologist|nician)?s?\b(?! (?:aide|assistant|trainee|student))|"
                       r"sonographer|dental hygienist|hygienist|physician(?! (?:support|relations|liaison|office|practice|services|billing|recruiter|scheduler))|surgeon|pharmacist|psychologist|dieti[ct]ian|"
                       r"social worker|audiologist|optometrist|veterinarian|dentist|(?:medical|clinical) (?:laboratory )?(?:technologist|scientist)|attorney|lawyer)\b", re.I)
_ACCREDITED = re.compile(r"\bgraduat\w+ (?:of|from) (?:an? |the )?(?:[\w-]+ ){0,3}(?:accredited|approved)\b|\bgraduat\w+ (?:of|from) (?:an? |the )?(?:[\w-]+ ){0,3}(?:school of|program in)\b", re.I)
_OR_SCHOOL = re.compile(rf"\bor (?:an? )?{_DIPLOMA}\b", re.I)
_OR_DEGREE = re.compile(rf"\b{_DIPLOMA}(?:/ged| or (?:ged|equivalent))?,? or (?:an? )?(?=bachelor|associate|college degree)", re.I)
_SCHOOL_OTHER = re.compile(r"\b(?:he|she|I|who)\s+$|\b(?:tuition|reimburse\w*|scholarships?|help\w*|assist\w*|support\w*|earn(?:ing)?|pursu\w*|obtain(?:ing)?|"
                           r"teach\w*|students?|in lieu of|beyond|after|post)\b[^.;\n]{0,55}$", re.I)
_ED_WISH = re.compile(r"^(?:preferred|desired|optional|nice[- ]to[- ]have|bonus)(?: (?:qualifications?|skills|education|experience|requirements?))*$", re.I)
_ED_SOFT = re.compile(r"\b(?:preferred|desirable|desired|optional|a plus|an asset|helpful|not (?:required|mandatory)|nice to have)\b", re.I)


def school_enough(title, text):
    """Positive evidence of a school-level route. A degree or experience by itself isn't one."""
    if _NURSING.search(title) or _LICENSED.search(title) or _ACCREDITED.search(text): return False
    if not any(not _SCHOOL_OTHER.search(text, max(0, m.start()-70), m.start()) for m in _SCHOOL.finditer(text)): return False
    if _NURSING.search(text): return False
    if not _HIGHER.search(text): return True
    text = re.sub(r"(?i)\bor[ \t]*\n[ \t•*-]*", "or ", text)
    soft = False
    for line in text.splitlines():
        line = line.strip(" \t•·▪-*:–")
        if not line: continue
        if len(line) < 65 and not _HIGHER.search(line):
            if _ED_WISH.fullmatch(line): soft = True
            elif DEGREE_HEAD_HARD.search(line): soft = False
        for part in re.split(r"[;•\n]|(?<!\b[A-Za-z])\.\s+", line):
            if not _HIGHER.search(part): continue
            part = re.sub(r"\b(?:high[ -]?school|general education) degree\b|\bdegree of\b", "diploma", part, flags=re.I)
            m = _HIGHER.search(part)
            if not m: continue
            # Only "or" BETWEEN the degree and diploma can make them alternatives.
            # "High school diploma or GED, Bachelor's degree required" has no such "or".
            school_last, school_first = _OR_SCHOOL.search(part, m.end()), _OR_DEGREE.search(part)
            route = (school_last and not _SCHOOL.search(part, m.end(), school_last.start())) or (school_first and school_first.start() < m.start())
            if route and not re.search(r"\b(?:also|plus|and an?|in addition|mandatory|equivalent experience)\b", part, re.I): continue
            before, after = part[:m.start()], part[m.end():]
            if re.search(r"\b(?:require[sd]?|must|mandatory|minimum)\b", re.sub(r"not required", "", after, flags=re.I), re.I):
                # "College degree preferred, High School diploma required"
                if not ((hs := _SCHOOL.search(after)) and _ED_SOFT.search(after[:hs.start()])): return False
            if re.search(r"(?:\b(?:must|requires?|minimum|mandatory)\b)[^,:]{0,40}$", before, re.I): return False
            if soft or re.search(r"\b(?:prefer(?:red)?|preference (?:for|given to)|optional)\s*:?\s*(?:an? )?$", before, re.I): continue
            wish = _ED_SOFT.search(after)
            if not wish or re.search(r"\b(?:and|experience|years?|equivalent|bachelor\w*|master['’]?s|associate['’]?s)\b", after[:wish.start()], re.I): return False
    return True


def mend_school(rec, text):
    perks = rec.get("perks") or []
    if "No degree required" in perks or "Degree or equivalent experience" in perks or "RN license" in (rec.get("tags") or ()): return False
    if not school_enough(rec.get("title") or "", text): return False
    rec["perks"] = perks + ["No degree required"]
    return True


for _t in ("High school diploma or approved equivalent.", "High school diploma required.\nCollege degree is preferred with a business, sales or marketing focus.",
           "High school diploma or equivalent required; post-secondary education in Business, Logistics, Operations, or a related field is an asset.",
           "Bachelor's degree or high school diploma with 4 years", "High school diploma or GED required.\nPreferred Qualifications:\nBachelor's degree",
           "Bachelor's degree OR\nHigh school diploma and 4 years", "High school diploma or associate's degree",
           "HS diploma or GED required", "No formal education required", "High school diploma or general education degree (GED)"):
    _r = {"perks": ["Equity"]}
    assert mend_school(_r, _t) and _r["perks"] == ["Equity", "No degree required"] and not mend_school(_r, _t), _t
for _t in ("High school teacher", "Degree or equivalent experience", "High school diploma or GED required.\nBachelor’s degree or equivalent experience.",
           "High school diploma and a college degree", "GED\nBachelor's degree required, Master's preferred.", "High school diploma\nCurrent RN license required",
           "High school diploma required; 60 semester hours", "GED\nPreferred:\nBachelor's degree\nRequired:\nAssociate degree",
           "We help students earn a high school diploma. BA in education required.", "High school diploma\nGraduation from an accredited school of nursing",
           "High school diploma or GED, Bachelor's degree required", "Bachelor's degree and high school diploma or GED",
           "We help students earn a high school diploma.", "Tuition to earn your GED"):
    assert not mend_school({}, _t), _t
for _t in ("Respiratory Therapist - PRN", "CT Tech", "CT/Radiology Technologist - PRN", "Radiologic Technologist", "Traveling Registered Dental Hygienist", "Medical Social Worker"):
    assert not mend_school({"title": _t}, "High school diploma"), _t
for _t in ("MRI Technologist Aide", "Physical Therapy Aide", "Physician Support Rep III", "Dental Assistant w/ X-ray", "Lab Tech II", "Hotel Maintenance Engineer"):
    assert mend_school({"title": _t}, "High school diploma"), _t
assert not mend_school({}, "High School Diploma or GED\nGraduate of an accredited school of radiologic technology") and not mend_school({}, "Tony was born abroad. He graduated from high school early.")
assert not mend_school({"title": "Registered Nurse ICU"}, "High school diploma") and not mend_school({"perks": ["Degree or equivalent experience"]}, "GED")


def mend_degree(rec, text=None):
    """"No degree required" goes from a posting that asks for one; where the same in experience will do, "Degree or equivalent experience" takes its place."""
    global _degrees
    if "No degree required" not in (rec.get("perks") or ()): return False
    if _degrees is None:
        try: _degrees = {i_: k_ for k_, ids_ in json.loads(DEGREE_STORED.read_text(encoding="utf-8")).items() for i_ in ids_}
        except (OSError, ValueError): _degrees = {}
    says = (None if text else _degrees.get(rec.get("id"))) or degree_says(text or rec.get("desc") or rec.get("excerpt") or "")
    if says == "none": return False
    if (text or rec.get("desc")) and school_enough(rec.get("title") or "", text or strip_html(rec["desc"])): return False
    rec["perks"] = [y for x in rec["perks"] for y in (["Degree or equivalent experience"] if says == "equal" else []) if x == "No degree required"] + [x for x in rec["perks"] if x != "No degree required"]
    return True


_r = {"id": "t", "perks": ["Equity", "No degree required"], "desc": "<p>Bachelor’s degree or equivalent experience.</p>"}
assert mend_degree(_r) and _r["perks"] == ["Degree or equivalent experience", "Equity"] and not mend_degree(_r)
_r = {"id": "t", "perks": ["No degree required"]}
assert mend_degree(_r, "You hold a bachelor’s degree") and _r["perks"] == [] and not mend_degree({"id": "t", "perks": ["No degree required"]}, "No degree required")


# What a posting says of visa sponsorship. "Visa sponsorship" stood on every posting with those two words and no refusal in the few forms
# NO_VISA reads: "Sponsorship Available: No", "without the need for employer visa sponsorship" and "does not provide employment-based visa
# sponsorship" kept it. 24 Dec 2026: of 8,005 open jobs with the mark about 4,000 refuse and 700 say nothing, and a visitor who needs a visa applied there for nothing.
VISA_SAY = re.compile(r"sponsor", re.I)
VISA_TOPIC = re.compile(r"\bvisas?\b|immigra|\bh-?\s?1-?b\b|\bh-?1b1\b|\btn\b|\be-?3\b|\bo-?1\b|\bj-?1\b|\bopt\b|\bcpt\b|green card|permanent residen|work[- ](?:permit|authori[sz]ation|eligibility|status)|authori[sz](?:ed|ation)\b|right to work|legally (?:authori[sz]ed|eligible|able)|eligible to work|skilled worker|international (?:candidate|applicant|student|hire)|foreign national|employment (?:status|eligibility)|\bwork sponsor for", re.I)
# what else has a sponsor and the word "authorized", "visa" or "available" near it: a programme's customer, a class, a licence, an airport, the card network Visa
VISA_FAR = re.compile(r"\b(?:government|airport|foundation|industry|corporate|technical|named|academic) sponsors?\b|\b[Tt]he Sponsor\b|\bsponsor (?:agreements?|and requirement|banks?)\b|\bBIN\b|\b[Cc]ard network|\b(?:class|CDA|exam|academy|polygraph|training|course|tuition|deal) (?:\w+ )?sponsor|"
                      r"licensing (?:exam|and)|sponsorship and activation|(?<!sponsor )(?<!work )(?<!and )\bVisa(?:['’]s\b| (?:is|Payments?|Inc|Direct|brand|Global|Consulting|Europe|Canada|Cash|[Cc]lients?|products?)\b)|\bMastercard\b|\bCertification sponsor|\bemployers sponsoring\b|\(sponsorship provided\)|sponsored population|the employer is willing visa|Law Enforcement Academy|applicant successfully passes")
VISA_REAL = re.compile(r"\bvisas?\b|immigra|\bh-?\s?1-?b|\btn\b|\be-?3\b|\bo-?1\b|\bj-?1\b|\bopt\b|green card|permanent residen|permit\b|(?:work|employment) authori[sz]ation|right to work|authori[sz]ed to work|eligible to work|skilled worker|international|foreign national|relocat|applicants?\b|candidates?\b", re.I)
VISA_OTHER = re.compile(r"clearance|licens(?:e|ure)|certificat|executive sponsor|sponsors?(?:ed|ing)?\s+(?:by|events?|activit\w+|clinical|trials?|stud(?:y|ies)|projects?|research|programs?|programmes?|health|medical|insurance|plans?|benefits?|training|social|teams?|initiatives?|content|coverage|retirement|401)|(?:company|employer|school|government|state|federally|university|industry|utility|uams|firm|bank|corporate|investigator|hospital)[- ]sponsored (?!(?:\w+ ){0,2}(?:visa|work|h-?1b|immigration|employment))|sponsorship (?:deals?|sales|partner\w*|packages?|activation|opportunit\w+ for (?:events|brands)|negotiation|revenue|agreements?|propert\w+|contracts?|program)|brand|event sponsor|sponsors? (?:and|or|of|to) (?:partners|stakeholders|clients|donors|vendors|the study|investigators|project)", re.I)
_VW = r"(?:(?!but\b)[\w'’&/().,+-]+[ ]+)"          # "We do not offer relocation, but we do offer visa sponsorship"
VISA_NO = re.compile(
    r"\b(?:not|no|never|neither|nor|unable|cannot|can['’]?t|won['’]?t|don['’]?t|doesn['’]?t|isn['’]?t|aren['’]?t|ineligible|decline[sd]?)\b[ :,]*" + _VW + r"{0,14}?[\w'’(/-]{0,20}sponsor"
    r"|without\b[ :,]*" + _VW + r"{0,14}?[\w'’(/-]{0,20}sponsor"
    r"|\bunable to (?:hire|consider|accept|employ|offer employment)\b[^.;]{0,240}sponsor|\bnot (?:be )?(?:currently |presently |able to |intend to |planning to )*(?:hir\w+|consider\w*|accept\w*|employ\w*)\b[^.;]{0,260}sponsor"
    r"|\b(?:prohibited|barred|precluded|restricted) from\b[^.;]{0,60}sponsor|\bneed for (?:\w+ ){0,3}sponsorship\b[^.;]{0,20}\bdisqualif"
    r"|sponsor\w{0,6}[^.;!?]{0,200}?\b(?:is|are) not (?:currently |presently )?(?:available|offered|provided|possible|supported|eligible)\b"
    r"|\b(?:keine?|geen|aucune?|n[ãa]o|sem|sin|ning[uú]na?|nessuna?|ingen|inget|inte|ikke|nie|bez|brak)\b[^.;]{0,60}sponsor|\bpas (?:de |d['’])?[^.;]{0,30}sponsor|sponsor\w{0,6}(?: \w+){0,8} nicht\b"
    r"|sponsor\w{0,6}[^.;!?]{0,90}?\b(?:not|no longer|unable|cannot|can['’]?t|won['’]?t|isn['’]?t|aren['’]?t|unavailable|ineligible|n/a)\b"
    r"|\bunsponsored (?:right|work|employment)\b|sponsor\w{0,6}(?: job| position| role)?(?: (?:is |are |be )?(?:available|offered|provided|eligib\w+|status))?(?: for this (?:role|position|job))?(?: \(?Y ?/ ?N\)?)?\s*[:?–-]+\s*(?:no\b|none|n/a|n\b(?!\s*[/'’])|not |unavailable|false)"
    r"|\bno (?:\w+ ){0,3}sponsor"
    r"|\b(?:prohibits?|precludes?|forbids?|disallows?|excludes?|rules? out)\b[^.;!?]{0,60}\bsponsor|sponsor\w{0,6}[^.;!?]{0,40}\b(?:prohibited|precluded|forbidden|excluded)\b", re.I)
# "We offer visa sponsorship, but not relocation assistance": the refusal is of something else
VISA_ELSE = re.compile(r"(?i)(sponsor\w{0,6}[^.;!?]{0,40}?)[,;(–-]*\s*\b(?:but|though|although|however)\b(?:(?!sponsor|\bvisas?\b|h-?1b|\bit\b|\bthis\b)[^.;!?])*\b(?:relocat\w*|housing|accommodation|moving|travel|airfare|flights?)\b[^.;!?]*")
# ... and "We cannot offer visa sponsorship and cannot guarantee relocation"; "not available for this role but is available for other roles": what is said of other roles
VISA_TOO = re.compile(r"(?i)(sponsor\w{0,6}[^.;!?]{0,60}?)\s*,?\s*\band\s+(?:we\s+)?(?:cannot|can['’]t|do(?:es)? not|do(?:es)?n['’]t|(?:are|is|will) (?:not|unable)|won['’]t)\b(?:(?!sponsor|\bvisas?\b)[^.;!?])*\brelocat\w*[^.;!?]*")
VISA_ROLES = re.compile(r"(?i)(sponsor\w{0,6}[^.;!?]{0,90}?)[,;(–-]*\s*\b(?:but|though|although|however|and|while)\b\s+(?:(?:it|we|sponsorship|visa sponsorship)\s+)?(?:is|are|may|can|do|offer|sponsor|provide)\b[^.;!?]{0,60}?\bother (?:roles?|positions?|jobs?|teams?|openings?)\b[^.;!?]*")
VISA_PART = re.compile(r"(?:\bnot\b|n['’]t\b|\bunable\b)(?:(?! and all )[^.;,]){0,60}\b(?:every|each|all (?:\w+ )?(?:roles?|positions?|jobs?|candidates?|applicants?|cases|locations|hires)|all (?:visa )?(?:types?|circumstances|visas)|guarantee\w*|always|cover)\b|\bcannot (?:cover|guarantee)\b|\bnot (?:available|offered|possible) (?:for|in) all\b|\bnot all\b|\b(?:every|all) (?:roles?|positions?|candidates?)\b[^.;]{0,30}\bnot\b|regardless of (?:your |the )?(?:visa|immigration|sponsorship|need)|\bnot (?:be )?(?:a )?(?:problem|barrier|issue)|hesitate|at no (?:additional )?(?:cost|fee)|\bif (?:you|a candidate|the candidate|candidates)[^.;]{0,20}(?:\bnot\b|n['’]t)", re.I)
VISA_YES = re.compile(
    r"\b(?:we|company|university|employer|team|hospital|office|firm|and|also|to|will|can|may|does|do|happy|able|willing|open|proud|gladly|it|[A-Z]\w+)\s+(?:gladly |also |currently |actively |fully |successfully |regularly )?sponsors?\b(?! licen)"
    r"|sponsor\w{0,6}[^.;!?]{0,90}?\b(?:available|offered|provided|possible|considered|eligible|considers?|supported|included|welcome|accommodated|case[- ]by[- ]case|individual basis|optional|depend\w*)(?![a-z])"
    r"|\b(?:offers?|offering|provides?|providing|supports?|supporting|considers?|eligible for|includ\w+|with|full|plus|comprehensive|help with|assist\w* with|covers?|open to|welcome|accommodate|accepting (?:candidates|applicants)|optional)\b[^.;!?]{0,60}?sponsor"
    r"|sponsor\w{0,6}(?: (?:is |are )?(?:available|offered|provided))?\s*[:?–-]+\s*(?:yes\b|available|provided|we |possible|true)"
    r"|^\W*(?:\w+ ){0,4}sponsorships? (?:of|for) (?:an? |your )?(?:tn|h-?1b|j-?1|o-?1|e-?3|work|employment)\b|\b(?:visas?|permits?)\b(?: (?:is|are|will be|and|process))* sponsored\b(?! by (?!the (?:company|employer)|us\b))|\bwill be sponsored for\b|\bsponsored (?:working |work )?visa(?! appl)|\bsponsoring (?:work |employment )?visas?\b"
    r"|\bwill consider\b[^.;]{0,90}sponsor|\b(?:visa|h-?1b|work permit|immigration)[^.;!?]{0,25}sponsorship is required\b[^.;]{0,170}\bwill (?:manage|submit|handle|support|cover)", re.I)
VISA_BARE = re.compile(r"\b(?:visa|h-?1b|work permit|green card|immigration)s?\b[^.;!?]{0,25}\bsponsorships?\b", re.I)
VISA_DUTY = re.compile(r"\b(?:own|manag\w+|coordinat\w+|prepar\w+|advis\w+|partner(?:ing)? with|experience|knowledge|familiar\w*|expertise|process\w*|compliance|overs\w+|respond|(?<!fast-)track\w*|case management|immigration cases?|maintain\w*|ensur\w+|administ\w+|petitions?|assessments?|counsel|questions?|understanding of|contact|inquir\w+)\b", re.I)
VISA_ASK = re.compile(r"\?\s*$|\bwill you\b|\bdo you\b|\bwhether\b|\b(?:requir\w+|need\w*|seek\w*|looking for)\b[^.;!?]{0,60}sponsor|see below|details? (?:will|were)|\bnot provided\b|\bif (?:applicable )?(?:visa )?sponsorship\b", re.I)
VISA_SURE = re.compile(r"\bwelcom\w*[^.;]{0,60}\b(?:requir|need)\w*[^.;]{0,30}sponsor|(?<!whether )(?<!whether visa )sponsor\w{0,6}[^.;!?]{0,90}\b(?:available|offered|provided|possible|considered|reviewed|welcome\w*|encouraged|eligible|individual basis)\b|(?<!whether you )(?<!if you )\b(?:we|will|can|happy to|able to|open to|accepting (?:candidates|applicants) requiring)\b(?! you\b)[^.;!?]{0,40}sponsor|sponsorship is required\b[^.;]{0,170}\bwill\b|\bwill consider\b[^.;]{0,90}sponsor", re.I)
FIELD_SAYS = re.compile(r"(?i)(?:yes|no|none|n/a|not (?:available|offered|authori[sz]ed|eligible|provided|applicable|at this time)|unavailable|available|true|false)\b[.,!]?\s*(?:$|[(–-]|for\b|at\b)")         # the answer on the line below "Sponsorship available:"
# neither: only for some jobs ("offered exclusively for Principal-level roles and above"), or a pointer to more about it
VISA_SOME = re.compile(r"(?i)\b(?:offered|available|provided)\s+(?:exclusively|only|solely) (?:for|to)\b|sponsor\w{0,6}[^.;]{0,20}\b(?:is|are) limited\b|\bfor (?:more |further )?information (?:on|about|regarding)\b|sponsorship (?:information|guidelines|policy|details)\b|\bdetails will be\b|misrepresent|\bnot disclosed\b|^This includes\b|\bmay differ\b|\b(?:available|offered|provided|possible) (?:for|in|to) other (?:roles|positions|jobs|teams|openings)\b|\bonly (?:our|the) (?:\w+ ){1,3}(?:offices?|teams?|locations?)\b|\bat the (?:masters?|bachelors?)\b[^.;]{0,40}\blevel")
VISA_FEW = re.compile(r"(?i)\b(?:certain|some|select(?:ed)?|specific|limited|eligible) (?:\w+ )?(?:roles|positions|jobs)\b")          # "for select positions": whether for this one, it does not say
# but "only to qualified candidates for this role" is about this role
VISA_WHOM = re.compile(r"(?i)\b(?:(?:only|exclusively|solely)|(?:is|are) limited) (?:for|to) (?:(?:\w+ ){0,3}(?:candidates?|applicants?|individuals|people)\b|(?:this|the) (?:role|position|job)\b)|sponsorship policy (?:does|prohibits|precludes)")
VISA_NONE = re.compile(r"(?i)\bno (?:\w+ ){0,2}sponsorship (?:is )?(?:available|offered|provided)|sponsor[^.;!?]*\bbut (?:it is |is |are )?not (?:available |offered |provided )?(?:for |in )?this (?:role|position|job|opportunity|opening)\b")
VISA_HERE = re.compile(r"(?i)\b(?:this|the) (?:specific |particular |current )?(?:role|position|job|opportunity|posting|opening|vacancy|requisition)\b")
# the kinds of visa: "We can sponsor TN visas, but we cannot sponsor H-1B visas" answers neither yes nor no
VISA_NAMED = re.compile(r"(?i)\bh-?\s?1-?b1?\b|\btn\b|\be-?3\b|\bj-?1\b|\bo-?1\b|\btransfers?\b|\bopt\b|\bcpt\b|\bgreen card")
# plain words of a work visa, so "Mastercard cannot sponsor employment visas for this role" is not the card network (VISA_FAR)
VISA_WORK = re.compile(r"(?i)\bimmigra|\bh-?\s?1-?b\b|\b(?:employment|work)(?:-based| authori[sz]ation)? (?:visas?|permits?|sponsor)|\bvisa sponsorship|\bsponsor\w{0,6} (?:\w+ )?visas\b")
# "We sponsor visas and do not require US work experience": what is not asked for is no visa
VISA_NEED = re.compile(r"(?i)\b(?:do|does|will|are|is)(?: not|n['’]t) (?:required?|need)\b(?:(?!sponsor|\bvisas?\b)[^.;!?,]){0,60}?\b(?:experience|citizens?|degree|licen[cs]e|fluen\w+|residents?)\b(?!\W+sponsor)")
VISA_CLIENT = re.compile(r"(?i)\bfor (?:our |its |their |the firm['’]s |corporate )?(?:clients?|customers?|members)\b")
VISA_KIND = re.compile(r"(?i)\btransfers?\b|\btn\b|\be-?3\b|\bj-?1\b|\bo-?1\b|already (?:hold|in)")
VISA_ABBR = re.compile(r"\b(U\.S\.A?|U\.K|etc|e\.g|i\.e|Inc|Ltd|Co|vs|approx|No)\.(?=[\s,)])", re.I)


def visa_lines(htm):
    """The sentences of a posting that speak of sponsoring, a short heading ("Sponsorship available:") with the answer below it."""
    L = degree_lines(htm); out = []
    for i, s in enumerate(L):
        if not VISA_SAY.search(s): continue
        s = re.sub(r"(?i)\bun-able\b", "unable", s); s = re.sub(r"(?i)\bbut (?:is |are )?not limited to\b|\bwhether or not\b|\bnot only\b|\bno matter\b", "", VISA_ABBR.sub(lambda m: m.group(1).replace(".", ""), s.replace("U.S.", "US").replace("U.K.", "UK")))
        head = len(s) <= 90 and (s.rstrip()[-1:] in ":?" or not re.search(r"[.!;]", s)) and s[0] != "•"
        nxt = L[i + 1].strip("•·▪-* ") if i + 1 < len(L) else ""
        if head and FIELD_SAYS.match(nxt): out.append((s.rstrip(" :?") + ": " + nxt, False)); continue
        if "?" in s: s = re.sub(r"(?i)([^.?!]*)\?\s+(?=(?:yes|no|n/a)\b[.,!]?\s*(?:$|(?-i:[A-Z(])))", lambda m: m[0] if re.search(r"(?i)\b(?:you|applicants?|candidates?)\b", m[1]) else m[1] + ": ", s)          # "Is visa sponsorship available? No."
        for p in re.split(r"(?<=[a-z0-9)!?])[.!]\s+(?=[A-Z\"“(•*])|(?<=[a-z]{4})\.(?=[A-Z][a-z]+ )|(?<=\?)\s+|\s•\s|;\s|\s[*|]\s", s):
            if VISA_SAY.search(p): out.append((p, head))
    return out


def visa_says(htm):
    """What a posting says of visa sponsorship: "yes" (offered, or possible), "no", or "" (nothing that answers)."""
    yes = no = bare = False; for_yes, for_no = [], []
    for s, head in visa_lines(htm):
        s = VISA_NEED.sub("", VISA_ROLES.sub(r"\1", VISA_TOO.sub(r"\1", VISA_ELSE.sub(r"\1", s))))
        if not VISA_TOPIC.search(s) and (VISA_OTHER.search(s) or not re.search(r"(?i)sponsorships?\b(?: is| are)?(?: \w+){0,3} ?(?:available|offered|provided|eligib|:|\?)|\bsponsorship\b.{0,40}\bnot\b|\b(?:no|not|without|future)\b.{0,60}sponsorship", s)): continue
        if re.search(r"(?i)clearance|licensure", s) and not re.search(r"(?i)\bvisas?\b|h-?1b", s) or (far := VISA_FAR.search(s)) and not (far[0][:4] in ("Visa", "Mast") and VISA_WORK.search(s)) or VISA_SOME.search(s) and not (VISA_WHOM.search(s) and VISA_HERE.search(s) or VISA_NONE.search(s)) or VISA_FEW.search(s) and not VISA_HERE.search(s): continue
        if s.rstrip()[-1:] == "?": continue               # a question of the application form
        if VISA_NONE.search(s): no = True; for_no.append(s); continue
        if VISA_NAMED.search(s) and re.search(r"(?i)sponsor[^.;!?]*\bbut not (?:for )?(?:the |a )?(?:h-?\s?1-?b|tn|e-?3|j-?1|o-?1|green cards?)\b", s): continue          # "TN visas but not H-1B visas"
        if VISA_PART.search(s):
            if re.search(r"(?i)we can (?:support|help|assist)", s) or re.search(r"(?i)\b(?:we|do|can|will|may)\b[^.;]{0,40}(?<!not )sponsor|sponsor\w{0,6} may\b", re.sub(r"(?i)\b(?:not|n['’]t)\b.*", "", s)): yes = True; for_yes.append(s)
            continue
        half = re.split(r"(?i)[,;]?\s*\b(?:but|however|although|though|while|whereas)\b", s)          # "TN visas yes, H-1B no" in one sentence
        if len(half) == 2 and all(VISA_SAY.search(x) for x in half) and len({bool(VISA_NO.search(x)) for x in half}) == 2:
            y_, n_ = sorted(half, key=lambda x: bool(VISA_NO.search(x)))
            if VISA_YES.search(y_) and (VISA_NAMED.search(n_) or VISA_KIND.search(y_)): yes = no = True; for_yes.append(y_); for_no.append(n_); continue
        if VISA_NO.search(s) or re.search(r"(?i)\bmay not be able to\b[^.;]{0,260}sponsor", s): no = True; for_no.append(s); continue
        if s.rstrip()[-1:] in ":?" or VISA_ASK.search(s) and not VISA_SURE.search(s): continue
        if VISA_CLIENT.search(s): continue                            # immigration work for the firm's clients
        if VISA_YES.search(s) and not (VISA_DUTY.search(s) and not re.search(r"(?i)\b(?:we|will|can|may|is|are|offer\w*|provides?|considers?)\b|\bavailable", s)) and (VISA_REAL.search(s) or re.search(r"(?i)sponsorship", s)): yes = True; for_yes.append(s)
        elif VISA_BARE.search(s) and not VISA_DUTY.search(s) and (s[0] == "•" or len(s) <= 90): bare = True
    if yes and no:             # "We sometimes sponsor. This position is not eligible": what is said of this job counts, unless one kind of visa is offered and another refused
        here_y, here_n = any(VISA_HERE.search(s) for s in for_yes), any(VISA_HERE.search(s) for s in for_no)
        return "" if here_y == here_n or any(VISA_KIND.search(s) for s in for_yes) else "yes" if here_y else "no"
    return "yes" if yes else "no" if no else "yes" if bare else ""


# The same of "Relocation support": "Relocation Assistance Provided: No" kept the mark, for perks() looks for the two words and NO_RELO for a few forms of refusal
# (about 2,600 of 22,518 open jobs, 24 Dec 2026). And "a four-day weekend every fifth week" is no 4-day week.
RELO_NO = re.compile(r"\brelocat\w*(?:[ /,&-]+(?:and|or|assistance|support|package|benefits?|bonus|allowance|expenses?|reimbursement|offered|provided|available|eligib\w+|authori[sz]ed|is|for|this|position|role|job|visa|sponsorship|immigration|housing|stipends?)){0,9}\s*(?:[:?–-]+\s*(?:is )?(?:no\b|none|n/a|not |unavailable|false)|\b(?:is|are|will|has|have)?\s?(?:not|n['’]t|unavailable)\b)"
                     r"|\b(?:not|no|unable|cannot|can['’]?t|won['’]?t|don['’]?t|doesn['’]?t|isn['’]?t|neither|nor|without|ineligible)\b" + r"(?:[ :,]+(?!but\b|however\b)[\w'’&/().-]+){0,9}?[ ,:]+relocation (?:assistance|support|package|benefits?|bonus|allowance|expenses?|reimbursement)", re.I)
RELO_YES = re.compile(r"relocat\w*(?: \w+){0,3} (?:is |are |may |will |can )(?:be )?(?:available|offered|provided|considered|authori[sz]ed|included)|relocat\w*(?: \w+){0,4}\s*[:?-]+\s*(?:yes|available|up to|\$|may )|\b(?:offer\w*|provid\w+|includ\w+|eligible for|generous|paid|competitive|up to)\b[^.;!?]{0,60}relocat", re.I)


def relo_refused(htm):
    """True when a posting that speaks of help with a move says that it gives none."""
    L = degree_lines(htm); no = yes = False
    for i, s in enumerate(L):
        if "relocat" not in s.lower(): continue
        s = VISA_ABBR.sub(lambda m: m.group(1).replace(".", ""), s.replace("U.S.", "US")); nxt = L[i + 1].strip("•·▪-* ") if i + 1 < len(L) else ""
        if len(s) <= 90 and s[0] != "•" and not re.search(r"[.!;]$", s) and FIELD_SAYS.match(nxt): s = s.rstrip(" :?") + ": " + nxt
        for p in re.split(r"(?<=[a-z0-9)!?])[.!]\s+(?=[A-Z\"“(•*])|(?<=\?)\s+|\s•\s|;\s|\s[*|]\s", s):
            if "relocat" not in p.lower() or re.search(r"(?i)\bnot (?:all|every|required|only|necessary|be required)\b|\bwhether or not\b|\bguarantee|(?:not|n['’]t) (?:be )?(?:need|have to|require|worry|want|looking|let)", p): continue
            if RELO_NO.search(p): no = True
            elif RELO_YES.search(p): yes = True
    return no and not yes


for _t, _w in (("<p>Sponsorship Available:</p><p>No</p>", "no"), ("Company policy prohibits visa sponsorship.", "no"), ("We offer visa sponsorship, but not relocation assistance.", "yes"), ("We offer visa sponsorship, but not for this role.", "no"), ("<p>VISA Sponsorship:</p><p>Travel Requirements:</p>", ""), ("Sponsorship Available: Yes", "yes"), ("Authorized to work in the U.S. without the need for employer visa sponsorship now or in the future.", "no"),
               ("<p>Work Authorization and Visa Sponsorship</p><p>At this time, Acme, Inc. does not provide employment-based visa sponsorship for this position.</p>", "no"), ("<li>Visa sponsorship and relocation support.</li>", "yes"),
               ("Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate.", "yes"), ("Visa sponsorship may be available depending on individual circumstances.", "yes"),
               ("This role will consider visa sponsorship for the right person.", "yes"), ("<li>Own visa sponsorship, renewals and relocations with outside counsel.</li>", ""), ("We will sponsor your Top Secret clearance. Clearance sponsorship available.", ""),
               ("Please tell us whether you will now or in the future require visa sponsorship.", ""), ("Lead the valuation of sponsorship packages and executive sponsors.", ""), ("H-1B sponsorship available. J-1 waiver sponsorship is not available.", ""),
               ("This is not a visa sponsored position and all applicants must be legally authorized to work in South Africa.", "no"), ("Unsponsored right to work in the United States", "no"), ("Visa Sponsored Job: No", "no"),
               ("This role is eligible for TN sponsorship.Successful sponsorship will require state licensure and completion of the VisaScreen.", "yes"), ("Employer will sponsor visas for specific positions.", ""), ("Employment visa sponsored by the company", "yes"),
               ("Sponsorship is available for this position and other select roles", "yes"), ("We welcome applications from candidates who require visa sponsorship.", "yes"), ("We will not sponsor individuals at the Masters or Bachelors level for employment visas for this job opening.", ""),
               ("Temporary work authorization or the need for sponsorship may disqualify you from employment.", "no"), ("Until federal law changes, Acme is prohibited from offering sponsorship for any immigrant visas.", "no"),
               ("<p>GM does not provide immigration-related sponsorship for this role.</p><p>This includes direct company sponsorship and any work authorization requiring a written submission.</p>", "no"),
               ("We are un-able to sponsor an employment visa at this time.", "no"), ("Please note the Company may not be able to employ candidates who have United States work authorization related to certain US visa categories, or support future H-1B sponsorship at this time.", "no"),
               ("US work authorization sponsorship (H-1B, TN) is offered exclusively for Principal-level roles and above.", ""), ("Support the Sponsor’s Entitlement Programs as well as Authentication and Authorization.", ""), ("<li>ECE class sponsorship may be available.</li>", ""),
               ("Acme occasionally offers work authorization sponsorship for critical roles. However, this opportunity currently does not offer work authorization sponsorship.", "no"), ("We are unable to offer H1B visa sponsorship for this position. We are able to sponsor a TN visa for Canadian citizens.", ""),
               ("<li>Residence and work permit sponsored</li>", "yes"), ("We are open to sponsoring employment visas for this role; however sponsorship is not available for all visa types.", "yes"), ("We're happy to sponsor international candidates. While we cannot guarantee your visa, we have been successful in sponsoring candidates.", "yes"),
               ("Sponsorship of new applicants for employment authorization, or any other immigration-related support, is not available for this position.", "no"), ("Is Sponsorship Available?", ""), ("This role is eligible for TN sponsorship", "yes"),
               ("U.S. work visa sponsorship (such as TN, O-1, H-1B, etc.) is not available for this role.", "no"), ("We are unable to consider applicants with a Green Card, on a work visa, or who need work visa sponsorship now or later.", "no"),
               ("Are you authorized to work in the United States without employer sponsorship?", ""), ("Visa sponsorship is available only to qualified candidates for this role.", "yes"), ("Our visa sponsorship policy does not permit us to sponsor this position.", "no"),
               ("Mastercard cannot sponsor employment visas for this role.", "no"), ("Visa sponsorship is available for other positions at our company.", ""), ("Only our London office offers visa sponsorship for its vacancies.", ""),
               ("We can sponsor TN visas, but we cannot sponsor H-1B visas.", ""), ("We sponsor H-1B visas for this job but cannot sponsor J-1 visas.", "yes"), ("While we do sponsor H-1B visas for some jobs, this role is not eligible for sponsorship.", "no"),
               ("Experience sponsoring work visas for clients is required.", ""), ("We sponsor visas and do not require previous US work experience.", "yes"), ("You do not need to be a US citizen because we offer visa sponsorship.", "yes"),
               ("Will not require citizen sponsorship", "no"), ("Applicants must not require, now or in the future, visa sponsorship.", "no"), ("Visa " + "sponsor" * 400, ""),
               ("We cannot offer visa sponsorship and cannot guarantee relocation.", "no"), ("Visa sponsorship is available only for this position.", "yes"), ("Visa sponsorship is not available for this role but is available for other roles.", "no"),
               ("Visa sponsorship is available for other roles but not for this role.", "no"), ("Visa sponsorship policy: No sponsorship available.", "no"), ("We can sponsor TN visas but not H-1B visas.", ""), ("Visa sponsorship available (Y/N): N", "no"),
               ("We do not offer relocation, but we do offer visa sponsorship.", "yes"), ("Is visa sponsorship available? No.", "no"), ("Is visa sponsorship available? Yes.", "yes"), ("Do you require visa sponsorship? No", ""), ("Do you require sponsorship? Yes/No", ""),
               ("Wij bieden geen visa sponsorship aan.", "no"), ("Pas de visa sponsorship.", "no"), ("Não oferecemos visa sponsorship.", "no"), ("Visa sponsorship and relocation assistance are not available.", "no"),
               ("Visa sponsorship for this and other roles is not available.", "no"), ("We sponsor visas and cannot guarantee relocation.", "yes")):
    assert visa_says(_t) == _w, (_t, visa_says(_t), _w)
for _t, _w in (("Relocation Assistance Provided: No", True), ("<p>Relocation Assistance Eligible:</p><p>No</p>", True), ("<p>Relocation Assistance Available</p><p>No Stone Unturned Foundation</p>", False), ("We are not able to offer visa sponsorship or relocation assistance at this time.", True),
               ("Not based in Denver? We offer a relocation bonus.", False), ("<li>Relocation assistance</li>", False), ("While we are unable to provide visa sponsorship, we are happy to support relocation to Prague.", False), ("Not all positions are eligible for relocation assistance.", False)):
    assert relo_refused(_t) == _w, (_t, relo_refused(_t), _w)


PERK_STORED = Path(__file__).with_name("perk_stored.json")      # {mark: [ids]}: the open jobs of 24 Dec 2026 whose full text, read on our server, does not bear the mark out; the records keep their texts for 14 days only
WEEK_4 = re.compile(PERKS[3][2].replace("week", r"week(?!\s?end)"), re.I)
_perk_off = None


def mend_perks(rec, text=None):
    """The marks "Relocation support" and "4-day week" go from a posting whose text refuses them or speaks of something else ("Visa sponsorship": mend_visa)."""
    global _perk_off
    if not any(p_ in ("Relocation support", "4-day week") for p_ in rec.get("perks") or ()): return False
    if _perk_off is None:
        try: _perk_off = {k_: set(ids_) for k_, ids_ in json.loads(PERK_STORED.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError): _perk_off = {}
    t_ = text or rec.get("desc") or ""
    off = lambda p_: rec.get("id") in _perk_off.get(p_, ()) and not t_ or bool(t_) and (p_ == "Relocation support" and relo_refused(t_) or p_ == "4-day week" and not WEEK_4.search(t_))
    keep_ = [p_ for p_ in rec["perks"] if not off(p_)]
    if len(keep_) == len(rec["perks"]): return False
    rec["perks"] = keep_
    return True


# What a posting says of a visa is asked once, of its whole text, when the posting is read; the record keeps the answer as two marks, never both: "visa_no" for a refusal, the
# perk "Visa sponsorship" for an offer. "vt" says that it was asked, and by which rules (raise VISA_V when visa_says changes, and make VISA_STORED again): nothing read later
# (the description, cut at 12,000 characters and gone after 14 days, or the kept file) may turn the answer round. 24 Dec 2026, the second reader's finding.
VISA_V = 1
VISA_STORED = Path(__file__).with_name("visa_stored.json.gz")   # {"no"|"yes"|"": [ids]}: the answers read on our server in the whole texts of the open jobs of 24 Dec 2026
_visa_st = None


def set_visa(rec, said):
    """Puts the answer "yes", "no" or "" on the record; True when it said something else."""
    perks_, done = rec.get("perks") or [], False
    if ("Visa sponsorship" in perks_) != (said == "yes"): rec["perks"] = [p_ for p_ in perks_ if p_ != "Visa sponsorship"] + ["Visa sponsorship"] * (said == "yes"); done = True
    if bool(rec.get("visa_no")) != (said == "no"):
        if said == "no": rec["visa_no"] = 1
        else: del rec["visa_no"]
        done = True
    return done


def mend_visa(rec, text=None):
    """The answer of the whole text (the norm wrapper), or of VISA_STORED and what is left of the text for a record from before this rule. Until 24 Dec 2026 a refusal was looked
    for page by page (build.says_sponsor), so the lists, which hold no text, and every posting older than 14 days said "This posting doesn\u2019t confirm sponsorship" of a plain
    refusal; and an offer had its mark only in the words PERK_RULES knows ("eligible for TN sponsorship" had none: every third offer)."""
    global _visa_st
    if text is None:
        if rec.get("vt") == VISA_V: return False
        if _visa_st is None:
            try: _visa_st = {i_: k_ for k_, ids_ in json.loads(gzip.decompress(VISA_STORED.read_bytes())).items() for i_ in ids_}
            except (OSError, ValueError, EOFError): _visa_st = {}
        rec["vt"] = VISA_V
        t_ = rec.get("desc") or ""; whole_ = 0 < len(t_) <= 7000          # a longer one may have lost its last lines (clean_html)
        said = visa_says(t_) if "sponsor" in t_.lower() else ""
        if not (said and whole_): said = _visa_st.get(rec.get("id"), said)
        if not said and not whole_ and rec.get("id") not in _visa_st:          # nothing to go by but the opening lines: what the record says stays
            if "sponsor" not in (rec.get("excerpt") or "").lower() or visa_says(rec["excerpt"]) != "no": return False
            said = "no"
    else:
        rec["vt"] = VISA_V
        said = visa_says(text) if "sponsor" in text.lower() else ""
    return set_visa(rec, said)


_held_v, _visa_st = _visa_st, {"a": "no", "b": "yes", "c": ""}
_r = {"desc": "<p>Must be authorized to work in the U.S. without sponsorship.</p>"}; assert mend_visa(_r) and _r["visa_no"] == 1 and not mend_visa(_r), _r
_r["desc"] = ""; assert not mend_visa(_r) and _r["visa_no"] == 1          # its text is gone: the answer stays
assert mend_visa(_r, "<p>We offer visa sponsorship.</p>") and "visa_no" not in _r and _r["perks"] == ["Visa sponsorship"] and mend_visa(_r, "<p>Event sponsors.</p>") and _r["perks"] == [], _r
_r = {"id": "a", "perks": ["Visa sponsorship", "Equity"]}; assert mend_visa(_r) and _r == {"id": "a", "perks": ["Equity"], "visa_no": 1, "vt": VISA_V}, _r
for _i, _t, _w in (("a", "We offer visa sponsorship for this role.", (["Visa sponsorship"], None)), ("b", "We cannot sponsor visas.", ([], 1)), ("c", "We offer visa sponsorship for this role.", (["Visa sponsorship"], None))):
    _r = {"id": _i}; mend_visa(_r, _t); assert not mend_visa(_r) and (_r.get("perks") or [], _r.get("visa_no")) == _w, _r          # a text read today has the word over the kept file
_r = {"excerpt": "We cannot sponsor visas."}; assert mend_visa(_r) and _r["visa_no"] == 1
_r = {"visa_no": 1, "desc": "<p>Cut.</p>" * 900}; assert not mend_visa(_r) and _r["visa_no"] == 1
_visa_st = _held_v; del _held_v


_r = {"id": "t", "perks": ["Equity", "Visa sponsorship", "Relocation support", "4-day week"]}
assert not mend_perks(_r) and mend_perks(_r, "Visa sponsorship: No. Relocation assistance: No. A four-day weekend every fifth week.") and _r["perks"] == ["Equity", "Visa sponsorship"]
assert not mend_perks({"id": "t", "perks": ["Visa sponsorship", "4-day week"]}, "We offer visa sponsorship and a 4-day work week.")


# The years of the records whose text is no longer kept (24 Dec 2026). A record keeps what it was read as on its first day, and the reading of years was put
# right many times since: of 11,292 open jobs read again from their full texts on our server 15.5% said other years, 926 of them asked for some where
# the record said none ("no experience asked"). A second reader agreed with the new figure in 9 of 10 and with the old one in 1 of 5.
# {"years": {id: [years asked, years preferred]}, "closes": {id: the last day to apply, for a job whose record names none},
# "hours": {id: "F", "P" or "FP"}}, made there by the reading below, closes_on() and work_hours.hours_offered() for every open job whose record says otherwise.
import gzip
import work_hours
YEARS_STORED = Path(__file__).with_name("years_stored.json.gz")
_years_st = None


STORED_UNTIL = "2027-01-03"          # by then every stored record has taken its figures and is saved with them; a posting changed later keeps what is read from its new text
def years_stored(of="years"):
    global _years_st
    if TODAY > STORED_UNTIL: return {}
    if _years_st is None:
        try: _years_st = json.loads(gzip.decompress(YEARS_STORED.read_bytes()))
        except (OSError, ValueError, EOFError): _years_st = {}
    return _years_st.get(of) or {}


def mend_hours(rec, text=None):
    """The hours a job is offered in, where its hiring system names none or only one of the two (work_hours.py, 24 Dec 2026): from its text, or for a
    stored record whose text is gone from YEARS_STORED. A job with no type takes the one its posting states; one offered both ways is marked
    "fullpart" and counts under both types (build.et_of). A contract or an internship keeps its type."""
    if rec.get("fullpart") or rec.get("etype") not in ("", None, "Full-time", "Part-time"): return False
    if text is None and rec.get("desc"): text = strip_html(rec["desc"])
    if text and rec.get("etype"):          # nine in ten texts never name the other one: nothing to look for
        other_ = "part" if rec["etype"] == "Full-time" else "full"
        if other_ not in text.lower() and other_ not in (rec.get("title") or "").lower() and not re.search(r"\bF/?T\b|\bP/?T\b", f"{rec.get('title') or ''}\n{text}"): return False
    got, one = work_hours.hours_offered(text, rec.get("title") or "") if text else (years_stored("hours").get(rec.get("id")) or "", True)
    if got == "FP" and (one or not rec.get("etype")): rec["etype"], rec["fullpart"] = rec.get("etype") or "Full-time", True          # one: a single phrase names both
    elif got in ("F", "P") and not rec.get("etype"): rec["etype"] = "Full-time" if got == "F" else "Part-time"
    else: return False
    return True


import pay_words
import min_age, open_to, tongues
WAGE_STORED = Path(__file__).with_name("wage_stored.json.gz")      # {"the hourly pay a record holds|the one its text states": [ids]}: every open hourly job of 24 Dec 2026, read on our server
_wage_st = None


def mend_wage(rec, text=None, field=""):
    """The hourly pay of a record put right (pay_words.py, 24 Dec 2026): with its cents ("$8.75", not "$9"), and never the extra pay for a night, a weekend or a call, nor
    the pay for an order. field: the board's own pay field, for a posting read now; a stored record whose text is gone takes the answer of WAGE_STORED."""
    global _wage_st
    old = rec.get("salary") or ""
    if not old.endswith("an hour"): return False
    new = pay_words.cents(old, field) if field else old
    if text is None and rec.get("desc"): text = strip_html(rec["desc"])
    if text: new = pay_words.fix(new, text, lambda t_: pay_from_text(t_, rec.get("location") or ""))
    elif not field:
        if _wage_st is None:
            try: _wage_st = {i_: k_.split("|") for k_, ids_ in json.loads(gzip.decompress(WAGE_STORED.read_bytes())).items() for i_ in ids_}
            except (OSError, ValueError, EOFError): _wage_st = {}
        was, now = _wage_st.get(rec.get("id")) or ("", "")
        if was == old: new = now
    if new == old: return False
    rec["salary"] = new
    return True


_r = {"id": "t", "salary": "$9 an hour", "location": "Pikeville, KY"}
assert mend_wage(_r, "Pay Rate: $8.75/hour") and _r["salary"] == "$8.75 an hour" and not mend_wage(_r, "Pay Rate: $8.75/hour") and mend_wage(_r, "Pay: $21.50 per hour and an extra $8.75/hour on weekends") and _r["salary"] == "$21.50 an hour", _r
_r = {"id": "t", "salary": "$17 - $22 an hour"}; assert mend_wage(_r, None, "$17.25 - $21.80 per hour") and _r["salary"] == "$17.25 - $21.80 an hour", _r


import shifts
SHIFT_STORED = Path(__file__).with_name("shift_stored.json.gz")    # {"night,weekend": [ids]}: the schedule the texts of the open jobs of 24 Dec 2026 name, read on our server
SHIFT_FIXED = Path(__file__).with_name("shift_fixed.json")        # {id: [the codes stored on 24 Dec 2026, the right ones]}: nights in a hotel had been read as night shifts
SHIFT_ORDER = ("day", "evening", "night", "weekdays", "weekend", "flex", "rotating", "long", "oncall")
_shift_st = _shift_fx = None


def mend_shift(rec, text=None):
    """The schedule a posting names, in the codes of shifts.py ("night,weekend"), for the menu "Schedule" of the search, the top of a job page and the lists by schedule
    (24 Dec 2026). "shift" is there, empty or not, once a posting's whole text was read: the text we keep ends at 12,000 characters (clean_html), so it is not read again.
    A record stored before that takes it from SHIFT_STORED, from the text it still holds, or from its title and first lines."""
    global _shift_st, _shift_fx
    title, was_ = rec.get("title") or "", rec.get("shift") or ""
    if text: got = shifts.read(text, title)
    elif "shift" in rec:
        if _shift_fx is None:
            try: _shift_fx = json.loads(SHIFT_FIXED.read_text(encoding="utf-8"))
            except (OSError, ValueError): _shift_fx = {}
        if (f_ := _shift_fx.get(rec.get("id"))) and rec["shift"] == f_[0]: rec["shift"] = f_[1]; return True
        return False
    else:
        if _shift_st is None:
            try: _shift_st = {i_: k_ for k_, ids_ in json.loads(gzip.decompress(SHIFT_STORED.read_bytes())).items() for i_ in ids_}
            except (OSError, ValueError, EOFError): _shift_st = {}
        if (k_ := _shift_st.get(rec.get("id"))): got = {*k_.split(",")} | shifts.read("", title)
        elif rec.get("desc"): got = shifts.read(strip_html(rec["desc"]), title)
        elif not (got := shifts.read(rec.get("excerpt") or "", title)): return False
    rec["shift"] = ",".join(k for k in SHIFT_ORDER if k in got)
    return rec["shift"] != was_


# These fixtures have no stored shift. Don't load hundreds of thousands of unrelated IDs on import.
_shift_st = {}
_r = {"id": "t", "title": "RN - Nights"}; assert mend_shift(_r, "Must be available weekends.") and _r["shift"] == "night,weekend" and not mend_shift(_r) and mend_shift(_r, "x") and _r["shift"] == "night", _r
_r = {"id": "t", "title": "Sales Associate", "shift": "night", "desc": "<p>Work with the team on sales projects.</p>"}; assert not mend_shift(_r) and _r["shift"] == "night", _r["shift"]      # read whole by the collector
_r = {"id": "t", "title": "Nurse - Day Shift", "excerpt": "Weekend shifts required."}; assert mend_shift(_r) and _r["shift"] == "day,weekend", _r
_r = {"id": "t", "title": "Analyst", "excerpt": "We build software."}; assert not mend_shift(_r) and "shift" not in _r, _r
_shift_st = None


def mend_years(rec, text=None):
    """The years of experience a record asks for, read from its whole text (text: a posting read now) or, for a stored one whose text is gone, from
    YEARS_STORED. A figure that did not come from the text (some boards have a field for it) stays."""
    if text is not None:
        t_, wish = years_prep(text), _YP_WISH.search(text)
        if t_ == text and not wish: return False
        was = rec.get("years") or 0, rec.get("years_pref") or 0
        # as this file read it before: as it stands, without the wishes, and (24 Dec 2026, one night) with every wish and a bare "Not Required" as a heading
        if was != years_read(text) and (not wish or was not in (years_read(years_prep(text, wishes=False)), years_read(years_prep(_YP_WISH.sub("Preferred qualifications:", text))))): return False
        got = years_read(t_)
    else:
        got = None if rec.get("desc") else years_stored().get(rec.get("id"))
    if not got or list(got) == [rec.get("years") or 0, rec.get("years_pref") or 0]: return False
    rec["years"] = got[0]; rec.pop("years_pref", None)
    if got[1]: rec["years_pref"] = got[1]
    return True


assert years_read(years_prep("Three or more years of software development or engineering experience.\nBachelor’s degree in a technical discipline. Seven or more years of software development or engineering experience may be accepted in lieu of the degree.")) == (3, 0)
assert years_read(years_prep("Bachelors Degree in Business Administration with 5 years experience or additional experience may be considered in lieu of degree.")) == (5, 0)
assert years_read(years_prep("Bachelor’s degree with 4+ years of relevant experience (additional experience may substitute for degree).")) == (4, 0)
assert years_read(years_prep("Bachelor degree plus at least 4 years professional experience. Eight (8) years of experience can be substituted in lieu of a degree for a total of twelve (12) years of experience.")) == (4, 0)
assert years_read(years_prep("5 years of experience required (work experience may substitute for degree).")) == (5, 0) and years_read(years_prep("Seven (7) years of experience (with a diploma) may be accepted in lieu of a degree.")) == (0, 0)
_r = {"years": 7, "desc": "<p>Three or more years of software development or engineering experience.</p><p>Bachelor’s degree in a technical discipline. Seven or more years of software development or engineering experience may be accepted in lieu of the degree.</p>"}
assert mend_read(_r) == ["years"] and _r["years"] == 3, _r["years"]
_r = {"desc": "<p>3 yrs exp in sales</p>"}; assert "years" in mend_read(_r) and _r["years"] == 3, _r.get("years")
assert years_read(years_prep("4-7 years exp in spearheading the development of our frontend")) == (4, 0) and years_read(years_prep("Three years of experience is required. A bachelor's degree is preferred.")) == (3, 0)
for _t in ("A few things that aren't required, but we would prefer:", "These experiences are not required but are an advantage to have:",
           "What would be great:", "Bonus if you have", "WE’D LOVE TO SEE:", "Extra points for:", "We'd love for you to have:"):
    _x = "Requirements:\nA driving license\n" + _t + "\nHaving prior experience in emergency care\nHaving 2 years of experience in direct patient care"
    assert years_read(years_prep(_x)) == (0, 2), _x
    assert years_read(years_prep(_x + "\nRequirements:\n3 years of experience")) == (3, 0)
    assert years_read(years_prep(_x + " required")) == (2, 0)
assert years_read(years_prep("Security Clearance Status:\nNot Required\nQualifications You Must Have\n5+ years of logistic experience")) == (5, 0)      # a value under its label, no heading
assert years_read(years_prep("What you do\nPlan launches.\nWe'd Love to See\n5+ years of B2B software marketing experience")) == (5, 0)      # the posting's only list
assert years_read(years_prep("Education and Experience\nExperience: 5+ years\nRequired / Credentials")) == (5, 0) and years_read(years_prep("Work experience required - 3 to 5 yrs")) == (3, 0)
for _t in ("A degree is not required.", "We'd love to hear from you!", "A $250 bonus if certified", "Required qualifications:"):
    assert years_read(years_prep(_t + "\n2 years of sales experience")) == (2, 0)

for _t, _w in (("Must be at least 18 years old\nPrevious warehouse experience is a plus", (0, 0)), ("Must be 18+ years\nHealthcare experience preferred", (0, 0)), ("Must be 18 years or older\n3 years experience in legal intake", (3, 0)),
               ("Minimum of 15 years of experience in construction.", (15, 0)), ("At least 15 years of engineering management experience, and must be 21 years of age.", (15, 0)), ("18+ years of industry experience", (18, 0)),
               ("High School Diploma, or GED preferred.• Minimum 3 years carpentry experience.• Carpenter apprenticeship training preferred.", (3, 0)), ("5+years customer facing pre-sales or consulting background required", (5, 0)),
               ("Bachelor’s degree in Computer Science or a related field (preferred) with 3 - 5 years of full-stack software development experience.", (3, 0)),
               ("Experience: 1–3 years of experience operating CNC machinery (Waterjet experience preferred; OMAX, Flow)", (1, 0)), ("5 years of experience in sales (8 years preferred)", (5, 0)),
               ("Preferred Qualifications:\n5 years of professional work experience\nMinimum Years of Work Experience:\n2\nPreferred Years of Work Experience:\n5\nMinimum Leadership Experience:\nNone", (2, 0)),
               ("Two years of experience in programming development and implementation preferred.", (0, 2)),
               ("Nice to have\nExperience with AWS.\nYou will be successful in this role if you have:\nBA/BS degree and 6-8 years’ relevant experience OR equivalent combination of education and experience", (6, 0)),
               ("At least 5 years of experience in LARGE ($10M+) commercial construction with some experience in higher education.", (5, 0)),
               ("Minimum 10 years of experience in high voltage electrical design, preferably in EPC environments", (10, 0)),
               ("Undergraduate degree (in a related field) preferred2+ years of relevant experience", (2, 0)), ("What Makes You Stand Out\nYou have Three or more years of experience inspecting fire sprinkler systems.", (0, 3)),
               ("Required Qualifications:\nFive (5) years of experience as a Shipwright or in a related marine construction, carpentry, or ship repair trade preferred.", (0, 5)),
               ("Required Experience\nOne to three years of experience in a warehouse, plant, distribution environment preferred.", (0, 1)), ("3 years of experience in accounting for a mid-size company, audit, CPA preferred", (3, 0)),
               ("5-7 years of experience in photo production, asset management, or a related field. Experience in architecture, real estate, or professional services is preferred.", (5, 0)),
               ("You have over 4 years of experience as a People Business Partner or in an adjacent role supporting sales teams. Experience supporting marketing preferred.", (4, 0)),
               ("Option 1: Technical HVAC/R certification and 2 years’ experience in mechanical maintenance.\n Option 2: 4 years’ experience in mechanical maintenance.", (2, 0)),
               ("High School diploma or GED and 2-4 years of general work experience.\nAA/AS may be substituted for 4 years of required work experience.", (2, 0)),
               ("Bachelor’s degree in a related discipline and 6 years’ experience in a related field. The right candidate could also have a different combination, such as a master’s degree and 4 years’ experience", (6, 0)),
               ("5 years of experience in construction required, and OSHA training preferred", (5, 0)), ("A degree cannot be substituted for 4 years of work experience.", (4, 0)), ("Education may never be substituted for 4 years of work experience.", (4, 0)),
               ("5 years of experience in project management mandatory, and PMP preferred.", (5, 0)),
               ("The ideal candidate may also have a different combination of education and experience; all applicants must have 3 years of experience.", (3, 0)),
               ("The right candidate could also have a different combination of qualifications. All candidates must have 3 years of experience.", (3, 0)),
               ("IC is a leading brand, backed by over 15 years of industry experience, and a team.\n3+ years of total software engineering experience", (3, 0))):
    assert years_read(years_prep(_t)) == _w, (_t, years_read(years_prep(_t)), _w)
_r = {"id": "t", "years": 18, "years_pref": 0}; assert mend_years(_r, "Must be 18+ years\nHealthcare experience preferred") and _r["years"] == 0, _r
_r = {"id": "t", "years_pref": 5}; assert mend_years(_r, "Clearance:\nNot Required\nQualifications You Must Have\n5+ years of logistic experience") and _r["years"] == 5 and "years_pref" not in _r, _r
_r = {"id": "t", "years": 18, "desc": "<p>Must be 18 years old.</p><p>Experience required</p>"}; assert (YEARS_RX.search(strip_html(_r["desc"])) is None or "years" in mend_read(_r) and _r["years"] == 0), _r
_r = {"id": "t", "closes": "2027-01-30", "posted": "2026-12-01", "location": "Austin, TX", "desc": "<p>THE EMPLOYER INTENDS TO FILL THIS POSITION BY 1/30/27.</p>"}; assert mend_closes(_r) and _r["closes"] == "", _r
_r = {"id": "t", "etype": "Full-time", "title": "Cashier"}; assert not mend_hours(_r, "Paid time off for full-time staff.") and mend_hours(_r, "Job Type: Full-Time / Part-Time") and _r["fullpart"], _r
_r = {"id": "t", "etype": "", "title": "Analyst"}; assert not mend_hours(_r, "Job Type: Contract\nSchedule: Full-time") and not _r["etype"], _r
_r = {"id": "t", "years": 4}; assert not mend_years(_r, "Must be 18+ years\nHealthcare experience preferred") and _r["years"] == 4, _r          # a board's own field


# New names must also be in SKILLS: the compact search index stores offsets in that list.
# Keep them out of the first MAX_TAGS pass. "ACLS" can be access control lists, "BLS"
# the Bureau of Labor Statistics, and a long list of tools may already be full.
_CLINICAL_CERTS = {
    "BLS": r"bls|basic life support",
    "ACLS": r"acls|advanced (?:cardiac|cardiovascular) life support",
    "PALS": r"pals|pediatric advanced life support",
    "NIHSS": r"nihss|nih stroke scale",
    "NRP": r"nrp|neonatal resuscitation program",
    "TNCC": r"tncc|trauma nursing core course",
    "ENPC": r"enpc|emergency nursing pediatric course",
    "TCAR": r"tcar|trauma care after resuscitation",
}
_LICENCES = {
    "CNA": r"cna|certified (?:nurse|nursing) (?:assistant|aide)",
    "LPN or LVN license": r"lpn|lvn|licensed (?:practical|vocational) nurse",
    "RN license": r"rn|registered nurse",
    "Driver's license": r"driver['’]?s licen[cs]e",
    "PE license": r"pe|professional engineer",
    "CPA": "cpa", "CISA": "cisa", "CAMS": "cams",
}
_CRED_WORDS = {n: rf"\b(?:{rx})\b" for n, rx in {**_CLINICAL_CERTS, **_LICENCES}.items()}
SKILLS.extend((n, rx) for n, rx in _CRED_WORDS.items() if n not in _BY_NAME)
_CRED_RX = [_Skill(n, rx) for n, rx in _CRED_WORDS.items()]
# Original certificate section, plus credentials filed with trades and healthcare.
_CAPPED_CERTS = _SKILL_M[_SKILL_M.index(_BY_NAME["Driver's license"]):_SKILL_M.index(_BY_NAME["English"])]
_CAPPED_CERTS += [_BY_NAME[n] for n in ("CDL", "CPR", "RN license", "Board certification")]
_ISSUER = re.compile(r"(?:american heart|red cross|\baha\b|\barc\b|\bena\b|heart ?code|heart (?:and|&) stroke)", re.I)
_CARE_JOB = re.compile(r"\b(?:rn|lpn|lvn|nurs\w*|icu|emt|medical|medic|paramedic|therapist|physician|patient|clinical|hospital|technologist|respiratory|dental|cna|caregiver|lifeguard)\b", re.I)
_CRED_NEAR = re.compile(r"\b(?:certif\w+|current|valid|licen[cs]\w*|card|credential\w*|obtain|maintain|upon hire|required|within|provider|bls|acls|cpr|life support)\b", re.I)
_CRED_AFTER = re.compile(r" *(?:(?i:certif\w+|licen[cs]\w*|registration|credential)\b|(?i:from|through|issued by|via) (?:the )?(?:(?i:state|board|department)|[A-Z]{2,})\b)")
_CRED_NO = re.compile(r"\b(?:not (?:required|needed|necessary|accepted)|no (?:current )?(?:bls|acls|certification)|do not (?:accept|have)|bureau|statistics|"
                      r"access control|firewall|network|services|pen pals|salary data|free continuing education|nationally registered paramedic|"
                      r"(?:certain|specific|specialty|designated) (?:areas|units)|depending on business unit|for critical care areas)\b", re.I)
_UNIT_LIST = re.compile(r"(?im)^[ \t]*(?:acls|pals|nrp)\s*:\s*(?:ed|nicu|pacu)\b|(?:emergency department|regional campus|perioperative|pediatrics)[^\n]{0,36}:\s*ACLS\b")


def mend_credentials(rec, text, low):
    """Append credentials with evidence in the posting. Never truncate or replace existing skills."""
    tags, extra = rec.get("tags") or [], []
    title, company = rec.get("title") or "", (rec.get("company") or "").lower()
    clinical = _CARE_JOB.search(title) or "RN license" in tags
    by_unit = "acls" in low and _UNIT_LIST.search(text)
    for skill in _CRED_RX:
        name = skill.name
        if name == "PE license" and "professional engineer" not in low and "pe " not in low: continue
        if name == "RN license" and "registered nurse" not in low and "rn " not in low: continue
        if name in tags or not skill.found(text, low) or skill.own.search(company): continue
        for m in skill.rx.finditer(low):
            before, after = low[max(0, m.start()-110):m.start()], low[m.end():m.end()+140]
            line = before.split("\n")[-1] + m[0] + after.split("\n")[0]
            if _CRED_NO.search(line): continue
            if name == "NRP" and "neonat" not in low and re.search(r"paramedic|\bemt\b|ambulance|\bems\b", title + " " + line, re.I): continue      # there it is the Nationally Registered Paramedic
            if name in _CLINICAL_CERTS:
                if by_unit and name != "BLS": continue
                near = before + " " + after.split("\n")[0]
                if not (_ISSUER.search(near) or clinical and _CRED_NEAR.search(near)
                        or re.match(r" +(?:certif|card\b)", after)): continue
            elif not _CRED_AFTER.match(text[m.end():m.end()+80]) and not (name in ("CNA", "LPN or LVN license") and
                    re.search(r"\b(?:active|valid|current|certified|licensed)\s*$", before, re.I)): continue
            extra.append(name)
            break
    # Other existing credentials can be beyond the ordinary skill limit too.
    if len(tags) >= MAX_TAGS:
        for s in _CAPPED_CERTS:
            if s.name in tags or s.name in extra: continue
            if s.found(text, low) and not s.own.search(company): extra.append(s.name)
    if not extra: return False
    rec["tags"] = tags + extra
    return True


_r = {"title": "Registered Nurse ICU", "tags": ["RN license", "Patient care"]}
_x = "Required\nBLS from the American Heart Association\nACLS from the American Heart Association\nNIHSS through American Heart"
assert mend_credentials(_r, _x, _x.lower()) and _r["tags"] == ["RN license", "Patient care", "BLS", "ACLS", "NIHSS"] and not mend_credentials(_r, _x, _x.lower())
_r = {"title": "Accountant", "tags": [f"skill {i}" for i in range(MAX_TAGS)]}
_x = "CPA from the state board\nPMP certification required"
assert mend_credentials(_r, _x, _x.lower()) and _r["tags"][MAX_TAGS:] == ["CPA", "PMP"], _r
for _x in ("BLS from the Bureau of Labor Statistics", "ACLs from the network firewall", "Visit cisa.gov", "BLS not required", "We are pen pals",
           "We do not accept CPR, ACLS certifications, or online only classes.", "ACLS, NRP, PALS, TNCC are required for certain areas"):
    assert not mend_credentials({"title": "Medical Analyst", "tags": []}, _x, _x.lower()), _x
_x = "Current NRP certification required"; assert not mend_credentials({"title": "Paramedic 911"}, _x, _x.lower()) and mend_credentials({"title": "Labor and Delivery Nurse"}, _x, _x.lower())


def mend_posting(rec, text=None):
    """Apply the same corrections to a full posting and to the text still held by a stored record."""
    changed = mend_level(rec)
    if text is None:
        desc = rec.get("desc") or ""
        # clean_html may have cut off another salary, remote option or education requirement.
        if len(desc) > 11500: return changed
        if not desc and not (rec.get("salary") or "").endswith(("a day", "a week", "a month", "a year")): return changed
        text = strip_html(desc) if desc else ""
    low = text.lower()
    if text: changed |= mend_credentials(rec, text, low)
    if any(w in low for w in ("school", "diploma", " ged", "\nged", "g.e.d", "/ged", "(ged", "general educat", "no education", "no formal", "no minimum", "grade", "hs ")) or low.startswith("ged"):
        changed |= mend_school(rec, text)
    if any(w in low for w in ("hybrid", "site", "office", "local", "person")):
        changed |= mend_place_of_work(rec, text)
    if rec.get("years") and any(w in low for w in ("not required", "t required", "great", "bonus", "extra points", "love")) and _YP_WISH.search(text):
        changed |= mend_years(rec, text)
    old = rec.get("salary") or ""
    pay = pay_words.period(old, rec.get("title") or "", rec.get("etype") or "", text)
    if ("$" in text or "usd" in low) and ("max" in low or "range" in low) and (not old or old.startswith("$")) and (pair := pay_words.labelled(text)):
        unit, lo, hi = pair
        sym = _sym_for("$", "", rec.get("location") or "")
        if sym == "$":
            if unit == "year": pay = pay_k(sym, lo, hi) if hi > lo else f"{sym}{lo / 1000:,.0f}K"
            else: pay = pay_words._pay(sym, lo, hi)
    if pay != old:
        rec["salary"] = pay
        changed = True
    return changed


# 24 Dec 2026: the languages a posting asks for (tongues.py). "langs" on the record: 2 asked, 3 one of several, 1 a plus; the skill of that name beside the others,
# so that the search, the skill pages and the rows know it. 17 of these languages were no skill before (Russian, Turkish, Vietnamese, Danish ...).
LANG_TAG = {"Chinese": "Mandarin"}


def mend_langs(rec, langs):
    """Puts the languages on a record ({} too: this text was read and names none), asked ones in front of its skills. A long list ("one of
    these twelve") stays off the skills."""
    langs = dict(sorted(langs.items(), key=lambda x: (x[1] == 1, x[1] == 3, x[0])))
    old, short = rec.get("tags") or [], len(langs) < tongues.MANY
    asked = [LANG_TAG.get(n, n) for n, v in langs.items() if v != 1] if short else []
    tags = asked + [t for t in old if t not in asked] + ([t for n, v in langs.items() if v == 1 and (t := LANG_TAG.get(n, n)) not in old] if short else [])
    if rec.get("langs") == langs and tags == old: return False
    rec["langs"], rec["tags"] = langs, tags
    return True


_r = {"tags": ["Excel"]}
assert mend_langs(_r, {"Russian": 2, "Chinese": 1}) and _r == {"tags": ["Russian", "Excel", "Mandarin"], "langs": {"Russian": 2, "Chinese": 1}} and not mend_langs(_r, {"Chinese": 1, "Russian": 2}), _r
_r = {"tags": ["Excel"]}; assert mend_langs(_r, dict.fromkeys(("Russian", "Arabic", "Farsi", "Urdu", "Hindi"), 3)) and _r["tags"] == ["Excel"], _r


def mend_open(rec, text=""):
    """For a remote job whose place line names no country ("Remote", "Worldwide"): the countries its text says it is open to (open_to.py; []: read, and it names none).
    build.set_place() shows them as the place. A record that holds its text is read again when the rules change (mend_stored). The kept text ends at a
    block before 12,000 characters (clean_html), and the country is often named at the end: what a long one says never changes an answer read from the whole."""
    if not rec.get("remote") or not (rec.get("anywhere") or not open_to.BARE_REMOTE.sub("", rec.get("location") or "")): return False
    if not text and rec.get("open_to") and len(rec.get("desc") or "") > 7000: return False
    if not (text := text or rec.get("desc") or "") or rec.get("open_to") == (got := open_to.open_to(text, right=not rec.get("anywhere"))): return False
    rec["open_to"] = got
    return True


_r = {"remote": True, "location": "Remote", "desc": "<p>Location: Remote (US only)</p>"}; assert mend_open(_r) and _r["open_to"] == ["United States"] and not mend_open(_r), _r
_r = {"remote": True, "location": "Worldwide", "anywhere": True}; assert not mend_open(_r) and mend_open(_r, "Work from anywhere in LATAM or Europe.") and _r["open_to"] == ["Latin America", "Europe"], _r
_r = {"remote": True, "location": "Austin, TX"}; assert not mend_open(_r, "You must reside in the US.") and "open_to" not in _r


def mend_age(rec, text=""):
    """The youngest age the posting hires at, 14 to 17, where the employer names it (min_age.py, 25 Dec 2026). Like mend_open: a kept text that was cut never takes away what
    the whole one said, unless it speaks of the worker's age itself. A 0 is written only where AGE_STORED holds an age: the employer has changed the text since, and the old
    answer must not come back."""
    if not (words := text or rec.get("desc") or ""): return False
    if not (got := min_age.read(words)) and not text and rec.get("min_age") and len(words) > 7000 and not min_age.names(words): return False
    was = dict(rec)
    if got: rec["min_age"] = got
    elif "min_age" in _store().get(rec.get("id"), ()): rec["min_age"] = 0
    else: rec.pop("min_age", None)
    return rec != was


POSTING_STORED = Path(__file__).with_name("posting_stored.json.gz")   # {a change, as JSON: [ids]}: the open jobs of 24 Dec 2026, their whole texts read again on our server
LANGS_STORED = Path(__file__).with_name("langs_stored.json.gz")       # the same for the languages they ask for
OPEN_STORED = Path(__file__).with_name("open_stored.json.gz")         # and for the countries a remote job is open to (open_to.py)
AGE_STORED = Path(__file__).with_name("age_stored.json.gz")           # and for the youngest age they hire at (min_age.py), 25 Dec 2026: hiring systems from A to J so far
_posting_st = None


def _store():
    """{id: {field: answer}} of the four files."""
    global _posting_st
    if _posting_st is None:
        _posting_st = {}
        for f_ in (POSTING_STORED, LANGS_STORED, OPEN_STORED, AGE_STORED):
            try: at_ = json.loads(gzip.decompress(f_.read_bytes()))
            except (OSError, ValueError, EOFError): continue
            for k_, ids_ in at_.items():
                for i_ in ids_: _posting_st[i_] = {**_posting_st.get(i_, {}), **json.loads(k_)}
    return _posting_st


_r = {"desc": "<p>Must be at least 16 years of age.</p>"}; assert mend_age(_r) and _r["min_age"] == 16 and not mend_age(_r), _r
_r["desc"] = ""; assert not mend_age(_r) and _r["min_age"] == 16 and mend_age(_r, "Must be 18 years or older.") and "min_age" not in _r, _r
_r = {"min_age": 15, "desc": "<p>Cut.</p>" * 900}; assert not mend_age(_r) and _r["min_age"] == 15
_r["desc"] += "<p>Must be 18 years or older.</p>"; assert mend_age(_r) and "min_age" not in _r


def mend_from_store(rec):
    """What POSTING_STORED says of a record whose text is gone (or was cut at 12,000 characters). A field that holds something else by now stays."""
    if not (ch := _store().get(rec.get("id"))): return False
    done = False
    for k, v in ch.items():
        if k == "perks":
            if {*v, "Degree or equivalent experience"} & {*(rec.get("perks") or [])}: continue
            rec["perks"] = (rec.get("perks") or []) + v; done = True
        elif k == "langs": done |= "langs" not in rec and mend_langs(rec, v)          # a text read since says it better
        elif k == "min_age":
            if k not in rec and not 0 < len(rec.get("desc") or "") <= 7000: rec[k] = v; done = True            # a whole text that is still here has the word
        elif k == "open_to":
            # the same; and with the text gone or cut (mend_open), "none" of an earlier rule and "Europe" where the text says the EU (24 Dec 2026). Any other answer
            # in the record is newer than this file
            gone = not 0 < len(rec.get("desc") or "") <= 7000
            if k not in rec or gone and rec[k] != v and rec[k] in ([], ["Europe" if x_ == "EU" else x_ for x_ in v]): rec[k] = v; done = True
        elif k == "tags":
            if (new := [t for t in v if t not in (rec.get("tags") or [])]): rec["tags"] = (rec.get("tags") or []) + new; done = True
        elif (rec.get(k) or None) == (v[0] or None) and (v[0] or None) != (v[1] or None): rec[k] = v[1]; done = True
    return done


def mend_postings(jobs):
    """mend_posting and mend_from_store over stored records; returns how many changed. Every text is read again, a millisecond each: mend_stored() asks once for each change of
    the rules. (Until 24 Dec 2026 only a sample was read unless one in a hundred of it changed, so a rare fault was marked as mended without being looked at.)"""
    n = sum(mend_from_store(j) for j in jobs)
    n += sum(mend_posting(j) for j in jobs if not j.get("desc") and (j.get("salary") or "").endswith(("a day", "a week", "a month", "a year")))
    held = [j for j in jobs if j.get("desc")]
    n += sum(mend_open(j) for j in held) + sum(mend_age(j) for j in held)
    # what one run of 24 Dec 2026 took for preferred because of a bare "Not Required" above it (see _YP_BARE): too few for the sample below to show
    n += sum(mend_years(j, t_) for j in held if j.get("years_pref") and not j.get("years") and _YP_WISH.search(t_ := strip_html(j["desc"])))
    return n + sum(mend_posting(j) for j in held)


_mends = ""


def mends():
    """The mark of today's mending rules: this file, the ones it reads a text with, and the answers kept for records whose text is gone."""
    global _mends
    if not _mends:
        at = Path(__file__).parent
        files = [at / f for f in ("collect.py", "work_hours.py", "shifts.py", "tongues.py", "pay_words.py", "pay_told.py", "open_to.py", "min_age.py")] + sorted([*at.glob("*_stored.json*"), *at.glob("*_fixed.json")])
        _mends = hashlib.md5(b"".join(hashlib.md5(f.read_bytes()).digest() for f in files if f.exists())).hexdigest()[:6]
    return _mends


def mend_many(jobs):
    """mend_stored() in several processes (mend_fork.py), for the collector's own 1.3 million records."""
    sys.modules.setdefault("collect", sys.modules[__name__])          # this file runs as a program: mend_fork must not load a second copy of it
    import mend_fork
    return mend_fork.mend(jobs)


def mend_stored(jobs):
    """Every mend above over these records, each marked "mv" with the rules that read it; a record that bears today's mark is not read again. Returns what changed, by name.
    Until 24 Dec 2026 the collector mended all 1.3 million records in every run and the build then mended them all a second time (18 minutes of it), while what only the
    build mended (mend_read, mend_hybrid) was never saved and went with the text on the fifteenth day."""
    n, v = defaultdict(int), mends()
    jobs = [j for j in jobs if j.get("mv") != v]
    for j in jobs:
        # the years a posting requires and "Clinical trials", read again from the text the record holds (mend_read, 23 Dec 2026: the
        # Clinical Site Supervisor showed "1+ years" for "3+ years of healthcare experience", and a clinic's operations as trials)
        for f_ in mend_read(j): n["years_reread" if f_ == "years" else "trial_tag_dropped"] += 1
        # the skills whose rules changed on 23 Dec 2026, in the records no reading parses again ("Rails" of bed rails, "Go" of "as you go")
        n["skill_tags_dropped"] += mend_tags(j)
        for name, mend in _MENDS: n[name] += bool(mend(j))
    n["posting_reread"] += mend_postings(jobs)
    for j in jobs: j["mv"] = v
    return {k: x for k, x in n.items() if x}


_MENDS = (("opening_lines_whole", mend_lead), ("pay_from_its_text", mend_paid), ("wage_from_its_text", mend_wage), ("no_rank_in_title", mend_level), ("asks_for_a_degree", mend_degree),
          ("marks_its_text_refuses", mend_perks), ("refuses_to_sponsor_a_visa", mend_visa), ("years_from_the_whole_text", mend_years), ("last_day_read", mend_closes), ("hands_on_not_remote", mend_hands), ("hybrid_read", mend_hybrid),
          ("hours_from_the_whole_text", mend_hours), ("schedule_from_the_whole_text", mend_shift))
# without the tables of stored answers (half a million ids) and their mark: this file is imported by every process that parses, and by the server's programs
_TABLES = ("_paid", "_degrees", "_perk_off", "_years_st", "_wage_st", "_shift_st", "_shift_fx", "_posting_st", "_visa_st")
_held = {t_: globals()[t_] for t_ in _TABLES}
globals().update(dict.fromkeys(_TABLES, {})); _mends = "test"
_rs = [{"id": "t-1", "title": "Clinic Lead", "years": 1, "desc": "<p>At least 1 year here.</p><p>3+ years of healthcare experience required</p>"}, {"id": "t-2", "title": "Cook", "mv": mends(), "years": 9}]
_n = mend_stored(_rs); assert _rs[0]["mv"] == _rs[1]["mv"] == mends() and _rs[1] == {"id": "t-2", "title": "Cook", "mv": mends(), "years": 9} and mend_stored(_rs) == {}, (_n, _rs)
_rs = [{"id": f"t-{i_}", "title": "Clerk", "remote": True, "desc": "<p>Work model: On-site</p>" if i_ == 1 else "<p>Filing.</p>"} for i_ in range(4000)]; mend_stored(_rs)
assert not _rs[1]["remote"] and _rs[2]["remote"], _rs[1]
globals().update(_held); _mends = ""
del _rs, _n, _held


# <<< not rules
def tidy_pay(s):
    """One short, consistent pay string from whatever the feed gave: "$152K - $239K" for a year, "$38 - $55 an hour" otherwise.
    Returns "" when the text is not a usable figure (no numbers, an amount too small to be yearly with no unit, an absurd value)."""
    s = re.sub(r"\s+", " ", s or "").split(" • ")[0].strip()
    s = re.sub(r"(?<=\d) (?=\d{3}\b)", "", s)               # "180 000" is 180000
    if not s: return ""
    unit = ("an hour" if re.search(r"hour|/ ?hr\b", s, re.I) else "a month" if re.search(r"month", s, re.I) else "a week" if re.search(r"week", s, re.I)
            else "a day" if re.search(r"\bday\b|daily", s, re.I) else "")
    cur = re.search(r"US\$|CA\$|C\$|A\$|\$|£|€|\b(USD|CAD|AUD|GBP|EUR|SGD|INR|CHF|JPY|BRL|MXN|PLN|SEK|ILS|AED|HKD|NZD)\b", s)
    nums = [float(re.sub(r"[\s,]", "", n)) * (1000 if k else 1) for n, k in re.findall(r"(\d[\d,]*(?:\.\d+)?|\d[\d ]*\d)\s?([kK])?(?![\d%])", s)][:2]
    if not nums or not cur: return ""
    lo, hi = nums[0], nums[-1]
    if hi < lo: return ""
    code = cur.group(0).upper()
    sym = PAY_SYM.get(code, code + " ")
# >>> not rules (21 Dec 2026)
    sym = dollar_said(s, cur.start(), sym)
# <<< not rules
    if unit:
        return (f"{sym}{lo:,.0f} - {sym}{hi:,.0f} {unit}" if hi > lo else f"{sym}{lo:,.0f} {unit}")[:40]
    if lo < 15000 or (lo + hi) / 2 > 900000: return ""        # too small to be a yearly salary with no unit, or not a plausible one
    return (f"{sym}{lo / 1000:,.0f}K - {sym}{hi / 1000:,.0f}K" if hi > lo else f"{sym}{lo / 1000:,.0f}K").replace("  ", " ")


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_iso(v):
    """An exact time from a feed as UTC with seconds, "2026-11-13T09:05:52Z". Takes ISO 8601 text with a time and an offset
    (Greenhouse, Ashby) or milliseconds since 1970 (Lever). Returns "" for a bare date or anything unreadable: no time is better than a guessed one."""
    try:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            t = datetime.datetime.fromtimestamp(v / 1000, datetime.timezone.utc)
        else:
            s = str(v or "").strip()
            if "T" not in s.upper(): return ""                       # a day without a time
            t = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
            if t.tzinfo is None: return ""                           # a time without an offset cannot be placed
        return t.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if t.year >= 2000 else ""
    except Exception:
        return ""


# A posting the hiring system marks remote that says in its own text that it is hybrid (data teardown, 26 Nov 2026: 4 of 17 "remote" jobs
# opened, e.g. "This is a hybrid role requiring Tuesdays and Thursdays in-office in Fenton, Missouri"). Only an obligation to be in the
# office counts: "hybrid cloud", "a remote or hybrid role" and an office the company also has do not.
HYBRID_TEXT = re.compile(
    r"\bthis (?:is an? |role is an? |position is an? |job is an? )hybrid (?:role|position|job|opportunity|schedule)\b|\bhybrid (?:schedule|work schedule|work model|working model|"
    r"work arrangement|work environment|working environment)\b(?!s? (?:for|across) (?:some|other|many|most) )|\bhybrid\s*[-–:]\s*on-?site\b|\b(?:\d|one|two|three|four)\s*\+?\s*days? "
    r"(?:a|per|each|every) week (?:in|at|on)[- ](?:the |our )?(?:office|site|person|campus|location)\b|\b(?:minimum|at least) (?:of )?(?:\d|one|two|three|four) days? "
    r"(?:a week |per week |weekly |each week )?(?:in|at|on)[- ](?:the |our )?(?:office|site)\b|\b(?:\d|one|two|three|four) days? in[- ](?:the[- ])?office\b|\bmandatory in[- ]office\b|"
    r"\bin[- ]office (?:days|requirement|attendance|presence)\b|(?-i:#?\bLI-Hybrid\b)|\b(?:mondays?|tuesdays?|wednesdays?|thursdays?|fridays?)\b[^.]{0,40}\bin[- ](?:the[- ])?office\b|"
    # 23 Dec 2026: "100% Center-based; Remote Days ... 2 remote days per week" (Atlanta Autism Center's analysts) was a remote job; one to four
    # (five remote days a week is a remote job)
    r"\b(?:[1-4]|one|two|three|four)\s+remote days? (?:a|per|each|every) week\b", re.I)
FULLY_REMOTE = re.compile(r"\b(?:fully|100%|completely|entirely|permanently) remote\b|\bremote[- ]first\b|\bno (?:office|in-office) (?:attendance|requirement)", re.I)


def says_hybrid(text):
    """Does the text of a posting ask for days in the office?"""
    return bool(text) and bool(HYBRID_TEXT.search(text)) and not FULLY_REMOTE.search(text)


for _t in ("This is a hybrid role requiring Tuesdays and Thursdays in-office in Fenton, Missouri.", "Tuesdays, Wednesdays, and Thursdays being mandatory in-office days",
           "Location: Hybrid - Onsite minimum of 2 days a week", "We offer a hybrid work environment, a flexible work schedule. #LI-Hybrid",
           "100% Center-based; Remote Days: 2 remote days per week for documentation"):
    assert says_hybrid(_t), _t
for _t in ("Support our Companies in a remote or hybrid role.", "Experience with hybrid cloud environments.", "This role is fully remote; our offices use a hybrid work model.",
           "Work from home: 5 remote days per week.", ""):
    assert not says_hybrid(_t), _t


# A plain label in the text of a posting whose hiring system says nothing of the workplace (23 Dec 2026): "Work Arrangement: Hybrid" (Hitachi
# Rail, Systems Engineering's internship), "Position Role Type: Hybrid" (RTX), "#LI-Hybrid" (KeyBank, Gartner). Of 5,163 open jobs we called on
# site whose text had the word, 1,212 said so this plainly. "Hybrid or remote", "Hybrid-eligible" and a posting with several LinkedIn tags do not.
_HY = r"hybrid\b(?!\s*(?:/|,|or|and|&)\s*(?:fully )?(?:remote|on-?\s?site|in[- ](?:office|person))|[- ]eligible)"
HYBRID_LABEL = re.compile(
    r"\b(?:work(?:ing|place)?|position|job|role|flex(?:ible)?(?: work(?:ing)?)?|telecommut\w+|remote option|remote)\s+(?:location\s+|role\s+)?(?:arrangements?|models?|types?|styles?|structure|modality|mode|"
    r"solution|assignment|classification|options?|availability|designation|setting)\s*[:\-–]\s*(?:full[- ]time,?\s*)?" + _HY + r"|\blocation(?: type)?\s*:\s*" + _HY +
    r"|\bthis (?:is an? |role is (?:an? )?|position is (?:an? )?|job is (?:an? )?|position is classified as:? )(?:full[- ]time,? |permanent,? )?" + _HY + r"|(?-i:#\s?LI-Hybrid\b)", re.I)
_LI_OTHER = re.compile(r"#\s?LI-(?:Remote|On-?site)\b", re.I)


def labelled_hybrid(text):
    """Does the text of a posting name its workplace hybrid in a label or a plain sentence about this job?"""
    return bool(text) and "ybrid" in text.lower() and bool(HYBRID_LABEL.search(text)) and not _LI_OTHER.search(text) and not FULLY_REMOTE.search(text)


for _t in ("Work Arrangement: Hybrid About Us", "Position Role Type: Hybrid Support", "Flexible Work Arrangements: Hybrid Shift", "Telecommuting Options: Hybrid Work Location: USA", "click here. #LI-Hybrid Equal", "Location: Hybrid at the center",
           "This is a hybrid role (2 - 3 days per week)", "Workplace model: Hybrid", "This position is classified as: Hybrid: Employees"):
    assert labelled_hybrid(_t), _t
for _t in ("Work Style: Remote/Hybrid.", "Work Location: Hybrid or Remote", "#LI-Onsite; #LI-Remote; #LI-Hybrid", "In the HPE Hybrid Cloud, we lead", "Flex Designation: Hybrid-Eligible Or On-Site Eligible", "Experience with hybrid cloud", "Some teams have a hybrid schedule"):
    assert not labelled_hybrid(_t), _t


# A posting the hiring system marks remote that says in its own text that the work is done on site (4 Dec 2026: the first job on /remote/,
# ICEYE's "VP Operations", read "Location: Munich, Germany ... Workplace model: On-site"). We Work Remotely's rule, read the same day: a job
# that needs you in a city or an office is "not remote enough" and leaves the remote lists. Only a plain statement about this job counts:
# "on-site visits", "occasional on-site travel" and "remote or on-site" do not.
_OS = r"(?:on-?site|on site|in[- ]office|in[- ]person)"
_NOT_EVENT = r"(?! (?:interviews?|visits?|meetings?|training|events?|days?|work ?shops?))"
ONSITE_TEXT = re.compile(
    r"\bworkplace (?:model|type|arrangement|setting|policy)\s*[:\-–]\s*" + _OS + r"\b|"
    r"\bthis (?:is an? |role is (?:an? )?|position is (?:an? )?|job is (?:an? )?)(?:fully |100% )?" + _OS + r"(?: role| position| job| opportunity)?\b" + _NOT_EVENT + "|"
    r"\b(?:fully|100%|entirely|completely|five days?|5 days?)[ -](?:a week |per week )?" + _OS + r"\b" + _NOT_EVENT + "|"
    # "Job Type: Full-time onsite in the Bronx!" (23 Dec 2026); only before the end, a stop or a word of place or role: "a full-time on-site gym"
    # or "full-time onsite childcare" is a perk of an office
    r"\bfull[- ]time[ -]" + _OS + r"(?=\s*$|\s*[.,;:!)]|\s+(?:in|at|role|position|job|work|schedule|opportunity)\b)|"
    r"\bwork location\s*:\s*in[- ]person\b|"
    r"\bthis (?:role|position|job) (?:is not|isn['’]t) (?:a )?remote\b|\bnot (?:a )?remote (?:role|position|job)\b|\bremote work is not (?:available|possible|an option|offered)\b|"
    r"(?-i:#?\bLI-Onsite\b)", re.I)
_NOT_ONLY = re.compile(r"\s*(?:or|/|,|and|&)\s*(?:remote|hybrid)\b", re.I)      # "On-site or remote", "on-site/hybrid": a choice, not a rule
SAYS_REMOTE = re.compile(r"(?-i:#?\bLI-Remote\b)|\bthis (?:is an? |role is (?:an? )?|position is (?:an? )?|job is (?:an? )?)remote\b|\b(?<!not a )(?<!not )remote (?:role|position)\b", re.I)


def says_onsite(text):
    """Does the text of a posting say that this job is done on site, not remotely?"""
    if not text or FULLY_REMOTE.search(text) or SAYS_REMOTE.search(text): return False
    return any(not _NOT_ONLY.match(text, m.end()) for m in ONSITE_TEXT.finditer(text))


for _t in ("Location: Munich, Germany (regular travel to Berlin and Espoo) Workplace model: On-site Employment is subject to screening",
           "This is an on-site position at our Austin plant.", "This role is 100% on-site in Dallas.", "Work Location: In person", "The job is fully onsite, 5 days a week.",
           "Please note this position is not a remote role.", "#LI-Onsite", "Job Type: Full-time onsite in the Bronx!"):
    assert says_onsite(_t), _t
for _t in ("Workplace type: On-site or Remote", "This role is fully remote, with on-site visits to clients twice a year.", "Occasional on-site travel to customers.",
           "This is an on-site interview process.", "This is a remote role; our Munich team works on-site.", "Hybrid or on-site options exist in some offices.",
           "Workplace model: On-site/Hybrid", "#LI-Remote This role is on-site for the first week.", "We hold fully in-person workshops each quarter.",
           "Perks: a full-time on-site gym and free lunch", "Our campus has full-time onsite childcare.", ""):
    assert not says_onsite(_t), _t


def norm(company, ats, jid, title, url, location, remote, dept, posted, text, salary="", hint="", desc="", hybrid=False, posted_at=None):
    title = re.sub(r"\s+", " ", str(title or "")).strip()
    location = re.sub(r"\s+", " ", str(location or "")).strip()
    hybrid = bool(hybrid) or bool(re.search(r"\bhybrid\b", location, re.I))
    remote = (bool(remote) or bool(re.search(r"\bremote\b", location, re.I))) and not (hybrid and not re.search(r"\bremote\b", location, re.I))
    if remote and says_hybrid(text): remote, hybrid = False, True
    elif (remote and not re.search(r"\bremote\b|world[\s-]?wide|\banywhere\b|any location", location, re.I) and says_onsite(text)):
        remote = False                          # the hiring system's remote field, against "Workplace model: On-site" in the posting (says_onsite)
    if not remote and not hybrid and labelled_hybrid(text): hybrid = True
    limited = re.search(r"\b(us|usa|u\.s\.|united states|eu|europe|emea|apac|canada|uk|americas|latam|time ?zone|est|pst|cet)\b|anywhere in\b(?! the world\b)", location, re.I)      # "World Wide - Remote" (198 jobs), "Anywhere in the World" (23 Dec 2026)
    if location.lower() in {"n/a", "na", "none", "tbd", "-", "null", "not specified"}: location = ""
    blob = title + "\n" + text
    return {
        "id": f"{ats}-{slugify(company)}-{jid}",
        "company": company, "title": title, "url": url, "location": location,
        "remote": remote, "hybrid": hybrid,
        "dept": (dept or "").strip(), "posted": (posted or "")[:10],
        "posted_at": utc_iso(posted_at),      # the exact publishing time when the feed gives one ("" otherwise); "posted" stays the day
        "excerpt": excerpt(text), "cat": classify(title, dept or ""), "level": level(title),
        "tags": tags_of(title, blob, company),
        "russian": bool(re.search(r"\brussian\b", blob, re.I)),
        "salary": tidy_pay(salary) or pay_from_text(text, location),
        "perks": perks(text), "etype": etype(title, hint), "years": (yrs_ := years_read(text))[0], **({"years_pref": yrs_[1]} if yrs_[1] else {}),
        # the full description is kept only for recent postings: that is where it matters most (DESC_SINCE says why not for all)
        "desc": clean_html(desc) if desc and (posted or "")[:10] >= DESC_SINCE else "",
        "anywhere": bool(re.search(r"world[\s-]?wide|\banywhere\b|\bglobal(?:ly)?\b|any location", location, re.I)) and not limited,
        "_crypto": bool(CRYPTO_RE.search(blob)),
    }


# >>> not rules (21 Dec 2026: the currency a posting names, for the records made from now on; see said_pay)
# The earlier workplace checks in _norm, build and live all consult FULLY_REMOTE.
# Don't let "hybrid work model" elsewhere erase an explicit remote option first.
FULLY_REMOTE = re.compile(FULLY_REMOTE.pattern +
    r"|\b(?:or remote(?! interviews?| meetings?)|remote or hybrid|remote option|remote work (?:is )?(?:available|offered|possible)|"
    r"(?:can|may|option to) (?:also )?work (?:remotely|from home)(?=[.!;,\n]|$))\b", re.I)
_norm = norm


def norm(company, ats, jid, title, url, location, remote, dept, posted, text, salary="", *a, **k):      # noqa: F811
    """Read a new record, then apply the same text corrections as for stored records."""
    rec = _norm(company, ats, jid, title, url, location, remote, dept, posted, text, salary, *a, **k)
    mend_wage(rec, text, salary)
    rec["salary"] = said_pay(rec["salary"], ats, salary, text, rec["location"]) or pay_told.told(text, rec["location"], rec["title"]) or tip_wage(text)
    rec["closes"] = closes_on(text, rec["location"], rec["posted"])
    hint_ = str((a[0] if a else k.get("hint")) or "").upper().split()
    if set(hint_) == {"FULL_TIME", "PART_TIME"} and rec["etype"] in ("Full-time", "Part-time"): rec["etype"], rec["fullpart"] = "Full-time", True          # the hiring system names both
    mend_hands(rec, text)
    mend_degree(rec, text); mend_perks(rec, text); mend_years(rec, text); mend_hours(rec, text); mend_shift(rec, text)
    mend_posting(rec, text); mend_langs(rec, tongues.tongues(rec["title"], text))
    whole_ = (a[1] if len(a) > 1 else k.get("desc")) or ""          # Lever's closing part ("additional": "You must reside in Canada.") is in the page's text alone
    whole_ = whole_ if isinstance(whole_, str) and len(whole_) > len(text) else text
    mend_open(rec, whole_); mend_visa(rec, whole_); mend_age(rec, whole_)
    if any(t_ in TAGS_AGAIN for t_ in rec["tags"]): rec["tv"] = TAGS_V          # its skills are read by today's rules (mend_tags)
    return rec


for _t in ("Workplace type: On-site\nYou may work remotely.", "Location: Hybrid schedule\nLocation: Boston or remote",
           "Work Arrangement: Remote or hybrid work model", "Work Location: In person\nRemote work is available."):
    assert not says_onsite(_t) and not says_hybrid(_t) and not labelled_hybrid(_t), _t
assert says_hybrid("A hybrid work schedule: in office M/W/Th with the option to work from home on Tu/Fr.")
_r = {"remote": True, "years": 2, "level": "Senior", "title": "Senior Living Caregiver", "salary": "$65 an hour",
      "desc": "<p>Location: Hybrid, based in Rochester, NY</p><p>A few things that aren't required, but we would prefer:</p>"
              "<li>Having 2 years of experience in direct patient care</li><h3>Pay Range</h3><p>USD $60.00 - USD $60.00 /Hr.</p>"}
assert mend_posting(_r) and not mend_posting(_r) and not _r["remote"] and _r["hybrid"] and not _r["level"] and _r["salary"] == "$60 an hour" and (_r["years"], _r["years_pref"]) == (0, 2), _r
_r = {"salary": "$18 an hour", "tags": ["Customer service"], "desc": "<h3>Min</h3><p>USD $18.00/Hr.</p><h3>Max</h3><p>USD $23.98/Hr.</p><li>High school diploma or approved equivalent.</li>"}
assert mend_posting(_r) and not mend_posting(_r) and _r["salary"] == "$18 - $23.98 an hour" and _r["perks"] == ["No degree required"], _r
_posting_st = {"a": {"perks": ["No degree required"], "salary": ["$18 an hour", "$18 - $24 an hour"]}, "b": {"tags": ["BLS", "ACLS"], "hybrid": [False, True]}, "c": {"perks": ["No degree required"], "salary": ["$18 an hour", "$24 an hour"]}}
_rs = [{"id": "a", "salary": "$18 an hour"}, {"id": "b", "tags": ["BLS"], "desc": "<p>High school diploma required.</p>"}, {"id": "c", "salary": "$20 an hour", "perks": ["Degree or equivalent experience"]}, {"id": "d", "salary": "$15 a week"}]
assert mend_postings(_rs) == 4 and mend_postings(_rs) == 0, _rs
assert _rs == [{"id": "a", "salary": "$18 - $24 an hour", "perks": ["No degree required"]}, {"id": "b", "tags": ["BLS", "ACLS"], "desc": _rs[1]["desc"], "hybrid": True, "perks": ["No degree required"]},
               {"id": "c", "salary": "$20 an hour", "perks": ["Degree or equivalent experience"]}, {"id": "d", "salary": ""}], _rs
_posting_st = {i_: {"min_age": 16} for i_ in "abc"}
_rs = [{"id": "a"}, {"id": "b", "min_age": 14}, {"id": "c", "desc": "<p>Must be 18.</p>"}]
assert [mend_from_store(r_) for r_ in _rs] == [True, False, False] and [r_.get("min_age") for r_ in _rs] == [16, 14, None], _rs
_r = {"id": "a"}; assert mend_age(_r, "Must be 18 years or older.") and _r["min_age"] == 0 and not mend_from_store(_r) and not mend_age(_r, "Must be 18."), _r          # the text has changed since
_posting_st = {i_: {"open_to": ["EU"]} for i_ in "abcde"}
_rs = [{"id": "a"}, {"id": "b", "open_to": []}, {"id": "c", "open_to": ["Europe"]}, {"id": "d", "open_to": ["Canada"]}, {"id": "e", "open_to": [], "desc": "<p>Short.</p>"}]
assert [mend_from_store(r_) for r_ in _rs] == [True, True, True, False, False] and not any(mend_from_store(r_) for r_ in _rs) and _rs[3]["open_to"] == ["Canada"], _rs
_posting_st = None
for _o, _f, _w in (("$8.75 an hour", "$9 an hour", "$8.75 an hour"), ("$9 an hour", "$8.75 an hour", "$8.75 an hour"), ("$90K", "MX$90K", "MXN 90K"), ("$90K", "$90K", "$90K")):
    _r = {"id": "t-3", "title": "Aide", "mv": "x", "salary": _o, "location": "Austin, TX"}; mend_pay(_r, "ashby", _f); assert _r["salary"] == _w and ("mv" in _r) == (_w == _o), (_o, _f, _r)


for _t, _l, _x, _w in (("Arborist Trainee", "Milbridge, Maine, United States", "", False), ("Ship's Cook", "Liverpool, Nova Scotia, Canada", "", False), ("HGV Driver", "Dublin, Ireland", "", False),
                       ("Electrician Recruiter", "Austin, TX", "", True), ("Linux Device Driver Engineer", "Berlin", "", True), ("Dental Hygienist Coach", "Utah", "", True), ("Phlebotomist", "US Remote", "", True),
                       ("Plumber", "Austin, TX", "This is a remote position.", True), ("Quantum Mechanic", "Paris", "", True), ("Account Executive", "Austin, TX", "", True), ("Game Mechanics Designer", "Paris", "", True)):
    _r = {"title": _t, "location": _l, "remote": True, "anywhere": False, "desc": _x}
    assert mend_hands(_r) is (not _w) and _r["remote"] is _w, (_t, _r)


# <<< not rules
_gate = {a: threading.Semaphore(n) for a, n in ATS_LIMIT.items()}
_next_at, _next_lock = defaultdict(float), threading.Lock()


def polite(key):
    """Wait until the hiring system (or the Workday board) named by key may be asked again: ATS_GAP apart, across all threads."""
    gap = ATS_GAP.get(key.split(":")[0], 0)
    if not gap: return
    with _next_lock:
        now = time.monotonic()
        at = max(now, _next_at[key])
        _next_at[key] = at + gap
    if at > now: time.sleep(at - now)


def fingerprint(raw):
    """A short fingerprint of what a feed says about one posting, and of these rules (RULES)."""
    return hashlib.md5((RULES + json.dumps(raw, sort_keys=True, ensure_ascii=False, default=str)).encode()).hexdigest()[:12]


def raw_hash(raw):
    """The fingerprint of the feed's entry alone, without the rules: it changes only when the employer changes the posting."""
    return hashlib.md5(json.dumps(raw, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:12]


REREAD = os.environ.get("HRN_REREAD") == "1"        # read the text of every Workday and SmartRecruiters posting again, whatever the record holds


PARSE = None        # main() puts a pool of worker processes here: norm() is CPU work, and threads share one CPU


def parse(*a, **k):
    """norm() in one of main()'s worker processes when there are some (the reading threads wait for it), else right here. A run
    after a change to this file parses every posting it reads again; with the processes that takes a quarter of the time on GitHub's
    four CPUs."""
    if PARSE:
        try: return PARSE.submit(norm, *a, **k).result()
        except (cf.process.BrokenProcessPool, RuntimeError): pass      # the pool is gone (a worker died, or it was shut down): parse here
    return norm(*a, **k)


EN_RX = re.compile(r"\b(the|and|you|your|with|our|we|will|are|for|this|of|to)\b", re.I)
NOT_EN_RX = re.compile(r"\b(und|der|die|das|mit|für|wir|sie|ist|eine?|och|att|med|för|vi|som|är|og|til|af|på|het|een|van|voor|wij|zijn|les|des|pour|avec|nous|vous|"
                       r"est|une|los|las|para|con|una|que|del|il|di|che|não|com|uma|dla|oraz|jest|się|ja|ole)\b", re.I)


# German job titles say so even when a posting has no text in the feed (Personio gives none when a job has no English version)
DE_TITLE_RX = re.compile(r"\([mwd]\s*/\s*[wm]\s*/\s*[dmw]\)|\b\w+:in(nen)?\b|\b(für|und|im|zum|zur|mit|bei|als|oder)\b|mitarbeiter|ausbildung|werkstudent|"
                         r"kauf(mann|frau)|fachkraft|sachbearbeiter|praktikum|pflegefach|erzieher|referendar|elektriker|monteur|bürokaufm|helfer", re.I)


def english(text):
    """Is a posting (its title and text) written in English? The short common words of English against those of the languages most
    boards on the newer systems use (German, Dutch, the Nordic languages, French, Spanish, Italian, Portuguese, Polish, Finnish).
    With too few such words to count, yes unless the title is plainly German."""
    t = (text or "")[:4000]
    en, other = len(EN_RX.findall(t)), len(NOT_EN_RX.findall(t))
    if en + other >= 8: return en >= other
    return not DE_TITLE_RX.search(t)


def fetch(src, reuse=None):
    """One board: (name, its postings as records), or (name, None) when the feed did not answer, which leaves the company as it was.
    reuse(id, fingerprint) gives the record of a posting that has not changed since the last read (see fetch_feed)."""
    gate = _gate.get(src.get("ats"))
    try:
        if gate: gate.acquire()
        return fetch_feed(src, reuse)
    except Exception as ex:                                    # an odd value in one feed: leave that company as it was and carry on
        print(f"feed error for {src.get('name')}: {type(ex).__name__}: {ex}")
        return src["name"], None
    finally:
        if gate: gate.release()


def wd_date(s):
    """Workday's "Posted Today", "Posted Yesterday", "Posted 3 Days Ago", "Posted 30+ Days Ago" as a day."""
    s = (s or "").lower()
    n = 0 if "today" in s else 1 if "yesterday" in s else int(m.group(1)) if (m := re.search(r"(\d+)\+? days?", s)) else None
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat() if n is not None else ""


def per_unit(per):
    """The words tidy_pay understands for a salary period a feed names ("hour", "monthly", "per_year"...)."""
    per = str(per or "").lower()
    return " per hour" if "hour" in per else " per month" if "month" in per else " per week" if "week" in per else " per day" if "day" in per else ""


def fetch_feed(src, reuse=None):
    """Read one board. reuse, when given, is asked for each posting: reuse(id, h) returns the record made from the same feed data
    (fingerprint h) last time, or None; reuse(id) returns the last record whatever changed, used when a posting's text could not be
    read this time. collect.main gives the records of data/jobs.json; live.py gives a stand-in for jobs the site already has."""
    name, ats, tok = src["name"], src["ats"], src["token"]
    out = []
    src["not_english"] = 0             # postings left out as not in English (the newer systems only), for discover_ats.py and the log

    def en(title, text):
        if english(f"{title}\n{text}"): return True
        src["not_english"] += 1
        return False

    def add(jid, raw, make):
        """The record of one posting: last run's when the feed says the same as then, else make() (which may return None)."""
        h = fingerprint(raw)
        rec = reuse(f"{ats}-{slugify(name)}-{jid}", h) if reuse else None
        if rec is None:
            rec = make()
            if rec is None: return
            rec["h"] = h
# >>> not rules (21 Dec 2026: "MX$600K" was stored as "$600K")
        elif ats == "ashby": mend_pay(rec, ats, ashby_pay(raw))
        # what the feed itself said, for "changed" (altered; 23 Dec 2026); a time of saving alone ("updated_at") is no change of the posting
        rec["rh"] = raw_hash({k: v for k, v in raw.items() if k not in ("updated_at", "updatedAt")} if isinstance(raw, dict) else raw)
# <<< not rules
        out.append(rec)

    def details_from(posts, ident, raw_of, read):
        """Workday and SmartRecruiters: the postings' text costs one request each. Unchanged postings keep last run's record, at most
        DETAILS others are read (the list is newest first), and a posting not read this time keeps its old record if it has one."""
        asked, wait = 0, []
# >>> not rules
        more_lands = [LANDS_AGAIN]
# <<< not rules
        for p in posts:
            jid, raw = ident(p), raw_of(p)
            full_id = f"{ats}-{slugify(name)}-{jid}"
# >>> not rules (see workday_place; live.py's reuse, which has "details", counts its calls and never asks for these)
            if ats == "workday" and reuse and not hasattr(reuse, "details") and more_lands[0] > 0 and landless(reuse(full_id)):
                more_lands[0] -= 1
                wait.append((2, p, jid, raw, full_id, raw_hash(raw))); continue
# <<< not rules
            if reuse and (rec := reuse(full_id, fingerprint(raw))) is not None:
                out.append(rec); continue
            old, rh = (reuse(full_id) if reuse else None), raw_hash(raw)
            # The feed says about this posting what it said when its text was read ("rh", the fingerprint of the feed's entry alone), and
            # only the rules of this file changed: the record is kept as it is. Reading it again costs a request, and after every edit of
            # this file that was a request for every posting of every Workday board (on 18 Nov 2026 a run spent over 20 minutes on it).
            # A record made before "rh" existed is taken as unchanged once. HRN_REREAD=1 reads everything again.
            if old is not None and old.get("rh", rh) == rh and not REREAD:
                old["rh"] = rh; out.append(old); continue
            wait.append((old is not None, p, jid, raw, full_id, rh))
        # Postings the record has never held are read first (the backlog of a board just added), then those whose entry in the feed
        # changed. Before 18 Nov 2026 the order was simply newest first. The sort is stable: newest first in each.
        for _, p, jid, raw, full_id, rh in sorted(wait, key=lambda w: w[0]):
            rec = None
            if asked < DETAILS:
                asked += 1
                rec = read(p, jid)
                if rec is not None: rec["h"], rec["rh"] = fingerprint(raw), rh
# >>> not rules
                if rec is not None and ats == "workday" and landless(rec): rec["land"] = 1      # Workday gives no country either: not asked again
# <<< not rules
            if rec is None and reuse: rec = reuse(full_id)
            if rec is not None: out.append(rec)

    if ats == "greenhouse":
        d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{tok}/jobs?content=true&pay_transparency=true", 60)
        if not d or "jobs" not in d: return name, None
        for j in d["jobs"]:
            dept = ", ".join(x.get("name", "") for x in (j.get("departments") or []))
            add(j["id"], j, lambda: parse(name, ats, j["id"], j.get("title"), j.get("absolute_url"), (j.get("location") or {}).get("name"),
                                         False, dept, j.get("first_published") or j.get("updated_at"), strip_html(j.get("content")), pay_from_greenhouse(j.get("pay_input_ranges"), (j.get("location") or {}).get("name") or ""), "", html.unescape(j.get("content") or ""),
                                         posted_at=j.get("first_published")))          # the publishing time; "updated_at" moves with every edit, so it is never used as the exact time
    elif ats == "lever":
        d = get_json(f"https://api.lever.co/v0/postings/{tok}?mode=json", 60)
        if not isinstance(d, list): return name, None
        for j in d:
            def make(j=j):
                c = j.get("categories") or {}
                text = "\n".join([j.get("descriptionPlain") or ""] + [f"{l.get('text','')}\n{strip_html(l.get('content'))}" for l in (j.get("lists") or [])])
                posted = datetime.datetime.fromtimestamp(j["createdAt"] / 1000, datetime.timezone.utc).date().isoformat() if j.get("createdAt") else ""
                sr = j.get("salaryRange") or {}
                sal = f"{sr.get('min'):.0f} - {sr.get('max'):.0f} {sr.get('currency', '')}{per_unit(sr.get('interval'))}" if sr.get("min") and sr.get("max") else ""
                return parse(name, ats, j["id"], j.get("text"), j.get("hostedUrl"), c.get("location"), j.get("workplaceType") == "remote",
                            c.get("team") or c.get("department"), posted, text, sal, c.get("commitment") or "",
                            (j.get("description") or "") + "".join(f"<h3>{html.escape(l.get('text', ''))}</h3><ul>{l.get('content', '')}</ul>" for l in (j.get("lists") or [])) + (j.get("additional") or ""),
                            posted_at=j.get("createdAt"))                # milliseconds; the only time Lever's public feed has
            add(j["id"], j, make)
    elif ats == "ashby":
        d = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{tok}?includeCompensation=true", 60)
        if not d or "jobs" not in d: return name, None
        for j in d["jobs"]:
            def make(j=j):
                comp = (j.get("compensation") or {})
                sal = comp.get("scrapeableCompensationSalarySummary") or comp.get("compensationTierSummary") or ""
                wt = str(j.get("workplaceType") or "").lower()          # Ashby sets isRemote for hybrid roles too, so the workplace type decides
                return parse(name, ats, j["id"], j.get("title"), j.get("jobUrl") or j.get("applyUrl"), j.get("location"), wt == "remote" if wt else j.get("isRemote"),
                            j.get("department") or j.get("team"), j.get("publishedAt"), j.get("descriptionPlain") or strip_html(j.get("descriptionHtml")), sal, j.get("employmentType") or "", j.get("descriptionHtml") or "", wt == "hybrid", posted_at=j.get("publishedAt"))
            add(j["id"], j, make)
    elif ats == "workable":
        # The careers-page widget's feed: every published job with its text in one request (the v3 list would need one more per job).
        polite(ats)
        d = get_json(f"https://apply.workable.com/api/v1/widget/accounts/{tok}?details=true", 60)
        if not isinstance(d, dict) or not isinstance(d.get("jobs"), list): return name, None
        for j in d["jobs"]:
            def make(j=j):
                locs = [l for l in (j.get("locations") or []) if isinstance(l, dict)]
                shown = [l for l in locs if not l.get("hidden")] or locs[:1]
                loc = "; ".join(", ".join(x for x in (l.get("city"), l.get("region"), l.get("country")) if x) for l in shown[:3]) or \
                      ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
                text = strip_html(j.get("description"))
                if not en(j.get("title"), text): return None
                return parse(name, ats, j.get("shortcode"), j.get("title"), j.get("url") or j.get("shortlink"), loc, j.get("telecommuting"), j.get("department") or j.get("function"),
                            j.get("published_on") or j.get("created_at"), text, "", j.get("employment_type") or "", j.get("description") or "")
            if j.get("shortcode"): add(j["shortcode"], j, make)
    elif ats == "recruitee":
        polite(ats)
        d = get_json(f"https://{tok}.recruitee.com/api/offers/", 60)
        if not isinstance(d, dict) or not isinstance(d.get("offers"), list): return name, None
        codes = {"intern": "intern", "parttime": "parttime", "contract": "contract", "freelance": "contract", "temporary": "temporary", "fixed": "fixedterm", "fulltime": "fulltime"}
        for j in d["offers"]:
            if j.get("status") not in (None, "published"): continue
            def make(j=j):
                text = strip_html((j.get("description") or "") + "\n" + (j.get("requirements") or ""))
                if not en(j.get("title"), text): return None
                locs = [l for l in (j.get("locations") or []) if isinstance(l, dict)]
                loc = "; ".join(", ".join(x for x in (l.get("city"), l.get("country")) if x) for l in locs[:3]) if len(locs) > 1 else \
                      j.get("location") or ", ".join(x for x in (j.get("city"), j.get("country")) if x)
                s = j.get("salary") or {}
                sal = f"{s.get('min')} - {s.get('max')} {s.get('currency') or ''}{per_unit(s.get('period'))}" if s.get("min") and s.get("max") else ""
                code = str(j.get("employment_type_code") or "").replace("_", "")
                at = str(j.get("published_at") or j.get("created_at") or "").replace(" UTC", "+00:00").replace(" ", "T", 1)
                desc = (j.get("description") or "") + (f"<h3>Requirements</h3>{j['requirements']}" if j.get("requirements") else "")
                return parse(name, ats, j["id"], j.get("title"), j.get("careers_url"), loc, j.get("remote"), j.get("department"), at[:10], text, sal,
                            next((v for k, v in codes.items() if k in code), ""), desc, j.get("hybrid"), posted_at=at)
            if j.get("id"): add(j["id"], j, make)
    elif ats == "teamtailor":
        # The public RSS feed of the careers site (it has the remote status, the department and the places, which the JSON feed lacks).
        host = tok if "." in tok else f"{tok}.teamtailor.com"
        polite(ats)
        x = get_text(f"https://{host}/jobs.rss", 60, accept="application/rss+xml")
        try: channel = ET.fromstring(x).find("channel") if x else None
        except ET.ParseError: channel = None
        items = channel.findall("item") if channel is not None else None
        if items is None: return name, None
        tt = "{https://teamtailor.com/locations}"
        for it in items:
            link = (it.findtext("link") or "").strip()
            m = re.search(r"/jobs/(\d+)", link)
            if not m: continue
            raw = {c.tag: (c.text or "").strip() for c in it if c.tag != f"{tt}locations"}
            raw["places"] = [[(g.text or "").strip() for g in l] for l in it.iter(f"{tt}location")]
            def make(it=it, link=link, jid=m.group(1)):
                desc = it.findtext("description") or ""
                text = strip_html(desc)
                title = (it.findtext("title") or "").strip()
                if not en(title, text): return None
                places = [", ".join(x for x in (l.findtext(f"{tt}city"), l.findtext(f"{tt}country")) if x) for l in it.iter(f"{tt}location")]
                status = (it.findtext("remoteStatus") or "").lower()          # none, hybrid, temporary or fully
                try: at = email.utils.parsedate_to_datetime(it.findtext("pubDate") or "").isoformat()
                except Exception: at = ""
                return parse(name, ats, jid, title, link, "; ".join(p for p in places[:3] if p), status == "fully", it.findtext(f"{tt}department") or "",
                            at[:10], text, "", "", desc, status == "hybrid", posted_at=at)
            add(m.group(1), raw, make)
    elif ats == "personio":
        host = tok if "." in tok else f"{tok}.jobs.personio.de"
        polite(ats)
        x = get_text(f"https://{host}/xml?language=en", 60, accept="application/xml")
        try: posts = ET.fromstring(x).findall("position") if x else None
        except ET.ParseError: posts = None
        if posts is None: return name, None
        kinds = {"intern": "intern", "trainee": "intern", "working_student": "intern", "freelance": "contract", "temporary": "temporary"}
        for p in posts:
            jid = (p.findtext("id") or "").strip()
            if not jid: continue
            raw = {c.tag: (c.text or "").strip() for c in p if c.tag != "jobDescriptions"}
            raw["d"] = [((d.findtext("name") or ""), (d.findtext("value") or "")) for d in p.iter("jobDescription")]
            raw["o"] = [o.text for o in p.iter("office")]
            def make(p=p, jid=jid, raw=raw):
                desc = "".join(f"<h3>{html.escape(n.strip())}</h3>{v}" for n, v in raw["d"])
                text = strip_html(desc)
                title = (p.findtext("name") or "").strip()
                if not text.strip():                       # asked for English, Personio leaves out the text of a job that has no English version
                    src["not_english"] += 1; return None
                if not en(title, text): return None
                offices = list(dict.fromkeys(o.strip() for o in raw["o"] if o and o.strip()))
                kind = (p.findtext("employmentType") or "").strip()
                hint = kinds.get(kind) or ("parttime" if "part" in (p.findtext("schedule") or "") else "fulltime" if kind == "permanent" else "")
                at = (p.findtext("createdAt") or "").strip()
                return parse(name, ats, jid, title, f"https://{host}/job/{jid}?language=en", "; ".join(offices[:3]), False, p.findtext("department") or "",
                            at[:10], text, "", hint, desc, posted_at=at)
            add(jid, raw, make)
    elif ats == "workday":
        # The JSON the careers site itself reads ("cxs"). The token is "<tenant>.<wdN>/<site>", from <tenant>.<wdN>.myworkdayjobs.com/<site>.
        host, site = tok.split("/", 1)
        base = f"https://{host}.myworkdayjobs.com/wday/cxs/{host.split('.')[0]}/{site}"
        posts, total = [], None
# >>> not rules (22 Dec 2026: OVERFLOW, wd_list)
        OVERFLOW.discard(name)
# <<< not rules
        while len(posts) < LIST_MAX:
            polite(f"workday:{host}")
            d = post_json(base + "/jobs", {"appliedFacets": {}, "limit": 20, "offset": len(posts), "searchText": ""}, 40)
            if not isinstance(d, dict) or not isinstance(d.get("jobPostings"), list):
                return name, None                               # a list cut short would close the jobs on its later pages
            if total is None: total = int(d.get("total") or 0)  # only the first page gives the total
# >>> not rules (22 Dec 2026: NVIDIA has 2,675 open jobs, its list says 2,000 and its 2,001st posting is its first again; Northrop Grumman's
# 3,489 go past LIST_MAX. Such a list is read in parts, one value of a facet each (wd_list), unless our server is only looking at its
# newest pages (live.Listing). A list that could not be read whole that way closes none of its jobs (OVERFLOW).)
            if not posts and wd_whole(total) and not getattr(getattr(reuse, "listing", None), "whole", True):
                OVERFLOW.add(name)              # our server reads only the newest pages: such a list closes nothing, even when it reads to the end
            elif not posts and wd_whole(total):
                got = wd_list(base, host, {}, first=d)
                if got is None: return name, None
                posts, whole_ = got
                if not whole_: OVERFLOW.add(name)
                break
# <<< not rules
            posts += d["jobPostings"]
            if not d["jobPostings"] or len(posts) >= total: break
        def ident(p):
            tail = str(p.get("externalPath") or "").rstrip("/").rsplit("/", 1)[-1]
            return tail.rsplit("_", 1)[-1] if "_" in tail else slugify(tail)[:40]
        def read(p, jid):
            polite(f"workday:{host}")
            info = (get_json(base + p["externalPath"], 40) or {}).get("jobPostingInfo")
            if not isinstance(info, dict) or not info.get("title"): return None
            text = strip_html(info.get("jobDescription"))
            if not en(info['title'], text): return None
            more = info.get("additionalLocations") if isinstance(info.get("additionalLocations"), list) else []
            loc = "; ".join([info.get("location") or p.get("locationsText") or ""] + [str(x) for x in more[:2]])
# >>> not rules (2 Dec 2026: the country comes with the postings read from now on and those landless() asks for; no other is parsed again)
            loc = workday_place(loc, info)
# <<< not rules
            kind = str(info.get("remoteType") or "").lower()
            return parse(name, ats, jid, info["title"], info.get("externalUrl") or f"https://{host}.myworkdayjobs.com/{site}{p['externalPath']}", loc,
                        kind in ("remote", "fully remote", "virtual"), "", info.get("startDate") or wd_date(info.get("postedOn") or p.get("postedOn")), text, "",
                        info.get("timeType") or "", info.get("jobDescription") or "", kind == "hybrid")
        # "postedOn" ("Posted 3 Days Ago") changes every day, so it is not part of a posting's fingerprint
        details_from([p for p in posts if p.get("externalPath") and p.get("title")], ident,
                     lambda p: {k: p.get(k) for k in ("title", "externalPath", "locationsText", "bulletFields")}, read)
    elif ats == "smartrecruiters":
        # The Posting API: a list (100 a request) without the text, then one request per posting for it.
        base = f"https://api.smartrecruiters.com/v1/companies/{tok}/postings"
        posts, total = [], None
        while len(posts) < LIST_MAX:
            polite(ats)
            d = get_json(f"{base}?limit=100&offset={len(posts)}", 40)
            if not isinstance(d, dict) or not isinstance(d.get("content"), list): return name, None
            total = int(d.get("totalFound") or 0)
            posts += d["content"]
            if not d["content"] or len(posts) >= total: break
# >>> not rules (22 Dec 2026: a list longer than LIST_MAX is read to LIST_MAX, and the jobs past it are not closed: OVERFLOW)
        OVERFLOW.discard(name)
        if total and LIST_MAX <= len(posts) < total: OVERFLOW.add(name)
# <<< not rules
        def read(p, jid):
            polite(ats)
            full = get_json(f"{base}/{jid}", 40)
            if not isinstance(full, dict): return None
            secs = ((full.get("jobAd") or {}).get("sections") or {})
            parts = [secs.get(k) or {} for k in ("jobDescription", "qualifications", "additionalInformation", "companyDescription")]
            desc = "".join(f"<h3>{html.escape(s.get('title') or '')}</h3>{s.get('text')}" for s in parts if s.get("text"))
            text = strip_html(desc)
            if not en(p.get('name'), text): return None
            l = p.get("location") or {}
            loc = l.get("fullLocation") or ", ".join(x for x in (l.get("city"), l.get("region"), str(l.get("country") or "").upper()) if x)
            return parse(name, ats, jid, p.get("name"), full.get("postingUrl") or f"https://jobs.smartrecruiters.com/{tok}/{jid}", loc, l.get("remote"),
                        (p.get("department") or {}).get("label") or (p.get("function") or {}).get("label") or "", p.get("releasedDate"), text, "",
                        (p.get("typeOfEmployment") or {}).get("label") or "", desc, l.get("hybrid"), posted_at=p.get("releasedDate"))
        english_ones = [p for p in posts if p.get("id") and p.get("name") and str((p.get("language") or {}).get("code") or "en").lower().startswith("en")]
        details_from(english_ones, lambda p: p["id"], lambda p: {k: v for k, v in p.items() if k != "creator"}, read)
    else:
        return name, None
    return name, out


def direct_desc(text):
    """The description an employer typed in the account (plain text), as paragraphs for the job page."""
    return "".join(f"<p>{html.escape(p_.strip())}</p>" for p_ in str(text or "").split("\n") if p_.strip())


# >>> not rules (jobs posted in the account, placements, and the run itself: to the end of the file)
# US federal jobs (19 Nov 2026, the owner: "find more jobs; I think USAJOBS has an open API"). USAJOBS is the federal government's own
# hiring site, so a federal job read from it is read from the employer, as everywhere else on this site. Its Historic JOA endpoint
# needs no key and its robots.txt allows it; it gives every announcement with its dates, pay, places and schedule, but not the text,
# so the record's text is written from those fields. One board per department (sources_gov.json, "token": the department code); an
# announcement counts while USAJOBS says it is accepting applications and its closing date has not passed.
USAJOBS = "https://data.usajobs.gov"
USAJOBS_JUNK = re.compile(r"\btest\b.*\b(?:expire|reminder|ignore)\b|do not apply|don.t apply", re.I)


def gov_title(t):
    """Many announcements are titled in capitals ("AIRCRAFT ENGINE MECHANIC (Title 32)"): capitalised normally, short words and
    known abbreviations kept."""
    t = re.sub(r"\s+", " ", t or "").strip()
    if sum(c.isupper() for c in t) < 0.6 * max(1, sum(c.isalpha() for c in t)): return t
    small = {"of", "and", "or", "the", "for", "in", "on", "at", "to", "a", "an", "with"}
    keep = {"IT", "HR", "US", "U.S.", "VA", "DOD", "GS", "WG", "RN", "LPN", "EMT", "ICU", "OR", "ER", "TSA", "FBI", "IRS", "NASA", "II", "III", "IV", "MD", "PA", "NP"}
    out = []
    for i, w in enumerate(t.split(" ")):
        core = w.strip("()[],/-")
        if core.upper() in keep: out.append(w.upper() if core.isalpha() else w)
        elif i and core.lower() in small: out.append(w.lower())
        else: out.append("-".join(x[:1].upper() + x[1:].lower() for x in w.split("-")))
    return " ".join(out)


def fetch_usajobs(src, reuse=None):
    name, tok = src["name"], src["token"]
    today = datetime.date.today().isoformat()
    url, rows, pages = f"{USAJOBS}/api/historicjoa?HiringDepartmentCodes={tok}&StartPositionCloseDate={today}", [], 0
    while url and pages < 60:
        polite("usajobs")
        d = get_json(url, 60)
        if not isinstance(d, dict) or not isinstance(d.get("data"), list): return name, None      # a failed page: the department stays as it was
        rows += d["data"]; pages += 1
        nxt = (d.get("paging") or {}).get("next")
        url = USAJOBS + nxt if nxt else None
    out = []
    for r in rows:
        if r.get("positionOpeningStatus") != "Accepting applications" or (r.get("positionCloseDate") or "") < today: continue
        title = gov_title(r.get("positionTitle"))
        if not title or USAJOBS_JUNK.search(title): continue
        jid = str(r.get("usajobsControlNumber") or "")
        if not jid: continue
        h = fingerprint({k: v for k, v in r.items() if k != "positionOpeningStatus"})
        rec = reuse(f"usajobs-{slugify(name)}-{jid}", h) if reuse else None
        if rec is None:
            locs = [", ".join(x for x in (l.get("positionLocationCity"), l.get("positionLocationState")) if x) or (l.get("positionLocationCountry") or "")
                    for l in (r.get("positionlocations") or [])]
            loc = "; ".join(dict.fromkeys(x for x in locs if x))[:300]
            per = (r.get("salaryType") or "").lower()
            lo, hi = r.get("minimumSalary"), r.get("maximumSalary")
            pay = ""
            if lo and hi and "hour" in per: pay = f"${lo:,.2f} – ${hi:,.2f} an hour"
            elif lo and hi and "year" in per and lo >= 10000: pay = f"${lo:,.0f} – ${hi:,.0f} a year"
            agency = (r.get("hiringAgencyName") or "").strip()
            paths = ", ".join(x.get("hiringPath") for x in (r.get("hiringpaths") or []) if x.get("hiringPath"))
            if not pay and paths in ("", "Custom announcement"): continue          # internal test and placeholder announcements ("PD Prod Deploy 0426")
            facts = [f"{agency}, {r.get('hiringDepartmentName') or name}." if agency else "",
                     f"{r.get('workSchedule') or ''} {(r.get('appointmentType') or '').lower()} position".strip().capitalize() + ".",
                     f"Pay grade {r.get('payScale')} {r.get('minimumGrade')}" + (f" to {r.get('maximumGrade')}" if r.get('maximumGrade') not in (None, r.get('minimumGrade')) else "") + "." if r.get("payScale") else "",
                     f"Open to: {paths}." if paths else "",
                     f"Security clearance: {r.get('securityClearance')}." if r.get("securityClearanceRequired") == "Y" and r.get("securityClearance") else "",
                     f"Travel: {r.get('travelRequirement')}." if r.get("travelRequirement") else "",
                     "Telework eligible." if r.get("teleworkEligible") == "Y" else "",
                     f"Openings: {r.get('totalOpenings')}." if str(r.get("totalOpenings") or "").isdigit() else "",
                     f"Applications close on {r.get('positionCloseDate')}. The full announcement, duties and how to apply are on USAJOBS, the federal government's hiring site."]
            text = " ".join(x for x in facts if x)
            # the agency goes into the text, not the department field: words such as "Revenue" in an agency's name would steer the category
            rec = parse(name, "usajobs", jid, title, f"https://www.usajobs.gov/job/{jid}", loc, False, "", r.get("positionOpenDate") or "", text, pay,
                        f"{r.get('workSchedule') or ''} {r.get('appointmentType') or ''}", "<p>" + html.escape(text) + "</p>")
            if rec is None: continue
            rec["h"] = h
        rec["rh"] = raw_hash({k: v for k, v in r.items() if k != "positionOpeningStatus"})          # see add() in fetch_feed
        out.append(rec)
    return name, out


# JazzHR (19 Nov 2026, the owner: "find more jobs"). Small and mid-sized US employers' own job boards, each at
# https://<company>.applytojob.com/apply (sources_jazz.json, "token": the subdomain; discover_jazz.py finds them). robots.txt of
# app.jazz.co and of every board allows everything but /cb to any crawler. A board is read the way its careers page shows it: the
# list page gives every open job with its address, title, place and department in one request (JazzHR's five sitemaps, which
# discover_jazz.py reads, miss some jobs and give a fifth of the rest under an older address that answers "410 Gone"). Each job
# new to the record costs one more request, its own page, for the text: the JobPosting data in it (date, type, pay, text) when
# the employer publishes it to search engines, else the page itself. At most DETAILS such pages per board in one read (120 here,
# 15 in live.py), postings the record has never held first; the rest wait for the next read, as on Workday.
import net as _net                        # noqa: E402  (net.get_text itself: discover_ats.py swaps collect.get_text for a cache)

JAZZ_JOB = re.compile(r"""https?://([a-z0-9-]+)\.applytojob\.com/apply/([A-Za-z0-9]{6,20})/([^"'?#<\s]*)""")
JAZZ_LD = re.compile(r"""<script[^>]*application/ld\+json[^>]*>(.*?)</script>""", re.S)
_jazz_skip = set()                         # postings found not in English since this process started (live.py): not asked for again


def jazz_list(page):
    """The jobs on a JazzHR board's list page: [(id, address, title, place, department)], or None when it is not a board's list."""
    if page and "This account is no longer active" in page: return []       # the company left JazzHR: its jobs are closed
    if not page or "resumator-jobboard" not in page: return None
    found = list(JAZZ_JOB.finditer(page))
    out, seen = [], set()
    for i, m in enumerate(found):
        jid = m.group(2)
        if jid in seen: continue
        end = found[i + 1].start() if i + 1 < len(found) else len(page)
        seg = page[m.end():end]
        seg = seg[:seg.find("</ul>")] if "</ul>" in seg else seg              # the job's own line of facts, not what follows the list
        t = re.match(r"""[^>]*>(.*?)</a>""", seg, re.S)
        title = html.unescape(re.sub(r"<[^>]+>|\s+", " ", t.group(1))).strip() if t else ""
        if not title: continue
        seen.add(jid)
        def field(icon):
            f = re.search(rf"""<i class=['"]fa {icon}['"]></i>([^<]*)""", seg)
            return re.sub(r"\s+", " ", html.unescape(f.group(1))).strip() if f else ""
        place = ", ".join(dict.fromkeys(p.strip() for p in field("fa-map-marker").split(",") if p.strip()))   # "Singapore, Singapore, Singapore"
        out.append((jid, f"https://{m.group(1)}.applytojob.com/apply/{jid}/{m.group(3)}", title, place, field("fa-sitemap")))
    return out


def jazz_page(page):
    """What a JazzHR job page says: its JobPosting data when it has some, else the description and attributes of the page itself."""
    for b in JAZZ_LD.findall(page or ""):
        try: d = json.loads(b, strict=False)
        except ValueError: continue
        if isinstance(d, dict) and d.get("@type") == "JobPosting" and d.get("description"): return d
    m = re.search(r"""id=["']job-description["'][^>]*>(.*?)(?:<div[^>]*resumator-mobile-apply-wrapper|<div[^>]*id=["']job-application-form-container)""", page or "", re.S)
    if not m: return {}
    def attr(name):
        a = re.search(rf"""title=["']{name}["'][^>]*>\s*(?:<i[^>]*></i>)?([^<]*)""", page)
        return re.sub(r"\s+", " ", html.unescape(a.group(1))).strip() if a else ""
    return {"description": re.sub(r"(?:\s*</div>)+\s*$", "", m.group(1)), "employmentType": attr("Type"), "department": attr("Department")}


def jazz_pay(d):
    """baseSalary of a JobPosting as text tidy_pay reads ("100000 - 120000 USD", "18 - 22 USD per hour"), or ""."""
    s = d.get("baseSalary") if isinstance(d.get("baseSalary"), dict) else {}
    v = s.get("value") if isinstance(s.get("value"), dict) else {"value": s.get("value")}
    try:
        lo, hi = float(v.get("minValue") or v.get("value") or 0), float(v.get("maxValue") or v.get("value") or 0)
    except (TypeError, ValueError):
        return ""
    if lo <= 0 or hi < lo: return ""
    num = lambda x: f"{x:.2f}" if x < 1000 else f"{x:.0f}"           # hourly pay keeps its cents
    return (f"{num(lo)} - {num(hi)}" if hi > lo else num(lo)) + f" {s.get('currency') or v.get('currency') or 'USD'}{per_unit(v.get('unitText'))}"


def fetch_jazzhr(src, reuse=None):
    name, tok = src["name"], src["token"]
    src["not_english"] = 0
    polite("jazzhr")
    jobs = jazz_list(_net.get_text(f"https://{tok}.applytojob.com/apply", 60, accept="text/html", compressed=True))
    if jobs is None: return name, None                     # no answer, or not a board: the company stays as it was
    out, wait = [], []
    for jid, url, title, place, dept in jobs:
        raw = {"url": url, "title": title, "place": place, "dept": dept}
        full_id = f"jazzhr-{slugify(name)}-{jid}"
        if reuse and (rec := reuse(full_id, fingerprint(raw))) is not None:
            out.append(rec); continue
        old, rh = (reuse(full_id) if reuse else None), raw_hash(raw)
        # unchanged on the list and only these rules changed: keep the record rather than ask for the page again (as on Workday)
        if old is not None and old.get("rh", rh) == rh and not REREAD:
            old["rh"] = rh; out.append(old); continue
        wait.append((old is not None, jid, url, title, place, dept, raw, rh, full_id))
    asked = 0
    for _, jid, url, title, place, dept, raw, rh, full_id in sorted(wait, key=lambda w: w[0]):
        rec = None
        if asked < DETAILS and full_id not in _jazz_skip:
            asked += 1
            polite("jazzhr")
            d = jazz_page(_net.get_text(url, 40, accept="text/html", compressed=True))
            desc = str(d.get("description") or "")
            if "<" not in desc and "&lt;" in desc: desc = html.unescape(desc)        # markup written as text inside the JSON
            text = strip_html(desc)
            if not d:
                pass                                       # gone since the list was read, or no answer: asked again next time
            elif not english(f"{title}\n{text}"):
                src["not_english"] += 1; _jazz_skip.add(full_id)
            else:
                lt = d.get("jobLocationType")
                remote = "TELECOMMUTE" in (lt if isinstance(lt, list) else [lt])
                if not place:                              # the list names no place: the JobPosting's addresses, if any
                    locs = d.get("jobLocation") if isinstance(d.get("jobLocation"), list) else [d.get("jobLocation")]
                    addrs = [l["address"] for l in locs if isinstance(l, dict) and isinstance(l.get("address"), dict)]
                    parts = [", ".join(str(a[k]).strip() for k in ("addressLocality", "addressRegion", "addressCountry") if str(a.get(k) or "").strip())
                             for a in addrs[:3]]
                    place = "; ".join(dict.fromkeys(p for p in parts if p))
                kind = d.get("employmentType")
                kind = " ".join(kind) if isinstance(kind, list) else str(kind or "")
                rec = parse(name, "jazzhr", jid, title, url, place, remote, dept or d.get("department") or "", str(d.get("datePosted") or "")[:10],
                            text, jazz_pay(d), kind, desc)
                if rec is not None: rec["h"], rec["rh"] = fingerprint(raw), rh
        if rec is None and reuse: rec = reuse(full_id)
        if rec is not None: out.append(rec)
    return name, out


AGAIN = 300


def detail_board(src, reuse, ats, items, read, again=lambda rec: False):
    """A board whose list names its postings and whose text costs one request a posting (Breezy, BambooHR), read as fetch_jazzhr
    reads JazzHR: an unchanged posting keeps its record, at most DETAILS others are read (those the record has never held first),
    and the rest wait for the next read. items: [(id, what the list says of it)]; read(id, raw) gives the record, or None.
    again(record): True for a record to read again although the list says its posting has not changed; these come last, up to AGAIN
    pages a read in all."""
    name, out, wait = src["name"], [], []
    src["not_english"] = 0
    for jid, raw in items:
        full_id = f"{ats}-{slugify(name)}-{jid}"
        if reuse and (rec := reuse(full_id, fingerprint(raw))) is not None and not again(rec):
            out.append(mend_pay(rec, ats, raw.get("pay") or "")); continue             # Breezy's list holds the pay ("R$110,000", 21 Dec 2026)
        old, rh = (reuse(full_id) if reuse else None), raw_hash(raw)
        if old is not None and old.get("rh", rh) == rh and not REREAD and not again(old):
            old["rh"] = rh; out.append(mend_pay(old, ats, raw.get("pay") or "")); continue
        wait.append((2 if old is not None and again(old) else old is not None, jid, raw, rh, full_id))
    asked = 0
    for rank, jid, raw, rh, full_id in sorted(wait, key=lambda w: w[0]):
        rec = None
        if (asked < DETAILS or rank == 2 and asked < AGAIN) and full_id not in _jazz_skip:
            asked += 1
            polite(ats)
            rec = read(jid, raw)
            if rec == "not english":
                src["not_english"] += 1; _jazz_skip.add(full_id); rec = None
            elif rec is not None:
                rec["h"], rec["rh"] = fingerprint(raw), rh
        if rec is None and reuse: rec = reuse(full_id)
        if rec is not None: out.append(rec)
    return name, out


# Breezy HR (https://<company>.breezy.hr, sources_breezy.json, "token": the subdomain; discover_ats.py finds them). /json is the list
# its careers page reads: every published position with its place, remote flag, type, date and pay. The text is on the position's
# own page, in the JobPosting data it publishes for search engines. robots.txt of a board (19 Nov 2026) keeps crawlers out of
# /css, /fonts, /stylesheets and /javascripts only.
def _nm(x):
    """A field Breezy gives either as {"name": ...} or as plain text."""
    return str((x.get("name") if isinstance(x, dict) else x) or "").strip()


def breezy_place(loc):
    loc = loc if isinstance(loc, dict) else {}
    parts = [_nm(loc.get("city")), _nm(loc.get("state")), _nm(loc.get("country"))]
    return ", ".join(dict.fromkeys(p for p in parts if p)) or str(loc.get("name") or "").strip()


def fetch_breezy(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("breezy")
    d = get_json(f"https://{tok}.breezy.hr/json", 60)
    if not isinstance(d, list): return name, None
    items = []
    for p in d:
        if not isinstance(p, dict) or not p.get("id") or not p.get("name") or not p.get("url"): continue
        locs = [l for l in (p.get("locations") or [p.get("location")]) if isinstance(l, dict)]
        rd = [str((l.get("remote_details") if isinstance(l.get("remote_details"), dict) else {}).get("value") or "") for l in locs]
        items.append((p["id"], {"url": p["url"], "title": p["name"], "place": "; ".join(dict.fromkeys(x for x in map(breezy_place, locs[:4]) if x)),
                                "remote": any(l.get("is_remote") for l in locs) and "hybrid" not in rd, "hybrid": "hybrid" in rd,
                                "type": _nm(p.get("type")), "dept": _nm(p.get("department")),
                                "posted": str(p.get("published_date") or ""), "pay": str(p.get("salary") or "")}))

    def read(jid, raw):
        d = jazz_page(_net.get_text(raw["url"], 40, accept="text/html", compressed=True))
        desc = str(d.get("description") or "")
        if not d or not desc: return None
        text = strip_html(desc)
        if not english(f"{raw['title']}\n{text}"): return "not english"
        # the day and the time from the same field: the list's published_date moves when a posting is published again, the page's
        # datePosted keeps the first day (teardown, 26 Nov 2026: a posting of 27 Feb read "3 h" from the list's time; build.exact)
        at = str(d.get("datePosted") or raw["posted"] or "")
        return parse(name, "breezy", jid, raw["title"], raw["url"], raw["place"], raw["remote"], raw["dept"], at[:10],
                     text, raw["pay"] or jazz_pay(d), raw["type"], desc, raw["hybrid"], posted_at=at or None)
    return detail_board(src, reuse, "breezy", items, read)


# BambooHR (https://<company>.bamboohr.com/careers, sources_bamboo.json, "token": the subdomain). /careers/list is the list its
# careers page reads; /careers/<id>/detail gives one opening with its text, date, pay and address. robots.txt of a board
# (19 Nov 2026): "Disallow:" with nothing after it, so everything may be read.
BAMBOO_TYPE = {"1": "remote", "2": "hybrid"}            # locationType of an opening; anything else is on site


def bamboo_place(loc, ats_loc=None):
    loc, al = (loc if isinstance(loc, dict) else {}), (ats_loc if isinstance(ats_loc, dict) else {})
    parts = [loc.get("city") or al.get("city"), loc.get("state") or al.get("state") or al.get("province"), loc.get("addressCountry") or al.get("country")]
    return ", ".join(dict.fromkeys(str(p).strip() for p in parts if p and str(p).strip()))


def fetch_bamboohr(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("bamboohr")
    d = get_json(f"https://{tok}.bamboohr.com/careers/list", 60)
    if not isinstance(d, dict) or not isinstance(d.get("result"), list): return name, None
    items = []
    for p in d["result"]:
        if not isinstance(p, dict) or not p.get("id") or not p.get("jobOpeningName"): continue
        kind = BAMBOO_TYPE.get(str(p.get("locationType") or ""), "")
        items.append((str(p["id"]), {"title": p["jobOpeningName"], "place": bamboo_place(p.get("location"), p.get("atsLocation")),
                                     "remote": bool(p.get("isRemote")) or kind == "remote", "hybrid": kind == "hybrid",
                                     "type": str(p.get("employmentStatusLabel") or ""), "dept": str(p.get("departmentLabel") or "")}))

    def read(jid, raw):
        x = (get_json(f"https://{tok}.bamboohr.com/careers/{jid}/detail", 40) or {}).get("result") or {}
        o = x.get("jobOpening") if isinstance(x, dict) else None
        if not isinstance(o, dict) or not o.get("description"): return None
        desc, url = str(o["description"]), str(o.get("jobOpeningShareUrl") or f"https://{tok}.bamboohr.com/careers/{jid}")
        text = strip_html(desc)
        if not english(f"{raw['title']}\n{text}"): return "not english"
        kind = BAMBOO_TYPE.get(str(o.get("locationType") or ""), "")
        return parse(name, "bamboohr", jid, raw["title"], url, bamboo_place(o.get("location"), o.get("atsLocation")) or raw["place"],
                     raw["remote"] or kind == "remote", raw["dept"], str(o.get("datePosted") or "")[:10], text, str(o.get("compensation") or "").strip(),
                     str(o.get("employmentStatusLabel") or raw["type"]), desc, raw["hybrid"] or kind == "hybrid")
    return detail_board(src, reuse, "bamboohr", items, read)


# Paylocity (https://recruiting.paylocity.com/recruiting/jobs/All/<company id>/<name>, sources_paylocity.json, "token": the company
# id, a GUID; discover_ats.py finds them in Common Crawl's index). The board's page carries its list in window.pageData: every open
# posting with its place, remote flag, department and date; internal postings (for the company's own staff) are left out. The text
# is on the posting's page (/Recruiting/Jobs/Details/<id>), in the JobPosting data it publishes for search engines.
# recruiting.paylocity.com has no robots.txt (20 Nov 2026: 404), so nothing is asked to stay out. IndeedRemoteType is 2 on nearly
# every posting, on site or not (a sample of 187 on 20 Nov 2026), so only IsRemote says remote.
PAYLOCITY = "https://recruiting.paylocity.com/recruiting/jobs/All/"
PL_DATA = re.compile(r"window\.pageData\s*=\s*(\{.*?\});\s*</script>", re.S)
# What the posting's page says above its text and its JobPosting data does not (23 Dec 2026): "Hybrid Remote" or "Fully Remote" beside the
# place, and "Job Type: Full-time". IsRemote of the list is true for both: 19 of 30 "remote" postings opened were hybrid ("Senior Project
# Manager", The Marine Mammal Center: "primarily based on site in Sausalito"), and 95% of the 95,399 open jobs had no type of employment.
PL_PLACE = re.compile(r'<div class="preview-location">\s*(Hybrid|Fully) Remote\b', re.I)
PL_TYPE = re.compile(r'job-listing-header">\s*Job Type\s*</div>\s*<div[^>]*>([^<]{1,80})</div>', re.I)
PL_AGAIN = [1200]              # records without a type read again in one run, beside every "remote" one, once each ("wl")
_pl_lock = threading.Lock()


def paylocity_says(page, remote):
    """(remote, hybrid, type of employment) of a posting from its page and the list's IsRemote."""
    w, t = PL_PLACE.search(page or ""), PL_TYPE.search(page or "")
    hybrid = bool(w) and w.group(1).lower() == "hybrid"
    return (bool(w) and not hybrid) or (remote and not hybrid), hybrid, html.unescape(t.group(1)).strip() if t else ""


assert paylocity_says('<div class="preview-location">\nHybrid Remote              <span> &bull; </span>', True) == (False, True, "")
assert paylocity_says('<div class="preview-location">\nFully Remote <span></span></div><div class="job-listing-header">Job Type</div>\n          <div>Full-time</div>', True) == (True, False, "Full-time")
assert paylocity_says('<div class="preview-location">\n <a href="#">Hobart, WI</a></div>', False) == (False, False, "") and paylocity_says("", True) == (True, False, "")


def paylocity_list(page):
    """The postings in a Paylocity board's page, or None when the page is not one."""
    m = PL_DATA.search(page or "")
    if not m: return None
    try: d = json.loads(m.group(1))
    except ValueError: return None
    return d.get("Jobs") if isinstance(d, dict) and isinstance(d.get("Jobs"), list) else None


def fetch_paylocity(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("paylocity")
    jobs = paylocity_list(get_text(f"{PAYLOCITY}{tok}/jobs", 60, accept="text/html"))
    if jobs is None: return name, None
    items = []
    for p in jobs:
        if not isinstance(p, dict) or not p.get("JobId") or not str(p.get("JobTitle") or "").strip() or p.get("IsInternal"): continue
        loc = p.get("JobLocation") if isinstance(p.get("JobLocation"), dict) else {}
        place = ", ".join(dict.fromkeys(str(x).strip() for x in (loc.get("City"), loc.get("State"), loc.get("Country")) if x and str(x).strip()))
        items.append((str(p["JobId"]), {"title": str(p["JobTitle"]).strip(), "place": place, "remote": p.get("IsRemote") is True,
                                        "dept": str(p.get("HiringDepartment") or ""), "posted": str(p.get("PublishedDate") or "")}))

    def read(jid, raw):
        url = f"https://recruiting.paylocity.com/Recruiting/Jobs/Details/{jid}"
        page = _net.get_text(url, 40, accept="text/html", compressed=True)
        d = jazz_page(page)
        desc = str(d.get("description") or "")
        if not desc: return None
        text = strip_html(desc)
        if not english(f"{raw['title']}\n{text}"): return "not english"
        at = str(d.get("datePosted") or raw["posted"] or "")       # day and time from one field (fetch_breezy says why)
        remote, hybrid, kind = paylocity_says(page, raw["remote"])
        rec = parse(name, "paylocity", jid, raw["title"], url, raw["place"], remote, raw["dept"], at[:10],
                    text, jazz_pay(d), str(d.get("employmentType") or "") or kind, desc, hybrid, posted_at=at or None)
        rec["wl"] = 1                                   # its workplace and type were read from its page
        return rec

    picked = set()

    def again(rec):
        """A record made before the page's own words were read: every "remote" one, and PL_AGAIN others a run that have no type."""
        if rec.get("wl") or hasattr(reuse, "details"): return False
        if rec["id"] in picked: return True
        if not rec.get("remote"):
            if rec.get("etype"): return False
            with _pl_lock:
                if PL_AGAIN[0] <= 0: return False
                PL_AGAIN[0] -= 1
        picked.add(rec["id"])
        return True
    return detail_board(src, reuse, "paylocity", items, read, again)


# Pinpoint (https://<company>.pinpointhq.com, sources_pinpoint.json, "token": the subdomain; discover_ats.py finds them in Common
# Crawl's index). /postings.json is the list its careers page reads: every open posting with its whole text (in up to four parts, each
# with its heading), place, kind of workplace (remote, hybrid, onsite), employment type and, where the employer shows it, the pay.
# It gives no date of publishing: the record's date is the day we first read the posting. robots.txt of a board (19 Nov 2026) keeps
# crawlers out of /mydata, /admin and /companies only.
PINPOINT_PARTS = (("description", ""), ("key_responsibilities", "key_responsibilities_header"),
                  ("skills_knowledge_expertise", "skills_knowledge_expertise_header"), ("benefits", "benefits_header"))
PIN_FREQ = {"year": "a year", "annum": "a year", "month": "a month", "week": "a week", "day": "a day", "hour": "an hour"}


def pinpoint_place(loc):
    loc = loc if isinstance(loc, dict) else {}
    parts = [loc.get("city"), loc.get("province")]
    name = str(loc.get("name") or "").strip()
    if not any(parts) and name and not re.fullmatch(r"(?i)remote|hybrid|on-?site|office|anywhere", name): parts = [name]
    return ", ".join(dict.fromkeys(str(x).strip() for x in parts if x and str(x).strip()))


def pinpoint_pay(p):
    if not p.get("compensation_visible"): return ""
    lo, hi, cur = p.get("compensation_minimum"), p.get("compensation_maximum"), str(p.get("compensation_currency") or "").upper()
    if not lo and not hi: return str(p.get("compensation") or "").strip()
    fmt = lambda v: f"{int(float(v)):,}" if float(v) >= 1000 else f"{float(v):g}"
    sign = {"USD": "$", "GBP": "£", "EUR": "€", "CAD": "CA$", "AUD": "A$"}.get(cur, cur + " " if cur else "")
    rng = f"{sign}{fmt(lo)} - {sign}{fmt(hi)}" if lo and hi and float(lo) != float(hi) else f"{sign}{fmt(lo or hi)}"
    freq = str(p.get("compensation_frequency") or "").lower()
    return rng + next((" " + v for k, v in PIN_FREQ.items() if k in freq), "")


def fetch_pinpoint(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("pinpoint")
    d = get_json(f"https://{tok}.pinpointhq.com/postings.json", 60)
    if not isinstance(d, dict) or not isinstance(d.get("data"), list): return name, None
    out, src["not_english"] = [], 0
    for p in d["data"]:
        if not isinstance(p, dict) or not p.get("id") or not str(p.get("title") or "").strip() or not p.get("url"): continue
        jid, kind = str(p["id"]), str(p.get("workplace_type") or "").lower()
        job = p.get("job") if isinstance(p.get("job"), dict) else {}
        dept = str((job.get("department") or {}).get("name") or "") if isinstance(job.get("department"), dict) else ""
        desc = "".join((f"<h3>{html.escape(str(p.get(h) or '').strip())}</h3>" if h and str(p.get(h) or "").strip() else "") + str(p.get(k) or "")
                       for k, h in PINPOINT_PARTS if str(p.get(k) or "").strip())
        raw = {"title": str(p["title"]).strip(), "url": str(p["url"]), "place": pinpoint_place(p.get("location")), "kind": kind,
               "type": str(p.get("employment_type_text") or ""), "dept": dept, "pay": pinpoint_pay(p), "desc": desc}
        full_id = f"pinpoint-{slugify(name)}-{jid}"
        if reuse and (rec := reuse(full_id, fingerprint(raw))) is not None:
            out.append(rec); continue
        text = strip_html(desc)
        if not text or not english(f"{raw['title']}\n{text}"):
            src["not_english"] += 1 if text else 0
            continue
        rec = parse(name, "pinpoint", jid, raw["title"], raw["url"], raw["place"], kind == "remote", dept, "", text, raw["pay"], raw["type"], desc, kind == "hybrid")
        rec["h"], rec["rh"] = fingerprint(raw), raw_hash(raw)
        out.append(rec)
    return name, out


def list_board(src, reuse, ats, items):
    """A board whose list holds every posting's text (Pinpoint, Gem, Trakstar): an unchanged posting keeps its record, the others are
    parsed from what the list says; nothing more is asked. items: [(id, raw, (title, url, place, remote, dept, posted, text, pay, type,
    html text, hybrid[, exact time of publishing]))], norm's arguments after the id."""
    name, out = src["name"], []
    src["not_english"] = 0
    for jid, raw, args in items:
        full_id = f"{ats}-{slugify(name)}-{jid}"
        if reuse and (rec := reuse(full_id, fingerprint(raw))) is not None:
            out.append(rec); continue
        title, text = args[0], args[6]
        if not text: continue
        if not english(f"{title}\n{text}"):
            src["not_english"] += 1; continue
        rec = parse(name, ats, jid, *args[:11], **({"posted_at": args[11]} if len(args) > 11 and args[11] else {}))
        rec["h"], rec["rh"] = fingerprint(raw), raw_hash(raw)
        out.append(rec)
    return name, out


# Gem (https://jobs.gem.com/<board>, sources_gem.json, "token": the board's name in its address). Gem's Job Board API, which it
# documents for building one's own careers page (api.gem.com/job_board/v0/<board>/job_posts/), lists every published posting with its
# text, place, kind of workplace (remote, hybrid, in office), department and the time it was first published. api.gem.com answers
# robots.txt with 403 (20 Nov 2026), which under RFC 9309 leaves nothing out of bounds.
def fetch_gem(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("gem")
    d = get_json(f"https://api.gem.com/job_board/v0/{tok}/job_posts/", 60)
    if not isinstance(d, list): return name, None
    items = []
    for p in d:
        if not isinstance(p, dict) or not p.get("id") or not str(p.get("title") or "").strip() or not p.get("absolute_url"): continue
        kind = str(p.get("location_type") or "").lower()
        place = str((p.get("location") or {}).get("name") or "") if isinstance(p.get("location"), dict) else ""
        dept = ", ".join(str(x.get("name") or "") for x in (p.get("departments") or []) if isinstance(x, dict) and x.get("name"))
        desc = str(p.get("content") or "")
        posted = str(p.get("first_published_at") or p.get("created_at") or "")
        raw = {"title": str(p["title"]).strip(), "url": str(p["absolute_url"]), "place": place, "kind": kind, "dept": dept, "desc": desc,
               "type": str(p.get("employment_type") or ""), "posted": posted}
        items.append((str(p["id"]), raw, (raw["title"], raw["url"], place, kind == "remote", dept, posted[:10], strip_html(desc), "",
                                          raw["type"].replace("_", " "), desc, kind == "hybrid", posted or None)))
    return list_board(src, reuse, "gem", items)


# Trakstar Hire, once Recruiterbox (https://<company>.hire.trakstar.com, sources_trakstar.json, "token": the company's name there).
# Its self-service openings API (jsapi.recruiterbox.com/v1/openings?client_name=<company>), which Trakstar offers for careers pages
# of one's own, gives every published opening with its text, address, whether it allows remote work, the type and the team, 10 a
# request: it breaks off any answer longer than about 350 KB (20 Nov 2026: 50 or 100 openings of 8 KB each broke off, over HTTP/2 and
# HTTP/1.1 alike). A board whose pages do not all answer is left as it was: a posting missing from a read would be closed. No date of
# publishing: a posting's date is the day we first read it. robots.txt of the API (19 Nov 2026) allows all but /prepare.
TRAK_TYPE = {"full_time": "Full-time", "part_time": "Part-time", "contract": "Contract", "internship": "Internship", "temporary": "Temporary"}
TRAK_PAGE = 10


def fetch_trakstar(src, reuse=None):
    name, tok = src["name"], src["token"]
    rows, offset, total = [], 0, None
    while offset < 2000 and (total is None or offset < total):
        polite("trakstar")
        d = get_json(f"https://jsapi.recruiterbox.com/v1/openings?client_name={tok}&limit={TRAK_PAGE}&offset={offset}", 60)
        if not isinstance(d, dict) or not isinstance(d.get("objects"), list): return name, None
        rows += d["objects"]
        total = int((d.get("meta") or {}).get("total") or 0)
        offset += TRAK_PAGE
        if not d["objects"]: break
    items = []
    for p in rows:
        if not isinstance(p, dict) or not p.get("id") or not str(p.get("title") or "").strip() or not p.get("hosted_url"): continue
        loc = p.get("location") if isinstance(p.get("location"), dict) else {}
        place = ", ".join(dict.fromkeys(str(x).strip() for x in (loc.get("city"), loc.get("state"), loc.get("country")) if x and str(x).strip()))
        desc = str(p.get("description") or "")
        kind = str(p.get("position_type") or "")
        raw = {"title": str(p["title"]).strip(), "url": str(p["hosted_url"]), "place": place, "remote": bool(p.get("allows_remote")),
               "dept": str(p.get("team") or ""), "type": kind, "desc": desc}
        items.append((str(p["id"]), raw, (raw["title"], raw["url"], place, raw["remote"], raw["dept"], "", strip_html(desc), "",
                                          TRAK_TYPE.get(kind, kind.replace("_", " ")), desc, False)))
    return list_board(src, reuse, "trakstar", items)


# Rippling (https://ats.rippling.com/<board>/jobs, sources_rippling.json, "token": the board's name). The JSON its careers pages read
# (api.rippling.com/platform/api/ats/v1/board/<board>/jobs) lists every open job once for each of its places; the job's own entry
# (.../jobs/<id>) holds the text (the role, then the company), the company's name, the day it was created, the employment type, every
# place and the pay range where one is given. A job its employer keeps out of search (unlistedFromSearch) is left out.
# api.rippling.com has no robots.txt (404, 19 Nov 2026) and ats.rippling.com keeps crawlers out of /internal/ only.
RIPPLING = "https://api.rippling.com/platform/api/ats/v1/board/"
RIP_TYPE = {"SALARIED_FT": "Full-time", "HOURLY_FT": "Full-time", "SALARIED_PT": "Part-time", "HOURLY_PT": "Part-time",
            "CONTRACTOR": "Contract", "CONTRACT": "Contract", "INTERN": "Internship", "TEMP": "Temporary", "SEASONAL": "Temporary"}
RIP_FREQ = {"YEAR": "a year", "MONTH": "a month", "WEEK": "a week", "DAY": "a day", "HOUR": "an hour"}
# a place given as a US state's two letters alone ("CT"): Rippling's boards are American, so the state
US_STATE_NAME = dict(zip("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA "
                         "WA WV WI WY DC".split(),
                         ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "Florida", "Georgia", "Hawaii", "Idaho",
                          "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
                          "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina",
                          "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas",
                          "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming", "District of Columbia"]))


def rippling_pay(rows):
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict) or not (r.get("rangeStart") or r.get("rangeEnd")): continue
        lo, hi, cur = r.get("rangeStart") or r.get("rangeEnd"), r.get("rangeEnd") or r.get("rangeStart"), str(r.get("currency") or "").upper()
        sign = {"USD": "$", "GBP": "£", "EUR": "€", "CAD": "CA$", "AUD": "A$"}.get(cur, cur + " " if cur else "")
        fmt = lambda v: f"{int(float(v)):,}" if float(v) >= 1000 else f"{float(v):g}"
        rng = f"{sign}{fmt(lo)} - {sign}{fmt(hi)}" if float(lo) != float(hi) else f"{sign}{fmt(lo)}"
        return rng + (" " + RIP_FREQ[str(r.get("frequency") or "").upper()] if str(r.get("frequency") or "").upper() in RIP_FREQ else "")
    return ""


def fetch_rippling(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("rippling")
    d = get_json(f"{RIPPLING}{tok}/jobs", 60)
    if not isinstance(d, list): return name, None
    jobs = {}
    for p in d:
        if not isinstance(p, dict) or not p.get("uuid") or not str(p.get("name") or "").strip(): continue
        wl = p.get("workLocation") if isinstance(p.get("workLocation"), dict) else {}
        dp = p.get("department") if isinstance(p.get("department"), dict) else {}
        j = jobs.setdefault(str(p["uuid"]), {"title": str(p["name"]).strip(), "url": str(p.get("url") or f"https://ats.rippling.com/{tok}/jobs/{p['uuid']}"),
                                              "places": [], "dept": str(dp.get("label") or "")})
        if wl.get("label") and str(wl["label"]) not in j["places"]: j["places"].append(str(wl["label"]))
    place_of = lambda ls: "; ".join((f"{US_STATE_NAME[x]}, United States" if x in US_STATE_NAME else x) for x in ls[:6])

    def read(jid, raw):
        x = get_json(f"{RIPPLING}{tok}/jobs/{jid}", 40)
        if not isinstance(x, dict) or not isinstance(x.get("description"), dict): return None
        if x.get("unlistedFromSearch"):
            _jazz_skip.add(f"rippling-{slugify(name)}-{jid}"); return None          # kept out of search by its employer
        parts = x["description"]
        desc = str(parts.get("role") or "") + (f"<h3>About {html.escape(str(x.get('companyName') or name))}</h3>" + str(parts["company"]) if parts.get("company") else "")
        text = strip_html(desc)
        if not text: return None
        if not english(f"{raw['title']}\n{text}"): return "not english"
        places = [str(l) for l in (x.get("workLocations") or []) if isinstance(l, str) and l.strip()] or raw["places"]
        et = x.get("employmentType") if isinstance(x.get("employmentType"), dict) else {}
        made = str(x.get("createdOn") or "")
        return parse(name, "rippling", jid, raw["title"], raw["url"], place_of(places), False, raw["dept"], made[:10], text,
                     rippling_pay(x.get("payRangeDetails")), RIP_TYPE.get(str(et.get("label") or ""), ""), desc, False, posted_at=made or None)
    return detail_board(src, reuse, "rippling", list(jobs.items()), read)


# iCIMS (https://<site>.icims.com, sources_icims.json, "token": the site's subdomain, such as careers-usu). Each careers site
# publishes a sitemap of its open postings (/sitemap.xml, named in its robots.txt), every one with the time it last changed; a
# posting's page, in the form the careers site frames (?in_iframe=1), carries its JobPosting data for search engines: the whole
# text, the date, the type and the full address. robots.txt (19 and 20 Nov 2026) keeps crawlers out of referral, login, candidate
# and "connect" pages only. A posting's text is one request, so iCIMS is read with the slow systems.
ICIMS_JOB = re.compile(r"<loc>(https://[a-z0-9-]+\.icims\.com/jobs/(\d+)/[^<]*?/job)</loc>\s*(?:<lastmod>([^<]*)</lastmod>)?", re.I)
ICIMS_TYPE = {"FULL_TIME": "Full-time", "PART_TIME": "Part-time", "CONTRACTOR": "Contract", "TEMPORARY": "Temporary", "INTERN": "Internship"}


def icims_place(d):
    locs = d.get("jobLocation") if isinstance(d.get("jobLocation"), list) else [d.get("jobLocation")]
    out = []
    for l in locs[:4]:
        a = (l or {}).get("address") if isinstance(l, dict) else None
        if not isinstance(a, dict): continue
        cc = a.get("addressCountry")
        cc = cc.get("name") if isinstance(cc, dict) else cc
        out.append(", ".join(dict.fromkeys(str(x).strip() for x in (a.get("addressLocality"), a.get("addressRegion"), cc) if x and str(x).strip())))
    return "; ".join(dict.fromkeys(x for x in out if x))


# Some iCIMS sites write "UNAVAILABLE" for a field they leave out of the data they publish for search engines. On 2 Dec 2026, 11,810 open
# jobs named it as their place (CommonSpirit Health 5,199, MCI 855, Devereux 348) and 284 as their title (University of Utah Health 266),
# in the page's title, in its JobPosting data and in the search. The posting's page often still says both, in its header: "AR-LITTLE ROCK",
# "US-OK-Oklahoma City", "Hanover, MD", or City, State/Province and Country in fields of their own (icims_header). Where the page names
# no more than a state or a country, nor do we: the word goes (known_place, which build.py asks too, for records read before).
NO_DATA = "UNAVAILABLE"
ICIMS_HEAD = re.compile(r'field-label">([^<]{1,60})</span>\s*<span[^>]*>([^<]{1,300})</span>')
ICIMS_FIELD = re.compile(r'<dt class="iCIMS_JobHeaderField">(.{1,400}?)</dt>\s*<dd class="iCIMS_JobHeaderData">(.{1,600}?)</dd>', re.S)
ICIMS_H1 = re.compile(r'<h1 class="iCIMS_Header">([^<]{1,300})</h1>')
# The first three digits of a ZIP code name its state (US Postal Service). A two-letter code in a header is read as a state only when the
# posting's ZIP code agrees: AR, CA, CO, DE, IN and others are countries too.
ZIP3 = [(st, int(a), int(b or a)) for st, a, b in re.findall(r"([A-Z]{2})(\d{3})(?:-(\d{3}))?", (
    "AL350-369 AK995-999 AZ850-865 AR716-729 CA900-961 CO800-816 CT060-069 DE197-199 DC200 DC202-205 FL320-339 FL341-349 GA300-319 "
    "GA398-399 HI967-968 ID832-838 IL600-629 IN460-479 IA500-528 KS660-679 KY400-427 LA700-714 ME039-049 MD206-219 MA010-027 MI480-499 "
    "MN550-567 MS386-397 MO630-658 MT590-599 NE680-693 NV889-898 NH030-038 NJ070-089 NM870-884 NY100-149 NC270-289 ND580-588 OH430-459 "
    "OK730-732 OK734-749 OR970-979 PA150-196 RI028-029 SC290-299 SD570-577 TN370-385 TX733 TX750-799 TX885 UT840-847 VT050-059 VA201 "
    "VA220-246 WA980-994 WV247-268 WI530-549 WY820-831"))]
US_STATE_NAMES = dict(re.findall(r"([A-Z]{2}) ([^;]+)", (
    "AL Alabama;AK Alaska;AZ Arizona;AR Arkansas;CA California;CO Colorado;CT Connecticut;DE Delaware;DC Washington, DC;FL Florida;GA Georgia;"
    "HI Hawaii;ID Idaho;IL Illinois;IN Indiana;IA Iowa;KS Kansas;KY Kentucky;LA Louisiana;ME Maine;MD Maryland;MA Massachusetts;MI Michigan;"
    "MN Minnesota;MS Mississippi;MO Missouri;MT Montana;NE Nebraska;NV Nevada;NH New Hampshire;NJ New Jersey;NM New Mexico;NY New York State;"
    "NC North Carolina;ND North Dakota;OH Ohio;OK Oklahoma;OR Oregon;PA Pennsylvania;RI Rhode Island;SC South Carolina;SD South Dakota;"
    "TN Tennessee;TX Texas;UT Utah;VT Vermont;VA Virginia;WA Washington State;WV West Virginia;WI Wisconsin;WY Wyoming")))
CA_PROVINCE_NAMES = {"ON": "Ontario", "BC": "British Columbia", "QC": "Quebec", "AB": "Alberta", "MB": "Manitoba", "SK": "Saskatchewan",
                     "NS": "Nova Scotia", "NB": "New Brunswick", "NL": "Newfoundland and Labrador", "PE": "Prince Edward Island"}
COUNTRY_CODES = {"US": "United States", "CA": "Canada", "UK": "United Kingdom", "GB": "United Kingdom", "IE": "Ireland", "DE": "Germany",
                 "FR": "France", "ES": "Spain", "IT": "Italy", "NL": "Netherlands", "BE": "Belgium", "CH": "Switzerland", "AT": "Austria",
                 "PL": "Poland", "PT": "Portugal", "SE": "Sweden", "NO": "Norway", "DK": "Denmark", "FI": "Finland", "CZ": "Czechia",
                 "RO": "Romania", "HU": "Hungary", "GR": "Greece", "TR": "Turkey", "IL": "Israel", "AE": "United Arab Emirates",
                 "SA": "Saudi Arabia", "QA": "Qatar", "EG": "Egypt", "ZA": "South Africa", "NG": "Nigeria", "KE": "Kenya", "NE": "Niger",
                 "MA": "Morocco", "IN": "India", "CN": "China", "HK": "Hong Kong", "TW": "Taiwan", "JP": "Japan", "KR": "South Korea",
                 "SG": "Singapore", "MY": "Malaysia", "TH": "Thailand", "VN": "Vietnam", "PH": "Philippines", "ID": "Indonesia",
                 "AU": "Australia", "NZ": "New Zealand", "MX": "Mexico", "BR": "Brazil", "AR": "Argentina", "CL": "Chile", "CO": "Colombia",
                 "PE": "Peru", "CR": "Costa Rica", "PA": "Panama", "PR": "Puerto Rico", "MD": "Moldova", "UA": "Ukraine", "REM": "Remote"}


# Workday often names a hospital, a store or a town and nothing else ("Strong Memorial Hospital", "Charlotte", "117358 Alum Rock"). On
# 2 Dec 2026, 830 of 9,000 open jobs taken at random had a place that is on no place page, most of them Workday's: no flag, no country
# in their JobPosting data, left out of every search by place. The answer that brings a posting's text also names its country
# (jobRequisitionLocation.country, else country: all six employers checked), so a place that does not say its country takes it from there.
# Records made before are read again, LANDS_AGAIN of them per board and read, after the new and the changed postings, and once each:
# one that still names no country is marked ("land").
# 0 since 22 Dec 2026: "once each" held only for the pages Workday gave; a refused one left the record without its mark, so the same 40
# pages a board were asked for again on every read (up to 40 of a board's 120 posting pages, one request each, on top of its list), and
# since 21 Dec the build writes the country of such a place from our own jobs (whereis.py) without asking Workday at all.
LANDS_AGAIN = 0
LAND_NAME = {"United States of America": "United States", "Korea, Republic of": "South Korea", "Czech Republic": "Czechia", "Türkiye": "Turkey",
             "Russian Federation": "Russia", "Viet Nam": "Vietnam", "Taiwan, Province of China": "Taiwan", "United Kingdom of Great Britain and Northern Ireland": "United Kingdom"}
ST_CODES = "|".join(US_STATE_NAMES)
IN_US = re.compile(rf"\bU\.?S\.?A?\b|\bUnited States\b|(?:, ?|\()(?:{ST_CODES})\b|^(?:{ST_CODES})-[A-Z][a-z]|[a-z)] (?:{ST_CODES})$|"
                   + r"\b(?:" + "|".join(n for n in US_STATE_NAMES.values() if n != "Georgia").replace(" State", "") + r")\b")
IN_LAND = {"United States": IN_US, "Canada": re.compile(r"\bCanada\b|, ?(?:" + "|".join(CA_PROVINCE_NAMES) + r")\b|\b(?:" + "|".join(CA_PROVINCE_NAMES.values()) + r")\b"),
           "United Kingdom": re.compile(r"\bUK\b|\bUnited Kingdom\b|\bEngland\b|\bScotland\b|\bWales\b|\bNorthern Ireland\b")}


def workday_place(loc, info):
    """A Workday posting's place, with its country when the first place named does not say it: "Strong Memorial Hospital, United States"."""
    req = info.get("jobRequisitionLocation") if isinstance(info.get("jobRequisitionLocation"), dict) else {}
    land = next((c["descriptor"] for c in (req.get("country"), info.get("country")) if isinstance(c, dict) and isinstance(c.get("descriptor"), str) and c["descriptor"]), "")
    land = LAND_NAME.get(land, land)
    first, *rest = loc.split("; ")
    if not land or not first.strip() or re.match(r"\d+ Locations?\b", first): return loc
    if land.lower() in first.lower() or (land in IN_LAND and IN_LAND[land].search(first)): return loc
    return "; ".join([f"{first.strip()}, {land}"] + rest)


def landless(rec):
    """True for a Workday record made before its country was read (no "land"), whose place may not say it: no comma, no country or state."""
    loc = str((rec or {}).get("location") or "").split("; ")[0]
    return bool(loc) and not rec.get("land") and "," not in loc and not any(rx.search(loc) for rx in IN_LAND.values())


# Workday's lists that it does not give whole in one go (22 Dec 2026). NVIDIA had 2,675 open jobs on its careers site: its list said
# "total": 2,000 and its posting number 2,001 was its first again, so the reading stopped at 2,000 and closed the older jobs it had
# found earlier, still open there. Northrop Grumman's 3,489 went past LIST_MAX, with the same result. Asked with one value of a facet
# ("Engineering", "Sales"...), the same list comes in parts that Workday gives whole: Sales alone, "total": 292.
WD_CAP = 2000          # the most jobs Workday gives in one list on some boards
OVERFLOW = set()       # boards whose list the last reading could not cover whole: main closes none of their jobs (live.py: as a partial read)


def wd_whole(total):
    """True when Workday will not give a list of this total in one go: stopped at WD_CAP, or longer than LIST_MAX."""
    return total == WD_CAP or total > LIST_MAX


def wd_facets(facets):
    """Workday's facets as [(parameter, [(value id, count), ...])], the places taken out of their group ("locationMainGroup"). A facet
    whose values are not a list, or one of whose counts is not a number ("1,338"), is left out: it says nothing sure (review, 22 Dec 2026)."""
    out = []
    for f in facets if isinstance(facets, list) else ():
        if not isinstance(f, dict) or not isinstance(f.get("values"), list): continue
        vals = [v for v in f["values"] if isinstance(v, dict)]
        if vals and all(v.get("facetParameter") for v in vals):
            out += wd_facets(vals); continue
        try: pairs = [(str(v["id"]), int(v.get("count") or 0)) for v in vals if v.get("id")]
        except (TypeError, ValueError): continue
        if f.get("facetParameter") and pairs: out.append((str(f["facetParameter"]), pairs))
    return out


def wd_tol(size):
    """How many jobs a reading in parts may miss and still count as whole: 1% (at least 5), for jobs that close while it runs."""
    return max(5, size // 100)


def wd_size(total, facets, applied=(), expect=None):
    """How many jobs a Workday list holds: its total, unless that is WD_CAP, where Workday stops counting. Then the count that two facets
    giving each job one value agree on (within wd_tol), never a place (a job in three places is counted three times) and never a facet
    the list is already filtered by (its counts may be the whole board's). None when no two agree: one facet alone misses the jobs with
    no value of it, and those would be closed (review, 22 Dec 2026: 26 jobs with no job family). The list is then read as far as Workday
    gives it, and none of its jobs is closed. A part (expect) holds the jobs its value counted in the list above it: that count, exactly."""
    if total != WD_CAP: return total
    if expect: return max(expect, total)
    sums = sorted((sum(c for _, c in vals) for p, vals in wd_facets(facets) if "location" not in p.lower() and p not in applied), reverse=True)
    for a, b in zip(sums, sums[1:]):
        if a - b <= wd_tol(a): return max(a, total)
    return None


def wd_cost(vals, most):
    """Requests to read a list by these facet values: one per 20 jobs of each, and about 20 more for a value of most jobs or more (split again)."""
    return sum(max(1, -(-c // 20)) + (20 if c >= most else 0) for _, c in vals if c > 0)


def wd_split(facets, size, applied, most):
    """The facet to read a list by, one value at a time: its values cover every job (their counts add up to the list's size at least),
    and it asks the fewest requests (wd_cost). None if there is no such facet, or if the best would ask more than twice a plain reading
    of the list and 60 more (a chain of a thousand stores, "locations" its only facet): the list is then read as far as Workday gives it,
    and none of its jobs is closed."""
    best = None
    for p, vals in wd_facets(facets):
        if p in applied or len(vals) < 2 or sum(c for _, c in vals) < size: continue
        cost = wd_cost(vals, most)
        if best is None or cost < best[0]: best = (cost, p, vals)
    return (best[1], best[2]) if best and best[0] <= 2 * -(-size // 20) + 60 else None


def wd_age(posted):
    """Days since "Posted Today", "Posted Yesterday", "Posted 3 Days Ago", "Posted 30+ Days Ago": a list read in parts is put newest first."""
    s = str(posted or "").lower()
    return 0 if "today" in s else 1 if "yesterday" in s else int(m.group(1)) if (m := re.search(r"(\d+)", s)) else 99


def wd_list(base, host, applied, first=None, depth=0, budget=None, expect=None):
    """One Workday list, with the facet values in applied, read to its end: in parts, one value of a facet each, when Workday would not
    give it whole (wd_whole, wd_size). Returns (its postings, each once, newest first; whether they are the whole list), or None if a
    request failed: a list cut short would close the jobs on its later pages. first: its first page, already asked for.
    Checks (review, 22 Dec 2026): a posting on the list's own first page that no part has is a job with no value of the facet, so the
    reading is not whole; all the parts together ask at most twice a plain reading and 60 more (budget, shared by the parts: a Workday that
    ignored the filter made it ask 3,616 requests); and the hourly run reads in parts only what it can finish before its Workday minutes end
    (net.WORKDAY.deadline), else as before, closing nothing. expect: for a part, the count its value had in the list above it (wd_size)."""
    posts, total = [], None
    while len(posts) < LIST_MAX:
        if first is not None: d, first = first, None
        else:
            if budget is not None:
                if budget[0] <= 0: return posts, False
                budget[0] -= 1
            polite(f"workday:{host}")
            d = post_json(base + "/jobs", {"appliedFacets": applied, "limit": 20, "offset": len(posts), "searchText": ""}, 40)
            if not isinstance(d, dict) or not isinstance(d.get("jobPostings"), list): return None
        if total is None:
            total = int(d.get("total") or 0)
            size = wd_size(total, d.get("facets"), applied, expect)
            need = total > LIST_MAX or total == WD_CAP and (size is None or size > WD_CAP)        # the list as Workday gives it falls short
            most = WD_CAP if total == WD_CAP else LIST_MAX
            split = wd_split(d.get("facets"), size, applied, most) if need and size and depth < 3 else None
            if budget is None: budget = [2 * -(-(size or total) // 20) + 60]
            pace = _net.WORKDAY.of(host.rsplit(".", 1)[-1].lower())          # its data centre's pace, and its clock
            if split and _net.WORKDAY.deadline is not None and pace.clock() + wd_cost(split[1], most) * pace.gap > _net.WORKDAY.deadline:
                split = None
            if split:
                p, vals = split
                out, have, whole = [], set(), True
                for vid, n in vals:
                    if n <= 0: continue
                    got = wd_list(base, host, dict(applied, **{p: [vid]}), depth=depth + 1, budget=budget, expect=n)
                    if got is None: return None
                    whole = whole and got[1]
                    for x in got[0]:
                        k = x.get("externalPath")
                        if k and k not in have: have.add(k); out.append(x)
                for x in d["jobPostings"]:                                       # the newest jobs, as the list itself gives them
                    k = x.get("externalPath")
                    if k and k not in have: have.add(k); out.append(x); whole = False
                if len(out) < size - wd_tol(size): whole = False                 # fewer than the list holds: jobs with no value of the facet
                out.sort(key=lambda x: wd_age(x.get("postedOn")))                # newest first, as Workday lists them (a stable sort)
                return out, whole
        posts += d["jobPostings"]
        if not d["jobPostings"] or len(posts) >= total: break
    return posts, not need


_us = {"jobRequisitionLocation": {"descriptor": "x", "country": {"descriptor": "United States of America", "alpha2Code": "US"}}}
for _l, _w in (("Strong Memorial Hospital", "Strong Memorial Hospital, United States"), ("Charlotte; Naples", "Charlotte, United States; Naples"),
               ("AZ - Tucson", "AZ - Tucson, United States"), ("Dallas, TX", "Dallas, TX"), ("Norfolk VA", "Norfolk VA"), ("OH-Dublin", "OH-Dublin"),
               ("USA - Remote", "USA - Remote"), ("Remote", "Remote, United States"), ("2 Locations", "2 Locations"), ("", ""), ("Austin, Texas", "Austin, Texas")):
    assert workday_place(_l, _us) == _w, (_l, workday_place(_l, _us))
assert workday_place("Tiszaujvaros", {"country": {"descriptor": "Hungary"}}) == "Tiszaujvaros, Hungary" and workday_place("Toronto, ON", {"country": {"descriptor": "Canada"}}) == "Toronto, ON"
assert workday_place("Tbilisi, Georgia", {"country": {"descriptor": "Georgia"}}) == "Tbilisi, Georgia" and workday_place("Evendale", {}) == workday_place("Evendale", {"country": None}) == "Evendale"
assert landless({"location": "Evendale"}) and landless({"location": "IL - Schaumburg (60194); Remote"}) and not landless({"location": "Evendale", "land": 1})
assert not any(landless(r) for r in ({"location": "Dallas, TX"}, {"location": "Norfolk VA"}, {"location": ""}, {"id": "x", "title": "-"}, None))


# whose dollar a pay is in (dollar_said, said_pay): the words of real postings, read on their boards on 21 Dec 2026
for _t, _w in (("MX$600K - MX$815K", "MXN 600K - MXN 815K"), ("MX$525K – MX$640K • Offers Equity", "MXN 525K - MXN 640K"), ("R$393.8K - R$574.3K", "BRL 394K - BRL 574K"),
               ("R$110,000 – R$120,000 / year", "BRL 110K - BRL 120K"), ("R$95,000 / year", "BRL 95K"), ("NZ$150K - NZ$180K", "NZD 150K - NZD 180K"), ("HK$600K - HK$840K", "HKD 600K - HKD 840K"),
               ("NT$602,000 - NT$840,000", "TWD 602K - TWD 840K"), ("AU$100,000 - AU$130,000", "A$100K - A$130K"), ("S$90,000 - S$110,000", "SGD 90K - SGD 110K"),
               ("$60,000 CAD", "CA$60K"), ("$60K - $80K AUD", "A$60K - A$80K"), ("$25 - $32 CAD per hour", "CA$25 - CA$32 an hour"), ("RD$45,000 per month", "DOP 45,000 a month"),
               ("EC$5,000 per month", "XCD 5,000 a month"), ("C$90,000", "CA$90K"), ("$60,000 - $80,000 (CAD)", "CA$60K - CA$80K"), ("$25 - $30/hour (AUD)", "A$25 - A$30 an hour"), ("$152,000 - $239,000 (USD)", "$152K - $239K"),
               # these stay as they were
               ("$95K - $105K", "$95K - $105K"), ("US$ 60,000", "$60K"), ("$152,000 - $239,000 USD", "$152K - $239K"), ("100000 - 120000 USD", "$100K - $120K"), ("CA$131K - CA$181K", "CA$131K - CA$181K"),
               ("A$124K - A$180K", "A$124K - A$180K"), ("SGD 100K - SGD 120K", "SGD 100K - SGD 120K"), ("$50,000 COL adjustment", "$50K"), ("MAX $80,000", "$80K"), ("$38 - $55 an hour", "$38 - $55 an hour"),
               ("£45,000 - £55,000", "£45K - £55K")):
    assert tidy_pay(_t) == _w, (_t, tidy_pay(_t), _w)
for _a, _w in ((("$95K - $105K", "ashby", "$95K - $105K", "", "Mexico City"), "US$95K - US$105K"), (("$560K - $675K", "ashby", "$560K - $675K", "", "Toronto"), "US$560K - US$675K"),
               (("$123K - $197K", "greenhouse", "123000 - 197000 USD", "", "Remote - Canada"), "US$123K - US$197K"),
               (("$602K - $840K", "breezy", "", "We pay NT$ 602,000 - 840,000 a year", "New Taipei City, Taiwan"), "TWD 602K - TWD 840K"),
               (("$100K - $130K", "breezy", "$100,000 - $130,000", "Salary: AUD $100,000 - $130,000 plus super", "Melbourne, Australia"), "A$100K - A$130K"),
               (("CA$131K - CA$181K", "ashby", "", "is between $131,000 USD and $181,000 USD.. This role", "Toronto, ON"), "US$131K - US$181K"),
               (("CA$110K - CA$125K", "workday", "", "The range is $109,600 to $125,000 for a $90,000 role", "Toronto, ON"), "CA$110K - CA$125K"),
               # nothing says whose dollar it is: the build decides (own_dollars)
               (("$25 - $30 an hour", "bamboohr", "$25 - $30 an hour", "a $25 an hour job", "Langley, BC, Canada"), "$25 - $30 an hour"),
               (("$200 an hour", "jazzhr", "200 USD per hour", "", "Taipei, Taiwan"), "$200 an hour"),
               # what a company raised or sells is not the pay, even when the figure is the same
               (("$25 - $30 an hour", "bamboohr", "$25 - $30 an hour", "We raised US$25 million, US$25M in all, in a US$25.5bn market. Pay: $25 - $30 an hour.", "Toronto, ON"), "$25 - $30 an hour"),
               (("$25 - $30 an hour", "bamboohr", "$25 - $30 an hour", "We raised US$25 million. Pay: CAD $25 - $30 an hour.", "Toronto, ON"), "CA$25 - CA$30 an hour"),
               # not a land with its own dollar, or a US place that shares its name
               (("$95K - $105K", "ashby", "$95K - $105K", "", "Austin, TX"), "$95K - $105K"), (("$30 an hour", "ashby", "$30 an hour", "", "Jamaica, NY"), "$30 an hour"),
               (("$80K", "ashby", "$80K", "", "Santa Fe, New Mexico"), "$80K"), (("$80K", "lever", "80000 - 80000 USD", "", "Vancouver, WA"), "$80K"), (("$90K", "ashby", "$90K", "", "Remote"), "$90K")):
    assert said_pay(*_a) == _w, (_a, said_pay(*_a), _w)
assert mend_pay({"salary": "$600K - $815K", "location": "Mexico"}, "ashby", "MX$600K - MX$815K") == {"salary": "MXN 600K - MXN 815K", "location": "Mexico"}
assert mend_pay({"salary": "$110K - $120K", "location": "São Paulo, Brazil"}, "breezy", "R$110,000 – R$120,000 / year")["salary"] == "BRL 110K - BRL 120K"
assert mend_pay({"id": "x", "title": "-", "url": "-"}, "ashby", "MX$600K") == {"id": "x", "title": "-", "url": "-"} and mend_pay({"salary": "$90K", "location": "Austin, TX"}, "ashby", "")["salary"] == "$90K"


def zip_state(z):
    """The US state (or DC) of a ZIP code ("72205", "68124-2307"), else ""."""
    m = re.fullmatch(r"(\d{3})\d\d(?:-?\d{4})?", str(z or "").strip())
    return next((st for st, lo, hi in ZIP3 if lo <= int(m.group(1)) <= hi), "") if m else ""


def icims_city(c):
    """A city as a reader writes it: "LITTLE ROCK" is Little Rock, "MCALLEN" McAllen; a name not all in capitals stays as it is."""
    c = re.sub(r"\s+", " ", c).strip(" -,")
    if len(c) < 4 or not c.isupper(): return c
    return re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), re.sub(r"'S\b", "'s", c.title()))


def icims_header(page, d):
    """The places the header of an iCIMS page names, as icims_place() writes them ("Little Rock, AR, US"), or "" when it names no city."""
    locs = d.get("jobLocation") if isinstance(d.get("jobLocation"), list) else [d.get("jobLocation")]
    addr = [l["address"] for l in locs if isinstance(l, dict) and isinstance(l.get("address"), dict)]
    states = {zip_state(a.get("postalCode")) for a in addr} - {""}
    ccs = {str(a.get("addressCountry") or "").strip().upper() for a in addr} - {"", NO_DATA}
    in_us, abroad = bool(ccs & {"US", "USA", "UNITED STATES"}), ccs - {"US", "USA", "UNITED STATES"}
    clean = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", t))).strip()
    fields = {clean(k).lower(): clean(v) for k, v in ICIMS_FIELD.findall(page or "")}
    part = lambda rx: next((v for k, v in fields.items() if re.fullmatch(r"(?:job )?locations? ?: ?" + rx, k) and v.upper() != NO_DATA), "")
    city, region, cc = part("city"), part(r"state(?:/province)?"), part("country")
    if city and (region or cc): return ", ".join(dict.fromkeys(x for x in (icims_city(city), region, cc) if x))
    lines = [clean(v) for k, v in ICIMS_HEAD.findall(page or "") if re.fullmatch(r"(?i)(?:job |work )?locations?(?:\(s\))?", clean(k))]
    lines += [v for k, v in fields.items() if re.fullmatch(r"(?:job |work |job advertisement )?locations?(?: ?: ?locations?)?", k)]
    for line in lines[:3]:
        out = []
        for x in re.split(r"\s*[|;]\s*", line)[:4]:
            if (m := re.fullmatch(r"([A-Z]{2})-([A-Za-z]{2,12})-(\S.*)", x)) and (m[1] == "US" and m[2] in US_STATE_NAMES or m[1] in abroad):
                out.append(", ".join(dict.fromkeys((icims_city(m[3]), m[2], m[1]))))                   # "US-OK-Oklahoma City", "UK-England-London"
            elif not abroad and (m := re.fullmatch(r"([A-Z]{2})-([^\W\d_].*)", x)) and m[1] in states:
                out.append(f"{icims_city(m[2])}, {m[1]}, US")                                          # "AR-LITTLE ROCK", and its ZIP code is in Arkansas
            elif not abroad and (m := re.fullmatch(r"([^\W\d_][^,\d]{2,40}), ([A-Z]{2})", x)) and (m[2] in states or in_us and m[2] in US_STATE_NAMES):
                out.append(f"{icims_city(m[1])}, {m[2]}, US")                                          # "Hanover, MD"
        if out: return "; ".join(dict.fromkeys(out))
    return ""


def known_place(loc):
    """A place from icims_place() without the fields it does not name: "Dublin-Dublin, UNAVAILABLE, IE" is "Dublin-Dublin, IE". Its parts
    are a city, a region and a country. With no city, a region of the United States or Canada is written out ("UNAVAILABLE, CA, US" is
    California, not Canada), and a code alone is the country: "UNAVAILABLE, IN" (SYSTRA, Mumbai) was on the Indiana page. A country alone
    is left out beside a place in it. "" when nothing is named."""
    if NO_DATA not in (loc or "").upper(): return loc
    out, bare = [], []                                        # out: (place, its country)
    for piece in loc.split(";"):
        parts = [x.strip() for x in piece.split(",") if x.strip()]
        rest = [x for x in parts if x.upper() != NO_DATA]
        if not rest: continue
        land = COUNTRY_CODES.get(rest[-1], rest[-1])
        names = {"US": US_STATE_NAMES, "CA": CA_PROVINCE_NAMES}.get(rest[-1], {}) if len(rest) == 2 else {}
        if rest[0] in names: out.append((f"{names[rest[0]]}, {land}", land))
        elif len(rest) == len(parts) or parts[0].upper() != NO_DATA: out.append((", ".join(rest), land))                  # its city is named
        elif len(rest) == 2 and not re.fullmatch(r"[A-Z0-9]{1,4}", rest[0]): out.append((", ".join(rest), land))
        else: bare.append(land)                               # "RIZ, PH": a region's code says little to a reader, its country does
    return "; ".join(dict.fromkeys([x for x, _ in out] + [c for c in bare if c not in {land for _, land in out}]))


for _l, _w in (("Dublin-Dublin, UNAVAILABLE, IE", "Dublin-Dublin, IE"), ("UNAVAILABLE, CA, US", "California, United States"), ("UNAVAILABLE", ""),
               ("UNAVAILABLE, IN", "India"), ("UNAVAILABLE, AB, CA", "Alberta, Canada"), ("UNAVAILABLE, RIZ, PH", "Philippines"),
               ("Radford, VA, US; UNAVAILABLE, US", "Radford, VA, US"), ("UNAVAILABLE; Sedona, AZ, US", "Sedona, AZ, US"),
               ("UNAVAILABLE, IN, US; OH, US", "Indiana, United States; Ohio, United States"), ("UNAVAILABLE, DC, US", "Washington, DC, United States"),
               ("UNAVAILABLE, UK; Dublin, IE", "Dublin, IE; United Kingdom"), ("UNAVAILABLE, US; UNAVAILABLE, CA", "United States; Canada"),
               ("Austin, TX, US", "Austin, TX, US"), ("", "")):
    assert known_place(_l) == _w, (_l, known_place(_l))
_head = lambda text, z="UNAVAILABLE", cc="UNAVAILABLE", tag='<dt class="iCIMS_JobHeaderField">Location</dt>\n<dd class="iCIMS_JobHeaderData"><span >': \
    icims_header(f"{tag}\n{text}</span></dd>", {"jobLocation": [{"address": {"postalCode": z, "addressCountry": cc}}]})
assert _head("AR-LITTLE ROCK", "72205") == "Little Rock, AR, US" and _head("KY-LEXINGTON", "40504-1234") == "Lexington, KY, US"
assert _head("AR-LITTLE ROCK") == _head("AR-BUENOS AIRES", "1425", "AR") == _head("US-MA", "02139", "US") == _head("MX-SON-", cc="MX") == _head("Remote") == ""
assert _head("US-OK-Oklahoma City", "73142", tag='<span class="sr-only field-label">Job Locations</span>\n<span >') == "Oklahoma City, OK, US"
assert _head("US-NC-Winston-Salem | US-TX-MCALLEN") == "Winston-Salem, NC, US; McAllen, TX, US" and _head("Hanover, MD", "21076") == "Hanover, MD, US"
_dt = '<dt class="iCIMS_JobHeaderField"><span class="glyphicons" aria-hidden="true"></span>\n<span class="sr-only field-label">Location : %s</span>\n</dt>\n<dd class="iCIMS_JobHeaderData"><span >\n%s</span>\n</dd>\n'
assert icims_header(_dt % ("City", "Mount Kisco") + _dt % ("State/Province", "NY") + _dt % ("Country", "US"), {}) == "Mount Kisco, NY, US"
assert zip_state("10549") == "NY" and zip_state("80112-3401") == "CO" and zip_state("1425") == zip_state("UNAVAILABLE") == ""


def fetch_icims(src, reuse=None):
    name, tok = src["name"], src["token"]
    polite("icims")
    xml = get_text(f"https://{tok}.icims.com/sitemap.xml", 60, accept="application/xml")
    if not xml or "<urlset" not in xml: return name, None
    items = [(jid, {"url": url, "mod": mod or ""}) for url, jid, mod in ICIMS_JOB.findall(xml)]

    def read(jid, raw):
        page = _net.get_text(raw["url"] + "?in_iframe=1", 40, accept="text/html", compressed=True) or ""
        d = jazz_page(page)
        desc, title = str(d.get("description") or ""), str(d.get("title") or "").strip()
        if not desc or not title: return None
        if title.upper() == NO_DATA and (h1 := ICIMS_H1.search(page)): title = re.sub(r"\s+", " ", html.unescape(h1.group(1))).strip() or title
        place = icims_place(d)
        if NO_DATA in place.upper(): place = icims_header(page, d) or known_place(place)
        text = strip_html(desc)
        if not english(f"{title}\n{text}"): return "not english"
        et = d.get("employmentType")
        et = (" ".join(et) if isinstance(et, list) and set(map(str, et)) == {"FULL_TIME", "PART_TIME"} else et[0] if isinstance(et, list) and et else et) or ""
        remote = str(d.get("jobLocationType") or "").upper() == "TELECOMMUTE"
        posted = str(d.get("datePosted") or "")
        if icims_placeholder(posted, d.get("validThrough")):
            rec = parse(name, "icims", jid, title, raw["url"], place, remote, "", raw["mod"][:10], text, jazz_pay(d),
                        ICIMS_TYPE.get(str(et).upper(), ""), desc, False)
            if rec and raw["mod"]: rec["posted_from"] = "lastmod"
        else:
            rec = parse(name, "icims", jid, title, raw["url"], place, remote, "", posted[:10], text, jazz_pay(d),
                     ICIMS_TYPE.get(str(et).upper(), ""), desc, False, posted_at=posted or None)
        if rec and title.upper() == NO_DATA: rec["no_title"] = True        # the page gives no title either: not asked again
        return rec

    # A record made before 2 Dec 2026 may have "UNAVAILABLE" for its whole place or its title: its posting is read again, after the ones
    # never read. The place read() gives never says it; one that names a state or a country is mended by known_place() in the build,
    # since the page says no more either (34 employers' pages read on 2 Dec 2026).
    again = lambda rec: rec.get("location") and not known_place(rec["location"]) or (rec.get("title") or "").upper() == NO_DATA and not rec.get("no_title")
    name, out = detail_board(src, reuse, "icims", items, read, again)
    # records read before this check kept the placeholder date: they take the day the posting last changed, from the same sitemap
    mods = {f"icims-{slugify(name)}-{jid}": raw["mod"] for jid, raw in items if raw["mod"]}
    for rec in out or ():
        if rec.get("posted_from") != "lastmod" and rec.get("id") in mods and icims_placeholder(rec.get("posted") or "", None, rec.get("last_seen") or rec.get("first_seen")):
            rec.update(posted=mods[rec["id"]][:10], posted_at="", posted_from="lastmod")
    return name, out


def icims_placeholder(posted, valid, day=None):
    """Is an iCIMS datePosted a stand-in rather than a date? Many iCIMS careers sites write the moment of the request minus two years as
    datePosted and plus one year as validThrough (read 26 Nov 2026 at 08:23 UTC: UnityPoint Health, Concentra, Huntsville Hospital and
    Liberty Mutual all said 2024-11-26T08:23:5x, while their sitemaps dated the same postings Nov 2026; Select Medical gave its real
    day, 2026-11-03, with validThrough a year on). Every posting of 17,218 open jobs read "open 731 to 736 days". day: the day the
    posting was read (a record's last_seen), else today. With no validThrough the age alone decides, within two days of 730."""
    try:
        p = datetime.date.fromisoformat(str(posted or "")[:10])
        age = (datetime.date.fromisoformat(str(day)[:10]) if day else datetime.date.today()) - p
    except ValueError:
        return False
    if valid:
        try:
            return 720 <= age.days <= 745 and 1090 <= (datetime.date.fromisoformat(str(valid)[:10]) - p).days <= 1100
        except ValueError:
            pass
    return abs(age.days - 730) <= 2 if not day else 720 <= age.days <= 745


assert icims_placeholder("2024-11-26T08:23:52.940Z", "2027-11-26T08:23:52.940Z", "2026-11-26")
assert not icims_placeholder("2026-11-03T05:00:00.000Z", "2027-11-03T04:00:00.000Z", "2026-11-26")
assert icims_placeholder("2024-11-20", None, "2026-11-20") and not icims_placeholder("2025-06-01", None, "2026-11-20")


# Phenom (27 Nov 2026; sources_phenom.json, "token": the careers site's host and its locale path, such as jobs.bswhealth.com/us/en, or the
# host alone, jobsearch.childrens.com). Phenom runs the careers site on the employer's own domain, in front of its hiring system (Taleo at
# Baylor Scott & White, Infor at Children's Health); the critics' Dallas hospitals were missing because of it. robots.txt of each site
# keeps crawlers out of the apply, chatbot, tracking and widget pages only, and names the sitemap: every open posting, rebuilt daily.
# A posting's page carries what the site itself shows (phApp.ddo: date, places, type, text). Its JobPosting data for search engines gives
# the day of the request as datePosted (8 of 8 postings read at both sites; the page's own dates were 18 Sep to 24 Nov), so it is not used.
# The sitemap's lastmod moves every day for nearly every posting, so only the address (which carries the title) tells a changed posting.
PHENOM_JOB = re.compile(r"<loc>\s*(https://[^<\s]+?/job/([A-Za-z0-9_.-]+)/[^<\s]*)\s*</loc>")


def phenom_job(page):
    """The posting a Phenom job page shows (its phApp.ddo), or {}."""
    i = (page or "").find("phApp.ddo = ")
    if i < 0: return {}
    try: d, _ = json.JSONDecoder().raw_decode(page, i + len("phApp.ddo = "))
    except ValueError: return {}
    job = ((d.get("jobDetail") or {}).get("data") or {}).get("job") if isinstance(d, dict) else None
    return job if isinstance(job, dict) else {}


def fetch_phenom(src, reuse=None):
    name, tok = src["name"], src["token"].strip("/")
    host = tok.split("/", 1)[0]
    found = {}

    def sitemap(url, depth=0):
        """Adds the postings of a sitemap to found, following a sitemap index one level down (on the site's own host only); False on no answer."""
        polite("phenom")
        x = _net.get_text(url, 60, accept="application/xml", compressed=True)
        if not x or ("<urlset" not in x and "<sitemapindex" not in x): return False
        if "<sitemapindex" in x:
            subs = [u for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", x) if u.split("/")[2:3] == [host]][:40]
            return not depth and bool(subs) and all(sitemap(u, 1) for u in subs)      # one sitemap missing would close its postings
        for url_, jid in PHENOM_JOB.findall(x):
            found.setdefault(jid, url_)
        return True
    for first in (f"https://{tok}/sitemap_index.xml", f"https://{tok}/sitemap.xml"):
        found.clear()                                   # what a failed attempt found is not the whole board
        if sitemap(first) and found: break
    else:
        return name, None                               # no sitemap with postings: the board stays as it was

    def read(jid, raw):
        j = phenom_job(_net.get_text(raw["url"], 40, accept="text/html", compressed=True))
        title = re.sub(r"\s+", " ", str(j.get("title") or "")).strip()
        main, more = str(j.get("description") or ""), str(j.get("externalDescription") or "")
        desc = main + (more if strip_html(more).strip()[:200] not in strip_html(main) else "")     # the second part is the qualifications, unless the first has them
        if not title or not strip_html(desc).strip(): return None
        text = strip_html(desc)
        if not english(f"{title}\n{text}"): return "not english"
        locs = [l for l in (j.get("multi_location") if isinstance(j.get("multi_location"), list) else []) if isinstance(l, dict)]
        place = "; ".join(dict.fromkeys(p for p in ([str(l.get("location") or l.get("cityStateCountry") or "").strip() for l in locs[:3]]
                                                    or [str(j.get("location") or "").strip()]) if p))
        posted = str(j.get("postedDate") or j.get("dateCreated") or "")
        exact = posted if posted and "T00:00:00" not in posted else None     # Children's Health gives the day at midnight: a day, not a time
        return parse(name, "phenom", jid, title, raw["url"], place, False, str(j.get("category") or ""), posted[:10], text, "",
                     str(j.get("type") or ""), desc, False, posted_at=exact)
    return detail_board(src, reuse, "phenom", [(jid, {"url": u}) for jid, u in found.items()], read)


# Oracle Recruiting Cloud (27 Nov 2026; sources_oracle.json, "token": the instance's host and the careers site's number, such as
# edbz.fa.us2.oraclecloud.com/CX for careers.ti.com). The careers site of Oracle Fusion HCM reads its jobs from the instance's public REST
# resources, as its own pages do: recruitingCEJobRequisitions (200 postings a request, newest first, with the title, places and day) and,
# for a posting's text, recruitingCEJobRequisitionDetails (one request a posting: read with the slow systems, at most DETAILS a read).
# No sign-in; the instances read have no robots.txt (404 at all five on 27 Nov 2026).
def fetch_oracle(src, reuse=None):
    name, tok = src["name"], src["token"]
    host, site = tok.split("/", 1)
    api = f"https://{host}/hcmRestApi/resources/latest/"
    posts, total, at = {}, None, 0
    while at < LIST_MAX:
        polite("oracle")
        d = get_json(f"{api}recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations&finder=findReqs;siteNumber={site},"
                     f"limit=200,offset={at},sortBy=POSTING_DATES_DESC", 60)
        try: it = d["items"][0]; rows = it["requisitionList"]
        except (KeyError, IndexError, TypeError): return name, None        # a list cut short would close the jobs on its later pages
        if not isinstance(rows, list): return name, None
        if total is None: total = int(it.get("TotalJobsCount") or 0)
        at += len(rows)
        for r in rows:
            if isinstance(r, dict) and r.get("Id") and r.get("Title"): posts.setdefault(str(r["Id"]), r)
        if not rows or at >= total: break

    def places(r):
        more = [str(x.get("Name") or "").strip() for x in (r.get("secondaryLocations") or []) if isinstance(x, dict)]
        return "; ".join(dict.fromkeys(p for p in [str(r.get("PrimaryLocation") or "").strip()] + more[:2] if p))

    def read(jid, raw):
        d = get_json(f"{api}recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder=ById;Id=%22{jid}%22,siteNumber={site}", 40)
        x = (d.get("items") or [None])[0] if isinstance(d, dict) else None
        if not isinstance(x, dict) or not x.get("Title"): return None
        desc = "".join((f"<h3>{h}</h3>" if h else "") + str(x.get(k)) for h, k in (("", "ExternalDescriptionStr"), ("Responsibilities", "ExternalResponsibilitiesStr"),
                                                                                    ("Qualifications", "ExternalQualificationsStr")) if strip_html(x.get(k)).strip())
        text = strip_html(desc)
        if not text.strip(): return None
        if not english(f"{x['Title']}\n{text}"): return "not english"
        kind = str(x.get("WorkplaceType") or raw.get("workplace") or "").lower()
        posted = str(x.get("ExternalPostedStartDate") or raw.get("posted") or "")
        return parse(name, "oracle", jid, x["Title"], f"https://{host}/hcmUI/CandidateExperience/en/sites/{site}/job/{jid}", raw["places"],
                     "remote" in kind, str(x.get("Category") or x.get("JobFunction") or ""), posted[:10], text, "", str(x.get("JobSchedule") or ""),
                     desc, "hybrid" in kind, posted_at=posted or None)
    items = [(jid, {"title": r["Title"], "posted": r.get("PostedDate"), "places": places(r), "workplace": r.get("WorkplaceType")}) for jid, r in posts.items()]
    return detail_board(src, reuse, "oracle", items, read)


# Taleo (27 Nov 2026; sources_taleo.json). Oracle Taleo Enterprise runs the careers sites of large hospitals and others; the critics'
# Dallas hospitals included UT Southwestern, on it. Two ways in, both public and without sign-in:
# - a career section with its own job search ("token": host and section, such as utsw.taleo.net/2, "portal": the section's number):
#   the list is the request its search page makes (POST /careersection/rest/jobboard/searchjobs, 25 postings a page, with the
#   visitor's time zone as a header, as the page sends it); a posting's text, date and type are in its page (jobdetail.ftl), in the
#   form data the page is drawn from (initialHistory). utsw.taleo.net has no robots.txt (404 on 27 Nov 2026).
# - a careers site in front of Taleo whose Taleo section has no public search ("site": its host; Kaiser Permanente, where
#   kp.taleo.net/careersection/external/jobsearch.ftl sends a visitor to sign in). Its robots.txt (27 Nov 2026) keeps crawlers out of
#   /search-jobs/ only and the site publishes a sitemap of its postings; each posting's page carries its JobPosting data for search
#   engines (title, text, date, place) and the Taleo fields the site shows (pay range, schedule).
TALEO_TZ = ("tz: GMT-06:00", "tzname: America/Chicago")
TALEO_TYPE = {"full-time": "Full-time", "full time": "Full-time", "part-time": "Part-time", "part time": "Part-time", "per diem": "Part-time",
              "prn": "Part-time", "temporary": "Temporary", "contract": "Contract", "intern": "Internship"}


def taleo_place(raw):
    """"Texas-Dallas-5939 Harry Hines Blvd" (state, city, building) as "Dallas, TX"; any other form as written."""
    bits = [b.strip() for b in str(raw or "").split("-")]
    code = {v.lower(): k for k, v in US_STATE_NAME.items()}.get(bits[0].lower()) if bits else None
    if code and len(bits) >= 2 and bits[1]: return f"{bits[1]}, {code}"
    return str(raw or "").strip()


def taleo_fields(page):
    """The values a Taleo posting page is drawn from (its initialHistory), decoded, each once and in order."""
    import urllib.parse
    m = re.search(r'id="initialHistory"[^>]*value="([^"]*)"', page or "") or re.search(r'value="([^"]*)"[^>]*id="initialHistory"', page or "")
    if not m: return []
    out = []
    for p_ in html.unescape(m.group(1)).split("!|!"):
        v = urllib.parse.unquote(p_).replace("\\:", ":").strip()
        if v and (not out or out[-1] != v): out.append(v)
    return out


def taleo_detail(page):
    """(text as HTML, posting day as yyyy-mm-dd, type of work) from a Taleo posting page."""
    vals = taleo_fields(page)
    texts = list(dict.fromkeys(v[3:].strip() for v in vals if v.startswith("!*!") and len(strip_html(v[3:]).strip()) > 40))
    day = ""
    for v in vals:
        m = re.match(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})\b", v)
        if m:
            try: day = datetime.datetime.strptime(" ".join(m.groups()), "%b %d %Y").date().isoformat(); break
            except ValueError: pass
    kind = next((TALEO_TYPE[v.lower()] for v in vals if v.lower() in TALEO_TYPE), "")
    return "".join(texts), day, kind


def kaiser_fields(page):
    """The Taleo fields a TalentBrew careers page shows in its markup ("custom_fields.CFSalaryLow-71000"), as {name: value}."""
    return {k: v.replace("-", " ").strip() for k, v in re.findall(r"custom_fields\.([A-Za-z0-9_]+)-([^\s<\"]{1,80})", page or "")}


assert taleo_place("Texas-Dallas-5939 Harry Hines Blvd") == "Dallas, TX" and taleo_place("California-Los Angeles-West Los Angeles Medical Center") == "Los Angeles, CA"
assert taleo_place("Remote") == "Remote"
assert taleo_detail('<input id="initialHistory" value="ftlx0!|!RN!|!989264!|!!*!%3Cp%3EYou will lead the clinic team and care for patients every day.%3C/p%3E!|!'
                    '!*!%3Cp%3EYou will lead the clinic team and care for patients every day.%3C/p%3E!|!Full-time!|!Nov 25, 2026, 5%5C:47%5C:33 PM">') == \
    ("<p>You will lead the clinic team and care for patients every day.</p>", "2026-11-25", "Full-time")
assert kaiser_fields('x custom_fields.CFSalaryLow-71000 custom_fields.PayBasis-Yearly custom_fields.JobSchedule-Full-time "') == \
    {"CFSalaryLow": "71000", "PayBasis": "Yearly", "JobSchedule": "Full time"}


def fetch_taleo(src, reuse=None):
    name, tok = src["name"], src["token"].strip("/")
    host, section = (tok.split("/", 1) + [""])[:2]
    if src.get("site"):
        site = src["site"].strip("/")
        polite("taleo")
        x = _net.get_text(f"https://{site}/sitemap.xml", 90, accept="application/xml", compressed=True)
        if not x or "<urlset" not in x: return name, None
        items = [(jid, {"url": u}) for u, jid in dict.fromkeys(re.findall(rf"<loc>\s*(https://{re.escape(site)}/job/[^<\s]+?/(\d+))\s*</loc>", x))]
        if not items: return name, None

        def read(jid, raw):
            page = _net.get_text(raw["url"], 40, accept="text/html", compressed=True) or ""
            d = jazz_page(page)
            title, desc = str(d.get("title") or "").strip(), str(d.get("description") or "")
            if strip_html(str(d.get("qualifications") or "")).strip(): desc += "<h3>Qualifications</h3>" + str(d["qualifications"])
            if not title or not strip_html(desc).strip(): return None
            text = strip_html(desc)
            if not english(f"{title}\n{text}"): return "not english"
            f = kaiser_fields(page)
            pay = ""
            try:
                lo, hi = float(f.get("CFSalaryLow") or 0), float(f.get("CFSalaryHigh") or 0)
                if 0 < lo <= hi: pay = f"{lo:.2f} - {hi:.2f} USD per hour" if f.get("PayBasis", "").lower().startswith("hour") or hi < 1000 else f"{lo:.0f} - {hi:.0f} USD"
            except ValueError:
                pass
            remote = str(d.get("jobLocationType") or "").upper() == "TELECOMMUTE"
            return parse(name, "taleo", jid, title, raw["url"], icims_place(d), remote, str(f.get("Specialty") or f.get("Field1") or ""),
                         str(d.get("datePosted") or "")[:10], text, pay, TALEO_TYPE.get(str(f.get("JobSchedule") or "").lower(), ""), desc, False)
        return detail_board(src, reuse, "taleo", items, read)

    api = f"https://{host}/careersection/rest/jobboard/searchjobs?lang=en&portal={src['portal']}"
    body = {"multilineEnabled": False, "sortingSelection": {"sortBySelectionParam": "3", "ascendingSortingOrder": "false"},
            "fieldData": {"fields": {"KEYWORD": "", "LOCATION": ""}, "valid": True}, "filterSelectionParam": {"searchFilterSelections": []},
            "advancedSearchFiltersSelectionParam": {"searchFilterSelections": []}, "pageNo": 1}
    posts, total = {}, None
    while body["pageNo"] <= LIST_MAX // 25:
        polite("taleo")
        d = _net.post_json(api, body, 60, headers=TALEO_TZ)
        try: rows, paging = d["requisitionList"], d["pagingData"]
        except (KeyError, TypeError): return name, None         # a list cut short would close the jobs on its later pages
        if total is None: total = int(paging.get("totalCount") or 0)
        for r in rows:
            col = r.get("column") or []
            if r.get("contestNo") and col and col[0]:
                try: locs = json.loads(col[1]) if len(col) > 1 and str(col[1]).startswith("[") else [col[1]] if len(col) > 1 else []
                except ValueError: locs = [col[1]]
                posts.setdefault(str(r["contestNo"]), {"title": str(col[0]).strip(), "places": "; ".join(dict.fromkeys(taleo_place(l) for l in locs[:3] if l)),
                                                      "field": str(col[2]) if len(col) > 2 else ""})
        if not rows or len(posts) >= total: break
        body["pageNo"] += 1

    def read(jid, raw):
        url = f"https://{host}/careersection/{section}/jobdetail.ftl?job={jid}&lang=en"
        desc, day, kind = taleo_detail(_net.get_text(url, 40, accept="text/html", compressed=True))
        if not strip_html(desc).strip(): return None
        text = strip_html(desc)
        if not english(f"{raw['title']}\n{text}"): return "not english"
        return parse(name, "taleo", jid, raw["title"], url, raw["places"], False, raw["field"], day, text, "", kind, desc, False)
    return detail_board(src, reuse, "taleo", list(posts.items()), read)


# WordPress careers sites run by the WP Job Manager plugin (8 Dec 2026; sources_wp.json, "token": the site's host, such as
# www.sire-search.com). SIRE Life Sciences, a recruiter in Leiden, asked on 3 Dec 2026 to have its public vacancies read: the first
# board of this kind. The plugin's sitemap (job_listing-sitemap.xml, named in the site's sitemap index) lists every published vacancy
# with the time it last changed; the vacancy's own page carries its JobPosting data for search engines: title, text, date, type, the
# reference and the address with its country. SIRE's robots.txt (8 Dec 2026) keeps crawlers out of /wp-admin/, /wp-json/, the search
# and paged lists only. A text is one request, so these boards are read with the slow systems, one request a second.
# What SIRE asked for, and what this keeps: the link is the vacancy's own page; the place is the job's own with its country (never
# the recruiter's town); the reference stays, on the job page ("Reference"); no pay is added that
# the vacancy does not state (the US pay estimate is for US jobs only).
def wp_place(d):
    """The places a JobPosting names, with the country written out: "Belfeld, Limburg, Netherlands" (Limburg is a Belgian province too)."""
    locs = d.get("jobLocation") if isinstance(d.get("jobLocation"), list) else [d.get("jobLocation")]
    out = []
    for l in locs[:4]:
        a = l.get("address") if isinstance(l, dict) else None
        if not isinstance(a, dict): continue
        cc = a.get("addressCountry")
        cc = str((cc.get("name") if isinstance(cc, dict) else cc) or "").strip()
        cc = COUNTRY_CODES.get(cc.upper(), cc) if cc.upper() != "REM" else ""
        out.append(", ".join(dict.fromkeys(str(x).strip() for x in (a.get("addressLocality"), a.get("addressRegion"), cc) if x and str(x).strip())))
    return "; ".join(dict.fromkeys(x for x in out if x))


def wp_ref(desc, ref):
    """The text without a last paragraph that holds the reference alone (SIRE writes it in white, so a reader of its page never sees
    it, and here it would stand as a bare number). The reference itself goes in the record ("ref") and on the job page."""
    ref = str(ref or "").strip()
    if not ref: return desc
    return re.sub(rf"(?:<p[^>]*>\s*{re.escape(ref)}\s*</p>\s*)+$", "", desc.rstrip()).rstrip()


assert wp_place({"jobLocation": {"address": {"addressLocality": "Utrecht", "addressRegion": "Utrecht", "addressCountry": "NL"}}}) == "Utrecht, Netherlands"
assert wp_place({"jobLocation": [{"address": {"addressLocality": "Belfeld", "addressRegion": "Limburg", "addressCountry": "NL"}}, None]}) == "Belfeld, Limburg, Netherlands"
assert wp_place({}) == wp_place({"jobLocation": "x"}) == ""
assert wp_ref('<p>Apply below.</p>\r\n<p style="color: #fff">59614</p>', 59614) == "<p>Apply below.</p>"
assert wp_ref("<p>Text</p>", "") == "<p>Text</p>" and wp_ref("<p>Ref 7 here</p>", "7") == "<p>Ref 7 here</p>"


def fetch_wpjm(src, reuse=None):
    name, host = src["name"], src["token"].strip("/")
    path = (src.get("path") or "job").strip("/")
    polite("wpjm")
    index = _net.get_text(f"https://{host}/sitemap_index.xml", 60, accept="application/xml", compressed=True) or ""
    maps = list(dict.fromkeys(re.findall(rf"<loc>\s*(https://{re.escape(host)}/job_listing-sitemap\d*\.xml)\s*</loc>", index))) or [f"https://{host}/job_listing-sitemap.xml"]
    rx = re.compile(rf"<loc>\s*(https://{re.escape(host)}/{re.escape(path)}/([^<\s/]+)/?)\s*</loc>\s*(?:<lastmod>\s*([^<\s]*)\s*</lastmod>)?", re.I)
    items = {}
    for m_ in maps[:20]:
        polite("wpjm")
        x = _net.get_text(m_, 60, accept="application/xml", compressed=True)
        if not x or "<urlset" not in x: return name, None          # a sitemap that did not come would close the jobs it lists
        for url, slug, mod in rx.findall(x):
            jid = (re.match(r"(\d+)-", slug) or [None, slug])[1]    # SIRE's addresses start with the vacancy's number: it keeps its record if the title changes
            items.setdefault(jid, {"url": url, "mod": mod or ""})
    if not items: return name, None

    def read(jid, raw):
        page = _net.get_text(raw["url"], 40, accept="text/html", compressed=True) or ""
        d = jazz_page(page)
        title, desc = html.unescape(str(d.get("title") or "")).strip(), str(d.get("description") or "")
        if not title or not strip_html(desc).strip(): return None
        ident = d.get("identifier")
        ref = str((ident.get("value") if isinstance(ident, dict) else ident) or "").strip()[:40]
        desc = wp_ref(desc, ref)
        text = strip_html(desc)
        if not english(f"{title}\n{text}"): return "not english"
        et = d.get("employmentType")
        et = (" ".join(et) if isinstance(et, list) and set(map(str, et)) == {"FULL_TIME", "PART_TIME"} else et[0] if isinstance(et, list) and et else et) or ""
        remote = str(d.get("jobLocationType") or "").upper() == "TELECOMMUTE"
        posted = str(d.get("datePosted") or "") or raw["mod"]
        rec = parse(name, "wpjm", jid, title, raw["url"], wp_place(d), remote, "", posted[:10], text, jazz_pay(d),
                    ICIMS_TYPE.get(str(et).upper(), ""), desc, False, posted_at=posted or None)
        if rec and ref: rec["ref"] = ref                             # shown on the job page ("Reference")
        return rec
    return detail_board(src, reuse, "wpjm", list(items.items()), read)


_fetch_any = fetch
READERS = {"usajobs": fetch_usajobs, "jazzhr": fetch_jazzhr, "breezy": fetch_breezy, "bamboohr": fetch_bamboohr, "paylocity": fetch_paylocity,
           "pinpoint": fetch_pinpoint, "gem": fetch_gem, "trakstar": fetch_trakstar, "rippling": fetch_rippling, "icims": fetch_icims,
           "phenom": fetch_phenom, "oracle": fetch_oracle, "taleo": fetch_taleo, "wpjm": fetch_wpjm}      # the systems read outside fetch_feed


def in_city(src, got):
    """A board whose places are buildings, not towns ("Main Hospital Bldg - 2nd Floor": Parkland Health, every site in Dallas County),
    names its city in its sources entry ("where": "Dallas, TX"). A job whose place names no state then gets that city added, so that a
    search for jobs in Dallas finds it. Only for employers all of whose sites are in that city (27 Nov 2026)."""
    where, (name, jobs) = src.get("where"), got
    if not where or not jobs: return got
    st = where.rsplit(",", 1)[-1].strip()
    named = re.compile(rf"\b{re.escape(st)}\b|\b{re.escape(US_STATE_NAME.get(st, st))}\b")
    for r in jobs:
        loc = str(r.get("location") or "").strip()
        if not named.search(loc) and not r.get("remote"): r["location"] = f"{loc}, {where}" if loc else where
    return got


def fetch(src, reuse=None):              # noqa: F811  (the hiring systems above, plus USAJOBS and JazzHR)
    OVERFLOW.discard(src.get("name"))     # read again from the start: a board that moved to another hiring system keeps no old mark (22 Dec 2026)
    read = READERS.get(src.get("ats"))
    if read:
        gate = _gate.get(src.get("ats"))
        try:
            if gate: gate.acquire()
            return in_city(src, read(src, reuse))
        except Exception as ex:
            print(f"feed error for {src.get('name')}: {type(ex).__name__}: {ex}")
            return src["name"], None
        finally:
            if gate: gate.release()
    return in_city(src, _fetch_any(src, reuse))


RULE_DAYS = ("2026-12-04", "2026-12-05", "2026-12-23")          # the days an edit of the rules dated every job of those systems (altered)


def altered(old, new):
    """Whether the employer changed the posting since the last run: the feed's own entry ("rh") differs. "h" has our rules in it, so every
    edit of a rule gave each open Greenhouse, Ashby, Workable and Lever job "changed today" in the sitemap although its text was the same
    (113,759 open jobs said 4 or 5 December on 22 Dec 2026; other days have 6,000 to 16,000). A record made before "rh" was kept for its
    system says nothing about a change: not altered."""
    return bool(old.get("rh") and new.get("rh") and old["rh"] != new["rh"])


assert altered({"rh": "a", "h": "1"}, {"rh": "b", "h": "2"}) and not altered({"rh": "a", "h": "1"}, {"rh": "a", "h": "2"}) and not altered({"h": "1"}, {"rh": "a", "h": "2"})


def change_day(old, new):
    """The "changed" of a posting read again: today when the employer altered it or opened it again, else the day it had."""
    if altered(old, new) or not old.get("active"): return TODAY
    return None if old.get("changed") in RULE_DAYS and not old.get("rh") else old.get("changed")


assert [change_day(dict(o, active=True), {"rh": "b"}) for o in ({"changed": "2026-12-04"}, {"changed": "2026-12-04", "rh": "b"}, {"changed": "2026-12-11"}, {"rh": "a"}, {"rh": "b"})] \
    == [None, "2026-12-04", "2026-12-11", TODAY, None] and change_day({"active": False, "rh": "b"}, {"rh": "b"}) == TODAY


def what_changed(old, new):
    """What the employer changed in an open posting since the last run (23 Dec 2026): [[day, field, before, after], ...] for its pay, places,
    workplace ("remote", "hybrid", "onsite") and title. The record keeps only its last state, so "the pay went from $150K - $180K to $165K - $195K
    on 21 December", which no other site says, could never be told afterwards. Nothing when the feed's own entry is the same (altered), and
    nothing when the two states were read by different rules ("rv"): then the difference may be ours, not the employer's."""
    if not old.get("active") or not altered(old, new) or old.get("rv") != RULES[:4]: return []
    parts = lambda j: sorted({p.strip().lower() for p in (j.get("location") or "").split(";") if p.strip()})
    wp = lambda j: "remote" if j.get("remote") else "hybrid" if j.get("hybrid") else "onsite"
    flat = lambda s: " ".join((s or "").lower().split())
    got = []
    if (old.get("salary") or "") != (new.get("salary") or ""): got.append(("pay", old.get("salary") or "", new.get("salary") or ""))
    if parts(old) != parts(new) and parts(old) and parts(new): got.append(("place", old["location"], new["location"]))
    if wp(old) != wp(new): got.append(("workplace", wp(old), wp(new)))
    if flat(old.get("title")) != flat(new.get("title")): got.append(("title", old.get("title") or "", new.get("title") or ""))
    return [[TODAY, *g_] for g_ in got]


def note_changes(old, new):
    """The posting's list of changes ("chg", the last eight), carried from run to run, with what this run found added."""
    if new.get("h") != old.get("h"): new["rv"] = RULES[:4]          # read anew in this run, by these rules
    if new.get("chg") is None and old.get("chg"): new["chg"] = old["chg"]
    if got := what_changed(old, new): new["chg"] = ((new.get("chg") or []) + got)[-8:]
    return len(got)


_o = {"active": True, "rh": "a", "h": "1", "rv": RULES[:4], "salary": "$150K - $180K", "location": "Remote, US", "remote": True, "title": "Security Engineer"}
_n = {"rh": "b", "h": "2", "salary": "$165K - $195K", "location": "Seattle, WA", "remote": False, "hybrid": True, "title": "Security  engineer"}
assert note_changes(_o, _n) == 3 and [c_[1:] for c_ in _n["chg"]] == [["pay", "$150K - $180K", "$165K - $195K"], ["place", "Remote, US", "Seattle, WA"], ["workplace", "remote", "hybrid"]] and _n["rv"] == RULES[:4]
_m = dict(_n, active=True); _m2 = {k: v for k, v in dict(_n, rh="c", h="3", salary="").items() if k != "chg"}
assert note_changes(_m, _m2) == 1 and len(_m2["chg"]) == 4 and _m2["chg"][-1][1:] == ["pay", "$165K - $195K", ""]
assert note_changes(dict(_o, rv="old"), dict(_n, chg=None)) == 0 and note_changes(dict(_o, rh="b"), dict(_n, chg=None)) == 0 and note_changes(dict(_o, active=False), dict(_n, chg=None)) == 0
_n = dict(_n, chg=None, salary=_o["salary"], location="remote, us ", remote=True); assert note_changes(_o, _n) == 0 and not _n["chg"]


def rename_records(db, files=None):
    """A company renamed in its sources file keeps its old name in "was" (20 Nov 2026: names given in capitals, "ARC OF CARROLL
    COUNTY" -> "ARC of Carroll County"). Every record of the old name takes the new one before anything is compared, so its jobs keep
    their ids and addresses (both in lower case) and the postings gone from the board still close. Taken from every sources file, not
    only the boards read this hour: the records of a board resting this hour would otherwise belong to no company read and be closed.
    Returns how many were renamed."""
    to = {}
    for f in files or sorted(ROOT.glob("sources*.json")):
        if "candidates" in Path(f).name: continue
        to.update((s["was"], s["name"]) for s in json.loads(Path(f).read_text()) if s.get("was") and s["was"] != s["name"])
    n = 0
    for j in db.values() if to else ():
        if j.get("company") in to: j["company"] = to[j["company"]]; n += 1
    return n


NOT_WORD_EDGE = "\"'.,;:!?()[]{}*•·–—-/“”‘’«»"


def not_words(text):
    """True when the text of a job posted in the account is mostly not words, so it is held back from the site (owner's test job of
    18 Nov 2026, "312 л3л 12л3 13 123 1312 3 e 12e 12e ...", was live as an open job a week later because the server still listed it).
    A word is letters only, two or more, with a vowel unless it is in capitals (SQL, CRM) or not in Latin letters; fewer than half
    of the text's pieces being words means a person should look at it first. The server's own check (screenPosting) says the same."""
    toks = [t.strip(NOT_WORD_EDGE) for t in str(text or "").split()]
    toks = [t for t in toks if t]
    if not toks: return False
    word = lambda t: (len(t) >= 2 and re.fullmatch(r"[^\W\d_]+(?:['’-][^\W\d_]+)*", t) is not None
                      and (re.search(r"[aeiouyAEIOUYà-ÿÀ-ß]", t) is not None or t.isupper() or re.search(r"[^\x00-\x7f]", t) is not None))
    return sum(1 for t in toks if word(t)) < len(toks) / 2


assert not_words("312 л3л 12л3 13 123 1312 3 e 12e 12e 12e 12e 12le 1l2e mkl21em 21lke kl21le k12mkl e2 1e") and not not_words("")
assert not not_words("We are hiring a barista for our café. You will make coffee, serve guests and keep the bar clean. SQL, CRM and B2B are a plus.")
assert not not_words("Мы ищем бариста в кофейню: смены по выходным, обучение за наш счёт.")


def direct_and_paid(db, used_slugs, indexed, stats):
    """Jobs employers posted in their account, and paid placements, from our own API ("api_url" in config.json).
    A failed call changes nothing: posted jobs stay as they were and the previous placements file is kept."""
    api = (os.environ.get("HRN_API_URL") or json.loads((ROOT / "config.json").read_text()).get("api_url", "")).rstrip("/")
    if not api: return
    exp = None
    for _ in range(3):
        exp = get_json(api + "/api/public/export.json", 30)
        if isinstance(exp, dict) and isinstance(exp.get("jobs"), list): break
        exp = None
    if exp is None:
        print("placements: API did not answer, keeping what we have"); return
    seen, junk = set(), set()
    # a company whose page was claimed and verified (exp["claimed"]) may post jobs beyond its hiring system, even though we read that system
    # too; before 17 Dec 2026 those postings were dropped here like any posting that names an indexed company (ROADMAP: "claimed" list)
    own = {str(c.get("company") or "").strip().lower() for c in exp.get("claimed") or [] if isinstance(c, dict)} - {""}
    for d in exp["jobs"]:
        if not isinstance(d, dict): continue
        if str(d.get("company", "")).strip().lower() in indexed and str(d.get("company", "")).strip().lower() not in own: continue   # a posting may not pass itself off as an indexed company
        if not_words(d.get("text")):                 # held back, and its page taken down below like a deleted one (25 Nov 2026)
            junk.add(str(d.get("id", ""))); continue
        j = norm(str(d.get("company", "")).strip(), "direct", d.get("id", ""), d.get("title"), d.get("url"), d.get("location"), bool(d.get("remote")), "",
                 d.get("posted"), str(d.get("text") or ""), str(d.get("salary") or ""), str(d.get("etype") or ""), hybrid=bool(d.get("hybrid")))   # hybrid: set by a moderator (26 Nov 2026)
        j["desc"] = direct_desc(d.get("text"))      # the employer's own words, whole and escaped: short texts are kept too (clean_html drops anything under 200 characters)
        j.pop("_crypto")
        if not j["title"] or not j["company"] or not str(j["url"]).startswith("https://"): continue
        # what the account sold for this job (server: exportForSite): a Standard boost, a Premium boost (with its cover picture), the
        # "Urgently hiring" badge, and a bump, which says when it was bought. Until 18 Nov 2026 only featured_until was read here, so
        # Premium, the badge and the bump could be bought and showed nowhere.
        j.update(crypto=False, direct=True, featured_until=str(d.get("featured_until") or ""), premium_until=str(d.get("premium_until") or ""),
                 urgent_until=str(d.get("urgent_until") or ""), bumped=str(d.get("bumped") or ""), cover=str(d.get("cover") or ""))
        seen.add(j["id"])
        old = db.get(j["id"])
        if old:
            j.update(slug=old["slug"], first_seen=old["first_seen"])
            if old.get("first_seen_at"): j["first_seen_at"] = old["first_seen_at"]
        else:
            base = f"{slugify(j['title'])}-{slugify(j['company'])}"
            slug, i = base, 2
            while slug in used_slugs:
                slug, i = f"{base}-{i}", i + 1
            used_slugs.add(slug)
            j.update(slug=slug, first_seen=TODAY, first_seen_at=utc_now())
            stats["new"] += 1
        j.update(last_seen=TODAY, active=True)
        db[j["id"]] = j
    for jid, old in db.items():
        if old.get("direct") and old["active"] and jid not in seen:
            old.update(active=False, closed=TODAY); stats["closed"] += 1
    # A job its owner deleted for good, or a moderator took down, leaves the site altogether: no page marked "closed" is kept for
    # it (the owner deleted his own test job on 18 Nov 2026 and expected it gone). The API names such jobs in "gone" for 45 days.
    gone = {str(x) for x in exp.get("gone") or [] if isinstance(x, str) and x} | {x for x in junk if x}
    if junk: print(f"posted jobs: {len(junk)} held back, their text is mostly not words")
    for jid in [k for k, old in db.items() if old.get("direct") and any(k.endswith("-" + g) for g in gone)]:
        used_slugs.discard(db[jid].get("slug")); del db[jid]
    keep = lambda rows, keys: [{k: str(r.get(k, "")) for k in keys} for r in rows if isinstance(r, dict)]
    # company pages kept by the companies themselves (a verified claim): the text, the site, the places, and the logo, which is saved
    # as data/logos/<company>.png so that every page shows it the way it shows the logos we hold ourselves (build.LOGOS)
    claimed = [{"company": str(c.get("company") or ""), "since": str(c.get("since") or ""), "about": str(c.get("about") or ""), "website": str(c.get("website") or ""),
                "locations": [str(x) for x in (c.get("locations") or []) if isinstance(x, str)][:12]} for c in exp.get("claimed") or [] if isinstance(c, dict) and c.get("company")]
    logos = ROOT / "data" / "logos"
    logos.mkdir(parents=True, exist_ok=True)
    held = set()
    for c in exp.get("claimed") or []:
        url, slug = (str(c.get("logo") or ""), slugify(str(c.get("company") or ""))) if isinstance(c, dict) else ("", "")
        if not slug or not url.startswith(api + "/"): continue                       # a logo is taken only from our own API
        held.add(slug)
        pic = get_bytes(url, 20)
        if pic and len(pic) <= 600_000 and pic[:4] in (b"\x89PNG", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1", b"\xff\xd8\xff\xdb", b"RIFF"): (logos / f"{slug}.png").write_bytes(pic)
    for f in logos.glob("*.png"):
        if f.stem not in held: f.unlink()                                               # the claim ended or the logo was removed
    (ROOT / "data" / "placements.json").write_text(json.dumps({"boosts": keep(exp.get("boosts") or [], ("slug", "kind", "until", "at", "cover")),
                                                               "sponsors": keep(exp.get("sponsors") or [], ("company", "slot", "until")), "claimed": claimed}, ensure_ascii=False))
    print(f"placements: {len(seen)} posted jobs, {len(exp.get('boosts') or [])} promoted, {len(exp.get('sponsors') or [])} sponsors, {len(claimed)} company pages, {len(held)} logos")


# A whole hiring system that suddenly answers with empty lists (its API changed, or it is down) must not close its jobs. A reader's
# remark under the vc.ru article on Rekru (read 19 Nov 2026): a parser can "quietly collect zero for two months", and a run that
# succeeds says nothing about whether the catalogue was updated; watch for a sharp drop per source. One board going empty is normal
# (the company stopped hiring or moved its board, and its jobs close); many boards of one system at once is not.
DOWN_MIN, DOWN_SHARE = 5, 0.1

# Boards that no longer exist (26 Nov 2026 audit of the live site). A reader gives None both when a board's list did not answer and
# when the hiring system says there is no such board (the company left that system or renamed its board), and None keeps every job of
# the company open, with an Apply button that leads to a "page not found". On 26 Nov 2026 Klaviyo's Ashby board had answered 404
# since 16 Nov and its 149 jobs were still listed as open; Headout (19, since 17 Nov), Norm Ai (28), Kunai, SHEIN, Oso, AI Squared and
# others the same. A board that failed is now asked once more, plainly, whether it exists (board_gone), but only when none of the
# company's open jobs was seen on a read in the last GONE_DAYS days. When its hiring system answers that the board does not exist, its
# jobs close. Any other answer (a timeout, a 403, a 500, a page that is not a list) changes nothing, as before; so does a hiring system
# that says "no such board" for many boards in one run (DOWN_MIN, DOWN_SHARE: a fault on its side).
GONE_DAYS = 2


def board_gone(src):
    """True only when the board's hiring system answers that the board does not exist: HTTP 404 from its list (Workday: 404 with its own
    error code), or the address sent on to the hiring system's own home or "not found" page (BambooHR, JazzHR, Paylocity; BambooHR also to
    the page of a suspended or expired account), or Trakstar's "Invalid client name". False on every other answer, on no answer, and for systems without a clear "no such board"."""
    ats, tok = src.get("ats"), str(src.get("token") or "")
    if not tok or ("/" in tok and ats != "workday"): return False
    data, key, node = None, ats, ""
    if ats == "greenhouse": url = f"https://boards-api.greenhouse.io/v1/boards/{tok}/jobs"
    elif ats == "lever": url = f"https://api.lever.co/v0/postings/{tok}?mode=json&limit=1"
    elif ats == "ashby": url = f"https://api.ashbyhq.com/posting-api/job-board/{tok}"
    elif ats == "workable": url = f"https://apply.workable.com/api/v1/widget/accounts/{tok}"
    elif ats == "recruitee" and "." not in tok: url = f"https://{tok}.recruitee.com/api/offers/"
    elif ats == "teamtailor" and "." not in tok: url = f"https://{tok}.teamtailor.com/jobs.rss"
    elif ats == "personio" and "." not in tok: url = f"https://{tok}.jobs.personio.de/xml?language=en"
    elif ats == "breezy": url = f"https://{tok}.breezy.hr/json"
    elif ats == "pinpoint": url = f"https://{tok}.pinpointhq.com/postings.json"
    elif ats == "gem": url = f"https://api.gem.com/job_board/v0/{tok}/job_posts/"
    elif ats == "rippling": url = f"{RIPPLING}{tok}/jobs"
    elif ats == "icims": url = f"https://{tok}.icims.com/sitemap.xml"
    elif ats == "bamboohr": url = f"https://{tok}.bamboohr.com/careers/list"
    elif ats == "jazzhr": url = f"https://{tok}.applytojob.com/apply"
    elif ats == "paylocity": url = f"{PAYLOCITY}{tok}/jobs"
    elif ats == "trakstar": url = f"https://jsapi.recruiterbox.com/v1/openings?client_name={tok}&limit=1&offset=0"
    elif ats == "workday" and "/" in tok:
        host, site = tok.split("/", 1)
        url, key = f"https://{host}.myworkdayjobs.com/wday/cxs/{host.split('.')[0]}/{site}/jobs", f"workday:{host}"
        data = {"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""}
        node = host.rsplit(".", 1)[-1].lower()                  # 22 Dec 2026: this question goes around net.WORKDAY's pace,
        p_ = _net.WORKDAY.by.get(node)                          # so a data centre that refused us in this run is not asked it
        if p_ is not None and (p_.refused or _net.WORKDAY.shut(node)): return False
    else:
        return False
    polite(key)
    got = _net.probe(url, 20, data)
    if not got: return False
    code, final, text = got
    if node and code == 429:
        _net.WORKDAY.of(node).refuse(); return False            # refused: that data centre is not asked again in this run
    import urllib.parse
    asked, landed = url.split("/")[2].lower(), (final.split("/")[2].lower() if final.count("/") >= 2 else "")
    if ats == "bamboohr": return landed in ("www.bamboohr.com", "bamboohr.com") or (landed == asked and re.search(r"/settings/account/(suspended|expired)", urllib.parse.unquote(final)) is not None)
    if ats == "jazzhr": return landed in ("www.jazzhr.com", "jazzhr.com")
    if ats == "paylocity": return landed == asked and "/jobs/jobnotfound" in final.lower()
    if ats == "trakstar": return code == 400 and "invalid client name" in text.lower()
    if ats == "workday": return code == 404 and '"errorCode"' in text
    if ats == "icims": return code == 404 and landed == asked and "gone:" in text.lower()
    return code == 404 and landed == asked


def close_gone(db, sources, failed, open_by_co, stats, gone=board_gone, today=None):
    """Closes the open jobs of boards that failed this run, have shown none of those jobs on a read for GONE_DAYS days and that their
    hiring system says no longer exist (gone). Moves such a board from stats["failed"] to stats["gone"] ("name (jobs closed)").
    Returns how many jobs it closed."""
    today = today or TODAY
    cutoff = (datetime.date.fromisoformat(today) - datetime.timedelta(days=GONE_DAYS)).isoformat()
    by_name = {s["name"]: s for s in sources}
    ask = []
    for name in dict.fromkeys(failed):
        ids = [jid for jid in open_by_co.get(name, ()) if (db.get(jid) or {}).get("active") and not db[jid].get("direct") and not db[jid].get("tg")]
        if not ids or name not in by_name: continue
        if max(str(db[jid].get("last_seen") or "") for jid in ids) > cutoff: continue       # read in the last GONE_DAYS days: a failure, not yet a sign
        ask.append((by_name[name], ids))
    if not ask: return 0
    with cf.ThreadPoolExecutor(4) as ex:
        said = list(ex.map(lambda a: bool(gone(a[0])), ask))
    found = [(s, ids) for (s, ids), g in zip(ask, said) if g]
    per, boards = defaultdict(int), defaultdict(int)
    for s, _ in found: per[s.get("ats", "")] += 1
    for s in sources:
        if open_by_co.get(s["name"]): boards[s.get("ats", "")] += 1
    held = {a for a, n in per.items() if n >= DOWN_MIN and n >= DOWN_SHARE * boards[a]}
    if held: print("HIRING SYSTEMS THAT SAY MANY BOARDS DO NOT EXIST (nothing closed for them):", ", ".join(f"{a} ({per[a]} boards)" for a in sorted(held)))
    closed = 0
    for s, ids in found:
        if s.get("ats", "") in held: continue
        for jid in ids: db[jid].update(active=False, closed=today)
        closed += len(ids)
        stats.setdefault("gone", []).append(f"{s['name']} ({len(ids)})")
        if s["name"] in stats.get("failed", []): stats["failed"].remove(s["name"])
    stats["closed"] = stats.get("closed", 0) + closed
    if stats.get("gone"): print("boards that no longer exist (their jobs closed):", ", ".join(stats["gone"]))
    return closed


def guard_systems(results, sources, open_by_co, late, stats):
    """Boards with at least 5 open jobs that came back empty, counted per hiring system. When one system has DOWN_MIN or more such
    boards and they are DOWN_SHARE or more of its boards with open jobs, its empty answers count as "did not answer" this run: the
    jobs stay open and the status page names the system. Returns the results with those answers replaced by None."""
    ats_of = {s["name"]: s.get("ats", "") for s in sources}
    had, went = defaultdict(int), defaultdict(int)
    for name, jobs in results:
        if name in late or jobs is None or len(open_by_co.get(name, ())) < 5: continue
        had[ats_of.get(name, "")] += 1
        if not jobs: went[ats_of.get(name, "")] += 1
    down = sorted(a for a, n in went.items() if n >= DOWN_MIN and n >= DOWN_SHARE * had[a])
    if not down: return results
    stats["down"] = [f"{a} ({went[a]} of {had[a]} boards empty)" for a in down]
    print("HIRING SYSTEMS THAT LOOK BROKEN (many boards empty at once; their jobs are kept open):", "; ".join(stats["down"]))
    return [(name, None if jobs is not None and not jobs and ats_of.get(name) in down else jobs) for name, jobs in results]


def save_db(db):
    """Writes data/jobs.json one record at a time, byte for byte what json.dumps(db, ensure_ascii=False, indent=0) wrote before.
    The whole file in one string took several times its size in memory (a list of every small piece, then the joined text, then its
    bytes); at 1.95 GB (645,000 open jobs, 22 Nov 2026) the runner ran out of memory and every run died at the end of "Collect jobs",
    two or three minutes after the 40 minutes of reading. A temporary file and a rename: a run that dies here leaves the old file whole."""
    tmp = DATA.with_name(DATA.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("{")
        for i, (k, v) in enumerate(db.items()):
            f.write(("," if i else "") + "\n" + json.dumps(k, ensure_ascii=False) + ": " + json.dumps(v, ensure_ascii=False, indent=0))
        f.write("\n}" if db else "}")
    os.replace(tmp, DATA)


def main():
    sources = [dict(s, crypto=True) for s in json.loads((ROOT / "sources.json").read_text()) if s["name"] not in EXCLUDE]
    tech_file = ROOT / "sources_tech.json"
    taken = {(s["ats"], s["token"]) for s in sources} | {s["name"].lower() for s in sources}
    for s in (json.loads(tech_file.read_text()) if tech_file.exists() else []):
        if (s["ats"], s["token"]) not in taken and s["name"].lower() not in taken and s["name"] not in EXCLUDE_TECH:
            sources.append(dict(s, crypto=False)); taken |= {(s["ats"], s["token"]), s["name"].lower()}
    # Boards added on 14 Nov 2026, once the site moved to its own server and the 1 GB limit of GitHub Pages was gone
    # (sources_more.json, about 3,000 boards picked from sources_candidates.json: office and tech work, no agencies). Reading
    # them all every hour would not fit in the hour, so each run reads one share of them (HRN_ROTATE shares, 4 by default:
    # every board every 4 hours). A board resting this hour keeps its jobs exactly as they were. The same goes for the boards on the
    # other hiring systems (sources_ats.json, 15 Nov 2026) and the rest of the candidate list, added to sources_more.json that day.
    # Workday and SmartRecruiters boards (SLOW_ATS) take one share in twice as many (every 8 hours by default). live.py on our server
    # reads every board at least once an hour whatever this rotation does.
    resting = set()
    core_names = {s["name"] for s in sources}
    rot = max(1, int(os.environ.get("HRN_ROTATE") or 4))
    hour = datetime.datetime.now(datetime.timezone.utc).hour
    for f in ROTATING:
        for s in (json.loads((ROOT / f).read_text()) if (ROOT / f).exists() else []):
            if s.get("hold"): continue                     # verified, but waiting until the hourly build can take its jobs (ATS_REPORT.md)
            if (s["ats"], s["token"]) in taken or s["name"].lower() in taken or s["name"] in EXCLUDE_TECH: continue
            taken |= {(s["ats"], s["token"]), s["name"].lower()}
            r = rot * 2 if s["ats"] in SLOW_ATS else rot
            if (s.get("lifted") or "") >= FILL_SINCE or int(hashlib.md5(s["token"].encode()).hexdigest(), 16) % r == hour % r:
                sources.append(dict(s, crypto=False))
            else:
                resting.add(s["name"])
    is_crypto = {s["name"]: s["crypto"] for s in sources}
    # The boards read every hour stand first; the others in an order that changes every hour, so that the boards a run has no time
    # for are not always the same ones.
    import random
    hourly = {s["name"] for s in sources if s["name"] in core_names}
    rest = [s for s in sources if s["name"] not in hourly]
    random.Random(int(time.time() // 3600)).shuffle(rest)
    sources = [s for s in sources if s["name"] in hourly] + rest
    db = jobsdb.load(DATA) if DATA.exists() else {}      # one record at a time: the plain read needed 4x the 2 GB file (jobsdb.py)
    # the records of boards resting this run too, while they still hold their text; each once for every change of the rules (mend_stored)
    if (n_ := mend_many(db.values())): print("stored records mended: " + ", ".join(f"{k_} {x_:,}" for k_, x_ in sorted(n_.items(), key=lambda x: -x[1])))
    renamed = rename_records(db)
    if renamed: print(f"{renamed:,} records took their company's new name")
    used_slugs = {j["slug"] for j in db.values()}
    stats = {"new": 0, "closed": 0, "failed": [], "dropped": [], "emptied": [], "parsed": 0}

    def reuse(jid, h=None):
        """The record of a posting from the last run, ready to be stored again: when the feed says the same as then (h), or (no h)
        whatever changed, for a posting whose text could not be read this time (fetch_feed)."""
        old = db.get(jid)
        if not old or (h is not None and old.get("h") != h): return None
        rec = dict(old, _crypto=True)          # only the boards of sources.json are checked for crypto, and those are always parsed
        if h is None: mend_tags(rec)           # while it still holds its text
        mend_closes(rec); mend_hands(rec); mend_hybrid(rec)
        if (rec.get("posted") or "") < DESC_SINCE:
            if rec.get("desc"): rec.pop("mv", None)        # without its text the answers kept for such records have the word (mend_stored)
            rec["desc"] = ""
        elif h is None: mend_read(rec)         # kept whatever changed, so not parsed by today's rules: years and "Clinical trials" (23 Dec 2026)
        return rec
    # A run has a budget for reading (18 Nov 2026: with 184 boards filling, reading took 90 to 105 minutes, the run reached its limit while
    # building, and the site stayed at 287,730 jobs while 338,970 were already collected). After it no new board outside the hourly list is
    # started: such a board keeps its jobs as they are, like one resting this hour, and has its turn in a later run.
    t0 = time.time()
    stop_at, late = t0 + float(os.environ.get("HRN_COLLECT_MINUTES") or 40) * 60, set()
    # Workday (22 Dec 2026). From GitHub's addresses Workday refuses more than from our server, and the server reads it around the clock.
    # So here: a data centre that refused us WD_REFUSALS times is not asked again in this run, and no board is started while its data centre
    # is paused or shut (live.py does the same); such a board waits for a later run like one whose minutes ran out. Before, once a pause
    # outlasted WORKDAY_MINUTES, every later board of that data centre "failed" at once without a request, and when the second pass came
    # before the minutes ended it was asked again, and board_gone asked whether it exists, around the pace. A board our server read to
    # the end in the last WD_SERVER_HOURS is left to it: live_take brings that check and what it found and closed at the end of this run. Each
    # data centre starts at the gap the server found it allows rather than at net.WORKDAY's first one. A board whose list (about one request
    # per 20 of its open jobs) cannot be read before the minutes end at its data centre's gap is not started: a list cut short is thrown away
    # whole (fetch_feed), so every request for it would be lost.
    _net.WORKDAY.how["stop"] = WD_REFUSALS or None
    told = {}
    if WD_SERVER_HOURS > 0 or WD_SERVER_PACE:
        try:
            import live_take
            told = live_take.checks(json.loads((ROOT / "config.json").read_text())["base_url"].rstrip("/"))
        except Exception as ex:                                     # never a reason to stop the run: every board is then read here, as before
            print(f"our server's reading: not known this run ({type(ex).__name__}: {ex})")
    server_at = {str(c): float(a) for c, a in (told.get("read_ok") or {}).items() if isinstance(a, (int, float))}
    to_server = {s["name"] for s in sources if s["ats"] == "workday" and WD_SERVER_HOURS > 0 and os.environ.get("HRN_TAKE_LIVE", "1") != "0"
                 and server_at.get(s["name"], 0) >= time.time() - WD_SERVER_HOURS * 3600}
    for row in (told.get("pace") or []) if WD_SERVER_PACE else []:
        try: node_, gap_, at_ = str(row[0]).lower(), float(row[3]), float(row[4])
        except (TypeError, ValueError, IndexError): continue
        if at_ > time.time() - 2 * 86400:                          # only ever slower than net.WORKDAY's first gap, never quicker
            p_ = _net.WORKDAY.of(node_); p_.gap = min(p_.most, max(p_.gap, gap_))
    wd_jobs = defaultdict(int)                                      # each Workday board's open jobs: its list is about one request per 20
    for j_ in db.values():
        if j_.get("active") and str(j_.get("id") or "").startswith("workday-"): wd_jobs[j_.get("company")] += 1
    wd_wait = set()
    wd_node = lambda s: s["token"].split("/")[0].rsplit(".", 1)[-1].lower()
    _net.WORKDAY.deadline = time.monotonic() + WORKDAY_MINUTES * 60
    def read(s):
        wd = s["ats"] == "workday"
        if s["name"] not in hourly and time.time() > stop_at or wd and time.monotonic() > _net.WORKDAY.deadline:
            late.add(s["name"]); return s["name"], None
        if wd and s["name"] in to_server:
            late.add(s["name"]); return s["name"], None
        if wd and (_net.WORKDAY.shut(wd_node(s)) or WD_FIT and time.monotonic() + (wd_jobs.get(s["name"], 0) // 20 + 1) * _net.WORKDAY.of(wd_node(s)).gap > _net.WORKDAY.deadline):
            late.add(s["name"]); wd_wait.add(s["name"]); return s["name"], None
        got = fetch(s, None if s["crypto"] else reuse)
        if wd and got[1] is None and time.monotonic() > _net.WORKDAY.deadline: late.add(s["name"])       # its time ran out in the middle: not a failure
        elif wd and got[1] is None and _net.WORKDAY.shut(wd_node(s)): late.add(s["name"]); wd_wait.add(s["name"])     # its data centre refused us: not a failure either
        return got
    # Reading is waiting for answers, 32 boards at a time (20 before 15 Nov 2026); parsing a posting that changed is CPU work, done in
    # one worker process per CPU (parse). Before 15 Nov a run was mostly parsing, on one CPU, with every posting parsed every hour.
    global PARSE
    import multiprocessing
    PARSE = cf.ProcessPoolExecutor(int(os.environ.get("HRN_PARSERS") or os.cpu_count() or 2), mp_context=multiprocessing.get_context("spawn"))
    # Meanwhile the employers' own careers sites are asked about the jobs Workday tells us nothing of (own_sites.py, 23 Dec 2026); the answers go into
    # the database at the end of the run
    own_ = None
    if os.environ.get("HRN_OWN_SITES", "1") != "0":
        import own_sites
        own_ = cf.ThreadPoolExecutor(1).submit(own_sites.gather, db, TODAY)
    try:
        # Each hiring system with a limit (ATS_LIMIT) gets a pool of exactly that size. In one shared pool the workers stood waiting for the
        # busiest system's turn while the others had nothing to do. The pools make the gates in fetch() needless here.
        _gate.clear()
        groups = defaultdict(list)
        for s in sources: groups[s["ats"] if s["ats"] in ATS_LIMIT else ""].append(s)
        def run_group(item):
            ats, xs = item
            with cf.ThreadPoolExecutor(ATS_LIMIT.get(ats) or int(os.environ.get("HRN_WORKERS") or 72)) as ex:
                return list(ex.map(read, xs))
        with cf.ThreadPoolExecutor(len(groups) or 1) as ex:
            results = [r for rows in ex.map(run_group, groups.items()) for r in rows]
        # second, gentler pass for feeds that timed out or were rate-limited the first time
        by_name = {s["name"]: s for s in sources}
        retry = [by_name[name] for name, jobs in results if jobs is None and name not in late]
        if retry:
            with cf.ThreadPoolExecutor(3) as ex:
                again = dict(ex.map(read, retry))
            results = [(name, again.get(name) if jobs is None else jobs) for name, jobs in results]
    finally:
        PARSE.shutdown(); PARSE = None
    read_s = time.time() - t0
    not_en = sum(s.get("not_english", 0) for s in sources)
    seen_at = utc_now()                                     # when this run finished reading the feeds: the "first seen" time of every job that is new in it
    open_by_co = defaultdict(list)                          # the open jobs of each company, found once instead of once per board
    for jid, old in db.items():
        if old["active"] and not old.get("tg"): open_by_co[old["company"]].append(jid)       # a Telegram job is not closed by the company's own board
    results = guard_systems(results, sources, open_by_co, late, stats)
    for name, jobs in results:
        if name in late: continue                           # no time for it in this run: it stays as it was
        if jobs is None:
            stats["failed"].append(name); continue          # keep existing records untouched
        if is_crypto[name] and jobs and sum(j["_crypto"] for j in jobs) / len(jobs) < 0.3:
            stats["dropped"].append(name); continue          # same-name company that is not crypto
        seen = set()
        for j in jobs:
            j.pop("_crypto")
            j["crypto"] = is_crypto[name]
            if not j["title"] or not j["url"]: continue
            seen.add(j["id"])
            old = db.get(j["id"])
            if not old or old.get("h") != j.get("h"): stats["parsed"] += 1
            if old:
                j.update(slug=old["slug"], first_seen=old["first_seen"])
                if old.get("first_seen_at"): j["first_seen_at"] = old["first_seen_at"]      # jobs first seen before exact times were kept have none
                # the day the job's page last changed, for the sitemap's lastmod (build.py, 26 Nov 2026): the posting's text changed, or it opened again
                if ch_ := change_day(old, j): j["changed"] = ch_
                else: j.pop("changed", None)                  # a record stored again as it was carries the old one
                stats["altered"] = stats.get("altered", 0) + note_changes(old, j)
            else:
                base = f"{slugify(j['title'])}-{slugify(name)}"
                slug, i = base, 2
                while slug in used_slugs:
                    slug, i = f"{base}-{i}", i + 1
                used_slugs.add(slug)
                j.update(slug=slug, first_seen=TODAY, first_seen_at=seen_at, rv=RULES[:4])
                stats["new"] += 1
            # checked_at: when this run read the job on the employer's list; the job page shows it as "checked 12 minutes ago" and the
            # site's freshness figure counts it (build.FACTS; teardown 26 Nov 2026: "re-checked every hour" was never measured)
            j.update(last_seen=TODAY, checked_at=seen_at, active=True)
            j.pop("closed", None)
            db[j["id"]] = j
        gone = [db[jid] for jid in open_by_co.get(name, ()) if db[jid]["active"] and jid not in seen]
        if name in OVERFLOW: gone = []          # its list was longer than this reading covered (wd_list): a job not in it may well be open
        for old in gone:
            old.update(active=False, closed=TODAY); stats["closed"] += 1
        if not jobs and len(gone) >= 20:
            stats["emptied"].append(name)                   # the whole board went empty at once: often a move to another hiring system
    try:                                                    # boards whose hiring system says they no longer exist (close_gone)
        close_gone(db, sources, list(stats["failed"]), open_by_co, stats)
    except Exception as ex:                                 # never a reason to stop the hourly run: they stay as they were
        print(f"gone boards: not checked this run: {type(ex).__name__}: {ex}")
    known = {s["name"] for s in sources} | resting             # a company we no longer read cannot keep "open" jobs forever; one resting this hour can
    for old in db.values():
        if old["active"] and not old.get("direct") and not old.get("tg") and old["company"] not in known:
            old.update(active=False, closed=TODAY); stats["closed"] += 1
    DATA.parent.mkdir(exist_ok=True)
    direct_and_paid(db, used_slugs, {s["name"].lower() for s in sources}, stats)
    if os.environ.get("HRN_TAKE_LIVE", "1") != "0":              # what our server found and closed since the last run (live_take.py, 21 Dec 2026)
        try:
            import live_take
            base_ = json.loads((ROOT / "config.json").read_text())["base_url"].rstrip("/")
            # and the server's readings of whole boards as the last check of the jobs on them (live_take.confirm; HRN_TAKE_CHECKS=1). Off: on
            # Workday the server's "read to the end" is often its short check, which passes when one job came and another went (22 Dec 2026)
            live_take.take(db, used_slugs, known, {name for name, jobs in results if jobs is not None and name not in late}, stats,
                           live_take.asker(base_), TODAY, DESC_SINCE,
                           read_ok=(live_take.checks(base_).get("read_ok") or {}) if os.environ.get("HRN_TAKE_CHECKS", "0") == "1" else None)
        except Exception as ex:                                     # never a reason to stop the hourly run
            print(f"found by the server: not taken this run ({type(ex).__name__}: {ex})")
    if own_:                                                       # what the employers' own careers sites say of our Workday jobs (own_sites.py)
        try:
            _, shut_, new_ = own_sites.apply(db, own_.result(), TODAY, utc_now(), read={name for name, jobs in results if jobs is not None and name not in late and name not in OVERFLOW}, used=used_slugs)
            stats["closed"] += shut_; stats["new"] += new_
        except Exception as ex:                                     # never a reason to stop the hourly run
            print(f"employers' own sites: not asked this run ({type(ex).__name__}: {ex})")
    if os.environ.get("HRN_TELEGRAM", "1") != "0":                 # jobs from public Telegram job channels (telegram_jobs.py)
        try:
            import telegram_jobs
            telegram_jobs.collect(db, used_slugs, {s["name"].lower() for s in sources} | {n.lower() for n in resting}, stats,
                                  norm, slugify, excerpt, classify, level, etype, TODAY, utc_now())
        except Exception as ex:                                     # the channels never stop the hourly update
            print(f"telegram: skipped this run: {type(ex).__name__}: {ex}")
    if (n_ := mend_many(db.values())): print("records of this run mended: " + ", ".join(f"{k_} {x_:,}" for k_, x_ in sorted(n_.items(), key=lambda x: -x[1])))
    save_db(db)
    active = sum(j["active"] for j in db.values())
    print("Workday: " + ("; ".join(f"{n_} {a_:,} requests, {r_} refused, one every {g_} s at the end" for n_, a_, r_, g_ in _net.WORKDAY.state()) or "nothing asked")
          + f"; {len(to_server)} boards left to our server, {len(wd_wait)} for a later run (their data centre refused us, or their list would not be finished)")
    print(f"read {len(sources) - len(late)} boards in {read_s:.0f} s ({len(resting)} resting this hour, {len(late)} left for a later run); {stats['parsed']} postings parsed, the rest unchanged "
          f"since the last run; {not_en} left out as not in English")
    print(f"active {active}, archived {len(db) - active}, new {stats['new']}, closed {stats['closed']}, changes of pay, place, workplace or title noted: {stats.get('altered', 0)}")
    # what this run did, shown on the site's data status page
    (ROOT / "data" / "stats.json").write_text(json.dumps({"date": TODAY, "time": datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M UTC"), "sources": len(sources),
                                                          "failed": stats["failed"], "emptied": stats["emptied"], "down": stats.get("down", []), "gone": stats.get("gone", []),
                                                          "new": stats["new"], "closed": stats["closed"], "active": active}, ensure_ascii=False))
    print("failed:", ", ".join(stats["failed"]) or "-")
    print("boards that went empty (check whether the company moved its job board):", ", ".join(stats["emptied"]) or "-")
    print("dropped as not crypto:", ", ".join(stats["dropped"]) or "-")


if __name__ == "__main__":
    main()
# <<< not rules
