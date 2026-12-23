/* Node tests for the CSV import of My jobs in assets/site.js (23 Dec 2026). Usage: TZ=America/Chicago node myjobs_test.js [path to site.js]
   The import (cleanUrl … importCsv) and the export's cell() are cut out of site.js and run here with a list of jobs of their own. */
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.resolve(process.argv[2] || path.join(__dirname, 'assets', 'site.js')), 'utf8');
const from = src.indexOf('    var cleanUrl = function'), to = src.indexOf('    var addNote = function');
if (from < 0 || to < from) throw new Error('site.js: the import of My jobs was not found');
const cellLine = src.split('\n').find((l) => /var cell = function \(c\)/.test(l));
if (!cellLine) throw new Error('site.js: the export cell() was not found');
const make = new Function('location', 'P', 'jobs', src.slice(from, to) + cellLine + '\nreturn { parseCsv: parseCsv, importCsv: importCsv, cell: cell };');
let pass = 0, fail = 0;
function eq(name, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) pass++; else { fail++; console.log('FAIL: ' + name + '  -> ' + JSON.stringify({ got: got, want: want })); } }
const loc = { origin: 'https://jobseveryhour.com' };

let jobs = {}, f = make(loc, '', jobs);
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

// a file with the column names and no rows, and one without the columns
eq('header only', f.importCsv('Title,Company\n'), { add: 0, had: 0, none: true });
eq('no such columns', f.importCsv('Name,Place\nA,B\n'), { add: 0, had: 0, bad: true });
eq('empty file', f.importCsv(''), { add: 0, had: 0, bad: true });

console.log('myjobs_test.js: ' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
