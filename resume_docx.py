"""A real Word file (.docx, Office Open XML) of a resume, the same file the builder's Word button makes (assets/resume.js docxOf), so a
template page can offer its sample as a download: one click, no account (23 Dec 2026). Paragraphs only, no tables: the section titles
are Word headings, the bullets are a real list, the dates sit on a right tab, and the template's font, accent colour and centred header
carry over. The template colours (TAC) and serif set are read from assets/resume.js, so the two cannot drift apart.

23 Dec 2026: a template page says "The Word file is this sample", and every sample came out at 11 pt in Calibri on US Letter with the
builder's default headings. Now the sample also takes the template's own text size and spacing (read from assets/resume.css, so Compact
is smaller than Two-page), Arial for the templates set in Inter (as the builder's own "Inter" choice already gave), the paper of the
template (A4 for the UK CV), the black bars of Monochrome and the grey bands of the UK CV, and a sample's renamed headings (d["titles"],
as resume.js titleOf). The builder's Word button (resume.js docxOf) still draws those templates with its defaults."""
import io
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

_JS = (Path(__file__).parent / "assets" / "resume.js").read_text(encoding="utf-8")
TAC = dict(re.findall(r"(\w+): '(#[0-9a-fA-F]{6})'", re.search(r"var TAC = \{(.*?)\}", _JS).group(1)))
SERIF = set(re.findall(r"(\w+): 1", re.search(r"var SERIF = \{(.*?)\}", _JS).group(1)))
# the templates that set their own text size on the sheet (.rbs.tpl-compact{--fs:12.5px;...;line-height:1.4}) -> (size in CSS px, line
# spacing in the builder's Word terms: the sheet's default 1.5 is the Word file's default 1.4, 23 Dec 2026)
_CSS = (Path(__file__).parent / "assets" / "resume.css").read_text(encoding="utf-8")
TFS = {k: (float(fs), round(float(lh) - 0.1, 2)) for k, fs, lh in re.findall(r"\.rbs\.tpl-(\w+)\{--fs:([\d.]+)px;[^}]*?line-height:([\d.]+)", _CSS)}
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
P = "http://schemas.openxmlformats.org/package/2006/"
MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def _x(v):
    v = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", "" if v is None else str(v))
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def job_label(v):
    return " · ".join(x for x in (v.get("role"), v.get("org")) if x)


def _lines(t):
    return [l for l in (re.sub(r"^[-•*\s]+", "", x).strip() for x in str(t or "").split("\n")) if l]


def font_of(tpl, font=""):
    f = {"inter": "Arial", "arial": "Arial", "georgia": "Georgia", "times": "Times New Roman"}.get(font)
    if f: return f
    if tpl == "harvard": return "Garamond"
    if tpl in ("traditional", "basic", "federal"): return "Times New Roman"
    if tpl in SERIF: return "Georgia"
    if tpl == "developer": return "Consolas"
    return "Arial"          # Simple, Clean, Veteran, the UK CV, and the templates set in Inter (23 Dec 2026: those were Calibri, while the builder's own "Inter" choice gives Arial, the nearer shape)


def docx(d, tpl, orders, paper="letter", fs=None, lh=None):
    """The bytes of the .docx for resume data d (the builder's shape) drawn in template tpl; orders is the section order per template.
    fs and lh default to the template's own (TFS), else 14 px and 1.4."""
    ac = (d.get("col") or TAC.get(tpl) or "#111111").lstrip("#")[:6] or "111111"
    font = font_of(tpl, d.get("font") or "")
    fs, lh = fs or TFS.get(tpl, (14, 1.4))[0], lh or TFS.get(tpl, (14, 1.4))[1]
    hp, line = round(fs * 11 / 14 * 2), round(240 * lh / 1.2)
    big = lambda n: round(n * fs / 14)          # the name and the headings grow and shrink with the text, as on the sheet
    pw, ph = (11906, 16838) if paper == "a4" else (12240, 15840)
    mar = 720
    tw = pw - 2 * mar

    def run(text, b=False, sz=None, color=None):
        pr = ("<w:b/>" if b else "") + (f'<w:color w:val="{color}"/>' if color else "") + (f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' if sz else "")
        return "<w:r>" + (f"<w:rPr>{pr}</w:rPr>" if pr else "") + f'<w:t xml:space="preserve">{_x(text)}</w:t></w:r>'

    def para(runs, style=None, keep=False, num=False, tab=False, center=False, before=None, after=None):
        pr = (f'<w:pStyle w:val="{style}"/>' if style else "") + ("<w:keepNext/>" if keep else "") + ('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>' if num else "")
        pr += f'<w:tabs><w:tab w:val="right" w:pos="{tw}"/></w:tabs>' if tab else ""
        if before is not None or after is not None: pr += f'<w:spacing w:before="{before or 0}" w:after="{60 if after is None else after}"/>'
        pr += '<w:jc w:val="center"/>' if center else ""
        return f"<w:p><w:pPr>{pr}</w:pPr>{runs}</w:p>"

    center = tpl in ("executive", "elegant", "traditional", "harvard")
    body = []
    contact = " · ".join(x for x in [d.get("email"), d.get("phone"), d.get("place")] + [s.strip() for s in str(d.get("links") or "").split(",")] if x)
    if d.get("name"):
        body.append(para(run(d["name"], b=True, sz=big(40), color=ac if tpl in ("accent", "professional", "fresh", "heritage", "creative", "veteran", "duotone") else "111111"),
                         style="Title", center=center, after=40))
    if d.get("title"): body.append(para(run(d["title"], sz=hp + 4), center=center, after=40))
    if contact: body.append(para(run(contact, sz=hp - 2, color="555555"), center=center, after=120))
    head = lambda t: body.append(para(run(t), style="Heading1", keep=True))
    T = lambda k, t: (d.get("titles") or {}).get(k) or t        # a renamed heading (23 Dec 2026: the Academic CV's papers sat under "Projects")
    top = lambda l, r: body.append(para(run(l, b=True) + ("<w:r><w:tab/></w:r>" + run(r, color="555555") if r else ""), tab=True, keep=True, before=80, after=20))
    bullets = lambda t: [body.append(para(run(l), num=True, after=20)) for l in _lines(t)]
    plain = lambda t: body.append(para(run(t), after=60))

    def summary():
        if d.get("summary"): head(T("summary", "Summary")); plain(d["summary"])

    def exp():
        l = [v for v in d.get("exp") or [] if v.get("role") or v.get("org") or v.get("text")]
        if l:
            head(T("exp", "Experience"))
            for v in l: top(job_label(v), v.get("dates")); bullets(v.get("text"))

    def proj():
        l = [v for v in d.get("proj") or [] if v.get("name") or v.get("text")]
        if l:
            head(T("proj", "Projects"))
            for v in l: top(v.get("name") or "", v.get("link")); bullets(v.get("text"))

    def edu():
        l = [v for v in d.get("edu") or [] if v.get("what") or v.get("org")]
        if l:
            head(T("edu", "Education"))
            for v in l: top(", ".join(x for x in (v.get("what"), v.get("org")) if x), v.get("dates"))

    def cert():
        l = [v for v in d.get("cert") or [] if v.get("name")]
        if l:
            head(T("cert", "Certifications"))
            for v in l: top(", ".join(x for x in (v.get("name"), v.get("org")) if x), v.get("date"))

    def skills():
        l = [s.strip() for s in str(d.get("skills") or "").split(",") if s.strip()]
        if l: head(T("skills", "Skills")); plain(" · ".join(l))

    def lang():
        l = [v["name"] + (f' ({v["level"]})' if v.get("level") else "") for v in d.get("lang") or [] if v.get("name")]
        if l: head(T("lang", "Languages")); plain(" · ".join(l))

    def interests():
        if d.get("interests"): head(T("interests", "Interests")); plain(d["interests"])

    S = dict(summary=summary, exp=exp, proj=proj, edu=edu, cert=cert, skills=skills, lang=lang, interests=interests)
    for k in orders.get(tpl, orders["std"]): S[k]()

    plain_h, swiss_h = tpl in ("simple", "basic"), tpl == "swiss"      # the elements stay in the order the schema sets: Word refuses a file otherwise
    h_style = ("<w:pPr><w:keepNext/>" + ("" if plain_h else f'<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="{"CCCCCC" if tpl == "minimal" else "999999" if tpl == "clean" else "111111" if swiss_h else ac}"/></w:pBdr>')
               + '<w:spacing w:before="220" w:after="80"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr>' + ("" if tpl == "minimal" else "<w:b/>")
               + ("" if plain_h or swiss_h else "<w:smallCaps/>" if tpl == "professional" else "<w:caps/>")
               + f'<w:color w:val="{"444444" if tpl == "minimal" else "111111" if tpl == "clean" or plain_h or swiss_h else ac}"/>'
               + ("" if plain_h or tpl == "professional" else '<w:spacing w:val="20"/>') + f'<w:sz w:val="{big(22 if plain_h else 24 if tpl == "professional" else 20)}"/></w:rPr>')
    band = {"mono": ac, "cv": "EFEFEC"}.get(tpl)     # 23 Dec 2026: Monochrome's white headings on black bars and the UK CV's grey bands, not a rule
    if band:                                        # the shading runs out to borders of its own colour, so the words sit inside the bar; the indent puts the bar's edges on the margins
        h_style = ('<w:pPr><w:keepNext/><w:pBdr>' + "".join(f'<w:{s_} w:val="single" w:sz="4" w:space="{2 if s_ in ("top", "bottom") else 4}" w:color="{band}"/>' for s_ in ("top", "left", "bottom", "right"))
                   + f'</w:pBdr><w:shd w:val="clear" w:color="auto" w:fill="{band}"/><w:spacing w:before="220" w:after="80"/><w:ind w:left="90" w:right="90"/><w:outlineLvl w:val="0"/></w:pPr>'
                   + ('<w:rPr><w:b/><w:caps/><w:color w:val="FFFFFF"/><w:spacing w:val="28"/>' + f'<w:sz w:val="{big(20)}"/><w:shd w:val="clear" w:color="auto" w:fill="{band}"/></w:rPr>' if tpl == "mono"
                      else f'<w:rPr><w:b/><w:color w:val="{ac}"/><w:sz w:val="{hp}"/></w:rPr>'))     # the words of a black bar are shaded too: a reader that skips a paragraph's shading still shows white on black
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
              f'<w:rFonts w:ascii="{_x(font)}" w:hAnsi="{_x(font)}" w:cs="{_x(font)}" w:eastAsia="{_x(font)}"/><w:color w:val="111111"/><w:sz w:val="{hp}"/><w:szCs w:val="{hp}"/>'
              f'<w:lang w:val="en-US"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="60" w:line="{line}" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
              f'<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:rPr><w:b/><w:sz w:val="{big(40)}"/></w:rPr></w:style>'
              f'<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>{h_style}</w:style></w:styles>')
    numbering = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/>'
                 '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="360" w:hanging="240"/></w:pPr></w:lvl>'
                 '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>' + "".join(body)
           + f'<w:sectPr><w:pgSz w:w="{pw}" w:h="{ph}"/><w:pgMar w:top="{mar}" w:right="{mar}" w:bottom="{mar}" w:left="{mar}" w:header="360" w:footer="360" w:gutter="0"/></w:sectPr></w:body></w:document>')
    now, who = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), d.get("name") or ""
    files = [
        ("[Content_Types].xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="{P}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
         '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
         '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'),
        ("_rels/.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{P}relationships"><Relationship Id="rId1" Type="{R}officeDocument" Target="word/document.xml"/>'
         f'<Relationship Id="rId2" Type="{P}relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="{R}extended-properties" Target="docProps/app.xml"/></Relationships>'),
        ("word/_rels/document.xml.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{P}relationships"><Relationship Id="rId1" Type="{R}styles" Target="styles.xml"/>'
         f'<Relationship Id="rId2" Type="{R}numbering" Target="numbering.xml"/></Relationships>'),
        ("word/document.xml", doc), ("word/styles.xml", styles), ("word/numbering.xml", numbering),
        ("docProps/core.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="{P}metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" '
         'xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
         f'<dc:title>{_x((who + " – " if who else "") + "Resume")}</dc:title><dc:creator>{_x(who)}</dc:creator>'
         f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>'),
        ("docProps/app.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
         "<Application>Jobs Every Hour resume builder</Application></Properties>"),
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files: z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def test():
    import xml.dom.minidom
    import resume_templates as RT
    assert TAC.get("accent") == "#1f3a68" and "classic" in SERIF, (TAC, SERIF)
    # the order of the elements in a paragraph's and a run's properties, as the schema sets it: Word refuses a file otherwise
    ppr = "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens spacing ind jc outlineLvl rPr".split()
    rpr = "rStyle rFonts b bCs i iCs caps smallCaps strike color spacing w kern position sz szCs highlight u shd lang".split()
    out = {}
    for t in RT.TEMPLATES:
        b = docx(RT.PEOPLE[t["person"]], t["id"], RT.ORDERS, paper=t.get("paper", "letter"))
        z = zipfile.ZipFile(io.BytesIO(b))
        assert z.testzip() is None and len(z.namelist()) == 8, t["id"]
        for n in z.namelist():
            dom = xml.dom.minidom.parseString(z.read(n))
            for tag, seq in (("w:pPr", ppr), ("w:rPr", rpr)):
                for el in dom.getElementsByTagName(tag):
                    got = [c.tagName[2:] for c in el.childNodes if c.nodeType == c.ELEMENT_NODE]
                    assert all(g in seq for g in got) and got == sorted(got, key=seq.index), (t["id"], n, tag, got)
        doc, sty = z.read("word/document.xml").decode(), z.read("word/styles.xml").decode()
        assert RT.PEOPLE[t["person"]]["name"] in doc, t["id"]
        heads = re.findall(r'<w:pStyle w:val="Heading1"/>.*?<w:t xml:space="preserve">([^<]*)</w:t>', doc)
        out[t["id"]] = (doc, sty, heads)
    # 23 Dec 2026: the samples carry their template's look (the page says "The Word file is this sample")
    fs = {k: int(re.search(r'<w:rPrDefault><w:rPr>.*?<w:sz w:val="(\d+)"/>', v[1]).group(1)) for k, v in out.items()}
    assert fs["compact"] < fs["classic"] < fs["twopage"], fs
    assert '<w:pgSz w:w="11906" w:h="16838"/>' in out["cv"][0] and '<w:pgSz w:w="12240" w:h="15840"/>' in out["classic"][0]
    assert out["cv"][2][0] == "Personal statement" and 'w:fill="EFEFEC"' in out["cv"][1] and "<w:caps/>" not in out["cv"][1], out["cv"][2]
    assert 'w:fill="111111"' in out["mono"][1] and '<w:color w:val="FFFFFF"/>' in out["mono"][1]
    assert out["academic"][2][:3] == ["Summary", "Education", "Publications"] and "Projects" not in out["academic"][2] and "Grants and fellowships" in out["academic"][2], out["academic"][2]
    assert "Key results" in out["functional"][2] and "Leadership and activities" in out["harvard"][2] and "Activities" in out["highschool"][2]
    assert 'w:ascii="Arial"' in out["modern"][1] and 'w:ascii="Georgia"' in out["classic"][1] and "Calibri" not in "".join(v[1] for v in out.values())
    print("resume_docx: ok,", len(RT.TEMPLATES), "templates")


if __name__ == "__main__":
    test()
