"""/guides/resume-lesson-plan/ (25 Dec 2026): a lesson of 45 minutes on writing a first resume, for teachers, with four worksheets, two practice
postings and two pages for the teacher, as a PDF and as a Word file.

Why: teachers search for "resume lesson plan" and "resume worksheet for students" and find PDF files of ten years ago, sites that ask to join, or
lessons of several days. What we have and they do not: postings of real first jobs, open today. Collections of teaching material take a lesson, not a
set of templates.

The words of the sheets stand here once: docx() makes the Word file from them, html() the pages the PDF is printed from, render() the page of the site.
The PDF is printed by hand (Chrome, Letter, no header) and kept in lesson_files/ with the mark of the words it was printed from: test() fails when the
words have changed since. The made-up postings are marked as made up, and their answers
are on a page of the teacher, not on the page students get."""
import hashlib
import html as _html
import io
import zipfile
from pathlib import Path

SLUG = "resume-lesson-plan"
DIR = Path(__file__).parent / "lesson_files"                       # the printed PDF, a picture of its pages and words.txt, the mark of the words in them
PDF, DOCX = "resume-lesson-plan-worksheets.pdf", "resume-lesson-plan-worksheets.docx"
SOURCE = "Free to copy, change and hand out (CC BY 4.0). Source: jobseveryhour.com/guides/resume-lesson-plan"

BUILDER = "jobseveryhour.com/resume"
ROWS = 9                                                           # lines of the table on sheet 1
POSTINGS = [("Crew Member, part time", "Lakeside Cinema (a made-up posting for practice)",
             "We are looking for friendly, reliable people for our evening and weekend team. You will sell tickets and snacks, handle cash and card payments, keep the lobby and the theaters clean, "
             "and help guests find their seats. You must be at least 16, free to work Fridays and Saturdays until 11 PM, and able to stand for most of a shift. Experience with customers is a plus, "
             "and we train you on the job. Spanish is welcome. $15.50 an hour and free movies."),
            ("Garden Center Helper, spring and summer", "Maple Street Plants (a made-up posting for practice)",
             "Our garden center needs a helper on Saturdays and Sundays from April to August. You will water the plants, unload deliveries, carry bags of soil to customers’ cars and keep the paths swept. "
             "You have to be 16 or older, able to lift 40 pounds, and ready to work outside in heat and light rain. You will talk with customers all day, so a friendly manner matters. If you know plants "
             "or have used a cash register, tell us. $16 an hour, 12 to 16 hours a week.")]
WARM = ("Responsible for helping customers.", "Rang up about 60 customers a shift and answered their questions in English and Spanish.")
PLAN = [("0–5", "Warm-up", "Put two lines on the board: “" + WARM[0] + "” and “" + WARM[1] + "” Ask: which of the two people would you call first, and why? Let the class find the two things the second line has: something done, and a number.", ""),
        ("5–13", "Read a posting", "In pairs, students read one real posting, or one of the two practice postings. They write down what it asks for, mark each point as a must or a plus, and pick three words of the posting to use themselves. The duties count as musts.", "Sheet 1"),
        ("13–23", "Take stock", "Each student fills in what they have done at school, in clubs and teams, at home, as a volunteer, for pay. Walk around and ask: how many, how often, who relied on you? Then they turn three of the answers into resume lines.", "Sheet 2"),
        ("23–35", "Write the draft", "Everything goes on one page: contact line, objective, education, experience and activities, skills. On paper, or in the free resume builder at " + BUILDER + ", which needs no account.", "Sheet 3"),
        ("35–42", "Partner check", "Partners swap drafts, go through the eight points, fill in the rubric and name one line to make stronger. The writer changes that line at once.", "Sheet 4"),
        ("42–45", "Exit ticket", "Two or three students read their best line aloud. Everyone writes down one thing to add before the next class. Homework: copy the draft cleanly, or type it and save it as a PDF, and have an adult read it.", "")]
STOCK = [("School", "a project, a class you did well in, a prize"), ("Club or team", "sports, band, theater, robotics, student council"), ("Volunteering", "library, food bank, place of worship, a school event"),
         ("Home and neighbors", "care for brothers, sisters or grandparents, pets, yards"), ("Paid work", "babysitting, lawns, a summer job, a family business"), ("Made or fixed", "a website, clothes, a bike, videos, a garden")]
DRAFT = [("Name", 1, ""), ("City and state, phone, a plain email address", 1, "No street address, birth date or photo."),
         ("Objective", 2, "One sentence: the job you want, what you bring, when you are free."), ("Education", 2, "School, city, the month and year you will graduate. Two or three classes that fit the job, and the GPA if it helps."),
         ("Experience and activities", 8, "The newest first. For each: what it was, where, from when to when, and one or two lines that begin with a verb."), ("Skills", 2, "Languages, programs, tools, a license or certificate. Only what you could show tomorrow.")]
CHECK = ["The name, phone number and email address are there and can be read.", "The email address is a plain one.", "The objective names the job.", "Every line under experience begins with a verb.",
         "At least three lines have a number in them.", "Three words come from the posting, and they are true.", "It fits on one page.", "I have read it once more, only for spelling."]
RUBRIC = [("Fits the posting", "Three or more of the posting’s own words, all true", "One or two of them", "None yet"),
          ("Says what was done", "Every line begins with a verb and has a result or a number", "Most lines do", "Mostly “responsible for” or single words"),
          ("Complete and easy to read", "All parts of sheet 3, one page, one style", "One part missing, or crowded", "Two or more parts missing"),
          ("Correct", "No mistakes in spelling, dates or phone number", "One to three mistakes", "Four or more")]
KEY = [("Musts", "friendly and reliable; at least 16; free on Fridays and Saturdays until 11 PM; able to stand for most of a shift", "a friendly manner; 16 or older; free on Saturdays and Sundays from April to August; able to lift 40 pounds; ready to work in heat and light rain"),
       ("Duties (count as musts)", "sell tickets and snacks, handle payments, keep the place clean, help guests", "water plants, unload deliveries, carry soil to the cars, sweep the paths, talk with customers"),
       ("Pluses", "experience with customers; Spanish", "knows plants; has used a cash register"),
       ("Words worth using, if true", "reliable, friendly, guests, cash, clean, evening, weekend", "customers, plants, outside, lift, friendly, weekend")]
KEY_HEAD = ("", "Crew Member", "Garden Center Helper")
LINES = [("Helped at the school store", "Sold snacks and supplies to about 40 students a day at the school store and counted the cash box after lunch"),
         ("Babysitting", "Looked after two children, 4 and 7, every Friday evening for a year: cooked dinner, helped with homework, got them to bed on time"),
         ("Played basketball", "Trained four days a week for three seasons on the junior varsity team and taught the drills to six new players"),
         ("Good with computers", "Set up and repaired phones and laptops for five neighbors")]
STUCK = ["Who would notice if you did not show up for a day?", "What do you do every week without being told?", "What have people asked you for help with?", "What have you made, fixed, cooked, grown or organized?"]

ANSWERS = "Answers to the practice postings"
REAL = "Better still: print two or three real postings in the week of the lesson. The page of this lesson lists first jobs that are open."

# ---------------------------------------------------------------- the Word file
X = lambda s: _html.escape(str(s), quote=False)
_GREEN, _GRAY, _LINE = "15803D", "5B6660", "B9C2BC"


def _r(t, b=False, i=False, sz=21, color=""):
    return (f'<w:r><w:rPr>{"<w:b/>" if b else ""}{"<w:i/>" if i else ""}{f"""<w:color w:val="{color}"/>""" if color else ""}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
            f'<w:t xml:space="preserve">{X(t)}</w:t></w:r>')


def _p(runs="", style="", before=0, after=80, brk=False, line=0, keep=False):
    return (f'<w:p><w:pPr>{f"""<w:pStyle w:val="{style}"/>""" if style else ""}{"<w:keepNext/>" if keep else ""}{"<w:pageBreakBefore/>" if brk else ""}'
            f'<w:spacing w:before="{before}" w:after="{after}"{f""" w:line="{line}" w:lineRule="auto\"""" if line else ""}/></w:pPr>{runs}</w:p>')


def _cell(w, inner, shade="", span=1):
    return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{f"""<w:gridSpan w:val="{span}"/>""" if span > 1 else ""}{f"""<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>""" if shade else ""}</w:tcPr>{inner}</w:tc>')


def _table(widths, rows, head=None, height=0):
    b = "".join(f'<w:{s} w:val="single" w:sz="6" w:space="0" w:color="{_LINE}"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    out = (f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{b}</w:tblBorders><w:tblLayout w:type="fixed"/>'
           '<w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr>'
           f'<w:tblGrid>{"".join(f"""<w:gridCol w:w="{w}"/>""" for w in widths)}</w:tblGrid>')
    if head: out += '<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' + "".join(_cell(w, _p(_r(h, b=True, sz=19), after=0), "EAF4EE") for w, h in zip(widths, head)) + "</w:tr>"
    for r in rows:
        out += (f'<w:tr><w:trPr><w:cantSplit/>{f"""<w:trHeight w:val="{height}" w:hRule="atLeast"/>""" if height else ""}</w:trPr>'
                + "".join(_cell(w, c if c.startswith("<w:p>") else _p(_r(c, sz=20), after=0)) for w, c in zip(widths, r)) + "</w:tr>")
    return out + "</w:tbl>" + _p(after=60)


def _head(n, title, text, brk):
    return _p(_r(n, b=True, sz=19, color=_GREEN), after=20, brk=brk, keep=True) + _p(_r(title, b=True, sz=34), "Heading1", after=60, keep=True) + _p(_r(text, sz=21, color=_GRAY), after=140)


def _who():
    return _p(_r("Name ______________________________     Date ______________", sz=20), after=160)


def docx():
    W = 10080
    d = [_head("FOR THE TEACHER", "Write a first resume in 45 minutes", "Grades 9 to 12, community college, adult education and job programs. For each student: sheets 1 to 4 and a pen. For each pair: one posting, a real one or the page with two practice postings. Computers are optional.", False),
         _table([1100, 1700, 6180, 1100], [(a, _p(_r(t, b=True, sz=20), after=0), x, s or "—") for a, t, x, s in PLAN], ("Minutes", "Step", "What happens", "Sheet")),
         _p(_r("If a student says “I have nothing to write,” ask", b=True, sz=22), after=50, keep=True)] + [_p(_r("•  " + x, sz=20), after=20) for x in STUCK]
    d += [_head("FOR THE TEACHER", ANSWERS, REAL, True),
          _table([2080, 4000, 4000], [(_p(_r(a, b=True, sz=20), after=0), x, y) for a, x, y in KEY], KEY_HEAD),
          _p(_r("From a weak line to a strong one", b=True, sz=22), after=60, keep=True), _table([3000, 7080], LINES, ("What students write first", "What it can become"))]
    d += [_head("PRACTICE POSTINGS", "Two first jobs to read", "Choose one. Both employers are made up, the wording is that of real postings.", True)]
    for t, c, x in POSTINGS: d.append(_table([W], [(_p(_r(t, b=True, sz=24), after=10) + _p(_r(c, i=True, sz=19, color=_GRAY), after=80) + _p(_r(x, sz=23), after=60, line=320),)]) + _p(after=160))
    d += [_head("SHEET 1", "Read a job posting", "Read the posting twice. The first time for the job, the second time with a pen.", True), _who(),
          _p(_r("Job title and employer: ________________________________________________________________", sz=20), after=140),
          _table([4400, 1500, 4180], [("", "☐ must   ☐ plus", "")] * ROWS, ("What the posting asks for", "Must or plus?", "Can I show it? Where did I do it?"), 760),
          _p(_r("Three words of the posting that are also true of me:", b=True, sz=21), after=160), _p(_r("1. _______________________    2. _______________________    3. _______________________", sz=20))]
    d += [_head("SHEET 2", "What I have already done", "A resume is not only for paid jobs. Write something in at least four of the boxes.", True), _who(),
          _table([2900, 3900, 3280], [(_p(_r(a, b=True, sz=20), after=10) + _p(_r(x, sz=17, color=_GRAY), after=0), "", "") for a, x in STOCK], ("Where", "What did I do? Begin with a verb", "How many, how often, how long?"), 860),
          _p(_r("Turn three of them into resume lines: ", b=True, sz=21) + _r("verb + what + number", b=True, sz=21, color=_GREEN), after=60, keep=True),
          _p(_r("Like this: " + LINES[0][1] + ".", i=True, sz=19, color=_GRAY), after=160)] + [_p(_r(f"{k}. " + "_" * 78, sz=20), after=170) for k in (1, 2, 3)]
    d += [_head("SHEET 3", "My one-page draft", "Write small and leave out what does not help for this job.", True),
          _table([W], [(_p(_r(t, b=True, sz=21) + (_r("   " + x, sz=17, color=_GRAY) if x else ""), after=0) + "".join(_p(after=0, line=300) for _ in range(k)),) for t, k, x in DRAFT])]
    d += [_head("SHEET 4", "Partner check", "Read your partner’s draft for one minute, the way an employer does. Then answer.", True), _p(_r("Draft of ______________________     Read by ______________________", sz=20), after=140),
          _table([8680, 700, 700], [(x, "☐", "☐") for x in CHECK], ("", "Yes", "Not yet")),
          _table([2280, 2900, 2600, 2300], [(_p(_r(a, b=True, sz=20), after=0), x, y, z) for a, x, y, z in RUBRIC], ("", "3 points", "2 points", "1 point")),
          _p(_r("Points: _____ of 12", b=True, sz=21), after=120), _p(_r("The line I would make stronger: " + "_" * 58, sz=20), after=160), _p(_r("How: " + "_" * 84, sz=20), after=0)]
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    top = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    doc = (top + f'<w:document {ns}><w:body>{"".join(d)}<w:sectPr><w:footerReference w:type="default" r:id="rId2"/><w:pgSz w:w="12240" w:h="15840"/>'
           '<w:pgMar w:top="900" w:right="1080" w:bottom="900" w:left="1080" w:header="500" w:footer="480" w:gutter="0"/></w:sectPr></w:body></w:document>')
    h = lambda k, sz: (f'<w:style w:type="paragraph" w:styleId="Heading{k}"><w:name w:val="heading {k}"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:outlineLvl w:val="{k - 1}"/></w:pPr>'
                       f'<w:rPr><w:b/><w:sz w:val="{sz}"/></w:rPr></w:style>')
    styles = (top + f'<w:styles {ns}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:sz w:val="21"/><w:lang w:val="en-US"/></w:rPr></w:rPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>' + h(1, 34) + h(2, 26) + "</w:styles>")
    foot = top + f'<w:ftr {ns}>{_p(_r(SOURCE, sz=15, color=_GRAY), after=0)}</w:ftr>'
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    files = {"[Content_Types].xml": top + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
             '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
             '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
             '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
             "_rels/.rels": top + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/officeDocument" Target="word/document.xml"/>'
             '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
             "docProps/core.xml": top + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
             '<dc:title>Resume lesson plan with worksheets</dc:title><dc:creator>Jobs Every Hour</dc:creator><dc:language>en-US</dc:language></cp:coreProperties>',
             "word/document.xml": doc, "word/styles.xml": styles, "word/footer1.xml": foot,
             "word/_rels/document.xml.rels": top + f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="{rel}/styles" Target="styles.xml"/>'
             f'<Relationship Id="rId2" Type="{rel}/footer" Target="footer1.xml"/></Relationships>'}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, t in files.items():
            i = zipfile.ZipInfo(n, (2026, 12, 25, 0, 0, 0)); i.external_attr = 0o644 << 16
            z.writestr(i, t.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return buf.getvalue()


# ---------------------------------------------------------------- the pages the PDF is printed from
CSS = """@page{size:Letter;margin:0}*{box-sizing:border-box}body{margin:0;font:400 10.6pt/1.42 "Sheet Inter",Inter,Arial,sans-serif;color:#17211b;-webkit-print-color-adjust:exact}
.pg{position:relative;width:8.5in;height:11in;padding:.62in .7in .7in;page-break-after:always;overflow:hidden}.pg:last-child{page-break-after:auto}
.k{display:inline-block;padding:3pt 9pt;border-radius:99pt;background:#15803d;color:#fff;font-weight:700;font-size:8.4pt;letter-spacing:.05em}
h1{margin:7pt 0 3pt;font-size:23pt;line-height:1.12;letter-spacing:-.02em;font-weight:700}h2{margin:13pt 0 5pt;font-size:12.4pt;font-weight:700}.in{margin:0 0 11pt;color:#55625b;font-size:10.8pt}
.who{position:absolute;top:.66in;right:.7in;font-size:9.4pt;color:#55625b}.who i{display:inline-block;width:1.45in;border-bottom:.8pt solid #9aa69f;margin:0 0 0 5pt}.who i+i,.who b+i{margin-right:0}
table{width:100%;border-collapse:separate;border-spacing:0;border:.9pt solid #c3ccc6;border-radius:8pt;overflow:hidden;table-layout:fixed}td,th{padding:6pt 9pt;border:0 solid #d5dcd7;border-width:.8pt 0 0 .8pt;text-align:left;vertical-align:top}
tr:first-child>*{border-top:0}tr>:first-child{border-left:0}th{background:#eaf4ee;font-size:9pt;font-weight:700}td small{display:block;color:#66736c;font-size:8.6pt;line-height:1.35;margin-top:1pt}
.bx{display:inline-block;width:10pt;height:10pt;border:1pt solid #7d8982;border-radius:2.4pt;vertical-align:-1.4pt;margin-right:4pt}.ln{border-bottom:.8pt solid #9aa69f;height:25pt;display:flex;align-items:flex-end;padding-bottom:3pt;color:#55625b}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:16pt}.post{border:.9pt solid #c3ccc6;border-left:4pt solid #15803d;border-radius:8pt;padding:10pt 13pt}.post b{font-size:12.4pt}.post i{display:block;color:#66736c;margin:0 0 5pt;font-size:9.4pt}.post p{margin:0}.big{padding:16pt 20pt;margin:0 0 20pt}.big b{font-size:15pt}.big p{font-size:12.6pt;line-height:1.62}
ul{margin:0;padding:0 0 0 14pt}li{margin:0 0 2pt}.dr{border:1.1pt solid #c3ccc6;border-radius:10pt;height:8.35in;display:flex;flex-direction:column}.dr>div{padding:7pt 12pt;border-top:.8pt solid #d5dcd7}.dr>div:first-child{border-top:0}
.dr b{font-size:11pt}.dr small{color:#66736c;font-size:8.8pt;margin-left:7pt}.ft{position:absolute;left:.7in;right:.7in;bottom:.36in;color:#7a867f;font-size:7.6pt;display:flex;justify-content:space-between}.pt{margin:10pt 0 0;font-weight:700}"""


def html(fonts=""):
    e = lambda s: _html.escape(str(s))
    tb = lambda ws, head, rows, h="": (f'<table><colgroup>{"".join(f"""<col style="width:{w}%">""" for w in ws)}</colgroup>' + (f'<tr>{"".join(f"<th>{e(x)}</th>" for x in head)}</tr>' if head else "")
                                       + "".join(f'<tr{f""" style="height:{h}\"""" if h else ""}>{"".join(f"<td>{c}</td>" for c in r)}</tr>' for r in rows) + "</table>")
    who = '<p class="who">Name<i></i> &nbsp; Date<i style="width:.8in"></i></p>'
    top = lambda k, t, x, w="": f'<span class="k">{k}</span>{w}<h1>{e(t)}</h1><p class="in">{e(x)}</p>'
    pages = [
        top("FOR THE TEACHER", "Write a first resume in 45 minutes", "Grades 9 to 12, community college, adult education and job programs. For each student: sheets 1 to 4 and a pen. For each pair: one posting, a real one or the page with two practice postings. Computers are optional.")
        + tb((10, 16, 62, 12), ("Minutes", "Step", "What happens", "Sheet"), [(f"<b>{a}</b>", f"<b>{e(t)}</b>", e(x), e(s) or "—") for a, t, x, s in PLAN])
        + "<h2>If a student says “I have nothing to write,” ask</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in STUCK) + "</ul>",
        top("FOR THE TEACHER", ANSWERS, REAL) + tb((20, 40, 40), KEY_HEAD, [(f"<b>{e(a)}</b>", e(x), e(y)) for a, x, y in KEY])
        + "<h2>From a weak line to a strong one</h2>" + tb((30, 70), ("What students write first", "What it can become"), [(e(a), e(x)) for a, x in LINES]),
        top("PRACTICE POSTINGS", "Two first jobs to read", "Choose one. Both employers are made up, the wording is that of real postings.")
        + "".join(f'<div class="post big"><b>{e(a)}</b><i>{e(b)}</i><p>{e(c)}</p></div>' for a, b, c in POSTINGS),
        top("SHEET 1", "Read a job posting", "Read the posting twice. The first time for the job, the second time with a pen.", who) + '<div class="ln" style="margin:0 0 12pt">Job title and employer:</div>'
        + tb((42, 17, 41), ("What the posting asks for", "Must or plus?", "Can I show it? Where did I do it?"), [("", '<span class="bx"></span>must<br><span class="bx"></span>plus', "")] * ROWS, "41pt")
        + '<h2>Three words of the posting that are also true of me</h2><div class="three"><div class="ln">1.</div><div class="ln">2.</div><div class="ln">3.</div></div>',
        top("SHEET 2", "What I have already done", "A resume is not only for paid jobs. Write something in at least four of the boxes.", who)
        + tb((27, 41, 32), ("Where", "What did I do? Begin with a verb", "How many, how often, how long?"), [(f"<b>{e(a)}</b><small>{e(x)}</small>", "", "") for a, x in STOCK], "52pt")
        + f'<h2>Turn three of them into resume lines: <span style="color:#15803d">verb + what + number</span></h2><p class="in" style="margin:0">Like this: {e(LINES[0][1])}.</p>' + "".join(f'<div class="ln" style="height:27pt">{k}.</div>' for k in (1, 2, 3)),
        top("SHEET 3", "My one-page draft", "Write small and leave out what does not help for this job.") + '<div class="dr">'
        + "".join(f'<div style="flex:{f} 1 0"><b>{e(t)}</b>{f"<small>{e(x)}</small>" if x else ""}</div>' for (t, _, x), f in zip(DRAFT, (1, 1, 1.5, 1.9, 6.6, 1.9))) + "</div>",
        top("SHEET 4", "Partner check", "Read your partner’s draft for one minute, the way an employer does. Then answer.", '<p class="who">Draft of<i style="width:1.2in"></i> &nbsp; Read by<i style="width:1.2in"></i></p>')
        + tb((78, 10, 12), ("", "Yes", "Not yet"), [(e(x), '<span class="bx"></span>', '<span class="bx"></span>') for x in CHECK]) + '<div style="height:12pt"></div>'
        + tb((22, 28, 26, 24), ("", "3 points", "2 points", "1 point"), [(f"<b>{e(a)}</b>", e(x), e(y), e(z)) for a, x, y, z in RUBRIC])
        + '<p class="pt">Points: ______ of 12</p><div class="ln">The line I would make stronger:</div><div class="ln">How:</div>']
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Resume lesson plan with worksheets</title><style>{fonts}{CSS}</style></head><body>'
            + "".join(f'<div class="pg">{p}<div class="ft"><span>{e(SOURCE)}</span><span>{k}</span></div></div>' for k, p in enumerate(pages, 1)) + "</body></html>")


# ---------------------------------------------------------------- the page of the site
TITLE = "Resume lesson plan: a first resume in 45 minutes, with worksheets"
DESC = "A free 45-minute resume lesson plan for high school and adult classes: worksheets, a rubric, two practice postings with answers, real first jobs. PDF, Word."
LEAD = ("The plan is for one class period and ends with a one-page draft in every student’s hands. Students start from a job posting instead of a blank page, write down what they have already done, and turn three of those "
        "things into lines an employer can check.")
SHORT = ("Compare two resume lines on the board (5 minutes), read a job posting in pairs (8), list what each student has done at school, at home and in clubs (10), write a one-page draft (12), let partners check it with a list "
         "and a rubric (7), and end with the best lines read aloud (3). The four worksheets, two practice postings and their answers are in one file, free to print and change.")
FAQ = [("Is the resume lesson plan free to use in class?", "Yes. The plan and the worksheets are under the Creative Commons Attribution license (CC BY 4.0): print them, change them, post them on your class page, and keep the line with the source. No account and no email address are needed."),
       ("What grade is this lesson for?", "Grades 9 to 12. It also works in community college, adult education and job programs, because every example takes work without pay, school and family duties as seriously as a paid job."),
       ("What if a student has no work experience?", "That is the usual case, and sheet 2 is made for it. School projects, teams, volunteering, care for brothers and sisters, babysitting and repairs all count when the line says what was done and how often."),
       ("Do students need computers?", "No. The draft fits on paper. With computers, students can type it straight into the free resume builder on this site: it needs no account, saves a PDF or a Word file, and what they type stays in the browser."),
       ("Can the lesson be split into two class periods?", "Yes. Stop after sheet 2. For the second class, students find a posting themselves and fill in a new sheet 1 for it at home. In class they write the draft from it and do the partner check."),
       ("How do I grade the resumes?", "Sheet 4 has a rubric of four rows with 1 to 3 points each, 12 points in all: fits the posting, says what was done, complete and easy to read, correct.")]
MORE = (("guides/high-school-resume/", "High school resume: sections and examples"), ("resume-templates/student/", "Student resume template"), ("guides/jobs-for-teens/", "Jobs for teens: rules and first jobs"))
CC = "https://creativecommons.org/licenses/by/4.0/"


def sizes():
    return (DIR / PDF).stat().st_size, len(docx())


def write(out):
    """The two files and the picture of the pages, beside the page itself."""
    d = Path(out) / "guides" / SLUG
    d.mkdir(parents=True, exist_ok=True)
    (d / PDF).write_bytes((DIR / PDF).read_bytes()); (d / DOCX).write_bytes(docx()); (d / "pages.jpg").write_bytes((DIR / "pages.jpg").read_bytes())


def render(jobs, e, P, ages=False):
    """jobs: [(address, title, employer, place, pay)] of real first jobs that are open today, for the class to read. ages: whether the list of jobs for 16-year-olds exists today."""
    kb = lambda n: f"{max(1, round(n / 1024))} KB"
    a, b = sizes()
    u = f"{P}/guides/{SLUG}/"
    tw = lambda head, rows: '<div class="tablewrap"><table><tr>' + "".join(f"<th>{e(x)}</th>" for x in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>"
    st = lambda x: f"<strong>{e(x)}</strong>"
    h = (f'<div class="adv-short"><span>Short answer</span><p>{e(SHORT)}</p></div>'
         f'<h2>Download the resume lesson and its worksheets</h2><p><a class="btn primary" href="{u}{PDF}" download>PDF to print, 7 pages</a> <a class="btn ghost" href="{u}{DOCX}" download>Word file to change</a></p>'
         f'<p class="note">US Letter. PDF {kb(a)}, Word {kb(b)}. License: <a href="{CC}" rel="license nofollow noopener">CC BY 4.0</a>, free to copy, change and hand out with the source line.</p>'
         f'<p><a href="{u}{PDF}"><img src="{u}pages.jpg" width="1200" height="776" loading="lazy" decoding="async" style="width:100%;height:auto;border:1px solid var(--line);border-radius:14px" '
         'alt="The seven pages of the lesson: the plan, the answers, two practice postings, and worksheets 1 to 4"></a></p>'
         "<h2>The resume lesson plan, minute by minute</h2>" + tw(("Minutes", "Step", "What happens", "Sheet"), [(st(x), st(t), e(w), e(s) or "–") for x, t, w, s in PLAN]))
    if jobs:
        h += ("<h2>Real first jobs to read in class today</h2><p>In each of these open postings the employer names a minimum age of 16 or younger. Print two or three from your own area: a real employer, real hours and real pay hold a class better than an invented ad.</p>"
              + tw(("Job", "Employer", "Place", "Pay"), [(f'<a href="{P}{x}">{e(t)}</a>', e(c), e(pl), e(pay) or "not stated") for x, t, c, pl, pay in jobs])
              + (f'<p><a class="btn ghost" href="{P}/jobs-for-16-year-olds/">All open jobs for 16-year-olds</a></p>' if ages else ""))
    h += (f"<h2>Two practice postings and what students should find in them</h2><p>Use one of these if there is no time to print real postings. Both employers are made up.</p>"
          + "".join(f"<blockquote><p>{st(t)}<br>{e(c)}</p><p>{e(x)}</p></blockquote>" for t, c, x in POSTINGS)
          + tw(KEY_HEAD, [(st(x), e(w), e(v)) for x, w, v in KEY])
          + "<h2>From a weak resume line to a strong one</h2><p>The rule on sheet 2 is verb, what, number. These four show how much is hiding in two words.</p>" + tw(("What students write first", "What it can become"), [(e(x), e(w)) for x, w in LINES])
          + "<h2>When a student says “I have nothing to write”</h2><ul class=\"adv-list\">" + "".join(f"<li>{e(x)}</li>" for x in STUCK) + "</ul>"
          + "<h2>A rubric for a first resume</h2>" + tw(("", "3 points", "2 points", "1 point"), [(st(x), e(p3), e(p2), e(p1)) for x, p3, p2, p1 in RUBRIC])
          + f'<div class="adv-tool"><div><b>Student resume template</b><p>Education and activities first. Students fill it in on a phone or a computer and download the PDF free, with no account.</p></div>'
            f'<a class="btn primary go" href="{P}/resume-templates/student/">Open it, free<i aria-hidden="true"></i></a></div>'
          + '<h2>Questions teachers ask about this resume lesson</h2><dl class="qa">' + "".join(f"<div><dt>{e(q)}</dt><dd>{e(x)}</dd></div>" for q, x in FAQ) + "</dl>")
    return h


def head_ld(json, full, site, today):
    u = f"{full}/guides/{SLUG}/"
    d = {"@context": "https://schema.org", "@type": "LearningResource", "name": TITLE, "description": DESC, "url": u, "inLanguage": "en-US", "learningResourceType": ["Lesson plan", "Worksheet"], "educationalLevel": "High school",
         "teaches": "Writing a first resume", "timeRequired": "PT45M", "isAccessibleForFree": True, "license": CC, "datePublished": "2026-12-25", "dateModified": today,
         "audience": {"@type": "EducationalAudience", "educationalRole": "teacher"}, "publisher": {"@type": "Organization", "name": site, "url": full + "/"},
         "encoding": [{"@type": "MediaObject", "contentUrl": u + PDF, "encodingFormat": "application/pdf"},
                      {"@type": "MediaObject", "contentUrl": u + DOCX, "encodingFormat": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}]}
    f = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": x}} for q, x in FAQ]}
    return "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("</", "<\\/") + "</script>" for x in (d, f))


def mark():
    return hashlib.sha256(html().encode()).hexdigest()[:16]


def test():
    import xml.dom.minidom
    z = zipfile.ZipFile(io.BytesIO(docx()))
    for n in z.namelist(): xml.dom.minidom.parseString(z.read(n))
    assert z.testzip() is None and docx() == docx()
    mins = [tuple(map(int, a.split("–"))) for a, *_ in PLAN]
    assert mins[0][0] == 0 and mins[-1][1] == 45 and all(x[1] == y[0] for x, y in zip(mins, mins[1:]))
    assert len(RUBRIC) * 3 == 12 and html().count('class="pg"') == 7 and 70 <= len(DESC) <= 170
    assert (DIR / "words.txt").read_text().strip() == mark(), "the words of the sheets have changed: print the PDF again (html() in Chrome, Letter, no header), draw pages.jpg, write mark() into words.txt"


if __name__ == "__main__":
    test(); print("resume_lesson.py: ok")
