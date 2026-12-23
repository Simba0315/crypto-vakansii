/* Node tests for the site's own visit statistics in assets/site.js (23 Dec 2026). Usage: node stats_test.js [path to site.js]
   The statistics block is cut out of site.js and run against a small stand-in for a job page; the reports it would send are kept
   here instead. Checked: every Apply of a job (the button under the title, the small card of the side column, the phone's bar, the
   card at the top of the search page's preview) counts once as "apply" and never also as a link to another site; the builder's PDF
   and Word buttons are not counted by their clicks: each leads to pdf() or wordFile() in assets/resume.js, which count the file they
   make through HRN.countResume (cut out of resume.js and run here too); hrn_nostats. */
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.resolve(process.argv[2] || path.join(__dirname, 'assets', 'site.js')), 'utf8');
const from = src.indexOf("/* ---------- the site's own visit statistics"), to = src.indexOf('/* ---------- long grids of tiles');
if (from < 0 || to < from) throw new Error('site.js: the statistics block was not found');
let pass = 0, fail = 0;
function eq(name, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) pass++; else { fail++; console.log('FAIL: ' + name + '  -> ' + JSON.stringify({ got: got, want: want })); } }

/* a stand-in for elements: tag, id, classes, attributes, children; closest(), matches() and querySelector() for the simple selectors the
   block uses (tag, #id, .class, [attr], [attr="v"], joined, and the descendant space) */
function el(tag, attrs, kids, text) {
  const a = Object.assign({}, attrs || {}), me = { tagName: tag.toUpperCase(), id: a.id || '', className: a.class || '', parent: null, kids: kids || [], textContent: text || '' };
  if (a.href) me.href = a.href;
  me.getAttribute = (k) => (k in a ? a[k] : null);
  me.hasAttribute = (k) => k in a;
  me.kids.forEach((k) => { k.parent = me; });
  me.matches = (sel) => matches(me, sel);
  me.closest = (sel) => { for (let n = me; n && n.tagName; n = n.parent) if (matches(n, sel)) return n; return null; };
  me.querySelector = (sel) => find(me, sel);
  return me;
}
function one(n, s) {
  const re = /([a-z]+)|#([\w-]+)|\.([\w-]+)|\[([\w-]+)(?:="([^"]*)")?\]/gy;
  let m, at = 0;
  while (at < s.length && (re.lastIndex = at, m = re.exec(s))) {
    at = re.lastIndex;
    if (m[1] && n.tagName !== m[1].toUpperCase()) return false;
    if (m[2] && n.id !== m[2]) return false;
    if (m[3] && !(' ' + n.className + ' ').includes(' ' + m[3] + ' ')) return false;
    if (m[4] && (!n.hasAttribute(m[4]) || (m[5] !== undefined && n.getAttribute(m[4]) !== m[5]))) return false;
  }
  if (at !== s.length) throw new Error('stats_test.js cannot read the selector ' + s);
  return true;
}
function matches(n, sel) {
  return sel.split(',').some((s) => {
    const parts = s.trim().split(/\s+/);
    if (!one(n, parts[parts.length - 1])) return false;
    let p = n.parent;
    for (let i = parts.length - 2; i >= 0; i--) { while (p && p.tagName && !one(p, parts[i])) p = p.parent; if (!p || !p.tagName) return false; p = p.parent; }
    return true;
  });
}
function find(root, sel) { for (const k of root.kids) { if (matches(k, sel)) return k; const f = find(k, sel); if (f) return f; } return null; }

/* a job page: the Apply under the title, the side column's small card, the phone's bar, a link to another site, the builder's buttons;
   on the search page the same job sits in the preview pane */
const EMP = 'https://boards.greenhouse.io/acme/jobs/1';
function jobPage(company, pane) {
  const jhead = el('div', { class: 'jhead' }, [el('span', { class: 'js' }, [el('a', { href: '/companies/x/' }, [], company)])]);
  const main = el('a', { class: 'btn primary lg go', id: 'apply', href: EMP }, [el('i')]);
  const stickA = el('a', { class: 'btn primary go', href: EMP }, [el('i')]), stick = el('div', { class: 'jstick off' }, [stickA]);
  const barA = el('a', { class: 'btn primary', href: EMP }, []), bar = el('div', { class: 'mbar off' }, [barA]);
  const outA = el('a', { href: 'https://www.bls.gov/ooh/' }, [], 'BLS');
  const kids = [jhead, main, stick, bar, outA];
  const box = pane ? el('aside', { class: 'pane', id: 'pane' }, [el('div', { class: 'pbar' }, [stick])].concat([jhead, main, bar, outA])) : null;
  return { root: el('main', {}, pane ? [box] : kids), main: main, stick: stickA.kids[0], stickA: stickA, bar: barA, out: outA };
}
function run(opts) {
  const sent = [], click = [], store = { hrn_v: 'abcdef0123456789', hrn_vs: '1' }, local = Object.assign({}, opts.local || {});
  const page = opts.page, hsign = el('a', { id: 'hsign', 'data-api': 'https://api.example.test/' });
  const extra = opts.extra || [];
  const body = el('body', {}, [hsign, page.root].concat(extra));
  const document = {
    hidden: false, getElementById: (id) => (id === 'hsign' ? hsign : null), querySelector: (sel) => find(body, sel),
    addEventListener: (k, f) => { if (k === 'click') click.push(f); },
  };
  const window = { HRN: {}, crypto: { getRandomValues: (r) => r } };
  const navigator = { sendBeacon: (u, d) => { sent.push(JSON.parse(d)); return true; }, userAgent: 'Mozilla/5.0 (iPhone)', language: 'en-US' };
  const ss = { getItem: (k) => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); } };
  const ls = { getItem: (k) => (k in local ? local[k] : null), setItem: (k, v) => { local[k] = String(v); } };
  window.sessionStorage = ss;
  const location = { pathname: opts.path || '/job/analyst-acme/', search: '', href: 'https://jobseveryhour.com' + (opts.path || '/job/analyst-acme/'), host: 'jobseveryhour.com' };
  new Function('document', 'window', 'navigator', 'localStorage', 'sessionStorage', 'location', 'addEventListener', 'removeEventListener', 'setTimeout', 'clearTimeout',
    src.slice(from, to))(document, window, navigator, ls, ss, location, () => {}, () => {}, () => 0, () => {});
  const press = (target) => { sent.length = 0; click.forEach((f) => f({ target: target })); return sent.map((d) => [d.k, d.a || '', d.b || '']); };
  return { press: press, sent: sent, HRN: window.HRN };
}

// every Apply counts once, as "apply", with the company and the employer's host; never also as "out"
let p = jobPage('Acme'), s = run({ page: p });
eq('the Apply under the title', s.press(p.main), [['apply', 'Acme', 'boards.greenhouse.io']]);
eq('the side column card, pressed on its arrow', s.press(p.stick), [['apply', 'Acme', 'boards.greenhouse.io']]);
eq('the phone bar', s.press(p.bar), [['apply', 'Acme', 'boards.greenhouse.io']]);
eq('a link to another site is still "out"', s.press(p.out), [['out', 'bls.gov', '']]);
// the search page: the job in the preview pane, its small card moved to the top of the pane
p = jobPage('Globex', true); s = run({ page: p, path: '/jobs/' });
eq('the card at the top of the preview pane', s.press(p.stickA), [['apply', 'Globex', 'boards.greenhouse.io']]);
eq('the Apply in the preview pane', s.press(p.main), [['apply', 'Globex', 'boards.greenhouse.io']]);

// the builder's buttons: no report for the click (resume.js counts the file), and HRN.countResume sends only the kind of file
const ids = ['rb-print', 'rb-print2', 'rb-print3', 'rb-print4', 'rb-vprint', 'rb-doc', 'rb-doc2', 'rb-doc3', 'rb-doc4'];
const btns = ids.map((id) => el('button', { id: id, class: 'btn primary', type: 'button' }, [], 'Download PDF'));
s = run({ page: jobPage('Acme'), extra: btns, path: '/resume/' });
eq('the PDF and Word buttons send nothing on their click', btns.map((b) => s.press(b)), ids.map(() => []));
s.press(btns[0]);
const count = s.HRN.countResume || (() => {});
count('pdf'); count('word'); count('Jane-Doe-Resume.docx');
eq('a resume made: only "pdf" or "word"', s.sent.map((d) => [d.k, d.a, d.p]), [['resume', 'pdf', '/resume/'], ['resume', 'word', '/resume/'], ['resume', 'pdf', '/resume/']]);
// every PDF and Word button of the builder (resume.js, resume_start.py) is one the click handler leaves to resume.js
const rjs = fs.readFileSync(path.join(__dirname, 'assets', 'resume.js'), 'utf8');
const rsrc = rjs + '\n' + fs.readFileSync(path.join(__dirname, 'resume_start.py'), 'utf8');
const found = Array.from(new Set((rsrc.match(/id=\\?["']rb-(?:v?print|doc)\d*\\?["']/g) || []).map((x) => x.replace(/^id=\\?["']|\\?["']$/g, '')))).sort();
eq('the builder\'s PDF and Word buttons are the ones tested', found, ids.slice().sort());
// resume.js: each of them leads to pdf() or wordFile(), and both count the file they make (the branches of its click handler are read here)
const branch = Array.from(rjs.matchAll(/else if \((.+?)\) file\(t, (pdf|wordFile)\);/g)).map((m) => [new Function('t', 'return ' + m[1]), m[2]]);
eq('every PDF button prints, every Word button makes the file', ids.map((id) => (branch.find((b) => b[0]({ id: id })) || [0, 'none'])[1]),
   ids.map((id) => (/doc/.test(id) ? 'wordFile' : 'pdf')));
const rfrom = rjs.indexOf('  var counted = function'), rto = rjs.indexOf("  root.addEventListener('change'", rfrom);
if (rfrom < 0 || rto < rfrom) throw new Error('resume.js: counted(), wordFile() and pdf() were not found');
// the file's name is made by a function of its own, above them
const nfrom = rjs.indexOf('  var downloadName = function'), rname = nfrom >= 0 && nfrom < rfrom ? rjs.slice(nfrom, rjs.indexOf('\n  };', nfrom) + 6) : '';
const made = [], printed = [];
const fake = { createElement: () => ({ click() {}, remove() {} }), body: { appendChild() {} } };
const R = new Function('H', 'data', 'docxOf', 'document', 'URL', 'Blob', 'setTimeout', 'window', rname + rjs.slice(rfrom, rto) + '\nreturn { pdf: pdf, wordFile: wordFile };')(
  { countResume: (k) => made.push(k) }, { name: 'Jane Doe' }, () => 'docx', fake, { createObjectURL: () => 'blob:x', revokeObjectURL() {} }, function () {}, () => 0, { print: () => printed.push(1) });
R.pdf(); R.wordFile();
eq('pdf() counts and prints, wordFile() counts', [made, printed.length], [['pdf', 'word'], 1]);
const R2 = new Function('H', 'data', 'docxOf', 'document', 'URL', 'Blob', 'setTimeout', 'window', rname + rjs.slice(rfrom, rto) + '\nreturn { pdf: pdf, wordFile: wordFile };')(
  {}, { name: '' }, () => 'docx', fake, { createObjectURL: () => 'blob:x', revokeObjectURL() {} }, function () {}, () => 0, { print: () => printed.push(1) });
R2.pdf(); R2.wordFile();
eq('without the statistics (hrn_nostats) the files are still made', printed.length, 2);

// a sheet with contacts only (or nothing) is asked about first (resume.js file()); one with a job, a school or a skill is made at once
const lists = { exp: 1, edu: 1 }, filled = (k, d) => (d[k] || []).filter((x) => x.role || x.what);
const ask = (data, viewing) => {
  const asked = [], done = [];
  const F = new Function('H', 'data', 'LISTS', 'filledOf', 'hasContent', 'viewing', rjs.slice(rjs.indexOf('  var bodyless = function'), rjs.indexOf('  var wordFile = function')) + '\nreturn file;')(
    { sure: (b, text) => { asked.push(text); return { then() {} }; } }, data, lists, filled, (d) => !!d.name, viewing);
  F({}, () => done.push(1));
  return [asked.map((x) => /contact details only/.test(x) ? 'contacts' : /blank/.test(x) ? 'blank' : x)[0] || '', done.length];
};
eq('contacts only: asked first', ask({ name: 'Jane Doe' }), ['contacts', 0]);
eq('an empty resume: asked first', ask({ name: '' }), ['blank', 0]);
eq('one job, or one skill: made at once', [ask({ name: 'Jane Doe', exp: [{ role: 'Nurse' }] }), ask({ name: 'Jane Doe', skills: 'SQL' })], [['', 1], ['', 1]]);
eq('a shared resume is made at once', ask({ name: 'Jane Doe' }, true), ['', 1]);

// hrn_nostats: nothing is sent, and the builder has no counter to call
p = jobPage('Acme'); s = run({ page: p, local: { hrn_nostats: '1' } });
eq('hrn_nostats: Apply sends nothing', s.press(p.main), []);
eq('hrn_nostats: no counter for the builder', typeof s.HRN.countResume, 'undefined');

console.log('stats_test.js: ' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
