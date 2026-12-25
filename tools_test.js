/* Node tests for the pure logic in assets/tools.js. Usage: node test_tools.js <path to tools.js> [path to skills.json] */
const path = require('path'), fs = require('fs');
const T = require(path.resolve(process.argv[2]));
let pass = 0, fail = 0;
function ok(name, cond, extra) { if (cond) pass++; else { fail++; console.log('FAIL: ' + name + (extra !== undefined ? '  -> ' + JSON.stringify(extra) : '')); } }
function eq(name, a, b) { ok(name, JSON.stringify(a) === JSON.stringify(b), { got: a, want: b }); }
function near(name, a, b, tol) { ok(name, typeof a === 'number' && Math.abs(a - b) <= (tol || 1e-9), { got: a, want: b }); }

/* numbers */
eq('num plain', T.num('85000'), 85000);
eq('num commas', T.num('85,000'), 85000);
eq('num $ and k', T.num('$85k'), 85000);
eq('num m', T.num('1.2m'), 1200000);
eq('num decimal comma', T.num('12,5'), 12.5);
eq('num percent', T.num('5%'), 5);
eq('num spaces', T.num(' 1 250 000 '), 1250000);
ok('num empty is NaN', isNaN(T.num('')));
ok('num junk is NaN', isNaN(T.num('abc')));
ok('num null is NaN', isNaN(T.num(null)));
eq('num negative', T.num('-3.5'), -3.5);
eq('num big commas + decimals', T.num('1,234,567.89'), 1234567.89);
eq('roundTo 1.005', T.roundTo(1.005, 2), 1.01);
eq('roundTo 2.675', T.roundTo(2.675, 2), 2.68);
eq('roundTo -1.005', T.roundTo(-1.005, 2), -1.01);
eq('roundTo tiny negative is 0 not -0', Object.is(T.roundTo(-0.0001, 2), 0), true);
eq('money', T.money(1234.5, '$', 2), '$1,234.50');
eq('money 0 dp', T.money(85000, '$', 0), '$85,000');
eq('money negative', T.money(-1200, '€', 0), '−€1,200');
eq('money NaN', T.money(NaN, '$', 0), '—');
eq('fmt', T.fmt(2080), '2,080');

/* take-home pay, US 2026: worked by hand from the IRS brackets (Rev. Proc. 2025-32) and the SSA wage base */
let th = T.takeHome('60000', 'single', '');
near('take-home 60k single: federal', th.fed, 5020); near('60k single: social security', th.ss, 3720); near('60k single: medicare', th.med, 870);
near('60k single: net', th.net, 50390); near('60k single: marginal', th.marg, 0.12);
th = T.takeHome('150000', 'joint', '0'); near('150k joint: federal', th.fed, 15340); near('150k joint: social security', th.ss, 9300);
th = T.takeHome('300000', 'single', ''); near('300k single: federal', th.fed, 68134.25, 1e-6); near('300k single: ss capped at the wage base', th.ss, 11439);
near('300k single: medicare with the 0.9% above 200k', th.med, 5250);
th = T.takeHome('60000', 'single', '10000'); near('pre-tax 401(k) lowers the taxable income', th.taxable, 33900); near('but not FICA', th.ss, 3720);
near('15k single: nothing taxable after the standard deduction', T.takeHome('15000', 'single', '').fed, 0);
eq('take-home: contributions above the salary', T.takeHome('60000', 'single', '70000'), null);
eq('take-home: empty salary', T.takeHome('', 'single', ''), null);

ok('cover letter: one skill reads as one', /My strongest skill is Python\./.test(T.coverLetter({ title: 'Engineer', company: 'Acme', name: 'Alex', skills: 'Python', tone: 'direct' })));

/* state tax, against sums worked out by hand; the states come from the built page */
{
  const page = path.join(path.dirname(process.argv[3] || ''), '..', 'tools', 'take-home-pay', 'index.html');
  if (process.argv[3] && fs.existsSync(page)) {
    const D = JSON.parse(/id="tl-data">(.*?)<\/script>/s.exec(fs.readFileSync(page, 'utf8'))[1]);
    ok('state tax: 51 states on the page', Object.keys(D).length === 51, Object.keys(D).length);
    [['NC', 75000, 'single', 0, 2483.775, 0], ['GA', 75000, 'single', 0, 2994, 0], ['IL', 75000, 'single', 0, 3567.7125, 0], ['IL', 300000, 'single', 0, 14850, 0], ['PA', 75000, 'single', 5000, 2302.5, 52.5],
     ['CA', 75000, 'single', 0, 2665.12, 975], ['TX', 75000, 'single', 0, 0, 0], ['IA', 75000, 'single', 0, 2198.2, 0], ['MT', 75000, 'single', 0, 2876.6, 0], ['MS', 75000, 'single', 0, 2268, 0],
     ['KY', 75000, 'single', 0, 2507.4, 0], ['MA', 75000, 'single', 0, 3530, 345], ['NJ', 75000, 'single', 0, 2596, 505.4], ['WA', 100000, 'single', 0, 0, 1387.2], ['AK', 100000, 'single', 0, 0, 271],
     ['MI', 75000, 'single', 0, 2936.75, 0], ['CO', 75000, 'single', 0, 2591.6, 330], ['OH', 75000, 'single', 0, 1619, 0], ['WI', 75000, 'single', 0, 2943.52, 0], ['SC', 75000, 'single', 0, 2657.32, 0], ['UT', 75000, 'single', 0, 3103.45, 0], ['MO', 75000, 'single', 0, 2533.59, 0],
     ['NY', 75000, 'single', 0, 3453, 355.2], ['NY', 150000, 'single', 0, 8291.05775, 443.11], ['NY', 300000, 'single', 0, 20002, 443.11], ['AL', 75000, 'single', 0, 3126.5, 0], ['OR', 75000, 'single', 0, 5058.625, 525],
     ['CT', 75000, 'single', 0, 3475, 375], ['CT', 300000, 'single', 0, 19750, 922.5], ['CT', 150000, 'joint', 0, 7250, 750], ['CT', 36400, 'single', 0, 925.2, 182],
     ['ME', 75000, 'single', 0, 3577.075, 375], ['ME', 46700, 'single', 0, 1666.825, 233.5], ['AR', 75000, 'single', 0, 2287.447, 0], ['AR', 150000, 'single', 0, 5349.707, 0], ['AR', 25524, 'joint', 0, 437.87, 0], ['VT', 60000, 'single', 0, 1697.6125, 0], ['VT', 120000, 'joint', 0, 3677.3, 0]].forEach(function (c) {
      const r = T.stateTax(D[c[0]], c[1], c[2], c[3]);
      near('state tax ' + c[0] + ' ' + c[1], r.tax, c[4], 0.01); near('state payroll ' + c[0] + ' ' + c[1], r.payTotal, c[5], 0.01);
    });
    near('state tax: Maryland county tax', T.stateTax(D.MD, 75000, 'single', 0).local, 2190.4, 0.01); near('state tax: Maryland state part', T.stateTax(D.MD, 75000, 'single', 0).tax, 3198.875, 0.01);
    near('state payroll: Hawaii stops at its yearly maximum', T.stateTax(D.HI, 100000, 'joint', 0).payTotal, 390, 0.01);
    near('state tax: pre-tax contributions lower it where the state allows', T.stateTax(D.NC, 75000, 'single', 5000).tax, 2284.275, 0.01);
    near('state tax: Maine Example 3, married $4,500 a week', T.stateTax(D.ME, 234000, 'joint', 0).tax, 13292, 1);
    eq('state tax: contributions above the salary', T.stateTax(D.NC, 1000, 'single', 2000), null);
  }
}

/* can a hiring system read the resume */
{
  const FILL = ' Built and ran services for paying customers and wrote the tests for them every week of the year.'.repeat(9);
  const GOOD = 'Alex Morgan\nalex@example.com · +1 415 555 0134\n\nExperience\nEngineer, Acme\nJan 2021 – Mar 2023\n-' + FILL + '\n\nEducation\nBSc, Example University\n2015 – 2018\n\nSkills\nPython, Go';
  const by = function (r) { const o = {}; r.items.forEach(function (x) { o[x.id] = x.ok; }); return o; };
  let a = T.atsCheck(GOOD, new Date(2026, 10, 19));
  eq('ats: a plain resume passes all six', [a.passed, a.total], [6, 6]);
  eq('ats: too short is not judged', T.atsCheck('one two three').error, 'short');
  eq('ats: a pair of years is not a phone number', by(T.atsCheck(GOOD.replace(' · +1 415 555 0134', '').replace('2015 – 2018', '2015 - 2018'))).phone, false);
  a = T.atsCheck(GOOD.replace('alex@example.com · ', '').replace('Experience\n', 'Where I have been\n').replace('Skills\n', 'S K I L L S\n'));
  eq('ats: no email, unknown headings', [by(a).email, by(a).headings, by(a).phone], [false, false, true]);
  eq('ats: problems come first', a.items[0].level, 'fix');
  ok('ats: names the headings it missed', /Experience, Skills/.test(a.items.filter(function (x) { return x.id === 'headings'; })[0].t));
  eq('ats: dates in no known form', by(T.atsCheck(GOOD.replace('Jan 2021 – Mar 2023', 'Spring').replace('2015 – 2018', 'Autumn'))).dates, false);
  const COLS = '\nEngineer    Skills\nAcme\tPython\nBerlin     Go\n';
  eq('ats: side-by-side lines', by(T.atsCheck(GOOD + COLS)).columns, false);
  eq('ats: two such lines are let through', by(T.atsCheck(GOOD + '\nEngineer    Skills\nAcme\tPython\n')).columns, true);
  eq('ats: bars between parts of a job line are normal', by(T.atsCheck(GOOD + '\nA | B | C\nD | E | F\nG | H | I\n')).columns, true);
  const sym = T.atsCheck(GOOD + '\n\uF0E0 alex at home\n(cid:127) item\n☎ call');
  eq('ats: icons and broken characters', [by(sym).symbols, sym.items.filter(function (x) { return x.id === 'symbols'; })[0].q.length], [false, 2]);
  eq('ats: a warning does not outrank a fix', T.atsCheck(GOOD.replace('alex@example.com · ', '') + '\n☎').items.slice(0, 2).map(function (x) { return x.id; }), ['email', 'symbols']);
}

/* pay converter */
let c = T.convertPay('50', 'hour', '40', '52', '5');
near('hourly 50 -> year', c.year, 104000);
near('hourly 50 -> month', c.month, 104000 / 12);
near('hourly 50 -> week', c.week, 2000);
near('hourly 50 -> day', c.day, 400);
c = T.convertPay('104000', 'year', 40, 52, 5);
near('year -> hour', c.hour, 50);
c = T.convertPay('6000', 'month', 37.5, 52, 5);
near('month -> year', c.year, 72000);
near('month -> hour (37.5h)', c.hour, 72000 / 1950);
c = T.convertPay('600', 'day', 40, 46, 5);
near('day rate, 46 weeks', c.year, 600 * 5 * 46);
near('day rate back to day', c.day, 600);
near('week from day rate', c.week, 3000);
c = T.convertPay('2000', 'week', 40, 52, 4);
near('4-day week: day', c.day, 500);
['hour', 'day', 'week', 'month', 'year'].forEach(function (p) {            // round trip in every unit
  const r = T.convertPay('77.77', p, 35, 48, 5), back = T.convertPay(String(r.year), 'year', 35, 48, 5);
  near('round trip ' + p, back[p], 77.77, 1e-6);
});
eq('converter: empty amount', T.convertPay('', 'hour', 40, 52, 5), null);
eq('converter: zero hours', T.convertPay('50', 'hour', 0, 52, 5), null);
eq('converter: 53 weeks rejected', T.convertPay('50', 'hour', 40, 53, 5), null);
eq('converter: 8 days rejected', T.convertPay('50', 'hour', 40, 52, 8), null);
eq('converter: negative amount', T.convertPay('-5', 'hour', 40, 52, 5), null);
near('converter: zero amount gives zeros', T.convertPay('0', 'hour', 40, 52, 5).year, 0);

/* raise */
let r = T.raise({ current: '50000', pct: '5', by: 'pct', periods: 12 });
near('raise 5% amount', r.amount, 2500); near('raise 5% new', r.next, 52500); near('raise per paycheck diff', r.payDiff, 2500 / 12);
r = T.raise({ current: '85,000', amount: '2550', by: 'amount', periods: 26 });
near('raise amount -> pct', r.pct, 3); near('biweekly before', r.payBefore, 85000 / 26); near('biweekly after', r.payAfter, 87550 / 26);
r = T.raise({ current: '72000', next: '80000', by: 'next', periods: 24 });
near('raise new -> pct', r.pct, 11.11111111, 1e-6); eq('raise pct shown to 2 places', T.plain(r.pct, 2), '11.11'); near('raise new -> amount', r.amount, 8000);
r = T.raise({ current: '60000', pct: '3', by: 'pct', inflation: '4' });
near('real raise below inflation', r.realPct, (1.03 / 1.04 - 1) * 100); ok('real raise negative', r.realPct < 0);
near('real amount', r.realAmount, 61800 / 1.04 - 60000);
r = T.raise({ current: '60000', pct: '0', by: 'pct' });
near('zero raise', r.next, 60000); ok('no inflation -> no real figure', r.realPct === undefined);
r = T.raise({ current: '60000', pct: '-10', by: 'pct' });
near('pay cut', r.next, 54000);
eq('raise: no current', T.raise({ current: '', pct: '5', by: 'pct' }), null);
eq('raise: zero current', T.raise({ current: '0', pct: '5', by: 'pct' }), null);
eq('raise: empty pct', T.raise({ current: '50000', pct: '', by: 'pct' }), null);
eq('raise: new salary below zero', T.raise({ current: '50000', amount: '-60000', by: 'amount' }), null);
eq('percent rounding 1/3', T.plain(T.raise({ current: '30000', amount: '100', by: 'amount' }).pct, 2), '0.33');
eq('percent rounding 4.995 -> 5', T.plain(T.raise({ current: '100000', amount: '4995', by: 'amount' }).pct, 2), '5');
eq('percent rounding 2/3 -> 0.67', T.plain(T.raise({ current: '30000', amount: '200', by: 'amount' }).pct, 2), '0.67');

/* offers */
let o = T.offer({ base: '120000', bonus: '10%', equity: '20000', signon: '15000', match: '4', other: '3000', pto: '25', cdays: '3', ccost: '20' });
near('offer bonus %', o.bonus, 12000); near('offer match', o.match, 4800); eq('offer work days', o.workDays, 235);
near('offer commute', o.commute, 3 * 20 * 235 / 5); near('offer yearly', o.yearly, 120000 + 12000 + 20000 + 4800 + 3000 - 2820);
near('offer first year', o.first, o.yearly + 15000); near('offer per day', o.perDay, o.yearly / 235);
o = T.offer({ base: '100000', bonus: '8000' });
near('offer bonus amount', o.bonus, 8000); near('offer no extras', o.yearly, 108000); eq('offer default work days', o.workDays, 260);
o = T.offer({});
eq('empty offer not filled', o.filled, false); near('empty offer yearly', o.yearly, 0);
o = T.offer({ base: '90000', pto: '400', cdays: '9', ccost: '10', match: '250' });
eq('pto capped', o.workDays, 0); eq('per day with no work days', o.perDay, 0); near('match capped at 100%', o.match, 90000);
let cmp = T.compareOffers([{ name: 'A', base: '100000' }, { name: 'B', base: '95000', bonus: '15%' }, {}]);
eq('compare best', cmp.best, 1); eq('compare count', cmp.count, 2); near('compare lead', cmp.lead, 9250); near('compare lead pct', cmp.leadPct, 9.25);
cmp = T.compareOffers([{ base: '100000', signon: '30000' }, { base: '110000' }]);
eq('best yearly', cmp.best, 1); eq('best first year differs', cmp.bestFirst, 0);
cmp = T.compareOffers([{ base: '100000', pto: '35' }, { base: '104000', pto: '10' }]);
eq('best per working day', cmp.bestDay, 0); eq('best yearly b', cmp.best, 1);
cmp = T.compareOffers([{}, {}]);
eq('compare nothing', cmp.best, -1);
cmp = T.compareOffers([{ base: '100000' }, {}]);
eq('compare single', [cmp.best, cmp.count, cmp.lead], [0, 1, 0]);

/* vesting and options */
eq('vest before cliff', T.vested(48000, 11, 48, 12), 0);
eq('vest at cliff', T.vested(48000, 12, 48, 12), 12000);
eq('vest month 30', T.vested(48000, 30, 48, 12), 30000);
eq('vest fully', T.vested(48000, 60, 48, 12), 48000);
eq('vest rounds down', T.vested(1000, 13, 48, 12), 270);
eq('vest no schedule', T.vested(1000, 0, 0, 0), 1000);
eq('vest no cliff', T.vested(1200, 1, 48, 0), 25);
eq('vest partial month ignored', T.vested(4800, 12.9, 48, 12), 1200);
let q = T.equity({ options: '10000', strike: '1', price: '5', fdShares: '10,000,000', multiples: ['1', '3', '10'], vestYears: '4', cliffMonths: '12', monthsIn: '24' });
near('paper value', q.paper, 40000); near('exercise cost', q.cost, 10000); near('ownership', q.ownership, 0.001); near('implied valuation', q.valuation, 50000000);
eq('vested half', q.vest.options, 5000); near('vested value', q.vest.value, 20000);
near('scenario 1x net', q.scenarios[0].net, 40000); near('scenario 3x net', q.scenarios[1].net, 140000); near('scenario 10x', q.scenarios[2].net, 490000);
near('scenario exit valuation', q.scenarios[1].exitValuation, 150000000); near('break-even multiple', q.breakEven, 0.2); near('per year', q.perYear, 10000);
q = T.equity({ options: '10000', strike: '1', price: '5', fdShares: '10000000', multiples: ['3'], rounds: '2', dilution: '20' });
near('retained after 2 rounds of 20%', q.retained, 0.64); near('diluted exit price', q.scenarios[0].price, 5 * 3 * 0.64);
near('diluted net', q.scenarios[0].net, 10000 * (9.6 - 1)); near('diluted ownership', q.scenarios[0].ownership, 0.00064); near('break-even with dilution', q.breakEven, 1 / 3.2);
q = T.equity({ mode: 'valuation', options: '20000', strike: '2', valuation: '100m', fdShares: '50m', multiples: ['0', '0.5', '1'] });
near('price from valuation', q.price, 2); near('at the money paper value', q.paper, 0);
near('0x exit', q.scenarios[0].net, 0); near('underwater exit is zero, not negative', q.scenarios[1].net, 0);
q = T.equity({ options: '1000', strike: '10', price: '4', multiples: ['1', '5'] });
near('underwater today', q.paper, 0); eq('no ownership without share count', q.ownership, null); eq('no valuation without share count', q.valuation, null);
near('underwater 5x', q.scenarios[1].net, 1000 * (20 - 10)); eq('no months -> no vesting block', q.vest, null);
eq('equity: no options', T.equity({ options: '', strike: '1', price: '5' }), null);
eq('equity: no price', T.equity({ options: '100', strike: '1', price: '' }), null);
eq('equity: valuation without shares', T.equity({ mode: 'valuation', options: '100', strike: '1', valuation: '1m' }), null);
q = T.equity({ options: '100', strike: '0', price: '5', multiples: ['abc', '', '2'] });
eq('bad multiples dropped', q.scenarios.length, 1); near('zero strike', q.paper, 500);
q = T.equity({ options: '100', strike: '1', price: '5', rounds: '3', dilution: '150', multiples: ['1'] });
ok('dilution capped below 100%', q.retained > 0 && q.retained < 1e-5);

/* time zones */
const jan = new Date(Date.UTC(2026, 0, 15, 12)), jul = new Date(Date.UTC(2026, 6, 15, 12));
eq('UTC offset', T.tzOffset('UTC', jan), 0);
eq('Kolkata +5:30', T.tzOffset('Asia/Kolkata', jan), 330);
eq('Kathmandu +5:45', T.tzOffset('Asia/Kathmandu', jan), 345);
eq('New York winter', T.tzOffset('America/New_York', jan), -300);
eq('New York summer', T.tzOffset('America/New_York', jul), -240);
eq('Berlin winter', T.tzOffset('Europe/Berlin', jan), 60);
eq('Berlin summer', T.tzOffset('Europe/Berlin', jul), 120);
eq('St Johns half hour west', T.tzOffset('America/St_Johns', jan), -210);
eq('Adelaide summer +10:30', T.tzOffset('Australia/Adelaide', jan), 630);
eq('Kiritimati +14', T.tzOffset('Pacific/Kiritimati', jan), 840);
eq('Chatham +13:45 in January', T.tzOffset('Pacific/Chatham', jan), 825);
eq('day interval simple', T.dayIntervals(540, 1020, 0), [[540, 1020]]);
eq('day interval wraps UTC midnight', T.dayIntervals(540, 1020, -480), [[1020, 1440], [0, 60]]);
eq('overnight shift', T.dayIntervals(1320, 360, 0), [[1320, 1440], [0, 360]]);
eq('same start and end', T.dayIntervals(540, 540, 0), []);
eq('full day', T.dayIntervals(0, 1440, 120), [[0, 1440]]);
eq('half-hour offset interval', T.dayIntervals(540, 1020, 330), [[210, 690]]);
let ov = T.overlap([{ start: 540, end: 1020, off: 60 }, { start: 540, end: 1020, off: -300 }]);       // Berlin 9–17 and New York 9–17 in winter
eq('Berlin/NY minutes', ov.minutes, 120); eq('Berlin/NY utc', ov.utc, [[840, 960]]);
eq('Berlin/NY in Berlin time', T.hm(ov.blocks[0].start + 60) + '-' + T.hm(ov.blocks[0].start + ov.blocks[0].len + 60), '15:00-17:00');
eq('Berlin/NY in NY time', T.hm(ov.blocks[0].start - 300) + '-' + T.hm(ov.blocks[0].start + ov.blocks[0].len - 300), '09:00-11:00');
ov = T.overlap([{ start: 540, end: 1080, off: 330 }, { start: 480, end: 1020, off: 0 }]);               // Kolkata 9–18 and London 8–17
eq('Kolkata/London minutes (half-hour zone)', ov.minutes, 270); eq('Kolkata/London utc', ov.utc, [[480, 750]]);
eq('Kolkata local start', T.hm(ov.blocks[0].start + 330), '13:30');
ov = T.overlap([{ start: 540, end: 1080, off: -480 }, { start: 420, end: 960, off: 660 }]);             // Los Angeles 9–18 and Sydney 7–16: shared time runs through midnight UTC
eq('LA/Sydney minutes', ov.minutes, 360); eq('LA/Sydney two UTC pieces', ov.utc, [[0, 120], [1200, 1440]]);
eq('LA/Sydney one block across midnight', ov.blocks, [{ start: 1200, len: 360 }]);
eq('LA/Sydney LA local', T.hm(ov.blocks[0].start - 480) + '-' + T.hm(ov.blocks[0].start + ov.blocks[0].len - 480), '12:00-18:00');
eq('LA/Sydney Sydney local', T.hm(ov.blocks[0].start + 660) + '-' + T.hm(ov.blocks[0].start + ov.blocks[0].len + 660), '07:00-13:00');
ov = T.overlap([{ start: 540, end: 1020, off: 540 }, { start: 540, end: 1020, off: -300 }]);            // Tokyo and New York: none
eq('Tokyo/NY none', [ov.minutes, ov.blocks.length], [0, 0]);
ov = T.overlap([{ start: 540, end: 1020, off: 60 }, { start: 540, end: 1020, off: 0 }, { start: 480, end: 960, off: -300 }]);   // three zones
eq('three zones', [ov.minutes, ov.utc], [180, [[780, 960]]]);
ov = T.overlap([{ start: 1320, end: 360, off: 0 }, { start: 540, end: 1020, off: 600 }]);               // night shift in UTC with Brisbane day
eq('night shift overlap', ov.minutes, 420); eq('night shift blocks', ov.blocks, [{ start: 1380, len: 420 }]);
ov = T.overlap([{ start: 540, end: 1020, off: 345 }, { start: 540, end: 1020, off: 330 }]);             // Kathmandu and Kolkata: 15 minutes apart
eq('quarter-hour zones', ov.minutes, 465);
ov = T.overlap([{ start: 540, end: 540, off: 0 }, { start: 540, end: 1020, off: 0 }]);
eq('zero-length day', ov.minutes, 0);
eq('shift to local splits at midnight', T.shift([[600, 900]], 660), [[0, 120], [1260, 1440]]);
eq('shift joins up across UTC midnight', T.shift([[0, 120], [1200, 1440]], 660), [[420, 660], [660, 780]]);
eq('shift no split', T.shift([[840, 960]], -300), [[540, 660]]);
eq('hm 24h', T.hm(810), '13:30'); eq('hm 12h', T.hm(810, true), '1:30 pm'); eq('hm midnight 12h', T.hm(0, true), '12 am'); eq('hm noon 12h', T.hm(720, true), '12 pm'); eq('hm wraps', T.hm(1500), '01:00'); eq('hm negative', T.hm(-30), '23:30');
eq('dur', [T.dur(210), T.dur(60), T.dur(120), T.dur(45), T.dur(0)], ['3 h 30 min', '1 hour', '2 hours', '45 min', '0 min']);
eq('utc label', [T.utcLabel(330), T.utcLabel(-300), T.utcLabel(0), T.utcLabel(-210), T.utcLabel(825)], ['UTC+5:30', 'UTC−5', 'UTC+0', 'UTC−3:30', 'UTC+13:45']);

/* résumé match */
const pats = T.compilePats(process.argv[3] ? JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) : [['Python', 'python'], ['PostgreSQL', 'postgres'], ['Kubernetes', 'kubernetes|\\bk8s\\b'], ['AWS', '\\baws\\b'], ['Go', 'golang|\\bgo[,/)]|[,/(] ?go\\b'], ['Kafka', '\\bkafka\\b'], ['bad', '(']]);
ok('bad pattern skipped, good ones kept', pats.length >= 6 && pats.every(function (p) { return p[1] instanceof RegExp; }));
const JD = 'Senior Backend Engineer\nWe are looking for a backend engineer to build data pipelines and payment systems. You will design data pipelines in Python and Go, run them on Kubernetes and AWS, and own payment systems end to end.\n' +
  'Requirements:\n- 5+ years building distributed systems\n- Python, PostgreSQL, Kafka\n- Experience with payment systems and distributed systems\n- Mentoring engineers, code review, on-call rotation\nNice to have: on-call rotation experience in fintech.';
const CV = 'Alex Morgan, Backend Engineer. I build payment systems in Python and PostgreSQL. At Acme I designed data pipelines processing 2 million events a day, cut costs by 30%, and ran services on AWS for 400,000 users. ' +
  'I mentor engineers and lead code review. Earlier I worked on billing and reporting tools, wrote integration tests, and improved deployment speed by 3x for a team of 12 engineers across two offices in Berlin and Lisbon.';
let mr = T.matchResume(CV, JD, pats, 'Senior Backend Engineer');
ok('match has score', mr.score > 0 && mr.score <= 100, mr.score);
ok('matched skills include Python, PostgreSQL, AWS', ['Python', 'PostgreSQL', 'AWS'].every(function (s) { return mr.matched.indexOf(s) >= 0; }), mr.matched);
ok('missing skills include Kafka and Kubernetes', ['Kafka', 'Kubernetes'].every(function (s) { return mr.missing.indexOf(s) >= 0; }), mr.missing);
ok('no skill both matched and missing', mr.matched.every(function (s) { return mr.missing.indexOf(s) < 0; }));
const termNames = mr.terms.map(function (t) { return t.term; });
ok('repeated phrase found: payment systems', termNames.indexOf('payment systems') >= 0, termNames);
ok('repeated phrase found: data pipelines', termNames.indexOf('data pipelines') >= 0, termNames);
ok('repeated phrase found: distributed systems', termNames.indexOf('distributed systems') >= 0, termNames);
ok('skills are not repeated as terms', termNames.indexOf('python') < 0, termNames);
ok('stop words are not terms', termNames.every(function (t) { return ['experience', 'requirements', 'you', 'we'].indexOf(t) < 0; }), termNames);
ok('payment systems marked found', mr.terms.filter(function (t) { return t.term === 'payment systems'; })[0].found === true);
ok('distributed systems marked missing', mr.terms.filter(function (t) { return t.term === 'distributed systems'; })[0].found === false);
ok('title fix mentions senior', mr.fixes.some(function (f) { return /Echo the job title/.test(f.t) && /senior/.test(f.d); }), mr.fixes);
ok('numbers are recognised (no "add numbers" fix)', !mr.fixes.some(function (f) { return /numbers/.test(f.t); }), mr.figures);
ok('fix lists missing skills', mr.fixes.some(function (f) { return /Kafka/.test(f.d); }));
const same = T.matchResume(JD, JD, pats, '');
eq('identical texts score 100', same.score, 100);
eq('identical texts: nothing missing', [same.missing.length, same.terms.filter(function (t) { return !t.found; }).length], [0, 0]);
const none = T.matchResume('I am a pastry chef with ten years of work in hotel kitchens. I bake bread, laminate dough, plan menus, order stock, train junior cooks and keep the kitchen spotless during service every single day of the week.', JD, pats, '');
ok('unrelated résumé scores low', none.score < 20, none.score);
// one sum for the builder and the match checker (24 Dec 2026): the skills line counts as written, and the builder's record gives the text the checker reads
eq('listed skills', Object.keys(T.listedSkills('Ann Lee\n\nTechnical Skills\nGo, Excel; Rust\n- Cash handling\n\nExperience\nCook')).join('|'), 'go|excel|rust|cash handling');
eq('listed skills on one line', Object.keys(T.listedSkills('Skills: Go, Excel.')).join('|'), 'go|excel');
eq('no skills section', Object.keys(T.listedSkills('I have good skills in talking\nand more')).length, 0);
const rec_ = { name: 'Ann Lee', title: 'Cook', email: 'ann@example.com', summary: 'Cooks well.', skills: 'Go, Excel', exp: [{ role: 'Cook', org: 'Example Diner', dates: '2020 – 2024', text: 'Ran the grill\nTrained two' }], edu: [{ what: 'GED', dates: '2018' }], cert: [{ name: 'ServSafe' }], lang: [], hide: ['edu'] };
eq('text of a builder record', T.resumeText(rec_), 'Ann Lee\nCook\nann@example.com\n\nSummary\nCooks well.\n\nSkills\nGo, Excel\n\nExperience\nCook, Example Diner | 2020 – 2024\nRan the grill\nTrained two\n\nCertifications\nServSafe');
eq('text of no record', T.resumeText(null), '');
eq('short résumé', T.matchResume('too short', JD, pats).error, 'resume');
eq('short posting', T.matchResume(CV, 'short', pats).error, 'jd');
// the posting's skills to the front of the skills line (25 Dec 2026)
{
  const post = 'We need Python and PostgreSQL on Kubernetes. Wound care is a plus. Teams ship every day.';
  const f = T.askedFirst('Figma, Python, Excel, Wound care, Kubernetes', post, pats);
  eq('asked first: the order', f && f.line, 'Python, Wound care, Kubernetes, Figma, Excel');
  eq('asked first: what was left behind', f && f.rest, ['Figma', 'Excel']);
  eq('asked first: already in front', T.askedFirst('Python, Kubernetes, Figma, Excel', post, pats), null);
  eq('asked first: none asked for', T.askedFirst('Figma, Excel, Baking, Driving', post, pats), null);
  eq('asked first: groups are left alone', T.askedFirst('Tools: Figma, Python, Excel, Kubernetes', post, pats), null);
  eq('asked first: three skills are too few', T.askedFirst('Figma, Excel, Python', post, pats), null);
  eq('asked first: an entry with commas of its own is not torn', T.askedFirst('Figma, Cloud (Azure, AWS), HTML, Excel', post + ' AWS and Excel.', pats), null);
  eq('asked first: ".NET" is not the net of net pay', (T.askedFirst('Figma, Kubernetes, .NET, Baking', 'We need Kubernetes. Work out gross and net pay every week.', [['.NET', '\\.net\\b|dotnet'], ['Kubernetes', 'kubernetes']].map(function (p) { return [p[0], new RegExp(p[1], 'i')]; })) || {}).line, 'Kubernetes, Figma, .NET, Baking');
  eq('asked first: a skill the list knows, in an enumeration', (T.askedFirst('Figma, Excel, SQL, Baking', 'We need Excel, SQL and PowerPoint.', [['Excel', /excel (?:sheets|formulas)/i], ['SQL', /\bsql\b/i]]) || {}).asked, ['Excel', 'SQL']);
  eq('asked first: beside another skill', (T.askedFirst('Figma, Excel, SQL, Baking', 'We need SQL and Excel.', [['Excel', /excel (?:sheets|formulas)/i], ['SQL', /\bsql\b/i]]) || {}).asked, ['Excel', 'SQL']);
  eq('asked first: not the verb', (T.askedFirst('Figma, Excel, SQL, Baking', 'You will excel at SQL.', [['Excel', /excel (?:sheets|formulas)/i], ['SQL', /\bsql\b/i]]) || {}).asked, ['SQL']);
  // licenses and certificates of a posting (licenses.py): what is asked, what the resume has, what is only preferred
  {
    const L = T.licPats([['BLS', 'Basic Life Support', '\\bBLS\\b|\\b[bB]asic [lL]ife [sS]upport\\b'], ['ACLS', 'Advanced Cardiac Life Support', '\\bACLS\\b'], ['PALS', 'Pediatric Advanced Life Support', '\\bPALS\\b'],
      ['RN license', 'Registered nurse license', '\\b(?:RN|[rR]egistered [nN]urse)\\b[^.;]{0,25}\\b[lL]icen[sc]\\w*'], ['BCBA', 'Board Certified Behavior Analyst', '\\bBCBA\\b']]);
    const gap = (r, j) => { const g = T.licenseGap(r, j, L); return [g.have, g.lack.map((x) => x.names.join(' or ') + (x.must ? '' : '?'))]; };
    const nurse = 'Requirements:\nCurrent RN license in Texas\nBLS required\nACLS or PALS within 90 days\nPreferred qualifications\nCCRN';
    eq('licenses: a nurse with BLS', gap('Certifications\nBasic Life Support (BLS), 2025', nurse), [['BLS'], ['RN license', 'ACLS or PALS']]);
    eq('licenses: one of two is enough', gap('RN license, Texas\nPALS', nurse), [['RN license', 'PALS'], ['BLS']]);
    eq('licenses: under "Preferred qualifications" it is a plus', gap('x', 'Requirements\nExperience\nPreferred qualifications\nMaster\u2019s degree\nExperience with SQL\nACLS'), [[], ['ACLS?']]);
    eq('licenses: a short item is no heading', gap('x', 'Requirements\nMaster\u2019s degree preferred\nBLS'), [[], ['BLS']]);
    eq('licenses: the supervisor\u2019s is not yours', gap('x', 'You will follow plans designed by a BCBA.'), [[], []]);
    eq('licenses: paid training is no demand', gap('x', 'We offer paid BLS certification.\nWe reimburse ACLS.'), [[], []]);
    const W = T.licPats([['PMP', 'Project Management Professional', '\\bPMP\\b', 'Project Management Professional (PMP)', '\\bproject\\W+management\\W+professional\\b'], ['A', 'B', '(']]);
    eq('licenses: a full name in the resume counts, a broken pattern is left out', [W.length, W[0].write, T.licenseGap('Certified project management professional, 2024', 'PMP required', W)], [1, 'Project Management Professional (PMP)', { have: ['PMP'], lack: [], seen: ['PMP'], rest: '    required' }]);
    eq('licenses: nothing asked', gap('BLS', 'Drive a van.'), [[], []]);
    // a second reader's cases, 25 Dec 2026: each word belongs to its own license
    const lack = (j) => gap('x', j)[1].join(', ');
    [['BLS required; ACLS preferred.', 'BLS, ACLS?'], ['BLS required, ACLS preferred', 'BLS, ACLS?'], ['BLS required. ACLS not required.', 'BLS'], ['BLS is required. We reimburse training costs.', 'BLS'],
      ['BLS is not mandatory', ''], ['No prior BLS certification is required.', ''], ['Preferred Qualifications:\nCertifications:\nACLS', 'ACLS?'], ['Preferred:\nPatience\nRelevant certifications: ACLS', 'ACLS?'],
      ['You must have experience working with a BCBA.', ''], ['You must be a BCBA.', 'BCBA'], ['Must have BLS, ACLS a plus', 'BLS, ACLS?'], ['Preferred: BLS; ACLS', 'BLS?, ACLS?'], ['BLS not required but preferred', 'BLS?'],
      ['BLS not required at hire but must be obtained within 30 days', 'BLS'], ['RN license required, $5,000 sign-on bonus', 'RN license'], ['BLS/ACLS certification', 'BLS, ACLS'], ['A certification is a plus (BLS, ACLS)', 'BLS?, ACLS?'],
      ['BLS certification. (Preferred)', 'BLS?'], ['Hold a clinical license (BLS, ACLS)', 'BLS or ACLS'], ['BLS required ' + 'patient care '.repeat(90), 'BLS']].forEach(([j, w]) => eq('licenses: ' + j.slice(0, 60).replace(/\n/g, ' / '), lack(j), w));
    const N = T.licPats([['CPA', 'Certified Public Accountant', '\\bCPA\\b'], ['CFA', 'Chartered Financial Analyst', '\\b(CFA)\\b(?=[^.;]{0,60}CPA)|(?:\\bCPA\\b[^.;]{0,30})\\b(CFA)\\b', 'Chartered Financial Analyst (CFA)', '\\bchartered financial analyst\\b']]);
    eq('licenses: the choice is read where a pattern takes in its neighbor', T.licenseGap('Chartered Financial Analyst, 2024', 'CPA or CFA required', N), { have: ['CFA'], lack: [], seen: ['CPA', 'CFA'], rest: '    or     required' });
    const cv = 'Ann Lee, accountant. Closed the monthly books, filed returns, prepared audits and reports for forty clients of a regional firm in Ohio since 2015. Chartered Financial Analyst. Excel daily, SQL weekly, many reports and reconciliations.';
    const ad = 'We are hiring a senior accountant for the monthly close, audits and reports. CPA or CFA required. You will prepare reports, close books, work with auditors and answer clients every week of the year.';
    const sk = [['CPA', /\bcpa\b/i], ['SQL', /\bsql\b/i]], m1 = T.matchResume(cv, ad, sk, ''), m2 = T.matchResume(cv, ad, sk, '', N);
    eq('match: a license held as the other of a choice is no missing skill', [m1.missing, m2.missing, m2.licHave, m2.licAll, m2.score > m1.score, m2.fixes.some((x) => /CPA/.test(x.d))], [['CPA'], [], 1, 1, true, false]);
    eq('match: a posting too thin to compare still names its license', T.matchResume(cv, 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo CPA required.', [], '', N).lic.lack.map((x) => x.names), [['CPA']]);
    eq('licenses: the CPA somebody assisted is not the resume\u2019s own', ['Assisted a CPA with 40 returns', 'Tax manager, CPA', 'CPA, Ohio, 2019'].map((x) => T.hasLicense(N[0], x)), [false, true, true]);
    eq('licenses: CPR alone is not CPR and First Aid', T.hasLicense(T.licPats([['CPR and First Aid', 'CPR and First Aid certification', '\\bCPR and [fF]irst [aA]id\\b']])[0], 'CPR, 2025'), false);
    // the same reader's second round: a denial and what follows it, choices written as a list, what a resume only plans or no longer holds
    [['BLS is not required, but you must obtain ACLS within 90 days.', 'ACLS'], ['ACLS not required, but must be willing to work weekends.', ''], ['BLS or ACLS required.\nBLS preferred.', 'BLS or ACLS, BLS?'], ['BLS or ACLS preferred.\nBLS required.', 'BLS'],
      ['Must have one of the following certifications:\n\u2022 BLS\n\u2022 ACLS\n\u2022 PALS\nFive years', 'BLS or ACLS or PALS'], ['One of the following: BLS, ACLS, PALS', 'BLS or ACLS or PALS'], ['Preferred qualifications:\n\u2022 Experience with infants\n\u2022 Certifications:\n\u2022 PALS', 'PALS?'],
    ].forEach(([j, w]) => eq('licenses: ' + j.slice(0, 60).replace(/\n/g, ' / '), lack(j), w));
    [['BLS expired 2022', false], ['BLS, AHA, expired 2022', false], ['BLS, ACLS (expired 2022)', true], ['BLS certification in progress', false], ['Studying for BLS', false], ['BLS, 2025', true]].forEach(([cv, w]) => eq('licenses: ' + cv, T.hasLicense(L[0], cv), w));
    // the last reading: a list ends where another line asks by itself or its bullets stop; a status behind a comma; the next certificate's status is not this one's
    [['Must have one of the following certifications:\n\u2022 BLS\n\u2022 ACLS\n\nPALS required.', 'BLS or ACLS, PALS'], ['One of the following certifications:\nBLS\nACLS\n\nPALS', 'BLS or ACLS, PALS'], ['One of the following certifications:\nBLS\n\nACLS\n\nPALS', 'BLS or ACLS or PALS'],
      ['One of the following certifications:\n\u2022 BLS\n\u2022 ACLS\nPALS', 'BLS or ACLS, PALS']].forEach(([j, w]) => eq('licenses: ' + j.slice(0, 80).replace(/\n/g, ' / '), lack(j), w));
    [['BLS, expired 2022', false], ['BLS, in progress', false], ['BLS. ACLS in progress.', true], ['BLS - expires 05/2027', true]].forEach(([cv, w]) => eq('licenses: ' + cv, T.hasLicense(L[0], cv), w));
    const X = T.licPats([['Certified Medical Assistant', 'Certified Medical Assistant', '\\bcertified medical assistant\\b', 'Certified Medical Assistant (CMA)', '\\bCMA\\b'], ['Welding certification', 'Welding certification', '\\bcertified welder\\b'], ['AWS D1.1', 'D1.1', '\\bAWS D1\\.1\\b']]);
    eq('licenses: two credentials of one short name', ['Certified Management Accountant (CMA), audits', 'Medical assistant, CMA', 'CMA'].map((x) => T.hasLicense(X[0], x)), [false, true, false]);
    eq('licenses: a family beside one of its own is said once', T.licensesIn('AWS D1.1 certified welder', X).map((x) => x.names.join()), ['AWS D1.1']);
    eq('match: a license that is not asked for is no missing skill', T.matchResume(cv, ad.replace('CPA or CFA required', 'CPA not required, SQL is'), sk, '', N).missing, []);
    const t0 = Date.now(); T.licensesIn('\n'.repeat(20000), L); eq('licenses: 20,000 empty lines are read at once', Date.now() - t0 < 500, true);
  }
  eq('asked first: no posting', T.askedFirst('Figma, Excel, Python, Kubernetes', '', pats), null);
  eq('asked first: nothing is lost', f.line.split(', ').sort(), ['Excel', 'Figma', 'Kubernetes', 'Python', 'Wound care']);
}
eq('empty inputs', T.matchResume('', '', pats).error, 'resume');
const noPats = T.matchResume(CV, JD, [], '');
ok('works without the skills list', noPats.score >= 0 && noPats.jdSkills === 0, noPats);
eq('stemming', [T.stem('managing'), T.stem('managed'), T.stem('manages'), T.stem('manage')], ['manag', 'manag', 'manag', 'manag']);
eq('stemming plurals', [T.stem('pipelines'), T.stem('pipeline'), T.stem('apis'), T.stem('running'), T.stem('status'), T.stem('front-end')], ['pipelin', 'pipelin', 'api', 'run', 'status', 'frontend']);
const fe = T.matchResume('I am a frontend engineer. ' + CV, 'We need a front end engineer. The front end engineer owns the design system and the design system tooling for all thirty of our product squads and partner agencies in this growing regional business unit today.', pats, '');
ok('"front end" matches "frontend"', fe.terms.some(function (t) { return /front end/.test(t.term) && t.found; }), fe.terms);

/* cover letter */
const full = { name: 'Alex Morgan', title: 'Senior Backend Engineer', company: 'Acme', manager: 'Dana Lee', source: 'Hiring Right Now', current: 'backend engineer', years: '8', skills: 'Python, PostgreSQL, Kafka', achievement: 'I cut page load time from 4 s to 1.2 s', why: 'your API is the one my team chose after testing four', contact: 'alex@example.com' };
['direct', 'warm', 'formal'].forEach(function (tone) {
  const L = T.coverLetter(Object.assign({}, full, { tone: tone }));
  ok('letter ' + tone + ' has no undefined/NaN/placeholder', !/undefined|NaN|\[/.test(L), L);
  ok('letter ' + tone + ' has no double spaces or space before punctuation', !/ {2}| [.,]/.test(L), L);
  ok('letter ' + tone + ' mentions the facts', ['Alex Morgan', 'Senior Backend Engineer', 'Acme', 'Dana Lee', 'Python, PostgreSQL and Kafka', '8 years', '1.2 s.', 'alex@example.com'].every(function (s) { return L.indexOf(s) >= 0; }), L);
  ok('letter ' + tone + ' uses "a backend engineer"', /\ba backend engineer\b/.test(L), L);
  ok('letter ' + tone + ' ends with the name', /\nAlex Morgan$/.test(L));
  const E = T.coverLetter({ tone: tone });
  ok('empty letter ' + tone + ' uses placeholders, nothing broken', /\[job title\]/.test(E) && /\[company\]/.test(E) && /\[Your name\]$/.test(E) && !/undefined|NaN| {2}/.test(E), E);
  ok('empty letter ' + tone + ' has greeting, opening, closing, sign-off only', E.split('\n\n').length === 4, E.split('\n\n').length);
});
ok('tones differ', T.coverLetter(Object.assign({}, full, { tone: 'warm' })) !== T.coverLetter(Object.assign({}, full, { tone: 'formal' })));
ok('unknown tone falls back to direct', T.coverLetter(Object.assign({}, full, { tone: 'zzz' })) === T.coverLetter(Object.assign({}, full, { tone: 'direct' })));
eq('articles', [T.article('engineer'), T.article('SRE'), T.article('UX designer'), T.article('iOS developer'), T.article('user researcher'), T.article('product manager'), T.article('HR partner')], ['an', 'an', 'a', 'an', 'a', 'a', 'an']);
ok('1 year is singular', /with 1 year of experience/.test(T.coverLetter(Object.assign({}, full, { years: '1' }))));
ok('"8+ years" typed in full is not doubled', /8\+ years of experience/.test(T.coverLetter(Object.assign({}, full, { years: '8+ years' }))));
ok('achievement keeps its own full stop', !/\.\./.test(T.coverLetter(Object.assign({}, full, { achievement: 'I shipped it.' }))));
eq('andList', [T.andList([]), T.andList(['a']), T.andList(['a', 'b']), T.andList(['a', 'b', 'c'])], ['', 'a', 'a and b', 'a, b and c']);

/* negotiation email */
['counter', 'raise', 'time'].forEach(function (sc) {
  ['collaborative', 'firm', 'brief'].forEach(function (tone) {
    const m = T.negotiationEmail({ scenario: sc, tone: tone, name: 'Alex', to: 'Dana', company: 'Acme', title: 'Staff Engineer', offer: '150000', target: '165,000', cur: '$', reasons: '- Led the payments rewrite\n2. Two competing offers', extras: ['a sign-on bonus', 'extra paid days off'], deadline: 'Friday, 20 November' });
    ok('email ' + sc + '/' + tone + ' clean', !/undefined|NaN|\[| {2}/.test(m.text) && /^Subject: /.test(m.text) && /\nAlex$/.test(m.text), m.text);
    if (sc !== 'time') ok('email ' + sc + '/' + tone + ' has both figures', m.text.indexOf('$150,000') >= 0 && m.text.indexOf('$165,000') >= 0, m.text);
    if (sc !== 'time') ok('email ' + sc + '/' + tone + ' has reasons without bullet marks doubled', /Led the payments rewrite/.test(m.text) && /Two competing offers/.test(m.text) && !/- - |2\. Two/.test(m.text), m.text);
    ok('email ' + sc + '/' + tone + ' mentions the date', m.text.indexOf('Friday, 20 November') >= 0, m.text);
    const e = T.negotiationEmail({ scenario: sc, tone: tone });
    ok('empty email ' + sc + '/' + tone + ' uses placeholders', !/undefined|NaN| {2}/.test(e.text) && /\[Your name\]$/.test(e.text), e.text);
  });
});
let ne = T.negotiationEmail({ scenario: 'raise', offer: '80000', target: '86600' });
near('raise percent', ne.pct, 8.25); ok('raise percent in text, one decimal', /an increase of 8\.3%/.test(ne.text), ne.text); near('gap', ne.gap, 6600);
ne = T.negotiationEmail({ scenario: 'counter', offer: '', target: '' });
eq('no figures -> no percent', [ne.pct, ne.gap], [null, null]);
ok('extras joined with "or"', /a sign-on bonus, additional equity or extra paid days off/.test(T.negotiationEmail({ extras: ['a sign-on bonus', 'additional equity', 'extra paid days off'], offer: '1', target: '2' }).text));
ok('currency symbol is used', /€70,000/.test(T.negotiationEmail({ offer: '70000', target: '76000', cur: '€' }).text));

/* job description checker */
const GOOD = 'Senior Backend Engineer (Payments)\n\nAbout the role\nYou will build and run the services that move money for our customers. You will work with four other engineers and a product manager, ship every week, and take part in the on-call rota one week in six. ' +
  'You will write Go and SQL, review code, and help plan the next quarter of work with the team.\n\nWhat you will do\n- Design and build payment services in Go\n- Keep the ledger correct and fast\n- Review code and share what you learn\n- Talk to customers when a payment goes wrong\n\n' +
  'Requirements\n- Three or more years building backend services\n- Good knowledge of SQL and of one compiled language\n- Experience running services in production\n- Clear written English\n\nNice to have\n- Experience with card payments or bank transfers\n- Kubernetes\n\n' +
  'Salary and benefits\nThe salary range is $150,000 to $185,000 per year, depending on experience. You get 28 days of paid time off, health insurance for you and your family, equity, and a learning budget of $2,000 a year.\n\n' +
  'Location\nRemote within Europe, or hybrid from our Lisbon office two days a week.\n\nHow to apply\nSend your CV through the form. There are three interviews: an intro call, a paired coding session and a talk with the team. You will hear back within a week at each step. ' +
  'We reply to every application. If you need any adjustments to the interview process, tell us and we will arrange them. We are a team of forty people in nine countries and we have been profitable since last year. Our customers are small online shops that sell across borders, and you will talk to them often. ' +
  'The work is steady rather than frantic: we plan in six-week cycles, we write things down, and we do not expect anyone to answer messages outside their working hours. You will have a mentor for your first three months and a clear plan for what to learn. ' +
  'Most of the code is in Go, with PostgreSQL for storage and a small amount of TypeScript for internal tools. We deploy many times a day and every engineer can deploy. Tests run in under ten minutes. You will join the team that owns the ledger and the payment integrations, the part of the product that customers rely on most.';
let jd = T.checkJD(GOOD);
ok('good posting scores high', jd.score >= 85, { score: jd.score, items: jd.items.filter(function (i) { return i.level !== 'ok'; }) });
eq('good posting: must-haves counted under the heading', jd.mustHaves, 4);
eq('good posting: nice-to-haves', jd.niceToHaves, 2);
ok('good posting: salary found', jd.items.some(function (i) { return i.level === 'ok' && /Salary range is stated/.test(i.t); }));
ok('good posting: label', jd.label === 'Ready to post');
const BAD = 'We are a fast-paced, world-class unicorn startup looking for a rockstar ninja developer who is a digital native and a native English speaker. We want an aggressive, competitive, dominant, fearless self-starter who can hit the ground running and wear many hats. ' +
  'We offer a competitive salary. Our company is disruptive and our culture is work hard play hard. We need someone who will crush it. We are the best. We are growing. Our mission is big and our team is the best team in the industry by a wide margin and we know it.\n' +
  'Requirements:\n- 10+ years of experience\n- Must know Java\n- Must know Python\n- Must know Go\n- Must know Rust\n- Must know C++\n- Must know SQL\n- Must know AWS\n- Must know GCP\n- Must know Azure\n- Must know Kubernetes\n- Must know Terraform\n- Must know Kafka\n- Must have a degree';
jd = T.checkJD(BAD);
ok('bad posting scores low', jd.score < 40, jd.score);
ok('bad: no salary, "competitive salary" called out', jd.items.some(function (i) { return i.level === 'fix' && /Competitive salary/.test(i.t); }), jd.items.map(function (i) { return i.t; }));
eq('bad: 14 must-haves', jd.mustHaves, 14);
ok('bad: exclusionary terms', ['rockstar', 'ninja', 'digital native', 'native english', 'work hard play hard', 'crush it'].every(function (t) { return jd.exclusionary.some(function (x) { return x.term === t; }); }), jd.exclusionary);
ok('bad: masculine-coded lean', jd.items.some(function (i) { return /masculine-coded/.test(i.t) && i.level === 'warn'; }));
ok('bad: "competitive salary" not counted as masculine-coded twice', jd.masculine.filter(function (x) { return x.term === 'competitive'; })[0].n === 1, jd.masculine);
ok('bad: buzzwords', ['fast-paced', 'world-class', 'self-starter', 'hit the ground running', 'wear many hats', 'disruptive'].every(function (t) { return jd.jargon.some(function (x) { return x.term === t; }); }), jd.jargon);
ok('bad: 10+ years flagged', jd.items.some(function (i) { return /10\+ years/.test(i.t); }));
ok('bad: no location / benefits flagged', jd.items.some(function (i) { return /where the work happens/.test(i.t); }) && jd.items.some(function (i) { return /No benefits/.test(i.t); }));
ok('bad: fixes come first', jd.items[0].level === 'fix');
/* salary formats the checker must read (AUDIT 61) */
const JDPAD = ' We are looking for an engineer to build backend services for our payments platform. You will own services, review code, and work with product. Requirements: five years of experience with Python, strong communication, and a degree or equivalent. Benefits include health cover, equity, learning budget and flexible hours. Location is remote across Europe.'.repeat(2);
function jdPay(line) { const r = T.checkJD(line + '.' + JDPAD); const it = r.items.filter(function (i) { return /salary|pay figure|pay range/i.test(i.t); })[0]; return it ? it.t + ' | ' + it.d : ''; }
[['Base salary: 120 000 – 150 000 USD', '120 000 – 150 000 USD'], ['Salary range: USD 120,000 - 150,000', 'USD 120,000 - 150,000'], ['Salary: CAD 90,000 to 110,000', 'CAD 90,000 to 110,000'],
 ['Salary: 90,000 - 110,000 CAD', '90,000 - 110,000 CAD'], ['Salary: €70.000 – €90.000', '€70.000 – €90.000'], ['Base: US$130,000-US$160,000', 'US$130,000-US$160,000']].forEach(function (c) {
  const t = jdPay(c[0]); ok('jd salary range read: ' + c[0], /Salary range is stated/.test(t) && t.indexOf('Found: ' + c[1] + '.') >= 0 && t.indexOf('..') < 0, t); });
ok('jd: one figure with a space-split thousand is whole', /Found: 85 000 EUR\./.test(jdPay('Salary: 85 000 EUR')) || /Found: 85 000 EUR/.test(jdPay('Salary: 85 000 EUR')), jdPay('Salary: 85 000 EUR'));
ok('jd: years next to the word salary are not a range', !/Salary range is stated/.test(jdPay('Our salary review has run since 2020-2024')), jdPay('Our salary review has run since 2020-2024'));
ok('jd: "5-7 years" near pay is not a range', !/Salary range is stated/.test(jdPay('Salary depends on 5-7 years of experience')), jdPay('Salary depends on 5-7 years of experience'));
eq('too short', T.checkJD('Hiring a developer.').error, 'short');
eq('empty', T.checkJD('').error, 'short');
ok('score never negative', T.checkJD(BAD + ' ' + BAD.replace(/\n/g, ' ')).score >= 0);
jd = T.checkJD(GOOD.replace('The salary range is $150,000 to $185,000 per year, depending on experience.', 'You will manage a budget of $5M to $10M.'));
ok('a budget range is not mistaken for a salary', jd.items.some(function (i) { return i.level === 'fix' && /No salary range/.test(i.t); }), jd.items.map(function (i) { return i.t; }));
jd = T.checkJD(GOOD.replace('$150,000 to $185,000 per year', '€90k–€110k'));
ok('k-style range with euro sign', jd.items.some(function (i) { return /Salary range is stated/.test(i.t); }));
jd = T.checkJD(GOOD.replace('The salary range is $150,000 to $185,000 per year, depending on experience.', 'The salary is $150,000 per year.'));
ok('single figure -> warn', jd.items.some(function (i) { return i.level === 'warn' && /One pay figure/.test(i.t); }), jd.items.map(function (i) { return i.t; }));
ok('data-driven is not masculine-coded "driven"', T.checkJD(GOOD + ' We are a data-driven team and we keep sensitive data confidential with deterministic builds on Heroku.').masculine.length === 0);
eq('syllables (vowel-group estimate)', ['cat', 'engineer', 'the', 'payment', 'salary', 'required', 'code'].map(T.syllables), [1, 3, 1, 2, 3, 2, 1]);
let rd = T.readability('The cat sat on the mat. The dog ran.');
eq('readability counts', [rd.words, rd.sentences], [9, 2]); near('reading ease of very simple text', rd.ease, 206.835 - 1.015 * 4.5 - 84.6 * 1, 1e-9);
eq('readability empty', T.readability('').ease, null);

/* JobPosting */
const base = { title: 'Senior Backend Engineer', description: 'You will build payment services.\n\nWhat you will do\n- Design services\n- Review code\n\n' + 'More words about the job and the team. '.repeat(10), datePosted: '2026-11-12', validThrough: '2026-12-31',
  employmentType: ['FULL_TIME'], orgName: 'Acme GmbH', orgUrl: 'https://acme.example', orgLogo: 'https://acme.example/logo.png', locType: 'onsite', street: '1 Main St', city: 'Berlin', region: 'BE', postal: '10115', country: 'DE',
  salaryCurrency: 'eur', salaryMin: '90,000', salaryMax: '110000', salaryUnit: 'YEAR', identifier: 'BE-42', directApply: 'true' };
let jp = T.jobPosting(base, '2026-11-12');
eq('complete posting: no errors, no warnings', [jp.errors, jp.warnings], [[], []]);
ok('complete posting parses as JSON', (function () { try { return JSON.parse(jp.json)['@type'] === 'JobPosting'; } catch (e) { return false; } })());
eq('salary object', jp.data.baseSalary, { '@type': 'MonetaryAmount', currency: 'EUR', value: { '@type': 'QuantitativeValue', minValue: 90000, maxValue: 110000, unitText: 'YEAR' } });
eq('address', jp.data.jobLocation, { '@type': 'Place', address: { '@type': 'PostalAddress', streetAddress: '1 Main St', addressLocality: 'Berlin', addressRegion: 'BE', postalCode: '10115', addressCountry: 'DE' } });
eq('employment type single', jp.data.employmentType, 'FULL_TIME');
eq('direct apply boolean', jp.data.directApply, true);
eq('identifier', jp.data.identifier, { '@type': 'PropertyValue', name: 'Acme GmbH', value: 'BE-42' });
ok('description is HTML with a list', /^<p>You will build payment services\.<\/p><p>What you will do<\/p><ul><li>Design services<\/li><li>Review code<\/li><\/ul><p>/.test(jp.data.description), jp.data.description);
ok('script wrapper', /^<script type="application\/ld\+json">\n\{/.test(jp.script) && /\}\n<\/script>$/.test(jp.script));
jp = T.jobPosting({}, '2026-11-12');
eq('empty form: five required fields missing', jp.errors.length, 5);
ok('empty form: names every required field', ['title', 'description', 'datePosted', 'hiringOrganization', 'jobLocation'].every(function (k) { return jp.errors.some(function (e) { return e.indexOf(k) === 0; }); }), jp.errors);
eq('empty form is invalid', jp.valid, false);
jp = T.jobPosting(Object.assign({}, base, { locType: 'remote', street: '', city: '', region: '', postal: '', country: '', remoteCountries: 'USA, Canada' }), '2026-11-12');
eq('remote: valid', jp.errors, []); eq('remote: type', jp.data.jobLocationType, 'TELECOMMUTE'); eq('remote: no jobLocation', jp.data.jobLocation, undefined);
eq('remote: countries', jp.data.applicantLocationRequirements, [{ '@type': 'Country', name: 'USA' }, { '@type': 'Country', name: 'Canada' }]);
jp = T.jobPosting(Object.assign({}, base, { locType: 'remote', street: '', city: '', region: '', postal: '', country: '', remoteCountries: '' }), '2026-11-12');
ok('remote without a country is an error', jp.errors.length === 1 && /country/.test(jp.errors[0]), jp.errors);
jp = T.jobPosting(Object.assign({}, base, { country: '' }), '2026-11-12');
ok('on-site without country is an error', jp.errors.some(function (e) { return /addressCountry/.test(e); }));
jp = T.jobPosting(Object.assign({}, base, { validThrough: '2026-11-01' }), '2026-11-12');
ok('closing date before posting date is an error', jp.errors.some(function (e) { return /earlier/.test(e); }));
jp = T.jobPosting(Object.assign({}, base, { datePosted: '2026-10-01', validThrough: '2026-11-01' }), '2026-11-12');
ok('expired posting is a warning', jp.warnings.some(function (e) { return /past/.test(e); }) && jp.valid);
jp = T.jobPosting(Object.assign({}, base, { datePosted: '12/11/2026' }), '2026-11-12');
ok('bad date format', jp.errors.some(function (e) { return /YYYY-MM-DD/.test(e); }));
jp = T.jobPosting(Object.assign({}, base, { datePosted: '2026-02-30' }), '2026-11-12');
ok('impossible date', jp.errors.some(function (e) { return /YYYY-MM-DD/.test(e); }));
jp = T.jobPosting(Object.assign({}, base, { salaryMin: '120000', salaryMax: '100000' }), '2026-11-12');
ok('min above max', jp.errors.some(function (e) { return /minimum is higher/.test(e); }));
jp = T.jobPosting(Object.assign({}, base, { salaryMin: '55', salaryMax: '', salaryUnit: 'HOUR', salaryCurrency: 'USD' }), '2026-11-12');
eq('single salary value', jp.data.baseSalary.value, { '@type': 'QuantitativeValue', value: 55, unitText: 'HOUR' });
jp = T.jobPosting(Object.assign({}, base, { salaryCurrency: 'dollars' }), '2026-11-12');
ok('bad currency code', jp.errors.some(function (e) { return /currency code/.test(e); }));
jp = T.jobPosting(Object.assign({}, base, { salaryMin: '', salaryMax: '', identifier: '', validThrough: '', employmentType: [], directApply: '' }), '2026-11-12');
eq('recommended fields missing -> 5 warnings, still valid', [jp.warnings.length, jp.valid], [5, true]);
jp = T.jobPosting(Object.assign({}, base, { employmentType: ['FULL_TIME', 'CONTRACTOR'] }), '2026-11-12');
eq('several employment types', jp.data.employmentType, ['FULL_TIME', 'CONTRACTOR']);
jp = T.jobPosting(Object.assign({}, base, { description: 'Great job </script><script>alert(1)</script> & more. ' + 'word '.repeat(60) }), '2026-11-12');
ok('markup in the description cannot close the script tag', jp.script.split('</script>').length === 2 && jp.json.indexOf('<') < 0 && JSON.parse(jp.json).description.indexOf('&lt;/script&gt;') > 0, jp.json.slice(0, 300));
jp = T.jobPosting(Object.assign({}, base, { title: 'Senior Engineer - $200k!!! APPLY NOW' }), '2026-11-12');
ok('noisy title warned', jp.warnings.some(function (e) { return /^title/.test(e); }));
eq('descHtml empty', T.descHtml(''), '');
eq('descHtml escapes and breaks lines', T.descHtml('a < b\nc & d'), '<p>a &lt; b<br>c &amp; d</p>');

/* boolean search */
let bs = T.booleanSearch({ titles: 'Software Engineer, Backend Developer', must: 'Python\nmachine learning', any: 'AWS, GCP, Azure', not: 'recruiter, intern', place: 'Berlin' });
eq('boolean string', bs.boolean, '("Software Engineer" OR "Backend Developer") AND Python AND "machine learning" AND (AWS OR GCP OR Azure) NOT (recruiter OR intern)');
eq('linkedin x-ray', bs.linkedin, 'site:linkedin.com/in ("Software Engineer" OR "Backend Developer") Python "machine learning" (AWS OR GCP OR Azure) "Berlin" -recruiter -intern');
eq('github x-ray (no titles)', bs.github, 'site:github.com Python "machine learning" (AWS OR GCP OR Azure) "Berlin" -recruiter -intern');
ok('brackets and quotes balanced', [bs.boolean, bs.linkedin, bs.github].every(function (s) { return (s.match(/\(/g) || []).length === (s.match(/\)/g) || []).length && (s.match(/"/g) || []).length % 2 === 0; }));
bs = T.booleanSearch({ titles: 'DevOps Engineer' });
eq('single title, nothing else', [bs.boolean, bs.linkedin, bs.github], ['"DevOps Engineer"', 'site:linkedin.com/in "DevOps Engineer"', '']);
bs = T.booleanSearch({ must: 'C++, C#, .NET, Node.js, "already quoted", rust, Rust' });
eq('special characters quoted, duplicates dropped, stray quotes removed', bs.boolean, '"C++" AND "C#" AND ".NET" AND "Node.js" AND "already quoted" AND rust');
eq('empty form', T.booleanSearch({}).empty, true);
eq('only exclusions is still empty', T.booleanSearch({ not: 'intern' }).empty, true);
bs = T.booleanSearch({ any: 'React' , not: 'junior' });
eq('one any-of term, one exclusion', bs.boolean, 'React NOT junior');
eq('title variants: frontend engineer', T.titleVariants('Frontend Engineer'), ['Frontend Engineer', 'Front-end Engineer', 'Front end Engineer', 'Frontend Developer', 'Front-end Developer', 'Front end Developer']);
eq('title variants: nothing to vary', T.titleVariants('Product Manager'), ['Product Manager']);
eq('title variants: full stack developer', T.titleVariants('full stack developer'), ['full stack developer', 'fullstack developer', 'full-stack developer', 'fullstack engineer', 'full-stack engineer', 'full stack engineer']);
bs = T.booleanSearch({ titles: 'Backend Engineer', variants: true });
eq('variants in the string', bs.boolean, '("Backend Engineer" OR "Back-end Engineer" OR "Back end Engineer" OR "Backend Developer" OR "Back-end Developer" OR "Back end Developer")');
eq('word count ignores operators', T.booleanSearch({ titles: 'a b, c', must: 'd', any: 'e, f', not: 'g' }).words, 8);

/* contractor rate */
let cr = T.contractorRate({ income: '100000', overhead: '25', costs: '5000', daysOff: '35', billable: '80', hours: '8' });
near('contractor revenue', cr.revenue, 130000); near('contractor billable days', cr.days, 180); near('contractor day rate', cr.day, 130000 / 180); near('contractor hourly', cr.hour, 130000 / 180 / 8);
cr = T.contractorRate({ income: '104000' });
near('contractor defaults: 260 days, 8 hours, no extras', cr.day, 400); near('contractor defaults hourly', cr.hour, 50); eq('contractor uplift zero', cr.upliftPct, 0);
cr = T.contractorRate({ income: '100000', overhead: '30', daysOff: '40', billable: '75' });
near('contractor uplift vs salaried hourly', cr.upliftPct, (130000 / (220 * 0.75 * 8)) / (100000 / 2080) * 100 - 100, 1e-9);
eq('contractor: no income', T.contractorRate({ income: '' }), null);
eq('contractor: all days off', T.contractorRate({ income: '100000', daysOff: '260' }), null);
eq('contractor: zero billable share', T.contractorRate({ income: '100000', billable: '0' }), null);
near('contractor: billable share capped at 100', T.contractorRate({ income: '104000', billable: '150' }).day, 400);

/* salary checker */
const QS = [0, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 100], VALS = [80, 95, 100, 115, 120, 125, 135, 150, 160, 175, 180, 190, 220, 250, 400].map(function (v) { return v * 1000; });
eq('percentile below the lowest', T.percentile(QS, VALS, 50000), 0);
eq('percentile at the lowest', T.percentile(QS, VALS, 80000), 0);
eq('percentile at the median', T.percentile(QS, VALS, 150000), 50);
near('percentile between points', T.percentile(QS, VALS, 155000), 55);
eq('percentile at the top', T.percentile(QS, VALS, 400000), 100);
eq('percentile above the top', T.percentile(QS, VALS, 900000), 100);
near('percentile near top', T.percentile(QS, VALS, 325000), 97.5);
const FLAT = [100, 100, 100, 100, 100, 120, 120, 120, 120, 150, 150, 150, 150, 150, 150].map(function (v) { return v * 1000; });
eq('percentile on a flat stretch takes its upper end', T.percentile(QS, FLAT, 100000), 25);
near('percentile after a flat stretch', T.percentile(QS, FLAT, 110000), 27.5);
eq('percentile at flat top', T.percentile(QS, FLAT, 150000), 100);
ok('percentile is monotonic', (function () { let p = -1; for (let x = 70000; x <= 420000; x += 1000) { const v = T.percentile(QS, VALS, x); if (v < p) return false; p = v; } return true; })());
ok('percentile of NaN is 0', T.percentile(QS, VALS, NaN) === 0);
const DATA = { q: QS, g: { 'engineering|Senior|': [492, 150, 210].concat(VALS.map(function (v) { return v / 1000; })) } };
const g = T.salaryGroup(DATA, 'engineering', 'Senior', '');
eq('salary group', [g.n, g.low, g.high, g.median, g.p25, g.p75, g.p10, g.p90, g.min, g.max], [492, 150000, 210000, 150000, 120000, 180000, 100000, 220000, 80000, 400000]);
eq('missing salary group', T.salaryGroup(DATA, 'design', 'Junior', ''), null);
/* work paid by the hour: 25 Dec 2026 */
const HV = [12, 14, 15, 16, 16.5, 17, 17.5, 18, 19, 20, 21, 22, 25, 28, 40].map(function (v) { return Math.round(v * 208) / 100; });
const HD = { q: QS, min: 20, date: 'Dec 25, 2026', g: { 'retail||': [400, 35.36, 41.6].concat(HV), 'engineering||': DATA.g['engineering|Senior|'], '||': DATA.g['engineering|Senior|'] }, h: { 'retail||': 300, '||': 200 } };
const hg = T.salaryGroup(HD, 'retail', '', ''), mg = T.salaryGroup(HD, '', '', '');
eq('hourly group: said by the hour', [hg.hourly, hg.nh, T.payOf(hg, hg.median), T.payOf(hg, hg.low), T.payOf(hg, hg.high)], [true, 300, '$18.00', '$17.00', '$20.00']);
eq('hourly group: what the postings state', [T.payStated(hg), T.payStated(T.salaryGroup(HD, 'engineering', '', '')), T.payStated({ n: 20, nh: 20 })],
  ['published US-dollar pay (300 by the hour, 100 by the year; a year is 2,080 hours)', 'a published yearly US-dollar range', 'a published hourly US-dollar rate']);
eq('a group with fewer hourly postings stays by the year', [mg.hourly, mg.nh, T.payOf(mg, mg.median), T.salaryGroup(DATA, 'engineering', 'Senior', '').hourly], [false, 200, '$150K', false]);
const typed = function (s, h) { const r = T.payTyped(s, h); return r && [Math.round(r.year), r.hour]; };
eq('pay as typed: by the hour', ['18 an hour', '$18/hr', '18.50 per hour', '18 h', '18 hourly', '$18.25/hour', '18/h.'].map(function (s) { return typed(s); }),
  [[37440, 18], [37440, 18], [38480, 18.5], [37440, 18], [37440, 18], [37960, 18.25], [37440, 18]]);
eq('pay as typed: by the year', ['150k', '150,000', '$37,440', '38000', '150.000'].map(function (s) { return typed(s, true); }), [[150000, 0], [150000, 0], [37440, 0], [38000, 0], [150000, 0]]);
eq('pay as typed: a bare small number is hourly only where the work is', [typed('18', true), typed('18', false), typed('', true), typed('abc', true), typed('hour', true)], [[37440, 18], [18, 0], null, null, null]);
eq('the typed pay beside a group', [T.payMine(hg, T.payTyped('18', true)), T.payMine(hg, T.payTyped('38,000')), T.payMine(mg, T.payTyped('35/hr')), T.payMine(mg, T.payTyped('150k'))],
  ['$18.00 an hour', '$38,000 a year ($18.27 an hour)', '$35.00 an hour ($72,800 a year)', '$150,000']);
let ho = T.offerCheck(HD, '15', 'retail', '');
eq('offer check by the hour', [ho.hour, ho.pay, ho.zone, ho.verdict], [15, 31200, 'low', '17% below the median: worth asking for more']);
ho = T.offerCheck(HD, '35 an hour', 'engineering', '');
eq('offer check: an hourly offer against yearly pay', [ho.hour, ho.pay, ho.zone], [35, 72800, 'low']);
eq('no data', T.salaryGroup(null, '', '', ''), null);

/* audit 2026-11-13: slips found by the review */
eq('num: dot as thousands separator', T.num('150.000'), 150000);
eq('num: European thousands with decimals', T.num('1.250.000,50'), 1250000.5);
eq('num: a plain decimal is still a decimal', T.num('12.5'), 12.5);
eq('num: 1.2m still works', T.num('1.2m'), 1200000);
eq('equity: more options than shares gives no ownership figure', T.equity({ options: '2000000', strike: '1', price: '10', fdShares: '100000', multiples: ['2'] }).ownership, null);
near('equity: a normal stake is kept', T.equity({ options: '10000', strike: '1', price: '10', fdShares: '10000000', multiples: ['2'] }).ownership, 0.001);
let jdA = T.checkJD('About us\nWe were founded 15 years ago and have been 12 years in business.\n\nRequirements\n- 3+ years of Python\n- SQL\n' + 'You will build services that customers rely on every day. '.repeat(12));
eq('jd: "founded 15 years ago" is not a requirement', JSON.stringify(jdA).indexOf('15+ years') < 0, true);
eq('jd: a real requirement is still found', JSON.stringify(jdA).indexOf('3+ years') >= 0, true);

/* ================================================================ tools added 2026-11-13 ================================================================ */

/* calendar dates and the last working day (16 November 2026 is a Monday) */
eq('long date', T.longDate('2026-11-30'), 'November 30, 2026');
eq('long date with the day', T.longDate('2026-11-30', true), 'Monday, November 30, 2026');
eq('leap day', T.longDate('2024-02-29', true), 'Thursday, February 29, 2024');
eq('29 February in a common year is not a date', T.longDate('2025-02-29'), '');
eq('junk is not a date', [T.longDate(''), T.longDate('30/11/2026'), T.longDate('0026-11-30'), T.dayName('x')], ['', '', '', '']);
eq('add days across a year end', T.addDays('2026-12-25', 14), '2027-01-08');
let ld = T.lastDay({ date: '2026-11-16', amount: '2', unit: 'weeks' });
eq('2 weeks from a Monday, starting the next day', [ld.first, ld.end, ld.last, ld.workDays, ld.calendarDays, ld.endsOnWeekend], ['2026-11-17', '2026-11-30', '2026-11-30', 10, 14, false]);
ld = T.lastDay({ date: '2026-11-16', amount: '2', unit: 'weeks', from: 'same' });
eq('2 weeks counted from the day itself end on a Sunday', [ld.first, ld.end, ld.last, ld.endsOnWeekend, ld.workDays], ['2026-11-16', '2026-11-29', '2026-11-27', true, 10]);
eq('10 working days equal 2 weeks', T.lastDay({ date: '2026-11-16', amount: '10', unit: 'workdays' }).last, '2026-11-30');
eq('10 working days counted from the day itself', T.lastDay({ date: '2026-11-16', amount: '10', unit: 'workdays', from: 'same' }).last, '2026-11-27');
eq('1 working day after a Friday is Monday', T.lastDay({ date: '2026-11-13', amount: '1', unit: 'workdays' }).last, '2026-11-16');
ld = T.lastDay({ date: '2026-11-14', amount: '1', unit: 'workdays', from: 'same' });
eq('notice on a Saturday: the weekend is skipped and flagged', [ld.last, ld.givenOnWeekend, ld.workDays], ['2026-11-16', true, 1]);
eq('working days never end on a weekend', [1, 2, 3, 4, 5, 6, 7, 23, 64].every(function (n) { const x = T.lastDay({ date: '2026-11-11', amount: String(n), unit: 'workdays' }); return !x.endsOnWeekend && x.workDays === n; }), true);
ld = T.lastDay({ date: '2026-01-31', amount: '1', unit: 'months' });
eq('1 month from 31 January ends on the last day of February, a Saturday', [ld.end, ld.last, ld.endsOnWeekend], ['2026-02-28', '2026-02-27', true]);
eq('…and on 29 February in a leap year', T.lastDay({ date: '2024-01-31', amount: '1', unit: 'months' }).end, '2024-02-29');
eq('1 month counted from the day itself', T.lastDay({ date: '2026-11-16', amount: '1', unit: 'months', from: 'same' }).end, '2026-12-15');
ld = T.lastDay({ date: '2026-11-30', amount: '3', unit: 'months' });
eq('3 months across the year end, ending on a Sunday', [ld.end, ld.last], ['2027-02-28', '2027-02-26']);
eq('2 weeks across the year end', T.lastDay({ date: '2026-12-21', amount: '2', unit: 'weeks' }).last, '2027-01-04');
eq('30 calendar days', T.lastDay({ date: '2026-11-16', amount: '30', unit: 'days' }).end, '2026-12-16');
ld = T.lastDay({ date: '2026-11-16', amount: '0', unit: 'weeks' });
eq('no notice: the job ends that day', [ld.end, ld.last, ld.workDays, ld.calendarDays], ['2026-11-16', '2026-11-16', 0, 0]);
ld = T.lastDay({ date: '2026-11-13', amount: '2', unit: 'days' });
eq('a notice period that covers only a weekend has no working day in it', [ld.end, ld.last, ld.workDays, ld.endsOnWeekend], ['2026-11-15', '2026-11-13', 0, true]);
eq('half weeks: 1,5 weeks is 11 days', T.lastDay({ date: '2026-11-16', amount: '1,5', unit: 'weeks' }).end, '2026-11-27');
eq('an unknown unit is read as weeks', T.lastDay({ date: '2026-11-16', amount: '1', unit: 'fortnights' }).end, '2026-11-23');
eq('last day: nothing typed', [T.lastDay({}), T.lastDay({ date: '2026-11-16', amount: '' }), T.lastDay({ date: '', amount: '2' })], [null, null, null]);
eq('last day: impossible date, negative or absurd notice', [T.lastDay({ date: '2026-02-30', amount: '2' }), T.lastDay({ date: '2026-11-16', amount: '-1' }), T.lastDay({ date: '2026-11-16', amount: '521', unit: 'weeks' }), T.lastDay({ date: '2026-11-16', amount: '99999', unit: 'workdays' })], [null, null, null, null]);
ok('last day: ten years of notice is still counted', T.lastDay({ date: '2026-11-16', amount: '520', unit: 'weeks' }).end === '2036-11-03');
ok('working days left are Mondays to Fridays only', T.lastDay({ date: '2026-11-16', amount: '52', unit: 'weeks' }).workDays === 260);

/* job search funnel */
eq('rate: percent forms', [T.rate('8').pct, T.rate('7,5%').pct, T.rate(' 20 % ').pct, T.rate('0').pct], [8, 7.5, 20, 0]);
eq('rate: counts', [T.rate('3 of 40').pct, T.rate('3/40').pct, T.rate('3 out of 40').pct, T.rate('1 from 5').pct, T.rate('0 of 12').pct], [7.5, 7.5, 7.5, 20, 0]);
eq('rate: the count is remembered', T.rate('3 of 40').from, 40);
ok('rate: impossible values', [T.rate('50 of 40'), T.rate('120'), T.rate(''), T.rate('abc'), T.rate('3 of 0'), T.rate('-5')].every(function (x) { return isNaN(x.pct); }));
let fu = T.funnel({ perWeek: '10', weeks: '8', reply: '3 of 40', offer: '1 of 5' });
near('funnel applications', fu.applications, 80); near('funnel interviews', fu.interviews, 6); near('funnel offers', fu.offers, 1.2);
near('funnel applications per offer', fu.perOffer, 1 / (0.075 * 0.2)); near('funnel applications per interview', fu.perInterview, 40 / 3); near('funnel weeks to one offer', fu.weeksToOffer, 1 / (0.075 * 0.2) / 10);
near('funnel chance of at least one offer', fu.chance, (1 - Math.pow(1 - 0.015, 80)) * 100); eq('funnel remembers small counts', [fu.replyFrom, fu.offerFrom], [40, 5]);
eq('funnel: rounded as on the tile', [T.fmt(fu.perOffer, 0), T.fmt(fu.interviews, 1), T.fmt(fu.offers, 2)], ['67', '6', '1.2']);
fu = T.funnel({ perWeek: '5', weeks: '4', reply: '0', offer: '25' });
eq('funnel: a zero rate gives no offer and no division by zero', [fu.perOffer, fu.perInterview, fu.weeksToOffer, fu.offers, fu.chance], [null, null, null, 0, 0]);
fu = T.funnel({ perWeek: '1', weeks: '1', reply: '100', offer: '100' });
eq('funnel: certain rates', [fu.perOffer, fu.offers, fu.chance], [1, 1, 100]);
eq('funnel: missing or impossible input', [T.funnel({}), T.funnel({ perWeek: '0', weeks: '8', reply: '5', offer: '5' }), T.funnel({ perWeek: '10', weeks: '', reply: '5', offer: '5' }), T.funnel({ perWeek: '10', weeks: '8', reply: '150', offer: '5' }), T.funnel({ perWeek: '10', weeks: '8', reply: '5', offer: '' })], [null, null, null, null, null]);
fu = T.funnel({ perWeek: '1,000', weeks: '52', reply: '2,5', offer: '10%' });
near('funnel: large numbers and a decimal comma', fu.offers, 52000 * 0.025 * 0.1); ok('funnel: the chance never passes 100', fu.chance <= 100 && fu.chance > 99.9);

/* remote work savings */
let rs = T.remoteSavings({ minutes: '45', cost: '12', lunch: '14', lunchHome: '5', home: '2', hourly: '30', daysNow: '5', daysNew: '0', weeks: '46' });
eq('remote: the example', [rs.days, rs.hours, rs.travel, rs.food, rs.homeCost, rs.money, rs.timeValue, rs.total], [230, 345, 2760, 2070, 460, 4370, 10350, 14720]);
near('remote: per month', rs.month, 4370 / 12); near('remote: working weeks', rs.workWeeks, 345 / 40);
rs = T.remoteSavings({ minutes: '30', cost: '10', daysNow: '5', daysNew: '2', weeks: '46' });
eq('remote: hybrid, three days fewer', [rs.days, rs.hours, rs.money, rs.timeValue], [138, 138, 1380, null]);
rs = T.remoteSavings({ minutes: '30', cost: '10', daysNow: '0', daysNew: '3', weeks: '48' });
eq('remote: more office days give a cost', [rs.days, rs.hours, rs.money], [-144, -144, -1440]);
eq('remote: defaults are 5 days, none after, 46 weeks', T.remoteSavings({ minutes: '60' }).hours, 460);
eq('remote: same days, nothing changes', T.remoteSavings({ minutes: '60', daysNow: '3', daysNew: '3' }).hours, 0);
near('remote: decimal comma in a price', T.remoteSavings({ cost: '12,50' }).travel, 2875);
near('remote: lunch at home dearer than at work counts against the saving', T.remoteSavings({ lunch: '5', lunchHome: '8', daysNow: '1', weeks: '10' }).money, -30);
let m4 = T.match401k({ salary: '80000', mine: '4', rate: '50', cap: '6' });
near('401k: you put in', m4.yours, 3200); near('401k: employer adds 50% of what you put in', m4.employer, 1600); near('401k: total in the account', m4.total, 4800);
near('401k: largest match is at the cap', m4.full, 2400); near('401k: unclaimed below the cap', m4.missed, 800); eq('401k: below the cap', m4.reachesFull, false);
m4 = T.match401k({ salary: '80000', mine: '10', rate: '50', cap: '6' });
near('401k: saving above the cap adds nothing more', m4.employer, 2400); near('401k: nothing unclaimed', m4.missed, 0); eq('401k: reaches the full match', m4.reachesFull, true);
near('401k: dollar for dollar', T.match401k({ salary: '60000', mine: '3', rate: '100', cap: '3' }).employer, 1800);
near('401k: 0 saved gives 0 and leaves it all', T.match401k({ salary: '50000', mine: '0', rate: '100', cap: '4' }).missed, 2000);
near('401k: empty share counts as 0', T.match401k({ salary: '50000', rate: '100', cap: '4' }).employer, 0);
near('401k: a % sign and commas', T.match401k({ salary: '$80,000', mine: '4%', rate: '50%', cap: '6%' }).employer, 1600);
eq('401k: nothing typed, or impossible figures', [T.match401k({}), T.match401k({ salary: '0', mine: '4', rate: '50', cap: '6' }), T.match401k({ salary: '80000', mine: '120', rate: '50', cap: '6' }), T.match401k({ salary: '80000', mine: '4', rate: '', cap: '6' }), T.match401k({ salary: '80000', mine: '4', rate: '50', cap: '150' })], [null, null, null, null, null]);
eq('remote: nothing typed, or impossible figures', [T.remoteSavings({}), T.remoteSavings({ minutes: '45', daysNow: '8' }), T.remoteSavings({ minutes: '45', weeks: '60' }), T.remoteSavings({ minutes: '45', weeks: '0' }), T.remoteSavings({ minutes: '900' })], [null, null, null, null, null]);

/* cost per hire */
let ch = T.costPerHire({ ads: '3,000', agency: '18,000', recHours: '120', recRate: '45', intHours: '90', intRate: '70', tools: '2,400', other: '1,500', hires: '6' });
eq('cost per hire: the example', [ch.total, ch.perHire, ch.outside, ch.time, ch.hours, ch.hoursPerHire, ch.top.name, ch.unpriced], [36600, 6100, 24900, 11700, 210, 35, 'Agency and recruiter fees', false]);
near('cost per hire: shares add up to 100', ch.parts.reduce(function (s, p) { return s + p.share; }, 0), 100);
eq('cost per hire: tile figures', [T.plain(ch.top.share, 0), T.plain(ch.time / ch.total * 100, 0)], ['49', '32']);
near('cost per hire: a part per hire', ch.parts[2].perHire, 900);
ch = T.costPerHire({ ads: '500', hires: '' });
eq('cost per hire: total without a number of hires', [ch.total, ch.perHire, ch.hires, ch.parts[0].perHire], [500, null, null, null]);
eq('cost per hire: zero hires is not divided', T.costPerHire({ ads: '500', hires: '0' }).perHire, null);
eq('cost per hire: nothing spent', [T.costPerHire({}), T.costPerHire({ hires: '3' }), T.costPerHire({ ads: '0', hires: '3' })], [null, null, null]);
ch = T.costPerHire({ ads: '100', recHours: '40', hires: '1' });
eq('cost per hire: hours without an hourly cost are flagged and not counted', [ch.unpriced, ch.total, ch.time], [true, 100, 0]);
ch = T.costPerHire({ agency: '1.2m', ads: '250.000', hires: '40' });
eq('cost per hire: large and European figures', [ch.total, ch.perHire], [1450000, 36250]);
eq('cost per hire: negative amounts count as zero', T.costPerHire({ ads: '-500', tools: '200', hires: '2' }).total, 200);

/* interview scorecard */
const CRIT = [{ name: 'Technical skills', weight: '30' }, { name: 'Problem solving', weight: '25' }, { name: 'Communication', weight: '20' }, { name: 'Teamwork', weight: '15' }, { name: 'Motivation for the role', weight: '10' }, { name: '', weight: '' }];
let sc = T.scorecard({ role: 'Senior Backend Engineer', max: '5', criteria: CRIT, candidates: [{ name: '', ratings: ['4', '5', '3', '4', '4', ''] }, { name: 'Candidate B', ratings: ['5', '3', '4', '3', '5', ''] }, { name: 'Candidate C', ratings: ['3', '4', '5', '5', '3', ''] }] });
near('scorecard: A', sc.candidates[0].score, 4.05); near('scorecard: B', sc.candidates[1].score, 4); near('scorecard: C', sc.candidates[2].score, 3.95);
eq('scorecard: best, no tie, weights add up', [sc.best, sc.tie, sc.sum100, sc.equal, sc.criteria.length, sc.candidates[0].name], [0, false, true, false, 5, 'Candidate A']);
near('scorecard: percent of the maximum', sc.candidates[0].pct, 81);
ok('scorecard: text sheet has the role, every criterion and the formula', /^Interview scorecard: Senior Backend Engineer\n/.test(sc.text) && CRIT.slice(0, 5).every(function (c) { return sc.text.indexOf(c.name) > 0; }) && /Technical skills \(weight 30%\)/.test(sc.text) && /sum of \(rating × weight\) ÷ sum of weights/.test(sc.text), sc.text);
eq('scorecard: legend of a 5-point scale has a middle', sc.legend, '1 = well below what the role needs, 3 = meets it, 5 = well above');
sc = T.scorecard({ criteria: [{ name: 'A' }, { name: 'B' }, { name: 'C' }], candidates: [{ ratings: ['5', '3', '1'] }] });
eq('scorecard: no weights means equal weights', [sc.equal, sc.candidates[0].score], [true, 3]); near('scorecard: equal shares', sc.criteria[0].share, 100 / 3);
sc = T.scorecard({ criteria: [{ name: 'A', weight: '3' }, { name: 'B', weight: '1' }], candidates: [{ ratings: ['4', '2'] }, { ratings: ['4', ''] }, { ratings: ['9', '2'] }, { ratings: ['', ''] }] });
eq('scorecard: weights that do not add up to 100 are shares', [sc.sum100, sc.criteria[0].share, sc.candidates[0].score], [false, 75, 3.5]);
eq('scorecard: a half-rated candidate is not complete and not the best', [sc.candidates[1].complete, sc.candidates[1].rated, sc.candidates[1].of, sc.candidates[1].score, sc.best], [false, 1, 2, 4, 0]);
eq('scorecard: a rating outside the scale is left out and counted', [sc.candidates[2].bad, sc.candidates[2].score, sc.candidates[2].complete], [1, 2, false]);
eq('scorecard: an unrated candidate has no score', [sc.candidates[3].score, sc.candidates[3].pct], [null, null]);
sc = T.scorecard({ max: '10', criteria: [{ name: 'A', weight: '50' }, { name: 'B', weight: '50' }, { name: 'C', weight: '' }], candidates: [{ ratings: ['8', '6', '1'] }, { ratings: ['6', '8', '10'] }] });
eq('scorecard: a tie, a 10-point scale, an unweighted criterion', [sc.tie, sc.best, sc.max, sc.unweighted, sc.candidates[0].score, sc.candidates[0].of], [true, 0, 10, ['C'], 7, 2]);
eq('scorecard: decimal comma in a rating', T.scorecard({ criteria: [{ name: 'A', weight: '1' }], candidates: [{ ratings: ['3,5'] }] }).candidates[0].score, 3.5);
eq('scorecard: unknown scale falls back to 5, a 4-point legend has no middle', [T.scorecard({ max: '7' }).max, T.scorecard({ max: '4' }).legend], [5, '1 = well below what the role needs, 4 = well above']);
sc = T.scorecard({});
eq('scorecard: empty', [sc.criteria, sc.candidates, sc.best, sc.text], [[], [], -1, '']);

/* thank-you email */
const TY = { to: 'Dana', name: 'Alex Morgan', role: 'Senior Backend Engineer', company: 'Acme', when: 'this morning', topic: 'The move from monthly releases to weekly ones.', add: 'it is the kind of change I led in my last job' };
['short', 'warm', 'formal'].forEach(function (tone) {
  const m = T.thankYou(Object.assign({}, TY, { tone: tone }));
  ok('thank-you ' + tone + ' clean', !/undefined|NaN|\[| {2}| [.,]|\.\./.test(m.text) && /^Subject: Thank you for the Senior Backend Engineer interview\n\n/.test(m.text) && /\nAlex Morgan$/.test(m.text), m.text);
  ok('thank-you ' + tone + ' has the facts', ['Dana', 'Senior Backend Engineer', 'at Acme', 'this morning', 'the move from monthly releases to weekly ones', 'It is the kind of change I led in my last job.'].every(function (x) { return m.text.indexOf(x) >= 0; }), m.text);
  const e = T.thankYou({ tone: tone });
  ok('empty thank-you ' + tone + ' uses placeholders', /\[job title\]/.test(e.text) && /\[one thing you discussed\]/.test(e.text) && /\[Your name\]$/.test(e.text) && !/undefined|NaN| {2}/.test(e.text) && e.subject === 'Thank you for the interview', e.text);
});
{
  const base = { name: 'Alex', to: 'Ms Rivera', role: 'Product Designer', company: 'Acme', start: 'Monday, 4 January', by: 'Friday', reason: 'I chose another role' };
  const acc = T.offerResponse(Object.assign({}, base, { mode: 'accept' })), dec = T.offerResponse(Object.assign({}, base, { mode: 'decline' })), tim = T.offerResponse(Object.assign({}, base, { mode: 'time' }));
  ok('offer response: accept says yes and the start date', /delighted to accept/.test(acc.body) && /Monday, 4 January/.test(acc.body) && /^Offer acceptance/.test(acc.subject));
  ok('offer response: decline says no clearly', /decided not to accept/.test(dec.body) && /I chose another role\./.test(dec.body));
  ok('offer response: time names the date', /until Friday/.test(tim.body));
  ok('offer response: unknown mode accepts', T.offerResponse({ mode: 'x' }).text === T.offerResponse({ mode: 'accept' }).text);
  ok('offer response: empty fields leave brackets', /\[job title\]/.test(T.offerResponse({}).text) && /\[start date\]/.test(T.offerResponse({}).text));
  const r1 = T.rejection({ stage: 'application', candidate: 'Jordan', role: 'AE', company: 'Acme', from: 'Sam' }), r2 = T.rejection({ stage: 'final', keep: 'yes', feedback: 'others had more hospital sales' });
  ok('rejection: application thanks for applying', /applying for the AE position at Acme/.test(r1.body) && !/keep your details/.test(r1.body));
  ok('rejection: final round, feedback and keep', /every stage/.test(r2.body) && /Others had more hospital sales\./.test(r2.body) && /keep your details/.test(r2.body));
}
{
  const r = T.costOfVacancy({ revenue: '12,000,000', staff: '80', days: '45', extra: '6,000' }), q = T.costOfVacancy({ salary: '95000', mult: '1.5', days: '7' });
  ok('cost of vacancy: revenue per employee per working day', Math.round(r.perDay) === 577 && r.method === 'revenue');
  ok('cost of vacancy: 45 days = 32 working days plus cover', Math.round(r.workDays) === 32 && Math.round(r.total) === Math.round(577 * 0 + r.perDay * 45 * 5 / 7 + 6000));
  ok('cost of vacancy: from pay with a multiple', q.method === 'salary' && Math.round(q.perDay) === Math.round(95000 * 1.5 / 260));
  ok('cost of vacancy: nothing to go on', T.costOfVacancy({ days: '10' }) === null);
}
ok('thank-you tones differ', T.thankYou(Object.assign({}, TY, { tone: 'warm' })).body !== T.thankYou(Object.assign({}, TY, { tone: 'formal' })).body);
ok('thank-you: unknown tone is the short one', T.thankYou(Object.assign({}, TY, { tone: 'x' })).text === T.thankYou(Object.assign({}, TY, { tone: 'short' })).text);
ok('thank-you: short is the shortest', T.wordCount(T.thankYou(Object.assign({}, TY, { tone: 'short' })).body) < T.wordCount(T.thankYou(Object.assign({}, TY, { tone: 'warm' })).body));

/* resignation letter */
const RS = { name: 'Alex Morgan', to: 'Dana Lee', title: 'Senior Backend Engineer', company: 'Acme Inc.', lastDay: '2026-11-27', date: '2026-11-13', notice: "2 weeks' notice", thanks: true, thanksFor: 'The chance to lead the payments project.', handover: true, handoverWhat: 'finish the release notes' };
let rl = T.resignation(RS);
ok('resignation email clean', !/undefined|NaN|\[| {2}|\.\./.test(rl.text) && /^Subject: Resignation: Alex Morgan\n\nDear Dana Lee,\n\n/.test(rl.text) && /Best regards,\nAlex Morgan$/.test(rl.text), rl.text);
ok('resignation: last day written out with its weekday', rl.text.indexOf('My last working day will be Friday, November 27, 2026, which gives 2 weeks of notice.') > 0, rl.text);
ok('resignation: thanks and handover', rl.text.indexOf('and in particular for the chance to lead the payments project.') > 0 && rl.text.indexOf('Before my last day I can finish the release notes.') > 0, rl.text);
eq('resignation: days between the letter and the last day', rl.days, 14);
rl = T.resignation(Object.assign({}, RS, { format: 'letter', thanks: false, handover: false, notice: 'one month' }));
ok('resignation letter: date on top, no subject, no thanks, neutral close', /^November 13, 2026\n\nDear Dana Lee,/.test(rl.text) && !/Subject|Thank you|handover/.test(rl.text) && /Please let me know what you need from me before I leave\.\n\nSincerely,\nAlex Morgan$/.test(rl.text) && /one month of notice/.test(rl.text), rl.text);
rl = T.resignation({});
ok('empty resignation uses placeholders', ['[manager’s name]', '[job title]', '[company]', '[last working day]', '[Your name]'].every(function (x) { return rl.text.indexOf(x) >= 0; }) && !/undefined|NaN| {2}/.test(rl.text) && rl.days === null, rl.text);
eq('resignation: an impossible date is a blank, not a wrong date', /\[last working day\]/.test(T.resignation({ lastDay: '2026-02-31' }).text), true);
eq('resignation: a last day before the letter is reported', T.resignation({ date: '2026-11-13', lastDay: '2026-11-01' }).days, -12);

/* raise request */
const RR = { to: 'Dana', name: 'Alex Morgan', title: 'Support Team Lead', since: 'In March 2025.', current: '80,000', target: '88k', cur: '$', achievements: '- Cut reply time from two days to nine hours\n2. Trained four new team members\n\n• Wrote the help articles', market: '$85,000 to $92,000', source: 'advertised salaries on Hiring Right Now.' };
let rq = T.raiseRequest(RR);
ok('raise request clean', !/undefined|NaN|\[| {2}|\.\./.test(rq.text) && /^Subject: Request to review my pay\n\nHi Dana,/.test(rq.text) && /Thank you,\nAlex Morgan$/.test(rq.text), rq.text);
eq('raise request: percent, per year, per month', [rq.pct, rq.diff, rq.perYear, T.roundTo(rq.perMonth, 2)], [10, 8000, 8000, 666.67]);
ok('raise request: both figures and the percent in the text', rq.text.indexOf('My pay is $80,000 a year. I am asking for $88,000, an increase of 10%.') > 0, rq.text);
ok('raise request: results as a clean list', /\n- Cut reply time from two days to nine hours\n- Trained four new team members\n- Wrote the help articles\n/.test(rq.text) && !/- - |2\. Trained|•/.test(rq.text), rq.text);
ok('raise request: when the pay last changed, and the market figure with its source', rq.text.indexOf('It last changed in March 2025.') > 0 && rq.text.indexOf('is $85,000 to $92,000 (source: advertised salaries on Hiring Right Now).') > 0, rq.text);
rq = T.raiseRequest({ current: '5000', target: '5400', period: 'month', cur: '€', market: '5.500' });
eq('raise request: monthly pay', [rq.pct, rq.perMonth, rq.perYear], [8, 400, 4800]);
ok('raise request: currency, period and a market figure typed as a number', /€5,000 a month/.test(rq.text) && /an increase of 8%/.test(rq.text) && /is €5,500\./.test(rq.text), rq.text);
rq = T.raiseRequest({ current: '90000', target: '85000' });
ok('raise request: a lower figure is not called an increase', rq.pct < 0 && !/increase/.test(rq.text));
rq = T.raiseRequest({});
ok('empty raise request uses placeholders', /\[current pay\]/.test(rq.text) && /\[the pay you are asking for\]/.test(rq.text) && /\[Add two or three results/.test(rq.text) && rq.pct === null && rq.perMonth === null && !/undefined|NaN| {2}/.test(rq.text), rq.text);
eq('raise request: rounding of a third of a percent', /an increase of 3\.3%/.test(T.raiseRequest({ current: '60000', target: '62000' }).text), true);

/* reference request */
const RF = { to: 'Sam', name: 'Alex Morgan', role: 'Engineering Manager', company: 'Acme', by: 'the end of next week', relation: 'You managed me at Example Co from 2021 to 2023.', points: 'The payments rewrite\nHow I worked with support', attach: true };
['warm', 'formal', 'short'].forEach(function (tone) {
  ['call', 'letter', 'form', 'linkedin'].forEach(function (how) {
    const m = T.referenceRequest(Object.assign({}, RF, { tone: tone, how: how }));
    ok('reference ' + tone + '/' + how + ' clean', !/undefined|NaN|\[| {2}| [.,]|\.\./.test(m.text) && /^Subject: /.test(m.text) && /\nAlex Morgan$/.test(m.text), m.text);
    ok('reference ' + tone + '/' + how + ' has the facts', ['Sam', 'an Engineering Manager role at Acme', 'We worked together when you managed me at Example Co from 2021 to 2023', 'the end of next week', '- The payments rewrite', 'attached'].every(function (x) { return m.text.indexOf(x) >= 0; }), m.text);
  });
});
ok('reference: each way of giving it has its own sentence', ['call', 'letter', 'form', 'linkedin'].map(function (h) { return T.referenceRequest(Object.assign({}, RF, { how: h })).body; }).filter(function (b, i, a) { return a.indexOf(b) === i; }).length === 4);
let rf = T.referenceRequest({});
ok('empty reference request is still a whole email', /a new role/.test(rf.text) && /\[Your name\]$/.test(rf.text) && !/undefined|NaN| {2}|attached|these are the points/.test(rf.text), rf.text);
ok('reference: company without a role', /applying for a role at Acme/.test(T.referenceRequest({ company: 'Acme' }).text));

/* LinkedIn headline and About */
let li = T.linkedin({ role: 'Senior Backend Engineer', years: '8', strengths: 'Python, PostgreSQL, payments', next: 'Senior backend roles at product companies.', result: 'I cut page load time from 4 s to 1.2 s' });
eq('linkedin: three headlines', li.headlines.map(function (h) { return h.text; }), ['Senior Backend Engineer | Python | PostgreSQL | payments', 'Senior Backend Engineer with 8 years of experience in Python, PostgreSQL and payments',
  'Senior Backend Engineer | Python, PostgreSQL, payments | Open to Senior backend roles at product companies']);
eq('linkedin: counters', li.headlines.map(function (h) { return [h.length, h.left]; }), [[56, 164], [85, 135], [106, 114]]);
eq('linkedin: About paragraph', li.about, 'I am a Senior Backend Engineer with 8 years of experience. My strongest areas are Python, PostgreSQL and payments. I cut page load time from 4 s to 1.2 s. I am now looking for Senior backend roles at product companies. The best way to reach me is a message here on LinkedIn.');
eq('linkedin: About length is counted', li.aboutLength, li.about.length);
const LONG = 'a very long strength that goes on and on about one particular field of work and its many branches';
li = T.linkedin({ role: 'Principal Engineer', strengths: [LONG, LONG + ' two', LONG + ' three', LONG + ' four', 'fifth'].join(', '), next: LONG + ' ' + LONG });
ok('linkedin: every headline stays inside 220 characters', li.headlines.length >= 2 && li.headlines.every(function (h) { return h.length <= 220 && h.length === h.text.length && h.left === 220 - h.length; }), li.headlines);
ok('linkedin: strengths are dropped from the end, the title stays', li.headlines.every(function (h) { return h.text.indexOf('Principal Engineer') === 0; }) && li.headlines[0].text.indexOf(' four') < 0, li.headlines);
eq('linkedin: at most four strengths are used', li.strengths.length, 4);
li = T.linkedin({ role: 'x'.repeat(300) });
ok('linkedin: a title longer than the limit is cut to it', li.headlines.length === 1 && li.headlines[0].length === 220);
li = T.linkedin({ role: 'Nurse' });
eq('linkedin: identical variants are shown once', [li.headlines.length, li.headlines[0].text, li.about], [1, 'Nurse', 'I work as a Nurse. The best way to reach me is a message here on LinkedIn.']);
eq('linkedin: empty form', [T.linkedin({}).empty, T.linkedin({ role: 'Nurse' }).empty, T.linkedin({}).headlines[0].text], [true, false, '[Your job title]']);
ok('linkedin: one strength, no years', /^Analyst focused on SQL$/.test(T.linkedin({ role: 'Analyst', strengths: 'SQL' }).headlines[1].text) && /My strongest area is SQL\./.test(T.linkedin({ role: 'Analyst', strengths: 'SQL' }).about));
eq('linkedin: the limits', [T.HEADLINE_MAX, T.ABOUT_MAX], [220, 2600]);

/* interview answer (STAR) */
const STAR = { situation: 'Last year our support team at Example Co was answering about 900 tickets a week, and a third of them were the same question about failed card payments. Replies were taking two days.',
  task: 'As the team lead, I was asked to bring the reply time under one day without hiring more people.',
  action: 'I read 200 of the payment tickets and grouped them by cause. I found that most came from one unclear error message, so I wrote a clearer message and asked the product team to ship it. I also wrote a help article and a saved reply for my team, and I checked the numbers every Monday for six weeks.',
  result: 'Payment tickets fell from about 300 to 90 a week, and our average reply time dropped from two days to nine hours.', learned: 'It taught me to look for the cause of a problem before asking for more people.' };
let st = T.star(STAR);
eq('star: the example is 149 words, 64 seconds', [st.words, st.seconds, st.time, st.fixes, st.complete], [149, 64, '1 min 4 s', 0, true]);
eq('star: words per part', [st.parts.situation, st.parts.task, st.parts.action, st.parts.result], [33, 19, 59, 22]);
eq('star: five paragraphs in order', st.text.split('\n\n').map(function (p) { return p.split(' ')[0]; }), ['Last', 'As', 'I', 'Payment', 'It']);
ok('star: every check passes', st.checks.length === 4 && st.checks.every(function (c) { return c.level === 'ok'; }), st.checks);
eq('star: speaking time', [T.speak(0), T.speak(45), T.speak(60), T.speak(64), T.speak(125.4)], ['0 s', '45 s', '1 min', '1 min 4 s', '2 min 5 s']);
eq('star: 140 words take one minute', Math.round(140 / T.WPM * 60), 60);
st = T.star(Object.assign({}, STAR, { result: '' }));
ok('star: a missing result is the first thing to fix', st.checks[0].level === 'fix' && /The result is missing/.test(st.checks.map(function (c) { return c.t; }).join('|')) && st.complete === false, st.checks);
st = T.star(Object.assign({}, STAR, { action: 'We read the tickets and we grouped them by cause, i.e. by the message shown. Then we wrote a clearer message and we shipped it.' }));
ok('star: an action without “I” is flagged, and “i.e.” is not an “I”', st.checks.some(function (c) { return c.level === 'fix' && /never says “I”/.test(c.t) && /“We” appears 4 times/.test(c.d); }), st.checks);
st = T.star(Object.assign({}, STAR, { action: 'We read the tickets. We grouped them. I wrote a clearer message and we shipped it together with the product team after a review.' }));
ok('star: more “we” than “I”', st.checks.some(function (c) { return c.level === 'warn' && /More “we” than “I”/.test(c.t); }), st.checks);
ok('star: a setup longer than the action is flagged', st.checks.some(function (c) { return /setup is longer/.test(c.t); }));
st = T.star(Object.assign({}, STAR, { result: 'Customers were happier and the team was calmer.' }));
ok('star: no number in the result', st.checks.some(function (c) { return c.level === 'warn' && /No number in the result/.test(c.t); }));
ok('star: a number word counts', T.star(Object.assign({}, STAR, { result: 'Reply time fell by half.' })).checks.some(function (c) { return /result has a number/.test(c.t); }));
st = T.star({ situation: 'It was busy.', task: 'I had to help.', action: 'I helped.', result: 'It worked.' });
ok('star: a very short answer', st.seconds < 45 && st.checks.some(function (c) { return c.level === 'fix' && /Too short/.test(c.t); }), st);
st = T.star(Object.assign({}, STAR, { action: (STAR.action + ' ').repeat(5) }));
ok('star: a very long answer', st.seconds > 120 && st.checks.some(function (c) { return c.level === 'fix' && /Too long/.test(c.t); }), st.seconds);
st = T.star(Object.assign({}, STAR, { learned: '', action: STAR.action.replace(' and I checked the numbers every Monday for six weeks', '') }));
ok('star: 45 to 59 seconds is marked to check', st.seconds >= 45 && st.seconds < 60 && st.checks.some(function (c) { return c.level === 'warn' && /A little short/.test(c.t); }), st.seconds);
eq('star: empty', [T.star({}).empty, T.star({}).words, T.star({ learned: '  ' }).empty], [true, 0, true]);
ok('star: sentences get a capital and a full stop', T.star({ action: 'i called the customer' }).text === 'I called the customer.');

/* resume bullet point */
let bp = T.bullet({ verb: 'rebuilt', what: 'The checkout flow in React.', result: 'Cut failed payments by 30%.' });
eq('bullet: three variants', bp.variants.map(function (v) { return v.text; }), ['Rebuilt the checkout flow in React, which cut failed payments by 30%', 'Rebuilt the checkout flow in React and cut failed payments by 30%', 'Cut failed payments by 30% by rebuilding the checkout flow in React']);
eq('bullet: lengths and lines', bp.variants.map(function (v) { return [v.length, v.lines]; }), [[68, 1], [65, 1], [67, 1]]);
eq('bullet: all four checks pass', [bp.passed, bp.of, bp.kind, bp.checks.map(function (c) { return c.level; }).join()], [4, 4, 'verb', 'ok,ok,ok,ok']);
eq('bullet: -ing forms', ['Built', 'cut', 'Led', 'Managed', 'shipped', 'Simplified', 'Set up', 'agreed', 'Xyz', ''].map(T.gerund), ['building', 'cutting', 'leading', 'managing', 'shipping', 'simplifying', 'setting up', 'agreeing', '', '']);
ok('bullet: every verb on the list has an -ing form', T.STRONG.length > 90 && T.STRONG.every(function (v) { return /ing$/.test(T.gerund(v)); }), T.STRONG.filter(function (v) { return !/ing$/.test(T.gerund(v)); }));
ok('bullet: the list has no duplicates and is in past tense', T.STRONG.filter(function (v, i, a) { return a.indexOf(v) !== i; }).length === 0);
bp = T.bullet({ verb: 'Responsible', what: 'for the checkout page', result: '' });
ok('bullet: a weak opener, duty wording and a missing result are fixes', ['weak way to start', 'Duty wording: “responsible for”', 'No result'].every(function (x) { return bp.checks.some(function (c) { return c.level === 'fix' && c.t.indexOf(x) >= 0; }); }) && bp.variants.length === 1 && bp.passed === 0, bp.checks);
bp = T.bullet({ verb: 'Refurbished', what: 'three shop floors', result: '30% more visitors' });
eq('bullet: a result that is not a verb phrase gets neutral joins', bp.variants.map(function (v) { return v.text; }), ['Refurbished three shop floors: 30% more visitors', 'Refurbished three shop floors; 30% more visitors', '30% more visitors after refurbishing three shop floors']);
ok('bullet: an unlisted verb is a note, not a fault', bp.checks.some(function (c) { return c.level === 'info' && /not on our verb list/.test(c.t); }) && bp.checks.some(function (c) { return c.level === 'info' && /past-tense verb/.test(c.t); }) && bp.passed === bp.of, bp.checks);
bp = T.bullet({ verb: 'Led', what: 'a team of six', result: 'raising sales in the region' });
eq('bullet: an -ing result is joined with a comma', bp.variants.map(function (v) { return v.text; }), ['Led a team of six, raising sales in the region']);
ok('bullet: “six” counts as a number', bp.checks.some(function (c) { return c.t === 'Has a number'; }));
bp = T.bullet({ verb: 'Managed', what: 'my team and I worked on the roadmap', result: 'improved morale' });
ok('bullet: no number, “worked on” and “I” are all reported', bp.checks.some(function (c) { return c.level === 'warn' && c.t === 'No number'; }) && bp.checks.some(function (c) { return /worked on/.test(c.t); }) && bp.checks.some(function (c) { return /Leave out “I”/.test(c.t); }), bp.checks);
bp = T.bullet({ verb: 'Built', what: 'x '.repeat(120).trim(), result: 'saved 5 hours a week' });
ok('bullet: a line of more than 200 characters is long', bp.variants[0].lines === 3 && bp.checks.some(function (c) { return c.level === 'warn' && /^Long: /.test(c.t); }), bp.variants[0].length);
ok('bullet: a very short line', T.bullet({ verb: 'Cut', what: 'costs', result: 'saved 5%' }).checks.some(function (c) { return /^Short: /.test(c.t); }));
eq('bullet: empty', [T.bullet({}).empty, T.bullet({}).variants.length, T.bullet({ verb: ' ' }).empty], [true, 0, true]);
ok('bullet: fixes come first', T.bullet({ verb: 'Helped', what: 'with reports', result: 'saved 5 hours' }).checks[0].level === 'fix');

/* date ranges in text, and gaps */
const NOW = '2026-11-13', lab = function (r) { return T.monthLabel(r.start) + '..' + T.monthLabel(r.end); };
eq('ranges: month names', T.dateRanges('Developer, Acme\nJan 2021 – Mar 2023', NOW).map(lab), ['Jan 2021..Mar 2023']);
eq('ranges: full month names and a hyphen', T.dateRanges('January 2021 - March 2023', NOW).map(lab), ['Jan 2021..Mar 2023']);
eq('ranges: “Sept.” and “Present”', T.dateRanges('Sept. 2019 to Present', NOW).map(function (r) { return [lab(r), r.open]; }), [['Sep 2019..Nov 2026', true]]);
eq('ranges: years only run from January to December', T.dateRanges('BSc, Example University, 2019–2021', NOW).map(function (r) { return [lab(r), r.years]; }), [['Jan 2019..Dec 2021', true]]);
eq('ranges: month/year', T.dateRanges('03/2020 - present', NOW).map(lab), ['Mar 2020..Nov 2026']);
eq('ranges: year-month and dotted forms', T.dateRanges('2020-03 – 2022-11 and 03.2020 — 11.2022', NOW).map(lab), ['Mar 2020..Nov 2022', 'Mar 2020..Nov 2022']);
eq('ranges: mixed ends and other words for today', ['Mar 2020 – 2022', '2018 until now', '2024 to date', 'June 2025 through current'].map(function (s) { return T.dateRanges(s, NOW).map(lab)[0]; }), ['Mar 2020..Dec 2022', 'Jan 2018..Nov 2026', 'Jan 2024..Nov 2026', 'Jun 2025..Nov 2026']);
eq('ranges: the line and its number are kept', T.dateRanges('a\nb\nEngineer, 2019 - 2021 (Berlin)', NOW).map(function (r) { return [r.at, r.line]; }), [[2, 'Engineer, 2019 - 2021 (Berlin)']]);
eq('ranges: a year in progress ends today, not in December', T.dateRanges('2024 – 2026', NOW).map(lab), ['Jan 2024..Nov 2026']);
eq('ranges: not dates', ['2000-2500 users', '13/2020 - 01/2021', 'Mar 2023 – Jan 2021', '2031 – 2033', 'call 555-2019', 'May the 4th', 'present – 2021', '1200 - 1500 requests', ''].map(function (s) { return T.dateRanges(s, NOW).length; }), [0, 0, 0, 0, 0, 0, 0, 0, 0]);
const R = function (text) { return T.dateRanges(text, NOW); };
eq('gaps: six empty months are not a gap', T.gaps(R('Jan 2021 – Mar 2023\nOct 2023 – present'), NOW).length, 0);
let gp = T.gaps(R('Nov 2023 – present\nJan 2021 – Mar 2023'), NOW);
eq('gaps: seven empty months are, in any order of the lines', gp.map(function (g) { return [g.months, T.monthLabel(g.from), T.monthLabel(g.to), g.after.line, g.before.line]; }), [[7, 'Apr 2023', 'Oct 2023', 'Jan 2021 – Mar 2023', 'Nov 2023 – present']]);
eq('gaps: years only, a whole year missing', T.gaps(R('2015 – 2017\n2019 – 2021\n2021 – present'), NOW).map(function (g) { return g.months; }), [12]);
eq('gaps: years only, touching years are not a gap', T.gaps(R('2015 – 2017\n2018 – present'), NOW).length, 0);
eq('gaps: a long job covers a short break inside it', T.gaps(R('2015 – present\nJan 2016 – Mar 2016\nJan 2020 – Feb 2020'), NOW).length, 0);
gp = T.gaps(R('Jan 2019 – Feb 2021\n03/2022 - 01/2025'), NOW);
eq('gaps: time since the last entry counts', gp.map(function (g) { return [g.months, !!g.before]; }), [[12, true], [22, false]]);
eq('gaps: a job that ended four months ago is not a gap', T.gaps(R('Jan 2019 – Jul 2026'), NOW).length, 0);
eq('gaps: nothing to compare', [T.gaps([], NOW).length, T.gaps(null, NOW).length], [0, 0]);
eq('gaps: another threshold', T.gaps(R('Jan 2021 – Mar 2023\nOct 2023 – present'), NOW, 3).length, 1);

/* resume review */
const WEAK_CV = 'Jordan Example\nSoftware Developer\njordan@example.com · Springfield\n\nAbout me\nI am a passionate and hard-working developer who loves technology and is always eager to learn new things. I have worked in many different teams and on many ' +
  'different projects over the years, and I believe that communication and teamwork are the key to success. I am looking for a company where I can grow, take on new challenges and make a real difference with my skills.\n\n' +
  'Skills\nPython, Django, JavaScript, React, PostgreSQL, MySQL, MongoDB, Redis, Docker, Kubernetes, AWS, Terraform, Jenkins, Git, Linux, Kafka, GraphQL, Elasticsearch, TypeScript, Go, Rust, PHP\n\n' +
  'Experience\nSoftware Developer, Example Shop Ltd\n03/2022 - present\n- Responsible for the backend of the online store\n- Worked on the checkout and the payment pages\n' +
  '- Built a Python service that sends order emails and cut failed deliveries from 4% to 1%\n- Participated in code reviews and daily meetings\n\nJunior Developer, Sample Agency\nJan 2019 – Feb 2021\n- Helped with websites for clients of the agency\n' +
  '- Duties included fixing bugs, writing tests and updating old pages when clients asked for changes to their content or their design, and talking to clients on the phone about what they wanted to change, which often took most of the day\n' +
  '- Moved 12 client sites from PHP to Django\n\nEducation\nBSc Computer Science, Example University\n2015 – 2018';
let rv = T.resumeReview(WEAK_CV, NOW);
const pts = function (r) { const o = {}; r.checks.forEach(function (c) { o[c.id] = c.points; }); return o; };
eq('review: the example scores 2 out of 10', [rv.score, rv.verdict], [2, 'Hard to skim: start with the first fixes on the list']);
eq('review: points of each check', pts(rv), { screen: 0, wording: 0, numbers: 1, skills: 0, gaps: 0.5, length: 0.5 });
eq('review: the six checks are worth 10 points', [rv.checks.map(function (c) { return c.max; }), rv.checks.reduce(function (s, c) { return s + c.max; }, 0)], [[2, 2, 2, 1.5, 1, 1.5], 10]);
eq('review: the score is the sum of the checks', rv.score, rv.checks.reduce(function (s, c) { return s + c.points; }, 0));
eq('review: what was counted', [rv.words, rv.firstJob, rv.summaryWords, rv.bullets, rv.withNumbers, rv.skills.length, rv.unused.length, rv.duty, rv.ranges.length, rv.gaps.length], [220, 13, 67, 7, 2, 22, 19, 5, 3, 1]);
eq('review: the gap is the year between the two jobs', [rv.gaps[0].months, T.monthLabel(rv.gaps[0].from), T.monthLabel(rv.gaps[0].to)], [12, 'Mar 2021', 'Feb 2022']);
const fixOf = function (r, rx) { return r.fixes.filter(function (f) { return rx.test(f.t); })[0]; };
ok('review: duty lines are quoted in the visitor’s own words', fixOf(rv, /describe duties/).q.join('|').indexOf('- Responsible for the backend of the online store|- Worked on the checkout') === 0 && fixOf(rv, /describe duties/).q.length === 5, fixOf(rv, /describe duties/));
ok('review: the gap quotes both date lines', JSON.stringify(fixOf(rv, /A break of 12 months/).q) === JSON.stringify(['Jan 2019 – Feb 2021', '03/2022 - present']));
ok('review: the long line is quoted, shortened', /^- Duties included fixing bugs.*…$/.test(fixOf(rv, /longer than two lines/).q[0]) && fixOf(rv, /longer than two lines/).q[0].length <= 140);
ok('review: first-screen findings quote the summary and the skills line', /^I am a passionate/.test(fixOf(rv, /summary runs to 67 words/).q[0]) && /^Python, Django/.test(fixOf(rv, /22 skills are listed before any job/).q[0]) && !!fixOf(rv, /first job starts on line 13/));
ok('review: unused skills are named', /JavaScript, React, PostgreSQL/.test(fixOf(rv, /19 of 22 listed skills/).d) && rv.unused.indexOf('Python') < 0 && rv.unused.indexOf('Django') < 0 && rv.unused.indexOf('PHP') < 0, rv.unused);
ok('review: bullets without a number are quoted', fixOf(rv, /2 of 7 bullet points/).q.length === 3);
ok('review: the costliest checks come first', /first job|summary|skills are listed/.test(rv.fixes[0].t) && /break of/.test(rv.fixes[rv.fixes.length - 1].t), rv.fixes.map(function (f) { return f.t; }));
eq('review: weaknesses are the checks that lost points, strengths the rest', [rv.weaknesses.length, rv.strengths.length], [6, 0]);
const GOOD_CV = 'Alex Morgan\nSenior Backend Engineer\nalex@example.com · Berlin\n\nSummary\nBackend engineer with 8 years of experience building payment APIs and data pipelines in Python and Go.\n\n' +
  'Experience\nSenior Backend Engineer, Example Co\nMar 2021 – present\n- Built a payments API in Python and PostgreSQL that handles 4 million requests a day\n- Cut p95 latency from 900 ms to 250 ms by adding Redis caching\n' +
  '- Moved 30 services to Kubernetes on AWS with Terraform\n- Mentored four engineers who now run the on-call rota\n- Wrote the runbooks that the support team uses during incidents\n\n' +
  'Backend Engineer, Sample Ltd\nJun 2017 – Feb 2021\n- Wrote REST and GraphQL services in Python for 200 business customers\n- Set up CI/CD with GitHub Actions and cut release time from 2 hours to 15 minutes\n' +
  '- Rebuilt the billing export in Go, which removed 12 hours of manual work a month\n- Led the move from MySQL to PostgreSQL without downtime for customers\n\n' +
  'Junior Developer, Demo Studio\nJul 2014 – May 2017\n- Built internal tools in Python for a team of 25 people\n- Automated the weekly sales report, saving 6 hours a week\n- Fixed bugs in the customer portal and wrote the first test suite for it\n' +
  '- Trained two interns who later joined the team as developers\n\nEducation\nBSc Computer Science, Example University\n2010 – 2014\n\nSkills\nPython, Go, PostgreSQL, Redis, Kubernetes, AWS, Terraform, GraphQL, CI/CD\n\n' +
  'Projects\nOpen-source rate limiter for Python web services, used by three small companies in production since 2022. I maintain the project, review contributions and write the release notes. ' +
  'Speaker at two local meetups about running PostgreSQL at scale, with slides and recordings published online for anyone to read and reuse in their own teams and study groups.';
rv = T.resumeReview(GOOD_CV, NOW);
eq('review: a sound resume gets full points', [rv.score, rv.verdict, rv.fixes.length, rv.weaknesses.length, rv.strengths.length], [10, 'Reads well on a first skim', 0, 0, 6]);
eq('review: what was counted in it', [rv.firstJob <= 12, rv.bullets, rv.withNumbers, rv.skills.length, rv.unused.length, rv.ranges.length, rv.gaps.length, rv.pages], [true, 13, 8, 9, 0, 4, 0, 'about one page']);
ok('review: strengths name their check', rv.strengths.map(function (s) { return s.name; }).join() === 'First screen,Wording,Numbers,Skills,Gaps,Length');
rv = T.resumeReview(GOOD_CV.replace('Mar 2021 – present', 'Spring 2021 onwards').replace('Jun 2017 – Feb 2021', 'four years').replace('Jul 2014 – May 2017', 'three years').replace('2010 – 2014', 'class of 2014').replace('since 2022', 'for years'), NOW);
eq('review: unreadable dates are said plainly and cost half a point', [pts(rv).gaps, !!fixOf(rv, /dates could not be read/), rv.ranges.length], [0.5, true, 0]);
rv = T.resumeReview(GOOD_CV.replace('\n\nSkills\nPython, Go, PostgreSQL, Redis, Kubernetes, AWS, Terraform, GraphQL, CI/CD', ''), NOW);
eq('review: no skills line', [pts(rv).skills, !!fixOf(rv, /No skills line found/)], [0.5, true]);
rv = T.resumeReview(GOOD_CV.replace('Skills\nPython, Go,', 'Skills: Python, Go,').replace('GraphQL, CI/CD', 'GraphQL, CI/CD\nLanguages: English (fluent), German'), NOW);
eq('review: an inline “Skills:” line and a labelled line inside the block are both read', [rv.skills.slice(0, 2), rv.skills.indexOf('German') > 0, rv.skills.indexOf('English') > 0, pts(rv).skills], [['Python', 'Go'], true, true, 1.5]);
rv = T.resumeReview(GOOD_CV.replace('Mar 2021 – present', 'Mar 2022 – present'), NOW);
eq('review: one gap costs half a point', [pts(rv).gaps, rv.gaps.length, rv.score], [0.5, 1, 9.5]);
rv = T.resumeReview(GOOD_CV.replace('- Built a payments API', '- Responsible for a payments API'), NOW);
eq('review: one duty line costs one point', [pts(rv).wording, rv.duty, rv.score], [1, 1, 9]);
rv = T.resumeReview(GOOD_CV.replace('Experience\n', '').replace('Summary\n', ''), NOW);
eq('review: without headings the first dated line starts the experience', [rv.firstJob != null, pts(rv).wording, rv.bullets], [true, 2, 13]);
rv = T.resumeReview('Pat Example. I am a baker with many years of work in kitchens of every size and kind. '.repeat(8), NOW);
eq('review: text with no job, no dates and no bullets', [pts(rv), rv.firstJob, rv.words], [{ screen: 0, wording: 2, numbers: 0, skills: 0.5, gaps: 0.5, length: 0.5 }, null, 144]);
eq('review: too little text', [T.resumeReview('Alex Morgan, engineer.').error, T.resumeReview('').error, T.resumeReview(null).words], ['short', 'short', 0]);
rv = T.resumeReview(GOOD_CV + ('\n- Shipped one more feature for 10 customers and wrote the notes for the release that followed it').repeat(80), NOW);
eq('review: a very long resume loses the length point', [pts(rv).length, rv.pages, !!fixOf(rv, /more than two pages/)], [0.5, 'more than two pages', true]);
eq('review: the thresholds are the ones printed on the page', T.REVIEW, { screen: 12, summary: 60, before: 10, list: 20, gap: 6, onePage: 650, twoPages: 1300, thin: 250, least: 150 });

/* LinkedIn profile review */
const levels = function (r) { const o = {}; r.items.forEach(function (i) { o[i.level] = (o[i.level] || 0) + 1; }); return o; };
const item = function (r, rx) { return r.items.filter(function (i) { return rx.test(i.t); })[0]; };
let lr = T.linkedinReview({ headline: 'OPEN TO WORK 🚀🚀🚀 | Passionate, results-driven guru | Dream big!',
  about: 'PASSIONATE ABOUT TECHNOLOGY!!! Jordan is a hard-working team player and a true thought leader with a proven track record. Jordan thinks outside the box and always gives everything. Jordan has worked in many companies and loves new challenges.' });
eq('linkedin review: the example has ten things to fix', [lr.fixes, lr.notes, lr.headline, lr.about, levels(lr)], [10, 0, 66, 242, { fix: 1, warn: 9, ok: 1 }]);
ok('linkedin review: “open to work” alone is the first fix and quotes the headline', lr.items[0].level === 'fix' && /only says you are looking/.test(lr.items[0].t) && /^OPEN TO WORK/.test(lr.items[0].q[0]), lr.items[0]);
ok('linkedin review: buzzwords are named', /passionate, results-driven, guru/.test(item(lr, /in the headline: /).t) && /6 buzzwords/.test(item(lr, /in the About text: /).t) && item(lr, /in the About text: /).q.length === 2);
ok('linkedin review: third person, capitals, no number, no contact line', /^Jordan is a hard-working/.test(item(lr, /first person/).q[0]) && item(lr, /Capital letters/).q[0] === 'PASSIONATE ABOUT TECHNOLOGY' && !!item(lr, /No number/) && /loves new challenges\.$/.test(item(lr, /No ask/).q[0]));
ok('linkedin review: three emoji in a headline are counted', /^3 emoji/.test(item(lr, /emoji in the headline/).t));
lr = T.linkedinReview({ headline: 'Senior Backend Engineer | Python, PostgreSQL | Payments',
  about: 'I am a backend engineer with 8 years of experience building payment systems for online shops. I help product teams ship reliable APIs: at Example Co I cut failed charges by 30% for two million users. My strongest areas are Python, PostgreSQL and Kafka. I am now looking for senior backend roles at product companies. The best way to reach me is a message here on LinkedIn.' });
eq('linkedin review: a sound profile has nothing to fix', [lr.fixes, lr.notes, levels(lr)], [0, 0, { ok: 7 }]);
ok('linkedin review: the opening is at most 300 characters and ends at a word', lr.opening.length <= 300 && lr.more === true && lr.about.indexOf === undefined && /\w$/.test(lr.opening), lr.opening);
lr = T.linkedinReview({ headline: 'Engineer '.repeat(30).trim(), about: '' });
ok('linkedin review: a headline over 220 characters quotes what is cut off', lr.headline === 269 && /49 over the limit/.test(lr.items[0].t) && lr.items[0].q[0].length === 49 && !!item(lr, /No About text/), lr.items[0]);
eq('linkedin review: a bare job title is a note, not a fault', T.linkedinReview({ headline: 'Engineer' }).items.filter(function (i) { return i.level === 'info'; }).map(function (i) { return i.t; }), ['The headline uses 8 of 220 characters', 'A job title, but no field or specialty']);
ok('linkedin review: a slogan has no job title', !!item(T.linkedinReview({ headline: 'Helping brands dream bigger every single day' }), /No job title found/));
ok('linkedin review: a company name is not a field', !!item(T.linkedinReview({ headline: 'Manager at Acme Widgets' }), /no field or specialty/));
ok('linkedin review: a headline in capitals', !!item(T.linkedinReview({ headline: 'SENIOR ACCOUNTANT FOR SMALL BUSINESSES' }), /capital letters/));
lr = T.linkedinReview({ headline: 'Nurse | Intensive care', about: 'I am a nurse. '.repeat(200) });
ok('linkedin review: an About text over 2,600 characters', /over the limit/.test(item(lr, /About text is/).t) && lr.about > 2600);
lr = T.linkedinReview({ headline: 'Data analyst | SQL, Python', about: 'I am a data analyst and I turn raw sales tables into weekly reports that people read. Over five years I have built 40 dashboards. '.repeat(3) + 'Message me here.' });
ok('linkedin review: an opening that does not say for whom is a note', item(lr, /who you do it for/).level === 'info' && lr.fixes === 0, lr.items.map(function (i) { return i.level + ' ' + i.t; }));
lr = T.linkedinReview({ about: '⭐ I help teams ⭐ ship ⭐ faster ⭐ for 10 clients ⭐ every year ⭐ write to me ⭐' });
ok('linkedin review: emoji overload in the About text, and a missing headline', /^7 emoji/.test(item(lr, /emoji in the About/).t) && !!item(lr, /No headline/));
eq('linkedin review: empty', [T.linkedinReview({}).empty, T.linkedinReview({ headline: '  ', about: '\n' }).empty, T.linkedinReview({}).fixes], [true, true, 0]);

/* offer check */
const OD = { q: QS, min: 20, date: 'Nov 13, 2026', g: {
  '||': [900, 120, 170].concat(VALS.map(function (v) { return v / 1000; })),
  'engineering||': [500, 130, 180].concat(VALS.map(function (v) { return v / 1000 + 10; })),
  'engineering|Senior|': [200, 150, 210].concat(VALS.map(function (v) { return v / 1000 + 30; })),
  '|Junior|': [60, 70, 95].concat(VALS.map(function (v) { return v / 1000 - 50; })) } };
let oc = T.offerCheck(OD, '151,200', 'engineering', 'Senior');           // this group: median 180, quarters 150 and 210
eq('offer check: 16% below the median, on the lower quarter line', [oc.group.median, oc.group.p25, oc.group.p75, oc.zone, Math.round(oc.diff), oc.wider, oc.verdict], [180000, 150000, 210000, 'mid', -16, false, '16% below the median, inside the middle half: there is room to ask']);
oc = T.offerCheck(OD, '140k', 'engineering', 'Senior');
eq('offer check: below the lower quarter', [oc.pay, oc.zone, oc.verdict, oc.group.n], [140000, 'low', '22% below the median: worth asking for more', 200]);
oc = T.offerCheck(OD, '185000', 'engineering', 'Senior');
eq('offer check: close to the median', [oc.zone, oc.verdict], ['mid', 'Close to the median: in line with what postings advertise']);
eq('offer check: above the median, inside the middle half', T.offerCheck(OD, '200000', 'engineering', 'Senior').verdict, '11% above the median, inside the middle half');
oc = T.offerCheck(OD, '260000', 'engineering', 'Senior');
eq('offer check: above the upper quarter', [oc.zone, oc.verdict], ['high', '44% above the median: higher than three quarters of the advertised ranges']);
ok('offer check: the position among postings', T.offerCheck(OD, '180000', 'engineering', 'Senior').pct === 50 && T.offerCheck(OD, '50000', 'engineering', 'Senior').pct === 0 && T.offerCheck(OD, '900000', 'engineering', 'Senior').pct === 100);
oc = T.offerCheck(OD, '100000', 'engineering', 'Junior');
eq('offer check: too few postings, every category at the same level is used first', [oc.cat, oc.lvl, oc.wider, oc.mixesLevels, oc.mixesCategories, oc.group.n, oc.group.median, oc.verdict], ['', 'Junior', true, false, true, 60, 100000, 'Close to the median of the wider group']);
eq('offer check: …and the same category at any level is given as a second yardstick', [oc.also.cat, oc.also.lvl, oc.also.group.n, oc.also.group.median], ['engineering', '', 500, 160000]);
oc = T.offerCheck(OD, '60000', 'design', 'Junior');
eq('offer check: a low offer in a wider group is not told to ask for more', [oc.cat, oc.lvl, oc.zone, oc.also, oc.verdict], ['', 'Junior', 'low', null, '40% below the median of the wider group: low for that group, which is only a rough guide']);
oc = T.offerCheck(OD, '100000', 'engineering', 'Lead');
eq('offer check: then the same category at any level, said to mix levels', [oc.cat, oc.lvl, oc.wider, oc.mixesLevels, oc.mixesCategories, oc.group.n, oc.also], ['engineering', '', true, true, false, 500, null]);
oc = T.offerCheck(OD, '100000', 'design', 'Lead');
eq('offer check: then all postings', [oc.cat, oc.lvl, oc.wider, oc.mixesLevels, oc.mixesCategories, oc.group.n], ['', '', true, true, true, 900]);
eq('offer check: a wider group gets the position without the advice', [T.offerCheck(OD, '85000', 'design', 'Junior').verdict, T.offerCheck(OD, '300000', 'design', 'Junior').verdict], ['15% below the median of the wider group, inside the middle half', '200% above the median of the wider group: higher than three quarters of its advertised ranges']);
eq('offer check: a category with too few postings, any level', [T.offerCheck(OD, '100000', 'design', '').cat, T.offerCheck(OD, '100000', 'design', '').mixesLevels], ['', false]);
eq('offer check: all categories, any level is not “wider”', T.offerCheck(OD, '150000', '', '').wider, false);
eq('offer check: nothing typed, junk, zero', [T.offerCheck(OD, '', 'engineering', 'Senior'), T.offerCheck(OD, 'abc', '', ''), T.offerCheck(OD, '0', '', '')], [null, null, null]);
eq('offer check: no data at all', [T.offerCheck(null, '150000', '', '').group, T.offerCheck({ q: QS, g: {} }, '150000', 'engineering', 'Senior').group], [null, null]);
eq('offer check: a European figure', T.offerCheck(OD, '150.000', '', '').pay, 150000);

// ---- an old resume read back into the builder
const CV1 = ['JANE DOE', 'Senior Backend Engineer', 'Berlin, Germany | jane.doe@mail.com | +49 151 2345 6789 | linkedin.com/in/janedoe', '',
  'SUMMARY', 'Backend engineer with 8 years in payments. Built systems that handle 2M transactions a day.', '',
  'EXPERIENCE', 'Senior Backend Engineer', 'Stripe, Berlin\tJan 2021 – Present', '• Led the move to event sourcing, cutting incidents by 40%', '• Mentored 5 engineers',
  'Backend Engineer at N26', '2017 - 2020', '- Built the card ledger in Go', '- Reduced latency 30%', '',
  'Education:', 'B.Sc. Computer Science', 'TU Munich, 2013 – 2017', '', 'SKILLS', 'Languages: Go, Python, SQL', 'Tools: Kafka, PostgreSQL, AWS, Go'].join('\r\n');
const R1 = T.parseResume(CV1);
eq('import: name from capitals, headline, place', [R1.name, R1.title, R1.place], ['Jane Doe', 'Senior Backend Engineer', 'Berlin, Germany']);
eq('import: contacts', [R1.email, R1.phone, R1.links], ['jane.doe@mail.com', '+49 151 2345 6789', 'linkedin.com/in/janedoe']);
eq('import: summary', R1.summary, 'Backend engineer with 8 years in payments. Built systems that handle 2M transactions a day.');
eq('import: two jobs, title and company on separate lines or with "at"', R1.exp.map(function (x) { return [x.role, x.org, x.dates]; }),
  [['Senior Backend Engineer', 'Stripe, Berlin', 'Jan 2021 – Present'], ['Backend Engineer', 'N26', '2017 – 2020']]);
eq('import: bullet points become lines, without the bullet', R1.exp[0].text, 'Led the move to event sourcing, cutting incidents by 40%\nMentored 5 engineers');
eq('import: education, degree first', R1.edu, [{ what: 'B.Sc. Computer Science', org: 'TU Munich', dates: '2013 – 2017' }]);
eq('import: skills without their labels and without repeats', R1.skills, 'Go, Python, SQL, Kafka, PostgreSQL, AWS');
const R2 = T.parseResume('Max Mustermann\nmax@example.org\n\nWork Experience\nAcme GmbH — Data Analyst (03/2019 – 06/2023)\nBuilt the weekly sales report used by 40 managers.\nAutomated invoice checks in Python.\n\nEducation\nUniversity of Vienna\nMaster of Science, Statistics, 2018\n');
eq('import: "Company — Role (dates)" turned round, and sentences without bullets', R2.exp.map(function (x) { return [x.role, x.org, x.dates, x.text.split('\n').length]; }), [['Data Analyst', 'Acme GmbH', '03/2019 – 06/2023', 2]]);
eq('import: school line, then the degree with a year', R2.edu, [{ what: 'Master of Science, Statistics', org: 'University of Vienna', dates: '2018' }]);
eq('import: no headline invented from an email line', [R2.name, R2.title], ['Max Mustermann', '']);
eq('import: nothing to read', T.parseResume('').exp, []);
// 21 Dec 2026: the title and the company on one line with a comma between them, as this site's own sheets print them
const R5 = T.parseResume('Dana Whitfield\nWarehouse Lead\nExperience\nWarehouse Lead, Buckeye Freight, Columbus, OH Mar 2021 - now\n- Ran a team of 14\nForklift Operator, Ohio Cold Storage Jan 2018 - Feb 2021\n- Moved 220 pallets a shift\nMercy Hospital, Registered Nurse 2015 - 2018\n- Cared for 6 patients a shift\nStripe, Berlin 2013 - 2015\nBackend Engineer\n- Built the ledger');
eq('import: title, company with a comma', R5.exp.map(function (x) { return [x.role, x.org]; }), [['Warehouse Lead', 'Buckeye Freight, Columbus, OH'], ['Forklift Operator', 'Ohio Cold Storage'], ['Registered Nurse', 'Mercy Hospital'], ['Backend Engineer', 'Stripe, Berlin']]);
// 27 Nov 2026, a Word resume as CVMaker was tested with: the phone keeps its bracket, the degree and the school are split, two certificates
// on one line are two; nothing is added that the file does not say (no country code, no gender)
const R4 = T.parseResume('Jordan Ellis\nSEO Specialist · Austin, TX · (555) 010-2345 · jordan@example.com\nEDUCATION\nB.A. in Communication, University of North Texas, Denton, TX · 2020\nCERTIFICATIONS\nGoogle Analytics Certification (2024) · HubSpot Content Marketing (2023)\n');
eq('import: the phone as written, bracket and all', R4.phone, '(555) 010-2345');
eq('import: degree, then school', [R4.edu[0].what, R4.edu[0].org, R4.edu[0].dates], ['B.A. in Communication', 'University of North Texas, Denton, TX', '2020']);
eq('import: two certificates on one line', R4.cert.map(function (c) { return [c.name, c.date]; }), [['Google Analytics Certification', '2024'], ['HubSpot Content Marketing', '2023']]);
eq('import: no field the file does not have', Object.keys(R4).sort(), ['award', 'cert', 'course', 'edu', 'email', 'exp', 'lang', 'links', 'name', 'phone', 'place', 'proj', 'pub', 'ref', 'skills', 'summary', 'title', 'vol']);
// ---- volunteering, awards, publications, courses and references (23 Dec 2026): read from a file, and out to JSON Resume and back
const R6 = T.parseResume(['Ann Lee', 'Registered Nurse', 'ann@lee.org', 'Experience', 'Registered Nurse, Seton Hospital 2019 - now', '- Cared for 6 patients a shift',
  'Volunteer Experience', 'First Aid Volunteer, Red Cross 2017 - 2019', '- Taught first aid to 120 people', 'Awards and Honors', 'Nurse of the Year, Seton Hospital, 2022',
  'Publications', 'Fewer falls on night shifts, Journal of Nursing, 2021', 'Courses', 'Advanced Cardiac Life Support, American Heart Association, 2023',
  'References', 'Dr. Mark Chen – Head of Nursing, Seton Hospital', 'mark.chen@seton.org', 'Jill Park', 'Charge Nurse, Seton Hospital', '(555) 010-2299'].join('\n'));
eq('import: volunteering read as a job', R6.vol, [{ role: 'First Aid Volunteer', org: 'Red Cross', dates: '2017 – 2019', text: 'Taught first aid to 120 people' }]);
eq('import: awards, publications, courses', [R6.award, R6.pub, R6.course], [[{ name: 'Nurse of the Year', org: 'Seton Hospital', date: '2022' }],
  [{ name: 'Fewer falls on night shifts', org: 'Journal of Nursing', date: '2021' }], [{ name: 'Advanced Cardiac Life Support', org: 'American Heart Association', date: '2023' }]]);
eq('import: references, on one line or three', R6.ref, [{ name: 'Dr. Mark Chen', org: 'Head of Nursing, Seton Hospital', contact: 'mark.chen@seton.org' },
  { name: 'Jill Park', org: 'Charge Nurse, Seton Hospital', contact: '(555) 010-2299' }]);
eq('import: the experience still ends where volunteering starts', R6.exp.length, 1);
eq('import: "References available on request" alone adds no reference', T.parseResume('Ann Lee\nExperience\nNurse, Seton 2019 - now\nReferences\nAvailable upon request').ref, []);
const more6 = { vol: R6.vol, award: R6.award, pub: R6.pub, course: R6.course, ref: R6.ref };
const back6 = T.fromJsonResume(JSON.parse(JSON.stringify(T.toJsonResume(Object.assign({ name: 'Ann Lee' }, more6)))));
eq('JSON Resume: the five new sections out and back', [back6.vol, back6.award, back6.pub, back6.course, back6.ref], [more6.vol, more6.award, more6.pub, more6.course, more6.ref]);
eq('JSON Resume out: the schema names', Object.keys(T.toJsonResume(more6)).filter(function (k) { return /volunteer|awards|publications|references/.test(k); }), ['volunteer', 'awards', 'publications', 'references']);
const own = { basics: { name: 'Alex Morgan', label: 'Data Analyst', email: 'a@b.co', phone: '', summary: 'S', location: { address: 'Lisbon, Portugal' }, profiles: [{ network: 'github.com', url: 'https://github.com/alexm' }] },
  work: [{ name: 'Acme', position: 'Analyst', summary: '2021 – now', highlights: ['Cut costs 10%'] }], education: [{ institution: 'Uni', area: 'Economics', studyType: '', endDate: '2020' }], skills: [{ name: 'SQL' }, { name: 'Excel', keywords: ['Power Query'] }] };
const J = T.fromJsonResume(own);
eq('import JSON Resume: our own download comes back the same', [J.name, J.title, J.place, J.links, J.exp, J.edu, J.skills],
  ['Alex Morgan', 'Data Analyst', 'Lisbon, Portugal', 'github.com/alexm', [{ role: 'Analyst', org: 'Acme', dates: '2021 – now', text: 'Cut costs 10%' }], [{ what: 'Economics', org: 'Uni', dates: '2020' }], 'SQL, Excel, Power Query']);
eq('import JSON Resume: standard dates', T.fromJsonResume({ basics: {}, work: [{ name: 'X', position: 'Y', startDate: '2019-01', endDate: '', summary: 'Ran the team.' }] }).exp[0], { role: 'Y', org: 'X', dates: '2019-01 – now', text: 'Ran the team.' });
eq('import JSON Resume: not a resume', [T.fromJsonResume({ a: 1 }), T.fromJsonResume(null)], [null, null]);


// ---- hints under each line of a job in the resume builder
const lh = function (l) { const r = T.lineHints(l); return r ? [r.ok, r.hints.map(function (h) { return h.level; })] : null; };
eq('line hints: a strong line passes', lh('Built a payments API used by 40 banks, cutting settlement time by 12%'), [true, []]);
eq('line hints: duty wording is a fix', lh('Responsible for the payments API and its 3 integrations with partner banks')[1][0], 'fix');
eq('line hints: a weak first word is a fix', T.lineHints('Helped the team ship 4 releases of the mobile app this year').hints[0].level, 'fix');
eq('line hints: no verb, no number, short', lh('Payments API'), [false, ['warn', 'warn', 'warn']]);
eq('line hints: present tense for the current job is fine', lh('Lead a team of 6 engineers who ship the mobile app every week'), [true, []]);
eq('line hints: "Manages" and "Plan" count as verbs', [lh('Manages a budget of $2M across three regions and two product lines')[0], lh('Plan the quarterly roadmap with 5 product managers and sales')[0]], [true, true]);
eq('line hints: "I" and "we" are only a note', lh('Led the launch where we grew sign-ups by 30% in two months')[1], ['info']);
eq('line hints: a year is not a result number', lh('Launched the new onboarding flow for customers in 2023 with the design team')[1], ['warn']);
eq('line hints: a number in words counts', lh('Doubled weekly active users of the reporting dashboard after the redesign')[0], true);
eq('line hints: bullets stripped, empty lines skipped', [T.lineHints('- Cut cloud costs by 18% by moving batch jobs to spot instances').text, T.lineHints('   '), T.lineHints(null)], ['Cut cloud costs by 18% by moving batch jobs to spot instances', null, null]);
eq('line hints: over two lines of the page', T.lineHints('Built ' + 'a very long description of the work and its many parts '.repeat(4) + 'for 10 teams').hints.some(function (h) { return /^Long/.test(h.t); }), true);

// ---- the summary request for an AI assistant, in four tones
const tones = T.TONES.map(function (t) { return T.summaryAsk('CV TEXT', t[0]); });
eq('summary ask: four different requests', new Set(tones).size, 4);
eq('summary ask: every tone forbids inventing and carries the resume', tones.every(function (t) { return /Do not add anything that is not in my resume/.test(t) && /MY RESUME:\nCV TEXT$/.test(t); }), true);
eq('summary ask: an unknown tone falls back to plain', T.summaryAsk('X', 'shouty'), T.summaryAsk('X', 'plain'));
eq('summary ask: the short tone names the length', /under 35 words/.test(T.summaryAsk('X', 'short')), true);
eq('summary ask: a target posting is included', /JOB POSTING:\nPOST TEXT\n\nMY RESUME:\nX$/.test(T.summaryAsk('X', 'warm', 'POST TEXT')), true);

// ---- projects, certificates and languages: JSON Resume out and back, and read from an old resume
const fullCv = { name: 'Alex Morgan', title: 'Data Analyst', email: 'a@b.co', phone: '', place: 'Lisbon', links: 'github.com/alexm', summary: 'S', skills: 'SQL, Excel',
  exp: [{ role: 'Analyst', org: 'Acme', dates: '2021 – now', text: '- Cut costs 10%\nBuilt the weekly report' }], edu: [{ what: 'Economics', org: 'Uni', dates: '2020' }],
  proj: [{ name: 'Rent tracker', link: 'github.com/alexm/rent', text: 'Charts rents in 12 cities\nUsed by 300 people' }, { name: '', link: '', text: '' }],
  cert: [{ name: 'Google Data Analytics', org: 'Coursera', date: '2022' }], lang: [{ name: 'English', level: 'Fluent' }, { name: 'Portuguese', level: 'Native' }] };
const jout = T.toJsonResume(fullCv);
eq('JSON Resume out: projects, certificates, languages in the schema names', [jout.projects, jout.certificates, jout.languages],
  [[{ name: 'Rent tracker', url: 'https://github.com/alexm/rent', highlights: ['Charts rents in 12 cities', 'Used by 300 people'] }], [{ name: 'Google Data Analytics', issuer: 'Coursera', date: '2022' }],
   [{ language: 'English', fluency: 'Fluent' }, { language: 'Portuguese', fluency: 'Native' }]]);
eq('JSON Resume out: bullet marks dropped from highlights', jout.work[0].highlights, ['Cut costs 10%', 'Built the weekly report']);
const back = T.fromJsonResume(JSON.parse(JSON.stringify(jout)));
eq('JSON Resume: out and back gives the same resume', [back.exp, back.edu, back.proj, back.cert, back.lang, back.skills],
  [[{ role: 'Analyst', org: 'Acme', dates: '2021 – now', text: 'Cut costs 10%\nBuilt the weekly report' }], fullCv.edu, [{ name: 'Rent tracker', link: 'github.com/alexm/rent', text: 'Charts rents in 12 cities\nUsed by 300 people' }], fullCv.cert, fullCv.lang, 'SQL, Excel']);
eq('JSON Resume out: an old resume without the new sections', [T.toJsonResume({ name: 'X', exp: 'broken' }).projects, T.toJsonResume({}).work], [[], []]);
// 23 Dec 2026: Interests go into the JSON file and come back the same; an outside file's keywords are kept
const ints = 'Volunteer soccer coach, two seasons · Half-marathons, three finished';
eq('JSON Resume out: interests, one per item', T.toJsonResume({ interests: ints }).interests, [{ name: 'Volunteer soccer coach, two seasons' }, { name: 'Half-marathons, three finished' }]);
eq('JSON Resume: interests out and back', T.fromJsonResume(JSON.parse(JSON.stringify(T.toJsonResume({ name: 'A', interests: ints })))).interests, ints);
eq('import JSON Resume: interests with keywords', T.fromJsonResume({ basics: {}, interests: [{ name: 'Wildlife', keywords: ['Ferrets', 'Unicorns'] }, { name: 'Chess' }, {}] }).interests, 'Wildlife (Ferrets, Unicorns) · Chess');
eq('JSON Resume: no interests', [T.toJsonResume({}).interests, T.fromJsonResume({ basics: {} }).interests], [[], '']);
const CV3 = ['Sam Lee', 'Frontend Developer', 'sam@lee.dev', '', 'Experience', 'Frontend Developer at Shopline', '2021 – present', '- Built the checkout in React, lifting conversion 8%', '',
  'Projects', 'Budget Buddy — github.com/samlee/budget-buddy', '- A budgeting app in React Native with 2,000 downloads', 'Open-source date picker', 'Used by 40 projects on npm.', '',
  'Certifications', 'AWS Certified Developer – Associate, Amazon Web Services, 2023', 'Google UX Design Certificate — Coursera (2021)', 'Scrum Master', '',
  'Languages', 'English (native), Spanish – B2, JavaScript', '', 'Skills', 'React, TypeScript, CSS'].join('\n');
const R3 = T.parseResume(CV3);
eq('import: projects with a link and their lines', R3.proj, [{ name: 'Budget Buddy', link: 'github.com/samlee/budget-buddy', text: 'A budgeting app in React Native with 2,000 downloads' },
  { name: 'Open-source date picker', link: '', text: 'Used by 40 projects on npm.' }]);
eq('import: certificates with issuer and year', R3.cert, [{ name: 'AWS Certified Developer – Associate', org: 'Amazon Web Services', date: '2023' },
  { name: 'Google UX Design Certificate', org: 'Coursera', date: '2021' }, { name: 'Scrum Master', org: '', date: '' }]);
eq('import: spoken languages with level; a programming language goes to the skills', [R3.lang, R3.skills], [[{ name: 'English', level: 'native' }, { name: 'Spanish', level: 'B2' }], 'React, TypeScript, CSS, JavaScript']);
eq('import: the job is still read', R3.exp.map(function (x) { return [x.role, x.org]; }), [['Frontend Developer', 'Shopline']]);
eq('import: no new sections in an old resume', [R1.proj, R1.cert, R1.lang], [[], [], []]);
var nurse = T.parseResume('Ana Díaz Lima, RN, BSN | Clinic Nurse\nEl Paso, TX 79901 | +1 915.555.0123 ext. 4\nClinical Rotations\nStudent Nurse | Lake Hospital Summer 2019\n• Checked vital signs.');
eq('import: credentials, ZIP and extension', [nurse.name, nurse.title, nurse.place, nurse.phone], ['Ana Díaz Lima, RN, BSN', 'Clinic Nurse', 'El Paso, TX 79901', '+1 915.555.0123 ext. 4']);
var zipPhone = T.parseResume('Maya Linley\nAustin, TX 78701 512 555 0113 maya@example.com');
eq('import: the ZIP ends before the phone even without a bar', [zipPhone.place, zipPhone.phone], ['Austin, TX 78701', '512 555 0113']);
eq('import: a short rotation keeps its season', nurse.exp, [{ role: 'Student Nurse', org: 'Lake Hospital', dates: 'Summer 2019', text: 'Checked vital signs.' }]);
var promoted = T.parseResume('Experience\nLake Books, Tacoma, WA\nStore Manager | 2021-03 – Present\n• Led the 2022 – 2023 move\ninto a larger store.\nCashier | 2019-06 - 2021-02\n• Closed the register.');
eq('import: promotions share an employer, a wrap stays in the bullet', promoted.exp, [
  { role: 'Store Manager', org: 'Lake Books, Tacoma, WA', dates: '2021-03 – Present', text: 'Led the 2022 – 2023 move into a larger store.' },
  { role: 'Cashier', org: 'Lake Books, Tacoma, WA', dates: '2019-06 – 2021-02', text: 'Closed the register.' }]);
var plain = T.parseResume("Maya Lane\nCook, Green Cafe Mar '19 to date\n- Opened at 5.\nPage 1 of 2\nMaya Lane\n- Prepared lunch.\nBS, West College, May 2018\nGPA: 3.7");
eq('import: no headings, repeated name, degree notes', [plain.exp[0], plain.edu[0]], [
  { role: 'Cook', org: 'Green Cafe', dates: "Mar '19 to date", text: 'Opened at 5.\nPrepared lunch.' }, { what: 'BS, GPA: 3.7', org: 'West College', dates: 'May 2018' }]);
var ownContact = T.parseResume('Languages: Python, Go\nInterests: Trail running\nReferences\nSam Lane, Director, Lake Books\t206-555-0109\nAdditional Information\nAvailable Saturdays');
eq('import: a reference is not the applicant, unmatched lines go to review', [ownContact.phone, ownContact.ref[0], ownContact.skills, ownContact.interests, ownContact.unplaced],
  ['', { name: 'Sam Lane', org: 'Director, Lake Books', contact: '206-555-0109' }, 'Python, Go', 'Trail running', ['Additional Information', 'Available Saturdays']]);
var manySkills = Array(42).join('x').split('').map(function (_, i) { return 'Tool ' + i; }).concat('Programmable logic controller troubleshooting');
eq('import: no skill count or length cutoff', T.parseResume('Skills: ' + manySkills.join(' | ')).skills, manySkills.join(', '));
var shifts = T.parseResume('Experience\nServer, Red Cafe 2022 - Present\nTake orders.  Clear tables.\nBay Store, Tulsa, OK\nCrew Member, 2019 to 2022\n– Packed orders\nNorth Hall    Ada, OK\nFloor Relief    2017 – 2019\n– Covered breaks');
eq('import: the employer above a dated role starts a new job after prose or bullets', shifts.exp, [
  { role: 'Server', org: 'Red Cafe', dates: '2022 – Present', text: 'Take orders. Clear tables.' },
  { role: 'Crew Member', org: 'Bay Store, Tulsa, OK', dates: '2019 – 2022', text: 'Packed orders' },
  { role: 'Floor Relief', org: 'North Hall, Ada, OK', dates: '2017 – 2019', text: 'Covered breaks' }]);
var schools = T.parseResume('Education\nEast University    Denver, CO\nM.Tech Design    2024\nWest College\tArvada, CO\nB.E. Engineering\t2021\nSkills & Interests\nCAD, Italian cooking, Spanish (B2)');
eq('import: school, city and degree columns stop at a combined heading', [schools.edu, schools.skills, schools.lang], [
  [{ what: 'M.Tech Design', org: 'East University, Denver, CO', dates: '2024' }, { what: 'B.E. Engineering', org: 'West College, Arvada, CO', dates: '2021' }],
  'CAD, Italian cooking', [{ name: 'Spanish', level: 'B2' }]]);
var sites = T.parseResume('CV – Eliza Cole\neliza@example.com | ec.studio | work.ec.co.uk\nASP.NET Developer\nProjects\nVue.js kit (v2) (ec.design/kit)\n- Runs on Node.js');
eq('import: keep domain suffixes and the project version', [sites.name, sites.title, sites.links, sites.proj[0]], [
  'Eliza Cole', 'ASP.NET Developer', 'ec.studio, work.ec.co.uk', { name: 'Vue.js kit (v2)', link: 'ec.design/kit', text: 'Runs on Node.js' }]);
eq('import: expiry stays with the date', T.parseResume('Licenses\nEMT, County Board, valid until June 2027').cert,
  [{ name: 'EMT', org: 'County Board', date: 'valid until June 2027' }]);
var jobLines = T.parseResume('Experience\nSales Manager\nLake Co.\nBerlin, Germany\nJan. 2022 – Present\n– Open new accounts\nPine Co.\nAustin, TX\nSales Lead\n2019 to 2021\n2016 to 2019\nAnalyst\nHill Group\nLeeds');
eq('import: four-line jobs in three orders', jobLines.exp, [
  { role: 'Sales Manager', org: 'Lake Co., Berlin, Germany', dates: 'Jan. 2022 – Present', text: 'Open new accounts' },
  { role: 'Sales Lead', org: 'Pine Co., Austin, TX', dates: '2019 – 2021', text: '' },
  { role: 'Analyst', org: 'Hill Group, Leeds', dates: '2016 – 2019', text: '' }]);
eq('import: a description is not a city', T.parseResume('Experience\n2019 to 2021\nSales Manager\nWest Books\nClosed six stores').exp,
  [{ role: 'Sales Manager', org: 'West Books', dates: '2019 – 2021', text: 'Closed six stores' }]);
var ukCV = T.parseResume('Kim Dale\nFlat 2, 15 Mill Road, Leeds LS2 7DJ\n07700 900461\nEmployment History\nShift Team Leader, Oak Depot, Leeds\n2019 to 2022\nEducation and Qualifications\nForklift Licence (RTITB), 2017\nBBA, Finance, Hill University (2014)');
eq('import: UK address, mobile and job', [ukCV.place, ukCV.phone, ukCV.exp[0]], ['Flat 2, 15 Mill Road, Leeds LS2 7DJ', '07700 900461',
  { role: 'Shift Team Leader', org: 'Oak Depot, Leeds', dates: '2019 – 2022', text: '' }]);
eq('import: a licence and a degree', [ukCV.cert[0], ukCV.edu[0]], [{ name: 'Forklift Licence (RTITB)', org: '', date: '2017' },
  { what: 'BBA, Finance', org: 'Hill University', dates: '2014' }]);
var training = T.parseResume('Certifications\nCCRN, AACN, 2022\nBLS | ACLS / PALS · CPR, AED\nCampus Involvement\nTreasurer, Hiking Club, 2020 – 2021');
eq('import: short certificates, issuer and campus role', [training.cert.map(function (c) { return c.name; }), training.cert[0].org, training.vol],
  [['CCRN', 'BLS', 'ACLS', 'PALS', 'CPR', 'AED'], 'AACN', [{ role: 'Treasurer', org: 'Hiking Club', dates: '2020 – 2021', text: '' }]]);
var shortProject = T.parseResume('Skills\nData: SQL, Spark\nTest tools: Jest\nProjects\nlog-check (example.com/log) – finds repeated lines.');
eq('import: skill labels and a project caption', [shortProject.skills, shortProject.proj[0]], ['SQL, Spark, Jest',
  { name: 'log-check', link: 'example.com/log', text: 'finds repeated lines.' }]);
var firstPerson = 'I baked bread at North Loft from 2020 to 2023';
eq('import: keep first-person prose with dates intact', T.parseResume(firstPerson).summary, firstPerson);
var sidebarCV = T.parseResume('Contact\n415-555-0137 (Mobile)\nwww.linkedin.com/in/sam-\nPage 1 of 2\nbaker (LinkedIn)\nTop Skills\nLeadership\nInterviews\nSam Baker\nSales Manager | Retail\nGreater Seattle Area\nSummary\nI train new teams.');
eq('import: sidebar stops at the name, even with a split link and a bar in the headline',
  [sidebarCV.name, sidebarCV.title, sidebarCV.place, sidebarCV.phone, sidebarCV.links, sidebarCV.skills],
  ['Sam Baker', 'Sales Manager | Retail', 'Greater Seattle Area', '415-555-0137', 'www.linkedin.com/in/sam-baker', 'Leadership, Interviews']);
var twoRoles = T.parseResume('Experience\nOak\n6 years\nSales Manager\n2020 - 2023 (3 years)\nBoston, MA\nManaged a team\nAssociate\n2017 - 2020 (3 years)\nNew York, NY\nRecruited staff.');
eq('import: company tenure groups roles without entering their descriptions', twoRoles.exp, [
  { role: 'Sales Manager', org: 'Oak, Boston, MA', dates: '2020 – 2023 (3 years)', text: 'Managed a team' },
  { role: 'Associate', org: 'Oak, New York, NY', dates: '2017 – 2020 (3 years)', text: 'Recruited staff.' }]);
var euCV = T.parseResume('Work Experience\n03/04/2017 – Current\nField Guide\nCity Parks\nCITY: Berlin | WEBSITE: example.com/park\nPersonal skills\nMother tongue(s): German\nOther language(s)\nEnglish\nB2 C1 B2 B1 B2');
eq('import: day first and a language grid', [euCV.exp[0], euCV.lang], [
  { role: 'Field Guide', org: 'City Parks, Berlin', dates: '03/04/2017 – Current', text: 'WEBSITE: example.com/park' },
  [{ name: 'German', level: 'Mother tongue(s)' }, { name: 'English', level: 'B2 C1 B2 B1 B2' }]]);
var fedCV = T.parseResume('Work Experience\nPark Ranger\nCounty Parks\n100 Maple Lane\nColumbus, OH 43215\n01/2020 - Present\nHours per week: 40\nSupervisor: Jane Stowe (614-555-0198)');
eq('import: a supervisor belongs to the job', [fedCV.phone, fedCV.exp], ['', [
  { role: 'Park Ranger', org: 'County Parks, 100 Maple Lane, Columbus, OH 43215', dates: '01/2020 – Present', text: 'Hours per week: 40\nSupervisor: Jane Stowe (614-555-0198)' }]]);
var facultyCV = T.parseResume('Academic Appointments\nLecturer, Lake University\nGrants and Fellowships\nField Grant, Lake Trust, 2023\nPresentations\nGlacier Maps, Ice Forum, 2024\nService\nChair, Faculty Council, 2022 – 2024');
eq('import: keep the appointment, grant, talk and service separate', [facultyCV.exp[0].org, facultyCV.award[0].name, facultyCV.pub[0].org, facultyCV.vol[0].role],
  ['Lake University', 'Field Grant', 'Ice Forum', 'Chair']);
var wrappedBBA = T.parseResume('Education\nHill College\nBachelor of Business Administration - BBA, Human\nResources · (2012 - 2016)');
eq('import: the last line of a degree carries its dates', wrappedBBA.edu,
  [{ what: 'Bachelor of Business Administration - BBA, Human Resources', org: 'Hill College', dates: '2012 – 2016' }]);
var privateLine = 'Sex Female | Date of birth 12/03/1991 | Nationality Italian';
var shortEU = T.parseResume('Lea Martini\nVia Roma 7, 10121 Turin (Italy)\n' + privateLine + '\nJOB APPLIED FOR\nAccountant\nPersonal Skills\nMother tongue(s) Italian\nOther language(s)\nEnglish C1 C1 B2 B2 B2\nDriving licence B');
eq('import: personal details stay out of the resume', [shortEU.place, shortEU.title, shortEU.summary, shortEU.unplaced],
  ['Via Roma 7, 10121 Turin (Italy)', 'Accountant', '', [privateLine]]);
eq('import: compact language levels and licence', [shortEU.lang, shortEU.cert[0].name],
  [[{ name: 'Italian', level: 'native' }, { name: 'English', level: 'B2' }], 'Driving licence B']);
var grantCV = T.parseResume('Eli Lane, Ph.D.\nDepartment of Physics, Pine University\nORCID 0000-0002-1825-0097\nGrants\nHill Trust, "Ion study", $30,000, 2021–2023');
eq('import: a degree, ORCID and grant range', [grantCV.name, grantCV.phone, grantCV.title, grantCV.links, grantCV.award[0]],
  ['Eli Lane, Ph.D.', '', '', 'orcid.org/0000-0002-1825-0097', { name: '"Ion study", $30,000', org: 'Hill Trust', date: '2021 – 2023' }]);
var seriesCV = T.parseResume('Highest Grade: GS-11\nExperience\nField Office, Dover, DE\nBudget Analyst\nSeries: 0560 Pay Plan: GS Grade: 11\n2018 - Present\nHours per week: 40\nJOB RELATED TRAINING\nContracting, 2021');
eq('import: pay information before dates', [seriesCV.title, seriesCV.exp, seriesCV.cert[0].name], ['', [
  { role: 'Budget Analyst', org: 'Field Office, Dover, DE', dates: '2018 – Present', text: 'Series: 0560 Pay Plan: GS Grade: 11\nHours per week: 40' }], 'Contracting']);
var cdlCV = T.parseResume('Work Experince\n2018 - 2023\nLake Freight Ltd, Leeds\nDriver\n✅ Delivered goods.\nLicenses\nCDL, endorsements H, N, T');
eq('import: dates first, trailing town and short endorsements', [cdlCV.exp, cdlCV.cert],
  [[{ role: 'Driver', org: 'Lake Freight Ltd, Leeds', dates: '2018 – 2023', text: 'Delivered goods.' }], [{ name: 'CDL, endorsements H, N, T', org: '', date: '' }]]);
var groupCV = T.parseResume('Tara Bell\nCashier | Store Manager\nHome: 512-555-0121\nMobile: 512-555-0122\nSummary of Qualifications\n• Sales\n• Training\nExperience\nSummit Stores, Austin, TX (2019-Present)\nStore Manager (2022-Present)\nManage three stores\nCashier (2019-2022)\nCovered two registers');
eq('import: headline, summary bullets and second phone', [groupCV.title, groupCV.summary, groupCV.unplaced], ['Cashier | Store Manager', 'Sales\nTraining', ['512-555-0122']]);
eq('import: a dated employer is shared by both roles', groupCV.exp.map(function (x) { return [x.org, x.text]; }),
  [['Summit Stores, Austin, TX', 'Manage three stores'], ['Summit Stores, Austin, TX', 'Covered two registers']]);
var mixedJobs = T.parseResume('Experience\nWarehouse Lead, West Mill - Dover, DE\n2021 - Present\n• Open the warehouse.\n2018 - 2021\nDriver (Lake Supply)');
eq('import: mixed separators with the dates below or above', mixedJobs.exp, [
  { role: 'Warehouse Lead', org: 'West Mill, Dover, DE', dates: '2021 – Present', text: 'Open the warehouse.' },
  { role: 'Driver', org: 'Lake Supply', dates: '2018 – 2021', text: '' }]);
['Web Developer @ Maple Labs\n2020 – Present | Austin, TX (Hybrid)', '2020 – Present | Austin, TX (Hybrid)\nWeb Developer @ Maple Labs'].forEach(function (s) {
  eq('import: the location shares the date line', T.parseResume('Experience\n' + s).exp,
    [{ role: 'Web Developer', org: 'Maple Labs, Austin, TX (Hybrid)', dates: '2020 – Present', text: '' }]);
});
var labelCV = T.parseResume('Photo of applicant\nName: Jo\nPosition: Shop Assistant\nPhone: 555-0122\nAddress: District 3, City Center, Vietnam\nDate of birth: 1998\nExperience\n2020 - now: Cashier, Oak Shop\nEducation\n2016 - 2019: BA, East University');
eq('import: explicit labels and lines for review', [labelCV.name, labelCV.title, labelCV.phone, labelCV.place, labelCV.unplaced],
  ['Jo', 'Shop Assistant', '555-0122', 'District 3, City Center, Vietnam', ['Photo of applicant', 'Date of birth: 1998']]);
eq('import: dates before a colon', [labelCV.exp[0].role, labelCV.edu[0].what], ['Cashier', 'BA']);
eq('import: no empty field left by a date range', T.parseResume('Education\nB.S. Physics, Hill University, 2016 – 2020, GPA 3.6').edu,
  [{ what: 'B.S. Physics, GPA 3.6', org: 'Hill University', dates: '2016 – 2020' }]);
eq('import: keep a license number with the credential', T.parseResume('Licenses\nRN, Nursing Board, License #R-123, exp. 2027').cert,
  [{ name: 'RN, License #R-123', org: 'Nursing Board', date: 'exp. 2027' }]);
var routeCV = T.parseResume('TICKETS\nClass A CDL - endorsements: H, N, Tanker\nDRIVING HISTORY\nDriver, Pines, Mesa AZ (May 2021 to now)\nSCHOOL\nGED, 2020');
eq('import: a license cannot absorb jobs and school', [routeCV.cert, routeCV.exp, routeCV.edu[0].what], [
  [{ name: 'Class A CDL - endorsements: H, N, Tanker', org: '', date: '' }],
  [{ role: 'Driver', org: 'Pines, Mesa AZ', dates: 'May 2021 – now', text: '' }], 'GED']);
var shiftCV = T.parseResume('SKILLS\nSQL\nPAST SHIFTS\n• Clerk, Hill Mart, 2019-2022\nMY STUDY PLAN\nHill College, BA, 2019\nMY SCHEDULE\nWeekends only');
eq('import: classify entries under unfamiliar headings', [shiftCV.skills, shiftCV.exp[0].role, shiftCV.edu[0].org, shiftCV.unplaced],
  ['SQL', 'Clerk', 'Hill College', ['MY SCHEDULE', 'Weekends only']]);
var gapCV = T.parseResume('Skills\n\nFirst aid\n\nAt the Pool\n\nSwim Instructor\nLagoon Club\n2022 - Present\n\nMy Hours\n\nWeekdays only');
eq('import: matching blank lines end a section', [gapCV.skills, gapCV.exp[0].org, gapCV.unplaced], ['First aid', 'Lagoon Club', ['My Hours', 'Weekdays only']]);
var classCV = T.parseResume('JOY LI, M.Ed.\njoy@example.com . 410.555.0111 . Baltimore MD\nEXPERIENCE\nLab Assistant, BIO 102   May 2021 – now\nOak College\tBaltimore, MD\nPROJECTS\nFish Map | R, SQL   May 2023\nCERTIFICATIONS\nCPR, valid through 2028');
eq('import: name, address and two-column rows', [classCV.name, classCV.place, classCV.exp[0].role, classCV.exp[0].org, classCV.proj[0], classCV.cert[0].date],
  ['Joy Li, M.Ed.', 'Baltimore MD', 'Lab Assistant, BIO 102', 'Oak College, Baltimore, MD', { name: 'Fish Map', link: '', text: 'R, SQL | May 2023' }, 'valid through 2028']);
const storeCV = T.parseResume('Work History\nOak Market, Tempe, AZ\nManager   2021 - now\nCashier   2019 - 2021\n\nLake Cafe\nShift Lead (part-time)\n2017 - 2019');
eq('import: the next employer cannot take the preceding role', storeCV.exp.map(x => [x.role, x.org]),
  [['Manager', 'Oak Market, Tempe, AZ'], ['Cashier', 'Oak Market, Tempe, AZ'], ['Shift Lead (part-time)', 'Lake Cafe']]);
const tradesCV = T.parseResume('May Lin\nGeelong VIC 3220\nTel.: 0412 555 010\n\nTickets & Licences\nWorking at Heights\n\nJobs on Site\n2021 - today    Electrician, Bright Power');
eq('import: a gap before a new section, with no gap after it', [tradesCV.place, tradesCV.summary, tradesCV.cert[0].name, tradesCV.exp[0].org],
  ['Geelong VIC 3220', '', 'Working at Heights', 'Bright Power']);
const switchedCV = T.parseResume('Anne Ray\nProfessional Background\nI run the evening shift.\nCareer Summary\nBay Foods\nShift Lead\nMilan\n2021 - Present\nLead four cooks');
eq('import: follow the content when the two headings disagree', [switchedCV.summary, switchedCV.exp],
  ['I run the evening shift.', [{ role: 'Shift Lead', org: 'Bay Foods, Milan', dates: '2021 – Present', text: 'Lead four cooks' }]]);
const repairCV = T.parseResume('Education\nValley Tech, Welding Certificate, 2020\nCertifications\nASE A1, A4, A6\nFirst Aid (renewed 2025)\nPermit, active through 03/2027');
eq('import: keep certificate codes together and dates out of issuer names', [repairCV.edu[0].org, repairCV.cert],
  ['Valley Tech', [{ name: 'ASE A1, A4, A6', org: '', date: '' }, { name: 'First Aid', org: '', date: 'renewed 2025' },
    { name: 'Permit', org: '', date: 'active through 03/2027' }]]);
for (const title of ['Warehouse Associate', 'Host', 'Bartender', 'Retail Sales Associate, Electronics']) {
  const person = T.parseResume('Priya\n' + title + '\npriya@example.com');
  eq('import: one-word name and ' + title, [person.name, person.title, person.place], ['Priya', title, '']);
}
const reversedCV = T.parseResume('CV\nWarehouse Associate\nPriya\npriya@example.com');
eq('import: title before the name', [reversedCV.name, reversedCV.title], ['Priya', 'Warehouse Associate']);
const bareCV = T.parseResume('Jordan Ray\n\nGreen Market\nCashier\nAustin\n2023 - present');
eq('import: a company after a blank line is still part of the job', [bareCV.name, bareCV.exp[0].org], ['Jordan Ray', 'Green Market, Austin']);
const datedCV = T.parseResume('Work History\n2021 to Present\nLine Cook at Laurel Inn\nServer, The Blue Fish, Salem OR 97301    2019 – 2021\n2017 - 2019    Cashier @ Oak Grill');
eq('import: a role after dates cannot be a heading for the next jobs', datedCV.exp.map(x => x.role), ['Line Cook', 'Server', 'Cashier']);
const personalCV = T.parseResume('Mina Park\nSkills\nExcel\n\nLocal Connections\n• Teacher, Eastside Youth Club, 2018 - 2022\n• Taught art.\nExtra Classes\nDrawing, City College, 2017\nTechnical Writing\nMixing Paint, Art Journal, 2023\nTime at Home\nCycling, chess, cooking\n\nOTHER REQUESTS\nMorning shifts only.\nWeekends by arrangement.');
eq('import: let the entries identify unfamiliar sections', [personalCV.vol[0].org, personalCV.course[0].name, personalCV.pub[0].org, personalCV.interests],
  ['Eastside Youth Club', 'Drawing', 'Art Journal', 'Cycling, chess, cooking']);
eq('import: retain an ambiguous heading and all its lines', personalCV.unplaced, ['OTHER REQUESTS', 'Morning shifts only.', 'Weekends by arrangement.']);
const bakerCV = T.parseResume('Teacher Assistant\nGrace Baker\nlinkedin.com/in/grace-baker-b1234');
eq('import: the profile identifies a name that ends in a job word', [bakerCV.name, bakerCV.title], ['Grace Baker', 'Teacher Assistant']);
const familyCV = T.parseResume('Mason Carpenter\nCarpenter\nfamily.carpenter@example.com');
eq('import: a shared surname alone cannot reverse the header', [familyCV.name, familyCV.title], ['Mason Carpenter', 'Carpenter']);
const termCV = T.parseResume('Camp Counselor — Pine Camp\nSchool year 2021-22');
eq('import: a school year is one date range', termCV.exp, [{ role: 'Camp Counselor', org: 'Pine Camp', dates: 'School year 2021 – 22', text: '' }]);
eq('import: unclear community note stays with the heading', T.parseResume('Skills\nExcel\nCommunity\nMeet by appointment only.').unplaced,
  ['Community', 'Meet by appointment only.']);
const clinicCV = T.parseResume('Previous Roles\nCardinal Clinic\nStaff Nurse    2022 - Present\nNurse Care Agency\nPCT, Float    2020 - 2022');
eq('import: use the order of earlier jobs for local abbreviations', clinicCV.exp.map(x => [x.org, x.role]),
  [['Cardinal Clinic', 'Staff Nurse'], ['Nurse Care Agency', 'PCT, Float']]);
const pronounCV = T.parseResume('Jordan Lee (they/them) | jlee@example.com');
eq('import: keep pronouns for review and read the rest of the line', [pronounCV.name, pronounCV.email, pronounCV.unplaced],
  ['Jordan Lee', 'jlee@example.com', ['(they/them)']]);
const freightCV = T.parseResume('Yard hostler, Red Freight, 2012-2014.\nI drove in St. Louis, Missouri from 2010 to 2011.');
eq('import: distinguish a job ending in a period from prose', freightCV.exp,
  [{ role: 'Yard hostler', org: 'Red Freight', dates: '2012 – 2014', text: 'I drove in St. Louis, Missouri from 2010 to 2011.' }]);
const clientsCV = T.parseResume('Selected Clients\nStar Press\n2019 - 2022\nPine Graphics\n2016 - 2019');
eq('import: clients with no job titles each own the dates below', clientsCV.exp.map(x => [x.org, x.dates]),
  [['Star Press', '2019 – 2022'], ['Pine Graphics', '2016 – 2019']]);
const functionalCV = T.parseResume('Key Skills\nMechanical\nRebuilt gearboxes and pumps; read blueprints\nLeadership\nCoached five new hires.\nExperience\nMechanic | Main Motors | 2014-2023');
eq('import: keep each skill with its evidence', [functionalCV.skills, functionalCV.exp[0].org],
  ['Mechanical: Rebuilt gearboxes and pumps; read blueprints, Leadership: Coached five new hires', 'Main Motors']);
const federalCV = T.parseResume('Ari Tate\nCitizenship: US\nProgram Analyst, GS-0343-12\nOffice of Planning\nFrom: 08/2019\nTo: Present\nSupervisor: Jay Lee, 202-555-0134');
eq('import: labelled dates without a work heading, supervisor phone stays with the job',
  [federalCV.phone, federalCV.summary, federalCV.unplaced, federalCV.exp],
  ['', '', ['Citizenship: US'], [{ role: 'Program Analyst', org: 'Office of Planning', dates: '08/2019 – Present', text: 'GS-0343-12\nSupervisor: Jay Lee, 202-555-0134' }]]);
const rightDates = T.parseResume('Experience\nTeacher | Elm School       2022 - Present\nTutor | Learners Club      2020 - 2022\nEducation\nBA, West College           2020');
eq('import: aligned dates do not start a second column', [rightDates.exp.map(x => x.dates), rightDates.edu[0].dates],
  [['2022 – Present', '2020 – 2022'], '2020']);
{
const round14 = require('./tests/resume/round14_in').map(T.parseResume);
const [medic, studio, depot, cfo, assistant, markdown, form, researcher, educator, rep, changer, tabbed] = round14;
eq('import: retain the paramedic duties and certificates', [medic.exp[1].role, medic.cert.length], ['EMT-Basic', 6]);
eq('import: a credentialed name, a lone city and projects inside a job',
  [studio.name, studio.title, studio.place, studio.proj.length, studio.exp[1].text, studio.cert[0].org, studio.skills],
  ['Ingrid Solberg, AIA, LEED AP BD+C', 'Project Architect', 'Seattle', 0,
    'Selected projects:\nLakeview Library, 24,000 sf, $18M, completed 2023\nHarbor Elementary, 61,000 sf, $42M, in construction\nDuties: Revit models, consultant coordination, permit sets.',
    'Washington', 'Revit, Rhino, Enscape, Bluebeam']);
eq('import: capitalized duties do not swallow a second employer', depot.exp, [
  {role:'FORKLIFT OPERATOR', org:'EXAMPLE FULFILLMENT, MEMPHIS TN', dates:'10/2022 – PRESENT', text:'LOAD AND UNLOAD TRAILERS\nCYCLE COUNTS WITH RF SCANNER'},
  {role:'PICKER PACKER', org:'EXAMPLE STAFFING, MEMPHIS TN', dates:'02/2021 – 09/2022', text:'MET 130 UNITS AN HOUR'}]);
eq('import: executive departments, board seats and separate degrees',
  [cfo.exp.length, cfo.exp[1].role, cfo.exp[1].org === cfo.exp[0].org, cfo.vol.length, cfo.edu.map(x=>x.what), cfo.cert[0].name],
  [3, 'Vice President, Finance', true, 2, ['MBA','BS, Accounting'], 'CPA']);
eq('import: Philippine education levels, seminars and chat metrics',
  [assistant.title, assistant.exp[0].dates, assistant.exp[0].text, assistant.edu.map(x=>x.org), assistant.course[0].name, assistant.ref[0].name],
  ['Virtual Assistant / Customer Support','June 2019 – present','Handles 80-90 chats daily\nCSAT of 94% average',
    ['Example University','Example National High School'],'Bookkeeping NC III','Mr. Juan Cruz']);
eq('import: Markdown headings, dates and labels', [markdown.name, markdown.exp[1].dates, markdown.links, markdown.skills],
  ['Jordan Blake','Jul 2019 – Feb 2022','github.com/jblake-example','Python, SQL, Scala, Airflow, dbt, Kafka, Snowflake']);
eq('import: repeated application fields', [form.title, form.exp.map(x=>x.org), form.exp[1].text, form.edu[0].org, form.cert[0].name, form.unplaced],
  ['Line Cook',['Example Steakhouse, Las Vegas NV','Example Buffet, Las Vegas NV'],'Cold prep, salads, dish pit\nClosed during pandemic',
    'Example High School','Food Handler Card',['Available: Immediately']]);
eq('import: open start and continental employer', researcher.exp.map(x=>[x.org,x.dates]),
  [['Example Biotech GmbH, Munich','Since 04/2021'],['Example Pharma AG, Basel, Switzerland','01/2017 – 03/2021']]);
eq('import: grade before the school', [educator.exp[1].role, educator.exp[1].org], ['Student Teacher, Second Grade','Sample Elementary School']);
eq('import: awards remain with their quotas', [rep.exp.length, rep.exp[0].text],
  [2,"FY2024: 118% of $1.1M quota\nFY2023: 104% of $900K quota\nPresident's Club 2024"]);
eq('import: a course within one year and two summers', [changer.course[0], changer.exp[1].dates],
  [{name:'Full-Stack Web Development',org:'Example Bootcamp',date:'Jan–Jun 2026'},'summers 2016 and 2017']);
eq('import: inline tab labels and clearance', [tabbed.title, tabbed.unplaced, tabbed.cert.map(x=>x.name), tabbed.skills],
  ['', ['Clearance: Active TS/SCI (CI poly)'], ['Security+ CE','CISSP','RHCSA'], 'RHEL, Windows Server, Bash, PowerShell, Ansible']);

// Neighbors that must remain distinct from the new layouts.
const ordinary = T.parseResume('Wes Bell\nwes__b@example.com | https://example.com/dev_team\nTechnical Skills\nC#\tF#, .NET\nWork\nClerk, South Team, 2019-2022\n* #1 in sales');
eq('import: punctuation inside real values, plus a single bullet', [ordinary.email, ordinary.links, ordinary.skills, ordinary.exp[0].text],
  ['wes__b@example.com','example.com/dev_team','C#, F#, .NET','#1 in sales']);
const standalone = T.parseResume('Experience\nManager, Oak Ltd, 2020-2025\nSince 2021 I have led two teams.\n\nSelected Projects:\nInvoice Bot\n• Prepared invoices.');
eq('import: prose with a year and a separate portfolio', [standalone.exp.length, standalone.exp[0].text, standalone.proj[0].name],
  [1,'Since 2021 I have led two teams.','Invoice Bot']);
const adjacent = T.parseResume('Work\nAnalyst | Gray Unit | 2018–2024\nKey Projects:\nStock Report\n• Automated the daily update.');
eq('import: a project title and its bullet can follow a job without a blank line', adjacent.proj,
  [{name:'Stock Report', link:'', text:'Automated the daily update.'}]);
const icons = T.parseResume('💼 **Experience**\n### Engineer | Canyon Ltd\n*Mar–Jun 2026*\n* Tested routers.\n🛠️ **Skills**\nC#, F#');
eq('import: icons, a short date, and one star for a bullet', [icons.exp[0].dates, icons.exp[0].text, icons.skills],
  ['Mar–Jun 2026', 'Tested routers.', 'C#, F#']);
const changedCompany = T.parseResume('Experience\nOld Foods\nDirector (2021-2025)\nManager, Cedar Clinic (2019-2021)\n• Managed six people.');
eq('import: an actual employer after an executive role', changedCompany.exp.map(x=>x.org), ['Old Foods','Cedar Clinic']);
const club = T.parseResume('Experience\nStore Manager, Red Club, 2024\nReached 115% of target.\nSales Manager, West Club, 2021');
eq('import: a club can also be an employer', club.exp.map(x=>x.org), ['Red Club','West Club']);
const level = T.parseResume('Education\nCertificate in Carpentry, Lake School\nMinor: Media; Dean’s List 2022');
eq('import: a semicolon in a note does not start another degree',level.edu.length,1);
}
{
const [driver,teacher,vet,design,fr,es,dev,kid,form,agent,lab,salon] = require('./tests/resume/round15_in').map(T.parseResume);
eq('import: safe miles belong to the introduction', [driver.title, driver.summary, driver.cert.length, driver.cert[3].date],
  ['CDL-A Driver','11 years, 1.2 million safe miles',4,'current through 11/2027']);
eq('import: consecutive degrees, student teaching and committees', [teacher.edu.map(x=>x.dates), teacher.edu[1].what, teacher.exp[2].org, teacher.vol.length],
  [['May 2019','May 2014'],'B.S.Ed., Early Childhood Education, magna cum laude','Example Primary School, Rome, GA',2]);
eq('import: a discharge ends the shared employer', [vet.title,vet.cert[0].name,vet.exp.map(x=>x.org),vet.award.length],
  ['LOGISTICS SUPERVISOR','Active Secret Clearance',['United States Army, Fort Example, NC','United States Army, Fort Sample, TX','Example Home Center, Fayetteville, NC'],2]);
eq('import: practice with three clients and a design degree', [design.exp[0].dates,design.exp[0].text.split('\n').length,design.edu[0].what,design.links],
  ['2018 – now',3,'BDes in Visual Communication','example.com, @noa.example']);
eq('import: French, with the wording intact', [fr.exp.map(x=>x.dates),fr.edu[0].what,fr.lang[0].level,fr.interests],
  [['Depuis septembre 2021','Janvier 2019 – août 2021'],'Master Ressources humaines','langue maternelle','Escalade, chorale']);
eq('import: Spanish contacts and jobs', [es.title,es.email,es.exp[0].dates,es.exp[1].org,es.lang[1].level],
  ['', 'mafer.ruiz@example.com','Marzo 2020 – Actualidad','Restaurante Ejemplo, Houston, TX','intermedio']);
eq('import: stack stays with a job, open source stands alone', [dev.exp.length,dev.exp[0].text.split('\n')[1],dev.proj[0].name],
  [2,'Stack: Go, Kafka, PostgreSQL, Kubernetes','pgqueue-example']);
eq('import: duties before another summer job', [kid.exp[0].dates,kid.exp[0].text,kid.exp[1].text,kid.edu[0],kid.vol.length,kid.unplaced],
  ['Summer 2025 and Summer 2026','Looked after a group of 12 children aged 6 to 8','Two families, every other weekend',
    {what:'',org:'Example High School, San Jose, CA, GPA: 3.8',dates:'June 2027'},1,['Activities','Badminton team, varsity, 2024 to 2026','Robotics club, treasurer']]);
eq('import: table labels and two-cell qualifications', [form.title,form.summary,form.exp.length,form.exp[1].text,form.cert.map(x=>x.date),form.edu.length],
  ['','',3,'Patrols, alarm response',['valid to 04/2028','2024','2016'],1]);
eq('import: credentials, open dates and a spoken list', [agent.name,agent.title,agent.exp.map(x=>x.dates),agent.edu[0].what,agent.lang[2]],
  ['Patricia Lindqvist, Realtor®, CRS','',['2016 – now','2012 – 2016'],'BA, Communications',{name:'Spanish',level:'conversational'}]);
eq('import: leading year and repeated teaching', [lab.edu.map(x=>x.dates),lab.exp[2].dates], [['2020','2014'],'2016, 2017']);
eq('import: prose, diploma and license', [salon.exp.map(x=>x.role),salon.exp[0].org,salon.edu[0].what,salon.cert[0].date],
  [['Senior stylist','Stylist','Assistant'],'Example Salon & Spa, Providence','Cosmetology diploma','expires 2028']);

// Ordinary neighbors of the new layouts.
const diner = T.parseResume('Qualifications\n2020 – current\tSouth Street Diner\tLine Cook\tSydney NSW 2000');
eq('import: a postcode in the fourth column is not a certificate date', [diner.exp[0].org,diner.cert.length], ['South Street Diner, Sydney NSW 2000',0]);
const sorter = T.parseResume('Work\nDates\tEmployer\tPosition\tDuties\n2019-2025\tDriver Services\tSorter\tPacked boxes');
eq('import: column labels outrank a job word in the company name', sorter.exp,
  [{role:'Sorter',org:'Driver Services',dates:'2019 – 2025',text:'Packed boxes'}]);
const independent = T.parseResume('Freelance practice 2019 - 2020.\nStudio 57: Website.');
eq('import: a period after practice dates', independent.exp, [{role:'Freelance practice',org:'',dates:'2019 – 2020',text:'Studio 57: Website.'}]);
const languages = T.parseResume('Experiencia laboral\nabril 2021 a la fecha\nCocinero, Mesón\nIdiomas: Español nativo, inglés básico');
eq('import: a Spanish date without a dash and an inline language list', [languages.exp[0].dates,languages.lang],
  ['abril 2021 – a la fecha',[{name:'Español',level:'nativo'},{name:'inglés',level:'básico'}]]);
const ordinary = T.parseResume('Work\nDeveloper, Lake Software, March 2021 – April 2024\n• Shipped ten releases.\nSkills\nFormation\nAptitudes\nOpen source\nJavaScript');
eq('import: English months and skills shared with other languages', [ordinary.exp[0].dates,ordinary.skills],
  ['March 2021 – April 2024','Formation, Aptitudes, Open source, JavaScript']);
const grades = T.parseResume('Qualifications\nBSc\t2018\nMA\t2021');
eq('import: a British degree can also have a date cell', grades.edu.map(x=>x.what), ['BSc','MA']);
const timeline = T.parseResume('Nora Lane\nAccountant\nnora@example.com · 201-555-0103 · San Jose\nExperience 4 yrs\nJan 2021 – Dec 2022\n2 yrs\nJan 2019 – Dec 2020\n2 yrs\nBat Ltd\nAccountant\n• Filed receipts\nEast Ltd\nAssistant\n• Checked invoices.');
eq('import: a single date column for two jobs, with a two-word town', [timeline.place,timeline.title,timeline.exp.map(x=>[x.org,x.dates])],
  ['San Jose','Accountant',[['Bat Ltd','Jan 2021 – Dec 2022'],['East Ltd','Jan 2019 – Dec 2020']]]);
}
{
const [grad,nl,download,sidebar,hotel,cpa,lab,gig,form,se,cfo,page] = require('./tests/resume/round16_in').map(T.parseResume);
eq('import: a marks table, a project and omitted personal sections', [grad.edu.length,grad.edu[0],grad.proj[0].name,grad.unplaced.slice(0,4)],
  [3,{what:'B.E. (CSE), 8.4 CGPA',org:'Example Engineering College, Anna University',dates:'2024'},
    'Bus Pass System using Java and MySQL',['PERSONAL DETAILS',"Father's Name : K. Ramanathan",'Date of Birth : 12-05-2002','DECLARATION']]);
eq('import: Dutch employer first', [nl.title,nl.place,nl.exp.map(x=>[x.role,x.org,x.dates]),nl.edu[0].what,nl.lang.length],
  ['','Utrecht',[['Financieel administrateur','Voorbeeld Bouw B.V., Utrecht','maart 2020 – heden'],
    ['Administratief medewerker','Voorbeeld Transport, Amersfoort','augustus 2016 – februari 2020']],'HBO Bedrijfseconomie',3]);
eq('import: Indeed metadata and a dated certificate', [download.summary,download.unplaced,download.exp.length,download.cert],
  ['', ['Authorized to work in the US for any employer'],2,[{name:'Forklift Certification',org:'',date:'March 2020 – March 2023'},{name:"Driver's License",org:'',date:''}]]);
eq('import: sidebar can end with education', [sidebar.name,sidebar.title,sidebar.edu.length,sidebar.exp.length,sidebar.unplaced],
  ['Leah Kim','SENIOR PRODUCT DESIGNER',1,2,undefined]);
eq('import: icons and ratings', [hotel.title,hotel.summary,hotel.place,hotel.exp[0].org,hotel.exp[0].text,hotel.skills,hotel.edu[0].what],
  ['Bilingual Hotel Front Desk Supervisor','','Miami, FL','Sample Bay Hotel, Miami Beach, FL',
    'Supervise 8 agents on the evening shift\nRaised guest score from 8.1 to 9.0','Opera PMS, Excel, Spanish, English','A.S. Hospitality Management']);
eq('import: license following a career break', [cpa.edu.length,cpa.cert[0],cpa.exp[0].role],
  [1,{name:'Certified Public Accountant, #00000',org:'Massachusetts',date:'since 2013'},'Career Break: full-time parent']);
eq('import: campus address and initials on a running header', [lab.place,lab.summary,lab.pub.length],
  ['Department of Chemistry, Example University, Ann Arbor, MI 48109','',2]);
eq('import: split seasons preserve the gap', [gig.exp[1].dates,gig.exp[1].org,gig.exp.length],
  ['Oct 2022 – Jan 2023; Oct 2023 – Jan 2024','Example Parcel, Forest Park, GA',3]);
eq('import: blank left cells', [form.name,form.place,form.title,form.exp[0].text,form.exp[1].org,form.edu[0].what,form.lang.length],
  ['Aisha Rahman','Queens, NY','','Room 35 patients a day, take vitals, draw blood','Example Home Care, Brooklyn, NY','Medical Assistant Certificate',3]);
eq('import: Swedish labels and month names', [se.place,se.title,se.exp[0].dates,se.exp[1].org,se.edu[0].what,se.lang.length,se.cert[0].name],
  ['Göteborg','','januari 2018 – nuvarande','Prov Installation AB, Borås','El- och energiprogrammet',2,'Auktorisation AL']);
eq('import: scope, two posts and a new employer', [cfo.exp.map(x=>x.role),cfo.exp[0].org===cfo.exp[1].org,cfo.exp[0].text.split('\n')[0],cfo.vol[0].org],
  [['Executive Vice President & Chief Financial Officer','Vice President, Finance','Director, Financial Planning & Analysis'],true,
    '$1.4B maker of paper packaging, 3,900 employees, 11 plants','Example Community Bank']);
eq('import: a copied LinkedIn page has the reverse order from its PDF', [page.name,page.title,page.exp.map(x=>[x.org,x.dates]),page.skills,page.award],
  ['Olivia Grant','Customer Success Manager at Sample Cloud',[['Sample Cloud, Denver, Colorado, United States, Hybrid','Mar 2022 – Present'],
    ['Example Software','Jan 2020 – Feb 2022'],['Example Software','Dec 2017 – Jan 2020']],'Customer Retention, Onboarding, Salesforce',[]]);

// Boundaries where a visual cue alone would give the wrong answer.
const artist = T.parseResume('Leon Gray\nPhotographer | 212-555-0172 | leon@example.com\nExperience\nPhotographer, Park Studio, 2020-2025');
eq('import: an English headline before the phone', [artist.title,artist.place], ['Photographer','']);
const prose = T.parseResume('Amanda Ames\namanda@example.com\nSummary\nI worked as a teacher from 2018 to 2023.\nWork History\nTeacher, Hill School, 2018 to 2023');
eq('import: a first-person sentence is still a summary', [prose.summary,prose.exp.length], ['I worked as a teacher from 2018 to 2023.',1]);
const separate = T.parseResume('Experience\nProducer, Green Ltd, 2017 – 2024\nWon the revenue award in 2022.\nCoordinator, East Press, 2015-2017');
eq('import: a revenue achievement does not group employers', separate.exp.map(x=>x.org), ['Green Ltd','East Press']);
const ratings = T.parseResume('Sandra Cole\nsandra@example.com\nExperience\nManager, Five Star Ltd, 2020-2022\n★ Opened the new site\n★ Hired eight people');
eq('import: single stars still start bullets', ratings.exp[0].text,'Opened the new site\nHired eight people');
const full = T.parseResume('Work\nTechnician, Birch Clinic, 2020-2024\nFull-time\nVisits to nursing homes.');
eq('import: keep ordinary employment details outside a profile page', full.exp[0].text, 'Full-time\nVisits to nursing homes.');
const copied = T.parseResume('Ari Chen\nari@example.com\nExperience\nProject Manager, Grey Labs, 2021-2025\n• Led sales from 2021 - 2022; 2023 - 2024');
eq('import: two ranges in a bullet stay in the bullet', copied.exp[0].text, 'Led sales from 2021 - 2022; 2023 - 2024');
const reverse = T.parseResume('Experience\nRiverside Hotel\nSales Manager\nJanuary 2022 - Present · 2 yrs 3 mos\n• Closed contracts.');
eq('import: a dot before the duration does not overrule the role', [reverse.exp[0].role,reverse.exp[0].org], ['Sales Manager','Riverside Hotel']);
const foot = T.parseResume('Tara Ellis\nEducation\nBA, Ivy College, 2020\nPublications\n1. J. Moss. Design. Art Journal. 2022.\nT. Ellis, page 2\n2. J. Moss. Form. Art Journal. 2021.');
eq('import: preserve both papers but not the page header', foot.pub.map(x=>x.name),
  ['J. Moss. Design. Art Journal. 2022.','J. Moss. Form. Art Journal. 2021.']);
}
{
const [dk,indeed,page,table,pages,boards,signs,nurse,no,side] = require('./tests/resume/round17_in').map(T.parseResume);
eq('import: local eight-digit number and degree', [dk.title,dk.place,dk.phone,dk.edu[0]],
  ['','Aarhus C','20 12 34 56',{what:'Professionsbachelor i sygepleje',org:'VIA Eksempel',dates:'2011 – 2014'}]);
eq('import: both Indeed notices are visible for review', [indeed.summary,indeed.unplaced,indeed.exp[0].org],
  ['', ['Willing to relocate: Anywhere','Authorized to work in the US for any employer'],'Sample Senior Living, Memphis, TN']);
eq('import: profile counts, total and credential', [page.name,page.place,page.summary,page.exp.map(x=>x.org),page.cert],
  ['Samir Patel','Austin, Texas Metropolitan Area','Data analyst who likes messy spreadsheets.',
   ['Example Energy, Austin, Texas, United States, On-site','Example Energy','Sample County Government'],
   [{name:'Tableau Desktop Specialist',org:'Tableau',date:'Issued Mar 2022'}]]);
eq('import: one label per row', [table.title,table.exp.length,table.exp[0].org,table.exp[1],table.edu[0].org],
  ['Maintenance Mechanic',2,'Sample Bottling Co., Buffalo, NY',
   {role:'Millwright Helper',org:'Example Steel, Lackawanna, NY',dates:'04/2009 – 05/2015',text:'Aligned pumps and shafts'},'Example BOCES']);
eq('import: keep two jobs across three pages', pages.exp.map(x=>x.text),
  ['Run a front office of nine people\nCut no-shows from 14% to 6% with text reminders\nNegotiated supply contracts, saving $18,000 a year','Posted 200 claims a day']);
eq('import: employer description before the total tenure', [boards.exp.length,boards.exp[0].role,boards.exp[1].org,boards.exp[2].org,boards.vol[0].org],
  [3,'Vice President, Operations','GULF SAMPLE ENERGY, INC., Houston, TX','EXAMPLE DRILLING LLC, Midland, TX','Example Food Bank']);
eq('import: symbols in four positions', [signs.name,signs.title,signs.exp[0].text,signs.skills,signs.lang.map(x=>x.name)],
  ['Nina Holt','Pastry Chef','Make 300 croissants a morning\nTrained four bakers','Laminated dough, Chocolate, Costing',['English','German']]);
eq('import: ordinary name credentials and title with unit', [nurse.name,nurse.place,nurse.exp[0].role],
  ['Angela Ruiz, RN, BSN','4 Example Court, Tucson, AZ 85701','Registered Nurse, Telemetry']);
eq('import: standalone Norwegian town', [no.place,no.title], ['Bergen','']);
eq('import: a split name with supporting contact info at the end', [side.name,side.title,side.place], ['Jordan McAllister','Sales Manager','Tampa, FL']);
const explicit = T.parseResume('Jan Bos\nMonteur\nWoonplaats: Utrecht\njan.bos@example.com\nWerkervaring\nMonteur, Autohuis, 2021 – heden');
eq('import: a labelled address outranks a short local title', [explicit.title,explicit.place], ['Monteur','Utrecht']);
const arrow = T.parseResume('Mara Dean\nmara@example.com\nExperience\nSales Manager | Bee Co | 2022 - Present\nPromoted 2 → 3 managers.\nSkills\nC#, C++, F#');
eq('import: an arrow inside a sentence is not a column', [arrow.exp[0].text,arrow.skills], ['Promoted 2 → 3 managers.','C#, C++, F#']);
const next = T.parseResume('Marie Cole\nmarie@example.com\nExperience\nLead | West Ltd | 2018-2023\nPage 2\nReferences\nJo King | jo@example.com | 214-555-0100');
eq('import: keep different contact information after a page break', next.ref[0].contact, 'jo@example.com · 214-555-0100');
const solo = T.parseResume('Anna\nCook\nanna@example.com\nExperience\nCook | Town Diner | 2019-2020');
eq('import: a one-word name beside a profession', [solo.name,solo.title], ['Anna','Cook']);
}
{
const [fed,travel,,grad,yard,shop,form,site,host,econ,controller] = require('./tests/resume/round19_in').map(T.parseResume);
eq('import: government grades and application-only fields', [fed.title, fed.summary, fed.exp.map(j=>[j.role,j.org]),
  fed.unplaced, /Supervisor|555/.test(fed.exp[0].text)], ['', '', [
    ['Program Support Assistant (GS-0303-07)','Sample VA Medical Center, Knoxville, TN'],
    ['Office Automation Clerk (GS-0326-05)','Example Army Depot, Anniston, AL']],
    ['Announcement Number: ST-12345-26','Supervisor: Alan Pratt (865-555-0199), may contact: Yes'], false]);
eq('import: hospital, agency and contract dates, then regular employment', [travel.ref,travel.exp[0],travel.exp[2].role],
  [[],{role:'Travel Nurse',org:'Example General Hospital, Fresno, CA (ICU, 24 beds) via Sample Staffing Agency (01/2023 – Present)',
    dates:'01/2023 – 06/2023',text:'1:2 ratio, CRRT and IABP'},'ICU Registered Nurse']);
eq('import: LaTeX dates and project tools', [grad.edu[0].dates,grad.exp.map(j=>j.dates),grad.proj[0].text,grad.skills],
  ['Aug. 2021 – May 2025',['June 2025 – Present','June 2023 – Aug. 2023'],
    'Python, Flask, PostgreSQL | Jan. 2024 – Mar. 2024\nShows 80 plows on a map in real time','C++, Python, SQL, ROS 2, Flask']);
eq('import: an instruction is separate from the city', [yard.place,yard.unplaced],['Mobile, AL',['Your address not needed.']]);
eq('import: all caps, school sentences, date before employer', [shop.summary,shop.exp.map(j=>j.role),shop.edu.map(s=>s.dates)],
  ['STEADY WORK AS A TOOL AND DIE MAKER.',['TOOL AND DIE MAKER','MACHINIST'],['1989','1995']]);
eq('import: numbered responsibilities in repeated vertical forms', [form.place,form.phone,form.exp[0].dates,form.exp[1].text],
  ['Lagos, Nigeria (GMT+1)','+234 803 555 0142','May 2022 to date','Handled 90 chats a shift\nWon Agent of the Month three times']);
eq('import: priced projects are duties', [site.exp.length,site.exp[0].text.split('\n')[2],site.cert.map(c=>c.name)],
  [3,'Sample High School, Pueblo, CO ($41M, 2018-2020)',['OSHA 30','CPR','Colorado CDL Class B']]);
eq('import: skill examples retain numeric commas', [host.skills,host.summary.split('\n')[2]],
  ['Customer Service, Cash Handling, Teamwork','Cash Handling: Balanced a $3,000 drawer each night']);
eq('import: subjects listed below a degree', [econ.course.map(c=>c.name),econ.unplaced],
  [['Econometrics','Game Theory','Linear Algebra'],undefined]);
eq('import: two employers, two promotions and one license', [controller.exp.map(j=>j.role),controller.exp[0].org===controller.exp[1].org,
  controller.exp[1].text,controller.exp[2].text,controller.cert[0].org,controller.edu.length],
  [['Corporate Controller','Assistant Controller','Senior Auditor','Staff Auditor'],true,'','Audited 14 private manufacturers','Massachusetts',2]);
const stand = text=>T.parseResume('Experience\n'+text+'\n2019 - Present\n• Assisted customers.').exp[0];
eq('import: an occupation overrides a school word', stand('School Bus Driver').role, 'School Bus Driver');
eq('import: a real employer after the comma', stand('Registered Nurse, Cedar Clinic').org, 'Cedar Clinic');
eq('import: an employer alone before dates', stand('Cedar Clinic').org, 'Cedar Clinic');
eq('import: a postcode is not a contract date', T.parseResume('Experience\nTeacher, West School, Sydney NSW 2000\t2020 to date').exp[0].dates,'2020 to date');
eq('import: skill bullets can still be a list', T.parseResume('Skills\nOffice\n- Excel\n- Word').skills, 'Office, Excel, Word');
}
{
const [office,lift,student,bus,worker,hotel,designer,phones,lab,shop] = require('./tests/resume/round20_in').map(T.parseResume);
eq('import: functional headings, amounts and individual lines', [office.skills,office.summary.split('\n'),office.proj,office.unplaced],
  ['Administration, Bookkeeping, Communication',[
    'Return to office work after six years at home with family.',
    'Administration: Scheduled travel for a team of 14','Kept 1,200 client files in order',
    'Bookkeeping: Reconciled three bank accounts a month in QuickBooks','Found a $9,400 billing error',
    'Communication: Wrote the monthly newsletter for 800 readers'],[],undefined]);
eq('import: a certification year inside a skill', [lift.skills,lift.course],
  ['Forklift and reach truck (certified 2023), Inventory counts, RF scanners, Training new hires',[]]);
eq('import: wrapped courses, a term overseas and mixed job order',
  [student.course.map(c=>c.name),student.edu[1],student.exp.map(j=>[j.role,j.org])],
  [['Thermodynamics','Fluid Mechanics','Controls','Finite Element Analysis','Machine Design'],
    {what:'Study Abroad',org:'Example University of Delft',dates:'Spring 2026'},
    [['Mechanical Engineering Co-op','Sample Turbines, Lynn, MA'],['Teaching Assistant, Statics','Example Institute of Technology']]]);
eq('import: employer below dates and boilerplate after school',[bus.exp.map(j=>[j.role,j.org]),bus.edu[0].what,bus.cert[1]],
  [[['Bus Operator','SAMPLE TRANSIT AUTHORITY'],['Driver / Dispatcher','EXAMPLE SCHOOL BUS CO.']],'',{name:'DOT medical card, current',org:'',date:''}]);
eq('import: supervised hours and a license', [worker.exp.map(j=>j.role), worker.cert[0]],
  [['Discharge Planner, Inpatient Psychiatry','MSW Intern (600 hours)','BSW Intern (400 hours)'],
    {name:'LMSW, 6801000000',org:'Michigan',date:'exp. 04/2028'}]);
eq('import: same employer applies only where written',hotel.exp.slice(0,3).map(j=>j.org),
  ['Sample Resort & Casino, Las Vegas, NV','Sample Resort & Casino, Las Vegas, NV','Example Steakhouse, Henderson, NV']);
eq('import: clients, arrow dates, talk and last job', [designer.summary,designer.exp.map(j=>j.dates),designer.exp[2].text,designer.pub[0].name],
  ['Selected clients: Example Bank, Sample Airlines, Example Outdoors',['2020 – now','2017 – 2020','2014 – 2017'],'','"Small screens, big fares"']);
eq('import: separate skill examples without bullets', [phones.skills,phones.summary],
  ['Customer Service, Sales, Salesforce, Excel, Five9','Customer Service: Resolved 40 calls a day with a 94% satisfaction score\nSales: Sold $380,000 of home warranties in 2024']);
eq('import: honors and thesis use their own fields', [lab.edu[0].what,lab.award.map(a=>a.name),lab.proj[0].text,lab.course.map(c=>c.name)],
  ['BA, Biology (minor: Spanish)',["Dean's List, all semesters",'Phi Beta Kappa'],'"Nitrate in three city lakes"',
    ['Genetics with lab','Organic Chemistry I–II','Biostatistics (R)','Field Ecology']]);
eq('import: promotion and seasonal qualifier', [shop.name,shop.exp.length,shop.exp[0].text.split('\n')[0],
  shop.exp[1].role,shop.exp[1].dates,shop.cert.map(c=>c.name)],
  ['Carlos "Chuck" Arreola',3,'Promoted from Technician II in 2021','MECHANIC (seasonal)','2010 – 2017',
    ['EPA 608 Universal','OSHA 10','Allen-Bradley PLC I & II']]);
const plain = T.parseResume('What I Bring\nI enjoy teaching children.\nSkills\nWriting, Editing\nTraining\nConfined Space Entry, Gulf Safety Center, 2022');
eq('import: a paragraph and a separate training section',[plain.summary,plain.skills,plain.course[0].org],
  ['I enjoy teaching children.','Writing, Editing','Gulf Safety Center']);
const solo = T.parseResume('Work\nGraphic Designer\nFreelance\n2020 - Present\n- Created logos.');
eq('import: freelance can still be an employer',solo.exp[0].org,'Freelance');
// a narrow side column (24 Dec 2026): one skill a line, and a certificate on three lines
const side = (t) => T.parseResume('Hannah Weiss\nSales Manager\nh@example.com\nSummary\nLeads a team of nine.\nExperience\nSales Manager\nNorthstar Software\nJan 2022 - now\n• Lead 9 account executives\n' + t);
eq('import: a skill in capitals is no heading when the headings are not in capitals', side('Skills\nForecasting\nMEDDICC\nTerritory planning\nNegotiation\nLanguages\nEnglish Native').skills, 'Forecasting, MEDDICC, Territory planning, Negotiation');
const certs3 = (t) => side('Certifications\n' + t).cert.map((c) => [c.name, c.org, c.date].join(' | '));
eq('import: a certificate, who gave it and the year on three lines', certs3('MEDDICC Practitioner\nMEDDICC Academy\n2023'), ['MEDDICC Practitioner | MEDDICC Academy | 2023']);
eq('import: the same twice, with issuers that say nothing by themselves', certs3('MEDDICC Practitioner\nForce Management\n2023\nCertified Sales Leader\nSales Hacker\nMay 2021'), ['MEDDICC Practitioner | Force Management | 2023', 'Certified Sales Leader | Sales Hacker | May 2021']);
eq('import: two certificates and a year stay two', certs3('CKA\nAWS Solutions Architect Associate\n2023'), ['CKA |  | ', 'AWS Solutions Architect Associate |  | 2023']);
eq('import: a valid-until period with its issuer', certs3('BLS\nAmerican Red Cross\n2024 - 2026'), ['BLS | American Red Cross | 2024 – 2026']);
}
for (const [round, count] of [[11, 60], [12, 100], [13, 144], [14, 144], [15, 144], [16, 144], [17, 204], [19, 204], [20, 180]]) {
  const sources = require('./tests/resume/unseen' + round), answers = require('./tests/resume/answers' + round);
  eq('import: complete resumes and answers', [sources.length, answers.length], [count, count]);
  let independent = 0;
  sources.forEach((source, i) => {
    const got = Object.fromEntries(Object.entries(T.parseResume(source)).filter(([, value]) => value.length));
    // The builder displays all-capital names in title case. Strict comparison
    // against the original all-capital transcription stays in compare.js.
    const want = { ...answers[i] };
    if (/^[A-Z]+( [A-Z]+)+$/.test(want.name)) {
      want.name = want.name.toLowerCase().replace(/\b[a-z]/g, x => x.toUpperCase());
    }
    const exact = require('util').isDeepStrictEqual(got, want);
    if (sources.sets && i >= sources.sets[1].start) independent += Number(exact);
    else ok('import: round ' + round + ' resume ' + (i + 1) + ' including unplaced lines', exact, got);
  });
  if (round === 17) ok('import: independent resumes, at least 55 of 60 exact', independent >= 55, independent);
  if (round === 19) ok('import: round 19 independent resumes, at least 55 of 60 exact', independent >= 55, independent);
  if (round === 20) ok('import: round 20 independent resumes, at least 57 of 60 exact', independent >= 57, independent);
}
const resumeMix = require('./tests/resume/mix');
for (const mode of ['legacy', 'mix']) {
  const sample = resumeMix.run(T, 300, resumeMix.SEED, false, 0, mode);
  ok('import: at least 97% of 300 seeded resumes match in full (' + mode + ')', sample.right >= 291, sample);
  eq('import: account for every line in the seeded resumes (' + mode + ')', sample.lost, 0);
}

/* 25 Dec 2026: what our own templates taught the importer */
{
  const cv = body => T.parseResume('Ann Lee\nData Analyst\nann@example.com · (555) 010-0100 · Austin, TX\n\nSummary\nData analyst with five years in retail.\n\nSkills\nSQL, Python, Tableau\n\n' + body);
  const jobs = '\n\nExperience\nData Analyst · Northfield Commerce\tJan 2019 – Mar 2022\n• Built 12 dashboards for 40 users\n';
  let r = cv('Projects\nAnalyst, Student Investment Fund\t2025 – now\n• Pitched 3 stocks to the committee\nVolunteer, county food bank warehouse\t2024 – now\n• Set up stock rotation' + jobs);
  const list = (l, k) => l.map(v => k.map(f => v[f]).join(' | ')).join(' // '), projects = v => list(v.proj, ['name', 'link', 'text']), work = v => list(v.exp, ['role', 'org', 'dates', 'text']);
  eq('import: a project with a role and a period stays a project beside a section of jobs', projects(r), 'Analyst, Student Investment Fund | 2025 – now | Pitched 3 stocks to the committee // Volunteer, county food bank warehouse | 2024 – now | Set up stock rotation');
  eq('import: and the job stays a job', work(r), 'Data Analyst | Northfield Commerce | Jan 2019 – Mar 2022 | Built 12 dashboards for 40 users');
  r = cv('Projects\nData Analyst, Harbor Foods\t2020 – 2022\n• Built 12 dashboards\nJunior Analyst, Lone Star Grill\t2018 – 2020\n• Kept the files');
  eq('import: jobs under "Projects" with no other section of jobs are still jobs', r.exp.length, 2);
  for (const h of ['Key results', 'KEY ACHIEVEMENTS', 'Selected accomplishments', 'Accomplishments:', 'Key accomplishments']) {
    r = cv(h + '\n• Cut the weekly report from 2 days to 3 hours\n• Saved $40,000 a year' + jobs);
    ok('import: "' + h + '" with bullets is no skill', r.skills === 'SQL, Python, Tableau' && r.exp.length === 1 && r.proj.length === 1 && /3 hours\nSaved/.test(r.proj[0].text), r);
  }
  r = cv('Key results\nReporting\n• Cut the weekly report from 2 days to 3 hours\nTeam and training\n• Trained 6 new analysts' + jobs);
  ok('import: "Key results" in groups keeps the groups', r.skills === 'SQL, Python, Tableau' && r.proj.map(v => v.name).join() === 'Reporting,Team and training', r);
  r = cv('Publications\nRoot gene networks under drought stress\tdoi.org/10.5555/example-2025\n• Published 2025; mapped 340 genes\nA faster CRISPR screen\tdoi.org/10.5555/example-2024' + jobs);
  ok('import: a note under a publication is not a publication', r.pub.length === 2 && /mapped 340 genes/.test(r.pub[0].name), r.pub);
  r = T.parseResume('Elena Petrova\nPh.D. Candidate, Molecular Biology\nelena@example.com · (555) 010-0336 · Madison, WI\n\nSkills\nPython, R');
  ok('import: "Ph.D. Candidate, Molecular Biology" is a title, not a town', r.title === 'Ph.D. Candidate, Molecular Biology' && r.place === 'Madison, WI', r);
  r = cv('Experience\nCopywriter · M.P.A. Consulting, University Park, PA\tJan 2020 – Mar 2022\n• Wrote 40 product pages\n\nEducation\nB.F.A. in Design, University of Illinois\t2019');
  ok('import: "M.P.A. Consulting" is an employer, "B.F.A. in Design" a degree', r.exp.length === 1 && r.edu.length === 1 && /^B\.F\.A\./.test(r.edu[0].what), r);
  const bare = s => T.parseResume(s);          // the second reader's cases: the whole answer is compared, not its size
  eq('import: an employer with a degree\'s letters and no heading above it', work(bare('Jane Smith\nCopywriter · M.P.A. Marketing, University Park, PA\t2021 – 2023\n• Wrote copy')), 'Copywriter | M.P.A. Marketing, University Park, PA | 2021 – 2023 | Wrote copy');
  for (const [a, b, h] of [['Nurse, Hill Hospital', 'Nurse, Pine Clinic', 'Accomplishments'], ['Driver, East Cab', 'Driver, West Cab', 'Key results'], ['Teacher, North School', 'Teacher, South School', 'Selected achievements']]) {
    r = bare('Sam Davis\nWork Experience\n' + a + ' 2022 - 2024\n' + h + '\n• Did one thing\n' + b + ' 2020 - 2022\n• Did another');
    eq('import: "' + h + '" under a job does not take the next job', work(r) + ' / ' + r.proj.length, [a, b].map((v, i) => v.replace(', ', ' | ') + (i ? ' | 2020 – 2022 | Did another' : ' | 2022 – 2024 | ' + h + '\nDid one thing')).join(' // ') + ' / 0');
  }
  eq('import: freelance work under "Projects" is a job', work(bare('Kay Li\nExperience\nWriter, News Co 2017 – 2019\nProjects\nFreelance Writer, Ink Ltd 2020 – 2021\n• Wrote ads')), 'Writer | News Co | 2017 – 2019 |  // Freelance Writer | Ink Ltd | 2020 – 2021 | Wrote ads');
  r = bare('Rita Nguyen\nEducation\nB.S. in Math, Boston University 2022\nMajor Achievements\n• Won a scholarship\nB.A. in Art, Tufts University 2019');
  eq('import: achievements between two schools leave both', list(r.edu, ['org', 'dates']) + ' / ' + r.proj.length, 'Boston University | 2022 // Tufts University | 2019 / 0');
  eq('import: a whole citation with a bullet is a paper of its own', list(bare('Jo Ray\nPublications\nRay, J. (2024). Coastal rain. Nature.\n• Ray, J. (2022). Sea ice. Science.').pub, ['name', 'org', 'date']), 'Ray, J. Coastal rain. | Nature. | 2024 // Ray, J. Sea ice. | Science. | 2022');
  eq('import: results after the projects are an entry of their own', projects(bare('Nia Wu\nProjects\nMaps\n• Made maps\nKey results\n• Won a chess tournament')), 'Maps |  | Made maps // Key results |  | Won a chess tournament');
  eq('import: two periods of one job in the date column', work(cv('Experience\nData Analyst · Northfield Commerce\t2015 – 2017, 2021 – now\n• Built 12 dashboards')), 'Data Analyst | Northfield Commerce | 2015 – 2017, 2021 – now | Built 12 dashboards');
  eq('import: a misspelled month in the date column', work(cv('Experience\nData Analyst · Northfield Commerce\tSepember 2020 – December 2021\n• Built 12 dashboards')), 'Data Analyst | Northfield Commerce | Sepember 2020 – December 2021 | Built 12 dashboards');
  eq('import: a degree with a town named University Park', list(bare('Jo Yu\nB.S. in Math · Penn State, University Park, PA 2019–2023\n• GPA 3.9').edu, ['org', 'dates']), 'Penn State, University Park, PA | 2019 – 2023');
  r = bare('Jo Yu\nExperience\nBarista, Lake Cafe 2021–2023\nProjects\nConsultant finder app (2022–2023)\n• Built a demo for class\nContract Tracker (2021–2022)\n• Class project');
  eq('import: projects with "Consultant" and "Contract" in the name', r.exp.length + ' / ' + r.proj.length, '1 / 2');
  r = bare('Jo Yu\nExperience\nBarista, Lake Cafe 2021\n• Sold tea\nProjects\nStudent Developer, Campus Chess (2022–2023)\n• Built a demo for class');
  eq('import: a job of a single year still makes "Projects" projects', r.exp.length + ' / ' + r.proj.length, '1 / 1');
  r = bare('Jo Yu\nEducation\nB.S. in Math, Yale University 2022\nKey results\n• Won a piano competition in 2024');
  eq('import: results after the last school are not a part of the degree', r.edu[0].what + ' / ' + r.proj.length, 'B.S. in Math / 1');
  eq('import: two dated projects without bullets', projects(bare('Jo Yu\nProjects\nSeasons\t2020–2021\nMoon\t2021–2022')), 'Seasons | 2020 – 2021 |  // Moon | 2021 – 2022 | ');
  eq('import: the address of a dated project', projects(bare('Jo Yu\nProjects\nSunrise\t2021–2022\nLink: https://example.org/view\n• Filmed')), 'Sunrise, 2021 – 2022 | example.org/view | Filmed');
  eq('import: dates inside the words about a project stay there', projects(bare('Jo Yu\nProjects\nSeasons – filmed from 2020 to 2021')), 'Seasons |  | filmed from 2020 to 2021');
  eq('import: notes under a publication, one with a co-author and one with a year', list(bare('Jo Yu\nPublications\nDeep Water, Ocean Review 2023\n• With J. Hill\n• Best paper (2024)').pub, ['name', 'org', 'date']), 'Deep Water. With J. Hill. Best paper (2024) | Ocean Review | 2023');
  // ordinary lines that a new rule must not take apart (25 Dec 2026)
  const cut = s => work(bare('Jo Yu\n' + s)).replace(/ \| (?= \/\/|$)/g, ''), eds = s => list(bare('Jo Yu\n' + s).edu, ['what', 'org', 'dates']), pubs = s => list(bare('Jo Yu\nPublications\n' + s).pub, ['name', 'org', 'date']);
  eq('import: an employer before the dates is no month', cut('Experience\nCashier | Target 2020–2023'), 'Cashier | Target | 2020 – 2023');
  eq('import: a role before the dates is no month', ['Target | Cashier', 'Supercuts | Barber', 'Acme | Marketing'].map(v => cut('Experience\n' + v + ' 2020–2023')).join(' ; '), 'Cashier | Target | 2020 – 2023 ; Barber | Supercuts | 2020 – 2023 ; Acme | Marketing | 2020 – 2023');
  eq('import: results between two jobs without a heading', cut('Driver, FedEx 2021–2024\nResults\n• Cut delays\nDriver, UPS 2018–2020'), 'Driver | FedEx | 2021 – 2024 | Results\nCut delays // Driver | UPS | 2018 – 2020');
  ok('import: a job of one year after the results is still a job', /Driver \| UPS \| 2018/.test(cut('Experience\nDriver, FedEx 2021–2024\n• Moved freight\nResults\n• Cut delays\nDriver, UPS 2018')), '');
  ok('import: a degree after the results is still a degree', / \/\/ A\.A\. \| City College \| 2019$/.test(eds('Education\nB.S., Yale University 2022\nKey results\n• Won a scholarship\nA.A., City College\n2019')), '');
  eq('import: results between two volunteer roles', bare('Jo Yu\nVolunteering\nMentor, YMCA 2021–2023\nResults\n• Taught swimming\nTutor, City School 2019–2020').vol.length, 2);
  eq('import: "Freelance Projects" with employers are jobs', cut('Experience\nWriter, News Co 2017–2019\nFreelance Projects\nWriter, Ink Ltd 2020–2021\nEditor, Press Ltd 2022–2023'), 'Writer | News Co | 2017 – 2019 // Writer | Ink Ltd | 2020 – 2021 // Editor | Press Ltd | 2022 – 2023');
  eq('import: the school first, in a town named University Park', eds('Penn State, University Park, PA · B.S. in Math 2019–2023'), 'B.S. in Math | Penn State, University Park, PA | 2019 – 2023');
  eq('import: a paper with a bullet below a paper without one', pubs('Safe Handoffs, Nursing Today 2024\n• Falls Prevention, Ward Journal 2022'), 'Safe Handoffs | Nursing Today | 2024 // Falls Prevention | Ward Journal | 2022');
  eq('import: a citation by full name with a bullet', bare('Jo Yu\nPublications\nLi, J. (2023). Teaching algebra. Math Notes.\n• Jen Li (2022). Learning fractions. School Journal.').pub.length, 2);
  eq('import: a year in the address of a project', projects(bare('Jo Yu\nProjects\nMap https://example.org/map-2024\n• Demo: https://example.org/demo')), 'Map | example.org/map-2024 | Demo: https://example.org/demo');
  eq('import: a project named Website', projects(bare('Jo Yu\nProjects\nMap https://example.org/map\nWebsite https://example.org/site\n• Built the choir site')), 'Map | example.org/map |  // Website | example.org/site | Built the choir site');
  eq('import: a group of skills with the word Experience', bare('Jo Yu\nSkills\nTechnical and Leadership Experience\n• Python, C++\n• Mentoring').exp.length, 0);
  eq('import: "Late 2020 – Early 2022" in the date column', work(cv('Experience\nData Analyst · Northfield Commerce\tLate 2020 – Early 2022\n• Built 12 dashboards')), 'Data Analyst | Northfield Commerce | Late 2020 – Early 2022 | Built 12 dashboards');
}

/* ================================================================ the eleven tools added on 17 Nov 2026 ================================================================ */
{      // a block of its own: the names below are short and some are used above for other tools
const clean11 = function (s) { return !/undefined|NaN|null| {2}| [.,;:?]|\.\.(?!\.)|\n{3}/.test(s); };          // nothing unfilled, no doubled spaces or full stops
const has = function (s, list) { return list.every(function (x) { return s.indexOf(x) >= 0; }); };
const distinct = function (list) { return new Set(list).size === list.length; };

/* follow-up email: five situations, two tones */
const FU = { to: 'Dana', name: 'Alex Morgan', role: 'Senior Backend Engineer', company: 'Acme Inc.', when_applied: 'On 4 November.', when_interview: 'on 5 November', promised: 'by Friday, 13 November',
  when_second: 'last Tuesday', when_offer: 'on the phone last Thursday', when_recruiter: 'two weeks ago', add: 'since then I finished the cloud certificate the posting asks for' };
const fuAll = [];
T.FOLLOW_UPS.forEach(function (sit) {
  ['friendly', 'brief'].forEach(function (tone) {
    const m = T.followUp(Object.assign({}, FU, { situation: sit, tone: tone }));
    fuAll.push(m.body);
    ok('follow-up ' + sit + ' ' + tone + ': clean, with a subject, signed', clean11(m.text) && !/\[/.test(m.text) && m.text.indexOf('Subject: ' + m.subject + '\n\nHi Dana,\n\n') === 0 && /\nAlex Morgan$/.test(m.text), m.text);
    ok('follow-up ' + sit + ' ' + tone + ': names the job, the company and the added line', has(m.body, ['Senior Backend Engineer', 'Acme Inc.', 'Since then I finished the cloud certificate the posting asks for.']), m.body);
    ok('follow-up ' + sit + ' ' + tone + ': says when to send it', m.situation === sit && /^Send it /.test(m.tip));
    const e = T.followUp({ situation: sit, tone: tone });
    ok('follow-up ' + sit + ' ' + tone + ': empty form leaves brackets and no stray words', /\[job title\]/.test(e.text) && /\[Your name\]$/.test(e.text) && /^Hello,/.test(e.body) && clean11(e.text), e.text);
  });
  const f = T.followUp(Object.assign({}, FU, { situation: sit, tone: 'friendly' })), b = T.followUp(Object.assign({}, FU, { situation: sit, tone: 'brief' }));
  ok('follow-up ' + sit + ': brief is shorter than friendly', T.wordCount(b.body) < T.wordCount(f.body), [T.wordCount(b.body), T.wordCount(f.body)]);
});
eq('follow-up: ten different emails, not one with a word swapped', distinct(fuAll), true);
eq('follow-up: each situation reads its own date', [/on 4 November/.test(T.followUp(Object.assign({}, FU, { situation: 'applied' })).body), /on 4 November|by Friday/.test(T.followUp(Object.assign({}, FU, { situation: 'second' })).body),
  /on 5 November\. You mentioned I would hear back by Friday, 13 November/.test(T.followUp(Object.assign({}, FU, { situation: 'interview' })).body), /I wrote last Tuesday/.test(T.followUp(Object.assign({}, FU, { situation: 'second' })).body),
  /on the phone last Thursday/.test(T.followUp(Object.assign({}, FU, { situation: 'offer' })).body), /We last spoke two weeks ago/.test(T.followUp(Object.assign({}, FU, { situation: 'recruiter' })).body)], [true, false, true, true, true, true]);
eq('follow-up: unknown situation and tone fall back to a week after applying, friendly', T.followUp(Object.assign({}, FU, { situation: 'x', tone: 'y' })).text, T.followUp(Object.assign({}, FU, { situation: 'applied', tone: 'friendly' })).text);
ok('follow-up: the verbal offer asks for it in writing before giving notice', /offer in writing/.test(T.followUp({ situation: 'offer' }).body) && /before I give notice/.test(T.followUp({ situation: 'offer' }).body));
ok('follow-up: the second one says it is the last', /my last note/.test(T.followUp({ situation: 'second' }).body) && /not write about it again/.test(T.followUp({ situation: 'second', tone: 'brief' }).body));
ok('follow-up: "Acme Inc." at the end of a sentence keeps one full stop', /at Acme Inc\. Is it still open/.test(T.followUp(Object.assign({}, FU, { situation: 'applied', tone: 'brief', when_applied: '' })).body));

/* the email that carries a resume */
const AE = { to: 'Dana Lee', name: 'Alex Morgan', role: 'Marketing Manager', company: 'Acme', source: 'Jobs Every Hour', referrer: '', current: 'marketing manager', years: '6',
  proof: 'last year I grew newsletter sign-ups from 8,000 to 31,000', why: 'I have used your scheduling app with two teams.', contact: 'alex@example.com', link: '', cover: false };
const aeAll = [];
['posted', 'speculative'].forEach(function (kind) {
  ['Dana Lee', ''].forEach(function (to) {
    ['Sam Ortiz', ''].forEach(function (ref) {
      const m = T.applicationEmail(Object.assign({}, AE, { kind: kind, to: to, referrer: ref })), what = 'application email ' + kind + (to ? ', named' : ', general address') + (ref ? ', referred' : '');
      aeAll.push(m.body);
      ok(what + ': clean, signed, with the names', clean11(m.text) && !/\[/.test(m.text) && /\nAlex Morgan$/.test(m.text) && has(m.text, ['Subject: ', 'Acme', 'arketing manager', '6 years', 'from 8,000 to 31,000.', 'alex@example.com']), m.text);
      ok(what + ': the greeting and the close follow the recipient', to ? m.body.indexOf('Dear Dana Lee,') === 0 && /Best regards,/.test(m.body) : m.body.indexOf('Dear Hiring Team,') === 0 && /pass (my resume|this) to the person/.test(m.body) && /Kind regards,/.test(m.body), m.body);
      ok(what + ': the referral leads the subject and the first sentence', ref ? m.subject.indexOf('Sam Ortiz') >= 0 && m.body.split('\n\n')[1].indexOf('Sam Ortiz suggested I ') === 0 : m.text.indexOf('Sam Ortiz') < 0, m.text);
      ok(what + ': posted names the posting, speculative says there is none', kind === 'posted' ? /role at Acme/.test(m.body) && /My resume is attached\./.test(m.body) && !/posted right now/.test(m.body)
        : /I would like to work at Acme as a Marketing Manager/.test(m.body) && /[Nn]o such role is posted right now/.test(m.body) && /My resume is attached\./.test(m.body), m.body);
    });
  });
});
eq('application email: eight different emails', distinct(aeAll), true);
let ae = T.applicationEmail(Object.assign({}, AE, { cover: true, link: 'alexmorgan.example/work' }));
ok('application email: a cover letter is named, and the link ends its paragraph with no full stop after it', /My resume is attached, along with a cover letter\. Examples of my work: alexmorgan\.example\/work\n\n/.test(ae.body), ae.body);
eq('application email: where the job was seen, the subject and the file name', [/which I found on Jobs Every Hour\./.test(ae.body), ae.subject, ae.file], [true, 'Application for Marketing Manager, Alex Morgan', 'Alex-Morgan-Resume.pdf']);
ae = T.applicationEmail({});
eq('application email: empty form', [/\[job title\]/.test(ae.text), /\[company\]/.test(ae.text), /\[Your name\]$/.test(ae.text), ae.file, clean11(ae.text)], [true, true, true, 'Firstname-Lastname-Resume.pdf', true]);
ok('application email: speculative with nothing typed asks for a kind of work', /\[kind of work\]/.test(T.applicationEmail({ kind: 'speculative' }).text));
ok('application email: experience without a title still reads as a sentence', /I have 3 years of experience in this kind of work\./.test(T.applicationEmail({ years: '3' }).body) && /I am an analyst\./.test(T.applicationEmail({ current: 'analyst' }).body));

/* asking for a referral */
const RR = { to: 'Sam', name: 'Alex Morgan', role: 'Data Analyst', company: 'Acme', link: 'acme.example/jobs/data-analyst', by: 'on Friday, 27 November', how_close: 'the three years we shared on the billing team at Example Co',
  how_distant: 'the analytics meetup in Leeds last spring', how_stranger: 'I read your post about how the data team plans its quarters', fit: 'I have built sales reports for two retailers' };
const rrAll = [];
['close', 'distant', 'stranger'].forEach(function (who) {
  const mail = T.referralRequest(Object.assign({}, RR, { who: who, channel: 'email' })), li = T.referralRequest(Object.assign({}, RR, { who: who, channel: 'linkedin' }));
  rrAll.push(mail.body, li.body);
  [mail, li].forEach(function (m) {
    ok('referral ' + who + ' ' + m.channel + ': clean, signed, with the names and the reason', clean11(m.text) && !/\[/.test(m.text) && /\nAlex Morgan$/.test(m.text) &&
      has(m.text, ['Sam,', 'Data Analyst', 'Acme', 'I have built sales reports for two retailers.', 'The posting: acme.example/jobs/data-analyst\n', who === 'close' && m.channel === 'linkedin' ? 'refer me' : RR['how_' + who]]), m.text);
  });
  ok('referral ' + who + ': the email has a subject and the closing date, the LinkedIn message neither', /^Subject: /.test(mail.text) && /closes on Friday, 27 November/.test(mail.body) && !/Subject:/.test(li.text) && li.text === li.body && !/27 November/.test(li.body) && li.subject === '');
  ok('referral ' + who + ': the LinkedIn message is the shorter one and counts its characters', li.length === li.body.length && li.length < mail.length && li.length < 500, [li.length, mail.length]);
  ok('referral ' + who + ': each version reads only its own "how we know each other"', ['close', 'distant', 'stranger'].every(function (o) { return o === who || mail.body.indexOf(RR['how_' + o]) < 0; }));
});
eq('referral: six different messages', distinct(rrAll), true);
ok('referral: a close colleague is asked directly, and can say no', /Would you be willing to refer me\?/.test(T.referralRequest(RR).body) && /if you would rather not/.test(T.referralRequest(RR).body));
ok('referral: a distant contact is asked whether they are comfortable', /Would you be comfortable referring me, or pointing me to the person who is hiring/.test(T.referralRequest(Object.assign({}, RR, { who: 'distant' })).body));
ok('referral: a stranger is asked for a call, not to vouch', /not asking you to vouch/.test(T.referralRequest(Object.assign({}, RR, { who: 'stranger' })).body) && /15-minute call/.test(T.referralRequest(Object.assign({}, RR, { who: 'stranger' })).body) &&
  !/refer me/.test(T.referralRequest(Object.assign({}, RR, { who: 'stranger', channel: 'linkedin' })).body));
eq('referral: unknown choices fall back to a close colleague by email', T.referralRequest(Object.assign({}, RR, { who: 'x', channel: 'y' })).text, T.referralRequest(Object.assign({}, RR, { who: 'close', channel: 'email' })).text);
eq('referral: empty form', [/\[job title\]/.test(T.referralRequest({}).text), /\[company\]/.test(T.referralRequest({}).text), /\[Your name\]$/.test(T.referralRequest({}).text), /^Hi,/.test(T.referralRequest({}).body), clean11(T.referralRequest({}).text)], [true, true, true, true, true]);

/* LinkedIn connection note: never over the limit */
eq('connection note: the limits', [T.NOTE_MAX, T.NOTE_SHORT], [300, 200]);
const CN = { to: 'Dana', name: 'Alex', me: 'product designer with six years in fintech', company: 'Acme', job: 'Senior Product Designer', school: 'Leeds University', event: 'the Leeds Design Meetup',
  detail: 'I have led design for two payment apps.', detail_event: 'Your point about testing prices with real customers stayed with me.' };
const cnAll = [];
['recruiter', 'manager', 'alumni', 'event', 'role'].forEach(function (kind) {
  ['300', '200'].forEach(function (limit) {
    const r = T.connectionNote(Object.assign({}, CN, { kind: kind, limit: limit })), max = +limit;
    eq('connection note ' + kind + ' ' + limit + ': two notes inside the limit, counted', [r.max, r.notes.length, r.notes.every(function (x) { return x.length === x.text.length && x.length <= max && x.left === max - x.length && x.length > 60; })], [max, 2, true]);
    ok('connection note ' + kind + ' ' + limit + ': greets by name, clean, whole sentences', r.notes.every(function (x) { return x.text.indexOf('Hi Dana, ') === 0 && clean11(x.text) && !/\[/.test(x.text) && /[.?]( Alex)?$/.test(x.text); }), r.notes);
    if (limit === '300') {
      r.notes.forEach(function (x) { cnAll.push(x.text); });
      ok('connection note ' + kind + ': with room to spare nothing is left out and the name closes it', r.notes.every(function (x) { return !x.dropped.length && / Alex$/.test(x.text); }), r.notes);
    }
  });
});
eq('connection note: ten different notes', distinct(cnAll), true);
let cn = T.connectionNote(Object.assign({}, CN, { kind: 'recruiter' }));
eq('connection note: the recruiter example', [cn.notes[0].text, cn.notes[0].length, cn.notes[0].kind, cn.notes[1].kind, cn.notes[0].short],
  ['Hi Dana, I am a product designer with six years in fintech. I saw that you recruit for Acme, and the Senior Product Designer role there fits what I do. I have led design for two payment apps. I would like to connect and send you my resume. Alex',
   244, 'Straight to the point', 'With a question', false]);
cn = T.connectionNote(Object.assign({}, CN, { kind: 'manager', limit: '200' }));
eq('connection note: at 200 characters the least important parts go first', [cn.notes[0].dropped, cn.notes[1].dropped, cn.notes[0].short], [['the line about you'], ['the line about you', 'your extra line'], true]);
ok('connection note: an event note uses the line about the conversation, the others the line about you', /testing prices/.test(T.connectionNote(Object.assign({}, CN, { kind: 'event' })).notes[0].text) && !/payment apps/.test(T.connectionNote(Object.assign({}, CN, { kind: 'event' })).notes[0].text) &&
  /payment apps/.test(T.connectionNote(Object.assign({}, CN, { kind: 'alumni' })).notes[0].text) && /Leeds University/.test(T.connectionNote(Object.assign({}, CN, { kind: 'alumni' })).notes[1].text));
{
  let worst = 0, bad = [];
  ['recruiter', 'manager', 'alumni', 'event', 'role'].forEach(function (kind) {
    [300, 200].forEach(function (max) {
      for (let n = 0; n <= 420; n += 7) {
        const words = function (k) { return 'word '.repeat(Math.ceil(k / 5)).slice(0, k).trim(); };
        const r = T.connectionNote({ kind: kind, limit: String(max), to: 'Dana', name: 'Alexandra', me: words(n), company: words(n % 60), job: words(n % 90), school: words(n % 50), event: words(n % 70), detail: words(n) + '.', detail_event: words(n) + '.' });
        r.notes.forEach(function (x) { worst = Math.max(worst, x.length - max); if (x.length > max || x.length !== x.text.length || /\s$/.test(x.text)) bad.push([kind, max, n, x.length]); });
      }
    });
  });
  eq('connection note: 1,220 notes built from fields of every length all fit the limit', [bad, worst <= 0], [[], true]);
}
cn = T.connectionNote({ kind: 'manager', to: 'Dana', job: 'x'.repeat(400) });
ok('connection note: one field that is itself too long is cut, and the count says so', cn.notes[0].length <= 300 && cn.notes[0].dropped.indexOf('the end of the note') >= 0);
eq('connection note: unknown kind and limit, and the empty form', [T.connectionNote({ kind: 'x', limit: '250' }).kind, T.connectionNote({ kind: 'x', limit: '250' }).max, T.connectionNote({}).empty, T.connectionNote({ to: 'Dana' }).empty,
  /\[what you do\]/.test(T.connectionNote({}).notes[0].text), /\[your school\]/.test(T.connectionNote({ kind: 'alumni' }).notes[0].text), /\[the event\]/.test(T.connectionNote({ kind: 'event' }).notes[1].text)], ['recruiter', 300, true, false, true, true, true]);

/* professional bio: person, place, three lengths */
const BIO = { name: 'Alex Morgan', role: 'senior backend engineer', company: 'Acme', years: '8', focus: 'payment systems for online shops', strengths: 'Python, PostgreSQL, system design',
  proof: 'Rebuilt the checkout for two million shoppers and cut failed payments by 30%.', before: 'ran the billing team at Example Co for five years', degree: 'a BSc in computer science from the University of Leeds',
  extra_linkedin: 'senior backend roles and conference talks', extra_company: 'anything about refunds, chargebacks and payment providers', extra_conference: 'moving a payment system to a new database without downtime',
  outside: 'Coaching a youth football team', contact: 'hello@example.com' };
const bioAll = [];
['linkedin', 'company', 'conference'].forEach(function (place) {
  [['first', ''], ['third', 'she'], ['third', 'he'], ['third', 'they'], ['third', 'name']].forEach(function (pp) {
    const r = T.bio(Object.assign({}, BIO, { place: place, person: pp[0], pronoun: pp[1] })), what = 'bio ' + place + ' ' + pp[0] + ' ' + pp[1], all = [r.one, r.short, r.long];
    bioAll.push(r.long.text);
    ok(what + ': three lengths, each longer than the last, counted', all.every(function (x) { return x.words === T.wordCount(x.text) && x.length === x.text.length && clean11(x.text) && !/\[/.test(x.text); }) &&
      r.one.words < r.short.words && r.short.words < r.long.words && r.one.words <= 25 && r.short.words >= 40 && r.short.words <= 55 && r.long.words >= 90 && r.long.words <= 115, all.map(function (x) { return x.words; }));
    ok(what + ': opens with the person and carries the facts', all.every(function (x) { return x.text.indexOf(pp[0] === 'third' ? 'Alex Morgan is a senior backend engineer' : 'I am a senior backend engineer') === 0; }) &&
      has(r.long.text, ['Acme', 'payment systems for online shops', 'rebuilt the checkout for two million shoppers and cut failed payments by 30%.', 'ran the billing team at Example Co', 'a BSc in computer science', 'coaching a youth football team', BIO['extra_' + place]]), r.long.text);
    ok(what + ': first and third person do not mix', pp[0] === 'first' ? !/\b(she|he|they|her|his|their|Alex)\b/i.test(r.long.text) : !/\b(I|me|my)\b/.test(r.long.text), r.long.text);
  });
});
eq('bio: fifteen different long bios', distinct(bioAll), true);
let bio = T.bio(Object.assign({}, BIO, { person: 'third', pronoun: 'she' }));
ok('bio: she takes the -s form', has(bio.long.text, ['Her strongest areas are', 'Recently, she rebuilt', 'Before that, she ran', 'She holds a BSc', 'She is open to', 'you will find her coaching', 'reach her is hello@example.com']), bio.long.text);
bio = T.bio(Object.assign({}, BIO, { person: 'third', pronoun: 'they', place: 'company' }));
ok('bio: they takes the plain form', has(bio.long.text, ['At Acme, they work on', 'Their background is in', 'They hold a BSc', 'come to them for', 'You can reach them at hello@example.com']) && /where they work on/.test(bio.one.text), bio.long.text);
bio = T.bio(Object.assign({}, BIO, { person: 'third', pronoun: 'name', place: 'conference' }));
ok('bio: with no pronoun the first name is repeated', has(bio.long.text, ['where Alex works on', 'Alex will talk about', 'Alex has worked in this field for 8 years', 'Alex’s work centres on', 'find Alex coaching']) && !/\b(she|he|they|her|his|their)\b/i.test(bio.long.text) &&
  /speaks about moving a payment system/.test(bio.one.text), bio.long.text);
bio = T.bio(Object.assign({}, BIO, { person: 'third', pronoun: 'he' }));
ok('bio: he and his', has(bio.long.text, ['His strongest areas', 'he rebuilt', 'He holds', 'find him coaching']));
eq('bio: the example, and unknown choices', [T.bio(BIO).short.text, T.bio(BIO).short.words, T.bio(BIO).long.words, T.bio(Object.assign({}, BIO, { place: 'x', person: 'y' })).long.text === T.bio(BIO).long.text],
  ['I am a senior backend engineer at Acme with 8 years of experience in payment systems for online shops. My strongest areas are Python, PostgreSQL and system design. Recently, I rebuilt the checkout for two million shoppers and cut failed payments by 30%.', 43, 98, true]);
eq('bio: empty form, and a name alone', [T.bio({}).empty, T.bio({}).one.text, T.bio({ name: 'Sam Lee', person: 'third' }).one.text, T.bio({ name: 'Sam Lee' }).empty, T.bio({ role: 'nurse', strengths: 'triage' }).short.text],
  [true, 'I am a [job title].', 'Sam Lee is a [job title].', false, 'I am a nurse. My strongest area is triage.']);

/* LinkedIn About section: three shapes, never over 2,600 characters */
const AB = { role: 'senior backend engineer', years: '8', who: 'online shops that have outgrown their first payment system', strengths: 'Python, PostgreSQL, payment systems', how: 'I like to start from the numbers the business already tracks',
  proofs: '- I rebuilt the checkout for two million shoppers and cut failed payments by 30%.\n2. I moved 30 services to a new database with no downtime\nI cut the monthly cloud bill from $41,000 to $27,000.\nA fourth line that is not used', next: 'Senior backend roles at product companies.', contact: '' };
const abAll = ['story', 'list', 'short'].map(function (style) {
  const r = T.linkedinAbout(Object.assign({}, AB, { style: style }));
  ok('about ' + style + ': counted against the limit, clean, with the facts', r.length === r.text.length && r.left === T.ABOUT_MAX - r.length && r.words === T.wordCount(r.text) && r.length <= T.ABOUT_MAX && clean11(r.text.replace(/\n\n/g, ' ')) && !/\[/.test(r.text) &&
    r.text.indexOf('I am a senior backend engineer with 8 years of experience. I work with online shops') === 0 && has(r.text, ['Python', 'PostgreSQL', 'cut failed payments by 30%.', 'senior backend roles at product companies', 'a message here on LinkedIn']) &&
    !/fourth line/.test(r.text) && r.opening === r.text.slice(0, 300) && !r.cut && !r.dropped, r);
  return r;
});
eq('about: three shapes of the same answers', [distinct(abAll.map(function (r) { return r.text; })), abAll[0].text.split('\n\n').length, (abAll[1].text.match(/^• /gm) || []).length, /\n/.test(abAll[2].text), abAll[2].length < abAll[0].length], [true, 6, 6, false, true]);
ok('about: the story keeps all three results and the line in your own voice, the short one the first result only', has(abAll[0].text, ['I like to start from the numbers the business already tracks.', 'I moved 30 services to a new database with no downtime.', 'from $41,000 to $27,000.']) &&
  !/30 services/.test(abAll[2].text) && /cut failed payments by 30%\./.test(abAll[2].text));
ok('about: a contact replaces the LinkedIn message', /The quickest way to reach me is alex@example\.com\./.test(T.linkedinAbout(Object.assign({}, AB, { contact: 'alex@example.com' })).text) && /Contact: alex@example\.com\./.test(T.linkedinAbout(Object.assign({}, AB, { style: 'list', contact: 'alex@example.com' })).text));
let about = T.linkedinAbout(Object.assign({}, AB, { proofs: ['one', 'two', 'three'].map(function (w) { return 'I did ' + w + ' ' + 'very long thing '.repeat(60); }).join('\n') }));
eq('about: results that do not fit are left out from the last one', [about.length <= 2600, about.dropped, about.cut, /I did one/.test(about.text), /I did three/.test(about.text), /reach me is a message here on LinkedIn\.$/.test(about.text)], [true, 1, false, true, false, true]);
about = T.linkedinAbout({ role: 'engineer', how: 'A sentence of ten words that goes on and on. '.repeat(80) });
eq('about: answers that are still too long are cut at the end of a sentence', [about.length <= 2600, about.cut, /\.$/.test(about.text), about.left >= 0], [true, true, true, true]);
about = T.linkedinAbout({ role: 'x'.repeat(4000) });
eq('about: one endless word is dropped whole, never split past the limit', [about.text, about.cut, about.left], ['I am a', true, 2594]);
[1, 500, 2590, 2600, 2601, 2650, 5000].forEach(function (n) { const r = T.linkedinAbout({ role: 'e', how: 'ab '.repeat(Math.ceil(n / 3)).slice(0, n) }); ok('about: ' + n + ' characters of text stay inside 2,600', r.length <= 2600 && r.length === r.text.length, r.length); });
eq('about: unknown shape, empty form', [T.linkedinAbout(Object.assign({}, AB, { style: 'x' })).text === abAll[0].text, T.linkedinAbout({}).empty, T.linkedinAbout({ role: 'Nurse' }).empty, T.linkedinAbout({}).text.indexOf('I am a [Your job title].')], [true, true, false, 0]);

/* elevator pitch: about 75 words, timed at 150 words a minute */
eq('pitch: the pace', [T.PITCH_WPM, T.PITCH_WORDS, T.PITCH_WORDS / T.PITCH_WPM * 60], [150, 75, 30]);
const PI = { name: 'Alex Morgan', role: 'data analyst', years: '4', best: 'Turning messy sales data into reports people actually use.', proof: 'built a weekly report that replaced six spreadsheets and saves the team a day a week',
  goal_fair: 'an analyst role on a pricing team', goal_interview: 'you need someone to own reporting for a growing sales team', goal_networking: 'how other teams forecast demand', company: 'Acme', job: 'Senior Data Analyst' };
const piAll = ['fair', 'interview', 'networking'].map(function (where) {
  const r = T.pitch(Object.assign({}, PI, { where: where }));
  ok('pitch ' + where + ': timed from its words, about 30 seconds, clean', r.words === T.wordCount(r.text) && r.seconds === Math.round(r.words / 150 * 60) && r.seconds >= 25 && r.seconds <= 35 && r.time === r.seconds + ' s' && r.fixes === 0 && clean11(r.text) && !/\[/.test(r.text) &&
    r.checks.length === 2 && r.checks.every(function (c) { return c.level === 'ok'; }), r);
  ok('pitch ' + where + ': what you do, what you do best, the result and the goal of this place', has(r.text, ['data analyst', 'turning messy sales data into reports people actually use.', 'built a weekly report that replaced six spreadsheets', PI['goal_' + where]]) &&
    ['fair', 'interview', 'networking'].every(function (o) { return o === where || r.text.indexOf(PI['goal_' + o]) < 0; }), r.text);
  return r;
});
eq('pitch: three different pitches', distinct(piAll.map(function (r) { return r.text; })), true);
eq('pitch: the job fair example is 74 words, 30 seconds', [piAll[0].words, piAll[0].seconds, piAll[0].time, piAll[0].text.indexOf('Hi, I’m Alex Morgan. I’m a data analyst with 4 years of experience.'), /which is why I came over to Acme\. What do you look for/.test(piAll[0].text)], [74, 30, '30 s', 0, true]);
ok('pitch: an interview opening skips the name and names the role; a networking one uses the first name and ends with a question', !/Alex/.test(piAll[1].text) && /^I’m a data analyst/.test(piAll[1].text) && /The Senior Data Analyst role at Acme caught my eye because you need/.test(piAll[1].text) &&
  /^Hi, I’m Alex\. I work as a data analyst, 4 years now\./.test(piAll[2].text) && /\?$/.test(piAll[2].text) && !/Acme/.test(piAll[2].text));
let pitch = T.pitch({ role: 'nurse' });
eq('pitch: a job title alone is too short and says what is missing', [pitch.text, pitch.seconds, pitch.checks[0].level, /^Too short/.test(pitch.checks[0].t), pitch.checks.filter(function (c) { return /is missing$/.test(c.t); }).length, pitch.empty], ['Hi. I’m a nurse. What do you look for in people who apply for that?', 6, 'fix', true, 3, false]);
pitch = T.pitch(Object.assign({}, PI, { proof: PI.proof + ' and ' + 'then did one more thing for the team '.repeat(8) }));
ok('pitch: a long one is marked and the longest part is named', pitch.seconds > 45 && pitch.checks[0].level === 'fix' && /^Too long/.test(pitch.checks[0].t) && /longest part is your result/.test(pitch.checks[0].d), pitch.checks[0]);
pitch = T.pitch(Object.assign({}, PI, { proof: PI.proof + ' and the sales team now trusts the figures in it enough to plan every week around them from Monday' }));
ok('pitch: a little long is a warning', pitch.seconds >= 36 && pitch.seconds <= 45 && pitch.checks[0].level === 'warn' && /^A little long/.test(pitch.checks[0].t), [pitch.seconds, pitch.checks[0]]);
ok('pitch: a result with no number is noticed, a number word counts', T.pitch(Object.assign({}, PI, { proof: 'built a report people like' })).checks.some(function (c) { return c.level === 'warn' && /No number/.test(c.t); }) &&
  T.pitch(Object.assign({}, PI, { proof: 'cut the errors by half' })).checks.some(function (c) { return /has a number/.test(c.t); }));
eq('pitch: no job title, unknown place, empty form', [T.pitch({ best: 'x' }).checks.some(function (c) { return c.level === 'fix' && /What you do is missing/.test(c.t); }), /\[what you do\]/.test(T.pitch({ best: 'x' }).text),
  T.pitch(Object.assign({}, PI, { where: 'x' })).text === piAll[0].text, T.pitch({}).empty, T.pitch({}).words, T.pitch({}).text], [true, true, true, true, 0, '']);

/* resume summary: five levels */
const RSU = { role: 'data analyst', years: '4', skills: 'SQL, Excel, Tableau', result: 'Cut month-end close from 8 days to 5 by automating reconciliations.', study_none: 'A BSc in Economics (2026)', from_none: 'a six-month internship at a logistics firm',
  study_changer: 'a nine-month data analytics course', from_changer: 'eight years of teaching mathematics', scope: 'pricing analytics for 300 stores', team: 'a team of 12 analysts' };
const rsAll = [];
T.SUMMARY_LEVELS.forEach(function (level) {
  const r = T.resumeSummary(Object.assign({}, RSU, { level: level }));
  eq('summary ' + level + ': two wordings', [r.level, r.variants.length, r.figure, r.result, r.empty], [level, 2, true, true, false]);
  r.variants.forEach(function (v, i) {
    rsAll.push(v.text);
    ok('summary ' + level + ' ' + (i + 1) + ': two or three lines, no “I”, with the title, the skills and the result', clean11(v.text) && !/\[/.test(v.text) && !/\bI\b|\bmy\b/i.test(v.text) && /\.$/.test(v.text) && has(v.text, ['ata analyst', 'SQL, Excel and Tableau']) &&
      /[Cc]ut month-end close from 8 days to 5 by automating reconciliations/.test(v.text) && v.length === v.text.length && v.words === T.wordCount(v.text) && v.lines === Math.ceil(v.length / T.LINE) && v.lines >= 2 && v.lines <= 3 && v.words >= 20 && v.words <= 45, v);
  });
});
eq('summary: ten different texts', distinct(rsAll), true);
eq('summary: a few years of experience', T.resumeSummary(RSU).variants.map(function (v) { return [v.kind, v.text]; }), [['Skills first', 'Data analyst with 4 years of experience in SQL, Excel and Tableau. Cut month-end close from 8 days to 5 by automating reconciliations.'],
  ['Result first', 'Data analyst who cut month-end close from 8 days to 5 by automating reconciliations. 4 years of experience; strongest in SQL, Excel and Tableau.']]);
let sm = T.resumeSummary(Object.assign({}, RSU, { level: 'none' }));
ok('summary: no experience leads with the degree and where the practice came from, and leaves the years out', /^Entry-level data analyst with a BSc in Economics \(2026\) and working knowledge of SQL/.test(sm.variants[0].text) && /During a six-month internship at a logistics firm, cut month-end/.test(sm.variants[0].text) &&
  /Looking for a first role as a data analyst\.$/.test(sm.variants[1].text) && !/4 years/.test(sm.variants[0].text + sm.variants[1].text), sm.variants);
sm = T.resumeSummary(Object.assign({}, RSU, { level: 'senior' }));
ok('summary: senior puts the responsibility before the skills', /with 4 years of experience, responsible for pricing analytics for 300 stores\. Expert in SQL/.test(sm.variants[0].text) && /Owns pricing analytics for 300 stores\./.test(sm.variants[1].text), sm.variants);
sm = T.resumeSummary(Object.assign({}, RSU, { level: 'manager' }));
ok('summary: a manager leads with the team', /now leading a team of 12 analysts\./.test(sm.variants[0].text) && /^Leads a team of 12 analysts as a data analyst, with 4 years in the field\./.test(sm.variants[1].text) && /Background in SQL/.test(sm.variants[0].text), sm.variants);
sm = T.resumeSummary(Object.assign({}, RSU, { level: 'changer' }));
ok('summary: a career changer leads with the work they come from and the course', /^Brings eight years of teaching mathematics to a data analyst role\. Completed a nine-month data analytics course; skilled in SQL/.test(sm.variants[0].text) &&
  /Now moving into a data analyst role after eight years of teaching mathematics, with a nine-month data analytics course\./.test(sm.variants[1].text) && !/BSc/.test(sm.variants[0].text), sm.variants);
eq('summary: without a result there is one wording and no figure; a manager without a team too', [T.resumeSummary({ role: 'nurse', years: '1' }).variants.map(function (v) { return v.text; }), T.resumeSummary({ role: 'nurse', years: '1' }).figure,
  T.resumeSummary({ role: 'nurse', years: '1' }).result, T.resumeSummary({ level: 'manager', role: 'store manager', result: 'opened 3 shops' }).variants.length, T.resumeSummary({ role: 'nurse', result: 'trained new colleagues' }).figure],
  [['Nurse with 1 year of experience.'], false, false, 1, false]);
eq('summary: unknown level, empty form', [T.resumeSummary(Object.assign({}, RSU, { level: 'x' })).level, T.resumeSummary({}).empty, T.resumeSummary({ skills: 'SQL' }).empty, T.resumeSummary({}).variants[0].text], ['some', true, false, '[job title].']);

/* skills by job title: the rows of data/role-skills.json */
const RSD = { date: 'Nov 17, 2026', roles: [['data-analyst', 'Data analyst', 200, [['SQL', 120], ['Excel', 51], ['C++', 1]]], ['nurse', 'Nurse', 40, []]], slugs: { SQL: 'sql', 'C++': 'cpp' } };
let rk = T.roleSkills(RSD, 'data-analyst');
eq('role skills: share of postings, the page of each skill, the date', [rk.name, rk.n, rk.date, rk.skills.map(function (s) { return [s.name, s.n, s.pct, s.slug]; })], ['Data analyst', 200, 'Nov 17, 2026', [['SQL', 120, 60, 'sql'], ['Excel', 51, 25.5, ''], ['C++', 1, 0.5, 'cpp']]]);
eq('role skills: unknown job title, no data, a title with no skills', [T.roleSkills(RSD, 'pilot'), T.roleSkills(null, 'nurse'), T.roleSkills({}, 'nurse'), T.roleSkills(RSD, 'nurse').skills], [null, null, null, []]);
eq('role skills: the line to copy', [T.skillsLine(['SQL', ' Excel ', '', 'C++']), T.skillsLine([]), T.skillsLine(null)], ['Skills: SQL, Excel, C++', '', '']);

/* letter of recommendation: who writes, about whom, two tones */
const RL = { to: '', cand: 'Priya Shah', pronoun: 'she', role_employee: 'senior support agent', role_student: 'the BSc Economics program', role_contractor: 'web developer', org: 'Example Co', dur: 'three years', purpose: 'the Team Lead role at Acme',
  s1: 'How calm she stays with upset customers.', e1: 'when our payment system failed last March, she answered 140 tickets in a day', s2: 'her clear writing', e2: 'She rewrote 60 help articles, and tickets about refunds fell by a third.',
  name: 'Dana Lee', title: 'Head of Support', contact: 'dana.lee@example.com', date: '2026-11-17' };
const rlAll = [];
['manager', 'colleague', 'teacher', 'client'].forEach(function (writer) {
  ['employee', 'student', 'contractor'].forEach(function (who) {
    ['plain', 'warm'].forEach(function (tone) {
      const m = T.recommendation(Object.assign({}, RL, { writer: writer, who: who, tone: tone })), what = 'recommendation ' + writer + ' about ' + who + ', ' + tone;
      rlAll.push(m.body);
      ok(what + ': a dated letter with no subject, clean, signed with name, title and organization', m.text === m.body && m.text.indexOf('November 17, 2026\n\nTo whom it may concern,\n\n') === 0 && !/Subject:/.test(m.text) && clean11(m.text) && !/\[/.test(m.text) &&
        /\nDana Lee\nHead of Support, Example Co$/.test(m.text), m.text);
      ok(what + ': names the person, the purpose, the time, both strengths and both examples', has(m.body, ['Priya Shah for the Team Lead role at Acme', 'for three years', 'how calm she stays with upset customers. When our payment system failed last March, she answered 140 tickets in a day.',
        'her clear writing. She rewrote 60 help articles', 'dana.lee@example.com', RL['role_' + who].replace(/^the /, '')]) && ['employee', 'student', 'contractor'].every(function (o) { return o === who || m.body.indexOf(RL['role_' + o]) < 0; }), m.body);
    });
  });
});
eq('recommendation: twenty-four different letters', distinct(rlAll), true);
const rl = function (o) { return T.recommendation(Object.assign({}, RL, o)).body; };
ok('recommendation: who writes changes how they know the person', /I managed her at Example Co for three years, while she worked as a senior support agent\./.test(rl({})) && /We worked side by side at Example Co/.test(rl({ writer: 'colleague' })) &&
  /I taught her at Example Co for three years, while she was a student in the BSc Economics program\./.test(rl({ writer: 'teacher', who: 'student' })) && /At Example Co, I was her client for three years, while she worked with us on contract as a web developer\./.test(rl({ writer: 'client', who: 'contractor' })) &&
  /I supervised her/.test(rl({ who: 'student' })) && /We studied together at Example Co for three years, in the BSc Economics program\./.test(rl({ writer: 'colleague', who: 'student' })));
ok('recommendation: plain and warm close differently', /What stands out most is/.test(rl({})) && /I recommend Priya without reservation\./.test(rl({})) && /Sincerely,/.test(rl({})) &&
  /I am very glad to recommend/.test(rl({ tone: 'warm' })) && /I would hire Priya again without a second thought\. I recommend her wholeheartedly\./.test(rl({ tone: 'warm' })) && /With warm regards,/.test(rl({ tone: 'warm' })) &&
  /have Priya in my class again/.test(rl({ tone: 'warm', writer: 'teacher' })) && /share a team with Priya again/.test(rl({ tone: 'warm', writer: 'colleague' })) && /give Priya our next project/.test(rl({ tone: 'warm', writer: 'client' })));
ok('recommendation: he and they', /I managed him at/.test(rl({ pronoun: 'he' })) && /while he worked as/.test(rl({ pronoun: 'he' })) && /I recommend him wholeheartedly/.test(rl({ pronoun: 'he', tone: 'warm' })) && /I saw his work up close/.test(rl({ pronoun: 'he', tone: 'warm' })) &&
  /I taught them at Example Co for three years, while they were a student in/.test(rl({ pronoun: 'they', writer: 'teacher', who: 'student' })) && /I managed them/.test(rl({ pronoun: 'x' })));
ok('recommendation: a named reader, no date, no second strength, no contact', /^Dear Ms Rivera,\n\nI am writing/.test(rl({ to: 'Ms Rivera', date: '' })) && !/second strength/.test(rl({ s2: '', e2: '' })) && rl({ s2: '', e2: '' }).split('\n\n').length === 6 &&
  /I am glad to answer any questions you have\./.test(rl({ contact: '' })) && /hear more\.\n\n/.test(rl({ contact: '', tone: 'warm' })) && /\nDana Lee$/.test(rl({ title: '', org: '' })));
eq('recommendation: empty form keeps reminders in brackets', [/\[their name\]/.test(T.recommendation({}).text), /\[first strength\]/.test(T.recommendation({}).text), /\[Add one example that shows it\.\]/.test(T.recommendation({}).text), /\[Your name\]$/.test(T.recommendation({}).text),
  T.recommendation({}).text.indexOf('To whom it may concern,'), T.recommendation({ writer: 'x', who: 'y', tone: 'z' }).text === T.recommendation({}).text], [true, true, true, true, 0, true]);

/* paid time off: unused hours worth money, hours earned in a year */
let pt = T.pto({ rate: '25', unused: '60', per: '4', periods: '26' });
eq('pto: $25 an hour, 60 unused hours, 4 hours a biweekly period', [pt.payout, pt.days, pt.weeks, pt.yearHours, pt.yearDays, pt.yearWeeks, pt.yearValue, pt.periodValue], [1500, 7.5, 1.5, 104, 13, 2.6, 2600, 100]);
pt = T.pto({ rate: '30', unused: '12' });
eq('pto: only unused hours; the year is zero and a 26-period default stays unused', [pt.payout, pt.yearHours, pt.yearValue, pt.periods], [360, 0, 0, 26]);
pt = T.pto({ rate: '30', per: '6.67', periods: '24' });
near('pto: only the earning side, 6.67 hours twice a month', pt.yearHours, 160.08);
eq('pto: nothing unused when only the earning side is typed', [pt.unused, pt.payout], [0, 0]);
pt = T.pto({ rate: '40', unused: '10', day: '10' });
eq('pto: a ten-hour working day', [pt.days, pt.weeks], [1, 0.2]);
eq('pto: weekly, monthly and yearly periods', [T.pto({ rate: '20', per: '2', periods: '52' }).yearHours, T.pto({ rate: '20', per: '8', periods: '12' }).yearHours, T.pto({ rate: '20', per: '80', periods: '1' }).yearHours], [104, 96, 80]);
eq('pto: nothing typed', [T.pto({}), T.pto({ rate: '25' }), T.pto({ rate: '25', unused: '', per: '' })], [null, null, null]);
eq('pto: impossible figures', [T.pto({ rate: '0', unused: '5' }), T.pto({ rate: '25', unused: '-1' }), T.pto({ rate: '25', unused: '5', day: '0' }), T.pto({ rate: '25', unused: '5', day: '25' }), T.pto({ rate: '25', per: '4', periods: '0' }), T.pto({ rate: 'abc', unused: '5' })], [null, null, null, null, null, null]);
eq('pto: zero unused hours is a valid answer worth nothing', T.pto({ rate: '25', unused: '0' }).payout, 0);
eq('pto: the figures as the page prints them', [T.money(T.pto({ rate: '25', unused: '60' }).payout, '$', 2), T.money(T.pto({ rate: '25', per: '4', periods: '26' }).yearValue, '$', 2)], ['$1,500.00', '$2,600.00']);

/* overtime pay: weekly arithmetic, with the boundary at the threshold */
let ot = T.overtime({ rate: '20', hours: '46', threshold: '40', mult: '1.5' });
eq('overtime: $20 an hour, 46 hours, time and a half', [ot.regHours, ot.otHours, ot.otRate, ot.regPay, ot.otPay, ot.total, T.roundTo(ot.effective, 2), ot.premium, ot.year], [40, 6, 30, 800, 180, 980, 21.3, 60, 50960]);
eq('overtime: the figures as the page prints them', [T.money(ot.regPay, '$', 2), T.money(ot.otPay, '$', 2), T.money(ot.total, '$', 2), T.money(ot.effective, '$', 2), T.money(T.overtime({ rate: 20, hours: 46, mult: 2 }).otPay, '$', 2), T.money(T.overtime({ rate: 20, hours: 46, mult: 2 }).total, '$', 2)],
  ['$800.00', '$180.00', '$980.00', '$21.30', '$240.00', '$1,040.00']);
ot = T.overtime({ rate: '20', hours: '40', threshold: '40', mult: '1.5' });
eq('overtime: exactly at the threshold every hour is a regular hour', [ot.regHours, ot.otHours, ot.regPay, ot.otPay, ot.total, ot.effective, ot.premium], [40, 0, 800, 0, 800, 20, 0]);
ot = T.overtime({ rate: '20', hours: '40.5', threshold: '40', mult: '1.5' });
eq('overtime: half an hour over the threshold', [ot.regHours, ot.otHours, ot.otPay, ot.total], [40, 0.5, 15, 815]);
ot = T.overtime({ rate: '20', hours: '39.75', threshold: '40' });
eq('overtime: a quarter of an hour under the threshold', [ot.regHours, ot.otHours, ot.otPay, ot.total, ot.effective], [39.75, 0, 0, 795, 20]);
ot = T.overtime({ rate: '18.50', hours: '50' });
eq('overtime: the threshold and the multiplier default to 40 hours and time and a half', [ot.threshold, ot.mult, ot.regPay, ot.otPay, ot.total], [40, 1.5, 740, 277.5, 1017.5]);
near('overtime: the average per hour is the total over the hours worked', ot.effective, 1017.5 / 50);
ot = T.overtime({ rate: '30', hours: '45', threshold: '37.5', mult: '2' });
eq('overtime: a 37.5-hour week at double time', [ot.regHours, ot.otHours, ot.otRate, ot.regPay, ot.otPay, ot.total], [37.5, 7.5, 60, 1125, 450, 1575]);
ot = T.overtime({ rate: '10', hours: '8', threshold: '0', mult: '1.5' });
eq('overtime: a threshold of zero makes every hour overtime', [ot.regHours, ot.otHours, ot.total, ot.effective], [0, 8, 120, 15]);
ot = T.overtime({ rate: '25', hours: '0' });
eq('overtime: no hours, no pay, and the average is the rate itself', [ot.total, ot.effective, ot.otHours], [0, 25, 0]);
eq('overtime: a multiplier of 1 pays overtime hours at the plain rate', [T.overtime({ rate: 20, hours: 50, mult: 1 }).total, T.overtime({ rate: 20, hours: 50, mult: 1 }).premium], [1000, 0]);
eq('overtime: figures with a currency sign and a comma', T.overtime({ rate: '$1,000', hours: '41' }).total, 41500);
eq('overtime: what cannot be a week of work', [T.overtime({}), T.overtime({ rate: '', hours: '40' }), T.overtime({ rate: '0', hours: '40' }), T.overtime({ rate: '-5', hours: '40' }), T.overtime({ rate: '20', hours: '' }), T.overtime({ rate: '20', hours: '-1' }),
  T.overtime({ rate: '20', hours: '169' }), T.overtime({ rate: '20', hours: '40', threshold: '200' }), T.overtime({ rate: '20', hours: '40', threshold: 'x' }), T.overtime({ rate: '20', hours: '40', mult: '0.5' }), T.overtime({ rate: '20', hours: '40', mult: 'x' })],
  [null, null, null, null, null, null, null, null, null, null, null]);
ok('overtime: 168 hours, the whole week, is still accepted', T.overtime({ rate: '20', hours: '168' }).otHours === 128);

/* the built pages of the eleven tools: the worked example printed on each page is what its tool returns for the page's own sample details */
const SITE11 = process.argv[3] ? path.dirname(path.dirname(path.resolve(process.argv[3]))) : '';
const page11 = function (slug) { const f = path.join(SITE11, 'tools', slug, 'index.html'); return SITE11 && fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : ''; };
const unesc = function (s) { return s.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'); };
// "Show an example" as tools.js does it: every empty text field takes its example (data-ex, or the placeholder), selects and tick boxes keep their defaults
function formOf(html) {
  const tool = html.slice(html.indexOf('<div class="tl" data-tool='), html.indexOf('<div class="tl-after">')), v = {};
  for (const m of tool.matchAll(/<(input|textarea)\b([^>]*)>/g)) {
    const a = m[2], k = (a.match(/data-k="([^"]*)"/) || [])[1];
    if (!k) continue;
    if (/type="checkbox"/.test(a)) { v[k] = /\schecked/.test(a); continue; }
    const ex = (a.match(/data-ex="([^"]*)"/) || [])[1], ph = unesc((a.match(/placeholder="([^"]*)"/) || [])[1] || ''), val = (a.match(/\svalue="([^"]*)"/) || [])[1];
    v[k] = val != null ? unesc(val) : ex != null ? unesc(ex) : /^(paste|type|e\.g)\b/i.test(ph) ? '' : ph.split(' or ')[0];
  }
  for (const m of tool.matchAll(/<select\b([^>]*)>([\s\S]*?)<\/select>/g)) {
    const k = (m[1].match(/data-k="([^"]*)"/) || [])[1], sel = m[2].match(/<option value="([^"]*)" selected>/) || m[2].match(/<option value="([^"]*)"/);
    if (k) v[k] = sel ? unesc(sel[1]) : '';
  }
  return v;
}
const examplesOf = function (html) { return Array.from(html.matchAll(/<blockquote class="tl-ex">([\s\S]*?)<\/blockquote>/g), function (m) { return unesc(m[1]); }); };
const NEW11 = {
  'follow-up-email': function (v) { return [T.followUp(v).text]; },
  'application-email': function (v) { return [T.applicationEmail(v).text]; },
  'referral-request': function (v) { return [T.referralRequest(v).text]; },
  'linkedin-connection-message': function (v) { return [T.connectionNote(v).notes[0].text]; },
  'professional-bio': function (v) { return [T.bio(v).short.text, T.bio(v).one.text]; },
  'linkedin-summary': function (v) { return [T.linkedinAbout(v).text]; },
  'elevator-pitch': function (v) { return [T.pitch(v).text]; },
  'resume-summary': function (v) { return T.resumeSummary(v).variants.map(function (x) { return x.text; }); },
  'resume-skills': null,
  'recommendation-letter': function (v) { return [T.recommendation(v).text]; },
  'overtime-pay': null,
};
if (!page11('follow-up-email')) console.log('note: the built pages of the new tools were not found next to ' + (process.argv[3] || 'the skills file') + ', so the checks of the pages themselves are skipped');
else {
  Object.keys(NEW11).forEach(function (slug) {
    const html = page11(slug), title = unesc((html.match(/<title>([\s\S]*?)<\/title>/) || [])[1] || ''), desc = unesc((html.match(/<meta name="description" content="([^"]*)"/) || [])[1] || '');
    const faq = (html.match(/"@type": ?"Question"/g) || []).length, tool = html.slice(html.indexOf('<div class="tl" data-tool='), html.indexOf('<div class="tl-after">')), after = html.slice(html.indexOf('<div class="tl-after">'));
    ok('page ' + slug + ': built, with a title of at most 65 characters that keeps the brand and a description of 140 to 160', html.length > 5000 && title.length <= 65 && / \| /.test(title) && desc.length >= 140 && desc.length <= 160, [title.length, desc.length, title]);
    ok('page ' + slug + ': one h1, an answer-first lead, the tool, a worked example, how it works, at least five questions, related tools', (html.match(/<h1[\s>]/g) || []).length === 1 && /<p class="lead">[^<]{200,}<\/p>/.test(html) &&
      tool.indexOf('data-tool="' + slug + '"') > 0 && (after.match(/<h2[\s>]/g) || []).length >= 4 && faq >= 5 && (after.match(/<div class="tl-faq">([\s\S]*?)<\/section>/)[1].match(/<h3>/g) || []).length === faq && /Free tools related to /.test(after), [faq]);
    ok('page ' + slug + ': every field shown for one choice names a select of the form and values it has', Array.from(tool.matchAll(/data-on="([a-z]+):([^"]+)"/g)).every(function (m) {
      const sel = tool.match(new RegExp('<select id="tl-' + m[1] + '" data-k="' + m[1] + '"[^>]*>([\\s\\S]*?)</select>'));
      return sel && m[2].split(' ').every(function (val) { return sel[1].indexOf('<option value="' + val + '"') >= 0; });
    }));
    if (NEW11[slug]) {
      const want = NEW11[slug](formOf(html)), got = examplesOf(html);
      eq('page ' + slug + ': the example printed on the page is what the tool gives for the page’s own sample details', got, want);
      ok('page ' + slug + ': the sample details leave nothing in brackets', want.every(function (x) { return x && !/\[/.test(x) && clean11(x.replace(/\n\n/g, ' ')); }), want);
    }
  });
  // every choice of the select that shows and hides fields gives a text with no brackets left, when the sample details are used
  const fu = formOf(page11('follow-up-email')); T.FOLLOW_UPS.forEach(function (s) { ok('page follow-up-email: the sample details fill the “' + s + '” email', !/\[/.test(T.followUp(Object.assign({}, fu, { situation: s })).text) && T.followUp(Object.assign({}, fu, { situation: s })).body.indexOf(fu['when_' + s]) > 0); });
  const rr = formOf(page11('referral-request')); ['close', 'distant', 'stranger'].forEach(function (w) { ok('page referral-request: the sample details fill the “' + w + '” message', !/\[/.test(T.referralRequest(Object.assign({}, rr, { who: w })).text) && T.referralRequest(Object.assign({}, rr, { who: w })).body.indexOf(rr['how_' + w]) > 0); });
  const cnf = formOf(page11('linkedin-connection-message')); ['recruiter', 'manager', 'alumni', 'event', 'role'].forEach(function (k) { ok('page linkedin-connection-message: the sample details fill the “' + k + '” notes', T.connectionNote(Object.assign({}, cnf, { kind: k })).notes.every(function (x) { return !/\[/.test(x.text) && x.length <= 300 && !x.dropped.length; })); });
  const bf = formOf(page11('professional-bio')); ['linkedin', 'company', 'conference'].forEach(function (p) { const r = T.bio(Object.assign({}, bf, { place: p })); ok('page professional-bio: the sample details give about 50 and about 100 words for “' + p + '”', r.short.words >= 40 && r.short.words <= 55 && r.long.words >= 90 && r.long.words <= 110 && r.long.text.indexOf(bf['extra_' + p]) > 0, [r.short.words, r.long.words]); });
  const pf = formOf(page11('elevator-pitch')); ['fair', 'interview', 'networking'].forEach(function (w) { const r = T.pitch(Object.assign({}, pf, { where: w })); ok('page elevator-pitch: the sample details give about 30 seconds for “' + w + '”', r.seconds >= 25 && r.seconds <= 35 && r.fixes === 0 && r.text.indexOf(pf['goal_' + w]) > 0, [r.words, r.seconds]); });
  const sf = formOf(page11('resume-summary')); T.SUMMARY_LEVELS.forEach(function (l) { const r = T.resumeSummary(Object.assign({}, sf, { level: l })); ok('page resume-summary: the sample details give two summaries of two or three lines for “' + l + '”', r.variants.length === 2 && r.variants.every(function (x) { return !/\[/.test(x.text) && x.lines >= 2 && x.lines <= 3; }), r.variants); });
  const lf = formOf(page11('recommendation-letter')); ['employee', 'student', 'contractor'].forEach(function (w) { ok('page recommendation-letter: the sample details fill the letter about “' + w + '”', !/\[/.test(T.recommendation(Object.assign({}, lf, { who: w })).text) && T.recommendation(Object.assign({}, lf, { who: w })).body.indexOf(lf['role_' + w].replace(/^the /, '')) > 0); });
  const pitchPage = page11('elevator-pitch'), pv = T.pitch(pf);
  ok('page elevator-pitch: the words and seconds named in the text are those of the example', pitchPage.indexOf(pv.words + ' words, about ' + pv.seconds + ' seconds at 150 words a minute.') > 0);
  const notePage = page11('linkedin-connection-message'), aboutPage = page11('linkedin-summary');
  ok('page linkedin-connection-message: the length named in the text is that of the example, inside the limit', notePage.indexOf(examplesOf(notePage)[0].length + ' characters long') > 0 && examplesOf(notePage)[0].length <= 300);
  ok('page linkedin-summary: the length named in the text is that of the example, inside the limit', aboutPage.indexOf(T.fmt(examplesOf(aboutPage)[0].length) + ' of 2,600 characters') > 0 && examplesOf(aboutPage)[0].length <= 2600);
  // overtime: the sample details and the table in the text
  const of_ = formOf(page11('overtime-pay')), ov = T.overtime(of_), otPage = page11('overtime-pay');
  eq('page overtime-pay: the sample details are $20 an hour for 46 hours, 40 hours and time and a half by default', [of_.rate, of_.hours, of_.threshold, of_.mult, ov.total], ['20', '46', '40', '1.5', 980]);
  ok('page overtime-pay: the table in the text repeats what the calculator gives', has(otPage, ['40 × ' + T.money(ov.rate, '$', 2), '6 × ' + T.money(ov.otRate, '$', 2), '<td class="num">' + T.money(ov.regPay, '$', 2), '<td class="num">' + T.money(ov.otPay, '$', 2),
    '<td class="num">' + T.money(ov.total, '$', 2), '<td class="num">' + T.money(ov.effective, '$', 2), T.money(T.overtime(Object.assign({}, of_, { mult: '2' })).total, '$', 2) + ' in total', 'not legal advice']));
  // skills by job title: the data file and the table printed on the page
  const rsFile = path.join(SITE11, 'data', 'role-skills.json'), rsData = fs.existsSync(rsFile) ? JSON.parse(fs.readFileSync(rsFile, 'utf8')) : null, rsPage = page11('resume-skills');
  ok('role skills data: written by the build, with a date and job titles', !!rsData && /\d{4}$/.test(rsData.date) && rsData.roles.length >= 1, rsData && rsData.roles.length);
  if (rsData) {
    ok('role skills data: job titles from most postings to fewest, each with at least 20 postings and 3 to 15 skills', rsData.roles.every(function (r, i) { return r[2] >= 20 && r[3].length >= 3 && r[3].length <= 15 && (!i || rsData.roles[i - 1][2] >= r[2]); }));
    ok('role skills data: skills from most named to least, none named in more postings than there are, none under 3 postings or 5%, the first in a tenth of the postings or more', rsData.roles.every(function (r) {
      return r[3][0][1] >= r[2] * 0.10 && r[3].every(function (s, i) { return s[1] <= r[2] && s[1] >= 3 && s[1] >= r[2] * 0.05 && (!i || r[3][i - 1][1] >= s[1]); });
    }));
    ok('role skills data: every skill has a page address and every job title is listed once', rsData.roles.every(function (r) { return r[3].every(function (s) { return /^[a-z0-9-]+$/.test(rsData.slugs[s[0]] || ''); }); }) &&
      distinct(rsData.roles.map(function (r) { return r[0]; })));
    const opts = Array.from(rsPage.matchAll(/<option value="([a-z0-9-]+)"( selected)?>/g)).filter(function (m) { return !/^\d+$/.test(m[1]); });
    eq('page resume-skills: the list offers every job title of the data file, and starts on the one with the most postings', [opts.length, opts.filter(function (m) { return m[2]; }).map(function (m) { return m[1]; }), opts.every(function (m) { return !!T.roleSkills(rsData, m[1]); })],
      [rsData.roles.length, [rsData.roles[0][0]], true]);
    const rows = rsPage.slice(rsPage.indexOf('Skills named most, with the share')).split('<tr>').slice(1, 11);
    ok('page resume-skills: the table without JavaScript shows the ten job titles with the most postings, with the same shares as the tool', rows.length === Math.min(10, rsData.roles.length) && rows.every(function (row, i) {
      const r = T.roleSkills(rsData, rsData.roles[i][0]);
      return row.indexOf('/roles/' + r.slug + '/">') > 0 && row.indexOf('<td class="num">' + T.fmt(r.n) + '</td>') > 0 && row.indexOf('?role=' + r.slug + '"') > 0 &&
        r.skills.slice(0, 6).every(function (s) { return row.indexOf('/skills/' + s.slug + '/">') > 0 && row.indexOf('<span class="note">' + T.plain(s.pct, 0) + '%</span>') > 0; });
    }), rows[0]);
  }
}
}

/* bonus after tax */
let bn = T.bonus({ bonus: '10000', salary: '90000', state: '5', bracket: '24' });
eq('bonus: $10,000 on $90,000, 5% state, 24% bracket', [bn.fed, bn.ss, bn.med, bn.state, bn.net, bn.settle], [2200, 620, 145, 500, 6535, -200]);
bn = T.bonus({ bonus: '20000', salary: '180000' });
near('bonus: Social Security stops at the 2026 wage base of $184,500', bn.ss, 4500 * 0.062);
bn = T.bonus({ bonus: '50000', salary: '190000' });
near('bonus: 0.9% more Medicare on the part of pay above $200,000', bn.med, 50000 * 0.0145 + 40000 * 0.009);
bn = T.bonus({ bonus: '1500000', salary: '0' });
near('bonus: 37% on the part above $1,000,000', bn.fed, 220000 + 185000);
eq('bonus: bad figures are refused', [T.bonus({ bonus: '0' }), T.bonus({ bonus: '5000', state: '40' }), T.bonus({ bonus: '5000', bracket: '50' }), T.bonus({ bonus: 'x' })], [null, null, null, null]);
bn = T.bonus({ bonus: '5000', salary: '60000', bracket: '12' });
near('bonus: 22% withheld against a 12% bracket comes back', bn.settle, 500);

// severance
let sv = T.severance({ salary: '78000', years: '5', perYear: '2' });
near('severance: weekly pay', sv.weekly, 1500); near('severance: 10 weeks', sv.severance, 15000); near('severance: total', sv.total, 15000); eq('severance: no months without spending', sv.months, undefined);
sv = T.severance({ salary: '78000', years: '5', notice: '4', pto: '5', spend: '4000', minWeeks: '' });
near('severance: notice', sv.noticePay, 6000); near('severance: unused days', sv.ptoPay, 1500); near('severance: total with extras', sv.total, 22500); near('severance: months', sv.months, 5.625); near('severance: total weeks', sv.totalWeeks, 15);
sv = T.severance({ salary: '52000', years: '0.5', perYear: '2', minWeeks: '4' });
near('severance: minimum applies', sv.weeks, 4); eq('severance: minimum flag', sv.floorUsed, true);
sv = T.severance({ salary: '52000', years: '3' });
near('severance: default two weeks a year', sv.weeks, 6);
eq('severance: no salary', T.severance({ years: '3' }), null); eq('severance: negative years', T.severance({ salary: '50000', years: '-1' }), null); eq('severance: absurd years', T.severance({ salary: '50000', years: '80' }), null);

/* the visitor's fit on every job (assets/site.js: fitAnswers, fitOf, fitQuery, fitTest, fitNew, fitBadges): the rules of For you, the job page and the cards.
   site.js is one browser script, so the functions are cut out of it by name, as fresh_test.js does. */
{
  const siteJs = path.join(path.dirname(path.resolve(process.argv[2])), 'site.js');
  const src = fs.readFileSync(siteJs, 'utf8');
  const cut = (name) => {
    const at = src.indexOf('\n  function ' + name + '(');
    if (at < 0) throw new Error('site.js has no function ' + name);
    const end = src.indexOf('\n  }\n', at);
    return src.slice(at + 1, end + 4);
  };
  const cut1 = (name) => { const at = src.indexOf('\n  function ' + name + '('); return src.slice(at + 1, src.indexOf('\n', at + 1)); };      // a function on one line
  const F = new Function(cut1('etIs') + '\n' + ['fitQuery', 'fitTest', 'fitPlace', 'fitCat', 'fitAnswers', 'fitOf', 'fitNew', 'fitBadges', 'askApplied', 'followDue'].map(cut).join('\n') +
    '\nreturn { fitQuery: fitQuery, fitTest: fitTest, fitPlace: fitPlace, fitAnswers: fitAnswers, fitOf: fitOf, fitNew: fitNew, fitBadges: fitBadges, askApplied: askApplied, followDue: followDue };')();
  // a row as site.js keeps it: [0 slug, 1 title, 2 company, 3 place, 4 remote, 5 field, 6 level, 7 skills, 8 pay text, ... 13 top of the pay in USD,
  // 14 place slugs, ... 16 posted yyyymmdd, ... 19 job type, 20 remote anywhere, ... 25 hybrid, ... 28 first seen, minutes since 1970]
  const row = (o) => { const j = []; j[0] = 'a-job'; j[1] = o.title || 'Data Analyst'; j[2] = o.co || 'Acme'; j[3] = ''; j[4] = o.remote ? 1 : 0; j[5] = o.cat || 'data-research';
    j[6] = o.level || ''; j[7] = o.tags || []; j[8] = o.pay || ''; j[13] = o.hi || 0; j[14] = o.places || []; j[16] = o.posted || 0; j[19] = o.type || ''; j[20] = o.anywhere ? 1 : 0; j[25] = o.hybrid ? 1 : 0;
    j[28] = o.seen || 0; j[32] = o.shift || ''; return j; };
  const states = (w) => w.bits.map((b) => b[2] + ':' + b[0]).join(' ');
  const prof = { cats: ['data-research'], exp: '1', where: 'remote', whereSet: true, place: 'US', pl: ['united-states', '', 'United States'], pay: 100000, paySet: true, skills: ['Python', 'SQL'] };
  let A = F.fitAnswers(prof);
  eq('fit: five answers counted', A.n, 5);
  eq('fit: no profile, no answers', F.fitAnswers({}).n, 0);
  eq('fit: an old profile (one category, a level name, remote only, sal) is read as For you reads it', F.fitAnswers({ cat: 'engineering', lvl: 'Senior', remote: true, sal: 90000 }).n, 4);
  eq('fit: a country guessed from the time zone does not count before question 3', F.fitAnswers({ place: 'US', placeGuess: true, pl: ['united-states', '', 'United States'] }).n, 0);
  eq('fit: resume skills are added once', F.fitAnswers({ skills: ['Python'] }, { extra: ['Python', 'Excel'] }).skills, ['Python', 'Excel']);
  let w = F.fitOf(row({ remote: 1, anywhere: 1, hi: 140000, pay: '$110,000 - $140,000', tags: ['Python', 'Tableau'] }), A);
  eq('fit: every answer met', [w.ok, w.n, w.no, states(w)], [5, 5, 0, 'work:1 level:1 place:1 pay:1 skills:1']);
  eq('fit: the whole range is above the pay asked', w.bits[3][1], 'Whole range is above $100K');
  eq('fit: score as For you sorts', w.s, 51);
  w = F.fitOf(row({ remote: 1, places: ['united-states'], hi: 120000, pay: '$90K - $120K', level: 'Senior' }), A);
  eq('fit: a step above, the top of the range reaches, no skills named', states(w), 'work:1 level:0 place:1 pay:1 skills:0');
  eq('fit: reasons', w.bits.map((b) => b[1]), ['Data research', 'Senior level, a step above yours', 'Remote, names United States', 'Top of the range, $120K, reaches $100K', 'Names no skills']);
  eq('fit: the field name For you gives is used', F.fitOf(row({}), F.fitAnswers(prof, { names: { 'data-research': 'Data & research' } })).bits[0][1], 'Data & research');
  w = F.fitOf(row({ cat: 'sales', level: 'Lead', hi: 80000, pay: '$60K - $80K' }), A);
  eq('fit: contradictions are crosses (For you leaves such a job out)', [w.no, states(w)], [4, 'work:-1 level:-1 place:-1 pay:-1 skills:0']);
  eq('fit: cross reasons', w.bits.slice(0, 4).map((b) => b[1]), ['Another kind of work than you picked', 'Lead level, well above yours', 'On site, you want remote', 'Pay tops out at $80K, under your $100K']);
  w = F.fitOf(row({ remote: 1, places: ['germany', 'france'] }), A);
  eq('fit: remote, but not open to your country', w.bits[2], [-1, 'Remote, but not open to United States', 'place']);
  w = F.fitOf(row({ remote: 1 }), A);
  eq('fit: remote without countries is a question mark', w.bits[2], [0, 'Remote, does not say from which countries', 'place']);
  eq('fit: no pay stated is a question mark', w.bits[3], [0, 'Does not state pay', 'pay']);
  eq('fit: "hide jobs without pay" makes it a cross', F.fitOf(row({ remote: 1 }), F.fitAnswers(Object.assign({}, prof, { nopay: true }))).bits[3][0], -1);
  eq('fit: an hourly rate is a question mark', F.fitOf(row({ remote: 1, pay: '$30/hour' }), A).bits[3], [0, 'Pay is given per hour or in another currency', 'pay']);
  eq('fit: starting out fits an internship', F.fitOf(row({ level: 'Intern' }), F.fitAnswers({ exp: '0' })).bits[0], [1, 'Intern level', 'level']);
  eq('fit: skills as the only answer, none of them named: a cross', F.fitOf(row({ tags: ['Java'] }), F.fitAnswers({ skills: ['Python'] })).bits[0][0], -1);
  eq('fit: a picked job title matches by its pattern', F.fitOf(row({ title: 'Registered Nurse - ICU', cat: 'healthcare' }), F.fitAnswers({ roles: ['Nurse'], rolePat: { Nurse: '\\bnurs' } })).bits[0], [1, 'Nurse', 'work']);
  eq('fit: hybrid wanted, on site job', F.fitOf(row({}), F.fitAnswers({ where: 'hybrid' })).bits[0], [-1, 'On site, you want hybrid', 'place']);
  eq('fit: skipping an answer (For you: "change one answer")', F.fitAnswers(prof, { skip: 'pay' }).n, 4);
  // question 4, the job type (21 Dec 2026): the four values of the search's "Job type"; most postings do not say, and get a question mark
  const six = Object.assign({}, prof, { etype: 'Full-time' }), good = { remote: 1, anywhere: 1, hi: 140000, pay: '$110,000 - $140,000', tags: ['Python'] };
  const A6 = F.fitAnswers(six), typeOf = (type, want) => F.fitOf(row({ type }), F.fitAnswers({ etype: want })).bits[0];
  eq('fit: six answers counted', A6.n, 6);
  w = F.fitOf(row(Object.assign({ type: 'Full-time' }, good)), A6);
  eq('fit: every one of the six met, in the order of the questions', [w.ok, w.n, w.no, states(w)], [6, 6, 0, 'work:1 level:1 place:1 etype:1 pay:1 skills:1']);
  eq('fit: the type asked for', typeOf('Full-time', 'Full-time'), [1, 'Full-time', 'etype']);
  eq('fit: another type is a cross (For you leaves the job out)', [typeOf('Contract', 'Full-time'), typeOf('Full-time', 'Internship')],
    [[-1, 'Contract, you want full-time', 'etype'], [-1, 'Full-time, you want an internship', 'etype']]);
  eq('fit: a posting that does not say its type is a question mark', [typeOf('', 'Part-time'), typeOf('', 'Contract')],
    [[0, 'Does not say if it is part-time', 'etype'], [0, 'Does not say if it is contract work', 'etype']]);
  eq('fit: the type is not judged for a visitor who skipped the question', [states(F.fitOf(row(Object.assign({ type: 'Contract' }, good)), A)), F.fitAnswers(six, { skip: 'etype' }).n],
    ['work:1 level:1 place:1 pay:1 skills:1', 5]);
  // question 4, the times a person can work (24 Dec 2026), against the schedule the posting names
  const at = (shift, ...can) => F.fitOf(row({ shift }), F.fitAnswers({ shift: can })).bits[0].slice(0, 2);
  eq('fit: the shift', [at('night', 'night'), at('night,weekend', 'day'), at('day,weekdays', 'day', 'evening'), at('weekdays', 'day'), at('', 'day'), at('day,evening,night', 'evening'), at('day,weekend', 'day'),
    at('day,weekend', 'day', 'weekend'), at('weekend', 'weekend'), at('weekdays', 'weekend'), at('rotating', 'day'), at('night,weekend', 'weekend')],
  [[1, 'Night shift'], [-1, 'Night shift, you want days'], [1, 'Day shift, weekdays'], [1, 'Weekdays'], [0, 'Does not name its shift'], [1, 'Evening shift'], [0, 'Day shift, and some weekend work'],
    [1, 'Day shift, weekend work'], [1, 'Weekend work'], [-1, 'Weekdays, you want weekends'], [0, 'Shifts change'], [1, 'Weekend work']]);
  eq('fit: one time as a list’s address, several as the times that will do', [F.fitQuery({ shift: ['night'] }), F.fitQuery({ shift: ['day', 'evening'] }), F.fitTest({ shift: ['night'] })(row({ shift: 'night,weekend' })), F.fitTest({ shift: ['night'] })(row({}))], ['np=1&shift=night', 'np=1&times=day,evening', true, false]);
  eq('fit: several times leave out a posting that names only another one', ['day', 'evening,weekend', '', 'weekend', 'day,night', 'rotating'].map((x) => F.fitTest({ shift: ['evening', 'night'] })(row({ shift: x }))), [false, true, true, true, true, true]);
  eq('fit: the answers as a list’s address', [F.fitQuery(six), F.fitQuery(prof), F.fitQuery({ etype: 'Part-time' }), F.fitQuery({})],
    ['np=1&cat=data-research&remote=1&etype=Full-time&sal=100000&nosal=1&sk=Python%2CSQL', 'np=1&cat=data-research&remote=1&sal=100000&nosal=1&sk=Python%2CSQL', 'np=1&etype=Part-time', null]);
  eq('fit: the same answers as a test of a row: the type stated, as the search does it', ['Part-time', 'Full-time', ''].map((t) => F.fitTest({ etype: 'Part-time' })(row({ type: t }))), [true, false, false]);
  eq('fit: no answers, no test', F.fitTest({}), null);
  // New today: first seen by us in the last 24 hours, and the employer dates it that day or the day before
  const now = Date.UTC(2026, 10, 27, 15, 0), min = (t) => Math.floor(t / 60000);
  eq('new today: seen 3 h ago, posted today', F.fitNew(row({ posted: 20261127, seen: min(now - 3 * 36e5) }), now), true);
  eq('new today: seen 3 h ago, posted yesterday', F.fitNew(row({ posted: 20261126, seen: min(now - 3 * 36e5) }), now), true);
  eq('new today: seen 3 h ago but posted in August', F.fitNew(row({ posted: 20260821, seen: min(now - 3 * 36e5) }), now), false);
  eq('new today: seen 30 h ago', F.fitNew(row({ posted: 20261126, seen: min(now - 30 * 36e5) }), now), false);
  eq('new today: no time we first saw it', F.fitNew(row({ posted: 20261127 }), now), false);
  // the marks of a card: Fits you, New today, Past H-1B filings, at most two, in that order
  const fresh = row({ co: 'Big Co', posted: 20261127, seen: min(now - 2 * 36e5), remote: 1, anywhere: 1, hi: 150000, pay: '$120K - $150K', tags: ['SQL'] }), H1B = { 'Big Co': [312, 2026] };
  let b = F.fitBadges(fresh, A, H1B, now, 2);
  eq('badges: fit first, then new today, two at most', b.map((x) => x[1]), ['Fits you 5/5', 'New today · apply early']);
  eq('badges: a full fit has its own look', b[0][0], 'fitb all');
  eq('badges: the fit badge explains itself', b[0][2], '✓ Data research · ✓ Mid-level title · ✓ Remote, open to any country · ✓ Whole range is above $100K · ✓ Your skill: SQL');
  eq('badges: the job page shows all three', F.fitBadges(fresh, A, H1B, now, 3).map((x) => x[1]), ['Fits you 5/5', 'New today · apply early', 'Past H-1B filings']);
  // 23 Dec 2026: the employer's filings, not a promise of this posting (build.py h1b_say); a posting that mentions sponsorship says so instead
  eq('badges: the H-1B mark says how many filings, which year, whose data, and what it does not say', F.fitBadges(fresh, A, H1B, now, 3)[2][2],
    'Big Co had 312 certified H-1B filings in FY 2026 (US Department of Labor). This posting doesn’t confirm sponsorship.');
  const visaRow = row({ co: 'Big Co' }); visaRow[18] = ['Visa sponsorship'];
  eq('badges: the posting’s own words come first', F.fitBadges(visaRow, null, H1B, now, 2), [['fitb h1b', 'Visa sponsorship', 'The posting offers visa sponsorship or says it may be possible. Big Co had 312 certified H-1B filings in FY 2026 (US Department of Labor).']]);
  const noVisa = row({ co: 'Big Co' }); noVisa[33] = 1;
  eq('badges: a posting that refuses to sponsor says so', F.fitBadges(noVisa, null, H1B, now, 2), [['fitb h1b', 'No visa sponsorship', 'The posting says it does not offer visa sponsorship. Big Co had 312 certified H-1B filings in FY 2026 (US Department of Labor).']]);
  const noFile = row({ co: 'Small' }); noFile[33] = 1; noFile[24] = ['ES'];
  eq('badges: a refusal needs no filings and holds in any country', F.fitBadges(noFile, null, H1B, now, 2), [['fitb h1b', 'No visa sponsorship', 'The posting says it does not offer visa sponsorship.']]);
  const yesFile = row({ co: 'Small' }); yesFile[18] = ['Visa sponsorship'];
  eq('badges: so does an offer', F.fitBadges(yesFile, null, H1B, now, 2), [['fitb h1b', 'Visa sponsorship', 'The posting offers visa sponsorship or says it may be possible.']]);
  eq('badges: one answer only gives no fit mark', F.fitBadges(fresh, F.fitAnswers({ where: 'remote' }), H1B, now, 2).map((x) => x[1]), ['New today · apply early', 'Past H-1B filings']);
  eq('badges: a contradiction gives the quiet look', F.fitBadges(row({ cat: 'sales' }), A, {}, now, 2)[0].slice(0, 2), ['fitb no', 'Fits you 1/5']);
  const abroad = row({ co: 'Big Co' }), partly = row({ co: 'Big Co' }); abroad[24] = ['ES', 'FR', 'GB']; partly[24] = ['ES', 'FR', 'GB', 'US'];
  eq('badges: US filings say nothing about a job in Spain, France and the UK', F.fitBadges(abroad, null, H1B, now, 2), []);
  eq('badges: but the US may be the fourth country of a job', F.fitBadges(partly, null, H1B, now, 2).map((x) => x[1]), ['Past H-1B filings']);
  eq('badges: nothing to say', F.fitBadges(row({ co: 'Small' }), null, H1B, now, 2), []);
  // "Did you apply?": only after a real press that took the visitor away, within 2 hours, once per job, never after "Don't ask again"
  const press = { s: 'a-job', t: 'Data Analyst', c: 'Acme', at: now - 20 * 60000, gone: 1 };
  eq('apply ask: back 20 minutes after pressing Apply', F.askApplied(press, now, 0, {}, null), true);
  eq('apply ask: the tab never left (no employer page opened)', F.askApplied(Object.assign({}, press, { gone: 0 }), now, 0, {}, null), false);
  eq('apply ask: back after 3 hours', F.askApplied(Object.assign({}, press, { at: now - 3 * 36e5 }), now, 0, {}, null), false);
  eq('apply ask: "Don\'t ask again"', F.askApplied(press, now, { at: 1 }, {}, null), false);
  eq('apply ask: asked about this job before', F.askApplied(press, now, 0, { 'a-job': now - 864e5 }, null), false);
  eq('apply ask: already applied in My jobs', F.askApplied(press, now, 0, {}, { st: 'applied' }), false);
  eq('apply ask: saved only, so asked', F.askApplied(press, now, 0, {}, { st: 'saved' }), true);
  eq('apply ask: no press at all (a crawler)', F.askApplied(null, now, 0, {}, null), false);
  const mine = { a: { st: 'applied', fu: now - 1000 }, b: { st: 'applied', fu: now + 864e5 }, c: { st: 'interview', fu: now - 1000 }, d: { st: 'applied' } };
  eq('follow-up: due only for applied jobs whose day has come', F.followDue(mine, now), ['a']);
  eq('follow-up: nothing saved', F.followDue(null, now), []);
}

console.log('\n' + pass + ' passed, ' + fail + ' failed');
process.exit(fail ? 1 : 0);
