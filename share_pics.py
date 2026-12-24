"""The picture a page shows when its link is sent in a chat or posted (og:image).

Until 24 Dec 2026 every page of the site showed the same one, so a nurse's job, a resume template and "Jobs in India" looked alike in
WhatsApp, LinkedIn and Telegram. Now each field of work, each place and each part of the site has its own: assets/share/<name>.png,
1200x630, drawn by `python3 og.py --share` and committed. name() says which one a page takes, by its address alone (a job page by its
field), url() gives the address with the file's version: the networks keep a picture for weeks.
No figures and no "open now" on them: a picture stays in a chat after the job is gone.
"""
import hashlib
from pathlib import Path

DIR = Path(__file__).parent / "assets" / "share"
FROM = "Read from employers’ own careers pages. You apply on the employer’s site."

# field of work -> the headline ([[green]]) and kinds of work in it
FIELDS = {
    "engineering": ("Engineering [[jobs]]", ("Software engineer", "Electrical engineer", "Mechanical engineer", "DevOps engineer", "QA engineer")),
    "security": ("Security [[jobs]]", ("Security engineer", "SOC analyst", "Penetration tester", "Cloud security engineer", "Security compliance")),
    "product": ("Product [[jobs]]", ("Product manager", "Product owner", "Technical product manager", "Product analyst", "Product operations")),
    "design": ("Design [[jobs]]", ("Product designer", "UX designer", "Graphic designer", "Motion designer", "Art director")),
    "sales-bd": ("Sales [[jobs]]", ("Account executive", "Sales representative", "Business development", "Account manager", "Sales engineer")),
    "marketing": ("Marketing [[jobs]]", ("Marketing manager", "Social media manager", "Content writer", "Events manager", "Product marketing manager")),
    "support": ("Customer service [[jobs]]", ("Customer support", "Customer success manager", "Help desk technician", "Call center representative", "Technical support engineer")),
    "compliance-legal": ("Legal and compliance [[jobs]]", ("Compliance officer", "Legal counsel", "Paralegal", "Contract manager", "Regulatory affairs")),
    "finance": ("Finance [[jobs]]", ("Accountant", "Financial analyst", "Bookkeeper", "Internal auditor", "Actuary")),
    "people": ("HR and recruiting [[jobs]]", ("Recruiter", "HR generalist", "HR business partner", "Payroll specialist", "People operations")),
    "data-research": ("Data [[jobs]]", ("Data analyst", "Data scientist", "Data engineer", "Machine learning engineer", "Research scientist")),
    "operations": ("Operations [[jobs]]", ("Operations manager", "Project manager", "Administrative assistant", "Office manager", "Facilities manager")),
    "healthcare": ("Healthcare [[jobs]]", ("Registered nurse", "Medical assistant", "Nursing assistant", "Physical therapist", "Pharmacist")),
    "manufacturing": ("Trades and manufacturing [[jobs]]", ("Electrician", "Welder", "Machinist", "Maintenance technician", "HVAC technician")),
    "supply-chain": ("Logistics [[jobs]]", ("Warehouse associate", "Truck driver", "Forklift operator", "Logistics coordinator", "Dispatcher")),
    "retail": ("Retail and hospitality [[jobs]]", ("Store manager", "Cashier", "Barista", "Chef and cook", "Sales associate")),
    "education": ("Teaching [[jobs]]", ("Teacher", "Tutor", "Substitute teacher", "Childcare worker", "Instructional designer")),
    "consulting": ("Consulting [[jobs]]", ("Consultant", "Solutions architect", "Implementation specialist", "SAP consultant", "Engagement manager")),
}

# part of the site -> headline, the line under it, the name of the panel, its rows ("sheet" draws a resume or a letter instead)
PARTS = {
    "resume": ("Free resume [[builder]]", "Fill it in and download a PDF or Word file. No sign-up, no watermark.", "sheet", ("resume",)),
    "letter": ("Free cover [[letters]]", "Examples by job and a builder. Download a PDF or Word file, no sign-up.", "sheet", ("letter",)),
    "salaries": ("What jobs [[pay]]", "Counted from the pay employers write in their own postings.", "Compare pay", ("By job title", "By city and state", "By skill", "By employer", "By level")),
    "remote": ("Remote [[jobs]]", FROM, "Pick your list", ("Open to any country", "Remote by country", "Remote, entry level", "Remote, part-time", "Hybrid")),
    "starters": ("First jobs and [[internships]]", FROM, "Pick your list", ("Internships by season", "New grad jobs", "Entry-level jobs", "No experience needed", "Remote, entry level")),
    "hours": ("Jobs that fit [[your hours]]", FROM, "Pick your schedule", ("Night shift", "Weekends", "Evenings", "Monday to Friday", "Part-time")),
    "visa": ("Jobs with [[visa sponsorship]]", FROM, "Pick your list", ("Postings that offer sponsorship", "Employers that file for H-1B", "Help with relocation", "Jobs by country")),
    "perks": ("Jobs by [[benefits]]", FROM, "Pick what matters", ("4-day week", "Visa sponsorship", "No degree required", "Help with relocation", "Tuition help")),
    "companies": ("See who is [[hiring]]", "Every open job of a company, read from its own careers page.", "On a company’s page", ("Open jobs", "Typical pay", "Places it hires in", "How long its jobs stay open", "Follow new jobs")),
    "interview": ("Interview [[questions]]", "What each job asks, with notes on how to answer.", "Get ready", ("Questions by job", "Skills employers name", "Questions to ask back", "Practice out loud")),
    "help": ("Free job search [[tools]]", "No sign-up needed.", "Try one", ("Match a resume to a job", "Check a job posting", "Track applications", "Hourly to salary", "Skill tests")),
    "employers": ("For [[employers]]", "Reach people who apply on your own careers page.", "What you can do", ("Post a job", "Claim your company page", "Job description templates", "What others pay", "How to hire, by job")),
    "data": ("The job market, [[measured]]", "Counted from employers’ own careers pages.", "What we count", ("How long jobs stay open", "Ghost jobs", "Pay in postings", "Remote share", "Who is hiring")),
    "skills": ("Jobs by [[skill]]", FROM, "On each page", ("Open jobs that ask for it", "What they pay", "Skills asked with it", "Who hires for it")),
    "certs": ("Jobs by [[certification]]", FROM, "On each page", ("Open jobs that name it", "What they pay", "Kinds of work that ask for it", "Who hires for it")),
    "crypto": ("Crypto and web3 [[jobs]]", FROM, "Kinds of work", ("Blockchain engineer", "Smart contract engineer", "Compliance", "Marketing and community", "Remote")),
    "jobs": ("Search [[open jobs]]", FROM, "Search your way", ("By title, skill or company", "By city or country", "With the pay stated", "Remote or hybrid", "New in the last 24 hours")),
}
PLACE_ROWS = ("New this week", "Remote and hybrid", "With the pay stated", "Entry level and internships", "By company and skill")

# first part of the address -> picture
AT = {}
for name_, firsts_ in {
    "resume": "resume resume-templates resume-words cv-examples free-resume-builders",
    "letter": "cover-letter cover-letter-examples resignation-letters",
    "salaries": "salaries salary jobs-that-pay with-salary",
    "remote": "remote work-from-home work-from-anywhere how-many-jobs-are-remote hybrid",
    "starters": "internships new-grad entry-level no-experience-jobs",
    "hours": "night-shift weekend evening-jobs flexible-schedule-jobs 12-hour-shift-jobs monday-to-friday-jobs part-time part-time-jobs-near-me full-time-jobs-near-me prn-jobs temporary summer weekly-pay-jobs daily-pay-jobs",
    "visa": "h1b-jobs relocate", "perks": "perks",
    "companies": "companies startup-jobs nonprofit-jobs government-jobs status",
    "interview": "interview-questions interview-help",
    "help": "tools skill-tests guides how-to-become glossary jobs-for help compare",
    "employers": "post-a-job employers how-to-hire job-descriptions job-posting-sites pricing widgets",
    "data": "insights reports data ghost-jobs how-long-job-postings-stay-open open-hiring-index how-many-jobs press api",
    "skills": "skills", "certs": "certifications", "crypto": "crypto",
    "jobs": "jobs jobs-near-me hiring-immediately sign-on-bonus-jobs fair-chance-jobs senior-jobs lead-jobs executive-jobs contract",
}.items():
    for f_ in firsts_.split(): AT[f_] = name_
AT_TOOLS = (("tools/resume", "resume"), ("tools/ats", "resume"), ("tools/cover-letter", "letter"), ("tools/resignation", "letter"), ("tools/salary", "salaries"), ("tools/hourly", "salaries"),
            ("tools/job-description", "employers"), ("perks/visa", "visa"), ("perks/relocation", "visa"), ("resume/examples", "resume"))
ROLE = {}                 # kind of work -> its field, filled by the build (most of its open jobs)


def name(path, cat=""):
    """The picture's name for one address of the site, "" for the general one (og.jpg)."""
    first, _, rest = path.partition("/")
    second = rest.split("/", 1)[0]
    if first == "job": n = cat
    elif first == "roles": n = ROLE.get(second, "") if second else "jobs"
    elif first in ("jobs", "categories", "crypto") and second in FIELDS: n = second
    elif first == "locations" and second: n = "in-" + second
    else: n = next((v for k, v in AT_TOOLS if path.startswith(k)), "") or AT.get(first, "")
    return n if n in HAVE else ""


def have():
    try: return {f.stem: hashlib.md5(f.read_bytes()).hexdigest()[:6] for f in sorted(DIR.glob("*.png"))}
    except OSError: return {}


HAVE = have()


def url(path, full, general, cat="", n=""):
    n = n or name(path, cat)
    return f"{full}/share/{n}.png?v={HAVE[n]}" if n else general


if __name__ == "__main__":
    print(len(HAVE), "pictures,", sum(f.stat().st_size for f in DIR.glob("*.png")) // 1024, "KB")
    missing = [n for n in (*FIELDS, *PARTS) if n not in HAVE]
    if missing: raise SystemExit(f"not drawn: {missing} (python3 og.py --share)")
    ROLE["nurse"] = "healthcare"
    for path, cat, want in (("job/x-1/", "healthcare", "healthcare"), ("job/x-1/", "other", ""), ("roles/nurse/dallas/", "", "healthcare"), ("roles/unknown/", "", ""), ("locations/india/", "", "in-india"),
                            ("locations/india/engineering/", "", "in-india"), ("locations/", "", ""), ("", "", ""), ("resume/examples/nurse/", "", "resume"), ("tools/cover-letter-generator/", "", "letter"),
                            ("perks/visa-sponsorship/", "", "visa"), ("perks/4-day-week/", "", "perks"), ("jobs/engineering/", "", "engineering"), ("jobs/", "", "jobs"), ("about/", "", "")):
        assert name(path, cat) == want, (path, cat, name(path, cat))
    print("ok")
