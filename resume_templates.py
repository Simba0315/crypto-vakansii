"""The resume templates of the builder, for /resume-templates/ and /resume-templates/<id>/ (27 Nov 2026).

The owner asked to take what CVMaker does well (its /resume-templates/ page brings most of its US search visits: "resume templates",
"free resume templates", "simple / professional / modern resume template", "cv template"). Our edge, said plainly on every page: the PDF
and the Word file are free, with no account; CVMaker charges for the download.

TEMPLATES: one entry per template of assets/resume.js (TPL_NAMES, same ids and order). The look itself is assets/resume.css; build.py
draws each template filled with its own invented person (PEOPLE) through sheet_html(), which writes the same markup as resume.js
sheetHtml(), so the gallery shows exactly what the builder makes. Nothing here is counted or measured: no view counts, no "most popular"
badges (we do not count views), no hiring claims.

Fields: id, name, title (the search phrase the page answers, for its <title> and H1), line (one line, as in the builder), about (two or
three sentences on what the template is for), level (entry, mid, senior: who it suits), style (simple, modern, classic, color),
font, color (the template's own), order (the sections in the order the page shows them), ats (what to know for screening software),
suits (kinds of work, each with the role slug of one of our resume examples where we have one), person (a key of PEOPLE), qa (two
questions of its own, on top of the ones every template page answers), and paper ("a4" where the template is printed on A4: its picture
and its Word file are drawn on A4, 23 Dec 2026). A person of PEOPLE may carry titles (the builder's own renamed headings, data.titles):
the sample then shows the sections the page names under "Sections, in order", not the builder's default headings (23 Dec 2026).
"""
import html

LEVELS = (("entry", "Student or first job"), ("mid", "Experienced"), ("senior", "Senior or manager"))
STYLES = (("simple", "Simple"), ("modern", "Modern"), ("classic", "Classic serif"), ("colour", "With color"))
STD_ORDER = "Summary, experience, projects, education, certifications, skills, languages, interests"     # 23 Dec 2026: interests were left out, while the Two-page and UK CV samples end with them

TEMPLATES = [
    dict(id="classic", name="Classic", title="Classic resume template", line="Serif text, calm headings, for any field",
         about="The traditional resume: a serif body that reads like a printed letter, sans-serif headings with a thin rule, dates on the right. It fits almost any job and any employer, from a bank to a school.",
         level=("mid", "senior"), style=("classic",), font="Georgia for the text, Inter for the name and headings", colour="Black (you can pick another)",
         order=STD_ORDER, ats="Plain text in one column with headings an applicant tracking system expects (Summary, Experience, Education, Skills). The rule under a heading is a border, not a picture.",
         suits=[("Project management", "project-manager"), ("Operations", "operations-manager"), ("Finance and accounting", "senior-accountant"), ("Office and administration", "office-manager")],
         person="thomas", qa=[("Is a classic resume template still a good choice?", "Yes. Recruiters read a classic layout without effort, and screening software reads its one column of text cleanly. What makes a resume stand out is the results in it, not the design.")]),
    dict(id="modern", name="Modern", title="Modern resume template", line="Clean sans-serif, a bar on each heading",
         about="A clean sans-serif page with a short bar beside each heading instead of a rule underneath. It looks current without columns, icons or photos, so it stays readable for screening software.",
         level=("entry", "mid"), style=("modern",), font="Inter throughout", colour="Black bars (you can pick another color)",
         order=STD_ORDER, ats="One column of real text; the bar beside each heading is a border, so the heading text stays a plain word the software can find.",
         suits=[("Data and analytics", "data-analyst"), ("Marketing", "marketing-manager"), ("Software and IT", "software-engineer"), ("Customer success", "customer-success-manager")],
         person="ethan", qa=[("What makes a resume template look modern?", "A sans-serif font, more white space, fewer lines and one accent at most. Two-column layouts with skill bars and icons look modern too, but screening software often reads them out of order, so this template keeps one column.")]),
    dict(id="simple", name="Simple", title="Simple resume template", line="The plainest page: Arial, bold headings, no lines",
         about="Nothing but the text: Arial, bold headings, no lines, no color. It is the safest choice for any applicant tracking system and for a job where the resume is printed or faxed, and it never looks out of place.",
         level=("entry", "mid", "senior"), style=("simple",), font="Arial throughout", colour="None (you can color the headings)",
         order=STD_ORDER, ats="As plain as a resume gets: one font, one column, headings in bold. It is close to the plain-text version many application forms ask you to paste.",
         suits=[("Healthcare support", "nursing"), ("Retail and service", "retail-sales-associate"), ("Warehouse and logistics", "warehouse-associate"), ("Administration", "executive-assistant")],
         person="maria", qa=[("What is the simplest resume format?", "One column with your name and contact line at the top, then your experience in reverse order with a few results each, your education and your skills. This template is exactly that, in Arial with bold headings.")]),
    dict(id="professional", name="Professional", title="Professional resume template", line="Serif, small capitals, a rule under the header",
         about="A formal page for finance, law, consulting and other fields where a resume is expected to look like a document: a serif name in a dark slate color, a rule under the header, headings in small capitals.",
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
    dict(id="executive", name="Executive", title="Executive resume template", line="Centered name and headings, for senior roles",
         about="A centered serif name and centered headings with a rule above each, for directors, vice presidents and other senior roles. It reads as calm and confident, and leaves room for a two-page career.",
         level=("senior",), style=("classic",), font="Georgia for the name, Inter for the headings", colour="Black (you can pick another)",
         order=STD_ORDER, ats="Centring changes where the text sits, not how it is read: the order of the words stays the same, so screening software reads it as it reads the others.",
         suits=[("Operations leadership", "operations-manager"), ("Sales leadership", "vp-sales"), ("Engineering leadership", "vp-engineering"), ("General management", "general-manager")],
         person="catherine", qa=[("Should an executive resume be two pages?", "Often, yes: fifteen or more years of senior work rarely fit on one page with results. Put the strongest results on the first page, keep roles older than about fifteen years to a line each, and stop at two pages.")]),
    dict(id="student", name="Student", title="Student resume template", line="Education and projects first, for a first job",
         about="For students, school leavers and anyone looking for a first job: education comes first, then projects, then any work, so the page leads with what you have. It suits a high school, college or internship resume.",
         level=("entry",), style=("modern", "colour"), font="Inter throughout", colour="Blue headings (you can pick another)",
         order="Summary, education, projects, experience, skills, certifications, languages, interests", ats="The usual section names in a different order: screening software reads each section by its heading, so putting Education first changes nothing for it.",
         suits=[("Internships", "intern"), ("Summer internships", "summer-intern"), ("Engineering internships", "engineering-intern"), ("Retail and first jobs", "retail-sales-associate")],
         person="jamie", qa=[("What should a student put on a resume with no work experience?", "School and the grades or honors worth naming, projects (class, personal or volunteer) with what came of them, clubs and teams, part-time or summer work of any kind, and skills. This template puts education and projects first for that reason.")]),
    dict(id="creative", name="Creative", title="Creative resume template", line="A colored header band, the rest plain",
         about="A colored band across the top with your name in white, and a plain page under it. It gives designers, marketers and content people some personality without the columns and graphics that confuse screening software.",
         level=("entry", "mid"), style=("modern", "colour"), font="Inter throughout", colour="Deep teal band (you can pick another)",
         order=STD_ORDER, ats="The band is a background color behind ordinary text: the name and contact details stay text that the software reads. Avoid putting your contact details in a picture or a page header, where some systems do not look.",
         suits=[("Graphic design", "graphic-designer"), ("Content and writing", "content-writer"), ("Social media", "social-media"), ("Brand marketing", "brand-marketing")],
         person="daniel", qa=[("Are creative resume templates ATS-friendly?", "Many are not: two columns, icons, skill bars and text in pictures can come out scrambled or empty. A creative template can still be safe if the design is color and type on one column of real text, as this one is.")]),
    dict(id="elegant", name="Elegant", title="Elegant resume template", line="Serif throughout, centered, thin rules",
         about="Serif type throughout, a name in spaced capitals and headings between two thin rules. It suits law, hospitality, education and other fields where a resume is read closely and a refined look helps.",
         level=("mid", "senior"), style=("classic",), font="Georgia throughout", colour="Dark gray (you can pick another)",
         order=STD_ORDER, ats="The thin rules are borders drawn by the page, not characters or pictures, so the headings stay plain words.",
         suits=[("Legal", "paralegal"), ("Hospitality", "hospitality"), ("Education", "education"), ("Executive support", "executive-assistant")],
         person="sophie", qa=[("Which font looks most elegant on a resume?", "A classic serif such as Georgia, Garamond or Times New Roman at 10.5 to 12 pt. This template uses Georgia, which every computer has, so the PDF and the Word file look the same everywhere.")]),
    dict(id="bold", name="Bold", title="Bold resume template", line="A large name and heavy headings",
         about="A large, heavy name and short thick underlines under the headings: a confident page for sales, business development and other jobs where presence counts.",
         level=("entry", "mid"), style=("modern",), font="Inter in heavy weights", colour="Black, with black underlines (you can pick a color)",
         order=STD_ORDER, ats="Heavy weights are the same letters, only thicker. One column, standard headings.",
         suits=[("Sales", "sales-representative"), ("Account management", "account-manager"), ("Business development", "business-development"), ("Recruiting", "recruiter")],
         person="marcus", qa=[("Is it good to have a bold name at the top of a resume?", "Yes: the name is the one thing a recruiter should remember, and a larger name makes the top third of the page easy to scan. Keep the contact line plain and right under it.")]),
    dict(id="fresh", name="Fresh", title="Colorful resume template", line="Teal headings on a light band",
         about="Teal headings on a light tinted band, and the name in the same color. It is the most colorful of the templates and still one column, for healthcare, education, nonprofit and service jobs.",
         level=("entry", "mid"), style=("modern", "colour"), font="Inter throughout", colour="Teal (you can pick another)",
         order=STD_ORDER, ats="The tint is a background behind the heading text, which stays text. Color is fine for screening software; it is the layout (columns, tables, pictures) that causes problems.",
         suits=[("Nursing", "nursing"), ("Healthcare", "healthcare"), ("Nonprofit", "nonprofit"), ("Customer support", "customer-support")],
         person="aisha", qa=[("Can a resume have color?", "Yes. One accent color on the name and the headings is safe for screening software and prints well in gray. Keep the text itself black and avoid light colors that disappear on paper.")]),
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
         level=("mid", "senior"), style=("modern",), font="Inter throughout", colour="Grey headings (you can pick a color)",
         order=STD_ORDER, ats="The dates sit beside each job in the same text flow, date first, as many application forms list them. In the Word file they stand before a tab, with no table.",
         suits=[("Warehouse and logistics", "warehouse-associate"), ("Manufacturing", "production-supervisor"), ("Trades", "maintenance-technician"), ("Supply chain", "supply-chain")],
         person="lucas", qa=[("What is a chronological resume?", "A resume that lists your jobs from the most recent back, each with its dates. It is the format recruiters expect and the one screening software reads best; this template adds the time in each job beside the dates.")]),
    dict(id="minimal", name="Minimal", title="Minimalist resume template", line="Light lines and space, for design and product",
         about="Light gray lines, generous margins between sections and a quiet gray for the headings. A minimalist page for product, design and research roles, where the resume itself is judged as a piece of design.",
         level=("mid", "senior"), style=("simple", "modern"), font="Inter throughout", colour="Grey (you can pick a color)",
         order=STD_ORDER, ats="Minimal design is the friendliest kind for screening software: one column, plain headings, nothing to misread.",
         suits=[("Product design", "product-designer"), ("UX research", "ux-researcher"), ("Product management", "product-manager"), ("UX design", "ux-designer")],
         person="daniel2", qa=[("What is a minimalist resume?", "A resume with one font, plenty of space, few lines and no graphics, so the content carries it. It suits design and product roles, and it is also among the safest layouts for screening software.")]),
    dict(id="accent", name="Accent", title="Business resume template", line="Navy name and headings, for sales and business",
         about="A navy name, navy headings and job titles: a business-like page with one color, for sales, account management, business and finance roles.",
         level=("mid", "senior"), style=("modern", "colour"), font="Inter throughout", colour="Navy (you can pick another)",
         order=STD_ORDER, ats="One color on ordinary text; the layout is the plain single column screening software reads cleanly.",
         suits=[("Sales management", "sales-manager"), ("Account executive", "account-executive"), ("Business analysis", "business-analyst"), ("Finance", "finance-manager")],
         person="hannah", qa=[("What color is best for a business resume?", "Navy, dark gray or another dark, quiet color on the name and the headings, with the text in black. Dark colors read well on screen and print clearly in gray.")]),
    # three more (17 Dec 2026): the traditional education-first page, the combination (skills-first) resume and a plain Arial page
    dict(id="traditional", name="Traditional", title="Traditional resume template", line="Times New Roman, centered name, education first",
         about="The format university career offices teach: Times New Roman, a centered name, headings in capitals over a full rule and education at the top. It suits recent graduates, graduate-school applicants and fields such as law, finance, policy and research, where the degree is read first.",
         level=("entry", "mid"), style=("classic", "simple"), font="Times New Roman throughout", colour="Black (you can color the rules and headings)",
         order="Summary, education, experience, projects, certifications, skills, languages, interests",
         ats="One column of real text in a font every computer has. Education comes first, but each section keeps its standard heading, so screening software files it in the right place.",
         suits=[("Policy and research", "research-analyst"), ("Finance", "financial-analyst"), ("Consulting", "technology-consultant"), ("Legal", "paralegal")],
         person="grace", qa=[("Should education go first on a resume?", "Yes when it is your strongest qualification: you graduated in the last two or three years, the degree is required for the job, or you are applying to graduate school. After a few years of work, experience usually goes first; switch to another template then and nothing you wrote is lost.")]),
    dict(id="hybrid", name="Skills first", title="Combination resume template", line="Skills under the summary, for a career change",
         about="A combination (hybrid) resume: the skills come right under the summary, before the jobs, so a reader sees what you can do before where you did it. It suits a career change, a return to work after a gap, and jobs where a list of tools or licenses is checked first.",
         level=("entry", "mid"), style=("modern", "colour"), font="Inter throughout", colour="Slate (you can pick another)",
         order="Summary, skills, experience, projects, certifications, education, languages, interests",
         ats="Still a reverse-chronological list of jobs with dates, which screening software and recruiters expect; only the skills move up. A purely functional resume without dates is the one that reads badly, and this is not that.",
         suits=[("Instructional design", "instructional-designer"), ("Recruiting", "recruiter"), ("Human resources", "human-resources"), ("Product management", "product-manager")],
         person="omar", qa=[("What is a combination resume?", "A resume that leads with a skills section and then lists your jobs in reverse order with dates, as a chronological resume does. It shows transferable skills first without hiding your history, which is why recruiters accept it more readily than a functional resume.")]),
    dict(id="clean", name="Clean", title="ATS resume template", line="Arial, headings in capitals over a full rule",
         about="A plain Arial page with headings in capitals over a full gray rule and the dates in gray: as safe for screening software as a resume gets, with a little more structure than Simple. It suits office, operations and support jobs and any application through a large company's careers site.",
         level=("entry", "mid", "senior"), style=("simple",), font="Arial throughout", colour="Black with gray rules (you can color the headings)",
         order=STD_ORDER,
         ats="Arial, one column, standard headings, no tables, icons or text boxes: the layout applicant tracking systems parse most reliably. The rules are borders drawn by the page, not characters.",
         suits=[("Office and administration", "office-manager"), ("Operations", "operations-analyst"), ("Logistics", "logistics-coordinator"), ("Executive support", "executive-assistant")],
         person="lena", qa=[("What is the best resume format for ATS?", "Reverse-chronological, one column, standard headings (Summary, Experience, Education, Skills), a common font such as Arial, and a Word file or a PDF of real text. Use the words of the posting for skills you really have; the template can only keep the text readable.")]),
    dict(id="harvard", name="Harvard", title="Harvard resume template", line="Garamond-style serif, name in capitals, education first",
         about="The one-page format career offices at business and law schools hand out: the name in spaced capitals, a serif throughout, education at the top with the GPA, then experience and leadership. It suits students and graduates applying to consulting, banking and law.",
         level=("entry", "mid"), style=("classic",), font="Garamond where the computer has it, else Times New Roman", colour="Black",
         order="Summary, education, experience, leadership and activities, certifications, skills, languages, interests",
         ats="One column of real text with standard headings; the capitals of the name are a style, so screening software still reads the name as typed.",
         suits=[("Consulting", "business-analyst"), ("Investment banking and finance", "financial-analyst"), ("Law school and legal", None), ("Graduate school applications", None)],
         person="henry", qa=[("What is the Harvard resume format?", "A one-page resume in a serif font with the name centered at the top, education first (school, degree, GPA, honors), then experience with short results, then leadership and activities, and last a line of skills and interests. Career offices of many universities teach it because recruiters in consulting, banking and law read it quickly.")]),
    dict(id="basic", name="Basic", title="Basic resume template", line="Times New Roman, bold headings, nothing else",
         about="A basic resume in Times New Roman with bold headings and no lines or color: the format most people picture when they hear the word resume. It fits office, retail, warehouse and service jobs, and any form that asks for a plain document.",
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
         order="Summary, education, publications, research and teaching experience, grants and fellowships, skills, languages, interests",
         ats="Universities often read CVs as PDFs; one column of real text keeps them searchable. Put each publication under Projects with its link, then rename that heading Publications under Design, as in this sample.",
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
         level=("mid", "senior"), style=("simple", "colour"), font="Arial throughout", colour="Navy (you can pick another)",     # 23 Dec 2026: was tagged "Classic serif", in Arial
         order="Summary, skills, experience, certifications, education, projects, languages, interests",
         ats="Write the civilian job title the posting uses in the summary and keep ranks in brackets after the role, so the software matches the words the employer searches.",
         suits=[("Logistics and supply chain", "supply-chain"), ("Operations management", "operations-manager"), ("Security", "security-analyst"), ("Project management", "project-manager")],
         person="darnell", qa=[("How do I translate military experience for a civilian resume?", "Name what you did in civilian words: a squad leader led a team of 9, a supply sergeant ran inventory worth $45M. Give numbers for people, money and equipment, drop the acronyms, and put the civilian job title you want in the summary.")]),
    dict(id="cv", name="UK CV", title="CV template", line="Arial, gray heading bands, A4 and a personal statement",
         about="A CV in the British style: a personal statement at the top, then experience, education and skills, on A4 paper with no photo, date of birth or marital status. Grey bands behind the headings make a two-page CV easy to scan.",
         level=("entry", "mid", "senior"), style=("simple", "modern"), font="Arial throughout", colour="Grey bands (you can color the headings)",
         order="Personal statement, experience, projects, education, certifications, skills, languages, interests", paper="a4",
         ats="The bands are a background behind ordinary text, so the headings read as words. Under Design, pick A4 and rename Summary to Personal statement before you download.",
         suits=[("Marketing", "marketing-manager"), ("Sales", "account-executive"), ("Customer service", "customer-support"), ("Project management", "project-manager")],
         person="oliver", qa=[("What is the difference between a CV and a resume?", "In the UK, Ireland and much of Europe a CV is what Americans call a resume: one or two pages for a job application, starting with a personal statement. In the US a CV usually means a long academic record; for that, use the Academic CV template.")]),
    dict(id="twopage", name="Two-page", title="Two-page resume template", line="Roomier type and spacing for a long career",
         about="For ten or more years of experience: larger type, more space between jobs and headings that stand out, so a two-page career stays easy to read. The latest jobs get the most lines; older ones shrink to one or two.",
         level=("senior",), style=("modern",), font="Inter at 14.5 px (about 11 pt)", colour="Dark gray (you can pick another)",
         order=STD_ORDER, ats="Length does not trouble screening software. Put your name on top and the strongest results on the first page, where a recruiter decides whether to read on.",
         suits=[("Operations leadership", "operations-manager"), ("Engineering management", "engineering-manager"), ("Sales leadership", "sales-manager"), ("Product management", "product-manager")],
         person="natalie", qa=[("Is a two-page resume okay?", "Yes, with ten or more years of relevant work. Recruiters mind a padded second page, not a full one: keep every line a result, give older jobs one line each and stop at two pages.")]),
    dict(id="mono", name="Monochrome", title="Black and white resume template", line="Black heading bars and a heavy name, no color",
         about="A black and white resume with white headings on black bars and a heavy name: striking on screen, sharp on any office printer. It suits designers, architects and anyone who wants a strong look without color.",
         level=("entry", "mid", "senior"), style=("modern",), font="Inter throughout", colour="Black (you can pick another bar color)",
         order=STD_ORDER, ats="The headings are real text on a dark background, so screening software reads them; the rest is one plain column.",
         suits=[("Graphic design", "graphic-designer"), ("Product design", "product-designer"), ("Architecture", None), ("Marketing", "marketing-manager")],
         person="sam", qa=[("Will a black and white resume print well?", "Yes: it uses no color, so a black and white office printer gives the same page you see. The black bars use a little more ink than plain headings; pick another template if you print hundreds.")]),
]

# The invented people who fill the pictures. Names, companies and numbers are made up for this site; phone numbers are in the 555-01xx
# range set aside for fiction; every email is at example.com. Each one-page resume is written to fill its page (about 300 to 400 words
# on the sheet), and the two-page one fills two; universities, certification bodies and the U.S. Army are real, every employer is invented.
# titles (23 Dec 2026): the sheet and the Word file titled every such block "Projects", so the Academic CV listed its papers under Projects
# and the UK CV opened with "Summary"; now a sample renames its headings as a visitor can under Design, to the words its page names.
PEOPLE = {
    "thomas": dict(name="Thomas Reed", title="Project Manager", email="thomas.reed@example.com", phone="(555) 010-0131", place="Columbus, OH", links="linkedin.com/in/thomas-reed-example",
        summary="Project manager with 11 years in commercial construction and facilities work. Has delivered 27 projects worth $50M since 2017, 24 of them on or ahead of schedule, by keeping owners, architects and trades on one shared plan. Strongest at fit-outs and upgrades in buildings that stay open during the work.",
        skills="Project planning, Budgeting and cost control, Risk management, MS Project, Primavera P6, Smartsheet, Procore, Subcontractor management, Contract administration, OSHA 30, PMP",
        exp=[dict(role="Senior Project Manager", org="Harbor Line Builders", dates="Apr 2021 – now", text="Led 15 office and lab fit-outs worth $26M; 14 finished on or before the contract date\nCut change-order costs by 27% with a weekly design review between client, architect and site team\nBuilt a Procore cost tracker now used on every company project; budget drift is caught 3 weeks sooner\nNegotiated 22 subcontracts from at least 3 bids each, saving $1.4M against the estimate\nMentored 3 assistant project managers; 2 of them now run projects of their own"),
             dict(role="Project Manager", org="Midwest Facility Group", dates="Jun 2017 – Mar 2021", text="Ran 12 hospital and school upgrades worth $24M, each within 1% of budget, with the buildings open\nSet up a shared Smartsheet schedule that cut status meetings from 5 hours a week to 2\nPlanned night and weekend work around patient areas, with no infection-control findings in 4 years"),
             dict(role="Assistant Project Manager", org="Buckeye Mechanical Contractors", dates="Jun 2015 – May 2017", text="Tracked submittals and RFIs for 6 HVAC projects, keeping the average response under 5 days\nPrepared monthly cost reports in Excel for $8M of work and flagged 4 overruns a month early")],
        proj=[dict(name="Volunteer build lead, neighborhood housing nonprofit", link="2019 – now", text="Lead teams of 10 volunteers on 2 home repair builds a year for older homeowners on low incomes")],
        edu=[dict(what="B.S. in Construction Management", org="Ohio State University", dates="2015")],
        cert=[dict(name="Project Management Professional (PMP)", org="PMI", date="2020"), dict(name="OSHA 30-Hour Construction Safety", org="OSHA Training Institute", date="2018")]),
    "ethan": dict(name="Ethan Brooks", title="Data Analyst", email="ethan.brooks@example.com", phone="(555) 010-0142", place="Chicago, IL", links="github.com/ethan-brooks-example",
        summary="Data analyst with five years in retail and e-commerce. Builds the reports and models that teams act on: a weekly sales dashboard read by 60 store managers, a churn model that keeps about $1.1M a year in repeat orders, and a month-end report that now takes 20 minutes instead of 2 days.",
        skills="SQL, Python (pandas), Jupyter, Tableau, Looker, Excel, dbt, Snowflake, Data modeling, A/B testing, Regression, Statistics, Git, Stakeholder reporting",
        exp=[dict(role="Data Analyst", org="Lakeview Retail", dates="Feb 2023 – now", text="Built a weekly sales dashboard in Tableau used by 60 store managers, replacing 14 spreadsheets\nBuilt a churn model in Python; offers to flagged loyalty members keep about $1.1M a year in orders\nFound the 3 product pages behind 40% of abandoned carts; their redesign lifted checkout rate by 6%\nAutomated the month-end inventory report with Python and dbt, from 2 days of work to 20 minutes\nRewrote 35 slow Snowflake queries, cutting the data warehouse bill by $4,000 a month"),
             dict(role="Junior Data Analyst", org="Northfield Commerce", dates="Jul 2021 – Jan 2023", text="Wrote 120 SQL queries for marketing, finance and support, documented in a shared library\nRan 9 A/B tests on email campaigns; the winning subject lines raised open rates by 18%\nCleaned 3 years of order data so finance could report returns by product for the first time"),
             dict(role="Data Analyst Intern", org="Midway Freight Partners", dates="Jun 2020 – Aug 2020", text="Mapped 18 months of late deliveries in Excel and found the 2 routes behind a third of the delays\nPresented the findings to the operations director; both routes were rescheduled within 2 months\nBuilt an Excel model of fuel cost per route that the team used to price 2 new contracts")],
        proj=[dict(name="City transit ridership dashboard", link="github.com/ethan-brooks-example/ridership", text="A public Tableau dashboard of 10 years of open ridership data by station, viewed about 3,000 times")],
        edu=[dict(what="B.S. in Economics, minor in Statistics", org="University of Illinois", dates="2021")],
        cert=[dict(name="Tableau Desktop Specialist", org="Tableau", date="2022")]),
    "maria": dict(name="Maria Santos", title="Medical Assistant", email="maria.santos@example.com", phone="(555) 010-0153", place="San Antonio, TX", links="",
        summary="Certified medical assistant with seven years in busy family and pediatric practices. Rooms 30 or more patients a day, draws blood and runs EKGs, keeps every record in Epic accurate and puts nervous patients at ease, in English and Spanish. 99% of her lab samples are accepted on the first try.",
        skills="Patient intake, Vital signs, Phlebotomy, EKG, Injections and vaccines, Epic EHR, Scheduling, Insurance verification, Prior authorizations, Infection control, Bilingual English and Spanish",
        exp=[dict(role="Medical Assistant", org="Riverside Family Clinic", dates="Mar 2022 – now", text="Room 30 to 35 patients a day for 4 physicians: vitals, history and medication lists in Epic\nDraw blood and run EKGs; 99% of samples are accepted by the lab on the first try\nCut no-shows from 14% to 8% with reminder calls and texts in English and Spanish\nHandle about 40 prior authorizations a week; approvals now come back in 3 days instead of 6\nTrained 3 new medical assistants on rooming, Epic charting and the infection-control checklist"),
             dict(role="Medical Assistant", org="Alamo Pediatrics", dates="Aug 2019 – Feb 2022", text="Gave vaccines and kept immunization records for about 25 children a day, with no dosing errors\nVerified insurance for new patients and cut claim denials for missing details from 10% to 5%\nKept the vaccine fridge log twice a day and passed 2 state inspections without a finding"),
             dict(role="Front Desk Receptionist", org="Brackenridge Dental Studio", dates="Jun 2017 – Jul 2019", text="Checked in about 50 patients a day and booked follow-up visits for 3 dentists\nCollected copays and balanced the cash drawer every day, up to $1,500 on a busy day\nAnswered about 80 calls a day and kept the recall list current for 2,000 patients")],
        edu=[dict(what="Medical Assistant Diploma", org="San Antonio College", dates="2019")],
        cert=[dict(name="Certified Medical Assistant (CMA)", org="AAMA", date="2019"), dict(name="Certified Phlebotomy Technician (CPT)", org="NHA", date="2020"), dict(name="Basic Life Support (BLS)", org="American Heart Association", date="2025")],
        lang=[dict(name="English", level="Native"), dict(name="Spanish", level="Fluent")]),
    "priya": dict(name="Priya Nair", title="Senior Accountant", email="priya.nair@example.com", phone="(555) 010-0164", place="Charlotte, NC", links="linkedin.com/in/priya-nair-example",
        summary="CPA with ten years in audit and corporate accounting, the last eight in US manufacturing and healthcare. Closes the books in 5 days instead of 9, has led two clean audits in a row for a $300M manufacturer and writes SOX controls that pass the first time they are tested, from payables to fixed assets.",
        skills="Month-end close, US GAAP, ASC 606, Account reconciliation, NetSuite, BlackLine, Excel (pivot tables and Power Query), SOX controls, Audit preparation, Variance analysis",
        exp=[dict(role="Senior Accountant", org="Carolina Precision Parts", dates="May 2022 – now", text="Cut the month-end close from 9 working days to 5 by moving 40 reconciliations into BlackLine\nPrepared the audit schedules for 2 external audits in a row, with no adjustments and no findings\nRebuilt the fixed-asset register of 2,300 items and wrote off $640,000 of idle equipment\nWrite the monthly variance report for 3 plants and $300M of revenue, now part of every board pack\nTrained 4 staff accountants on revenue recognition under ASC 606 and review their entries"),
             dict(role="Staff Accountant", org="Piedmont Health Partners", dates="Sep 2018 – Apr 2022", text="Reconciled 60 balance sheet accounts a month across 3 entities in NetSuite, always by day 4\nFound $210,000 in duplicate vendor payments and recovered all of it within a quarter\nDocumented 18 SOX controls over payables; all passed in their first year of testing"),
             dict(role="Audit Associate", org="Lalbagh Audit Partners, Bengaluru", dates="Jul 2014 – Jun 2016", text="Audited 9 retail and manufacturing clients with revenues of up to $50M, under Ind AS and IFRS\nTested inventory counts at 14 warehouses and wrote up the findings for the engagement partners")],
        edu=[dict(what="Master of Accountancy", org="UNC Charlotte", dates="2018"), dict(what="Bachelor of Commerce", org="Bangalore University", dates="2014")],
        cert=[dict(name="Certified Public Accountant (CPA)", org="North Carolina State Board", date="2020")],
        lang=[dict(name="English", level="Fluent"), dict(name="Malayalam", level="Native"), dict(name="Hindi", level="Conversational")]),
    "morgan": dict(name="Morgan Lee", title="Customer Success Manager", email="morgan.lee@example.com", phone="(555) 010-0175", place="Denver, CO", links="linkedin.com/in/morgan-lee-example",
        summary="Customer success manager with eight years of client work, seven of them in B2B software. Keeps 120 mid-market accounts growing: renewals at 94%, expansion revenue up 31% last year and onboarding cut from 45 days to 28. Works closely with sales and product, and turns what customers ask for into features that ship.",
        skills="Account management, Onboarding, Renewals, Expansion, Salesforce, Gainsight, Zendesk, SQL, Looker, Customer training, QBRs, Churn analysis, Executive presentations",
        exp=[dict(role="Customer Success Manager", org="Brightpath Software", dates="Mar 2022 – now", text="Keep renewals at 94% across 120 mid-market accounts worth $6.8M a year, against a company average of 88%\nCut onboarding time from 45 days to 28 with a shared launch plan and a kickoff call for every new customer\nGrew expansion revenue 31% in 2025 by running quarterly business reviews with the 30 largest accounts\nBuilt a Gainsight health score from usage and support data that flagged 9 of the 11 accounts that later churned\nSaved 14 at-risk accounts worth $820,000 with 90-day recovery plans agreed with each customer's sponsor"),
             dict(role="Customer Success Associate", org="Summit Payroll", dates="Jan 2020 – Feb 2022", text="Answered about 40 customer tickets a day in Zendesk with a 96% satisfaction score\nWrote 25 help articles that cut repeat questions on payroll setup by a third\nRan 60 group training webinars for new customers, rated 4.7 of 5 on average"),
             dict(role="Account Coordinator", org="Northside Media", dates="Jun 2018 – Dec 2019", text="Prepared monthly performance reports in Excel for 40 advertising clients\nKept the campaign calendars of 3 account managers and caught 12 booking errors before they went live\nSet up a shared report template that cut the time to build each client report from 3 hours to 1")],
        proj=[dict(name="Customer advisory board", link="2024 – now", text="Started a board of 12 customers that meets every quarter; 5 of its requests shipped in the product in 2025"),
              dict(name="Renewal playbook", link="2023", text="Wrote the team's 8-step renewal playbook, now used by 6 managers; late renewals fell from 15% to 4%"),
              dict(name="Self-serve onboarding course", link="2024", text="Built a help-center course of 12 short videos; 70% of new admins finish it in their first week")],
        edu=[dict(what="B.A. in Communication", org="University of Colorado", dates="2018")],
        cert=[dict(name="Certified Customer Success Manager (CCSM)", org="SuccessCOACHING", date="2023"), dict(name="Salesforce Certified Administrator", org="Salesforce", date="2021")],
        lang=[dict(name="English", level="Native"), dict(name="Spanish", level="Professional working")]),
    "catherine": dict(name="Catherine Hale", title="Director of Operations", email="catherine.hale@example.com", phone="(555) 010-0186", place="Atlanta, GA", links="linkedin.com/in/catherine-hale-example",
        summary="Operations leader with 16 years in distribution and logistics. Runs 4 sites and 600 people on a $95M budget; cut cost per order by 22% while on-time delivery rose to 98.5%. Builds strong site leaders, 7 of whom now run sites of their own, and works best where growth, cost and safety all have to improve at once.",
        skills="Operations strategy, P&L ownership, Multi-site leadership, Lean, Warehouse management systems, Labor planning, Network design, Carrier negotiation, Capital projects, Change management",
        exp=[dict(role="Director of Operations", org="Southern Freight Distribution", dates="2019 – now", text="Lead 4 distribution centers and 600 employees with a $95M operating budget and full P&L\nCut cost per order by 22% in three years with new slotting, labor planning and a WMS upgrade\nRaised on-time delivery from 91% to 98.5% and held it there for 8 quarters in a row\nRenegotiated 3 carrier contracts worth $28M a year, saving $3.2M with no drop in service\nBuilt a site leadership program; 7 of its 9 graduates were promoted to site or regional roles"),
             dict(role="Senior Operations Manager", org="Peachtree Supply Co.", dates="2013 – 2019", text="Opened a 400,000 sq ft fulfillment center on schedule and 4% under budget\nBuilt a safety program with floor-level safety teams that cut recordable injuries by 60%\nMoved 2 sites to Lean daily huddles, raising units per labor hour by 17%"),
             dict(role="Operations Manager", org="Gateway Cross-Dock Services", dates="2010 – 2013", text="Ran a 24-hour cross-dock moving 1,500 trailers a month for 30 retail customers\nCut average trailer dwell time from 9 hours to 4 with a yard appointment system")],
        proj=[dict(name="Board Member, Metro Logistics Pathways", link="2021 – now", text="Helped design a warehouse skills course for adults looking for work; 140 graduates placed in jobs so far")],
        edu=[dict(what="MBA", org="Emory University", dates="2012"), dict(what="B.S. in Industrial Engineering", org="Georgia Tech", dates="2008")],
        cert=[dict(name="Certified Six Sigma Black Belt", org="ASQ", date="2016")]),
    "jamie": dict(name="Jamie Chen", title="Computer Science Student", email="jamie.chen@example.com", phone="(555) 010-0197", place="Seattle, WA", links="github.com/jamie-chen-example",
        summary="Third-year computer science student looking for a summer 2027 software engineering internship. Built a course planner used by 1,200 students, tutors 15 first-year students a week and writes code with tests and reviews.",
        skills="Python, Java, JavaScript, TypeScript, React, Node.js, Flask, SQL, PostgreSQL, Git, Docker, JUnit, Linux, Data structures, Mandarin (conversational)",
        edu=[dict(what="B.S. in Computer Science, GPA 3.7, Dean's List 4 quarters", org="University of Washington", dates="2024 – 2028")],
        proj=[dict(name="Course planner web app", link="github.com/jamie-chen-example/planner", text="Built with React and a Flask API on PostgreSQL; 1,200 students planned 3,400 schedules in its first term\nAdded a prerequisite checker that caught 900 schedule conflicts before registration opened\nKept page loads under 1 second with caching, measured in Lighthouse"),
              dict(name="Campus bike-share data study", link="", text="Cleaned 410,000 trips in Python (pandas) and showed the city where 5 new stations would get most use\nPresented the map to a city transport committee; 2 of the stations opened in 2026"),
              dict(name="Study room finder (hackathon)", link="2025", text="Built a room-booking chat bot in Node.js in 24 hours with 2 teammates; placed 2nd of 48 teams")],
        exp=[dict(role="Peer Tutor", org="Computer Science Tutoring Center", dates="Sep 2025 – now", text="Tutor 15 first-year students a week in Java and data structures; 13 passed with a B or better\nRun 2 drop-in labs a week for up to 30 students before each exam\nWrote 40 practice problems with JUnit tests, now part of the course's practice set\nRated 4.9 of 5 by students in end-of-term surveys"),
             dict(role="Web Developer (volunteer)", org="Cascade Neighbors Pantry", dates="Jan 2025 – Jun 2025", text="Rebuilt the pantry's volunteer sign-up site in React; filled shifts rose from 70% to 95%\nMoved 600 volunteer records from spreadsheets into a PostgreSQL database"),
             dict(role="Cashier (summer)", org="Green Market Grocery", dates="Jun 2023 – Aug 2024", text="Served about 200 customers a shift with a balanced till every night")]),
    "daniel": dict(name="Daniel Okafor", title="Marketing Designer", email="daniel.okafor@example.com", phone="(555) 010-0108", place="Brooklyn, NY", links="danielokafor.example.com",
        summary="Marketing designer with five years in consumer brands, in New York and Lagos. Designs campaigns that sell: the spring 2025 campaign brought 38% more site visits than the year before, on a budget 10% smaller, and a Figma template library cut new posts from 3 hours to 40 minutes.",
        skills="Brand design, Campaign design, Art direction, Figma, Adobe Creative Suite, After Effects, Motion graphics, Social media assets, Email design, Igbo and English",
        exp=[dict(role="Marketing Designer", org="Hudson & Pine", dates="Jan 2023 – now", text="Designed 4 seasonal campaigns a year; spring 2025 drove 38% more site visits than spring 2024\nBuilt a library of 300 social templates in Figma, cutting the time to a new post from 3 hours to 40 min\nArt-directed 6 product shoots on budgets under $15,000 each, delivering 1,100 usable images\nRedesigned the email templates; click rates rose from 2.1% to 3.4% across 120 sends\nAnimated 30 short product videos in After Effects that now open every paid social campaign"),
             dict(role="Junior Designer", org="Bright Ideas Studio", dates="Jul 2021 – Dec 2022", text="Designed packaging for 12 products across 3 snack and drink brands, sold in 900 stores\nMade 50 short motion pieces for client social accounts, 4 of them past 1 million views\nPrepared print-ready files for 3 printers with no costly reprints"),
             dict(role="Design Intern", org="Ikoyi Lane Creative, Lagos", dates="Jun 2019 – Aug 2019", text="Designed 20 posters and social graphics for a music festival of 8,000 people\nSketched 15 first logo ideas for a payments start-up; the final mark is still in use\nLaid out the festival's 16-page program and its wayfinding signs in 2 weeks")],
        proj=[dict(name="Neighborhood poster series", link="danielokafor.example.com/posters", text="12 screen-printed posters on Brooklyn neighborhoods, shown in a group show at a local gallery in 2024")],
        edu=[dict(what="BFA in Graphic Design", org="Pratt Institute", dates="2021")]),
    "sophie": dict(name="Sophie Laurent", title="Paralegal", email="sophie.laurent@example.com", phone="(555) 010-0119", place="Boston, MA", links="linkedin.com/in/sophie-laurent-example",
        summary="Litigation paralegal with seven years at mid-size firms. Manages discovery for cases with up to 400,000 documents, prepares deposition and trial exhibits and has never missed a filing deadline in more than 500 filings. Reads and writes French, and has translated 200 pages of contracts for a cross-border dispute.",
        skills="Legal research, E-discovery, Relativity, Westlaw, Clio, Case management, State and federal court filings, Document review, Privilege logs, Deposition and trial preparation, Legal citation",
        exp=[dict(role="Senior Paralegal", org="Whitmore & Associates", dates="Oct 2021 – now", text="Run discovery for 8 active cases at a time, including one with 400,000 documents in Relativity\nCut first-pass review time by 35% with search terms and review batches agreed with the attorneys\nPrepared 30 deposition binders and 4 trial exhibit sets, each checked twice against the record\nFiled more than 500 documents in state and federal courts, with no missed deadline in seven years\nTrained 3 junior paralegals on privilege logs, exhibit numbering and the firm's matter setup in Clio"),
             dict(role="Paralegal", org="Beacon Hill Legal Group", dates="Jun 2019 – Sep 2021", text="Researched case law in Westlaw for 4 attorneys and drafted first versions of 60 motions\nSet up a deadline calendar in Outlook shared by the whole litigation team of 12, with 2 reminders each\nTranslated 200 pages of French contracts and letters for a cross-border commercial dispute"),
             dict(role="Legal Intern (part-time)", org="Commonwealth Tenant Advocates", dates="Sep 2018 – May 2019", text="Interviewed 70 tenants before housing court hearings and wrote case summaries for 2 attorneys\nOrganized a filing system for 300 open cases that the 2 staff attorneys still use\nDrafted 25 demand letters to landlords; 18 repairs were made without going to court")],
        edu=[dict(what="B.A. in Political Science", org="Boston University", dates="2019")],
        cert=[dict(name="Paralegal Certificate", org="Northeastern University", date="2019"), dict(name="Certified Paralegal (CP)", org="NALA", date="2022")],
        lang=[dict(name="English", level="Native"), dict(name="French", level="Fluent")]),
    "marcus": dict(name="Marcus Hill", title="Sales Representative", email="marcus.hill@example.com", phone="(555) 010-0120", place="Phoenix, AZ", links="linkedin.com/in/marcus-hill-example",
        summary="Sales representative with five years in B2B office equipment and technology sales. Closed $2.4M in new business in 2025, 132% of quota, and ranked first of 18 reps; past 118% of quota again in 2026. Wins on preparation: short, customer-led demos and a pipeline built from referrals.",
        skills="Prospecting, Cold calling, Discovery calls, Negotiation, Salesforce, HubSpot, LinkedIn Sales Navigator, Pipeline management, Product demos, Territory planning",
        exp=[dict(role="Sales Representative", org="Desert Office Systems", dates="Feb 2023 – now", text="Closed $2.4M in new business in 2025, 132% of quota and first of 18 reps in the region\nBuilt a pipeline of 140 accounts in a new territory within 6 months with Sales Navigator and referrals\nRaised the demo-to-close rate from 18% to 27% with a shorter, customer-led demo\nWon the largest school district deal in company history: 1,100 printers and a 5-year plan worth $610,000\nReached 118% of the 2026 quota by November with 31 new accounts, 9 of them from referrals"),
             dict(role="Sales Development Representative", org="Valley Tech Supply", dates="Jun 2021 – Jan 2023", text="Booked 25 qualified meetings a month for 3 account executives, 115% of target for 18 months\nMade about 60 calls a day and kept HubSpot notes current for 400 accounts in 2 territories\nWrote 4 email sequences for school and clinic buyers that doubled the reply rate from 3% to 6%"),
             dict(role="Sales Associate (part-time)", org="Copper State Electronics", dates="Sep 2019 – May 2021", text="Sold laptops and accessories to about 30 customers a shift while studying full time\nRanked in the top 3 of 15 associates for service plan sales 5 months running\nHandled about 20 phone and chat questions a day and kept the demo laptops working")],
        edu=[dict(what="B.S. in Business Administration, minor in Sales", org="Arizona State University", dates="2021")],
        cert=[dict(name="Inbound Sales Certification", org="HubSpot Academy", date="2022")]),
    "aisha": dict(name="Aisha Bello", title="Registered Nurse", email="aisha.bello@example.com", phone="(555) 010-0121", place="Houston, TX", links="",
        summary="Registered nurse with five years on a 32-bed medical-surgical unit. Cares for 5 to 6 patients a shift, precepts new nurses, takes charge twice a week and led the unit's fall-prevention project, which cut falls by 41% in a year.",
        skills="Patient assessment, Medication administration, IV therapy, Wound care, Post-operative care, Telemetry, Sepsis screening, Epic, Patient and family education, Charge nurse, BLS, ACLS",
        exp=[dict(role="Registered Nurse, Medical-Surgical", org="Buffalo Bayou Medical Center", dates="Jul 2021 – now", text="Care for 5 to 6 patients a shift on a 32-bed unit, from admission and assessment to discharge\nLed a fall-prevention project with hourly rounding and bed alarms; falls on the unit fell 41% in a year\nPrecepted 7 newly graduated nurses through their first 12 weeks; all 7 still work on the unit\nServe as charge nurse 2 shifts a week, assigning 10 nurses and up to 8 admissions a shift\nTaught teach-back discharge teaching; heart failure readmissions in 30 days fell from 21% to 15%"),
             dict(role="Patient Care Technician", org="Brays Bayou General Hospital", dates="Jan 2019 – Jun 2021", text="Took vitals, drew blood and helped about 12 patients a shift with bathing, meals and walking\nRecorded intake, output and blood sugar checks in Epic with no charting errors in 4 audits\nTrained 5 new technicians on the unit's bed alarms, lift equipment and Epic charting"),
             dict(role="Certified Nursing Assistant", org="Magnolia Grove Care Center", dates="Jun 2017 – Dec 2018", text="Cared for 14 long-term residents a shift with bathing, meals and mobility, on day and night shifts\nReported early signs of skin breakdown, so 6 residents were treated before wounds formed")],
        edu=[dict(what="Bachelor of Science in Nursing", org="University of Houston", dates="2021")],
        cert=[dict(name="Registered Nurse license", org="Texas Board of Nursing", date="2021"), dict(name="Certified Medical-Surgical Registered Nurse (CMSRN)", org="MSNCB", date="2024"), dict(name="ACLS", org="American Heart Association", date="2025")],
        lang=[dict(name="English", level="Native"), dict(name="Yoruba", level="Fluent")]),
    "eleanor": dict(name="Eleanor Grant", title="High School English Teacher", email="eleanor.grant@example.com", phone="(555) 010-0132", place="Portland, OR", links="",
        summary="English teacher with ten years in public high schools. Teaches 150 students a year; her students' pass rate on the state writing test rose from 71% to 88%, and 82% of her AP students now pass the exam. Founded a literary magazine and leads grading calibration for her department.",
        skills="Curriculum design, Differentiated instruction, Writing assessment, AP English Literature, Classroom management, Restorative practices, Google Classroom, Canvas, Parent communication",
        exp=[dict(role="English Teacher, Grades 10–12", org="Cedar Ridge High School", dates="2019 – now", text="Teach 5 sections of English, about 150 students a year, including one AP Literature class\nRaised the state writing test pass rate from 71% to 88% in four years with weekly writing workshops\nLifted the AP Literature pass rate from 64% to 82% with timed practice essays every two weeks\nStarted the school's literary magazine; 60 students have published in it and it has won 2 state awards\nLead grading calibration for the 7-teacher English department each term, so all classes mark alike"),
             dict(role="English Teacher, Grade 9", org="Willamette Middle and High School", dates="2016 – 2019", text="Wrote a 9th-grade reading unit adopted by all 6 English teachers in the district\nCut course failures from 18% to 9% with a weekly after-school reading lab\nPaired 40 struggling readers with senior mentors in a program the school still runs"),
             dict(role="Student Teacher, English", org="Alder Creek High School", dates="2015 – 2016", text="Taught 3 sections of 10th-grade English, about 90 students, under a mentor teacher for a full year\nBuilt a 12-lesson poetry unit that the department still uses\nRan the 10th-grade debate club of 18 students; 4 reached the state finals")],
        edu=[dict(what="M.A. in Teaching", org="Portland State University", dates="2016"), dict(what="B.A. in English", org="University of Oregon", dates="2015")],
        cert=[dict(name="Oregon Teaching License, English", org="TSPC", date="2016"), dict(name="AP Summer Institute, English Literature", org="College Board", date="2020")]),
    "ravi": dict(name="Ravi Kumar", title="Backend Software Engineer", email="ravi.kumar@example.com", phone="(555) 010-0143", place="Austin, TX", links="github.com/ravi-kumar-example",
        summary="Backend engineer with seven years building payment and order systems in Go and Python. Keeps services fast and boring: 99.98% uptime, p95 latency under 120 ms, 60% fewer pages. Leads a team of 4 and writes the design docs the team builds from.",
        skills="Go, Python, PostgreSQL, Kafka, Kubernetes, AWS, gRPC, Terraform",
        exp=[dict(role="Senior Software Engineer", org="Lonestar Payments", dates="Mar 2022 – now", text="Rebuilt the payment authorization service in Go; p95 latency fell from 340 ms to 110 ms\nMoved 14 services to Kubernetes on AWS with Terraform and no customer-facing downtime\nCut paging alerts by 60% by fixing the 10 noisiest checks and writing runbooks\nDesigned idempotent gRPC retries that ended about 300 duplicate charges a month\nLead a team of 4 engineers and review about 25 pull requests a week"),
             dict(role="Software Engineer", org="Trailhead Commerce", dates="Jun 2019 – Feb 2022", text="Built the order event pipeline on Kafka, handling 3M events a day with replay\nPlanned a 2 TB PostgreSQL migration with 15 minutes of read-only time\nAdded contract tests to 9 Python services; failed releases fell from 1 in 8 to 1 in 40"),
             dict(role="Software Engineering Intern", org="Kondapur Data Works, Hyderabad", dates="May 2018 – Jul 2018", text="Wrote a Python job that checks 1.2M shipment records a night for missing fields\nCut its run time from 3 hours to 25 minutes by batching database writes\nAdded unit tests that took the service's coverage from 20% to 75%")],
        proj=[dict(name="Open-source rate limiter in Go", link="github.com/ravi-kumar-example/ratelimit", text="A token-bucket library with 1,400 GitHub stars and 30 contributors\nWrote benchmarks and docs so a new user is running it in 5 minutes")],
        edu=[dict(what="B.S. in Computer Science", org="Texas A&M University", dates="2019")],
        cert=[dict(name="AWS Certified Solutions Architect – Associate", org="Amazon Web Services", date="2023")]),
    "lucas": dict(name="Lucas Romero", title="Warehouse Supervisor", email="lucas.romero@example.com", phone="(555) 010-0154", place="Indianapolis, IN", links="",
        summary="Warehouse supervisor with nine years in distribution, from picker to shift lead. Leads a night shift of 35 that ships 12,000 orders a night at 99.6% accuracy, with no lost-time injury in over a year. Bilingual in English and Spanish, trains new leads on the floor and keeps the shift running when volume doubles at peak.",
        skills="Team leadership, Inventory control, Cycle counting, WMS, RF scanners, Forklift certified, Reach truck, OSHA 10, Shipping and receiving, Shift scheduling, Spanish (fluent)",
        exp=[dict(role="Warehouse Supervisor, Night Shift", org="Crossroads Distribution", dates="Apr 2022 – now", text="Lead 35 associates who pick, pack and ship about 12,000 orders a night at 99.6% accuracy, the best rate of the site's 3 shifts in 2025\nCut overtime hours by 30% with a new shift schedule built around order volume by the hour, saving about $90,000 a year\nRan 400 days without a lost-time injury, with a safety huddle every shift\nRaised cycle-count accuracy from 96% to 99.3% with a daily count of the 200 fastest-moving items, cutting short picks by half\nPromoted 4 associates to lead roles after training them on the WMS"),
             dict(role="Lead Warehouse Associate", org="Hoosier Logistics", dates="Mar 2019 – Mar 2022", text="Trained 40 new associates on picking, packing and the scanner system\nReorganized returns and cleared a 3-day backlog in 2 weeks\nRan daily checks on 12 forklifts with no failed inspection in 3 years"),
             dict(role="Warehouse Associate", org="Hoosier Logistics", dates="Jun 2017 – Feb 2019", text="Picked and packed about 250 orders a shift at 99.8% accuracy\nCertified on forklift and reach truck within 6 months\nCleared about 1,000 returns a week on the peak-season returns team")],
        edu=[dict(what="High school diploma", org="Arsenal Technical High School", dates="2017")]),
    "daniel2": dict(name="Noah Fischer", title="Product Designer", email="noah.fischer@example.com", phone="(555) 010-0165", place="San Francisco, CA", links="noahfischer.example.com",
        summary="Product designer with seven years in consumer and health apps, in San Francisco and Berlin. Designs simple flows that measure well: the new sign-up flow raised completion from 52% to 71%, and a booking redesign cut support tickets by 35%. Tests early with real users and builds design systems that teams actually adopt.",
        skills="Product design, Interaction design, User research, Prototyping, Figma, Design systems, Usability testing, Journey mapping, Information architecture, Accessibility (WCAG 2.2), Amplitude, Workshop facilitation",
        exp=[dict(role="Senior Product Designer", org="Tidewater Apps", dates="Aug 2022 – now", text="Redesigned the sign-up flow with 2 fewer steps; completion rose from 52% to 71% in its first month\nBuilt a design system of 120 Figma components used by 5 product teams, cutting build time by a third\nRun 40 usability sessions a year and share the findings in a monthly digest read by 90 people\nLed an accessibility review against WCAG 2.2 that fixed 210 issues across iOS, Android and web"),
             dict(role="Product Designer", org="Fogline Health", dates="Jun 2019 – Jul 2022", text="Designed the appointment booking app used by 300,000 patients across 40 clinics, on iOS and Android\nCut support tickets about booking by 35% with clearer error messages and a one-tap reschedule\nTested 3 prototypes with 24 patients over 65 before launch; the chosen design halved booking time"),
             dict(role="UX Design Intern", org="Kiezwerk Studio, Berlin", dates="Jun 2018 – Dec 2018", text="Designed screens for a bike-rental app that reached 50,000 downloads in its first year\nRan 30 quick street tests in German and English to check early ideas before any screen was built")],
        proj=[dict(name="Pro bono: volunteer app for a food rescue nonprofit", link="2024", text="Redesigned the volunteer sign-up flow in 3 weeks; finished sign-ups rose from 40% to 68%")],
        edu=[dict(what="B.A. in Interaction Design", org="California College of the Arts", dates="2019")],
        lang=[dict(name="German", level="Native"), dict(name="English", level="Fluent")]),
    "hannah": dict(name="Hannah Weiss", title="Sales Manager", email="hannah.weiss@example.com", phone="(555) 010-0176", place="Toronto, ON", links="linkedin.com/in/hannah-weiss-example",
        summary="Sales manager with eleven years in B2B software sales in Toronto and Minneapolis. Leads a team of 9 that grew new revenue from $6M to $9.5M in two years, with forecasts within 5% for 7 quarters running. Hires well: 4 of her last 5 hires reached quota in their first year, and 2 now lead teams.",
        skills="Sales leadership, Forecasting, Coaching, Pipeline reviews, Salesforce, Gong, MEDDICC, Territory planning, Enterprise sales, Negotiation, Hiring and onboarding, Sales enablement",
        exp=[dict(role="Sales Manager", org="Northstar Software", dates="Jan 2022 – now", text="Lead 9 account executives; new revenue grew from $6M to $9.5M in two years\nBrought forecast accuracy to within 5% for 7 quarters in a row with weekly deal reviews in Salesforce\nHired and coached 5 reps through a 30-day ramp plan; 4 reached quota in their first year\nRolled out MEDDICC and Gong call reviews, lifting the win rate on qualified deals from 22% to 31%\nOpened the Quebec market with 2 bilingual reps, adding $1.2M of new revenue in 2025"),
             dict(role="Senior Account Executive", org="Lakes Data Systems", dates="Mar 2016 – Dec 2021", text="Closed 38 enterprise deals worth $14M, 120% of quota on average\nWon the company's first $1M deal, a 3-year contract with a regional hospital network\nNamed top seller of the year twice among 40 reps, in 2018 and 2020"),
             dict(role="Sales Development Representative", org="Twin Rivers Software", dates="Jun 2015 – Feb 2016", text="Booked 30 first meetings a month for 4 account executives, the best rate on the team\nKept 500 accounts current in Salesforce and handed over every meeting with written notes\nWrote 3 call scripts for hospital buyers that the team used for the next 2 years")],
        edu=[dict(what="B.A. in Business", org="University of Minnesota", dates="2015")],
        cert=[dict(name="MEDDICC Practitioner", org="MEDDICC Academy", date="2023")],
        lang=[dict(name="English", level="Native"), dict(name="German", level="Conversational")]),
    "grace": dict(name="Grace Whitman", title="Policy Research Analyst", email="grace.whitman@example.com", phone="(555) 010-0187", place="Washington, DC", links="linkedin.com/in/grace-whitman-example",
        summary="Policy analyst with a master's in public policy and five years of research on housing and transport. Writes briefs that decision makers read: two were cited in city council votes on zoning, and a transit cost database she built is now used by 4 researchers. Comfortable with survey data, maps and testimony.",
        skills="Policy analysis, Survey design, Regression analysis, Stata, R, Excel, ArcGIS, NVivo, Qualtrics, Census data, Grant writing, Briefings and testimony, Data visualization",
        exp=[dict(role="Policy Research Analyst", org="Capitol Housing Policy Center", dates="Sep 2023 – now", text="Wrote 9 policy briefs on housing; 2 were cited in city council votes on zoning\nCleaned and analyzed a survey of 4,200 renters in Stata and R, weighted to census data\nPresented findings to 3 council committees and 2 community boards, and gave written testimony twice\nMapped 15 years of building permits in ArcGIS to show where new homes were and were not built\nCo-wrote 2 grant proposals that brought in $480,000 for a 3-year eviction study"),
             dict(role="Research Assistant", org="Potomac Transit Research Group", dates="Jan 2022 – Aug 2023", text="Built a database of 600 transit projects and their costs, now used by 4 researchers\nCo-wrote a working paper on bus lane travel times in 12 cities\nRan 20 interviews with transit agency planners and coded them in NVivo"),
             dict(role="Research Intern", org="Blue Ridge Fiscal Policy Center", dates="Jun 2020 – Aug 2020", text="Collected 10 years of state budget data on housing programs in Excel\nDrafted 3 short posts on rent relief that the center published\nBuilt an Excel tracker of 50 state rent relief programs that staff kept using for a year")],
        proj=[dict(name="Master's capstone for a county housing office", link="2023", text="Priced 3 inclusionary zoning options for 2,000 homes with a team of 4; the county adopted the middle one")],
        edu=[dict(what="Master of Public Policy", org="Georgetown University", dates="2023"), dict(what="B.A. in Economics, magna cum laude", org="University of Virginia", dates="2021")],
        lang=[dict(name="English", level="Native"), dict(name="Spanish", level="Intermediate")]),
    "omar": dict(name="Omar Haddad", title="Instructional Designer", email="omar.haddad@example.com", phone="(555) 010-0198", place="Raleigh, NC", links="linkedin.com/in/omar-haddad-example, omarhaddad.example.com",
        summary="Former middle school science teacher moving into instructional design after nine years of planning lessons for 150 students a year. Builds courses people finish: a staff course with a 92% completion rate and 3 eLearning modules taken by 180 volunteers. Has a design certificate and 3 portfolio samples.",
        skills="Instructional design, ADDIE, Articulate Storyline, Rise 360, Canvas, Moodle, Needs analysis, Storyboarding, Assessment design, Camtasia, SCORM, Facilitation, Arabic",
        exp=[dict(role="Science Teacher and Curriculum Lead", org="Oak Ridge Middle School", dates="Aug 2017 – now", text="Designed a 6-week online course on lab safety for 40 teachers in Canvas; 92% completed it\nRewrote the grade 7 science units with backward design; average test scores rose 11 points in two years\nTrained 12 colleagues on the learning management system with short video guides made in Camtasia\nBuilt a bank of 300 quiz questions mapped to state standards, now shared by 5 schools\nRun a yearly needs survey of 60 parents and teachers that sets the next year's units"),
             dict(role="Freelance eLearning Developer", org="Self-employed", dates="Jan 2025 – now", text="Built 3 Storyline modules for a nonprofit's volunteer onboarding; 180 volunteers finished them\nWrote 3 storyboards and scripts and published each module as a SCORM package in Moodle\nTested each module with 8 volunteers first and cut its length by a quarter from their feedback"),
             dict(role="Summer Curriculum Writer", org="Triangle Science Camps", dates="Jun 2019 – Aug 2022", text="Wrote 24 hands-on science lessons for 4 summer camps serving 400 children\nTrained 15 camp counselors each June to run the lessons safely with groups of 12 children")],
        proj=[dict(name="Portfolio: fire safety micro-course", link="omarhaddad.example.com", text="A 12-minute Rise 360 course with branching scenarios; 10 test learners' quiz scores rose from 58% to 90%")],
        edu=[dict(what="B.S. in Biology Education", org="North Carolina State University", dates="2017")],
        cert=[dict(name="Instructional Design Certificate", org="University extension program", date="2025")]),
    "lena": dict(name="Lena Park", title="Operations Coordinator", email="lena.park@example.com", phone="(555) 010-0109", place="Dallas, TX", links="linkedin.com/in/lena-park-example",
        summary="Operations coordinator with six years in distribution and office operations. Keeps schedules, vendors and records in order: on-time shipments up from 88% to 97%, office supply costs down 18% and 25 process guides that every new coordinator now trains on. Calm on busy days and quick with Excel and NetSuite.",
        skills="Scheduling, Vendor management, Inventory control, Purchase orders, Excel (XLOOKUP and pivot tables), NetSuite, Process documentation, Carrier coordination, Reporting",
        exp=[dict(role="Operations Coordinator", org="Trinity Supply Co.", dates="Mar 2022 – now", text="Raised on-time shipments from 88% to 97% with a daily carrier check-in and a shared late-load tracker\nManaged 14 vendor contracts and cut office supply costs by 18% by moving to 2 main suppliers\nWrote 25 step-by-step process guides in the shared drive, now used to train every new coordinator\nProcess about 300 purchase orders a month in NetSuite with an error rate under 0.5%\nBuilt an Excel stock report for 2,400 items that cut stockouts of top sellers by 40%"),
             dict(role="Office Assistant", org="Prairie Logistics", dates="Jun 2020 – Feb 2022", text="Kept the schedules of 3 managers and booked travel for a team of 20\nMoved 6,000 paper delivery records into NetSuite in four months, so any record is found in seconds\nAnswered about 50 carrier and customer calls a day and logged each delivery issue in NetSuite"),
             dict(role="Shipping Clerk (part-time)", org="Denton Print Works", dates="Sep 2018 – May 2020", text="Packed and labeled about 80 orders a day for a print shop while at university\nBooked daily carrier pickups and chased about 15 late parcels a week to delivery\nCounted paper and ink stock every week, with no job delayed for supplies in 2 years")],
        edu=[dict(what="B.B.A. in Management", org="University of North Texas", dates="2020")],
        cert=[dict(name="Microsoft Office Specialist: Excel Expert", org="Microsoft", date="2023")],
        lang=[dict(name="English", level="Native"), dict(name="Korean", level="Conversational")]),
    "henry": dict(name="Henry Walsh", title="Business Analyst", email="henry.walsh@example.com", phone="(555) 010-0281", place="Boston, MA", links="linkedin.com/in/henry-walsh-example",
        summary="Business analyst in strategy consulting, three years out of college. Builds the models behind client decisions: a pricing review that added $4.2M a year for a regional grocer and a market sizing that shaped a device maker's launch. Clear with clients, fast in Excel and SQL, and at home with messy data from stores and surveys.",
        skills="Financial modeling, Excel, PowerPoint, SQL, Tableau, R, Market sizing, Pricing analysis, Client interviews, Survey design, Competitor research, Data cleaning, Spanish (conversational)",
        exp=[dict(role="Business Analyst", org="Crestview Consulting Group", dates="Jul 2023 – now", text="Built the pricing model for a 140-store grocer; the new prices added $4.2M a year in margin\nInterviewed 35 store managers and turned their answers into a 6-point plan the client adopted\nSized the US market for a medical device at $900M with a bottom-up model and 40 doctor interviews\nQueried 18M loyalty card transactions in SQL to find the 200 items shoppers compare on price\nWrite the weekly progress deck for a partner and a client steering committee of 9"),
             dict(role="Summer Analyst", org="Harborview Capital", dates="Jun 2022 – Aug 2022", text="Screened 60 mid-size manufacturers for an acquisition search; 4 reached the second round\nUpdated the comparable-company tables for 3 live deals\nDrafted 2 industry profiles used in the firm's pitch books"),
             dict(role="Data Intern", org="Back Bay Analytics", dates="Jun 2021 – Aug 2021", text="Cleaned survey data from 5,000 respondents in Excel and R for 2 client reports\nBuilt 12 Tableau charts used in a client's annual report\nWrote a short guide to the firm's survey cleaning steps, used by the next 3 interns")],
        proj=[dict(name="President, Undergraduate Economics Society", link="2021 – 2023", text="Grew the society from 40 to 115 members and started a speaker series with 12 alumni\nRaised $6,000 from 4 sponsors for a case competition with 18 teams")],
        edu=[dict(what="B.A. in Economics, minor in Statistics, GPA 3.8", org="Boston University", dates="May 2023"), dict(what="Semester abroad, economics courses taught in Spanish", org="Madrid study center", dates="Spring 2022")],
        interests="Marathon running (3 finished), chess, monthly volunteering at a local food bank", titles=dict(proj="Leadership and activities")),
    "lauren": dict(name="Lauren Mitchell", title="Administrative Assistant", email="lauren.mitchell@example.com", phone="(555) 010-0292", place="Tampa, FL", links="",
        summary="Administrative assistant with nine years in medical, legal and insurance offices. Keeps calendars, files and supplies in order for teams of up to 15, answers 60 calls a day without a backlog and types 70 words a minute. Moved 4,000 paper patient files into an electronic records system in 5 months while keeping the front desk running.",
        skills="Calendar management, Microsoft Office, Outlook, Data entry, Filing systems, Phones and reception, QuickBooks, Electronic health records, Travel booking, Typing 70 wpm",
        exp=[dict(role="Administrative Assistant", org="Bayshore Orthopedic Group", dates="Jan 2022 – now", text="Schedule appointments for 5 surgeons and keep a waitlist that fills 90% of canceled slots\nMoved 4,000 paper patient files into the electronic records system in 5 months\nOrder office and clinic supplies; cut monthly spend by 12% by consolidating vendors\nPrepare 25 surgery packets a week with consent forms, insurance approvals and pre-op instructions\nEnter about 120 vendor invoices a month in QuickBooks, with no late payment in 2025"),
             dict(role="Receptionist", org="Hillsborough Legal Associates", dates="Mar 2019 – Dec 2021", text="Answered about 60 calls a day and greeted clients for 8 attorneys\nKept the conference room calendar and prepared 20 client folders a week\nSet up a filing index for 1,500 closed cases that cut file retrieval to under 5 minutes"),
             dict(role="Office Clerk (part-time)", org="Bayview Policy Partners", dates="Aug 2017 – Feb 2019", text="Entered about 40 new insurance policy forms a day with 99% accuracy\nMailed renewal notices to 600 customers each month and logged every returned letter\nCovered the front phone line on Fridays and kept a client mailing list of 2,500 current")],
        edu=[dict(what="Associate of Arts in Business Administration", org="Hillsborough Community College", dates="2018")],
        cert=[dict(name="Microsoft Office Specialist: Word", org="Microsoft", date="2020"), dict(name="Notary Public", org="State of Florida", date="2023")],
        lang=[dict(name="English", level="Native"), dict(name="Spanish", level="Basic")]),
    "ava": dict(name="Ava Thompson", title="High School Student", email="ava.thompson@example.com", phone="(555) 010-0303", place="Sacramento, CA", links="",
        summary="High school senior with a 3.7 GPA, 18 months as a part-time cashier and a year of volunteer tutoring. Reliable, quick with numbers and good with customers; looking for part-time work after school and on weekends.",
        skills="Customer service, Cash handling, Point of sale, Google Docs and Sheets, Microsoft Word, Canva, Teamwork, Time management, CPR and First Aid certified, Spanish (conversational)",
        exp=[dict(role="Cashier (part-time)", org="Fresh Valley Market", dates="Jun 2025 – now", text="Check out about 120 customers a shift with a balanced cash drawer every time\nTrained 3 new cashiers on the register and the store's return rules\nWork 15 hours a week during school and 30 in summer, with no missed shifts\nNamed employee of the month in March 2026 for kind comments from customers"),
             dict(role="Volunteer Tutor", org="City Public Library", dates="Sep 2024 – May 2025", text="Tutored 6 middle school students in math every week; 5 raised their grade by a letter\nMade a set of 20 practice worksheets the library still hands out\nKept a weekly progress sheet for all 6 students and shared it with their parents"),
             dict(role="Babysitter", org="Self-employed", dates="Jun 2023 – now", text="Look after 3 children from 2 families after school and on weekend evenings\nHelp with homework, make simple meals and leave a daily note for the parents, 10 hours a week")],
        proj=[dict(name="Build Lead, Robotics Club", link="2024 – 2026", text="Led a team of 8 that built the club's robot and placed 3rd of 24 teams in the regional event\nTaught 10 new members to use the CAD software and the 3D printer"),
              dict(name="Captain, Varsity Soccer", link="2023 – 2026", text="Played midfield for 3 seasons and captained the team of 22 in senior year\nOrganized 2 weekend car washes that raised $1,800 for team travel")],
        edu=[dict(what="High School Diploma, GPA 3.7", org="Lincoln High School", dates="Expected Jun 2027")], titles=dict(proj="Activities")),
    "denise": dict(name="Denise Carter", title="Program Analyst", email="denise.carter@example.com", phone="(555) 010-0314", place="Arlington, VA", links="",
        summary="Program analyst with twelve years in federal benefits programs. Turns processing data into decisions: a backlog review that cut average claim time from 112 to 71 days, dashboards read by 40 supervisors and procedures used by 220 claims staff. Briefs senior leaders every month and writes files that pass audits without follow-up questions.",
        skills="Program evaluation, Data analysis, Excel, Power BI, SQL, Federal budget process, Performance measures, Policy writing, Process improvement, Strategic planning, Audit liaison, Briefing senior leaders",
        exp=[dict(role="Program Analyst, GS-0343-12", org="Mid-Atlantic Benefits Center", dates="Mar 2021 – now", text="Full time, 40 hours a week\nAnalyze processing data for 14 benefit programs in SQL and Power BI and brief the center director monthly\nLed a backlog review that cut the average claim time from 112 to 71 days in one year\nWrote 3 standard operating procedures now used by 220 claims staff\nSet 12 performance measures for the center's strategic plan and report them to headquarters quarterly\nAnswered 30 audit and oversight requests with complete files; none came back for more information"),
             dict(role="Management Analyst, GS-0343-09/11", org="Regional Veterans Services Office", dates="Jun 2016 – Feb 2021", text="Full time, 40 hours a week\nBuilt the office's first Power BI dashboard of open cases, read by 40 supervisors\nPrepared the office's $18M budget request with the finance team for 4 years\nMapped the appeals process with Lean tools and removed 4 hand-offs, saving 9 days per appeal"),
             dict(role="Student Trainee (Budget), GS-0599-05", org="Regional Veterans Services Office", dates="Jun 2014 – May 2016", text="Part time, 20 hours a week\nTracked spending against 6 budget lines in Excel and flagged variances over 5% to the budget officer\nDrafted 15 answers to budget questions from the regional director")],
        edu=[dict(what="M.P.A., Public Administration", org="George Mason University", dates="2016"), dict(what="B.A. in Political Science", org="University of Maryland", dates="2013")],
        cert=[dict(name="Lean Six Sigma Green Belt", org="ASQ", date="2019"), dict(name="FAC-COR Level I", org="Federal Acquisition Institute", date="2022")]),
    "jordan": dict(name="Jordan Rivera", title="Human Resources Coordinator", email="jordan.rivera@example.com", phone="(555) 010-0325", place="Austin, TX", links="linkedin.com/in/jordan-rivera-example",
        summary="Moving into human resources after eight years managing restaurant teams. Hired, scheduled and trained more than 150 people, kept first-90-day turnover at half the company rate, and finished an HR certificate in 2025.",
        skills="Recruiting, Onboarding, Scheduling, Payroll basics, Employee relations, Training, BambooHR, Spanish",
        proj=[dict(name="Hiring, onboarding and training", link="", text="Hired about 150 hourly staff in seven years; first-90-day turnover was 18% against 35% company-wide\nWrote a 2-week onboarding plan now used in 6 of the company's restaurants\nTrained 12 shift leads in coaching conversations; 8 were later promoted\nCompleted I-9 forms and E-Verify checks for every hire, with no errors in 2 internal audits"),
              dict(name="Scheduling, payroll and employee relations", link="", text="Built weekly schedules for teams of up to 40 and kept labor cost within 1% of budget for 3 years\nChecked hours and tips for payroll every two weeks with no late payments\nHandled about 20 staff complaints a year, documented each and settled all but 2 without escalation")],
        exp=[dict(role="General Manager", org="Riverbend Kitchen", dates="Apr 2021 – now", text="Run a 40-person restaurant with $3.1M in yearly sales, open 7 days a week from breakfast to late\nCut kitchen turnover from 60% to 32% a year with fixed schedules and twice-yearly pay reviews\nGrew sales 14% in 2025 while holding labor cost at 29% of sales"),
             dict(role="Assistant Manager", org="Lone Star Grill", dates="May 2018 – Mar 2021", text="Ran shifts of 15 staff and handled all hiring for the front of the house, about 30 hires a year\nPlanned takeout-only shifts in 2020 that kept 25 of 28 staff employed"),
             dict(role="Shift Supervisor", org="Pecan Street Coffee House", dates="Jun 2016 – Apr 2018", text="Led shifts of 6 baristas, trained 10 new hires and counted the till at every close")],
        edu=[dict(what="B.A. in Communication", org="Texas State University", dates="2017")],
        cert=[dict(name="aPHR (Associate Professional in Human Resources)", org="HRCI", date="2025")], titles=dict(proj="Key results")),
    "elena": dict(name="Elena Petrova", title="Ph.D. Candidate, Molecular Biology", email="elena.petrova@example.com", phone="(555) 010-0336", place="Madison, WI", links="orcid.org/0000-0000-0000-0000",
        summary="Molecular biologist studying how plant roots respond to drought. Three published papers, two of them as first author, and three years of teaching genetics; seeking a postdoctoral position from fall 2027.",
        # the languages stay in Skills (23 Dec 2026): as a Languages section of their own they ran the sheet 30 px past the end of its Letter page
        skills="RNA-seq, CRISPR-Cas9, qPCR, Confocal microscopy, Root imaging, R, Python, Snakemake, Grant writing, Teaching, Russian (native), German (basic)",
        edu=[dict(what="Ph.D. in Molecular Biology", org="University of Wisconsin–Madison", dates="Expected 2027"), dict(what="B.S. in Biology, summa cum laude", org="University of Minnesota", dates="2020")],
        proj=[dict(name="Root gene networks under drought stress (first author)", link="doi.org/10.5555/example-2025", text="Published 2025; mapped 340 genes that switch on in maize roots within 6 hours of drought"),
              dict(name="A faster CRISPR screen for root traits (first author)", link="doi.org/10.5555/example-2024", text="Published 2024; cut the time to screen a mutant line from 8 weeks to 3"),
              dict(name="Root hair density and water uptake in sorghum (third author)", link="doi.org/10.5555/example-2023", text="Published 2023; ran the confocal imaging for 1,200 root samples")],
        exp=[dict(role="Graduate Research Assistant", org="Root Biology Lab", dates="Sep 2020 – now", text="Run drought experiments on 3 maize lines in growth chambers, about 2,000 plants a year\nMentored 5 undergraduate researchers; 2 are co-authors and 3 went on to graduate school\nBuilt the lab's RNA-seq pipeline in Snakemake and manage a $60,000 yearly sequencing budget\nWrote the methods and preliminary data for a $750,000 grant renewed in 2025"),
             dict(role="Graduate Teaching Assistant, Genetics", org="Department of Genetics", dates="Sep 2021 – May 2024", text="Taught 4 lab sections of 24 students a term; teaching rating 4.8 of 5\nWrote 10 new lab exercises still used in the course"),
             dict(role="Visiting Researcher (summer)", org="Lower Rhine Plant Research Institute, Cologne", dates="Jun 2023 – Aug 2023", text="Learned live root imaging in soil columns and collected 300 root scans used in the 2025 paper")],
        cert=[dict(name="Graduate Research Fellowship", org="National research fund", date="2022")],
        titles=dict(proj="Publications", exp="Research and teaching experience", cert="Grants and fellowships")),
    "malik": dict(name="Malik Johnson", title="Marketing Coordinator", email="malik.johnson@example.com", phone="(555) 010-0347", place="Atlanta, GA", links="linkedin.com/in/malik-johnson-example",
        summary="Marketing graduate with a six-month internship, ten months of social media for a local bakery and 18 months of freelance clients. Writes, schedules and measures campaigns; grew the bakery's Instagram from 900 to 6,400 followers.",
        skills="Social media, Email marketing, Copywriting, Canva, CapCut, Google Analytics 4, Meta Business Suite, Mailchimp, Basic SEO, Excel, Short-form video, Content calendars",
        edu=[dict(what="B.B.A. in Marketing, GPA 3.5", org="Georgia State University", dates="2025")],
        exp=[dict(role="Freelance Social Media Manager", org="Self-employed", dates="Jul 2025 – now", text="Run social media for 3 local businesses, about 40 posts and 12 short videos a month\nRaised a gym's class bookings from Instagram by 35% in 4 months with weekly member stories\nCut a salon's ad cost per booking from $14 to $8 by testing 6 versions of each ad\nReport results to all 3 clients every month from Google Analytics and Meta Business Suite"),
             dict(role="Marketing Intern", org="Peachtree Events Co.", dates="Jan 2025 – Jun 2025", text="Wrote and scheduled 120 social posts for 9 events; ticket sales from social rose by 22%\nSet up 4 weekly email reports in Mailchimp that the team still uses\nWrote the copy for 14 event pages on the company website"),
             dict(role="Social Media Assistant (part-time)", org="Crumb & Kettle Bakery", dates="Mar 2024 – Dec 2024", text="Grew Instagram followers from 900 to 6,400 with 3 posts a week and local partnerships\nRan a holiday preorder campaign that sold out 350 cake orders in 2 weeks")],
        proj=[dict(name="Campaign plan for a campus food pantry", link="", text="Led a team of 4 in a class project; the pantry used the plan and doubled its visitors in a term"),
              dict(name="LinkedIn marketing tips series", link="2025", text="Posted 30 short marketing tips; 3 passed 20,000 views and brought in 2 freelance clients")],
        cert=[dict(name="Google Analytics Certification", org="Google Skillshop", date="2025"), dict(name="Content Marketing Certification", org="HubSpot Academy", date="2025")]),
    "chloe": dict(name="Chloe Kim", title="Finance Student", email="chloe.kim@example.com", phone="(555) 010-0358", place="Ann Arbor, MI", links="linkedin.com/in/chloe-kim-example",
        summary="Third-year finance student looking for a summer 2027 internship in corporate finance or banking. Manages a $25,000 slice of the student investment fund, interned at a securities firm in Seoul and works 12 hours a week at a credit union. Builds clean Excel models and writes research notes in English and Korean.",
        skills="Excel, Financial modeling, Financial statements, Valuation (DCF and comparables), Bloomberg Terminal, Capital IQ, PowerPoint, Research writing, Python basics",
        edu=[dict(what="B.B.A. in Finance, GPA 3.7", org="University of Michigan", dates="Expected May 2028")],
        proj=[dict(name="Analyst, Student Investment Fund", link="2025 – now", text="Pitched 3 stocks to the fund's committee; 2 were bought and are up 14% on average\nTrack a $25,000 part of the fund and write its monthly report\nBuilt a DCF model of a regional bank that the committee now uses as a template"),
              dict(name="Finalist, undergraduate finance case competition", link="2026", text="Valued a mid-size retailer with a team of 3 and placed 2nd of 30 teams")],
        exp=[dict(role="Summer Analyst Intern", org="Mapo River Securities, Seoul", dates="Jun 2026 – Aug 2026", text="Updated earnings models for 6 Korean consumer companies every week\nTranslated 4 research reports from Korean into English for overseas clients\nWrote a Python script that pulls daily prices for 80 stocks into Excel, saving the desk an hour a day\nPresented a note on Korean cosmetics exporters to 12 analysts"),
             dict(role="Teller (part-time)", org="Huron Valley Credit Union", dates="Sep 2025 – now", text="Handle about 80 transactions a shift with no cash differences since starting\nOpened 30 new member accounts and explained the credit union's savings plans to each\nReferred 12 members to the loan team; 7 of them took out a car or home loan"),
             dict(role="Math Tutor (part-time)", org="Self-employed", dates="Sep 2023 – May 2024", text="Tutored 5 high school students in algebra and calculus each week; all 5 passed their AP exams")],
        lang=[dict(name="English", level="Native"), dict(name="Korean", level="Fluent")]),
    "darnell": dict(name="Darnell Price", title="Logistics Operations Manager", email="darnell.price@example.com", phone="(555) 010-0369", place="Fayetteville, NC", links="linkedin.com/in/darnell-price-example",
        summary="Logistics manager with 10 years of U.S. Army supply experience, moving into civilian operations. Ran a warehouse and vehicle fleet holding $45M in equipment with 99.8% inventory accuracy, led teams of up to 32 and cut parts wait times from 6 days to 2. Holds a Secret clearance and a Lean Six Sigma Green Belt.",
        skills="Warehouse operations, Inventory control, Fleet management, Team leadership, Budgeting, Safety programs, Hazardous materials, SAP, Lean Six Sigma, Secret clearance",
        exp=[dict(role="Logistics Supervisor (Staff Sergeant)", org="U.S. Army", dates="Jan 2020 – Sep 2025", text="Managed a warehouse and motor pool holding $45M in equipment, 99.8% accurate at every yearly audit\nLed 32 people across 3 shifts and trained 9 of them into team leads\nCut the time to fill a parts request from 6 days to 2 by reorganizing the warehouse layout\nRan a $1.2M yearly supply budget in SAP and closed each year within 1% of plan\nKept 120 trucks and trailers 94% ready for use, above the 90% standard, with weekly maintenance"),
             dict(role="Supply Sergeant (Sergeant)", org="U.S. Army", dates="Jun 2017 – Dec 2019", text="Ordered and tracked supplies for a unit of 600 with SAP\nPlanned the shipping of 140 vehicles for an overseas move with no losses\nCut excess stock by $380,000 by returning unused parts to central supply"),
             dict(role="Supply Specialist (Specialist)", org="U.S. Army", dates="Jun 2015 – May 2017", text="Received, stored and issued about 400 items a week with hand scanners\nHandled fuel and hazardous materials with no safety incident in 2 years\nTrained 6 new team members on the inventory system and forklift safety")],
        cert=[dict(name="Lean Six Sigma Green Belt", org="ASQ", date="2023"), dict(name="Certified Supply Chain Professional (CSCP)", org="ASCM", date="2025"), dict(name="OSHA 30-Hour General Industry", org="OSHA Training Institute", date="2024")],
        edu=[dict(what="B.S. in Business Administration", org="Fayetteville State University", dates="2024")],
        proj=[dict(name="Volunteer, county food bank warehouse", link="2025 – now", text="Set up first-in, first-out stock rotation for a food bank moving 200,000 lb of food a month")]),
    "oliver": dict(name="Oliver Bennett", title="Marketing Executive", email="oliver.bennett@example.com", phone="07700 900555", place="Manchester, UK", links="linkedin.com/in/oliver-bennett-example",
        summary="Marketing executive with seven years in travel and media. I plan and run campaigns from brief to report across paid social, search and email; my last summer campaign brought 4,800 bookings at a cost per booking 30% under target. I manage agencies and budgets of up to £350,000, and write most of my own copy.",
        skills="Campaign planning, Paid social, Google Ads, SEO, HubSpot, Email marketing, Copywriting, Budget management, GA4 reporting, Stakeholder management, French (good working knowledge)",
        exp=[dict(role="Marketing Executive", org="Pennine Travel Group", dates="Feb 2022 – now", text="Run 12 campaigns a year with a budget of £350,000\nThe 2025 summer campaign brought 4,800 bookings at a cost per booking 30% under target\nRebuilt the email programme in HubSpot; open rates rose from 19% to 31%, email bookings by 24%\nCut wasted Google Ads spend by £40,000 a year by pausing 600 low-intent keywords\nBrief and manage 2 agencies and a freelance designer, with every campaign live on its planned date"),
             dict(role="Marketing Assistant", org="Castlefield Media", dates="Sep 2019 – Jan 2022", text="Wrote copy for 40 client websites and the monthly reports for 6 accounts\nGrew one client's organic search traffic by 65% in a year with 30 optimised landing pages\nOrganised 4 client webinars with an average of 300 sign-ups"),
             dict(role="Marketing Placement", org="Aire Valley Events", dates="Jul 2017 – Jun 2018", text="Ran the social media of a festival of 12,000 visitors during my placement year\nWrote 25 press releases, 6 of them picked up by regional papers")],
        edu=[dict(what="BA (Hons) Marketing, 2:1", org="University of Leeds", dates="2019"), dict(what="A levels: Business (A), English Literature (B), Mathematics (B)", org="Sixth form college, Bolton", dates="2015")],
        cert=[dict(name="Certificate in Professional Marketing", org="Chartered Institute of Marketing", date="2021"), dict(name="Google Ads Search Certification", org="Google", date="2024")],
        interests="Fell running, five-a-side football, food photography", titles=dict(summary="Personal statement")),
    "natalie": dict(name="Natalie Brooks", title="Senior Operations Manager", email="natalie.brooks@example.com", phone="(555) 010-0381", place="Phoenix, AZ", links="linkedin.com/in/natalie-brooks-example",
        summary="Operations leader with 15 years in distribution and e-commerce fulfillment. Runs a 400-person site on a $38M budget; opened a second center on time and under budget, cut cost per order by 23% over three years and lowered recordable injuries by 46%. Has trained 11 supervisors who now run sites or departments of their own.",
        skills="Operations strategy, Distribution centers, E-commerce fulfillment, Labor planning, WMS (Manhattan and Blue Yonder), Budgeting and P&L, Lean and Six Sigma, Automation projects, Safety programs, Vendor management, Union and non-union workforces, Team building",
        exp=[dict(role="Senior Operations Manager", org="Desert Sun Fulfillment", dates="Mar 2021 – now", text="Run a 600,000 sq ft fulfillment center with 400 staff and a $38M yearly budget, shipping for 9 retail brands\nCut cost per order by 23% in three years with new pick paths, slotting by sales velocity and labor planning in the WMS, saving about $4.1M a year at today's volume\nOpened a second center on time and 4% under budget; it now ships 40,000 orders a day with 210 staff\nLowered recordable injuries by 46% with a safety team of floor staff and a near-miss reporting app\nLed a $6.5M sortation and conveyor project that raised peak capacity from 55,000 to 80,000 orders a day and paid back in 22 months, with no lost days during installation"),
             dict(role="Operations Manager", org="Canyon Retail Distribution", dates="Jan 2017 – Feb 2021", text="Managed 3 shifts and 180 people in a distribution center serving 210 stores in 4 states\nRaised on-time store deliveries from 91% to 98.5% with fixed dock schedules and a daily carrier call\nLed the move to a new warehouse management system with no lost shipping days and inventory accuracy above 99.5%, training 180 people in 6 weeks\nCut temporary labor spend by $1.1M a year by cross-training 60 associates on 3 jobs each\nOpened a returns area inside the building that processes 4,000 returns a day within 48 hours"),
             dict(role="Area Manager", org="Valley Grocers Logistics", dates="Jun 2013 – Dec 2016", text="Ran inbound receiving for 120 trucks a day across 40 dock doors with a team of 70 on 2 shifts\nCut average unload time from 75 to 50 minutes with a dock appointment system\nSet up the site's first cycle-count program, raising inventory accuracy from 97% to 99.4%\nTrained 14 supervisors in a weekly leadership class; 6 of them became managers within 3 years"),
             dict(role="Supervisor", org="Valley Grocers Logistics", dates="Jul 2011 – May 2013", text="Supervised a night shift of 25 in order picking at 99.5% accuracy and the lowest overtime of the 4 shifts\nCut mispicks by half with a daily 10-minute check of the 50 most-missed items\nWrote the shift's first standard work guides for 8 picking tasks")],
        proj=[dict(name="Peak season playbook", link="2024 – 2025", text="Wrote the hiring, training and staffing plan for peak season: 350 seasonal staff hired and trained in 6 weeks each year, with 3 hiring fairs and a buddy for every new starter\nOn-time shipping held at 99.2% through both peaks, against 96% the year before"),
              dict(name="Regional safety council", link="2022 – now", text="Chair a council of 6 site leaders that shares near-miss data each month; recordable injuries across the 6 sites fell 31% in two years, and 2 of its fixes became company standards"),
              dict(name="Community college training partnership", link="2023 – now", text="Set up a forklift and WMS course with a local community college; 85 graduates hired so far, 70% still employed after a year, against 45% of other new hires"),
              dict(name="WMS selection committee", link="2020", text="Scored 4 warehouse systems against 60 requirements with IT and finance; the chosen system went live 2 weeks early and on budget, with 99.7% accuracy in its first month")],
        edu=[dict(what="B.S. in Supply Chain Management", org="Arizona State University", dates="2011"), dict(what="Executive program in operations leadership, 6 weeks", org="Business school executive education", dates="2020")],
        cert=[dict(name="Certified in Logistics, Transportation and Distribution (CLTD)", org="ASCM", date="2019"), dict(name="Certified Six Sigma Black Belt", org="ASQ", date="2022"), dict(name="OSHA 30-Hour General Industry", org="OSHA Training Institute", date="2018"), dict(name="Operations Leader of the Year (company award)", org="Desert Sun Fulfillment", date="2024")],
        lang=[dict(name="English", level="Native"), dict(name="Spanish", level="Professional working")],
        interests="Hiking, coaching youth soccer, mentoring new supervisors through a regional logistics association"),
    "sam": dict(name="Sam Carter", title="Graphic Designer", email="sam.carter@example.com", phone="(555) 010-0392", place="Portland, OR", links="behance.net/sam-carter-example",
        summary="Graphic designer with six years in brand and packaging. Designs systems that print well and read fast: a 24-product snack range now on shelves in 1,200 stores, brand guidelines for 7 clients and print files that went a full year without a reprint. Comfortable from first sketch to press check.",
        skills="Brand identity, Packaging, Typography, Art direction, Adobe Illustrator, InDesign, Photoshop, Figma, Print production, Color management, Dielines, Brand guidelines, Press checks",
        exp=[dict(role="Graphic Designer", org="Northfork Studio", dates="May 2022 – now", text="Designed packaging for a 24-product snack range, now in 1,200 stores; sales grew 40% in its first year\nBuilt brand guidelines for 7 clients, each used by their own teams without us\nPrepare print files for 3 printers; reprints for errors fell to zero in 2025 with a 20-point preflight\nRedesigned a coffee roaster's identity across 60 items, from bags to delivery vans, in 10 weeks\nPresent concepts to clients and get approval in 2 rounds on average instead of 4"),
             dict(role="Junior Designer", org="Willamette Print & Design", dates="Jun 2020 – Apr 2022", text="Laid out 30 menus, brochures and signs a month for local businesses\nSet up InDesign templates that cut the layout time of a menu from 3 hours to 1\nRan press checks for 50 print jobs and matched brand colors within agreed limits"),
             dict(role="Design Intern", org="Tall Fir Press", dates="Jun 2019 – Sep 2019", text="Hand-set and printed 40 runs of wedding and event invitations on a letterpress\nDesigned 12 posters for local bands, 3 of them shown in a city poster show\nMixed custom ink colors for 15 jobs and kept a color log the shop still uses")],
        proj=[dict(name="Fernwood display typeface", link="behance.net/sam-carter-example", text="Drew a display typeface of 340 glyphs and sold 150 licenses in its first year"),
              dict(name="Bike festival identity", link="2023", text="Designed 6 posters and 40 street banners for a city bike festival, which kept the design for 3 years")],
        edu=[dict(what="B.F.A. in Graphic Design", org="Portland State University", dates="2020")]),
}

# Every template page answers these, in its own words (the name is put in: {tn} is the whole phrase of names(), 23 Dec 2026, so the
# Academic CV page no longer asked "Is the Academic CV resume template free?"; "Fill it in in the resume builder" read as a slip)
COMMON_QA = [
    ("Is the {tn} free?", "Yes. Fill it in with the resume builder and download it as a PDF or a Word file for free, with no account, no trial and no watermark. Without an account nothing you type is uploaded: the resume stays in your browser. Signed in, it is also kept in your account, the same on every device."),
    ("Can I change the color and the font of the {name} template?", "Yes, under Design in the builder: one of eight heading colors or the template's own, the template's font or Inter, Arial, Georgia or Times New Roman, the text size, the line spacing, and US Letter or A4 paper."),
]

# who a template suits, in a sentence (23 Dec 2026): the level labels lowercased into "It suits student or first job, experienced, senior or
# manager candidates" read badly
LEVEL_WHO = {("entry",): "students and people looking for a first job", ("mid",): "experienced candidates", ("senior",): "senior candidates and managers",
             ("entry", "mid"): "students, first-job seekers and experienced candidates", ("mid", "senior"): "experienced and senior candidates, managers included",
             ("entry", "senior"): "students and first-job seekers, and senior candidates", ("entry", "mid", "senior"): "candidates at every level, from a first job to a senior role"}


def names(t):
    """(name, phrase) of a template inside a sentence (23 Dec 2026): the name as its search phrase spells it ("Entry-level", where the
    builder's label is "Entry level": the page read "Entry-level resume template: Entry level, free" and "Who the Entry level template
    suits"), and the phrase "<name> resume template", or "<name> template" for a CV ("Is the UK CV resume template free?")."""
    nm, ti = t["name"], t["title"]
    i = ti.lower().replace("-", " ").find(nm.lower().replace("-", " "))
    if i >= 0: nm = ti[i].upper() + ti[i + 1:i + len(nm)]
    return nm, nm + (" template" if nm.endswith("CV") else " resume template")


MONTH_RX = None


def e(s):
    return html.escape(str(s or ""), quote=True)


def _lines(t):
    return [ln.lstrip("-•* ").strip() for ln in str(t or "").split("\n") if ln.lstrip("-•* ").strip()]


def _ul(t):
    ls = _lines(t)
    return "<ul>" + "".join(f"<li>{e(ln)}</li>" for ln in ls) + "</ul>" if ls else ""


def _months(dates):
    """'Apr 2021 – now' -> (first month, last month) as month numbers since year 0, the last month counts; None when the dates cannot be read or
    hold two periods. The same as resume.js range() (docx_test.js compares them)."""
    import datetime, re
    mon = dict(jan=1, feb=2, mar=3, apr=4, may=5, jun=6, jul=7, aug=8, sep=9, oct=10, nov=11, dec=12)
    today = datetime.date.today()                # the local day, as the browser's
    def ym(t, end):
        t = t.strip().lower()
        if re.fullmatch(r"now|present|current|today|ongoing|date|to date", t): return today.year, today.month
        if re.match(r"(?:spring|summer|fall|autumn|winter)\b", t, re.A): return None
        t = re.sub(r"['’](\d{2})$", lambda m: ("19" if int(m[1]) > today.year % 100 else "20") + m[1], t, flags=re.A)
        if m := re.search(r"(\d{1,2})\s*[/.]\s*(\d{4})", t, re.A): return int(m[2]), int(m[1])
        if m := re.search(r"(\d{4})[/.](\d{1,2})$", t, re.A): return int(m[1]), int(m[2])
        if (m := re.search(r"([a-z]{3})[a-z]*\.?\s+(\d{4})", t, re.A)) and m[1] in mon: return int(m[2]), mon[m[1]]
        m = re.search(r"(\d{4})", t, re.A)
        return (int(m[1]), 12 if end else 1) if m else None
    from resume_docx import WS
    s = re.sub(WS, " ", ",".join(map(str, dates)) if isinstance(dates, list) else str(dates or ""))          # JavaScript's spaces, and its \b and \d (re.A)
    parts = re.split(r"\s*(?:–|—|-|\b(?:to|until|through|till)\b)\s*(?=[a-z0-9'’])", re.sub(r"\b((?:19|20)\d{2})-(\d{1,2})\b(?![/.]\d)", r"\1/\2", s, flags=re.A), flags=re.I | re.A)
    if len(parts) < 2 or len(re.findall(r"\b(?:19|20)\d{2}\b|['’]\d{2}\b", s, re.A)) > 2 or len(parts) > 2 and re.search(r"[,;&]|\band\b", s, re.I | re.A): return None
    a, b = ym(parts[0], False), ym(parts[-1], True)
    if not a or not b: return None
    r = (a[0] * 12 + a[1], b[0] * 12 + b[1])
    return r if r[1] >= r[0] and r[1] - r[0] < 600 else None


def union(rs):
    """Months worked in all, overlapping jobs counted once (resume.js union()): [(first month, last month) or None, ...] -> a number."""
    total, cur = 0, None
    for r in sorted(r for r in rs if r):
        if cur and r[0] <= cur[1] + 1: cur = (cur[0], max(cur[1], r[1]))
        else:
            if cur: total += cur[1] - cur[0] + 1
            cur = r
    return total + (cur[1] - cur[0] + 1 if cur else 0)


def _span(n):
    y, m = divmod(n, 12)
    return " ".join(x for x in ((f"{y} yr" + ("s" if y != 1 else "")) if y else "", (f"{m} mo" + ("s" if m != 1 else "")) if m else "") if x)


# the builder's own section headings (resume.js SECNAME), and the first word of each item of a template's "order" -> the section it names (23 Dec 2026, for test())
SECNAME = {"summary": "Summary", "exp": "Experience", "proj": "Projects", "edu": "Education", "cert": "Certifications", "skills": "Skills", "lang": "Languages", "interests": "Interests"}
ORDER_WORD = {"summary": "summary", "personal": "summary", "experience": "exp", "research": "exp", "projects": "proj", "publications": "proj", "leadership": "proj",
              "activities": "proj", "key": "proj", "education": "edu", "certifications": "cert", "grants": "cert", "skills": "skills", "languages": "lang", "interests": "interests"}
# the order of the sections, as resume.js ORDERS: Student and Traditional put school first, Skills first puts the skills under the summary
ORDERS = {"std": ["summary", "exp", "proj", "edu", "cert", "skills", "lang", "interests"], "student": ["summary", "edu", "proj", "exp", "skills", "cert", "lang", "interests"],
          "traditional": ["summary", "edu", "exp", "proj", "cert", "skills", "lang", "interests"], "hybrid": ["summary", "skills", "exp", "proj", "cert", "edu", "lang", "interests"], "harvard": ["summary", "edu", "exp", "proj", "cert", "skills", "lang", "interests"], "highschool": ["summary", "edu", "exp", "proj", "skills", "cert", "interests", "lang"], "federal": ["summary", "exp", "edu", "cert", "skills", "proj", "lang", "interests"], "functional": ["summary", "skills", "proj", "exp", "edu", "cert", "lang", "interests"], "academic": ["summary", "edu", "proj", "exp", "cert", "skills", "lang", "interests"], "entry": ["summary", "edu", "exp", "proj", "skills", "cert", "lang", "interests"], "internship": ["summary", "edu", "proj", "exp", "skills", "cert", "lang", "interests"], "veteran": ["summary", "skills", "exp", "cert", "edu", "proj", "lang", "interests"]}


def sheet_html(d, tpl):
    """The inner HTML of a sheet (class "rbs tpl-<tpl>"), the same markup as resume.js sheetHtml(), so the gallery shows what the builder makes."""
    from resume_docx import job_label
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
            exp += f'<div class="pv-item"><div class="pv-top"><strong>{e(job_label(x))}</strong><span>{e(x["dates"])}</span></div>{_ul(x.get("text"))}</div>'
    proj = "".join(f'<div class="pv-item"><div class="pv-top"><strong>{e(x["name"])}</strong><span>{e(x.get("link"))}</span></div>{_ul(x.get("text"))}</div>' for x in d.get("proj") or [])
    cert = "".join(f'<div class="pv-item"><div class="pv-top"><strong>{e(x["name"])}' + (f', {e(x["org"])}' if x.get("org") else "") + f'</strong><span>{e(x.get("date"))}</span></div></div>' for x in d.get("cert") or [])
    edu = "".join(f'<div class="pv-item"><div class="pv-top"><strong>{e(x["what"])}' + (f', {e(x["org"])}' if x.get("org") else "") + f'</strong><span>{e(x.get("dates"))}</span></div></div>' for x in d.get("edu") or [])
    lang = [e(x["name"]) + (f' ({e(x["level"])})' if x.get("level") else "") for x in d.get("lang") or []]
    skills = [s.strip() for s in str(d.get("skills") or "").split(",") if s.strip()]
    total = union(spans)
    T = lambda k: e((d.get("titles") or {}).get(k) or SECNAME[k])     # a renamed heading, as resume.js titleOf() (23 Dec 2026: every sample said "Projects")
    S = {"summary": f'<p class="pv-h">{T("summary")}</p><p>{e(d["summary"])}</p>' if d.get("summary") else "",
         "exp": (f'<p class="pv-h">{T("exp")}' + (f" <small>{_span(total)}</small>" if tl and total else "") + "</p>" + exp) if exp else "",
         "proj": f'<p class="pv-h">{T("proj")}</p>' + proj if proj else "", "edu": f'<p class="pv-h">{T("edu")}</p>' + edu if edu else "", "cert": f'<p class="pv-h">{T("cert")}</p>' + cert if cert else "",
         "skills": (f'<p class="pv-h">{T("skills")}</p>' + ('<p class="pv-tags">' + "".join(f"<span>{e(k)}</span>" for k in skills) + "</p>" if tl else "<p>" + " · ".join(e(k) for k in skills) + "</p>")) if skills else "",
         "lang": f'<p class="pv-h">{T("lang")}</p>' + "<p>" + " · ".join(lang) + "</p>" if lang else "", "interests": f'<p class="pv-h">{T("interests")}</p><p>{e(d["interests"])}</p>' if d.get("interests") else ""}
    order = ORDERS.get(tpl, ORDERS["std"])
    return (f'<div class="pv-head"><p class="pv-name">{e(d.get("name") or "Your name")}</p>' + (f'<p class="pv-title">{e(d["title"])}</p>' if d.get("title") else "")
            + (f'<p class="pv-contact">{contact}</p>' if contact else "") + "</div>" + "".join(S[k] for k in order))


def sheet(t):
    """The template filled with its person, as the element the gallery and the page show (aria-hidden: the page says in words what it shows)."""
    a4 = " a4" if t.get("paper") == "a4" else ""         # 23 Dec 2026: the UK CV page promises A4, and its picture was Letter (resume.css .rbs.a4)
    return f'<div class="rbs tpl-{t["id"]}{a4}" aria-hidden="true">{sheet_html(PEOPLE[t["person"]], t["id"])}</div>'


def test_css(css):
    """23 Dec 2026: the words of 23 templates came apart in the saved PDF ("wi t h", "Toron t o"): Chrome writes a variable font into a PDF as
    drawings. The sheet uses plain cuts of the same fonts, and capitals spread wider than .1em are read as single letters."""
    import re
    rules = [l for l in css.split("\n") if l.startswith(".rbs") and ".pane-empty" not in l]      # .pane-empty: the hint of an empty preview, not the sheet
    assert len(rules) > 100, len(rules)
    for l in rules:
        assert not re.search(r'"(Inter|JetBrains Mono|Schibsted Grotesk|Public Sans|Hanken Grotesk|Outfit)"', l), ("a variable font on the resume sheet", l[:120])
        for v in re.findall(r"letter-spacing:(-?[\d.]+)em", l):
            assert float(v) <= .1, ("letters too far apart to be read as a word in the PDF", l[:120])
    return True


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
        # 23 Dec 2026: "Sections, in order" named sections the sample did not show (the Academic CV's "research and publications" over a
        # block titled Projects, "interests" left out of the list while the Two-page sample ends with them). Each item of the order now
        # names the template's sections in its own order, and a word other than the builder's heading is the heading of its sample.
        items = [x.strip().lower() for x in t["order"].split(",")]
        keys = [ORDER_WORD[x.split()[0]] for x in items]
        assert keys == ORDERS.get(t["id"], ORDERS["std"]), (t["id"], keys)
        ti = p.get("titles") or {}
        assert set(ti) <= set(SECNAME) and all(0 < len(v) <= 40 for v in ti.values()), t["id"]       # as resume.js fill() keeps them
        for k, x in zip(keys, items):
            w = x.split()[0]
            assert (ti[k].lower().split()[0] == w) if k in ti else (w == SECNAME[k].lower()), (t["id"], k, x, ti.get(k))
        assert t["level"] in LEVEL_WHO, t["id"]
        assert t.get("paper", "letter") in ("letter", "a4"), t["id"]
        assert "classic" not in t["style"] or any(f in t["font"] for f in ("Georgia", "Times", "Garamond")), ("tagged Classic serif, set in", t["id"], t["font"])   # 23 Dec 2026: Veteran, in Arial
    nm = {t["id"]: names(t) for t in TEMPLATES}
    assert nm["entry"] == ("Entry-level", "Entry-level resume template") and nm["cv"] == ("UK CV", "UK CV template"), nm
    assert nm["academic"] == ("Academic CV", "Academic CV template") and nm["hybrid"] == ("Skills first", "Skills first resume template") and nm["developer"][0] == "Developer", nm
    h = sheet_html(PEOPLE["elena"], "academic")
    assert ">Publications<" in h and ">Projects<" not in h and ">Grants and fellowships<" in h, h[:300]
    assert ">Personal statement<" in sheet_html(PEOPLE["oliver"], "cv") and ' a4"' in sheet(next(t for t in TEMPLATES if t["id"] == "cv"))
    if js_text is not None:
        import re
        m = re.search(r"var TPLS = \[(.*?)\];", js_text, re.S)
        js_ids = re.findall(r"'(\w+)'", m.group(1)) if m else []
        assert js_ids == ids, ("assets/resume.js TPLS and resume_templates.TEMPLATES differ", js_ids, ids)
        for k, v in ORDERS.items():                            # the section order of each template is the same in resume.js
            assert k + ": [" + ", ".join(f"'{x}'" for x in v) + "]" in js_text, ("resume.js ORDERS differs", k)
        assert all(f"{k}: '{v}'" in js_text for k, v in SECNAME.items()), "resume.js SECNAME differs"
    return True


if __name__ == "__main__":
    from pathlib import Path
    test((Path(__file__).parent / "assets" / "resume.js").read_text())
    test_css((Path(__file__).parent / "assets" / "resume.css").read_text(encoding="utf-8"))
    print(f"resume_templates: {len(TEMPLATES)} templates, {len(PEOPLE)} people, all checks passed")
