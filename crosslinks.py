"""Links that let every narrow page be found (the owner, 15 Nov 2026: "check the internal linking, so the site grows for every query").

A link-graph check of the built site found the long-tail pages nearly unlinked: of 2,095 "<skill> jobs in <place>" pages, 696 could not
be reached from the home page at all and 1,952 had one link or none pointing at them; the same for "<role> jobs in <place>", "<kind of
work> jobs in <place>", "entry-level <skill> jobs" and the rest. Those pages are the ones that answer long searches ("python jobs in
london"), and a page nothing links to is one search engines rarely crawl and barely trust.

So, after the build has written every page, this adds two blocks:
  - on a broad page (London jobs, Python jobs, Data analyst jobs ...): "Narrow down London jobs", its narrower pages grouped by skill,
    kind of work, role, level, with their open-job counts, largest first;
  - on a narrow page (Python jobs in London): "More like Python jobs in London", links up to each broader page (All London jobs, All
    Python jobs) and across to the nearest neighbours.
Pages are matched by their addresses, and the link text is each page's own H1, so a link says exactly what it opens.

    crosslinks.run(site_dir, urls)      urls: the site's own page addresses ("locations/london/skills/python/"), job pages left out
"""
import html, json, os, re, sys, tempfile, threading, traceback
from collections import defaultdict
from pathlib import Path

H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
COUNT = re.compile(r"\((\d[\d,]*) open")
TAG = re.compile(r"<[^>]+>")
FLAG = re.compile("[\U0001F1E6-\U0001F1FF]{2}")

GROUP = {"skills": "By skill", "kind": "By kind of work", "roles": "By role", "level": "By level", "places": "By place", "pages": "More pages",
         "remote": "Remote", "chains": "By blockchain"}
LEVELS = {"intern", "junior", "senior", "lead", "entry-level", "new"}
# Hubs whose own body is the list of their narrower pages (the crypto hub's directory of every crypto list, the tiles of the relocation
# guides): a second copy of the same links under "Narrow down ..." is not added. The narrower pages keep their links up and across.
OWN_DIR = {"crypto/", "relocate/", "guides/", "insights/", "jobs-for/"}


def low(title):
    """A page's heading inside a sentence: "Narrow down jobs in London", not "Narrow down Jobs in London"."""
    return title[0].lower() + title[1:] if title.split(" ", 1)[0] in ("Jobs", "Remote", "Entry-level", "Companies") else title


def parents(u, have, field_of=None):
    """[(broader page, group the narrower one belongs to on it)] for a page address, only pages that exist. field_of: kind of work ->
    the fields it belongs to (build.py), so a kind of work's remote and entry-level lists link up to their field's."""
    p = u.strip("/").split("/")
    out = []
    add = lambda parent, group: out.append((parent, group)) if parent in have and parent != u else None
    fields = (field_of or {}).get(p[1], ()) if len(p) > 1 else ()
    if p[0] == "categories" and len(p) == 3 and p[2] in ("remote", "entry-level"):      # categories/sales/remote/ (26 Nov 2026)
        add(f"categories/{p[1]}/", "remote" if p[2] == "remote" else "level")
        add(f"{p[2]}/", "kind")
    elif p[0] == "locations" and len(p) == 4 and p[2] == "skills":           # locations/london/skills/python/
        add(f"locations/{p[1]}/", "skills"); add(f"skills/{p[3]}/", "places")
    elif p[0] == "locations" and len(p) == 3:                              # locations/london/finance/  or  .../remote/
        add(f"locations/{p[1]}/", "remote" if p[2] == "remote" else "kind")
        add("remote/" if p[2] == "remote" else f"jobs/{p[2]}/", "places")
    elif p[0] == "roles" and len(p) == 3 and p[2] == "entry-level":        # roles/accountant/entry-level/ (20 Nov 2026: one link, from its role)
        add(f"roles/{p[1]}/", "level")
        for f_ in fields: add(f"categories/{f_}/entry-level/", "roles")    # and from its field's entry-level list, beside the others of the field
        add("entry-level/", "roles")
    elif p[0] == "roles" and len(p) == 3:                                  # roles/data-analyst/london/  or  .../remote/
        add(f"roles/{p[1]}/", "remote" if p[2] == "remote" else "places")
        if p[2] == "remote":
            for f_ in fields: add(f"categories/{f_}/remote/", "roles")
        add("remote/" if p[2] == "remote" else f"locations/{p[2]}/", "roles")
    elif p[0] == "skills" and len(p) == 3:                                 # skills/sql/entry-level/
        add(f"skills/{p[1]}/", "level")
        if p[2] == "entry-level": add("entry-level/", "skills")
    elif p[0] in ("remote", "crypto") and len(p) == 2 and p[1] not in ("skills", "chains", "roles", "in"):     # remote/design/, crypto/design/, remote/contract/
        field_ = f"jobs/{p[1]}/" in have
        add(f"{p[0]}/", "kind" if field_ else "pages")
        if field_: add(f"jobs/{p[1]}/", "remote" if p[0] == "remote" else "pages")
    elif p[0] == "jobs" and len(p) == 3:                                   # jobs/design/senior/
        add(f"jobs/{p[1]}/", "level")
    elif p[0] == "perks" and len(p) == 3:                                  # perks/visa-sponsorship/texas/
        add(f"perks/{p[1]}/", "places"); add(f"locations/{p[2]}/", "pages")
    elif p[0] == "remote" and len(p) == 3 and p[1] == "skills":            # remote/skills/kubernetes/
        add("remote/", "skills"); add(f"skills/{p[2]}/", "remote")
    elif p[0] == "crypto" and len(p) == 3 and p[1] == "chains":             # crypto/chains/ethereum/
        add("crypto/", "chains")
    elif p[0] == "crypto" and len(p) == 3:                                 # crypto/in/chicago/, crypto/roles/backend-engineer/
        add("crypto/", "places" if p[1] == "in" else "roles")
        add(f"locations/{p[2]}/" if p[1] == "in" else f"roles/{p[2]}/", "pages")
    elif p[0] in ("guides", "insights", "jobs-for") and len(p) == 2:       # guides/years-of-experience/ (20 Nov 2026: one link, from the hub)
        add(f"{p[0]}/", "pages")
    elif p[0] == "salary" and len(p) == 3:                                 # salary/100k/remote/
        add(f"salary/{p[1]}/", "remote")
    elif p[0] == "salary" and len(p) == 2:
        add("salaries/", "pages")
    elif p[0] == "relocate" and len(p) == 2:
        add("relocate/", "places"); add(f"locations/{p[1]}/", "pages")
    elif p[0] == "compare" and len(p) == 2 and "-vs-" in p[1]:             # compare/data-analyst-vs-data-scientist/, compare/python-vs-sql/
        for x_ in p[1].split("-vs-", 1):
            add(f"roles/{x_}/" if f"roles/{x_}/" in have else f"skills/{x_}/", "pages")
    elif p[0] == "companies" and len(p) == 3 and p[2].isdigit():           # companies/cloudflare/3/  (later pages of a company's jobs)
        add(f"companies/{p[1]}/", "pages")
    elif p[0] == "companies" and len(p) == 3 and p[1] == "compare" and "-vs-" in p[2]:    # companies/compare/shield-ai-vs-cloudflare/
        a_, b_ = p[2].split("-vs-", 1)
        add(f"companies/{a_}/", "pages"); add(f"companies/{b_}/", "pages")
    return out


def put(f, text):
    """The whole file or none of it: a worker killed in the middle of a write leaves the page as it was."""
    part = f.with_name("index.html.part")
    part.write_text(text, encoding="utf-8")
    os.replace(part, f)


def page_map(fn, urls):
    """One owner per file. Only small results (counts, headings or hashes) come back, in URL order.
    Fork only in the single-threaded final pass, after the records database is closed. Workers
    touch the link graph and their own files, never the jobs (even refcounts would cost copies).
    A worker that dies (the machine out of memory, for one) costs only time: its files are done again
    here, so fn must leave a file whole or untouched (put) and change nothing the second time."""
    workers = min(4, os.cpu_count() or 1, len(urls) // 1000)
    if sys.platform != "linux" or workers < 2 or threading.active_count() != 1:
        return list(map(fn, urls))
    children = []
    failed = []
    try:
        try:
            for i in range(1, workers):
                f = tempfile.TemporaryFile(mode="w+", encoding="utf-8")
                pid = os.fork()
                if not pid:
                    try:
                        json.dump(list(map(fn, urls[i::workers])), f)
                        f.flush()
                    except BaseException:
                        traceback.print_exc()
                        os._exit(1)
                    os._exit(0)
                children.append((pid, f))
            out = [None] * len(urls)
            out[::workers] = map(fn, urls[::workers])
        finally:
            for i, (pid, _) in enumerate(children, 1):
                if os.waitpid(pid, 0)[1]: failed.append(i)
        if failed: print(f"crosslinks: {len(failed)} of {workers} workers died, their pages are done in one process")
        for i, (_, f) in enumerate(children, 1):
            f.seek(0)
            out[i::workers] = list(map(fn, urls[i::workers])) if i in failed else json.load(f)
        return out
    finally:
        for _, f in children: f.close()


def heading(u, t):
    """Only the heading and count are needed to link a page from its neighbours."""
    m = H1.search(t)
    name = html.unescape(FLAG.sub("", TAG.sub("", m.group(1)))).strip() if m else u
    c = COUNT.search(t[:3000])
    return re.sub(r"\s+", " ", name), int(c.group(1).replace(",", "")) if c else 0


def run(site, urls, fix=None, same=None, field_of=None, info=None):
    """same: {page that names another as canonical: that page} (build.one_page_per_query and its CAT_HOME): such a page is left out of
    the lists of narrower pages and of neighbours, and a link up to it goes to the page that keeps its search, whose block then lists
    the narrower pages instead (26 Nov 2026: /jobs/design/senior/ is now listed on /categories/design-creative/)."""
    site = Path(site)
    same = same or {}
    have = set(urls) | set(same.values())
    if info is None: info = {}

    def meta(u):
        if u not in info:
            f = site / u / "index.html"
            t = f.read_text(encoding="utf-8") if f.exists() else ""
            info[u] = heading(u, t)
        return info[u]

    up = {}
    for u in urls:
        ps, seen = [], {u, same.get(u)}
        for parent, group in parents(u, have, field_of):
            parent = same.get(parent, parent)
            if parent not in seen and parent in have: seen.add(parent); ps.append((parent, group))
        up[u] = ps
    down = defaultdict(lambda: defaultdict(list))
    for u, ps in up.items():
        if u in same: continue                          # a copy of another page is not listed: the page it names is
        for parent, group in ps:
            down[parent][group].append(u)
    a = lambda u: f'<a href="/{u}">{html.escape(meta(u)[0])}</a>' + (f' <span>{meta(u)[1]:,}</span>' if meta(u)[1] else "")

    def narrower(parent, groups, text):
        if not groups or parent in OWN_DIR: return ""
        title = meta(parent)[0]
        body = ""
        # a field page links its remote and entry-level lists in its own first screen: not a second time at its foot
        own_ = text if parent.startswith("categories/") else ""
        for g in ("skills", "kind", "roles", "places", "chains", "level", "remote", "pages"):
            xs = sorted((x for x in groups.get(g, ()) if f'href="/{x}"' not in own_), key=lambda u: -meta(u)[1])[:60]
            if xs: body += f'<h3>{GROUP[g]}</h3><ul class="xl">' + "".join(f"<li>{a(u)}</li>" for u in xs) + "</ul>"
        if not body: return ""
        return f'<section class="sec xlinks"><div class="sec-head"><h2>Narrow down {html.escape(low(title))}</h2></div>{body}</section>'

    # Each group once, in the parent. Siblings with equal counts use URL order.
    rows = {}
    for parent, groups in down.items():
        for group, members in groups.items():
            ordered = sorted(members, key=lambda x: (-meta(x)[1], x))
            rows[parent, group] = ordered, {x: i for i, x in enumerate(ordered)}

    def neighbours(u, ps):
        if not ps: return ""
        ups = [p for p, _ in ps]
        # Neighbours by size in the first group that has any, six above and six below (part 7, linking, 20 Nov 2026): the twelve largest
        # gave every small page no link from its neighbours, and a page whose first group holds only itself (a role's remote list)
        # showed none at all. Now each narrow page is linked from the pages next to it.
        # 26 Nov 2026: the nearest group first (a kind of work's remote list beside the others of its field), and when it holds fewer
        # than twelve, the next group fills the row (the remote lists of every field), so a small field's pages keep twelve neighbours
        sib = []
        for parent_, group_ in ps:
            if (parent_, group_) not in rows: continue
            members, at_ = rows[parent_, group_]
            if len(members) > 1 and u in at_:
                k_ = at_[u]
                lo_ = max(0, min(k_ - 6, len(members) - 13))
                sib += [x for x in members[lo_:lo_ + 13] if x != u and x not in sib]
                if len(sib) >= 12: break
        sib = sib[:12]
        body = '<ul class="xl">' + "".join(f"<li>{a(p)}</li>" for p in ups) + "</ul>"
        if sib: body += f'<h3>Next to it</h3><ul class="xl">' + "".join(f"<li>{a(x)}</li>" for x in sib) + "</ul>"
        return f'<section class="sec xlinks"><div class="sec-head"><h2>More like {html.escape(meta(u)[0])}</h2></div>{body}</section>'

    def link(u):
        f = site / u / "index.html"
        try: t = f.read_text(encoding="utf-8")
        except FileNotFoundError: return 0
        block = narrower(u, down.get(u), t) + neighbours(u, up.get(u))
        if not block: return 0
        i = t.rfind("<footer")
        if i < 0 or 'class="sec xlinks"' in t: return 0
        j = t.rfind("</main>", 0, i)                     # inside the page's main content when there is a <main>
        at = j if j >= 0 else i
        if fix: block = fix(block)                       # build.py's own link touches (a field's job list -> the field page)
        put(f, t[:at] + block + t[at:])
        return 1

    pages = list(down) + [u for u, ps in up.items() if ps and u not in down]
    return sum(page_map(link, pages)), sum(len(ps) for ps in up.values())
