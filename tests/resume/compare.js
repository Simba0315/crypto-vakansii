/* node tests/resume/compare.js [tools.js resume.js]
   Compare every nonempty hand-labelled field, including the position of each record.
   A list of skills or the bullets of one job count as one builder field. Wrong means
   misplaced or malformed. Lost means at least one word/number is missing from ALL fields.
   Report unexpected nonempty fields separately, so the denominator stays fixed. */
var fs = require('fs'), path = require('path'), cases = require('./cases');
var T = require(path.resolve(process.argv[2] || path.join(__dirname, '../../assets/tools.js')));
var js = fs.readFileSync(process.argv[3] || path.join(__dirname, '../../assets/resume.js'), 'utf8');
var counts = { right: 0, wrong: 0, lost: 0, extra: 0 };

// Run the actual page reader with local pdf.js text items, including their original reading order.
function read(rows) {
  if (typeof rows[0] === 'string') return Promise.resolve(rows.join('\n'));
  var items = [];
  rows.forEach(function (row, i) {
    for (var j = 0; j < row.length; j += 2) {
      items.push({ str: row[j + 1], transform: [10, 0, 0, 10, row[j], 740 - i * 16], width: row[j + 1].length * 5 });
    }
  });
  var page = { getTextContent: function () { return { items: items }; } };
  var doc = { numPages: 1, getPage: function () { return Promise.resolve(page); } };
  var lib = { getDocument: function () { return { promise: Promise.resolve(doc) }; } };
  var pdf = new Function('window', js.slice(js.indexOf('  var pdfLib ='), js.indexOf('  var useImport =')) + 'return pdfText;')({ pdfjsLib: lib });
  return pdf(new ArrayBuffer(0), []);
}
function fields(record) {
  var out = {};
  function walk(o, key) {
    if (key === 'unplaced') return; // A warning is not a filled field.
    if (typeof o === 'string') { if (o.trim()) out[key] = o; return; }
    Object.keys(o).forEach(function (k) { walk(o[k], key ? key + '.' + k : k); });
  }
  walk(record, '');
  return out;
}
function words(s) { return s.toLowerCase().match(/[a-z0-9À-ž]+/g) || []; }
function score(example, i, input) {
  var got = fields(T.parseResume(input)), want = fields(example.want), notes = [];
  var all = words(Object.keys(got).map(function (k) { return got[k]; }).join(' '));
  Object.keys(want).forEach(function (k) {
    if (got[k] === want[k]) { counts.right++; return; }
    var missing = words(want[k]).filter(function (w) { return all.indexOf(w) < 0; });
    var kind = missing.length ? 'lost' : 'wrong';
    counts[kind]++;
    notes.push(kind + ' ' + k + ' ' + JSON.stringify(got[k] || '') + ' wanted ' + JSON.stringify(want[k]) + (missing.length ? ' missing ' + missing.join(' ') : ''));
  });
  Object.keys(got).forEach(function (k) {
    if (!want[k]) { counts.extra++; notes.push('extra ' + k + ' ' + JSON.stringify(got[k])); }
  });
  if (notes.length) console.log((i + 1) + '. ' + want.name + '\n  ' + notes.join('\n  '));
}
Promise.all(cases.map(function (c) { return read(c.source); })).then(function (inputs) {
  cases.forEach(function (c, i) { score(c, i, inputs[i]); });
  console.log(cases.length + ' resumes, ' + (counts.right + counts.wrong + counts.lost) + ' fields', counts);
});
