/* Resume builder: everything stays in this browser (localStorage). "Download PDF" uses the browser's print dialog. */
(function () {
  var root = document.getElementById('rb'); if (!root) return;
  var H = window.HRN, esc = H.esc, $ = function (id) { return document.getElementById(id); };
  var blank = { name: '', title: '', email: '', phone: '', place: '', links: '', summary: '', skills: '', interests: '', exp: [{ role: '', org: '', dates: '', text: '' }], edu: [{ what: '', org: '', dates: '' }],
    proj: [], cert: [], lang: [], vol: [], award: [], pub: [], course: [], ref: [] };
  var copy = function (x) { return JSON.parse(JSON.stringify(x)); };
  // the templates, in the order of the gallery; build.py writes /resume-templates/ and each template's page from the same ids (TPL_NAMES below)
  var TPLS = ['classic', 'modern', 'simple', 'professional', 'compact', 'executive', 'student', 'creative', 'elegant', 'bold', 'fresh', 'heritage', 'developer', 'timeline', 'minimal', 'accent', 'traditional', 'hybrid', 'clean', 'harvard', 'basic', 'highschool', 'federal', 'functional', 'academic', 'entry', 'internship', 'veteran', 'cv', 'twopage', 'mono'];
  // Design: a colour for the headings (all dark enough to print and read), a font, the paper. '' is the template's own choice.
  var COLS = [['', 'The template’s own'], ['#111111', 'Black'], ['#1f3a68', 'Navy'], ['#2b5d8a', 'Blue'], ['#0f6b6b', 'Teal'], ['#1d5c3a', 'Green'], ['#7a1f2b', 'Burgundy'], ['#4b2a5e', 'Plum'], ['#3b4a5a', 'Slate']];
  var FONTS = [['', 'Template'], ['inter', 'Inter'], ['arial', 'Arial'], ['georgia', 'Georgia'], ['times', 'Times New Roman']];
  var PAPER = { letter: [816, 1056, 'Letter'], a4: [794, 1123, 'A4'] }, MARGIN = 48;
  // every section of the sheet by its standard heading; the visitor may put them in another order, rename or hide them (data.order,
  // data.titles, data.hide: strategy item 34, 23 Dec 2026)
  var SECNAME = { summary: 'Summary', exp: 'Experience', proj: 'Projects', edu: 'Education', cert: 'Certifications', skills: 'Skills', lang: 'Languages', interests: 'Interests',
    vol: 'Volunteering', award: 'Awards', course: 'Courses', pub: 'Publications', ref: 'References' };          // CSS pixels at 96 per inch; a half-inch margin on every side
  var fill = function (d) {                                                         // a damaged, old or foreign value must not break the builder
    if (!d || typeof d !== 'object' || Array.isArray(d)) d = {};
    Object.keys(blank).forEach(function (k) {
      if (Array.isArray(blank[k]) ? !Array.isArray(d[k]) || (!d[k].length && blank[k].length) : typeof d[k] !== 'string') d[k] = copy(blank[k]);
      else if (Array.isArray(d[k])) d[k] = d[k].filter(function (x) { return x && typeof x === 'object'; });
    });
    if (TPLS.indexOf(d.tpl) < 0) d.tpl = 'classic';
    if (!COLS.some(function (c) { return c[0] === d.col; })) delete d.col;
    if (!FONTS.some(function (f) { return f[0] === d.font; })) delete d.font;
    if (!PAPER[d.paper]) delete d.paper;
    if (typeof d.fs !== 'number' || !(d.fs >= 10.5 && d.fs <= 16)) delete d.fs;
    if (typeof d.lh !== 'number' || !(d.lh >= 1.2 && d.lh <= 1.8)) delete d.lh;
    ['order', 'hide'].forEach(function (k) {
      if (!Array.isArray(d[k])) { delete d[k]; return; }
      d[k] = d[k].filter(function (x, i, a) { return SECNAME[x] && a.indexOf(x) === i; }); if (!d[k].length) delete d[k];
    });
    if (d.titles && typeof d.titles === 'object' && !Array.isArray(d.titles)) {
      Object.keys(d.titles).forEach(function (k) { var v = d.titles[k]; if (!SECNAME[k] || typeof v !== 'string' || !v.trim() || v.length > 40) delete d.titles[k]; });
      if (!Object.keys(d.titles).length) delete d.titles;
    } else delete d.titles;
    if (typeof d.ex !== 'string' || !/^[a-z0-9-]+(:entry|:senior)?$/.test(d.ex)) delete d.ex;          // the example this resume was opened from, filled in
    return d;
  };
  // Letter where the visitor's browser says US, Canada, Mexico or the Philippines (or just "en"), A4 everywhere else, until they pick one
  var paperOf = function (d) { return d.paper || (/^en$|-(US|CA|MX|PH)$/i.test(navigator.language || 'en') ? 'letter' : 'a4'); };
  var data = fill(H.get('hrn_resume', null));
  /* A resume shared by a link (/resume/#view=…, 22 Dec 2026): the whole resume travels in the address after the #, which a browser never
     sends to a server, so it is kept nowhere but in the link. It opens read-only: while it is shown nothing is saved, and this browser's
     own resumes stay as they were unless the visitor asks for an editable copy. */
  var viewing = /^#view=/.test(location.hash), ownData = data;
  /* Several resumes, one per kind of job: the open one stays in hrn_resume, which the other pages read; the others, with the posting
     each was aimed at, wait in hrn_resume_set. */
  var SET = H.get('hrn_resume_set', null);
  if (!SET || typeof SET !== 'object' || !Array.isArray(SET.items) || !SET.items.length) SET = { cur: 'r1', items: [{ id: 'r1', label: '' }] };
  SET.items = SET.items.filter(function (x) { return x && typeof x.id === 'string'; }).slice(0, 30);
  if (!SET.items.length) SET.items = [{ id: 'r1', label: '' }];
  if (!SET.items.some(function (x) { return x.id === SET.cur; })) SET.cur = SET.items[0].id;
  // the template, the colour, the font and the size on one sheet element (the preview, or a small picture in the Design gallery)
  var styleSheet = function (el, d, tpl) {
    el.className = 'rbs tpl-' + (tpl || d.tpl) + (d.font ? ' ff-' + d.font : '');
    if (d.col) el.style.setProperty('--uac', d.col); else el.style.removeProperty('--uac');
    if (d.fs) el.style.setProperty('--fs', d.fs + 'px'); else el.style.removeProperty('--fs');
    el.style.lineHeight = d.lh ? String(d.lh) : '';
  };
  var applyTpl = function () {
    var pv = $('rb-preview'), sel = $('rb-tpl'); styleSheet(pv, data); if (sel) sel.value = data.tpl;
    Array.prototype.forEach.call(document.querySelectorAll('.tplcard'), function (c) { c.classList.toggle('on', c.getAttribute('data-pick') === data.tpl); });
  };
  var save = function () { if (!viewing) { H.set('hrn_resume', data); accSoon(); } };
  var cutText = function (t, n) { t = String(t || ''); return t.length > n ? t.slice(0, n) + '…' : t; };
  var copyText = function (txt, ok) {
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(txt).then(ok, function () {});
    else { var ta = document.createElement('textarea'); ta.value = txt; document.body.appendChild(ta); ta.select(); try { document.execCommand('copy'); ok(); } catch (e) {} ta.remove(); }
  };
  var field = function (label, key, type, ph) {
    return '<label class="rl">' + label + (type === 'area' ? '<textarea data-k="' + key + '" rows="4" placeholder="' + ph + '">' + esc(data[key]) + '</textarea>'
      : '<input type="text" data-k="' + key + '" placeholder="' + ph + '" value="' + esc(data[key]) + '">') + '</label>';
  };
  /* The lists of the resume: jobs, schools, projects, certificates, languages. Each field is [key, placeholder, label for screen readers]. */
  var LISTS = {
    exp: { f: [['role', 'Job title'], ['org', 'Company'], ['dates', '2022 – now', 'Dates']], text: 'One achievement per line. Start with a verb, add a number where you can.', add: '+ Add a job', del: 'Remove this job', hints: true, one: 'job' },
    edu: { f: [['what', 'Degree or course'], ['org', 'School'], ['dates', '2018 – 2022', 'Dates']], add: '+ Add education', del: 'Remove', one: 'school' },
    proj: { f: [['name', 'Project name'], ['link', 'github.com/you/project', 'Link']], text: 'What it does and what came of it: users, downloads, time saved. One point per line.', add: '+ Add a project', del: 'Remove this project', hints: true, one: 'project' },
    cert: { f: [['name', 'Certificate or license'], ['org', 'Issued by'], ['date', '2024', 'Year']], add: '+ Add a certificate', del: 'Remove', one: 'certificate' },
    lang: { f: [['name', 'Language'], ['level', 'Native, fluent, B2…', 'Level']], add: '+ Add a language', del: 'Remove', levels: true, one: 'language' },
    // five more sections (strategy item 34, 23 Dec 2026): each shows in the form only once it is added, and on the sheet only when filled.
    // The builder's words are in American spelling, as the rest of the site (23 Dec 2026: "Organisation", "Award or honour", "licence",
    // "Colour of the headings", "centred" and "grey" were British)
    vol: { f: [['role', 'Role'], ['org', 'Organization'], ['dates', '2022 – now', 'Dates']], text: 'What you did and what came of it: people helped, money raised. One point per line.', add: '+ Add volunteering', del: 'Remove', hints: true, one: 'role', head: 'Volunteering', chip: 'Volunteering' },
    award: { f: [['name', 'Award or honor'], ['org', 'Given by'], ['date', '2024', 'Year']], add: '+ Add an award', del: 'Remove', one: 'award', head: 'Awards', chip: 'Awards' },
    course: { f: [['name', 'Course or training'], ['org', 'Given by'], ['date', '2024', 'Year']], add: '+ Add a course', del: 'Remove', one: 'course', head: 'Courses', chip: 'Courses' },
    pub: { f: [['name', 'Title'], ['org', 'Journal, site or publisher'], ['date', '2024', 'Year']], add: '+ Add a publication', del: 'Remove', one: 'publication', head: 'Publications', chip: 'Publications' },
    ref: { f: [['name', 'Name'], ['org', 'Their job title and company'], ['contact', 'Email or phone', 'Contact']], add: '+ Add a reference', del: 'Remove', one: 'reference', head: 'References', chip: 'References' }
  };
  var EXTRA = ['vol', 'award', 'course', 'pub', 'ref'];
  var contactOf = function (d) { return [d.email, d.phone, d.place].concat(String(d.links || '').split(',')).map(function (v) { return String(v == null ? '' : v).trim(); }).filter(Boolean).join(' · '); };
  /* The rows of a list that are printed, the same in the sheet, in Word and in plain text (25 Dec 2026): a row needs one of these fields.
     An award with nothing but a year was in the Word file and not on the sheet, and a field left with a space in it counted as filled. */
  var SHOWN = { exp: ['role', 'org', 'text'], edu: ['what', 'org'], proj: ['name', 'text'], cert: ['name', 'org'], lang: ['name'], vol: ['role', 'org', 'text'],
    award: ['name', 'org'], course: ['name', 'org'], pub: ['name', 'org'], ref: ['name', 'org', 'contact'] };
  var rowsOf = function (k, d) { return (d[k] || []).filter(function (x) { return x && SHOWN[k].some(function (f) { return String(x[f] || '').trim(); }); }); };
  // two fields of one line: a school with no degree is "Lincoln High School", not ", Lincoln High School"
  var both = function (a, b, s) { return [a, b].map(function (v) { return String(v == null ? '' : v).trim(); }).filter(Boolean).join(s); };
  var filledOf = function (k, d) { return ((d || data)[k] || []).filter(function (x) { return x && LISTS[k].f.concat([['text']]).some(function (f) { return String(x[f[0]] || '').trim(); }); }); };
  var emptyOf = function (k) { var o = {}; LISTS[k].f.forEach(function (x) { o[x[0]] = ''; }); if (LISTS[k].text) o.text = ''; return o; };
  /* Hints under each line of a job or project, as it is typed: a verb first, a number, two lines at most (the bullet point tool's rules). */
  var hintsHtml = function (text) {
    var T = window.HRNT; if (!T || !T.lineHints) return '';
    var rows = String(text || '').split('\n').map(T.lineHints).filter(Boolean);
    if (!rows.length) return '';
    var bad = rows.filter(function (r) { return !r.ok || r.hints.length; }), good = rows.length - rows.filter(function (r) { return !r.ok; }).length;
    return '<p class="rbh-sum"><b class="' + (good === rows.length ? 'ok' : '') + '">' + good + ' of ' + rows.length + '</b> line' + (rows.length === 1 ? '' : 's') + ' read well</p>'
      + (bad.length ? '<ul class="rbh">' + bad.map(function (r) {
        var lvl = r.hints.some(function (h) { return h.level === 'fix'; }) ? 'fix' : r.ok ? 'info' : 'warn';
        return '<li class="' + lvl + '"><span class="rbh-l">' + esc(r.text.length > 54 ? r.text.slice(0, 52).replace(/\s+\S*$/, '') + '…' : r.text) + '</span><span class="rbh-t">' + r.hints.map(function (h) { return esc(h.t); }).join(' · ') + '</span></li>';
      }).join('') + '</ul>' : '');
  };
  /* ↑ and ↓ on each job, school, project, certificate and language (strategy item 34, 23 Dec 2026): the order of the form is the order
     of the sheet, and a job typed last no longer has to be retyped to go first. Buttons, so the keyboard reaches them. */
  var moveBtns = function (k, i, n) {
    if (n < 2) return '';
    var L = LISTS[k];
    return '<span class="rb-mvs"><button class="rb-mv" type="button" data-mv="-1" aria-label="Move this ' + L.one + ' up" title="Move up"' + (i === 0 ? ' disabled' : '') + '>↑</button>'
      + '<button class="rb-mv" type="button" data-mv="1" aria-label="Move this ' + L.one + ' down" title="Move down"' + (i === n - 1 ? ' disabled' : '') + '>↓</button></span>';
  };
  var listBlock = function (k, x, i, n) {
    var L = LISTS[k];
    return '<div class="rblock" data-list="' + k + '" data-i="' + i + '"><div class="rrow">' + L.f.map(function (f) {
        var inp = '<input type="text" data-f="' + f[0] + '" placeholder="' + esc(f[1]) + '" aria-label="' + esc(f[2] || f[1]) + '" value="' + esc(x[f[0]]) + '"' + (L.levels && f[0] === 'level' ? ' list="rb-levels"' : '') + '>';
        return f[0] === 'dates' ? '<span class="rb-dwrap">' + inp + '<button type="button" class="rb-dpick" data-dpick aria-expanded="false" aria-label="Pick the dates" title="Pick the dates">'
          + '<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><rect x="3" y="4.5" width="14" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M3 8.5h14M7 3v3M13 3v3" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg></button></span>' : inp;
      }).join('') + '</div>'
      + (L.text ? '<textarea data-f="text" rows="' + Math.min(9, Math.max(4, String(x.text || '').split('\n').length + 1)) + '" placeholder="' + esc(L.text) + '">' + esc(x.text) + '</textarea>' : '')
      + (L.hints ? '<div class="rbh-box" aria-live="polite">' + hintsHtml(x.text) + '</div>' : '')
      + '<div class="rb-bfoot">' + moveBtns(k, i, n || 0) + '<button class="linkbtn" type="button" data-del="' + k + '">' + L.del + '</button></div></div>';
  };
  var listOf = function (k) { return data[k].map(function (x, i, a) { return listBlock(k, x, i, a.length); }).join('') + '<p><button class="btn ghost sm" type="button" data-add="' + k + '">' + LISTS[k].add + '</button></p>'; };
  /* The summary step: a word count, and the request for an AI assistant in the tone the visitor picks. */
  var tone = H.get('hrn_rb_tone', 'plain');
  var sumCount = function () {
    var n = String(data.summary || '').split(/\s+/).filter(Boolean).length;
    return n ? n + (n === 1 ? ' word' : ' words') + (n > 60 ? ': over 60, cut it to two or three lines' : n < 20 ? ': a summary is usually 30 to 60 words' : ': a good length') : 'Aim for 30 to 60 words.';
  };
  var sumAI = function () {
    var T = window.HRNT; if (!T || !T.TONES) return '';
    return '<div class="rb-sumai"><p><b>Let an AI assistant draft it</b><span>From the jobs you entered, in the tone you pick. It copies the request; you paste it and check every line.</span></p>'
      + '<p class="rb-tones" role="radiogroup" aria-label="Tone">' + T.TONES.map(function (t) { return '<button type="button" class="chipbtn" role="radio" aria-checked="' + (tone === t[0]) + '" aria-pressed="' + (tone === t[0]) + '" data-tone="' + t[0] + '">' + t[1] + '</button>'; }).join('') + '</p>'
      + '<p class="rb-sumgo">' + [['ChatGPT', 'https://chatgpt.com/'], ['Claude', 'https://claude.ai/new'], ['Perplexity', 'https://www.perplexity.ai/']].map(function (g) {
        return '<a href="' + g[1] + '" target="_blank" rel="nofollow noopener" data-asksum="1">Write it with ' + g[0] + '</a>'; }).join('') + '</p>'
      + '<p class="note" id="rb-sum-done" hidden>Copied. Paste it in the assistant’s message box (Ctrl+V or ⌘V).</p></div>';
  };
  /* The summary from the visitor's own resume, without AI (strategy item 11): the headline, the years worked (overlaps counted once),
     the first two skills and the line with the biggest number, in three shapes. Nothing is invented: a part that is missing is left out. */
  var sumParts = function () {
    var role = String(data.title || '').trim() || ((data.exp.filter(function (x) { return x.role; })[0] || {}).role || '').trim();
    var n = union(data.exp.map(function (x) { return range(x.dates); }).filter(Boolean));
    var sk = String(data.skills || '').split(/,(?!\d{3}\b)|[;\n]/).map(function (x) { return x.trim(); }).filter(Boolean).slice(0, 2)
      .map(function (x) { return /^[A-Z][a-z]+( [a-z][a-z-]*)+$/.test(x) ? x.charAt(0).toLowerCase() + x.slice(1) : x; });     // "Patient care" reads as words mid-sentence; "Python", "IV therapy" keep their capitals
    var best = null, bv = 0;
    data.exp.concat(data.proj || []).forEach(function (x) {
      linesOf(x.text).forEach(function (l) {
        if (/\[number\]|#/.test(l) || l.length > 150) return;
        var m = l.match(/\d[\d,.]*/g); if (!m) return;
        var v = Math.max.apply(null, m.map(function (z) { return parseFloat(z.replace(/,/g, '')) || 0; }));
        if (/%/.test(l)) v = Math.max(v, 1000) + v;                 // a share or a change reads as a result: it goes first
        if (/[$€£]|\b\d+(?:\.\d+)?\s?[KkMmBb]\b/.test(l)) v += 2000;
        if (v > bv) { bv = v; best = l; }
      });
    });
    var first = '';                                                // no line with a number: the first line of the latest job still says what was done
    if (!best) data.exp.some(function (x) { first = linesOf(x.text).filter(function (l) { return !/\[number\]|#/.test(l) && l.length <= 150; })[0] || ''; return first; });
    var org = ((data.exp.filter(function (x) { return x.org; })[0]) || {}).org || '';
    var cur = data.exp[0] && /now|present|current|today/i.test(data.exp[0].dates || '') ? String(data.exp[0].org || '').trim() : '';
    return { role: role, n: n, sk: sk, best: best, first: first, org: org, cur: cur, curRole: cur ? String(data.exp[0].role || '').trim() : '' };
  };
  var lc1 = function (l) { return /^[A-Z][a-z]/.test(l) ? l.charAt(0).toLowerCase() + l.slice(1) : l; };
  var uc1 = function (l) { return /^[a-z]+(?=[\s,;:.]|$)/.test(l) ? l.charAt(0).toUpperCase() + l.slice(1) : l; };      // "cut late shipments" starts a sentence; "eBay", "iOS" keep theirs
  var dot = function (l) { l = String(l).trim().replace(/[;,]$/, ''); return /[.!?]$/.test(l) ? l : l + '.'; };
  var yrs = function (n) { var y = Math.floor(n / 12); return n < 12 ? '' : (y === 1 ? '1 year' : y + ' years'); };
  var sumDrafts = function () {
    var p = sumParts(); if (!p.role) return [];
    var early = p.n > 0 && p.n < 12, y = yrs(p.n), ks = p.sk.join(' and '), out = [];
    var R = early ? 'Early-career ' + p.role.charAt(0).toLowerCase() + p.role.slice(1) : p.role.charAt(0).toUpperCase() + p.role.slice(1);
    var base = p.role.replace(/^(senior|junior|lead|principal|staff)\s+/i, '');
    var with_ = y ? ' with ' + y + ' of experience' : '';
    // 1. plain: who, how long, best at, one result. The result is its own sentence, as a resume line reads (23 Dec 2026: "... in forklift
    // operation. For example: cut late shipments by 18% in six months." did not read like a summary, and a line typed in lower case
    // began the second summary with a small letter). With no line that has a number, the first line of the latest job is its own
    // sentence too: "Recent work: led the night shift." was the same label before a small-letter fragment.
    out.push(!ks && !p.best && p.first ? dot(R + with_ + ' who ' + lc1(p.first))
      : dot(R + with_ + (ks ? (y ? ' in ' : ', skilled in ') + ks : '')) + (p.best ? ' ' + dot(uc1(p.best)) : p.first ? ' ' + dot(uc1(p.first)) : ''));
    // 2. the result first
    if (p.best) out.push(dot(uc1(p.best)) + ' ' + dot(R + with_ + (ks ? ', strongest in ' + ks : '')));
    // 3. where now, and what next
    var now_ = p.cur && p.curRole ? p.curRole.charAt(0).toUpperCase() + p.curRole.slice(1) + ' at ' + p.cur : R;        // the job held now, by its own name
    out.push(dot(now_ + (y ? (p.cur ? ', ' : ' with ') + y + ' in the field' : '') + (ks ? ', known for ' + ks : '')) + ' Open to ' + (now_ === R ? 'new ' + base : p.role) + ' roles.');
    return out.filter(function (x, i, a) { return x.length > 25 && a.indexOf(x) === i; }).slice(0, 3);
  };
  var sumBuild = function () {
    var dr = sumDrafts();
    if (!dr.length) return '<p class="note">Add the job you want (Contact) or one job (Experience), and three ready summaries built from your own lines appear here.</p>';
    var p = sumParts(), miss = [];
    if (!p.n) miss.push('dates on your jobs (for the years)');
    if (!p.sk.length) miss.push('skills');
    if (!p.best) miss.push('a line with a number in Experience');
    return '<p class="rb-sbh"><b>Built from your resume</b><span>Your headline, years, first two skills and your line with the biggest number. Pick one, then make it yours.</span></p>'
      + '<ol class="rb-sbl">' + dr.map(function (x, i) { return '<li><p>' + esc(x) + '</p><button type="button" class="btn ghost sm" data-sumuse="' + i + '" title="Puts this text in the Summary box above">Use this</button></li>'; }).join('') + '</ol>'
      + (miss.length ? '<p class="note">Add ' + miss.join(', ') + ' to make these stronger.</p>' : '');
  };
  // common kinds of work for the start screen: slugs of /resume/examples/ (data/resume-examples.json)
  var EX_COMMON = [['nursing', 'Registered nurse'], ['software-engineer', 'Software engineer'], ['retail-sales-associate', 'Retail sales'], ['data-analyst', 'Data analyst'],
    ['project-manager', 'Project manager'], ['warehouse-associate', 'Warehouse'], ['account-executive', 'Sales'], ['marketing-manager', 'Marketing']];
  // a text box is as high as its text, so no line of a job is hidden in it
  var growAll = function () { Array.prototype.forEach.call(document.querySelectorAll('#rb-form .rsec.on textarea[data-f],#rb-form .rsec.on textarea[data-k]'), function (t) { if (t.scrollHeight > t.clientHeight + 2) t.style.height = Math.min(t.scrollHeight + 4, 420) + 'px'; }); };
  var drawForm = function () {
    var exp = listOf('exp'), edu = listOf('edu');
    var sec = function (id, inner, after) { return '<div class="rsec' + (tab === id ? ' on' : '') + '" data-sec="' + id + '">' + inner + nextBtn(id) + (after || '') + '</div>'; };
    var fileIn = '<input type="file" id="rb-file" accept=".docx,.pdf,.txt,.md,.json" hidden>';
    $('rb-form').innerHTML =
      // the first screen of the page asks how to start (21 Dec 2026), so the first step is only the fields; the other ways in are folded under them
      sec('contact', (impMsg ? '<p class="note rb-impmsg" role="status">' + impMsg + (/^<b>Read from/.test(impMsg) && data.name && data.title
        ? '<br>Name: <b>' + esc(data.name) + '</b>, job title: <b>' + esc(data.title) + '</b>. <button type="button" class="linkbtn" id="rb-swap">Wrong way round? Swap them</button>' : '') + '</p>' : '') +
        // the job you want comes first (CVMaker asks for the desired job title before anything else): it is the headline under the name,
        // and it brings the example, the skills employers ask for in that work and lines to start from
        field('Target job title (the headline under your name)', 'title', 'text', 'SEO Specialist') + field('Full name', 'name', 'text', 'Alex Morgan') +
        '<div class="rrow">' + field('Email', 'email', 'text', 'you@example.com') + field('Phone', 'phone', 'text', '+1 555 010 0199') + '</div>' +
        '<div class="rrow">' + field('Location', 'place', 'text', paperOf(data) === 'letter' ? 'Austin, TX' : 'Berlin, open to remote') + field('Links', 'links', 'text', 'github.com/you') + '</div>',
      '<details class="rb-imp no-print"' + (pasteOpen ? ' open' : '') + '><summary>Bring in an old resume, or open an example</summary>' +
        '<p><b>Already have a resume?</b><span>Word, PDF, text or JSON Resume: it is read in this browser, nothing is uploaded.</span></p>' +
        '<p class="rb-imp-a"><label class="btn ghost sm">Import a file' + fileIn + '</label>' +
        '<button class="linkbtn" type="button" id="rb-paste">or paste the text</button></p>' +
        '<div id="rb-pastebox"' + (pasteOpen ? '' : ' hidden') + '><textarea id="rb-pastetext" rows="7" placeholder="Paste the whole resume as text: name, contacts, experience, education, skills"></textarea>' +
        '<p><button class="btn sm" type="button" id="rb-pasteread">Read it</button></p></div>' +
        // the example for your work, filled in (plan item 4.7, 20 Nov 2026): common kinds of work in one click, any other by name
        '<p class="rb-exq"><span>Open a filled-in example to change line by line:</span>' + EX_COMMON.map(function (x) { return '<button type="button" class="chipbtn" data-exopen="' + x[0] + '">' + x[1] + '</button>'; }).join('') + '</p>' +
        '<p class="rb-imp-a rb-start"><label for="rb-expick">Another job:</label> <input id="rb-expick" list="rb-exlist" placeholder="Type a job, for example nurse" autocomplete="off"><datalist id="rb-exlist"></datalist> <button class="btn ghost sm" type="button" id="rb-exgo">Open it</button></p></details>') +
      sec('summary', field('Summary', 'summary', 'area', 'Two or three sentences: what you do, for how long, and what you are best at.') + '<p class="note rb-sumc" id="rb-sumc">' + sumCount() + '</p><div class="rb-sumb no-print" id="rb-sumb">' + sumBuild() + '</div>' + sumAI()) +
      sec('experience', '<span class="flabel">Experience</span>' + exp + '<div id="rb-tsug" class="rb-tsug no-print" aria-live="polite">' + sugHtml(false) + '</div>') +
      sec('education', '<span class="flabel">Education</span>' + edu) +
      sec('skills', '<span class="flabel">Skills</span>' + field('Comma-separated', 'skills', 'text', 'Python, PostgreSQL, AWS, Kubernetes') +
        '<div id="rb-ssug" class="rb-tsug no-print" aria-live="polite">' + sugHtml(true) + '</div>') +
      sec('more', '<p class="note rb-more-n">Each of these is optional: a section with nothing in it is left off the page.</p>'
        + '<span class="flabel">Projects</span>' + listOf('proj') + '<span class="flabel">Certificates and licenses</span>' + listOf('cert')
        + '<span class="flabel">Languages</span>' + listOf('lang')
        + '<span class="flabel">Interests</span>' + field('Two to four, each specific (optional)', 'interests', 'text', 'Volunteer soccer coach, two seasons · Half-marathons, three finished')
        + EXTRA.filter(function (k) { return data[k].length; }).map(function (k) { return '<span class="flabel">' + LISTS[k].head + '</span>' + listOf(k); }).join('')
        + (EXTRA.some(function (k) { return !data[k].length; }) ? '<div class="rb-addsec"><span>Add a section</span>' + EXTRA.filter(function (k) { return !data[k].length; }).map(function (k) {
            return '<button type="button" class="chipbtn" data-add="' + k + '">+ ' + LISTS[k].chip + '</button>'; }).join('') + '</div>' : '')
        + '<datalist id="rb-levels"><option value="Native"><option value="Fluent"><option value="Professional"><option value="Conversational"><option value="Basic"><option value="C2"><option value="C1"><option value="B2"><option value="B1"><option value="A2"></datalist>') +
      sec('finish', finishUp());
    if (pasteText) $('rb-pastetext').value = pasteText;
    drawTabs(); drawSet(); drawMode(); needSug(); growAll();
  };
  /* ---- Import an old resume, as resumai and Rezi offer it: a Word file is unzipped here (the browser's own DecompressionStream), a PDF
     is read with pdf.js, loaded only when a PDF is chosen; the text goes through HRNT.parseResume. Nothing leaves the browser. ---- */
  var impMsg = '', pasteOpen = false, pasteText = '';
  // Keep the source available for comparison, only in this tab. Never put it
  // or the lines waiting for review in saved, shared or printed resumes.
  var clearImport = function () { impMsg = pasteText = ''; pasteOpen = false; };
  var PDFJS = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/';
  var docxXml = function (buf, warnings) {
    var v = new DataView(buf), u8 = new Uint8Array(buf), eocd = -1, i, dec = new TextDecoder(), files = {};
    for (i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (v.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    if (eocd < 0) return Promise.reject(new Error('This is not a Word (.docx) file.'));
    var n = v.getUint16(eocd + 10, true), p = v.getUint32(eocd + 16, true);
    for (i = 0; i < n && v.getUint32(p, true) === 0x02014b50; i++) {
      var method = v.getUint16(p + 10, true), size = v.getUint32(p + 20, true), nl = v.getUint16(p + 28, true), xl = v.getUint16(p + 30, true), cl = v.getUint16(p + 32, true), off = v.getUint32(p + 42, true);
      var name = dec.decode(u8.subarray(p + 46, p + 46 + nl));
      if (/^word\/(?:document\.xml|(?:header|footer)\d*\.xml|_rels\/document\.xml\.rels)$/.test(name)) {
        var start = off + 30 + v.getUint16(off + 26, true) + v.getUint16(off + 28, true);
        files[name] = { method: method, raw: u8.subarray(start, start + size) };
      }
      p += 46 + nl + xl + cl;
    }
    if (!files['word/document.xml']) return Promise.reject(new Error('This is not a Word (.docx) file.'));
    var read = function (key) {
      var f = files[key];
      if (!f) return Promise.resolve('');
      if (f.method === 0) return Promise.resolve(dec.decode(f.raw));
      if (f.method !== 8 || typeof DecompressionStream === 'undefined') return Promise.reject(new Error('This browser cannot open Word files. Paste the text instead.'));
      return new Response(new Blob([f.raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
    };
    // A template can contain unused headers. Only include ones the document
    // references. A contact line in the footer also belongs above the jobs.
    return read('word/document.xml').then(function (xml) {
      var refs = [], body = docxText(xml, refs);
      if (!refs.length) return body;
      return read('word/_rels/document.xml.rels').then(function (rels) {
        var parts = {}, doc = new DOMParser().parseFromString(rels, 'application/xml');
        Array.prototype.forEach.call(doc.getElementsByTagNameNS('*', 'Relationship'), function (el) {
          var target = el.getAttribute('Target') || '';
          if (/^(?:\/word\/)?(?:header|footer)\d*\.xml$/.test(target)) parts[el.getAttribute('Id')] = 'word/' + target.replace(/^\/word\//, '');
        });
        return Promise.all(refs.map(function (id) { return read(parts[id]); }));
      }).then(function (extras) {
        var head = [];
        extras.forEach(function (part) {
          if (!part) { if (warnings) warnings.push('Check the header and footer. Some text could not be read.'); return; }
          var s = docxText(part).trim();
          if (s && !/^\d{1,3}$/.test(s) && head.indexOf(s) < 0) head.push(s);
        });
        return head.concat([body]).join('\n');
      });
    });
  };
  var docxText = function (xml, refs) {
    var doc = new DOMParser().parseFromString(xml, 'application/xml'), W = doc.documentElement.namespaceURI;
    if (doc.getElementsByTagName('parsererror').length) throw new Error('This Word file could not be read. Paste the text instead.');
    if (refs) ['headerReference', 'footerReference'].forEach(function (tag) {
      Array.prototype.forEach.call(doc.getElementsByTagNameNS(W, tag), function (el) {
        var id = el.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships', 'id');
        if (refs.indexOf(id) < 0) refs.push(id);
      });
    });
    return Array.prototype.map.call(doc.getElementsByTagNameNS(W, 'p'), function (para) {
      var nested = para.getElementsByTagNameNS(W, 'p').length, s = '';
      Array.prototype.forEach.call(para.getElementsByTagNameNS(W, '*'), function (el) {
        if (nested) { // A text box has paragraphs of its own. Read each one only once.
          var parent = el.parentNode;
          while (parent !== para && parent.localName !== 'p') parent = parent.parentNode;
          if (parent !== para) return;
        }
        if (el.localName === 'numPr') s += '• ';
        else if (el.localName === 't') s += el.textContent;
        else if (el.localName === 'tab' && el.parentNode.localName === 'r') s += '\t';  // not the tab stop in the paragraph settings
        else if (el.localName === 'br' || el.localName === 'cr') s += '\n';
      });
      return s;
    }).join('\n');
  };
  var pdfLib = function () {
    if (window.pdfjsLib) return Promise.resolve(window.pdfjsLib);
    return new Promise(function (ok, no) {
      var sc = document.createElement('script'); sc.src = PDFJS + 'pdf.min.js'; sc.crossOrigin = 'anonymous';
      sc.onload = function () { window.pdfjsLib.GlobalWorkerOptions.workerSrc = PDFJS + 'pdf.worker.min.js'; ok(window.pdfjsLib); };
      sc.onerror = function () { no(new Error('The PDF reader did not load. Check the connection, or paste the text instead.')); };
      document.head.appendChild(sc);
    });
  };
  // pdf.js can emit an entire column before the next, or pieces of both on
  // every line. Group by baseline first and join nearby runs left to right.
  // "H E N R Y WA L S H", "S U M M A R Y": letters set apart come out of a PDF as letters. They are put together again, and cut into words by the
  // words of the resume itself (its email, its summary) and those of the usual headings: the gap between two words is not in the text.
  var HEADWORDS = ('a about academic accomplishments achievements activities additional affiliations and areas associations awards background board career certificates certifications clinical competencies contact core course courses coursework ' +
    'details development education employment experience expertise extracurricular field for goals highlights history honors impact in information interests internships key languages leadership licenses licensure me memberships military ' +
    'objective of overview patents personal portfolio positions presentations professional profile projects proficiencies publications qualifications qualification references relevant research results rotations selected service skills ' +
    'software strengths summary teaching technical technologies tools training volunteer volunteering volunteerism work').split(' ');
  var unspace = function (text) {
    var spaced = /^(?:[\p{L}&'’.]{1,3} +){3,}[\p{L}&'’.]{1,3}$/u, words = null;
    return text.split('\n').map(function (line) {
      return line.split('\t').map(function (cell) {
        var t = cell.trim(), bits = t.split(/ +/);
        if (!spaced.test(t) || bits.filter(function (b) { return b.length === 1; }).length < bits.length * 0.7) return cell;
        if (!words) {
          words = {}; HEADWORDS.forEach(function (w) { words[w] = 1; });
          (text.toLowerCase().match(/\p{L}{2,}/gu) || []).forEach(function (w) { words[w] = 1; });
        }
        return t.split(/ {2,}/).map(function (part) {
          var run = part.replace(/ /g, ''), low = run.toLowerCase(), best = [''], i, j;
          for (i = 1; i <= run.length; i++) for (j = Math.max(0, i - 24); j < i; j++) {
            if (best[j] === undefined || !words[low.slice(j, i)] && low.slice(j, i) !== '&') continue;
            var way = (best[j] ? best[j] + ' ' : '') + run.slice(j, i);
            if (best[i] === undefined || way.length < best[i].length) best[i] = way;
          }
          return best[run.length] || run;
        }).join(' ');
      }).join('\t');
    }).join('\n');
  };
  // One column of a page, row by row: {x, end, y, size, one, s}. Chrome draws the dots of a list as shapes, so the PDF of our own page (and of
  // any resume printed from a browser) held none, and "Sized the US market for a medical device at $900M" was read as a job. The indent says which rows
  // are a list; the space between the rows and the room left at the end of the line say where a point begins and where it only goes on.
  var HEADING = /^(?:(?:work|professional|relevant|career) )?(?:experience|employment|history|education|(?:key |core |technical )?skills|summary|profile|objective|projects|languages|certifications)\b[\s:\d]*$/i;
  var pdfLines = function (rows) {
    if (!rows.length) return '';
    var edge = Math.max.apply(null, rows.map(function (r) { return r.end; })), exact = rows.filter(function (r) { return edge - r.end < 1; }).length > 1;
    var at = {}, marked = 0;
    var caps = function (t) { return t === t.toUpperCase() && /\p{L}/u.test(t) && t.replace(/[^\p{L}]/gu, '').length > 3; };
    var near = function (a, b) { return a && b && Math.abs(a.x - b.x) < 1 && Math.abs(a.size - b.size) < 0.6 && a.one && b.one; };
    rows.forEach(function (r) {
      if (/^[•●▪■◦‣∙·*–—-]\s/.test(r.s)) marked++;
      var k = Math.round(r.x); (at[k] = at[k] || []).push(r);
    });
    // the smallest space between two rows in letters of one size: rows that stand further apart are not one sentence
    var tight = {}, loose = {}, big = function (r) { return Math.round(r.size * 2); };
    rows.forEach(function (r, i) {
      var b = rows[i - 1]; if (!near(b, r)) return;
      var gap = b.y - r.y, k = big(r); if (gap > 4 && !(tight[k] <= gap)) tight[k] = gap;
    });
    rows.forEach(function (r, i) { var b = rows[i - 1]; if (near(b, r) && b.y - r.y > tight[big(r)] + 1 && b.y - r.y < tight[big(r)] * 1.9) loose[Math.round(r.x)] = 1; });
    var list = {};
    // a list stands a little to the right of other rows (the dates of a timeline have a column of their own, far to the left), holds no
    // heading, and is the deepest such step: the rows a list hangs under are no list themselves
    var cols = Object.keys(at).map(Number).sort(function (a, b) { return b - a; });
    var step = function (k, from) { return from.some(function (o) { return k - o > 5 && k - o < 46; }); };
    if (marked < 2) cols.forEach(function (k) {
      var g = at[k], own = g.filter(function (r) { return r.one && r.s.length > 24 && !caps(r.s); });
      if (!step(k, cols) || cols.some(function (o) { return list[o] && step(o, [k]); }) || g.some(function (r) { return HEADING.test(r.s); })) return;
      if (own.length > 2 && own.length > g.length * 0.6) list[k] = 1;
    });
    // "Experience 5 yrs 1 mo" is a whole row, however wide: in a short resume it was the widest one, and the dates under it were read as
    // its second line (1 Jan 2027)
    var long = /\s+\(?(?:\d+ (?:yrs?|years?)(?: \d+ (?:mos?|months?))?|\d+ (?:mos?|months?))\)?$/i;
    var timed = function (t) { return long.test(t) && HEADING.test(t.replace(long, '')); };
    var goesOn = function (b, r) {
      if (b && timed(b.s) || timed(r.s) || /^\p{Lu}/u.test(r.s) && HEADING.test(r.s)) return false;      // nor is "Skills" the end of the point above it
      if (!near(b, r) || caps(b.s) !== caps(r.s) || /^[•●▪■◦‣∙·*–—-]\s/.test(r.s)) return false;
      var k = Math.round(r.x), word = r.s.split(' ')[0], wide = (r.end - r.x) / Math.max(1, r.s.length) * (word.length + 1);
      if (b.y - r.y > tight[big(r)] + 1) return false;
      if (/[\w,%)] (?:in|with|of|the|a|an|and|or|to|for|by|on|at|from|into|across|its|their|next)$/.test(b.s)) return true;
      if (/[·|;&/]$/.test(b.s)) return true;
      if (b.g !== r.f && /^\p{Lu}/u.test(r.s)) return false;                 // a bold certificate, and under it who gave it in plain letters
      if (b.end + wide <= edge + 1) return false;
      return !!loose[k] || exact && !list[k] || !/^\p{Lu}/u.test(r.s);
    };
    var out = [];
    rows.forEach(function (r, i) {
      if (goesOn(rows[i - 1], r)) { out[out.length - 1] += (/[A-Za-z0-9]-$/.test(out[out.length - 1]) ? '' : ' ') + r.s; return; }
      out.push((list[Math.round(r.x)] && r.one && !caps(r.s) ? '• ' : '') + r.s);
    });
    // "Experience 9 yrs 7 mos", and "4 yrs 9 mos" under the dates of a job: the length is counted from the dates again
    var span = '\\(?(?:\\d+ (?:yrs?|years?)(?: \\d+ (?:mos?|months?))?|\\d+ (?:mos?|months?))\\)?$', only = new RegExp('^' + span, 'i'), after = new RegExp('^(.*?\\S)\\s+' + span, 'i');
    var range = /\b(?:19|20)\d\d\s*[–—-]\s*(?:\p{L}+\.? )?(?:(?:19|20)\d\d|now|present|current)\b/iu;
    return out.map(function (t, i) {
      var cell = t.split('\t')[0]; if (!only.test(cell) || !out.slice(Math.max(0, i - 3), i).some(function (b) { return range.test(b); })) return t;
      return t.slice(cell.length + 1);
    }).filter(Boolean).map(function (t) {
      var m = after.exec(t); return m && HEADING.test(m[1]) ? m[1] : t;
    }).join('\n');
  };
  var pdfPage = function (items) {
    var rows = [], last, starts = {}, split = 0, best = 2, margin = Infinity;
    var date = /^\(?(?:(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|spring|summer|fall|autumn|winter)[a-z.]*\s+)?['’]?\d{1,4}|present|current|now)\b/i;
    var join = function (a, b) { return a + (date.test(b) ? ' ' : '\t') + b; };
    items.filter(function (it) { return typeof it.str === 'string' && it.str; }).sort(function (a, b) {
      return b.transform[5] - a.transform[5];
    }).forEach(function (it) {
      var y = it.transform[5];
      if (it.str.trim()) margin = Math.min(margin, it.transform[4]);
      if (!last || last.y - y > 2) { last = { y: y, runs: [] }; rows.push(last); }
      last.runs.push(it);
    });
    rows.forEach(function (row) {
      var run = null;
      row.parts = [];
      row.runs.sort(function (a, b) { return a.transform[4] - b.transform[4]; }).forEach(function (it) {
        var x = it.transform[4], gap = run && x - run.end;
        if (!it.str.trim()) { if (run) run.s += ' '; return; }
        if (!run || gap >= 24 || gap >= 8 && date.test(it.str.trim())) { run = { x: x, s: '', size: Math.abs(it.transform[3]) || Math.abs(it.transform[0]), f: it.fontName }; row.parts.push(run); }
        else if (gap > 1.5 && !/\s$/.test(run.s) && !/^\s/.test(it.str)) run.s += ' ';
        run.s += it.str; run.end = x + (it.width || 0); run.g = it.fontName;
      });
      // Right-aligned cities and dates belong with the employer.
      var right = row.parts[0] && row.parts[0].x >= margin + 100 ? row.parts[0] : row.parts[1];
      if (right && right.x >= margin + 100) {
        var x = Math.round(right.x / 6) * 6;
        if (!date.test(right.s.trim()) && !/^[^,]+,\s*[A-Z]{2}$/.test(right.s.trim())) {
          starts[x] = (starts[x] || 0) + 1;
          if (starts[x] > best) { best = starts[x]; split = x - 6; }
        }
      }
    });
    // The columns may use different line spacing. Require a clear gutter
    // below the header, even when their baselines never coincide.
    var left = [], right = [], first = rows.length, count = 0, crossed = false;
    // the points of a list hang a little to the right of the headings of their column: the column begins where the headings do
    if (split) split = Math.min.apply(null, rows.reduce(function (all, row) { return all.concat(row.parts.map(function (p) { return p.x; })); }, [split + 1]).filter(function (x) { return x > split - 18; })) - 1;
    if (split) rows.forEach(function (row, i) {
      row.parts.forEach(function (p) {
        if (p.x >= split && p.x <= split + 12 && first === rows.length) first = i;
        if (p.x < split && p.end <= split) count++;
        if (i > first && p.x < split && p.end > split) crossed = true;
      });
    });
    if (count < 3 || crossed) split = 0;
    // A long left cell can wrap below its date. Rejoin only a clear continuation
    // at the same margin, before the date is flattened into the text.
    if (!split) rows.forEach(function (row, i) {
      var cells = row.parts, following = rows[i + 1];
      if (cells.length !== 2 || !date.test(cells[1].s.trim()) || !following || following.parts.length !== 1) return;
      var left = cells[0], next = following.parts[0], first = left.s.trim(), tail = next.s.trim();
      if (Math.abs(next.x - left.x) > 3 || row.y - following.y > 22 || !tail) return;
      var continued = /\([^)]*$/.test(first) && /^[^(]+\)/.test(tail) || /^[(][^)]+[)], [^,]+, [A-Z]{2}$/.test(tail);
      var school = /^(?:University|College|Institute|Academy|School)(?:, [^,]+, [A-Z]{2})?$/i.test(tail) ||
        /\b(?:university|college|institute|school) of$/i.test(first) && /^[A-ZÀ-Þ][A-Za-zÀ-ž .'-]+$/.test(tail);
      if (continued || school) { left.s = first + ' ' + tail; following.parts = []; }
    });
    rows.forEach(function (row, i) {
      var a = [], b = [];
      row.parts.forEach(function (p) { (split && i >= first && p.x >= split ? b : a).push(p.s.trim()); });
      var put = function (col, texts, of) { if (texts.length) col.push({ x: of[0].x, end: of[of.length - 1].end, y: row.y, size: of[0].size, f: of[0].f, g: of[of.length - 1].g, one: of.length === 1, s: texts.reduce(join) }); };
      put(left, a, row.parts.filter(function (p) { return !(split && i >= first && p.x >= split); }));
      put(right, b, row.parts.filter(function (p) { return split && i >= first && p.x >= split; }));
    });
    // the column with the largest letters holds the name, so it is read first; the email and phone at the top of the other one belong under the name
    var largest = function (col) { return Math.max.apply(null, [0].concat(col.map(function (r) { return r.size; }))); };
    var one = pdfLines(left), two = pdfLines(right);
    if (one && two && largest(right) > largest(left)) {
      var parts = [two, one].map(function (t) { var rows = t.split('\n'), n = rows.findIndex(function (l) { return HEADING.test(l); }); return [rows.slice(0, Math.max(0, n)), rows.slice(Math.max(0, n))]; });
      return unspace(parts[0][0].concat(parts[1][0], parts[0][1], parts[1][1]).join('\n'));
    }
    return unspace([one, two].filter(Boolean).join('\n'));
  };
  var pdfText = function (buf, warnings) {
    return pdfLib().then(function (lib) { return lib.getDocument({ data: new Uint8Array(buf) }).promise; }).then(function (doc) {
      var pages = [];
      // Keep only text between pages. A scanned page among readable ones needs a warning too.
      var read = function (i) {
        return doc.getPage(i).then(function (pg) { return pg.getTextContent(); }).then(function (c) {
          var text = pdfPage(c.items);
          if (!text && warnings) warnings.push('No text was found on page ' + i + '. Check that page for images or scans.');
          pages.push(text);
          return i < doc.numPages ? read(i + 1) : pages.join('\n\f\n');
        });
      };
      var close = function () { if (doc.destroy) doc.destroy(); };
      return read(1).then(function (text) { close(); return text; }, function (error) { close(); throw error; });
    });
  };
  var importNotes = function (r, warnings) {
    var left = r && r.unplaced || [], note = '';
    if (warnings && warnings.length) note += '<br><b>' + warnings.map(esc).join('<br>') + '</b>';
    if (left.length) note += '<br><b>These lines were left out. Copy what you need into the form before you leave.</b><br>' + reviewLines(left);
    return note;
  };
  var reviewLines = function (left, fallback) {
    var note = '';
    if (left.some(function (line) { return /^(personal details|declaration)\b/i.test(line); })) {
      note += 'Most U.S. resumes leave out birth dates, family details and signed declarations.<br>';
    }
    if (left.some(function (line) { return /^authori[sz]ed to work in the (US|United States) for any employer\.?$/i.test(line); })) {
      note += 'Work authorization is usually a separate question on the application.<br>';
    }
    if (left.some(function (line) { return /^(?:announcement (?:number|no\.)|supervisor)\s*:/i.test(line); })) {
      note += 'Job posting numbers and supervisor details are for the application. We left them off your resume.<br>';
    }
    return (note || fallback || '') + left.map(esc).join('<br>');
  };
  // Review private application fields even in older imports and JSON job descriptions.
  var prepareImport = function (r) {
    var left = r.unplaced || [];
    r.exp.forEach(function (job) {
      if (!job.text || !/supervisor/i.test(job.text)) return;
      job.text = job.text.split('\n').filter(function (line) {
        if (!/^\s*(?:supervisor(?:'s)?(?: name| phone)?|okay to contact (?:this )?supervisor)\s*:/i.test(line)) return true;
        left.push(line); return false;
      }).join('\n');
    });
    if (left.length) r.unplaced = left.filter(function (line) {
      if (!r.edu.length || !/^(?:relevant )?coursework\s*:\s*\S/i.test(line)) return true;
      r.course = (r.course || []).concat(window.HRNT.coursework(line));
      return false;
    });
  };
  var useImport = function (r, how, sureDone, source, warnings) {
    if (!r || !(hasContent(r) || r.title)) {
      impMsg = 'Nothing could be added from ' + esc(how) + '. Paste the text instead, or fill in the form.' + importNotes(r, warnings);
      if (source) { pasteOpen = true; pasteText = source; }
      drawForm(); return;
    }
    if (hasContent(data) && !sureDone) {              // asked on the page; the answer calls this again
      // under the button of the open paste box, or else under "Reading harvard.pdf...": a closed box is hidden and the question was hidden
      // with it, so a second resume seemed to be read for ever (24 Dec 2026)
      var said = document.querySelector('#rb-form .rb-impmsg'), by = document.getElementById('rb-pasteread');
      if (!by || !by.offsetParent) { by = said || document.getElementById('rb-paste'); if (said) said.textContent = how + ' is read.'; }
      H.sure(by, 'Open the resume from ' + how + ' as a new resume? The one you have now stays in the list above the form.', 'Open as new')
        .then(function (ok) { if (ok) useImport(r, how, true, source, warnings); else { impMsg = ''; drawForm(); } });
      return;
    }
    // "Tailor my resume" on a job, then an old resume brought in as a new one: the posting goes with it (a visitor's walk, 24 Dec 2026: the head still
    // named the job while "Target job" asked for a posting)
    var forPost = /[?&]job=/.test(location.search) ? jd : '', forTitle = jdTitle;
    if (hasContent(data) && !addResume({ tpl: data.tpl }, '', forPost)) return;
    if (forPost) jdTitle = forTitle;
    prepareImport(r);
    setGhost('', null); pasteOpen = false; pasteText = source || '';
    ['name', 'title', 'email', 'phone', 'place', 'links', 'summary', 'skills', 'interests'].forEach(function (k) { data[k] = r[k] || ''; });
    data.exp = r.exp.length ? r.exp.map(function (x) { return { role: x.role || '', org: x.org || '', dates: x.dates || '', text: x.text || '' }; }) : copy(blank.exp);
    data.edu = r.edu.length ? r.edu.map(function (x) { return { what: x.what || '', org: x.org || '', dates: x.dates || '' }; }) : copy(blank.edu);
    ['proj', 'cert', 'lang'].concat(EXTRA).forEach(function (k) { data[k] = (r[k] || []).map(function (x) { var o = emptyOf(k); Object.keys(o).forEach(function (f) { o[f] = String(x[f] || ''); }); return o; }); });
    var nsk = r.skills ? r.skills.split(/,(?!\d{3}\b)/).length : 0, more = function (k, one, many) { var n = (r[k] || []).length; return n ? [n + ' ' + (n === 1 ? one : many)] : []; };
    impMsg = '<b>Read from ' + esc(how) + ':</b> ' + [r.exp.length + (r.exp.length === 1 ? ' job' : ' jobs'), r.edu.length + (r.edu.length === 1 ? ' school' : ' schools'), nsk + (nsk === 1 ? ' skill' : ' skills')]
      .concat(more('proj', 'project', 'projects'), more('cert', 'certificate', 'certificates'), more('lang', 'language', 'languages'), more('vol', 'volunteering role', 'volunteering roles'),
        more('award', 'award', 'awards'), more('course', 'course', 'courses'), more('pub', 'publication', 'publications'), more('ref', 'reference', 'references')).join(', ') +
      '. Check each section, especially the jobs.' + importNotes(r, warnings) +
      (pasteText ? ' <button type="button" class="linkbtn" id="rb-original">Review the original text</button>' : '');
    save(); drawForm(); drawPreview(); drawDemand();
  };
  // 23 Dec 2026: only the name, summary and jobs were looked at, so a resume begun with its education, skills or contacts counted as empty:
  // an example or the account's latest resume could take its place without a question. Any field that is filled in counts now. The job title
  // alone does not: the first screen and a "?job=" link write it themselves.
  var hasContent = function (d) {
    var txt = function (v) { return typeof v === 'string' && !!v.trim(); };
    return ['name', 'email', 'phone', 'place', 'links', 'summary', 'skills', 'interests'].some(function (k) { return txt(d[k]); })
      || ['exp', 'edu', 'proj', 'cert', 'lang'].concat(EXTRA).some(function (k) { return (d[k] || []).some(function (x) { return x && Object.keys(x).some(function (f) { return txt(x[f]); }); }); });
  };
  // enough on the page to judge a template by: until then the small pictures of the templates show the sample resume
  var hasBody = function (d) { return !!(d.name + d.summary + d.exp.map(function (x) { return x.role + x.text; }).join('')).trim(); };

  /* Several resumes: a list above the form, with New (your contact details, the rest blank), Duplicate, Rename and Delete. */
  var curItem = function () { return SET.items.filter(function (x) { return x.id === SET.cur; })[0]; };
  var keepSet = function () { if (!viewing) H.set('hrn_resume_set', SET); };
  var labelOf = function (it) { var d = it.id === SET.cur ? data : it.data || {}; return it.label || d.title || d.name || 'Untitled resume'; };
  var stash = function () { openLost = false; clearImport(); var c = curItem(); c.data = copy(data); c.jd = typeof jd === 'string' ? jd : ''; };
  var redraw = function () { applyTpl(); drawForm(); drawPreview(); drawDemand(); if (chk) drawCheck(); };
  var setJd = function (v) { jd = v || ''; jdTitle = ''; H.set('hrn_rb_target', jd); };
  var addResume = function (start, label, post) {             // the current resume goes into the list; a new one opens
    // said on the page, not in the browser's own alert window (some browsers and the app's pane suppress those)
    if (SET.items.length >= 20) { H.sure(document.getElementById('rb-new'), 'Twenty resumes is the limit here. Delete one you no longer use first.', 'OK'); return false; }
    stash();
    var id = 'r' + Date.now().toString(36) + Math.floor(Math.random() * 1296).toString(36);
    SET.items.push({ id: id, label: label || '' }); SET.cur = id;
    data = fill(copy(start || {})); setJd(post); keepSet(); save();
    return true;
  };
  var openItem = function (id) {
    var it = SET.items.filter(function (x) { return x.id === id; })[0];
    if (!it || id === SET.cur) return;
    stash();
    data = fill(it.data); setJd(it.jd); delete it.data; delete it.jd; SET.cur = id;
    keepSet(); save(); redraw(); accFresh(it);
  };
  // a link to a resume this browser does not hold (#open=: made in another browser, or deleted since) opened the current one without a
  // word, and it was taken for the one asked for (23 Dec 2026); the line under the list says so until another resume is opened
  var openLost = false;
  var lostLine = function (n) { return 'We couldn’t find that resume in this browser. ' + (n > 1 ? 'Choose another one from the list above.' : 'The one below is the one kept here.') + ' A resume saved to your account opens after you sign in.'; };
  var drawSet = function () {
    var el = $('rb-set'); if (!el) return;
    var n = SET.items.length;
    el.innerHTML = '<label class="rb-which"><span>' + (n > 1 ? 'Your resumes (' + n + ')' : 'Your resume') + '</span><select id="rb-which">'
      + SET.items.map(function (it) { return '<option value="' + esc(it.id) + '"' + (it.id === SET.cur ? ' selected' : '') + '>' + esc(labelOf(it)) + '</option>'; }).join('') + '</select></label>'
      + '<span class="rb-setb"><button class="linkbtn" type="button" id="rb-new" title="A new resume with your contact details filled in">New</button>'
      + '<button class="linkbtn" type="button" id="rb-dup" title="A copy of this resume to aim at another kind of job">Duplicate</button>'
      + '<button class="linkbtn" type="button" id="rb-ren">Rename</button>' + (n > 1 ? '<button class="linkbtn" type="button" id="rb-delr">Delete</button>' : '') + '</span>'
      + (openLost ? '<p class="note rb-lost" role="status">' + lostLine(n) + '</p>' : '')
      + (n === 1 && !openLost && hasContent(data) ? '<p class="note">Applying for two kinds of jobs? Duplicate this resume and aim the copy at the other posting: each keeps its own target job.</p>' : '')
      + '<p class="note rb-accl" id="rb-accl" hidden></p>';
    if (typeof drawAcc === 'function') drawAcc();
  };
  /* One resume library (23 Dec 2026, strategy item 14). Signed in with a confirmed email, each resume in the list above the form is kept
     in the account by itself and is the same on every device, and the account's Resumes page lists the same ones. Before, the builder,
     My jobs and the account each kept their own, and "Save to my account" made a new copy each time. Each item knows its account copy
     (acc), the signature of what was last sent or received (sh) and that copy's own time (rat, kept inside the resume as _at). A change
     goes out 4 s after the last key and at most once a minute for a resume, and at once when the page is hidden. Opening a resume reads
     the account copy first: newer there and unchanged here, the account's wins; changed in both places, this one stays and the other
     device's joins the list as "(from another device)", kept in this browser. A resume deleted here stays in the account (it is deleted on
     the account page) and is not brought back (SET.gone); one deleted in the account stays here, marked "this browser only". The server
     keeps ten: past ten a resume stays in this browser and the line under the list says so. Signed out, nothing changes. */
  var accT = 0, accState = '', accBusy = 0;
  var accOn = function () { return !viewing && !!window.fetch && !!(H.syncOn && H.syncOn() && H.syncApi); };
  var sig = function (d) { var t = JSON.stringify(d || {}), h = 0; for (var i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0; return t.length + ':' + h; };
  var ago = function (t) { var m = Math.round((Date.now() - t) / 60000); return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : new Date(t).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }); };
  var accCall = function (m, path, body) {
    var hd = { Authorization: 'Bearer ' + (H.get('hrn_token', '') || '') }, txt = body ? JSON.stringify(body) : undefined;
    if (txt) hd['Content-Type'] = 'application/json';
    return fetch(H.syncApi() + '/api/resumes' + path, { method: m, headers: hd, body: txt, keepalive: !!txt && txt.length < 60000 })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (x) { if (r.ok) return x; var e = new Error((x && x.message) || 'Your account did not answer.'); e.status = r.status; e.code = x && x.error; throw e; }); });
  };
  var accTell = function () { try { document.dispatchEvent(new CustomEvent('hrn:rbacc', { detail: accState })); } catch (e) {} };
  var drawAcc = function () {
    var el = $('rb-accl'), it = curItem(), acct = '<a href="' + esc(H.base || '') + '/account/#resumes">your account</a>', t = '';
    accTell();
    if (!el) return;
    if (!accOn() || !it) t = '';
    else if (it.local) t = 'Kept in this browser only. <button class="linkbtn" type="button" data-acc="up">Keep it in my account too</button>';
    else if (accState === 'full' && !it.acc) t = 'Your account keeps ten resumes, so this one is in this browser only. Delete one in ' + acct + ' to keep this one there too.';
    else if (accState === 'busy') t = 'Saving to your account…';
    else if (accState && accState !== 'ok' && accState !== 'full') t = esc(accState) + ' <button class="linkbtn" type="button" data-acc="up">Try again</button>';
    else if (it.acc) t = '✓ In ' + acct + ', the same on every device' + (it.sent ? ' · saved ' + ago(it.sent) : '');
    else if (hasContent(data)) t = 'Goes to ' + acct + ' as you type.';
    el.innerHTML = t; el.hidden = !t;
  };
  var accPut = function (it, d, s) {
    var at = Date.now(), body = { name: labelOf(it).slice(0, 60), resume: Object.assign({}, d, { _at: at }) };
    accBusy++; accState = 'busy'; drawAcc();
    return (it.acc ? accCall('PUT', '/' + encodeURIComponent(it.acc), body) : accCall('POST', '', body)).then(function (x) {
      if (x.resume && x.resume.id) it.acc = x.resume.id;
      it.sh = s; it.rat = at; it.sent = at; accState = 'ok';
    }, function (e) {
      if (e.status === 404 && it.acc) { delete it.acc; it.local = 1; accState = ''; }      // deleted on the account page: it stays here, sent again only when asked
      else accState = e.code === 'limit' || e.status === 409 ? 'full' : e.message || 'Your account did not answer.';
    }).then(function () { accBusy--; keepSet(); drawAcc(); });
  };
  var accSend = function (now) {
    clearTimeout(accT); accT = 0;
    var it = curItem();
    if (!accOn() || !it || it.local || it.far || !hasContent(data) || (accState === 'full' && !it.acc)) { drawAcc(); return; }
    var s = sig(data); if (it.acc && s === it.sh) return;
    var wait = (it.sent || 0) + 60000 - Date.now();
    if ((!now && wait > 0) || accBusy) { accT = setTimeout(function () { accSend(true); }, Math.max(2000, now ? 2000 : wait)); return; }
    accPut(it, data, s);
  };
  function accSoon() { if (typeof accSend !== 'function' || !accOn()) return; clearTimeout(accT); accT = setTimeout(function () { accSend(false); }, 4000); }
  // the account copy of a resume, read when it is opened (and for the open one when the page loads)
  var accFresh = function (it) {
    if (!it || !it.acc || !accOn()) return;
    accCall('GET', '/' + encodeURIComponent(it.acc)).then(function (x) {
      var r = x.resume && x.resume.resume; if (!r || typeof r !== 'object') return;
      var at = +r._at || 0, d = copy(r); delete d._at; var fd = fill(d), cur = it.id === SET.cur, mine = cur ? data : it.data && fill(it.data);
      var changedHere = !!mine && hasContent(mine) && sig(mine) !== it.sh;
      if (!it.far && at <= (it.rat || 0)) return;                                           // nothing new in the account
      if (changedHere && (it.far || at > (it.rat || 0)) && sig(mine) !== sig(fd)) {        // changed in both places: keep both
        if (SET.items.length < 30) SET.items.push({ id: 'c' + Date.now().toString(36), label: labelOf(it) + ' (from another device)', data: fd, local: 1 });
      } else if (cur) { data = fd; save(); redraw(); } else it.data = fd;
      delete it.far; it.rat = at; it.sh = changedHere ? it.sh : sig(fd); keepSet(); drawSet();
      if (changedHere && cur) accSoon();
    }, function (e) { if (e.status === 404) { delete it.acc; delete it.far; it.local = 1; keepSet(); drawAcc(); } });
  };
  // when the page loads signed in: the account's resumes that this browser does not have join the list, the open one is read from the
  // account, and resumes made before signing in go there once, one at a time
  var accLoad = function () {
    if (!accOn()) return;
    accCall('GET', '').then(function (x) {
      var srv = x.resumes || [], ids = {}, have = {}, gone = SET.gone || [];
      srv.forEach(function (r) { ids[r.id] = 1; });
      SET.items.forEach(function (it) { if (it.acc) { if (ids[it.acc]) have[it.acc] = 1; else { delete it.acc; delete it.far; it.local = 1; } } });
      srv.forEach(function (r) { if (!have[r.id] && gone.indexOf(r.id) < 0 && SET.items.length < 30) SET.items.push({ id: 'a' + String(r.id).replace(/\W/g, ''), label: r.name || r.title || '', acc: r.id, far: 1 }); });
      var want = (/^#acc=([\w-]+)$/.exec(location.hash) || [])[1];
      if (want) {
        try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {}
        var w = SET.items.filter(function (it) { return it.acc === want; })[0];
        if (w && w.id !== SET.cur) { keepSet(); openItem(w.id); w = 'read'; }
      }
      var c0 = curItem(), f0 = SET.items.filter(function (it) { return it.far; })[0];
      if (w !== 'read' && f0 && !c0.acc && !hasContent(data)) {          // a new device: the empty builder opens the account's latest resume
        keepSet(); openItem(f0.id); w = 'read';
        SET.items = SET.items.filter(function (it) { return it !== c0 || (it.data && hasContent(fill(it.data))); });
      }
      keepSet(); drawSet(); if (w !== 'read') accFresh(curItem());
      var todo = SET.items.filter(function (it) { return it.id !== SET.cur && !it.acc && !it.local && it.data && hasContent(fill(it.data)); });
      var next = function () { var it = todo.shift(); if (it && accState !== 'full') accPut(it, fill(it.data), sig(fill(it.data))).then(next); };
      if (!curItem().acc && !curItem().far) accSend(true);
      setTimeout(next, 1500);
    }, function () {});
  };
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden' && accT) accSend(true); });
  setInterval(function () { if (accOn()) drawAcc(); }, 30000);
  H.rbAccSend = function () { var it = curItem(); if (it) { delete it.local; it.sh = ''; } accState = accState === 'full' ? 'full' : ''; accSend(true); };

  var readFile = function (f) {
    var T = window.HRNT, name = f.name || 'the file', ext = (name.split('.').pop() || '').toLowerCase();
    impMsg = 'Reading ' + esc(name) + '…'; drawForm();
    var warnings = [];
    var done = function (text) { useImport(T.parseResume(text), name, false, text, warnings); };
    var fail = function (err) { impMsg = esc(err && err.message || 'This file could not be read.') ; drawForm(); };
    if (f.size > 8e6) return fail(new Error('This file is over 8 MB. A resume is usually under 1 MB: save it again, or paste the text.'));
    if (ext === 'json') return f.text().then(function (t) { var o; try { o = JSON.parse(t); } catch (e) { return fail(new Error('This JSON file could not be read.')); } var r = T.fromJsonResume(o); return r ? useImport(r, name) : fail(new Error('This JSON file is not in the JSON Resume format.')); });
    if (ext === 'docx') return f.arrayBuffer().then(function (buf) { return docxXml(buf, warnings); }).then(done).catch(fail);
    if (ext === 'pdf') return f.arrayBuffer().then(function (buf) { return pdfText(buf, warnings); }).then(done).catch(fail);
    if (ext === 'doc') return fail(new Error('An old .doc file cannot be read here. Open it in Word and save it as .docx or PDF, or paste the text.'));
    return f.text().then(done).catch(fail);
  };
  root.addEventListener('change', function (ev) { if (ev.target.id === 'rb-file' && ev.target.files && ev.target.files[0]) readFile(ev.target.files[0]); });

  /* Tabs, as Rezi lays its builder out: one section at a time, a "next" button, and "Finish up" with the templates and the format. */
  var TABS = [['contact', 'Contact'], ['summary', 'Summary'], ['experience', 'Experience'], ['education', 'Education'], ['skills', 'Skills'], ['more', 'More', 'Projects & more'], ['finish', 'Finish up']];
  var tab = H.get('hrn_rb_tab', 'contact');
  if (!TABS.some(function (t) { return t[0] === tab; })) tab = 'contact';
  var filled = function (id) {
    return id === 'contact' ? !!(data.name && (data.email || data.phone)) : id === 'summary' ? String(data.summary || '').length > 40
      : id === 'experience' ? data.exp.some(function (x) { return x.role && x.text; }) : id === 'education' ? data.edu.some(function (x) { return x.what || x.org; })
      : id === 'skills' ? String(data.skills || '').split(/,(?!\d{3}\b)/).filter(function (x) { return x.trim(); }).length >= 3
      : id === 'more' ? data.proj.some(function (x) { return x.name || x.text; }) || data.cert.some(function (x) { return x.name; }) || data.lang.some(function (x) { return x.name; }) || !!data.interests
        || EXTRA.some(function (k) { return filledOf(k).length; }) : false;
  };
  var drawTabs = function () {
    var nav = $('rb-tabs'); if (!nav) return;
    nav.innerHTML = TABS.map(function (t, i) { return '<button type="button" data-tab="' + t[0] + '" class="' + (t[0] === tab ? 'on' : '') + (filled(t[0]) ? ' done' : '') + '"' + (t[2] ? ' title="Projects, certificates, languages, interests"' : '') + '><i>' + (filled(t[0]) ? '✓' : i + 1) + '</i>' + t[1] + '</button>'; }).join('');
  };
  var nextBtn = function (id) {
    var i = TABS.map(function (t) { return t[0]; }).indexOf(id);
    return i < TABS.length - 1 ? '<p class="rsec-next"><button class="btn sm" type="button" data-tab="' + TABS[i + 1][0] + '">Next: ' + (TABS[i + 1][2] || TABS[i + 1][1]) + ' →</button></p>' : '';
  };
  var setTab = function (id) {
    tab = id; H.set('hrn_rb_tab', id);
    Array.prototype.forEach.call(document.querySelectorAll('#rb-form .rsec'), function (el) { el.classList.toggle('on', el.getAttribute('data-sec') === id); });
    drawTabs(); growAll();
    if (id === 'summary' && $('rb-sumb')) $('rb-sumb').innerHTML = sumBuild();       // the drafts follow what was typed on the other steps
    var left = document.querySelector('.rb-left'); if (left && left.getBoundingClientRect().top < 0) left.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  /* The templates: a name and one line each. build.py reads this list (the count in the page copy, and a check that every template has
     its page at /resume-templates/<id>/). */
  var TPL_NAMES = { classic: ['Classic', 'Serif text, calm headings, for any field'], modern: ['Modern', 'Clean sans-serif, a bar on each heading'],
    simple: ['Simple', 'The plainest page: Arial, bold headings, no lines'], professional: ['Professional', 'Serif, small capitals, a rule under the header'],
    compact: ['Compact', 'Smaller type that fits more on one page'], executive: ['Executive', 'Centered name and headings, for senior roles'],
    student: ['Student', 'Education and projects first, for a first job'], creative: ['Creative', 'A colored header band, the rest plain'],
    elegant: ['Elegant', 'Serif throughout, centered, thin rules'], bold: ['Bold', 'A large name and heavy headings'],
    fresh: ['Fresh', 'Teal headings on a light band'], heritage: ['Heritage', 'Burgundy and serif, a double rule'],
    developer: ['Developer', 'Monospace type, for engineers'], timeline: ['Timeline', 'Dates and time in each job on the left'],
    minimal: ['Minimal', 'Light lines and space, for design and product'], accent: ['Accent', 'Navy name and headings, for sales and business'],
    traditional: ['Traditional', 'Times New Roman, centered name, education first'], hybrid: ['Skills first', 'Skills under the summary, for a career change'],
    clean: ['Clean', 'Arial, headings in capitals over a full rule'],
    harvard: ['Harvard', 'Garamond-style serif, name in capitals, education first'], basic: ['Basic', 'Times New Roman, bold headings, nothing else'],
    highschool: ['High school', 'Friendly sans-serif, school and activities up front'], federal: ['Federal', 'Plain Times New Roman, for USAJOBS applications'],
    functional: ['Functional', 'Skills and results first, jobs after, for a career change'], academic: ['Academic CV', 'Georgia serif, education and research first'],
    entry: ['Entry level', 'A blue accent on the header, education next to an internship'], internship: ['Internship', 'An orange rule under the header, school and projects first'],
    veteran: ['Veteran', 'Navy headings, skills first, military work in civilian words'], cv: ['UK CV', 'Arial, gray heading bands, A4 and a personal statement'],
    twopage: ['Two-page', 'Roomier type and spacing for a long career'], mono: ['Monochrome', 'Black heading bars and a heavy name, no color'] };
  var fmtRow = function () {
    return '<div class="fmtrow"><span>Text size</span><button class="btn ghost sm" type="button" data-fs="-1" aria-label="Smaller text">A−</button><b id="rb-fs">' + sizeNow() + '</b><button class="btn ghost sm" type="button" data-fs="1" aria-label="Larger text">A+</button>'
      + '<span>Spacing</span><button class="btn ghost sm" type="button" data-lh="-0.05" aria-label="Less space between lines">−</button><b id="rb-lh">' + (data.lh || 1.5).toFixed(2) + '</b><button class="btn ghost sm" type="button" data-lh="0.05" aria-label="More space between lines">+</button></div>';
  };
  var sizeNow = function () { var pv = $('rb-preview'); return data.fs || (pv ? parseFloat(getComputedStyle(pv).getPropertyValue('--fs')) || 14 : 14); };
  var nameOf = function (list, v) { return (list.filter(function (x) { return x[0] === v; })[0] || ['', ''])[1]; };
  /* Finish up: what the page will look like, and the downloads. The template, colour, font and paper are chosen under Design. */
  var finishUp = function () {
    return '<span class="flabel">Your design</span><p class="rb-dnote"><b>' + esc(TPL_NAMES[data.tpl][0]) + '</b> template'
      + (data.col ? ', ' + esc(nameOf(COLS, data.col)).toLowerCase() + ' headings' : '') + (data.font ? ', ' + esc(nameOf(FONTS, data.font)) : '') + ', ' + PAPER[paperOf(data)][2] + ' paper. '
      + '<button class="linkbtn" type="button" data-mode="design">Change the design</button></p>'
      + '<p class="note">One page is what most recruiters read: if the sheet runs over, make the text a little smaller under Design or cut older jobs to a line each.</p>'
      + '<p class="rsec-dl"><button class="btn primary" type="button" id="rb-print2">Download PDF</button><button class="btn ghost" type="button" id="rb-doc2">Word</button></p>'
      + '<p class="note">Both are free, with no account and no watermark. “Download PDF” opens your browser’s print window: choose “Save as PDF”.</p>'
      + '<div class="rb-share"><p><button class="btn ghost" type="button" id="rb-share">Share a link</button><label class="rb-sharep"><input type="checkbox" id="rb-share-priv"> Leave out my email and phone</label></p>'
      + '<p class="note" id="rb-share-out" hidden></p></div>' + myJobsBox() + talentBox();
  };
  /* Design: the templates as small pictures of this resume (or of an example while the form is empty), the colour, the font, the size
     and the paper. Every choice is saved with the resume and changes the page at once. */
  var SAMPLE = { name: 'Morgan Lee', title: 'Customer Success Manager', email: 'morgan.lee@example.com', phone: '(555) 010-0144', place: 'Denver, CO', links: 'linkedin.com/in/morgan-lee-example',
    summary: 'Customer success manager with six years in B2B software. Keeps 120 accounts growing: renewals at 94% and expansion revenue up 31% last year.',
    skills: 'Account management, Onboarding, Renewals, Salesforce, Gainsight, SQL, Training',
    exp: [{ role: 'Customer Success Manager', org: 'Brightpath Software', dates: 'Mar 2022 – now', text: 'Kept renewals at 94% across 120 mid-market accounts worth $6.8M a year\nCut onboarding time from 45 days to 28 with a shared launch plan\nGrew expansion revenue 31% in 2025 by running quarterly business reviews' },
      { role: 'Account Coordinator', org: 'Northside Media', dates: 'Jun 2019 – Feb 2022', text: 'Handled 40 client accounts and their monthly reports\nTrained 6 new coordinators on the reporting tools' }],
    edu: [{ what: 'B.A. in Communication', org: 'University of Colorado', dates: '2019' }], proj: [], cert: [], lang: [] };
  /* Sections in Design: the ones with something in them, in the order of the sheet, each with ↑ ↓, its heading to rename and Hide. */
  var hasSec = function (k) {
    var v = data[k]; if (typeof v === 'string') return !!v.trim();
    return k === 'exp' || k === 'edu' ? v.some(function (x) { return x.role || x.org || x.text || x.what; }) : filledOf(k).length > 0;
  };
  var secsHtml = function () {
    var full = orderOf(data.tpl, { order: data.order }).filter(hasSec), hid = data.hide || [];
    if (!full.length) return '<p class="rb-dnote">Sections appear here once they have something in them.</p>';
    return '<ol class="rb-secs">' + full.map(function (k, i) {
        var off = hid.indexOf(k) >= 0;
        return '<li data-sec="' + k + '" class="' + (off ? 'off' : '') + '"><input type="text" maxlength="40" data-sect="' + k + '" value="' + esc(data.titles && data.titles[k] || '') + '" placeholder="' + SECNAME[k] + '" aria-label="Heading of ' + SECNAME[k] + '">'
          + '<button type="button" class="rb-mv" data-secmv="-1" aria-label="Move ' + SECNAME[k] + ' up"' + (i === 0 ? ' disabled' : '') + '>↑</button>'
          + '<button type="button" class="rb-mv" data-secmv="1" aria-label="Move ' + SECNAME[k] + ' down"' + (i === full.length - 1 ? ' disabled' : '') + '>↓</button>'
          + '<button type="button" class="chipbtn" data-sechide aria-pressed="' + off + '">' + (off ? 'Hidden' : 'Hide') + '</button></li>';
      }).join('') + '</ol>'
      + '<p class="rb-dnote">Your order is kept in every template. Screening software reads the standard headings best (Experience, Education, Skills); a hidden section stays in the form but is left off the page and the files.'
      + (data.order || data.hide || data.titles ? ' <button type="button" class="linkbtn" data-secreset>Back to the template’s order and headings</button>' : '') + '</p>';
  };
  var drawSecs = function (focusSel) { var el = $('rb-secs'); if (!el) return; el.innerHTML = secsHtml(); if (focusSel) { var f = el.querySelector(focusSel); if (f && !f.disabled) f.focus(); } };
  var drawDesign = function () {
    var el = $('rb-design'); if (!el || el.hidden) return;
    var src = hasBody(data) ? data : SAMPLE;
    el.innerHTML = '<span class="flabel">Template</span><div class="tplgal">' + TPLS.map(function (t) {
        return '<div class="tplcard' + (data.tpl === t ? ' on' : '') + '" data-pick="' + t + '"><div class="tplsheet" aria-hidden="true"><div data-mini="' + t + '">' + sheetHtml(src, t) + '</div></div>'
          + '<button type="button" class="tpln" data-pick="' + t + '" aria-pressed="' + (data.tpl === t) + '" title="' + esc(TPL_NAMES[t][1]) + '"><b>' + TPL_NAMES[t][0] + '</b></button></div>';
      }).join('') + '</div><p class="rb-dnote" id="rb-tplnote"></p>'
      + '<span class="flabel">Color of the headings</span><div class="rb-swatch" role="group" aria-label="Color of the headings">' + COLS.map(function (c) {
        return '<button type="button" data-col="' + c[0] + '"' + (c[0] ? ' style="background:' + c[0] + '"' : ' class="none"') + ' aria-pressed="' + ((data.col || '') === c[0]) + '" aria-label="' + esc(c[1]) + '" title="' + esc(c[1]) + '"></button>';
      }).join('') + '</div>'
      + '<span class="flabel">Font</span><div class="rb-dsel" role="group" aria-label="Font">' + FONTS.map(function (f) {
        return '<button type="button" data-font="' + f[0] + '" aria-pressed="' + ((data.font || '') === f[0]) + '">' + esc(f[0] ? f[1] : 'The template’s own') + '</button>'; }).join('') + '</div>'
      + '<span class="flabel">Size and spacing</span>' + fmtRow()
      + '<span class="flabel">Sections</span><div id="rb-secs">' + secsHtml() + '</div>'
      + '<span class="flabel">Paper</span><div class="rb-dsel" role="group" aria-label="Paper size">' + ['letter', 'a4'].map(function (p) {
        return '<button type="button" data-paper="' + p + '" aria-pressed="' + (paperOf(data) === p) + '">' + (p === 'letter' ? 'US Letter' : 'A4') + '</button>'; }).join('') + '</div>'
      + '<p class="rb-dnote">Letter is the size used in the US and Canada, A4 in most other countries. Every template is one column of real text with standard headings, the layout screening software reads best.</p>'
      + '<p class="rsec-dl"><button class="btn primary" type="button" id="rb-print3">Download PDF</button><button class="btn ghost" type="button" id="rb-doc3">Word</button></p>';
    restyleDesign();
  };
  var restyleDesign = function () {             // after a choice: the pictures, the pressed buttons and the line about the template, without drawing them again
    var el = $('rb-design'); if (!el || el.hidden || !el.firstChild) return;
    Array.prototype.forEach.call(el.querySelectorAll('[data-mini]'), function (m) { styleSheet(m, data, m.getAttribute('data-mini')); });
    var press = function (sel, attr, v) { Array.prototype.forEach.call(el.querySelectorAll(sel), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute(attr) === v)); }); };
    press('button[data-pick]', 'data-pick', data.tpl); press('[data-col]', 'data-col', data.col || ''); press('[data-font]', 'data-font', data.font || ''); press('[data-paper]', 'data-paper', paperOf(data));
    var n = $('rb-tplnote');
    if (n) n.innerHTML = '<b>' + esc(TPL_NAMES[data.tpl][0]) + ':</b> ' + esc(TPL_NAMES[data.tpl][1]) + '. <a href="' + H.base + '/resume-templates/' + data.tpl + '/">What it suits</a>';
    if ($('rb-fs')) $('rb-fs').textContent = sizeNow();
    if ($('rb-lh')) $('rb-lh').textContent = (data.lh || 1.5).toFixed(2);
  };
  var mode = H.get('hrn_rb_mode', 'content'); if (mode !== 'design') mode = 'content';
  var drawMode = function () {
    var m = $('rb-mode'); if (!m) return;
    m.innerHTML = '<button type="button" role="tab" data-mode="content" aria-selected="' + (mode === 'content') + '" aria-controls="rb-form">Content</button>'
      + '<button type="button" role="tab" data-mode="design" aria-selected="' + (mode === 'design') + '" aria-controls="rb-design">Design</button>';
    $('rb-tabs').hidden = $('rb-form').hidden = mode !== 'content';
    if ($('rb-design')) $('rb-design').hidden = mode !== 'design';
    if (mode === 'design' && $('rb-design') && !$('rb-design').firstChild) drawDesign();     // opened again in Design: the panel was left empty
  };
  var setMode = function (m) {
    mode = m === 'design' ? 'design' : 'content'; H.set('hrn_rb_mode', mode); drawMode(); drawDesign();
    var left = document.querySelector('.rb-left'); if (left && left.getBoundingClientRect().top < 0) left.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  var linesOf = function (t) { return String(t || '').split('\n').map(function (l) { return l.replace(/^[-•*\s]+/, '').trim(); }).filter(Boolean); };
  var ulOf = function (t) { var lines = linesOf(t); return lines.length ? '<ul>' + lines.map(function (l) { return '<li>' + esc(l) + '</li>'; }).join('') + '</ul>' : ''; };
  // "Jan 2021 – Mar 2023", "2019–2021", "03/2020 – present", "2022 – now" -> months spent (the last month counts), or 0
  var MON = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
  var ym = function (t, end) {
    t = String(t || '').trim().toLowerCase();
    if (/^(?:now|present|current|today|ongoing|date|to date)$/.test(t)) { var d = new Date(); return [d.getFullYear(), d.getMonth() + 1]; }
    if (/^(spring|summer|fall|autumn|winter)\b/.test(t)) return null;
    t = t.replace(/['’](\d{2})$/, function (_, y) { return (+y > new Date().getFullYear() % 100 ? '19' : '20') + y; });
    var m = t.match(/(\d{1,2})\s*[\/.]\s*(\d{4})/); if (m) return [+m[2], +m[1]];
    m = t.match(/(\d{4})[/.](\d{1,2})$/); if (m) return [+m[1], +m[2]];
    m = t.match(/([a-z]{3})[a-z]*\.?\s+(\d{4})/); if (m && MON[m[1]]) return [+m[2], MON[m[1]]];
    m = t.match(/(\d{4})/); if (m) return [+m[1], end ? 12 : 1];
    return null;
  };
  var range = function (dates) {          // [first month, last month] as month numbers since year 0, or null
    var parts = String(dates || '').replace(/\b((?:19|20)\d{2})-(\d{1,2})\b(?![\/.]\d)/g, '$1/$2')
      .split(/\s*(?:–|—|-|\b(?:to|until|through|till)\b)\s*(?=[a-z0-9'’])/i);
    if (parts.length < 2 || (String(dates).match(/\b(?:19|20)\d{2}\b|['’]\d{2}\b/g) || []).length > 2 || parts.length > 2 && /[,;&]|\band\b/i.test(dates)) return null;        // "Jan 2021 – Aug 2021, Jan 2023 – Aug 2023": two periods, whose gap is not work
    var a = ym(parts[0], false), b = ym(parts[parts.length - 1], true);
    if (!a || !b) return null;
    var r = [a[0] * 12 + a[1], b[0] * 12 + b[1]];
    return r[1] >= r[0] && r[1] - r[0] < 600 ? r : null;
  };
  var months = function (dates) { var r = range(dates); return r ? r[1] - r[0] + 1 : 0; };
  var union = function (rs) {             // total months worked, overlapping jobs counted once (as hh.ru counts experience)
    rs = rs.filter(Boolean).sort(function (x, y) { return x[0] - y[0]; });
    var n = 0, cur = null;
    rs.forEach(function (r) { if (cur && r[0] <= cur[1] + 1) cur[1] = Math.max(cur[1], r[1]); else { if (cur) n += cur[1] - cur[0] + 1; cur = r.slice(); } });
    return cur ? n + cur[1] - cur[0] + 1 : n;
  };
  var span = function (n) {
    var y = Math.floor(n / 12), m = n % 12;
    return (y ? y + (y === 1 ? ' yr' : ' yrs') : '') + (y && m ? ' ' : '') + (m ? m + (m === 1 ? ' mo' : ' mos') : '');
  };
  /* The sheet's HTML for a resume d in template tpl: the preview, the pictures under Design and the Word file use it (and build.py's
     sheet_html() writes the same markup for the template gallery). '' when there is nothing to show. */
  var ORDERS = { std: ['summary', 'exp', 'proj', 'edu', 'cert', 'skills', 'lang', 'interests'], student: ['summary', 'edu', 'proj', 'exp', 'skills', 'cert', 'lang', 'interests'],
    traditional: ['summary', 'edu', 'exp', 'proj', 'cert', 'skills', 'lang', 'interests'], hybrid: ['summary', 'skills', 'exp', 'proj', 'cert', 'edu', 'lang', 'interests'], harvard: ['summary', 'edu', 'exp', 'proj', 'cert', 'skills', 'lang', 'interests'], highschool: ['summary', 'edu', 'exp', 'proj', 'skills', 'cert', 'interests', 'lang'], federal: ['summary', 'exp', 'edu', 'cert', 'skills', 'proj', 'lang', 'interests'], functional: ['summary', 'skills', 'proj', 'exp', 'edu', 'cert', 'lang', 'interests'], academic: ['summary', 'edu', 'proj', 'exp', 'cert', 'skills', 'lang', 'interests'], entry: ['summary', 'edu', 'exp', 'proj', 'skills', 'cert', 'lang', 'interests'], internship: ['summary', 'edu', 'proj', 'exp', 'skills', 'cert', 'lang', 'interests'], veteran: ['summary', 'skills', 'exp', 'cert', 'edu', 'proj', 'lang', 'interests'] };
  // where the five newer sections sit in every template's order: volunteering after the jobs, publications after the projects,
  // courses and awards after the certificates, references last
  var orderOf = function (tpl, d) {
    var o = (ORDERS[tpl] || ORDERS.std).slice();
    [['vol', ['exp']], ['pub', ['proj', 'exp']], ['course', ['cert', 'edu']], ['award', ['course', 'cert', 'edu']], ['ref', null]].forEach(function (e) {
      var at = -1; if (e[1]) e[1].some(function (a) { at = o.indexOf(a); return at >= 0; });
      o.splice(at >= 0 ? at + 1 : o.length, 0, e[0]);
    });
    if (d && d.order) o = d.order.concat(o.filter(function (k) { return d.order.indexOf(k) < 0; }));        // the visitor's own order wins in every template
    if (d && d.hide) o = o.filter(function (k) { return d.hide.indexOf(k) < 0; });
    return o;
  };
  var titleOf = function (d, k) { return (d && d.titles && d.titles[k]) || SECNAME[k]; };
  /* marks (the preview only, 23 Dec 2026, strategy item 10): each part of the sheet says which part of the form it comes from (data-p:
     head, summary, exp:0 ...), so the field the visitor is typing in can bring its part of the sheet into view */
  var sheetHtml = function (d, tpl, marks) {
    var at = function (k, x) { return marks ? ' data-p="' + k + ':' + d[k].indexOf(x) + '"' : ''; };
    var contact = esc(contactOf(d));
    var tl = tpl === 'timeline', spans = [];
    var exp = rowsOf('exp', d).map(function (x) {
      if (tl) {
        var n = months(x.dates); spans.push(range(x.dates));
        return '<div class="pv-item pv-tl"' + at('exp', x) + '><div class="pv-when">' + esc(x.dates) + (n ? '<span' + (String(x.dates).indexOf('\u0001') >= 0 ? ' class="gh"' : '') + '>' + span(n) + '</span>' : '') + '</div><div class="pv-what">'
          + (x.org ? '<strong>' + esc(x.org) + '</strong>' : '') + (x.role ? '<b>' + esc(x.role) + '</b>' : '') + ulOf(x.text) + '</div></div>';
      }
      return '<div class="pv-item"' + at('exp', x) + '><div class="pv-top"><strong>' + esc(jobLabel(x)) + '</strong><span>' + esc(x.dates) + '</span></div>' + ulOf(x.text) + '</div>';
    }).join('');
    var proj = rowsOf('proj', d).map(function (x) {
      return '<div class="pv-item"' + at('proj', x) + '><div class="pv-top"><strong>' + esc(x.name) + '</strong><span>' + esc(x.link) + '</span></div>' + ulOf(x.text) + '</div>';
    }).join('');
    var cert = rowsOf('cert', d).map(function (x) {
      return '<div class="pv-item"' + at('cert', x) + '><div class="pv-top"><strong>' + esc(both(x.name, x.org, ', ')) + '</strong><span>' + esc(x.date) + '</span></div></div>';
    }).join('');
    var lang = rowsOf('lang', d).map(function (x) { return esc(langOf(x)); });
    var edu = rowsOf('edu', d).map(function (x) {
      return '<div class="pv-item"' + at('edu', x) + '><div class="pv-top"><strong>' + esc(both(x.what, x.org, ', ')) + '</strong><span>' + esc(x.dates) + '</span></div></div>';
    }).join('');
    var skills = String(d.skills || '').split(/,(?!\d{3}\b)/).map(function (s) { return s.trim(); }).filter(Boolean);
    var X = {};
    EXTRA.forEach(function (k) {
      var l = rowsOf(k, d); if (!l.length) return;
      X[k] = '<h3>' + LISTS[k].head + '</h3>' + l.map(function (x, i) {
        var left = k === 'vol' ? jobLabel(x) : both(x.name, x.org, ', '), right = k === 'vol' ? x.dates : k === 'ref' ? x.contact : x.date;
        return '<div class="pv-item" data-p="' + k + ':' + d[k].indexOf(x) + '"><div class="pv-top"><strong>' + esc(left) + '</strong><span>' + esc(right || '') + '</span></div>'
          + (k === 'vol' ? ulOf(x.text) : '') + '</div>';
      }).join('');
    });
    if (!(d.name || d.title || contact || exp || edu || skills.length || proj || cert || lang.length || d.interests || Object.keys(X).length)) return '';
    var S = { summary: d.summary ? '<h3>Summary</h3><p>' + esc(String(d.summary).trim()).replace(/\s*\n\s*/g, '<br>') + '</p>' : '',
      exp: exp ? '<h3>Experience' + (tl && union(spans) ? ' <small>' + span(union(spans)) + '</small>' : '') + '</h3>' + exp : '',
      proj: proj ? '<h3>Projects</h3>' + proj : '', edu: edu ? '<h3>Education</h3>' + edu : '', cert: cert ? '<h3>Certifications</h3>' + cert : '',
      skills: skills.length ? '<h3>Skills</h3>' + (tl ? '<p class="pv-tags">' + skills.map(function (k) { return '<span>' + esc(k) + '</span>'; }).join('') + '</p>' : '<p>' + skills.map(esc).join(' · ') + '</p>') : '',
      lang: lang.length ? '<h3>Languages</h3><p>' + lang.join(' · ') + '</p>' : '', interests: d.interests ? '<h3>Interests</h3><p>' + esc(d.interests) + '</p>' : '' };
    // the Student template puts what a first job is judged by first: school, then projects, then any work; Traditional puts school
    // first as university career offices teach it; Skills first (a combination resume) puts the skills under the summary
    var order = orderOf(tpl, d);
    EXTRA.forEach(function (k) { S[k] = X[k] || ''; });
    if (d.titles) Object.keys(S).forEach(function (k) { if (S[k] && d.titles[k]) S[k] = S[k].replace('<h3>' + SECNAME[k], '<h3>' + esc(d.titles[k])); });
    if (marks) Object.keys(S).forEach(function (k) { S[k] = S[k].replace('<h3>', '<h3 data-p="' + k + '">'); });
    return '<div class="pv-head"' + (marks ? ' data-p="head"' : '') + '><h2 class="pv-name">' + esc(d.name || 'Your name') + '</h2>' + (d.title ? '<p class="pv-title">' + esc(d.title) + '</p>' : '') +
      (contact ? '<p class="pv-contact">' + contact + '</p>' : '') + '</div>' + order.map(function (k) { return S[k]; }).join('');
  };
  /* The grey example (21 Dec 2026): every empty part of the sheet shows our example for the job the visitor typed on the first screen, or
     words that say what goes there, and turns black as it is typed over. It is never saved, scored, copied, printed or put in the Word
     file: only the preview is drawn with it. The marks \u0001 and \u0002 travel through esc() untouched and become the grey spans. */
  var PLAIN = { name: 'Your name', title: 'The job you want', email: 'you@example.com', phone: '(555) 010-0100', place: 'City, state', links: '', summary: 'Two or three lines: what you do, for how long, and what you are best at.',
    skills: 'A skill the posting names, Another one, A tool you use', interests: '', exp: [{ role: 'Your latest job title', org: 'Company', dates: 'Jan 2023 – now', text: 'What you did and what came of it, with a number\nOne result on each line, a verb first' }],
    edu: [{ what: 'Degree or course', org: 'School', dates: '2022' }], proj: [], cert: [], lang: [] };
  var ghost = null, ghostKey = H.get('hrn_rb_ghost', ''), bare = false;
  var setGhost = function (key, ex) { ghostKey = key; ghost = ex; H.set('hrn_rb_ghost', key); };
  /* An example is asked for by its kind of work and, since 23 Dec 2026, by the level: "registered-nurse", "registered-nurse:entry",
     "registered-nurse:senior". The middle one is in the file of all examples; the other two of one kind of work are in a small file of
     their own. A level that does not come gives way to the middle one. */
  var exFor = function (key) {
    var p = String(key || '').split(':');
    return exList().then(function (all) {
      var mid = all[p[0]] || null;
      if (!mid || !p[1]) return mid;
      return fetch(H.base + '/data/resume-levels/' + p[0] + '.json').then(function (r) { return r.ok ? r.json() : {}; }).then(function (d) { return d[p[1]] || mid; }, function () { return mid; });
    });
  };
  // the kind of work and the level in a typed job: "new grad RN" is a registered nurse with no job yet (H.jobAsk, site.js)
  var askExample = function (t, lv) {
    var ask = H.jobAsk ? H.jobAsk(t) : { lv: '', work: t, same: '' };
    return exList().then(function (all) {
      var rows = []; Object.keys(all).forEach(function (k) { rows.push([k, all[k].title || '', 0]); if (all[k].n) rows.push([k, String(all[k].n).replace(/\s*\(.*$/, ''), 1]); });       // the name of the page wins over an equal title on another page's sheet
      var b = null; [t, ask.work, ask.same].forEach(function (x) { if (b && b.sc >= 1) return; var m = x ? bestOf(x, rows) : null; if (m && (!b || m.sc > b.sc)) b = m; });        // the whole name found ends the search
      if (!b) return null;
      var l = lv == null ? ask.lv : lv, key = b.key + (l ? ':' + l : '');
      return exFor(key).then(function (ex) { return ex ? { key: key, ex: ex } : null; });
    });
  };
  var gw = function (t) { return '\u0001' + t + '\u0002'; };
  var gwList = function (t, sep, out) { return String(t || '').split(sep).map(function (x) { return x.trim(); }).filter(Boolean).map(gw).join(out); };
  var withGhost = function (d, g) {
    var o = copy(d), some = function (k, f) { return o[k].some(function (x) { return f.some(function (n) { return x[n]; }); }); };
    ['name', 'title', 'summary'].forEach(function (k) { if (!o[k] && g[k]) o[k] = gw(g[k]); });
    if (!o.email && !o.phone && !o.place && !o.links) { ['email', 'phone', 'place'].forEach(function (k) { if (g[k]) o[k] = gw(g[k]); }); o.links = gwList(g.links, ',', ','); }
    if (!o.skills) o.skills = gwList(g.skills, ',', ',');
    var all = function (k, x) { var r = {}; LISTS[k].f.forEach(function (f) { r[f[0]] = x[f[0]] ? gw(x[f[0]]) : ''; }); if (LISTS[k].text) r.text = gwList(x.text, '\n', '\n'); return r; };
    ['exp', 'edu'].forEach(function (k) {
      if (!some(k, LISTS[k].f.map(function (f) { return f[0]; }).concat('text'))) { o[k] = (g[k] || []).map(function (x) { return all(k, x); }); return; }
      o[k].forEach(function (x, i) {                       // a job that is begun: only what it still lacks
        var m = (g[k] || [])[i]; if (!m || !LISTS[k].f.concat([['text']]).some(function (f) { return x[f[0]]; })) return;
        var a = all(k, m); Object.keys(a).forEach(function (n) { if (!x[n] && a[n]) x[n] = a[n]; });
      });
    });
    ['proj', 'cert', 'lang'].concat(EXTRA).forEach(function (k) {
      if (filledOf(k, o).length || !(g[k] || []).length) return;
      o[k] = g[k].map(function (x) { return all(k, x); });
      if (g.titles && g.titles[k] && !(o.titles && o.titles[k])) { o.titles = o.titles || {}; o.titles[k] = g.titles[k]; }
    });
    return o;
  };
  var drawGhost = function (pv, g) {
    pv.innerHTML = sheetHtml(withGhost(data, g), data.tpl, true).replace(/\u0001/g, '<span class="gh">').replace(/\u0002/g, '</span>');
    Array.prototype.forEach.call(pv.querySelectorAll('h3'), function (h) {          // a heading is grey while everything under it is
      var real = false;
      for (var n = h.nextElementSibling; n && n.tagName !== 'H3' && !real; n = n.nextElementSibling) {
        var c = n.cloneNode(true); Array.prototype.forEach.call(c.querySelectorAll('.gh'), function (x) { x.remove(); });
        real = /[^\s·,()]/.test(c.textContent);
      }
      h.classList.toggle('gh', !real);
    });
  };
  var drawPreview = function () {
    var pv = $('rb-preview'), g = bare ? null : ghost || (sheetHtml(data, data.tpl) ? null : PLAIN);
    if (g) drawGhost(pv, g); else pv.innerHTML = sheetHtml(data, data.tpl, true);
    var left = !!pv.querySelector('.gh'), note = $('rb-gh');
    if (note) {
      note.hidden = !left;
      var lvNow = (ghostKey.split(':')[1] || '');
      if (left) note.innerHTML = ghost && ghost !== PLAIN ? 'Gray text is our <b>' + esc(ghost.title) + '</b> example. It never prints. <span class="rb-ghlv">Level: ' + [['entry', 'just starting'], ['', 'some experience'], ['senior', 'senior']].map(function (x) {
          return x[0] === lvNow ? '<b>' + x[1] + '</b>' : '<button class="linkbtn" type="button" data-ghlv="' + x[0] + '">' + x[1] + '</button>'; }).join(' · ') + '</span> <button class="linkbtn" type="button" data-gh="use">Use it as my text</button> <button class="linkbtn" type="button" data-gh="off">Hide it</button>'
        : 'Gray text shows what goes where. It never prints.' + (ghost ? ' <button class="linkbtn" type="button" data-gh="off">Hide it</button>' : '');
    }
    applyTpl(); paginate();
  };
  // the browser's print window and "Save as PDF" get the sheet without a grey word, however the printing was started
  // and "Save as PDF" names the file after the person, not after this page ("Jane-Doe-Resume.pdf"; 22 Dec 2026, it was the page's title)
  var titleWas = '';
  /* A clean PDF (23 Dec 2026): the page margin is 0, so Chrome has no room for its date, title, web address and page numbers, which it
     printed on every page when "Headers and footers" was ticked. The half inch at the top and bottom of every page comes from an empty
     table head and foot around the sheet, which the browser repeats on each printed page; the sides are the sheet's own padding. The
     wrapper exists only while printing. */
  var ptab = null;
  var printWrap = function () {
    var pv = $('rb-preview'); if (!pv || ptab) return;
    ptab = document.createElement('table'); ptab.className = 'rb-ptab'; ptab.setAttribute('role', 'presentation');
    ptab.innerHTML = '<thead><tr><td></td></tr></thead><tbody><tr><td></td></tr></tbody><tfoot><tr><td></td></tr></tfoot>';
    pv.parentNode.insertBefore(ptab, pv); ptab.tBodies[0].rows[0].cells[0].appendChild(pv);
  };
  /* Safari does not repeat the table's empty head and foot, so page two began at the very edge of the paper. It keeps page margins, and
     prints no title or address there by itself: a resume of two pages or more gets those instead. And it fits the page to a width of its
     own, which printed the sheet 7% larger than it is shown, so "One page" came out as two: the width is said (24 Dec 2026). */
  // and it leaves a heading alone at the foot of a page: the heading goes into one block with what follows it
  var keepHeads = function () {
    Array.prototype.forEach.call(document.querySelectorAll('#rb-preview > h3'), function (h) {
      var n = h.nextElementSibling, d; if (!n || n.offsetHeight > 280) return;
      if (n.tagName === 'P') { d = document.createElement('div'); d.className = 'pv-keep'; h.parentNode.insertBefore(d, h); d.appendChild(h); d.appendChild(n); }
      else if (n.className === 'pv-item') { n.className += ' pv-keep'; n.insertBefore(h, n.firstChild); }
    });
  };
  var printApple = function () {
    if (!ptab || !/Apple/.test(navigator.vendor || '')) return;
    keepHeads();
    ptab.className += nPages > 1 ? ' rb-ap rb-pm' : ' rb-ap';
    pageCss(nPages > 1 ? '.46in 0' : '0', true);
  };
  var printUnwrap = function () {
    pageCss();
    if (!ptab) return; var pv = $('rb-preview');
    if (pv) ptab.parentNode.insertBefore(pv, ptab); ptab.remove(); ptab = null;
  };
  // A literal Unicode property escape would prevent older browsers from
  // parsing this script, even inside a try block.
  var downloadName = function () {
    var strip;
    try { strip = new RegExp('[^\\p{L}\\p{N} -]+', 'gu'); } catch (e) { strip = /[^\w -]+/g; }
    return String(data.name || '').replace(strip, '').trim().replace(/\s+/g, '-');
  };
  window.addEventListener('beforeprint', function () {
    bare = true; drawPreview0 ? drawPreview0() : drawPreview(); printWrap(); printApple();
    var who = downloadName();
    titleWas = document.title; document.title = (who ? who + '-' : '') + 'Resume';
  });
  window.addEventListener('afterprint', function () { printUnwrap(); bare = false; drawPreview0 ? drawPreview0() : drawPreview(); if (titleWas) { document.title = titleWas; titleWas = ''; } });
  var drawPreview0 = null;               // the drawing alone, without the score that follows a change
  /* The sheet is a real page: Letter or A4 with half-inch margins (the PDF gets the same through @page), zoomed to fit the column or as
     the visitor sets it. The page count is measured on the sheet itself, and a dashed line shows where each next page starts. */
  var zoomPref = H.get('hrn_rb_zoom', 'fit'), ZOOMS = [0.35, 0.5, 0.65, 0.8, 1, 1.25], pageAt = 1, nPages = 1;
  if (zoomPref !== 'fit' && ZOOMS.indexOf(zoomPref) < 0) zoomPref = 'fit';
  var pageCss = function (margin, wide) {
    var st = $('rb-page-css');
    if (!st) { st = document.createElement('style'); st.id = 'rb-page-css'; document.head.appendChild(st); }
    st.textContent = '@page{size:' + (paperOf(data) === 'a4' ? 'A4' : 'letter') + ';margin:' + (margin || '0') + '}'
      + (wide ? '@media print{html,body{width:' + PAPER[paperOf(data)][0] + 'px!important;min-width:0!important;margin:0!important}}' : '');
  };
  var zoomNow = function () {
    var box = $('rb-pbox'), W = PAPER[paperOf(data)][0];
    if (zoomPref !== 'fit' || !box) return zoomPref === 'fit' ? 1 : zoomPref;
    var cs = getComputedStyle(box), inner = box.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    return Math.max(0.25, Math.min(1, Math.floor(inner / W * 100) / 100));
  };
  var paginate = function () {
    var pv = $('rb-preview'); if (!pv) return;
    var pp = PAPER[paperOf(data)], CH = pp[1] - 2 * MARGIN;
    pageCss();
    Array.prototype.forEach.call(pv.querySelectorAll('.pv-break'), function (x) { x.remove(); });
    pv.style.zoom = 1; pv.style.width = pp[0] + 'px'; pv.style.minHeight = '';
    var pe0 = pv.querySelector('.pane-empty'); if (pe0) pe0.style.zoom = '';
    var pagesNow = function () { return Math.max(1, Math.ceil((pv.scrollHeight - 2 * MARGIN - 2) / CH)); }, shown = pagesNow();
    pv.classList.add('nogh'); nPages = pagesNow(); pv.classList.remove('nogh');        // the grey example does not count as a page of the resume
    pv.style.minHeight = (Math.max(nPages, shown) * CH + 2 * MARGIN) + 'px';
    for (var k = 1; k < nPages; k++) {
      var b = document.createElement('div'); b.className = 'pv-break no-print'; b.setAttribute('aria-hidden', 'true');
      b.style.top = (MARGIN + k * CH) + 'px'; b.innerHTML = '<span>Page ' + (k + 1) + ' starts here</span>'; pv.appendChild(b);
    }
    setZoom(); drawBar();
  };
  // The empty sheet's sentence and button are read at screen size: the page is shrunk to fit a phone (40%), so they are blown up by the same factor.
  var setZoom = function () {
    var pv = $('rb-preview'), z = zoomNow(), pe = pv.querySelector('.pane-empty');
    pv.style.zoom = z;
    if (pe) pe.style.zoom = z < 1 ? Math.round(100 / z) / 100 : '';
  };
  var drawBar = function () {
    var bar = $('rb-pvbar'); if (!bar) return;
    pageAt = Math.max(1, Math.min(pageAt, nPages));
    bar.innerHTML = (nPages > 1 ? '<span class="grp"><button type="button" data-pg="-1" aria-label="Previous page"' + (pageAt <= 1 ? ' disabled' : '') + '>‹</button>'
      + '<span>Page <b>' + pageAt + '</b> of ' + nPages + '</span><button type="button" data-pg="1" aria-label="Next page"' + (pageAt >= nPages ? ' disabled' : '') + '>›</button></span>'
      + '<span class="over">' + nPages + ' pages: shorten older jobs, or make the text smaller under Design</span>' : '<span>One page, ' + PAPER[paperOf(data)][2] + '</span>')
      + '<span class="grp"><button type="button" data-zoom="-1" aria-label="Zoom out">−</button><b>' + Math.round(zoomNow() * 100) + '%</b>'
      + '<button type="button" data-zoom="1" aria-label="Zoom in">+</button><button type="button" data-zoom="fit"' + (zoomPref === 'fit' ? ' aria-pressed="true"' : '') + '>Fit</button></span>';
  };
  var zoomBy = function (v) {
    if (v === 'fit') zoomPref = 'fit';
    else { var z = zoomNow(), i = ZOOMS.filter(function (x) { return v > 0 ? x > z + 0.001 : x < z - 0.001; }); zoomPref = i.length ? (v > 0 ? i[0] : i[i.length - 1]) : (v > 0 ? ZOOMS[ZOOMS.length - 1] : ZOOMS[0]); }
    H.set('hrn_rb_zoom', zoomPref); setZoom(); drawBar();
  };
  var goPage = function (step) {
    pageAt = Math.max(1, Math.min(nPages, pageAt + step)); drawBar();
    var pv = $('rb-preview'), to = pageAt === 1 ? pv : pv.querySelectorAll('.pv-break')[pageAt - 2];
    if (to) to.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  /* The sheet follows the form (23 Dec 2026, strategy item 10): on a wide screen the sheet column stays in view and scrolls on its own
     (resume.css), and the field the visitor is in brings its part of the sheet into that column, marked for a moment. Only the column
     moves, never the page; a phone shows the sheet on its own step and is left alone. */
  var HEADK = ['name', 'title', 'email', 'phone', 'place', 'links'], followT = 0;
  var follow = function (field) {
    var mid = document.querySelector('.rb-mid'), pv = $('rb-preview');
    if (!mid || !pv || !window.matchMedia || !matchMedia('(min-width: 1181px)').matches || mid.scrollHeight <= mid.clientHeight + 4) return;
    var k = field.getAttribute('data-k'), blk = field.closest && field.closest('.rblock[data-list]'), part = null;
    if (k) part = pv.querySelector('[data-p="' + (HEADK.indexOf(k) >= 0 ? 'head' : k) + '"]');
    else if (blk) part = pv.querySelector('[data-p="' + blk.getAttribute('data-list') + ':' + blk.getAttribute('data-i') + '"]') || pv.querySelector('[data-p="' + blk.getAttribute('data-list') + '"]');
    if (!part) return;
    var r = part.getBoundingClientRect(), m = mid.getBoundingClientRect(), pad = 24;
    if (r.top < m.top + pad || r.bottom > m.bottom - pad) mid.scrollTo({ top: mid.scrollTop + r.top - m.top - Math.max(pad, (m.height - r.height) / 3), behavior: 'smooth' });
    Array.prototype.forEach.call(pv.querySelectorAll('.pv-on'), function (x) { x.classList.remove('pv-on'); });
    part.classList.add('pv-on'); clearTimeout(followT); followT = setTimeout(function () { part.classList.remove('pv-on'); }, 1400);
  };
  /* Dates by month and year (strategy item 34, 23 Dec 2026): the small calendar in a dates box opens From and To, each a month and a year,
     and "I work here now". They write the same text the box takes ("Mar 2021 – now"), so a date typed by hand keeps working and the
     years counted in the summary and the checks do not change. */
  var MSHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var dpOf = function (t) {                                  // "Mar 2021 – now" -> {m0: 3, y0: 2021, m1: 0, y1: 0, now: true}
    var o = { m0: 0, y0: 0, m1: 0, y1: 0, now: false }, parts = String(t || '').split(/\s*(?:–|—|-|\bto\b)\s*(?=[a-z0-9])/i);
    var one = function (p) { p = String(p || '').toLowerCase(); var y = p.match(/(19|20)\d{2}/), m = p.match(/([a-z]{3})[a-z]*\.?\s+(19|20)\d{2}/) || p.match(/\b(\d{1,2})\s*[\/.]\s*(19|20)\d{2}/);
      return [m ? (MON[m[1]] || (+m[1] >= 1 && +m[1] <= 12 ? +m[1] : 0)) : 0, y ? +y[0] : 0]; };
    var a = one(parts[0]); o.m0 = a[0]; o.y0 = a[1];
    if (parts.length > 1) { var last = parts[parts.length - 1]; if (/now|present|current|today/i.test(last)) o.now = true; else { var b = one(last); o.m1 = b[0]; o.y1 = b[1]; } }
    return o;
  };
  var dpText = function (o) {
    var a = o.y0 ? (o.m0 ? MSHORT[o.m0 - 1] + ' ' : '') + o.y0 : '', b = o.now ? 'now' : o.y1 ? (o.m1 ? MSHORT[o.m1 - 1] + ' ' : '') + o.y1 : '';
    return a && b ? a + ' – ' + b : a || b;
  };
  var dpPanel = function (k, o) {
    var Y = new Date().getFullYear(), years = [];
    for (var y = Y + (k === 'edu' ? 6 : 0); y >= Y - 55; y--) years.push(y);
    var sel = function (key, list, label, cur, dis) {
      return '<select data-dp="' + key + '" aria-label="' + label + '"' + (dis ? ' disabled' : '') + '>' + list.map(function (v) {
        return '<option value="' + v[0] + '"' + (v[0] === cur ? ' selected' : '') + '>' + v[1] + '</option>'; }).join('') + '</select>';
    };
    var ms = [[0, 'Month']].concat(MSHORT.map(function (m, i) { return [i + 1, m]; })), ys = [[0, 'Year']].concat(years.map(function (y) { return [y, String(y)]; }));
    return '<div class="rb-dpanel" role="group" aria-label="Dates">'
      + '<span>From</span>' + sel('m0', ms, 'Start month', o.m0) + sel('y0', ys, 'Start year', o.y0)
      + '<span>To</span>' + sel('m1', ms, 'End month', o.m1, o.now) + sel('y1', ys, 'End year', o.y1, o.now)
      + '<label class="rb-dp-now"><input type="checkbox" data-dp="now"' + (o.now ? ' checked' : '') + '> ' + (k === 'edu' ? 'I study here now' : k === 'vol' ? 'I still do this' : 'I work here now') + '</label>'
      + '<p class="rb-dp-foot"><span>A month is optional: a year alone is fine.</span><button type="button" class="btn ghost sm" data-dpdone>Done</button></p></div>';
  };
  var dpClose = function (focus) {
    Array.prototype.forEach.call(document.querySelectorAll('#rb-form .rb-dpanel'), function (p) {
      var b = p.closest('.rblock').querySelector('[data-dpick]'); if (b) { b.setAttribute('aria-expanded', 'false'); if (focus) b.previousSibling.focus(); }
      p.remove();
    });
  };
  root.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('[data-dpick]');
    if (b) {
      var blk = b.closest('.rblock'), open = b.getAttribute('aria-expanded') === 'true';
      dpClose(false); if (open) return;
      blk.querySelector('.rrow').insertAdjacentHTML('afterend', dpPanel(blk.getAttribute('data-list'), dpOf(b.previousSibling.value)));
      b.setAttribute('aria-expanded', 'true'); var f = blk.querySelector('.rb-dpanel select'); if (f) f.focus();
    } else if (ev.target.closest && ev.target.closest('[data-dpdone]')) dpClose(true);
  });
  root.addEventListener('change', function (ev) {
    var p = ev.target.closest && ev.target.closest('.rb-dpanel'); if (!p) return;
    var g = function (k) { var e = p.querySelector('[data-dp="' + k + '"]'); return e.type === 'checkbox' ? e.checked : +e.value; };
    var o = { m0: g('m0'), y0: g('y0'), m1: g('m1'), y1: g('y1'), now: g('now') };
    p.querySelector('[data-dp="m1"]').disabled = p.querySelector('[data-dp="y1"]').disabled = o.now;
    var inp = p.closest('.rblock').querySelector('input[data-f="dates"]');
    inp.value = dpText(o); inp.dispatchEvent(new Event('input', { bubbles: true }));
  });
  root.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && ev.target.closest && ev.target.closest('.rb-dpanel')) { ev.preventDefault(); dpClose(true); } });
  var rtimer;
  window.addEventListener('resize', function () { clearTimeout(rtimer); rtimer = setTimeout(function () { if (zoomPref === 'fit') { setZoom(); drawBar(); } }, 150); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { paginate(); });       // the page count with the real fonts
  // an iPhone asks "Do you want to download…?" first, and a file taken back after 2 seconds failed when the answer took longer (23 Dec 2026)
  // The same resume in the open JSON Resume format (jsonresume.org): a file other tools and AI assistants can read
  var jsonFile = function () {
    // 23 Dec 2026: a section hidden in Design was still written into the JSON file, though the note there says a hidden section
    // is left off the page and the files (the share link and the Word file already left it out)
    var hid = data.hide || [], src = {};
    Object.keys(data).forEach(function (k) { if (hid.indexOf(k) < 0) src[k] = data[k]; });
    var out = window.HRNT.toJsonResume(src);
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 2)], { type: 'application/json' }));
    a.download = (data.name ? data.name.replace(/[^A-Za-z0-9]+/g, '-').replace(/^-|-$/g, '') : 'resume') + '.json';
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 60000);
  };
  /* The template's look in Word's terms (25 Dec 2026: 31 Word files came out nearly the same, while the sheets differ; ChatGPT's and Google's
     visitors come for "<name> resume template word"). One table for both sides: resume_docx.py reads it from here (valid JSON) and writes the
     same bytes for the samples of the template pages; docx_test.js compares the two. The figures are resume.css's own: ac accent; f text font,
     u font of the headings and rows, b which of n(ame) t(itle) h(eadings) take the text font instead; fs text size and lh line height;
     ns nk nb nc na name: size, letter spacing, bold, capitals, in the accent; ts tk tb ti tc ta tcol job title: the same, italic, own colour;
     cc contact line's colour; c centred header; hr rule under the header, px; lb bar left of it, px; band header on the accent;
     hs hk hb hc hcol headings: size, spacing, bold, 1 capitals or 2 small capitals, colour ("=" the visitor's colour does not change it);
     hl rules around a heading [side, line, px, colour ("" the accent, "22%" a tint of it), space in pt]; hf its background; hu a thick
     underline; hx centred; hm space before and after, px; hn a mark Word draws before it; es ea di dc rows: size, bold part in the accent,
     italic dates, their colour; im space after a row's block; tl dates in a column on the left. */
  var LOOK = {
    "std": {"ac": "111111", "f": "Arial", "u": "", "b": "", "fs": 14, "lh": 1.5, "ns": 1.86, "nk": -0.01, "nb": 1, "nc": 0, "na": 0, "ts": 1.07, "tk": 0, "tb": 0, "ti": 0, "tc": 0, "ta": 0, "tcol": "333333",
      "cc": "555555", "c": 0, "hr": 0, "lb": 0, "band": 0, "hs": 0.82, "hk": 0.09, "hb": 1, "hc": 1, "hcol": "", "hl": [["bottom", "single", 1, "", 3]], "hf": "", "hu": 0, "hx": 0, "hm": [20, 8], "hn": "",
      "es": 0.96, "ea": 0, "di": 0, "dc": "555555", "im": 10, "tl": 0},
    "classic": {"f": "Georgia", "u": "Arial"},
    "modern": {"lh": 1.55, "ns": 2.14, "nk": -0.03, "hk": 0.06, "hcol": "=111111", "hl": [["left", "single", 3, "", 6]]},
    "simple": {"ns": 1.71, "nk": 0, "hs": 0.93, "hk": 0, "hc": 0, "hl": [], "hm": [18, 6]},
    "professional": {"ac": "2d3a4a", "f": "Georgia", "u": "Arial", "b": "nh", "ns": 2, "nk": 0.01, "na": 1, "hr": 2, "hs": 1.07, "hk": 0.05, "hc": 2, "hl": [["bottom", "single", 1, "C8C8C8", 3]]},
    "compact": {"fs": 12.5, "lh": 1.4, "ns": 1.68, "hs": 0.84, "hm": [13, 5], "im": 6},
    "executive": {"f": "Georgia", "u": "Arial", "b": "n", "c": 1, "ns": 2, "nk": 0.01, "hk": 0.1, "hx": 1, "hl": [["top", "single", 1, "", 6]]},
    "student": {"ac": "2b5d8a", "ta": 1, "hs": 0.86, "hl": [["bottom", "single", 2, "", 3]]},
    "creative": {"ac": "1f4e5f", "band": 1, "ns": 2.14, "nk": -0.02, "tcol": "=FFFFFF", "cc": "E9EEF0", "hl": [["bottom", "single", 2, "", 3]]},
    "elegant": {"ac": "333333", "f": "Georgia", "c": 1, "ns": 2.14, "nk": 0.08, "nb": 0, "nc": 1, "ti": 1, "hs": 0.93, "hk": 0.1, "hb": 0, "hx": 1, "hl": [["top", "single", 1, "BBBBBB", 3], ["bottom", "single", 1, "BBBBBB", 3]], "hm": [17, 7]},
    "bold": {"ns": 2.57, "nk": -0.035, "ts": 0.93, "tk": 0.08, "tb": 1, "tc": 1, "ta": 1, "hs": 1.07, "hk": -0.01, "hc": 0, "hcol": "=111111", "hl": [], "hu": 1, "hm": [22, 10]},
    "fresh": {"ac": "0f6b6b", "ns": 2, "nk": -0.02, "na": 1, "hs": 0.86, "hl": [["top", "single", 1, "9%", 3], ["left", "single", 4, "", 7], ["bottom", "single", 1, "9%", 3], ["right", "single", 1, "9%", 7]], "hf": "9%", "hm": [18, 8]},
    "heritage": {"ac": "7a1f2b", "f": "Georgia", "u": "Arial", "b": "nth", "ns": 2.14, "nk": 0, "na": 1, "ti": 1, "hs": 0.86, "hk": 0.1, "hl": [["bottom", "double", 1, "", 3]]},
    "developer": {"f": "Consolas", "fs": 13, "lh": 1.55, "hs": 1, "hk": 0, "hc": 0, "hl": [["bottom", "dashed", 1, "", 3]], "hn": "##"},
    "timeline": {"ns": 2, "nk": -0.02, "hk": 0.04, "hcol": "555555", "hl": [["bottom", "single", 1, "DDDDDD", 3]], "tl": 1},
    "minimal": {"fs": 13.5, "lh": 1.6, "ns": 2, "nk": -0.02, "tcol": "=555555", "hk": 0.1, "hb": 0, "hcol": "555555", "hl": [["bottom", "single", 1, "D9D9D9", 5]], "hm": [26, 10]},
    "accent": {"ac": "1f3a68", "ns": 2.07, "nk": -0.02, "na": 1, "ta": 1, "hl": [["bottom", "single", 2, "", 3]], "ea": 1},
    "traditional": {"f": "Times New Roman", "c": 1, "nk": 0.02, "cc": "333333", "hs": 0.93, "hk": 0.06, "hcol": "=111111", "hm": [16, 6], "es": 1, "di": 1, "dc": "111111"},
    "hybrid": {"ac": "3b4a5a", "ns": 2, "nk": -0.02, "ta": 1, "hr": 3, "hs": 0.86, "hl": [], "hm": [18, 6]},
    "clean": {"ns": 1.79, "nk": 0, "hs": 0.86, "hk": 0.1, "hl": [["bottom", "single", 1, "9A9A9A", 3]], "hm": [18, 8], "dc": "666666"},
    "harvard": {"f": "Garamond", "lh": 1.4, "c": 1, "ns": 1.64, "nk": 0.1, "nc": 1, "ti": 1, "cc": "222222", "hs": 0.96, "hk": 0.08, "hl": [["bottom", "single", 1, "", 1]], "hm": [14, 6], "es": 1, "di": 1, "dc": "222222"},
    "basic": {"f": "Times New Roman", "lh": 1.4, "ns": 1.71, "nk": 0, "cc": "222222", "hs": 1.07, "hk": 0, "hc": 0, "hl": [], "hm": [16, 4], "es": 1, "dc": "222222"},
    "highschool": {"ac": "2f6f4f", "ns": 2, "nk": -0.02, "tb": 1, "ta": 1, "hs": 0.93, "hk": 0, "hc": 0, "hl": [], "hu": 1, "hm": [18, 6]},
    "federal": {"f": "Times New Roman", "lh": 1.45, "ns": 1.57, "nk": 0, "tb": 1, "cc": "222222", "hs": 1, "hk": 0.04, "hl": [["top", "single", 1.5, "", 3]], "hm": [16, 6], "es": 1, "dc": "222222"},
    "functional": {"ac": "5b3e8c", "ns": 1.93, "nk": -0.02, "ta": 1, "hs": 0.86, "hl": [["bottom", "single", 1, "22%", 3]], "hm": [18, 8], "ea": 1},
    "academic": {"f": "Georgia", "ns": 1.79, "nk": 0.01, "nb": 0, "ti": 1, "hs": 1.07, "hk": 0.05, "hb": 0, "hc": 2, "hl": [["bottom", "single", 1, "9A9A9A", 3]], "hm": [16, 6], "es": 1},
    "entry": {"ac": "1d5fa8", "ns": 1.93, "nk": -0.02, "ta": 1, "lb": 5, "hl": [], "hm": [18, 6]},
    "internship": {"ac": "b3541e", "tb": 1, "ta": 1, "hr": 3, "hl": [], "hm": [18, 6]},
    "veteran": {"ac": "23395b", "lh": 1.45, "ns": 1.79, "nk": 0.04, "nc": 1, "na": 1, "tb": 1, "hs": 0.89, "hk": 0.08, "hl": [["bottom", "single", 2, "", 3]], "hm": [16, 6]},
    "cv": {"lh": 1.45, "nk": 0, "hs": 1, "hk": 0, "hc": 0, "hl": [["top", "single", 1, "EFEFEC", 3], ["left", "single", 1, "EFEFEC", 6], ["bottom", "single", 1, "EFEFEC", 3], ["right", "single", 1, "EFEFEC", 6]], "hf": "EFEFEC", "hm": [16, 8]},
    "twopage": {"ac": "333333", "fs": 14.5, "lh": 1.6, "ns": 2, "nk": -0.02, "tcol": "=444444", "hs": 0.86, "hk": 0.1, "hl": [["bottom", "single", 2, "", 3]], "hm": [22, 10], "im": 14},
    "mono": {"ns": 2.21, "nc": 1, "ts": 0.86, "tk": 0.1, "tb": 1, "tc": 1, "tcol": "=111111", "hs": 0.79, "hk": 0.1, "hcol": "=FFFFFF", "hl": [["top", "single", 1, "", 3], ["left", "single", 1, "", 7], ["bottom", "single", 1, "", 3], ["right", "single", 1, "", 7]], "hf": "100%", "hm": [18, 8]}
  };
  /* docx:start  A real Word file (23 Dec 2026). Until then the button saved the sheet as HTML named .doc: Word opened it with a warning,
     and Google Docs, LibreOffice and screening software read it badly. Now a .docx (Office Open XML) is built here from the same data, in
     the template's section order, with its font, accent colour and centred header: plain paragraphs, real bullets, the dates on a right
     tab, the section titles as Word headings, and the person's name in the file's properties. Stored in a ZIP without compression. */
  var crcT = null;
  var crc32 = function (u8) {
    if (!crcT) { crcT = []; for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; crcT[n] = c >>> 0; } }
    var r = 0xFFFFFFFF; for (var i = 0; i < u8.length; i++) r = crcT[(r ^ u8[i]) & 255] ^ (r >>> 8); return (r ^ 0xFFFFFFFF) >>> 0;
  };
  var zipStore = function (files) {           // [[path, text], …] -> the bytes of a ZIP that stores them as they are
    var enc = new TextEncoder(), out = [], cd = [], off = 0, size = 0;
    var le = function (n, b) { var a = new Uint8Array(b); for (var i = 0; i < b; i++) { a[i] = n & 255; n = n >>> 8; } return a; };
    var cat = function (list) { var len = 0; list.forEach(function (a) { len += a.length; }); var u = new Uint8Array(len), at = 0; list.forEach(function (a) { u.set(a, at); at += a.length; }); return u; };
    files.forEach(function (f) {
      var name = enc.encode(f[0]), body = enc.encode(f[1]), crc = crc32(body);
      var common = [le(20, 2), le(0x0800, 2), le(0, 2), le(0, 2), le(0x21, 2), le(crc, 4), le(body.length, 4), le(body.length, 4), le(name.length, 2), le(0, 2)];
      var head = cat([le(0x04034b50, 4)].concat(common, [name]));
      out.push(head, body);
      cd.push(cat([le(0x02014b50, 4), le(20, 2)].concat(common, [le(0, 2), le(0, 2), le(0, 2), le(0, 4), le(off, 4), name])));
      off += head.length + body.length;
    });
    cd.forEach(function (c) { size += c.length; });
    return cat(out.concat(cd, [cat([le(0x06054b50, 4), le(0, 2), le(0, 2), le(files.length, 2), le(files.length, 2), le(size, 4), le(off, 4), le(0, 2)])]));
  };
  // one plain period, the only dates that Timeline's column of dates can hold: "Jan 2021 – Mar 2023", "2019–2021", "03/2020 – present"
  var ONE = /^(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.? |(?:0?[1-9]|1[0-2])[\/.])?(?:19|20)\d{2} ?[–—-] ?(?:now|present|current|today|(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.? |(?:0?[1-9]|1[0-2])[\/.])?(?:19|20)\d{2})$/i;
  // the headings that the importer still knows as jobs when the time in all of them follows: "Work Experience  9 yrs 7 mos"
  var JOBS = /^(?:(?:work|professional|relevant|career|employment|job) )?(?:experience|employment|history)$/i;
  // text as the file will hold it: without the characters XML refuses, a run of spaces as one
  var legal = function (v) { return String(v == null ? '' : v).replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\uFFFE\uFFFF]/g, ''); };
  var flat = function (v) { return legal(v).replace(/[\s\u0085]+/g, ' ').trim(); };
  var docxOf = function (d) {
    var t = d.tpl, L = {}; [LOOK.std, LOOK[t] || {}].forEach(function (o) { Object.keys(o).forEach(function (k) { L[k] = o[k]; }); });
    var col = (/^#?([0-9a-f]{6})$/i.exec(d.col || '') || [])[1], ac = (col || L.ac).toUpperCase();
    var own = { inter: 'Arial', arial: 'Arial', georgia: 'Georgia', times: 'Times New Roman' }[d.font], font = own || L.f, ui = own || L.u || L.f;
    var fontOf = function (part) { return L.b.indexOf(part) >= 0 ? font : ui; };
    // the sheet's CSS pixels as print makes them: 1 px is 0.75 pt, so the file has the PDF's sizes and page breaks near the PDF's own
    var rnd = function (n) { return Math.floor(n + 0.5); }, px = function (n) { return rnd(n * 15); }, fs = d.fs || L.fs, hp = function (n) { return rnd(fs * 1.5 * n); };
    var NAT = { Arial: 1.15, Georgia: 1.136, 'Times New Roman': 1.15, Garamond: 1.125, Consolas: 1.17 };          // a font's own line height, which Word multiplies
    var line = function (h, f) { return rnd(240 * h / NAT[f]); };
    var tint = function (p) { return [0, 2, 4].map(function (i) { return ('0' + rnd(255 - (255 - parseInt(ac.slice(i, i + 2), 16)) * p / 100).toString(16)).slice(-2); }).join('').toUpperCase(); };
    var colour = function (c) { return c === '' ? ac : /%$/.test(c) ? tint(parseInt(c, 10)) : c.charAt(0) === '=' ? c.slice(1) : c; };
    var soft = function (c) { return c !== '' && c.charAt(0) !== '=' && col ? ac : colour(c); };                   // a colour of the template that the visitor's own replaces
    var a4 = paperOf(d) === 'a4', pw = a4 ? 11906 : 12240, ph = a4 ? 16838 : 15840, mar = 720, tw = pw - 2 * mar;
    var x = function (v) { return legal(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); };
    // the elements stay in the order the schema sets, here and in the styles: Word refuses a file whose order is wrong
    var rpr = function (o) {
      return (o.font && o.font !== font ? '<w:rFonts w:ascii="' + o.font + '" w:hAnsi="' + o.font + '" w:cs="' + o.font + '" w:eastAsia="' + o.font + '"/>' : '') + (o.b ? '<w:b/><w:bCs/>' : o.b === 0 ? '<w:b w:val="0"/><w:bCs w:val="0"/>' : '') + (o.i ? '<w:i/><w:iCs/>' : '')
        + (o.caps === 1 ? '<w:caps/>' : o.caps === 2 ? '<w:smallCaps/>' : o.caps === 0 ? '<w:caps w:val="0"/>' : '') + (o.color ? '<w:color w:val="' + o.color + '"/>' : '') + (o.sp != null ? '<w:spacing w:val="' + o.sp + '"/>' : '')
        + (o.sz ? '<w:sz w:val="' + o.sz + '"/><w:szCs w:val="' + o.sz + '"/>' : '') + (o.u ? '<w:u w:val="thick" w:color="' + o.u + '"/>' : '') + (o.fill ? '<w:shd w:val="clear" w:color="auto" w:fill="' + o.fill + '"/>' : '');
    };
    var ppr = function (o) {
      return (o.style ? '<w:pStyle w:val="' + o.style + '"/>' : '') + (o.keep ? '<w:keepNext/>' : '') + (o.num != null ? '<w:numPr>' + (o.num ? '<w:ilvl w:val="0"/>' : '') + '<w:numId w:val="' + (o.num || 2) + '"/></w:numPr>' : '')
        + (o.bdr && o.bdr.length ? '<w:pBdr>' + o.bdr.map(function (r) { return '<w:' + r[0] + ' w:val="' + r[1] + '" w:sz="' + r[2] + '" w:space="' + r[4] + '" w:color="' + r[3] + '"/>'; }).join('') + '</w:pBdr>' : '')
        + (o.fill ? '<w:shd w:val="clear" w:color="auto" w:fill="' + o.fill + '"/>' : '') + (o.tabs ? '<w:tabs>' + o.tabs.map(function (r) { return '<w:tab w:val="' + r[0] + '" w:pos="' + r[1] + '"/>'; }).join('') + '</w:tabs>' : '')
        + (o.before != null || o.after != null || o.line ? '<w:spacing' + (o.before != null ? ' w:before="' + o.before + '"' : '') + (o.after != null ? ' w:after="' + o.after + '"' : '') + (o.line ? ' w:line="' + o.line + '" w:lineRule="auto"' : '') + '/>' : '')
        + (o.ind ? '<w:ind w:left="' + o.ind[0] + '" w:right="' + o.ind[1] + '"' + (o.ind[2] ? ' w:hanging="' + o.ind[2] + '"' : '') + '/>' : '') + (o.center ? '<w:jc w:val="center"/>' : '') + (o.level ? '<w:outlineLvl w:val="0"/>' : '');
    };
    var run = function (text, o) { var pr = o ? rpr(o) : ''; return '<w:r>' + (pr ? '<w:rPr>' + pr + '</w:rPr>' : '') + '<w:t xml:space="preserve">' + x(text) + '</w:t></w:r>'; };
    var tab = '<w:r><w:tab/></w:r>', body = [], im = px(L.im);
    var para = function (runs, o) { body.push('<w:p><w:pPr>' + ppr(o) + '</w:pPr>' + runs + '</w:p>'); };
    var bw = function (n) { return n >= 5 ? 36 : rnd(n * 6); };                                                     // a rule's width in eighths of a point
    var box = function (rules) { return rules.map(function (r) { return [r[0], r[1], bw(r[2]), colour(r[3]), r[4]]; }); };
    // a paragraph's side borders are drawn outside its text, so the text moves in by as much and the bar or the band ends at the margins
    var room = function (rules) {
      var w = function (s) { var r = rules.filter(function (q) { return q[0] === s; })[0]; return r ? r[4] * 20 + rnd(r[2] * 2.5) : 0; };
      return w('left') || w('right') ? [w('left'), w('right')] : null;
    };
    // the header: name, job title, contact line. Its rule, bar or band is a border and a background of the paragraphs themselves
    var contact = contactOf(d), hd = [], hb = L.band ? box([['top', 'single', 1, '', 14], ['left', 'single', 1, '', 18], ['bottom', 'single', 1, '', 14], ['right', 'single', 1, '', 18]]) : L.lb ? box([['left', 'single', L.lb, '', 11]]) : [];
    if (d.name) hd.push([d.name, 'Title']);
    if (d.title) hd.push([d.title, 'Subtitle']);
    if (contact) hd.push([contact, 'Contact']);
    hd.forEach(function (v, i) {
      var o = { style: v[1] }, last = i === hd.length - 1;
      if (hb.length) { o.bdr = hb; o.ind = room(hb); if (L.band) o.fill = ac; } else if (L.hr && last) o.bdr = box([['bottom', 'single', L.hr, '', 9]]);
      if (last) o.after = im + (L.band ? 280 : 0);
      para(run(v[0]), o);
    });
    var head = function (txt, small) {
      var k = Object.keys(SECNAME).filter(function (n) { return SECNAME[n] === txt; })[0];
      para(run(k ? flat(titleOf(d, k)) || txt : txt) + (small ? run('  ' + small, { b: 0, caps: 0, color: '777777', sp: 0 }) : ''), { style: 'Heading1' });
    };
    var left = rnd(tw * 0.26) + px(16);
    var top = function (a, b, more) {                                                                           // a row: its bold part, and the date or the link on a right tab
      para(run(a, { b: 1 }) + (b ? tab + run(b, { i: L.di, color: L.dc }) : ''), { style: 'Row', keep: more, after: more ? px(4) : im });
    };
    var bullets = function (txt, l) {
      var a = linesOf(txt);
      a.forEach(function (v, i) { para(run(v), { style: 'ListBullet', num: 1, after: i === a.length - 1 ? im : null, ind: l ? [l + 270, 0, 180] : null }); });
    };
    var plain = function (txt, last) { para(run(txt), { after: last ? im : null }); };
    var S = {
      summary: function () { if (d.summary) { head('Summary'); var a = String(d.summary).trim().split(/\s*\n\s*/); a.forEach(function (v, i) { plain(v, i === a.length - 1); }); } },
      exp: function () {
        var l = rowsOf('exp', d), all; if (!l.length) return;
        // Timeline's columns: the dates and the time in the job on the left. Only when every job has its employer, its title and one plain
        // period: the importer (and a screening program) reads the pairs of lines, and one odd job would cost it all of them
        var J = l.map(function (v) { return { org: flat(v.org), role: flat(v.role), dates: flat(v.dates), text: v.text }; });
        // the column is as wide as the longest dates need ("September 2019 – September 2021"), 0.56 of the size for a character
        var side = Math.max(left, J.reduce(function (n, v) { return Math.max(n, rnd(v.dates.length * hp(0.89) * 5.6) + 160); }, 0));
        var cols = L.tl && side < tw / 2 && J.every(function (v) { return v.org && v.role && ONE.test(v.dates) && months(v.dates) && !/^(?:\d+[.)]|[-–—•*])/.test(v.role + ' ') && !/^(?:\d+[.)]|[-–—•*])/.test(v.org); }) && JOBS.test(flat(titleOf(d, 'exp')));
        if (!cols) { head('Experience'); l.forEach(function (v) { top(jobLabel({ role: flat(v.role), org: flat(v.org) }), v.dates, linesOf(v.text).length); bullets(v.text); }); return; }
        all = union(J.map(function (v) { return range(v.dates); })); head('Experience', all ? span(all) : '');
        J.forEach(function (v) {
          var more = linesOf(v.text).length;
          [[v.dates, v.org, { b: 1 }], [span(months(v.dates)), v.role, { b: 1, color: '333333' }]].forEach(function (r, i) {
            para(run(r[0], { color: '555555', sz: hp(0.89) }) + tab + run(r[1], r[2]), { style: 'Row', keep: !i || more, tabs: [['clear', tw], ['left', side]], after: !i ? 0 : more ? px(3) : im, ind: [side, 0, side] });
          });
          bullets(v.text, side);
        });
      },
      proj: function () { var l = rowsOf('proj', d); if (!l.length) return; head('Projects'); l.forEach(function (v) { top(v.name, v.link, linesOf(v.text).length); bullets(v.text); }); },
      edu: function () { var l = rowsOf('edu', d); if (!l.length) return; head('Education'); l.forEach(function (v) { top(both(v.what, v.org, ', '), v.dates); }); },
      cert: function () { var l = rowsOf('cert', d); if (!l.length) return; head('Certifications'); l.forEach(function (v) { top(both(v.name, v.org, ', '), v.date); }); },
      skills: function () { var l = String(d.skills || '').split(/,(?!\d{3}\b)/).map(function (v) { return v.trim(); }).filter(Boolean); if (!l.length) return; head('Skills'); plain(l.join(' · '), 1); },
      lang: function () { var l = rowsOf('lang', d).map(langOf); if (!l.length) return; head('Languages'); plain(l.join(' · '), 1); },
      interests: function () { if (d.interests) { head('Interests'); plain(d.interests, 1); } }
    };
    EXTRA.forEach(function (k) {
      S[k] = function () {
        var l = rowsOf(k, d); if (!l.length) return; head(LISTS[k].head);
        l.forEach(function (v) { if (k === 'vol') { top(jobLabel(v), v.dates, linesOf(v.text).length); bullets(v.text); } else top(both(v.name, v.org, ', '), k === 'ref' ? v.contact : v.date); });
      };
    });
    orderOf(t, d).forEach(function (k) { if (S[k]) S[k](); });
    // Word puts a line's extra height above it, a browser half above and half below: 3 px more before a heading and 2 less after it give the sheet's distances.
    // Between two paragraphs Word takes the larger of the two spaces, it does not add them
    // the look sits in the file's styles (Title, Subtitle, Contact, Heading 1, Row, List Bullet), so a change to a style in Word changes every heading or row
    var style = function (id, name, p, r, next) {
      return '<w:style w:type="paragraph" w:styleId="' + id + '"' + (/^(Contact|Row)$/.test(id) ? ' w:customStyle="1"' : '') + '><w:name w:val="' + name + '"/><w:basedOn w:val="Normal"/><w:next w:val="' + (next || 'Normal') + '"/><w:qFormat/><w:pPr>' + ppr(p) + '</w:pPr>'
        + (r ? '<w:rPr>' + rpr(r) + '</w:rPr>' : '') + '</w:style>';
    };
    var spOf = function (k, s) { return k ? rnd(k * hp(s) * 10) : null; }, hf = L.hf ? colour(L.hf) : '';
    var W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"';
    var styles = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles ' + W + '><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="' + font + '" w:hAnsi="' + font + '" w:cs="' + font + '" w:eastAsia="' + font + '"/>'
      + '<w:color w:val="111111"/><w:sz w:val="' + hp(1) + '"/><w:szCs w:val="' + hp(1) + '"/><w:lang w:val="' + (t === 'cv' ? 'en-GB' : 'en-US') + '"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="' + px(6) + '" w:line="' + line(d.lh || L.lh, font) + '" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
      + '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
      + style('Title', 'Title', { after: 0, line: 240, center: L.c }, { font: fontOf('n'), b: L.nb, caps: L.nc, color: L.band ? 'FFFFFF' : L.na ? ac : '111111', sp: spOf(L.nk, L.ns), sz: hp(L.ns) }, 'Subtitle')
      + style('Subtitle', 'Subtitle', { before: px(4), after: 0, line: line(1.35, fontOf('t')), center: L.c }, { font: fontOf('t'), b: L.tb, i: L.ti, caps: L.tc, color: L.ta ? ac : colour(L.tcol), sp: spOf(L.tk, L.ts), sz: hp(L.ts) }, 'Contact')
      + style('Contact', 'Contact', { before: px(8), after: 0, line: line(1.45, ui), center: L.c }, { font: ui, color: L.cc, sz: hp(0.89) })
      + style('Heading1', 'heading 1', { keep: 1, num: L.hn ? 0 : null, bdr: box(L.hl), fill: hf, before: px(L.hm[0] + 3), after: px(L.hm[1] - 2), line: 240, ind: room(box(L.hl)), center: L.hx, level: 1 },
        { font: fontOf('h'), b: L.hb, caps: L.hc, color: soft(L.hcol), sp: spOf(L.hk, L.hs), sz: hp(L.hs), u: L.hu ? ac : '', fill: L.hf === '100%' ? hf : '' })           // the words of a black bar are shaded too: a reader that skips a paragraph's shading still shows white on black
      + style('Row', 'Row', { tabs: [['right', tw]], after: px(4), line: line(d.lh || L.lh, ui) }, { font: ui, color: L.ea ? ac : '', sz: hp(L.es) })
      + style('ListBullet', 'List Bullet', { after: px(2) }, null, 'ListBullet') + '</w:styles>';
    var level = function (id, mark, pr) {
      return '<w:abstractNum w:abstractNumId="' + id + '"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="' + (id ? 'none' : 'bullet') + '"/>' + pr[0] + '<w:lvlText w:val="' + mark + '"/><w:lvlJc w:val="left"/><w:pPr>' + pr[1] + '</w:pPr></w:lvl></w:abstractNum>';
    };
    var numbering = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:numbering ' + W + '>' + level(0, '•', ['', '<w:ind w:left="270" w:hanging="180"/>']) + (L.hn ? level(1, L.hn, ['<w:pStyle w:val="Heading1"/><w:suff w:val="space"/>', '<w:ind w:left="0" w:firstLine="0"/>']) : '')
      + '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>' + (L.hn ? '<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>' : '') + '</w:numbering>';
    // without this file Word opens the resume in "Compatibility Mode", as if an old Word had made it
    var settings = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:settings ' + W + '><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>';
    var doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document ' + W + '><w:body>' + body.join('')
      + '<w:sectPr><w:pgSz w:w="' + pw + '" w:h="' + ph + '"/><w:pgMar w:top="' + mar + '" w:right="' + mar + '" w:bottom="' + mar + '" w:left="' + mar + '" w:header="360" w:footer="360" w:gutter="0"/></w:sectPr></w:body></w:document>';
    var R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/', P = 'http://schemas.openxmlformats.org/package/2006/', M = 'application/vnd.openxmlformats-officedocument.wordprocessingml.';
    var now = new Date().toISOString().replace(/\.\d+Z$/, 'Z'), who = d.name || '';
    return zipStore([
      ['[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="' + P + 'content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        + '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="' + M + 'document.main+xml"/>'
        + '<Override PartName="/word/styles.xml" ContentType="' + M + 'styles+xml"/><Override PartName="/word/numbering.xml" ContentType="' + M + 'numbering+xml"/><Override PartName="/word/settings.xml" ContentType="' + M + 'settings+xml"/>'
        + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/><Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/></Types>'],
      ['_rels/.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="' + P + 'relationships"><Relationship Id="rId1" Type="' + R + 'officeDocument" Target="word/document.xml"/>'
        + '<Relationship Id="rId2" Type="' + P + 'relationships/metadata/core-properties" Target="docProps/core.xml"/><Relationship Id="rId3" Type="' + R + 'extended-properties" Target="docProps/app.xml"/></Relationships>'],
      ['word/_rels/document.xml.rels', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="' + P + 'relationships"><Relationship Id="rId1" Type="' + R + 'styles" Target="styles.xml"/>'
        + '<Relationship Id="rId2" Type="' + R + 'numbering" Target="numbering.xml"/><Relationship Id="rId3" Type="' + R + 'settings" Target="settings.xml"/></Relationships>'],
      ['word/document.xml', doc], ['word/styles.xml', styles], ['word/numbering.xml', numbering], ['word/settings.xml', settings],
      ['docProps/core.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties xmlns:cp="' + P + 'metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        + '<dc:title>' + x((who ? who + ' – ' : '') + 'Resume') + '</dc:title><dc:creator>' + x(who) + '</dc:creator><dcterms:created xsi:type="dcterms:W3CDTF">' + now + '</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">' + now + '</dcterms:modified></cp:coreProperties>'],
      ['docProps/app.xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>Jobs Every Hour resume builder</Application></Properties>']
    ]);
  };
  /* docx:end */
  // the site's own statistics count a resume made here at the moment its file is made (23 Dec 2026): site.js matched the buttons' ids, and
  // four of the eight were never counted: rb-print3, rb-print4 (the phone's PDF button), rb-doc3 and rb-vprint. Only the kind of file is
  // sent (HRN.countResume, there only when the statistics run), never the resume, its name or the file's name.
  // the phone's one Download button (23 Dec 2026: the bar had the PDF alone, and Word stood further down among other buttons): it opens
  // the three kinds of file, and closes once one is made, on a tap elsewhere and with Esc
  var dlShut = function (ev) { var d_ = $('rb-dl'); if (d_ && d_.open && !(ev && d_.contains(ev.target))) d_.open = false; };
  document.addEventListener('click', dlShut);
  document.addEventListener('keydown', function (ev) { var d_ = $('rb-dl'); if (ev.key === 'Escape' && d_ && d_.open) { d_.open = false; d_.querySelector('summary').focus(); } });
  var counted = function (kind) { if (H.countResume) try { H.countResume(kind); } catch (e) {} };
  /* Nothing but contacts (or nothing at all) on the sheet: said before the file is made, on the page, with a way to take it anyway
     (23 Dec 2026: a visitor who had filled in the first step got a file with a name and an email and no word about it). */
  var bodyless = function (d) {
    return !['summary', 'skills', 'interests'].some(function (k) { return String(d[k] || '').trim(); }) && !Object.keys(LISTS).some(function (k) { return filledOf(k, d).length; });
  };
  /* What in the resume is still the example's and not the visitor's (23 Dec 2026, from ChatGPT's check of the site: an example opened in
     the builder went into the PDF with its invented person, employers and results, and nothing said so). Every invented employer and
     school has the word "Example" in its name and every invented address ends in example.com, so a resume opened before this, one from
     another device and one read from a file are checked too; the lines and the summary are compared with the example it was opened from. */
  var theirs = function (d, ex) {
    var out = [], hid = d.hide || [], on = function (k) { return hid.indexOf(k) < 0; }, n = function (c, one, many) { if (c) out.push(c + ' ' + (c === 1 ? one : many)); };
    var made = function (v) { return /\bexample\b/i.test(String(v || '')); }, has = {}, all = function (k) { return on(k) ? filledOf(k, d) : []; };
    if (/^(alex example|morgan lee)$/i.test(String(d.name || '').trim())) out.push('the name');
    if (/@example\.(com|org|net)\s*$/i.test(String(d.email || ''))) out.push('the email');
    if (/^city, country$/i.test(String(d.place || '').trim())) out.push('the city');
    n(all('exp').filter(function (x) { return made(x.org); }).length, 'employer', 'employers');
    n(all('edu').filter(function (x) { return made(x.org); }).length, 'school', 'schools');
    n(all('vol').concat(all('course')).filter(function (x) { return made(x.org); }).length, 'organization', 'organizations');
    var lines = [];
    ['exp', 'proj', 'vol'].forEach(function (k) { all(k).forEach(function (x) { String(x.text || '').split('\n').forEach(function (l) { if (l.trim()) lines.push(l.trim()); }); }); });
    if (ex) {
      ['exp', 'proj', 'vol'].forEach(function (k) { (ex[k] || []).forEach(function (x) { String(x.text || '').split('\n').forEach(function (l) { if (l.trim()) has[l.trim()] = 1; }); }); });
      if (on('summary') && d.summary && d.summary.trim() === String(ex.summary || '').trim()) out.push('the summary');
      n(lines.filter(function (l) { return has[l]; }).length, 'line about results', 'lines about results');
    }
    return { from: out, gaps: lines.concat(on('summary') ? [String(d.summary || '')] : []).filter(function (l) { return /\[number\]/.test(l); }).length };
  };
  var inWords = function (a) { return a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; };
  var exOwn = function () { return !data.ex ? Promise.resolve(null) : data.ex === 'sample' ? Promise.resolve(SAMPLE) : exFor(data.ex).catch(function () { return null; }); };
  // resolves true when the file may be made: at once, or after the visitor said so
  var mayMake = function (btn, yes) {
    if (viewing || !btn || !H.sure) return Promise.resolve(true);
    if (bodyless(data)) return H.sure(btn, hasContent(data) ? 'The file would hold your contact details only: no jobs, school or skills yet.' : 'The resume is still empty, so the page would be blank.', yes);
    return exOwn().then(function (ex) {
      var t = theirs(data, ex), say = (t.from.length ? 'Still from our example, not from you: ' + inWords(t.from) + '. An employer will read it as true.' : '')
        + (t.gaps ? (t.from.length ? ' ' : '') + (t.gaps === 1 ? 'One line still says [number]' : t.gaps + ' lines still say [number]') + ' where your figure goes.' : '');
      return say ? H.sure(btn, say, yes) : true;
    });
  };
  var file = function (btn, make_) {
    var menu = btn && btn.closest && btn.closest('#rb-dl'), make = function () { if (menu) menu.open = false; make_(); };
    if (viewing || !btn || !H.sure || (!bodyless(data) && !data.ex && !theirs(data, null).from.length && !theirs(data, null).gaps)) { make(); return; }
    mayMake(btn, 'Download anyway').then(function (ok) { if (ok) make(); });
  };
  var wordFile = function () {
    counted('word');
    var a = document.createElement('a'), who = downloadName();
    a.href = URL.createObjectURL(new Blob([docxOf(data)], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' }));
    a.download = (who ? who + '-' : '') + 'Resume.docx';
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 60000);
  };
  var pdf = function () { counted('pdf'); window.print(); };          // every "Download PDF" of the builder and of a shared resume
  root.addEventListener('change', function (ev) { if (ev.target.id === 'rb-tpl') { data.tpl = ev.target.value; save(); drawPreview(); } });      // a template can change the markup (Timeline), not only the style
  var htimer, stimer;
  root.addEventListener('input', function (ev) {
    var t = ev.target, blk = t.closest('.rblock');
    if (t.id === 'rb-pastetext') { pasteText = t.value; return; }
    if (t.getAttribute('data-sect')) {                       // a section's own heading in Design; empty is the standard one
      var sk_ = t.getAttribute('data-sect'), v_ = t.value.trim();
      data.titles = data.titles || {};
      if (v_ && v_ !== SECNAME[sk_]) data.titles[sk_] = v_.slice(0, 40); else delete data.titles[sk_];
      if (!Object.keys(data.titles).length) delete data.titles;
      save(); drawPreview(); return;
    }
    if (blk && t.getAttribute('data-f')) {
      var lk = blk.getAttribute('data-list'), item = data[lk][Number(blk.getAttribute('data-i'))];
      if (!item) return;
      item[t.getAttribute('data-f')] = t.value;
      if (lk === 'exp' && $('rb-phto')) { var po = $('rb-phto').options[Number(blk.getAttribute('data-i'))]; if (po) po.textContent = phName(item, Number(blk.getAttribute('data-i'))); }        // "Add to" names the job as it is written now
      var hb = blk.querySelector('.rbh-box');
      if (t.tagName === 'TEXTAREA' && t.scrollHeight > t.clientHeight + 2) t.style.height = Math.min(t.scrollHeight + 4, 420) + 'px';      // the box grows with the lines
      if (t.tagName === 'TEXTAREA' && t.getAttribute('data-f') === 'text') { lastTa = t; clearTimeout(vtimer); vtimer = setTimeout(function () { vsw(t); }, 250); }
      if (hb && t.getAttribute('data-f') === 'text') { clearTimeout(htimer); htimer = setTimeout(function () { hb.innerHTML = hintsHtml(t.value); }, 350); }
    } else if (t.getAttribute('data-k')) {
      var k = t.getAttribute('data-k'); data[k] = t.value;
      if (k === 'summary' && $('rb-sumc')) $('rb-sumc').textContent = sumCount();
      if (k === 'title' && / \(copy\)$/.test(curItem().label || '')) { curItem().label = ''; keepSet(); }        // a copy renamed by its new headline
      if (k === 'title' || k === 'name') { var o = document.querySelector('#rb-which option[value="' + SET.cur + '"]'); if (o) o.textContent = labelOf(curItem()); }
      if (k === 'title' || k === 'skills') { clearTimeout(stimer); stimer = setTimeout(drawSug, 400); }
    } else if (t.id === 'rb-phq') {                               // the ready lines follow the search box, not the headline, once it is typed in
      phq = t.value; clearTimeout(phTimer); phTimer = setTimeout(function () { var b = $('rb-phlist'); if (b) b.innerHTML = phList(); }, 250); return;
    } else return;
    save(); drawPreview();
  });
  root.addEventListener('change', function (ev) { if (ev.target.id === 'rb-which') openItem(ev.target.value); else if (ev.target.id === 'rb-phto') phTo = +ev.target.value || 0; });
  root.addEventListener('click', function (ev) {
    var t = ev.target, add = t.getAttribute('data-add'), del = t.getAttribute('data-del');
    if (add && LISTS[add]) {
      data[add].push(emptyOf(add)); save(); drawForm(); drawPreview();
      var nb = document.querySelector('#rb-form [data-list="' + add + '"][data-i="' + (data[add].length - 1) + '"] input'); if (nb) nb.focus();
    }
    else if (t.closest && t.closest('[data-mv]') && t.closest('#rb-form .rblock[data-list]')) {
      var mb = t.closest('[data-mv]'), blk = mb.closest('.rblock'), lk = blk.getAttribute('data-list'), i0 = +blk.getAttribute('data-i'), j0 = i0 + (+mb.getAttribute('data-mv'));
      if (!LISTS[lk] || j0 < 0 || j0 >= data[lk].length) return;
      var mt = data[lk][i0]; data[lk][i0] = data[lk][j0]; data[lk][j0] = mt;
      save(); drawForm(); drawPreview();
      var nb2 = document.querySelector('#rb-form [data-list="' + lk + '"][data-i="' + j0 + '"] [data-mv="' + mb.getAttribute('data-mv') + '"]');
      if (!nb2 || nb2.disabled) nb2 = document.querySelector('#rb-form [data-list="' + lk + '"][data-i="' + j0 + '"] [data-mv]:not([disabled])');
      if (nb2) nb2.focus();
    }
    else if (del && LISTS[del]) { data[del].splice(Number(t.closest('.rblock').getAttribute('data-i')), 1); if (!data[del].length && blank[del].length) data[del] = copy(blank[del]); save(); drawForm(); drawPreview(); }
    else if (t.closest && t.closest('[data-tone]')) {
      tone = t.closest('[data-tone]').getAttribute('data-tone'); H.set('hrn_rb_tone', tone);
      Array.prototype.forEach.call(document.querySelectorAll('[data-tone]'), function (b) { var on = b.getAttribute('data-tone') === tone; b.setAttribute('aria-checked', on); b.setAttribute('aria-pressed', on); });
      if (chk) drawCheck();
    }
    else if (t.getAttribute('data-sumuse') != null) {
      var dr_ = sumDrafts()[+t.getAttribute('data-sumuse')]; if (!dr_) return;
      data.summary = dr_; save(); drawPreview();
      var ta_ = document.querySelector('#rb-form [data-k="summary"]'); if (ta_) { ta_.value = dr_; ta_.focus(); }
      if ($('rb-sumc')) $('rb-sumc').textContent = sumCount();
    }
    else if (t.getAttribute('data-asksum')) {                 // copy the request; the link then opens the assistant in a new tab
      var done = $('rb-sum-done');
      if (!data.exp.some(function (x) { return x.role || x.text; })) { ev.preventDefault(); done.textContent = 'Add at least one job first: the assistant writes the summary from your experience.'; done.hidden = false; return; }
      var ask = window.HRNT.summaryAsk(cutText(asText(), 2400), tone, jd ? cutText(jd, 1600) : '');
      copyText(ask, function () { done.textContent = 'Copied. Paste it in the assistant’s message box (Ctrl+V or ⌘V).'; done.hidden = false; });
    }
    else if (t.id === 'rb-new') { if (addResume({ name: data.name, email: data.email, phone: data.phone, place: data.place, links: data.links, tpl: data.tpl })) { setTab('contact'); redraw(); } }
    else if (t.getAttribute && t.getAttribute('data-acc') === 'up') H.rbAccSend();
    else if (t.id === 'rb-dup') { var src = copy(data), lb = labelOf(curItem()); if (addResume(src, lb + ' (copy)', jd)) redraw(); }
    else if (t.id === 'rb-ren') { H.askText(t, 'Name this resume (only you see the name):', labelOf(curItem()), 'Save the name').then(function (nm) { if (nm != null) { curItem().label = nm.trim().slice(0, 60); curItem().sh = ''; keepSet(); drawSet(); accSoon(); } }); }
    else if (t.id === 'rb-delr') {
      if (SET.items.length < 2) return;
      var inAcc = !!curItem().acc;
      H.sure(t, 'Delete “' + labelOf(curItem()) + '” from this browser? The other resumes stay.' + (inAcc ? ' It stays in your account, where you can delete it too.' : ''), 'Delete').then(function (ok) {
        if (!ok) return;
        if (curItem().acc) SET.gone = (SET.gone || []).concat(curItem().acc).slice(-50);
        SET.items = SET.items.filter(function (x) { return x.id !== SET.cur; });
        var nx = SET.items[0]; clearImport(); data = fill(nx.data); setJd(nx.jd); delete nx.data; delete nx.jd; SET.cur = nx.id; keepSet(); save(); redraw();
      });
    }
    else if (t.closest && t.closest('[data-tab]')) setTab(t.closest('[data-tab]').getAttribute('data-tab'));
    else if (t.closest && t.closest('[data-pick]')) { data.tpl = t.closest('[data-pick]').getAttribute('data-pick'); save(); drawPreview(); restyleDesign(); }
    else if (t.closest && t.closest('[data-mode]')) setMode(t.closest('[data-mode]').getAttribute('data-mode'));
    else if (t.hasAttribute('data-col')) { var c_ = t.getAttribute('data-col'); if (c_) data.col = c_; else delete data.col; save(); applyTpl(); paginate(); restyleDesign(); }
    else if (t.hasAttribute('data-font')) { var f_ = t.getAttribute('data-font'); if (f_) data.font = f_; else delete data.font; save(); applyTpl(); paginate(); restyleDesign(); }
    else if (t.closest && t.closest('#rb-secs [data-secmv]')) {
      var sk = t.closest('[data-sec]').getAttribute('data-sec'), dir = +t.closest('[data-secmv]').getAttribute('data-secmv');
      var full_ = orderOf(data.tpl, { order: data.order }), shown_ = full_.filter(hasSec), j_ = shown_.indexOf(sk) + dir;
      if (j_ < 0 || j_ >= shown_.length) return;
      full_.splice(full_.indexOf(sk), 1); full_.splice(full_.indexOf(shown_[j_]) + (dir > 0 ? 1 : 0), 0, sk);       // only this section moves: the empty ones keep their places
      data.order = full_; save(); drawPreview(); drawSecs('[data-sec="' + sk + '"] [data-secmv="' + dir + '"]');
    }
    else if (t.closest && t.closest('#rb-secs [data-sechide]')) {
      var hk = t.closest('[data-sec]').getAttribute('data-sec'), h_ = (data.hide || []).slice(), at_ = h_.indexOf(hk);
      if (at_ >= 0) h_.splice(at_, 1); else h_.push(hk);
      if (h_.length) data.hide = h_; else delete data.hide;
      save(); drawPreview(); drawSecs('[data-sec="' + hk + '"] [data-sechide]');
    }
    else if (t.hasAttribute('data-secreset')) { delete data.order; delete data.hide; delete data.titles; save(); drawPreview(); drawSecs(); }
    else if (t.hasAttribute('data-paper')) { data.paper = t.getAttribute('data-paper'); save(); paginate(); restyleDesign(); }
    else if (t.getAttribute('data-fs')) { data.fs = Math.max(10.5, Math.min(16, sizeNow() + Number(t.getAttribute('data-fs')) * 0.5)); save(); applyTpl(); paginate(); restyleDesign(); }
    else if (t.getAttribute('data-lh')) { data.lh = Math.max(1.2, Math.min(1.8, Math.round(((data.lh || 1.5) + Number(t.getAttribute('data-lh'))) * 100) / 100)); save(); applyTpl(); paginate(); restyleDesign(); }
    else if (t.getAttribute('data-zoom')) { var z_ = t.getAttribute('data-zoom'); zoomBy(z_ === 'fit' ? 'fit' : Number(z_)); }
    else if (t.getAttribute('data-pg')) goPage(Number(t.getAttribute('data-pg')));
    else if (t.getAttribute('data-phadd') != null) {          // a ready line, with the numbers typed into its boxes
      var li_ = t.closest('li'), parts_ = String(li_.getAttribute('data-ph') || '').split('[number]'), nb_ = li_.querySelectorAll('input.rb-phn'), line_ = parts_[0];
      for (var p_ = 1; p_ < parts_.length; p_++) line_ += ((nb_[p_ - 1] && nb_[p_ - 1].value.trim()) || '[number]') + parts_[p_];
      if (li_.getAttribute('data-phsum')) addSum(line_); else addLine(line_, phTo);
    }
    else if (t.getAttribute('data-vsw') != null) swapWord(t);
    else if (t.closest && t.closest('#rb-scratch')) { var ti = document.querySelector('#rb-form [data-k="title"]'); if (ti) ti.focus(); }
    else if (/^rb-print[234]?$/.test(t.id) || t.id === 'rb-vprint') file(t, pdf);
    else if (t.id === 'rb-vcopy') copyShared();
    else if (t.id === 'rb-share') {
      var so = $('rb-share-out'), priv = $('rb-share-priv');
      so.hidden = false;
      if (!hasContent(data)) { so.textContent = 'Fill in the resume first.'; return; }
      so.textContent = '';
      mayMake(t, 'Make the link anyway').then(function (ok) { return ok ? shareLink(data, priv && priv.checked) : null; }).then(function (u) {
        if (!u) { so.hidden = true; return; }
        var rest = 'Anyone with the link can open this resume. It lives in the link itself, not on our server, so after a change, share a new link.';
        so.innerHTML = '<input type="text" readonly id="rb-share-url" aria-label="Link to this resume" value="' + esc(u) + '"><span id="rb-share-msg">Copy the link above. ' + rest + '</span>';
        var inp = $('rb-share-url'); if (inp) { inp.focus(); inp.select(); }
        copyText(u, function () { var m = $('rb-share-msg'); if (m) m.textContent = 'Link copied. ' + rest; });
      }, function () { so.textContent = 'This browser could not make the link. Download the PDF instead.'; });
    }
    else if (t.id === 'rb-doc2' || t.id === 'rb-doc3') file(t, wordFile);
    else if (t.id === 'rb-doc' || t.id === 'rb-doc4') file(t, wordFile);
    // plain text for the application forms that ask for the resume pasted into a box (Workday, Taleo, many small employers)
    else if (t.id === 'rb-plain') mayMake(t, 'Copy anyway').then(function (ok) { if (ok) copyText(asText(), function () { t.textContent = 'Copied: paste it into the form'; setTimeout(function () { t.textContent = 'Copy as plain text'; }, 2500); }); });
    else if (t.id === 'rb-myjobs') {
      var mj = $('rb-myjobs-n'), txt = asText();
      if (!hasContent(data)) { mj.textContent = 'Fill in the resume first.'; return; }
      H.cvSkillsOf(txt).catch(function () { return []; }).then(function (sk) {
        var kept = H.cvSave({ id: 'rb-' + SET.cur, name: labelOf(curItem()), title: data.title || '', text: txt, skills: sk });
        mj.innerHTML = kept ? 'Kept in <a href="' + H.base + '/my-jobs/#resumes">My jobs</a>' + (sk.length ? ', with ' + sk.length + ' skills it names' : '') + '. Save again after a change to update it.'
          : 'My jobs keeps five resumes, and five are there: <a href="' + H.base + '/my-jobs/#resumes">remove one</a> first.';
      });
    }
    else if (t.id === 'rb-json' || t.id === 'rb-json2') { dlShut(); jsonFile(); }
    else if (t.id === 'rb-exgo') {
      var pick = ($('rb-expick').value || '').trim().toLowerCase();
      exList().then(function (all) {
        var slug_ = Object.keys(all).filter(function (k) { return (all[k].title || '').toLowerCase() === pick || k === pick; })[0] ||
                    Object.keys(all).filter(function (k) { return (all[k].title || '').toLowerCase().indexOf(pick) >= 0; })[0];
        if (slug_) openExample(copy(all[slug_]), false, slug_);
        else { $('rb-expick').setCustomValidity('No example with these words: try another job.'); $('rb-expick').reportValidity(); setTimeout(function () { $('rb-expick').setCustomValidity(''); }, 2500); }
      });
    }
    else if (t.closest && t.closest('#rb-sample')) openExample(copy(SAMPLE), false, 'sample');
    else if (t.getAttribute('data-exopen')) {
      var exs = t.getAttribute('data-exopen'); t.disabled = true;
      exList().then(function (all) { if (all[exs]) openExample(copy(all[exs]), false, exs); else location.href = H.base + '/resume/examples/'; }).catch(function () { location.href = H.base + '/resume/examples/' + exs + '/'; });
    }
    else if (t.closest && t.closest('#rb-paste')) { var pb = $('rb-pastebox'); pb.hidden = !pb.hidden; pasteOpen = !pb.hidden; if (!pb.hidden) $('rb-pastetext').focus(); }
    else if (t.getAttribute('data-flip')) { data.tpl = TPLS[(TPLS.indexOf(data.tpl) + Number(t.getAttribute('data-flip')) + TPLS.length) % TPLS.length]; save(); drawPreview(); restyleDesign(); }
    else if (t.getAttribute('data-ghlv') != null) { var gk_ = ghostKey.split(':')[0] + (t.getAttribute('data-ghlv') ? ':' + t.getAttribute('data-ghlv') : ''); exFor(gk_).then(function (x) { if (!x) return; if (ghost && data.title && data.title === ghost.title) { data.title = x.title; save(); drawForm(); } setGhost(gk_, x); drawPreview(); }).catch(function () {}); }
    else if (t.getAttribute('data-gh') === 'off') { setGhost('', null); drawPreview(); }
    else if (t.getAttribute('data-gh') === 'use') { var gx = ghost; if (gx) { var o_ = copy(gx); Object.keys(blank).forEach(function (k) { var mine_ = Array.isArray(data[k]) ? data[k].filter(function (x) { return Object.keys(x).some(function (n) { return x[n]; }); }) : data[k]; if (mine_ && mine_.length) o_[k] = copy(mine_); }); o_.tpl = data.tpl; ['col', 'font', 'paper', 'fs', 'lh'].forEach(function (k) { if (data[k] != null) o_[k] = data[k]; }); if (ghostKey && ghostKey !== 'blank') o_.ex = ghostKey; data = fill(o_); setGhost('', null); save(); drawForm(); drawPreview(); drawDemand(); } }
    else if (t.getAttribute('data-dock')) { var toPage = t.getAttribute('data-dock') === 'page', to_ = toPage ? $('rb-pbox') : document.querySelector('.rb-left'); if (to_) to_.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    else if (t.id === 'rb-original') { pasteOpen = true; $('rb-pastebox').closest('details').open = true; $('rb-pastebox').hidden = false; $('rb-pastetext').focus(); }
    else if (t.id === 'rb-swap') { var nm_ = data.name; data.name = data.title; data.title = nm_; save(); drawForm(); drawPreview(); drawDemand(); if ($('rb-swap')) $('rb-swap').focus(); }
    else if (t.id === 'rb-pasteread') { var txt = $('rb-pastetext').value; if (txt.trim()) useImport(window.HRNT.parseResume(txt), 'the pasted text', false, txt); }
    else if (t.id === 'rb-clear') { H.sure(t, 'Erase this resume from this browser?', 'Erase').then(function (ok) { if (ok) { data = fill({ tpl: data.tpl }); setGhost('', null); clearImport(); save(); setTab('contact'); drawForm(); drawPreview(); drawDemand(); if (rs) { openBench(false); window.scrollTo(0, 0); } } }); }
    else if (t.id === 'rb-match') {
      var text = [data.title, data.summary, data.skills].concat(data.exp.map(function (x) { return x.role + ' ' + x.text; }), data.proj.map(function (x) { return x.name + ' ' + x.text; })).join('\n');
      t.textContent = 'Matching…';
      fetch(H.base + '/data/skills.json').then(function (r) { return r.json(); }).then(function (pats) {
        var prof = H.get('hrn_profile', { skills: [], lvl: '', cat: '', sal: 0, remote: false });
        pats.forEach(function (p) { try { if (new RegExp(p[1], 'i').test(text) && prof.skills.indexOf(p[0]) < 0) prof.skills.push(p[0]); } catch (e) {} });
        H.set('hrn_profile', prof); location.href = H.base + '/for-you/';
      }).catch(function () { location.href = H.base + '/for-you/'; });
    }
  });
  // #open=<item id>: "Open" beside a resume in My jobs, or "Sent with" beside an applied job, opens that resume of this browser's list
  var openQ = (/^#open=([\w-]+)$/.exec(location.hash) || [])[1];
  if (openQ && !viewing) {
    try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {}
    if (SET.items.some(function (it) { return it.id === openQ && !it.far; })) openItem(openQ);
    else { openLost = true; drawSet(); }
  }
  drawForm(); drawPreview(); accLoad();
  document.addEventListener('hrn:auth', function () { if (accOn()) accLoad(); else drawAcc(); });

  /* Score and target job, as resume builders like Rezi do it, but in the browser: the review of /tools/resume-review/ gives a score
     out of 10 with the first fixes, and a pasted posting (or ?job=<slug> from a job page here) gives the match and the missing
     skills, each one button away from the skills line. The same checks as the tools, so the numbers agree. */
  var chk = $('rb-check'), jd = H.get('hrn_rb_target', ''), jdTitle = '', skillPats = null, ctimer;
  /* The resume as plain text: "Copy as plain text", the text kept in My jobs and sent with a summary request, and what the score and
     "What software reads" check. 23 Dec 2026: it had its own fixed order (Summary, Skills, Experience, Education ...) and the standard
     headings, so the copy differed from the sheet, the Word file and the shared link once a section was moved or renamed under Design;
     a job with no lines left two blank lines, and the dates were joined to the job by a bare space. Now the sections come in the
     sheet's order (orderOf leaves the hidden ones out) under its headings, one blank line apart, a job's dates after " | ".
     std: the standard headings, for the checks, whose parser knows only those; the order is the sheet's for them too. */
  var asText = function (of, std) {
    var d = of || data, out = [], B = {};
    var cat = function (a, s) { return a.filter(Boolean).join(s); };
    var row = function (left, right) { return cat([left, right], '\t'); };
    var bul = function (L, t) { linesOf(t).forEach(function (l) { L.push('- ' + l); }); };
    B.summary = function (L) { L.push(d.summary); };
    B.exp = function (L) { rowsOf('exp', d).forEach(function (x) { L.push(row(jobLabel(x), x.dates)); bul(L, x.text); }); };
    B.edu = function (L) { rowsOf('edu', d).forEach(function (x) { L.push(row(both(x.what, x.org, ', '), x.dates)); }); };
    B.proj = function (L) { rowsOf('proj', d).forEach(function (x) { L.push(row(x.name, x.link)); bul(L, x.text); }); };
    B.cert = function (L) { rowsOf('cert', d).forEach(function (x) { L.push(row(both(x.name, x.org, ', '), x.date)); }); };
    B.skills = function (L) { L.push(cat(String(d.skills || '').split(/,(?!\d{3}\b)/).map(function (x) { return x.trim(); }), ' · ')); };
    B.lang = function (L) { L.push(rowsOf('lang', d).map(langOf).join(' · ')); };
    B.interests = function (L) { L.push(d.interests); };
    EXTRA.forEach(function (k) {
      B[k] = function (L) {
        rowsOf(k, d).forEach(function (x) {
          if (k === 'vol') { L.push(row(jobLabel(x), x.dates)); bul(L, x.text); }
          else if (k === 'ref') { L.push(both(x.name, x.org, ' – ')); L.push(x.contact); }
          else L.push(row(both(x.name, x.org, ', '), x.date));
        });
      };
    });
    out.push(cat([d.name, d.title, contactOf(d)], '\n'));
    orderOf(d.tpl, d).forEach(function (k) {
      var L = []; if (B[k]) B[k](L); L = L.filter(Boolean);
      if (L.length) out.push((std ? SECNAME[k] : titleOf(d, k)) + '\n' + L.join('\n'));
    });
    return cat(out, '\n\n');
  };
  // The same visible boundary in the sheet, Word and plain text. Either field can contain commas.
  function jobLabel(x) { return both(x.role, x.org, ' · '); }
  function langOf(x) { var l = String(x.level || '').trim(); return String(x.name).trim() + (l ? ' (' + l + ')' : ''); }
  // the score on the site's clock face: sixty ticks, as many of them dark as the score has sixtieths
  var ringSvg = function (v) {
    var d = ['', ''];
    for (var i = 0; i < 60; i++) {
      var a = i * Math.PI / 30, on_ = i < Math.round(v * 0.6) ? 1 : 0, r0 = i % 5 ? 47 : 44;
      d[on_] += 'M' + (60 + r0 * Math.sin(a)).toFixed(1) + ' ' + (60 - r0 * Math.cos(a)).toFixed(1) + 'L' + (60 + 55 * Math.sin(a)).toFixed(1) + ' ' + (60 - 55 * Math.cos(a)).toFixed(1);
    }
    return '<svg viewBox="0 0 120 120" aria-hidden="true"><path class="r0" d="' + d[0] + '"/><path class="r1" d="' + d[1] + '"/></svg>';
  };
  /* What software reads on the page (21 Dec 2026): the text of the resume goes through the same parser that reads an uploaded one, and the
     list says what it found, so a line it cannot place is seen here and not at the employer. */
  var readRows = function (r) {
    var ex = r.exp || [], rs_ = ex.map(function (x) { return range(x.dates); }).filter(Boolean), n = union(rs_), sk = String(r.skills || '').split(/,(?!\d{3}\b)/).filter(function (x) { return x.trim(); }).length;
    var duration = n ? span(n) : ex.some(function (x) { return x.dates; }) ? 'check dates' : 'no dates';
    var con = [['email', r.email], ['phone', r.phone], ['city', r.place], ['link', r.links]].filter(function (x) { return x[1]; }).map(function (x) { return x[0]; }).join(', ');
    return [['Name', r.name], ['Job title', r.title], ['Contact', con ? con.charAt(0).toUpperCase() + con.slice(1) : ''],
      ['Experience', ex.length ? ex.length + (ex.length === 1 ? ' job' : ' jobs') + ', ' + duration : ''], ['Education', (r.edu || []).length ? r.edu[0].what || r.edu[0].org : ''], ['Skills', sk ? sk + (sk === 1 ? ' skill' : ' skills') : '']];
  };
  var drawReads = function (text) {
    var el = $('rb-reads'), T = window.HRNT; if (!el || !T || !T.parseResume) return;
    var found = T.parseResume(text) || {};
    if (!data.name) { found.title = found.title || data.title; found.name = ''; }          // with no name yet the first line is the job title, and a parser would take it for one
    var rows = readRows(found), got = rows.filter(function (x) { return x[1]; }).length;
    el.innerHTML = '<p class="rbc-h"><b>What software reads</b> ' + got + ' of ' + rows.length + '</p><ul>' + rows.map(function (x) {
      return '<li class="' + (x[1] ? 'ok' : '') + '"><span>' + x[0] + '</span><b>' + (x[1] ? esc(cutText(x[1], 60)) : 'not there yet') + '</b></li>'; }).join('') + '</ul>' +
      (found.unplaced ? '<p class="note">Check these lines.<br>' + reviewLines(found.unplaced, 'The reader could not place them.<br>') + '</p>' : '');
    el.hidden = false;
  };
  var drawCheck = function () {
    var T = window.HRNT;
    if (!chk || !T) return;
    var text = asText(null, true), r = T.resumeReview(text), html = '<div class="rbc-score">';
    drawReads(text);
    if (r.error) {
      // before 80 words: how complete the resume is and the one next step, on the same clock face (22 Dec 2026; there was only "You have 19 words so far")
      var parts = [['contact', 15, 'add your name and an email or phone'], ['experience', 30, 'add your latest job with one result'], ['skills', 20, 'add three skills employers ask for'],
        ['summary', 15, 'write two lines about what you do best'], ['education', 10, 'add your school, degree or course'], ['more', 10, 'add a project, certificate or language']];
      var have = 0, next = null; parts.forEach(function (p) { if (filled(p[0])) have += p[1]; else if (!next) next = p; });
      html += '<div class="gauge ring' + (have >= 75 ? '' : have >= 50 ? ' mid' : ' low') + '">' + ringSvg(have) + '<p><b>' + have + '%</b><span>Complete</span></p></div>'
        + (next ? '<p class="note"><b>Next, +' + next[1] + '%:</b> <button class="linkbtn" type="button" data-tab="' + next[0] + '">' + next[2] + '</button></p>' : '')
        + '<p class="note">The full resume score starts at 80 words. You have ' + r.words + (r.words === 1 ? ' word' : ' words') + ' so far.</p>';
    }
    else {
      // an example opened filled in scored "82, Good" before the visitor had typed a word (ChatGPT's check, 23 Dec 2026): say whose words these are
      var v = Math.round(r.score * 10), ours = theirs(data, data.ex === 'sample' ? SAMPLE : exAll && exAll[data.ex] || null).from;
      html += '<div class="gauge ring' + (v >= 75 ? '' : v >= 50 ? ' mid' : ' low') + '">' + ringSvg(v)
        + '<p><b>' + v + '</b><span>' + (ours.length ? 'Our example' : v >= 90 ? 'Excellent' : v >= 75 ? 'Good' : v >= 50 ? 'Fair' : 'Needs work') + '</span></p></div>'
        + (ours.length ? '<p class="note">The score counts our example’s words too: ' + inWords(ours) + '. Type yours over them and it becomes your score.</p>' : '')
        + '<ul class="gcat">' + r.checks.map(function (c) { var p = c.max ? Math.round(100 * c.points / c.max) : 0; return '<li><span>' + esc(c.name) + '</span><i><em style="width:' + p + '%"></em></i><b>' + p + '</b></li>'; }).join('') + '</ul>'
        + (r.fixes.length ? '<ol class="rbc-fix">' + r.fixes.slice(0, 3).map(function (f) { return '<li><b>' + esc(f.t) + '</b> ' + esc(f.d || '') + '</li>'; }).join('') + '</ol>' : '<p class="note">Nothing important to fix.</p>');
    }
    html += '<p class="note"><a href="' + H.base + '/tools/resume-review/">The full review</a> lists every check.</p></div><div class="rbc-target">';
    if (jd) licLoad();
    var m = jd && skillPats ? T.matchResume(text, jd, skillPats, jdTitle, licPats) : null;          // the match checker (/tools/resume-match/) does the same sum on the same text
    if (!jd) html += '<p class="rbc-h"><b>Target job</b></p><p class="note">Paste the posting you are applying for: you will see how well this resume matches it and which of its skills are missing.</p>';
    else if (!m) html += '<p class="rbc-h"><b>Target job</b></p><p class="note">Reading the skills list…</p>';
    else if (m.error) html += '<p class="rbc-h"><b>Target job</b></p><p class="note">' + (m.error === 'resume' ? 'Write at least 30 words of resume to compare.' : m.error === 'jd' ? 'Paste the whole posting: at least 30 words.' : 'The posting names too few skills or repeated terms to compare.') + '</p>' + licLine(m.lic);
    else {
      html += '<p class="rbc-h"><b>' + m.score + '%</b> ' + esc(m.label) + (jdTitle ? ' · ' + esc(jdTitle) : '') + '</p>'
        + licLine(m.lic)
        + (m.missing.length ? '<p class="note">Skills the posting names and this resume does not. Add only the ones you have:</p><p class="rbc-add">' + chips(m.missing.slice(0, 12)) + '</p>'
          : '<p class="note">Every ' + (m.licAll ? 'other ' : '') + 'skill the posting names is in this resume.</p>')
        + askedLine()
        + (m.terms.filter(function (t) { return !t.found; }).length ? '<p class="note">Its repeated words you do not use yet: ' + m.terms.filter(function (t) { return !t.found; }).slice(0, 6).map(function (t) { return '“' + esc(t.term) + '”'; }).join(', ') + '.</p>' : '');
    }
    html += '<details class="rbc-jd"' + (jd ? '' : ' open') + '><summary>' + (jd ? 'Change the posting' : 'Paste a posting') + '</summary><textarea id="rb-jd" rows="5" aria-label="The job posting to match your resume to" placeholder="Paste the full text of the job posting">' + esc(jd) + '</textarea>'
      + (jd ? '<button class="linkbtn" type="button" id="rb-jd-clear">Remove the posting</button>' : '') + '</details></div>' + payLine(text) + aiLine(text);
    chk.innerHTML = html;
    chk.hidden = false;
  };
  /* Licenses and certificates the posting asks for (25 Dec 2026): a nurse's posting names BLS, ACLS and a state license, and the comparison spoke
     only of skills. One click puts one among the certificates of the resume. */
  var licPats = null, licTry = 0, licWait = 0, licSaid = '';
  var licLoad = function () {
    if (licPats || licTry < 0 || licTry > 2 || licWait || !window.fetch || !window.HRNT.licPats) return;          // on its way, tried three times, about to be tried again, or an older tools.js from the visitor's cache
    var n = licTry + 1; licTry = -1;
    fetch(H.base + '/data/licenses.json').then(function (r) { if (!r.ok) throw new Error('licenses'); return r.json(); })
      .then(function (p) { licPats = window.HRNT.licPats(p); licTry = n; drawCheck(); }).catch(function () {
        licTry = n; if (n < 3) licWait = setTimeout(function () { licWait = 0; licLoad(); }, n * 2500);
        drawCheck();
      });
  };
  var licOf = function (n) { return (licPats || []).filter(function (x) { return x.name === n; })[0]; };
  var licHeld = function (p) { return !!p && data.cert.some(function (x) { return x.name && window.HRNT.hasLicense(p, [x.name, x.org, x.date].filter(Boolean).join(', ')); }); };       // among the stored rows, shown or not
  var certHid = function () { return (data.hide || []).indexOf('cert') >= 0; };
  var licLine = function (g) {
    if (!g && !licPats && window.HRNT.licPats && window.fetch) return '<p class="note">' + (licTry > 2 ? 'The list of licenses and certificates could not be loaded, so this score leaves them out. Reload the page to try again.' : 'Loading the list of licenses and certificates: this score does not count them yet.') + '</p>';
    if (!g || !g.have.length && !g.lack.length) return '';
    var have = g.have.map(esc).join(', '), row = licSaid && data.cert.filter(function (x) { return x.name === licSaid && !(x.org && x.date); })[0], hid = [];
    var said = row ? ' “' + esc(licSaid) + '” now stands among your certificates, under More: write it as your certificate does, with who issued it and the year.' : '';
    var lack = certHid() ? g.lack.filter(function (x) { var n = x.names.filter(function (n) { return licHeld(licOf(n)); }); hid = hid.concat(n); return !n.length; }) : g.lack;
    var off = hid.length ? '<p class="note">You have ' + hid.map(esc).join(', ') + ' in the certificates section, which is hidden on the page. <button class="linkbtn" type="button" data-showcert="1">Show the section</button></p>' : '';
    if (!lack.length) return off + (have || said ? '<p class="note">' + (have ? 'Licenses and certificates the posting names: ' + have + '. ' + (off ? '' : g.have.length > 1 ? 'All of them are in this resume.' : 'It is in this resume.') : '') + said + '</p>' : '');
    // adding one shows the section again: say so, and what else it holds, before the click
    var kept = certHid() ? data.cert.map(function (x) { return x.name; }).filter(Boolean) : [];
    if (kept.length) off += '<p class="note">' + (hid.length ? 'Adding' : 'Your certificates section is hidden on the page. Adding') + ' one here shows the whole section, with what it already holds: ' + kept.map(esc).join(', ') + '.</p>';
    return off + '<p class="note">Licenses and certificates the posting names and this resume does not. Add only the ones you hold:</p><p class="rbc-add">' + lack.slice(0, 10).map(function (x) {
      var many = x.names.length > 1, b = x.names.map(function (n, i) { return '<button class="chipbtn" type="button" data-addlic="' + esc(n) + '" title="' + esc(x.full[i]) + '">+ ' + esc(n) + '</button>'; });
      return '<span class="licg">' + (x.names.length > 3 ? '<small>any one of these ' + x.names.length + ':</small>' + b.join('') : b.join('<small>or</small>')) + (x.must ? '' : '<small>' + (many ? '(preferred)' : 'preferred') + '</small>') + '</span>';
    }).join('') + '</p>' + (have || said ? '<p class="note">' + (have ? 'Already in it: ' + have + '.' : '') + said + '</p>' : '');
  };
  var showCert = function () { if (certHid()) { data.hide = data.hide.filter(function (k) { return k !== 'cert'; }); if (!data.hide.length) delete data.hide; } };
  var addLic = function (n) {
    var p = licOf(n), name = p ? p.write : n;          // "Basic Life Support (BLS)" (licenses.py write)
    if (!licHeld(p)) {
      var row = data.cert.filter(function (x) { return !x.name && !x.org && !x.date; })[0];
      if (!row) data.cert.push(row = emptyOf('cert'));
      row.name = licSaid = name;
    }
    showCert(); save(); drawForm(); drawPreview(); drawCheck();
  };
  /* "Put them first" (25 Dec 2026): the posting's skills to the front of the skills line in one click, with a way back while the line stays as it was made */
  var skBefore = null;
  var askedLine = function () {
    if (!window.HRNT.askedFirst) return '';                    // an older tools.js from the visitor's cache
    if (skBefore && (skBefore.id !== SET.cur || skBefore.jd !== jd)) skBefore = null;          // another resume or another posting since
    if (skBefore && skBefore.now === data.skills) return '<p class="note">The skills this posting names now stand first in your skills line. <button class="linkbtn" type="button" data-askedfirst="back">Undo</button></p>';
    var a = window.HRNT.askedFirst(data.skills, jd, skillPats);
    if (!a) return '';
    var n = a.asked.length, some = a.asked.slice(0, 6).map(esc).join(', ') + (n > 6 ? ' and ' + (n - 6) + ' more' : '');
    return '<p class="note">The posting names ' + n + ' of the ' + (n + a.rest.length) + ' skills you list (' + some + '), but other skills stand before ' + (n > 1 ? 'some of them' : 'it') + '. <button class="linkbtn" type="button" data-askedfirst="go">Put ' + (n > 1 ? 'them' : 'it') + ' first</button></p>';
  };
  /* What jobs like this resume advertise (Adzuna's ValueMyCV, from postings rather than a model): the resume's skill with the most
     postings that state pay, at the level its title suggests, from the same groups the salary checker uses: data/salary-groups.json.
     (From 23 Nov 2026 to 22 Dec 2026 this read the figures out of the salary checker's page, which had stopped carrying them on
     23 Nov when they became that data file, so the line never showed.) */
  var payData = null, payAsked = false;
  var payLine = function (text) {
    var T = window.HRNT;
    if (!payData || !skillPats || !T) {
      if (!payAsked && window.fetch) {
        payAsked = true;
        fetch(H.base + '/data/salary-groups.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
          if (d && d.g && d.q) { payData = d; drawCheck(); }
        }).catch(function () {});
      }
      return '';
    }
    var t = String(data.title || ''), lvl = /\b(lead|principal|staff|head|director|vp|chief)\b/i.test(t) ? 'Lead' : /\b(senior|sr)\b/i.test(t) ? 'Senior' : /\b(junior|jr|intern|graduate|entry)\b/i.test(t) ? 'Junior' : '';
    var groups = [];
    T.findSkills(text, skillPats).forEach(function (sk) {
      var g = T.salaryGroup(payData, '', lvl, sk), lv = lvl;
      if (!(g && g.n >= 20)) { g = T.salaryGroup(payData, '', '', sk); lv = ''; }
      if (g && g.n >= 20) groups.push({ sk: sk, lv: lv, g: g });
    });
    if (!groups.length) return '';
    // cashiers were told "$68K a year": the hourly postings were not in the figures (25 Dec 2026). Now a group that is paid by the hour is said by the hour
    groups.sort(function (a, b) { return a.g.median - b.g.median; });
    var mid = groups[Math.floor((groups.length - 1) / 2)], lo = groups[0], hi = groups[groups.length - 1];
    var k = function (x) { return T.payOf(x.g, x.g.median) + (x.g.hourly ? ' an hour' : ''); }, some = groups.some(function (x) { return x.g.hourly !== mid.g.hourly; }) ? ' a year' : '';
    var ky = function (x) { return k(x) + (x.g.hourly ? '' : some); };
    return '<div class="rbc-pay"><p class="rbc-h"><b>' + T.payOf(mid.g, mid.g.median) + '</b> ' + (mid.g.hourly ? 'an hour' : 'a year') + ': what jobs asking for your skills advertise</p><p class="note">'
      + (groups.length > 1 ? 'The middle of ' + groups.length + ' skills in this resume: postings that ask for ' + esc(lo.sk) + ' advertise a median of ' + ky(lo) + ', for ' + esc(hi.sk) + ' ' + ky(hi) + '. '
        : 'The median of ' + mid.g.n.toLocaleString('en-US') + ' open postings that ask for ' + esc(mid.sk) + ' and state pay. ')
      + (lvl && mid.lv ? 'Counted at ' + esc(lvl.toLowerCase()) + ' level, from your title. ' : '') + 'Pay depends on the country and the employer too. '
      + '<a href="' + H.base + '/tools/salary-checker/">Check a skill or level</a> · <a href="' + H.base + '/tools/offer-check/">Check an offer</a></p></div>';
  };
  /* AI help without a server of our own: each button opens ChatGPT, Claude or Perplexity with this resume and a ready request.
     Nothing is sent until the visitor clicks, and the request says plainly not to invent anything. */
  /* Skills for the job title, as hh.ru suggests them after the profession is chosen: here from the example of the closest kind of
     work, whose skills come from today's postings. Each is one button away from the skills line. */
  var exAll = null;
  function exList() { return exAll ? Promise.resolve(exAll) : fetch(H.base + '/data/resume-examples.json').then(function (r) { return r.json(); }).then(function (d) { exAll = d; return d; }); }
  root.addEventListener('focusin', function (ev) {
    var t = ev.target; if (t.closest && t.closest('#rb-form') && /^(INPUT|TEXTAREA)$/.test(t.tagName)) follow(t);
  });
  root.addEventListener('focusin', function (ev) {
    if (ev.target.id !== 'rb-expick' || $('rb-exlist').options.length) return;
    exList().then(function (all) { $('rb-exlist').innerHTML = Object.keys(all).map(function (k) { return '<option value="' + esc(all[k].title || k) + '">'; }).join(''); }).catch(function () {});
  });
  // skills the visitor said no to are not offered again (plan item 4.7: the suggestions had "+" and no way to set one aside)
  function skipped() { return H.get('hrn_rb_skip', []) || []; }
  function chips(list, share) {
    var no = skipped().map(function (x) { return String(x).toLowerCase(); });
    return list.filter(function (x) { return no.indexOf(String(x).toLowerCase()) < 0; }).map(function (x) {
      var sh = share && share[String(x).toLowerCase()];      // the share of today's postings for the work that ask for it (strategy item 11)
      return '<span class="rb-chip"><button class="chipbtn" type="button" data-addskill="' + esc(x) + '"' + (sh ? ' title="Asked for in ' + sh + '% of the open postings for this work"' : '') + '>+ ' + esc(x) + (sh ? ' <small>' + sh + '%</small>' : '') + '</button><button class="rb-skip" type="button" data-skipskill="' + esc(x) + '" aria-label="Skip ' + esc(x) + '" title="Not mine: do not suggest it again">×</button></span>';
    }).join('');
  }
  /* The target job (27 Nov 2026, from CVMaker's "desired job title"): under the title, the skills today's postings for that work ask for
     most (data/role-skills.json, counted by build.py, with the number of postings) and lines to start from, taken from our example for that
     work with every number left as [number] for the visitor to fill in. One click adds a skill to the skills line or a line to the first job. */
  var roleSk, sugEx, sugAsked, sugMsg = '';
  function needSug() {
    if (sugAsked || !window.fetch) return;
    sugAsked = true;
    Promise.all([fetch(H.base + '/data/role-skills.json').then(function (r) { return r.json(); }).catch(function () { return null; }), exList().catch(function () { return null; })])
      .then(function (r) { roleSk = (r[0] && r[0].roles) || []; sugEx = r[1] || {}; drawSug(); });
  }
  function words(s) {
    return String(s || '').toLowerCase().split(/[^a-z0-9+#]+/).filter(function (w) { return w.length > 1; })
      .map(function (w) { return w.length > 3 ? w.replace(/ies$/, 'y').replace(/s$/, '') : w; });
  }
  // words that name a level or a kind of job title rather than the work: "SEO Specialist" is SEO work, not "specialist" work
  var GENERIC = { and: 1, of: 1, the: 1, for: 1, in: 1, manager: 1, specialist: 1, engineer: 1, analyst: 1, associate: 1, assistant: 1, senior: 1, junior: 1, lead: 1, staff: 1,
    principal: 1, head: 1, director: 1, officer: 1, coordinator: 1, representative: 1, consultant: 1, technician: 1, developer: 1, designer: 1, administrator: 1, intern: 1,
    executive: 1, worker: 1, operator: 1, supervisor: 1, professional: 1, expert: 1 };
  function bestOf(title, items) {        // items [key, name, postings, …]: the share of the name's words found in the title, at least one of them about the work itself
    var t = words(title), best = null;
    if (!t.length) return null;
    items.forEach(function (it) {
      var w = words(it[1]).filter(function (x) { return x !== 'and' && x !== 'of' && x !== 'the' && x !== 'for' && x !== 'in'; });
      var m = w.filter(function (x) { return t.indexOf(x) >= 0; });
      if (!m.length || !m.some(function (x) { return !GENERIC[x]; })) return;
      var sc = m.length / w.length + m.length / 100;
      if (!best || sc > best.sc || (sc === best.sc && (it[2] || 0) > best.w)) best = { key: it[0], name: it[1], w: it[2] || 0, sc: sc, it: it };
    });
    return best;
  }
  function placeholders(l) {             // "from 480 ms to 190 ms", "41%", "$6.8M" -> "from [number] ms to [number] ms", "[number]%", "$[number]M"
    // a number inside a word stays as it is: "A1C", "COVID-19", "H-1B", "401(k)"
    return l.replace(/(^|[^A-Za-z0-9-])([$€£])?\d+(?:[.,]\d+)*(\s?(?:%|[KkMmBb]\b))?(?![A-Za-z0-9(])/g, function (m, pre, cur, unit) { return pre + (cur || '') + '[number]' + (unit || ''); });
  }
  function sugHtml(skillsOnly) {
    if (!roleSk || !sugEx) return '';
    var title = String(data.title || '');
    if (title.replace(/\s/g, '').length < 3) return skillsOnly ? '<p class="note">Type the job you want in the first step: the skills employers ask for in it appear here.</p>' : phrHtml();
    var rs = bestOf(title, roleSk), ex = bestOf(title, Object.keys(sugEx).map(function (k) { return [k, sugEx[k].title || '', 0]; }));
    if (!ex && rs && sugEx[rs.key]) ex = { key: rs.key, name: sugEx[rs.key].title || rs.name };
    if (!rs && !ex) return skillsOnly ? '' : phrHtml();
    var seen = {}, list = [], mineSk = String(data.skills || '').toLowerCase();
    // a skill already in the skills line, or inside one of its items ("SEO" in "technical SEO"), is not offered again
    var haveSk = function (k) { try { return new RegExp('(^|[^a-z0-9+#])' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '($|[^a-z0-9+#])').test(mineSk); } catch (e) { return false; } };
    (rs ? rs.it[3].map(function (x) { return x[0]; }) : []).concat(ex && sugEx[ex.key].skills ? String(sugEx[ex.key].skills).split(/,(?!\d{3}\b)/) : []).forEach(function (x) {
      x = String(x).trim(); var k = x.toLowerCase();
      if (x && !seen[k] && !haveSk(k)) { seen[k] = 1; list.push(x); }
    });
    var low = function (n) { return String(n).replace(/\b([A-Z])([a-z]+)\b/g, function (m) { return m.toLowerCase(); }); };      // "SEO Manager" -> "SEO manager"
    var share = {};
    if (rs) rs.it[3].forEach(function (x) { var pc = Math.round(100 * x[1] / Math.max(1, rs.w)); if (pc >= 1 && pc <= 100) share[String(x[0]).toLowerCase()] = pc; });
    var ch = chips(list.slice(0, 12), share), out = '';
    if (ch && skillsOnly) out += '<p><b>Skills employers ask for in ' + esc(low(rs ? rs.name : ex.name)) + ' jobs</b>'
      + (rs ? ' <span class="note">(the % is the share of ' + Number(rs.w).toLocaleString('en-US') + ' open postings that ask for it)</span>' : '') + '. Add the ones you have:</p><p class="rbc-add">' + ch + '</p>';
    if (!skillsOnly) out += phrHtml();
    return out;
  }
  /* Ready lines (strategy item 11, 23 Dec 2026). Resume.io, Kickresume and Zety put pre-written phrases beside the job box; ours are the
     lines of all our resume examples: the work asked for first, then the nearest kinds of work in its field, and a search box for any
     other job or a word of the work ("budget"). Each number is a small box to fill in, so no line goes in with a number that is not yours. */
  var phq = null, phTo = 0, phTimer;
  // "to" (23 Dec 2026): "attention to detail" and "ability to" were the work of the "Chief of Staff to the CEO"
  var STOPW = { and: 1, of: 1, the: 1, for: 1, 'in': 1, to: 1 }, QUALW = { registered: 1, certified: 1, licensed: 1, chief: 1, general: 1, 'public': 1 };      // "Registered" alone does not make two kinds of work near
  function rolesFor(q) {
    var t = words(q), out = [];
    if (!t.length || !sugEx) return out;
    Object.keys(sugEx).forEach(function (k) {
      var w = words(sugEx[k].title || k).filter(function (x) { return !STOPW[x]; });
      var m = w.filter(function (x) { return t.indexOf(x) >= 0; });
      if (!m.length || !m.some(function (x) { return !GENERIC[x] && !QUALW[x]; })) return;
      out.push({ key: k, sc: m.length / w.length + m.length / 100 + (m.length >= t.length ? 0.5 : 0), all: m.length >= t.length });
    });
    return out.sort(function (a, b) { return b.sc - a.sc; });
  }
  /* The lines of a page of /resume-words/ (data/word-lines/<slug>.json, 23 Dec 2026): [lines that open with a verb, lines that describe
     the person], or null while they are on the way; the list is drawn again when they come. */
  var RWL = {}, phWait = false;
  function wordLines(slug) {
    if (RWL[slug] || !window.fetch) return RWL[slug] || [[], []];
    if (RWL[slug] !== null) {
      RWL[slug] = null;
      fetch(H.base + '/data/word-lines/' + slug + '.json').then(function (r) { return r.ok ? r.json() : [[], []]; }).catch(function () { return [[], []]; }).then(function (d) {
        RWL[slug] = d && d.length ? d : [[], []]; var pl = $('rb-phlist'); if (pl) pl.innerHTML = phList();
      });
    }
    return null;
  }
  // a verb with a literal sense beside the one the word pages mean (the patterns of resume_words.LITERAL): "Trained a ranking model" is not
  // "trained" people and "Drove 120,000 miles" not "drove" a project, unless the word's group is the literal one ("Ran a machine or a vehicle")
  var LIT = { drove: /\b(miles?|trucks?|vans?|bus(es)?|vehicles?|cars?|excavators?|forklifts?|routes?|deliver(y|ies)|passengers?|tractors?|ambulances?|loads?|driv\w*)\b/i,
    trained: /\b(models?|classifiers?|neural|networks?|embeddings?|llms?|parameters?|datasets?)\b/i };
  // the examples whose own text uses the word ("cook", "cooks", "cooking" for "cooked"), or null when none does or the word gives no form
  var usesMemo = {};
  function examplesUsing(rw) {
    if (usesMemo[rw[0]] !== undefined) return usesMemo[rw[0]];
    var fs = (rw[4] || []).map(function (f) { return String(f).toLowerCase().replace(/[^a-z-]/g, ''); }).filter(Boolean), out = null;
    if (fs.length) {
      var rx = new RegExp('(^|[^a-z-])(' + fs.join('|') + ')(s|es|d|ed|ing|er|ers|r|rs|ment|ments)?(?![a-z-])');
      Object.keys(sugEx).forEach(function (k) {
        var d = sugEx[k], txt = (String(d.title || '') + '\n' + (d.exp || []).map(function (j) { return j.text || ''; }).join('\n')).toLowerCase();
        if (rx.test(txt)) { out = out || {}; out[k] = 1; }
      });
    }
    return (usesMemo[rw[0]] = out);
  }
  function exLines(k, mine) {
    var out = [];
    ((sugEx[k] && sugEx[k].exp) || []).forEach(function (j) {
      String(j.text || '').split('\n').forEach(function (l) { l = placeholders(l.trim()); if (l && !mine[l] && out.indexOf(l) < 0) out.push(l); });
    });
    return out;
  }
  function phGroups(q) {
    var mine = {}, seen = {}, groups = [];
    data.exp.forEach(function (x) { String(x.text || '').split('\n').forEach(function (l) { mine[placeholders(l.trim())] = 1; }); });
    var take = function (k, n, sub) {
      var ls = exLines(k, mine).filter(function (l) { return !seen[l]; }).slice(0, n);
      ls.forEach(function (l) { seen[l] = 1; });
      if (ls.length) groups.push({ key: k, name: sugEx[k].title || k, lines: ls, sub: sub });
    };
    // 23 Dec 2026: a word of /resume-words/ is searched as that word before any job of a like name: "go-getter" gave the Go Developer's
    // lines, "customer-focused" the Customer Support Manager's. A job whose name is the whole word ("patient") comes after its lines.
    var ql = String(q).trim().toLowerCase();
    if (!RW) needWords();
    var rw = RW ? RW.filter(function (x) { return x[1].toLowerCase() === ql || x[0] === ql.replace(/\s+/g, '-'); })[0] : null;
    phWait = !RW;
    if (!RW && wq && ql === wq.toLowerCase()) return groups;          // ?w= from a word page: its word, not a job of a like name, once the words are here
    var r = rolesFor(q);
    if (r.length && !rw) {
      var top = r[0].key, f = sugEx[top].f, near = [], tt = String(sugEx[top].title || '').toLowerCase();
      var other = function (k) { return k !== top && near.indexOf(k) < 0 && String(sugEx[k].title || '').toLowerCase() !== tt; };      // two examples can share a title
      take(top, 5);
      r.slice(1).forEach(function (x) { if (near.length < 2 && other(x.key) && (!f || sugEx[x.key].f === f)) near.push(x.key); });
      if (f) Object.keys(sugEx).forEach(function (k) { if (near.length < 2 && other(k) && sugEx[k].f === f) near.push(k); });
      near.forEach(function (k) { take(k, 3); });
    } else {
      // no job of that name: the lines that hold every word asked for ("budget", "patient"). A word of /resume-words/ gets the lines of
      // its own page first (one for each meaning, 23 Dec 2026: a trait such as "honest" found nothing, and "cooked" got a database
      // test and field insights from lines that merely open with "tested" or "fed"), then the lines of our examples that open with its
      // other words, only from examples of the kinds of work that use the word. A weak opener ("responsible for", "helped") gets no line
      // that opens with it; a word its page calls strong ("delivered", kind "s") gets those lines first; a trait ("t") gets the lines that
      // show it and summary lines, and then a job with the word in its name ("Patient Care Technician"), if there is one.
      var kind = rw ? rw[3] || '' : '', t = words(q).filter(function (x) { return x.length > 2 && !STOPW[x]; }), hits = [], hits2 = [], alts = {}, per = {};
      var own = rw ? wordLines(rw[0]) : null, st = rw && kind !== 't' ? examplesUsing(rw) : null, w1 = rw ? rw[1] : '';
      if (rw && !own) phWait = true;
      if (rw && kind !== 't') rw[2].forEach(function (g) { g[1].forEach(function (w) { alts[String(w).toLowerCase()] = g[0]; }); });
      var opens = function (l) { return l.toLowerCase().indexOf(ql + ' ') === 0; };
      // a trait gets no "Lines with “patient”": in our examples the word, whole or in a compound, is almost always about something else
      // ("patient satisfaction", "qualified deals", "skilled nursing", "staff-driven rides", 23 Dec 2026), so its page's lines stand alone
      Object.keys(sugEx).some(function (k) {
        exLines(k, mine).forEach(function (l) {
          if (seen[l]) return;
          var op = (l.split(/\s+/)[0] || '').toLowerCase();
          if (rw && hits2.length < 8 && alts[op] && (per[op] || 0) < 2 && (!st || st[k]) && !(LIT[op] && LIT[op].test(l) && !LIT[op].test(alts[op]))) { per[op] = (per[op] || 0) + 1; seen[l] = 1; hits2.push(l); return; }       // two lines a word, so eight lines show several words
          var lw = words(l); if (t.length && kind !== 't' && hits.length < 8 && !(rw && !kind && opens(l)) && t.every(function (x) { return lw.indexOf(x) >= 0; })) { seen[l] = 1; hits.push(l); }
        });
        return hits.length >= 8 && (!rw || hits2.length >= 8);
      });
      var mineLines = function (ls) { return (ls || []).map(placeholders).filter(function (l) { if (mine[l] || seen[l]) return false; seen[l] = 1; return true; }); };
      var page = H.base + '/resume-words/' + (rw ? rw[0] : '') + '/', other_ = kind === 's' ? 'another word for “' + w1 + '”' : 'a stronger word than “' + w1 + '”';
      var add = function (g) { if (g.lines.length) groups.push(g); };
      if (kind === 's') add({ key: '', name: 'Lines with “' + String(q).trim() + '”', lines: hits.filter(opens).concat(hits.filter(function (l) { return !opens(l); })) });
      if (own && kind === 't') {          // a trait: the lines that prove it under a job, the lines that describe the person in the summary
        add({ key: '', href: page, name: 'Lines that show “' + w1 + '” instead of saying it', sub: 'from our page of words instead of “' + w1 + '”', lines: mineLines(own[0]) });
        add({ key: '', href: page, name: 'Summary lines that show “' + w1 + '”', sub: 'for the Summary step, not a job', sum: 1, lines: mineLines(own[1]) });
      } else if (own) add({ key: '', href: page, name: 'Lines that open with ' + other_, sub: 'from our page of words instead of “' + w1 + '”', lines: mineLines(own[0].concat(own[1])) });
      add({ key: '', name: 'More lines from our examples that open with ' + other_, lines: hits2 });
      if (kind !== 's') add({ key: '', name: 'Lines with “' + String(q).trim() + '”', lines: hits.slice(0, rw ? 4 : 8) });
      if (rw && r.length && r[0].all) take(r[0].key, 5, 'a job with this word in its name');
    }
    return groups;
  }
  var NUMBOX = '<input class="rb-phn" type="text" inputmode="decimal" size="3" placeholder="#" aria-label="Your number">';
  function phList() {
    var q = phq == null ? String(data.title || '') : phq, short = q.replace(/\s/g, '').length < 2, gs = short || !sugEx ? [] : phGroups(q);
    if (!gs.length) return '<p class="note">' + (short ? 'Type a job, for example “Data Analyst”, or a word of the work, such as “budget”.'
      : phWait ? 'Finding ready lines for “' + esc(q) + '”…'
      : 'No ready lines for “' + esc(q) + '”. Try the usual name of the job, for example “Registered Nurse”, or one word of the work.') + '</p>';
    return gs.map(function (g, gi) {
      return '<div class="rb-phg"><p class="rb-phgh">' + (g.key ? '<a href="' + H.base + '/resume/examples/' + g.key + '/">' + esc(g.name) + '</a>' + (g.sub ? ' <span>· ' + esc(g.sub) + '</span>' : gi ? ' <span>· a near kind of work</span>' : '')
          : g.href ? '<a href="' + g.href + '">' + esc(g.name) + '</a>' + (g.sub ? ' <span>· ' + esc(g.sub) + '</span>' : '') : esc(g.name)) + '</p><ul class="rb-phl">'
        + g.lines.map(function (l) { return '<li data-ph="' + esc(l) + '"' + (g.sum ? ' data-phsum="1"' : '') + '><span>' + l.split('[number]').map(esc).join(NUMBOX) + '</span><button type="button" class="chipbtn" data-phadd="1">' + (g.sum ? '+ Add to summary' : '+ Add') + '</button></li>'; }).join('') + '</ul></div>';
    }).join('');
  }
  function phName(x, i) { return (x.role || 'Job ' + (i + 1)) + (x.org ? ' · ' + x.org : ''); }
  function phrHtml() {
    var q = phq == null ? String(data.title || '') : phq;
    if (phTo >= data.exp.length) phTo = 0;
    var opts = data.exp.map(function (x, i) { return '<option value="' + i + '"' + (i === phTo ? ' selected' : '') + '>' + esc(phName(x, i)) + '</option>'; }).join('');
    return '<div class="rb-phr"><p class="rb-phh"><b>Ready lines</b><span>From our ' + Object.keys(sugEx || {}).length + ' resume examples. Put your own number in each # box, then add the line.</span></p>'
      + '<p class="rb-phq"><label><span>Job or word</span><input id="rb-phq" type="search" autocomplete="off" value="' + esc(q) + '" placeholder="For example: nurse, budget"></label>'
      + (data.exp.length > 1 ? '<label><span>Add to</span><select id="rb-phto">' + opts + '</select></label>' : '') + '</p>'
      + '<div id="rb-phlist">' + phList() + '</div>' + (sugMsg ? '<p class="note" role="status"><b>' + sugMsg + '</b></p>' : '') + '</div>';
  }
  /* A line that opens with a word of /resume-words/ ("Managed", "Responsible for") gets that page's stronger words, one for each meaning,
     right under the job box; one click puts the word in place of the opener (strategy item 11, 23 Dec 2026). */
  var RW = null, rwAsked = false, lastTa = null, vtimer;
  function needWords() {
    if (rwAsked || !window.fetch) return;
    rwAsked = true;
    fetch(H.base + '/data/resume-words.json').then(function (r) { return r.ok ? r.json() : []; }).then(function (d) {
      RW = (d || []).sort(function (a, b) { return b[1].length - a[1].length; });        // the longest opener first: "worked closely with" before "worked with"
      if (lastTa) vsw(lastTa);
      var pl = $('rb-phlist'); if (pl && phq) pl.innerHTML = phList();          // a word search waiting for the list of stronger words
    }).catch(function () { RW = []; var pl = $('rb-phlist'); if (pl && phq) pl.innerHTML = phList(); });
  }
  function vsw(ta) {
    var blk = ta.closest('.rblock'); if (!blk) return;
    var box = blk.querySelector('.rb-vsw');
    if (!box) { box = document.createElement('div'); box.className = 'rb-vsw no-print'; box.hidden = true; ta.parentNode.insertBefore(box, ta.nextSibling); }
    if (!RW) { needWords(); return; }
    var v = ta.value, at = ta.selectionStart == null ? 0 : ta.selectionStart, li = v.slice(0, at).split('\n').length - 1, line = v.split('\n')[li] || '';
    var low = line.replace(/^[\s•*–-]+/, '').toLowerCase(), hit = null;
    for (var i = 0; i < RW.length && !hit; i++) { var w = String(RW[i][1]).toLowerCase(); if (RW[i][3] !== 't' && low.indexOf(w) === 0 && !/[a-z]/.test(low.charAt(w.length))) hit = RW[i]; }      // a trait ("t") opens no job line
    if (!hit) { box.hidden = true; return; }
    box.setAttribute('data-li', li); box.setAttribute('data-w', hit[1]);
    box.innerHTML = '<span>Instead of “' + esc(hit[1]) + '”:</span>' + hit[2].map(function (g) {
      return '<button type="button" class="chipbtn" data-vsw="' + esc(g[1][0]) + '" title="' + esc(g[0] + ': ' + g[1].join(', ')) + '">' + esc(g[1][0]) + '</button>';
    }).join('') + '<a href="' + H.base + '/resume-words/' + hit[0] + '/" target="_blank" rel="noopener">All the words for “' + esc(hit[1]) + '”</a>';
    box.hidden = false;
  }
  ['focusin', 'click', 'keyup'].forEach(function (en) {
    root.addEventListener(en, function (ev) {
      var t = ev.target;
      if (t.tagName === 'TEXTAREA' && t.getAttribute('data-f') === 'text' && t.closest('.rblock[data-list="exp"],.rblock[data-list="proj"]')) { lastTa = t; vsw(t); }
    });
  });
  function swapWord(b) {
    var bx = b.closest('.rb-vsw'), blk = b.closest('.rblock'), ta = blk && blk.querySelector('textarea[data-f="text"]');
    if (!ta || !bx) return;
    var ls = ta.value.split('\n'), i = +bx.getAttribute('data-li'), old = bx.getAttribute('data-w') || '', l = ls[i] || '', pre = (l.match(/^[\s•*–-]*/) || [''])[0], nw = b.getAttribute('data-vsw');
    if (l.slice(pre.length).toLowerCase().indexOf(old.toLowerCase()) !== 0) return;
    if (/^[A-Z]/.test(l.slice(pre.length))) nw = nw.charAt(0).toUpperCase() + nw.slice(1);
    ls[i] = pre + nw + l.slice(pre.length + old.length);
    ta.value = ls.join('\n');
    var it = data[blk.getAttribute('data-list')][+blk.getAttribute('data-i')]; if (it) it.text = ta.value;
    var hb = blk.querySelector('.rbh-box'); if (hb) hb.innerHTML = hintsHtml(ta.value);
    bx.hidden = true; save(); drawPreview();
  }
  /* "Save this resume to My jobs" (27 Nov 2026): My jobs keeps up to five resumes (hrn_resumes, written by site.js cvSave), and the
     "Fits you" marks on every job list count the skills of the primary one. The resume keeps one place there however often it is saved. */
  function myJobsBox() {
    if (!H.cvSave || !H.cvSkillsOf) return '';
    return '<p class="note rb-myj"><button class="btn ghost sm" type="button" id="rb-myjobs">Save this resume to My jobs</button> '
      + '<span id="rb-myjobs-n">Its skills then count in the “Fits you” marks on job lists. Kept in this browser.</span></p>';
  }
  /* The resume database (opt-in): shown only once the API says it is on. The tick, with the consent line word for word, is on the
     account page (#talent); nothing leaves this browser before it. */
  var talentOn = false;
  function talentBox() {
    return '<div class="note rb-talent" id="rb-talent"' + (talentOn ? '' : ' hidden') + '><p><b>Let employers find your resume.</b> ' + (document.documentElement.getAttribute('data-free') === '1' ? 'Employer search of the resume database opens later; you can be in it from the first day. ' : 'Companies with a proved account search the resume database. ')
      + 'Your name and contact details stay hidden until you accept an employer’s request, and you can pause or delete it any time.</p>'
      + '<p><a class="btn ghost sm" href="' + esc(((window.HRN && window.HRN.base) || '') + '/account/#talent') + '">Let employers find my resume</a> '
      + '<span>Nothing leaves this browser until you tick the box there.</span></p></div>';
  }
  try {
    fetch(((window.HRN && window.HRN.api) || location.origin) + '/api/public/products').then(function (r) { return r.ok ? r.json() : {}; }).then(function (p) {
      if (!p || p.talent !== 'on') return;
      talentOn = true; var el = $('rb-talent'); if (el) el.hidden = false;
    }, function () {});
  } catch (e) {}
  function drawSug() { var a = $('rb-tsug'), b = $('rb-ssug'); if (a) a.innerHTML = sugHtml(false); if (b) b.innerHTML = sugHtml(true); }
  function addSum(l) {                   // a summary line of a word page goes to the summary, not under a job (23 Dec 2026)
    data.summary = (String(data.summary || '').replace(/\s+$/, '') + ' ' + dot(l)).trim();
    sugMsg = 'Added to your summary (the Summary step). Change any [number] left in it to your own.';
    save(); drawForm(); drawPreview(); sugMsg = '';
  }
  function addLine(l, at) {
    if (!data.exp.length) data.exp.push(emptyOf('exp'));
    var j = data.exp[Math.min(at || 0, data.exp.length - 1)]; j.text = (String(j.text || '').replace(/\s+$/, '') + '\n' + l).replace(/^\n/, '');
    sugMsg = 'Added to ' + (j.role ? '“' + esc(j.role) + (j.org ? ', ' + esc(j.org) : '') + '”' : 'your first job') + ' above. Change any [number] left in it to your own.';
    save(); drawForm(); drawPreview(); sugMsg = '';
  }
  var aiAsks = [];
  var aiLine = function (text) {
    if (String(text).replace(/\s+/g, ' ').trim().length < 60) return '';
    var cv = cutText(text, 2400), post = cutText(jd, 1600), T = window.HRNT, toneName = (T.TONES.filter(function (x) { return x[0] === tone; })[0] || [0, 'Plain'])[1];
    var asks = [
      ['Rewrite my bullet points', 'Rewrite the bullet points of my resume below. Start each with a strong past-tense verb, keep one result per line, and add a number where my text gives one. Do not invent facts, numbers or employers: where a number is missing, write [number] for me to fill in.\n\nMY RESUME:\n' + cv],
      ['Write my summary' + (tone !== 'plain' ? ' (' + toneName.toLowerCase() + ')' : ''), T.summaryAsk(cv, tone, '')]];
    if (jd) asks.push(['Tailor it to the target job', 'Compare my resume with the job posting below. List the skills and words of the posting my resume is missing, then rewrite my summary and my bullet points to match the posting, using only experience that is in my resume.\n\nJOB POSTING:\n' + post + '\n\nMY RESUME:\n' + cv],
                      ['Write the cover letter', 'Write a short cover letter (under 250 words) for the job posting below, from my resume. Lead with two results from my experience that match the posting. Do not invent anything.\n\nJOB POSTING:\n' + post + '\n\nMY RESUME:\n' + cv],
                      ['Practice the interview', 'Interview me for the job posting below, one question at a time, using my resume. After each answer, tell me what was strong and what to add.\n\nJOB POSTING:\n' + post + '\n\nMY RESUME:\n' + cv]);
    var go = [['ChatGPT', 'https://chatgpt.com/'], ['Claude', 'https://claude.ai/new'], ['Perplexity', 'https://www.perplexity.ai/']];
    aiAsks = asks;                                                     // the request is copied, not put in the address: a resume does not belong in browser history
    return '<div class="rbc-ai"><p class="rbc-h"><b>AI help</b> with your own ChatGPT, Claude or Perplexity</p>'
      + '<p class="note">Each link copies a ready request with your resume' + (jd ? ' and the target job' : '') + ' and opens that assistant: paste it there (Ctrl+V or ⌘V). Nothing leaves this page until you paste it. Check every line it writes.</p><ul class="rbc-asks">'
      + asks.map(function (a, i) { return '<li><b>' + esc(a[0]) + '</b>' + go.map(function (g) { return '<a href="' + g[1] + '" target="_blank" rel="nofollow noopener" data-ask="' + i + '">' + g[0] + '</a>'; }).join('') + '</li>'; }).join('')
      + '</ul><p class="note" id="rb-ai-done" hidden>Copied. Paste it in the assistant’s message box.</p></div>';
  };
  var needPats = function () {
    if (skillPats || !window.HRNT) return;
    fetch(H.base + '/data/skills.json').then(function (r) { return r.json(); }).then(function (p) { skillPats = window.HRNT.compilePats(p); drawCheck(); }).catch(function () {});
  };
  if (chk) {
    var ptimer; drawPreview0 = drawPreview;
    drawPreview = function () { drawPreview0(); drawTabs(); clearTimeout(ptimer); ptimer = setTimeout(drawCheck, 500); };      // any change to the resume (typing, an example, a skill added) updates the score
    var start = function () { if (!window.HRNT) return setTimeout(start, 150); needPats(); drawCheck(); };
    start();
    root.addEventListener('input', function (ev) {
      if (ev.target.id === 'rb-jd') { jd = ev.target.value; H.set('hrn_rb_target', jd); jdTitle = ''; }
      clearTimeout(ctimer);
      ctimer = setTimeout(function () {
        var keep = document.activeElement && document.activeElement.id === 'rb-jd';
        if (keep) return;                                  // do not redraw under the cursor; the result updates when the box loses focus
        drawCheck();
      }, 700);
    });
    root.addEventListener('focusout', function (ev) { if (ev.target.id === 'rb-jd') drawCheck(); });
    root.addEventListener('click', function (ev) {
      var ai = ev.target.getAttribute && ev.target.getAttribute('data-ask');
      if (ai != null && aiAsks[+ai]) {                      // copy first; the link itself then opens the assistant in a new tab
        var done = $('rb-ai-done');
        copyText(aiAsks[+ai][1], function () { if (done) done.hidden = false; });
        return;
      }
      var al = ev.target.getAttribute && ev.target.getAttribute('data-addlic');
      if (al) { addLic(al); return; }
      if (ev.target.getAttribute && ev.target.getAttribute('data-showcert')) { showCert(); save(); drawForm(); drawPreview(); drawCheck(); return; }
      var skip = ev.target.getAttribute && ev.target.getAttribute('data-skipskill');
      if (skip) { var sk = skipped(); if (sk.indexOf(skip) < 0) sk.push(skip); H.set('hrn_rb_skip', sk.slice(-200)); drawCheck(); return; }
      var af = ev.target.getAttribute && ev.target.getAttribute('data-askedfirst');
      if (af) {
        var na = af === 'go' && window.HRNT.askedFirst && window.HRNT.askedFirst(data.skills, jd, skillPats), was = data.skills;
        if (na) { data.skills = na.line; skBefore = { was: was, now: na.line, id: SET.cur, jd: jd }; } else if (af === 'back' && skBefore && skBefore.now === data.skills) { data.skills = skBefore.was; skBefore = null; }
        save(); drawForm(); drawPreview(); drawCheck(); return;
      }
      var add = ev.target.getAttribute && ev.target.getAttribute('data-addskill');
      if (add) {
        var list = String(data.skills || '').split(/,(?!\d{3}\b)/).map(function (s) { return s.trim(); }).filter(Boolean);
        if (list.indexOf(add) < 0) list.push(add);
        data.skills = list.join(', '); save(); drawForm(); drawPreview(); drawCheck();
      } else if (ev.target.id === 'rb-jd-clear') { jd = ''; jdTitle = ''; H.set('hrn_rb_target', ''); drawCheck(); }
    });
    var slug = ((location.search + location.hash).match(/[?&#]job=([a-z0-9-]{3,160})/) || [])[1];      // #job=<slug> (until 24 Dec 2026 ?job=): the posting from its page on this site
    if (slug && window.fetch && window.DOMParser) {
      fetch(H.base + '/job/' + slug + '/').then(function (r) { return r.ok ? r.text() : ''; }).then(function (page) {
        if (!page) return;
        var doc = new DOMParser().parseFromString(page, 'text/html'), d = doc.querySelector('.prose.desc') || doc.querySelector('.prose'), h1 = doc.querySelector('h1');
        if (!d) return;
        var blocks = [].map.call(d.querySelectorAll('h2,h3,h4,p,li'), function (x) { return x.textContent.trim(); }).filter(Boolean);
        jd = blocks.length ? blocks.join('\n') : d.textContent.trim(); jdTitle = h1 ? h1.textContent.trim() : '';
        var co = doc.querySelector('.jhead .js a'); H.set('hrn_rb_target', jd); drawCheck(); aimAt(jdTitle, slug, co ? co.textContent.trim() : '');
      }).catch(function () {});
    }
  }

  /* What the open jobs ask for: the skills this resume names, each with the number of open jobs that ask for it, and how many
     jobs ask for at least three of them. Counted in the browser from the same index the search uses. */
  var demand = document.getElementById('rb-demand'), pats = null, timer;
  /* Skill GPS: the one skill to add that would bring the most open jobs within reach (jobs that ask for all but one of the
     resume's skills, plus this one), with the pay those jobs advertise at the top of their range. Counted in the browser. */
  function nextSkills(gain, gainPay, nf, need) {
    var best = Object.keys(gain).sort(function (a, b) { return gain[b] - gain[a]; }).slice(0, 4);
    if (!best.length || gain[best[0]] < 5) return '';
    var med = function (a) { if (!a || a.length < 10) return ''; a = a.slice().sort(function (x, y) { return x - y; }); return ' · up to $' + Math.round(a[Math.floor(a.length / 2)] / 1000) + 'K at the median'; };
    return '<div class="rbd-next"><p class="rbd-h"><b>Skill GPS</b> the one skill to add next</p><ol>' + best.map(function (t) {
      return '<li><a href="' + H.base + '/jobs/?skills=' + encodeURIComponent(t) + '">' + H.esc(t) + '</a>: <b>+' + nf(gain[t]) + '</b> open jobs would ask for ' + (need === 1 ? 'a skill' : need + ' of the skills') + ' in this resume' + med(gainPay[t]) + '</li>';
    }).join('') + '</ol><p class="note">Counted now from every open job: the jobs that ask for all but one of your skills, plus this one. Learn it only if it fits the work you want.</p></div>';
  }
  // the count waits for a press on every device: it reads the list of every open job (about 32 MB). On a computer it used to start by
  // itself after 20 typed characters and froze the page while the person typed (resume teardown, 22 Dec 2026)
  var demandOk = false, sdem = null;
  if (demand) demand.addEventListener('click', function (ev) { if (ev.target && ev.target.id === 'rbd-go') { demandOk = true; drawDemand(); } });
  function drawDemand() {
    if (!demand || !H.load) return;
    var text = [data.title, data.summary, data.skills].concat(data.exp.map(function (x) { return x.role + ' ' + x.text; }), data.proj.map(function (x) { return x.name + ' ' + x.text; })).join('\n');
    if (text.replace(/\s/g, '').length < 20) { demand.innerHTML = ''; return; }
    (pats ? Promise.resolve(pats) : fetch(H.base + '/data/skills.json').then(function (r) { return r.json(); }).then(function (p) { pats = p; return p; })).then(function (p) {
      var mine = []; p.forEach(function (x) { try { if (new RegExp(x[1], 'i').test(text)) mine.push(x[0]); } catch (e) {} });
      if (!mine.length) { demand.innerHTML = '<p class="note">No skill that employers name in postings was found in this resume yet. Write the tools and methods you use by their names.</p>'; return; }
      if (!demandOk) {
        // each skill's own count comes from a small file the build writes (data/skill-demand.json), shown at once; the jobs that ask for
        // several of them together, and the one skill to add, still need the whole list, so they wait for the press
        var ask_ = '<p class="note">' + (mine.length > 1 ? 'How many open jobs ask for several of these skills together, and which one skill would add the most: ' : 'Which one skill would add the most jobs: ') +
          'counted from every open job, which means downloading the whole list (about 32 MB, once). <button class="btn sm" type="button" id="rbd-go">Count them</button></p>';
        return (sdem ? Promise.resolve(sdem) : fetch(H.base + '/data/skill-demand.json').then(function (r) { if (!r.ok) throw new Error('demand'); return r.json(); }).then(function (d) { sdem = d; return d; }))
          .then(function (d) {
            var nf_ = function (x) { return Number(x).toLocaleString('en-US'); };
            var top_ = mine.filter(function (t) { return d[t]; }).sort(function (a, b) { return d[b] - d[a]; }).slice(0, 8);
            if (!top_.length) { demand.innerHTML = ask_; return; }
            var mx_ = d[top_[0]] || 1;
            demand.innerHTML = '<p class="rbd-h"><b>Open jobs that ask for each skill</b> in this resume</p><div class="hbars">' +
              top_.map(function (t) { return '<a href="' + H.base + '/jobs/?skills=' + encodeURIComponent(t) + '"><span class="hn">' + H.esc(t) + '</span><span class="hb"><i style="width:' + Math.max(2, Math.round(100 * d[t] / mx_)) + '%"></i></span><span class="hc">' + nf_(d[t]) + ' jobs</span></a>'; }).join('') + '</div>' + ask_;
          }).catch(function () { demand.innerHTML = ask_; });
      }
      return H.load().then(function (all) {
        var per = {}, need = Math.min(3, mine.length), fit = 0, gain = {}, gainPay = {};
        mine.forEach(function (t) { per[t] = 0; });
        all.forEach(function (j) {
          var k = 0; for (var i = 0; i < j[7].length; i++) if (per[j[7][i]] != null) { per[j[7][i]]++; k++; }
          if (k >= need) { fit++; return; }
          if (k === need - 1) j[7].forEach(function (t) { if (per[t] == null) { gain[t] = (gain[t] || 0) + 1; if (j[13]) (gainPay[t] = gainPay[t] || []).push(j[13]); } });   // one more skill would make it fit
        });
        var top = mine.slice().sort(function (a, b) { return per[b] - per[a]; }).slice(0, 8), mx = per[top[0]] || 1, nf = function (x) { return Number(x).toLocaleString('en-US'); };
        demand.innerHTML = '<p class="rbd-h"><b>' + nf(fit) + '</b> open jobs ask for ' + (need === 1 ? 'the skill' : 'at least ' + need + ' of the ' + mine.length + ' skills') + ' in this resume</p><div class="hbars">' +
          top.map(function (t) { return '<a href="' + H.base + '/jobs/?skills=' + encodeURIComponent(t) + '"><span class="hn">' + H.esc(t) + '</span><span class="hb"><i style="width:' + Math.max(2, Math.round(100 * per[t] / mx)) + '%"></i></span><span class="hc">' + nf(per[t]) + ' jobs</span></a>'; }).join('') + '</div>'
          + nextSkills(gain, gainPay, nf, need);
      });
    }).catch(function () {});
  }
  document.getElementById('rb').addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(drawDemand, 900); });
  setTimeout(drawDemand, 600);

  /* The quiet line above the form that says what has just happened: a template taken, an example opened, a job to aim at. One line at a time. */
  function told(html) {
    Array.prototype.forEach.call(document.querySelectorAll('.rb-opened'), function (o) { o.remove(); });
    var form = document.getElementById('rb'), n = document.createElement('div');
    n.className = 'banner ok rb-opened'; n.setAttribute('role', 'status'); n.innerHTML = '<span>' + html + '</span>';
    if (form && form.parentNode) form.parentNode.insertBefore(n, form);
    return n;
  }
  /* "Tailor my resume" on a job page: the line above the form names the job, and an empty resume starts at its title with the nearest example in grey
     (21 Dec 2026: the page opened blank, with the job only in the last panel on the right). */
  // do two job titles name the same kind of work? One word about the work itself in common is enough ("Software Engineer", "Senior Software Engineer (Billing)")
  function sameWork(a, b) {
    var w = words(b || '');
    return words(a || '').some(function (x) { return !GENERIC[x] && w.indexOf(x) >= 0; });
  }
  /* 23 Dec 2026: a resume written for one job stayed in the form when "Tailor my resume" was pressed on another ("Junior Analyst" under a Senior
     Software Engineer posting), and it could be sent as it was. The line above the form says so and offers a copy, or the resume of the list that
     names this work; nothing changes until a button is pressed, and the first resume keeps its words either way. */
  function otherWork(title, link, at) {
    var has = data.title || (data.exp.filter(function (x) { return x.role; })[0] || {}).role || '';
    if (!has || sameWork(title, has)) return false;
    var fits = SET.items.filter(function (it) { return it.id !== SET.cur && !it.far && it.data && sameWork(title, it.data.title); })[0];
    var n = told('This job is for ' + link + (at ? ' at ' + esc(at) : '') + '. Your resume says <b>' + esc(has) + '</b>.</span><span class="rb-other">'
      + (fits ? '<button class="btn ghost sm" type="button" data-other="open">Open “' + esc(cutText(labelOf(fits), 40)) + '”</button>' : '')
      + '<button class="btn ghost sm" type="button" data-other="copy">Make a copy for this job</button><button class="linkbtn" type="button" data-other="keep">Keep this version</button>');
    n.classList.add('rb-ask');
    n.addEventListener('click', function (ev) {
      var b = ev.target.closest && ev.target.closest('[data-other]'); if (!b) return;
      var what = b.getAttribute('data-other'), post = jd, name = cutText(title + (at ? ', ' + at : ''), 70);
      if (what === 'copy') {
        if (!addResume(copy(data), name, post)) return;
        jdTitle = title; redraw();
        told('You are editing a copy named <b>' + esc(name) + '</b>. The first resume is unchanged, in the list above the form. Check the job title and the summary first.');
      } else if (what === 'open') {
        openItem(fits.id); setJd(post); jdTitle = title; redraw();
        told('For this job: ' + link + (at ? ' at ' + esc(at) : '') + '. Its match with this resume is under “Target job”.');
      } else told('For this job: ' + link + (at ? ' at ' + esc(at) : '') + '. Its match with your resume is under “Target job”.');
    });
    return true;
  }
  function aimAt(title, slug, at) {
    if (!title) return;
    var mine = hasContent(data);
    if (mine && otherWork(title, '<a href="' + H.base + '/job/' + slug + '/"><b>' + esc(title) + '</b></a>', at)) return;
    told('For this job: <a href="' + H.base + '/job/' + slug + '/"><b>' + esc(title) + '</b></a>' + (at ? ' at ' + esc(at) : '') + '. ' + (mine ? 'Its match with your resume is under “Target job”.' : 'Fill in the form or bring in an old resume, and the match shows under “Target job”.'));
    if (mine || data.title) return;
    var t = title.replace(/\s*[(\[|].*$/, '').replace(/\s+[-–—]\s.*$/, '').replace(/,.*$/, '').trim();
    if (t.length < 3 || t.length > 60) t = title.slice(0, 60);
    data.title = t; save(); drawForm(); drawPreview();
    askExample(t).then(function (b) { if (b && !hasContent(data)) { setGhost(b.key, b.ex); drawPreview(); } }).catch(function () {});
  }
  /* An example from /resume/examples/<role>/ opens here: ?example=<role>. A resume that is already in this browser is replaced
     only if the visitor agrees. */
  var exq = ''; try { exq = new URLSearchParams(location.search).get('example') || ''; } catch (e) {}
  /* ?tpl=<id>: "Use this template" on /resume-templates/ opens the builder with that template, keeping whatever is already written. */
  var tq = ''; try { tq = new URLSearchParams(location.search).get('tpl') || ''; } catch (e) {}
  if (TPLS.indexOf(tq) >= 0) {
    data.tpl = tq; save(); applyTpl(); drawPreview(); restyleDesign();
    if (!exq) try { history.replaceState(null, '', location.pathname); } catch (e) {}
    told('Template: <b>' + esc(TPL_NAMES[tq][0]) + '</b>. ' + (hasContent(data) ? 'Your resume is shown in it.' : 'Fill in the form; the page takes its look as you type.')
      + ' Change the template, color or font any time under Design.');
  }
  /* A file dropped anywhere on the builder is read like "Upload my resume". */
  var dragN = 0;
  root.addEventListener('dragenter', function (ev) { if (ev.dataTransfer && [].indexOf.call(ev.dataTransfer.types || [], 'Files') >= 0) { dragN++; root.classList.add('drag'); } });
  root.addEventListener('dragleave', function () { if (--dragN <= 0) { dragN = 0; root.classList.remove('drag'); } });
  root.addEventListener('dragover', function (ev) { if (root.classList.contains('drag')) ev.preventDefault(); });
  root.addEventListener('drop', function (ev) {
    dragN = 0; root.classList.remove('drag');
    var f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (f) { ev.preventDefault(); if (mode !== 'content') setMode('content'); setTab('contact'); readFile(f); }
  });
  /* The first screen (21 Dec 2026, resume_start.py): the job you want, an old resume or a blank page; a sheet beside them that is read
     as an employer's software reads it, and the templates on a shelf. The workbench opens when the visitor starts (html.rb-on; a line in
     the page's head sets it before the first paint for a resume that is already in this browser). */
  var SHARE_KEYS = Object.keys(blank).concat(['tpl', 'col', 'font', 'paper', 'fs', 'lh', 'order', 'hide', 'titles']);
  var b64u = function (u8) { var s = ''; for (var i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768)); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); };
  var unb64u = function (s) { s = s.replace(/-/g, '+').replace(/_/g, '/'); var b = atob(s + '==='.slice(0, (4 - s.length % 4) % 4)), u = new Uint8Array(b.length); for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; };
  var pipe = function (u8, T) { return new Response(new Blob([u8]).stream().pipeThrough(T)).arrayBuffer().then(function (b) { return new Uint8Array(b); }); };
  // the link: the filled fields only, squeezed (deflate) where the browser can, else as they are; "z" or "j" says which. A section hidden
  // under Design is off the page and the files, so it is not in the link either (23 Dec 2026: hidden references went out with their contacts)
  var shareLink = function (d, priv) {
    var o = {}, hid = d.hide || [];
    SHARE_KEYS.forEach(function (k) {
      if (hid.indexOf(k) >= 0 || k === 'hide') return;
      var v = d[k];
      if (Array.isArray(v)) { v = v.filter(function (x) { return typeof x === 'string' ? x : Object.keys(x).some(function (f) { return String(x[f] || '').trim(); }); }); if (v.length) o[k] = v; }
      else if (v != null && v !== '' && !(priv && (k === 'email' || k === 'phone'))) o[k] = v;
    });
    var raw = new TextEncoder().encode(JSON.stringify(o)), url = location.origin + H.base + '/resume/#view=';
    if (!window.CompressionStream) return Promise.resolve(url + 'j' + b64u(raw));
    return pipe(raw, new CompressionStream('deflate-raw')).then(function (z) { return url + 'z' + b64u(z); }, function () { return url + 'j' + b64u(raw); });
  };
  var readShared = function (h) {
    return Promise.resolve().then(function () {
      var kind = h.charAt(0), u8 = unb64u(h.slice(1));
      return kind === 'z' ? pipe(u8, new DecompressionStream('deflate-raw')) : kind === 'j' ? u8 : Promise.reject(new Error('not a resume link'));
    }).then(function (b) { var d = JSON.parse(new TextDecoder().decode(b)); if (!d || typeof d !== 'object' || Array.isArray(d)) throw new Error('not a resume'); return d; });
  };
  var viewBar = function (inner) {
    var bar = $('rb-viewbar'), app = $('rb-app');
    if (!bar) { bar = document.createElement('div'); bar.id = 'rb-viewbar'; bar.className = 'rb-viewbar no-print'; app.parentNode.insertBefore(bar, app); }
    bar.innerHTML = inner;
  };
  var showShared = function (d) {
    ownData = data; data = fill(d); ghost = null;
    document.documentElement.classList.add('rb-on', 'rb-view');
    viewBar('<p><b>' + esc(data.name || 'A resume') + '</b>' + (data.title ? ', ' + esc(data.title) : '') + ': a resume shared with a link</p>'
      + '<p class="note">It is kept only in the link, not on this site: whoever has the link can open it. Nothing here changes your own resumes.</p>'
      + '<p class="rb-viewb"><button class="btn primary" type="button" id="rb-vprint">Download PDF</button><button class="btn ghost" type="button" id="rb-vcopy">Edit a copy</button>'
      + '<a class="btn ghost" href="' + H.base + '/resume/">Make my own resume</a></p>');
    drawPreview(); openBench(true); window.scrollTo(0, 0);
  };
  var copyShared = function () {                        // the shared resume joins this browser's resumes as a new one, and the form opens on it
    var d = data; viewing = false; data = ownData;
    if (!addResume(copy(d), d.name ? d.name + ' (shared)' : 'Shared resume')) { viewing = true; data = d; return; }
    document.documentElement.classList.remove('rb-view'); var bar = $('rb-viewbar'); if (bar) bar.remove();
    history.replaceState(null, '', location.pathname + location.search + '#rb-app');
    drawSet(); setMode('content'); setTab('contact'); redraw(); window.scrollTo(0, 0);
  };
  function openBench(yes) { document.documentElement.classList.toggle('rb-on', yes); if (yes) { paginate(); drawBar(); } }
  var rs = $('rs');
  if (ghostKey) {
    if (ghostKey === 'blank') ghost = PLAIN;
    else (function (k) { exFor(k).then(function (x) { if (x && ghostKey === k && !viewing) { ghost = x; drawPreview(); } }).catch(function () {}); })(ghostKey);
  }
  /* ?w=<word>: "Find lines with this word" on /resume-words/<slug>/ opens Experience with the ready lines that use it. */
  var wq = ''; try { wq = (new URLSearchParams(location.search).get('w') || '').replace(/[^a-z -]/gi, ' ').replace(/-/g, ' ').trim().slice(0, 40); } catch (e) {}
  if (wq) { phq = wq; setTab('experience'); drawSug(); setTimeout(function () { var q_ = $('rb-phq'); if (q_) q_.scrollIntoView({ block: 'center' }); }, 400); }
  openBench(viewing || !rs || hasContent(data) || !!data.title || !!exq || !!wq || TPLS.indexOf(tq) >= 0 || /[?&#]job=/.test(location.search + location.hash) || location.hash === '#rb-app');
  if (ghostKey === 'blank') drawPreview();
  if (viewing) readShared(location.hash.slice(6)).then(showShared, function () {
    viewing = false; document.documentElement.classList.remove('rb-view');
    viewBar('<p><b>This resume link is incomplete.</b></p><p class="note">Part of the address was probably cut off when it was copied. Ask for the link again; below is your own resume.</p>');
    openBench(true);
  });
  // 23 Dec 2026: only a change to a #view= address reloaded, so Back from a shared resume to #rb-app kept the shared sheet, read-only,
  // under the visitor's own address. Leaving a view now reloads too, into their own builder; the skip link (#main) and other anchors to
  // a part of the page do not leave it. "Edit a copy" changes the address with replaceState, which fires no hashchange.
  window.addEventListener('hashchange', function () {
    var h = location.hash;
    if (/^#view=/.test(h) || (viewing && !(h.length > 1 && h !== '#rb-app' && document.getElementById(h.slice(1))))) location.reload();
  });
  if (rs) (function () {
    var paper = $('rs-paper'), row = $('rs-row'), who = null, note = $('rs-note'), jobIn = $('rs-job');
    if (openLost) { note.textContent = 'We couldn’t find that resume in this browser. Start a new one here, or sign in if you saved it to your account.'; note.className = 'bad'; }
    try { who = JSON.parse($('rs-who').textContent); } catch (e) {}
    if (who) who = fill(copy(who));
    var begin = function (focus) {
      openBench(true); if (mode !== 'content') setMode('content'); setTab('contact'); drawForm(); drawPreview(); window.scrollTo(0, 0);
      var f = document.querySelector('#rb-form ' + focus); if (f) f.focus({ preventScroll: true });
    };
    // the list is what the parser found in the text of this sheet; the marks light each part as the line passes it, and its row in the list
    var T = window.HRNT;
    if (who && T && T.parseResume) readRows(T.parseResume(asText(who, true)) || {}).forEach(function (x, i) { var li = $('rs-read').children[i]; if (li) { li.lastChild.textContent = x[1] ? cutText(x[1], 40) : 'not found'; li.classList.toggle('no', !x[1]); } });
    var read = function (still) {
      var sheet = paper.querySelector('.rbs'), rows = $('rs-read').children, at = 3, last = {};
      var line = paper.querySelector('.rs-line'); if (line) line.remove();
      var H0 = paper.getBoundingClientRect();
      Array.prototype.forEach.call(sheet.querySelectorAll('.pv-name,.pv-title,.pv-contact,h3,.pv-h,.pv-top strong,.pv-top span,.pv-tl .pv-when,.pv-tl strong,.pv-tl b,h3+p,.pv-h+p'), function (el) {
        var k = el.className === 'pv-name' ? 0 : el.className === 'pv-title' ? 1 : el.className === 'pv-contact' ? 2 : -1;
        if (el.tagName === 'H3' || el.className === 'pv-h') { at = /^exp/i.test(el.textContent) ? 3 : /^edu/i.test(el.textContent) ? 4 : /^skill/i.test(el.textContent) ? 5 : -1; return; }
        if (k < 0) k = (el.tagName === 'P') === (at === 5) ? at : -1;
        if (k < 0 || !el.textContent.trim()) return;
        var m = document.createElement('mark'), y = (el.getBoundingClientRect().top - H0.top) / (H0.height || 1);
        while (el.firstChild) m.appendChild(el.firstChild);
        el.appendChild(m); m.style.setProperty('--d', (0.4 + 2.2 * y).toFixed(2) + 's'); last[k] = Math.max(last[k] || 0, 0.4 + 2.2 * y);
      });
      Array.prototype.forEach.call(rows, function (li, i) { li.style.setProperty('--d', ((last[i] || 0) + 0.15).toFixed(2) + 's'); });
      if (!still) { line = document.createElement('i'); line.className = 'rs-line'; paper.appendChild(line); }
      rs.classList.remove('go', 'still'); void rs.offsetWidth; rs.classList.add(still ? 'still' : 'go');
    };
    var look = function (t) {
      if (!who) return;
      paper.innerHTML = '<div class="rbs tpl-' + t + '" aria-hidden="true">' + sheetHtml(who, t).replace(/<(\/?)h[23]\b/g, function (m, c) { return '<' + c + 'p'; }).replace(/<p>(Summary|Experience|Projects|Education|Certifications|Skills|Languages|Interests)/g, '<p class="pv-h">$1') + '</div>';
      document.documentElement.classList.remove('rs-wait'); read(true);
      Array.prototype.forEach.call(row.children, function (a) { a.classList.toggle('on', a.getAttribute('data-look') === t); });
    };
    // the look on the shelf is the one the resume starts with, until the visitor has a resume of their own here
    var shown = (row.querySelector('.on') || row.firstChild).getAttribute('data-look');
    if (!H.get('hrn_resume', null)) { data.tpl = shown; applyTpl(); }
    if (who && data.tpl !== shown) look(data.tpl);
    var first = function () { (document.fonts && document.fonts.ready || Promise.resolve()).then(function () { document.documentElement.classList.remove('rs-wait'); read(rs.classList.contains('still')); }); };
    if (window.IntersectionObserver) { var io = new IntersectionObserver(function (es) { if (es.some(function (x) { return x.isIntersecting; })) { io.disconnect(); first(); } }, { threshold: 0.3 }); io.observe(paper); } else first();
    row.addEventListener('click', function (ev) {
      var a = ev.target.closest && ev.target.closest('[data-look]'); if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || !who) return;
      ev.preventDefault(); data.tpl = a.getAttribute('data-look'); save(); applyTpl(); look(data.tpl);
    });
    // the small sheets on the shelf are drawn when the page has nothing better to do
    var minis = function () { if (who) Array.prototype.forEach.call(row.children, function (a) { var t = a.getAttribute('data-look'); a.firstChild.innerHTML = '<div class="rbs tpl-' + t + '" aria-hidden="true">' + sheetHtml(who, t).replace(/<(\/?)h2\b/g, '<$1p') + '</div>'; }); };
    if (window.requestIdleCallback) requestIdleCallback(minis, { timeout: 1200 }); else setTimeout(minis, 300);
    jobIn.addEventListener('focus', function () { if (!$('rs-jobs').options.length) exList().then(function (all) { $('rs-jobs').innerHTML = Object.keys(all).map(function (k) { return '<option value="' + esc(all[k].title || k) + '">'; }).join(''); }).catch(function () {}); });
    $('rs-ask').addEventListener('submit', function (ev) {
      ev.preventDefault();
      var t = jobIn.value.replace(/\s+/g, ' ').trim();
      if (!t) { note.textContent = 'Type the job first, or start with a blank page.'; note.className = 'bad'; jobIn.focus(); return; }
      data.title = t.charAt(0).toUpperCase() + t.slice(1); save();
      askExample(t, lvOf()).catch(function () { return null; }).then(function (b) { setGhost(b ? b.key : 'blank', b ? b.ex : PLAIN); begin('[data-k="name"]'); });
    });
    // how far along: the answer picked, or the one the typed words give ("new grad RN", "senior accountant") until the visitor picks one
    var lvs = document.querySelectorAll('input[name="rs-lv"]'), lvSaid = false;
    var lvOf = function () { var v = ''; Array.prototype.forEach.call(lvs, function (r) { if (r.checked) v = r.value; }); return v; };
    Array.prototype.forEach.call(lvs, function (r) { r.addEventListener('change', function () { lvSaid = true; }); });
    jobIn.addEventListener('input', function () { if (lvSaid || !H.jobAsk) return; var l = H.jobAsk(jobIn.value).lv; Array.prototype.forEach.call(lvs, function (r) { r.checked = r.value === l; }); });
    $('rs-blank').addEventListener('click', function () { setGhost('blank', PLAIN); begin('[data-k="title"]'); });
    $('rs-text').addEventListener('click', function () { pasteOpen = true; begin('#rb-pastetext'); });
    $('rs-file').addEventListener('change', function () { var f = this.files && this.files[0]; if (f) { begin('[data-k="name"]'); readFile(f); } });
    // a file dropped on the first screen starts the same way
    rs.addEventListener('dragover', function (ev) { if (ev.dataTransfer && [].indexOf.call(ev.dataTransfer.types || [], 'Files') >= 0) { ev.preventDefault(); rs.classList.add('drag'); } });
    rs.addEventListener('dragleave', function (ev) { if (!rs.contains(ev.relatedTarget)) rs.classList.remove('drag'); });
    rs.addEventListener('drop', function (ev) { var f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0]; rs.classList.remove('drag'); if (f) { ev.preventDefault(); begin('[data-k="name"]'); readFile(f); } });
  })();
  /* The link of an example page (23 Dec 2026): the example stays gray and the resume starts with its job title only; "&fill=1" opens it
     filled in, as every link did before. */
  if (exq) {
    var exl = '', exf = false; try { var qs_ = new URLSearchParams(location.search); exl = qs_.get('level') || ''; exf = qs_.get('fill') === '1'; } catch (e) {}
    var exk = exq + (exl === 'entry' || exl === 'senior' ? ':' + exl : '');
    exFor(exk).then(function (ex) {
      if (!ex) { openBench(!rs || hasContent(data) || !!data.title); return; }          // no such example: the first screen, where a job can be typed
      if (exf) openExample(copy(ex), true, exk); else startFrom(ex, exk);
    }).catch(function () {});
  }
  function startFrom(ex, key) {
    var kept = hasContent(data), job = ex.title || '';
    openBench(true);
    if (kept) { if (!addResume({ tpl: data.tpl, title: job }, job)) return; }          // a resume in progress is never replaced
    else { data = fill({ tpl: data.tpl, title: job }); save(); }
    setGhost(key, ex);
    if (mode !== 'content') setMode('content');
    setTab('contact'); redraw();
    try { history.replaceState(null, '', location.pathname); } catch (e) {}
    told('Started from the example: <b>' + esc(job || 'resume') + '</b>. The gray text on the page shows what goes where; type yours and it gives way. Only your words are in the file.'
      + (kept ? ' Your other resume is kept: pick it in “Your resume”.' : '')).scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  // an example opens as the resume being edited, or as another resume when one is in progress; the note says which
  function openExample(ex, fromLink, key) {
    var kept = hasContent(data);
    ex = Object.assign({}, ex, { ex: key || '' });
    setGhost('', null); openBench(true);
    if (kept) {                                             // a resume in progress is never replaced: the example opens as another resume, no question asked
      if (!addResume(Object.assign({ tpl: data.tpl }, ex), (ex.title || 'Example') + ' (example)')) return;
    } else { data = fill(Object.assign({ tpl: data.tpl }, copy(ex))); save(); }
    if (mode !== 'content') setMode('content');
    redraw();
    if (fromLink) try { history.replaceState(null, '', location.pathname); } catch (e) {}
    // say what happened and bring the form into view (owner, 15 Nov 2026: "nothing happened" when the example opened below the fold)
    told('Opened the example: <b>' + H.esc(ex.title || 'resume') + '</b>. Replace the details with yours, then download it.' +
      (kept ? ' Your own resume is kept: pick it in “Your resume”.' : '')).scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
})();

/* "Save to my account": once signed in (the header keeps the session in this browser), the resume being edited is kept as a version in
   the account, up to ten, and opens on any device from the account's Resumes. */
(function () {
  var bar = document.querySelector('#rb .rb-actions'); if (!bar) return;
  // the sign-in is read when it is needed, not once: signing out in the header (site.js says so with "hrn:auth") changes the button at once
  var signedIn = function () { try { return JSON.parse(localStorage.getItem('hrn_token')) || ''; } catch (e) { return ''; } };
  var b = document.createElement('button'); b.type = 'button'; b.className = 'btn ghost'; b.id = 'rb-acc';
  var label = function () { b.textContent = signedIn() ? 'Save to my account' : 'Sign in to keep it in your account'; };
  label(); document.addEventListener('hrn:auth', label);
  document.addEventListener('hrn:rbacc', function (ev) {         // what the one library says about the open resume
    var st = ev.detail; if (!signedIn()) return label();
    b.textContent = st === 'busy' ? 'Saving…' : st === 'ok' ? 'Saved to your account ✓' : st === 'full' ? 'Your account keeps ten resumes' : st ? 'Could not save: try again' : 'Save to my account';
  });
  bar.appendChild(b);
  b.addEventListener('click', function () {
    var base = (window.HRN && window.HRN.base) || '', token = signedIn();
    if (!token) { location.href = base + '/account/'; return; }
    if (window.HRN && window.HRN.rbAccSend && window.HRN.syncOn && window.HRN.syncOn()) { window.HRN.rbAccSend(); return; }   // the one library (resume.js accSend)
    var data = null; try { data = JSON.parse(localStorage.getItem('hrn_resume')); } catch (e) {}
    if (!data) { b.textContent = 'Fill in the resume first'; return; }
    b.disabled = true; b.textContent = 'Saving…';
    var title = ((data.basics && (data.basics.title || data.basics.name)) || data.title || 'My resume');
    // the API's own address (the header link carries it; site.js keeps it in HRN.api): the same site in production, another port on a developer's machine
    fetch(((window.HRN && window.HRN.api) || location.origin) + '/api/resumes', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + token },
      body: JSON.stringify({ name: String(title).slice(0, 50) + ' · ' + new Date().toISOString().slice(0, 10), resume: data }) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (x) { return { ok: r.ok, x: x }; }); })
      .then(function (res) {
        b.disabled = false;
        b.textContent = res.ok ? 'Saved to your account ✓' : (res.x && res.x.message) || 'Could not save: try again';
        if (res.ok) setTimeout(function () { b.textContent = 'Save to my account'; }, 4000);
      }, function () { b.disabled = false; b.textContent = 'No connection: try again'; });
  });
})();

/* The template gallery (/resume-templates/) and a template's own page: each picture is the sheet at its real width (816 px), zoomed to
   the width of its frame, and the filters show the templates for one experience level and one style. */
(function () {
  var pics = document.querySelectorAll('.tg-pic'); if (!pics.length) return;
  var fit = function () { Array.prototype.forEach.call(pics, function (a) { var w = a.clientWidth; if (w) a.style.setProperty('--z', (w / (a.querySelector('.rbs.a4') ? 794 : 816)).toFixed(4)); }); };     // an A4 sheet is 794 px wide (23 Dec 2026)
  fit(); window.addEventListener('resize', fit);
  var f = document.getElementById('tg-filter'), none = document.getElementById('tg-none'); if (!f) return;
  f.hidden = false;
  var lvl = '', sty = '';
  var has = function (c, attr, v) { return !v || (' ' + c.getAttribute(attr) + ' ').indexOf(' ' + v + ' ') >= 0; };
  var apply = function () {
    var n = 0;
    Array.prototype.forEach.call(document.querySelectorAll('#tg-grid .tg-card'), function (c) { var ok = has(c, 'data-lvl', lvl) && has(c, 'data-sty', sty); c.hidden = !ok; if (ok) n++; });
    if (none) none.hidden = n > 0;
    Array.prototype.forEach.call(f.querySelectorAll('[data-tgl]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-tgl') === lvl)); });
    Array.prototype.forEach.call(f.querySelectorAll('[data-tgs]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-tgs') === sty)); });
    fit();
  };
  document.addEventListener('click', function (ev) {
    var b = ev.target && ev.target.closest && ev.target.closest('[data-tgl],[data-tgs],[data-tgall]'); if (!b) return;
    if (b.hasAttribute('data-tgall')) lvl = sty = ''; else if (b.hasAttribute('data-tgl')) lvl = b.getAttribute('data-tgl'); else sty = b.getAttribute('data-tgs');
    apply();
  });
})();
