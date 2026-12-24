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
var pdfPage = new Function(part('pdfPage', 'pdfText') + 'return pdfPage;')();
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
const sheet = new Function('esc', ex[0] + '\n' + part('linesOf','PLAIN') + 'return sheetHtml;')(String);
const parse = require('./assets/tools').parseResume;
for (const record of require('./tests/resume/answers15').slice(-12)) {
  for (const tpl of templates) {
    const rows = sheet({...blank(), ...record}, tpl)
      .replace(/<\/strong><span>/g, '\t').replace(/<div class="pv-when">([^<]+)<span>/g, '$1\n')
      .replace(/<\/(?:p|h2|h3|div|li|b)>/g, '\n').replace(/<\/strong><b>|<\/span><span>/g, '\n')
      .replace(/<li>/g, '• ').replace(/<[^>]*>/g, '').trim().split(/\n+/);
    const items = rows.flatMap((row,i) => row.split('\t').map((s,j) => run(j ? 480 : 30, 740 - 14*i, s)));
    const got = Object.fromEntries(Object.entries(parse(pdfPage(items))).filter(([,v]) => v.length));
    ok('PDF round trip: ' + tpl + ', ' + record.name, require('util').isDeepStrictEqual(got, record), true);
  }
}
console.log('resume_content_test.js: ' + pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
