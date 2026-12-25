/* The Word file, 25 Dec 2026. The builder's button (assets/resume.js docxOf) and the samples of the template pages (resume_docx.py docx) are
   the same program in two languages, reading one table (LOOK): this test runs both on the 31 samples, and on one resume with the visitor's own
   colour, font, size and paper, and fails on the first byte that differs. Then the file is read back by the builder's own importer
   (assets/tools.js parseResume), as a screening program would read it: every template must give what the plain text of the same resume gives.
   node docx_test.js */
const fs = require('fs'), cp = require('child_process'), T = require('./assets/tools.js');
const src = fs.readFileSync('assets/resume.js', 'utf8');
const part = (a, b) => { const i = src.indexOf('  var ' + a + ' ='), j = src.indexOf('  var ' + b + ' ='); if (i < 0 || j < i) throw Error(a + ' .. ' + b); return src.slice(i, j); };
const from = (a, b) => { const i = src.indexOf(a), j = src.indexOf(b); if (i < 0 || j < i) throw Error(a + ' .. ' + b); return src.slice(i, j); };
const [word, plain, range] = new Function('esc', 'paperOf', part('LISTS', 'emptyOf') + part('SECNAME', 'fill') + part('linesOf', 'PLAIN') + from('  var asText =', '// the score on the site')
  + from('  var LOOK =', '/* docx:end') + 'return [docxOf, asText, range];')(String, d => d.paper || 'letter');
let ok = 0; const bad = [];
const same = (name, a, b) => { if (a === b) { ok++; return; } let i = 0; while (a[i] === b[i]) i++; bad.push(name + ' at ' + i + '\n  js ' + a.slice(Math.max(0, i - 80), i + 120) + '\n  py ' + b.slice(Math.max(0, i - 80), i + 120)); };
const parts = u8 => { const b = Buffer.from(u8), out = {}; let i = 0; while (b.readUInt32LE(i) === 0x04034b50) { const n = b.readUInt16LE(i + 26), s = b.readUInt32LE(i + 18); out[b.slice(i + 30, i + 30 + n)] = b.slice(i + 30 + n, i + 30 + n + s).toString(); i += 30 + n + s; } return out; };
const py = JSON.parse(cp.execFileSync('python3', ['-c', `
import io, json, xml.dom.minidom, zipfile, resume_docx as D, resume_templates as RT
out = []
for t in RT.TEMPLATES:
    for own in ({}, {"col": "#4b2a5e", "font": "times", "fs": 13, "lh": 1.35}, {"col": "#0f6b6b"}):
        d = {**RT.PEOPLE[t["person"]], **own}; paper = "a4" if own else t.get("paper", "letter")
        z = zipfile.ZipFile(io.BytesIO(D.docx(d, t["id"], RT.ORDERS, paper=paper)))
        out.append([t["id"], {**d, "paper": paper}, {n: z.read(n).decode() for n in z.namelist()}])
        for n in z.namelist(): xml.dom.minidom.parseString(z.read(n))          # well formed, every part
print(json.dumps(out))`], { maxBuffer: 1 << 28, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } }).toString());
const textOf = xml => xml.match(/<w:body>[\s\S]*<\/w:body>/)[0].match(/<w:p>[\s\S]*?<\/w:p>/g).map(p => p.replace(/<w:tabs>.*?<\/w:tabs>/g, '').replace(/<w:numPr>/g, '• ').replace(/<w:tab\/>/g, '\t').replace(/<[^>]+>/g, '')
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&amp;/g, '&')).join('\n');
const still = s => String(s).replace(/\d{4}-\d\d-\d\dT[\d:]+Z/g, 'TIME');          // the moment the file was made
const flat = v => String(v || '').replace(/\s+/g, ' ').trim();
for (const [tpl, d0, files] of py) {
  const d = { exp: [], edu: [], proj: [], cert: [], lang: [], vol: [], award: [], course: [], pub: [], ref: [], hide: [], ...d0, tpl }, js = parts(word(d));
  same(tpl + ' files', Object.keys(js).join(), Object.keys(files).join());
  for (const n of Object.keys(files)) same(tpl + ' ' + n, still(js[n]), still(files[n]));
  if (d0.col) continue;
  // read back: what the visitor wrote, and nothing else. A heading of the template's own ("Key results", "Publications") may lead a project to its
  // own list (publications, awards, volunteering): it must be there with its text
  const r = T.parseResume(textOf(js['word/document.xml'])), p = T.parseResume(plain(d, true)), rows = (l, k) => l.map(v => k.map(f => flat(v[f])).join(' | ')).join('\n');
  const all = flat(JSON.stringify(r)), firm = v => flat(v).split(/, | \(/)[0], has = v => all.includes(flat(JSON.stringify(flat(v)).slice(1, -1)));
  same(tpl + ' read back: name', flat(r.name), flat(d.name));
  same(tpl + ' read back: title', flat(r.title), flat(d.title));
  same(tpl + ' read back: email', flat(r.email), flat(d.email));
  for (const k of ['phone', 'place', 'summary', 'links']) same(tpl + ' read back: ' + k, flat(r[k]), flat(d[k]));
  if (!d.titles) for (const k of ['skills', 'interests']) same(tpl + ' read back: ' + k + ' as written', flat(r[k]), flat(d[k]));
  if (!d.titles) same(tpl + ' read back: languages', rows(r.lang, Object.keys(d.lang[0] || {})), rows(d.lang, Object.keys(d.lang[0] || {})));
  same(tpl + ' read back: jobs in order', rows(r.exp.map(v => ({ ...v, org: firm(v.org) })), ['role', 'org', 'dates']), rows(d.exp.map(v => ({ ...v, org: firm(v.org) })), ['role', 'org', 'dates']));
  same(tpl + ' read back: text of the jobs', rows(r.exp, ['text']), rows(d.exp, ['text']));
  same(tpl + ' read back: schools', String(r.edu.length), String(d.edu.length));
  same(tpl + ' read back: projects', d.proj.filter(v => !v.name.split(' (')[0].split(', ')[0].split(': ').every(has) || !v.text.split('\n').every(has)).map(v => v.name).join(), '');
  same(tpl + ' read back: how many', String(r.proj.length + r.vol.length + r.pub.length + r.award.length + r.cert.length), String(d.proj.length + d.cert.length));
  if (!d.titles) for (const [k, f] of [['edu', ['what', 'org', 'dates']], ['cert', ['name', 'org', 'date']], ['proj', ['name', 'link', 'text']]]) same(tpl + ' read back: ' + k, rows(r[k], f), rows(p[k], f));
  if (!d.titles) same(tpl + ' read back: skills', flat(r.skills), flat(p.skills));
}
// the visitor's own content, both programs alike: the Timeline columns only where they can be read back; long dates; odd characters
const base = { name: 'Ann Lee', title: 'Data Analyst', email: 'ann@example.com', phone: '(555) 010-0100', place: 'Austin, TX', links: '', summary: 'Data analyst with five years in retail.', skills: 'SQL, Python, Excel', interests: '',
  exp: [{ role: 'Data Analyst', org: 'Northfield Commerce', dates: 'Jan 2021 – now', text: 'Built 12 dashboards for 40 users' }, { role: 'Office Assistant', org: 'Lone Star Grill', dates: 'Mar 2018 – Dec 2020', text: 'Kept the files of 300 clients' }],
  edu: [{ what: 'B.S. in Economics', org: 'University of Illinois', dates: '2017' }], proj: [], cert: [], lang: [], vol: [], award: [], course: [], pub: [], ref: [], hide: [] };
const exp = (...l) => ({ exp: l.map(([i, v]) => ({ ...base.exp[i], ...v })) });
const OWN = {
  'renamed heading': { titles: { exp: 'Work Experience' } }, 'another heading': { titles: { exp: 'Where I have worked' } }, 'no employer': exp([0, { org: '' }], [1, {}]), 'no title': exp([0, { role: '' }], [1, {}]),
  'no dates': exp([0, { dates: '' }], [1, {}]), 'words in the dates': exp([0, { dates: '2021 – 2023 (contract)' }], [1, {}]), 'two periods': exp([0, { dates: '2015 – 2017, 2021 – now' }], [1, {}]),
  'long dates': { ...exp([0, { dates: 'September 2019 – September 2021' }], [1, { dates: 'November 2015 – September 2019' }]), fs: 16 }, 'seasons': exp([0, { dates: 'Spring 2020 – Fall 2021' }], [1, { dates: '2018-03 – 2020-05' }]),
  'one odd dash': exp([0, { dates: 'Jan 2021 — now' }], [1, { dates: '03/2018-12/2020' }]), 'a word for a month': exp([0, { dates: 'Late 2020 – Early 2022' }], [1, {}]), 'no such month': exp([0, { dates: '13/2020 – 02/2021' }], [1, {}]),
  'spaces in the dates': { ...exp([0, { dates: '2020' + ' '.repeat(50) + '–' + ' '.repeat(50) + '2022' }], [1, {}]), fs: 16 }, 'employer of odd characters': exp([0, { org: '\u0007' }], [1, {}]), 'half a character': { name: 'Ann \ud800Lee' }, 'two halves apart': { name: 'Kate \ud83d\u0001\ude03 Yu' },
  'a month misspelled': exp([0, { dates: 'Sepember 2020 – December 2021' }], [1, {}]), 'digits of another script': exp([0, { dates: '20\uff120 – 20\uff122' }], [1, {}]), 'a dotless i': exp([0, { dates: 'Jan 2019 – Apr\u0131l 2021' }], [1, {}]),
  'an employer of one invisible space': exp([0, { org: '\ufeff' }], [1, {}]), 'a numbered title': exp([0, { role: '1. Vorsitzender', org: 'Berlin Tennis Club' }], [1, {}]), 'a tab in the heading': { titles: { exp: 'Work\tHistory' } }, 'an odd line break in the heading': { titles: { exp: 'Work\u0085History' } },
  'dates in a list': exp([0, { dates: ['2020 – 2022'] }], [1, {}]), 'a publication of a year alone': { pub: [{ date: '2023' }] },
  'work history': { titles: { exp: 'Work History' } }, 'my experience': { titles: { exp: 'My Work Experience' } }, 'hidden publications': { pub: [{ name: 'Paper' }], hide: ['pub'] }, 'empty publications': { pub: [{ name: '  ', org: '' }] },
  'odd characters': { name: 'Ann \uffff\u0007Lee & <Co>', col: '#abc', summary: 'Line one\u000b\ufffe\nLine "two"' }, 'one list hidden': { hide: ['edu'] }, 'nothing but a name': { title: '', email: '', phone: '', place: '', summary: '', skills: '', exp: [], edu: [] },
};
const COLUMNS = { 'renamed heading': 3048, 'long dates': 3806, 'spaces in the dates': 3048, 'half a character': 3048, 'work history': 3048, 'hidden publications': 3048, 'empty publications': 3048, 'one odd dash': 3048, 'one list hidden': 3048, 'odd characters': 3048, 'two halves apart': 3048, 'a tab in the heading': 3048, 'dates in a list': 3048, 'an odd line break in the heading': 3048, 'a publication of a year alone': 3048 };
// by a file and not by a pipe: on a busy Mac the pipe stayed open once and the test waited for ever
const handed = v => { const f = require('path').join(fs.mkdtempSync(require('path').join(require('os').tmpdir(), 'docx-')), 'in.json'); fs.writeFileSync(f, JSON.stringify(v)); return f; };
const own = Object.entries(OWN).flatMap(([n, o]) => ['timeline', 'classic', 'developer'].map(tpl => [n, { ...base, ...o, tpl }]));
const py2 = JSON.parse(cp.execFileSync('python3', ['-c', `
import io, json, sys, xml.dom.minidom, zipfile, resume_docx as D, resume_templates as RT
out = []
for n, d in json.load(open(sys.argv[1], encoding="utf-8")):
    z = zipfile.ZipFile(io.BytesIO(D.docx(d, d["tpl"], RT.ORDERS, paper="letter")))
    out.append({n: z.read(n).decode() for n in z.namelist()})
    for n in z.namelist(): xml.dom.minidom.parseString(z.read(n))
print(json.dumps(out))`, handed(own)], { maxBuffer: 1 << 28, env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } }).toString());
own.forEach(([n, d], i) => {
  const js = parts(word(d)), name = d.tpl + ', ' + n, r = T.parseResume(textOf(js['word/document.xml']));
  for (const f of Object.keys(py2[i])) same(name + ' ' + f, still(js[f]), still(py2[i][f]));
  same(name + ': no character Word refuses', String(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/.test(js['word/document.xml'])), 'false');
  same(name + ': jobs', String(r.exp.length), String(d.exp.length));
  if (/another script|numbered/.test(n)) return;          // the importer does not read these; the two programs agree and nothing is lost from the file
  same(name + ': their text', rows0(r.exp), rows0(d.exp));
  // employer, title and dates as written; a job with only one of the first two may have it in either field
  const apart = d.exp.map(v => !!(flat(v.role) && flat(v.org).replace(/[\u0007\ufeff]/g, '')) && !/words in/.test(n));
  const job = (v, i) => [flat(v.role), flat(v.org)].filter(v => v && v !== '\u0007').join(apart[i] ? ' // ' : ' · ') + ' | ' + flat(v.dates).replace(/\s*[–—-]\s*(?=\S+( \d{4})?$)/, ' – ');
  const want = d.exp.map(job).join('\n').replace('Northfield Commerce | 2021 – 2023 (contract)', 'Northfield Commerce (contract) | 2021 – 2023');          // the importer's own way with a word after the dates
  same(name + ': title, employer, dates', r.exp.map(job).join('\n'), want);
  // the columns of Timeline: which cases have them, and how far the longest dates push the text
  const tab = (js['word/document.xml'].match(/<w:tab w:val="left" w:pos="(\d+)"/) || [])[1];
  same(name + ': columns', String(tab), String(d.tpl === 'timeline' && COLUMNS[n] || undefined));
});
// the months of a job: the two programs read the same dates alike, and two periods have no total
const DATES = ['Jan 2021 – Mar 2023', '2019–2021', '03/2020 – present', '2022 – now', 'Jan ’18 – Feb ’19', 'Jan ’18 – Feb ’19, Mar ’22 – Apr ’23', '2015 – 2017, 2021 – now', '2018-03 – 2020-05', 'Spring 2020 – Fall 2021', '2020', '', 'now – 2020', 'September 2019 to September 2021',
  '2020.03 – 2021.04', 'Jun 2020 – Aug 2020 and Jun 2021 – Aug 2021', '1950 – 2020', '2021 - today', 'Dec. 2019 – Jan. 2020', '12/2019—01/2020', 'Late 2020 – Early 2022', '03/2018-12/2020', '2018-2020', '2018-20', '2018年–2019年、2022年–2023年', '20\uff120 – 20\uff122', 'May\ufeff2020 – Aug\ufeff2022', 'May\u00a02020\u2009–\u2009Aug\u00a02022', 'Sepember 2020 – December 2021', ['Jan 2020 – present'], 'Sept 2020 – Sep 2021'];
const months = JSON.parse(cp.execFileSync('python3', ['-c', 'import json, sys, resume_templates as RT; print(json.dumps([RT._months(d) for d in json.load(open(sys.argv[1], encoding="utf-8"))]))', handed(DATES)], { env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' } }).toString());
DATES.forEach((d, i) => same('months of "' + d + '"', JSON.stringify(range(d)), JSON.stringify(months[i])));
for (const [d, n] of [['Jan 2021 – Mar 2023', 27], ['2019–2021', 36], ['Jan ’18 – Feb ’19', 14], ['Jan ’18 – Feb ’19, Mar ’22 – Apr ’23', 0], ['2015 – 2017, 2021 – now', 0], ['Dec. 2019 – Jan. 2020', 2], ['03/2018-12/2020', 34], ['2018-03 – 2020-05', 27], ['2018-2020', 36]]) { const r = range(d); same('length of "' + d + '"', String(r ? r[1] - r[0] + 1 : 0), String(n)); }
function rows0(l) { return l.map(v => flat(v.text)).join(' / '); }
console.log(bad.slice(0, 12).join('\n') + (bad.length ? '\n' : '') + 'docx_test.js: ' + ok + ' passed, ' + bad.length + ' failed');
process.exit(bad.length ? 1 : 0);
