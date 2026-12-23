/* Node tests for the CSV import of My jobs in assets/site.js (23 Dec 2026). Usage: TZ=America/Chicago node myjobs_test.js [path to site.js]
   The import (cleanUrl … importCsv) and the export's cell() are cut out of site.js and run here with a list of jobs of their own. */
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.resolve(process.argv[2] || path.join(__dirname, 'assets', 'site.js')), 'utf8');
const from = src.indexOf('    var cleanUrl = function'), to = src.indexOf('    var addNote = function');
if (from < 0 || to < from) throw new Error('site.js: the import of My jobs was not found');
const cellLine = src.split('\n').find((l) => /var cell = function \(c\)/.test(l));
if (!cellLine) throw new Error('site.js: the export cell() was not found');
const make = new Function('location', 'P', 'jobs', src.slice(from, to) + cellLine + '\nreturn { parseCsv: parseCsv, importCsv: importCsv, cell: cell, guessJob: guessJob };');
let pass = 0, fail = 0;
function eq(name, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) pass++; else { fail++; console.log('FAIL: ' + name + '  -> ' + JSON.stringify({ got: got, want: want })); } }
const loc = { origin: 'https://jobseveryhour.com' };

let jobs = {}, f = make(loc, '', jobs);
// a job handed over from another site: its title and employer out of the page's title
for (const [page, t, c] of [
  ['Baylor Scott & White Health hiring Registered Nurse in Dallas, TX | LinkedIn', 'Registered Nurse', 'Baylor Scott & White Health'],
  ['Job Application for Data Analyst at Acme Corp', 'Data Analyst', 'Acme Corp'], ['Software Engineer at Waymo (Mountain View, CA)', 'Software Engineer', 'Waymo'], ['Line Cook at Blue Cafe - Austin, TX | Indeed', 'Line Cook', 'Blue Cafe'],
  ['Warehouse Associate - Night Shift - Dallas, TX - Indeed.com', 'Warehouse Associate', ''], ['Senior Designer | Careers', 'Senior Designer', ''], ['', '', '']]) {
  eq('page title: ' + page, f.guessJob(page), { t: t, c: c });
}
// one separator: a semicolon inside an unquoted field of a comma file stays in the field
eq('comma file, ";" in a note', f.parseCsv('Title,Company,Status,Notes\nAnalyst,Acme,Applied,Called HR; waiting\n'),
   [['Title', 'Company', 'Status', 'Notes'], ['Analyst', 'Acme', 'Applied', 'Called HR; waiting']]);
eq('semicolon file', f.parseCsv('Title;Company;Notes\nAnalyst;Acme;a, b\n'), [['Title', 'Company', 'Notes'], ['Analyst', 'Acme', 'a, b']]);
eq('tab file', f.parseCsv('Title\tCompany\nAnalyst, Senior\tAcme\n'), [['Title', 'Company'], ['Analyst, Senior', 'Acme']]);
eq('quoted commas do not count', f.parseCsv('"Title, job";Company\nA;B\n'), [['Title, job', 'Company'], ['A', 'B']]);

// our own export read back: the formula guard is taken off, the Added day stays the same day here
const rows = [['Title', 'Company', 'Status', 'Interview step', 'Added', 'Note', 'Link'], ['-Remote- Analyst', 'Acme', 'applied', '', '2026-12-22', '+1 call back', 'acme.example/jobs/1']];
const csv = '\ufeff' + rows.map((r) => r.map(f.cell).join(',')).join('\n');
eq('import of our export', f.importCsv(csv), { add: 1, had: 0 });
const got = jobs[Object.keys(jobs)[0]], d = new Date(got.at);
eq('title and note without the guard', [got.t, got.note, got.st], ['-Remote- Analyst', '+1 call back', 'applied']);
eq('the Added day is the same day here', [d.getFullYear(), d.getMonth() + 1, d.getDate()], [2026, 12, 22]);
eq('a second import adds nothing', f.importCsv(csv), { add: 0, had: 1 });
// a day that does not exist is not rolled on into another month or year: the job is added today, as before
const t0 = Date.now();
eq('import with a day that does not exist', f.importCsv('Title;Company;Added\r\nCook;Diner;2026-13-45\r\n'), { add: 1, had: 0 });
const odd = Object.keys(jobs).map((k) => jobs[k]).find((r) => r.t === 'Cook');
eq('that job is added now, not in 2027', !!odd && odd.at >= t0 && odd.at <= Date.now() + 1000, true);

// 24 Dec 2026: the person at the employer, from this page's own export and from another tracker's column
f.importCsv('Title,Company,Contact\nBaker,Oven,Ana Ruiz; Recruiter; ana@example.com\nClerk,Desk,sam@example.com\nDriver,Road,Kim Lee\nCoach,Gym,\n');
const who = (t) => Object.keys(jobs).map((k) => jobs[k]).find((r) => r.t === t).pn;
eq('a contact in three parts', who('Baker'), { n: 'Ana Ruiz', w: 'Recruiter', l: 'ana@example.com' });
eq('a contact that is an address', who('Clerk'), { l: 'sam@example.com' });
eq('a contact that is a name', who('Driver'), { n: 'Kim Lee' });
eq('no contact', who('Coach'), undefined);

// a file with the column names and no rows, and one without the columns
eq('header only', f.importCsv('Title,Company\n'), { add: 0, had: 0, none: true });
eq('no such columns', f.importCsv('Name,Place\nA,B\n'), { add: 0, had: 0, bad: true });
eq('empty file', f.importCsv(''), { add: 0, had: 0, bad: true });

// Two pages open at once (23 Dec 2026): what one saves is not wiped by the next click on the other. The storage code (get … syncMerge, keeper)
// is cut out of site.js; every page() is one tab with its own memory over the same storage.
const s0 = src.indexOf('  var SYNCED = null;'), s1 = src.indexOf('  function esc(s)');
if (s0 < 0 || s1 < s0) throw new Error('site.js: the storage code was not found');
const tab = (mem) => new Function('localStorage', 'navigator', 'window', 'document', 'setTimeout', 'clearTimeout',
  src.slice(s0, s1) + "\nvar jobs = get('hrn_jobs', null) || {}; var keep = keeper('hrn_jobs', jobs); return { jobs: jobs, keep: keep, get: get, merge: syncMerge };")(
  { getItem: (k) => (k in mem ? mem[k] : null), setItem: (k, v) => { if (mem.__full) throw new Error('full'); mem[k] = String(v); }, removeItem: (k) => { delete mem[k]; } },
  {}, {}, { getElementById: () => null, addEventListener() {}, dispatchEvent() {} }, () => 0, () => 0);
const kept = (mem) => JSON.parse(mem.hrn_jobs), rec = (st, note) => ({ t: 'T', c: 'C', st: st, at: 1, note: note || '' });
{
  const m = { hrn_jobs: JSON.stringify({ a: rec('saved') }) }, home = tab(m), other = tab(m);
  other.jobs.a.st = 'applied'; other.jobs.a.note = 'call Ann'; other.jobs.b = rec('saved'); other.keep.save();
  home.jobs.c = rec('saved'); home.keep.save();
  eq('Save on an old page keeps the application, the note and the job of the other tab', [kept(m).a.st, kept(m).a.note, Object.keys(kept(m)).sort()], ['applied', 'call Ann', ['a', 'b', 'c']]);
  eq('no job is marked as taken away', Object.values(JSON.parse(m.hrn_sync_meta).hrn_jobs).every((x) => x > 0), true);
  delete other.jobs.b; other.keep.save(); home.jobs.a.fu = 5; home.keep.save();
  eq('a job removed in the other tab does not come back', [Object.keys(kept(m)).sort(), kept(m).a.note, kept(m).a.fu], [['a', 'c'], 'call Ann', 5]);
  other.keep.fresh(); other.jobs.a.note = 'from the other tab'; other.keep.save(); home.jobs.a.st = 'interview'; home.keep.save();
  eq('two tabs change one job: both changes stay', [kept(m).a.st, kept(m).a.note], ['interview', 'from the other tab']);
  eq('nothing new: fresh() says so', home.keep.fresh(), false);
  delete m.hrn_jobs; home.jobs.d = rec('saved'); home.keep.save();
  eq('everything erased in another tab stays erased', Object.keys(kept(m)), ['d']);
  m.__full = 1; home.jobs.e = rec('saved'); home.keep.save(); home.keep.fresh();
  eq('a write the browser refused is not forgotten by the page', Object.keys(home.jobs).sort(), ['d', 'e']);
}
{
  const m = { hrn_jobs: JSON.stringify({ a: rec('saved') }) }, p = tab(m);
  p.merge({ hrn_jobs: { a: rec('saved'), x: rec('applied') }, _meta: { hrn_jobs: { a: 1, x: 5 } } });
  eq('the account\'s news reaches the open page', [p.keep.fresh(), Object.keys(p.jobs).sort()], [true, ['a', 'x']]);
  delete p.jobs.x; p.keep.save();
  eq('a job from the account can be removed on the same page', [Object.keys(kept(m)), JSON.parse(m.hrn_sync_meta).hrn_jobs.x < 0], [['a'], true]);
}

// "I applied" keeps what the person wrote about a saved job (24 Dec 2026: the recruiter's name and email were gone)
{
  const line = src.split('\n').find((l) => /function nowApplied\(/.test(l)), go = new Function(line + '\nreturn nowApplied;')();
  const was = { t: 'Old', c: 'Acme', l: 'x', st: 'saved', at: 5, note: 'call', pn: { n: 'Ann', e: 'a@example.com' }, p: 'Austin, TX' };
  eq('the contact and the town stay', go(was, { t: 'Cook', c: 'Acme', l: 'x' }, 9), { at: 5, note: 'call', t: 'Cook', c: 'Acme', l: 'x', st: 'applied', pn: { n: 'Ann', e: 'a@example.com' }, p: 'Austin, TX', sa: 9 });
  eq('a job that was not saved', go(undefined, { t: 'Cook', c: 'Acme', l: 'x' }, 9), { at: 9, note: '', t: 'Cook', c: 'Acme', l: 'x', st: 'applied', sa: 9 });
}

console.log('myjobs_test.js: ' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
