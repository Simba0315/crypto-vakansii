/* Node test for "is anything filled in?" of the resume builder (23 Dec 2026). Usage: node resume_content_test.js [path to resume.js]
   hasContent() is cut out of assets/resume.js and run here: a resume it calls empty may be replaced by an example without a question. */
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.resolve(process.argv[2] || path.join(__dirname, 'assets', 'resume.js')), 'utf8');
const at = src.indexOf('  var hasContent = function'), end = src.indexOf('\n  };\n', at), ex = src.match(/\n  var EXTRA = [^\n]+/);
if (at < 0 || end < 0 || !ex) throw new Error('resume.js: hasContent() was not found');
const has = new Function(ex[0] + '\n' + src.slice(at, end + 6) + 'return hasContent;')();
const blank = () => ({ name: '', title: '', email: '', phone: '', place: '', links: '', summary: '', skills: '', interests: '', exp: [{ role: '', org: '', dates: '', text: '' }],
  edu: [{ what: '', org: '', dates: '' }], proj: [], cert: [], lang: [], vol: [], award: [], pub: [], course: [], ref: [] });
let pass = 0, fail = 0;
function ok(name, got, want) { if (got === want) pass++; else { fail++; console.log('FAIL: ' + name + '  -> ' + got); } }
ok('blank', has(blank()), false);
ok('spaces only', has(Object.assign(blank(), { summary: '  \n ' })), false);
ok('job title alone', has(Object.assign(blank(), { title: 'Nurse', tpl: 'modern' })), false);
ok('an added row left empty', has(Object.assign(blank(), { proj: [{ name: '', link: '', text: '' }] })), false);
['name', 'email', 'phone', 'place', 'links', 'summary', 'skills', 'interests'].forEach((k) => ok(k, has(Object.assign(blank(), { [k]: 'x' })), true));
ok('education only', has(Object.assign(blank(), { edu: [{ what: 'BA', org: '', dates: '' }] })), true);
ok('employer only', has(Object.assign(blank(), { exp: [{ role: '', org: 'Acme', dates: '', text: '' }] })), true);
['proj', 'cert', 'lang', 'vol', 'award', 'pub', 'course', 'ref'].forEach((k) => ok(k, has(Object.assign(blank(), { [k]: [{ name: 'x' }] })), true));
ok('an old resume without the newer lists', has({ name: '', exp: [], edu: [] }), false);
function part(start, end) {
  var a = src.indexOf('  var ' + start + ' ='), b = src.indexOf('  var ' + end + ' =', a);
  if (a < 0 || b < 0) throw new Error('Cannot find ' + start);
  return src.slice(a, b);
}
var pdfPage = new Function(part('HEADWORDS', 'pdfText') + 'return pdfPage;')();
function run(x, y, s) { return { transform: [10, 0, 0, 10, x, y], str: s, width: 5 * s.length }; }
ok('PDF: read each column down, keeping dates beside jobs', pdfPage([
  run(200, 80, 'Experience'), run(480, 60, '2021 – now'), run(200, 60, 'Cook, Diner'), run(200, 40, '• Opened early'),
  run(30, 80, 'Skills'), run(30, 60, 'Prep'), run(30, 40, 'Grill')
]), 'Skills\nPrep\nGrill\nExperience\nCook, Diner 2021 – now\n• Opened early');
ok('PDF: columns with different line spacing', pdfPage([
  run(30, 80, 'Skills'), run(200, 76, 'Education'), run(30, 66, 'SQL'), run(200, 56, 'City College'), run(30, 52, 'Excel'), run(200, 36, 'BS 2022')
]), 'Skills\nSQL\nExcel\nEducation\nCity College\nBS 2022');
ok('PDF: dates by themselves are not a second column', pdfPage([
  run(30, 80, 'A'), run(420, 80, '2021 – now'), run(30, 60, 'B'), run(420, 60, 'Mar 2019 – Feb 2021'), run(30, 40, 'C'), run(420, 40, 'Summer 2018')
]), 'A 2021 – now\nB Mar 2019 – Feb 2021\nC Summer 2018');
ok('PDF: a right-aligned city stays in the employer row with a tab', pdfPage([
  run(30, 80, 'A'), run(420, 80, 'Salem, OR'), run(30, 60, 'B'), run(420, 60, 'Bend, OR'), run(30, 40, 'C'), run(420, 40, 'Albany, OR')
]), 'A\tSalem, OR\nB\tBend, OR\nC\tAlbany, OR');
ok('PDF: wrap an unfinished employer before its right-hand date', pdfPage([
  run(30,90,'Director · High Peak (formerly'),run(230,90,'2018 – 2020'),run(30,76,'Summit Inc.), Dover, DE')
]), 'Director · High Peak (formerly Summit Inc.), Dover, DE 2018 – 2020');
ok('PDF: finish a school name before its date', pdfPage([
  run(30,90,'BS, University of'),run(230,90,'2019'),run(30,76,'Oregon')
]), 'BS, University of Oregon 2019');
ok('PDF: an ordinary duty still follows the date', pdfPage([
  run(30,90,'Driver · Fleet'),run(230,90,'2019 – Present'),run(30,76,'Deliveries across Oregon')
]), 'Driver · Fleet 2019 – Present\nDeliveries across Oregon');
function runf(x, y, s, f, w) { return { transform: [10, 0, 0, 10, x, y], str: s, width: w || 5 * s.length, fontName: f }; }
ok('PDF: a point that wraps after a figure is one point', pdfPage([
  runf(30,130,'Experience','b',60), runf(30,116,'Sales Manager, Northstar','b',130),
  runf(42,102,'Lead 9 account executives; revenue grew from $6M to $9.5M in','a',395), runf(42,90,'two years','a',50),
  runf(42,74,'Brought forecast accuracy to within 5% for 7 quarters in a row','a',400), runf(42,62,'with weekly deal reviews','a',140),
  runf(42,46,'Hired and coached 5 reps through a 30-day ramp plan','a',300), runf(42,30,'Rolled out call reviews and lifted the win rate','a',280)
]), 'Experience\nSales Manager, Northstar\n• Lead 9 account executives; revenue grew from $6M to $9.5M in two years\n• Brought forecast accuracy to within 5% for 7 quarters in a row with weekly deal reviews\n• Hired and coached 5 reps through a 30-day ramp plan\n• Rolled out call reviews and lifted the win rate');
ok('PDF: a bold certificate and its issuer in plain letters stay two lines', pdfPage([
  runf(30,90,'Certifications','b',80), runf(30,76,'MEDDICC Practitioner','b',130), runf(30,64,'MEDDICC Academy','a',95), runf(30,52,'2023','a',25)
]), 'Certifications\nMEDDICC Practitioner\nMEDDICC Academy\n2023');
ok('PDF: the question about a second resume is asked where it can be seen', /by\.offsetParent\) \{ by = said/.test(src), true);
var months = new Function(part('MON', 'union') + 'return months;')();
ok('read panel: ISO month boundaries', months('2021-03 – 2022-02'), 12);
ok('read panel: short years', months("Nov '19 – Feb '20"), 4);
var notes = new Function('esc', part('importNotes', 'useImport') + 'return importNotes;')(function (s) { return s.replace(/</g, '&lt;'); });
ok('review shows the missing line as text', notes({ unplaced: ['<available>'] }).indexOf('&lt;available>') >= 0, true);
const personal = notes({unplaced:['PERSONAL DETAILS','Date of Birth: <date>','DECLARATION','Place: Chennai']});
ok('review explains omitted personal sections and escapes their text',
  personal.includes('birth dates') && personal.includes('&lt;date>') && personal.includes('Place: Chennai'), true);
const authorization = 'Authorized to work in the US for any employer';
const indeed = notes({unplaced:[authorization]});
ok('review explains work authorization and keeps the original line',
  indeed.includes('separate question') && indeed.includes(authorization), true);
ok('ordinary review has no personal warning', notes({unplaced:['Old address']}).includes('birth dates'), false);
var importBody = part('useImport', 'hasContent');
var education = new Function('r', 'var data = {};\n' + importBody.slice(importBody.indexOf('    data.edu ='), importBody.indexOf("    ['proj',")) + 'return data.edu;');
var student = require('./assets/tools.js').parseResume('Education\nBA, Reed Hill College, 2025\nGPA: 3.8\nRelevant Coursework: Design, Editing');
ok('import keeps GPA with the degree', education(student)[0].what, 'BA, GPA: 3.8');
ok('review keeps the full course list', notes(student).indexOf('Relevant Coursework: Design, Editing') >= 0, true);
// Exercise the builder's actual section orders and the PDF reader's column joins.
// Simulate positioned text runs, without a browser or a PDF download.
const templates = new Function(part('TPLS','COLS') + 'return TPLS;')();

const textSource = src.slice(src.indexOf('  var asText ='), src.indexOf('// the score on the site'));
const wordSource = src.slice(src.indexOf('  var LOOK ='), src.indexOf('/* docx:end'));
const {sheet, plain, word} = new Function('esc','paperOf', part('LISTS','emptyOf') + part('SECNAME','fill') +
  part('linesOf','PLAIN') + textSource + wordSource +
  'return {sheet:sheetHtml, plain:asText, word:docxOf};')(String, ()=>'letter');
// docxOf writes uncompressed XML. Only a tab inside a run is visible in Word.
function wordText(data) {
  const xml = Buffer.from(word(data)).toString().match(/<w:body>[\s\S]*?<\/w:body>/)[0];
  return xml.match(/<w:p>[\s\S]*?<\/w:p>/g).map(p=>p.replace(/<w:numPr>/g, '• ')
    .replace(/<w:tab\/>/g, '\t').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&')
    .replace(/&apos;/g, "'").replace(/&quot;/g, '"')).join('\n');
}
// A half-filled row (25 Dec 2026): a school with no degree was printed as ", Lincoln High School" on the sheet, and so in the PDF; a space
// left in a field made " · Acme"; an award with only a year was in Word and not on the sheet. The three outputs now print the same rows.
const half = {...blank(), tpl: 'modern', name: 'Ana Ruiz', email: ' ', phone: '(555) 010-0100', links: ' , ana.example', edu: [{what: '', org: 'Lincoln High School', dates: '2024'}, {what: '', org: '', dates: '2020'}],
  exp: [{role: ' ', org: 'Acme', dates: '', text: ''}], cert: [{name: '', org: 'Red Cross', date: '2025'}], lang: [{name: 'Spanish', level: ' '}], award: [{name: ' ', org: '', date: '2023'}], ref: [{name: '', org: '', contact: '(555) 010-0199'}]};
for (const [k, out] of [['sheet', sheet(half, 'modern').replace(/<[^>]+>/g, '\n')], ['word', wordText(half)], ['text', plain(half)]]) {
  const lines = out.split(/[\n\t]/).map(s => s.trim()).filter(Boolean);
  ok(k + ': no loose comma, dot or bracket around an empty field', lines.filter(s => /^[,·–]|[,·–(]$|·\s*·|\(\s*\)/.test(s)).join(' | '), '');
  ok(k + ': the rows with something to say, and no others', ['(555) 010-0100 · ana.example', 'Lincoln High School', 'Acme', 'Red Cross', 'Spanish', '(555) 010-0199'].every(s => lines.includes(s)) && !/2020|2023/.test(out), true);
}
const parse = require('./assets/tools').parseResume;
const prepare = new Function('window',part('prepareImport','useImport') + 'return prepareImport;')({HRNT:require('./assets/tools')});
prepare(student);
ok('send separate subject lists to Courses',student.course.map(c=>c.name).join(', '),'Design, Editing');
ok('no second copy of courses in review',student.unplaced.length,0);
const applicant = parse('Work Experience\nPark Ranger\nCounty Parks\n01/2020 - Present\nSupervisor: Pat Cole (303-555-0199)\nLed park tours.');
prepare(applicant);
ok('leave supervisor contact details off the sheet',plain({...blank(),...applicant},true).includes('555-0199'),false);
ok('keep the job duties',applicant.exp[0].text,'Led park tours.');
ok('explain and show private details in review',notes(applicant).includes('supervisor details') && notes(applicant).includes('555-0199'),true);
const contracts = parse(require('./tests/resume/round19_in')[1]);
ok('separate dates override a range in the agency name',parse(plain(contracts,true)).exp[1].dates, '07/2023 – 01/2024');
function sheetText(record, tpl) {
  const rows = sheet({...blank(), ...record}, tpl)
    .replace(/<\/strong><span>/g, '\t').replace(/<div class="pv-when">([^<]+)<span>/g, '$1\n')
    .replace(/<\/(?:p|h2|h3|div|li|b)>/g, '\n').replace(/<\/strong><b>|<\/span><span>/g, '\n')
    .replace(/<\/strong><ul>/g, '\n').replace(/<li>/g, '• ').replace(/<[^>]*>/g, '').trim().split(/\n+/);
  const items = rows.flatMap((row,i) => row.split('\t').map((s,j) => run(j ? 480 : 30, 740 - 14*i, s)));
  return pdfPage(items);
}
for (const record of require('./tests/resume/answers15').slice(-12)) {
  for (const tpl of templates) {
    const got = Object.fromEntries(Object.entries(parse(sheetText(record, tpl))).filter(([,v]) => v.length));
    ok('PDF round trip: ' + tpl + ', ' + record.name, require('util').isDeepStrictEqual(got, record), true);
  }
}
const samples = require('./tests/resume/form18');
const filled = data => Object.fromEntries(Object.entries(data).filter(([,v]) => v.length));
const same = require('util').isDeepStrictEqual;
const layouts = ['classic','student','hybrid','functional','timeline'];
ok('forty completed forms', samples.length, 40);
for (const tpl of ['plain', 'word', ...layouts]) {
  let count = 0;
  for (const [index, record] of samples.entries()) {
    const data = {...blank(), ...record};
    const text = tpl === 'plain' ? plain(data,true) : tpl === 'word' ? wordText(data) : sheetText(data,tpl);
    const got = filled(parse(text)), want = filled(record);
    if (same(got, want)) count++;
    else if (process.env.RESUME_DETAILS) console.log(tpl, index+1, JSON.stringify(Object.fromEntries(
      Object.keys({...got,...want}).filter(k=>!same(got[k],want[k])).map(k=>[k,got[k]]))), JSON.stringify(text));
  }
  console.log(tpl, count + '/' + samples.length);
  ok('form round trip: '+tpl, count, samples.length);
}
// the time worked up to now grows with the calendar: the same resume on other days ("5 yrs" in December, "5 yrs 1 mo" on 1 January)
const Today = Date;
for (const day of ['2026-12-15', '2027-01-01', '2027-02-10', '2027-03-10', '2027-12-10', '2028-01-05', '2029-02-03']) {
  const at = new Today(day + 'T12:00:00Z').getTime();
  global.Date = class extends Today { constructor(...a) { if (a.length) super(...a); else super(at); } static now() { return at; } };
  for (const tpl of layouts) ok('form round trip on ' + day + ': ' + tpl, samples.filter(r => same(filled(parse(sheetText({...blank(), ...r}, tpl))), filled(r))).length, samples.length);
}
global.Date = Today;
const oldJob = parse('Experience\nVice President, Finance, Blue Industries, Inc., Boston, MA | 2018 – 2020');
ok('older sheet with a department', oldJob.exp[0].role, 'Vice President, Finance');
ok('commas in the company', oldJob.exp[0].org, 'Blue Industries, Inc., Boston, MA');
ok('employer only on an older sheet', parse('Experience\nCove Studio | Jan 2023 – May 2023').exp[0].org, 'Cove Studio');
const combined = parse("Licenses & Certifications\nCDL Class B Driver's License, June 2021 – June 2024");
ok('license stays in its section', combined.exp.length, 0);
ok('retain the whole license term', combined.cert[0].date, 'June 2021 – June 2024');
const datedTraining = parse('Certifications\nSafety Training\tJune 2021 – June 2024');
ok('a certificate with a date column is not a heading', datedTraining.cert[0].name, 'Safety Training');
const qualifications = parse('Qualifications\nServer @ Atlas Hotel\t2020 – current\n- Handled orders.');
ok('a tab and dates alone do not imply a certificate', qualifications.exp[0].org, 'Atlas Hotel');
const timeline = parse(pdfPage([run(30,80,'Experience 4 yrs'),run(30,60,'2020 – 2023'),run(250,60,'Fast Freight'),
  run(30,40,'4 yrs'),run(250,40,'Driver'),run(265,20,'• Plan routes.')]));
ok('timeline columns with shared baselines', same(timeline.exp, [
  {role:'Driver',org:'Fast Freight',dates:'2020 – 2023',text:'Plan routes.'}]), true);
ok('one-word name above a job and town', parse('Priya\nCashier\nAlbany').name, 'Priya');
// PDFs printed by Chrome from our own pages (24 Dec 2026): no list dots, letters set apart, a column of dates, a column beside the main one.
const printed = JSON.parse(fs.readFileSync(path.join(__dirname, 'tests/resume/pdf_items.json'), 'utf8'));
[['harvard', 'Henry Walsh', ['Business Analyst|Crestview Consulting Group', '*', 'Data Intern|Back Bay Analytics']],
 ['timeline', 'Lucas Romero', ['Warehouse Supervisor, Night Shift|Crossroads Distribution', 'Lead Warehouse Associate|Hoosier Logistics', 'Warehouse Associate|Hoosier Logistics']],
 ['side', 'Hannah Weiss', ['Sales Manager|Northstar Software', 'Senior Account Executive|Lakes Data Systems', 'Sales Development Representative|Twin Rivers Software']]].forEach(([n, name, jobs]) => {
  const r = parse(printed[n].map((p) => pdfPage(p.map(([x, y, w, h, t]) => ({ transform: [h, 0, 0, h, x, y], width: w, str: t })))).join('\n\f\n'));
  ok('printed PDF, ' + n + ': name', r.name, name);
  ok('printed PDF, ' + n + ': jobs', r.exp.length, jobs.length);
  jobs.forEach((j, i) => { if (j !== '*') ok('printed PDF, ' + n + ': job ' + (i + 1), r.exp[i] && r.exp[i].role + '|' + r.exp[i].org, j); });
  ok('printed PDF, ' + n + ': every job has its points', r.exp.every((e) => e.text.split('\n').length > 1), true);
});
ok('employer above the role of a dated job', same(parse('Ann Lee\n\nExperience\nCrossroads Distribution\nWarehouse Supervisor\nMay 2020 – Jun 2022\n• Led a team of nine.').exp.map((e) => [e.role, e.org]), [['Warehouse Supervisor', 'Crossroads Distribution']]), true);
// Keep the corpus check independent of the form examples and its counting unchanged.
// Run the same CLI in this process to avoid holding two copies of Node in memory.
const tripSource = fs.readFileSync(path.join(__dirname,'tests/resume/round_trip.js'), 'utf8');
let trip = '';
new Function('global','process','require','console',tripSource)({}, {argv:[null,null,__dirname]}, require,
  {log: (...parts)=>{ trip += parts.join(' ') + '\n'; }});
const counts = trip.match(/\d+/g).map(Number);
ok('at least 99% of named imports survive the sheet', counts[0] >= 1045 && counts[1] >= counts[0] * .99, true);
console.log('resume_content_test.js: ' + pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
