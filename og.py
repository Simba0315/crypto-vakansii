"""Draws assets/og.jpg, the 1200x630 picture shown when a page of the site is shared.

Run `python3 og.py` (on a Mac with Google Chrome, or on the cloud machine with its Chromium) after a change of palette or wording: it writes a small HTML page that uses
the site's own fonts, photographs it with headless Chrome and saves the result as a JPEG. The daily build does not run this;
the picture is a committed file. No figures that change daily are drawn: social networks cache the picture for a long time.
"""
import subprocess, sys, tempfile
import brand
from pathlib import Path

ROOT = Path(__file__).parent
CHROMES = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome"]   # a Mac, or the cloud machine
ROWS = [("Senior Backend Engineer", "Remote · United States"), ("Product Designer", "London"), ("Data Engineer", "New York"), ("Security Analyst", "Berlin")]

HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:S;font-weight:400 900;src:url(FONTS/schibsted-latin.woff2) format("woff2")}
@font-face{font-family:P;font-weight:100 900;src:url(FONTS/publicsans-latin.woff2) format("woff2")}
*{box-sizing:border-box;margin:0}
body{width:1200px;height:630px;background:#ffffff;color:#121110;font-family:P,sans-serif;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.logo{position:absolute;left:64px;top:52px;display:flex;align-items:center;gap:14px;font:800 34px/1 S;letter-spacing:-.02em}
.logo svg{height:50px;width:auto}
h1{position:absolute;left:62px;top:150px;font:800 90px/.98 S;letter-spacing:-.035em;width:580px}
h1 span{background:linear-gradient(transparent 64%,#b7eec3 64%);padding:0 .06em}
p{position:absolute;left:64px;top:470px;font-size:26px;line-height:1.5;color:#5c5852;width:580px}
.board{position:absolute;left:650px;top:128px;width:486px;background:#121110;color:#f4f1ec;border-radius:16px;padding:22px 28px 14px}
.bh{font:600 20px P;color:#aca69c;padding-bottom:16px;border-bottom:1px solid #2a2723;display:flex;align-items:center;gap:10px}
.bh i{width:10px;height:10px;border-radius:50%;background:#5fd486}
.r{display:grid;grid-template-columns:78px 1fr;gap:6px;padding:15px 0;border-bottom:1px solid #24211e}
.r:last-child{border-bottom:0}
.r i{font:700 16px P;font-style:normal;color:#5fd486;padding-top:5px}
.r b{display:block;font:650 24px/1.2 P}
.r span{display:block;font:500 16px P;color:#aca69c;margin-top:4px}
hr{position:absolute;left:64px;right:64px;bottom:34px;border:0;border-top:2px solid #ebe8e3}
</style></head><body>
<div class="logo">MARK SITENAME</div>
<h1>Jobs that are <span>still open</span></h1>
<p>Read around the clock from employer sites.<br>A job the employer takes down leaves the list.</p>
<div class="board"><div class="bh"><i></i>Just posted</div>ROWS</div><hr>
</body></html>"""


SQUARE = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:S;font-weight:400 900;src:url(FONTS/schibsted-latin.woff2) format("woff2")}
@font-face{font-family:P;font-weight:100 900;src:url(FONTS/publicsans-latin.woff2) format("woff2")}
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1080px;background:#ffffff;color:#121110;font-family:P,sans-serif;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased}
.logo{position:absolute;left:96px;top:100px;display:flex;align-items:center;gap:22px;font:800 56px/1 S;letter-spacing:-.02em}
.logo svg{height:80px;width:auto}
h1{position:absolute;left:92px;top:390px;font:800 150px/.98 S;letter-spacing:-.04em;width:900px}
h1 span{background:linear-gradient(transparent 62%,#b7eec3 62%);padding:0 .04em}
p{position:absolute;left:96px;top:880px;font-size:34px;line-height:1.4;color:#5c5852;width:820px}
</style></head><body>
<div class="logo">MARK SITENAME</div>
<h1>Jobs that are <span>still open</span></h1>
<p>From employers’ own careers pages. Free, no account. jobseveryhour.com</p>
</body></html>"""


FONTCSS = """@font-face{font-family:S;font-weight:400 900;src:url(FONTS/schibsted-latin.woff2) format("woff2")}
@font-face{font-family:P;font-weight:100 900;src:url(FONTS/publicsans-latin.woff2) format("woff2")}
*{box-sizing:border-box;margin:0}"""
XCOVER = """<!doctype html><html><head><meta charset="utf-8"><style>""" + FONTCSS + """
body{width:1500px;height:500px;background:#ffffff;color:#121110;font-family:P,sans-serif;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased}
h1{position:absolute;left:96px;top:150px;font:800 84px/1 S;letter-spacing:-.035em}
h1 span{background:linear-gradient(transparent 62%,TINT 62%);padding:0 .04em}
p{position:absolute;left:98px;top:258px;font-size:28px;color:#5c5852}
.big{position:absolute;left:1040px;top:-40px;width:520px;height:520px}
</style></head><body><h1>Jobs that are <span>still open</span></h1><p>Read from employers’ own careers pages. Free, no account.</p>
<svg class="big" viewBox="0 0 32 32">BIGMARK</svg></body></html>"""
LICOVER = """<!doctype html><html><head><meta charset="utf-8"><style>""" + FONTCSS + """
body{width:1584px;height:396px;background:#121110;color:#f4f1ec;font-family:P,sans-serif;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased}
h1{position:absolute;left:440px;top:100px;font:800 62px/1 S;letter-spacing:-.035em}
p{position:absolute;left:442px;top:186px;font-size:26px;color:#aca69c}
.big{position:absolute;left:1344px;top:118px;width:160px;height:160px}
</style></head><body><h1>Jobs that are still open</h1><p>Read from employers’ own careers pages · jobseveryhour.com</p>
<svg class="big" viewBox="0 0 32 32">DARKMARK</svg></body></html>"""


def logo_html():
    """The logo as it sits on a light picture: the wordmark when the name is the logo, else the mark and the name."""
    d = brand.DIRECTIONS[brand.APPLIED]
    if d.get("shape") == "clocko": return brand.wordmark_svg("")
    return f'<svg viewBox="0 0 32 32">{brand.mark(brand.APPLIED, d["mark"], "#FFFFFF")}</svg> {brand.NAME}'


ICON = """<!doctype html><html><head><meta charset="utf-8"><style>*{margin:0}body{width:SIZEpx;height:SIZEpx;background:#ffffff;overflow:hidden}
svg{display:block;width:SIZEpx;height:SIZEpx}</style></head><body><svg viewBox="0 0 32 32">MARKSVG</svg></body></html>"""


def icons():
    """The square icons: phones (180, 192, 512), the e-mail signature (96) and the LinkedIn page (400), the clock-o on white."""
    out = ROOT / "assets" / "brand"
    for name, n in (("apple-touch-icon.png", 180), ("icon-192.png", 192), ("icon-512.png", 512), (f"{brand.APPLIED}-mark-96.png", 96), ("linkedin-logo-400.png", 400)):
        shoot(ICON.replace("SIZE", str(n)).replace("MARKSVG", brand.mark_light()), n, n, out / name, jpeg=False); print(f"assets/brand/{name} written")
    # /favicon.ico: browsers and Googlebot ask for it by that name whatever the page says (it answered 404 until 17 Nov 2026)
    try:
        from PIL import Image
        Image.open(out / "icon-192.png").convert("RGBA").save(out / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)]); print("assets/brand/favicon.ico written")
    except ImportError:
        print("favicon.ico not rewritten: Pillow is not installed (pip install pillow)")


def shoot(html, w, h, out, jpeg=True):
    """Photographs one HTML page with headless Chrome at w×h and saves it to out (JPEG or PNG)."""
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = Path(tmp) / "p.html", Path(tmp) / "p.png"
        d = brand.DIRECTIONS[brand.APPLIED]
        html = (html.replace("BIGMARK", brand.mark_light()).replace("DARKMARK", brand.mark_dark()).replace("TINT", d["tint"]))
        page.write_text(html.replace("FONTS", (ROOT / "assets" / "fonts").as_uri()).replace("MARK SITENAME", logo_html()), encoding="utf8")
        subprocess.run([CHROMES[0], "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", f"--user-data-dir={tmp}/profile",
                        f"--window-size={w},{h}", "--virtual-time-budget=4000", f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True, timeout=90)
        if jpeg: subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "86", str(shot), "--out", str(out)], check=True, capture_output=True)
        else: Path(out).write_bytes(shot.read_bytes())


# The pictures of the parts of the site (share_pics.py): twenty 1200x630 cards are drawn on one page, photographed at once and cut apart.
CARDS = """<!doctype html><html><head><meta charset="utf-8"><style>""" + FONTCSS + """
body{width:1200px;background:#f6f4ef;color:#121110;font-family:P,sans-serif;-webkit-font-smoothing:antialiased}
.c{width:1200px;height:630px;position:relative;overflow:hidden;background:#f6f4ef}
.c .bg{position:absolute;right:-70px;top:-120px;width:560px;height:900px;background:#c3f0cd;transform:rotate(6deg);border-radius:40px}
.logo{position:absolute;left:64px;top:54px;display:flex;align-items:center;gap:14px;font:800 34px/1 S;letter-spacing:-.02em}
.logo svg{height:46px;width:auto}
.t{position:absolute;left:64px;top:132px;width:560px;height:318px;display:flex;align-items:center}
h1{font:800 96px/.96 S;letter-spacing:-.035em}
h1 b{font-weight:800;color:#0b6b35}
.fg{font-size:64px;line-height:1;position:absolute;left:1040px;top:44px}
.c>p{position:absolute;left:64px;top:470px;width:530px;font-size:25px;line-height:1.42;color:#4d4943}
.u{position:absolute;left:64px;bottom:34px;font:650 20px P;color:#121110}
.panel{position:absolute;left:664px;top:74px;width:472px;background:#121110;color:#f6f4ef;border-radius:20px;padding:24px 30px 14px;box-shadow:0 18px 40px rgba(18,17,16,.16)}
.ph{display:flex;align-items:center;gap:12px;font:600 21px P;color:#b9b3a9;padding-bottom:17px;border-bottom:1px solid #35312c}
.ph svg{width:30px;height:30px;fill:none;stroke:#5fd486;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.ph i{width:11px;height:11px;border-radius:50%;background:#5fd486}
.r{display:flex;align-items:center;justify-content:space-between;font:650 26px/1.2 P;padding:20px 0;border-bottom:1px solid #2a2723}
.r:last-child{border-bottom:0}
.r svg{width:20px;height:20px;fill:none;stroke:#5fd486;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round;flex:none}
.sheet{position:absolute;left:664px;top:58px;width:472px;height:640px;background:#fff;border-radius:10px;box-shadow:0 18px 44px rgba(18,17,16,.2);overflow:hidden}
.sheet img{width:100%;display:block}
.lt{padding:44px 46px;font:400 15.5px/1.62 P;color:#2b2824}.lt h2{font:800 27px/1.1 S;letter-spacing:-.02em}.lt small{display:block;color:#6d675f;font-size:14px;margin:4px 0 24px}.lt p{margin:0 0 14px}
</style></head><body>CARDS<script>
document.fonts.ready.then(function(){document.querySelectorAll('.t').forEach(function(t){var h=t.firstChild,s=96;while(s>40&&(h.scrollWidth>560||h.offsetHeight>318)){s-=2;h.style.fontSize=s+'px'}})})
</script></body></html>"""
LETTER = ("<h2>Dana Whitfield</h2><small>dana.whitfield@example.com · Columbus, OH</small><p>Dear Hiring Manager,</p><p>I am applying for the Operations Coordinator role. In my current job I plan "
          "deliveries for 14 stores and have cut late orders from 9% to 3% in one year.</p><p>Your posting asks for someone who can keep vendors, drivers and store teams on one schedule. That is my work "
          "every week: I run the Monday planning call, keep the shared board up to date and settle problems before a truck leaves.</p><p>I would like to bring the same order to your team.</p><p>Sincerely,<br>Dana Whitfield</p>")


def card(headline, sub, panel, rows, mark="", flag=""):
    h = headline.replace("[[", "<b>").replace("]]", "</b>")
    go = '<svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg>'
    if panel == "sheet":
        inner = '<div class="lt">' + LETTER + "</div>" if rows[0] == "letter" else f'<img src="{(ROOT / "assets" / "brand" / "resume-sheet.jpg").as_uri()}">'
        right = f'<div class="sheet">{inner}</div>'
    else:
        right = f'<div class="panel"><div class="ph">{mark or "<i></i>"}{panel}</div>' + "".join(f'<div class="r">{r}{go}</div>' for r in rows) + "</div>"
    return (f'<div class="c"><div class="bg"></div><div class="logo">LOGOHTML</div><div class="t"><h1>{flag + " " if flag else ""}{h}</h1></div><p>{sub}</p><div class="u">jobseveryhour.com</div>{right}</div>')


CUT = """import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
for k, to in enumerate(sys.argv[2:]):
    im.crop((0, 630 * k, 1200, 630 * (k + 1))).quantize(96, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(to, optimize=True)
"""


def share(only=()):
    """assets/share/*.png: `python3 og.py --share [names]`, all of them without names. Pillow cuts the photographs (on a Mac the system's Python has it)."""
    import build
    S = build.share_pics
    try: import PIL; py = sys.executable
    except ImportError: py = "/usr/bin/python3"
    flag = lambda c: build.flag_of(c if isinstance(c, str) else c[1] if isinstance(c, tuple) and len(c) > 1 and isinstance(c[1], str) else "")
    cards = [(n, card(h, S.FROM, "Kinds of work", rows, f'<svg viewBox="0 0 24 24">{build.ICON[build.SLUG_ICON[n]]}</svg>')) for n, (h, rows) in S.FIELDS.items()]
    cards += [(n, card(*v)) for n, v in S.PARTS.items()]
    cards += [("in-" + s, card(f"Jobs in [[{n}]]", S.FROM, "Pick your list", S.PLACE_ROWS, "", flag(c))) for n, s, c in build.PLACES]
    cards = [c for c in cards if not only or c[0] in only]
    S.DIR.mkdir(parents=True, exist_ok=True)
    logo = logo_html()
    for i in range(0, len(cards), 20):
        part = cards[i:i + 20]
        with tempfile.TemporaryDirectory() as tmp:
            page, shot = Path(tmp) / "p.html", Path(tmp) / "p.png"
            page.write_text(CARDS.replace("FONTS", (ROOT / "assets" / "fonts").as_uri()).replace("CARDS", "".join(c for _, c in part)).replace("LOGOHTML", logo), encoding="utf8")
            subprocess.run([CHROMES[0], "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", f"--user-data-dir={tmp}/profile", f"--window-size=1200,{630 * len(part)}",
                            "--virtual-time-budget=5000", f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True, timeout=180)
            subprocess.run([py, "-c", CUT, str(shot), *(str(S.DIR / f"{n}.png") for n, _ in part)], check=True, timeout=180)
    print(len(cards), "pictures,", sum(f.stat().st_size for f in S.DIR.glob("*.png")) // 1024, "KB in", S.DIR)


def main():
    rows = "".join(f'<div class="r"><i>Today</i><div><b>{t}</b><span>{p}</span></div></div>' for t, p in ROWS)
    with tempfile.TemporaryDirectory() as tmp:
        page, shot = Path(tmp) / "og.html", Path(tmp) / "og.png"
        page.write_text(HTML.replace("FONTS", (ROOT / "assets" / "fonts").as_uri()).replace("ROWS", rows).replace("MARK SITENAME", logo_html()), encoding="utf8")
        if not Path(CHROMES[0]).exists():                      # the cloud machine: Playwright's Chromium, driven from Node
            js = ("const{chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1200,height:630}});"
                  f"await p.goto('{page.as_uri()}',{{waitUntil:'networkidle'}});await p.screenshot({{path:'{shot}'}});await b.close();}})();")
            subprocess.run(["node", "-e", js], check=True, capture_output=True, timeout=90)
        else: subprocess.run([CHROMES[0], "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", f"--user-data-dir={tmp}/profile",
                        "--window-size=1200,630", "--virtual-time-budget=4000", f"--screenshot={shot}", page.as_uri()], check=True, capture_output=True, timeout=90)
        if Path("/usr/bin/sips").exists():
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "86", str(shot), "--out", str(ROOT / "assets" / "og.jpg")], check=True, capture_output=True)
        else:                                                   # elsewhere: Pillow
            from PIL import Image
            Image.open(shot).convert("RGB").save(ROOT / "assets" / "og.jpg", "JPEG", quality=86, optimize=True)
    print("assets/og.jpg written")


if __name__ == "__main__":
    if sys.argv[1:] == ["--icons"]: icons()
    elif sys.argv[1:2] == ["--share"]: share(sys.argv[2:])
    elif sys.argv[1:] == ["--banners"]:          # the three covers of the media kit, in the applied brand
        for tpl, w, h, name in ((SQUARE, 1080, 1080, "banner-square.png"), (XCOVER, 1500, 500, "banner-x.png"), (LICOVER, 1584, 396, "banner-linkedin.png")):
            shoot(tpl, w, h, ROOT / "assets" / "brand" / name, jpeg=False); print(f"assets/brand/{name} written")
    else:
        sys.exit(main())
