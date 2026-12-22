"""Free Resume Builder - JobsEveryHour: a browser extension that is the site's own resume builder, working offline.

The builder page is https://jobseveryhour.com/resume/ itself: its <main>, its styles and its scripts (site.js, tools.js, resume.js),
taken from the live site when this script runs, so the extension is the same builder as the site and is updated by running it again.
Nothing is sent anywhere: the resume is kept in the extension's own storage (localStorage of its page), as on the site.

What differs from the site:
- every link of the page opens jobseveryhour.com in a new tab (job search, examples, templates, guides);
- the data files the builder reads (skills, examples, pay groups) are inside the extension;
- PDF import needs pdf.js, which the site loads from a CDN; an extension may not run code from elsewhere, so an old resume in PDF is
  read on the site instead (Word, text and JSON files are read in the extension);
- the two small scripts the site writes into the page itself are files here (an extension page runs no inline script).

    python3 make_ext.py            # build src/ (Chrome, Edge, Opera) and ff/ (Firefox) and their zips
    python3 make_ext.py --serve    # the same, then serve src/ on http://localhost:8796/builder.html for a check in a browser
"""
import json, re, shutil, sys, urllib.request, zipfile, http.server, functools
from pathlib import Path

SITE = "https://jobseveryhour.com"
HERE = Path(__file__).resolve().parent
REPO = HERE.parent if (HERE.parent / "assets" / "resume.js").exists() else Path.home() / "hrn-wt-day"   # the site's scripts come from the working copy, so a fix there is in the extension at once
VERSION = "1.0.0"
UA = "Mozilla/5.0 (compatible; JobsEveryHour-resume-extension-build/1.0; +https://jobseveryhour.com/about/)"
UTM = "utm_source=resume-extension&utm_medium=extension"
NAME = "Free Resume Builder & CV Maker - JobsEveryHour"       # Chrome, Edge: up to 75 characters
SHORT = "Free Resume Builder & CV Maker"                         # Firefox and Opera show about 45
SUMMARY = ("Free resume builder and CV maker: 19 ATS-friendly templates, PDF and Word download, no sign-up. "
           "Your resume stays in your browser.")
DATA = ["skills.json", "role-skills.json", "resume-examples.json", "salary-groups.json"]
FONTS = ["schibsted-latin", "schibsted-latin-ext", "publicsans-latin", "publicsans-latin-ext", "jbmono-latin", "jbmono-latin-ext",
         "inter-latin", "inter-latin-ext"]
assert len(NAME) <= 75 and len(SHORT) <= 45 and len(SUMMARY) <= 132, (len(NAME), len(SHORT), len(SUMMARY))


def get(path, binary=False):
    req = urllib.request.Request(SITE + path, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    return body if binary else body.decode("utf-8")


def outward(html):
    """Every link of the page to the site, in a new tab; the form that asks for a job opens the site's examples for it."""
    html = re.sub(r'href="/([^"]*)"', lambda m: f'href="{SITE}/{m.group(1)}{"&" if "?" in m.group(1) else "?"}{UTM}" target="_blank" rel="noopener"', html)
    html = re.sub(r'action="/([^"]*)"', lambda m: f'action="{SITE}/{m.group(1)}" target="_blank"', html)
    return html


def build():
    page = get("/resume/")
    v = re.search(r'/resume\.js\?v=([0-9a-f]+)', page).group(1)
    main = page[page.find("<main"):page.find("</main>") + 7]
    main = re.sub(r'<script src="[^"]*"[^>]*></script>', "", main)          # the page's own scripts come once, after site.js, below
    assert len(main) > 5000 and ('id="rb"' in main or 'id="rs"' in main), "the builder's markup was not found on the page"
    inline = [s for s in re.findall(r"<script>(.*?)</script>", page, re.S)]
    data_blocks = "".join(re.findall(r'<script type="application/json"[^>]*>.*?</script>', page, re.S))
    html_tag = re.search(r"<html[^>]*>", page).group(0)

    for out in ("src", "ff"):
        d = HERE / out
        if d.exists(): shutil.rmtree(d)
        for sub in ("css", "fonts", "data", "brand", "icons"): (d / sub).mkdir(parents=True)
        # styles: the page kind's own cut of style.css and the builder's; fonts from the extension
        for src, dst in (("/css/resume.css", "css/page.css"), ("/resume.css", "css/resume.css")):
            css = get(f"{src}?v={v}").replace("url(/fonts/", "url(../fonts/")
            (d / dst).write_text(css, encoding="utf-8")
        for f in FONTS: (d / "fonts" / f"{f}.woff2").write_bytes(get(f"/fonts/{f}.woff2", True))
        for f in DATA: (d / "data" / f).write_text(get(f"/data/{f}"), encoding="utf-8")
        for f in ("green-logo.svg", "green-logo-dark.svg"): (d / "brand" / f).write_text(get(f"/brand/{f}"), encoding="utf-8")
        for f in ("site.js", "tools.js", "resume.js"):
            own = REPO / "assets" / f
            (d / f).write_text(patch(f, own.read_text(encoding="utf-8") if own.exists() else get(f"/{f}?v={v}")), encoding="utf-8")
        for f in ("resume.css",):                                            # the builder's own styles, from the working copy too
            own = REPO / "assets" / f
            if own.exists(): (d / "css" / f).write_text(own.read_text(encoding="utf-8").replace("url(/fonts/", "url(../fonts/"), encoding="utf-8")
        (d / "boot.js").write_text("\n".join(inline) + "\n" + BOOT, encoding="utf-8")
        (d / "api" / "public").mkdir(parents=True)
        (d / "api" / "public" / "products").write_text('{"talent": "off"}\n', encoding="utf-8")
        (d / "background.js").write_text(BACKGROUND, encoding="utf-8")
        (d / "ext.js").write_text(EXT, encoding="utf-8")
        (d / "css" / "ext.css").write_text(EXT_CSS, encoding="utf-8")
        (d / "builder.html").write_text(PAGE.format(html=html_tag, main=outward(main), data=data_blocks, site=SITE, utm=UTM), encoding="utf-8")
        for p in (HERE / "icons").glob("icon-*.png"): shutil.copy(p, d / "icons" / p.name)
        (d / "LICENSES.txt").write_text(LICENSES, encoding="utf-8")
        man = manifest(firefox=out == "ff")
        (d / "manifest.json").write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
        z = HERE / f"resume-builder-{'firefox' if out == 'ff' else 'chrome-edge-opera'}-{VERSION}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(d.rglob("*")):
                if p.is_file(): zf.write(p, p.relative_to(d).as_posix())
        print(z.name, f"{z.stat().st_size / 1024:.0f} KB")


PDFJS = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/"
NO_PDF = ("This extension does not read PDF files yet. Open the PDF, select all its text (Ctrl+A or Cmd+A), copy it and choose "
          "\u201cPaste it as text\u201d, or upload the PDF in the builder at jobseveryhour.com/resume/.")


def patch(name, js):
    """The site's script as the extension runs it: no code from elsewhere (the PDF reader is left out)."""
    n = js.count(PDFJS)
    js = re.sub(r"'https://cdnjs\.cloudflare\.com/ajax/libs/pdf\.js/[0-9.]+/'", "'pdfjs-not-in-extension/'", js)
    assert PDFJS not in js, name
    if name == "site.js":                                    # an extension page runs no inline script, so no speculation rules either
        old = "var specOk = window.HTMLScriptElement && HTMLScriptElement.supports && HTMLScriptElement.supports('speculationrules');"
        assert js.count(old) == 1, "site.js adds its speculation rules some other way"
        js = js.replace(old, "var specOk = false;")
    if name == "resume.js":
        assert n == 1 and js.count("The PDF reader did not load. Check the connection, or paste the text instead.") == 1
        js = js.replace("The PDF reader did not load. Check the connection, or paste the text instead.", NO_PDF)
        assert "fetch(H.base + '/data/salary-groups.json')" in js, "resume.js reads the pay figures some other way: check it works offline"
    return js


def manifest(firefox):
    icons = {str(n): f"icons/icon-{n}.png" for n in (16, 32, 48, 128)}
    m = {"manifest_version": 3, "name": SHORT if firefox else NAME, "short_name": "Resume Maker", "version": VERSION,
         "description": SUMMARY, "homepage_url": f"{SITE}/resume/", "icons": icons,
         "action": {"default_title": "Open the free resume builder", "default_icon": icons},
         "background": {"scripts": ["background.js"]} if firefox else {"service_worker": "background.js"}}
    if firefox:
        m["browser_specific_settings"] = {"gecko": {"id": "resume-builder@jobseveryhour.com", "strict_min_version": "140.0",
                                                    "data_collection_permissions": {"required": ["none"]}}}
    return m


BACKGROUND = """// The toolbar button opens the builder in a tab of its own; so does installing the extension, once.
const api = typeof browser !== 'undefined' ? browser : chrome;
const open = () => api.tabs.create({ url: api.runtime.getURL('builder.html') });
api.action.onClicked.addListener(open);
api.runtime.onInstalled.addListener((d) => { if (d.reason === 'install') open(); });
"""

EXT = r"""/* The extension's own changes to the site's builder, run after site.js and before resume.js.
   - The count of open jobs that ask for the resume's skills reads the list of every open job (22 MB), which lives on the site:
     the builder at jobseveryhour.com/resume/ shows it, this one leaves it out.
   - "Save this resume to My jobs" and "Match jobs to this resume" hand the resume's skills to the site's job lists through the site's
     own storage, which this extension cannot reach: here both open the site's job search for the resume's title in a new tab.
   - "Sign in to keep it in your account" goes to the site's account, which cannot see a resume kept in the extension: ext.css hides it. */
(function () {
  if (window.HRN) window.HRN.load = null;
  var SITE = 'https://jobseveryhour.com', UTM = 'utm_source=resume-extension&utm_medium=extension';
  var title = function () { var cv = null; try { cv = JSON.parse(localStorage.getItem('hrn_resume')); } catch (e) {} return String((cv && cv.title) || '').trim().slice(0, 80); };
  var href = function () { var t = title(); return SITE + '/jobs/?' + (t ? 'q=' + encodeURIComponent(t) + '&' : '') + UTM; };
  var swap = function () {
    Array.prototype.forEach.call(document.querySelectorAll('.rb-myj:not([data-ext])'), function (p) {
      var t = title(), a = document.createElement('a'), s = document.createElement('span');
      p.setAttribute('data-ext', '1'); p.textContent = '';
      a.className = 'btn ghost sm'; a.target = '_blank'; a.rel = 'noopener'; a.href = href();
      a.textContent = t ? 'Find open ' + t + ' jobs' : 'Find open jobs';
      a.addEventListener('click', function () { a.href = href(); });
      s.textContent = ' On jobseveryhour.com: jobs from employers’ own career pages.';
      p.appendChild(a); p.appendChild(s);
    });
  };
  new MutationObserver(swap).observe(document.documentElement, { childList: true, subtree: true });
  document.addEventListener('click', function (ev) {                    // before resume.js, which would leave this page for /for-you/
    if (!(ev.target.closest && ev.target.closest('#rb-match'))) return;
    ev.preventDefault(); ev.stopPropagation();
    window.open(href(), '_blank', 'noopener');
  }, true);
})();
"""

EXT_CSS = """/* What the site's builder shows that an extension cannot do (see ext.js) */
#rb-acc { display: none !important; }
"""

BOOT = r"""
// Links the scripts draw to the site's own pages ("/resume/examples/", "/tools/…") open jobseveryhour.com in a new tab.
document.addEventListener('click', function (ev) {
  var a = ev.target.closest && ev.target.closest('a[href]');
  if (!a || a.hasAttribute('download') || ev.defaultPrevented) return;
  var u; try { u = new URL(a.getAttribute('href'), location.href); } catch (e) { return; }
  if (u.origin !== location.origin || u.protocol === 'blob:' || /\/builder\.html$/.test(u.pathname)) return;
  ev.preventDefault();
  window.open('https://jobseveryhour.com' + u.pathname + u.search + (u.search ? '&' : '?') + 'utm_source=resume-extension&utm_medium=extension' + u.hash, '_blank', 'noopener');
}, true);
"""

PAGE = """<!doctype html>
{html}
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Free Resume Builder &amp; CV Maker</title>
<link rel="icon" href="icons/icon-32.png">
<link rel="stylesheet" href="css/page.css">
<link rel="stylesheet" href="css/resume.css">
<link rel="stylesheet" href="css/ext.css">
<script src="boot.js"></script>
</head>
<body>
<header class="site"><div class="wrap"><a class="logo" href="{site}/?{utm}" target="_blank" rel="noopener" aria-label="Jobs Every Hour"><img class="wm-l" src="brand/green-logo.svg" alt="Jobs Every Hour" width="271" height="40"><img class="wm-d" src="brand/green-logo-dark.svg" alt="Jobs Every Hour" width="271" height="40"></a><nav id="nav"><a class="nl" href="{site}/jobs/?{utm}" target="_blank" rel="noopener">Find jobs</a><a class="nl" href="{site}/remote/?{utm}" target="_blank" rel="noopener">Remote jobs</a><a class="nl" href="{site}/resume/examples/?{utm}" target="_blank" rel="noopener">Resume examples</a><a class="nl" href="{site}/tools/?{utm}" target="_blank" rel="noopener">Career help</a></nav><div class="hact"><button class="icon ic-t hthm" type="button" data-theme-toggle aria-label="Switch between light and dark" title="Light or dark"></button></div></div></header>
{main}
{data}
<footer class="site"><div class="wrap"><p>Your resume stays in this browser: no account, no copy on a server. Made by <a href="{site}/?{utm}" target="_blank" rel="noopener">Jobs Every Hour</a>: open jobs from employers’ own career pages. <a href="{site}/privacy/?{utm}" target="_blank" rel="noopener">Privacy</a></p></div></footer>
<script src="site.js" defer></script>
<script src="ext.js" defer></script>
<script src="tools.js" defer></script>
<script src="resume.js" defer></script>
</body>
</html>
"""

LICENSES = """Free Resume Builder & CV Maker by Jobs Every Hour (https://jobseveryhour.com/)

Fonts in fonts/: Public Sans, Schibsted Grotesk, Inter and JetBrains Mono, each under the SIL Open Font License, Version 1.1
(https://openfontlicense.org/). The resume builder's code and data: (c) Jobs Every Hour.
"""

if __name__ == "__main__":
    build()
    if "--serve" in sys.argv:
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE / "src"))
        print("http://localhost:8796/builder.html")
        http.server.ThreadingHTTPServer(("127.0.0.1", 8796), h).serve_forever()
