"""The first screen of the resume builder and the frame of its workbench (21 Dec 2026; the owner: "just an ordinary resume section").

The page opens with the product instead of a paragraph about it: one question (the job you want), two other ways in (your old resume, a
blank page), a real sheet beside them and what software reads from that sheet, field by field. assets/resume.js runs the parser that reads
an uploaded resume on the text of this sheet, so the list is what it found, not a drawing of it. The templates (31 on 23 Dec 2026) stand on a shelf
under it: a click changes the sheet at once. When the visitor starts, the workbench takes the screen (the html element gets the class
"rb-on"; HEAD sets it before the first paint when a resume is already in this browser, so the page does not jump).

HEAD, html() and bench() are used by build.py for /resume/; everything the scripts look for (ids) is listed in _test()."""
import html as _h
import json
import re

PERSON, LOOK = "ravi", "modern"          # who is on the first sheet, and in which template
HEAD = ('<script>(function(h){h.add("rs-wait");try{var d=JSON.parse(localStorage.getItem("hrn_resume"));if(d&&(d.name||d.title||d.summary||d.skills)||/[?&](example|tpl|job)=|#rb-app|#view=/.test(location.href))h.add("rb-on");if(/#view=/.test(location.hash))h.add("rb-view")}catch(e){}})(document.documentElement.classList)</script>')
e = lambda s: _h.escape(str(s or ""), quote=True)


def reads(d, RT):
    """[(label, what the software finds)] for a person of resume_templates.PEOPLE, as resume.js readRows() counts them."""
    spans = sorted(r for r in (RT._months(x["dates"]) for x in d.get("exp") or []) if r)
    n, cur = 0, None
    for a, b in spans:
        if cur and a <= cur[1] + 1: cur = (cur[0], max(cur[1], b))
        else:
            if cur: n += cur[1] - cur[0] + 1
            cur = (a, b)
    if cur: n += cur[1] - cur[0] + 1
    jobs, sk = len(d.get("exp") or []), len([s for s in d["skills"].split(",") if s.strip()])
    contact = [w for w, k in (("email", "email"), ("phone", "phone"), ("city", "place"), ("link", "links")) if d.get(k)]
    return [("Name", d["name"]), ("Job title", d["title"]), ("Contact", ", ".join(contact).capitalize()),
            ("Experience", f"{jobs} job{'s' if jobs != 1 else ''}, {RT._span(n)}"), ("Education", d["edu"][0]["what"]), ("Skills", f"{sk} skills")]


def html(P, words, count, RT, crumbs, actions, plain):
    """words: "thirty-one"; count: 31; crumbs, actions (the bar of the page's links) and plain (the paragraph in plain words) come from build.py."""
    d = RT.PEOPLE[PERSON]
    rows = "".join(f"<li><span>{e(k)}</span><b>{e(v)}</b></li>" for k, v in reads(d, RT))
    shelf = "".join(f'<a href="{P}/resume-templates/{t["id"]}/" data-look="{t["id"]}"{" class=on" if t["id"] == LOOK else ""}><span class="rs-mini"></span><b>{e(t["name"])}</b></a>' for t in RT.TEMPLATES)
    return (
        '<section class="rs no-print" id="rs">'
        f'<div class="rs-l">{crumbs}'
        '<h1>Free resume builder that <span class="hl">screening software can read</span></h1>'
        f'<p class="lead">{words.capitalize()} one-column templates, a free PDF and a free Word file. No account, no watermark; nothing leaves this browser.</p>'
        f'<form class="rs-ask" id="rs-ask" action="{P}/resume/examples/"><label for="rs-job">What job do you want?</label>'
        '<div class="rs-in"><input id="rs-job" type="text" list="rs-jobs" placeholder="Registered nurse" autocomplete="off" maxlength="80"><datalist id="rs-jobs"></datalist><button class="btn primary">Start my resume</button></div>'
        '<fieldset class="rs-lv"><legend>Your experience in it</legend>'
        + "".join(f'<label><input type="radio" name="rs-lv" value="{v}"{" checked" if not v else ""}><span>{t}</span></label>' for v, t in (("entry", "Just starting"), ("", "Some years"), ("senior", "Senior"))) + '</fieldset>'
        '<p id="rs-note">The page opens with an example for that work and level in gray, and you type over it.</p></form>'
        '<p class="rs-or"><label class="rs-b">Upload my old resume<input type="file" id="rs-file" accept=".docx,.pdf,.txt,.md,.json"></label>'
        '<button class="rs-b" type="button" id="rs-text">Paste it as text</button><button class="rs-b" type="button" id="rs-blank">Blank page</button></p>'
        f'{actions}</div>'
        '<figure class="rs-r" id="rs-r"><div class="rs-paper" id="rs-paper">'
        f'<div class="rbs tpl-{LOOK}" aria-hidden="true">{RT.sheet_html(d, LOOK)}</div></div>'
        f'<figcaption class="rs-read"><p>What software reads on this page</p><ul id="rs-read">{rows}</ul></figcaption></figure></section>'
        + '<script type="application/json" id="rs-who">' + json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>" +
        f'<section class="rs-shelf no-print" id="rs-shelf" aria-label="Resume templates"><p><b>Pick a look.</b> The text stays when you change it. <a href="{P}/resume-templates/">All {count} templates</a></p><div class="rs-row" id="rs-row">{shelf}</div></section>'
        f'{plain}')


def bench(P, templates):
    """The workbench: the form, the sheet, and what to fix, each under its own bar."""
    return ('<div id="rb" role="region" aria-label="Resume builder"><div class="rgrid app" id="rb-app">'
            '<div class="rb-left no-print"><div id="rb-set" class="rb-set"></div><div id="rb-mode" class="rb-mode" role="tablist" aria-label="Content or design"></div>'
            '<div id="rb-tabs" class="rb-tabs" role="navigation" aria-label="Resume sections"></div><div id="rb-form"></div><div id="rb-design" role="tabpanel" aria-label="Design" hidden></div></div>'
            '<div class="rb-mid"><div class="rb-bar no-print"><span class="rb-flip"><button type="button" data-flip="-1" aria-label="Previous template">‹</button>'
            '<label class="rb-tplpick"><span>Template</span><select id="rb-tpl">' + "".join(f'<option value="{t["id"]}">{e(t["name"])}</option>' for t in templates) + '</select></label>'
            '<button type="button" data-flip="1" aria-label="Next template">›</button></span><div id="rb-pvbar" class="rb-pvbar" role="toolbar" aria-label="Pages and zoom"></div></div>'
            '<p class="rb-gh no-print" id="rb-gh" hidden></p>'
            '<div class="rb-pbox" id="rb-pbox"><div id="rb-preview" aria-live="polite"></div></div></div>'
            '<aside class="rb-side no-print" aria-label="Download, score and suggestions"><div class="rb-actions"><button class="btn primary" id="rb-print" type="button">Download PDF, free</button>'
            '<button class="btn ghost" id="rb-doc" type="button">Word</button><button class="btn ghost" id="rb-match" type="button">Match jobs to this resume</button>'
            '<details class="rb-moreb"><summary>More</summary><button class="linkbtn" id="rb-plain" type="button" title="For application forms that ask you to paste your resume as text">Copy as plain text</button>'
            '<button class="linkbtn" id="rb-json" type="button" title="A small file (JSON, the open JSON Resume format) that you can open here again; other tools and AI assistants read it too">Save a backup file</button>'
            '<button class="linkbtn" id="rb-clear" type="button">Start over</button>'
            '<p class="note rb-hint">“Download PDF” opens your browser’s print window: choose “Save as PDF” as the printer. A backup file keeps your resume on your computer; to continue later, open it with “Import a file” in the first step of the form.</p></details></div>'
            '<div class="rb-reads" id="rb-reads" aria-live="polite" hidden></div>'
            '<div id="rb-check" class="rbc" aria-live="polite" hidden></div></aside></div>'
            '<div class="rb-dock no-print" id="rb-dock"><button class="btn ghost" type="button" data-dock="page">See the page</button><details class="rb-dl" id="rb-dl"><summary class="btn primary">Download</summary><div class="rb-dlo">'
            '<button type="button" id="rb-print4"><b>PDF</b><span>To send or upload. Opens the print window: save it as a PDF there</span></button>'
            '<button type="button" id="rb-doc4"><b>Word</b><span>To edit later, or when a form asks for .docx</span></button>'
            '<button type="button" id="rb-json2"><b>Backup file</b><span>To open the resume here again, also on another device</span></button></div></details></div>'
            '<div id="rb-demand" class="no-print" aria-live="polite"></div>')


def _test():
    import resume_templates as RT
    out = html("", "thirty-one", len(RT.TEMPLATES), RT, "", "", "") + bench("", RT.TEMPLATES)
    ids = re.findall(r'\bid="([^"]+)"', out)
    assert len(ids) == len(set(ids)), "an id is there twice"
    for i in ("rs", "rs-who", "rs-note", "rs-jobs", "rs-ask", "rs-job", "rs-file", "rs-text", "rs-blank", "rs-paper", "rs-read", "rs-row", "rb", "rb-app", "rb-set", "rb-mode", "rb-tabs", "rb-form", "rb-design", "rb-tpl",
              "rb-pvbar", "rb-gh", "rb-pbox", "rb-preview", "rb-print", "rb-doc", "rb-match", "rb-json", "rb-clear", "rb-reads", "rb-check", "rb-demand"):
        assert i in ids, i
    r = dict(reads(RT.PEOPLE[PERSON], RT))
    assert r["Name"] == "Ravi Kumar" and r["Experience"].startswith("3 jobs, ") and r["Skills"] == "8 skills", r
    assert out.count('name="rs-lv"') == 3 and out.count(' checked') == 1
    assert out.count("data-look=") == len(RT.TEMPLATES) and out.count("<section") == out.count("</section")


if __name__ == "__main__": _test(); print("resume_start: ok")
