"""A real Word file (.docx, Office Open XML) of a resume, the same file the builder's Word button makes (assets/resume.js docxOf), so a
template page can offer its sample as a download: one click, no account (23 Dec 2026). Paragraphs only, no tables and no text boxes: the
section titles are Word headings, the bullets are a real list, the dates sit on a right tab.

25 Dec 2026: the 31 files came out nearly the same (a name, a rule under each heading), while the sheets differ: Creative's band, Fresh's
tinted headings, Timeline's dates on the left, Elegant's spaced capitals. Now a file carries its template's whole look, as borders,
backgrounds, spacing and fonts of ordinary paragraphs, in the file's own styles, at the size the PDF prints (1 CSS px is 0.75 pt). The look
is one table, LOOK in assets/resume.js, read from there; docx() below and docxOf there are the same program in two languages, and
docx_test.js fails when they write different files. What a sample adds: the template's paper (A4 for the UK CV) and its renamed headings."""
import functools
import io
import json
import math
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

NAT = {"Arial": 1.15, "Georgia": 1.136, "Times New Roman": 1.15, "Garamond": 1.125, "Consolas": 1.17}       # a font's own line height, which Word multiplies
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
P = "http://schemas.openxmlformats.org/package/2006/"
M = "application/vnd.openxmlformats-officedocument.wordprocessingml."
MIME = M + "document"


@functools.lru_cache(1)
def look():
    """The table of the templates' looks. Read when a file is first made, not at import: the server's programs import build.py, and an upload
    could catch them with this file new and the script old."""
    return json.loads(re.search(r"\n  var LOOK = (\{\n.*?\n  \});\n", (Path(__file__).parent / "assets" / "resume.js").read_text(encoding="utf-8"), re.S).group(1))


_rnd = lambda n: math.floor(n + 0.5)                # as JavaScript's Math.round, not Python's


def _x(v):
    return _legal(v).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


_s = lambda v: re.sub(f"^{WS}|{WS}$", "", (",".join(map(str, v)) if isinstance(v, list) else str(v)) if v else "")
SHOWN = dict(vol=("role", "org", "text"), award=("name", "org"), course=("name", "org"), pub=("name", "org"), ref=("name", "org", "contact"))          # the fields that make a row visible, as in resume.js
WS = "[\t\n\x0b\x0c\r \xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+"          # JavaScript's own set of spaces, which differs from Python's
# text as the file will hold it: without the characters XML refuses, half a character as the replacement sign; resume.js legal(), flat()
_legal = lambda v: re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", "" if v is None else ",".join(map(str, v)) if isinstance(v, list) else str(v)).encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")
_flat = lambda v: re.sub("[\x85" + WS[1:], " ", _legal(v or "")).strip(" ")
ONE = re.compile(r"(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.? |(?:0?[1-9]|1[0-2])[/.])?(?:19|20)\d{2} ?[–—-] ?(?:now|present|current|today|(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.? |(?:0?[1-9]|1[0-2])[/.])?(?:19|20)\d{2})", re.I | re.A)
JOBS = re.compile(r"(?:(?:work|professional|relevant|career|employment|job) )?(?:experience|employment|history)", re.I | re.A)


def job_label(v):
    return " · ".join(x for x in (_s(v.get("role")), _s(v.get("org"))) if x)


def _lines(t):
    return [l for l in (re.sub(r"^[-•*\s]+", "", x).strip() for x in str(t or "").split("\n")) if l]


def _rpr(o, font):
    f, b, c = o.get("font"), o.get("b"), o.get("caps")
    return ((f'<w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:cs="{f}" w:eastAsia="{f}"/>' if f and f != font else "") + ("<w:b/><w:bCs/>" if b else '<w:b w:val="0"/><w:bCs w:val="0"/>' if b == 0 else "") + ("<w:i/><w:iCs/>" if o.get("i") else "")
            + ("<w:caps/>" if c == 1 else "<w:smallCaps/>" if c == 2 else '<w:caps w:val="0"/>' if c == 0 else "") + (f'<w:color w:val="{o["color"]}"/>' if o.get("color") else "")
            + (f'<w:spacing w:val="{o["sp"]}"/>' if o.get("sp") is not None else "") + (f'<w:sz w:val="{o["sz"]}"/><w:szCs w:val="{o["sz"]}"/>' if o.get("sz") else "")
            + (f'<w:u w:val="thick" w:color="{o["u"]}"/>' if o.get("u") else "") + (f'<w:shd w:val="clear" w:color="auto" w:fill="{o["fill"]}"/>' if o.get("fill") else ""))


def _ppr(o):
    g = o.get
    return ((f'<w:pStyle w:val="{g("style")}"/>' if g("style") else "") + ("<w:keepNext/>" if g("keep") else "")
            + ("<w:numPr>" + ('<w:ilvl w:val="0"/>' if g("num") else "") + f'<w:numId w:val="{g("num") or 2}"/></w:numPr>' if g("num") is not None else "")
            + ("<w:pBdr>" + "".join(f'<w:{r[0]} w:val="{r[1]}" w:sz="{r[2]}" w:space="{r[4]}" w:color="{r[3]}"/>' for r in g("bdr")) + "</w:pBdr>" if g("bdr") else "")
            + (f'<w:shd w:val="clear" w:color="auto" w:fill="{g("fill")}"/>' if g("fill") else "") + ("<w:tabs>" + "".join(f'<w:tab w:val="{a}" w:pos="{n}"/>' for a, n in g("tabs")) + "</w:tabs>" if g("tabs") else "")
            + ("<w:spacing" + (f' w:before="{g("before")}"' if g("before") is not None else "") + (f' w:after="{g("after")}"' if g("after") is not None else "") + (f' w:line="{g("line")}" w:lineRule="auto"' if g("line") else "") + "/>"
               if g("before") is not None or g("after") is not None or g("line") else "")
            + (f'<w:ind w:left="{g("ind")[0]}" w:right="{g("ind")[1]}"' + (f' w:hanging="{g("ind")[2]}"' if len(g("ind")) > 2 else "") + "/>" if g("ind") else "")
            + ('<w:jc w:val="center"/>' if g("center") else "") + ('<w:outlineLvl w:val="0"/>' if g("level") else ""))


def docx(d, tpl, orders, paper="letter", fs=None, lh=None, name=None):
    """The bytes of the .docx for resume data d (the builder's shape) drawn in template tpl; orders is the section order per template.
    fs (CSS px) and lh default to the template's own. name: the title in the file's properties, for a sample (a visitor's file has their name there)."""
    import resume_templates as RT          # the months of a job and the section names; it imports this module inside its functions, too
    L = {**look()["std"], **look().get(tpl, {})}
    if more := [k for k in SHOWN if k not in (d.get("hide") or []) and any(_s(v.get(f)) for v in d.get(k) or [] for f in SHOWN[k])]: raise ValueError(f"resume_docx.py does not write these sections: {more}")
    col = re.fullmatch(r"#?([0-9a-fA-F]{6})", str(d.get("col") or ""))
    ac = (col[1] if col else L["ac"]).upper()
    own = {"inter": "Arial", "arial": "Arial", "georgia": "Georgia", "times": "Times New Roman"}.get(d.get("font") or "")
    font, ui = own or L["f"], own or L["u"] or L["f"]
    font_of = lambda part: font if part in L["b"] else ui
    fs, lh = fs or d.get("fs") or L["fs"], lh or d.get("lh") or L["lh"]
    px, hp = (lambda n: _rnd(n * 15)), (lambda n: _rnd(fs * 1.5 * n))
    line = lambda h, f: _rnd(240 * h / NAT[f])
    tint = lambda p: "".join(f"{_rnd(255 - (255 - int(ac[i:i + 2], 16)) * p / 100):02X}" for i in (0, 2, 4))
    colour = lambda c: ac if c == "" else tint(int(c[:-1])) if c[-1] == "%" else c.lstrip("=")
    soft = lambda c: ac if c != "" and c[0] != "=" and col else colour(c)
    pw, ph = (11906, 16838) if paper == "a4" else (12240, 15840)
    mar = 720
    tw = pw - 2 * mar

    def run(text, **o):
        pr = _rpr(o, font)
        return "<w:r>" + (f"<w:rPr>{pr}</w:rPr>" if pr else "") + f'<w:t xml:space="preserve">{_x(text)}</w:t></w:r>'

    tab, body, im = "<w:r><w:tab/></w:r>", [], px(L["im"])
    para = lambda runs, **o: body.append(f"<w:p><w:pPr>{_ppr(o)}</w:pPr>{runs}</w:p>")
    box = lambda rules: [(r[0], r[1], 36 if r[2] >= 5 else _rnd(r[2] * 6), colour(r[3]), r[4]) for r in rules]

    def room(rules):                       # the side borders are drawn outside the text, so the text moves in by as much and the band ends at the margins
        w = lambda s: next((r[4] * 20 + _rnd(r[2] * 2.5) for r in rules if r[0] == s), 0)
        return (w("left"), w("right")) if w("left") or w("right") else None

    contact = " · ".join(x for x in [d.get("email"), d.get("phone"), d.get("place")] + [s.strip() for s in str(d.get("links") or "").split(",")] if x)
    hb = (box([["top", "single", 1, "", 14], ["left", "single", 1, "", 18], ["bottom", "single", 1, "", 14], ["right", "single", 1, "", 18]]) if L["band"]
          else box([["left", "single", L["lb"], "", 11]]) if L["lb"] else [])
    hd = [x for x in ((d.get("name"), "Title"), (d.get("title"), "Subtitle"), (contact, "Contact")) if x[0]]
    for i, (v, st) in enumerate(hd):
        o, last = {"style": st}, i == len(hd) - 1
        if hb: o.update(bdr=hb, ind=room(hb), fill=ac if L["band"] else "")
        elif L["hr"] and last: o["bdr"] = box([["bottom", "single", L["hr"], "", 9]])
        if last: o["after"] = im + (280 if L["band"] else 0)
        para(run(v), **o)
    T = lambda k: _flat((d.get("titles") or {}).get(k)) or RT.SECNAME[k]        # a renamed heading (23 Dec 2026: the Academic CV's papers sat under "Projects")
    head = lambda k, small="": para(run(T(k)) + (run("  " + small, b=0, caps=0, color="777777", sp=0) if small else ""), style="Heading1")
    left = _rnd(tw * 0.26) + px(16)
    top = lambda a, b, more=False: para(run(a, b=1) + (tab + run(b, i=L["di"], color=L["dc"]) if b else ""), style="Row", keep=more, after=px(4) if more else im)

    def bullets(txt, l=None):
        a = _lines(txt)
        for i, v in enumerate(a): para(run(v), style="ListBullet", num=1, after=im if i == len(a) - 1 else None, ind=(l + 270, 0, 180) if l else None)

    plain = lambda t, last=True: para(run(t), after=im if last else None)

    def summary():
        if d.get("summary"):
            head("summary"); a = re.split(r"\s*\n\s*", str(d["summary"]).strip())
            for i, v in enumerate(a): plain(v, i == len(a) - 1)

    def exp():
        l = [v for v in d.get("exp") or [] if _s(v.get("role")) or _s(v.get("org")) or _s(v.get("text"))]
        if not l: return
        J = [dict(org=_flat(v.get("org")), role=_flat(v.get("role")), dates=_flat(v.get("dates")), text=v.get("text")) for v in l]
        side = max([left] + [_rnd(len(v["dates"]) * hp(0.89) * 5.6) + 160 for v in J])
        # Timeline's columns only when every job has its employer, its title and one plain period: resume.js docxOf says why
        if not (L["tl"] and side < tw / 2 and all(v["org"] and v["role"] and ONE.fullmatch(v["dates"]) and RT._months(v["dates"]) and not re.match(r"\d+[.)]|[-–—•*]", v["role"], re.A) and not re.match(r"\d+[.)]|[-–—•*]", v["org"], re.A) for v in J) and JOBS.fullmatch(T("exp"))):
            head("exp")
            for v, j in zip(l, J): top(job_label(j), v.get("dates"), bool(_lines(v.get("text")))); bullets(v.get("text"))
            return
        total = RT.union([RT._months(v["dates"]) for v in J]); head("exp", RT._span(total) if total else "")
        for v in J:                        # the dates and the time in the job stand in a column on the left
            r, more = RT._months(v["dates"]), bool(_lines(v.get("text")))
            for i, (a, b, o) in enumerate(((v["dates"], v["org"], dict(b=1)), (RT._span(r[1] - r[0] + 1), v["role"], dict(b=1, color="333333")))):
                para(run(a, color="555555", sz=hp(0.89)) + tab + run(b, **o), style="Row", keep=not i or more, tabs=[("clear", tw), ("left", side)], after=0 if not i else px(3) if more else im, ind=(side, 0, side))
            bullets(v.get("text"), side)

    def proj():
        l = [v for v in d.get("proj") or [] if _s(v.get("name")) or _s(v.get("text"))]
        if l:
            head("proj")
            for v in l: top(v.get("name") or "", v.get("link"), bool(_lines(v.get("text")))); bullets(v.get("text"))

    def rows(k, a, b, c):
        l = [v for v in d.get(k) or [] if _s(v.get(a)) or _s(v.get(b))]
        if l:
            head(k)
            for v in l: top(", ".join(x for x in (v.get(a), v.get(b)) if x), v.get(c))

    def said(k, l):
        if l: head(k); plain(" · ".join(l))

    S = dict(summary=summary, exp=exp, proj=proj, edu=lambda: rows("edu", "what", "org", "dates"), cert=lambda: rows("cert", "name", "org", "date"),
             skills=lambda: said("skills", [s.strip() for s in re.split(r",(?!\d{3}\b)", str(d.get("skills") or "")) if s.strip()]),
             lang=lambda: said("lang", [v["name"] + (f' ({v["level"]})' if v.get("level") else "") for v in d.get("lang") or [] if v.get("name")]),
             interests=lambda: said("interests", [d["interests"]] if d.get("interests") else []))
    for k in orders.get(tpl, orders["std"]):
        if k not in (d.get("hide") or []): S[k]()

    def style(id_, name, p, r, next_="Normal"):
        return (f'<w:style w:type="paragraph" w:styleId="{id_}"' + (' w:customStyle="1"' if id_ in ("Contact", "Row") else "") + f'><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:next w:val="{next_}"/><w:qFormat/><w:pPr>{_ppr(p)}</w:pPr>'
                + (f"<w:rPr>{_rpr(r, font)}</w:rPr>" if r else "") + "</w:style>")
    sp = lambda k, s: _rnd(k * hp(s) * 10) if k else None
    hf = colour(L["hf"]) if L["hf"] else ""
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr>'
              f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" w:eastAsia="{font}"/><w:color w:val="111111"/><w:sz w:val="{hp(1)}"/><w:szCs w:val="{hp(1)}"/>'
              f'<w:lang w:val="{"en-GB" if tpl == "cv" else "en-US"}"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="{px(6)}" w:line="{line(lh, font)}" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
              + style("Title", "Title", dict(after=0, line=240, center=L["c"]), dict(font=font_of("n"), b=L["nb"], caps=L["nc"], color="FFFFFF" if L["band"] else ac if L["na"] else "111111", sp=sp(L["nk"], L["ns"]), sz=hp(L["ns"])), "Subtitle")
              + style("Subtitle", "Subtitle", dict(before=px(4), after=0, line=line(1.35, font_of("t")), center=L["c"]), dict(font=font_of("t"), b=L["tb"], i=L["ti"], caps=L["tc"], color=ac if L["ta"] else colour(L["tcol"]), sp=sp(L["tk"], L["ts"]), sz=hp(L["ts"])), "Contact")
              + style("Contact", "Contact", dict(before=px(8), after=0, line=line(1.45, ui), center=L["c"]), dict(font=ui, color=L["cc"], sz=hp(0.89)))
              + style("Heading1", "heading 1", dict(keep=1, num=0 if L["hn"] else None, bdr=box(L["hl"]), fill=hf, before=px(L["hm"][0] + 3), after=px(L["hm"][1] - 2), line=240, ind=room(box(L["hl"])), center=L["hx"], level=1),
                      dict(font=font_of("h"), b=L["hb"], caps=L["hc"], color=soft(L["hcol"]), sp=sp(L["hk"], L["hs"]), sz=hp(L["hs"]), u=ac if L["hu"] else "", fill=hf if L["hf"] == "100%" else ""))
              + style("Row", "Row", dict(tabs=[("right", tw)], after=px(4), line=line(lh, ui)), dict(font=ui, color=ac if L["ea"] else "", sz=hp(L["es"])))
              + style("ListBullet", "List Bullet", dict(after=px(2)), None, "ListBullet") + "</w:styles>")
    level = lambda id_, mark, a, b: (f'<w:abstractNum w:abstractNumId="{id_}"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{"none" if id_ else "bullet"}"/>{a}<w:lvlText w:val="{mark}"/><w:lvlJc w:val="left"/><w:pPr>{b}</w:pPr></w:lvl></w:abstractNum>')
    numbering = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering {W}>' + level(0, "•", "", '<w:ind w:left="270" w:hanging="180"/>')
                 + (level(1, L["hn"], '<w:pStyle w:val="Heading1"/><w:suff w:val="space"/>', '<w:ind w:left="0" w:firstLine="0"/>') if L["hn"] else "")
                 + '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>' + ('<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>' if L["hn"] else "") + "</w:numbering>")
    settings = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings {W}><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>')
    doc = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {W}><w:body>' + "".join(body)
           + f'<w:sectPr><w:pgSz w:w="{pw}" w:h="{ph}"/><w:pgMar w:top="{mar}" w:right="{mar}" w:bottom="{mar}" w:left="{mar}" w:header="360" w:footer="360" w:gutter="0"/></w:sectPr></w:body></w:document>')
    now, who = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), d.get("name") or ""
    files = [
        ("[Content_Types].xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="{P}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         f'<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{M}document.main+xml"/>'
         f'<Override PartName="/word/styles.xml" ContentType="{M}styles+xml"/><Override PartName="/word/numbering.xml" ContentType="{M}numbering+xml"/><Override PartName="/word/settings.xml" ContentType="{M}settings+xml"/>'
         '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'),
        ("_rels/.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{P}relationships"><Relationship Id="rId1" Type="{R}officeDocument" Target="word/document.xml"/>'
         f'<Relationship Id="rId2" Type="{P}relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="{R}extended-properties" Target="docProps/app.xml"/></Relationships>'),
        ("word/_rels/document.xml.rels", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{P}relationships"><Relationship Id="rId1" Type="{R}styles" Target="styles.xml"/>'
         f'<Relationship Id="rId2" Type="{R}numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="{R}settings" Target="settings.xml"/></Relationships>'),
        ("word/document.xml", doc), ("word/styles.xml", styles), ("word/numbering.xml", numbering), ("word/settings.xml", settings),
        ("docProps/core.xml", f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="{P}metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" '
         'xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
         f'<dc:title>{_x(name or (who + " – " if who else "") + "Resume")}</dc:title><dc:creator>{"Jobs Every Hour" if name else _x(who)}</dc:creator>'
         f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>'),
        ("docProps/app.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
         "<Application>Jobs Every Hour resume builder</Application></Properties>"),
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files: z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), text.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return buf.getvalue()


PACK = "resume-templates/{n}-resume-templates-word.zip"
README = """{n} RESUME TEMPLATES FOR WORD
{url}

What is inside
  word/      {n} resume templates as Word files (.docx). They open in Microsoft Word, Google Docs, Apple Pages and LibreOffice.
  previews/  pictures of the templates (.jpg)
  LICENSE.txt

How to use one
  1. Open a file from the folder "word" and save a copy under your own name.
  2. Replace the example with your own words. The people in the files, their employers and their results are invented; the
     universities and the certification bodies are real.
  3. Most of the look sits in the styles: Title (the name), Subtitle (the job title), Contact, Heading 1 (the section headings),
     Row (a job or a school) and List Bullet. Change the color or the font of a style, and every line of that kind follows.
     The gray of the dates and the header band of Creative are set in the lines themselves.
  4. Save the file as .docx or as PDF, whichever the employer asks for.
  In Google Docs: upload the file to Google Drive, then open it with Google Docs.

How they are made
  One column of real text with standard section headings, no tables, text boxes, icons or pictures: the layout that
  screening software (ATS) reads best. Fonts: Arial, Georgia, Times New Roman, Garamond (Harvard) and Consolas (Developer).
  Where a font is missing, the program shows a similar one; choose another font in the styles if you like.
  All files are US Letter except the UK CV, which is A4. To change it in Word: Layout, Size.

The same templates can be filled in online, with no account, and saved as PDF or Word: {site}/resume/

The templates
{list}
"""
LICENSE = """LICENSE

These resume templates are free, for personal and for commercial use.

You may:
  - use them for your own resume or CV, and change them in any way
  - use them for other people: clients, students, a class, a library, a career center
  - print them and share the resumes made with them, with no credit needed

Please do not sell the template files themselves, or offer them for download as your own work.
To share the templates, link to {url}

The files are provided as they are, without a warranty.
"""


def pack(site):
    """The ZIP of every template as a Word file (25 Dec 2026): the {n} samples, their pictures (resume_pack/, drawn from the site's own sheets),
    how to use them and the license. site is the address of the site, "https://jobseveryhour.com"."""
    import resume_templates as RT
    n, url, buf = len(RT.TEMPLATES), site + "/resume-templates/", io.BytesIO()
    top = f"{n}-resume-templates-word/"
    names = [f"  {t['id'] + '-resume-template.docx':<36}{t['name']}: {t['line']}" for t in RT.TEMPLATES]
    text = lambda s: s.format(n=n, url=url, site=site, list="\n".join(names)).replace("\n", "\r\n").encode("utf-8")
    files = [("README.txt", text(README)), ("LICENSE.txt", text(LICENSE))]
    files += [(f"word/{t['id']}-resume-template.docx", docx(RT.PEOPLE[t["person"]], t["id"], RT.ORDERS, paper=t.get("paper", "letter"), name=RT.names(t)[1])) for t in RT.TEMPLATES]
    files += [(f"previews/{p.name}", p.read_bytes()) for p in sorted((Path(__file__).parent / "resume_pack").glob("*.jpg"))]
    with zipfile.ZipFile(buf, "w") as z:
        for name, b in files:
            i = zipfile.ZipInfo(top + name, (2026, 12, 25, 0, 0, 0)); i.external_attr = 0o644 << 16
            z.writestr(i, b, zipfile.ZIP_DEFLATED if name.endswith(".txt") else zipfile.ZIP_STORED)
    return buf.getvalue()


def test():
    import xml.dom.minidom
    import resume_templates as RT
    LOOK = look()
    assert set(LOOK) == {t["id"] for t in RT.TEMPLATES} | {"std"} and all(set(v) <= set(LOOK["std"]) for v in LOOK.values()), set(LOOK) ^ {t["id"] for t in RT.TEMPLATES}
    # the order of the elements in a paragraph's and a run's properties, as the schema sets it: Word refuses a file otherwise
    ppr = "pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens spacing ind jc outlineLvl rPr".split()
    rpr = "rStyle rFonts b bCs i iCs caps smallCaps strike color spacing w kern position sz szCs highlight u shd lang".split()
    out = {}
    for t in RT.TEMPLATES:
        b = docx(RT.PEOPLE[t["person"]], t["id"], RT.ORDERS, paper=t.get("paper", "letter"))
        z = zipfile.ZipFile(io.BytesIO(b))
        assert z.testzip() is None and len(z.namelist()) == 9, t["id"]
        for n in z.namelist():
            dom = xml.dom.minidom.parseString(z.read(n))
            for tag, seq in (("w:pPr", ppr), ("w:rPr", rpr), ("w:pBdr", ["top", "left", "bottom", "right"])):
                for el in dom.getElementsByTagName(tag):
                    got = [c.tagName[2:] for c in el.childNodes if c.nodeType == c.ELEMENT_NODE]
                    assert all(g in seq for g in got) and got == sorted(got, key=seq.index), (t["id"], n, tag, got)
        doc, sty = z.read("word/document.xml").decode(), z.read("word/styles.xml").decode()
        assert RT.PEOPLE[t["person"]]["name"] in doc and "<w:tbl" not in doc, t["id"]
        assert set(re.findall(r'<w:pStyle w:val="(\w+)"/>', doc)) <= set(re.findall(r'w:styleId="(\w+)"', sty)), t["id"]
        assert not re.search(r'w:(?:color|fill)="(?!auto)(?![0-9A-F]{6}")|<w:color w:val="(?![0-9A-F]{6}")|="None"|="-\d+" w:(?:before|after)', doc + sty), (t["id"], re.findall(r'w:color="[^"]*"', sty))
        heads = re.findall(r'<w:pStyle w:val="Heading1"/>.*?<w:t xml:space="preserve">([^<]*)</w:t>', doc)
        out[t["id"]] = (doc, sty, heads)
    # 23 Dec 2026: the samples carry their template's look (the page says "The Word file is this sample")
    fs = {k: int(re.search(r'<w:rPrDefault><w:rPr>.*?<w:sz w:val="(\d+)"/>', v[1]).group(1)) for k, v in out.items()}
    assert fs["compact"] < fs["classic"] < fs["twopage"], fs
    assert len({v[1] for v in out.values()}) == len(RT.TEMPLATES)            # no two templates have the same styles (25 Dec 2026)
    assert '<w:pgSz w:w="11906" w:h="16838"/>' in out["cv"][0] and '<w:pgSz w:w="12240" w:h="15840"/>' in out["classic"][0]
    assert out["cv"][2][0] == "Personal statement" and 'w:fill="EFEFEC"' in out["cv"][1] and "<w:caps/>" not in out["cv"][1], out["cv"][2]
    assert 'w:fill="111111"' in out["mono"][1] and '<w:color w:val="FFFFFF"/>' in out["mono"][1]
    assert out["creative"][0].count('w:fill="1F4E5F"') == 3 and 'w:fill="E9F2F2"' in out["fresh"][1] and "<w:smallCaps/>" in out["professional"][1]
    assert re.search(r"<w:t [^>]*>Experience</w:t></w:r><w:r>.*?<w:t [^>]*>  \d+ yrs?", out["timeline"][0]) and 'w:hanging="3048"' in out["timeline"][0]
    assert "##" not in out["developer"][0] + out["developer"][1]             # drawn by Word as a list mark, not typed: the heading reads "Experience"
    assert out["academic"][2][:3] == ["Summary", "Education", "Publications"] and "Projects" not in out["academic"][2] and "Grants and fellowships" in out["academic"][2], out["academic"][2]
    assert "Key results" in out["functional"][2] and "Leadership and activities" in out["harvard"][2] and "Activities" in out["highschool"][2]
    assert 'w:ascii="Arial"' in out["modern"][1] and 'w:ascii="Georgia"' in out["classic"][1] and "Calibri" not in "".join(v[1] for v in out.values())
    # the ZIP: every template, the pictures drawn for exactly these templates, no word left unfilled
    z = zipfile.ZipFile(io.BytesIO(pack("https://example.com")))
    names, readme = z.namelist(), z.read(z.namelist()[0]).decode()
    assert z.testzip() is None and sum(x.endswith(".docx") for x in names) == len(RT.TEMPLATES) and sum(x.endswith(".jpg") for x in names) == 4, names
    assert "{" not in readme + z.read(names[1]).decode() and "https://example.com/resume-templates/" in readme and max(map(len, readme.splitlines())) < 130, readme
    assert (Path(__file__).parent / "resume_pack" / "ids.txt").read_text().split() == [t["id"] for t in RT.TEMPLATES], "draw the pictures of resume_pack/ again: the templates changed"
    print("resume_docx: ok,", len(RT.TEMPLATES), "templates")


if __name__ == "__main__":
    test()
