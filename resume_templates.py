"""The resume templates of the builder, for /resume-templates/ and /resume-templates/<id>/ (27 Nov 2026).

The owner asked to take what CVMaker does well (its /resume-templates/ page brings most of its US search visits: "resume templates",
"free resume templates", "simple / professional / modern resume template", "cv template"). Our edge, said plainly on every page: the PDF
and the Word file are free, with no account; CVMaker charges for the download.

TEMPLATES: one entry per template of assets/resume.js (TPL_NAMES, same ids and order). The look itself is assets/resume.css; build.py
draws each template filled with its own invented person (PEOPLE) through sheet_html(), which writes the same markup as resume.js
sheetHtml(), so the gallery shows exactly what the builder makes. Nothing here is counted or measured: no view counts, no "most popular"
badges (we do not count views), no hiring claims.

Fields: id, name, title (the search phrase the page answers, for its <title> and H1), line (one line, as in the builder), about (two or
three sentences on what the template is for), level (entry, mid, senior: who it suits), style (simple, modern, classic, colour),
font, colour (the template's own), order (the sections in the order the page shows them), ats (what to know for screening software),
suits (kinds of work, each with the role slug of one of our resume examples where we have one), person (a key of PEOPLE), qa (two
questions of its own, on top of the ones every template page answers).
"""
import html

LEVELS = (("entry", "Student or first job"), ("mid", "Experienced"), ("senior", "Senior or manager"))
STYLES = (("simple", "Simple"), ("modern", "Modern"), ("classic", "Classic serif"), ("colour", "With colour"))
STD_ORDER = "Summary, experience, projects, education, certifications, skills, languages"

TEMPLATES = [
    dict(id="classic", name="Classic", title="Classic resume template", line="Serif text, calm headings, for any field",
         about="The traditional resume: a serif body that reads like a printed letter, sans-serif headings with a thin rule, dates on the right. It fits almost any job and any employer, from a bank to a school.",
         level=("mid", "senior"), style=("classic",), font="Georgia for the text, Inter for the name and headings", colour="Black (you can pick another)",
         order=STD_ORDER, ats="Plain text in one column with headings an applicant tracking system expects (Summary, Experience, Education, Skills). The rule under a heading is a border, not a picture.",
         suits=[("Project management", "project-manager"), ("Operations", "operations-manager"), ("Finance and accounting", "senior-accountant"), ("Office and administration", "office-manager")],
         person="thomas", qa=[("Is a classic resume template still a good choice?", "Yes. Recruiters read a classic layout without effort, and screening software reads its one column of text cleanly. What makes a resume stand out is the results in it, not the design.")]),
    dict(id="modern", name="Modern", title="Modern resume template", line="Clean sans-serif, a bar on each heading",
         about="A clean sans-serif page with a short bar beside each heading instead of a rule underneath. It looks current without columns, icons or photos, so it stays readable for screening software.",
         level=("entry", "mid"), style=("modern",), font="Inter throughout", colour="Black bars (you can pick another colour)",
         order=STD_ORDER, ats="One column of real text; the bar beside each heading is a border, so the heading text stays a plain word the software can find.",
         suits=[("Data and analytics", "data-analyst"), ("Marketing", "marketing-manager"), ("Software and IT", "software-engineer"), ("Customer success", "customer-success-manager")],
         person="ethan", qa=[("What makes a resume template look modern?", "A sans-serif font, more white space, fewer lines and one accent at most. Two-column layouts with skill bars and icons look modern too, but screening software often reads them out of order, so this template keeps one column.")]),
    dict(id="simple", name="Simple", title="Simple resume template", line="The plainest page: Arial, bold headings, no lines",
         about="Nothing but the text: Arial, bold headings, no lines, no colour. It is the safest choice for any applicant tracking system and for a job where the resume is printed or faxed, and it never looks out of place.",
         level=("entry", "mid", "senior"), style=("simple",), font="Arial throughout", colour="None (you can colour the headings)",
         order=STD_ORDER, ats="As plain as a resume gets: one font, one column, headings in bold. It is close to the plain-text version many application forms ask you to paste.",
         suits=[("Healthcare support", "nursing"), ("Retail and service", "retail-sales-associate"), ("Warehouse and logistics", "warehouse-associate"), ("Administration", "executive-assistant")],
         person="maria", qa=[("What is the simplest resume format?", "One column with your name and contact line at the top, then your experience in reverse order with a few results each, your education and your skills. This template is exactly that, in Arial with bold headings.")]),
    dict(id="professional", name="Professional", title="Professional resume template", line="Serif, small capitals, a rule under the header",
         about="A formal page for finance, law, consulting and other fields where a resume is expected to look like a document: a serif name in a dark slate colour, a rule under the header, headings in small capitals.",
         level=("mid", "senior"), style=("classic", "colour"), font="Georgia for the name, the headings and the text", colour="Dark slate (you can pick another)",
         order=STD_ORDER, ats="Small capitals are a font style of ordinary letters, so the software reads “Experience” as the word it is. One column, real text.",
         suits=[("Accounting", "senior-accountant"), ("Finance", "financial-analyst"), ("Legal", "paralegal"), ("Consulting", "technology-consultant")],
         person="priya", qa=[("What does a professional resume template look like?", "One column, a serif or plain sans-serif font, the name and contact details at the top, consistent dates on the right and no photo, graphics or skill bars. The look says careful; the results under each job do the rest.")]),
    dict(id="compact", name="Compact", title="One-page resume template", line="Smaller type that fits more on one page",
         about="Smaller type and tighter spacing, so three jobs, a summary and a full skills line still fit on one page. Use it when the content is right but runs a few lines over.",
         level=("mid", "senior"), style=("simple", "modern"), font="Inter at 12.5 px (about 9.5 pt)", colour="Black (you can pick another)",
         order=STD_ORDER, ats="The same single column as the others, only smaller. Keep the text size at 9.5 pt or more so a recruiter can read it printed.",
         suits=[("Customer success", "customer-success-manager"), ("Sales", "account-executive"), ("Operations", "operations-analyst"), ("IT support", "it-support")],
         person="morgan", qa=[("How do I fit my resume on one page?", "Cut each older job to its one or two strongest results, drop the objective line, keep the skills to one line and use this template's smaller type. The builder shows the page count as you type, so you can see when it fits.")]),
    dict(id="executive", name="Executive", title="Executive resume template", line="Centred name and headings, for senior roles",
         about="A centred serif name and centred headings with a rule above each, for directors, vice presidents and other senior roles. It reads as calm and confident, and leaves room for a two-page career.",
         level=("senior",), style=("classic",), font="Georgia for the name, Inter for the headings", colour="Black (you can pick another)",
         order=STD_ORDER, ats="Centring changes where the text sits, not how it is read: the order of the words stays the same, so screening software reads it as it reads the others.",
         suits=[("Operations leadership", "operations-manager"), ("Sales leadership", "vp-sales"), ("Engineering leadership", "vp-engineering"), ("General management", "general-manager")],
         person="catherine", qa=[("Should an executive resume be two pages?", "Often, yes: fifteen or more years of senior work rarely fit on one page with results. Put the strongest results on the first page, keep roles older than about fifteen years to a line each, and stop at two pages.")]),
    dict(id="student", name="Student", title="Student resume template", line="Education and projects first, for a first job",
         about="For students, school leavers and anyone looking for a first job: education comes first, then projects, then any work, so the page leads with what you have. It suits a high school, college or internship resume.",
         level=("entry",), style=("modern", "colour"), font="Inter throughout", colour="Blue headings (you can pick another)",
         order="Summary, education, projects, experience, skills, certifications, languages", ats="The usual section names in a different order: screening software reads each section by its heading, so putting Education first changes nothing for it.",
         suits=[("Internships", "intern"), ("Summer internships", "summer-intern"), ("Engineering internships", "engineering-intern"), ("Retail and first jobs", "retail-sales-associate")],
         person="jamie", qa=[("What should a student put on a resume with no work experience?", "School and the grades or honours worth naming, projects (class, personal or volunteer) with what came of them, clubs and teams, part-time or summer work of any kind, and skills. This template puts education and projects first for that reason.")]),
    dict(id="creative", name="Creative", title="Creative resume template", line="A coloured header band, the rest plain",
         about="A coloured band across the top with your name in white, and a plain page under it. It gives designers, marketers and content people some personality without the columns and graphics that confuse screening software.",
         level=("entry", "mid"), style=("modern", "colour"), font="Inter throughout", colour="Deep teal band (you can pick another)",
         order=STD_ORDER, ats="The band is a background colour behind ordinary text: the name and contact details stay text that the software reads. Avoid putting your contact details in a picture or a page header, where some systems do not look.",
         suits=[("Graphic design", "graphic-designer"), ("Content and writing", "content-writer"), ("Social media", "social-media"), ("Brand marketing", "brand-marketing")],
         person="daniel", qa=[("Are creative resume templates ATS-friendly?", "Many are not: two columns, icons, skill bars and text in pictures can come out scrambled or empty. A creative template can still be safe if the design is colour and type on one column of real text, as this one is.")]),
    dict(id="elegant", name="Elegant", title="Elegant resume template", line="Serif throughout, centred, thin rules",
         about="Serif type throughout, a name in spaced capitals and headings between two thin rules. It suits law, hospitality, education and other fields where a resume is read closely and a refined look helps.",
         level=("mid", "senior"), style=("classic",), font="Georgia throughout", colour="Dark grey (you can pick another)",
         order=STD_ORDER, ats="The thin rules are borders drawn by the page, not characters or pictures, so the headings stay plain words.",
         suits=[("Legal", "paralegal"), ("Hospitality", "hospitality"), ("Education", "education"), ("Executive support", "executive-assistant")],
         person="sophie", qa=[("Which font looks most elegant on a resume?", "A classic serif such as Georgia, Garamond or Times New Roman at 10.5 to 12 pt. This template uses Georgia, which every computer has, so the PDF and the Word file look the same everywhere.")]),
    dict(id="bold", name="Bold", title="Bold resume template", line="A large name and heavy headings",
         about="A large, heavy name and short thick underlines under the headings: a confident page for sales, business development and other jobs where presence counts.",
         level=("entry", "mid"), style=("modern",), font="Inter in heavy weights", colour="Black, with black underlines (you can pick a colour)",
         order=STD_ORDER, ats="Heavy weights are the same letters, only thicker. One column, standard headings.",
         suits=[("Sales", "sales-representative"), ("Account management", "account-manager"), ("Business development", "business-development"), ("Recruiting", "recruiter")],
         person="marcus", qa=[("Is it good to have a bold name at the top of a resume?", "Yes: the name is the one thing a recruiter should remember, and a larger name makes the top third of the page easy to scan. Keep the contact line plain and right under it.")]),
    dict(id="fresh", name="Fresh", title="Colorful resume template", line="Teal headings on a light band",
         about="Teal headings on a light tinted band, and the name in the same colour. It is the most colourful of the templates and still one column, for healthcare, education, nonprofit and service jobs.",
         level=("entry", "mid"), style=("modern", "colour"), font="Inter throughout", colour="Teal (you can pick another)",
         order=STD_ORDER, ats="The tint is a background behind the heading text, which stays text. Colour is fine for screening software; it is the layout (columns, tables, pictures) that causes problems.",
         suits=[("Nursing", "nursing"), ("Healthcare", "healthcare"), ("Nonprofit", "nonprofit"), ("Customer support", "customer-support")],
         person="aisha", qa=[("Can a resume have colour?", "Yes. One accent colour on the name and the headings is safe for screening software and prints well in grey. Keep the text itself black and avoid light colours that disappear on paper.")]),
    dict(id="heritage", name="Heritage", title="Serif resume template", line="Burgundy and serif, a double rule",
         about="A burgundy serif name, an italic headline and a double rule under each heading: a traditional page with some warmth, for teachers, librarians, writers and academic staff.",
         level=("mid", "senior"), style=("classic", "colour"), font="Georgia throughout", colour="Burgundy (you can pick another)",
         order=STD_ORDER, ats="The double rule is a border style; the italic headline is plain text in italics. Both are read like any other text.",
         suits=[("Teaching", "education"), ("Writing and editing", "content-writer"), ("Training", "corporate-trainer"), ("Communications", "communications")],
         person="eleanor", qa=[("Is a serif font good for a resume?", "Yes. Serif fonts such as Georgia read well on paper and look traditional; sans-serif fonts look more current on screen. Either is fine for screening software, as long as it is a common font.")]),
    dict(id="developer", name="Developer", title="Software developer resume template", line="Monospace type, for engineers",
         about="Monospace type and headings written like Markdown (## Experience): a page that looks at home in engineering, with the same plain structure recruiters and screening software expect.",
         level=("entry", "mid", "senior"), style=("modern",), font="JetBrains Mono throughout", colour="Black (you can pick another)",
         order=STD_ORDER, ats="The “## ” before each heading is drawn by the page, not typed, so the heading reads as “Experience”. Monospace type runs wider: keep bullets short.",
         suits=[("Software engineering", "software-engineer"), ("Backend", "backend-engineer"), ("DevOps", "devops-engineer"), ("Data engineering", "data-engineer")],
         person="ravi", qa=[("What should a software engineer resume include?", "Your stack in the skills line, a link to your code (GitHub or a portfolio), and under each job two to four results with numbers: latency cut, users served, incidents reduced, releases per week. Projects matter if you are early in your career.")]),
    dict(id="timeline", name="Timeline", title="Chronological resume template", line="Dates and time in each job on the left",
         about="A reverse-chronological resume with the dates in a column on the left and the time in each job counted for you (2 yrs 4 mos), and the total at the top of Experience. It makes a steady record easy to see.",
         level=("mid", "senior"), style=("modern",), font="Inter throughout", colour="Grey headings (you can pick a colour)",
         order=STD_ORDER, ats="The dates sit beside each job in the same text flow, date first, as many application forms list them. In the Word file they are a simple two-cell row.",
         suits=[("Warehouse and logistics", "warehouse-associate"), ("Manufacturing", "production-supervisor"), ("Trades", "maintenance-technician"), ("Supply chain", "supply-chain")],
         person="lucas", qa=[("What is a chronological resume?", "A resume that lists your jobs from the most recent back, each with its dates. It is the format recruiters expect and the one screening software reads best; this template adds the time in each job beside the dates.")]),
    dict(id="minimal", name="Minimal", title="Minimalist resume template", line="Light lines and space, for design and product",
         about="Light grey lines, generous margins between sections and a quiet grey for the headings. A minimalist page for product, design and research roles, where the resume itself is judged as a piece of design.",
         level=("mid", "senior"), style=("simple", "modern"), font="Inter throughout", colour="Grey (you can pick a colour)",
         order=STD_ORDER, ats="Minimal design is the friendliest kind for screening software: one column, plain headings, nothing to misread.",
         suits=[("Product design", "product-designer"), ("UX research", "ux-researcher"), ("Product management", "product-manager"), ("UX design", "ux-designer")],
         person="daniel2", qa=[("What is a minimalist resume?", "A resume with one font, plenty of space, few lines and no graphics, so the content carries it. It suits design and product roles, and it is also among the safest layouts for screening software.")]),
    dict(id="accent", name="Accent", title="Business resume template", line="Navy name and headings, for sales and business",
         about="A navy name, navy headings and job titles: a business-like page with one colour, for sales, account management, business and finance roles.",
         level=("mid", "senior"), style=("modern", "colour"), font="Inter throughout", colour="Navy (you can pick another)",
         order=STD_ORDER, ats="One colour on ordinary text; the layout is the plain single column screening software reads cleanly.",
         suits=[("Sales management", "sales-manager"), ("Account executive", "account-executive"), ("Business analysis", "business-analyst"), ("Finance", "finance-manager")],
         person="hannah", qa=[("What colour is best for a business resume?", "Navy, dark grey or another dark, quiet colour on the name and the headings, with the text in black. Dark colours read well on screen and print clearly in grey.")]),
    # three more (17 Dec 2026): the traditional education-first page, the combination (skills-first) resume and a plain Arial page
    dict(id="traditional", name="Traditional", title="Traditional resume template", line="Times New Roman, centred name, education first",
         about="The format university career offices teach: Times New Roman, a centred name, headings in capitals over a full rule and education at the top. It suits recent graduates, graduate-school applicants and fields such as law, finance, policy and research, where the degree is read first.",
         level=("entry", "mid"), style=("classic", "simple"), font="Times New Roman throughout", colour="Black (you can colour the rules and headings)",
         order="Summary, education, experience, projects, certifications, skills, languages",
         ats="One column of real text in a font every computer has. Education comes first, but each section keeps its standard heading, so screening software files it in the right place.",
         suits=[("Policy and research", "research-analyst"), ("Finance", "financial-analyst"), ("Consulting", "technology-consultant"), ("Legal", "paralegal")],
         person="grace", qa=[("Should education go first on a resume?", "Yes when it is your strongest qualification: you graduated in the last two or three years, the degree is required for the job, or you are applying to graduate school. After a few years of work, experience usually goes first; switch to another template then and nothing you wrote is lost.")]),
    dict(id="hybrid", name="Skills first", title="Combination resume template", line="Skills under the summary, for a career change",
         about="A combination (hybrid) resume: the skills come right under the summary, before the jobs, so a reader sees what you can do before where you did it. It suits a career change, a return to work after a gap, and jobs where a list of tools or licences is checked first.",
         level=("entry", "mid"), style=("modern", "colour"), font="Inter throughout", colour="Slate (you can pick another)",
         order="Summary, skills, experience, projects, certifications, education, languages",
         ats="Still a reverse-chronological list of jobs with dates, which screening software and recruiters expect; only the skills move up. A purely functional resume without dates is the one that reads badly, and this is not that.",
         suits=[("Instructional design", "instructional-designer"), ("Recruiting", "recruiter"), ("Human resources", "human-resources"), ("Product management", "product-manager")],
         person="omar", qa=[("What is a combination resume?", "A resume that leads with a skills section and then lists your jobs in reverse order with dates, as a chronological resume does. It shows transferable skills first without hiding your history, which is why recruiters accept it more readily than a functional resume.")]),
    dict(id="clean", name="Clean", title="ATS resume template", line="Arial, headings in capitals over a full rule",
         about="A plain Arial page with headings in capitals over a full grey rule and the dates in grey: as safe for screening software as a resume gets, with a little more structure than Simple. It suits office, operations and support jobs and any application through a large company's careers site.",
         level=("entry", "mid", "senior"), style=("simple",), font="Arial throughout", colour="Black with grey rules (you can colour the headings)",
         order=STD_ORDER,
         ats="Arial, one column, standard headings, no tables, icons or text boxes: the layout applicant tracking systems parse most reliably. The rules are borders drawn by the page, not characters.",
         suits=[("Office and administration", "office-manager"), ("Operations", "operations-analyst"), ("Logistics", "logistics-coordinator"), ("Executive support", "executive-assistant")],
         person="lena", qa=[("What is the best resume format for ATS?", "Reverse-chronological, one column, standard headings (Summary, Experience, Education, Skills), a common font such as Arial, and a Word file or a PDF of real text. Use the words of the posting for skills you really have; the template can only keep the text readable.")]),
    dict(id="harvard", name="Harvard", title="Harvard resume template", line="Garamond-style serif, name in capitals, education first",
         about="The one-page format career offices at business and law schools hand out: the name in spaced capitals, a serif throughout, education at the top with the GPA, then experience and leadership. It suits students and graduates applying to consulting, banking and law.",
         level=("entry", "mid"), style=("classic",), font="Garamond where the computer has it, else Times New Roman", colour="Black",
         order="Summary, education, experience, leadership and projects, certifications, skills, interests",
         ats="One column of real text with standard headings; the capitals of the name are a style, so screening software still reads the name as typed.",
         suits=[("Consulting", "business-analyst"), ("Investment banking and finance", "financial-analyst"), ("Law school and legal", None), ("Graduate school applications", None)],
         person="henry", qa=[("What is the Harvard resume format?", "A one-page resume in a serif font with the name centred at the top, education first (school, degree, GPA, honours), then experience with short results, then leadership and activities, and last a line of skills and interests. Career offices of many universities teach it because recruiters in consulting, banking and law read it quickly.")]),
    dict(id="basic", name="Basic", title="Basic resume template", line="Times New Roman, bold headings, nothing else",
         about="A basic resume in Times New Roman with bold headings and no lines or colour: the format most people picture when they hear the word resume. It fits office, retail, warehouse and service jobs, and any form that asks for a plain document.",
         level=("entry", "mid"), style=("simple", "classic"), font="Times New Roman throughout", colour="None",
         order=STD_ORDER, ats="The plainest serif page: one column, one font, headings as bold words. It survives being pasted into an online form.",
         suits=[("Administration", "executive-assistant"), ("Retail and service", "retail"), ("Customer support", "customer-support"), ("Warehouse and logistics", "logistics-transport")],
         person="lauren", qa=[("What should a basic resume include?", "Your name and contact line, a two-line summary, your jobs with the dates and a few results each, your education and a line of skills. That is all an employer needs to decide on an interview.")]),
    dict(id="highschool", name="High school", title="High school resume template", line="Friendly sans-serif, school and activities up front",
         about="A resume for a high school student's first job, internship or college application: school and GPA first, then part-time work, volunteering, clubs and skills. It looks fresh without looking childish.",
         level=("entry",), style=("modern", "colour"), font="Inter throughout", colour="Green headings (you can pick another)",
         order="Summary, education, experience, activities and projects, skills, certifications, interests, languages",
         ats="One column and plain headings; clubs and volunteering sit under ordinary section names, so any form reads them.",
         suits=[("Retail and grocery", "retail"), ("Restaurants and cafes", None), ("Tutoring and childcare", None), ("Summer jobs", "intern")],
         person="ava", qa=[("What do I put on a resume with no work experience?", "Your school and GPA if it is good, volunteering, clubs and sports with what you did in them, school projects, and skills such as languages and software. Babysitting, mowing lawns or helping in a family business count as experience too: write what you did and for how long.")]),
    dict(id="federal", name="Federal", title="Federal resume template", line="Plain Times New Roman, for USAJOBS applications",
         about="A plain resume for US government jobs, where a resume carries more detail than a private one: the grade and series of each job, the hours a week and the results in full sentences. Times New Roman, bold headings, nothing that a reviewer must work around.",
         level=("mid", "senior"), style=("simple", "classic"), font="Times New Roman throughout", colour="None",
         order="Summary, experience, education, certifications, skills, projects, languages, interests",
         ats="Plain text in one column. Federal reviewers check that each job shows the dates, the hours a week and the duties the announcement asks for, so write them in the text of the job.",
         suits=[("Program and management analysis", "program-manager"), ("Policy and research", "research-analyst"), ("Finance and budget", "financial-analyst"), ("Human resources", "human-resources")],
         person="denise", qa=[("How is a federal resume different from a private one?", "It is longer and more exact. Each job shows the start and end month, the hours a week and, for government jobs, the series and grade, and the duties are written so a reviewer can match them to the announcement. Read each announcement: it says what the resume must show and how long it may be.")]),
    dict(id="functional", name="Functional", title="Functional resume template", line="Skills and results first, jobs after, for a career change",
         about="A skills-based resume: under the summary come your key skills and the results that prove them, grouped by kind of work, and the list of jobs follows in short. It suits a career change, a return to work or a career with gaps.",
         level=("mid",), style=("modern", "colour"), font="Inter throughout", colour="Purple headings (you can pick another)",
         order="Summary, skills, key results by kind of work, experience, education, certifications, languages, interests",
         ats="Screening software still finds the jobs, because they are listed with dates under Experience; keep them there even if short.",
         suits=[("Moving into human resources", "human-resources"), ("Moving into project work", "project-manager"), ("Returning after a break", None), ("Customer support", "customer-support")],
         person="jordan", qa=[("When should I use a functional resume?", "When your past job titles hide what you can do: a career change, a long break or many short jobs. Put the skills the new job asks for at the top with real results under each, and still list your jobs with dates below, because recruiters and screening software look for them.")]),
    dict(id="academic", name="Academic CV", title="Academic CV template", line="Georgia serif, education and research first",
         about="An academic CV for research and teaching positions, graduate school and fellowships: education first, then research and publications, teaching, grants and skills. A Georgia serif with small-capital headings keeps a long record easy to scan.",
         level=("entry", "mid", "senior"), style=("classic",), font="Georgia throughout", colour="Black",
         order="Summary, education, research and publications, experience and teaching, grants and certifications, skills, languages, interests",
         ats="Universities often read CVs as PDFs; one column of real text keeps them searchable. Put each publication as a project with its link.",
         suits=[("Research science", "research-scientist"), ("Clinical research", "clinical-research"), ("Life sciences", "life-sciences"), ("Graduate school applications", None)],
         person="elena", qa=[("What is the difference between an academic CV and a resume?", "A resume is short and picks what fits one job. An academic CV is a full record: every degree, publication, talk, grant and course taught, so it grows over a career and can run to several pages. Put education and research first, because that is what a committee reads first.")]),
    dict(id="entry", name="Entry level", title="Entry-level resume template", line="A blue accent on the header, education next to an internship",
         about="For a first full-time job after school or college: the summary, then education, then an internship and part-time work with real results, then projects and skills. A blue accent beside the header gives it a little life.",
         level=("entry",), style=("modern", "colour"), font="Inter throughout", colour="Blue (you can pick another)",
         order="Summary, education, experience, projects, skills, certifications, languages, interests",
         ats="One column of real text; the bar beside the header is a border, so the name and contact line stay plain text.",
         suits=[("Marketing", "marketing-manager"), ("Sales", "sales-representative"), ("Customer success", "customer-success-manager"), ("Operations", "business-operations")],
         person="malik", qa=[("How long should an entry-level resume be?", "One page. A summary of two lines, your degree, an internship or part-time job with two or three results each, a class or personal project and one line of skills fill it well.")]),
    dict(id="internship", name="Internship", title="Internship resume template", line="An orange rule under the header, school and projects first",
         about="A student's resume for an internship: school, GPA and expected graduation first, then projects and clubs that show the skills of the field, then part-time work. It is the order a recruiter reading a hundred student resumes wants.",
         level=("entry",), style=("modern", "colour"), font="Inter throughout", colour="Orange (you can pick another)",
         order="Summary, education, projects, experience, skills, certifications, languages, interests",
         ats="One column with standard headings; write the expected graduation date in the education line, which screening forms often ask for.",
         suits=[("Finance internships", "financial-analyst"), ("Software internships", "software-engineer"), ("Marketing internships", "growth-marketing"), ("Any internship", "intern")],
         person="chloe", qa=[("What should an internship resume include?", "Your school, degree, GPA if it is 3.5 or more and expected graduation, then two or three projects, clubs or competitions with results, then any job, even part-time, and the skills and languages the posting asks for.")]),
    dict(id="veteran", name="Veteran", title="Military to civilian resume template", line="Navy headings, skills first, military work in civilian words",
         about="A resume for a move from the military to a civilian job: a summary in plain words, the key skills right under it, then each military role with its results translated into the terms employers use. Navy headings and a strong name line keep it formal.",
         level=("mid", "senior"), style=("classic", "colour"), font="Arial throughout", colour="Navy (you can pick another)",
         order="Summary, skills, experience, certifications, education, projects, languages, interests",
         ats="Write the civilian job title the posting uses in the summary and keep ranks in brackets after the role, so the software matches the words the employer searches.",
         suits=[("Logistics and supply chain", "supply-chain"), ("Operations management", "operations-manager"), ("Security", "security-analyst"), ("Project management", "project-manager")],
         person="darnell", qa=[("How do I translate military experience for a civilian resume?", "Name what you did in civilian words: a squad leader led a team of 9, a supply sergeant ran inventory worth $45M. Give numbers for people, money and equipment, drop the acronyms, and put the civilian job title you want in the summary.")]),
    dict(id="cv", name="UK CV", title="CV template", line="Arial, grey heading bands, A4 and a personal statement",
         about="A CV in the British style: a personal statement at the top, then experience, education and skills, on A4 paper with no photo, date of birth or marital status. Grey bands behind the headings make a two-page CV easy to scan.",
         level=("entry", "mid", "senior"), style=("simple", "modern"), font="Arial throughout", colour="Grey bands (you can colour the headings)",
         order=STD_ORDER, ats="The bands are a background behind ordinary text, so the headings read as words. Pick A4 under Design before you download.",
         suits=[("Marketing", "marketing-manager"), ("Sales", "account-executive"), ("Customer service", "customer-support"), ("Project management", "project-manager")],
         person="oliver", qa=[("What is the difference between a CV and a resume?", "In the UK, Ireland and much of Europe a CV is what Americans call a resume: one or two pages for a job application, starting with a personal statement. In the US a CV usually means a long academic record; for that, use the Academic CV template.")]),
    dict(id="twopage", name="Two-page", title="Two-page resume template", line="Roomier type and spacing for a long career",
         about="For ten or more years of experience: larger type, more space between jobs and headings that stand out, so a two-page career stays easy to read. The latest jobs get the most lines; older ones shrink to one or two.",
         level=("senior",), style=("modern",), font="Inter at 14.5 px (about 11 pt)", colour="Dark grey (you can pick another)",
         order=STD_ORDER, ats="Length does not trouble screening software. Put your name on top and the strongest results on the first page, where a recruiter decides whether to read on.",
         suits=[("Operations leadership", "operations-manager"), ("Engineering management", "engineering-manager"), ("Sales leadership", "sales-manager"), ("Product management", "product-manager")],
         person="natalie", qa=[("Is a two-page resume okay?", "Yes, with ten or more years of relevant work. Recruiters mind a padded second page, not a full one: keep every line a result, give older jobs one line each and stop at two pages.")]),
    dict(id="mono", name="Monochrome", title="Black and white resume template", line="Black heading bars and a heavy name, no colour",
         about="A black and white resume with white headings on black bars and a heavy name: striking on screen, sharp on any office printer. It suits designers, architects and anyone who wants a strong look without colour.",
         level=("entry", "mid", "senior"), style=("modern",), font="Inter throughout", colour="Black (you can pick another bar colour)",
         order=STD_ORDER, ats="The headings are real text on a dark background, so screening software reads them; the rest is one plain column.",
         suits=[("Graphic design", "graphic-designer"), ("Product design", "product-designer"), ("Architecture", None), ("Marketing", "marketing-manager")],
         person="sam", qa=[("Will a black and white resume print well?", "Yes: it uses no colour, so a black and white office printer gives the same page you see. The black bars use a little more ink than plain headings; pick another template if you print hundreds.")]),
]

# The invented people who fill the pictures. Names, companies and numbers are made up for this site; phone numbers are in the 555-01xx
# range set aside for fiction; every email is at example.com.
PEOPLE = {
    "thomas": dict(name="Thomas Reed", title="Project Manager", email="thomas.reed@example.com", phone="(555) 010-0131", place="Columbus, OH", links="linkedin.com/in/thomas-reed-example",
        summary="Project manager with eight years in construction and facilities projects. Delivers on budget: 23 projects worth $41M since 2019, 21 of them on or ahead of schedule.",
        skills="Project planning, Budgeting, Risk management, MS Project, Smartsheet, Vendor management, PMP",
        exp=[dict(role="Senior Project Manager", org="Harbor Line Builders", dates="Apr 2021 – now", text="Led 11 office fit-out projects worth $18M, 10 finished on or before the planned date\nCut change-order costs by 27% with a weekly design review between the client, architect and site team\nMentored 3 assistant project managers; two now run projects of their own"),
             dict(role="Project Manager", org="Midwest Facility Group", dates="Jun 2017 – Mar 2021", text="Ran 12 facility upgrades for hospitals and schools, each under 1% over budget\nIntroduced a shared schedule in Smartsheet that cut status meetings from 5 hours a week to 2")],
        edu=[dict(what="B.S. in Construction Management", org="Ohio State University", dates="2017")], cert=[dict(name="Project Management Professional (PMP)", org="PMI", date="2020")]),
    "ethan": dict(name="Ethan Brooks", title="Data Analyst", email="ethan.brooks@example.com", phone="(555) 010-0142", place="Chicago, IL", links="github.com/ethan-brooks-example",
        summary="Data analyst with four years in retail and e-commerce. Builds the reports teams act on: a weekly sales dashboard read by 60 store managers and a churn model that saved $1.1M a year.",
        skills="SQL, Python, Tableau, Excel, dbt, A/B testing, Snowflake, Statistics",
        exp=[dict(role="Data Analyst", org="Lakeview Retail", dates="Feb 2023 – now", text="Built a weekly sales dashboard in Tableau now used by 60 store managers, replacing 14 spreadsheets\nFound the 3 product pages behind 40% of abandoned carts; their redesign lifted checkout rate by 6%\nAutomated the month-end inventory report in Python, from 2 days of work to 20 minutes"),
             dict(role="Junior Data Analyst", org="Northfield Commerce", dates="Jul 2021 – Jan 2023", text="Wrote 120 SQL queries for marketing, finance and support, documented in a shared library\nRan 9 A/B tests on email campaigns; the winning subject lines raised opens by 18%")],
        edu=[dict(what="B.S. in Economics", org="University of Illinois", dates="2021")]),
    "maria": dict(name="Maria Santos", title="Medical Assistant", email="maria.santos@example.com", phone="(555) 010-0153", place="San Antonio, TX", links="",
        summary="Certified medical assistant with five years in busy family practices. Rooms 30 or more patients a day, keeps records accurate and puts nervous patients at ease, in English and Spanish.",
        skills="Patient intake, Vital signs, Phlebotomy, EKG, Epic EHR, Scheduling, Insurance verification, Bilingual English and Spanish",
        exp=[dict(role="Medical Assistant", org="Riverside Family Clinic", dates="Mar 2022 – now", text="Room 30 to 35 patients a day for 4 physicians: vitals, history and medication lists in Epic\nDraw blood and run EKGs; 99% of samples accepted by the lab on the first try\nCut no-shows from 14% to 8% with reminder calls in English and Spanish"),
             dict(role="Medical Assistant", org="Alamo Pediatrics", dates="Aug 2019 – Feb 2022", text="Gave vaccines and kept immunization records for about 25 children a day\nVerified insurance for new patients and cut claim denials for missing details by half")],
        edu=[dict(what="Medical Assistant Diploma", org="San Antonio College", dates="2019")], cert=[dict(name="Certified Medical Assistant (CMA)", org="AAMA", date="2019")],
        lang=[dict(name="English", level="Native"), dict(name="Spanish", level="Fluent")]),
    "priya": dict(name="Priya Nair", title="Senior Accountant", email="priya.nair@example.com", phone="(555) 010-0164", place="Charlotte, NC", links="linkedin.com/in/priya-nair-example",
        summary="CPA with seven years in corporate accounting. Closes the books in 5 days instead of 9, and has led two clean audits in a row for a $300M manufacturer.",
        skills="Month-end close, GAAP, Account reconciliation, NetSuite, Excel, SOX controls, Audit preparation, Variance analysis",
        exp=[dict(role="Senior Accountant", org="Carolina Precision Parts", dates="May 2022 – now", text="Cut the month-end close from 9 working days to 5 by moving 40 reconciliations into NetSuite\nPrepared the schedules for 2 external audits with no adjustments and no findings\nTrained 4 staff accountants on revenue recognition under ASC 606"),
             dict(role="Staff Accountant", org="Piedmont Health Partners", dates="Sep 2018 – Apr 2022", text="Reconciled 60 balance sheet accounts a month across 3 entities\nFound $210,000 in duplicate vendor payments and recovered all of it within a quarter")],
        edu=[dict(what="Master of Accountancy", org="UNC Charlotte", dates="2018")], cert=[dict(name="Certified Public Accountant (CPA)", org="North Carolina State Board", date="2020")]),
    "morgan": dict(name="Morgan Lee", title="Customer Success Manager", email="morgan.lee@example.com", phone="(555) 010-0175", place="Denver, CO", links="linkedin.com/in/morgan-lee-example",
        summary="Customer success manager with six years in B2B software. Keeps 120 accounts growing: renewals at 94% and expansion revenue up 31% last year.",
        skills="Account management, Onboarding, Renewals, Salesforce, Gainsight, Zendesk, SQL, Training, QBRs",
        exp=[dict(role="Customer Success Manager", org="Brightpath Software", dates="Mar 2022 – now", text="Kept renewals at 94% across 120 mid-market accounts worth $6.8M a year\nCut onboarding time from 45 days to 28 with a shared launch plan for every new customer\nGrew expansion revenue 31% in 2025 by running quarterly business reviews with the 30 largest accounts"),
             dict(role="Customer Success Associate", org="Summit Payroll", dates="Jan 2020 – Feb 2022", text="Answered about 40 customer tickets a day with a 96% satisfaction score\nWrote 25 help articles that cut repeat questions on payroll setup by a third"),
             dict(role="Account Coordinator", org="Northside Media", dates="Jun 2018 – Dec 2019", text="Prepared monthly reports for 40 advertising clients")],
        edu=[dict(what="B.A. in Communication", org="University of Colorado", dates="2018")]),
    "catherine": dict(name="Catherine Hale", title="Director of Operations", email="catherine.hale@example.com", phone="(555) 010-0186", place="Atlanta, GA", links="linkedin.com/in/catherine-hale-example",
        summary="Operations leader with 16 years in distribution and logistics. Runs 4 sites and 600 people; cut cost per order by 22% while on-time delivery rose to 98.5%.",
        skills="Operations strategy, P&L ownership, Lean, Warehouse management systems, Labor planning, Vendor negotiation, Change management",
        exp=[dict(role="Director of Operations", org="Southern Freight Distribution", dates="2019 – now", text="Lead 4 distribution centers and 600 employees with a $95M operating budget\nCut cost per order by 22% in three years with new slotting, labor planning and a WMS upgrade\nRaised on-time delivery from 91% to 98.5% and kept it there for 8 quarters"),
             dict(role="Senior Operations Manager", org="Peachtree Supply Co.", dates="2013 – 2019", text="Opened a 400,000 sq ft fulfilment center on schedule and 4% under budget\nBuilt a safety program that brought recordable injuries down by 60%")],
        edu=[dict(what="MBA", org="Emory University", dates="2012"), dict(what="B.S. in Industrial Engineering", org="Georgia Tech", dates="2008")]),
    "jamie": dict(name="Jamie Chen", title="Computer Science Student", email="jamie.chen@example.com", phone="(555) 010-0197", place="Seattle, WA", links="github.com/jamie-chen-example",
        summary="Third-year computer science student looking for a summer 2027 software engineering internship. Built a course planner used by 1,200 students and tutor 15 first-year students a week.",
        skills="Python, Java, JavaScript, React, SQL, Git, Data structures",
        edu=[dict(what="B.S. in Computer Science, GPA 3.7", org="University of Washington", dates="2024 – 2028"), dict(what="High school diploma, valedictorian", org="Lincoln High School", dates="2024")],
        proj=[dict(name="Course planner web app", link="github.com/jamie-chen-example/planner", text="Built with React and Python; 1,200 students used it to plan 3,400 schedules in its first term"),
              dict(name="Campus bike-share data study", link="", text="Cleaned 2 years of trip data in Python and showed the city where 5 new stations would get the most use")],
        exp=[dict(role="Peer Tutor", org="University of Washington", dates="Sep 2025 – now", text="Tutor 15 first-year students a week in Java and data structures"),
             dict(role="Cashier (summer)", org="Green Market Grocery", dates="Jun 2023 – Aug 2024", text="Served about 200 customers a shift with a balanced till every night")]),
    "daniel": dict(name="Daniel Okafor", title="Marketing Designer", email="daniel.okafor@example.com", phone="(555) 010-0108", place="Brooklyn, NY", links="danielokafor.example.com",
        summary="Marketing designer with five years in consumer brands. Designs campaigns that sell: the 2025 spring campaign brought 38% more site visits than the year before.",
        skills="Brand design, Campaign design, Figma, Adobe Creative Suite, Motion graphics, Social media assets, Art direction",
        exp=[dict(role="Marketing Designer", org="Hudson & Pine", dates="Jan 2023 – now", text="Designed 4 seasonal campaigns across web, email and social; spring 2025 drove 38% more site visits than spring 2024\nBuilt a library of 300 social templates in Figma, cutting the time to a new post from 3 hours to 40 minutes\nArt-directed 6 product shoots on budgets under $15,000 each"),
             dict(role="Junior Designer", org="Bright Ideas Studio", dates="Jul 2021 – Dec 2022", text="Designed packaging for 12 products sold in 900 stores\nMade 50 short motion pieces for client social accounts")],
        edu=[dict(what="BFA in Graphic Design", org="Pratt Institute", dates="2021")]),
    "sophie": dict(name="Sophie Laurent", title="Paralegal", email="sophie.laurent@example.com", phone="(555) 010-0119", place="Boston, MA", links="linkedin.com/in/sophie-laurent-example",
        summary="Litigation paralegal with six years at mid-size firms. Manages discovery for cases with up to 400,000 documents and has never missed a filing deadline.",
        skills="Legal research, E-discovery, Relativity, Westlaw, Case management, Court filings, Document review, Deposition preparation",
        exp=[dict(role="Senior Paralegal", org="Whitmore & Associates", dates="Oct 2021 – now", text="Run discovery for 8 active cases at a time, including one with 400,000 documents in Relativity\nPrepared 30 deposition binders and exhibits for trial in the last two years\nFiled more than 500 documents in state and federal courts with no missed deadline"),
             dict(role="Paralegal", org="Beacon Hill Legal Group", dates="Jun 2019 – Sep 2021", text="Researched case law in Westlaw for 4 attorneys and drafted first versions of 60 motions\nSet up a deadline calendar shared by the whole litigation team")],
        edu=[dict(what="B.A. in Political Science", org="Boston University", dates="2019")], cert=[dict(name="Paralegal Certificate", org="Northeastern University", date="2019")]),
    "marcus": dict(name="Marcus Hill", title="Sales Representative", email="marcus.hill@example.com", phone="(555) 010-0120", place="Phoenix, AZ", links="linkedin.com/in/marcus-hill-example",
        summary="Sales representative with four years in B2B equipment sales. Closed $2.4M in new business in 2025, 132% of quota, and ranked first of 18 reps.",
        skills="Prospecting, Cold calling, Negotiation, Salesforce, HubSpot, Pipeline management, Product demos",
        exp=[dict(role="Sales Representative", org="Desert Office Systems", dates="Feb 2023 – now", text="Closed $2.4M in new business in 2025, 132% of quota, first of 18 reps\nBuilt a pipeline of 140 accounts in a new territory within 6 months\nRaised the demo-to-close rate from 18% to 27% with a shorter, customer-led demo"),
             dict(role="Sales Development Representative", org="Valley Tech Supply", dates="Jun 2021 – Jan 2023", text="Booked 25 meetings a month for 3 account executives, 115% of target\nMade about 60 calls a day and kept the CRM notes up to date")],
        edu=[dict(what="B.S. in Business Administration", org="Arizona State University", dates="2021")]),
    "aisha": dict(name="Aisha Bello", title="Registered Nurse", email="aisha.bello@example.com", phone="(555) 010-0121", place="Houston, TX", links="",
        summary="Registered nurse with five years on a 32-bed medical-surgical unit. Cares for 5 to 6 patients a shift, precepts new nurses and led the unit's fall-prevention project.",
        skills="Patient assessment, Medication administration, IV therapy, Wound care, Epic, Patient education, BLS, ACLS",
        exp=[dict(role="Registered Nurse, Medical-Surgical", org="Gulf Coast Medical Center", dates="Jul 2021 – now", text="Care for 5 to 6 patients a shift on a 32-bed unit, from admission to discharge\nLed a fall-prevention project that cut patient falls on the unit by 41% in a year\nPrecepted 7 newly graduated nurses through their first 12 weeks"),
             dict(role="Patient Care Technician", org="Bayou City Hospital", dates="Jan 2019 – Jun 2021", text="Took vitals, drew blood and helped about 12 patients a shift with daily care")],
        edu=[dict(what="Bachelor of Science in Nursing", org="University of Houston", dates="2021")], cert=[dict(name="Registered Nurse license", org="Texas Board of Nursing", date="2021"), dict(name="ACLS", org="American Heart Association", date="2025")]),
    "eleanor": dict(name="Eleanor Grant", title="High School English Teacher", email="eleanor.grant@example.com", phone="(555) 010-0132", place="Portland, OR", links="",
        summary="English teacher with nine years in public high schools. Teaches 150 students a year; her students' pass rate on the state writing test rose from 71% to 88%.",
        skills="Curriculum design, Differentiated instruction, Classroom management, Google Classroom, Writing assessment, Parent communication",
        exp=[dict(role="English Teacher, Grades 10–12", org="Cedar Ridge High School", dates="2019 – now", text="Teach 5 sections of English, about 150 students a year, including one AP class\nRaised the pass rate on the state writing test from 71% to 88% in four years with weekly writing workshops\nStarted the school's literary magazine; 60 students have published in it"),
             dict(role="English Teacher, Grade 9", org="Willamette Middle and High School", dates="2016 – 2019", text="Wrote a 9th-grade reading unit adopted by all 6 English teachers in the district")],
        edu=[dict(what="M.A. in Teaching", org="Portland State University", dates="2016"), dict(what="B.A. in English", org="University of Oregon", dates="2015")], cert=[dict(name="Oregon Teaching License, English", org="TSPC", date="2016")]),
    "ravi": dict(name="Ravi Kumar", title="Backend Software Engineer", email="ravi.kumar@example.com", phone="(555) 010-0143", place="Austin, TX", links="github.com/ravi-kumar-example",
        summary="Backend engineer with six years building payment and order systems in Go and Python. Keeps services fast and boring: 99.98% uptime and p95 latency under 120 ms.",
        skills="Go, Python, PostgreSQL, Kafka, Kubernetes, AWS, gRPC, Terraform",
        exp=[dict(role="Senior Software Engineer", org="Lonestar Payments", dates="Mar 2022 – now", text="Rebuilt the payment authorization service in Go; p95 latency fell from 340 ms to 110 ms\nMoved 14 services to Kubernetes on AWS with no customer-facing downtime\nCut paging alerts by 60% by fixing the 10 noisiest checks and adding runbooks"),
             dict(role="Software Engineer", org="Trailhead Commerce", dates="Jun 2019 – Feb 2022", text="Built the order event pipeline on Kafka, handling 3M events a day\nWrote the PostgreSQL migration plan that moved 2 TB of data with 15 minutes of read-only time")],
        edu=[dict(what="B.S. in Computer Science", org="Texas A&M University", dates="2019")]),
    "lucas": dict(name="Lucas Romero", title="Warehouse Supervisor", email="lucas.romero@example.com", phone="(555) 010-0154", place="Indianapolis, IN", links="",
        summary="Warehouse supervisor with seven years in distribution. Leads a night shift of 35 that ships 12,000 orders with 99.6% accuracy.",
        skills="Team leadership, Inventory control, WMS, Forklift certified, OSHA safety, Shipping and receiving, Scheduling",
        exp=[dict(role="Warehouse Supervisor, Night Shift", org="Crossroads Distribution", dates="Apr 2022 – now", text="Lead 35 associates who pick and ship about 12,000 orders a night at 99.6% accuracy\nCut overtime hours by 30% with a new shift schedule built around order volume\nRan 400 days without a lost-time injury"),
             dict(role="Lead Warehouse Associate", org="Hoosier Logistics", dates="Mar 2019 – Mar 2022", text="Trained 40 new associates on picking, packing and the scanner system"),
             dict(role="Warehouse Associate", org="Hoosier Logistics", dates="Jun 2017 – Feb 2019", text="Picked and packed about 250 orders a shift")],
        edu=[dict(what="High school diploma", org="Arsenal Technical High School", dates="2017")], cert=[dict(name="Forklift Operator Certification", org="OSHA-compliant program", date="2018")]),
    "daniel2": dict(name="Noah Fischer", title="Product Designer", email="noah.fischer@example.com", phone="(555) 010-0165", place="San Francisco, CA", links="noahfischer.example.com",
        summary="Product designer with six years in consumer apps. Designs simple flows that measure well: the new sign-up flow raised completion from 52% to 71%.",
        skills="Product design, Interaction design, User research, Prototyping, Figma, Design systems, Usability testing",
        exp=[dict(role="Senior Product Designer", org="Tidewater Apps", dates="Aug 2022 – now", text="Redesigned the sign-up flow; completion rose from 52% to 71% in its first month\nBuilt the design system of 120 components now used by 5 product teams\nRan 40 usability sessions a year and shared what we learned in a monthly digest"),
             dict(role="Product Designer", org="Fogline Health", dates="Jun 2019 – Jul 2022", text="Designed the appointment booking app used by 300,000 patients\nCut support tickets about booking by 35% with clearer error messages")],
        edu=[dict(what="B.A. in Interaction Design", org="California College of the Arts", dates="2019")]),
    "hannah": dict(name="Hannah Weiss", title="Sales Manager", email="hannah.weiss@example.com", phone="(555) 010-0176", place="Minneapolis, MN", links="linkedin.com/in/hannah-weiss-example",
        summary="Sales manager with ten years in B2B software sales. Leads a team of 9 that grew new revenue from $6M to $9.5M in two years.",
        skills="Sales leadership, Forecasting, Coaching, Salesforce, Territory planning, Enterprise sales, Negotiation",
        exp=[dict(role="Sales Manager", org="Northstar Software", dates="Jan 2022 – now", text="Lead 9 account executives; new revenue grew from $6M to $9.5M in two years\nBrought forecast accuracy to within 5% for 7 quarters in a row\nHired and coached 5 reps; 4 reached quota in their first year"),
             dict(role="Senior Account Executive", org="Lakes Data Systems", dates="2016 – 2021", text="Closed 38 enterprise deals worth $14M, 120% of quota on average")],
        edu=[dict(what="B.A. in Business", org="University of Minnesota", dates="2015")]),
    "grace": dict(name="Grace Whitman", title="Policy Research Analyst", email="grace.whitman@example.com", phone="(555) 010-0187", place="Washington, DC", links="linkedin.com/in/grace-whitman-example",
        summary="Policy analyst with a master's in public policy and three years of research on housing and transport. Writes briefs that decision makers read: two cited in city council votes.",
        skills="Policy analysis, Survey design, Stata, R, Excel, GIS, Grant writing, Briefings",
        exp=[dict(role="Policy Research Analyst", org="Capitol Urban Institute", dates="Sep 2023 – now", text="Wrote 9 policy briefs on housing; 2 were cited in city council votes on zoning\nCleaned and analysed a survey of 4,200 renters in Stata and R\nPresented findings to 3 council committees and 2 community boards"),
             dict(role="Research Assistant", org="Georgetown Policy Lab", dates="Jan 2022 – Aug 2023", text="Built a database of 600 transit projects and their costs, now used by 4 researchers\nCo-wrote a working paper on bus lane travel times")],
        edu=[dict(what="Master of Public Policy", org="Georgetown University", dates="2023"), dict(what="B.A. in Economics, magna cum laude", org="University of Virginia", dates="2021")]),
    "omar": dict(name="Omar Haddad", title="Instructional Designer", email="omar.haddad@example.com", phone="(555) 010-0198", place="Raleigh, NC", links="linkedin.com/in/omar-haddad-example",
        summary="Former middle school science teacher moving into instructional design after eight years of planning lessons for 150 students a year. Builds courses people finish: a staff course with a 92% completion rate.",
        skills="Instructional design, ADDIE, Articulate Storyline, Rise 360, Learning management systems, Needs analysis, Assessment design, Facilitation",
        exp=[dict(role="Science Teacher and Curriculum Lead", org="Oak Ridge Middle School", dates="Aug 2017 – now", text="Designed a 6-week online course on lab safety for 40 teachers; 92% completed it\nRewrote the grade 7 science unit plans; average test scores rose 11 points in two years\nTrained 12 colleagues on the school's learning management system"),
             dict(role="Freelance eLearning Developer", org="Self-employed", dates="Jan 2025 – now", text="Built 3 short Storyline modules for a nonprofit's volunteer onboarding")],
        edu=[dict(what="B.S. in Biology Education", org="North Carolina State University", dates="2017")], cert=[dict(name="Instructional Design Certificate", org="University extension program", date="2025")]),
    "lena": dict(name="Lena Park", title="Operations Coordinator", email="lena.park@example.com", phone="(555) 010-0109", place="Dallas, TX", links="linkedin.com/in/lena-park-example",
        summary="Operations coordinator with five years in distribution and office operations. Keeps schedules, vendors and records in order: on-time shipments up from 88% to 97%.",
        skills="Scheduling, Vendor management, Inventory control, Excel, NetSuite, Process documentation, Reporting",
        exp=[dict(role="Operations Coordinator", org="Trinity Supply Co.", dates="Mar 2022 – now", text="Raised on-time shipments from 88% to 97% with a daily carrier check-in\nManaged 14 vendor contracts and cut office supply costs by 18%\nWrote 25 process guides now used to train every new coordinator"),
             dict(role="Office Assistant", org="Prairie Logistics", dates="Jun 2020 – Feb 2022", text="Kept the schedules of 3 managers and booked travel for a team of 20\nMoved paper delivery records into NetSuite, 6,000 in four months")],
        edu=[dict(what="B.B.A. in Management", org="University of North Texas", dates="2020")]),
    "henry": dict(name="Henry Walsh", title="Business Analyst", email="henry.walsh@example.com", phone="(555) 010-0281", place="Boston, MA", links="linkedin.com/in/henry-walsh-example",
        summary="Business analyst in strategy consulting, two years out of college. Builds the models behind client decisions: a pricing review that added $4.2M a year for a regional grocer.",
        skills="Financial modeling, Excel, PowerPoint, SQL, Tableau, Market sizing, Client interviews, Spanish (conversational)",
        exp=[dict(role="Business Analyst", org="Crestview Consulting Group", dates="Jul 2023 – now", text="Built the pricing model for a 140-store grocer; the new prices added $4.2M a year in margin\nInterviewed 35 store managers and turned their answers into a 6-point plan the client adopted\nWrote the weekly progress deck for a partner and a client steering committee of 9"),
             dict(role="Summer Analyst", org="Harborview Capital", dates="Jun 2022 – Aug 2022", text="Screened 60 mid-size manufacturers for an acquisition search; 4 reached the second round\nUpdated the comparable-company tables for 3 live deals")],
        proj=[dict(name="President, Undergraduate Economics Society", link="2021 – 2023", text="Grew the society from 40 to 115 members and started a speaker series with 12 alumni")],
        edu=[dict(what="B.A. in Economics, minor in Statistics, GPA 3.8", org="Boston University", dates="May 2023")],
        interests="Marathon running, chess, volunteering with a local food bank"),
    "lauren": dict(name="Lauren Mitchell", title="Administrative Assistant", email="lauren.mitchell@example.com", phone="(555) 010-0292", place="Tampa, FL", links="",
        summary="Administrative assistant with six years in medical and law offices. Keeps calendars, files and supplies in order for teams of up to 15, and answers 60 calls a day without a backlog.",
        skills="Calendar management, Microsoft Office, Data entry, Filing systems, Phones and reception, QuickBooks, Typing 70 wpm",
        exp=[dict(role="Administrative Assistant", org="Bayshore Orthopedic Group", dates="Jan 2022 – now", text="Schedule appointments for 5 surgeons and keep a waitlist that fills 90% of cancelled slots\nMoved 4,000 paper patient files into the electronic records system in 5 months\nOrder office and clinic supplies; cut monthly spend by 12% by consolidating vendors"),
             dict(role="Receptionist", org="Hillsborough Legal Associates", dates="Mar 2019 – Dec 2021", text="Answered about 60 calls a day and greeted clients for 8 attorneys\nKept the conference room calendar and prepared 20 client folders a week")],
        edu=[dict(what="Associate of Arts in Business Administration", org="Hillsborough Community College", dates="2018")]),
    "ava": dict(name="Ava Thompson", title="High School Student", email="ava.thompson@example.com", phone="(555) 010-0303", place="Sacramento, CA", links="",
        summary="High school senior with a 3.7 GPA and a year of part-time work at a grocery store. Reliable, quick with numbers and good with customers; looking for a part-time job after school and on weekends.",
        skills="Customer service, Cash handling, Google Docs and Sheets, Microsoft Word, Teamwork, Time management, Spanish (conversational)",
        exp=[dict(role="Cashier (part-time)", org="Fresh Valley Market", dates="Jun 2025 – now", text="Check out about 120 customers a shift with a balanced cash drawer every time\nTrained 3 new cashiers on the register and the store's return rules"),
             dict(role="Volunteer Tutor", org="City Public Library", dates="Sep 2024 – May 2025", text="Tutored 6 middle school students in math every week; 5 raised their grade by a letter")],
        proj=[dict(name="Build Lead, Robotics Club", link="2024 – 2026", text="Led a team of 8 that built the club's competition robot and placed 3rd of 24 teams in the regional event")],
        edu=[dict(what="High School Diploma, GPA 3.7", org="Lincoln High School", dates="Expected Jun 2027")],
        interests="Robotics, soccer, photography"),
    "denise": dict(name="Denise Carter", title="Program Analyst", email="denise.carter@example.com", phone="(555) 010-0314", place="Arlington, VA", links="",
        summary="Program analyst with nine years in federal benefits programs. Turns processing data into decisions: a backlog review that cut average claim time from 112 to 71 days.",
        skills="Program evaluation, Data analysis, Excel, Power BI, SQL, Federal budget process, Policy writing, Briefing senior leaders",
        exp=[dict(role="Program Analyst, GS-0343-12", org="Mid-Atlantic Benefits Center", dates="Mar 2021 – now", text="Full time, 40 hours a week\nAnalyze processing data for 14 benefit programs and brief the center director every month\nLed a backlog review that cut the average claim time from 112 to 71 days in one year\nWrote 3 standard operating procedures now used by 220 claims staff"),
             dict(role="Management Analyst, GS-0343-09/11", org="Regional Veterans Services Office", dates="Jun 2016 – Feb 2021", text="Full time, 40 hours a week\nBuilt the office's first Power BI dashboard of open cases, read by 40 supervisors\nPrepared the office's $18M budget request with the finance team for 4 years")],
        edu=[dict(what="M.P.A., Public Administration", org="George Mason University", dates="2016"), dict(what="B.A. in Political Science", org="University of Maryland", dates="2013")],
        cert=[dict(name="Lean Six Sigma Green Belt", org="ASQ", date="2019")]),
    "jordan": dict(name="Jordan Rivera", title="Human Resources Coordinator", email="jordan.rivera@example.com", phone="(555) 010-0325", place="Austin, TX", links="linkedin.com/in/jordan-rivera-example",
        summary="Moving into human resources after seven years managing restaurant teams. Hired, scheduled and trained more than 150 people, and finished an HR certificate in 2025.",
        skills="Recruiting and interviewing, Onboarding, Scheduling, Payroll basics, Employee relations, Training, BambooHR, Excel",
        proj=[dict(name="Hiring and onboarding", link="", text="Hired about 150 hourly staff over seven years, with a first-90-day turnover of 18% against 35% across the company\nWrote a 2-week onboarding plan now used in 6 of the company's restaurants"),
              dict(name="Scheduling and payroll", link="", text="Built weekly schedules for teams of up to 40 and kept labour cost within 1% of budget for 3 years\nChecked hours and tips for payroll every two weeks with no late payments")],
        exp=[dict(role="General Manager", org="Riverbend Kitchen", dates="Apr 2021 – now", text="Run a 40-person restaurant with $3.1M in yearly sales"),
             dict(role="Assistant Manager", org="Lone Star Grill", dates="May 2018 – Mar 2021", text="Ran shifts of 15 staff and handled hiring for the front of the house")],
        edu=[dict(what="B.A. in Communication", org="Texas State University", dates="2017")],
        cert=[dict(name="aPHR (Associate Professional in Human Resources)", org="HRCI", date="2025")]),
    "elena": dict(name="Elena Petrova", title="Ph.D. Candidate, Molecular Biology", email="elena.petrova@example.com", phone="(555) 010-0336", place="Madison, WI", links="orcid.org/0000-0000-0000-0000",
        summary="Molecular biologist studying how plant roots respond to drought. Two first-author papers, four conference talks and three years of teaching undergraduate genetics.",
        skills="RNA-seq, CRISPR-Cas9, qPCR, Confocal microscopy, R, Python, Grant writing, Teaching",
        edu=[dict(what="Ph.D. in Molecular Biology", org="University of Wisconsin–Madison", dates="Expected 2027"), dict(what="B.S. in Biology, summa cum laude", org="University of Minnesota", dates="2020")],
        proj=[dict(name="Root gene networks under drought stress (first author)", link="doi.org/10.5555/example-2025", text="Published 2025; mapped 340 genes that switch on in maize roots within 6 hours of drought"),
              dict(name="A faster CRISPR screen for root traits (first author)", link="doi.org/10.5555/example-2024", text="Published 2024; cut the time to screen a mutant line from 8 weeks to 3")],
        exp=[dict(role="Graduate Teaching Assistant, Genetics", org="University of Wisconsin–Madison", dates="Sep 2021 – May 2024", text="Taught 4 lab sections of 24 students a term; teaching rating 4.8 of 5\nWrote 10 new lab exercises still used in the course")],
        cert=[dict(name="Graduate Research Fellowship", org="National research fund", date="2022")]),
    "malik": dict(name="Malik Johnson", title="Marketing Coordinator", email="malik.johnson@example.com", phone="(555) 010-0347", place="Atlanta, GA", links="linkedin.com/in/malik-johnson-example",
        summary="Marketing graduate with a six-month internship and a year of social media work for a local business. Writes, schedules and measures campaigns; grew a bakery's Instagram from 900 to 6,400 followers.",
        skills="Social media, Email marketing, Canva, Google Analytics, Mailchimp, Copywriting, Excel",
        edu=[dict(what="B.B.A. in Marketing", org="Georgia State University", dates="2025")],
        exp=[dict(role="Marketing Intern", org="Peachtree Events Co.", dates="Jan 2025 – Jun 2025", text="Wrote and scheduled 120 social posts for 9 events; ticket sales from social rose by 22%\nSet up email reports in Mailchimp that the team still uses every week"),
             dict(role="Social Media Assistant (part-time)", org="Sweet Auburn Bakery", dates="Mar 2024 – Dec 2024", text="Grew Instagram followers from 900 to 6,400 with 3 posts a week and local partnerships")],
        proj=[dict(name="Campaign plan for a campus food pantry", link="", text="Led a team of 4 in a class project; the pantry used the plan and doubled its visitors in a term")]),
    "chloe": dict(name="Chloe Kim", title="Finance Student", email="chloe.kim@example.com", phone="(555) 010-0358", place="Ann Arbor, MI", links="linkedin.com/in/chloe-kim-example",
        summary="Third-year finance student looking for a summer 2027 internship in corporate finance or banking. Manages a $25,000 slice of the student investment fund and works 12 hours a week at a credit union.",
        skills="Excel, Financial statements, Valuation (DCF), Bloomberg Terminal, PowerPoint, Python basics, Korean (fluent)",
        edu=[dict(what="B.B.A. in Finance, GPA 3.7", org="University of Michigan", dates="Expected May 2028")],
        proj=[dict(name="Analyst, Student Investment Fund", link="2025 – now", text="Pitched 3 stocks to the fund's committee; 2 were bought and are up 14% on average\nTrack a $25,000 part of the fund and write its monthly report")],
        exp=[dict(role="Teller (part-time)", org="Huron Valley Credit Union", dates="Sep 2025 – now", text="Handle about 80 transactions a shift with no cash differences in 9 months\nOpened 30 new member accounts and explained the credit union's savings plans")],
        lang=[dict(name="English", level="Native"), dict(name="Korean", level="Fluent")]),
    "darnell": dict(name="Darnell Price", title="Logistics Operations Manager", email="darnell.price@example.com", phone="(555) 010-0369", place="Fayetteville, NC", links="linkedin.com/in/darnell-price-example",
        summary="Logistics manager with 10 years of U.S. Army supply experience, moving into civilian operations. Ran a warehouse of $45M in equipment with 99.8% inventory accuracy and led teams of up to 32.",
        skills="Warehouse operations, Inventory control, Fleet management, Team leadership, Safety programs, SAP, Lean Six Sigma, Secret clearance",
        exp=[dict(role="Logistics Supervisor (Staff Sergeant)", org="U.S. Army", dates="Jan 2020 – Sep 2025", text="Managed a warehouse and motor pool holding $45M in equipment, 99.8% accurate at every yearly audit\nLed 32 people across 3 shifts and trained 9 of them into team leads\nCut the time to fill a parts request from 6 days to 2 by reorganising the warehouse layout"),
             dict(role="Supply Specialist (Sergeant)", org="U.S. Army", dates="Jun 2015 – Dec 2019", text="Ordered and tracked supplies for a unit of 600 with SAP\nPlanned the shipping of 140 vehicles for an overseas move with no losses")],
        cert=[dict(name="Lean Six Sigma Green Belt", org="ASQ", date="2023"), dict(name="Certified Supply Chain Professional (CSCP)", org="ASCM", date="2025")],
        edu=[dict(what="B.S. in Business Administration", org="Fayetteville State University", dates="2024")]),
    "oliver": dict(name="Oliver Bennett", title="Marketing Executive", email="oliver.bennett@example.com", phone="07700 900555", place="Manchester, UK", links="linkedin.com/in/oliver-bennett-example",
        summary="Marketing executive with five years in travel and media. Plans and runs campaigns from brief to report; my last summer campaign brought 4,800 bookings at a cost per booking 30% under target.",
        skills="Campaign planning, Paid social, Google Ads, SEO, HubSpot, Copywriting, Budget management, Reporting",
        exp=[dict(role="Marketing Executive", org="Pennine Travel Group", dates="Feb 2022 – now", text="Run 12 campaigns a year with a budget of £350,000\nThe 2025 summer campaign brought 4,800 bookings at a cost per booking 30% under target\nRebuilt the email programme in HubSpot; open rates rose from 19% to 31%"),
             dict(role="Marketing Assistant", org="Castlefield Media", dates="Sep 2019 – Jan 2022", text="Wrote copy for 40 client websites and wrote the monthly reports for 6 accounts")],
        edu=[dict(what="BA (Hons) Marketing, 2:1", org="University of Leeds", dates="2019")],
        lang=[dict(name="English", level="Native"), dict(name="French", level="Good working knowledge")]),
    "natalie": dict(name="Natalie Brooks", title="Senior Operations Manager", email="natalie.brooks@example.com", phone="(555) 010-0381", place="Phoenix, AZ", links="linkedin.com/in/natalie-brooks-example",
        summary="Operations leader with 14 years in distribution and e-commerce fulfilment. Runs sites of 400 people; opened two new centres on time and cut cost per order by 23% over three years.",
        skills="Operations strategy, Distribution centres, Labour planning, WMS, Budgeting, Lean, Safety, Vendor management, Team building",
        exp=[dict(role="Senior Operations Manager", org="Desert Sun Fulfilment", dates="Mar 2021 – now", text="Run a 600,000 sq ft fulfilment centre with 400 staff and a $38M yearly budget\nCut cost per order by 23% in three years with new pick paths and labour planning\nOpened a second centre on time and 4% under budget, now shipping 40,000 orders a day\nLowered recordable injuries by 46% with a safety team of floor staff"),
             dict(role="Operations Manager", org="Canyon Retail Distribution", dates="Jan 2017 – Feb 2021", text="Managed 3 shifts and 180 people in a store distribution centre\nRaised on-time store deliveries from 91% to 98.5%\nLed the move to a new warehouse management system with no lost shipping days"),
             dict(role="Area Manager", org="Valley Grocers Logistics", dates="Jun 2013 – Dec 2016", text="Ran inbound receiving for 120 trucks a day\nTrained 14 supervisors, 6 of whom became managers"),
             dict(role="Supervisor", org="Valley Grocers Logistics", dates="Jul 2011 – May 2013", text="Supervised a night shift of 25 in order picking")],
        edu=[dict(what="B.S. in Supply Chain Management", org="Arizona State University", dates="2011")],
        cert=[dict(name="Certified in Logistics, Transportation and Distribution (CLTD)", org="ASCM", date="2019")]),
    "sam": dict(name="Sam Carter", title="Graphic Designer", email="sam.carter@example.com", phone="(555) 010-0392", place="Portland, OR", links="behance.net/sam-carter-example",
        summary="Graphic designer with five years in brand and packaging. Designs systems that print well and read fast: a packaging range now on shelves in 1,200 stores.",
        skills="Brand identity, Packaging, Typography, Adobe Illustrator, InDesign, Photoshop, Figma, Print production",
        exp=[dict(role="Graphic Designer", org="Northfork Studio", dates="May 2022 – now", text="Designed packaging for a 24-product snack range, now in 1,200 stores\nBuilt brand guidelines for 7 clients, each used by their own teams without us\nPrepare print files for 3 printers; reprints for errors fell to zero in 2025"),
             dict(role="Junior Designer", org="Willamette Print & Design", dates="Jun 2020 – Apr 2022", text="Laid out 30 menus, brochures and signs a month for local businesses")],
        edu=[dict(what="B.F.A. in Graphic Design", org="Portland State University", dates="2020")]),
}

# Every template page answers these, in its own words (the name is put in)
COMMON_QA = [
    ("Is the {name} resume template free?", "Yes. Fill it in in the resume builder and download it as a PDF or a Word file for free, with no account, no trial and no watermark. Nothing you type is uploaded: the resume stays in your browser."),
    ("Can I change the colour and the font of the {name} template?", "Yes, under Design in the builder: one of eight heading colours or the template's own, the template's font or Inter, Arial, Georgia or Times New Roman, the text size, the line spacing, and US Letter or A4 paper."),
]

MONTH_RX = None


def e(s):
    return html.escape(str(s or ""), quote=True)


def _lines(t):
    return [ln.lstrip("-•* ").strip() for ln in str(t or "").split("\n") if ln.lstrip("-•* ").strip()]


def _ul(t):
    ls = _lines(t)
    return "<ul>" + "".join(f"<li>{e(ln)}</li>" for ln in ls) + "</ul>" if ls else ""


def _months(dates):
    """'Apr 2021 – now' -> months in the job (the last month counts), as resume.js months(); 0 when the dates cannot be read."""
    import datetime, re
    mon = dict(jan=1, feb=2, mar=3, apr=4, may=5, jun=6, jul=7, aug=8, sep=9, oct=10, nov=11, dec=12)
    def ym(t, end):
        t = t.strip().lower()
        if re.search(r"now|present|current|today", t):
            d = datetime.date.today(); return d.year, d.month
        m = re.search(r"(\d{1,2})\s*[/.]\s*(\d{4})", t)
        if m: return int(m.group(2)), int(m.group(1))
        m = re.search(r"([a-z]{3})[a-z]*\.?\s+(\d{4})", t)
        if m and m.group(1) in mon: return int(m.group(2)), mon[m.group(1)]
        m = re.search(r"(\d{4})", t)
        return (int(m.group(1)), 12 if end else 1) if m else None
    parts = re.split(r"\s*(?:–|—|-|\bto\b)\s*(?=[a-z0-9])", str(dates or ""), flags=re.I)
    if len(parts) < 2: return None
    a, b = ym(parts[0], False), ym(parts[-1], True)
    if not a or not b: return None
    r = (a[0] * 12 + a[1], b[0] * 12 + b[1])
    return r if r[1] >= r[0] and r[1] - r[0] < 600 else None


def _span(n):
    y, m = divmod(n, 12)
    return " ".join(x for x in ((f"{y} yr" + ("s" if y != 1 else "")) if y else "", (f"{m} mo" + ("s" if m != 1 else "")) if m else "") if x)


# the order of the sections, as resume.js ORDERS: Student and Traditional put school first, Skills first puts the skills under the summary
ORDERS = {"std": ["summary", "exp", "proj", "edu", "cert", "skills", "lang", "interests"], "student": ["summary", "edu", "proj", "exp", "skills", "cert", "lang", "interests"],
          "traditional": ["summary", "edu", "exp", "proj", "cert", "skills", "lang", "interests"], "hybrid": ["summary", "skills", "exp", "proj", "cert", "edu", "lang", "interests"], "harvard": ["summary", "edu", "exp", "proj", "cert", "skills", "lang", "interests"], "highschool": ["summary", "edu", "exp", "proj", "skills", "cert", "interests", "lang"], "federal": ["summary", "exp", "edu", "cert", "skills", "proj", "lang", "interests"], "functional": ["summary", "skills", "proj", "exp", "edu", "cert", "lang", "interests"], "academic": ["summary", "edu", "proj", "exp", "cert", "skills", "lang", "interests"], "entry": ["summary", "edu", "exp", "proj", "skills", "cert", "lang", "interests"], "internship": ["summary", "edu", "proj", "exp", "skills", "cert", "lang", "interests"], "veteran": ["summary", "skills", "exp", "cert", "edu", "proj", "lang", "interests"]}


def sheet_html(d, tpl):
    """The inner HTML of a sheet (class "rbs tpl-<tpl>"), the same markup as resume.js sheetHtml(), so the gallery shows what the builder makes."""
    contact = " · ".join(e(x) for x in [d.get("email"), d.get("phone"), d.get("place")] + [s.strip() for s in str(d.get("links") or "").split(",")] if x)
    tl, spans = tpl == "timeline", []
    exp = ""
    for x in d.get("exp") or []:
        if tl:
            r = _months(x["dates"]); spans.append(r)
            n = r[1] - r[0] + 1 if r else 0
            exp += (f'<div class="pv-item pv-tl"><div class="pv-when">{e(x["dates"])}' + (f"<span>{_span(n)}</span>" if n else "") + '</div><div class="pv-what">'
                    + (f'<strong>{e(x["org"])}</strong>' if x.get("org") else "") + (f'<b>{e(x["role"])}</b>' if x.get("role") else "") + _ul(x.get("text")) + "</div></div>")
        else:
            exp += f'<div class="pv-item"><div class="pv-top"><strong>{e(x["role"])}' + (f', {e(x["org"])}' if x.get("org") else "") + f'</strong><span>{e(x["dates"])}</span></div>{_ul(x.get("text"))}</div>'
    proj = "".join(f'<div class="pv-item"><div class="pv-top"><strong>{e(x["name"])}</strong><span>{e(x.get("link"))}</span></div>{_ul(x.get("text"))}</div>' for x in d.get("proj") or [])
    cert = "".join(f'<div class="pv-item"><div class="pv-top"><strong>{e(x["name"])}' + (f', {e(x["org"])}' if x.get("org") else "") + f'</strong><span>{e(x.get("date"))}</span></div></div>' for x in d.get("cert") or [])
    edu = "".join(f'<div class="pv-item"><div class="pv-top"><strong>{e(x["what"])}' + (f', {e(x["org"])}' if x.get("org") else "") + f'</strong><span>{e(x.get("dates"))}</span></div></div>' for x in d.get("edu") or [])
    lang = [e(x["name"]) + (f' ({e(x["level"])})' if x.get("level") else "") for x in d.get("lang") or []]
    skills = [s.strip() for s in str(d.get("skills") or "").split(",") if s.strip()]
    total = 0
    rs = sorted(r for r in spans if r)
    cur = None
    for r in rs:
        if cur and r[0] <= cur[1] + 1: cur = (cur[0], max(cur[1], r[1]))
        else:
            if cur: total += cur[1] - cur[0] + 1
            cur = r
    if cur: total += cur[1] - cur[0] + 1
    S = {"summary": f'<p class="pv-h">Summary</p><p>{e(d["summary"])}</p>' if d.get("summary") else "",
         "exp": ('<p class="pv-h">Experience' + (f" <small>{_span(total)}</small>" if tl and total else "") + "</p>" + exp) if exp else "",
         "proj": '<p class="pv-h">Projects</p>' + "" + proj if proj else "", "edu": '<p class="pv-h">Education</p>' + "" + edu if edu else "", "cert": '<p class="pv-h">Certifications</p>' + "" + cert if cert else "",
         "skills": ('<p class="pv-h">Skills</p>' + "" + ('<p class="pv-tags">' + "".join(f"<span>{e(k)}</span>" for k in skills) + "</p>" if tl else "<p>" + " · ".join(e(k) for k in skills) + "</p>")) if skills else "",
         "lang": '<p class="pv-h">Languages</p>' + "<p>" + " · ".join(lang) + "</p>" if lang else "", "interests": f'<p class="pv-h">Interests</p><p>{e(d["interests"])}</p>' if d.get("interests") else ""}
    order = ORDERS.get(tpl, ORDERS["std"])
    return (f'<div class="pv-head"><p class="pv-name">{e(d.get("name") or "Your name")}</p>' + (f'<p class="pv-title">{e(d["title"])}</p>' if d.get("title") else "")
            + (f'<p class="pv-contact">{contact}</p>' if contact else "") + "</div>" + "".join(S[k] for k in order))


def sheet(t):
    """The template filled with its person, as the element the gallery and the page show (aria-hidden: the page says in words what it shows)."""
    return f'<div class="rbs tpl-{t["id"]}" aria-hidden="true">{sheet_html(PEOPLE[t["person"]], t["id"])}</div>'


def test(js_text=None):
    ids = [t["id"] for t in TEMPLATES]
    assert len(ids) == len(set(ids)) == 31, ids
    assert all(t["person"] in PEOPLE for t in TEMPLATES)
    assert len({t["person"] for t in TEMPLATES}) == len(TEMPLATES), "each template shows a person of its own"
    assert len({t["title"].lower() for t in TEMPLATES}) == len(TEMPLATES), "one search phrase per page"
    for t in TEMPLATES:
        assert set(t["level"]) <= {k for k, _ in LEVELS} and set(t["style"]) <= {k for k, _ in STYLES}, t["id"]
        assert 2 <= len(t["about"].split(".")) and len(t["qa"]) >= 1 and len(t["suits"]) >= 3, t["id"]
        p = PEOPLE[t["person"]]
        assert p["email"].endswith("@example.com") and "555" in p["phone"], t["id"]
    if js_text is not None:
        import re
        m = re.search(r"var TPLS = \[(.*?)\];", js_text, re.S)
        js_ids = re.findall(r"'(\w+)'", m.group(1)) if m else []
        assert js_ids == ids, ("assets/resume.js TPLS and resume_templates.TEMPLATES differ", js_ids, ids)
        for k, v in ORDERS.items():                            # the section order of each template is the same in resume.js
            assert k + ": [" + ", ".join(f"'{x}'" for x in v) + "]" in js_text, ("resume.js ORDERS differs", k)
    return True


if __name__ == "__main__":
    from pathlib import Path
    test((Path(__file__).parent / "assets" / "resume.js").read_text())
    print(f"resume_templates: {len(TEMPLATES)} templates, {len(PEOPLE)} people, all checks passed")
