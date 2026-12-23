/* Node tests for the "posted 20 minutes ago" labels in assets/site.js. Usage: node fresh_test.js [path to site.js]
   site.js is one browser script, so the functions under test are cut out of it by name and run here against a small stand-in for the page. */
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.resolve(process.argv[2] || path.join(__dirname, 'assets', 'site.js')), 'utf8');
function cut(name) {            // a top-level function of site.js: one line, or "  function name(" up to its closing "  }"
  const at = src.indexOf('\n  function ' + name + '(');
  if (at < 0) throw new Error('site.js has no function ' + name);
  const first = src.slice(at + 1, src.indexOf('\n', at + 1));
  if (first.split('{').length === first.split('}').length) return first;
  const end = src.indexOf('\n  }\n', at);
  if (end < 0) throw new Error('site.js: cannot find the end of ' + name);
  return src.slice(at + 1, end + 4);
}
let pass = 0, fail = 0;
function eq(name, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) pass++; else { fail++; console.log('FAIL: ' + name + '  -> ' + JSON.stringify({ got: got, want: want })); } }

/* a stand-in for <time data-t> elements and for the page that holds them */
function el(attrs, text) {
  const a = Object.assign({}, attrs), cls = {};
  return { textContent: text, cls: cls, getAttribute: (k) => (k in a ? a[k] : null), hasAttribute: (k) => k in a, setAttribute: (k, v) => { a[k] = String(v); },
    removeAttribute: (k) => { delete a[k]; }, classList: { add: (c) => { cls[c] = 1; } } };
}
let clock = 1800000000000, page = [];
class Clock extends Date { constructor(...a) { if (a.length) super(...a); else super(clock); } static now() { return clock; } }   // the test sets the time
const doc = { querySelectorAll: (sel) => (sel === 'time[data-t]' ? page : []) };
const S = new Function('document', 'Date', 'P', "var MONTHS = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];" +
  'var flagsOk = true; var mySkills = [], cvText = "", cvSkillsLine = {}, haveMemo = {}, knowsSkills = false;' +
  'var ROWS = null, fitMemo = false;' +            // card()'s fit marks (27 Nov 2026): no visitor profile here
  // "New today" and "H-1B sponsor" for every visitor (1 Dec 2026): the employers' list stands in, and asking for it is counted
  'var H1BS = {}, h1bAll = false, h1bAsked = 0; function fitMine() { return null; } function h1bLoad() { h1bAsked++; }' +
  ['esc', 'slugOf', 'hue', 'fieldIcon', 'avatar', 'expand', 'ageOf', 'ago', 'freshen', 'flag', 'flags', 'have', 'skillFit', 'tagPills', 'h1bOf', 'h1bSeed', 'fitNew', 'fitBadges', 'fitPill', 'payShown', 'card'].map(cut).join('\n') +
  '\nreturn { ago: ago, freshen: freshen, expand: expand, card: card, payShown: payShown, h1bSeed: h1bSeed, h1bAll: function () { h1bAll = true; }, asked: function () { return h1bAsked; } };')(doc, Clock, '');
const now = () => Math.floor(clock / 1000);

/* ago(): the words */
eq('under a minute', S.ago(0), 'now');
eq('59 seconds', S.ago(59), 'now');
eq('one minute', S.ago(60), '1 min');
eq('20 minutes', S.ago(20 * 60 + 30), '20 min');
eq('59 minutes', S.ago(3599), '59 min');
eq('one hour', S.ago(3600), '1 h');
eq('3 hours and a half', S.ago(3.5 * 3600), '3 h');
eq('just under a day', S.ago(86399), '23 h');
eq('a day old keeps the day label', S.ago(86400), '');
eq('ten days old', S.ago(864000), '');
eq('in the future is "now", never negative', S.ago(-5), 'now');
eq('far in the future is still "now"', S.ago(-9e6), 'now');
eq('not a number', S.ago(NaN), '');
eq('nothing', S.ago(undefined), '');
eq('sentence: under a minute', S.ago(10, true), 'just now');
eq('sentence: in the future', S.ago(-600, true), 'just now');
eq('sentence: one minute', S.ago(60, true), '1 minute ago');
eq('sentence: 35 minutes', S.ago(35 * 60, true), '35 minutes ago');
eq('sentence: one hour', S.ago(3600, true), '1 hour ago');
eq('sentence: 3 hours', S.ago(3 * 3600 + 59, true), '3 hours ago');
eq('sentence: a day old', S.ago(86400, true), '');
let longest = '', minus = false;
for (let s = -120; s < 86400; s += 30) { const l = S.ago(s); if (l.length > longest.length) longest = l; if (/-/.test(l + S.ago(s, true))) minus = true; }
eq('row labels fit the 44px age column (6 characters of 12px mono): longest is "' + longest + '"', longest.length <= 6, true);
eq('no label has a minus sign', minus, false);

/* freshen(): what happens to the elements */
const row = el({ 'data-t': now() - 20 * 60 }, 'Today'), line = el({ 'data-t': now() - 3 * 3600, 'data-long': '' }, ''), old = el({ 'data-t': now() - 30 * 3600 }, '1d'),
  ahead = el({ 'data-t': now() + 600 }, 'Today'), junk = el({ 'data-t': 'soon' }, 'Today'), empty = el({ 'data-t': '' }, '3d');
page = [row, line, old, ahead, junk, empty];
S.freshen();
eq('a row 20 minutes old', [row.textContent, row.cls.new, row.getAttribute('data-day')], ['20 min', 1, 'Today']);
eq('the job page line, 3 hours old', [line.textContent, line.cls.new], ['3 hours ago', 1]);
eq('30 hours old: left as written, not marked', [old.textContent, old.cls.new, old.hasAttribute('data-day')], ['1d', undefined, false]);
eq('a time in the future', ahead.textContent, 'now');
eq('an unreadable time is left alone', [junk.textContent, junk.cls.new], ['Today', undefined]);
eq('an empty time is left alone', empty.textContent, '3d');
clock += 60000; S.freshen();
eq('a minute later', [row.textContent, row.getAttribute('data-day')], ['21 min', 'Today']);
clock += 40 * 60000; S.freshen();
eq('after an hour', row.textContent, '1 h');
clock += 23 * 3600000; S.freshen();
eq('a day old: the label it was written with comes back', [row.textContent, row.hasAttribute('data-day'), line.textContent], ['Today', false, '']);
const part = el({ 'data-t': now() - 300 }, 'Today');
S.freshen({ querySelectorAll: () => [part] });
eq('works on one part of the page', part.textContent, '5 min');

/* expand() and card(): the index row carries the exact time in minutes, the row's <time> carries it in seconds */
const idx = (rows) => ({ c: ['Acme'], k: ['engineering'], l: ['', 'Intern', 'Junior', 'Senior', 'Lead'], t: ['Python'], p: [], x: [], e: [''], g: [0], r: rows });
const base = [0, 'Engineer', 0, 'Remote', 1, 0, 3, [0], '$100K - $120K', 20270115, 120000, [], [], 0];
const rows = S.expand(idx([base.concat([30000000]), base.concat([0]), base]));
eq('expand keeps the minutes', rows[0][23], 30000000);
eq('expand: 0 stays 0', rows[1][23], 0);
eq('expand: an index written before this field existed', rows[2][23], 0);
eq('card with an exact time', /<time data-t="1800000000"[ >]/.test(S.card(rows[0])), true);
eq('card without one has no data-t', /data-t=/.test(S.card(rows[1]) + S.card(rows[2])), false);
// 23 Dec 2026: the search results and the rows of a list keep a phone's disclosure outside the job link.
const longRow = rows[0].slice();
longRow[3] = 'Atlanta, GA; Boston, MA; Denver, CO; Kansas City, MO; New York, NY / Remote - US';
longRow[8] = 'MXN 100,000 - 120,000 a month before tax';
longRow[19] = 'Full-time';
const compact = S.card(longRow, 3, null, false, true);
eq('list: uncut pay and location on a phone', [compact.includes(longRow[3]), compact.includes(longRow[8])], [true, true]);
eq('list: one disclosure, beside the job link', (compact.match(/<\/a><details class="rowmore"><summary>Details<\/summary>/g) || []).length, 1);
eq('list: the type of employment and the other locations', [compact.includes('Full-time'), compact.includes('+3 more locations')], [true, true]);
// 23 Dec 2026: a reader without CSS sees one full value even when a phone and a computer show different forms.
const rowText = s => s.replace(/<[^>]+>/g, '');
eq('list: no second, cut location or salary in the text', [rowText(compact).split('Atlanta').length, rowText(compact).split('MXN').length], [2, 2]);
eq('list: the location already says Remote', rowText(compact).match(/Remote/g), ['Remote']);
const hourly = Object.assign(rows[0].slice(), { 3: 'Vienna, VA', 4: 0, 8: '$45 - $50 an hour', 25: 1 });
const hourlyCard = S.card(hourly, 0, null, false, true);
eq('list: full pay once, phone rate only in the attribute', [rowText(hourlyCard).includes(hourly[8]), rowText(hourlyCard).includes('/hr'), hourlyCard.includes('data-brief="$45–$50/hr"')], [true, false, true]);
eq('list: Hybrid once beside the place', rowText(hourlyCard).match(/Hybrid/g), ['Hybrid']);
eq('list: Remote once beside the place', rowText(S.card(Object.assign(hourly.slice(), { 4: 1, 25: 0 }), 0, null, false, true)).match(/Remote/g), ['Remote']);
const liveRow = Object.assign(longRow.slice(), { lite: 1, 9: undefined, 29: 'Manage accounts…' });
const liveCard = S.card(liveRow, 0, null, false, true);
eq('live list: date from the numeric day alone', liveCard.includes('Full-time · Jan 15, 2027'), true);
eq('live list: the excerpt marker is only for the desktop', liveCard.includes('Manage accounts<span class="rwide">…</span>'), true);
eq('the home panel keeps its own row', /rowmore/.test(S.card(rows[0])), false);
// teardown, 26 Nov 2026: a posting the employer dated in July with a time from the day it was republished read "3 h"
const july = S.expand(idx([base.slice(0, 9).concat([20260710], base.slice(10), [30000000])]));
eq('card: an exact time months after the employer\'s day is not used', /data-t=/.test(S.card(july[0])), false);
eq('card: the day label is the employer\'s', />\d+mo<\/time>/.test(S.card(july[0])), true);
const fourMo = el({ 'data-t': now() - 3 * 3600 }, '4mo'), twoW = el({ 'data-t': now() - 600 }, '2w'), twoD = el({ 'data-t': now() - 600 }, '2d');
page = [fourMo, twoW, twoD]; S.freshen();
eq('freshen: a row built as "4mo" stays "4mo"', [fourMo.textContent, fourMo.cls.new], ['4mo', undefined]);
eq('freshen: "2w" and "2d" stay', [twoW.textContent, twoD.textContent], ['2w', '2d']);
const ck = el({ 'data-ck': now() - 12 * 60 }, 'Nov 26, 14:03 UTC'), ckOld = el({ 'data-ck': now() - 30 * 3600 }, 'Nov 25, 02:00 UTC');
S.freshen({ querySelectorAll: (sel) => (sel === 'time[data-ck]' ? [ck, ckOld] : []) });
eq('checked: 12 minutes ago, not marked new', [ck.textContent, ck.cls.new], ['12 minutes ago', undefined]);
eq('checked: over a day keeps the date', ckOld.textContent, 'Nov 25, 02:00 UTC');

/* "New today" and "H-1B sponsor" for a visitor without answers (1 Dec 2026): card() draws them from the row, as the build does in its cards */
const ymd = (ms) => { const d = new Date(ms); return d.getUTCFullYear() * 10000 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate(); };
const seenRow = (hoursAgo) => S.expand(idx([base.slice(0, 9).concat([ymd(clock)], base.slice(10), [0, Math.floor((clock - hoursAgo * 3600000) / 60000)])]))[0];
const fresh3 = S.card(seenRow(3));
eq('card: first seen 3 hours ago and dated that day -> New today', /class="pill fitb nw"[^>]*>New today<span class="fx"> · apply early<\/span>/.test(fresh3), true);
eq('card: an employer the page has not said about waits for the H-1B list, which is asked for', [/data-fw="1"/.test(fresh3), /H-1B/.test(fresh3), S.asked() > 0], [true, false, true]);
eq('card: first seen 30 hours ago -> no New today', /New today/.test(S.card(seenRow(30))), false);
S.h1bSeed({ Acme: [120, 2026] });
const h1 = S.card(seenRow(3));
// 23 Dec 2026: "Past H-1B filings", not "H-1B sponsor": the filings are the employer's, the posting does not say it sponsors (build.py h1b_say)
eq('card: Past H-1B filings from the list, after New today, with its source', /fitb nw.*<span class="pill fitb h1b" title="Acme had 120 certified H-1B filings in FY 2026 \(US Department of Labor\)\. This posting doesn’t confirm sponsorship\.">Past H-1B filings<\/span>/.test(h1), true);
eq('card: no "H-1B sponsor" left', /H-1B sponsor/.test(h1), false);
const visa = S.card(S.expand(Object.assign(idx([base.slice(0, 12).concat([[0]], base.slice(13), [0, Math.floor((clock - 3 * 3600000) / 60000)])]), { x: ['Visa sponsorship'] }))[0]);
eq('card: a posting that mentions sponsorship says so instead', /<span class="pill fitb h1b" title="The posting offers visa sponsorship or says it may be possible\. Acme had 120[^"]*">Visa sponsorship<\/span>/.test(visa), true);
eq('card: drawn whole, nothing waits', [/data-fb="1"/.test(h1), /data-fw/.test(h1)], [true, false]);
const other = S.expand({ c: ['Other'], k: ['engineering'], l: [''], t: [], p: [], x: [], e: [''], g: [0], r: [base] })[0];
S.h1bAll();
eq('card: an employer not on the whole list has no H-1B mark and does not wait', [/H-1B|data-fw/.test(S.card(other)), /data-fb="1"/.test(S.card(other))], [false, true]);
/* the build's hidden "New today" (build.py new_mark) is shown by the visitor's clock */
const nw = Object.assign(el({ 'data-seen': now() - 5 * 3600 }, 'New today'), { hidden: true, title: '' }), nwOnly = { querySelectorAll: (sel) => (sel === '.fitb.nw[data-seen]' ? [nw] : []) };
S.freshen(nwOnly);
eq('New today: shown under 24 hours by the visitor\'s clock, the hours in its tip', [nw.hidden, /5 hours ago/.test(nw.title)], [false, true]);
clock += 20 * 3600000; S.freshen(nwOnly);
eq('New today: hidden once 24 hours have passed', nw.hidden, true);
const behind = Object.assign(el({ 'data-seen': now() + 2 * 3600 }, 'New today'), { hidden: true, title: '' });
S.freshen({ querySelectorAll: (sel) => (sel === '.fitb.nw[data-seen]' ? [behind] : []) });
eq('New today: a clock two hours behind shows nothing', behind.hidden, true);

/* the pay as a card shows it: the same words as build.py pay_shown (21 Dec 2026: Mexican pesos stood on cards as dollars) */
[['$152K - $239K', '$152K - $239K'], ['$23 - $23 an hour', '$23 an hour'], ['$0 - $125 an hour', 'Up to $125 an hour'], ['MXN 600K - MXN 815K', 'MXN 600K - 815K'],
  ['MXN 100,000 - MXN 120,000 a month', 'MXN 100,000 - 120,000 a month'], ['CA$90K - CA$110K', 'CA$90K - CA$110K'], ['US$95K - US$105K', 'US$95K - US$105K'], ['BRL 95K', 'BRL 95K']]
  .forEach((x) => eq('pay: ' + x[0], S.payShown(x[0]), x[1]));

/* 23 Dec 2026: the home window wraps long places and pay. The For you tab maps rows through the same renderer as the dial. */
const homeCard = new Function('card', 'payShown', cut('esc') + '\n' + cut('homeCard') + '\nreturn homeCard;')(S.card, S.payShown);
const homeLong = rows[0].slice();
homeLong[3] = 'Atlanta, GA; Boston, MA; Chicago, IL; Denver, CO; Dallas, TX; New York, NY & remote';
homeLong[8] = 'CA$100,000 - CA$120,000 a year plus bonus';
homeLong[24] = ['US'];
const homeHtml = [rows[0], homeLong].map(homeCard)[1];
eq('home window: the last place is still there and escaped', homeHtml.includes('New York, NY &amp; remote</span>'), true);
eq('home window: the whole pay', homeHtml.includes(homeLong[8]), true);
eq('home window: map arguments do not add a place or badge', /more location|pill acc/.test(homeHtml), false);

/* the order of the home page's window (21 Dec 2026: IT and office vacancies first): homePick() gives the rows build.py home_pick() gives, on the list written
   beside that function (HOME_CASE), so the live refresh never changes the order the page was built with */
const homePick = new Function(cut('homePick') + '\nreturn homePick;')();
const HC = JSON.parse((/\nHOME_CASE = (\{[\s\S]*?\})\n_hr = /.exec(fs.readFileSync(path.join(__dirname, 'build.py'), 'utf8')) || [])[1]);
const hrows = HC.rows.map((r) => ({ slug: r[0], co: r[1], g: r[2], ts: HC.now - r[3], pay: !!r[4], k: r[5] })), slugsOf = (rows) => rows.map((r) => r.slug);
Object.keys(HC.want).forEach((k) => eq('home window: ' + k + ' rows as build.py picks them', slugsOf(homePick(hrows, +k, HC.now)), HC.want[k]));
eq('home window: the same rows in any order of arrival', slugsOf(homePick(hrows.slice().reverse(), 7, HC.now)), HC.want[7]);
eq('home window: no IT at all, the others fill it', slugsOf(homePick(hrows.filter((r) => r.g), 7, HC.now)), ['ip-1', 'accountant', 'tax', 'cook', 'care-partner']);
eq('home window: a paid place above keeps its employer out of the rows', slugsOf(homePick(hrows, 6, HC.now, [hrows[4]])).slice(0, 2), ['swe-new', 'sec']);
const late = { slug: 'late', co: 'Newest', g: 2, ts: HC.now, pay: true, k: ['z1'] };
eq('home window: a job of another field that has just come in does not take the top', slugsOf(homePick(hrows.concat([late]), 7, HC.now)), ['data-pay', 'swe-new', 'sec', 'pm', 'ip-1', 'accountant', 'late']);

/* skills on your resume / to grow: the resume made in the builder marks a job's skills */
const R = new Function('esc', "var mySkills = ['SQL'], cvText = 'backend engineer\\nbuilt a payments api in python on aws\\ngo-to-market with c++ and node.js', cvSkillsLine = { python: 1, r: 1 }, haveMemo = {}, knowsSkills = true;" +
  ['have', 'tagPills'].map(cut).join('\n') + '\nreturn { have: have, tagPills: tagPills };')(function (x) { return String(x); });
eq('resume: a skill named in the text', [R.have('Python'), R.have('AWS'), R.have('C++'), R.have('Node.js')], [true, true, true, true]);
eq('resume: a skill picked in the answers', R.have('SQL'), true);
eq('resume: a two-letter name only from the skills line ("go-to-market" is not Go)', [R.have('Go'), R.have('R')], [false, true]);
eq('resume: not there', [R.have('Java'), R.have('Kubernetes')], [false, false]);
eq('resume: the skills you have first, the rest "to grow"', R.tagPills(['Go', 'Java', 'Python', 'AWS']),
  '<span class="pill have" title="On your resume">✓ Python</span><span class="pill have" title="On your resume">✓ AWS</span><span class="pill grow" title="To grow: not on your resume yet">Go</span>');
console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
