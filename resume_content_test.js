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
console.log('resume_content_test.js: ' + pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
