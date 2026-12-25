/* Free tools (/tools/…): calculators, text checkers and template writers that run entirely in the visitor's browser.
   Part 1 is pure logic (the same code is loaded by the Node tests). Part 2 wires each tool page.
   Nothing typed here is sent anywhere; form state lives in localStorage under hrn_tool_* keys. */
(function () {
  'use strict';
  var T = {};

  /* ================================================================ part 1: logic ================================================================ */

  /* ---------- numbers ---------- */
  // "85,000", "$85k", "1.2m", "12,5", "5%" -> number; anything else -> NaN
  function num(v) {
    if (typeof v === 'number') return isFinite(v) ? v : NaN;
    var s = String(v == null ? '' : v).toLowerCase().replace(/[\s$€£₹¥%_]/g, '').replace(/usd|eur|gbp|cad|aud|chf|inr/g, '');
    if (!s) return NaN;
    var mult = 1, m = s.match(/^(.*?\d)(k|m|mm|b|bn)$/);
    if (m) { s = m[1]; mult = m[2] === 'k' ? 1e3 : m[2] === 'b' || m[2] === 'bn' ? 1e9 : 1e6; }
    if (/^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(s)) s = s.replace(/,/g, '');
    else if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replace(/\./g, '').replace(',', '.');
    else if (/^-?\d+,\d{1,2}$/.test(s)) s = s.replace(',', '.');
    else s = s.replace(/,/g, '');
    if (!/^-?(\d+\.?\d*|\.\d+)$/.test(s)) return NaN;
    return parseFloat(s) * mult;
  }
  function pos(v) { var n = num(v); return n > 0 ? n : 0; }          // a missing or negative amount counts as zero
  function roundTo(x, d) {                                            // half away from zero, without binary noise (1.005 -> 1.01)
    var m = Math.pow(10, d || 0), r = Math.round(parseFloat((Math.abs(x) * m).toPrecision(12))) / m;
    return r === 0 ? 0 : (x < 0 ? -r : r);
  }
  function fmt(x, d) {
    if (typeof x !== 'number' || !isFinite(x)) return '—';
    return roundTo(x, d || 0).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: d || 0 });
  }
  function money(x, sym, d) {
    if (typeof x !== 'number' || !isFinite(x)) return '—';
    var r = roundTo(x, d || 0);
    return (r < 0 ? '−' : '') + (sym || '') + Math.abs(r).toLocaleString('en-US', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
  }
  function plain(x, d) { return String(roundTo(x, d == null ? 2 : d)); }   // value for an input box: no separators
  function mod(a, n) { return ((a % n) + n) % n; }
  function clean(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }
  T.num = num; T.pos = pos; T.roundTo = roundTo; T.fmt = fmt; T.money = money; T.plain = plain;

  /* ---------- pay converter ---------- */
  // One figure in any unit -> all units. A year is hoursWeek × weeksYear paid hours; a month is a twelfth of the year.
  T.convertPay = function (amount, period, hoursWeek, weeksYear, daysWeek) {
    var a = num(amount), h = num(hoursWeek), w = num(weeksYear), d = num(daysWeek);
    if (!(a >= 0) || !(h > 0 && h <= 168) || !(w > 0 && w <= 52) || !(d > 0 && d <= 7)) return null;
    var hoursYear = h * w, daysYear = d * w;
    var year = period === 'hour' ? a * hoursYear : period === 'day' ? a * daysYear : period === 'week' ? a * w : period === 'month' ? a * 12 : a;
    return { hour: year / hoursYear, day: year / daysYear, week: year / w, month: year / 12, year: year, hoursYear: hoursYear, daysYear: daysYear };
  };

  /* ---------- take-home pay (US, tax year 2026) ---------- */
  // Federal income tax on (salary − pre-tax contributions − standard deduction), Social Security 6.2% up to the wage base, Medicare
  // 1.45% plus 0.9% above the threshold. Sources: IRS Rev. Proc. 2025-32 (brackets, standard deduction), SSA contribution and benefit
  // base for 2026 ($184,500). State and local income tax are not included.
  T.TAX2026 = {
    std: { single: 16100, joint: 32200 },
    brackets: { single: [[12400, 0.10], [50400, 0.12], [105700, 0.22], [201775, 0.24], [256225, 0.32], [640600, 0.35], [Infinity, 0.37]],
                joint: [[24800, 0.10], [100800, 0.12], [211400, 0.22], [403550, 0.24], [512450, 0.32], [768700, 0.35], [Infinity, 0.37]] },
    ssBase: 184500, ss: 0.062, med: 0.0145, addMed: 0.009, addMedAt: { single: 200000, joint: 250000 }
  };
  T.takeHome = function (salary, status, pretax) {
    var g = num(salary), k = clean(pretax) === '' ? 0 : num(pretax), X = T.TAX2026, st = status === 'joint' ? 'joint' : 'single';
    if (!(g > 0) || g > 1e8 || !(k >= 0) || k > g) return null;
    var taxable = Math.max(0, g - k - X.std[st]), fed = 0, lo = 0, marg = 0;
    X.brackets[st].forEach(function (b) { if (taxable > lo) { fed += (Math.min(taxable, b[0]) - lo) * b[1]; marg = b[1]; } lo = b[0]; });
    var ss = Math.min(g, X.ssBase) * X.ss, med = g * X.med + Math.max(0, g - X.addMedAt[st]) * X.addMed, net = g - k - fed - ss - med;
    return { gross: g, pretax: k, taxable: taxable, fed: fed, ss: ss, med: med, net: net, eff: (fed + ss + med) / g, marg: marg };
  };

  /* ---------- state income tax and state payroll deductions: S is one state from the page's data (state_tax.py) ---------- */
  T.stateTax = function (S, salary, status, pretax) {
    var g = num(salary), k = clean(pretax) === '' ? 0 : num(pretax), st = status === 'joint' ? 'joint' : 'single', f = S[st === 'joint' ? 'j' : 's'];
    if (!(g > 0) || g > 1e8 || !(k >= 0) || k > g) return null;
    var wages = S.pt ? g : g - k, ex = S.exMax && wages > S.exMax[st] ? 0 : f.e, std = f.d, credit = f.c, ded = 0, b = f.b;
    var upTo = function (list) { return list.filter(function (x) { return x[0] == null || wages <= x[0]; })[0][1]; };
    var sched = function (x) { var t = 0, lo = 0; b.forEach(function (r) { var hi = r[0] == null ? Infinity : r[0]; if (x > lo) t += (Math.min(x, hi) - lo) * r[1]; lo = hi; }); return t; };
    if (S.xs) ex = upTo(S.xs) * (st === 'joint' ? 2 : 1);                                  // an exemption that depends on income
    if (S.xb) ex = upTo(S.xb[st]);
    if (S.sp) std = Math.max(0, std - S.sp[st][1] * Math.max(0, wages - S.sp[st][0]));     // a deduction or credit that shrinks with income
    if (S.ss) std = Math.max(S.ss[st][3], std - S.ss[st][2] * Math.ceil(Math.max(0, wages - S.ss[st][0]) / S.ss[st][1]));
    if (S.cp) credit = Math.max(0, credit - S.cp[st][1] * Math.max(0, wages - S.cp[st][0]));
    if (S.cm && wages > S.cm[st]) credit = 0;
    if (S.fd) {                                                                             // part of the federal tax is deductible
      var cap = S.fd.cap_steps ? upTo(S.fd.cap_steps[st]) : S.fd.cap ? S.fd.cap[st] : null;
      ded = upTo(S.fd.steps) * T.takeHome(g, st, k).fed; if (cap != null) ded = Math.min(cap, ded);
    }
    var taxable = S.base === 'fed' ? Math.max(0, g - k - T.TAX2026.std[st]) : Math.max(0, wages - std - ex - ded), tax = sched(taxable);
    if (S.ao && taxable > S.ao[0]) tax += S.ao[1];
    if (S.sa && taxable > 0) S.sa[st].forEach(function (r) { if (wages > r[0]) tax += Math.min(r[3], r[2] * Math.ceil((wages - r[0]) / r[1])); });   // Connecticut: added by wage band
    if (S.rc && wages > S.rc.from_income) {                                                // New York takes back the lower rates above $107,650
      var first = S.rc[st], kk = first;
      for (var i = 0; i < b.length; i++) if (b[i][0] == null || taxable <= b[i][0]) { kk = Math.max(first, i); break; }
      if (wages > S.rc.flat_over) tax = taxable * b[b.length - 1][1];
      else {
        var low = b[kk - 1][0], base = kk === first ? 0 : low * b[kk - 1][1] - sched(low), start = kk === first ? S.rc.from_income : low;
        tax = tax + base + (taxable * b[kk][1] - tax - base) * Math.min(1, (wages - start) / 50000);
      }
    }
    tax = Math.max(0, tax - credit);
    if (S.cs) tax *= 1 - upTo(S.cs[st]);                                                   // Connecticut's personal tax credit: a share of the tax
    var local = S.lr ? taxable * S.lr[0] : 0;
    var pay = (S.pay || []).map(function (p) { var a = p[1] * (p[2] == null ? g : Math.min(g, p[2])); return { name: p[0], amount: p[3] == null ? a : Math.min(a, p[3]) }; });
    var payTotal = pay.reduce(function (t, x) { return t + x.amount; }, 0);
    return { taxable: taxable, tax: tax, local: local, localName: S.lr ? S.lr[1] : '', pay: pay, payTotal: payTotal, total: tax + local + payTotal };
  };

  /* ---------- pay raise ---------- */
  // o.by says which figure the visitor typed last: 'pct', 'amount' or 'next' (the new salary); the other two follow from it.
  T.raise = function (o) {
    var cur = num(o.current); if (!(cur > 0)) return null;
    var pct, amt, next;
    if (o.by === 'amount') { amt = num(o.amount); if (isNaN(amt)) return null; next = cur + amt; pct = amt / cur * 100; }
    else if (o.by === 'next') { next = num(o.next); if (isNaN(next)) return null; amt = next - cur; pct = amt / cur * 100; }
    else { pct = num(o.pct); if (isNaN(pct)) return null; amt = cur * pct / 100; next = cur + amt; }
    if (next < 0) return null;
    var per = num(o.periods); if (!(per > 0)) per = 12;
    var r = { current: cur, pct: pct, amount: amt, next: next, periods: per, payBefore: cur / per, payAfter: next / per, payDiff: amt / per, monthDiff: amt / 12 };
    var inf = num(o.inflation);
    if (!isNaN(inf) && inf > -100) {            // what the new salary buys in old money
      r.inflation = inf;
      r.realPct = ((1 + pct / 100) / (1 + inf / 100) - 1) * 100;
      r.realAmount = next / (1 + inf / 100) - cur;
    }
    return r;
  };

  /* ---------- job offers ---------- */
  // Yearly value = base + bonus + equity vesting per year + retirement match + other benefits − commute cost.
  // 260 working days (52 × 5) minus paid days off; commute is paid on the weeks actually worked.
  T.offer = function (o) {
    var base = pos(o.base), b = String(o.bonus == null ? '' : o.bonus);
    var bonus = /%\s*$/.test(b) ? base * pos(b) / 100 : pos(b);
    var equity = pos(o.equity), sign = pos(o.signon), other = pos(o.other);
    var match = base * Math.min(pos(o.match), 100) / 100;
    var pto = Math.min(pos(o.pto), 260), workDays = 260 - pto;
    var commute = Math.min(pos(o.cdays), 5) * pos(o.ccost) * workDays / 5;
    var yearly = base + bonus + equity + match + other - commute;
    return { name: clean(o.name), base: base, bonus: bonus, equity: equity, match: match, other: other, commute: commute, signon: sign, pto: pto, workDays: workDays,
      yearly: yearly, first: yearly + sign, perDay: workDays > 0 ? yearly / workDays : 0, filled: base > 0 || bonus > 0 || equity > 0 || other > 0 };
  };
  T.compareOffers = function (list) {
    var offers = list.map(T.offer), best = -1, bestFirst = -1, bestDay = -1;
    offers.forEach(function (o, i) {
      if (!o.filled) return;
      if (best < 0 || o.yearly > offers[best].yearly) best = i;
      if (bestFirst < 0 || o.first > offers[bestFirst].first) bestFirst = i;
      if (bestDay < 0 || o.perDay > offers[bestDay].perDay) bestDay = i;
    });
    var filled = offers.filter(function (o) { return o.filled; });
    var second = null;
    filled.forEach(function (o) { if (o !== offers[best] && (!second || o.yearly > second.yearly)) second = o; });
    return { offers: offers, best: best, bestFirst: bestFirst, bestDay: bestDay, count: filled.length,
      lead: second ? offers[best].yearly - second.yearly : 0, leadPct: second && second.yearly > 0 ? (offers[best].yearly - second.yearly) / second.yearly * 100 : null, second: second };
  };

  /* ---------- stock options ---------- */
  // Vesting with a cliff: nothing before the cliff, then a straight line by whole months (rounded down) until the end.
  T.vested = function (n, months, total, cliff) {
    n = Math.max(0, n);
    if (!(total > 0)) return n;
    months = Math.max(0, months);
    if (months < (cliff || 0)) return 0;
    if (months >= total) return n;
    return Math.floor(n * Math.floor(months) / total);
  };
  // Each future round that sells a fraction d of the company leaves old holders with (1 − d) of their stake.
  // Exit price per share = today's price × exit multiple × (1 − d)^rounds. Value = options × max(0, exit price − strike).
  T.equity = function (o) {
    var n = pos(o.options), strike = pos(o.strike), fd = pos(o.fdShares), val = pos(o.valuation), price = pos(o.price);
    if (o.mode === 'valuation') price = fd > 0 && val > 0 ? val / fd : 0;
    else val = fd > 0 && price > 0 ? price * fd : 0;
    if (!(n > 0) || !(price > 0)) return null;
    var rounds = Math.min(Math.floor(pos(o.rounds)), 20), dil = Math.min(pos(o.dilution), 99) / 100;
    var retained = Math.pow(1 - dil, rounds), spread = Math.max(0, price - strike), own = fd > 0 && n <= fd ? n / fd : null;
    var vestMonths = pos(o.vestYears) * 12, monthsIn = num(o.monthsIn), vest = null;
    if (!isNaN(monthsIn) && monthsIn >= 0) {
      var vn = T.vested(n, monthsIn, vestMonths, pos(o.cliffMonths));
      vest = { options: vn, value: vn * spread, cost: vn * strike, pct: vn / n * 100 };
    }
    var scenarios = (o.multiples || []).map(num).filter(function (m) { return m >= 0; }).map(function (m) {
      var p = price * m * retained;
      return { multiple: m, exitValuation: val > 0 ? val * m : null, price: p, gross: n * p, net: n * Math.max(0, p - strike), ownership: own == null ? null : own * retained };
    });
    return { options: n, strike: strike, price: price, valuation: val || null, ownership: own, retained: retained, rounds: rounds, spread: spread, paper: n * spread, cost: n * strike,
      vest: vest, scenarios: scenarios, breakEven: retained > 0 ? strike / (price * retained) : null, perYear: vestMonths > 0 ? n * spread / (vestMonths / 12) : null };
  };

  /* ---------- time zones ---------- */
  // Minutes east of UTC for an IANA zone at a given moment, read from the browser's own time zone database.
  T.tzOffset = function (tz, date) {
    var d = date || new Date(), p = {};
    new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric', second: 'numeric' })
      .formatToParts(d).forEach(function (x) { p[x.type] = x.value; });
    return Math.round((Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour % 24, +p.minute, +p.second) - d.getTime()) / 60000);
  };
  // A working day given in local minutes (end before start = overnight shift) as one or two stretches of the UTC day.
  T.dayIntervals = function (start, end, off) {
    if (!(isFinite(start) && isFinite(end) && isFinite(off))) return [];
    if (end - start >= 1440) return [[0, 1440]];
    var len = mod(end - start, 1440);
    if (!len) return [];
    var a = mod(start - off, 1440), b = a + len;
    return b <= 1440 ? [[a, b]] : [[a, 1440], [0, b - 1440]];
  };
  T.intersect = function (A, B) {
    var out = [];
    A.forEach(function (a) { B.forEach(function (b) { var lo = Math.max(a[0], b[0]), hi = Math.min(a[1], b[1]); if (lo < hi) out.push([lo, hi]); }); });
    return out.sort(function (x, y) { return x[0] - y[0]; });
  };
  // people: [{start, end, off}] in minutes. Returns the shared time in UTC minutes; `blocks` joins a stretch that runs through midnight UTC.
  T.overlap = function (people) {
    var cur = [[0, 1440]];
    people.forEach(function (p) { cur = T.intersect(cur, T.dayIntervals(p.start, p.end, p.off)); });
    var minutes = cur.reduce(function (s, x) { return s + x[1] - x[0]; }, 0);
    var blocks = cur.map(function (x) { return { start: x[0], len: x[1] - x[0] }; });
    if (blocks.length > 1 && cur[0][0] === 0 && cur[cur.length - 1][1] === 1440) { var last = blocks.pop(); blocks[0] = { start: last.start, len: last.len + blocks[0].len }; }
    return { utc: cur, minutes: minutes, blocks: blocks };
  };
  // UTC stretches moved into a zone's local day (split again where they pass local midnight): used to draw the 24-hour bar.
  T.shift = function (ints, off) {
    var out = [];
    ints.forEach(function (x) {
      var a = mod(x[0] + off, 1440), b = a + (x[1] - x[0]);
      if (b <= 1440) out.push([a, b]); else { out.push([a, 1440]); out.push([0, b - 1440]); }
    });
    return out.sort(function (x, y) { return x[0] - y[0]; });
  };
  T.hm = function (m, h12) {
    m = mod(Math.round(m), 1440);
    var h = Math.floor(m / 60), mm = m % 60, z = (mm < 10 ? '0' : '') + mm;
    if (!h12) return (h < 10 ? '0' : '') + h + ':' + z;
    return (h % 12 || 12) + (mm ? ':' + z : '') + (h < 12 ? ' am' : ' pm');
  };
  T.dur = function (m) {
    m = Math.round(m); var h = Math.floor(m / 60), mm = m % 60;
    return h && mm ? h + ' h ' + mm + ' min' : h ? h + (h === 1 ? ' hour' : ' hours') : mm + ' min';
  };
  T.utcLabel = function (off) {
    var a = Math.abs(off), h = Math.floor(a / 60), m = a % 60;
    return 'UTC' + (off < 0 ? '−' : '+') + h + (m ? ':' + (m < 10 ? '0' : '') + m : '');
  };

  /* ---------- text helpers shared by the resume and job description checkers ---------- */
  var STOP = {};
  ('a about above across after again against all also am an and any are as at be because been before being below between both but by can could did do does doing don doesn ' +
   'down during each either else ever every few for from further get got had has have having he her here hers him his how i if in into is isn it its just may me might more most ' +
   'much must my no nor not of off on once only or other our ours out over own per same she should so some such than that the their theirs them then there these they this those ' +
   'through to too under until up upon us very via was we were what when where which while who whom why will with within without would won you your yours ' +
   // words that almost every job posting uses: they say nothing about a particular role
   'ability able applicant applicants apply based benefits best candidate candidates company day days environment equal employer employment etc experience experienced fast good ' +
   'great help helping high highly ideal ideally include includes including job join key knowledge level like looking make making need needs new opportunity opportunities part ' +
   'people plus position preferred proven qualifications related relevant required requirement requirements responsibilities responsible role roles skill skills strong team teams ' +
   'time understanding use using well work working world year years').split(' ').forEach(function (w) { STOP[w] = 1; });

  // Light stemming so that "manage", "managed" and "managing" count as one word. Not linguistics, just enough for matching.
  function stem(w) {
    w = w.replace(/[-.]/g, '');
    if (!/^[a-z]+$/.test(w)) return w;
    if (w.length > 3) {
      if (/ies$/.test(w)) w = w.slice(0, -3) + 'y';
      else if (/sses$/.test(w)) w = w.slice(0, -2);
      else if (/[^s]s$/.test(w) && !/(us|sis)$/.test(w)) w = w.slice(0, -1);
    }
    if (w.length > 5) {
      var cut = /ing$/.test(w) ? 3 : /ed$/.test(w) ? 2 : 0;
      if (cut) { w = w.slice(0, -cut); if (/([^aeiouylsz])\1$/.test(w)) w = w.slice(0, -1); }
    }
    if (w.length > 4 && /e$/.test(w)) w = w.slice(0, -1);
    return w;
  }
  Object.keys(STOP).forEach(function (w) { STOP[stem(w)] = 1; });
  function segments(text) {
    return String(text || '').toLowerCase().replace(/([a-z])[’'][a-z]*/g, '$1').replace(/\bend to end\b/g, 'end-to-end')
      .split(/[\n\r]+|[;:!?()\[\]{}•·|,"“”‘’'/]+|\.(?=\s|$)|\s[-–—]+\s/)
      .map(function (s) { return s.match(/[a-z0-9][a-z0-9+#.\-]*[a-z0-9+#]|[a-z0-9]/g) || []; })
      .filter(function (a) { return a.length; });
  }
  function wordCount(text) { return (String(text || '').match(/[A-Za-z0-9À-ɏ][A-Za-z0-9À-ɏ'’+#.\-]*/g) || []).length; }
  // Counts of single words and of neighbouring word pairs, keyed by stem; remembers the spelling seen most often.
  function grams(text) {
    var uni = {}, bi = {}, order = 0;
    function add(map, k, surface) { var x = map[k] || (map[k] = { n: 0, forms: {}, at: order++ }); x.n++; x.forms[surface] = (x.forms[surface] || 0) + 1; }
    segments(text).forEach(function (seg) {
      var prev = null;
      seg.forEach(function (t) {
        var k = stem(t);
        if (/^[0-9.+\-]+$/.test(t) || STOP[t] || STOP[k] || k.length < 2) { prev = null; return; }
        add(uni, k, t);
        if (prev) add(bi, prev.k + ' ' + k, prev.t + ' ' + t);
        prev = { k: k, t: t };
      });
    });
    return { uni: uni, bi: bi };
  }
  function topForm(x) { return Object.keys(x.forms).sort(function (a, b) { return x.forms[b] - x.forms[a] || a.length - b.length; })[0]; }
  T.stem = stem; T.wordCount = wordCount;

  /* ---------- resume vs job description ---------- */
  T.compilePats = function (list) {       // [[name, regexSource], …] from /data/skills.json -> [[name, RegExp], …]
    var out = [];
    (list || []).forEach(function (p) { try { out.push([p[0], new RegExp(p[1], 'i')]); } catch (e) {} });
    return out;
  };
  T.findSkills = function (text, pats) { return pats.filter(function (p) { return p[1].test(text); }).map(function (p) { return p[0]; }); };
  // Words and two-word phrases the posting repeats (twice or more), minus anything already covered by the skills list.
  T.keyTerms = function (text, pats, limit) {
    var g = grams(text), out = [], used = {};
    Object.keys(g.bi).forEach(function (k) {
      var x = g.bi[k]; if (x.n < 2) return;
      out.push({ key: k, term: topForm(x), n: x.n, at: x.at });
      k.split(' ').forEach(function (p) { used[p] = (used[p] || 0) + x.n; });
    });
    Object.keys(g.uni).forEach(function (k) {
      var x = g.uni[k], n = x.n - (used[k] || 0);
      if (n >= 2) out.push({ key: k, term: topForm(x), n: n, at: x.at });
    });
    out = out.filter(function (t) { return !(pats || []).some(function (p) { return p[1].test(t.term) || p[1].test(' ' + t.term + ' '); }); });
    out.sort(function (a, b) { return b.n - a.n || a.at - b.at; });
    return out.slice(0, limit || 20);
  };
  /* The skills a resume lists under "Skills", as written there. One of them counts as the resume's even where its pattern asks for words around
     it ("advanced Excel"). Until 24 Dec 2026 only the resume builder did this, so it said 42% where the match checker said 38 for one resume and job. */
  T.listedSkills = function (resume) {
    var out = {};
    String(resume || '').replace(/(?:^|\n)[ \t]*(?:[A-Za-z&\/]+ ){0,3}skills[ \t]*(?::[ \t]*\n?|\n)((?:[^\n]*\S[^\n]*(?:\n|$))+)/gi, function (_, block) {
      block.split(/[\n,;•·|]+/).forEach(function (x) { x = x.replace(/^[\s*–-]+|[\s.]+$/g, '').toLowerCase(); if (x && x.length < 50) out[x] = 1; });
      return '';
    });
    return out;
  };
  /* The skills line with the ones a posting names in front, each group in the order it was written (25 Dec 2026): the resume builder offers it
     beside the comparison. A skill counts when the skills list finds the same one in both, or when the posting has it word for word; one the
     list knows and did not find there ("Excel" needs more than the word) when it stands in an enumeration, written the same: "Excel, SQL".
     null when there is nothing to move, or when the line has groups of its own ("Languages: Python, Go"), which a new order would break up. */
  T.askedFirst = function (skills, jd, pats) {
    var list = String(skills || '').split(/,(?!\d{3}\b)/).map(function (s) { return s.trim(); }).filter(Boolean), asked = [], rest = [], names = T.findSkills(jd, pats || []);
    if (list.length < 4 || /[:;\n]/.test(String(skills || '').trim()) || !jd) return null;
    if (list.some(function (x) { return x.split('(').length !== x.split(')').length; })) return null;           // "Cloud (Azure, AWS)" is one entry: a new order would tear it
    var words = ' ' + String(jd).toLowerCase().replace(/[^a-z0-9+#]+/g, ' ') + ' ';
    var known = function (x) { return (pats || []).some(function (p) { return p[0].toLowerCase() === x.toLowerCase(); }) || T.findSkills(x, pats || []).length; };   // ".NET" is not the "net" of "net pay"
    var safe = function (x) { return x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }, beside = names.filter(function (n) { return jd.indexOf(n) >= 0; }).map(safe).join('|');
    var listed = function (x) {
      var r = safe(x);
      if (beside && new RegExp('(?:^|[^A-Za-z0-9.+#])(?:' + r + '\\s+(?:and|or|&)\\s+(?:' + beside + ')|(?:' + beside + ')\\s+(?:and|or|&)\\s+' + r + ')(?![A-Za-z0-9+#])').test(jd)) return true;      // "SQL and Excel"
      return new RegExp('(?:^|[^A-Za-z0-9.+#])' + r + '(?=\\s*[,;/)|•·])|[,;/(|•·]\\s*' + r + '(?![A-Za-z0-9+#])').test(jd);
    };
    list.forEach(function (x) {
      var k = x.toLowerCase().replace(/[^a-z0-9+#]+/g, ' ').trim();
      (names.some(function (n) { return n.toLowerCase() === x.toLowerCase(); }) || T.findSkills(x, pats || []).some(function (n) { return names.indexOf(n) >= 0; })
        || (known(x) ? listed(x) : k.length > 2 && words.indexOf(' ' + k + ' ') >= 0) ? asked : rest).push(x);
    });
    var to = asked.concat(rest).join(', ');
    return !asked.length || !rest.length || to === list.join(', ') ? null : { asked: asked, rest: rest, line: to };
  };
  /* A resume of the builder (hrn_resume) as text, its hidden sections left out: what the builder's own check reads (asText in resume.js) */
  T.resumeText = function (d) {
    d = d || {};
    var cat = function (a, s) { return a.filter(Boolean).join(s); }, list = function (k) { return (Array.isArray(d[k]) ? d[k] : []).filter(function (x) { return x && typeof x === 'object'; }); };
    var line = function (k, f) { return list(k).map(function (x) { return cat(f.map(function (n) { return x[n]; }), ', '); }); };
    var job = function (k, f) { return list(k).map(function (x) { return cat([cat([cat(f.map(function (n) { return x[n]; }), ', '), x.dates], ' | '), String(x.text || '').trim()], '\n'); }); };
    var out = [cat([d.name, d.title, cat([d.email, d.phone, d.place, d.links], ' · ')], '\n')];
    [['summary', 'Summary', [d.summary]], ['skills', 'Skills', [d.skills]], ['exp', 'Experience', job('exp', ['role', 'org'])], ['proj', 'Projects', job('proj', ['name', 'link'])], ['edu', 'Education', line('edu', ['what', 'org', 'dates'])],
      ['cert', 'Certifications', line('cert', ['name', 'org', 'date'])], ['lang', 'Languages', line('lang', ['name', 'level'])], ['vol', 'Volunteering', job('vol', ['role', 'org'])], ['award', 'Awards', line('award', ['name', 'org', 'date'])],
      ['course', 'Courses', line('course', ['name', 'org', 'date'])], ['pub', 'Publications', line('pub', ['name', 'org', 'date'])], ['interests', 'Interests', [d.interests]]].forEach(function (s) {
      var L = s[2].filter(Boolean);
      if (L.length && !(Array.isArray(d.hide) && d.hide.indexOf(s[0]) >= 0)) out.push(s[1] + '\n' + L.join('\n'));
    });
    return cat(out, '\n\n');
  };
  // lics (T.licPats) is optional: with it the licenses the posting asks for count beside the skills and come back as .lic
  T.matchResume = function (resume, jd, pats, title, lics) {
    pats = pats || [];
    var rw = wordCount(resume), jw = wordCount(jd);
    if (rw < 30 || jw < 30) return { error: rw < 30 ? 'resume' : 'jd', resumeWords: rw, jdWords: jw };
    var jdSkills = T.findSkills(jd, pats), cvSkills = T.findSkills(resume, pats), listed = T.listedSkills(resume);
    jdSkills.forEach(function (s) { if (cvSkills.indexOf(s) < 0 && listed[String(s).toLowerCase()]) cvSkills.push(s); });
    var lic = lics && lics.length ? T.licenseGap(resume, jd, lics) : null, licHave = lic ? lic.have.length : 0, licAll = lic ? licHave + lic.lack.length : 0;
    if (lic) {                                                                        // a license is read once, among the licenses, also one the posting says it does not ask for
      var free = T.findSkills(lic.rest, pats);
      jdSkills = jdSkills.filter(function (s) { return free.indexOf(s) >= 0 && !(LIC_SKILL[s] || [s]).some(function (n) { return lic.seen.indexOf(n) >= 0; }); });
    }
    var matched = jdSkills.filter(function (s) { return cvSkills.indexOf(s) >= 0; }), missing = jdSkills.filter(function (s) { return cvSkills.indexOf(s) < 0; });
    var rg = grams(resume), has = {};
    Object.keys(rg.uni).forEach(function (k) { has[k] = 1; });
    Object.keys(rg.bi).forEach(function (k) { has[k.replace(' ', '')] = 1; });
    var terms = T.keyTerms(jd, pats, 20).filter(function (t) { return !licAll || !/^(?:certif|licen[sc])\w*$/i.test(t.term); }), wAll = 0, wHit = 0;
    terms.forEach(function (t) {
      var parts = t.key.split(' ');
      t.found = parts.length > 1 ? !!((has[parts[0]] && has[parts[1]]) || has[parts.join('')]) : !!has[t.key];
      var w = Math.min(t.n, 5); wAll += w; if (t.found) wHit += w;
    });
    var sPart = jdSkills.length + licAll ? (matched.length + licHave) / (jdSkills.length + licAll) : null, tPart = wAll ? wHit / wAll : null;
    var score = sPart != null && tPart != null ? 0.6 * sPart + 0.4 * tPart : sPart != null ? sPart : tPart;
    if (!jdSkills.length && tPart == null) return { error: 'thin', resumeWords: rw, jdWords: jw, lic: lic };         // one license alone is no comparison
    score = Math.round(score * 100);
    var asked = lic ? lic.lack.filter(function (x) { return x.must; }).map(function (x) { return x.names.length > 3 ? 'one of ' + x.names.join(', ') : x.names.join(' or '); }) : [];
    var fixes = [], missTerms = terms.filter(function (t) { return !t.found; });
    if (asked.length) fixes.push({ t: 'Name the ' + (asked.length === 1 ? 'license or certificate' : 'licenses and certificates') + ' the posting asks for, if you hold ' + (asked.length === 1 ? 'it' : 'them'), d: 'Not found in your resume: ' + asked.slice(0, 6).join('; ') + (asked.length > 6 ? '; and ' + (asked.length - 6) + ' more' : '') +
      '. Write each as your certificate does, with who issued it and the year; a license also with its state.' });
    if (missing.length) fixes.push({ t: 'Name the missing skills, if you have them', d: 'The posting asks for ' + andList(missing.slice(0, 8)) + (missing.length > 8 ? ' and ' + (missing.length - 8) + ' more' : '') +
      ', and your resume never mentions ' + (missing.length === 1 ? 'it' : 'them') + '. If you have used ' + (missing.length === 1 ? 'it' : 'any of them') + ', write the exact word in your skills line and in the job where you used it. If you have not, leave it out.' });
    if (missTerms.length) fixes.push({ t: 'Use the posting’s own words', d: 'These terms are repeated in the posting and absent from your resume: ' + missTerms.slice(0, 6).map(function (t) { return '“' + t.term + '”'; }).join(', ') +
      '. Where they describe work you really did, say it in the same words.' });
    var ttl = clean(title);
    if (ttl) {
      var lack = [];
      segments(ttl).forEach(function (seg) { seg.forEach(function (t) { var k = stem(t); if (!STOP[t] && !STOP[k] && k.length > 1 && !has[k] && lack.indexOf(t) < 0) lack.push(t); }); });
      if (lack.length) fixes.push({ t: 'Echo the job title', d: 'The title “' + ttl + '” is not in your resume (missing: ' + lack.join(', ') + '). If it describes your work honestly, use the same title in your headline or summary.' });
    }
    var figures = (String(resume).match(/[$€£]\s?\d[\d,.]*\s?[kmb]?\b|\d[\d,.]*\s?(?:%|percent\b|[xkm]\b)|\b\d{1,3}(?:,\d{3})+\b|\b\d+\+?\s(?:users|customers|clients|people|engineers|developers|members|reports|projects|services|teams|countries|requests|transactions|hours|days|weeks|ms|seconds|minutes)\b/gi) || []).length;
    if (figures < 3) fixes.push({ t: 'Put numbers on your results', d: 'We found ' + (figures ? 'only ' + figures : 'no') + ' measurable result' + (figures === 1 ? '' : 's') + ' in your resume (percentages, money, counts). Say how much faster, how many users, how large the budget or the team.' });
    if (rw < 200) fixes.push({ t: 'Your resume text is short', d: 'It has ' + rw + ' words. Check that the whole text was pasted, or describe each job in more detail: what you built, with what, and what changed.' });
    else if (rw > 1200) fixes.push({ t: 'Your resume text is long', d: 'It has ' + fmt(rw) + ' words, more than two pages in most layouts. Cut older roles down to a line each and keep the detail for work that matches this posting.' });
    if (!fixes.length) fixes.push({ t: 'Nothing important is missing', d: 'Every skill and repeated term we found in the posting is in your resume. Spend the remaining time on the first lines of the page: that is what gets read.', ok: true });
    return { score: score, label: score >= 75 ? 'Strong match' : score >= 50 ? 'Partial match' : 'Weak match', matched: matched, missing: missing, jdSkills: jdSkills.length, lic: lic, licAll: licAll, licHave: licHave,
      terms: terms, termsFound: terms.length - missTerms.length, fixes: fixes, resumeWords: rw, jdWords: jw, figures: figures };
  };

  /* ---------- licenses and certificates (25 Dec 2026) ----------
     A nurse's posting asks for BLS, ACLS and a state license; the comparison named only skills. The words are those of /certifications/ (licenses.py,
     data/licenses.json), the reading of "required" and "preferred" is the one its counts were made with. */
  T.licPats = function (list) {
    return (list || []).map(function (x) {
      try {
        var bare = x[0].replace(/\(.*?\)/g, '').split(/ or |, /).map(function (w) { return w.trim(); }).filter(function (w) { return /^\S+$/.test(w) && (/[A-Z].*[A-Z]/.test(w) || /[A-Z].*\+$/.test(w)); });
        return { name: x[0], full: x[1], rx: new RegExp(x[2]), bare: bare, write: x[3] || x[0], also: x[4] ? new RegExp(x[4], 'i') : null };
      } catch (e) { return null; }                                                     // a browser without lookbehind reads two of them less
    }).filter(Boolean);
  };
  var LIC_HSOFT = /\b(?:not (?:required|necessary)|valued but|prefer\w*|desir\w+|nice[- ]to[- ]haves?|bonus|plus(?:es)?|optional|additional|stand out|set you apart)\b/i,
    LIC_HHARD = /\b(?:qualifications?|requirements?|required|minimum|basic|must|need|bring|looking for|education|experience|licens\w+|certif\w+|benefits?|offer|responsibilities|duties)\b/i,
    // a heading without a colon; a short item of a list ("Master's degree preferred", "Experience with SQL") is none
    LIC_HS = /^(?:(?:(?:strongly |highly )?(?:preferred|desired|desirable|additional|optional|bonus|other|nice|good))\b(?: (?:but not required|to have|qualifications?|skills?|requirements?|experience|education|knowledge|certifications?|licen[sc]es?|licensure|credentials|points|attributes|abilities|characteristics|candidates?|additional|desired|and|&|\/|or))*|(?:skills|qualifications?|experience|education|certifications?)(?: (?:and|&) \w+)? \(?(?:preferred|desired|a plus)\)?|nice[- ]to[- ]haves?\b.*|(?:(?:will|would) be |considered )?(?:an? )?(?:(?:strong|big|huge|definite) )?plus(?:es)?\b.{0,20}|.*\b(?:stand out|set you apart)\b.*)$/i,
    LIC_HH = /^(?:(?:the |your |our |job |position |minimum |basic |required |key |essential |general |core |primary |main |must[- ]have |competitive )*(?:qualifications?|requirements?|skills|education|experience|knowledge|responsibilities|duties|benefits|licen[sc]es?|licensure|certifications?|perks)(?: ?(?:and|&|\/|,) ?(?:\w+ )?(?:qualifications?|requirements?|skills|education|experience|knowledge|abilities|training|responsibilities|duties|benefits|licen[sc]es?|licensure|certifications?|perks))*(?: required| requirements?)?|what (?:you|we)\b.*|who you are|you (?:have|bring|are)|about \w+.*|must[- ]haves?|how you.*|why .*)$/i,
    LIC_NOT = /\b(?:we (?:offer|provide|pay)|reimburse|tuition|paid (?:training|certif)|opportunit\w+ to (?:earn|obtain)|will (?:train|help you)|benefits)\b/i,
    LIC_TALK = /company[- ](?:paid|funded|sponsored)|reimburse|we(?:'ll| will)? (?:match|pay|cover|sponsor|help)|(?:paid|free|sponsored) (?:\w+ ){0,2}(?:training|certif|exam)|opportunit\w+ to (?:earn|obtain|become)|rating with the better|pathways? (?:to|into)/i,
    LIC_BY = /\b(?:supervis\w*|guidance|designed|developed|created|written|prescribed|direction|directed|led|overseen|mentor\w*|report(?:s|ing)?|team of|alongside|collaborat\w+|partner\w*|work(?:s|ing)? (?:closely )?with|support(?:s|ing)? (?:the|an?|our|your|other)|assist(?:s|ing)?|consult\w*|delegated|support from|access to|our|oversee\w*|hire|manag\w+|train(?:s|ing)?|schedul\w+)\b[^.;•]{0,45}$/i,
    LIC_HAS = /certif|licen[sc]|credential|registr|requir|prefer|\bcurrent\b|\bactive\b|\bvalid\b|\bmust\b|qualif|hold/i,
    LIC_SUCH = /\b(?:such as|e\.?g\.?|for example|(?:one|two)(?: or more)? of the following|any of|including|huge plus|like)\b[^.;]{0,90}$/i,
    // a heading that names only a subject: right under "Preferred qualifications" it leaves what follows preferred
    LIC_TOPIC = /^(?:professional |relevant )?(?:certifications?|licen[sc]es?|licensure|credentials|education|experience|skills|knowledge|training)(?: ?(?:and|&|\/|,) ?(?:\w+ )?(?:certifications?|licen[sc]es?|licensure|credentials|education|experience|skills|knowledge|training))*\s*:?$/i,
    // the words that say how much a posting wants something, the denials first: "no X is required", "not required", "required", "a plus"
    LIC_Q = /\bdo(?:es)?(?:n['’]t| not) (?:need|require)\b|\bno (?:[^\s,.;:]+ ){0,4}(?:(?:is|are) )?(?:required|needed|necessary|mandatory)\b|(?:\bnot|n['’]t|\bnever) (?:\w+ )?(?:required|needed|necessary|mandatory|a (?:must|requirement))\b|\bmust be (?:obtained|current|maintained|valid|active|completed|earned|held|renewed)\b|\bmust(?:[- ]have| (?:have|possess|hold|be|obtain|maintain))\b|\b(?:required|requires|mandatory|a must)\b|\bprefer\w*|\b(?:an?|big|huge|strong|definite|real|major|added|considered) plus(?:es)?\b|\bplus(?=\s*(?:$|[).,!]))|\bnice[- ]to[- ]haves?\b|\bdesir(?:ed|able)\b|\b(?:optional|helpful|an asset|advantageous|ideally|bonus)\b|\ban? (?:\w+ )?advantage\b/gi,
    // in a resume: "Assisted a CPA with tax returns" is not a CPA's line ("Tax manager, CPA" is)
    LIC_THEIRS = /\b(?:assist(?:ed|ing|s)?|support(?:ed|ing|s)?|report(?:ed|ing|s)? to|supervis(?:ed|ing|es|ion)|oversaw|guidance of|direction of|work(?:ed|ing|s)? (?:closely )?(?:with|alongside|under)|alongside|(?:collaborat|partner)\w* with|hired|train(?:ed|ing|s)?(?! (?:as|to))|manag(?:ed|ing|es)|schedul(?:ed|ing|es))\b[^.;•,]{0,45}$/i,
    // "PMP certification in progress", "BLS expired 2022", "studying for the CPA exam": not held today
    LIC_SOON = /\b(?:pursuing|stud(?:ying|ies) for|working towards?|preparing for|eligible for|enrolled in|seeking|expired|lapsed)\b[^.;•|,]{0,30}$/i,
    LIC_STALE = /^(?:[^,;|•.]{0,40}|\)?\s*[,–—-]\s*\(?(?:[lL]evel (?:I{1,3}|\d) )?|\)?, ?(?:AHA|ARC|PMI|HSI|[A-Z][a-z]+(?: [A-Z&][a-z]*){0,4}),? ?(?:\d{4})?[ ,–(-]{0,3})\b(?:[iI]n [pP]rogress|[eE]xpired|[lL]apsed|[cC]andidate|[eE]xpected|[aA]nticipated|[pP]ending|[iI]nactive|[nN]ot yet)\b/,
    // one short name, two credentials: a bare "CMA" counts for the one its line and its resume speak of
    LIC_TWIN = { 'Certified Medical Assistant': [/management accountant|\bIMA\b|\bC[PF]A\b/i, /medical|clinic|patient/i], 'CMA (accounting)': [/medical|AAMA|clinic/i, /account|financ|audit|controller/i], 'RN license': [/\bL[PV]N\b|\b(?:practical|vocational)\b/i, /./] },
    // the family's own name beside one of the family: "AWS D1.1 certified welder" is one thing
    LIC_WHOLE = { 'Welding certification': /^AWS D1|^CWI|^Certified Welder/, 'Certified Welder': /^AWS D1/, 'AWS certification': /^AWS Cert/, 'Azure certification': /^AZ-/ },
    LIC_ONE = /\b(?:one|any|either)(?: \(1\))?(?: or more)? of (?:the following|these|the below|the listed)\b[^.;:]{0,60}:?/i,
    LIC_LIFE = /^(?:BLS|ACLS|PALS|NRP|TNCC|CPR)/,
    LIC_PERSON = /^(?:BCBA|RN license|L[PV]N license|CNA|PE license|CPA|LCSW|RBT|EMT|Certified Medical Assistant|CCMA|N?C?RMA|NCMA|CFP)$/;      // may be a colleague's: "designed by a BCBA"
  function licCounts(name, ln, at, end, all) {
    var b = ln.slice(Math.max(0, at - 80), at);
    if (/don['’]t (?:already )?have (?:your|an?)\b[^.;]{0,30}$/i.test(b)) return false;
    if (LIC_PERSON.test(name) && LIC_BY.test(b) && !/licen[sc]\w* (?:is |as )?(?:required|preferred)/i.test(ln.slice(at, end + 60)) && !/must (?:be|have|hold|possess|maintain)(?: (?:an?|the|your|current|active|valid|licensed|certified|registered|state|unrestricted))*\s*$/i.test(b)) return false;      // "must have experience assisting a CPA" asks for the experience
    if (/^(?:CNA|RBT|BCBA|L[PV]N)/.test(name) && !LIC_HAS.test(all || ln)) return false;
    if (/^(?:CPR|First Aid)/.test(name) && (/\b(?:perform\w*|administer\w*|provid\w+|initiat\w+|doing|RECOVER)\s+(?:basic |emergency )?(?:(?:CPR|first[- ]aid)\W+(?:(?:and|or)\s+)?)?$/i.test(b) || /e\.g\.,? $/i.test(b) && ln.charAt(end) === ')') && !/certif/i.test(ln.slice(end, end + 25))) return false;
    if (name === 'RMA' && /return\w* |authori[sz]ation \($/i.test(b)) return false;
    return true;
  }
  // The sentences of a line ("BLS is required. We reimburse training."), an over-long one in pieces that overlap
  function licClauses(ln) {
    var out = [], from = 0, rx = /[.;!?]\s+(?!\()/g, m;                             // "CCNP certification. (Preferred)" is one
    var put = function (s) { s = s.trim(); if (!s) return; for (var i = 0; i < s.length; i += 800) { out.push(s.slice(i, i + 860)); if (i + 860 >= s.length) break; } };
    while ((m = rx.exec(ln))) {
      if (m[0].charAt(0) === '.' && /(?:^|[^A-Za-z])(?:[A-Za-z]|[A-Za-z]\.[A-Za-z]|vs|no|st|incl|approx)$/i.test(ln.slice(Math.max(0, m.index - 8), m.index))) continue;       // "e.g. BLS", "U.S. citizen"
      put(ln.slice(from, m.index + 1)); from = rx.lastIndex;
    }
    put(ln.slice(from));
    return out;
  }
  /* How much a sentence wants what stands at at..end: 1 required, 0 preferred, -1 not asked, null when it does not say. bare = the sentence with the
     names of the licenses blanked out ("Security Plus" is no plus). "BLS required, ACLS preferred": each word belongs to what stands before it;
     "must have", "Preferred:" to what follows. */
  function licWant(bare, at, end) {
    var m, post = null, pre = null, next = null;
    LIC_Q.lastIndex = 0;
    while ((m = LIC_Q.exec(bare))) {
      var w = m[0], a = m.index, z = a + w.length, k = /^no /i.test(w) ? (a < at && z > end ? -1 : null) : /^(?:not|n['’]t|never|do)/i.test(w) ? -1 : /^(?:must|requir|mandatory|a must)/i.test(w) ? 1 : 0;
      if (/^bonus/i.test(w) && /(?:sign(?:ing)?[- ]?(?:on)?|annual|performance|referral|retention|quarterly|monthly|\$[\d,.k]+) $/i.test(bare.slice(Math.max(0, a - 14), a))) k = null;
      if (k === null) continue;
      if (a < at && z > end) return -1;                                                // "no prior BLS certification is required"
      var before = bare.slice(0, a), after = bare.slice(z);
      var lead = /^must[- ](?!be (?:obtained|current|maintained|valid|active|completed|earned|held|renewed))/i.test(w) ? !/\b(?:a|is) $/i.test(before) : /^(?:requires|ideally|do)/i.test(w) || /^\s*:/.test(after) || /^\W*$/.test(before) && /^\)\s*\w/.test(after) ||
        /(?:^|[:(,–—-]|\b(?:and|or|the|our|an?|with|have|also|strongly|highly|additional|other|any))\s*$/i.test(before) && /^\s+(?!(?:within|upon|at|by|prior|before|for|but|and|or|with|to|in|on|if|after|as)\b)\S/i.test(after);
      if (z <= at) { if ((lead || /^\s*\([^)]*$/.test(bare.slice(z, at))) && at - z <= 90) pre = { k: k, gap: bare.slice(z, at) }; }
      else if (a >= end) {
        if (post) { if (next === null) next = { k: k, gap: bare.slice(post.z, a) }; break; }
        if (lead || a - end > 90) break;
        post = { k: k, gap: bare.slice(end, a), z: z };
      }
    }
    var x = post && (!/,/.test(post.gap) || !pre) ? post : pre || post;
    if (!x) return null;
    if (x === post && x.k < 0) {
      if (next && next.k === 0 && next.gap.length < 25) return 0;                      // "not required but preferred"
      var tail = bare.slice(post.z);                                                    // "not required at hire, must be obtained within 90 days", but not "BLS not required, but you must obtain ACLS"
      if (tail.indexOf('\u0001') < 0 && /\bobtain\w*|\bwithin (?:\w+ ){0,3}(?:days?|weeks?|months?|years?)\b|\bmust be (?:earned|completed|held)\b/i.test(tail)) return 1;
    }
    return x.k;
  }
  // [{names: ["ARRT", "ARDMS"], full, must}]: one entry for what one line offers as a choice ("ARRT or ARDMS")
  T.licensesIn = function (text, pats) {
    var soft = false, fresh = false, nested = false, any = null, gap = false, seen = {}, out = [];
    String(text || '').replace(/[•●▪◦]/g, '\n\u0002').split('\n').forEach(function (ln) {
      var item = /^\s*(?:\u0002|[-*–]\s)/.test(ln);
      ln = ln.replace(/\u0002/g, ' ').replace(/\s+/g, ' ').trim();
      if (!ln) { gap = true; return; }
      var head = false, apart = gap; gap = false;
      if (ln.length <= 70 && !/\d/.test(ln)) {
        var colon = /:$/.test(ln);
        if (colon ? LIC_HSOFT.test(ln) : LIC_HS.test(ln)) { soft = fresh = head = true; nested = false; }
        else if (soft && (fresh || nested || item) && LIC_TOPIC.test(ln)) nested = head = true;          // "• Certifications:" in a preferred list stays in it
        else if (colon ? LIC_HHARD.test(ln) : LIC_HH.test(ln)) soft = nested = false;
      }
      if (!head) fresh = false;
      // the list under "one of the following:" ends: at a heading, at a line that asks by itself ("PMP required"), where the bullets stop, after a gap that its items do not have between them
      if (any && (head || /:$/.test(ln) || ln.length > 100 || any.n && (/\b(?:required|mandatory|must)\b/i.test(ln) || any.item && !item || apart && any.n > 1 && !any.loose))) any = null;
      var list = any, told = 0;
      var ls = soft;                                                                  // "Preferred: BLS; ACLS": the label holds for the rest of its line
      licClauses(ln).forEach(function (c) {
        var label = (/^[^:]{3,60}:(?=\s*\S)/.exec(c) || [''])[0], hits = [];
        if (label) { if (LIC_HSOFT.test(label)) ls = true; else if (/\b(?:required|requirements?|minimum|basic|must|mandatory)\b/i.test(label)) ls = false; }
        pats.forEach(function (p) {
          var m = p.rx.exec(c);
          if (!m) return;
          var said = m.slice(1).filter(Boolean)[0], at = m.index + (said ? m[0].lastIndexOf(said) : 0), end = said ? at + said.length : at + m[0].length;      // "Series 63 or 65": the 65
          if (!LIC_NOT.test(c.slice(Math.max(0, m.index - 60), m.index)) && licCounts(p.name, c, at, Math.max(end, m.index + m[0].length), ln)) hits.push({ p: p, at: at, end: end });
        });
        if (!hits.length && !LIC_ONE.test(c)) return;
        var bare = c.split(''), talk = LIC_TALK.test(c);
        hits.forEach(function (h) { for (var i = h.at; i < h.end; i++) if (bare[i] !== ' ') bare[i] = '\u0001'; });
        bare = bare.join('');
        hits = hits.filter(function (h) {
          var k = licWant(bare, h.at, h.end);
          h.must = k === null ? !ls && !LIC_SUCH.test(c.slice(0, h.at)) : k > 0;
          return !(k !== null && k < 0) && !(talk && k !== 1);
        });
        hits = hits.filter(function (h) { return !hits.some(function (o) { return o !== h && o.at <= h.at && o.end > h.at && o.p.name.length > h.p.name.length && o.p.name.indexOf(h.p.name) >= 0; }); });   // the CPR of "CPR and First Aid"
        hits.sort(function (a, b) { return a.at - b.at; });
        hits = hits.filter(function (h) { var f = LIC_WHOLE[h.p.name]; return !f || !hits.some(function (o) { return f.test(o.p.name); }); });
        told += hits.length;
        var one = LIC_ONE.exec(c);                                                    // "one of the following: CKA, CKAD, CKS", in its line or in the items under it
        var groups = [], open = false;                                                // "BLS, ACLS and PALS or NRP": BLS; ACLS; PALS or NRP
        hits.forEach(function (h, i) {
          if (i && (list || one && one.index < hits[0].at)) { groups[0].push(h); return; }
          var gap = i ? c.slice(hits[i - 1].end, h.at) : '', near = i && gap.length <= 40 && !/[.;:]/.test(gap) && !/\band\b(?!\/)/i.test(gap);
          if (near && /^\s*\/\s*$/.test(gap) && LIC_LIFE.test(h.p.name) && LIC_LIFE.test(hits[i - 1].p.name)) near = false;                    // "BLS/ACLS" are two cards, "RN/LPN" is one of two
          if (near && /^\s*,\s*$/.test(gap) && /(?:certification|certificate|licensure|licen[sc]e|credential) ?\([^()]*$/i.test(c.slice(0, h.at)) && !/\band\b/i.test(c.slice(h.end).split(')')[0])) groups[groups.length - 1].push(h);      // "a certification (CMA, RMA, CCMA)": any of them
          else if (near && (/\bor\b|\//i.test(gap) || open)) groups[groups.length - 1].push(h);
          else if (near && /^[^a-z]*,\s*$/.test(gap) && /^[^.;:]{0,60}?\bor\b/i.test(c.slice(h.end)) && !/^[^.;:]{0,60}?\band\b(?!\/)/i.test(c.slice(h.end).split(/\bor\b/i)[0])) groups[groups.length - 1].push(h);
          else groups.push([h]);
        });
        if (one && !list && !hits.some(function (h) { return h.at > one.index; }) && /^[\s:]*$/.test(c.slice(one.index + one[0].length))) {
          var k1 = licWant(bare, one.index, one.index + one[0].length);
          any = { must: k1 === null ? !ls : k1 > 0, entry: null };
        }
        groups.forEach(function (g) {
          if (one && one.index < g[0].at && g.length > 1 && !ls && licWant(bare, g[0].at, g[0].end) === null) g[0].must = true;
          if (list) {
            if (!list.entry) out.push(list.entry = { names: [], full: [], pats: [], must: list.must });
            g.forEach(function (h) { if (list.entry.names.indexOf(h.p.name) < 0) { list.entry.names.push(h.p.name); list.entry.full.push(h.p.full); list.entry.pats.push(h.p); } });
            return;
          }
          var key = g.map(function (h) { return h.p.name; }).sort().join('|'), must = g.some(function (h) { return h.must; });
          if (seen[key]) { seen[key].must = seen[key].must || must; return; }
          out.push(seen[key] = { names: g.map(function (h) { return h.p.name; }), full: g.map(function (h) { return h.p.full; }), pats: g.map(function (h) { return h.p; }), must: must });
        });
      });
      if (list && told) { if (!list.n) list.item = item; else if (apart) list.loose = true; list.n = (list.n || 0) + 1; }
      if (list && !told && ln.length > 60) any = null;
    });
    // "ACLS or PALS" beside a line that asks for ACLS by itself says nothing more; beside "ACLS preferred" a required choice stays
    return out.filter(function (x) { return x.names.length < 2 || !x.names.some(function (n) { return seen[n] && (seen[n].must || !x.must); }); });
  };
  /* Every license the posting mentions, asked for or not ("ACLS not required", "paid CPR training"), and its text without them: the skills are read
     from that, so that none of them comes back as a skill the resume lacks. */
  function licMentions(text, pats) {
    var seen = [], rest = String(text || '').split('\n').map(function (ln) {
      var cut = ln, m;
      pats.forEach(function (p) {
        var rx = p.each || (p.each = new RegExp(p.rx.source, 'g')); rx.lastIndex = 0;
        while ((m = rx.exec(ln))) {
          if (seen.indexOf(p.name) < 0) seen.push(p.name);
          var said = m.slice(1).filter(Boolean)[0], at = m.index + (said ? m[0].lastIndexOf(said) : 0), n = (said || m[0]).length;
          cut = cut.slice(0, at) + new Array(n + 1).join(' ') + cut.slice(at + n);
          if (!m[0].length) rx.lastIndex++;
        }
      });
      return cut;
    }).join('\n');
    return { seen: seen, rest: rest };
  }
  T.hasLicense = function (p, resume) {
    var text = String(resume || ''), twin = LIC_TWIN[p.name];
    if (!p.held) p.held = [new RegExp(p.rx.source, 'g')].concat(p.also ? new RegExp(p.also.source, 'gi') : [], p.bare.map(function (w) { return new RegExp('(?:^|[^A-Za-z0-9])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-z0-9])', 'g'); }));
    var said = function (rx, own) {
      return text.split('\n').some(function (l) {
        var m; rx.lastIndex = 0;
        while ((m = rx.exec(l))) {                                                      // "I worked with a CPA. Earned my CPA in 2023.": the second one counts
          if (!m[0].length) rx.lastIndex++;
          var b = l.slice(Math.max(0, m.index - 70), m.index + 1), a = l.slice(m.index + m[0].length, m.index + m[0].length + 90);
          if (LIC_PERSON.test(p.name) && LIC_THEIRS.test(b) || LIC_SOON.test(b) || LIC_STALE.test(a) || LIC_STALE.test(m[0])) continue;
          if (!own && twin && (twin[0].test(l) || !twin[1].test(text))) continue;
          return true;
        }
        return false;
      });
    };
    return p.held.some(function (rx, i) { return said(rx, !i); }) || p.name === 'CPR and First Aid' && said(/\bCPR\b/g, 1) && said(/\bfirst[- ]aid\b/gi, 1);
  };
  var licKept = {};
  T.licenseGap = function (resume, jd, pats) {
    var have = [], lack = [];
    if (licKept.jd !== jd || licKept.pats !== pats) licKept = { jd: jd, pats: pats, read: T.licensesIn(jd, pats), all: licMentions(jd, pats) };         // the posting stays while the resume is typed
    licKept.read.forEach(function (x) {
      var i = -1; x.pats.some(function (p, k) { if (T.hasLicense(p, resume)) { i = k; return true; } return false; });
      if (i >= 0) { if (have.indexOf(x.names[i]) < 0) have.push(x.names[i]); }
      else lack.push({ names: x.names, full: x.full, must: x.must });
    });
    lack.sort(function (a, b) { return b.must - a.must; });
    return { have: have, lack: lack, seen: licKept.all.seen, rest: licKept.all.rest };
  };
  // the names under which the skills list knows a license as well: one thing, counted and shown once, among the licenses
  var LIC_SKILL = { CPR: ['CPR', 'CPR and First Aid', 'First Aid'], CDL: ['CDL Class A', 'CDL Class B'], 'LPN or LVN license': ['LPN license', 'LVN license'] };

  /* ---------- letters: shared wording helpers ---------- */
  function sentence(s) { s = clean(s); if (!s) return ''; s = s.charAt(0).toUpperCase() + s.slice(1); return /[.!?]$/.test(s) ? s : s + '.'; }
  function andList(a) { return a.length <= 1 ? (a[0] || '') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1]; }
  function article(w) {
    var f = String(w).split(/\s+/)[0] || '';
    if (/^[A-Z]{2,}$/.test(f)) return /^[AEFHILMNORSX]/.test(f) ? 'an' : 'a';       // an SRE, a UX designer
    return /^[aeiou]/i.test(f) && !/^(uni|use|user|usab|one\b|euro)/i.test(f) ? 'an' : 'a';
  }
  function yearsText(y) { y = clean(y).replace(/\s*(years?|yrs?)\.?$/i, ''); return y ? y + (y === '1' ? ' year' : ' years') : ''; }
  T.andList = andList; T.article = article;

  /* ---------- cover letter (fill-in template, three tones) ---------- */
  T.coverLetter = function (f) {
    f = f || {};
    var tone = f.tone === 'warm' || f.tone === 'formal' ? f.tone : 'direct';
    var name = clean(f.name) || '[Your name]', title = clean(f.title) || '[job title]', company = clean(f.company) || '[company]';
    var manager = clean(f.manager), source = clean(f.source), current = clean(f.current), years = yearsText(f.years), contact = clean(f.contact);
    var skills = clean(f.skills).split(/\s*[,;]\s*/).filter(Boolean).slice(0, 5), ach = sentence(f.achievement), why = sentence(f.why);
    var pick = function (direct, warm, formal) { return tone === 'warm' ? warm : tone === 'formal' ? formal : direct; };
    var greet = manager ? pick('Dear ', 'Hello ', 'Dear ') + manager + ',' : pick('Dear Hiring Manager,', clean(f.company) ? 'Hello ' + company + ' team,' : 'Hello,', 'Dear Hiring Manager,');
    var open = pick('I am applying for the ' + title + ' role at ' + company + '.' + (source ? ' I found the opening on ' + source + '.' : ''),
      'I was glad to see the ' + title + ' opening at ' + company + (source ? ' on ' + source : '') + ', and I would love to be considered for it.',
      'I am writing to apply for the position of ' + title + ' at ' + company + (source ? ', as advertised on ' + source : '') + '.');
    var bg = [], role = current ? article(current) + ' ' + current : '';
    if (current && years) bg.push(pick('I am ' + role + ' with ' + years + ' of experience.', 'I have spent ' + years + ' in this field and currently work as ' + role + '.', 'I am ' + role + ' with ' + years + ' of professional experience.'));
    else if (current) bg.push(pick('I work as ' + role + '.', 'I currently work as ' + role + '.', 'I am currently employed as ' + role + '.'));
    else if (years) bg.push(pick('I have ' + years + ' of relevant experience.', 'I have spent ' + years + ' doing this kind of work.', 'I bring ' + years + ' of relevant professional experience.'));
    if (skills.length) bg.push((skills.length === 1 ? pick('My strongest skill is ', 'The work I enjoy most draws on ', 'My principal area of expertise is ') : pick('My strongest skills are ', 'The work I enjoy most draws on ', 'My principal areas of expertise are ')) + andList(skills) + '.');
    var paras = [greet, open];
    if (bg.length) paras.push(bg.join(' '));
    if (ach) paras.push(pick('One result that shows how I work: ', 'A piece of work I am proud of: ', 'A representative example of my work: ') + ach);
    if (why) paras.push(pick('Why ' + company + '? ', company + ' stands out to me. ', 'My interest in ' + company + ' is specific. ') + why);
    paras.push(pick('I would be glad to walk you through my work in a short call.' + (contact ? ' You can reach me at ' + contact + '.' : '') + ' Thank you for your time.',
      'I would really enjoy talking about how I could contribute to the team.' + (contact ? ' The best way to reach me is ' + contact + '.' : '') + ' Thank you for reading, and I hope to hear from you.',
      'I would welcome the opportunity to discuss my application at your convenience.' + (contact ? ' I can be reached at ' + contact + '.' : '') + ' Thank you for your consideration.'));
    paras.push(pick('Best regards,', 'Warm regards,', 'Yours sincerely,') + '\n' + name);
    return paras.join('\n\n').replace(/([^.])\.\.(?!\.)/g, '$1.');      // "Acme Inc." at the end of a sentence must not give "Inc.."
  };

  /* ---------- salary negotiation email (fill-in template) ---------- */
  T.negotiationEmail = function (f) {
    f = f || {};
    var sc = f.scenario === 'raise' || f.scenario === 'time' ? f.scenario : 'counter', tone = f.tone === 'firm' || f.tone === 'brief' ? f.tone : 'collaborative';
    var sym = f.cur == null ? '$' : f.cur, name = clean(f.name) || '[Your name]', to = clean(f.to), company = clean(f.company) || '[company]', title = clean(f.title) || '[job title]';
    var offer = num(f.offer), target = num(f.target), deadline = clean(f.deadline);
    var offerT = offer > 0 ? money(offer, sym, 0) : sc === 'raise' ? '[current salary]' : '[offered salary]', targetT = target > 0 ? money(target, sym, 0) : '[the figure you want]';
    var pct = offer > 0 && target > 0 ? (target - offer) / offer * 100 : null;
    var reasons = String(f.reasons || '').split(/\n+/).map(function (l) { return clean(l.replace(/^\s*(?:[-•*]\s*|\d{1,2}[.)]\s+)/, '')); }).filter(Boolean).slice(0, 5);
    var extras = (f.extras || []).filter(Boolean), ex = extras.length ? (extras.length > 1 ? extras.slice(0, -1).join(', ') + ' or ' + extras[extras.length - 1] : extras[0]) : '';
    var bullets = reasons.length ? reasons.map(function (r) { return '- ' + r; }).join('\n') : '- [Add one or two reasons: results you delivered, the scope of the role, pay data for similar roles, another offer]';
    var pick = function (collab, firm, brief) { return tone === 'firm' ? firm : tone === 'brief' ? brief : collab; };
    var greet = to ? 'Hi ' + to + ',' : 'Hello,', subject, p = [greet];
    if (sc === 'counter') {
      subject = title + ' offer: a question about the salary';
      p.push(pick('Thank you for the offer to join ' + company + ' as ' + title + '. I am excited about the role and I would like to find a way to say yes.',
        'Thank you for the offer to join ' + company + ' as ' + title + '. I want to accept, and there is one point to settle first.',
        'Thank you for the offer for the ' + title + ' role at ' + company + '. I would like to accept.'));
      if (tone === 'brief') p.push('Could you raise the base salary from ' + offerT + ' to ' + targetT + '?' + (reasons.length ? ' My reasons: ' + reasons.map(function (r) { return r.replace(/[.;]+$/, ''); }).join('; ') + '.' : ''));
      else p.push(pick('The one point I would like to discuss is the base salary. The offer is ' + offerT + ', and I was hoping for ' + targetT + '. Here is what that figure is based on:',
        'The base salary of ' + offerT + ' is below what I can accept for this role. I would be ready to sign at ' + targetT + '. My reasons:', '') + '\n\n' + bullets);
      if (ex) p.push(pick('If the base salary cannot move that far, I am open to closing the gap another way, for example with ' + ex + '.',
        'If the base salary is fixed, I would consider ' + ex + ' to make up the difference.', 'If the base cannot move, I am open to ' + ex + ' instead.'));
      p.push(pick('Is there room to adjust the offer? I am happy to talk it through on a call' + (deadline ? ', and I can give you my answer by ' + deadline : '') + '.',
        'Please let me know whether you can meet this' + (deadline ? ' by ' + deadline : '') + '. I am ready to move quickly once we agree.',
        deadline ? 'I can give you my final answer by ' + deadline + '.' : 'I can decide quickly once I hear back.'));
      p.push(pick('Thank you again,', 'Best regards,', 'Thanks,') + '\n' + name);
    } else if (sc === 'raise') {
      subject = 'Request to review my salary';
      var inc = pct != null && pct > 0 ? ', an increase of ' + plain(pct, 1) + '%' : '';
      p.push(pick('I would like to ask for a review of my salary. I enjoy my work as ' + title + ' at ' + company + ', and I want my pay to reflect what the role has become.',
        'I am writing to ask for an adjustment to my salary as ' + title + ' at ' + company + '.', 'I would like to ask for a salary review.'));
      if (tone === 'brief') p.push('My salary is ' + offerT + ' and I am asking for ' + targetT + inc + '.' + (reasons.length ? ' My reasons: ' + reasons.map(function (r) { return r.replace(/[.;]+$/, ''); }).join('; ') + '.' : ''));
      else p.push(pick('My current salary is ' + offerT + '. I am asking for ' + targetT + inc + '. This is based on:', 'My salary is ' + offerT + '. I am asking for it to be raised to ' + targetT + inc + '. The case for it:', '') + '\n\n' + bullets);
      if (ex) p.push(pick('If that is not possible in this cycle, I would like to discuss other options, such as ' + ex + '.', 'If the budget does not allow the full figure now, I expect us to agree on an alternative, such as ' + ex + '.', 'If the full figure is not possible now, I am open to ' + ex + '.'));
      p.push(pick('Could we find a time to talk about it' + (deadline ? ' before ' + deadline : '') + '?', 'Please let me know when we can meet to settle this' + (deadline ? ', ideally before ' + deadline : '') + '.', 'Can we talk' + (deadline ? ' before ' + deadline : ' this week') + '?'));
      p.push(pick('Thank you,', 'Best regards,', 'Thanks,') + '\n' + name);
    } else {
      subject = title + ' offer: time to decide';
      var until = deadline || '[date]';
      p.push(pick('Thank you for the offer to join ' + company + ' as ' + title + '. I am glad to have it, and I want to give it the careful thought it deserves.',
        'Thank you for the offer to join ' + company + ' as ' + title + '.', 'Thank you for the offer for the ' + title + ' role at ' + company + '.'));
      p.push(pick('Would it be possible to have until ' + until + ' to give you my answer?', 'I will need until ' + until + ' to give you a considered answer.', 'Could I have until ' + until + ' to decide?') +
        (reasons.length ? (tone === 'brief' ? ' The reason: ' + reasons[0].replace(/[.;]+$/, '') + '.' : ' The reason I ask:\n\n' + reasons.map(function (r) { return '- ' + r; }).join('\n')) : ''));
      p.push(pick('If you need anything from me in the meantime, I am happy to provide it.', 'Please confirm that this date works for you.', 'Let me know if that works.'));
      p.push(pick('Thank you,', 'Best regards,', 'Thanks,') + '\n' + name);
    }
    var body = p.filter(Boolean).join('\n\n');
    return { subject: subject, body: body, text: 'Subject: ' + subject + '\n\n' + body, pct: pct, gap: offer > 0 && target > 0 ? target - offer : null };
  };

  /* ---------- job description checker ---------- */
  function syllables(w) {
    w = String(w).toLowerCase().replace(/[^a-z]/g, '');
    if (!w) return 1;
    if (w.length <= 3) return 1;
    w = w.replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/, '').replace(/^y/, '');
    var m = w.match(/[aeiouy]{1,2}/g);
    return m ? m.length : 1;
  }
  T.syllables = syllables;
  // Flesch reading ease and Flesch–Kincaid grade (public formulas). Every line break also ends a sentence, so bullet points count one each.
  T.readability = function (text) {
    var sent = [];
    String(text || '').split(/[\n\r]+/).forEach(function (ln) { ln.split(/[.!?]+(?=\s|$)/).forEach(function (s) { var n = wordCount(s); if (n) sent.push(n); }); });
    var words = String(text || '').match(/[A-Za-z0-9À-ɏ][A-Za-z0-9À-ɏ'’+#.\-]*/g) || [], syl = 0;
    words.forEach(function (w) { syl += syllables(w); });
    if (!words.length || !sent.length) return { words: 0, sentences: 0, avg: 0, ease: null, grade: null, long: 0, longest: 0 };
    var wps = words.length / sent.length, spw = syl / words.length;
    return { words: words.length, sentences: sent.length, avg: wps, ease: 206.835 - 1.015 * wps - 84.6 * spw, grade: 0.39 * wps + 11.8 * spw - 15.59,
      long: sent.filter(function (n) { return n > 30; }).length, longest: Math.max.apply(null, sent) };
  };
  var MASC = 'aggressive aggressively ambitious ambition assertive assertiveness competitive decisive determined determination dominant dominate dominating driven fearless forceful headstrong independent independently outspoken relentless relentlessly ruthless self-reliant self-sufficient strong-willed stubborn superior confident confidently hero heroes heroic'.split(' ');
  var FEM = 'nurture nurturing compassion compassionate empathy empathetic empathic sympathy sympathetic supportive warm warmth gentle pleasant polite considerate cooperative cooperate cooperation interpersonal loyal loyalty modest cheerful honest honesty caring collaborative collaborate collaboration together inclusive enthusiastic enthusiasm'.split(' ');
  var EXCLUDE = [
    ['rockstar', 'name the skill level you need instead of a persona'], ['rock star', 'name the skill level you need instead of a persona'], ['ninja', 'name the skill level you need instead of a persona'],
    ['guru', 'say “expert in …” and name the subject'], ['wizard', 'name the skill you mean'], ['superhero', 'describe the real scope of the job'], ['superstar', 'describe the real scope of the job'],
    ['brogrammer', 'remove it'], ['digital native', 'age-coded: list the tools the person must know'], ['youthful', 'age-coded: describe the team’s way of working instead'],
    ['young team', 'age-coded: describe the team’s way of working instead'], ['young and', 'age-coded: describe the team’s way of working instead'], ['recent graduate', 'age-coded: write “entry-level” if you mean experience'],
    ['native english', 'shuts out fluent non-native speakers: write “fluent English”'], ['native speaker', 'shuts out fluent non-native speakers: write “fluent in …”'], ['mother tongue', 'write “fluent in …”'],
    ['manpower', 'write “staff” or “workforce”'], ['man-hours', 'write “hours of work”'], ['man hours', 'write “hours of work”'], ['chairman', 'write “chair”'], ['salesman', 'write “salesperson”'],
    ['guys', 'write “team” or “everyone”'], ['he/she', 'write “they”'], ['his/her', 'write “their”'], ['him/her', 'write “them”'], ['able-bodied', 'state the physical task itself, if there is one'],
    ['clean-shaven', 'remove it unless a safety rule requires it, and then cite the rule'], ['thick skin', 'describe the actual pressure in the role'], ['work hard play hard', 'reads as long hours and a party culture: say what the hours are'],
    ['work hard, play hard', 'reads as long hours and a party culture: say what the hours are'], ['killer instinct', 'describe the result you expect'], ['crush it', 'describe the result you expect']
  ];
  var JARGON = ['synergy', 'synergies', 'leveraging', 'best-in-class', 'best of breed', 'world-class', 'cutting-edge', 'bleeding-edge', 'disruptive', 'paradigm', 'move the needle', 'low-hanging fruit',
    'circle back', 'outside the box', 'results-driven', 'self-starter', 'go-getter', 'hit the ground running', 'fast-paced', 'wear many hats', 'passionate', 'game-changer', 'game-changing',
    'value-add', 'mission-critical', 'thought leader', 'team player', '10x', 'rock-solid', 'next-generation', 'holistic'];
  function phraseRx(p) { return new RegExp('(^|[^a-z0-9-])(' + p.replace(/[.*+?^${}()|[\]\\\/]/g, '\\$&').replace(/[\s-]+/g, '[\\s-]+') + ')(?![a-z0-9-])', 'gi'); }
  function findPhrases(text, list) {       // unique phrases from `list` that occur in `text`, with how often
    var out = [];
    list.forEach(function (item) {
      var p = typeof item === 'string' ? item : item[0], m = text.match(phraseRx(p));
      if (m) out.push({ term: p, n: m.length, tip: typeof item === 'string' ? '' : item[1] });
    });
    return out;
  }
  var H_NICE = /\b(nice[- ]to[- ]haves?|bonus|preferred|a plus|pluses|desirable|desired|good to have|extra credit|ideally|not required|optional|would be great)\b/i;
  var H_REQ = /\b(requirements?|qualifications?|must[- ]haves?|what you(?:['’]ll| will)? (?:need|bring|have)|what we(?:['’]re| are) looking for|who you are|about you|you (?:have|bring|are|should have|will have|must have)|your (?:profile|background|experience|skills)|skills (?:and|&) experience|experience (?:and|&) skills|minimum|essential|we expect|what it takes)\b/i;
  var H_OTHER = /\b(responsibilit\w*|what you(?:['’]ll| will) (?:do|be doing|work on|own)|the role|the job|about (?:us|the|our)|who we are|benefits|perks|what we offer|we offer|compensation|salary|pay|location|how to apply|hiring process|interview process|our (?:stack|team|values|mission)|why (?:join|us|you)|equal opportunity|diversity|day[- ]to[- ]day|in this role|your (?:role|mission|impact|responsibilities))\b/i;
  var BULLET = /^\s*(?:[-*•·▪◦‣–—>]|\d{1,2}[.)])\s+\S/;
  var PAYWORD = /salary|salaries|compensation|\bpay\b|\bbase\b|\bote\b|per annum|\/\s?(?:year|yr|hour|hr)|per hour|hourly|day rate|\bp\.a\.|remuneration|wage/i;
  var NOTPAY = /budget|stipend|allowance|bonus|revenue|funding|raised|valuation|\barr\b|turnover|customers|users|volume|assets|\baum\b|transactions/i;
  // a money figure: a symbol or a code in front or behind it, thousands split by a comma, a dot or a space ("120 000"), no dot left on its end
  var CODE = '(?:USD|EUR|GBP|CAD|AUD|CHF|SGD|INR)', CUR = '(?:[$€£₹¥]|US\\$|\\b' + CODE + '\\b)';
  var NUMB = '(?:\\d{1,3}(?:[ \\u00a0\\u202f]\\d{3})+(?:[.,]\\d+)?|\\d(?:[\\d,.]*\\d)?)';
  var AMOUNT = new RegExp(CUR + '\\s?' + NUMB + '\\s?[kKmM]?\\b|\\b' + NUMB + '\\s?[kK]?\\s?(?:' + CODE + '|dollars|euros|pounds)\\b', 'g');
  var RANGE_RE = '(?:' + CUR + '\\s?)?' + NUMB + '\\s?[kKmM]?(?:\\s?' + CODE + ')?\\s?(?:[-–—]|to)\\s?(?:' + CUR + '\\s?)?' + NUMB + '\\s?[kKmM]?(?:\\s?' + CODE + ')?';
  T.checkJD = function (text) {
    text = String(text || '');
    var rd = T.readability(text), words = rd.words;
    if (words < 40) return { error: 'short', words: words };
    var items = [], penalty = 0, lower = text.toLowerCase();
    var add = function (level, title, body, cost) { items.push({ level: level, t: title, d: body }); penalty += cost || 0; };

    // length
    if (words < 150) add('fix', 'Too short: ' + words + ' words', 'A reader cannot tell what the job is, who it suits or what it pays. As a rule of thumb, aim for 300 to 700 words.', 15);
    else if (words < 300) add('warn', 'On the short side: ' + words + ' words', 'Check that the text covers the work itself, the must-haves, pay, location and the hiring steps.', 5);
    else if (words <= 900) add('ok', 'Length is fine: ' + fmt(words) + ' words', 'Long enough to answer a candidate’s questions, short enough to be read.');
    else if (words <= 1300) add('warn', 'Long: ' + fmt(words) + ' words', 'People skim long postings. Cut company boilerplate and merge bullet points that say the same thing.', 8);
    else add('fix', 'Very long: ' + fmt(words) + ' words', 'Few candidates read this much. Keep what the person will do, what they must bring and what they get; move the rest to your careers page.', 12);

    // salary: money figures that sit near a pay word, or a clear range of two money figures
    // a figure counts as pay when a pay word is close by and the words just before it are not about a budget, revenue or funding; millions never count
    var amounts = [], m, near = function (i, len) { return PAYWORD.test(lower.slice(Math.max(0, i - 70), i + len + 40)) && !NOTPAY.test(lower.slice(Math.max(0, i - 40), i)); };
    AMOUNT.lastIndex = 0;
    while ((m = AMOUNT.exec(text))) amounts.push({ s: m[0], near: near(m.index, m[0].length) && !/\d\s?m$/i.test(m[0].trim()) });
    var range = null, RANGE = new RegExp(RANGE_RE, 'g');
    while (!range && (m = RANGE.exec(text))) {          // …or when it is a range that looks like a salary on its own ($120k–$150k, USD 120,000 - 150,000, 90 000 - 110 000 CAD)
      if (/\d\s?m\b/i.test(m[0]) || NOTPAY.test(lower.slice(Math.max(0, m.index - 40), m.index))) continue;
      var sides = m[0].replace(new RegExp(CUR + '|' + CODE, 'g'), ' ').split(/\s?(?:[-–—]|\bto\b)\s?/), lo = num(sides[0]), hi = num(sides[sides.length - 1]);
      if (lo >= 1900 && lo <= 2100 && hi >= 1900 && hi <= 2100) continue;          // years, not pay
      var money = new RegExp(CUR + '|\\b' + CODE + '\\b').test(m[0]), thousands = /\d\s?k/i.test(m[0]) || lo >= 1000 || hi >= 1000;
      if ((near(m.index, m[0].length) && (money || thousands)) || (money && thousands)) range = m;
    }
    var pay = amounts.filter(function (a) { return a.near; });
    if (range) add('ok', 'Salary range is stated', 'Found: ' + clean(range[0]) + '. Say whether it is per year or per hour and what it depends on.');
    else if (pay.length >= 2) add('ok', 'Pay figures are stated', 'Found: ' + pay.slice(0, 2).map(function (a) { return clean(a.s); }).join(' and ') + '. Make sure it reads as a range, with the period (per year, per hour).');
    else if (pay.length === 1) add('warn', 'One pay figure, no range', 'Found: ' + clean(pay[0].s) + '. Give the lower and the upper end, so people can tell whether the job is in their bracket.', 6);
    else if (/competitive\s+(?:salary|compensation|pay|package|remuneration)/i.test(text)) add('fix', '“Competitive salary” is not a salary', 'There is no figure in the text. Add the range, the currency and the period (per year or per hour).', 20);
    else add('fix', 'No salary range', 'There is no pay figure in the text. Add the range, the currency and the period (per year or per hour).', 20);

    // must-have requirements: bullet points (or plain lines) under a requirements heading
    var section = '', req = 0, nice = 0, sawReq = false, sawNice = false;
    text.split(/\r?\n/).forEach(function (ln) {
      var s = ln.trim(); if (!s) return;
      var isBullet = BULLET.test(ln), wc = s.split(/\s+/).length;
      if (!isBullet && wc <= 9 && !/[.!?]$/.test(s)) {
        if (H_NICE.test(s)) { section = 'nice'; sawNice = true; return; }
        if (H_REQ.test(s) || /^(?:experience|skills|profile|background)\s*:?$/i.test(s)) { section = 'req'; sawReq = true; return; }
        if (H_OTHER.test(s) || /:$/.test(s)) { section = 'other'; return; }
      }
      if (section === 'req') req++; else if (section === 'nice') nice++;
    });
    if (!sawReq) {
      text.split(/\r?\n|[.!?]+(?=\s|$)/).forEach(function (s) { if (/\b(must|required|requires?|minimum|at least|essential|mandatory)\b|\b\d{1,2}\s*\+?\s*(?:years|yrs)\b/i.test(s)) req++; });
    }
    var how = sawReq ? ' under your requirements heading' : ' (lines that say “must”, “required”, “minimum” or ask for years of experience)';
    if (req > 12) add('fix', req + ' must-have requirements', 'We counted ' + req + how + '. A list this long reads as “do not apply”. Keep the five to seven you would really reject someone for' + (sawNice ? '.' : ' and move the rest under a “Nice to have” heading.'), 14);
    else if (req > 8) add('warn', req + ' must-have requirements', 'We counted ' + req + how + '. Check each one: would you turn down a good candidate who lacks it? If not, ' + (sawNice ? 'move it to your nice-to-have list.' : 'move it under a “Nice to have” heading.'), 8);
    else if (req > 0) add('ok', req + ' must-have requirement' + (req === 1 ? '' : 's'), 'We counted ' + req + how + (nice ? ', plus ' + nice + ' marked as nice to have' : '') + '. A short list makes it clear who should apply.');
    else add('warn', 'No requirements list found', 'We could not find a requirements or qualifications heading, or any “must” lines. Say plainly what a person needs in order to do this job.', 5);

    // years of experience
    var yrs = [], ym, YR = /(\d{1,2})\s*\+?\s*(?:[-–]\s*\d{1,2}\s*)?(?:years|yrs)\b(?!\s+(?:ago|old|in business|running))/gi;
    while ((ym = YR.exec(text))) yrs.push(+ym[1]);
    var maxY = yrs.length ? Math.max.apply(null, yrs) : 0;
    if (maxY >= 8) add('warn', 'Asks for ' + maxY + '+ years of experience', 'Years are a rough stand-in for ability and screen out people who learned faster. Say what the person must be able to do on day one.', 3);
    else if (maxY > 0) add('info', 'Asks for ' + maxY + '+ years of experience', 'Fine if it is a real minimum. Consider describing what the person must be able to do instead.');

    // gender-coded wording ("competitive salary" is about pay, not about the person)
    var scan = text.replace(/competitive\s+(?:salary|salaries|compensation|pay|benefits|package|packages|rates?|base|equity|wages?|remuneration)/gi, ' ');
    var masc = findPhrases(scan, MASC), fem = findPhrases(scan, FEM), names = function (l) { return l.map(function (x) { return x.term; }).join(', '); };
    if (masc.length - fem.length >= 2) add('warn', 'Wording leans masculine-coded', 'Masculine-coded: ' + names(masc) + (fem.length ? '. Feminine-coded: ' + names(fem) : '') + '. Swap some for neutral words that describe the work (for example “sets clear goals” instead of “ambitious”).', 6);
    else if (fem.length - masc.length >= 2) add('info', 'Wording leans feminine-coded', 'Feminine-coded: ' + names(fem) + (masc.length ? '. Masculine-coded: ' + names(masc) : '') + '. Nothing to fix unless the tone does not match the job.');
    else if (masc.length || fem.length) add('ok', 'Gender-coded wording is balanced', (masc.length ? 'Masculine-coded: ' + names(masc) + '. ' : '') + (fem.length ? 'Feminine-coded: ' + names(fem) + '.' : ''));
    else add('ok', 'No gender-coded wording found', 'None of the words on our list appear in the text.');

    // exclusionary wording
    var exc = findPhrases(text, EXCLUDE);
    if (exc.length) add('fix', exc.length + ' exclusionary term' + (exc.length === 1 ? '' : 's'), exc.map(function (x) { return '“' + x.term + '”: ' + x.tip; }).join('. ') + '.', Math.min(15, exc.length * 5));
    else add('ok', 'No exclusionary terms found', 'No age-coded, gendered or persona words (“ninja”, “digital native”, “native speaker”) from our list.');

    // jargon
    var jar = findPhrases(text, JARGON);
    if (jar.length) add(jar.length > 2 ? 'warn' : 'info', jar.length + ' buzzword' + (jar.length === 1 ? '' : 's'), 'Found: ' + names(jar) + '. Replace each with the plain fact behind it: what the team ships, how fast, for whom.', Math.min(10, jar.length * 2));
    else add('ok', 'No buzzwords found', 'The text describes the job in plain words.');

    // what candidates look for
    if (!/\b(remote|hybrid|on-?site|in[- ]office|in the office|relocat\w*|work from home|wfh|time ?zones?|located in|based in|office in|offices in)\b/i.test(text))
      add('warn', 'No word on where the work happens', 'Say whether the job is remote, hybrid or on site, and in which city, country or time zones.', 6);
    else add('ok', 'Work location is covered', 'The text says where or how the work happens.');
    if (!/\b(benefits?|perks?|pto|paid time off|vacation|holidays?|health|insurance|401\(?k\)?|pension|equity|stock options?|bonus|parental|stipend|learning budget|days off)\b/i.test(text))
      add('warn', 'No benefits mentioned', 'List what comes with the salary: time off, health cover, equity, bonus, learning budget.', 5);
    else add('ok', 'Benefits are mentioned', 'Make sure they are concrete (how many days off, what kind of cover).');
    if (!/\b(interviews?|hiring process|how to apply|application process|next steps|what to expect|apply (?:by|via|through|here|now|with))\b/i.test(text))
      add('info', 'Hiring steps are not described', 'Say how to apply and what happens next: how many interviews, with whom, how long it usually takes.', 4);
    else add('ok', 'Hiring steps are described', 'Candidates can see what happens after they apply.');

    // who the text talks about
    var you = (lower.match(/\b(?:you|your|you['’]ll|you['’]re)\b/g) || []).length, we = (lower.match(/\b(?:we|our|us|we['’]re|we['’]ll)\b/g) || []).length;
    if (we >= 6 && we > you * 1.5) add('info', 'More about the company than the candidate', '“We / our” appears ' + we + ' times, “you / your” ' + you + '. Turn some sentences around: what will the person do, learn and get?', 3);

    // readability
    if (rd.long >= 2) add('warn', rd.long + ' sentences longer than 30 words', 'The longest has ' + rd.longest + ' words. Split them: one idea per sentence.', 6);
    if (rd.grade > 13) add('warn', 'Hard to read: grade ' + plain(rd.grade, 1), 'Flesch reading ease ' + plain(rd.ease, 0) + ' (higher is easier). Shorter sentences and shorter words would help.', 4);
    else add('ok', 'Readable: grade ' + plain(Math.max(rd.grade, 0), 1), 'Flesch reading ease ' + plain(rd.ease, 0) + ' (higher is easier), ' + plain(rd.avg, 1) + ' words per sentence or bullet point on average.');

    var score = Math.max(0, 100 - penalty), rank = { fix: 0, warn: 1, info: 2, ok: 3 };
    items.sort(function (a, b) { return rank[a.level] - rank[b.level]; });
    return { score: score, label: score >= 85 ? 'Ready to post' : score >= 65 ? 'Good, with a few fixes' : 'Needs work', items: items, words: words, readability: rd, mustHaves: req, niceToHaves: nice,
      masculine: masc, feminine: fem, exclusionary: exc, jargon: jar, fixes: items.filter(function (i) { return i.level === 'fix' || i.level === 'warn'; }).length };
  };

  /* ---------- JobPosting structured data ---------- */
  function escH(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  // Plain text -> simple HTML: blank line = new paragraph, lines starting with a bullet mark = list.
  T.descHtml = function (text) {
    var out = [];
    String(text || '').replace(/\r/g, '').split(/\n{2,}/).forEach(function (block) {
      var buf = [], list = [];
      var flushP = function () { if (buf.length) { out.push('<p>' + buf.map(escH).join('<br>') + '</p>'); buf = []; } };
      var flushL = function () { if (list.length) { out.push('<ul>' + list.map(function (l) { return '<li>' + escH(l) + '</li>'; }).join('') + '</ul>'); list = []; } };
      block.split('\n').forEach(function (l) {
        l = l.trim(); if (!l) return;
        var m = l.match(/^(?:[-*•·▪◦‣–—]|\d{1,2}[.)])\s+(.*)$/);
        if (m) { flushP(); list.push(m[1]); } else { flushL(); buf.push(l); }
      });
      flushP(); flushL();
    });
    return out.join('');
  };
  function isDate(s) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s || ''); if (!m) return false; var d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])); return d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3]; }
  function isUrl(s) { return /^https?:\/\/[^\s.]+\.[^\s]+$/i.test(s || ''); }
  T.jobPosting = function (f, today) {
    f = f || {};
    var err = [], warn = [], v = function (k) { return clean(f[k]); };
    var o = { '@context': 'https://schema.org/', '@type': 'JobPosting' };
    var title = v('title'), desc = String(f.description || '').trim(), posted = v('datePosted'), through = v('validThrough'), org = v('orgName');
    if (title) { o.title = title; if (/[!*$€£]|\b(urgent|apply now|now hiring)\b/i.test(title) || /\d{4,}/.test(title)) warn.push('title: keep it to the job title only, without pay, job codes, dates or calls to apply.'); }
    else err.push('title: required. The name of the job, for example “Senior Backend Engineer”.');
    if (desc) { o.description = T.descHtml(desc); if (wordCount(desc) < 50) warn.push('description: Google expects the full job description (duties, qualifications, hours). This one has under 50 words.'); if (title && clean(desc).toLowerCase() === title.toLowerCase()) err.push('description: must not just repeat the title.'); }
    else err.push('description: required. The full text of the job; it is turned into HTML for you.');
    if (posted) { if (isDate(posted)) o.datePosted = posted; else err.push('datePosted: must be a date in the form YYYY-MM-DD.'); }
    else err.push('datePosted: required. The day the job was first published.');
    if (through) {
      if (!isDate(through)) err.push('validThrough: must be a date in the form YYYY-MM-DD.');
      else { o.validThrough = through; if (isDate(posted) && through < posted) err.push('validThrough: this date is earlier than datePosted.'); else if (today && through < today) warn.push('validThrough: this date is in the past, so Google treats the job as expired.'); }
    } else warn.push('validThrough: recommended. The last day to apply; leave it out only if the job has no closing date.');
    var types = (f.employmentType || []).filter(Boolean);
    if (types.length) o.employmentType = types.length === 1 ? types[0] : types; else warn.push('employmentType: recommended. Tick full-time, part-time, contractor or another type.');
    if (org) {
      o.hiringOrganization = { '@type': 'Organization', name: org };
      var url = v('orgUrl'), logo = v('orgLogo');
      if (url) { if (isUrl(url)) o.hiringOrganization.sameAs = url; else warn.push('hiringOrganization: the company website should be a full address starting with https://.'); }
      if (logo) { if (isUrl(logo)) o.hiringOrganization.logo = logo; else warn.push('hiringOrganization: the logo should be a full image address starting with https://.'); }
    } else err.push('hiringOrganization: required. The name of the company that is hiring, not the agency or the job board.');
    var country = v('country'), addr = {};
    [['streetAddress', 'street'], ['addressLocality', 'city'], ['addressRegion', 'region'], ['postalCode', 'postal'], ['addressCountry', 'country']].forEach(function (p) { if (v(p[1])) addr[p[0]] = v(p[1]); });
    var hasAddr = Object.keys(addr).length > 0, place = function () { o.jobLocation = { '@type': 'Place', address: Object.assign({ '@type': 'PostalAddress' }, addr) }; };
    if (f.locType === 'remote') {
      o.jobLocationType = 'TELECOMMUTE';
      var lands = String(f.remoteCountries || '').split(/[,;\n]+/).map(clean).filter(Boolean);
      if (lands.length) o.applicantLocationRequirements = lands.length === 1 ? { '@type': 'Country', name: lands[0] } : lands.map(function (c) { return { '@type': 'Country', name: c }; });
      if (hasAddr) place();
      if (!lands.length && !country) err.push('applicantLocationRequirements: required for a fully remote job. Name at least one country where applicants may be located.');
    } else {
      if (hasAddr) place();
      if (!hasAddr) err.push('jobLocation: required. The address where the person reports to work. For a fully remote job, choose “Fully remote”.');
      else {
        if (!country) err.push('jobLocation: needs addressCountry, for example US, GB or DE.');
        if (!v('city')) warn.push('jobLocation: add the city (addressLocality) so the job shows up in local searches.');
        if (!v('region') && /^(us|usa|united states|ca|canada|au|australia)$/i.test(country)) warn.push('jobLocation: add the state or province (addressRegion).');
      }
    }
    var smin = num(f.salaryMin), smax = num(f.salaryMax), cur = v('salaryCurrency').toUpperCase();
    if (smin > 0 || smax > 0) {
      var val = { '@type': 'QuantitativeValue' };
      if (smin > 0 && smax > 0 && smin !== smax) { val.minValue = smin; val.maxValue = smax; if (smin > smax) err.push('baseSalary: the minimum is higher than the maximum.'); }
      else val.value = smin > 0 ? smin : smax;
      val.unitText = /^(HOUR|DAY|WEEK|MONTH|YEAR)$/.test(f.salaryUnit) ? f.salaryUnit : 'YEAR';
      if (!/^[A-Z]{3}$/.test(cur)) err.push('baseSalary: needs a three-letter currency code such as USD, EUR or GBP.');
      o.baseSalary = { '@type': 'MonetaryAmount', currency: cur || 'USD', value: val };
    } else warn.push('baseSalary: recommended. The pay range offered by the employer, not an estimate.');
    var ident = v('identifier');
    if (ident) o.identifier = { '@type': 'PropertyValue', name: org || undefined, value: ident }; else warn.push('identifier: recommended. Your own reference number for the job.');
    if (f.directApply === 'true' || f.directApply === 'false') o.directApply = f.directApply === 'true';
    else warn.push('directApply: recommended. Say whether people can apply on this page without being sent to another site.');
    var json = JSON.stringify(o, null, 2).replace(/</g, '\\u003c');
    return { data: o, json: json, script: '<script type="application/ld+json">\n' + json + '\n</' + 'script>', errors: err, warnings: warn, valid: !err.length };
  };

  /* ---------- Boolean search strings ---------- */
  function termList(s) {
    var seen = {}, out = [];
    String(s || '').split(/[,;\n]+/).forEach(function (t) {
      t = clean(t.replace(/["“”]/g, '')); var k = t.toLowerCase();
      if (t && !seen[k]) { seen[k] = 1; out.push(t); }
    });
    return out;
  }
  function quote(t) { return /^[A-Za-z0-9]+$/.test(t) ? t : '"' + t + '"'; }
  function orGroup(list) { return list.length > 1 ? '(' + list.map(quote).join(' OR ') + ')' : list.length ? quote(list[0]) : ''; }
  // Common spellings of the same title: engineer / developer, front-end / frontend / front end.
  T.titleVariants = function (title) {
    var t = clean(title), set = [t], push = function (x) { if (set.map(function (s) { return s.toLowerCase(); }).indexOf(x.toLowerCase()) < 0) set.push(x); };
    var spell = function (s) {
      var m = s.match(/\b(front|back|full)[\s-]?(end|stack)\b/i);
      return m ? [m[1] + m[2].toLowerCase(), m[1] + '-' + m[2], m[1] + ' ' + m[2]].map(function (x) { return s.replace(m[0], x); }) : [s];
    };
    var swap = function (s) {
      if (/\bengineer\b/i.test(s)) return [s, s.replace(/\bengineer\b/i, function (w) { return w.charAt(0) === 'E' ? 'Developer' : 'developer'; })];
      if (/\bdeveloper\b/i.test(s)) return [s, s.replace(/\bdeveloper\b/i, function (w) { return w.charAt(0) === 'D' ? 'Engineer' : 'engineer'; })];
      return [s];
    };
    swap(t).forEach(function (a) { spell(a).forEach(push); });
    return set;
  };
  T.booleanSearch = function (f) {
    f = f || {};
    var titles = termList(f.titles), must = termList(f.must), any = termList(f.any), not = termList(f.not), place = clean(String(f.place || '').replace(/["“”]/g, ''));
    if (f.variants) { var all = []; titles.forEach(function (t) { T.titleVariants(t).forEach(function (x) { if (all.map(function (s) { return s.toLowerCase(); }).indexOf(x.toLowerCase()) < 0) all.push(x); }); }); titles = all; }
    if (!titles.length && !must.length && !any.length) return { empty: true, boolean: '', linkedin: '', github: '', words: 0 };
    var parts = [];
    if (titles.length) parts.push(orGroup(titles));
    must.forEach(function (t) { parts.push(quote(t)); });
    if (any.length) parts.push(orGroup(any));
    var bool = parts.join(' AND ') + (not.length ? ' NOT ' + orGroup(not) : '');
    var minus = not.map(function (t) { return '-' + quote(t); });
    var g = function (site, withTitles) {
      var p = [site];
      if (withTitles && titles.length) p.push(orGroup(titles));
      must.forEach(function (t) { p.push(quote(t)); });
      if (any.length) p.push(orGroup(any));
      if (place) p.push('"' + place + '"');
      return p.concat(minus).join(' ');
    };
    var linkedin = g('site:linkedin.com/in', true), github = must.length || any.length ? g('site:github.com', false) : '';
    var count = function (s) { return s ? s.replace(/[()"]/g, ' ').split(/\s+/).filter(function (w) { return w && w !== 'OR' && w !== 'AND' && w !== 'NOT'; }).length : 0; };
    return { boolean: bool, linkedin: linkedin, github: github, titles: titles, words: count(linkedin), wordsGithub: count(github), length: bool.length };
  };

  /* ---------- contractor rate ---------- */
  // Revenue needed = income × (1 + extra costs %) + business costs. Billable days = (260 − days off) × billable share.
  T.contractorRate = function (o) {
    var income = pos(o.income); if (!(income > 0)) return null;
    var share = num(o.billable); share = isNaN(share) ? 100 : Math.min(Math.max(share, 0), 100);
    var hours = pos(o.hours) || 8, workDays = 260 - Math.min(pos(o.daysOff), 260), days = workDays * share / 100;
    if (!(days > 0) || hours > 24) return null;
    var revenue = income * (1 + pos(o.overhead) / 100) + pos(o.costs), day = revenue / days, hour = day / hours, salaried = income / 2080;
    return { revenue: revenue, workDays: workDays, days: days, day: day, hour: hour, month: revenue / 12, salariedHour: salaried, upliftPct: (hour / salaried - 1) * 100 };
  };

  /* ---------- salary checker ---------- */
  // qs: percent points (0…100), vals: the salary at each point. Returns the share of postings below x, 0–100.
  T.percentile = function (qs, vals, x) {
    if (!(x >= vals[0])) return 0;
    var i = 0;
    for (var k = 0; k < vals.length; k++) if (vals[k] <= x) i = k;
    if (i >= vals.length - 1) return 100;
    return qs[i] + (qs[i + 1] - qs[i]) * (x - vals[i]) / (vals[i + 1] - vals[i]);
  };
  T.quantile = function (qs, vals, q) { var i = qs.indexOf(q); return i < 0 ? null : vals[i]; };
  // data.g maps "category|level|skill" to [postings counted, median range low, median range high, value at each data.q point] in $K;
  // data.h maps the same key to how many of those postings state an hourly rate. Where they are three to two or more, the group is spoken of
  // by the hour (tools_pages.by_hour has the same line). All values stay by the year, 2,080 hours; T.payOf says one in the group's own unit.
  T.HOURS = 2080;
  T.salaryGroup = function (data, cat, lvl, skill) {
    var key = (cat || '') + '|' + (lvl || '') + '|' + (skill || ''), row = data && data.g ? data.g[key] : null;
    if (!row) return null;
    var nh = data.h && data.h[key] || 0;
    var vals = row.slice(3).map(function (v) { return v * 1000; });
    return { n: row[0], low: row[1] * 1000, high: row[2] * 1000, vals: vals, median: T.quantile(data.q, vals, 50), p10: T.quantile(data.q, vals, 10), p25: T.quantile(data.q, vals, 25),
      p75: T.quantile(data.q, vals, 75), p90: T.quantile(data.q, vals, 90), min: vals[0], max: vals[vals.length - 1], nh: nh, hourly: nh > 0 && 2 * nh >= 3 * (row[0] - nh) };
  };
  T.payOf = function (g, x) { return g && g.hourly ? money(x / T.HOURS, '$', 2) : '$' + fmt(x / 1000, 0) + 'K'; };          // "$17.50" or "$65K"
  T.payStated = function (g) {          // what the postings of a group state, for the sentence that names the sample
    var ny = g.n - g.nh;
    return !g.nh ? 'a published yearly US-dollar range' : !ny ? 'a published hourly US-dollar rate'
      : 'published US-dollar pay (' + fmt(g.nh) + ' by the hour, ' + fmt(ny) + ' by the year; a year is 2,080 hours)';
  };
  // The person's own figure beside a group: as typed, and in the group's unit where that is another one. t is what T.payTyped returned.
  T.payMine = function (g, t) {
    var h = money(t.year / T.HOURS, '$', 2) + ' an hour', y = money(t.year, '$', 0);
    return t.hour ? (g.hourly ? h : h + ' (' + y + ' a year)') : g.hourly ? y + ' a year (' + h + ')' : y;
  };
  // Pay as a person types it, by the year: "150k", "$18 an hour", "18/hr". A bare number under 300 is an hourly rate where the group is paid by the hour.
  // Returns { year, hour }: hour is the rate that was typed, or 0. null when it is no number.
  T.payTyped = function (s, hourly) {
    var t = String(s == null ? '' : s), rx = /\s*(?:\/|\bper\b|\ban?\b)?\s*(?:hours?|hourly|hr|h)\b\.?\s*$/i, byHour = /\d/.test(t) && rx.test(t), x = num(t.replace(rx, ''));
    if (!byHour) x = num(t);
    if (isNaN(x)) return null;
    var hour = byHour || (hourly && x > 0 && x < 300) ? x : 0;
    return { year: hour ? hour * T.HOURS : x, hour: hour };
  };

  /* ================================================================ letters, builders and calculators added 2026-11-13 ================================================================ */

  /* ---------- calendar dates: whole days, no clock and no time zone ---------- */
  var MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DAY_NAMES = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  function dayNum(s) {                                    // "2026-11-16" -> days since 1 January 1970; NaN when it is not a real date
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(clean(s));
    if (!m || +m[1] < 1900 || +m[1] > 2200 || !isDate(m[0])) return NaN;
    return Date.UTC(+m[1], +m[2] - 1, +m[3]) / 864e5;
  }
  function dayIso(n) { return new Date(n * 864e5).toISOString().slice(0, 10); }
  function weekday(n) { return mod(n + 4, 7); }           // 1 January 1970 was a Thursday; 0 = Sunday
  function isWork(n) { var w = weekday(n); return w !== 0 && w !== 6; }
  function workdaysBetween(a, b) {                        // Mondays to Fridays from day a to day b, both counted
    if (b < a) return 0;
    var full = Math.floor((b - a + 1) / 7), c = full * 5;
    for (var d = a + full * 7; d <= b; d++) if (isWork(d)) c++;
    return c;
  }
  function addMonths(n, k) {                              // the same day of the month k months later; the 31st becomes the last day of a shorter month
    var d = new Date(n * 864e5), y = d.getUTCFullYear(), m = d.getUTCMonth() + k;
    return Date.UTC(y, m, Math.min(d.getUTCDate(), new Date(Date.UTC(y, m + 1, 0)).getUTCDate())) / 864e5;
  }
  // "2026-11-30" -> "November 30, 2026", or "Monday, November 30, 2026" with the day name; '' when it is not a date
  T.longDate = function (s, withDay) {
    var n = dayNum(s); if (isNaN(n)) return '';
    var d = new Date(n * 864e5);
    return (withDay ? DAY_NAMES[weekday(n)] + ', ' : '') + MONTH_NAMES[d.getUTCMonth()] + ' ' + d.getUTCDate() + ', ' + d.getUTCFullYear();
  };
  T.dayName = function (s) { var n = dayNum(s); return isNaN(n) ? '' : DAY_NAMES[weekday(n)]; };
  T.addDays = function (s, k) { var n = dayNum(s); return isNaN(n) ? '' : dayIso(n + k); };

  /* ---------- last working day ---------- */
  // o.date: the day notice is given; o.amount + o.unit ('weeks', 'workdays', 'months', 'days'): the notice period;
  // o.from: 'next' when the period starts the day after notice is given (the default), 'same' when that day is day one.
  // Weeks, months and calendar days give the date the notice ends; the last working day is the last Monday-to-Friday on or before it.
  // Working days are counted one by one, skipping Saturdays and Sundays. Public holidays are not known and not removed.
  var NOTICE_MAX = { weeks: 520, workdays: 2600, months: 120, days: 3650 };
  T.lastDay = function (o) {
    o = o || {};
    var start = dayNum(o.date), n = num(o.amount), unit = NOTICE_MAX[o.unit] ? o.unit : 'weeks', same = o.from === 'same';
    if (isNaN(start) || !(n >= 0) || n > NOTICE_MAX[unit]) return null;
    var first = same ? start : start + 1, k = unit === 'weeks' ? Math.round(n * 7) : Math.round(n), end;
    if (!k) end = start;                                  // no notice: the job ends the day notice is given
    else if (unit === 'workdays') { for (var d = first, left = k; left > 0; d++) if (isWork(d)) { left--; end = d; } }
    else if (unit === 'months') end = addMonths(start, k) - (same ? 1 : 0);
    else end = first + k - 1;
    var last = end; while (!isWork(last)) last--;
    return { date: dayIso(start), first: dayIso(first), end: dayIso(end), last: dayIso(last), endsOnWeekend: last !== end, givenOnWeekend: !isWork(start),
      workDays: k ? workdaysBetween(first, last) : 0, calendarDays: end - start, unit: unit, count: unit === 'weeks' ? k / 7 : k, from: same ? 'same' : 'next' };
  };

  /* ---------- job search funnel ---------- */
  // A rate typed as a percent ("8", "7,5%") or as the person's own count ("3 of 40", "3/40", "3 out of 40").
  T.rate = function (v) {
    var s = clean(v).toLowerCase(), m = /^(.+?)\s*(?:\/|out of|of|from)\s*(.+)$/.exec(s);
    if (m) { var a = num(m[1]), b = num(m[2]); return a >= 0 && b > 0 && a <= b ? { pct: a / b * 100, got: a, from: b } : { pct: NaN, from: null }; }
    var p = num(s);
    return { pct: p >= 0 && p <= 100 ? p : NaN, from: null };
  };
  // interviews = applications × reply rate; offers = interviews × offer rate; applications per offer = 1 ÷ (reply rate × offer rate).
  // "chance" is the probability of at least one offer if every application has the same, independent odds: 1 − (1 − p)^applications.
  T.funnel = function (o) {
    o = o || {};
    var perWeek = num(o.perWeek), weeks = num(o.weeks), a = T.rate(o.reply), b = T.rate(o.offer);
    if (!(perWeek > 0) || !(weeks > 0) || isNaN(a.pct) || isNaN(b.pct) || perWeek > 1e6 || weeks > 5200) return null;
    var apps = perWeek * weeks, p = a.pct / 100 * b.pct / 100;
    return { perWeek: perWeek, weeks: weeks, applications: apps, replyPct: a.pct, offerPct: b.pct, replyFrom: a.from, offerFrom: b.from, interviews: apps * a.pct / 100, offers: apps * p,
      perInterview: a.pct > 0 ? 100 / a.pct : null, perOffer: p > 0 ? 1 / p : null, weeksToOffer: p > 0 ? 1 / p / perWeek : null, chance: p > 0 ? (1 - Math.pow(1 - p, apps)) * 100 : 0 };
  };

  /* ---------- remote work savings ---------- */
  // Office days avoided in a year = (office days a week now − office days a week after) × working weeks.
  // Time = days × minutes one way × 2. Money = days × (travel + lunch bought out − lunch at home − extra cost of a day at home).
  // A negative result means more office days than now: the same arithmetic then shows what the change costs.
  T.remoteSavings = function (o) {
    o = o || {};
    var mins = pos(o.minutes), cost = pos(o.cost), lunch = pos(o.lunch), lunchHome = pos(o.lunchHome), home = pos(o.home), hourly = pos(o.hourly);
    var now = num(o.daysNow), next = num(o.daysNew), weeks = num(o.weeks);
    if (isNaN(now)) now = 5; if (isNaN(next)) next = 0; if (isNaN(weeks)) weeks = 46;
    if (!(now >= 0 && now <= 7) || !(next >= 0 && next <= 7) || !(weeks > 0 && weeks <= 52) || mins > 720) return null;
    if (!mins && !cost && !lunch && !lunchHome && !home) return null;
    var days = (now - next) * weeks, hours = days * mins * 2 / 60, travel = days * cost, food = days * (lunch - lunchHome), homeCost = days * home, money = travel + food - homeCost;
    return { days: days, hours: hours, workWeeks: hours / 40, travel: travel, food: food, homeCost: homeCost, money: money, month: money / 12, perDay: cost + lunch - lunchHome - home,
      minutesPerDay: mins * 2, timeValue: hourly > 0 ? hours * hourly : null, total: hourly > 0 ? money + hours * hourly : null, weeks: weeks, daysNow: now, daysNew: next };
  };

  /* ---------- 401(k) employer match ---------- */
  // The employer adds `rate` percent of every dollar you put in, but only on the first `cap` percent of your pay.
  // Employer money = salary × min(your %, cap) ÷ 100 × rate ÷ 100. The full match needs you to put in `cap` percent.
  T.match401k = function (o) {
    o = o || {};
    var salary = num(o.salary), mine = num(o.mine), rate = num(o.rate), cap = num(o.cap);
    if (isNaN(mine)) mine = 0;
    if (!(salary > 0) || !(mine >= 0 && mine <= 100) || !(rate >= 0 && rate <= 300) || !(cap >= 0 && cap <= 100) || isNaN(rate) || isNaN(cap)) return null;
    var counted = Math.min(mine, cap), yours = salary * mine / 100, employer = salary * counted / 100 * rate / 100;
    var fullYours = salary * cap / 100, full = fullYours * rate / 100;
    return { salary: salary, mine: mine, rate: rate, cap: cap, yours: yours, employer: employer, total: yours + employer, full: full, fullYours: fullYours,
      missed: full - employer, reachesFull: mine >= cap, short: Math.max(0, cap - mine), perDollar: yours > 0 ? employer / yours : 0, totalPct: (yours + employer) / salary * 100 };
  };

  /* ---------- cost per hire ---------- */
  // Cost per hire = (advertising + agency fees + recruiter hours × hourly cost + interviewer hours × hourly cost + tools + other) ÷ hires.
  T.costPerHire = function (o) {
    o = o || {};
    var hires = num(o.hires), recH = pos(o.recHours), intH = pos(o.intHours), recR = pos(o.recRate), intR = pos(o.intRate);
    var parts = [['Job advertising', pos(o.ads), 'out'], ['Agency and recruiter fees', pos(o.agency), 'out'], ['Recruiters’ time', recH * recR, 'time'], ['Interviewers’ time', intH * intR, 'time'],
      ['Tools and software', pos(o.tools), 'out'], ['Other costs', pos(o.other), 'out']];
    var total = parts.reduce(function (s, p) { return s + p[1]; }, 0);
    if (!(total > 0)) return null;
    var ok = hires >= 1, top = null;
    var rows = parts.map(function (p) {
      var r = { name: p[0], amount: p[1], kind: p[2], share: p[1] / total * 100, perHire: ok ? p[1] / hires : null };
      if (p[1] > 0 && (!top || p[1] > top.amount)) top = r;
      return r;
    });
    var sum = function (kind) { return rows.reduce(function (s, r) { return s + (r.kind === kind ? r.amount : 0); }, 0); };
    return { total: total, hires: ok ? hires : null, perHire: ok ? total / hires : null, parts: rows, top: top, outside: sum('out'), time: sum('time'), hours: recH + intH,
      hoursPerHire: ok ? (recH + intH) / hires : null, unpriced: (recH > 0 && !recR) || (intH > 0 && !intR) };
  };

  /* ---------- an old resume read back into the builder's fields ----------
     Keep the date endpoints as written. A dash inside 2021-03 is part of a month.
     The builder has one company box, so the job's location follows the employer there. */
  var RX_YEAR = /\b(?:19|20)\d{2}\b/;
  var RX_SEASON = '(?:(?:every|each)\\s+)?(?:spring|summer|fall|autumn|winter)s?';
  var RX_TERM = new RegExp('\\b' + RX_SEASON + '\\s+(?:19|20)\\d{2}(?:/\\d{2}|(?:(?:,\\s*|\\s+and\\s+)(?:' + RX_SEASON + ' )?(?:19|20)\\d{2})+)\\b', 'i');
  var RX_MONTH = '(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|' + RX_SEASON + '|seasonal|(?:part|full)[ -]time|(?:school|academic) years?)\\.?';
  var RX_DATE = "(?:(?:19|20)\\d{2}[/.-](?:0?[1-9]|1[012])(?!\\d)|(?:\\d{1,2}[/.-])?\\d{1,2}[/.-](?:19|20)\\d{2}|(?:" + RX_MONTH + ",?\\s+)?(?:(?:19|20)\\d{2}|['’]\\d{2}))";
  var RX_OPEN = new RegExp('(?:^|\\s(?=(?:from|as of) ))((?:(?:since|seit|as of)\\s+(?:' + RX_DATE + '|[A-Za-zÀ-ž]+ \\d{4})|from\\s+' + RX_DATE + '\\s+onwards))(?=$|\\t| {2}| [|–—-])', 'i');
  var RX_UNTIL_NOW = new RegExp('\\b' + RX_DATE + '\\s*[-–—](?=\\)?$)', 'i');
  var RX_SHORT = new RegExp('(?:^|[,\\s])(' + RX_MONTH + '\\s*[-–—]\\s*' + RX_MONTH + ' \\d{4})$', 'i');
  var RX_RANGE = new RegExp("((?:\\b|(?=['’]))" + RX_DATE + ')\\s*(?:[-–—−]|(?:up )?to|until|till|through)\\s*(' + RX_DATE + '|present|current|now|today|ongoing|to date|date)\\b', 'i');
  var RX_END = new RegExp('(?:^|[\\s,|·(])((?:(?:expected(?: graduation)?|exp\\.?|expires|renewed|since|(?:valid|active|current) (?:until|through|to))\\s+)?' + RX_DATE + ')\\)?$', 'i');
  var RX_START = new RegExp('^(' + RX_DATE + ')(?:\\t|, |[:：]\\s*| [|·–—-] )', 'i');
  var EMPTY_COMMAS = /,(?:[ \t]*,)+/g;
  var BULLET = /^[•\-*–·▪●◦‣○■□➢✓]\s*/;
  var MARK = /^(?:[>•\-*–—·▪●◦‣○■□➢✓✅✔⭐★▶◆♦◇►]|\ud83d[\udd38-\udd3b\udc49]|\d{1,2}[.)](?=\s))\ufe0f?\s*/;
  // Recognize whole labels, never translate a person's text. Ambiguous words
  // such as "Formation" need another heading in the same language.
  var LOCAL = Object.create(null);
  function labels(key, words) { words.split('|').forEach(function (word) { LOCAL[word] = key; }); }
  labels('summary', 'objetivo|objetivo profesional|perfil|perfil profesional|resumen|resumen profesional|profil|profil professionnel|objectif|resumo|perfil profissional|profilo|obiettivo|kurzprofil|über mich|podsumowanie|cel zawodowy');
  labels('exp', 'experiencia|experiencia profesional|experiencia laboral|historial laboral|expérience|expériences|expérience professionnelle|expériences professionnelles|parcours professionnel|experiência|experiência profissional|experiência de trabalho|experiências profissionais|esperienza lavorativa|esperienze lavorative|esperienza professionale|esperienze professionali|berufserfahrung|berufliche erfahrung|beruflicher werdegang|praxiserfahrung|doświadczenie|doświadczenie zawodowe|historia zatrudnienia');
  labels('edu', 'educación|educacion|estudios|formación|formación académica|études|diplômes|educação|formação|formação acadêmica|formação académica|istruzione|formazione|istruzione e formazione|ausbildung|schulbildung|studium|bildungsweg|wykształcenie|edukacja');
  labels('skills', 'habilidades|competencias|conocimientos|competencias técnicas|compétences|compétences techniques|savoir-faire|habilidades técnicas|competências|competências técnicas|competenze|competenze tecniche|abilità|kenntnisse|fähigkeiten|kompetenzen|kenntnisse und fähigkeiten|umiejętności|kompetencje');
  labels('lang', 'idiomas|lenguas|langues|compétences linguistiques|línguas|lingue|sprachen|sprachkenntnisse|języki|języki obce');
  labels('cert', 'certificaciones|licencias|certificados|certificações|certificazioni|zertifikate|certyfikaty');
  labels('proj', 'proyectos|projets|projetos|progetti|projekte|projekty');
  labels('interests', "intereses|loisirs|centres d'intérêt|interesses|interessi|interessen|zainteresowania");
  labels('summary', 'profiel|persoonlijk profiel|over mij|om mig|sammanfattning|personlig profil|resumé|om meg|sammendrag');
  labels('exp', 'werkervaring|werkverleden|arbeidsverleden|professionele ervaring|arbetslivserfarenhet|arbetsliv|arbetslivserfarenheter|yrkeserfarenhet|arbetserfarenhet|erhvervserfaring|arbejdserfaring|arbejdsoplevelse|arbeidserfaring|yrkeserfaring|arbeidspraksis');
  labels('edu', 'opleiding|opleidingen|studie|utbildning|utbildningar|uddannelse|uddannelser|utdanning|utdannelse');
  labels('skills', 'vaardigheden|competenties|kennis en vaardigheden|färdigheter|kompetenser|kunskaper|kompetencer|færdigheder|kvalifikationer|ferdigheter|kompetanse|nøkkelkvalifikasjoner');
  labels('lang', 'talen|talenkennis|taalkennis|språk|språkkunskaper|sprog|sprogkundskaber|språkkunnskaper');
  labels('cert', 'certificaten|diploma\'s en certificaten|certifikat|certifieringar|certifikater|sertifikater|sertifiseringer');
  labels('interests', 'interesses|intressen|interesser|fritidsinteresser');
  function localHeading(line) { return LOCAL[line.toLowerCase().replace(/:$/, '').replace(/’/g, "'")]; }
  var MONTHS_LOCAL = '(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|setiembre|septiembre|octubre|noviembre|diciembre|' +
    'janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|' +
    'janeiro|fevereiro|março|maio|junho|julho|setembro|outubro|novembro|dezembro|gennaio|febbraio|aprile|maggio|giugno|luglio|settembre|ottobre|dicembre|' +
    'januari?|februari?|märz|maart|mars|marts|april|mei|juni|juli|augustus|augusti|august|september|oktober|november|dezember|december|desember|' +
    'styczeń|stycznia|luty|lutego|marzec|marca|kwiecień|kwietnia|maj|maja|czerwiec|czerwca|lipiec|lipca|sierpień|sierpnia|wrzesień|września|październik|października|listopad|listopada|grudzień|grudnia)';
  var POINT_LOCAL = '(?:' + MONTHS_LOCAL + ' (?:de )?|\\d{1,2}[./])?(?:19|20)\\d{2}';
  var RANGE_LOCAL = new RegExp('\\b(' + POINT_LOCAL + ')\\s*(?:[-–—]|au|al|a|à|até|bis|do|tot|till?|(?=a la fecha|à ce jour|até hoje|do dziś))\\s*(' + POINT_LOCAL +
    '|actualidad|la actualidad|a la fecha|presente|hoy|à ce jour|maintenant|aujourd[’\\x27]hui|en cours|présent|atual|atualmente|até hoje|hoje|oggi|in corso|heute|aktuell|obecnie|do dziś|nadal|heden|nuvarande|pågående|nu|nuværende|nåværende|nå|i dag|idag|dags dato)(?![0-9A-Za-zÀ-ž])', 'i');
  var SINCE_LOCAL = new RegExp('\\b((?:desde|depuis|seit|da|dal|od|sinds|sedan|siden) ' + POINT_LOCAL + ')(?=\\s|:|$)', 'i');
  // Section names.
  var HEADS = {
    head: /^(europass( curriculum vitae)?|personal information|contact( (information|details|info))?|résumé|resume|cv|curriculum vitae)$/,
    title: /^job applied for$/,
    summary: /^(summary|profile|objective|statement|highlights|overview)$|^((a little )?about( me)?|summary of qualifications|introduction|at a glance|who i am|my story|in my own words|what i bring)$/,
    exp: /^(?:research|teaching|clinical|academic|professional|work|industry|consulting)(?:,? (?:and|&) (?:research|teaching|clinical|academic|professional|work|industry|consulting))+ experience$|^(teaching|student teaching|experiences?|employment|history|background|positions|record|timeline|work history|employment history|career history)$|^(academic appointments?|clinical rotations?|field placements?|travel (assignments|contracts)|staff (positions|experience)|military service|work|internships?|jobs|career( path)?|where i(['’]ve| have) worked|positions held|past employers|on the job)$/,
    edu: /^(education (and|&) (licen[cs]es?|credentials)|education( (and|&) (training|qualifications))?|academic (background|record|qualifications)|educational (background|history)|qualifications|school(ing)?|studies|degrees?( earned)?|where i studied|learning path)$/,
    mixed: /^skills (and|&) interests$/,
    lang: /^(languages( known| spoken| at home| i speak)?|language (skills|abilities|proficiency|knowledge|levels)|other languages?(\(s\))?|fluency|tongues|what i speak)$/,
    skills: /^(skills summary|areas of strengths?|skills (and|&) accomplishments|selected accomplishments|what i do best)$|^(skills|abilities|competencies|strengths|expertise)( (and|&) (tools|technologies|expertise))?$|^(equipment( operated)?|tools (and|&) equipment|machinery|tools|technologies|tech stack|programming languages|skill set|areas of expertise|tools of the trade|(my )?toolbox|what i (can do|know))$/,
    proj: /^(academic projects?|projects|project (work|highlights|experience)|(my )?portfolio|work samples|examples of (my )?work|open[- ]source( projects)?|my builds)$/,
    cert: /^(licensure|credentials (and|&) licensure|certificates (and|&) training|licen[cs]es? (and|&) endorsements?|registrations?|certs|job[- ]related training|credentials|permits|certificates( earned)?|licen[cs]es held|(tickets|certifications?|licen[cs]es)( (and|&) (tickets|certifications?|licen[cs]es))?)$/,
    mother: /^mother tongues?(\(s\))?$/,
    driving: /^driving licen[cs]e$/,
    membership: /^(professional )?memberships$/,
    vol: /^(committees?( (and|&) leadership| service)?|boards?|board (service|roles?|memberships?|positions?|seats?)|service|volunteer(ing| work| experience)?|volunteering (and|&) (community|leadership)|community (service|involvement)|campus involvement|leadership|((extracurricular|leadership (and|&)) )?activities|(voluntary|unpaid) work|giving back|helping out|in the community|service to others)$/,
    award: /^(grants?( (and|&) fellowships?)?|fellowships?|honou?rs-awards|awards?( (and|&) (honou?rs|achievements))?|honou?rs( (and|&) awards)?|recognition|distinctions|prizes|accolades|commendations)$/,
    pub: /^(speaking|publications?|presentations?|talks|(research )?papers|articles( and talks)?|published work|in print|writing samples)$/,
    course: /^((short )?courses( attended)?|bootcamps?|workshops|seminars( attended)?|coursework|training|courses (and|&) (training|labs)|training (and|&) courses|professional development|continuing education|classes taken)$/,
    ref: /^((character )?references?( available (up)?on request)?|referees|reference contacts|letters of reference|contacts for references|recommendations|people to contact|who to call)$/,
    interests: /^(interests|hobbies|hobbies (and|&) interests|pastimes|leisure activities|outside interests|(away from|outside) work|after hours|in my spare time|off the clock)$/,
    other: /^(declaration|assessments|groups|((student|graduate|research|doctoral) )?supervision|achievements|additional information|personal details|affiliations|availability)$/
  };
  // Allow one missing, extra, substituted or misplaced letter in common headings.
  var HEADING_WORDS = ['professional', 'experience', 'education', 'summary', 'skills', 'employment', 'history', 'qualifications'];
  function movedLetter(a, b) {
    var i = b.indexOf(a.charAt(0));
    return i > 0 && a.slice(1) === b.slice(0, i) + b.slice(i + 1);
  }
  function headingWord(word) {
    for (var j = 0; j < HEADING_WORDS.length; j++) {
      var w = HEADING_WORDS[j], i = 0;
      if (word === w) return w;
      if (Math.abs(word.length - w.length) > 1 || word.slice(0, 2) !== w.slice(0, 2)) continue;
      while (word.charAt(i) === w.charAt(i)) i++;
      var a = word.slice(i), b = w.slice(i);
      if (a.slice(1) === b || a === b.slice(1) || a.slice(1) === b.slice(1) || movedLetter(a, b) || movedLetter(b, a)) return w;
    }
    return word;
  }
  var CLIENTS = /^(?:clients(?: (?:&|and) projects)?|selected clients|engagements|contract work):?$/i;
  // "Key results", "Accomplishments" with bullets below, at once or after a line that groups them: entries of their own, not the name of a skill
  // (without bullets such a heading may stand above pairs of a skill and a sentence; 25 Dec 2026)
  var RESULTS = /^(?:(?:key|main|major|top|notable) (?:results|achievements|accomplishments|wins|impact)|(?:selected )?(?:results|achievements|accomplishments|wins)):?$/i;
  // Only when nothing else can be meant: no dated line follows before the next heading (that would be the next job), the line stands once,
  // and it does not come right under a job's own line, where it heads that job's bullets.
  function resultsHead(lines, i) {
    if (!RESULTS.test(lines[i]) || !lines[i + 1] || !(MARK.test(lines[i + 1]) || !/^selected accomp/i.test(lines[i]) && !headingOf(lines[i + 1]) && MARK.test(lines[i + 2]))) return false;
    if (i && !MARK.test(lines[i - 1]) && RX_YEAR.test(lines[i - 1]) && !(DEGREE.test(lines[i - 1]) && SCHOOL.test(lines[i - 1]))) return false;
    if (lines.filter(function (l) { return l.toLowerCase() === lines[i].toLowerCase(); }).length > 1) return false;
    for (var j = i + 1; j < lines.length && !headingOf(lines[j]); j++) if (!MARK.test(lines[j]) && RX_YEAR.test(lines[j])) return false;
    return true;
  }
  function headingOf(line) {
    var s = line.toLowerCase().replace(/[:：]$/, '').replace(/\s+/g, ' ').trim();
    if (!s || s.length > 48) return '';
    if (/^(licen[cs]e|certificate|project|course|language|interest)$/.test(s)) s += 's';
    if (s === 'community') return 'vol';
    if (/^((design|computer|technical) )?software$/.test(s)) return 'skills';
    if (/^(previous roles|earlier career)$/.test(s) || CLIENTS.test(s)) return 'exp';
    if (s === 'endorsements') return 'cert';
    for (var k in HEADS) if (HEADS[k].test(s)) return k;
    // A qualifier can precede a section noun, but not every noun is a
    // heading: "Customer Service" and "High School" often name entries.
    if (/^[a-z]+( [a-z]+){0,4}$/.test(s)) {
      var fixed = s.replace(/[a-z]{5,}/g, headingWord);
      if (fixed !== s) for (k in HEADS) if (HEADS[k].test(fixed)) return k;
      var core = fixed.replace(/^(?:(?:free|spare) time|[a-z]+) /, '');
      if (core !== fixed && !DEGREE.test(fixed.split(' ')[0]) && !/^(service|school|work|career|leadership)$/.test(core)) {
        for (k in HEADS) if (k !== 'head' && k !== 'other' && HEADS[k].test(core)) return k;
      }
    }
    return '';
  }
  // Languages and other lists. Programming languages go to skills.
  var SPOKEN = ('nederlands engels duits frans spaans svenska engelska tyska danska norska franska spanska finska dansk engelsk tysk fransk svensk norsk spansk bokmål nynorsk ' +
    'español inglés francés alemán portugués italiano polaco français anglais espagnol allemand portugais italien português inglês francês espanhol alemão inglese spagnolo francese tedesco deutsch englisch französisch spanisch italienisch polnisch polski angielski niemiecki francuski hiszpański włoski ' +
    'english spanish french german italian portuguese dutch polish russian ukrainian belarusian czech slovak hungarian romanian bulgarian serbian croatian bosnian slovenian ' +
    'greek turkish arabic hebrew persian farsi urdu hindi bengali punjabi tamil telugu marathi gujarati kannada malayalam chinese mandarin cantonese japanese korean vietnamese thai indonesian ' +
    'malay filipino tagalog swahili amharic yoruba hausa igbo zulu afrikaans swedish norwegian danish finnish icelandic estonian latvian lithuanian georgian armenian azerbaijani kazakh uzbek ' +
    'catalan basque galician irish welsh albanian macedonian maltese luxembourgish kannada malayalam sign asl bsl').split(' ');
  var URLISH = /https?:\/\/[^\s,|)]+|\b(?!asp\.net\b|[bm]\.(?:sc|com|tech|eng|ed)\b)(?:[a-z0-9-]+\.)+(?!js\b)[a-z]{2,63}\b(?:\/[^\s,|)]*)?/i;
  var EMAIL = /[\w.+-]{1,128}@[\w-]+(?:\.[\w-]+)+/ig;
  var PHONE = /(?:(?:\+|\b|(?=\())(?:1[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?!\d)|(?:\+|\b(?!\d{5}\s+\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}))\(?\d[\d ().-]{6,22}\d)(?:\s*(?:ext(?:ension)?\.?|x|#)\s*:?\s*\d+)?/ig;
  function shortLink(s) { return s.replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, ''); }
  // Keep the columns of a labelled CEFR table. A flat list needs one level.
  function commonLevel(scores) {
    var counts = {}, best = '';
    scores.split(/[\s|]+/).forEach(function (level) {
      counts[level] = (counts[level] || 0) + 1;
      if (!best || counts[level] > counts[best]) best = level;
    });
    return best;
  }
  var CEFR_HEADER = /^(self-assessment|(?:understanding|speaking|writing|listening|reading|spoken (?:interaction|production)|[\s|])+)$/i;
  function langsOf(lines, mixed) {
    var out = { lang: [], rest: [] }, grid = false;
    lines.forEach(function (l) {
      // A CEFR row may wrap between the language and its scores.
      if (!mixed && CEFR_HEADER.test(l)) { grid = true; return; }
      var scores = !mixed && l.match(/^(?:([A-Za-zÀ-ž ]+?)[\s|]+)?([ABC][12](?:[\s|]+[ABC][12]){0,4})$/);
      if (scores) {
        var last = out.lang[out.lang.length - 1];
        if (scores[1]) out.lang.push({ name: scores[1], level: grid ? scores[2] : commonLevel(scores[2]) });
        else if (last && (!last.level || /^[ABC][12]\b/.test(last.level))) last.level = (last.level + ' ' + scores[2]).trim();
        else out.rest.push(l);
        return;
      }
      (l.replace(MARK, '').match(/(?:[^,;|•·(]|\([^)]*\)|\()+/g) || []).forEach(function (tok) {
        var m = tok.trim().match(/^([^():–—-]+?)\s*(?:\(([^)]*)\)|[:–—-]\s*(.+))?$/);
        if (!m) { if (tok.trim()) out.rest.push(tok.trim()); return; }
        var name = m[1].trim(), level = (m[2] || m[3] || '').trim();
        var words = name.toLowerCase().split(' ');
        if (!level && SPOKEN.indexOf(words[0]) >= 0 && /^(?:nativ[oa]|básico|avanzado|intermedio|courant|langue maternelle|fluente|madrelingua|muttersprache|ojczysty|[abc][12])$/.test(words.slice(1).join(' '))) {
          level = name.slice(words[0].length + 1); name = name.slice(0, words[0].length);
        }
        if (!mixed && /^(native( or bilingual)?|bilingual|fluent|(?:full |limited )?professional( working)?|elementary)( proficiency)?$/i.test(level) ||
            (!mixed || level || words.length === 1) && words.some(function (w) { return SPOKEN.indexOf(w) >= 0; })) out.lang.push({ name: name, level: level });
        else out.rest.push(tok.trim());
      });
    });
    return out;
  }
  function projectsOf(lines, left) {
    var out = [], cur = null, held = '';          // held: the period that stands in this project's link
    lines.forEach(function (line) {
      var body = line.replace(MARK, '').trim(), u = body.match(URLISH);
      var name = u ? body.replace(u[0], '').replace(/\(\s*\)/, '').replace(/^[\s,|–—:·•-]+|[\s,|–—:·•-]+$/g, '') : body;
      var span = dateRange(name), period = '';
      if (!u && !MARK.test(line) && name.indexOf('|') < 0 && span && span.index && span.index + span[0].length === name.length && name.charAt(span.index - 1) === '\t') { period = rangeText(span); name = name.slice(0, span.index - 1).trim(); span = null; }
      else if (name.indexOf('|') < 0) span = null;
      if (span && span.index && span.index + span[0].length === name.length) name = name.slice(0, span.index).trim() + '\t' + span[0];
      if (span || RX_END.test(name)) name = name.replace(/^([^|\t]+?)\s*\|\s*([^\t]+)\t(.+)$/, '$1: $2 | $3');
      var caption = name.match(/^(.+?)(?::|\s+[-–—])\s+(.+)$/);
      if (!MARK.test(line) && (u || caption || (body.length <= 90 && !/[.;]$/.test(body))) && (!cur || cur.text || (u && cur.link && !(cur.link === held && /^(?:link|url|website|demo|github)$/i.test(name))) || period) && name) {
        cur = { name: caption ? caption[1].trim() : name, link: u ? shortLink(u[0]) : period, text: caption ? caption[2] : '' }; held = period;
        out.push(cur); return;
      }
      if (!cur) { cur = { name: '', link: '', text: '' }; out.push(cur); }
      if (u && (!cur.link || cur.link === held) && /^(?:link|url|website|demo|github)?$/i.test(name)) { if (cur.link) cur.name += ', ' + cur.link; cur.link = shortLink(u[0]); return; }
      cur.text += (cur.text ? '\n' : '') + body;
    });
    return out.filter(function (x) {
      if (x.name || x.text) return true;
      if (x.link) left.push(x.link);
      return false;
    });
  }
  function certsOf(lines, left, section) {
    var publications = section === 'pub';
    var out = [];
    // "MEDDICC Practitioner", "MEDDICC Academy", "2023" on three lines are one certificate: the date closes it (24 Dec 2026; a side column has no room
    // for one line). Two names and a date can also be two certificates, so the second must read as an issuer, or every third line must be a date.
    var bare = function (l) { var d = typeof l === 'string' && l.replace(MARK, '').trim().match(RX_END); return !!d && !d.index; };
    var threes = lines.length > 5 && lines.length % 3 === 0 && lines.every(function (l, i) { return bare(l) === (i % 3 === 2); });
    var issuer = /\b(?:academy|institute|university|college|school|association|society|board|council|foundation|federation|department|ministry|commission|bureau|agency|authority|center|centre|red cross|inc|llc|ltd|coursera|udemy|udacity|edx|linkedin learning|google|microsoft|amazon web services|cisco|comptia|oracle|salesforce|hubspot|adobe|ibm|isaca|pmi|scrum alliance|scrum\.org)\b/i;
    var dated = function (date) {
      var last = out[out.length - 1], before = out[out.length - 2];
      if (!last || last.date) return false;
      if (!last.org && before && !before.org && !before.date && (threes || issuer.test(last.name) && !issuer.test(before.name.replace(/^\S+/, '')))) { before.org = last.name; before.date = date; out.pop(); } else last.date = date;
      return true;
    };
    lines.forEach(function (l) {
      if (typeof l !== 'string') { out.push(l); return; }
      var s = l.replace(MARK, ''), parts = publications ? [s] : s.split(/\s+[·•|]\s+|;\s+/);
      if (section === 'cert' && /\b(?:OSHA \d+|CDL)\b/i.test(s) && s.split(/\s*[,|·•]\s*/).every(function (v) {
        return /^(?:OSHA \d+|[A-Z]{2,8})$|\bCDL Class \w\b/.test(v);
      })) parts = s.split(/\s*[,|·•]\s*/);
      else if (section === 'cert' && /^(?:[A-Z]{2,8}|[A-Za-z]+\+(?: CE)?)(?:\s*[·•|,/]\s*(?:[A-Z]{2,8}|[A-Za-z]+\+(?: CE)?))+$/.test(s)) parts = s.split(/\s*[·•|,/]\s*/);
      else if (section === 'course' && /;\s*/.test(s) && !RX_YEAR.test(s)) parts = s.split(/;\s*/);
      else if (parts.some(function (x) { var d = x.match(RX_END); return x.trim().length < 4 || (d && !d.index); })) parts = [l];
      if (section === 'award' && /medal(?: \(\d+\))?, .+medal/i.test(s)) parts = s.split(/,\s+(?=[^,]+medal\b)/i);
      if (publications && MARK.test(l) && out.length && !MARK.test(lines[0]) && !(RX_YEAR.test(s) && (/^[A-ZÀ-Þ][\w'’-]+(?:, [A-Z]\.| (?!With |By )[A-Z]{1,3}[,.] )/.test(s) || /\(\d{4}[a-z]?\)[.,]? \S.*\./.test(s) ||
        /^(?!(?:best|published|won|awarded|cited|presented|with|by|accepted|received|featured|selected|named)\b)[^,;]{4,}, [^,;]{4,},? \(?\d{4}\)?\.?$/i.test(s)))) {
        out[out.length - 1].name = out[out.length - 1].name.replace(/[.\s]+$/, '') + '. ' + s.trim(); return;
      }
      parts.forEach(function (line) {
        var s = line.replace(MARK, '').trim(), d = section === 'course' && s.match(RX_SHORT) || s.match(RX_END), date = '';
        // Author (year). Title. Journal, volume and pages.
        var paper = publications && s.match(/^(.+?)\s+\(((?:19|20)\d{2})\)\.\s+(.+?[.?!])\s+(.+)$/);
        if (paper) { out.push({ name: paper[1] + ' ' + paper[3], org: paper[4], date: paper[2] }); return; }
        // Author commas and page numbers do not identify the publication title.
        if (publications && /[.?!]\s+.+[.?!]\s+/.test(s) && RX_YEAR.test(s)) { out.push({ name: s, org: '', date: '' }); return; }
        if (section === 'cert' && out.length && !out[out.length - 1].date && RX_RANGE.test(s)) {
          var period = datedHead(s, true);
          if (!period.head) { dated(period.dates); return; }
        }
        if (section === 'cert' && d && !d.index && dated(d[1])) return;
        if ((section === 'award' || section === 'cert') && RX_RANGE.test(s)) {
          var grant = datedHead(s, true);
          date = grant.dates; s = grant.head;
        } else if (d) { date = d[1]; s = s.slice(0, d.index); }
        s = s.replace(/[\s,(|–—-]+$/, '').trim();
        var i = s.lastIndexOf(', ');
        // Keep volume and page numbers with the journal.
        while (publications && i > 0 && /^\d/.test(s.slice(i + 2))) i = s.lastIndexOf(', ', i - 1);
        var p, id = section === 'cert' && s.match(/^(.+?),\s*([^,]+),\s*((?:(?:licen[cs]e|certificate)\s*)?(?:#|no\.\s*\d).+)$/i);
        if (section === 'cert' && /^(?:hazmat|tanker|doubles|triples)(?:[,/ ]+(?:hazmat|tanker|doubles|triples))+$/i.test(s)) { out.push({ name: s, org: '', date: date }); return; }
        var funded = section === 'award' && s.match(/^(.+?),\s+([“"].+)$/);
        if (section === 'cert' && /^.+,\s*[^,]+,\s*[\d-]{5,}$/.test(s)) {
          var license = s.split(/,\s*/);
          p = [license[0] + ', ' + license.slice(2).join(', '), license[1]];
        } else if (section === 'cert' && /\b(licen[sc]e|CPA)$/i.test(s.slice(0, i)) && /^[A-Z]{2}$/.test(s.slice(i + 2))) p = [s.slice(0, i), s.slice(i + 2)];
        else if (section === 'course' && /\b[IVX]+[-–—][IVX]+\b/.test(s) && i < 0) p = [s];
        else if (section === 'course' && i > 0 && /\bbootcamp$/i.test(s.slice(0, i))) p = [s.slice(i + 2), s.slice(0, i)];
        else if (id) p = [id[1] + ', ' + id[3], id[2]];
        else if (funded) p = [funded[2], funded[1]];
        else if (!publications && /^[^,:]{1,32}:\s|,\s*[a-z]{1,2}\d{0,2}$|\bendorsements?\s*:|,\s*(?:clean (?:driving )?record|in good standing|current|active)$/i.test(s)) p = [s];
        else if (i > 0 && (publications || s.length - i <= 42)) p = [s.slice(0, i), s.slice(i + 2)];
        else p = splitHead(s, section === 'cert');
        if (p[0]) out.push({ name: p[0].trim(), org: p.slice(1).join(', '), date: date });
        else left.push(line);
      });
    });
    return out;
  }
  function refsOf(lines, left) {
    var out = [], cur = null;
    lines.forEach(function (line) {
      var s = line.replace(MARK, '').trim();
      if (!s || /^available (up)?on request\.?$/i.test(s)) { left.push(line); return; }
      var c = s.match(EMAIL) || [], rest = s.replace(EMAIL, ' ');
      c = c.concat(rest.match(PHONE) || []);
      if (c.length) s = rest.replace(PHONE, ' ').replace(/\b(?:e-?mail|phone|tel|mobile)\b\s*:?/gi, '').replace(/[:|·•,\s–—-]+$/, '').trim();
      if (!s) {
        if (!cur) { left.push(line); return; }
        cur.contact = [cur.contact].concat(c).filter(Boolean).join(' · '); return;
      }
      if (!cur || cur.contact || cur.org) { cur = { name: '', org: '', contact: '' }; out.push(cur); }
      var p = s.split(/\s+[–—|-]\s+|\t/);
      if (p.length === 1 && c.length) p = s.split(/,\s+/);
      if (!cur.name) { cur.name = p[0].trim(); if (p.length > 1) cur.org = p.slice(1).join(', ').trim(); }
      else cur.org = s;
      cur.contact = c.join(' · ');
    });
    return out;
  }
  // Job and school headings. A location shares the organization field.
  var ROLE_WORD = /\b(volunteer|helper|organizer|fundraiser|mentor|treasurer|president|engineer|developer|analyst|economist|manager|designer|lead|leader|operative|director|specialist|consultant|intern|head|officer|scientist|architect|administrator|coordinator|associate|representative|executive|assistant|founder|owner|researcher|writer|editor|accountant|recruiter|technician|programmer|tester|support|agent|advisor|adviser|partner|vp|cto|ceo|cfo|coo|nurse|rn|lpn|lvn|emt|cna|operator|driver|hostler|courier|teacher|tutor|instructor|professor|cashier|teller|clerk|electrician|mechanic|plumber|welder|carpenter|machinist|groundskeeper|installer|inspector|estimator|surveyor|cook|chef|deckhand|midwife|seamstress|waiter|waitress|server|barista|bartender|host|hostess|worker|laborer|loader|picker|packer|stocker|therapist|physiotherapist|pharmacist|physician|dentist|hygienist|phlebotomist|caregiver|aide|housekeeper|janitor|custodian|guard|supervisor|foreman|secretary|receptionist|bookkeeper|paralegal|attorney|lawyer|buyer|planner|dispatcher|trainer|coach|superintendent|member|baker|dishwasher|porter|auditor|medic|armorer|armourer|chief|sergeant|captain|lieutenant|guide|lecturer|fellow|chair|reviewer|interpreter|translator|librarian|dresser|merchandiser|attendant|babysitter|lifeguard|stylist|hairdresser|barber|esthetician|trimmer|apprentice|counselor|student)\b/i;
  var ROLE_END = new RegExp(ROLE_WORD.source + '$', 'i');
  var DEGREE = /\b(study abroad|(?:[bm]\.\s?[bfp]\.\s?a|m\.\s?(?:p\.\s?h|s\.\s?w)|[bm]\.\s?s\.\s?n)(?!\.?[^,;|\t\n]*\b(?:consult(?:ing|ants?)|partners|partnership|group|llc|llp|inc|corp|co|company|services|solutions|associates|contractors|construction|industries|logistics|technologies|studios?|agency|staffing|realty|properties|holdings|enterprises|ltd|gmbh)\b)|a\.s|hbo|mbo|licenciatura|bachillerato|bacharelado|maestría|licencjat|laurea|máster|mestrado|dottorato|doctorat|bachelor|master|[bm]\.?des|[bm]\.?s\.?ed|[bm]\.?\s?(sc|a|s|ed|eng|tech|comm?|ba|arch|ds|fa)|b\.?e|ph\.?d|ed\.?d|doctor|diploma?|degree|bsn|a\.?a\.?s?|asn|associate|certificate|high school|ged|ll\.?[bm]|[jm]\.?d|pharm\.?d|dnp|mbbs|mpa|mph|msw|abitur|pgce|a[- ]levels?|gcses?|hnd|btec|ib|licence|magister|ingeniero)\b/i;
  var SCHOOL = /\b(?:boces|university|colleges?|school|institute|academy|universidad(?:e|es)?|colegio|instituto|escuela|escola|faculdade|lycée|institut|scuola|istituto|uniwersytet|politechnika|akademia|szkoła|polytechnic|tafe|hogeschool|universiteit|universitet|skole|skola|högskolan|gymnasiet|høgskole|conservatory|hochschule|gymnasium|tech(?=,|$))\b|universit[éäà]/i;
  var CITY = /^[^,|\d\t]{2,45},\s*[A-Z]{2}(?:\s+\d{5}(?:-\d{4})?)?(?:\s*\((?:hybrid|remote|on[- ]?site)\))?$/i;
  var POSTCODE = /\b(?:(?:ACT|NSW|NT|QLD|SA|TAS|VIC|WA)\s+\d{4}|[A-Z]\d[A-Z]\s?\d[A-Z]\d|[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2})$/i;
  var COMPANY_FORM = /\b(?:sp\.?\s*z\s*o\.?\s*o|gmbh|inc|llc|ltd|corp|s\.?a|srl|bv|ab|oy|pty|co)\.?(?=,|$)/i;
  var PUBLIC_ORG = /^(?:city of |department of )|\b(?:authority|transit|district|county|department)$/i;
  function employerLine(s) { return PUBLIC_ORG.test(s) || COMPANY_FORM.test(s) || /,\s*[A-ZÀ-Þ\d][^,|:;]{1,40}$/.test(s); }
  function splitHead(s, keepAt) {
    if (!keepAt && (ROLE_WORD.test(s) || !/ at [a-z]/.test(s))) s = s.replace(/\s+at\s+/ig, '|');
    var parts = s.split(/\s*[|–—·•\t]\s*|\s+-\s+/).map(function (x) { return x.trim(); }).filter(Boolean);
    return parts.length ? parts : [s];
  }
  // Prefer a role at the end of a cell over a job word in a company name.
  var DEPARTMENT = /^(?:(?:fleet|field|global|corporate|regional|business) )?(?:finance|accounting|operations|business development|financial planning (?:&|and) analysis|lending|logistics|strategy|sales|engineering|manufacturing|communications|marketing|technology|human resources|legal|development|research|product|design|IT|HR)$/i;
  var CLINICAL = /^(?:CNA|LVN|LPN|RN|EMT|MA)(?:,\s*(?:PRN|ICU|ER|per diem|on call))?$/i;
  function companyOnly(s) {
    // A trailing town can be part of the same cell on the timeline.
    s = s.replace(/, [^,]+, [A-Z]{2}$/, '');
    return !ROLE_WORD.test(s) && !/[|·\t]|\s(?:at|@|[-–—])\s/i.test(s) &&
      (/^[^,]+, (?:inc|llc|ltd|corp|co)\.?$/i.test(s) || !/,/.test(s) && (COMPANY_FORM.test(s) ||
       /\b(?:studio|agency|industries|partners|holdings|enterprises|associates|group|company|records|radio|press|foods|clinic|school(?: district)?|apps|hospital|audio|media|publishing|brewery|bakery|bank|motors|logistics|trucking|transport|construction|builders)$/i.test(s)));
  }
  var PAY_GRADE = /\((?:GS|WG|WS|GL)-\d{4}-\d{1,2}\)$/i;
  function jobHead(s, dated, separateRole) {
    if (/^role:\s*\S/i.test(s)) return [s.replace(/^role:\s*/i, ''), ''];
    var employer = s.match(/^(?:employer|organi[sz]ation):\s*(.+)$/i);
    if (employer) return ['', employer[1]];
    // A printed column boundary is stronger than punctuation within either cell.
    var cells = s.split(/\s+·\s+/);
    if (cells.length === 2 && !CITY.test(cells[1]) && !DURATION.test(cells[1]) &&
        (ROLE_WORD.test(cells[0]) || !ROLE_WORD.test(cells[1].replace(/[A-Za-z]*[À-ž][A-Za-z]*/g, ' ')))) return cells;
    if (CLINICAL.test(s) || PAY_GRADE.test(s)) return [s, ''];
    if (dated && companyOnly(s)) return ['', s];
    var p = splitHead(s), comma = p.length === 1, role = -1;
    // A location can have its own column while role and employer share a cell.
    var pair = p[0].match(/^(.+?)\s+@\s+(.+)$/) || p[0].match(/^([^,]+)\s+\(([^():]+)\)$/) ||
      (p.length === 2 && !ROLE_WORD.test(p[1]) && p[0].match(/^(.+?),\s+(.+)$/));
    if (pair && (/ @ /.test(p[0]) || ROLE_WORD.test(pair[1]) !== ROLE_WORD.test(pair[2])) && !/^(remote|hybrid|on[- ]?site|contract|part[- ]time|full[- ]time)$/i.test(pair[2])) {
      p.splice(0, 1, pair[1], pair[2]);
    } else if (comma) {
      p = s.split(/,\s+/);
      var place = p.slice(-2).join(', ');
      if (CITY.test(place)) p.splice(-2, 2, place);
    }
    var city = CITY.test(p[p.length - 1]);
    for (var i = 0; i < p.length; i++) {
      if (ROLE_END.test(p[i])) { role = i; break; }
      if (role < 0 && ROLE_WORD.test(p[i])) role = i;
    }
    if (comma && role === 0 && p.length === 2 && (DEPARTMENT.test(p[1]) ||
        /^(?:(?:[\w-]+ ){0,3}(?:ICU|unit|shift)|ER|NICU|CVICU|PICU|PACU|ED|OR|telemetry|pediatrics|oncology|surgery|med[ -]surg|critical care|emergency|tax|backend|frontend)$/i.test(p[1]))) return [s, ''];
    if (comma && role === 0 && p.length >= 3 && /\bteacher\b/i.test(p[0]) && SCHOOL.test(p[2]) &&
        !SCHOOL.test(p[1]) && /\b(grade|year|math|science|history|english)\b/i.test(p[1])) p.splice(0, 2, p[0] + ', ' + p[1]);
    if (comma && p.length >= 2 && /^(?:.* )?(?:president|director|head|manager|vp)$/i.test(p[0]) &&
        DEPARTMENT.test(p[1]) && !CITY.test(p[2])) { p.splice(0, 2, p[0] + ', ' + p[1]); role = 0; }
    if (role < 0 && p.length > 1 && SCHOOL.test(p[1]) && !SCHOOL.test(p[0])) role = 0;
    // The builder prints role, employer, city, state on one dated row.
    if (role < 0 && city && dated && p.length === 3 && !COMPANY_FORM.test(p[1])) role = 0;
    if (city && (role < 0 || (p.length === 2 && !ROLE_END.test(p[role])))) return ['', p.join(', ')];
    if (role < 0) {
      if (/^remote$/i.test(p[p.length - 1])) return ['', p.join(', ')];
      if (comma && (!dated || separateRole || p.length !== 2 || POSTCODE.test(s) || COMPANY_FORM.test(p[0]) || /[()]/.test(s))) return [s, ''];
      role = 0;
    }
    return [p.splice(role, 1)[0], p.join(', ')];
  }
  function schoolHead(s, local) {
    // Only a leading degree can introduce a school with "at".
    var at = s.match(/^(.+?)\s+at\s+(.+)$/i), cm = s.split(/,\s+/);
    var p = at && DEGREE.test(at[1]) && !SCHOOL.test(at[1]) ? [at[1], at[2]] : splitHead(s, true);
    if (p.length === 2 && CITY.test(p[1]) && (SCHOOL.test(p[0]) || !DEGREE.test(p[0]))) return ['', p.join(', ')];
    if (p.length === 1 && cm.length > 1) {
      if (local && cm.length === 2 && !SCHOOL.test(cm[0]) && !CITY.test(s) && !DEGREE.test(cm[1])) return cm;
      if (!SCHOOL.test(cm[0]) && /(?:gymnasiet|skole|skola|universitet|högskolan|hogeschool|universiteit)\b/i.test(cm[1])) return [cm[0], cm.slice(1).join(', ')];
      for (var i = 1; i < cm.length; i++) {
        if (SCHOOL.test(cm[i]) && DEGREE.test(cm[0])) { p = [cm.slice(0, i).join(', '), cm.slice(i).join(', ')]; break; }
        if ((DEGREE.test(cm[i]) || ROLE_END.test(cm[i])) && SCHOOL.test(cm[0]) && !(i > 1 && CITY.test(cm.slice(i - 1).join(', ')))) {
          p = [cm.slice(i).join(', '), cm.slice(0, i).join(', ')]; break;
        }
      }
    }
    if (p.length > 1 && (!DEGREE.test(p[0]) || SCHOOL.test(p[0]) && !SCHOOL.test(p[1])) && DEGREE.test(p[1])) return [p[1], [p[0]].concat(p.slice(2)).join(', ')];
    if (p.length === 1 && (!DEGREE.test(s) || SCHOOL.test(s) && !/diploma|degree/i.test(s))) return ['', s];
    return [p[0], p.slice(1).join(', ')];
  }
  var DURATION = /^\(?(?:\d+\s*(?:years?|yrs?)(?:\s+\d+\s*(?:months?|mos?))?|\d+\s*(?:months?|mos?))\)?$/i;
  var JOB_NOTE = /^GS[- ]\d{4}[- ]\d{1,2}$|^(?:stack|tech stack|mos|afsc|rank|unit|deployments?|beds|bed count|contract(?: length)?|salary|hours per week|series|pay plan|grade|supervisor|okay to contact (?:this )?supervisor|duties\b[^:]*|city|website|client)\s*:/i;
  function dateRange(line) {
    var en = line.match(RX_RANGE);
    if (en && (!en.index || !/^\d{4}$/.test(en[1])) || !RX_YEAR.test(line)) return en;
    var other = line.match(SINCE_LOCAL) || line.match(RANGE_LOCAL);
    return other && (!en || other.index < en.index) ? other : en;
  }
  function rangeText(m) {
    return !m[2] || /^date$/i.test(m[2]) || /–\d{2}$/.test(m[0]) ? m[0] : m[1] + ' – ' + m[2];
  }
  function datedHead(line, edu, clients) {
    if (!edu && /^worked as /i.test(line) && RX_RANGE.test(line)) {
      line = line.replace(/^worked as (?:an? )?(.+?) from (?=\S)/i, '$1 | ').replace(/^([^|]+?) (?:at|with|for) (.+?) \| /i, '$1 | $2 | ');
    }
    // A right-hand date cell may contain a duration or an open-ended period.
    if (!edu) {
      var split = Math.max(line.lastIndexOf('|'), line.lastIndexOf('\t')), last = line.slice(split + 1).trim();
      // The employer may include a contract period. Use the separate date cell.
      if (split > 0 && /\)\s*$/.test(line.slice(0, split))) {
        var cell = last.match(RX_RANGE);
        if (cell && cell[0] === last) return { head: line.slice(0, split).trim(), dates: rangeText(cell) };
      }
      var periods = last.split(/\s*[,;&]\s*/);
      // "Late 2020 – Early 2022", "Sepember 2020 – December 2021" in the date column: the whole cell is the period
      if (split > 0 && /^(?:(?:early|mid|late)[ -]|(?:(?:se|oc|no|de)[a-z]{1,6}ber|jan[a-z]*ry|feb[a-z]*ry|(?:jan|feb|mar|apr|june?|july?|aug|sept?|oct|nov|dec)\.?|march|april|may|august) )\d{4}\s*[-–—]\s*(?:(?:early|mid|late)[ -]\d{4}|(?:[^\s\d]{3,10} )?\d{4}|now|present)$/i.test(last)) return { head: line.slice(0, split).trim(), dates: last.replace(/(\d{4})\s*[-–—]\s*/, '$1 – ') };
      if (split > 0 && periods.length > 1 && periods.every(function (p) { var m = p.match(RX_RANGE); return m && m[0] === p; })) return { head: line.slice(0, split).trim(), dates: last };
      if (split > 0 && (DURATION.test(last) || RX_OPEN.test(last) || /^\d{4}$/.test(last) && (/^employer:/i.test(line) || companyOnly(line.slice(0, split).trim())))) {
        return { head: line.slice(0, split).trim(), dates: last };
      }
    }
    if (!edu && !RX_YEAR.test(line) && /(?:years?|yrs?|months?|mos?)$/i.test(line) && (/ · |^(?:employer|organization|role):/i.test(line) || ROLE_WORD.test(line))) {
      var length = line.match(/\s+(\d+\s+(?:years?|yrs?|months?|mos?)(?:\s+\d+\s+(?:months?|mos?))?)$/i);
      if (length) return { head: line.slice(0, length.index), dates: length[1] };
    }
    // An abbreviated school year can look like an ISO month.
    var m = line.match(/\b((?:school|academic) years?\s+\d{4})\s*[-–—/]\s*(\d{2})\b/i) ||
      dateRange(line) || line.match(RX_TERM) || line.match(RX_OPEN) ||
      line.match(/\b(?:19|20)\d{2}(?:,\s*(?:19|20)\d{2})+\b/) || (/[-–—]\)?$/.test(line) && line.match(RX_UNTIL_NOW)), s = line, dates = '';
    if (m && !edu && line.slice(m.index + m[0].length) === '.' && /[,|@\t]|\sat\s/i.test(line) && !/^I\b/.test(line)) {
      line = line.slice(0, -1);
    }
    if (m && !edu && m.index && (/[.!?]$/.test(line) || /\b(?:from|between|during)\s*$/i.test(line.slice(0, m.index)) ||
        /^ [a-z]/.test(line.slice(m.index + m[0].length)))) return {};
    if (m) {
      dates = rangeText(m);
      if (!edu && /[-–—]$/.test(dates)) dates = dates.replace(/\s*[-–—]$/, ' – now');
      // Keep separate seasonal ranges together, without counting the gap.
      var tail = line.slice(m.index + m[0].length);
      if (!edu && m.index && DURATION.test(tail.trim())) { dates += ' ' + tail.trim(); tail = ''; }
      while (/^;\s*/.test(tail)) {
        var rest = tail.replace(/^;\s*/, ''), period = dateRange(rest);
        if (!period || period.index || !period[2] || !/^(?:;|$)/.test(rest.slice(period[0].length))) break;
        dates += '; ' + period[1] + ' – ' + period[2];
        tail = rest.slice(period[0].length);
      }
      s = (line.slice(0, m.index).replace(/\s+\/\s*$/, '') + tail).replace(/\(\s*\)/, '');
      if (!edu && !COMPANY_FORM.test(s.trim())) s = s.replace(/\.\s*$/, '');
    } else if ((m = line.match(RX_SHORT))) {
      dates = m[1].replace(/\s*[-—]\s*/, '–'); s = line.slice(0, m.index);
    } else if (edu && (m = line.match(/^((?:19|20)\d{2})\s+:?\s*(?=[A-Za-zÀ-ž])/))) {
      dates = m[1]; s = line.slice(m[0].length);
    } else if ((m = line.match(RX_START))) {
      dates = m[1]; s = line.slice(m[0].length);
    } else if ((m = line.match(RX_END)) && !POSTCODE.test(line) && (edu || clients || !m.index || !/^\d{4}$/.test(m[1]) || ROLE_WORD.test(line) || /^(employer|organization|role):| · /i.test(line))) {
      dates = m[1]; s = line.slice(0, m.index);
    }
    return { head: s.replace(EMPTY_COMMAS, ',').replace(/^[:：,|–—\-·•\s]+|[,|–—\-·•\s]+$/g, ''), dates: dates.replace(/\s+/g, ' ') };
  }
  // The next role can confirm an employer when the date comes first.
  function employerFirst(lines, i, d) {
    var next = lines[i + 1];
    if (!next || MARK.test(next) || ROLE_WORD.test(d.head) || !employerLine(d.head)) return false;
    if (!ROLE_WORD.test(next) && !(PUBLIC_ORG.test(d.head) && !RX_YEAR.test(next))) return false;
    var prev = lines[i - 1] || '', m = (d.dates ? lines[i] : prev).match(RX_RANGE);
    return m && ((!m.index && (d.dates || m[0] === prev)) || (d.dates && RX_RANGE.test(next)));
  }
  // A quota or an award year is evidence under a role, not an appointment.
  var JOB_RESULT = /^(?:promoted (?:from|to)\b|fy\s*\d{2,4}\b|quota:|top [\w ]+ \d{4}$|[^,|\t]*\b(?:club|award|of the year|performer)\s+\d{4}$|.*\b(?:reached|sold|won|exceeded|closed)\b.*\bin \d{4}$)/i;
  function entryRows(lines, edu, clients, local) {
    var service = '', rank = /^(.+ \([EWO]-?\d{1,2}\)),\s*(.+)$/i;
    return lines.map(function (line, i) {
      if (MARK.test(line)) return {};
      if (JOB_NOTE.test(line) || !edu && i && JOB_RESULT.test(line) && !RX_RANGE.test(line)) return { note: true };
      if (!edu && DURATION.test(line)) return { duration: line };
      // A transcript can put a mark in the column after the graduation year.
      var mark = edu && line.match(/(?:\s+[-–—|]\s+|\t)((?:\d+(?:\.\d+)?\s*(?:%|C?GPA)|C?GPA:?\s*\d+(?:\.\d+)?)(?:\/\d+(?:\.\d+)?)?)$/i);
      var honor = edu && line.match(/,?\s+((?:(?:magna|summa) )?cum laude|\((?:first|second|third) class(?: upper| lower)?\))$/i);
      // A placement length and a seasonal qualifier describe the role.
      var hours = !edu && line.match(/\s*(\([\d,]+ (?:hours?|hrs?\.?)\))$/i);
      var season = !edu && line.match(/\((seasonal|part[- ]time|full[- ]time|temporary),\s*(?=\d{4})/i);
      if (hours && RX_RANGE.test(line)) line = line.slice(0, hours.index);
      else hours = null;
      if (season && RX_RANGE.test(line)) line = line.replace(season[0], '(');
      else season = null;
      var d = datedHead(mark || honor ? line.slice(0, (mark || honor).index) : line, edu, clients);
      // A squeezed employer-city separator still precedes a state code and a date row.
      if (!edu && !d.dates && i && ROLE_WORD.test(lines[i - 1]) && RX_RANGE.test(lines[i + 1])) {
        d.head = d.head.replace(/([a-z])-([A-Z][A-Za-z ]+, [A-Z]{2})$/, '$1, $2');
      }
      if (honor && !d.dates) d = datedHead(line, edu, clients);
      // An overall period of service covers several individually dated postings.
      if (hours && d.dates && !d.head) d.hours = hours[1];
      if (!edu && d.dates && /\b(army|navy|corps|guard|air force|space force|reserve)$/i.test(d.head) && rank.test(lines[i + 1]) && RX_RANGE.test(lines[i + 1])) {
        service = d.head; return { skip: true };
      }
      if (service && d.dates && !rank.test(d.head)) service = '';
      if (!edu && d.dates && DURATION.test(d.head)) {
        d.profile = /·/.test(line);
        if (!d.profile) d.dates += ' ' + d.head;
        d.head = ''; d.timed = true;
      }
      d.tenure = d.dates && /\([^()]*\d{4}[^()]*\)$/.test(line);
      d.short = d.head && line.length <= 100 && (!/[.!?;]$/.test(line) || COMPANY_FORM.test(line));
      if (d.head && (d.short || d.dates)) {
        var separate = ROLE_END.test(lines[i - 1]) || ROLE_END.test(lines[i + 1]);
        var p = edu ? schoolHead(d.head, local) : employerFirst(lines, i, d) ? ['', d.head] : jobHead(d.head, d.dates, separate);
        if (service && d.dates) { var post = d.head.match(rank); p = [post[1], service + ', ' + post[2]]; }
        // In a localized job list the position need not contain an English job word.
        if (!edu && local && !/[|\t]/.test(d.head) && (d.dates || !CITY.test(d.head) &&
            (dateRange(lines[i + 1] || '') || RX_YEAR.test(lines[i - 1]) && datedHead(lines[i - 1]).head === ''))) {
          var pair = d.head.match(/^([^,]+),\s*(.+)$/);
          if (pair && !COMPANY_FORM.test(pair[1])) p = [pair[1], pair[2]];
        }
        if (edu && local && !d.dates && !p[0] && !SCHOOL.test(d.head) && !RX_YEAR.test(lines[i + 1]) && RX_YEAR.test(lines[i + 2]) &&
            !datedHead(lines[i + 2]).head) p = [d.head, ''];
        if (!edu && local && !d.dates && (employerLine(d.head) || /\t/.test(lines[i + 1]) && !ROLE_WORD.test(d.head)) && RX_YEAR.test(lines[i + 1]) && datedHead(lines[i + 1]).head) p = ['', d.head];
        if (hours || season) p[0] = (p[0] + ' ' + (hours ? hours[1] : '(' + season[1] + ')')).trim();
        d[edu ? 'what' : 'role'] = p[0]; d.org = p[1];
        var note = edu && d.what && d.org.match(/,\s*(GPA\b.+)$/i);
        if (note) { d.what += ', ' + note[1]; d.org = d.org.slice(0, note.index); }
        if (honor && d.dates) d.what = [d.what, honor[1]].filter(Boolean).join(', ');
        if (mark) d.what = [d.what, mark[1]].filter(Boolean).join(', ');
      }
      return d;
    });
  }
  // A company heading owns the dated titles below it, even without bullets.
  function datedRole(rows, i) {
    var a = rows[i], b = rows[i + 1], title = a, date = a;
    if (!a) return;
    if (!a.dates) date = b;
    else if (!a.head) title = b;
    if (!date || !date.dates || date.timed || !title || !title.role || !(ROLE_WORD.test(title.role) || CLINICAL.test(title.role))) return;
    // Only within a company group can a department qualify a dated title.
    if (title.org && (!/^(?:.* )?(?:president|director|head|manager|vp), /i.test(title.head) ||
        !DEPARTMENT.test(title.org))) return;
    if (date !== title && (date.head || title.dates)) return;
    return { role: title.head, dates: date.dates, end: i + (date === title ? 1 : 2) };
  }
  function dutySentence(s) { return /^[A-Za-z]+(?:ed|ing) [a-z]+ [a-z]+/.test(s); }
  function companyRow(row) {
    return row && row.short && !dutySentence(row.head) && !ROLE_WORD.test(row.head) && (row.org || employerLine(row.head) || /^[A-ZÀ-Þ][^:;,]*$/.test(row.head) && !/ [a-z]+$/.test(row.head));
  }
  function groupedRole(rows, i, group) {
    var first = rows[i], org = companyRow(first), next = rows[i + 1];
    // Repeated employer-first rows can use local abbreviations for the next position.
    if (first.short && !first.dates && !/ [a-z]+$/.test(first.head) && next && next.dates &&
        (CLINICAL.test(next.head) || group && /^[A-Z]{2,6}(?:, [\w -]{2,14}| \([\w -]+\))?$/.test(next.head))) {
      var employer = first.head.replace(/\t/g, ', ');
      return { job: { role: next.head, org: employer, dates: next.dates, text: '' }, group: employer, end: i + 2 };
    }
    // A range before an employer may belong to the next title. A range in
    // parentheses after the employer can span several individually dated roles.
    var span = rows[i + 2];
    var scope = org && (first.dates || span && span.dates && !span.head) && next && !next.dates && /(?:^\$[\d.]|[\d,]+ employees?\b|\brevenue\b)/i.test(next.head);
    if (org && first.dates && !first.tenure && next && !scope && (!next.dates || !ROLE_WORD.test(next.role))) return;
    if (org) group = first.org && !first.role ? first.org : first.head.replace(/\t/g, ', ');
    var title = group && datedRole(rows, i + (scope ? (first.dates ? 2 : 3) : org ? 1 : 0));
    if (!title) return;
    // A role-first row can supply its own employer, ending the previous group.
    if (!org && companyRow(rows[title.end]) && !datedRole(rows, title.end + 1)) return;
    return { job: { role: title.role, org: group, dates: title.dates, text: scope ? next.head : '' }, group: group, end: title.end };
  }
  // A company total introduces a group. Each role still has its own date range.
  function jobBlock(rows, i, group) {
    var a = rows[i], b = rows[i + 1];
    if (!b || !a.short || a.dates) return;
    var reuse = group && b.timed, total = b.duration;
    if (group && !reuse && !total && / [a-z]+$/.test(a.head)) return;
    var pos = i + (reuse ? 0 : total ? 2 : 1), role = rows[pos], date = rows[pos + 1];
    if (!date || !date.dates || date.head || !(date.timed || total || reuse) || !role.short || role.dates) return;
    var org = reuse ? group : a.head, place = rows[pos + 2], end = pos + 2;
    // A copied profile puts the role first. The PDF puts the company first.
    if (date.profile && !reuse && !total && (ROLE_WORD.test(a.head) || !ROLE_WORD.test(role.head) || /·/.test(role.head))) {
      org = role.head.replace(/\s*·\s*(?:full-time|part-time|contract|internship)$/i, '');
      role = a;
    }
    if (place && place.short && !place.dates && !ROLE_WORD.test(place.head) && !/ [a-z]+$/.test(place.head) &&
        !(rows[end + 2] && rows[end + 2].timed)) {
      org += ', ' + place.head; end++;
    }
    return { job: { role: role.head, org: org, dates: date.dates, text: '' },
      group: total ? a.head : reuse ? group : '', end: end };
  }
  // A date row bounds three short lines. The city follows the employer.
  function stackedJob(rows, i) {
    var end = i + 3, first = rows[i];
    if (!rows[end]) return;
    var street = !first.dates && /^\d+\s/.test(rows[i + 2].head);
    if (street && CITY.test(rows[end].head)) end++;
    var date = first.dates ? first : rows[end];
    if (!date || !date.dates || date.head || date.timed) return;
    if (first.dates) i++;
    var a = rows[i], b = rows[i + 1], c = rows[i + 2];
    if (!a.short || !b.short || !c.short || a.dates || b.dates || c.dates) return;
    var address = street || (CITY.test(c.head) && rows[end + 1] && rows[end + 1].note);
    var titleFirst = address || ROLE_WORD.test(a.head) || TOWN_STATE.test(c.head) && !ROLE_WORD.test(b.head), middle = !titleFirst && ROLE_WORD.test(b.head);
    if (first.dates && (!titleFirst || a.org) || !titleFirst && !companyRow(a)) return;
    var role = titleFirst ? a.head : middle ? b.head : c.head;
    var org = titleFirst ? b.head : a.head, city = titleFirst || middle ? c.head : b.head;
    if (headingOf(org) && !TOWN_STATE.test(city) || headingOf(city) || /@/.test(org)) return;
    if (first.dates && employerLine(org) && employerLine(city) && !CITY.test(city)) return;
    if (!address && !TOWN_STATE.test(city) && (!ROLE_WORD.test(role) || ROLE_WORD.test(city))) return;
    if (!address && !CITY.test(city) && (!/^[A-ZÀ-Þ][^0-9@:;|\t]{1,55}$/.test(city) || / [a-z]+$/.test(city))) return;
    if (street && end === i + 4) city += ', ' + rows[end - 1].head;
    return { job: { role: role, org: org + ', ' + city, dates: date.dates, text: '' }, end: end + 1 };
  }
  // Keep a school's metadata with its name. Jobs have a separate text box.
  function locationNote(cur, line, edu) {
    var m = line.match(/^city:\s*([^|\t]+)(?:[|\t]\s*country:\s*([^|\t]+))?(?:[|\t]\s*(.*))?$/i);
    if (!m) return line;
    cur.org += ', ' + m[1].trim() + (m[2] ? ', ' + m[2].trim() : '');
    if (edu && m[3]) cur.org += ' | ' + m[3];
    return edu ? '' : m[3];
  }
  function fillEntry(cur, d, next, edu, group) {
    var A = edu ? 'what' : 'role', s = d.head;
    var dated = cur.dates;
    if (d.dates) cur.dates = d.dates;
    if (d.hours) cur.role = [cur.role, d.hours].filter(Boolean).join(' ');
    if (!s) return group;
    s = s.replace(/\t/g, ', ');
    if (!cur[A] && !cur.org) {
      cur[A] = d[A]; cur.org = d.org;
      if (cur.org || !(edu ? DEGREE : ROLE_WORD).test(s)) group = '';
      else if (group && d.dates && (!next.short || next.dates || !employerLine(next.head))) cur.org = group;
    } else if (!cur[A]) {
      cur[A] = s;
      if (d.dates) group = cur.org;
    } else if (!edu && !dated && (!ROLE_WORD.test(cur.role) || /\b(?:coast|national) guard$/i.test(cur.role)) && ROLE_WORD.test(s)) {
      cur.org = cur.role; cur.role = s;
      if (CITY.test(d.org)) { cur.org += ', ' + d.org; cur.role = d.role; }
      // Only carry an employer printed as a separate heading above a dated role.
      if (d.dates) group = cur.org;
    } else cur.org = d.org && !d[A] ? d.org : s;
    return group;
  }
  // Semicolons can separate successive posts, or two seasons of the same post.
  function promotions(org, line) {
    if (!line || !/\);\s*\S/.test(line) || MARK.test(org) || RX_RANGE.test(org)) return;
    var jobs = line.split(/;\s*/).map(function (s) {
      var d = datedHead(s);
      if (d.head && d.dates && !MARK.test(s)) return { role: d.head, org: org, dates: d.dates, text: '' };
    });
    if (jobs.every(Boolean)) return jobs;
  }
  function entries(lines, edu, left, clients, local) {
    var out = [], cur = null, group = '', A = edu ? 'what' : 'role', bullet = false, skip = 0;
    var rows = entryRows(lines, edu, clients, local);
    lines.forEach(function (line, i) {
      if (i < skip || rows[i].skip) return;
      var posts = !edu && promotions(line, lines[i + 1]);
      if (posts) {
        out = out.concat(posts); cur = posts[0]; group = ''; bullet = false; skip = i + 2; return;
      }
      var block = !edu && (!cur || cur.dates && cur.role && cur.org || cur.text) && (groupedRole(rows, i, group) || jobBlock(rows, i, group) || stackedJob(rows, i));
      if (block) { out.push(block.job); cur = block.job; group = block.group || ''; bullet = false; skip = block.end; return; }
      var point = MARK.test(line), body = line.replace(MARK, '').replace(/\t/g, ' ');
      var d = rows[i], s = d.head, next = rows[i + 1] || {}, after = rows[i + 2] || {};
      // A dated institution on the next line leaves the subject with the title.
      if (!edu && d.role && !d.dates && ROLE_WORD.test(d.role) && next.dates && next.head &&
          !(i && rows[i - 1].dates && !rows[i - 1].head) && !/^\d/.test(lines[i + 1]) &&
          (SCHOOL.test(next.head) || companyOnly(next.head)) && !ROLE_WORD.test(next.head)) {
        d.role = s; d.org = next.head.replace(/\t/g, ', '); d.dates = next.dates; skip = i + 2;
      }
      // A second row with employer and city leaves the entire first cell for the role.
      if (d.role && d.org && d.dates && next.org && !next.role && !next.dates && /\t/.test(next.head)) { d.role = s; d.org = ''; }
      if (!edu && d.dates && !s && cur && !cur.dates && rows[i - 1].note) { cur.dates = d.dates; return; }
      if (!edu && d.org && !d.role && d.dates && next.dates && next.role && ROLE_WORD.test(next.role) && !next.org &&
          !(cur && cur.role && !cur.org && !cur.dates)) { group = d.org; return; }
      if (edu && /^(?:relevant )?coursework\b/i.test(body)) {
        // Only continue a compact degree line with inline academic details.
        if (!cur || !DEGREE.test(lines[i - 1]) || !/\b(minor|major|gpa)\b/i.test(lines[i - 1]) ||
            [cur.what, body, cur.org, cur.dates].join(', ').length > 2 * T.LINE) { left.push(body); return; }
        point = true;
      }
      if (edu && cur && (point || /^(?:(?:cumulative )?gpa|honou?rs|minor|major|concentration|thesis)\b/i.test(line))) {
        if (!cur.what && cur.org) cur.org += ', ' + body;
        else cur.what = [cur.what, body].filter(Boolean).join(', ');
        return;
      }
      if (cur && cur.org && d.note) { body = locationNote(cur, line, edu); if (!body) return; }
      if (!edu && (CITY.test(s) || /^(remote|hybrid|on[- ]?site)$/i.test(s))) {
        if (cur && !cur.text && cur.org && !(cur.dates && d.dates)) {
          cur.org += ', ' + s; cur.dates = d.dates || cur.dates; return;
        }
        if (d.dates && next.role && next.org && !next.dates) {
          next.org += ', ' + s; next.dates = d.dates; return;
        }
      }
      // Look ahead for the other half of a heading, even after unmarked prose.
      var paired = d.short && ((next.dates && !(next[A] && next.org)) || (next.short && after.dates && !after.head));
      if (paired && !edu && dutySentence(s) && ROLE_WORD.test(next.head)) paired = false;
      var wrap = !point && cur && cur.text && bullet && !/[.!?]$/.test(cur.text) && !d.dates && !(paired && d.org) &&
        (/^[a-z]/.test(line) || /^(and|on|for|from|in|to|of|by|with|across|at|through|using)\b/i.test(line));
      if (wrap) { cur.text += ' ' + body; return; }
      var pending = !cur || (!cur.text && !(cur[A] && cur.org && cur.dates));
      if (pending && !edu && cur && cur.role && cur.dates && /^[^,]+, (?:every|on|after|before|during) /i.test(s)) pending = false;
      var starts = cur && cur.text && !/^[a-z]/.test(line) && (d.org || ROLE_END.test(line) || MARK.test(lines[i + 1]));
      var betweenRoles = group && (after.timed || (next.dates && next.role && !next.org && / [a-z]+$/.test(s) && !employerLine(s)));
      var header = d.dates || (d.short && !betweenRoles && (pending || paired || starts));
      if (!cur || (header && (cur.text || (cur.dates && (d.dates || clients && paired)) || (cur[A] && cur.org && s)))) {
        cur = edu ? { what: '', org: '', dates: '' } : { role: '', org: '', dates: '', text: '' };
        out.push(cur); bullet = false;
      }
      if (header) group = fillEntry(cur, d, next, edu, group);
      else if (edu) cur.what = [cur.what, body].filter(Boolean).join(', ');
      else { cur.text += (cur.text ? '\n' : '') + body; bullet = point; }
    });
    return out.filter(function (x) {
      if (x[A] || x.org || x.text) return true;
      if (x.dates) left.push(x.dates);
      return false;
    });
  }
  // Contacts and personal details.
  function nameCase(s) {
    if (s !== s.toUpperCase()) return s;
    return s.toLowerCase().replace(/(^|[ "'“‘’.-])[a-zà-ž]/g, function (x) { return x.toUpperCase(); })
      .replace(/\bMc[a-z](?=[a-z]{2})/g, function (x) { return 'Mc' + x.charAt(2).toUpperCase(); });
  }
  function jobHeadline(line) {
    if (/^[^,|@:]+,\s+[^,|@:\d]+$/.test(line) && (ROLE_END.test(line.split(',')[0]) || /\b(?:candidate|student|graduate|fellow)$/i.test(line.split(',')[0])) && !CITY.test(line)) return true;
    return /\||\s\/\s/.test(line) && ROLE_WORD.test(line) && !/[@\d:：]/.test(line) && !URLISH.test(line) &&
      line.split(/\||\s\/\s/).every(function (x) { return x.trim() && !personalAddress(x.trim(), false); });
  }
  // Require a full name, not a shared surname or a fragment of the email domain.
  function contactName(line, ids) {
    var base = line.replace(CREDENTIAL, '');
    if (!/^[A-ZÀ-Þ][A-Za-zÀ-ž.'’-]+(?: +[A-Za-zÀ-ž.'’-]+)+$/.test(base)) return false;
    var words = base.toLowerCase().replace(/['’.]/g, '').split(/[ -]+/), key = words.join('');
    return ids.some(function (id) {
      var handle = id.toLowerCase().split(/[+@]/)[0];
      if (handle.indexOf('/') >= 0) handle = handle.split('/')[2].split('-').slice(0, words.length).join('');
      handle = handle.replace(/[._-]/g, '').replace(/\d+$/, '');
      return handle === key || words.length === 2 && handle === words[1] + words[0];
    });
  }
  // A single name needs a neighboring title. Do not mistake a surname like Cook for a job.
  function nameAndTitle(lines, out) {
    var a = lines[0], b = lines[1], single = /^[A-ZÀ-Þ][A-Za-zÀ-ž'’-]+$/;
    if (!b || out.title || /[@:·•\t]/.test(a + b) || /\d/.test(a)) return;
    var ids = lines.slice(2).join(' ').match(/[\w.+-]{1,128}@[\w.-]+|linkedin\.com\/in\/[\w.-]+/ig) || [];
    var first = contactName(a, ids), second = contactName(b, ids);
    if (CREDENTIAL.test(a) && ROLE_WORD.test(b) && !second && a.indexOf(',') > 0 &&
        ids.some(function (x) { return x.split('@')[0].toLowerCase() === a.split(' ')[0].toLowerCase(); })) first = true;
    var title = first ? b : a;
    if (first !== second && ROLE_WORD.test(title) && (!personalAddress(title) || jobHeadline(title))) {
      out.title = title;
      if (second) lines.shift();
      else lines.splice(1, 1);
      return;
    }
    if (single.test(a) && (!ROLE_WORD.test(a) || single.test(b)) && ROLE_WORD.test(b) && !/[.!?]$/.test(b)) {
      out.name = nameCase(lines.shift());
    } else if ((ROLE_END.test(a) || jobHeadline(a)) && !ROLE_WORD.test(b) &&
        /^[A-ZÀ-Þ][A-Za-zÀ-ž'’. -]+$/.test(b) && !personalAddress(b, true) && !PRIVATE_LINE.test(b)) {
      out.title = lines.shift();
      if (single.test(b)) out.name = nameCase(lines.shift());
    }
  }
  var CREDENTIAL = /(?:,\s*(?:[A-Za-z]+[®™]|[JjSs][Rr]\.?|[Ee]sq\.?|[A-Z][a-z]?\.?[A-Z][a-z]*\.?|[A-Z.]{2,8}|[A-Z][a-z]+[A-Z]+|[A-Z]+-[A-Z]+|[A-Z]{2,8}(?: [A-Z+]{2,8}){1,3})){1,6}$/;
  var TOWN_STATE = /^[A-ZÀ-Þ][^,\d|]{1,40} (?:AL|AK|AZ|AR|CA|CO|CT|DE|DC|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)(?: \d{5})?$/;
  function personalAddress(s, first) {
    if (POSTCODE.test(s) || /\((?:GMT|UTC)[+-]\d{1,2}(?::\d\d)?\)$/i.test(s) || /,\s*(?:[a-z ]+ \d{5}(?:-\d{4})?|UAE|USA)$|^\d{1,6}\s+\S|^p\.?\s*o\.? box\b|(?:stra[sß]s?e|weg|platz|gasse|allee)\s+\d+\w?$|\d+\w?,\s*\d{4,6}\s+\S/i.test(s)) return true;
    var base = s.replace(CREDENTIAL, '');
    if (first && / /.test(base) && /^,\s*(RN|JD|MD|II|Jr|Sr|BA|BS|MA|MS|DO|PE|RA)$/i.test(s.slice(base.length))) return false;
    return CITY.test(s) || /^[A-ZÀ-Þ][^,\d|]+, (NSW|QLD|ACT|VIC|TAS)$/.test(s) || TOWN_STATE.test(s) || /^(remote|hybrid|open to relocation)$/i.test(s) || (base === s && /^[^,\d]{2,35},\s*[^,\d]{2,25}$/.test(s));
  }
  // Search only the contact block. A reference's phone and a project URL belong
  // to those entries even when the applicant has no phone or personal website.
  var CONTACT_FIELD = { name: 'name', 'full name': 'name', address: 'place', location: 'place', position: 'title', 'job title': 'title', phone: 'phone' };
  var PRIVATE_LINE = /^(?:sex|date of birth|dob|nationality|father(?:['’]s)? name|(?:country of )?citizenship|veterans?['’]? preference|highest grade(?: held)?|(?:security )?clearance)\b|^\[?(?:profile |passport )?(?:photo|photograph|picture)(?: of (?:the )?applicant)?\]?$/i;
  // Keep pronouns and alternate names for review without changing the printed name.
  function headerNotes(lines, left) {
    var pronouns = /(?:^|[\s|•·,]+)((?:pronouns?\s*:\s*)?[\[(]?(?:he|she|they|him|her|them)(?:\s*\/\s*(?:he|she|they|him|her|them|theirs|hers|his))+[\])]?)(?=\s*(?:[|•·]|$))/i;
    return lines.map(function (line, i) {
      line = line.replace(/^((?:(?:your|street|full) )?address (?:is )?(?:not (?:required|needed)|optional)\.)\s*/i, function (s, note) { left.push(note); return ''; });
      line = line.replace(/^([^:\t]+:)\t+/, '$1 ');
      line = line.replace(/\bORCID(?:\s+iD)?\s*:?\s*(\d{4}-\d{4}-\d{4}-\d{3}[\dX])\b/ig, 'orcid.org/$1');
      if (!/[|•·]/.test(line) && (/^pronouns?\s*:/i.test(line) || i && /^preferred name\s*:/i.test(line))) { left.push(line); return ''; }
      return line.replace(/^preferred name\s*:/i, 'Name:').replace(pronouns, function (all, note) { left.push(note); return ''; });
    }).filter(Boolean);
  }
  function contactTown(line) {
    if (ROLE_WORD.test(line.split(/[,|·•]/)[0])) return line;
    return line.replace(/^([A-ZÀ-Þ][a-zà-ž'-]+(?: [a-zA-ZÀ-ž'-]+){0,3})\s*[,|·•]\s*(?=[+\d(]|[\w.-]+@)/, 'Address: $1 | ');
  }
  function contactLabel(part) {
    return part.replace(/^(?:day(?:time)? phone|whatsapp|correo(?: electr[oó]nico)?|courriel|correio eletr[oôó]nico|e-post|epost|telefoon|telefoonnummer|mobiel|tlf\.?|posta elettronica|poczta elektroniczna|mail|tel[eé]fono|tel[eé]fone|celular|m[oó]vil|téléphone|t[eé]l\.?|portable|cellulare|telefon(?: komórkowy)?|mobil|handy)\s*:\s*/i, '')
      .replace(/^(?:direcci[oó]n|domicilio|adresse|endere[cç]o|morada|indirizzo|anschrift|adres|woonplaats|ort|by|sted|adress|bosted)\s*:\s*/i, 'Address: ');
  }
  // In a localized header, a title can precede the town. Prefer an explicit
  // address or the last standalone place next to the contact information.
  function bareTown(lines) {
    var town = '';
    lines.slice(1).some(function (line) {
      if (/^(?:address|city):/i.test(contactLabel(line)) || personalAddress(line) && !line.match(PHONE)) {
        town = ''; return true;
      }
      if (/^[A-ZÀ-Þ][a-zà-ž'-]+(?: [A-ZÀ-Þ][a-zà-ž'-]*)?$/.test(line) && !ROLE_WORD.test(line) && !headingOf(line)) town = line;
    });
    return town;
  }
  function headerTown(lines, out, local) {
    var town = local || out.name && out.title ? bareTown(lines) : '';
    // With no email or phone, a profile can end with just the city.
    var last = lines.length === 3 && !out.title && (ROLE_WORD.test(lines[1]) || / \| /.test(lines[1])) &&
      !/[@\d:]/.test(lines[1]) && /^[A-ZÀ-Þ][A-Za-zÀ-ž'’., -]+$/.test(lines[2]) && !/[.!?]$/.test(lines[2]) && !ROLE_WORD.test(lines[2]);
    nameAndTitle(lines, out);
    if (last) {
      out.place = lines.pop();
      if (!out.title) out.title = lines.pop();
    }
    return town;
  }
  function contactPlace(s, line, out, contact) {
    if (!out.name || ROLE_WORD.test(s)) return false;
    if (contact && !out.place && (out.email || out.phone) && !/[;!?]$/.test(s)) return true;
    if (out.title && / · /.test(line) && URLISH.test(line) && /^[A-ZÀ-Þ][A-Za-zÀ-ž'’ ,.-]+$/.test(s)) return true;
    return (out.title || / · /.test(line)) && line.match(EMAIL) &&
      /^[A-ZÀ-Þ][A-Za-zÀ-ž'-]+(?: (?:de |del |am )?[A-ZÀ-Þ][A-Za-zÀ-ž'-]+){0,3}$/.test(s);
  }
  function contacts(lines, out, left, local) {
    var links = [], intro = [], url = new RegExp(URLISH.source, 'gi');
    lines = headerNotes(lines, left);
    var town = headerTown(lines, out, local);
    var keep = function (k, s) {
      if (!out[k]) out[k] = s;
      else if (out[k] !== s) left.push(s);
      return ' ';
    };
    lines.forEach(function (line) {
      if (!out.name) line = line.replace(/^(?:r[eé]sum[eé]|cv|curriculum vitae)(?:\s+of\s+|\s*[:–—-]\s*)/i, '');
      var title = line.replace(/^(position|job title)\s*[:：]\s*/i, '');
      if ((out.name || title !== line) && !out.title && jobHeadline(title)) { out.title = title; return; }
      if (local && out.name && !out.place && line.match(EMAIL)) line = contactTown(line);
      var years = line.match(/^([^,]+),\s*(\d+\+? years?\b.*)$/i);
      if (years && out.name && !out.title && ROLE_WORD.test(years[1]) && !/[@|•]/.test(line)) { out.title = years[1]; intro.push(years[2]); return; }
      var parts = line.split(/\s*[|•·\t]\s*|\s+[./]\s+/);
      if (/^\d{1,6} [A-Za-z]/.test(parts[0]) && (CITY.test(parts[1]) || TOWN_STATE.test(parts[1]))) left.push(parts.shift());
      var contact = out.name && / · /.test(line) && (line.match(EMAIL) || line.match(PHONE));
      parts.forEach(function (part) {
        part = contactLabel(part);
        if (/^(?:(?:active |current )?(?:top )?secret clearance|compact licen[cs]e \([A-Z]{2}\)|licen[cs]e [A-Z]+\d+)$/i.test(part)) {
          out.cert.push({ name: part, org: '', date: '' }); return;
        }
        if (/^@[\w.-]+$/.test(part)) { links.push(part); return; }
        if (/^\d{2} \d{2} \d{2} \d{2}$/.test(part) || (local || contact) && /^(?:\d{3} \d{2} \d{3}|\d{4} \d{4}|\+\d{1,3} \d{3} \d{4})$/.test(part) && !RX_RANGE.test(part)) { keep('phone', part); return; }
        if (PRIVATE_LINE.test(part)) { left.push(part); return; }
        var label = part.match(/^([a-z ]+?)\s*[:：]\s*(.+)$/i), field = label && CONTACT_FIELD[label[1].toLowerCase()];
        if (typeof field === 'string' && !/\s\w+\s*:/.test(label[2])) {
          var value = label[2].trim(), baseName = value.replace(CREDENTIAL, '');
          if (field === 'phone') value = value.replace(/\s*\((mobile|home|work)\)$/i, '');
          keep(field, field === 'name' ? nameCase(baseName) + value.slice(baseName.length) : value);
          return;
        }
        var s = part.replace(EMAIL, function (x) { return keep('email', x); })
          .replace(url, function (x) { x = shortLink(x); if (links.indexOf(x) < 0) links.push(x); return ' '; })
          .replace(PHONE, function (x) { return (x.replace(/\D/g, '').length >= 9 || /\((work|mobile|home)\)/i.test(part)) && !RX_RANGE.test(x) ? keep('phone', x) : x; });
        if (s !== part) s = s.replace(/\((mobile|home|work|linkedin|company|personal|portfolio)\)/gi, ' ')
          .replace(/\b(?:e-?mail(?: address)?|phone(?: number)?|tel(?:ephone)?|cell|mobile|home|work|orcid|linkedin|github|website|portfolio|web|url)\.?\s*(?:[:：]|$)/gi, ' ').replace(/^[\s,;:/–—-]+|[\s,;:/–—-]+$/g, '').trim();
        s = s.trim();
        if (!s) return;
        if (/^(city|country):\s*\S/i.test(s)) { out.place = [out.place, s.replace(/^\w+:\s*/, '')].filter(Boolean).join(', '); return; }
        if (/^(department|faculty|division|school) of\b/i.test(s)) {
          if (/,\s*[^,]+,\s*[A-Z]{2}(?: \d{5})?$/.test(s)) keep('place', s);
          else intro.push(s);
          return;
        }
        var base = s.replace(CREDENTIAL, ''), suffix = s.slice(base.length);
        if (personalAddress(s, !out.name) || out.name && s === town || parts.length > 1 && contactPlace(s, line, out, contact)) {
          if (!out.place || (/^\d|^p\.?\s*o\.? box| \d+\w?$/i.test(out.place) && out.place.indexOf(s) < 0)) out.place = [out.place, s].filter(Boolean).join(', ');
          else if (s !== out.place) left.push(s);
        } else if (!out.name && base.length < 65 && /^[^\d\s,;:!?()[\]@|/]+(?: +[^\d\s,;:!?()[\]@|/]+){1,6}$/.test(base.replace(/[(\[]([a-zÀ-ž'’-]+)[)\]]/i, '$1')) &&
            (!/[.]$/.test(base) || /\b(?:jr|sr|[a-z])\.$/i.test(base)) && !MARK.test(s)) {
          out.name = nameCase(base) + suffix;
        } else if (!out.title && s.length <= 70 && !/[.!?;]$/.test(s) && !MARK.test(s) && !intro.length && !/\d[%$]|\$\d/.test(s)) out.title = s;
        else if (s !== out.name && s !== out.title) intro.push(s);
      });
    });
    out.links = links.join(', ');
    return intro;
  }
  // The profile page has its own navigation and employment badges.
  function profilePage(lines, out, gaps, left) {
    var contact = lines[2] && lines[2].match(/^(.+?)(?:\s*·\s*|\s+)Contact info$/i);
    var counts = /^(?:endorsed by )?[\d,]+\+? (?:followers?|connections?)(?:[\s·]+[\d,]+\+? connections?)?$/i;
    if (!contact && !counts.test(lines[3])) return;
    if (!lines[0] || !lines[1] || /[@\d]/.test(lines[0]) || !/^[^|]+ [^|]+/.test(lines[0])) return;
    out.name = nameCase(headerNotes([lines[0]], left)[0] || lines[0]); out.title = lines[1]; out.place = contact ? contact[1] : lines[2];
    lines.splice(0, 3); gaps.splice(0, 3);
    for (var i = lines.length - 1; i >= 0; i--) {
      var s = lines[i];
      var duration = s.replace(/^(?:full-time|part-time|contract|internship)\s*·\s*/i, '');
      if (duration !== s && DURATION.test(duration)) lines[i] = duration;
      else if (/^contact info$/i.test(s) || counts.test(s) ||
          /^(full-time|part-time|contract|internship)$/i.test(s) && RX_RANGE.test(lines[i + 1])) {
        lines.splice(i, 1); gaps.splice(i, 1);
      } else lines[i] = s.replace(/\s+·\s+(hybrid|remote|on-site)$/i, ', $1');
    }
    return true;
  }
  // A narrow header may wrap a name. Require both words in the email handle.
  function splitName(lines, out, gaps) {
    var word = /^[A-ZÀ-Þ][A-Za-zÀ-ž'’-]+$/, ids, name;
    for (var i = 0; i + 2 < lines.length; i++) {
      if (!word.test(lines[i]) || !word.test(lines[i + 1]) || !ROLE_WORD.test(lines[i + 2])) continue;
      if (i && !headingOf(lines[i + 3] || '')) continue;
      ids = ids || (lines.join('\n').match(EMAIL) || []).slice(0, 1);
      name = lines[i] + ' ' + lines[i + 1];
      if (!contactName(name, ids) || headingOf(lines[i]) || /[\d@]/.test(lines[i + 2])) continue;
      out.name = nameCase(name); out.title = lines[i + 2];
      lines.splice(i, 3); gaps.splice(i, 3); return;
    }
  }
  // Read a main heading back from the end of a contact sidebar. A headline
  // can span two lines and contain bars that are not contact separators.
  function columnHeader(lines, out, gaps) {
    if (!/^contact(?: details| information)?$/i.test(lines[0])) return;
    var ids = [];
    for (var i = 2; i + 2 < lines.length; i++) {
      if (!ids.length) ids = lines[i - 1].match(EMAIL) || [];
      if (ids.length && /^(summary|profile|experience|work experience|experience summary)$/i.test(lines[i + 2]) &&
          contactName(lines[i], ids) && ROLE_WORD.test(lines[i + 1])) {
        out.name = nameCase(lines[i]); out.title = lines[i + 1];
        lines.splice(i, 2); gaps.splice(i, 2); return;
      }
    }
    var end = 1;
    while (end < lines.length && !/^(summary|profile|experience|work experience|education)$/i.test(lines[end])) end++;
    if (end === lines.length || end < 4) return;
    var place = personalAddress(lines[end - 1]) || /, |\b(area|region)$/i.test(lines[end - 1]) ? lines[end - 1] : '';
    var stop = place ? end - 1 : end, start = stop - 2;
    var isName = function (s) { return s && s.length < 65 && /^[A-ZÀ-Þ][^\d,:;|()@]+ [A-ZÀ-Þ][^\d,:;|()@]+$/.test(s) && !headingOf(s); };
    if (isName(lines[start - 1]) && (!isName(lines[start]) || /\bat\b/.test(lines[start]) || /^[|a-z]/.test(lines[start + 1]) ||
        (ROLE_WORD.test(lines[start]) && !ROLE_WORD.test(lines[start + 1])))) start--;
    if (!isName(lines[start])) return;
    out.title = lines.slice(start + 1, stop).join(' ');
    out.place = place;
    var name = lines[start];
    lines.splice(start, end - start);
    lines.unshift(name);
    gaps.splice(start, end - start);
    gaps.unshift(false);
  }
  // A PDF sidebar may arrive after the main column. Stop at the first email,
  // and never move a reference's contact details into the applicant's header.
  function contactBlock(lines, gaps) {
    var i = 0, section = '', start, end;
    while (i < lines.length && !lines[i].match(EMAIL)) i++;
    if (i < 2 || i === lines.length || i < 5 && contactName(lines[0], lines[i].match(EMAIL))) return;
    var detail = function (s) {
      return s && !RX_RANGE.test(s) && !headingOf(s) &&
        (personalAddress(s, true) || s.match(PHONE) || URLISH.test(s) || s.match(EMAIL));
    };
    start = i - 1;
    while (start && start > i - 4 && detail(lines[start])) start--;
    if (ROLE_WORD.test(lines[start]) && start && !contactName(lines[start], lines[i].match(EMAIL)) &&
        !headingOf(lines[start - 1]) && !detail(lines[start - 1])) start--;
    if (!start || !/^[A-ZÀ-Þ][A-Za-zÀ-ž.'’-]+(?: [A-ZÀ-Þ][A-Za-zÀ-ž.'’-]+){1,4}$/.test(lines[start].replace(CREDENTIAL, ''))) return;
    for (var k = 0; k < start; k++) section = headingOf(lines[k].split(':')[0]) || section;
    if (!section || section === 'head' || section === 'ref' || headingOf(lines[start])) return;
    end = i + 1;
    while (end < i + 5 && detail(lines[end])) end++;
    lines.unshift.apply(lines, lines.splice(start, end - start));
    gaps.unshift.apply(gaps, gaps.splice(start, end - start));
  }
  // Translate employment labels before inferring section boundaries. Keep pay and
  // grade with the duties, even when the agency address takes two lines.
  function employmentDates(lines, gaps) {
    var starts = {};
    for (var i = 0; i < lines.length; i++) {
      if (!/^(?:(?:start|from)(?: date)?|dates employed|employment dates)\s*:/i.test(lines[i])) continue;
      var row = lines[i].replace(/^[^:]+:\s*/, ''), end = /^(?:end|to)(?: date)?\s*:/i;
      var split = end.test(lines[i + 1]) && !RX_RANGE.test(row);
      if (split) row += ' ' + lines[i + 1];
      row = row.replace(/\s+(?:end|to)(?: date)?\s*:\s*/i, ' - ');
      var parts = row.split(/\s+(?=(?:hours per week|salary|supervisor|grade|series)\s*:)/i);
      if (!RX_RANGE.test(parts[0])) continue;
      // The title, agency and up to two address lines may precede the dates.
      for (var j = i - 1; j >= 0 && j >= i - 4 && !RX_RANGE.test(lines[j]); j--) {
        var grade = lines[j].match(/,\s*(GS[- ]\d{4}[- ]\d{1,2})$/i);
        if (grade) { lines[j] = lines[j].slice(0, grade.index); parts.splice(1, 0, grade[1]); }
        if (j === i - 1 && /^employer:/i.test(lines[j - 1]) && /^(position|job title):/i.test(lines[j])) break;
        if (grade || /^job title\s*:/i.test(lines[j])) { starts[j] = true; break; }
      }
      if (split) gaps.splice(i, 1);
      lines.splice.apply(lines, [i, split ? 2 : 1].concat(parts));
      for (var k = 1; k < parts.length; k++) gaps.splice(i, 0, false);
    }
    return starts;
  }
  // Look for repeated cell starts before trimming indentation. Work from the
  // right so each detached column must contain a heading, not just dates.
  function resumeColumns(text) {
    var rows = text.split('\n'), counts = {}, columns = [];
    if (!/ {3}\S/.test(text)) return rows;
    rows.forEach(function (line) {
      line.replace(/ {3,}/g, function (space, i) {
        var x = i + space.length;
        if (x >= 12 && /\S/.test(line.charAt(x))) counts[x] = (counts[x] || 0) + 1;
        return space;
      });
    });
    var headed = function (col) { return col.some(function (s) { return headingOf(s.trim()); }); };
    Object.keys(counts).filter(function (x) { return counts[x] >= 2; }).sort(function (a, b) {
      return counts[b] - counts[a];
    }).slice(0, 6).sort(function (a, b) { return b - a; }).forEach(function (x) {
      var misses = 0, left = [], right = [];
      rows.forEach(function (line) {
        if (line.length > x && line.slice(x - 3, x) !== '   ') { misses++; left.push(line); return; }
        left.push(line.slice(0, x)); right.push(line.slice(x));
      });
      if (misses * 5 <= rows.length && headed(right)) { columns.unshift(right); rows = left; }
    });
    if (!columns.length) return rows;
    if (!headed(rows)) return text.split('\n');
    columns.unshift(rows);
    for (var i = 0; i < columns.length; i++) {
      if (columns[i].join(' ').match(EMAIL)) { columns.unshift(columns.splice(i, 1)[0]); break; }
    }
    return [].concat.apply([], columns);
  }
  // Remove paired Markdown delimiters, never a bullet or a fragment of an address.
  function resumeMarkup(text) {
    if (!/(?:^|\n)\s*#{1,6} |\*\*|__|\]\(|^[*_]\S|\| *:?-{3}/m.test(text)) return text;
    var rows = text.split('\n'), rule = /^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$/;
    return rows.map(function (line, i) {
      if (rule.test(line) || rule.test(rows[i + 1]) && /^\s*\|?\s*(?:role|(?:job )?title|position|dates?|years?|employer|company|school|degree)\s*\|/i.test(line)) return '';
      line = line.replace(/^\s*\|(.+)\|\s*$/, '$1').replace(/\[[^\]]*\]\((https?:\/\/[^)\s]+)\)/g, '$1')
        .replace(/(^|[\s|])(\*\*|__|\*|_)(\S(?:.*?\S)?)\2(?=$|[\s.,:|])/g, '$1$3');
      return line.replace(/^(\s*#{1,6}\s+)[^\wÀ-ž#]+/, '$1').replace(/^\s*#\s+/, '');
    }).join('\n');
  }
  // Application fields can be stacked, or share a printed row.
  function formLines(text) {
    if (!/(?:position (?:desired|sought)|desired position|employer|graduated|from)\s*:/i.test(text)) return text;
    return text.replace(/^(?:position (?:desired|sought)|desired position)\s*:\s*/gim, 'Position: ')
      .replace(/(?: {2,}|\t+)(?=(?:available|from|(?:year )?graduated)\s*:)/ig, '\n')
      .replace(/^school:[ \t]*(.+)\n(?:year )?graduated:[ \t]*(?:yes,?[ \t]*)?(\d{4})\s*$/gim, '$1\t$2');
  }
  // Only reorder a table if the header identifies each column.
  function jobColumns(cells) {
    var keys = {}, labels = { dates: /^(dates?|period|from\s*[-–—]\s*to)$/i, org: /^(employer|company|organi[sz]ation)$/i,
      role: /^(position|role|job title)$/i, text: /^(duties|responsibilities|description)$/i };
    cells.forEach(function (cell, i) {
      for (var key in labels) if (labels[key].test(cell.trim())) keys[key] = i;
    });
    if (keys.dates != null && keys.org != null && keys.role != null && cells.length === (keys.text == null ? 3 : 4)) return keys;
  }
  // Vertical forms repeat the same fields in potentially different orders.
  function verticalJob(lines, i) {
    var labels = [], values = [], columns, row;
    while (labels.length < 4 && lines[i] && (row = lines[i].match(/^([A-Za-z –—-]+?)(?::\s*|\t+| {2,})(\S.*)$/))) {
      labels.push(row[1]); values.push(row[2]); i++;
      columns = jobColumns(labels);
      if (columns && (labels.length === 4 || !/^(duties|responsibilities|description)(?:\s*:\s*|\t+| {2,})\S/i.test(lines[i]))) {
        var job = tableJobs([values.join('\t')], 0, columns);
        if (job && /^(?:duties(?: and responsibilities)?|responsibilities):$/i.test(lines[i]) && MARK.test(lines[i + 1])) {
          var duties = [];
          i++;
          while (MARK.test(lines[i])) duties.push(lines[i++].replace(MARK, ''));
          job.jobs[0].text = duties.join('\n');
        }
        if (job) job.end = i;
        return job;
      }
    }
  }
  function tableJobs(lines, i, columns) {
    var jobs = [], n = columns.text == null ? 3 : 4;
    while (lines[i]) {
      var cells = lines[i].split('\t').map(function (s) { return s.trim(); });
      if (cells.length === n - 1 && columns.text === n - 1) cells.push('');
      if (cells.length !== n || !RX_YEAR.test(cells[columns.dates])) break;
      var dates = cells[columns.dates], d = datedHead(dates);
      jobs.push({ role: cells[columns.role], org: cells[columns.org], dates: d.dates && !d.head ? d.dates : dates,
        text: (cells[columns.text] || '').replace(MARK, '') });
      i++;
    }
    if (jobs.length) return { jobs: jobs, end: i };
  }
  // A shared baseline joins the date to the employer and the duration to the role.
  function timelineCells(lines, i) {
    if (lines[i].indexOf('\t') < 0) return;
    var first = lines[i].split('\t'), second = (lines[i + 1] || '').split('\t');
    if (!RX_RANGE.test(first[0]) || !DURATION.test(second[0])) return;
    var date = datedHead(first[0]);
    if (date.head || !date.dates) return;
    var name = first.slice(1).join(' '), role = second.slice(1).join(' '), text = '';
    if (MARK.test(role)) { text = role.replace(MARK, ''); role = ''; }
    if (!role && !/^employer:/i.test(name) && !companyOnly(name)) { role = name; name = ''; }
    return { org: name.replace(/^employer:\s*/i, ''), role: role, text: text, dates: date.dates };
  }
  // The builder prints a duration next to each date in its timeline.
  function timelineJobs(lines, i) {
    var dates = [], jobs = [];
    // A PDF can yield each pair of cells, or the entire date column at once.
    while (lines[i] && !headingOf(lines[i])) {
      var job = timelineCells(lines, i);
      if (job) { dates.push(job.dates); i += 2; }
      else if (DURATION.test(lines[i]) && !dates.length) {
        dates.push(lines[i++]); continue;
      } else if (DURATION.test(lines[i + 1]) && RX_RANGE.test(lines[i])) {
        var d = datedHead(lines[i]);
        if (!d.dates || d.head) break;
        dates.push(d.dates); i += 2; continue;
      } else {
        if (MARK.test(lines[i]) || dates.length && jobs.length >= dates.length) break;
        var entry = lines[i++], next = lines[i];
        job = { org: '', role: '', dates: '', text: '' };
        if (/^employer:/i.test(entry)) job.org = entry.replace(/^employer:\s*/i, '');
        else if (!next || MARK.test(next) || headingOf(next) || RX_RANGE.test(next)) job[companyOnly(entry) ? 'org' : 'role'] = entry;
        else { job.org = entry; job.role = lines[i++]; }
      }
      jobs.push(job);
      while (MARK.test(lines[i])) job.text += (job.text ? '\n' : '') + lines[i++].replace(MARK, '');
    }
    if (jobs.length && jobs.length === dates.length) {
      jobs.forEach(function (job, k) { job.dates = dates[k]; });
      return { jobs: jobs, end: i };
    }
  }
  function layoutRows(rows) {
    var out = [], clients, prose;
    var skip = false;
    rows.forEach(function (raw, i) {
      if (skip) { skip = false; return; }
      var line = raw.trim(), m;
      if (/^(?:SCHOOL|EDUCATION): .+\d{4}\. [A-Z]/.test(line)) {
        out.push('Education');
        var schools = line.replace(/^[^:]+:\s*/, '').replace(/\.$/, '').replace(/(\d{4})\.\s+(?=[A-Z])/g, '$1\n');
        schools.split('\n').forEach(function (school) { out.push(school.replace(/^([^,]+) (\d{4}), (.+)$/, '$1 | $3 | $2')); });
        return;
      }
      var practice = line.match(/^((?:freelance|independent|consulting) practice)[, |\t:–-]+(.+?)\.?$/i);
      if (practice && (m = practice[2].match(RX_RANGE)) && m[0] === practice[2]) {
        out.push('Experience', practice[1].charAt(0).toUpperCase() + practice[1].slice(1).toLowerCase() + ' | ' + m[0]);
        clients = true; return;
      }
      if (clients && /^[^:]{2,60}: .+/.test(line) && !headingOf(line.split(':')[0])) { out.push('• ' + line); return; }
      if (line) clients = false;
      // Dated prose: employer sentence, short job title, then the narrative.
      if (/^\d/.test(line) && (m = line.match(RX_RANGE)) && !m.index) {
        var title = (rows[i + 1] || '').trim().match(/^([A-Z][A-Z &/-]{1,47})\. (.+)$/);
        if (title && line === line.toUpperCase() && line.length > m[0].length + 2) {
          out.push('Experience', title[1] + ' · ' + line.slice(m[0].length).trim(), m[0], '• ' + title[2]);
          skip = true; return;
        }
        var job = line.slice(m[0].length).match(/^,\s*(.{2,90}?)\. ([A-Za-zÀ-ž &/-]{2,48})\. (.+)$/);
        if (job && ROLE_WORD.test(job[2])) {
          out.push('Experience', [job[2], job[1], m[0]].join(' | '), '• ' + job[3]);
          prose = true; return;
        }
      }
      if (prose && (m = line.match(/^(.+\b(?:diploma|degree|certificate)\b.+\d{4})\. (.+\blicen[sc]e\b.*)\.$/i))) {
        out.push('Education', m[1], 'Certifications', m[2]);
        if (/^I /.test(rows[i + 1] || rows[i + 2])) out.push('Summary');
        prose = false; return;
      }
      out.push(raw);
    });
    return out;
  }
  // A trailing page number must be attached to the applicant's own name.
  function runningHeader(line, header) {
    if (!/\d$/.test(line) || line.length > 110) return false;
    var m = line.match(/^(?:resume of )?(.+?)(?:(?:\s*[,–—|-])?\s+page\s+|\s+[-–—|]\s+)(\d{1,2})(?: of \d+)?$/i);
    if (!m) return false;
    var label = m[1].toLowerCase();
    return header.some(function (s) {
      var name = s.replace(/^resume of /i, '').replace(/^(?:dr|mr|ms|mrs)\.?\s+/i, '').replace(CREDENTIAL, '').toLowerCase();
      return name.indexOf(' ') > 0 && (name === label || name.charAt(0) + '. ' + name.split(' ').pop() === label);
    });
  }
  // Use symbol blocks rather than a list of individual icons. Leave punctuation,
  // accents and letters alone, including the dashes in dates.
  var GLYPH = /[\u00ab\u00bb\u2039\u203a\u2190-\u21ff\u2300-\u23ff\u2500-\u27ff\u2900-\u2bff]|[\ud83c-\ud83e][\udc00-\udfff]/;
  function decorations(text) {
    var icon = '(?:' + GLYPH.source + ')\\ufe0f?', first = new RegExp('^\\s*' + icon + '\\s*');
    var rating = new RegExp('\\s*(?:' + icon + '){2,}\\s*(?:[|/]\\s*)?', 'g');
    var between = new RegExp('[ \\t]+(' + icon + ')(?=\\s|$)', 'g'), counts = {};
    text.replace(between, function (all, mark) { counts[mark] = (counts[mark] || 0) + 1; return all; });
    return text.split('\n').map(function (s) {
      if (!GLYPH.test(s)) return s;
      var rated = s.replace(rating, ', ');
      if (rated !== s) return '• ' + rated.replace(/, $/, '');
      var body = s.replace(first, ''), contact = body.match(EMAIL) || body.match(PHONE);
      var plain = body.replace(between, function (all, mark, i) {
        if (i + all.length === body.length && headingOf(body.slice(0, i))) return '';
        return contact || counts[mark] > 1 ? ' |' : all;
      }).trim();
      if (body !== s && !headingOf(plain) && !localHeading(plain) && !contact) return '• ' + plain;
      return plain.replace(/(?:\s*\|\s*){2,}/g, ' | ');
    }).join('\n');
  }
  // A label column continues down the page. Empty left cells keep the row's date.
  function labelRows(text) {
    var rows = text.split('\n'), labels = /^(name|phone|mobile|e-?mail|address|city|objective|summary|skills|languages)(?:\t+| {2,})(\S.*)$/i;
    if (rows.filter(function (s) { return labels.test(s); }).length < 2) return resumeColumns(text);
    var result = [], i = 0;
    while (i < rows.length) {
      var line = rows[i++], cell = line.match(labels), date = line.match(RX_RANGE);
      if (cell) line = cell[1] + ': ' + cell[2];
      else if (date && !date.index && /^(?:\t|  )\s*\S/.test(line.slice(date[0].length)) && /^\s+\S/.test(rows[i])) {
        line = [line.slice(date[0].length).trim(), rows[i++].trim(), date[0]].join(' | ');
        result.push(line);
        while (/^\s+\S/.test(rows[i])) result.push('• ' + rows[i++].trim().replace(MARK, ''));
        continue;
      }
      result.push(line);
    }
    return result;
  }
  // Page breaks, wrapped lines and section boundaries.
  function resumeLines(text, gaps) {
    text = String(text || '').replace(/\r\n?/g, '\n').replace(/\f/g, '\n\f\n').replace(/ /g, ' ');
    // Convert date arrows before decorative glyphs become column separators.
    if (/[→⇒]/.test(text)) text = text.replace(/(\d{4})[ \t]*[→⇒][ \t]*(?=\d|present|now|current|today|[A-Za-z.]+ \d{4})/gi, '$1 – ');
    text = resumeMarkup(text.replace(/(\d{4})[ \t]*-{2,3}[ \t]*(?=[A-Za-zÀ-ž\d])/g, '$1 – '));
    if (GLYPH.test(text)) text = decorations(text);
    text = formLines(text);
    var blanks = [], lines = /^(?:name|phone|e-?mail)(?:\t|  )/im.test(text) ? labelRows(text) : resumeColumns(text);
    if (/ practice\b|^\s*\d.*\. |^\d{4}\s*(?:TO|[-–—])\s*\d{4}|^(?:school|education): .+\d{4}\. /im.test(text)) lines = layoutRows(lines);
    lines = lines.map(function (l, i, rows) {
      if (/^(?:year|course|degree|qualification|examination)\s+.*\b(?:institution|college|school|institute)\b.*\b(?:percentage|marks|grade|cgpa|result)\b/i.test(l.trim()) && /\byear\b/i.test(l) && RX_YEAR.test(rows[i + 1])) return '';
      if (l !== '\f') l = l.replace(EMPTY_COMMAS, ',').trim();
      if (/^(?:professional |personal )?(?:references?|referees) (?:are )?(?:(?:available|provided|furnished|supplied) )?(?:on|upon|by) request\.?$/i.test(l) && !HEADS.ref.test(l.toLowerCase())) return '';
      if (/^(-{3,}|={3,})$/.test(l)) return '';
      if (l) blanks.push(i + 1 < rows.length && /^\s*(-{3,}|={3,})?\s*$/.test(rows[i + 1]));
      return l;
    }).filter(Boolean);
    // Some applications flatten all paragraphs but keep section labels.
    if (lines.length === 1) lines = lines[0].split(/\s+(?=(?:(?:professional|work|career|technical) )?(?:summary|profile|experience|history|education|skills|projects|languages|interests|certifications):)/i);
    var clean = [], page = false, top = true, header = [];
    lines.forEach(function (line, i) {
      if (line === '\f' || runningHeader(line, header) || /^(?:page\s+\d+(?:\s*(?:of|\/)\s*\d+)?|\d+\s*\/\s*\d+)$/i.test(line) ||
          (/^\d{1,2}$/.test(line) && (i === lines.length - 1 || lines[i + 1] === '\f' || lines[i + 1] === lines[0]))) { page = true; return; }
      if (page && (header.indexOf(line) >= 0 || (line.match(EMAIL) || line.match(PHONE)) &&
          line.split(/\s*[|·•\t]\s*/).every(function (part) { return header.some(function (h) { return h.split(/\s*[|·•\t]\s*/).indexOf(part) >= 0; }); }))) return;
      if (top && headingOf(line) && !HEADS.head.test(line.toLowerCase())) top = false;
      if (top) header.push(line);
      page = false;
      var prev = clean[clean.length - 1];
      if (prev && /·\s*\(/.test(line) && RX_RANGE.test(line) && DEGREE.test(prev) && !RX_YEAR.test(prev) && !SCHOOL.test(prev)) {
        clean[clean.length - 1] += ' ' + line;
      } else if (prev && /\/\S*$/.test(prev) && URLISH.test(prev) && !URLISH.test(line) &&
          (/^\S+\s+\((linkedin|personal|portfolio|company)\)$/i.test(line) || (/[-/]$/.test(prev) && /^[a-z0-9_-]+$/.test(line)))) {
        clean[clean.length - 1] += line;
      } else clean.push(line);
      gaps[clean.length - 1] = blanks[i];
    });
    return clean;
  }
  function inlineLabel(line) {
    if (/^(mother tongue|other language|driving licen|digital skills)/i.test(line)) {
      return line.match(/^(mother tongues?(?:\(s\))?|other languages?(?:\(s\))?|driving licen[cs]e|digital skills)(?:[:：]|\s)\s*(.+)$/i);
    }
    var cell = line.match(/^([^\t:]{2,48}?)(?:\t+| {3,})(\S.*)$/);
    return cell && !ROLE_END.test(cell[1]) && headingOf(cell[1]) ? cell : line.match(/^([^:：\t]{2,48})[:：]\s*(.+)$/);
  }
  // Without headings, require evidence of a job or degree.
  function inferSection(lines, i, at, heads) {
    var line = lines[i], next = lines[i + 1] || '';
    var range = RX_RANGE.test(line), role = ROLE_WORD.test(line), prevRole = ROLE_WORD.test(lines[i - 1]);
    if (at === 'head' && (range || RX_RANGE.test(lines[i + 3])) && !(heads[i + 1] && heads[i + 1].h) &&
        !companyAndRole(lines, i + 1) && stackedJob(entryRows(lines.slice(i, i + 4), false), 0)) return 'exp';
    if (MARK.test(line)) return;
    if (/[.;!?]$/.test(line)) return at === 'head' && range && role && datedHead(line, false).dates ? 'exp' : undefined;
    if (at === 'head' && role && RX_YEAR.test(next)) {
      var date = datedHead(next, false);
      if (date.dates && !date.head) return 'exp';
    }
    // High School can be a diploma or the employer of the adjacent role.
    if (at === 'exp' && (role || range && (prevRole || ROLE_WORD.test(next)))) return;
    // "Copywriter · M.P.A. Marketing, University Park, PA": the only school in it is a town
    if (DEGREE.test(line) && SCHOOL.test(line) && RX_YEAR.test(line) && !(range && (role || / · /.test(line) && !SCHOOL.test(line.split(' · ')[0]) && !DEGREE.test(line.split(' · ')[0]) && !SCHOOL.test(line.replace(/\bUniversity (?:Park|City|Place|Heights), [A-Z]{2}\b/, ''))))) return 'edu';
    if (at !== 'exp' && range && (role || prevRole ||
        (employerLine(next) && ROLE_WORD.test(lines[i + 2])) || MARK.test(next))) return 'exp';
    if (at === 'edu' && !RX_YEAR.test(line) && !SCHOOL.test(line) && !DEGREE.test(line) && !/coursework/i.test(line) && line.split(/[,|•]/).length >= 3) return 'skills';
  }
  function takeJobHeading(prev, jobs, lines, i) {
    var n = prev.length, line = lines[i], next = lines[i + 1];
    if (RX_RANGE.test(line) && !datedHead(line, false).head &&
        (ROLE_WORD.test(next) || (employerLine(next) && ROLE_WORD.test(lines[i + 2])))) return;
    if (n && !ROLE_WORD.test(line) && ROLE_WORD.test(prev[n - 1])) jobs.push(prev.pop());
    else if (n > 1 && !datedHead(line, false).head && ROLE_WORD.test(prev[n - 2]) && !/[@\d]/.test(prev[n - 1])) {
      jobs.push(prev[n - 2], prev[n - 1]); prev.length -= 2;
    }
  }
  // Evidence in the entries, independent of the wording of the heading.
  function listKind(line, next) {
    var parts = line.split(/\s*(?:[,|@\t]|\s[-–—]\s|\sat\s)\s*/i), title = parts[0], org = parts[1] || '';
    var charity = /\b(charity|non-?profit|shelter|food (bank|pantry)|red cross|foundation|community (kitchen|center)|neighborhood center|youth club|library|ymca)\b/i;
    var host = org || (ROLE_WORD.test(next) ? '' : next);
    if (/\bvolunteer(s|ing)?\b/i.test(line) || ROLE_WORD.test(title) && charity.test(host)) return 'vol';
    if (RX_YEAR.test(line)) {
      if (/\b(journal|review|quarterly|magazine|proceedings|transactions|doi)\b|\(\d{4}\)\. .+[.?!] .+/i.test(line)) return 'pub';
      if (/\b(award|prize|medal|of the year)\b/i.test(line)) return 'award';
      if (!RX_RANGE.test(line) && !DEGREE.test(title) && !SCHOOL.test(title) && !ROLE_WORD.test(title) && (SCHOOL.test(org) ||
          /\b(coursera|udemy|edx|udacity|linkedin learning)\b/i.test(line) || /\b(workshop|seminar|training)\b/i.test(title))) return 'course';
      if (/\b(aid|safety|CPR|BLS|OSHA|certified)\b/i.test(title) && !ROLE_WORD.test(title)) return 'cert';
    }
    if (/[.!?]$/.test(line) || line.length > 120) return '';
    if (/[,;|]|\band\b/i.test(line) && /\b(hiking|gardening|birdwatching|camping|cycling|reading|running|yoga|swimming|pottery|chess|knitting|fishing|guitar|travel|tennis|soccer|photography|skiing|climbing|baking|painting|music|movies|cooking|dancing|drawing|golf|sports)\b/i.test(line)) return 'interests';
    if (/\b(permit|licen[cs]e|certification|endorsements?)\b|(?:,\s*[a-z]\d?){2,}$/i.test(line)) return 'cert';
    if (next && next.match(EMAIL) && splitHead(line).length > 1) return 'ref';
    if (/[@:\d]/.test(line) || RX_RANGE.test(next)) return '';
    if (line.split(/[,|•]/).length >= 3 && !CITY.test(parts.slice(-2).join(', ')) &&
        (/\b[A-Z]{2,}\b/.test(line) || /(?:ing|ment|tion|ware|safety|care|sales|excel|inventory)\b/i.test(line))) return 'skills';
    var lg = langsOf([line]);
    if (lg.lang.length && !lg.rest.length) return 'lang';
    return '';
  }
  function companyAndRole(lines, i) {
    var after = lines[i + 2];
    return ROLE_END.test(lines[i + 1]) && (RX_RANGE.test(after) ||
      RX_RANGE.test(lines[i + 3]) && (CITY.test(after) || !employerLine(after))) &&
      /^[A-ZÀ-Þ][^@:\d]*$/.test(lines[i]) && !/ [a-z]+[.!?]?$/.test(lines[i]);
  }
  function qualificationRow(line, inline) {
    var cells = line.split('\t');
    if (cells.length !== 2 || SCHOOL.test(cells[0])) return false;
    // A dated job under "Qualifications" can have the same two columns.
    var credential = /\b(?:licen[cs]e|certificate|certification)\b/i.test(cells[0]);
    var date = (inline || credential) && dateRange(cells[1]) || cells[1].match(RX_END);
    return date && !date.index && (credential || !DEGREE.test(cells[0]));
  }
  // Look only as far as the next boundary. Prefer the structure of the first entry.
  function sectionContent(lines, heads, i, opening) {
    var end = i + 2, first = lines[i + 1], next = lines[end] || '';
    while (end < i + 5 && heads[end] && !heads[end].h && !MARK.test(lines[end])) end++;
    var sample = lines.slice(i + 1, end).join(' ');
    var h = heads[i].h, role = ROLE_WORD.test(sample.replace(/\bassociate(?:'s|’s| of| degree)\b/ig, ''));
    if (/^what i bring:?$/i.test(lines[i]) && !RX_RANGE.test(sample) && (skillEvidence(first, next) || listKind(first, next) === 'skills')) return 'skills';
    if (CLIENTS.test(lines[i])) return RX_YEAR.test(sample) ? 'exp' : 'proj';
    if (/^qualifications:?$/i.test(lines[i]) && qualificationRow(first)) return 'cert';
    if (resultsHead(lines, i)) return 'proj';
    if (h === 'cert' || h === 'skills' && /\([^)]*\d{4}\)/.test(first) && /[•|,;·]/.test(first)) return h;
    if (h === 'vol') return role || RX_YEAR.test(sample) || listKind(first, next) === 'vol' ? h : 'other';
    var kind = h === 'unknown' && listKind(first, next);
    if (h === 'unknown' && (!kind || kind === 'ref') && lines[i] === lines[i].toUpperCase() &&
        RX_RANGE.test(sample) && !DEGREE.test(first)) return 'exp';
    if (kind === 'vol') return kind;
    var prose = /^I\b|[.!?]$/.test(first) && !COMPANY_FORM.test(first) && !MARK.test(first);
    // A trade school can list the occupation earned after the school name.
    if (h === 'edu' && SCHOOL.test(first) && (/^education:?$/i.test(lines[i]) || ROLE_END.test(first) || DEGREE.test(first) && !ROLE_WORD.test(first)) &&
        (RX_END.test(first) && !RX_RANGE.test(first) || !ROLE_WORD.test(sample.slice(first.length)))) return h;
    // "Projects" with "Analyst, Student Investment Fund 2025 - now": a project, when the resume has a section of jobs too (25 Dec 2026)
    if (h === 'proj' && /project/i.test(lines[i]) && !/freelance|contract|client|consult|commission|paid/i.test(lines[i]) && !(/^(?:freelance|self[- ]employed|contract) \w/i.test(first) && role) && heads.some(function (x) { return x.h === 'exp' && !x.guessed && !x.inline; })) return h;
    if (!prose && RX_RANGE.test(sample) && (role || COMPANY_FORM.test(first))) return 'exp';
    if (kind) return kind;
    if (prose && !RX_RANGE.test(sample) && (h === 'exp' || h === 'unknown' &&
        (opening || /\b(i|my|me)\b/i.test(lines[i])) && /\bI\b/.test(sample))) return 'summary';
    if (h !== 'unknown') return h;
    if (SCHOOL.test(sample)) return 'edu';
    if (RX_END.test(first) && role) return 'exp';
    if (!RX_RANGE.test(sample) && end > i + 2 && next.match(PHONE) && splitHead(first).length > 1) return 'ref';
    if (MARK.test(next) && !MARK.test(first) && !/[,;]|[.!?]$/.test(first)) return 'proj';
    return 'other';
  }
  function startsSection(lines, gaps, i, spaced) {
    var line = lines[i], first = lines[i + 1], prev = lines[i - 1];
    if (gaps[i - 1] || gaps[i] && spaced || companyAndRole(lines, i + 1)) return true;
    if (ROLE_WORD.test(first) && SCHOOL.test(first) && RX_RANGE.test(first)) return true;
    if (SCHOOL.test(first) && (DEGREE.test(first) && RX_YEAR.test(first) ||
        !SCHOOL.test(lines[i + 2]) && DEGREE.test(lines[i + 2]) && RX_YEAR.test(lines[i + 2]))) return true;
    if (gaps[i] && (/[.!?]$/.test(first) || RX_RANGE.test(first) || !MARK.test(first) && MARK.test(lines[i + 2]) && !RX_YEAR.test(first))) return true;
    if (employerLine(first) && !RX_RANGE.test(first) && RX_RANGE.test(lines[i + 2]) && ROLE_WORD.test(lines[i + 2])) return true;
    // A heading between a list and a paragraph can have no blank lines.
    if (/ [A-Z]/.test(line) && !ROLE_WORD.test(line) && /[,|•]/.test(prev) && !MARK.test(prev) && /[.!?]$/.test(first)) return true;
    return listKind(first, lines[i + 2]);
  }
  function upperEmployer(line, prev) {
    if (line !== line.toUpperCase() || !(PUBLIC_ORG.test(line) || COMPANY_FORM.test(line))) return false;
    var range = prev && prev.match(RX_RANGE);
    return range && range[0] === prev && !headingOf(line);
  }
  // Learn the heading style here. Also allow a separate paragraph or a short prompt.
  function sectionHeads(lines, gaps, local) {
    var uniform = lines.length > 4 && lines.every(function (line, i) {
      return i < 4 || line === line.toUpperCase() || !!line.match(EMAIL);
    });
    var caps = false, plain = false, spaced = false, previous = false, opening = true;      // plain: a heading of this resume is not in capitals
    var heads = lines.map(function (line, i) {
      var next = lines[i + 1], hash = line.match(/^(#{2,6})\s+(.+)$/);
      if (hash) line = lines[i] = hash[2];
      var icon = line.match(/^(?:[\ud83c-\ud83e][\udc00-\udfff]|[\u2600-\u27bf])\ufe0f?\s*(.+)$/);
      if (icon && headingOf(icon[1])) line = lines[i] = icon[1];
      if (local) {
        var label = line.match(/^([^:\t]+?)\s*[:\t]\s*(.+)$/), key = label ? label[1] : line;
        var foreign = localHeading(key) || (/^formations?:?$/i.test(key) && 'edu') || (/^aptitudes:?$/i.test(key) && 'skills');
        if (foreign) { previous = true; return { h: foreign, local: true, inline: label }; }
      }
      if (/^same (employer|company)$/i.test(line) || upperEmployer(line, lines[i - 1])) return { h: '' };
      if (/^(?:freelance|in[- ]house):?$/i.test(line) && next && RX_RANGE.test(next) && datedHead(next).head) return { h: 'exp' };
      var h = resultsHead(lines, i) ? 'proj' : headingOf(line), inline = !h && inlineLabel(line), upper = line === line.toUpperCase();
      if (local && !h && !inline && (RANGE_LOCAL.test(next) || RANGE_LOCAL.test(lines[i + 2]))) return { h: '' };
      if (inline && qualificationRow(line, true) && !/^(education|certifications?|skills?|experience|awards?)$/i.test(inline[1])) inline = null;
      if (h === 'skills' && !HEADS.skills.test(line.toLowerCase()) &&
          (companyAndRole(lines, i) || TOWN_STATE.test(next) && RX_RANGE.test(lines[i + 2]))) return { h: '' };
      if (/^(career|employment) (break|gap)$/i.test(line) && RX_RANGE.test(next)) return { h: '' };
      if (hash && !h) return { h: hash[1].length === 2 ? 'unknown' : '' };
      // A name such as Robin Grant can look like a qualified section heading.
      var contact = /\w@[\w.-]+\.|linkedin\.com\/in\//i;
      if (!i && / /.test(line) && h === 'award' && !HEADS[h].test(line.toLowerCase()) && ROLE_WORD.test(next) && !RX_YEAR.test(next)) return { h: '' };
      if (i < 2 && / /.test(line) && (!h || !HEADS[h].test(line.toLowerCase())) &&
          (contact.test(next) || !i && ROLE_WORD.test(next) && (contact.test(lines[2]) || contact.test(lines[3])))) return { h: '' };
      var prompt = /^(what|where|who|how|why|my)\b| (i|my) | me$|:$/i.test(line);
      if (inline && !/^(?:portfolio|(?:relevant )?coursework)$/i.test(inline[1])) h = headingOf(inline[1]);
      if (h && !inline) { caps = caps || upper; plain = plain || !upper; spaced = spaced || gaps[i]; }
      else if (i && !previous && !inline && (!uniform || prompt) && lines[i + 1] && /^[A-ZÀ-Þ][A-Za-zÀ-ž '&’/-]{2,46}:?$/.test(line) &&
          !ROLE_END.test(line) && !(/ at /i.test(line) && ROLE_WORD.test(line)) &&
          (!SCHOOL.test(line) || SCHOOL.test(lines[i + 1])) && !/^I /i.test(line) &&
          !CEFR_HEADER.test(line) && SPOKEN.indexOf(line.toLowerCase()) < 0 &&
          (upper && (caps || / /.test(line) || line.length > 6 && !plain) || prompt || startsSection(lines, gaps, i, spaced))) h = 'unknown';
      // A sentence before a gap must not hide a stronger heading after it.
      previous = h && !inline && !(h === 'unknown' && !prompt && gaps[i] && !gaps[i - 1] && / [a-z]+$/.test(line));
      return { h: h, inline: inline };
    });
    heads.forEach(function (head, i) {
      if (head.local || !head.h || head.inline || /^(?:personal details|declaration):?$/i.test(lines[i]) || /^(head|title|ref)$/.test(head.h)) return;
      if (head.h === 'vol' && !/^community:?$/i.test(lines[i])) return;
      var guess = head.h === 'unknown';
      if (!heads[i + 1] || heads[i + 1].h) { if (guess) head.h = ''; return; }
      head.h = sectionContent(lines, heads, i, opening);
      head.guessed = guess && /^(exp|edu)$/.test(head.h);
      opening = false;
    });
    return heads;
  }
  // On a profile, an issue date closes a title / issuer / date block.
  function issuedCredential(certs, line) {
    var end = certs.length, name = certs[end - 2], issuer = certs[end - 1];
    if (!/^issued\s/i.test(line) || !RX_YEAR.test(line) || typeof name !== 'string' || typeof issuer !== 'string') return false;
    certs.splice(end - 2, 2, { name: name.replace(MARK, ''), org: issuer, date: line });
    return true;
  }
  function sectionLine(sec, at, line, inline) {
    // Preserve column boundaries in headers. Prose uses ordinary spaces.
    line = line.replace(/[ \t]{2,}/g, /^(exp|vol|edu|head|proj)$/.test(at) ? '\t' : ' ');
    if ((at === 'exp' || at === 'vol') && inline) line.split(/\s+(?=•\s)/).forEach(function (part) { sec[at].push(part); });
    else if (at === 'cert' && /^endorsements$/i.test(sec.labels.cert)) sec.cert.push({ name: line.replace(MARK, ''), org: '', date: '' });
    else sec[at].push(line);
  }
  // A functional resume pairs a skill area with a sentence of evidence.
  function skillEvidence(label, line) {
    if (!line || !/^[A-Za-zÀ-ž][\w &/-]{1,39}:?$/.test(label) || RX_YEAR.test(label)) return false;
    var body = line.replace(MARK, '');
    if (!/^[A-Za-z]{2,} /.test(body) || /^(?:I |experienced in )|,\s*(?:\d{4}$|(?:active|valid) )|\(\w+ \d{4}\)/i.test(body) || RX_RANGE.test(body)) return false;
    if (!/^(?:training|leadership|service):?$/i.test(label) && headingOf(label)) return false;
    return /^(?:[a-z]+ed|led|took|sold|set|fed|ran|won|drew|built|wrote|made|cut|kept|gave|taught|found) \S/i.test(body) ||
      /^[A-Za-z]+ [a-z$0-9].+ /.test(body) && !SCHOOL.test(body) && !DEGREE.test(body) && (/\d/.test(body) || body.split(' ').length >= 5);
  }
  function skillExample(label, line) {
    return /^[A-Za-zÀ-ž-]+:?$/.test(label) && line && !RX_YEAR.test(line) &&
      /\b[a-z]+ [a-z]+ [a-z]+/i.test(line) && (/;|[.!?]$/.test(line) || line.split(' ').length >= 7);
  }
  function skillHeading(line, next, h, top, following) {
    if (/^(?:computer|software|programs):?$/i.test(line) && /[,;|]/.test(next)) return true;
    if (/^(?:open[- ]source|teaching)$/i.test(line) && next && !MARK.test(following) && !/[.:|•]|\d{4}/.test(next)) return true;
    if (/^leadership$/i.test(line)) return top || skillExample(line, next);
    if (/^training$/i.test(line)) return top || !RX_YEAR.test(next) && !SCHOOL.test(next);
    return h === 'other' && !headingOf(line) && (/^[A-Z]{2,4}$/.test(line) || skillExample(line, next));
  }
  T.coursework = function (line) {
    return line.replace(/^[^:]+:\s*/, '').split(/[,;]\s*/).filter(Boolean).map(function (s) {
      return { name: s, org: '', date: '' };
    });
  };
  function academicDetail(sec, lines, i) {
    var line = lines[i], next = lines[i + 1];
    // A trailing separator continues the list, even across a page break.
    if (/^(?:relevant )?coursework\s*:/i.test(line) && /[,;]$/.test(line)) {
      while (/[,;]$/.test(line) && lines[i + 1] && !headingOf(lines[i + 1]) && !RX_YEAR.test(lines[i + 1]) &&
             !/^[^:]+:/.test(lines[i + 1])) line += ' ' + lines[++i];
      sec.skipTo = i + 1;
      sec.course = (sec.course || []).concat(T.coursework(line));
      return true;
    }
    if (/^study abroad:\s*\S/i.test(line)) {
      sec.edu.push(line.replace(/:\s*/, ' | ')); return true;
    }
    if (/^(?:senior|honors?|master'?s|doctoral) thesis:\s*/i.test(line)) {
      (sec.proj || (sec.proj = [])).push(line); return true;
    }
    if (/^honou?rs:\s*\S/i.test(line) && (/;/.test(line) || /thesis:/i.test(next) || sec.edu.some(function (s) { return DEGREE.test(s) && !/high school/i.test(s); }))) {
      sec.award = (sec.award || []).concat(line.replace(/^[^:]+:\s*/, '').split(/;\s*/).map(function (s) {
        return { name: s, org: '', date: '' };
      }));
      return true;
    }
    return false;
  }
  function educationLine(sec, line) {
    if (/^(?:relevant )?coursework\s*:\s*\S/i.test(line) && sec.edu.slice(-2).some(function (row) {
      if (row === sec.edu[sec.edu.length - 1] && /\b(?:[bm]\.?[as]\.?|bachelor|master)\b/i.test(row) && !/\b(?:minor|gpa)\b/i.test(row)) return true;
      return /^relevant /i.test(line) && SCHOOL.test(row) && DEGREE.test(row) && !/\bcertificate\b/i.test(row) &&
        (row === sec.edu[sec.edu.length - 1] || /\b(?:in|major)\b/i.test(row));
    })) {
      sec.course = (sec.course || []).concat(T.coursework(line));
      return true;
    }
    if (/^expected graduation\s*:/i.test(line)) { sec.edu.push(line.replace(/^[^:]+:\s*/, '')); return true; }
    if (/^education (?:and|&) licen[cs]es?/i.test(sec.labels.edu) && /\b(?:licen[cs]e|certified)\b/i.test(line)) { sec.cert.push(line); return true; }
    if (/\S+\s+licen[cs]e\b|^(?:CPA|PMP|CFA|food handlers? card)\b/i.test(line) && !SCHOOL.test(line)) {
      sec.cert.push(line); return true;
    }
    if (/^(?:tertiary|secondary|primary|elementary|higher education)\s*:/i.test(line)) {
      sec.edu.push(line.replace(/^[^:]+:\s*/, '')); return true;
    }
    var parts = line.split(/;\s+/);
    if (parts.length < 2 || !parts.every(function (part) { return SCHOOL.test(part) && DEGREE.test(part); })) return false;
    parts.forEach(function (part) { sec.edu.push(part); });
    return true;
  }
  // A blank between jobs can follow prose or precede a bare company.
  function employerHeading(at, lines, gaps, i) {
    if (at !== 'exp' && !(at === 'head' && !gaps[i] && companyAndRole(lines, i))) return false;
    if (at === 'exp' && !gaps[i - 1] && / [a-z]+$/.test(lines[i])) return true;
    var rows = entryRows(lines.slice(i + 1, i + 4), false);
    return datedRole(rows, 0) || rows[0].role && !rows[0].org && rows.slice(1).some(function (r) { return r.dates && !r.head; });
  }
  // A subheading attached to a job can introduce a list of deliverables.
  function jobProjects(sec, lines, i, h, gaps) {
    var line = lines[i];
    if (h === 'proj' && /projects:$/i.test(line) && sec.exp.length && !gaps[i - 1] && !gaps[i]) {
      var first = lines[i + 1] || '';
      sec.inProjects = /(?:,|\()\s*.*(?:\$\d|\d{4}|\d+\s*(?:sf|sq\.? ft))\b/i.test(first);
      for (var k = i + 1; !sec.inProjects && k < lines.length && !gaps[k - 1]; k++) {
        if (headingOf(lines[k]) || RX_RANGE.test(lines[k])) break;
        sec.inProjects = /^duties:/i.test(lines[k]);
      }
    } else if (sec.exp.length && /\([^()]*[$£€]\s*\d[^()]*\)/.test(line) && (sec.inProjects || /\([^)]*\d{4}[^)]*\)$/.test(line))) {
      sec.exp.push('• ' + line.replace(MARK, '')); return true;
    } else if (h || RX_RANGE.test(line) || RX_RANGE.test(lines[i + 1]) && !JOB_NOTE.test(line)) sec.inProjects = false;
    if (!sec.inProjects) return false;
    sec.exp.push('• ' + line.replace(MARK, ''));
    return true;
  }
  // Employer-first application forms repeat the same labels for every job.
  function applicationEntry(sec, section, lines, i) {
    var line = lines[i], next = lines[i + 1], block;
    if (line.indexOf('\t') >= 0 && /\b(dates?|period)\b/i.test(line)) {
      var columns = jobColumns(line.split('\t'));
      if (columns) block = tableJobs(lines, i + 1, columns);
    }
    if (!block && /^(?:dates?|period|from|employer|company|position|job title|role|duties|responsibilities|description)\b/i.test(line) && /:|\t|  /.test(line)) block = verticalJob(lines, i);
    var total = line.match(/^([^\d\t]{4,40}?)\s+(\d.*)$/);
    if (total && DURATION.test(total[2]) && headingOf(total[1]) === 'exp' ||
        /^experience$/i.test(line) && DURATION.test(next) && ROLE_WORD.test(lines[i + 3])) block = timelineJobs(lines, i + 1);
    if (block) {
      // Explicit columns outrank guesses based on words in an employer's name.
      sec.skipTo = block.end;
      sec.jobs.push(block); section('exp'); return true;
    }
    if (/^employer:\s*\S/i.test(line) && /^(?:position|job title):\s*\S/i.test(next)) {
      section('exp'); sec.form = i + 1;
      sec.exp.push(next.replace(/^[^:]+:\s*/, '') + ' | ' + line.replace(/^[^:]+:\s*/, ''));
      return true;
    }
    if (!sec.form) return false;
    if (i === sec.form) return true;
    if (!/^(?:duties|reason for leaving):\s*\S/i.test(line)) return false;
    sec.exp.push('• ' + line.replace(/^[^:]+:\s*/, ''));
    return true;
  }
  function spokenList(sec, line) {
    var speech = line.slice(7).split(/,\s*| and /i).map(function (s) {
      return s.replace(/^(conversational|fluent|basic|native) (.+)$/i, '$2 ($1)');
    });
    if (!speech.every(function (s) { return SPOKEN.indexOf(s.split(' ')[0].toLowerCase()) >= 0; })) return false;
    sec.lang = (sec.lang || []).concat(speech);
    return true;
  }
  function importDetail(line, head) {
    if (/^(?:willing to relocate:\s*\S.*|authori[sz]ed to work in the (?:US|United States) for any employer\.?)$/i.test(line)) {
      return head.some(function (s) { return ROLE_WORD.test(s) || !!s.match(PHONE); });
    }
    return (PRIVATE_LINE.test(line) || /^(declaration|available)\s*:\s*\S/i.test(line)) && !/\|\s*(name|phone|address|position|e-?mail)\s*[:：]/i.test(line);
  }
  function sectionText(sec, at, line, inline) {
    if (/^(?:selected|key|major) clients:\s*\S/i.test(line)) {
      if (at === 'exp' && sec.exp.length) sec.exp.push('• ' + line);
      else sec.summary.push('• ' + line);
      return true;
    }
    if (at === 'summary' && inline && skillEvidence(inline[1], inline[2])) { sec.summary.push('• ' + line); return true; }
    if (/^speaks /i.test(line) && spokenList(sec, line)) return true;
    if (/\((linkedin|personal|portfolio|company)\)$/i.test(line) && URLISH.test(line)) { sec.head.push(line); return true; }
  }
  function resumeSections(lines, left, gaps, profile) {
    var sec = { head: [], summary: [], cert: [], jobs: [], labels: {}, other: left }, at = 'head', mark = '', inferred = false;
    sec.local = lines.some(function (s) { return !!localHeading(s.replace(/[:\t].*$/, '')); });
    var federal = lines.some(function (s) { return /^announcement (number|no\.)\s*:/i.test(s) || PAY_GRADE.test(s); });
    var starts = employmentDates(lines, gaps), heads = sectionHeads(lines, gaps, sec.local);
    var section = function (k) {
      if (k === 'exp') { sec.exp = []; sec.jobs.push({ lines: sec.exp, travel: /^travel /i.test(sec.labels.exp), local: localHeading(sec.labels.exp || '') === 'exp', clients: CLIENTS.test(sec.labels.exp) }); }
      at = k; sec.form = sec.inProjects = false;
      if (!sec[k]) sec[k] = [];
    };
    lines.forEach(function (line, i) {
      if (i < sec.skipTo) return;
      if (federal && /^(?:announcement (number|no\.)|supervisor|okay to contact (?:this )?supervisor)\s*:/i.test(line)) { left.push(line); return; }
      if (federal) line = line.replace(/^duties:\s*(?=\S)/i, '• ');
      if (importDetail(line, sec.head)) { left.push(line); return; }
      if (MARK.test(line) && !line.replace(MARK, '')) { mark = line; return; }
      if (mark) { line = mark + ' ' + line; mark = ''; }
      var inline = heads[i].inline, h = heads[i].h;
      if (sectionText(sec, at, line, inline)) return;
      if (at === 'skills' && h && !inline && !resultsHead(lines, i) && skillEvidence(line, lines[i + 1])) h = '';
      if (applicationEntry(sec, section, lines, i)) { inferred = false; return; }
      if (starts[i]) { section('exp'); inferred = false; h = ''; }
      if (h === 'exp' && heads[i].guessed && employerHeading(at, lines, gaps, i)) {
        if (at !== 'exp') section('exp');
        h = '';
      }
      if (at === 'edu' && inline && academicDetail(sec, lines, i)) return;
      if (at === 'exp' && h && !inline && !gaps[i - 1] && JOB_NOTE.test(lines[i - 1]) && /\([EWO]-?\d+\)/i.test(lines[i + 1])) h = '';
      if (at === 'exp' && jobProjects(sec, lines, i, h, gaps)) return;
      if (at === 'vol' && /^activities:?$/i.test(line) && sec.vol.length) h = 'other';
      if (at === 'edu' && inline && /^honou?rs$/i.test(inline[1]) && sec.edu.length) h = '';
      if (at === 'cert' && !inline && h && /\S+ (?:certification|licen[cs]e|training|endorsement)$/i.test(line) && (h === 'cert' || /endorsement$/i.test(line) || RX_RANGE.test(lines[i + 1]))) h = '';
      if (at === 'skills' && !h && /^(?:[\w &/-]+ )?(?:systems|scripting|tools|languages|databases|frameworks|platforms|cloud|networking|design|development|security|software|programming)\t/i.test(line)) line = line.slice(line.indexOf('\t') + 1);
      if (at === 'skills' && h && !inline && skillHeading(line, lines[i + 1], h, /^top skills$/i.test(sec.labels.skills), lines[i + 2])) h = '';
      if (h === 'course' && /training:?$/i.test(line) && SCHOOL.test(lines[i + 1]) && (DEGREE.test(lines[i + 1]) || !/, /.test(lines[i + 1]))) h = 'edu';
      if (h) {
        if (h === 'ref' && !inline && /available/i.test(line)) left.push(line);
        if (h === 'other') left.push(inline ? inline[1] : line);
        if (h === 'lang' && inline && at === 'skills' && !langsOf([inline[2]]).lang.length) h = 'skills';
        if (inline && (h === 'driving' || /^endorsements$/i.test(inline[1]))) { sec.cert.push(line); return; }
        sec.labels[h] = inline ? inline[1] : line.replace(/[:：]$/, '');
        if (inline && h === 'mother' && /^mother tongues?(?:\(s\))? \S/i.test(line)) sec.labels[h] = 'native';
        section(h); inferred = heads[i].guessed;
        if (h === 'proj' && resultsHead(lines, i) && MARK.test(lines[i + 1])) sec.proj.push(line.replace(/:$/, ''));
        if (!inline) return;
        line = inline[2];
      }
      if (at === 'other') { left.push(line); return; }
      if (at === 'exp') {
        var prior = sec.exp[sec.exp.length - 1];
        if (prior && !MARK.test(prior) && !RX_YEAR.test(prior) && !RX_YEAR.test(line)) line = line.replace(/^employer:\s*/i, '');
        line = line.replace(/^(job title|position|address)\s*:\s*/i, '');
      }
      if ((at === 'head' || (at === 'exp' && !sec.exp.length)) && /^(?:I(?:['’]\w+)?\s|authori[sz]ed to work\b|willing to relocate\b)/i.test(line)) { sec.summary.push(line); return; }
      if (profile && at === 'cert' && issuedCredential(sec.cert, line)) return;
      if (at === 'edu' && educationLine(sec, line)) return;
      if ((inferred || at === 'vol') && (at === 'edu' ? SCHOOL.test(line) : ROLE_WORD.test(line) && RX_RANGE.test(line))) line = line.replace(MARK, '');
      if (!h && (at === 'head' || inferred)) {
        var inferredKey = inferSection(lines, i, at, heads);
        if (inferredKey) {
          var prev = sec[at];
          section(inferredKey); inferred = true;
          if (at === 'exp') takeJobHeading(prev, sec.exp, lines, i);
        }
      }
      sectionLine(sec, at, line, inline && h);
    });
    if (sec.membership) sec.summary.push(nameCase(sec.labels.membership) + ': ' + sec.membership.join(' · '));
    if (sec.driving) sec.cert.push(sec.labels.driving + ': ' + sec.driving.join(', '));
    return sec;
  }
  // A dated contract covers the facilities below it, each with its own dates.
  function assignments(lines, title) {
    var site = /\b(?:hospital|clinic|(?:medical|health) cent(?:er|re)|health system)\b/i;
    var agency = '', jobs = [], job;
    for (var i = 0; i < lines.length; i++) {
      var line = lines[i], d = !MARK.test(line) && datedHead(line);
      if (d && d.head && d.dates && !site.test(d.head) && !ROLE_WORD.test(d.head) && site.test(lines[i + 1])) {
        agency = d.head + ' (' + d.dates + ')'; job = null;
      } else if (agency && d && d.dates && site.test(d.head)) {
        job = { role: title.split(',')[0], org: d.head + ' via ' + agency, dates: d.dates, text: '' };
        jobs.push(job);
      } else if (job && !(d && d.dates)) job.text += (job.text ? '\n' : '') + line.replace(MARK, '');
      else return;
    }
    if (job) return jobs;
  }
  // A flattened PDF may leave just one space before the applicant's town.
  function cityBoundary(entry, place) {
    var end = entry.org.length - place.length;
    if (end > 1 && entry.org.slice(end - 1) === ' ' + place &&
        !/(?:[,|·]|\b(?:of|at|in|the|for))$/i.test(entry.org.slice(0, end - 1))) entry.org = entry.org.slice(0, end - 1) + ', ' + place;
  }
  // Assemble the builder fields.
  function skillsAndLanguages(sec, out) {
    var sk = [], seen = Object.create(null);
    var skill = function (s) {
      s = s.trim().replace(/[.]$/, '');
      var k = s.toLowerCase();
      if (s && !seen[k]) { sk.push(s); seen[k] = true; }
    };
    var list = sec.skills || [];
    // Keep compact pairs of single-word labels and plain definitions together.
    var compact = list.length % 2 === 0 && list.every(function (s, i) {
      return i % 2 || (!MARK.test(list[i + 1]) && !/\d,\d/.test(list[i + 1]) && skillExample(s, list[i + 1]));
    });
    for (var i = 0; i < list.length; i++) {
      var l = list[i], next = list[i + 1];
      // Functional resumes give evidence for each skill, not more skill names.
      if (!compact && skillEvidence(l, next)) {
        var label = l.replace(/:$/, ''), examples = [list[++i].replace(MARK, '')];
        skill(label);
        while (MARK.test(list[i + 1])) examples.push(list[++i].replace(MARK, ''));
        out.summary += (out.summary ? '\n' : '') + label + ': ' + examples.join('\n');
        continue;
      }
      if (/^(?:computer|software|tools|programs):?$/i.test(l) && /[,;|]/.test(next)) continue;
      if (skillExample(l, next)) { skill(l.replace(/:$/, '') + ': ' + next.replace(MARK, '')); i++; continue; }
      l.replace(MARK, '').replace(/^[^:：,;|•·\t]+[:：]\s*/, '').split(/\s*(?:,(?!\d{3}\b)|[;|•·▪●\t])\s*|\s+\/\s+/).forEach(skill);
    }
    var mixed = langsOf(sec.mixed || [], true), lg = langsOf(sec.lang || []);
    mixed.rest.forEach(skill);
    lg.rest.forEach(skill);
    out.skills = sk.join(', ');
    (sec.mother || []).forEach(function (line) {
      line.split(/\s*[,;|•·]\s*/).forEach(function (name) {
        if (name) out.lang.push({ name: name, level: sec.labels.mother });
      });
    });
    out.lang = out.lang.concat(mixed.lang, lg.lang);
  }
  T.parseResume = function (text) {
    var out = { name: '', title: '', email: '', phone: '', place: '', links: '', summary: '', skills: '', exp: [], edu: [], proj: [], cert: [], lang: [], vol: [], award: [], pub: [], course: [], ref: [] };
    var gaps = [], lines = resumeLines(text, gaps), left = [];
    var profile = profilePage(lines, out, gaps, left);
    if (!out.name) splitName(lines, out, gaps);
    if (!out.name) columnHeader(lines, out, gaps);
    contactBlock(lines, gaps);
    var sec = resumeSections(lines, left, gaps, profile);
    if (sec.title) out.title = sec.title.join(' ');
    out.summary = contacts(sec.head, out, left, sec.local).concat(sec.summary).map(function (line) {
      return (MARK.test(line) ? '\n' : ' ') + line.replace(MARK, '').replace(/\s+/g, ' ');
    }).join('').trim();
    skillsAndLanguages(sec, out);
    sec.jobs.forEach(function (block) {
      if (block.travel || block.lines && /\btravel\b/i.test(out.title)) block.jobs = assignments(block.lines, out.title);
      if (block.jobs) { out.exp = out.exp.concat(block.jobs); return; }
      entries(block.lines, false, left, block.clients, block.local).forEach(function (job) {
        if (job.dates && !job.org && (block.clients && !ROLE_WORD.test(job.role) || companyOnly(job.role))) { job.org = job.role; job.role = ''; }
        // "Crossroads Distribution" above "Warehouse Supervisor, Night Shift": a timeline and a LinkedIn profile name the employer first
        else if (job.dates && job.role && job.org && !ROLE_WORD.test(job.role) && ROLE_END.test(job.org.split(',')[0].replace(/[A-Za-z]*[À-ž][A-Za-z]*/g, ' ').trim()) && !COMPANY_FORM.test(job.org)) { var first = job.role; job.role = job.org; job.org = first; }
        if (/^same (employer|company)$/i.test(job.org) && out.exp.length) job.org = out.exp[out.exp.length - 1].org || job.org;
        out.exp.push(job);
      });
    });
    out.edu = entries(sec.edu || [], true, left, false, localHeading(sec.labels.edu || '') === 'edu');
    if (CITY.test(out.place)) out.exp.concat(out.edu).forEach(function (entry) { cityBoundary(entry, out.place); });
    out.proj = projectsOf(sec.proj || [], left);
    out.vol = entries(sec.vol || [], false, left);
    out.vol.forEach(function (v) {
      if (!ROLE_WORD.test(v.role) && /^(?:weekends|weekdays|(?:mon|tues|wednes|thurs|fri|satur|sun)days)$/i.test(v.org)) {
        v.text = [v.org, v.text].filter(Boolean).join('\n'); v.org = v.role; v.role = '';
      }
    });
    ['cert', 'award', 'pub', 'course'].forEach(function (k) { out[k] = out[k].concat(certsOf(sec[k] || [], left, k)); });
    out.ref = refsOf(sec.ref || [], left);
    if (sec.interests) out.interests = sec.interests.map(function (l) { return l.replace(MARK, ''); }).join(' · ');
    if (left.length) out.unplaced = left;
    return out;
  };
  // A JSON Resume file (jsonresume.org), this builder's own "JSON" download included, which keeps a job's dates in work[].summary.
  T.fromJsonResume = function (o) {
    if (!o || typeof o !== 'object' || !o.basics) return null;
    var b = o.basics || {}, loc = b.location || {}, s = function (v) { return typeof v === 'string' ? v.trim() : ''; };
    var span = function (x) { var a = s(x.startDate), z = s(x.endDate); return a || z ? (a ? a + ' – ' : '') + (z || 'now') : ''; };
    var looksDate = function (v) { return v.length <= 30 && RX_YEAR.test(v); };
    return {
      name: s(b.name), title: s(b.label), email: s(b.email), phone: s(b.phone),
      place: s(loc.address) || [s(loc.city), s(loc.region), s(loc.countryCode)].filter(Boolean).join(', '),
      links: [s(b.url)].concat((b.profiles || []).map(function (p) { return s(p && p.url) || (p && p.username ? s(p.network) + '/' + s(p.username) : ''); }))
        .filter(Boolean).map(function (x) { return x.replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, ''); }).join(', '),
      summary: s(b.summary),
      skills: (o.skills || []).map(function (k) { return [s(k && k.name)].concat((k && k.keywords) || []).filter(Boolean).join(', '); }).filter(Boolean).join(', '),
      exp: (o.work || []).map(function (w) {
        var sum = s(w.summary), dated = !span(w) && looksDate(sum);
        return { role: s(w.position), org: s(w.name || w.company), dates: span(w) || (dated ? sum : ''),
                 text: (dated ? [] : [sum]).concat(w.highlights || []).filter(Boolean).join('\n') };
      }).filter(function (x) { return x.role || x.org; }),
      edu: (o.education || []).map(function (e) {
        return { what: [s(e.studyType), s(e.area)].filter(Boolean).join(' '), org: s(e.institution), dates: span(e) };
      }).filter(function (x) { return x.what || x.org; }),
      proj: (o.projects || []).map(function (p) {
        p = p || {};
        return { name: s(p.name), link: s(p.url).replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, ''), text: [s(p.description)].concat(p.highlights || []).filter(Boolean).join('\n') };
      }).filter(function (x) { return x.name || x.text; }),
      cert: (o.certificates || []).map(function (c) { c = c || {}; return { name: s(c.name), org: s(c.issuer), date: s(c.date) }; }).filter(function (x) { return x.name; }),
      lang: (o.languages || []).map(function (l) { l = l || {}; return { name: s(l.language), level: s(l.fluency) }; }).filter(function (x) { return x.name; }),
      vol: (o.volunteer || []).map(function (v) {
        v = v || {}; var sum = s(v.summary), dated = !span(v) && looksDate(sum);
        return { role: s(v.position), org: s(v.organization), dates: span(v) || (dated ? sum : ''), text: (dated ? [] : [sum]).concat(v.highlights || []).filter(Boolean).join('\n') };
      }).filter(function (x) { return x.role || x.org; }),
      award: (o.awards || []).map(function (a) { a = a || {}; return { name: s(a.title), org: s(a.awarder), date: s(a.date) }; }).filter(function (x) { return x.name; }),
      pub: (o.publications || []).map(function (p) { p = p || {}; return { name: s(p.name), org: s(p.publisher), date: s(p.releaseDate) }; }).filter(function (x) { return x.name; }),
      course: (o.courses || []).map(function (c) { c = c || {}; return { name: s(c.name), org: s(c.issuer), date: s(c.date) }; }).filter(function (x) { return x.name; }),
      ref: (o.references || []).map(function (r) {
        r = r || {}; var p = s(r.reference).split(' · ');
        return { name: s(r.name), org: p.length > 1 ? p[0] : '', contact: p.length > 1 ? p.slice(1).join(' · ') : p[0] };
      }).filter(function (x) { return x.name; }),
      // 23 Dec 2026: Interests were lost on the way back from a JSON file; an interest's keywords follow its name in brackets
      interests: (o.interests || []).map(function (i) {
        i = i || {}; var k = (i.keywords || []).map(s).filter(Boolean);
        return s(i.name) + (k.length ? (s(i.name) ? ' (' + k.join(', ') + ')' : k.join(', ')) : '');
      }).filter(Boolean).join(' · ')
    };
  };
  // The builder's resume as a JSON Resume file (jsonresume.org): other tools and AI assistants read it, and fromJsonResume reads it back.
  // A job's dates are kept as written ("2021 – now") in work[].summary, because the schema wants ISO dates the builder does not ask for.
  T.toJsonResume = function (d) {
    d = d || {};
    var str = function (v) { return typeof v === 'string' ? v.trim() : ''; }, list = function (v) { return Array.isArray(v) ? v.filter(function (x) { return x && typeof x === 'object'; }) : []; };
    var lines = function (t) { return String(t || '').split('\n').map(function (l) { return l.replace(/^\s*[-*•]\s*/, '').trim(); }).filter(Boolean); };
    var url = function (x) { return /^https?:\/\//i.test(x) ? x : 'https://' + x; };
    var links = str(d.links).split(',').map(function (x) { return x.trim(); }).filter(Boolean);
    return {
      $schema: 'https://raw.githubusercontent.com/jsonresume/resume-schema/v1.0.0/schema.json',
      basics: { name: str(d.name), label: str(d.title), email: str(d.email), phone: str(d.phone), summary: str(d.summary),
        location: { address: str(d.place) }, profiles: links.map(function (x) { return { network: x.replace(/^https?:\/\//i, '').split('/')[0], url: url(x) }; }) },
      work: list(d.exp).filter(function (x) { return x.role || x.org || x.text; }).map(function (x) {
        return { name: str(x.org), position: str(x.role), summary: str(x.dates), highlights: lines(x.text) };
      }),
      education: list(d.edu).filter(function (x) { return x.what || x.org; }).map(function (x) { return { institution: str(x.org), area: str(x.what), studyType: '', endDate: str(x.dates) }; }),
      projects: list(d.proj).filter(function (x) { return x.name || x.text; }).map(function (x) { return { name: str(x.name), url: str(x.link) ? url(str(x.link)) : '', highlights: lines(x.text) }; }),
      certificates: list(d.cert).filter(function (x) { return x.name; }).map(function (x) { return { name: str(x.name), issuer: str(x.org), date: str(x.date) }; }),
      languages: list(d.lang).filter(function (x) { return x.name; }).map(function (x) { return { language: str(x.name), fluency: str(x.level) }; }),
      volunteer: list(d.vol).filter(function (x) { return x.role || x.org || x.text; }).map(function (x) { return { organization: str(x.org), position: str(x.role), summary: str(x.dates), highlights: lines(x.text) }; }),
      awards: list(d.award).filter(function (x) { return x.name; }).map(function (x) { return { title: str(x.name), awarder: str(x.org), date: str(x.date) }; }),
      publications: list(d.pub).filter(function (x) { return x.name; }).map(function (x) { return { name: str(x.name), publisher: str(x.org), releaseDate: str(x.date) }; }),
      references: list(d.ref).filter(function (x) { return x.name; }).map(function (x) { return { name: str(x.name), reference: [str(x.org), str(x.contact)].filter(Boolean).join(' · ') }; }),
      courses: list(d.course).filter(function (x) { return x.name; }).map(function (x) { return { name: str(x.name), issuer: str(x.org), date: str(x.date) }; }),     // not in the schema; kept so the file reads back whole
      skills: str(d.skills).split(/,(?!\d{3}\b)/).map(function (x) { return x.trim(); }).filter(Boolean).map(function (x) { return { name: x }; }),
      // 23 Dec 2026: the Interests line was left out of the file. One interest per item, split where the builder's own line splits them
      // (" · ", ";" or a new line); a comma stays inside an item ("Volunteer soccer coach, two seasons").
      interests: str(d.interests).split(/\s+·\s+|\s*[;\n]\s*/).map(function (x) { return x.trim(); }).filter(Boolean).map(function (x) { return { name: x }; })
    };
  };

  /* ---------- cost of a vacancy: what each working day without the person costs (Upwork lists this calculator) ----------
     Value of a day = revenue per employee ÷ working days, or, when revenue is not known, yearly pay × the value multiple you set ÷
     working days. The open days are calendar days; five in seven of them are counted as working days. */
  T.costOfVacancy = function (o) {
    o = o || {};
    var rev = pos(o.revenue), staff = num(o.staff), pay = pos(o.salary), mult = pos(o.mult) || 1, wd = pos(o.workdays) || 260, days = pos(o.days), extra = pos(o.extra);
    var byRevenue = rev > 0 && staff >= 1, perDay = byRevenue ? rev / staff / wd : pay > 0 ? pay * mult / wd : 0;
    if (!(perDay > 0)) return null;
    var openWork = days * 5 / 7;
    return { method: byRevenue ? 'revenue' : 'salary', perDay: perDay, perWeek: perDay * 5, workDays: openWork, lost: perDay * openWork, extra: extra, total: perDay * openWork + extra, mult: mult, wd: wd };
  };

  /* ---------- interview scorecard ---------- */
  // Weighted score = sum of (rating × weight) ÷ sum of weights, over the criteria that have a rating. Weights need not add up to 100:
  // each one counts as its share of the total. When no weight is typed at all, every criterion counts the same.
  T.scorecard = function (o) {
    o = o || {};
    var max = [4, 5, 10].indexOf(+o.max) >= 0 ? +o.max : 5, role = clean(o.role), crit = [];
    (o.criteria || []).forEach(function (c, i) { var name = clean(c && c.name); if (name) crit.push({ i: i, name: name, weight: pos(c.weight) }); });
    var total = crit.reduce(function (s, c) { return s + c.weight; }, 0), equal = crit.length > 0 && !total;
    if (equal) { crit.forEach(function (c) { c.weight = 1; }); total = crit.length; }
    crit.forEach(function (c) { c.share = total ? c.weight / total * 100 : 0; });
    var cands = (o.candidates || []).map(function (cd, ci) {
      cd = cd || {};
      var ratings = cd.ratings || [], sum = 0, w = 0, rated = 0, bad = 0, of = 0;
      var rows = crit.map(function (c) {
        if (!(c.weight > 0)) return null;
        of++;
        var raw = clean(ratings[c.i]), r = num(raw);
        if (!raw) return null;
        if (!(r >= 1 && r <= max)) { bad++; return null; }
        rated++; sum += r * c.weight; w += c.weight;
        return { rating: r, points: r * c.share / 100 };
      });
      return { name: clean(cd.name) || 'Candidate ' + 'ABCDEFGH'.charAt(ci), rated: rated, of: of, bad: bad, complete: of > 0 && rated === of, score: w > 0 ? sum / w : null,
        pct: w > 0 ? sum / w / max * 100 : null, rows: rows };
    });
    var best = -1, tie = false;
    cands.forEach(function (c, i) {
      if (!c.complete) return;
      if (best < 0 || c.score > cands[best].score + 1e-9) { best = i; tie = false; }
      else if (Math.abs(c.score - cands[best].score) <= 1e-9) tie = true;
    });
    var legend = '1 = well below what the role needs' + (max % 2 ? ', ' + (max + 1) / 2 + ' = meets it' : '') + ', ' + max + ' = well above';
    var text = ['Interview scorecard' + (role ? ': ' + role : ''), 'Candidate: ____________________   Interviewer: ____________________   Date: ____________', '',
      'Rate each criterion from 1 to ' + max + '. ' + legend + '.', '']
      .concat(crit.map(function (c, i) { return (i + 1) + '. ' + c.name + ' (weight ' + plain(c.share, 1) + '%)\n   Rating: ____   Notes:'; }))
      .concat(['', 'Weighted score = sum of (rating × weight) ÷ sum of weights = ____ out of ' + max, 'Overall notes:']).join('\n');
    return { role: role, max: max, criteria: crit, total: total, equal: equal, sum100: Math.abs(total - 100) < 1e-9, unweighted: crit.filter(function (c) { return !(c.weight > 0); }).map(function (c) { return c.name; }),
      candidates: cands, best: best, tie: tie, legend: legend, text: crit.length ? text : '' };
  };

  /* ---------- letters: more shared helpers ---------- */
  function phrase(s) { return clean(s).replace(/[.!?;,:]+$/, ''); }                 // a few words that go inside a sentence
  function mid(s) {                                                                // …and that must not start with a capital "The" or "Our" there
    return phrase(s).replace(/^(The|A|An|Our|Your|My|Their|How|What|Why|When|Where|That|This|You|We|It|Some|All|On|In|At|By|Before|After)\b/, function (w) { return w.toLowerCase(); });
  }
  function cap(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : ''; }
  function lines(s, max) {                                                         // one item per line; bullet marks and numbering are dropped
    return String(s || '').split(/\n+/).map(function (l) { return clean(l.replace(/^\s*(?:[-•*]\s*|\d{1,2}[.)]\s+)/, '')); }).filter(Boolean).slice(0, max || 5);
  }
  function mail(subject, paras) {
    var body = paras.filter(Boolean).join('\n\n').replace(/([^.])\.\.(?!\.)/g, '$1.');
    return { subject: subject, body: body, text: 'Subject: ' + subject + '\n\n' + body };
  }

  /* ---------- thank-you email after an interview (fill-in template, three tones) ---------- */
  T.thankYou = function (f) {
    f = f || {};
    var tone = f.tone === 'warm' || f.tone === 'formal' ? f.tone : 'short';
    var name = clean(f.name) || '[Your name]', to = clean(f.to), role = clean(f.role) || '[job title]', company = clean(f.company), when = mid(f.when);
    var topic = mid(f.topic) || '[one thing you discussed]', add = sentence(f.add), at = company ? ' at ' + company : '', w = when ? ' ' + when : '';
    var p = [to ? (tone === 'formal' ? 'Dear ' : 'Hi ') + to + ',' : tone === 'formal' ? 'Dear Hiring Manager,' : 'Hello,'];
    if (tone === 'warm') {
      p.push('Thank you for taking the time to talk with me' + w + '. I really enjoyed our conversation about the ' + role + ' role' + at + '.');
      p.push('What stayed with me most was ' + topic + '.' + (add ? ' ' + add : ''));
      p.push('I came away even more interested in the job. If there is anything else you need from me, just let me know.');
      p.push('Thanks again,\n' + name);
    } else if (tone === 'formal') {
      p.push('Thank you for the opportunity to interview for the position of ' + role + at + w + '.');
      p.push('I appreciated learning about ' + topic + '.' + (add ? ' ' + add : ''));
      p.push('I remain very interested in the position and would be glad to provide any further information you need.');
      p.push('Yours sincerely,\n' + name);
    } else {
      p.push('Thank you for talking with me' + w + ' about the ' + role + ' role' + at + '. I enjoyed hearing about ' + topic + ', and I am still very interested in the job.' + (add ? ' ' + add : ''));
      p.push('I look forward to hearing about the next steps.');
      p.push('Best regards,\n' + name);
    }
    return mail(clean(f.role) ? 'Thank you for the ' + role + ' interview' : 'Thank you for the interview', p);
  };

  /* ---------- answering a job offer: accept, decline, or ask for time (fill-in template) ---------- */
  T.offerResponse = function (f) {
    f = f || {};
    var mode = f.mode === 'decline' || f.mode === 'time' ? f.mode : 'accept';
    var name = clean(f.name) || '[Your name]', to = clean(f.to), role = clean(f.role) || '[job title]', company = clean(f.company), at = company ? ' at ' + company : '';
    var p = [to ? 'Dear ' + to + ',' : 'Dear Hiring Manager,'];
    if (mode === 'accept') {
      var start = clean(f.start) || '[start date]';
      p.push('Thank you for offering me the position of ' + role + at + '. I am delighted to accept.');
      p.push('As agreed, I will start on ' + start + '.' + (clean(f.terms) ? ' I understand the offer as follows: ' + phrase(f.terms) + '.' : '') + ' Please let me know what you need from me before then: documents, forms or anything else.');
      p.push('I am looking forward to joining the team.');
      p.push('Best regards,\n' + name);
      return mail('Offer acceptance: ' + role, p);
    }
    if (mode === 'decline') {
      p.push('Thank you for offering me the position of ' + role + at + ', and for the time you and the team spent with me.');
      p.push('After careful thought, I have decided not to accept.' + (clean(f.reason) ? ' ' + sentence(f.reason) : ''));
      p.push('I enjoyed meeting the team, and I hope our paths cross again.');
      p.push('Best regards,\n' + name);
      return mail(role + ' offer', p);
    }
    var by = clean(f.by) || '[the date you need]';
    p.push('Thank you for the offer for the position of ' + role + at + '. I am very interested in it.');
    p.push('Could I have until ' + by + ' to give you my answer?' + (clean(f.reason) ? ' ' + sentence(f.reason) : ' I want to give it the careful thought it deserves.'));
    p.push('If you need anything from me in the meantime, I am glad to help.');
    p.push('Best regards,\n' + name);
    return mail('Re: ' + role + ' offer', p);
  };

  /* ---------- telling a candidate no (for employers; fill-in template) ---------- */
  T.rejection = function (f) {
    f = f || {};
    var stage = f.stage === 'interview' || f.stage === 'final' ? f.stage : 'application';
    var who = clean(f.candidate), role = clean(f.role) || '[job title]', company = clean(f.company) || '[Company]', from = clean(f.from) || '[Your name]';
    var p = [who ? 'Dear ' + who + ',' : 'Hello,'];
    p.push(stage === 'application' ? 'Thank you for applying for the ' + role + ' position at ' + company + ' and for your interest in working with us.'
      : 'Thank you for the time you spent with us' + (stage === 'final' ? ' through every stage of the interviews' : ' in the interview') + ' for the ' + role + ' position at ' + company + '.');
    p.push('We have decided to move forward with other candidates whose experience is closer to what this role needs' + (stage === 'application' ? '' : ' right now') + '.' + (clean(f.feedback) ? ' ' + sentence(f.feedback) : ''));
    if (f.keep === 'yes') p.push('With your permission, we would like to keep your details and get in touch if a role that suits you opens. Reply to this email if you would rather we did not.');
    p.push('We wish you every success in your search.');
    p.push('Kind regards,\n' + from + '\n' + company);
    return mail('Your application for ' + role + ' at ' + company, p);
  };

  /* ---------- resignation letter (fill-in template: the facts, optional thanks, optional handover) ---------- */
  T.resignation = function (f) {
    f = f || {};
    var letter = f.format === 'letter', name = clean(f.name) || '[Your name]', to = clean(f.to) || '[manager’s name]', title = clean(f.title) || '[job title]', company = clean(f.company) || '[company]';
    var last = T.longDate(f.lastDay, true) || '[last working day]', written = T.longDate(f.date);
    var notice = phrase(f.notice).replace(/\s*(?:of\s+)?notice$/i, '').replace(/[’']s?$/, ''), thanksFor = mid(f.thanksFor), can = mid(f.handoverWhat);
    var p = [letter && written ? written : '', 'Dear ' + to + ','];
    p.push('Please accept this ' + (letter ? 'letter' : 'email') + ' as formal notice that I am resigning from my position as ' + title + ' at ' + company + '. My last working day will be ' + last +
      (notice ? ', which gives ' + notice + ' of notice' : '') + '.');
    if (f.thanks) p.push('Thank you for the opportunities I have had here' + (thanksFor ? ', and in particular for ' + thanksFor : '') + '.');
    if (f.handover) p.push('I want to make the handover as smooth as possible. ' + (can ? 'Before my last day I can ' + can + '.' : 'I am happy to hand over my work and brief whoever takes it on.'));
    else p.push('Please let me know what you need from me before I leave.');
    p.push((letter ? 'Sincerely,' : 'Best regards,') + '\n' + name);
    var m = mail('Resignation: ' + name, p), a = dayNum(f.date), b = dayNum(f.lastDay);
    if (letter) m.text = m.body;                           // a printed letter carries a date, not a subject line
    m.days = !isNaN(a) && !isNaN(b) ? b - a : null;        // calendar days between the letter and the last day, to compare with the contract
    return m;
  };

  /* ---------- raise request email (fill-in template; the percent and the monthly difference are plain arithmetic) ---------- */
  T.raiseRequest = function (f) {
    f = f || {};
    var sym = f.cur == null ? '$' : f.cur, per = f.period === 'month' ? 'month' : 'year';
    var name = clean(f.name) || '[Your name]', to = clean(f.to), title = clean(f.title), since = mid(f.since), cur = num(f.current), want = num(f.target);
    var curT = cur > 0 ? money(cur, sym, 0) : '[current pay]', wantT = want > 0 ? money(want, sym, 0) : '[the pay you are asking for]';
    var diff = cur > 0 && want > 0 ? want - cur : null, pct = diff != null ? diff / cur * 100 : null, wins = lines(f.achievements, 5);
    var market = clean(f.market), mNum = num(market), source = phrase(f.source);
    var p = [to ? 'Hi ' + to + ',' : 'Hello,'];
    p.push('I would like to ask you to review my pay' + (title ? ' as ' + title : '') + '.' + (since ? ' It last changed ' + since + '.' : ''));
    p.push('Here is what I have delivered' + (since ? ' since then' : '') + ':\n\n' +
      (wins.length ? wins.map(function (x) { return '- ' + x; }).join('\n') : '- [Add two or three results, each with a number if you have one]'));
    p.push('My pay is ' + curT + ' a ' + per + '. I am asking for ' + wantT + (pct > 0 ? ', an increase of ' + plain(pct, 1) + '%' : '') + '.' +
      (market ? ' For comparison, the market figure I found for this role is ' + (mNum > 0 ? money(mNum, sym, 0) : phrase(market)) + (source ? ' (source: ' + source + ')' : '') + '.' : ''));
    p.push('Could we set up a time to talk about it?');
    p.push('Thank you,\n' + name);
    var m = mail('Request to review my pay', p);
    m.pct = pct; m.diff = diff; m.perYear = diff == null ? null : per === 'month' ? diff * 12 : diff; m.perMonth = diff == null ? null : per === 'month' ? diff : diff / 12;
    return m;
  };

  /* ---------- reference request email (fill-in template, three tones) ---------- */
  T.referenceRequest = function (f) {
    f = f || {};
    var tone = f.tone === 'formal' || f.tone === 'short' ? f.tone : 'warm', how = ['call', 'letter', 'form', 'linkedin'].indexOf(f.how) >= 0 ? f.how : 'call';
    var name = clean(f.name) || '[Your name]', to = clean(f.to), role = clean(f.role), company = clean(f.company), by = mid(f.by), rel = mid(f.relation), points = lines(f.points, 4);
    var job = role ? article(role) + ' ' + role + ' role' + (company ? ' at ' + company : '') : company ? 'a role at ' + company : 'a new role';
    var pick = function (warm, formal, short) { return tone === 'formal' ? formal : tone === 'short' ? short : warm; };
    var p = [to ? pick('Hi ', 'Dear ', 'Hi ') + to + ',' : 'Hello,'];
    p.push(pick('I hope you are well. I am applying for ' + job + ', and I would be very grateful if you would be a reference for me.',
      'I am applying for ' + job + ' and am writing to ask whether you would be willing to act as a reference for me.',
      'I am applying for ' + job + '. Would you be willing to be a reference for me?') +
      (rel ? ' We worked together when ' + rel + pick(', so you know my work well.', '.', '.') : ''));
    p.push(how === 'letter' ? 'The employer asks for a short written reference' + (by ? ', and I would need it by ' + by : '') + '.'
      : how === 'form' ? 'The employer will send you a short online form' + (by ? ' to fill in by ' + by : '') + '.'
      : how === 'linkedin' ? pick('A short recommendation on my LinkedIn profile would help a lot', 'A brief recommendation on my LinkedIn profile would be most helpful', 'A short LinkedIn recommendation would help') + (by ? ', if possible by ' + by : '') + '.'
      : pick('The employer may contact you by phone or email', 'The employer may contact you by telephone or email', 'They may call or email you') + (by ? ', most likely before ' + by : '') + '.');
    if (points.length) p.push(pick('If it helps, these are the points that matter most for this role:', 'The points most relevant to this role are:', 'What matters most for this role:') + '\n\n' + points.map(function (x) { return '- ' + x; }).join('\n'));
    if (f.attach) p.push(pick('I have attached my current resume and the job description so you have the details to hand.', 'I have attached my current resume and the job description for your reference.', 'My resume and the job description are attached.'));
    p.push(pick('If you would rather not, or the timing is bad, I completely understand. Just let me know either way.', 'I fully understand if you are not able to do this. Please let me know either way.', 'No problem at all if you cannot. Please let me know either way.'));
    p.push(pick('Thank you,', 'Yours sincerely,', 'Thanks,') + '\n' + name);
    return mail(pick('Could you be a reference for me?', 'Request for a reference', 'Reference request'), p);
  };

  /* ---------- LinkedIn headline and About (fill-in templates; the limits are LinkedIn's own field lengths) ---------- */
  T.HEADLINE_MAX = 220; T.ABOUT_MAX = 2600;
  T.linkedin = function (f) {
    f = f || {};
    var role = clean(f.role) || '[Your job title]', years = yearsText(f.years), next = mid(f.next), result = sentence(f.result);
    var st = String(f.strengths || '').split(/[,;\n]+/).map(clean).filter(Boolean).slice(0, 4);
    var fit = function (make) {                            // leave strengths off the end until the line fits; cut at a word only as the last resort
      for (var k = st.length; k >= 0; k--) { var s = make(st.slice(0, k)); if (s.length <= T.HEADLINE_MAX) return s; }
      var cut = make([]).slice(0, T.HEADLINE_MAX + 1);
      return (/\s/.test(cut) ? cut.replace(/\s+\S*$/, '') : cut.slice(0, T.HEADLINE_MAX)).replace(/[\s|,·]+$/, '');
    };
    var made = [
      ['Keywords', fit(function (a) { return [role].concat(a).join(' | '); })],
      ['One sentence', fit(function (a) { return role + (years ? ' with ' + years + ' of experience' : '') + (a.length ? (years ? ' in ' : ' focused on ') + andList(a) : ''); })],
      ['What you want next', fit(function (a) { return role + (a.length ? ' | ' + a.join(', ') : '') + (next ? ' | Open to ' + next : years ? ' | ' + years : ''); })]
    ], seen = {}, headlines = [];
    made.forEach(function (h) { if (!seen[h[1]]) { seen[h[1]] = 1; headlines.push({ kind: h[0], text: h[1], length: h[1].length, left: T.HEADLINE_MAX - h[1].length }); } });
    var a = [years ? 'I am ' + article(role) + ' ' + role + ' with ' + years + ' of experience.' : 'I work as ' + article(role) + ' ' + role + '.'];
    if (st.length) a.push((st.length === 1 ? 'My strongest area is ' : 'My strongest areas are ') + andList(st) + '.');
    if (result) a.push(result);
    if (next) a.push('I am now looking for ' + next + '.');
    a.push('The best way to reach me is a message here on LinkedIn.');
    var about = a.join(' ').replace(/([^.])\.\.(?!\.)/g, '$1.');
    return { headlines: headlines, about: about, aboutLength: about.length, strengths: st, empty: !clean(f.role) && !st.length && !years && !next && !result };
  };

  /* ---------- interview answer: situation, task, action, result ---------- */
  var NUMBER = /\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|million|billion|half|halved|double|doubled|twice|triple|tripled|third|quarter|dozen|percent)\b/i;
  T.WPM = 140;                                             // a calm speaking pace, in words a minute
  T.speak = function (sec) { sec = Math.max(0, Math.round(sec)); var m = Math.floor(sec / 60), s = sec % 60; return m ? m + ' min' + (s ? ' ' + s + ' s' : '') : s + ' s'; };
  T.star = function (f) {
    f = f || {};
    var PARTS = [['situation', 'The situation', 'Where and when it happened, in one or two sentences.'], ['task', 'The task', 'What you were asked to do, or the problem that was yours to solve.'],
      ['action', 'The action', 'The steps you took yourself, in order.'], ['result', 'The result', 'What changed because of it, with a number if you have one.']];
    var txt = {}, n = {}, body = [], items = [], add = function (level, t, d) { items.push({ level: level, t: t, d: d }); };
    PARTS.forEach(function (p) { txt[p[0]] = sentence(f[p[0]]); n[p[0]] = wordCount(txt[p[0]]); if (txt[p[0]]) body.push(txt[p[0]]); });
    var learned = sentence(f.learned); if (learned) body.push(learned);
    var text = body.join('\n\n'), words = wordCount(text), sec = Math.round(words / T.WPM * 60), time = T.speak(sec);
    if (!words) return { empty: true, text: '', words: 0, seconds: 0, time: T.speak(0), checks: [], fixes: 0, complete: false, parts: n };
    PARTS.forEach(function (p) { if (!txt[p[0]]) add('fix', p[1] + ' is missing', p[2]); });
    var basis = words + ' words at ' + T.WPM + ' words a minute. ';
    if (sec < 45) add('fix', 'Too short: about ' + time, basis + 'That leaves little room for what you did. Add the steps you took, one sentence each.');
    else if (sec < 60) add('warn', 'A little short: about ' + time, basis + 'Aim for 60 to 90 seconds: add one more step to the action.');
    else if (sec <= 90) add('ok', 'Good length: about ' + time, basis + 'That is inside the 60 to 90 seconds this page aims for.');
    else if (sec <= 120) add('warn', 'A little long: about ' + time, basis + 'Aim for 60 to 90 seconds: shorten the situation first.');
    else add('fix', 'Too long: about ' + time, basis + 'Keep one situation, your two or three main steps and the result.');
    if (txt.result) {
      if (NUMBER.test(txt.result)) add('ok', 'The result has a number', 'A figure makes the outcome easy to remember and easy to check.');
      else add('warn', 'No number in the result', 'Say how much, how many or how fast: a percent, an amount of money, a count, a date met. If nothing was measured, say what people could do afterwards that they could not do before.');
    }
    if (txt.action) {
      var me = (txt.action.match(/\bi\b(?!\.e)/gi) || []).length, we = (txt.action.match(/\bwe\b/gi) || []).length;
      if (!me) add('fix', 'The action never says “I”', (we ? '“We” appears ' + we + ' time' + (we === 1 ? '' : 's') + '. ' : '') + 'The answer is about your part. Say what you did yourself: “I proposed…”, “I wrote…”, “I persuaded…”.');
      else if (we > me) add('warn', 'More “we” than “I” in the action', '“We” appears ' + we + ' times and “I” ' + me + '. Keep the team in the situation and make the action about your own steps.');
      else add('ok', 'The action is about what you did', '“I” appears ' + me + ' time' + (me === 1 ? '' : 's') + (we ? ', “we” ' + we : '') + '.');
      if (n.situation + n.task > n.action) add('warn', 'The setup is longer than the action', 'The situation and the task take ' + (n.situation + n.task) + ' words, the action ' + n.action + '. Cut the background to two or three sentences and spend the time on what you did.');
      else if (txt.situation || txt.task) add('ok', 'The action gets more room than the setup', 'The action takes ' + n.action + ' words, the situation and the task ' + (n.situation + n.task) + '.');
    }
    var rank = { fix: 0, warn: 1, info: 2, ok: 3 };
    items.sort(function (a, b) { return rank[a.level] - rank[b.level]; });
    return { text: text, words: words, seconds: sec, time: time, checks: items, fixes: items.filter(function (i) { return i.level !== 'ok'; }).length,
      complete: PARTS.every(function (p) { return !!txt[p[0]]; }), parts: n };
  };

  /* ---------- resume bullet point: verb + what you did + result ---------- */
  var STRONG = ('accelerated achieved analyzed audited automated boosted built captured championed closed coached consolidated converted created cut debugged decreased delivered deployed designed developed ' +
    'directed doubled drafted drove earned edited eliminated engineered established exceeded expanded fixed formed founded generated grew guided halved hired identified implemented improved increased ' +
    'integrated introduced launched led lifted lowered managed mapped measured mentored merged migrated modernized negotiated onboarded opened optimized organized overhauled owned piloted planned presented ' +
    'prevented produced published raised ran rebuilt recovered recruited redesigned reduced refactored replaced researched resolved restructured retained rewrote saved scaled secured set shipped shortened ' +
    'simplified sold solved standardized started streamlined taught tested trained translated tripled unified won wrote').split(' ');
  var STRONG_SET = {}; STRONG.forEach(function (w) { STRONG_SET[w] = 1; });
  var ING = { built: 'building', cut: 'cutting', drove: 'driving', grew: 'growing', led: 'leading', ran: 'running', rebuilt: 'rebuilding', rewrote: 'rewriting', set: 'setting', sold: 'selling', taught: 'teaching',
    won: 'winning', wrote: 'writing', made: 'making', took: 'taking', brought: 'bringing', kept: 'keeping', got: 'getting', gave: 'giving', held: 'holding', met: 'meeting', paid: 'paying', sent: 'sending',
    spent: 'spending', found: 'finding', began: 'beginning', beat: 'beating', hit: 'hitting', put: 'putting', saw: 'seeing', oversaw: 'overseeing', spoke: 'speaking', split: 'splitting', shut: 'shutting' };
  var WEAK = { responsible: 'Replace “Responsible for” with the action itself: Led, Ran, Managed, Built.', helped: 'Say what your own part was: Built, Wrote, Trained, Fixed.', assisted: 'Say what your own part was: Built, Wrote, Trained, Fixed.',
    worked: 'Say what you made or changed: Built, Wrote, Designed, Fixed.', participated: 'Say what you contributed: Presented, Tested, Organized.', involved: 'Say what you contributed: Presented, Tested, Organized.',
    tasked: 'Say what you did, not what you were told to do.', duties: 'Name one thing you got done instead of a list of duties.', was: 'Start with the action: Led, Built, Cut, Launched.', were: 'Start with the action: Led, Built, Cut, Launched.',
    did: 'Name the action: Built, Wrote, Tested, Sold.', tried: 'Say what you finished, and what it changed.', attempted: 'Say what you finished, and what it changed.', had: 'Start with the action: Led, Built, Cut, Launched.' };
  var DULL = [['responsible for', 'start with what you did: Led, Ran, Built'], ['duties included', 'name one result instead of a list of duties'], ['tasked with', 'say what you did, not what you were told to do'],
    ['in charge of', 'write “Led” or “Managed” and add the size of the thing'], ['helped with', 'name the part that was yours'], ['helped to', 'name the part that was yours'], ['worked on', 'say what you built, wrote or changed'],
    ['assisted with', 'name the part that was yours'], ['assisted in', 'name the part that was yours'], ['participated in', 'say what you contributed'], ['involved in', 'say what you contributed'], ['was part of', 'say what you contributed']];
  T.STRONG = STRONG; T.LINE = 100;                          // about 100 characters fit on one line of a one-column resume: an estimate, not a rule
  // "Rebuilt" -> "rebuilding": from the list for irregular verbs, by rule for -ed verbs, '' when the form is not known
  T.gerund = function (verb) {
    var bits = clean(verb).split(' '), w = (bits[0] || '').toLowerCase(), g = ING[w] || (/ied$/.test(w) ? w.slice(0, -3) + 'ying' : /eed$/.test(w) ? w.slice(0, -1) + 'ing' : /[a-z]{2,}ed$/.test(w) ? w.slice(0, -2) + 'ing' : '');
    return g ? [g].concat(bits.slice(1)).join(' ') : '';
  };
  function pastVerb(w) { return !!(STRONG_SET[w] || ING[w] || (/[a-z]{2,}ed$/.test(w) && !/eed$/.test(w) && w !== 'hundred')); }
  T.bullet = function (f) {
    f = f || {};
    var verb = cap(phrase(f.verb)), what = mid(f.what), result = phrase(f.result), items = [], add = function (level, t, d) { items.push({ level: level, t: t, d: d }); };
    if (!verb && !what && !result) return { empty: true, variants: [], checks: [], passed: 0, of: 0 };
    var first = (verb.split(' ')[0] || '').toLowerCase(), r0 = (result.split(' ')[0] || '').toLowerCase(), base = [verb, what].filter(Boolean).join(' ');
    var kind = !result ? 'none' : pastVerb(r0) ? 'verb' : /[a-z]{3,}ing$/.test(r0) ? 'ing' : 'other';
    var r = kind === 'other' ? result : result.charAt(0).toLowerCase() + result.slice(1), g = what ? T.gerund(verb) : '', v = [];
    if (kind === 'verb') { v.push(['Action first', base + ', which ' + r], ['Short', base + ' and ' + r]); if (g) v.push(['Result first', cap(r) + ' by ' + g + ' ' + what]); }
    else if (kind === 'ing') v.push(['Action first', base + ', ' + r]);
    else if (kind === 'other') { v.push(['Action first', base + ': ' + result], ['Short', base + '; ' + result]); if (g) v.push(['Result first', cap(result) + ' after ' + g + ' ' + what]); }
    else v.push(['Action only', base]);
    var variants = v.map(function (x) { return { kind: x[0], text: x[1], length: x[1].length, lines: Math.max(1, Math.ceil(x[1].length / T.LINE)) }; }), main = variants[0], all = [verb, what, result].join(' ');
    if (!verb) add('fix', 'No action verb', 'Start the line with what you did, in one word: Built, Led, Cut, Launched, Negotiated.');
    else if (WEAK[first]) add('fix', '“' + cap(first) + '” is a weak way to start', WEAK[first]);
    else if (STRONG_SET[first]) add('ok', 'Starts with a strong verb: ' + cap(first), 'One word that says what you did.');
    else add('info', '“' + cap(first) + '” is not on our verb list', 'Keep it if it is a past-tense verb that names exactly what you did. The verbs this page counts as strong are listed below.');
    if (!what) add('fix', 'Nothing after the verb', 'Say what you built, led, changed or sold, and for whom.');
    if (kind === 'none') add('fix', 'No result', 'Add what changed because of your work: time saved, money earned, errors avoided, people served.');
    else if (kind !== 'verb') add('info', 'Start the result with a past-tense verb', 'Written as “cut…”, “saved…”, “raised…” or “won…”, the result fits more sentence patterns and you get more variants.');
    if (NUMBER.test(what + ' ' + result)) add('ok', 'Has a number', 'A figure tells the reader how big the work was.');
    else add('warn', 'No number', 'Add how much, how many or how fast: a percent, an amount, a count of users, a team size, a deadline.');
    if (main.length < 40) add('warn', 'Short: ' + main.length + ' characters', 'The line says little so far. Add what the work was for and what it changed.');
    else if (main.length <= 2 * T.LINE) add('ok', 'Length is fine: ' + main.length + ' characters, about ' + main.lines + ' line' + (main.lines === 1 ? '' : 's'), 'One to two lines is easy to scan.');
    else add('warn', 'Long: ' + main.length + ' characters, about ' + main.lines + ' lines', 'Keep a bullet point to two lines. Cut adjectives, and tools that are already in your skills list.');
    var dull = findPhrases(all, DULL);
    if (dull.length) add('fix', 'Duty wording: ' + dull.map(function (x) { return '“' + x.term + '”'; }).join(', '), cap(dull.map(function (x) { return '“' + x.term + '”: ' + x.tip; }).join('. ')) + '.');
    else add('ok', 'No “responsible for” wording', 'The line describes something you did, not a duty you held.');
    if (/\b(?:i|my|we)\b(?!\.e)/i.test(all)) add('info', 'Leave out “I”, “my” and “we”', 'Resume bullet points start with the verb; the reader knows the line is about you.');
    var rank = { fix: 0, warn: 1, info: 2, ok: 3 }, scored = items.filter(function (i) { return i.level !== 'info'; });
    items.sort(function (a, b) { return rank[a.level] - rank[b.level]; });
    return { variants: variants, checks: items, kind: kind, passed: scored.filter(function (i) { return i.level === 'ok'; }).length, of: scored.length };
  };

  /* ---------- one line under a job in the resume builder, checked as it is typed: the rules of the bullet point tool, in a few words ----------
     A present-tense verb ("Lead", "Manages") is accepted: the current job is often written that way. */
  var NOW_VERB = { lead: 1, leads: 1, build: 1, builds: 1, run: 1, runs: 1, write: 1, writes: 1, grow: 1, grows: 1, drive: 1, drives: 1, sell: 1, sells: 1, teach: 1, teaches: 1,
    win: 1, wins: 1, set: 1, sets: 1, cut: 1, cuts: 1, rebuild: 1, rebuilds: 1, rewrite: 1, rewrites: 1, oversee: 1, oversees: 1, make: 1, makes: 1, keep: 1, keeps: 1, hold: 1, holds: 1 };
  function anyVerb(w) {
    if (!w) return false;
    if (pastVerb(w) || NOW_VERB[w]) return true;
    var b = w.replace(/(?:es|s)$/, ''), forms = [w + 'd', w + 'ed', b + 'd', b + 'ed', w.replace(/y$/, 'ied'), b.replace(/y$/, 'ied'), w + w.slice(-1) + 'ed', w.replace(/ies$/, 'ied')];
    return forms.some(function (f) { return STRONG_SET[f]; });
  }
  T.lineHints = function (line) {
    var s = clean(String(line == null ? '' : line).replace(/^\s*(?:[-*•·▪◦‣–—>]|\d{1,2}[.)])\s*/, ''));
    if (!s) return null;
    var out = [], add = function (level, t) { out.push({ level: level, t: t }); };
    var first = (s.split(' ')[0] || '').toLowerCase().replace(/[^a-z-]/g, ''), dull = findPhrases(s, DULL);
    if (dull.length) add('fix', '“' + cap(dull[0].term) + '”: ' + dull[0].tip);
    else if (WEAK[first]) add('fix', WEAK[first]);
    else if (!anyVerb(first)) add('warn', 'Start with what you did: Built, Led, Cut, Launched');
    if (!hasFigure(s) && !NUMBER.test(s.replace(/\b(?:19|20)\d{2}\b|\bone\b/gi, ''))) add('warn', 'Add a number: how many, how much, how fast');
    if (s.length > 2 * T.LINE) add('warn', 'Long: ' + s.length + ' characters, over two lines of the page');
    else if (s.length < 30) add('warn', 'Short: say what it changed');
    if (/\b(?:i|my|we|our|me)\b(?!\.e)/i.test(s)) add('info', 'Leave out “I”, “my” and “we”');
    return { text: s, hints: out, ok: !out.some(function (h) { return h.level !== 'info'; }) };
  };

  /* ---------- the request for an AI assistant to write the summary, in a tone the visitor picks (resumai offers a tone) ---------- */
  T.TONES = [['plain', 'Plain'], ['confident', 'Confident'], ['short', 'Short'], ['warm', 'Warm']];
  T.summaryAsk = function (cv, tone, post) {
    var ask = {
      plain: 'Write a resume summary of 2 or 3 sentences from my resume below: my current role, my strongest skills and one result. Plain words, no buzzwords.',
      confident: 'Write a confident resume summary of 2 or 3 sentences from my resume below. Open with my role and years of experience, then my strongest result with its number, then the skills I am best at. Active verbs; no “helped”, “assisted” or other hedging words; no buzzwords.',
      short: 'Write a resume summary of at most 2 short sentences (under 35 words) from my resume below: my role and my single strongest result. No adjectives about me.',
      warm: 'Write a warm, friendly resume summary of 2 or 3 sentences from my resume below: who I help and how, my strongest skills and one result. Natural words, as I would say it to a person, no buzzwords.'
    }[tone] || '';
    if (!ask) return T.summaryAsk(cv, 'plain', post);
    return ask + ' Do not add anything that is not in my resume.' + (post ? ' Aim it at the job posting below: lead with what it asks for, where my resume has it.\n\nJOB POSTING:\n' + post : '') + '\n\nMY RESUME:\n' + cv;
  };

  /* ---------- date ranges in running text: "Jan 2021 – Mar 2023", "2019–2021", "03/2020 - present" ---------- */
  var MON3 = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
  var MON = 'jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?';
  var POINT = '(?:(?:' + MON + ')\\.?,?\\s+\\d{4}|\\d{1,2}[/.]\\d{4}|\\d{4}[/.-]\\d{1,2}(?![/.\\d-])|\\d{4}|present|current|now|today|ongoing|date)';
  var RANGE_SRC = '(^|[^a-z0-9/.-])(' + POINT + ')\\s*(?:[-–—−]|to|until|till|through)\\s*(' + POINT + ')(?![a-z0-9])';
  function monthNow(today) {                               // "2026-11-13" (or nothing: the real date) -> months since year 0
    var m = /^(\d{4})-(\d{2})/.exec(today || ''), d = new Date();
    return m ? +m[1] * 12 + +m[2] - 1 : d.getFullYear() * 12 + d.getMonth();
  }
  function monthOf(s, end, now) {                          // one end of a range -> months since year 0; a bare year means January at the start and December at the end
    s = s.toLowerCase().trim();
    if (/^(?:present|current|now|today|ongoing|date)$/.test(s)) return end ? now : NaN;
    var m, y, mo;
    if ((m = /^([a-z]+)\.?,?\s+(\d{4})$/.exec(s))) { mo = MON3.indexOf(m[1].slice(0, 3)); y = +m[2]; }
    else if ((m = /^(\d{1,2})[/.](\d{4})$/.exec(s))) { mo = +m[1] - 1; y = +m[2]; }
    else if ((m = /^(\d{4})[/.-](\d{1,2})$/.exec(s))) { y = +m[1]; mo = +m[2] - 1; }
    else if ((m = /^(\d{4})$/.exec(s))) { y = +m[1]; mo = end ? 11 : 0; }
    else return NaN;
    if (!(mo >= 0 && mo <= 11) || y < 1950 || y > Math.floor(now / 12) + 1) return NaN;
    return Math.min(y * 12 + mo, end ? now : Infinity);
  }
  T.monthLabel = function (i) { return MONTH_NAMES[mod(i, 12)].slice(0, 3) + ' ' + Math.floor(i / 12); };
  // Every date range the text holds, with the line it stands on. Ranges that end before they start, and dates that are not dates, are left out.
  T.dateRanges = function (text, today) {
    var now = monthNow(today), out = [];
    String(text || '').split(/\r?\n/).forEach(function (ln, i) {
      var rx = new RegExp(RANGE_SRC, 'gi'), m;
      while ((m = rx.exec(ln))) {
        var a = monthOf(m[2], false, now), b = monthOf(m[3], true, now);
        if (!isNaN(a) && !isNaN(b) && a <= b) out.push({ start: a, end: b, open: /^[a-z]+$/i.test(m[3].trim()), years: /^\d{4}$/.test(m[2].trim()) || /^\d{4}$/.test(m[3].trim()), raw: clean(m[2] + ' – ' + m[3]), line: clean(ln), at: i });
      }
    });
    return out;
  };
  // Breaks of more than `min` months (six unless told otherwise) between the ranges, and the time since the last one ended.
  T.gaps = function (ranges, today, min) {
    var now = monthNow(today), list = (ranges || []).slice().sort(function (x, y) { return x.start - y.start || x.end - y.end; }), out = [], last = null;
    min = min == null ? 6 : min;
    list.forEach(function (r) {
      if (last && r.start - last.end - 1 > min) out.push({ months: r.start - last.end - 1, from: last.end + 1, to: r.start - 1, after: last, before: r });
      if (!last || r.end > last.end) last = r;
    });
    if (last && now - last.end > min) out.push({ months: now - last.end, from: last.end + 1, to: now, after: last, before: null });
    return out;
  };

  /* ---------- resume review: six plain checks, ten points ---------- */
  var SECTIONS = [
    ['experience', /^(?:work|professional|relevant|career)?\s*(?:experience|employment(?: history)?|work history|career history)$/i],
    ['education', /^(?:education(?: (?:and|&) training)?|academic background|studies|qualifications)$/i],
    ['skills', /^(?:technical|key|core|hard|top)?\s*(?:skills(?: (?:and|&) (?:tools|technologies))?|competencies|technologies|tech stack|stack|tools)$/i],
    ['summary', /^(?:(?:professional|career|personal)?\s*(?:summary|profile|objective|statement)|about(?: me)?)$/i],
    ['other', /^(?:(?:side |personal )?projects|certifications?|certificates|languages|awards|publications|interests|hobbies|references|volunteering|volunteer work|courses|training|contact|links)$/i]
  ];
  function heading(s) {                                    // "Experience", "SKILLS:", "Skills: Python, Go" -> { section, rest }
    var m = /^([A-Za-z &]{3,40}?)\s*:\s*(.*)$/.exec(s), name = (m ? m[1] : s).trim(), rest = m ? m[2].trim() : '';
    if (name.split(/\s+/).length > 4 || /[.!?]$/.test(name)) return null;
    for (var k = 0; k < SECTIONS.length; k++) if (SECTIONS[k][1].test(name)) return { section: SECTIONS[k][0], rest: rest };
    return null;
  }
  function cut(s, n) { s = clean(s); n = n || 140; return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s; }
  function hasFigure(s) { return /\d/.test(String(s).replace(/\b(?:19|20)\d{2}\b/g, '')) || /\b(?:percent|doubled|halved|tripled)\b/i.test(s); }
  T.REVIEW = { screen: 12, summary: 60, before: 10, list: 20, gap: 6, onePage: 650, twoPages: 1300, thin: 250, least: 150 };     // the thresholds, named on the page under “How it works”
  T.resumeReview = function (text, today) {
    text = String(text || '').replace(/\r/g, '');
    var words = wordCount(text), R = T.REVIEW;
    if (words < 80) return { error: 'short', words: words };
    // every line gets a section: the part before the first heading is "top"; a line with a date range starts the experience when no heading did
    var rows = [], sec = 'top', named = false;
    text.split('\n').forEach(function (raw, i) {
      var s = raw.trim(); if (!s) return;
      var h = BULLET.test(raw) ? null : heading(s), ranges = T.dateRanges(s, today), row = { at: i, s: s, head: false, bullet: BULLET.test(raw), words: wordCount(s), lines: Math.max(1, Math.ceil(s.length / T.LINE)), ranges: ranges };
      if (h && !(sec === 'skills' && h.section === 'other' && h.rest)) {           // "Languages: Python, Go" inside the skills block is a list, not a new section
        sec = h.section; if (sec === 'experience') named = true;
        row.head = true; row.rest = h.rest;
      } else if (ranges.length && !named && (sec === 'top' || sec === 'summary' || sec === 'skills')) sec = 'experience';
      row.sec = sec; rows.push(row);
    });
    var of = function (name) { return rows.filter(function (r) { return r.sec === name && !r.head; }); };
    var exp = of('experience'), bullets = exp.filter(function (r) { return r.bullet; });
    if (!bullets.length) bullets = exp.filter(function (r) { return r.words >= 8 && !r.ranges.length; });
    var checks = [], fixes = [], strengths = [];
    var done = function (id, name, points, max, t, good) { checks.push({ id: id, name: name, points: points, max: max, t: t }); if (points === max && good) strengths.push({ name: name, t: t, d: good }); };
    var fix = function (id, t, d, q) { fixes.push({ id: id, t: t, d: d, q: (q || []).filter(Boolean).map(function (x) { return cut(x); }) }); };

    // 1. the first screen: what the first 12 lines of the page hold (a long line counts as several)
    var line = 0, firstJob = null, hold = {}, lost = 0;
    rows.forEach(function (r) {
      var from = line + 1; line += r.lines;
      if (r.sec === 'experience' && !r.head && firstJob == null) firstJob = from;
      if (!(r.head && r.sec === 'experience')) for (var k = from; k <= Math.min(line, R.screen); k++) hold[r.sec] = (hold[r.sec] || 0) + 1;      // the heading “Experience” alone is not a job
    });
    var NAMES = { top: 'your name and contact details', summary: 'the summary', skills: 'the skills list', education: 'education', other: 'other sections', experience: 'experience' };
    var held = ['top', 'summary', 'skills', 'education', 'other', 'experience'].filter(function (k) { return hold[k]; }).map(function (k) { return NAMES[k] + ' (' + hold[k] + ')'; });
    var summary = rows.filter(function (r) { return r.sec === 'summary' && (!r.head || r.rest); }).concat(named || firstJob != null ? rows.filter(function (r) { return r.sec === 'top' && r.words >= 15; }) : []);
    var sumWords = summary.reduce(function (s, r) { return s + (r.head ? wordCount(r.rest) : r.words); }, 0);
    var skillRows = rows.filter(function (r) { return r.sec === 'skills' && (r.head ? r.rest : true); }), seen = {}, skills = [];
    skillRows.forEach(function (r) {
      (r.head ? r.rest : r.s.replace(/^\s*(?:[-*•·▪◦‣–—>]|\d{1,2}[.)])\s+/, '').replace(/^[A-Za-z &/]{2,30}:\s*/, '')).replace(/[()]/g, ',').split(/[,;•·|]+/).forEach(function (x) {
        x = clean(x).replace(/^(?:and|&)\s+/i, '').replace(/\.$/, ''); var k = x.toLowerCase();
        if (x && x.length <= 40 && x.split(' ').length <= 4 && !seen[k]) { seen[k] = 1; skills.push(x); }
      });
    });
    var skillsFirst = skillRows.length && (firstJob == null || skillRows[0].at < (exp[0] ? exp[0].at : Infinity));
    if (firstJob == null) { lost = 2; fix('screen', 'No job with dates was found', 'We could not find an “Experience” heading or a line with a date range, so the review cannot tell where your work history starts. Put each job on its own line with its dates.', []); }
    else {
      if (firstJob > R.screen) { lost++; fix('screen', 'The first job starts on line ' + firstJob, 'The first ' + R.screen + ' lines hold ' + andList(held) + '. A reader who stops there has not seen where you worked. Move the latest job up, or shorten what stands above it.', [(summary[0] || skillRows[0] || rows[0]).s]); }
      if (sumWords > R.summary) { lost++; fix('screen', 'The summary runs to ' + sumWords + ' words', 'Keep it to two or three lines (up to ' + R.summary + ' words): your role, your years of experience and your strongest result. The rest belongs under the jobs.', [summary[0].s]); }
      if (skillsFirst && skills.length > R.before) { lost++; fix('screen', skills.length + ' skills are listed before any job', 'A long list of tools ahead of the work history says what you have touched, not what you did with it. Keep up to ' + R.before + ' there, or move the list below the experience.', [skillRows[0].head ? skillRows[0].rest : skillRows[0].s]); }
    }
    done('screen', 'First screen', Math.max(0, 2 - lost), 2, firstJob == null ? 'No job found on the page' : lost ? 'The first ' + R.screen + ' lines hold ' + andList(held) : 'Your latest job starts on line ' + firstJob + ' of the page',
      'The first ' + R.screen + ' lines hold ' + andList(held) + '.');

    // 2. wording: duties instead of results
    var duty = (bullets.length ? bullets : exp).filter(function (r) { return findPhrases(r.s, DULL).length; });
    if (duty.length) fix('wording', duty.length + ' line' + (duty.length === 1 ? ' describes a duty' : 's describe duties') + ', not a result', 'Lines that open with “' + findPhrases(duty[0].s, DULL)[0].term + '” and similar say what the job was. Start each with what you did (Built, Led, Cut) and end with what it changed.', duty.slice(0, 5).map(function (r) { return r.s; }));
    done('wording', 'Wording', duty.length === 0 ? 2 : duty.length <= 2 ? 1 : 0, 2, duty.length ? duty.length + ' line' + (duty.length === 1 ? '' : 's') + ' with duty wording' : 'No “responsible for” wording',
      'None of the lines under your jobs uses “responsible for”, “worked on”, “participated in” or the other duty phrases on our list.');

    // 3. numbers
    var withNum = bullets.filter(function (r) { return hasFigure(r.s); }), share = bullets.length ? withNum.length / bullets.length : 0, plain3 = bullets.filter(function (r) { return !hasFigure(r.s); });
    if (!bullets.length) fix('numbers', 'No bullet points found under your jobs', 'Describe each job in three to five short lines that start with a dash, one piece of work per line.', []);
    else if (share < 0.5) fix('numbers', withNum.length + ' of ' + bullets.length + ' bullet points contain a number', 'Add a figure where you honestly can: how many users, how much faster, what budget, how large the team. Half or more of the lines with a number earns full points.', plain3.slice(0, 3).map(function (r) { return r.s; }));
    done('numbers', 'Numbers', share >= 0.5 ? 2 : share >= 0.25 ? 1 : 0, 2, bullets.length ? withNum.length + ' of ' + bullets.length + ' bullet points have a number' : 'No bullet points found',
      withNum.length ? 'For example: “' + cut(withNum[0].s, 110) + '”' : '');

    // 4. skills: the list against the experience text
    var expText = (exp.length ? exp : rows.filter(function (r) { return r.sec !== 'skills'; })).map(function (r) { return r.s; }).join('\n');
    var unused = skills.filter(function (x) { return !new RegExp('(^|[^a-z0-9+#])' + x.toLowerCase().replace(/[.*+?^${}()|[\]\\\/]/g, '\\$&') + '(?![a-z0-9+#])', 'i').test(expText); });
    var uShare = skills.length ? unused.length / skills.length : 0, sPts = !skills.length ? 0.5 : (uShare <= 1 / 3 ? 1 : uShare <= 2 / 3 ? 0.5 : 0) + (skills.length <= R.list ? 0.5 : 0);
    if (!skills.length) fix('skills', 'No skills line found', 'Add one line headed “Skills” with the tools and methods you can be asked about, each of them also named in the job where you used it.', []);
    else {
      if (uShare > 1 / 3) fix('skills', unused.length + ' of ' + skills.length + ' listed skills never appear under a job', 'Not found in your experience text: ' + unused.slice(0, 12).join(', ') + (unused.length > 12 ? ' and ' + (unused.length - 12) + ' more' : '') + '. Name each skill in the job where you used it, in the same spelling, or take it off the list.', [skillRows[0].head ? skillRows[0].rest : skillRows[0].s]);
      if (skills.length > R.list) fix('skills', 'The skills list has ' + skills.length + ' entries', 'Past ' + R.list + ' a list stops saying what you are good at. Keep the skills the jobs you want ask for and that your experience backs up.', []);
    }
    done('skills', 'Skills', sPts, 1.5, !skills.length ? 'No skills line found' : unused.length ? unused.length + ' of ' + skills.length + ' listed skills are not in the experience text' : 'All ' + skills.length + ' listed skills appear under a job',
      skills.length + ' skills are listed, and ' + (unused.length ? 'all but ' + unused.length + ' of them also appear' : 'every one of them also appears') + ' in the text of your jobs.');

    // 5. gaps between the date ranges that could be read
    var ranges = []; rows.forEach(function (r) { r.ranges.forEach(function (x) { ranges.push(x); }); });
    var gaps = T.gaps(ranges, today, R.gap);
    if (!ranges.length) fix('gaps', 'The dates could not be read', 'We found no date range in a form we can read, such as “Jan 2021 – Mar 2023”, “2019–2021” or “03/2020 – present”, so gaps were not checked. Give every job a start and an end in one of these forms.', []);
    gaps.forEach(function (g) {
      if (g.before) fix('gaps', 'A break of ' + g.months + ' months: ' + T.monthLabel(g.from) + ' to ' + T.monthLabel(g.to), 'Nothing is listed between these two entries' + (g.after.years || g.before.years ? ' (a range given in years only is counted from January of the first year to December of the last)' : '') + '. A gap is not a fault, but a reader will ask. Add one line saying what you did: study, care, travel, freelance work.', [g.after.line, g.before.line]);
      else fix('gaps', 'Nothing listed for the last ' + g.months + ' months', 'Your latest entry ends in ' + T.monthLabel(g.after.end) + '. If you are still in that job, write “present”. If not, add a line for what you have done since.', [g.after.line]);
    });
    done('gaps', 'Gaps', !ranges.length ? 0.5 : gaps.length === 0 ? 1 : gaps.length === 1 ? 0.5 : 0, 1, !ranges.length ? 'Dates could not be read' : gaps.length ? gaps.length + ' break' + (gaps.length === 1 ? '' : 's') + ' of more than ' + R.gap + ' months' : 'No break of more than ' + R.gap + ' months',
      ranges.length + ' date range' + (ranges.length === 1 ? ' was' : 's were') + ' read, and none of them leaves more than ' + R.gap + ' months uncovered.');

    // 6. length
    var long = exp.filter(function (r) { return r.s.length > 2 * T.LINE; }), pages = words <= R.onePage ? 'about one page' : words <= R.twoPages ? 'about two pages' : 'more than two pages';
    var lenPts = words >= R.thin && words <= R.twoPages ? 1 : words >= R.least && words < R.thin ? 0.5 : 0;
    if (words < R.thin) fix('length', 'Short: ' + words + ' words', 'A full page holds roughly 450 to 650 words. Check that the whole resume was pasted, then give each job three to five lines about what you did and what changed.', []);
    else if (words > R.twoPages) fix('length', 'Long: ' + fmt(words) + ' words, more than two pages', 'Cut jobs older than ten years to one line each and keep the detail for the work that matches the jobs you want.', []);
    if (long.length) fix('length', long.length + ' line' + (long.length === 1 ? '' : 's') + ' longer than two lines of the page', 'A bullet point of more than about ' + 2 * T.LINE + ' characters is a paragraph. Split it, or keep the one result that matters.', long.slice(0, 3).map(function (r) { return r.s; }));
    done('length', 'Length', lenPts + (long.length ? 0 : 0.5), 1.5, fmt(words) + ' words, ' + pages + (long.length ? '; ' + long.length + ' over-long line' + (long.length === 1 ? '' : 's') : ''),
      fmt(words) + ' words is ' + pages + ', and no line under your jobs runs past two lines.');

    var score = checks.reduce(function (s, c) { return s + c.points; }, 0), order = {};
    checks.forEach(function (c) { order[c.id] = c.max - c.points; });
    fixes.sort(function (a, b) { return order[b.id] - order[a.id]; });        // the checks that cost the most points come first
    return { score: score, verdict: score >= 8.5 ? 'Reads well on a first skim' : score >= 6.5 ? 'Solid, with a few things to tighten' : score >= 4.5 ? 'Readable, but the best points are hard to find' : 'Hard to skim: start with the first fixes on the list',
      words: words, pages: pages, checks: checks, strengths: strengths, weaknesses: checks.filter(function (c) { return c.points < c.max; }), fixes: fixes,
      bullets: bullets.length, withNumbers: withNum.length, skills: skills, unused: unused, ranges: ranges, gaps: gaps, firstJob: firstJob, summaryWords: sumWords, duty: duty.length };
  };

  /* ---------- can a hiring system read it? ---------- */
  // A hiring system (ATS) turns a resume into fields: contact details, jobs, dates, education, skills. These six checks look for what such a
  // reader needs and for the signs of a layout that falls apart when a file becomes text. They see text only and do not touch the score above.
  T.atsCheck = function (text, today) {
    text = String(text || '').replace(/\r/g, '');
    var words = wordCount(text);
    if (words < 80) return { error: 'short', words: words };
    var lines = text.split('\n').filter(function (l) { return l.trim(); }), found = {}, items = [];
    var add = function (id, ok, good, bad, d, q, level) { items.push({ id: id, ok: ok, level: ok ? 'ok' : level || 'fix', t: ok ? good : bad, d: ok ? '' : d, q: ok ? [] : q || [] }); };
    var sample = function (list) { return list.slice(0, 2).map(function (l) { return cut(l, 90); }); };
    lines.forEach(function (l) { var h = heading(l.trim()); if (h) found[h.section] = 1; });

    var phone = false, rx = /\+?\d[\d ().\-]{6,18}\d/g, m;
    while (!phone && (m = rx.exec(text))) {
      var n = m[0].replace(/\D/g, '').length;
      phone = n >= 8 && n <= 15 && (m[0].match(/\b(?:19|20)\d{2}\b/g) || []).length < 2;       // "2015 - 2018" is a date range, not a number to call
    }
    var email = /[^\s@<>()|,;:]+@[^\s@<>()|,;:]+\.[a-z]{2,}/i.exec(text);
    add('email', !!email, 'Email address found: ' + (email ? email[0] : ''), 'No email address found', 'Put it in the body of the page as plain text, near your name. Text in a page header or inside a picture is often not read.');
    add('phone', phone, 'Phone number found', 'No phone number found', 'Add one next to your email, with the country code if you apply abroad.', null, 'warn');

    var names = { experience: 'Experience', education: 'Education', skills: 'Skills' }, none = Object.keys(names).filter(function (k) { return !found[k]; }).map(function (k) { return names[k]; });
    var spaced = lines.filter(function (l) { return /^(?:\S ){3,}\S$/.test(l.trim()); });
    add('headings', !none.length, 'Standard headings found: Experience, Education, Skills', 'Heading not recognised: ' + none.join(', '),
      'Give each part a plain one-line heading with the usual name. Creative names such as “Where I’ve been” tell a parser nothing.' + (spaced.length ? ' Letters with spaces between them are read as separate letters.' : ''), sample(spaced));

    var ranges = T.dateRanges(text, today);
    add('dates', ranges.length > 0, ranges.length + (ranges.length === 1 ? ' date range can be read' : ' date ranges can be read'), 'No date range can be read',
      'Write the dates of each job the same way, on the job’s own line: Jan 2021 – Mar 2023, 03/2021 – 03/2023 or 2021 – 2023. Hiring systems use them to work out your experience.');

    var cols = lines.filter(function (l) { var s = l.trim(); return /\S(?:\t| {3,})\S/.test(s) || /^[|│┃]|[|│┃]$/.test(s); });
    add('columns', cols.length < 3, 'One column: no sign of a table or side-by-side text', cols.length + ' lines look like columns or a table',
      'Text placed side by side can be read straight across, mixing two parts of the page. Keep everything in one column, with no tables or text boxes.', sample(cols));

    var odd = lines.filter(function (l) { return /[-�☀-➿]|[\uD83C-\uD83E][\uDC00-\uDFFF]|\(cid:\d+\)/.test(l); });
    add('symbols', !odd.length, 'No icons or broken characters', odd.length + (odd.length === 1 ? ' line has' : ' lines have') + ' icons or broken characters',
      'Icons from special fonts and emoji can turn into empty boxes or stray codes. Write “Email” and “Phone” as words, and keep plain dots or dashes for lists.', sample(odd), 'warn');

    var rank = { fix: 0, warn: 1, ok: 2 }, passed = items.filter(function (x) { return x.ok; }).length;
    items = items.map(function (x, i) { return [x, i]; }).sort(function (a, b) { return rank[a[0].level] - rank[b[0].level] || a[1] - b[1]; }).map(function (x) { return x[0]; });
    return { passed: passed, total: items.length, items: items };
  };

  /* ---------- LinkedIn profile review: headline and About ---------- */
  var BUZZ = ['passionate', 'results-driven', 'results-oriented', 'guru', 'ninja', 'rockstar', 'rock star', 'wizard', 'synergy', 'synergies', 'thought leader', 'visionary', 'detail-oriented', 'team player',
    'self-starter', 'go-getter', 'hard-working', 'hardworking', 'motivated', 'innovative', 'strategic thinker', 'proven track record', 'outside the box', 'out of the box', 'game-changer', 'seasoned', 'driven'];
  var ROLE = /\b(?:engineer|developer|programmer|designer|architect|analyst|scientist|researcher|manager|director|lead|head of|officer|founder|co-founder|owner|president|vp|ceo|cto|cfo|coo|cmo|consultant|advisor|adviser|specialist|strategist|coordinator|administrator|assistant|associate|recruiter|sourcer|marketer|copywriter|writer|editor|journalist|translator|accountant|bookkeeper|auditor|controller|lawyer|attorney|paralegal|nurse|doctor|physician|pharmacist|therapist|teacher|tutor|professor|lecturer|trainer|coach|technician|mechanic|electrician|operator|driver|representative|agent|broker|buyer|planner|producer|photographer|illustrator|animator|artist|tester|qa|sre|devops|sysadmin|student|graduate|intern|apprentice|freelancer|contractor|executive|supervisor|partner|generalist|clerk|chef|pilot|scrum master|product owner|salesperson)\b/i;
  var LOOKING = /#?open\s?to\s?work|open to (?:new )?(?:opportunities|roles|offers|work)|(?:looking|seeking|searching) for (?:a |an |my )?(?:new |next )?(?:job|role|position|opportunit(?:y|ies)|challenges?)|actively (?:looking|seeking)|job ?seeker|unemployed|available (?:immediately|now)|between jobs/gi;
  var ASK = /\b(?:contact|reach|e-?mail|message|dm|get in touch|connect|write to|call me|let[’']s talk|book a|open to|looking for|hire me|available for)\b|[\w.+-]+@[\w-]+\.[\w.]+|https?:\/\/|www\./i;
  var DOES = /\bI(?:[’']m| am| help| build| design| lead| write| work| manage| run| create| develop| teach| sell| make| turn| speciali[sz]e| focus| support| analy[sz]e| plan| fix| grow| train| coach| recruit| hire| translate| edit| test| automate| ship| deliver| advise| care| treat)\b/i;
  var WHOM = /\b(?:help(?:s|ing)?|serv(?:e|es|ing)|clients?|customers?|users?|teams?|companies|businesses|startups?|founders?|patients?|students?|brands?|agencies|employers?|organi[sz]ations|nonprofits|readers|shoppers)\b/i;
  var EMOJI; try { EMOJI = new RegExp('\\p{Extended_Pictographic}', 'gu'); } catch (e) { EMOJI = /[☀-➿]|[\uD83C-\uD83E][\uDC00-\uDFFF]/g; }
  T.OPENING = 300;                                         // the part of the About text this page treats as visible before “see more”
  T.linkedinReview = function (f) {
    f = f || {};
    var head = clean(f.headline), about = String(f.about || '').replace(/\r/g, '').trim(), items = [];
    if (!head && !about) return { empty: true, items: [], fixes: 0, headline: 0, about: 0, opening: '' };
    var add = function (level, t, d, q) { items.push({ level: level, t: t, d: d, q: (q || []).filter(Boolean).map(function (x) { return cut(x, 160); }) }); };
    var sents = (about.match(/[^.!?\n]+[.!?]*/g) || []).map(clean).filter(Boolean), holding = function (rx) { return sents.filter(function (s) { return s.search(rx) >= 0; })[0] || ''; };
    var emoji = function (s) { return (s.match(EMOJI) || []).length; }, upper = function (s) { var l = s.replace(/[^A-Za-z]/g, ''); return l.length ? l.replace(/[^A-Z]/g, '').length / l.length : 0; };

    if (!head) add('fix', 'No headline', 'Paste the line that stands under your name on LinkedIn. It is the only text people see next to your name in search results and comments.');
    else {
      if (head.length > T.HEADLINE_MAX) add('fix', 'The headline is ' + head.length + ' characters: ' + (head.length - T.HEADLINE_MAX) + ' over the limit', 'LinkedIn cuts a headline at ' + T.HEADLINE_MAX + ' characters. Everything from this point is lost:', [head.slice(T.HEADLINE_MAX)]);
      else if (head.length < 30) add('info', 'The headline uses ' + head.length + ' of ' + T.HEADLINE_MAX + ' characters', 'There is room for your field, your main skills or the kind of customer you work for.', [head]);
      else add('ok', 'Headline length: ' + head.length + ' of ' + T.HEADLINE_MAX + ' characters', 'Inside the limit.');
      var looking = head.match(LOOKING), role = ROLE.test(head);
      var rest = head.replace(LOOKING, ' ').replace(new RegExp(ROLE.source, 'gi'), ' ').replace(/(?:\bat\b|@)\s+[A-Z][\w&.-]*(?:\s+[A-Z][\w&.-]*)*/g, ' ').toLowerCase().match(/[a-z][a-z+#.-]{2,}/g) || [];
      var field = rest.filter(function (w) { return !STOP[w] && !/^(?:senior|junior|principal|staff|chief|mid|level|experienced|new|next)$/.test(w); }).length > 0;
      if (looking && !role) add('fix', 'The headline only says you are looking', '“' + looking[0] + '” tells a recruiter you are available, not what you do. Lead with your job title and your field; LinkedIn has a separate “Open to work” setting for the rest.', [head]);
      else if (!role) add('warn', 'No job title found in the headline', 'We looked for a title such as engineer, designer, manager or nurse and found none. A slogan or a company name does not tell a searcher what you do. If your title is an unusual one, ignore this.', [head]);
      else if (!field) add('info', 'A job title, but no field or specialty', 'Add what kind of work it is or who it is for: the industry, your main tools, the type of customer.', [head]);
      else add('ok', 'The headline names a role and a field', 'A searcher can tell what you do from this line alone.');
      var hb = findPhrases(head, BUZZ);
      if (hb.length) add('warn', 'Buzzword' + (hb.length === 1 ? '' : 's') + ' in the headline: ' + hb.map(function (x) { return x.term; }).join(', '), 'These words fit any profile. Use the space for a skill, a field or a result.', [head]);
      if (head.replace(/[^A-Za-z]/g, '').length >= 12 && upper(head) > 0.6) add('warn', 'The headline is written in capital letters', 'Capitals read as shouting and are harder to scan. Keep them for abbreviations.', [head]);
      if (emoji(head) > 2) add('warn', emoji(head) + ' emoji in the headline', 'One or two as separators are fine; more push the words out of the visible part.', [head]);
    }

    var opening = about.length > T.OPENING ? about.slice(0, T.OPENING + 1).replace(/\s+\S*$/, '') : about;
    if (!about) add('fix', 'No About text', 'Paste your About section to have it checked. A profile without one leaves the reader with job titles only.');
    else {
      if (about.length > T.ABOUT_MAX) add('fix', 'The About text is ' + fmt(about.length) + ' characters: over the limit', 'LinkedIn accepts ' + fmt(T.ABOUT_MAX) + ' characters. This is where it would be cut:', [about.slice(T.ABOUT_MAX)]);
      else if (about.length < T.OPENING) add('warn', 'The About text is short: ' + about.length + ' characters', 'All of it fits in the opening lines. Add one result with a number and say what you want next.', [about]);
      else add('ok', 'About length: ' + fmt(about.length) + ' of ' + fmt(T.ABOUT_MAX) + ' characters', 'Inside the limit, and long enough to say something.');
      var does = ROLE.test(opening) || DOES.test(opening), whom = WHOM.test(opening);
      if (!does) add('warn', 'The opening does not say what you do', 'Only the first lines show before “see more”. Start with your role and the work you do; move the story of how you got there further down.', [opening]);
      else if (!whom) add('info', 'The opening does not say who you do it for', 'Name the kind of company, team or customer your work serves, in the first two sentences.', [opening]);
      else add('ok', 'The opening says what you do and for whom', 'The lines that show before “see more” carry the main point.');
      if (!/\b(?:i|my|me)\b(?!\.e)/i.test(about)) add('warn', 'Not written in the first person', 'It is your own profile: write “I” and “my”. A text about “he” or “she” reads like someone else’s press release.', [holding(/\b(?:he|she|his|her|is|has|was)\b/i) || sents[0]]);
      else add('ok', 'Written in the first person', 'The text speaks as “I”.');
      if (hasFigure(about)) add('ok', 'Has a number or a concrete result', 'For example: “' + cut(sents.filter(hasFigure)[0] || about, 110) + '”');
      else add('warn', 'No number and no concrete result', 'Add one thing you can count: years in the field, people served, money saved, the size of the team or the project.', []);
      if (ASK.test(about)) add('ok', 'Says how to reach you or what you want', 'Found: “' + cut(holding(ASK) || about, 110) + '”');
      else add('warn', 'No ask and no contact line', 'End with what you are open to and how to reach you: a message on LinkedIn, an email address.', [sents[sents.length - 1]]);
      var ab = findPhrases(about, BUZZ);
      if (ab.length) add(ab.length > 2 ? 'warn' : 'info', ab.length + ' buzzword' + (ab.length === 1 ? '' : 's') + ' in the About text: ' + ab.map(function (x) { return x.term; }).join(', '), 'Replace each with the fact behind it: what you did, for whom, with what result.',
        ab.slice(0, 2).map(function (x) { return holding(phraseRx(x.term)); }).filter(function (s, i, a) { return a.indexOf(s) === i; }));
      var shout = about.match(/\b[A-Z]{2,}(?:[ \t]+[A-Z]{2,}){2,}\b/);
      if (shout || (about.replace(/[^A-Za-z]/g, '').length >= 80 && upper(about) > 0.3)) add('warn', 'Capital letters in the About text', 'Whole phrases in capitals read as shouting. Keep capitals for names and abbreviations.', [shout ? shout[0] : sents[0]]);
      if (emoji(about) > 5) add('warn', emoji(about) + ' emoji in the About text', 'A few as bullet marks are fine. More than five compete with the words.', [sents.filter(function (s) { return emoji(s); })[0]]);
    }
    var rank = { fix: 0, warn: 1, info: 2, ok: 3 };
    items.sort(function (a, b) { return rank[a.level] - rank[b.level]; });
    return { items: items, fixes: items.filter(function (i) { return i.level === 'fix' || i.level === 'warn'; }).length, notes: items.filter(function (i) { return i.level === 'info'; }).length,
      headline: head.length, about: about.length, opening: opening, more: about.length > opening.length };
  };

  /* ---------- offer check: an offered salary against the advertised ranges ---------- */
  // Uses the same embedded aggregates as the salary checker. When the chosen category and level have too few postings, the next wider group is used:
  // every category at the same level (pay follows the level first), then the same category at any level, then everything.
  // `also` is the other of those two groups when it exists, so the page can show both yardsticks.
  T.offerCheck = function (data, pay, cat, lvl) {
    cat = cat || ''; lvl = lvl || '';
    if (!(T.payTyped(pay) && T.payTyped(pay).year > 0)) return null;
    var tries = [[cat, lvl], ['', lvl], [cat, ''], ['', '']], g = null, used = null;
    for (var i = 0; i < tries.length && !g; i++) { g = T.salaryGroup(data, tries[i][0], tries[i][1], ''); used = tries[i]; }
    var typed = T.payTyped(pay, g && g.hourly), x = typed.year;
    if (!g) return { pay: x, hour: typed.hour, group: null };
    var wider = used[0] !== cat || used[1] !== lvl, other = wider && cat && lvl && used[1] === lvl ? T.salaryGroup(data, cat, '', '') : null, diff = (x - g.median) / g.median * 100, d = Math.round(Math.abs(diff)), zone = x < g.p25 ? 'low' : x > g.p75 ? 'high' : 'mid';
    var med = wider ? 'the median of the wider group' : 'the median';          // advice is given only for the group that was asked for
    var verdict = zone === 'low' ? d + '% below ' + med + ': ' + (wider ? 'low for that group, which is only a rough guide' : 'worth asking for more')
      : zone === 'high' ? d + '% above ' + med + ': higher than three quarters of ' + (wider ? 'its' : 'the') + ' advertised ranges'
      : d <= 5 ? 'Close to ' + med + (wider ? '' : ': in line with what postings advertise')
      : diff < 0 ? d + '% below ' + med + ', inside the middle half' + (wider ? '' : ': there is room to ask') : d + '% above ' + med + ', inside the middle half';
    return { pay: x, hour: typed.hour, group: g, cat: used[0], lvl: used[1], wider: wider, mixesLevels: wider && used[1] !== lvl, mixesCategories: wider && used[0] !== cat, also: other ? { cat: cat, lvl: '', group: other } : null, diff: diff, zone: zone, pct: T.percentile(data.q, g.vals, x), verdict: verdict };
  };

  /* ================================================================ logic added 2026-11-17: eleven more tools ================================================================ */
  // Each function takes the page's form as it is. A field that exists once per choice is named <field>_<choice> ("when_applied",
  // "goal_fair"), so the labels and the examples live only in the markup and the same object can be passed straight from the form.
  function pickOf(v, list, def) { return list.indexOf(v) >= 0 ? v : def; }
  function skillList(s, max) { return String(s || '').split(/[,;\n]+/).map(clean).filter(Boolean).slice(0, max || 5); }
  function low1(s) { return s.replace(/^[A-Z](?=[a-z])/, function (c) { return c.toLowerCase(); }); }      // "Built a report" inside a sentence; "I", "SQL" and "QA" stay as they are
  function inl(s) { return low1(mid(s)); }                    // a phrase typed with a capital first letter (phone keyboards add one), placed inside a sentence
  function stat(text) { return { text: text, length: text.length, words: wordCount(text) }; }
  function tidy(s) { return s.replace(/([^.])\.\.(?!\.)/g, '$1.').replace(/ {2,}/g, ' ').trim(); }      // "Acme Inc.." and doubled spaces; line breaks stay
  // she, he, they: subject, object, possessive, and whether the verb takes the -s form
  var PRON = { she: ['she', 'her', 'her', true], he: ['he', 'him', 'his', true], they: ['they', 'them', 'their', false] };

  /* ---------- follow-up email: five situations, two tones (fill-in template) ---------- */
  T.FOLLOW_UPS = ['applied', 'interview', 'second', 'offer', 'recruiter'];
  T.followUp = function (f) {
    f = f || {};
    var sit = pickOf(f.situation, T.FOLLOW_UPS, 'applied'), brief = f.tone === 'brief';
    var name = clean(f.name) || '[Your name]', to = clean(f.to), role = clean(f.role) || '[job title]', company = clean(f.company), at = company ? ' at ' + company : '';
    var when = mid(f['when_' + sit] || f.when), w = when ? ' ' + when : '', promised = mid(f.promised), add = sentence(f.add), plus = add ? ' ' + add : '';
    var p = [to ? 'Hi ' + to + ',' : 'Hello,'], subject, tip;
    if (sit === 'applied') {
      subject = 'Following up on my application for ' + role;
      tip = 'Send it about a week after you applied. If the posting names a closing date, wait until a few days after that date.';
      if (brief) p.push('I applied for the ' + role + ' role' + at + w + '. Is it still open, and when do you expect to start interviews?',
        (add ? add + ' ' : '') + 'I am still interested and can send anything else you need.', 'Best regards,\n' + name);
      else p.push('I applied for the ' + role + ' role' + at + w + ', and I am writing to make sure my application reached you.',
        'I am still very interested in the job.' + plus,
        'Could you tell me when you expect to choose people to interview? If anything is missing from my application, I can send it today.', 'Thank you for your time,\n' + name);
    } else if (sit === 'interview') {
      subject = role + ' interview: checking in';
      tip = 'Send it on the working day after the date they gave you. If they gave no date, wait a week after the interview.';
      if (brief) p.push('I interviewed for the ' + role + ' role' + at + w + (promised ? ' and expected to hear back ' + promised : '') + '. Is there an update, or a new date for the decision?',
        (add ? add + ' ' : '') + 'I am still interested and glad to send anything further.', 'Best regards,\n' + name);
      else p.push('Thank you again for the interview for the ' + role + ' role' + at + w + '.' + (promised ? ' You mentioned I would hear back ' + promised + ', so I am checking in.' : ' I am checking in to ask where things stand.'),
        'I know decisions often take longer than planned, and I am not trying to rush you. I am still very interested in the job.' + plus,
        'Is there a new date for the decision, or anything more you need from me before then?', 'Thanks again,\n' + name);
    } else if (sit === 'second') {
      subject = role + ' role: one last note';
      tip = 'Send it a week after your first follow-up, as a reply to that email so the earlier message sits underneath. After this one, stop writing and put the time into other applications.';
      var wrote = when ? 'I wrote ' + when : 'I wrote earlier';
      if (brief) p.push('A second short note about the ' + role + ' role' + at + ': ' + low1(wrote) + ' and have had no reply.',
        'Is the role still open? A yes or a no is all I need.' + plus, 'I will not write about it again after this.', 'Best regards,\n' + name);
      else p.push(wrote + ' about the ' + role + ' role' + at + ' and have not heard back, so this is my last note about it.',
        'If the role has been filled or put on hold, a one-line reply would help me plan. If it is still open, I am still interested.' + plus,
        'Whatever the answer, thank you for considering me. I would be glad to hear about other roles that fit.', 'Thank you,\n' + name);
    } else if (sit === 'offer') {
      subject = 'Written offer for the ' + role + ' role';
      tip = 'Send it two or three working days after the verbal offer. Do not resign from your current job until the written offer has arrived.';
      if (brief) p.push('Following our conversation' + w + ', I am waiting for the written offer for the ' + role + ' role' + at + '.',
        'When can I expect it? I need the salary, the start date and the main terms in writing before I can confirm.' + plus, 'Best regards,\n' + name);
      else p.push('Thank you again for offering me the ' + role + ' role' + at + w + '. I was very glad to hear it.',
        'I have not received the offer in writing yet. Could you tell me when to expect it? I would like to read the salary, the start date and the main terms before I give notice or turn down other options.',
        (add ? add + ' ' : '') + 'If you need anything from me to prepare it, such as documents or references, I can send it today.', 'Thank you,\n' + name);
    } else {
      subject = role + ' role: is it still open?';
      tip = 'Send it a week after your last contact. A recruiter works on many roles at once, so one clear question gets an answer sooner than a long message.';
      if (brief) p.push('Is the ' + role + ' role' + at + ' still open? ' + (when ? 'We last spoke ' + when : 'It has been a while since we spoke') + ' and I have had no update.',
        'If it has closed or stalled, just say so and I will plan around it.' + plus, 'I am still open to similar roles you are working on.', 'Best regards,\n' + name);
      else p.push('We last spoke' + w + ' about the ' + role + ' role' + at + ', and I have not had an update since, so I am checking in.',
        'I understand that priorities shift and that employers go quiet on recruiters too. Could you tell me where it stands: still moving, on hold or closed?',
        (add ? add + ' ' : '') + 'If this one is no longer open, I would still like to hear about similar roles.', 'Thanks,\n' + name);
    }
    var m = mail(subject, p);
    m.situation = sit; m.tip = tip;
    return m;
  };

  /* ---------- the email that carries a resume: a posted job or a speculative one, a named person or a general address, with or without a referral ---------- */
  T.applicationEmail = function (f) {
    f = f || {};
    var spec = f.kind === 'speculative', to = clean(f.to), named = !!to, ref = clean(f.referrer), full = clean(f.name), name = full || '[Your name]';
    var role = clean(f.role) || (spec ? '[kind of work]' : '[job title]'), company = clean(f.company) || '[company]';
    var source = phrase(f.source), current = clean(f.current), years = yearsText(f.years), proof = sentence(f.proof), why = sentence(f.why), contact = clean(f.contact), link = clean(f.link);
    var me = current ? 'I am ' + article(current) + ' ' + current + (years ? ' with ' + years + ' of experience' : '') + '.' : years ? 'I have ' + years + ' of experience in this kind of work.' : '';
    var bg = [me, proof].filter(Boolean).join(' '), reach = contact ? ' You can reach me at ' + contact + '.' : '';
    var attach = 'My resume is attached' + (f.cover ? ', along with a cover letter' : '') + '.' + (link ? ' Examples of my work: ' + link : '');       // the link ends its paragraph, so no full stop sticks to it
    var p = [named ? 'Dear ' + to + ',' : 'Dear Hiring Team,'], subject;
    if (!spec) {
      subject = ref ? 'Referred by ' + ref + ': ' + role + ' application' : 'Application for ' + role + (full ? ', ' + full : '');
      p.push((ref ? ref + ' suggested I apply for the ' + role + ' role at ' + company + (named ? ' and told me you are the person to write to' : '') + '.'
        : 'I am applying for the ' + role + ' role at ' + company + (source ? ', which I found on ' + source : '') + '.') + ' ' + attach);
      if (bg) p.push('In short: ' + bg);
      if (why) p.push(why);
      p.push(named ? 'I would be glad to talk whenever suits you.' + reach
        : 'If this address is not the right place for applications, I would be grateful if you could pass my resume to the person hiring for this role.' + reach);
    } else {
      subject = ref ? ref + ' suggested I write to you' : cap(role) + ' interested in working at ' + company;
      p.push((ref ? ref + ' suggested I write to you. ' : '') + 'I would like to work at ' + company + ' as ' + article(role) + ' ' + role + '. ' +
        (ref ? 'No such role is posted right now, so I am asking before one opens.' : 'I know no such role is posted right now, so I am writing before one opens.'));
      if (why) p.push(why);
      p.push((bg ? bg + ' ' : '') + attach);
      p.push(named ? 'If nothing is open at the moment, could you keep my resume for when something is? I would also be glad to talk for ten minutes about what the team needs.' + reach
        : 'Could you pass this to the person who hires for this kind of work, or tell me who that is?' + reach);
    }
    p.push((named ? 'Best regards,' : 'Kind regards,') + '\n' + name);
    var m = mail(subject, p), file = full.replace(/[^A-Za-z0-9À-ɏ]+/g, '-').replace(/^-+|-+$/g, '');
    m.file = (file || 'Firstname-Lastname') + '-Resume.pdf';        // a file name the reader can find again among a hundred "resume.pdf"
    return m;
  };

  /* ---------- asking for a referral: a close colleague, a distant contact or a stranger; an email or a short LinkedIn message ---------- */
  T.referralRequest = function (f) {
    f = f || {};
    var who = pickOf(f.who, ['close', 'distant', 'stranger'], 'close'), li = f.channel === 'linkedin';
    var name = clean(f.name) || '[Your name]', to = clean(f.to), role = clean(f.role) || '[job title]', company = clean(f.company) || '[company]';
    var link = clean(f.link), how = inl(f['how_' + who] || f.how), fit = sentence(f.fit), by = mid(f.by), job = 'the ' + role + ' role at ' + company;
    var hi = (who === 'stranger' ? 'Hello' : 'Hi') + (to ? ' ' + to : '') + ',', fitS = fit ? ' ' + fit : '', posting = link ? 'The posting: ' + link : '', closes = by ? ' The posting closes ' + by + '.' : '';
    var p = [hi], subject;
    if (li) {
      p.push(who === 'close' ? company + ' is hiring ' + article(role) + ' ' + role + ' and I am going to apply. Would you be willing to refer me?' + fitS +
          ' I can send my resume and a few lines for the referral form, so it takes you five minutes. And it is completely fine to say no.'
        : who === 'distant' ? (how ? 'We know each other from ' + how + '. ' : '') + 'I am applying for ' + job + '.' + fitS + ' Would you be comfortable referring me, or telling me who is hiring for it? No problem at all if not.'
        : 'We have not met' + (how ? ': I am writing because ' + how : '') + '. I am applying for ' + job + '.' + fitS + ' Could I ask you two or three questions about the team, here or on a short call? Ten minutes would help me a lot.');
      p.push(posting, (who === 'stranger' ? 'Thank you,' : 'Thanks,') + '\n' + name);
      subject = '';
    } else if (who === 'close') {
      subject = 'Could you refer me for a role at ' + company + '?';
      p.push(company + ' is hiring ' + article(role) + ' ' + role + ', and I am going to apply. Would you be willing to refer me?', posting,
        (how ? 'You know my work from ' + how + ', so you can judge whether I would fit.' : 'You know my work, so you can judge whether I would fit.') + fitS,
        'If you are happy to do it, I will send my resume and a few lines you can paste into the referral form, so it takes you five minutes.' + closes,
        'And if you would rather not, for any reason, just say so. It will not change anything between us.', 'Thanks,\n' + name);
    } else if (who === 'distant') {
      subject = 'A question about the ' + role + ' role at ' + company;
      p.push((how ? 'We know each other from ' + how + '. ' : 'It has been a while since we were last in touch. ') + 'I am writing with a direct question.',
        'I am applying for ' + job + '. Would you be comfortable referring me, or pointing me to the person who is hiring for it?', posting,
        (fit ? 'So that you can judge quickly: ' + fit + ' ' : '') + 'My resume is attached.' + closes,
        'We have not worked closely for some time, so please feel free to say no. A referral should be something you are comfortable giving.', 'Thank you for reading this,\n' + name);
    } else {
      subject = role + ' role at ' + company + ': a question from an applicant';
      p.push('We have not met, so thank you for opening this. I am writing to you because ' + (how || 'you work at ' + company + ' in the area I am applying to') + '.',
        'I am applying for ' + job + '.' + fitS, posting,
        'I am not asking you to vouch for someone you do not know. Would you be open to a 15-minute call about the team and the work? If you then think I would fit, a referral would mean a lot. If not, your view of the role would still help me.' +
          (by ? ' The posting closes ' + by + ', so any time before then would be ideal.' : ''),
        'Thank you for your time,\n' + name);
    }
    var m = mail(subject, p);
    if (li) m.text = m.body;                                 // a LinkedIn message has no subject line
    m.channel = li ? 'linkedin' : 'email'; m.who = who; m.length = m.body.length;
    return m;
  };

  /* ---------- LinkedIn connection note: two wordings per kind of person, always inside the limit ---------- */
  T.NOTE_MAX = 300; T.NOTE_SHORT = 200;                      // LinkedIn's limit for the note on a connection request, and the shorter one some free accounts get
  T.connectionNote = function (f) {
    f = f || {};
    var kind = pickOf(f.kind, ['recruiter', 'manager', 'alumni', 'event', 'role'], 'recruiter'), max = num(f.limit) === T.NOTE_SHORT ? T.NOTE_SHORT : T.NOTE_MAX;
    var to = clean(f.to), name = clean(f.name), me = phrase(f.me), company = clean(f.company), job = clean(f.job), school = phrase(f.school), event = mid(f.event);
    var detail = sentence(kind === 'event' ? f.detail_event : f.detail);        // at an event the extra line is about the conversation, otherwise about you
    var hi = 'Hi' + (to ? ' ' + to : '') + ',', at = company ? ' at ' + company : '', iam = me ? 'I am ' + article(me) + ' ' + me + '.' : '';
    // A part is [text, rank, what it is, a shorter wording]. Rank 0 always stays; the others are added while the note still fits: rank 1 first, then the name (2), then rank 3.
    var D = [detail, 3, 'your extra line'], N = [name, 2, 'your name'], I = [iam, 1, 'the line about you'];
    var fit = function (parts) {
      parts = parts.filter(function (x) { return x && x[0]; });
      var len = function (list) { return list.map(function (x) { return x[0]; }).join(' ').length; };
      if (len(parts.filter(function (x) { return !x[1]; })) > max) parts = parts.map(function (x) { return x[3] ? [x[3], x[1], x[2]] : x; });
      var keep = parts.filter(function (x) { return !x[1]; }), out = [];
      [1, 2, 3].forEach(function (rank) {
        parts.forEach(function (x) {
          if (x[1] !== rank) return;
          var more = parts.filter(function (y) { return y === x || keep.indexOf(y) >= 0; });
          if (len(more) <= max) keep = more; else out.push(x[2]);
        });
      });
      var s = keep.map(function (x) { return x[0]; }).join(' ');
      if (s.length > max) {                                  // only when what you typed is itself too long: end at a sentence, or at a word when no sentence ends in time
        var c = s.slice(0, max + 1).replace(/\s+\S*$/, '').slice(0, max), whole = c.match(/^[\s\S]*[.?!](?=\s|$)/);
        s = whole && whole[0].length > max / 2 ? whole[0] : c.replace(/[\s,;:]+$/, '');
        out.push('the end of the note');
      }
      return { text: s, length: s.length, left: max - s.length, dropped: out };
    };
    var a, b, J = job || '[job title]', mine = iam || 'I am [what you do].';
    if (kind === 'recruiter') {
      a = [[hi, 0], [mine, 0], [company && job ? 'I saw that you recruit for ' + company + ', and the ' + job + ' role there fits what I do.' : company ? 'I saw that you recruit for ' + company + ', and the work there fits what I do.'
        : job ? 'I am looking at ' + job + ' roles, which I believe you recruit for.' : 'I am looking for my next role in this field.', 1, 'the line about the role'], D, ['I would like to connect and send you my resume.', 0], N];
      b = [[hi + (job ? ' are you the right person to ask about the ' + job + ' role' + at + '?' : ' are you hiring in my field at the moment?'), 0], [mine, 0], D,
        ['If someone else handles it, a name would help me a lot.', 1, 'the closing line'], N];
    } else if (kind === 'manager') {
      a = [[hi + ' I applied for the ' + J + ' role on your team' + at + '.', 0], I, D, ['I would like to connect in case you have questions about my application.', 0], N];
      b = [[hi + ' I have just applied for the ' + J + ' role' + at + ' and saw that you lead the team.', 0], I, D, ['Is there anything you would like to see from me beyond the resume?', 0], N];
    } else if (kind === 'alumni') {
      var S = school || '[your school]';
      a = [[hi + ' I am a fellow ' + S + ' graduate' + (me ? ', now working as ' + article(me) + ' ' + me : '') + '.', 0, '', hi + ' I am a fellow ' + S + ' graduate.'], D,
        [company ? 'I am looking at roles at ' + company + ' and would value hearing how you found the move there.' : 'I would value hearing how your career has gone since.', 0], ['Could we connect?', 1, 'the closing line'], N];
      b = [[hi + ' we both studied at ' + S + '.', 0], I, D, [company ? 'May I ask you two questions about working at ' + company + '?' : 'May I ask you two questions about your work?', 0], ['A reply here would be plenty.', 1, 'the closing line'], N];
    } else if (kind === 'event') {
      var E = event || '[the event]';
      var talk = [detail, 1, 'the line about your conversation'], self = [iam, 3, 'the line about you'];       // here what you talked about says more than what you do
      a = [[hi + ' it was good to meet you at ' + E + '.', 0], talk, self, ['I would like to stay in touch.', 0], N];
      b = [[hi + ' we spoke at ' + E + '.', 0], talk, ['I would like to hear more about your work' + at + ', so I am sending this while the conversation is fresh.', 0], self, N];
    } else {
      a = [[hi + ' ' + (me ? 'I am ' + article(me) + ' ' + me + ' working towards ' : 'I am working towards ') + article(J) + ' ' + J + ' role.', 0, '', hi + ' I am working towards ' + article(J) + ' ' + J + ' role.'],
        ['Your path' + at + ' is close to the one I hope to take.', 1, 'the line about their path'], D, ['May I connect and ask you one or two questions about it?', 0], N];
      b = [[hi + ' you do the job I am aiming for: ' + J + at + '.', 0], I, D, ['What would you tell someone starting on that path today?', 0], ['One line would help.', 1, 'the closing line'], N];
    }
    var notes = [['Straight to the point', fit(a)], ['With a question', fit(b)]].map(function (x) { x[1].kind = x[0]; x[1].short = x[1].length <= T.NOTE_SHORT; return x[1]; });
    return { kind: kind, max: max, notes: notes, empty: !(to || name || me || company || job || school || event || detail) };
  };

  /* ---------- professional bio: first or third person, three lengths, for LinkedIn, a company site or a conference ---------- */
  T.bio = function (f) {
    f = f || {};
    var third = f.person === 'third', place = pickOf(f.place, ['linkedin', 'company', 'conference'], 'linkedin'), pr = PRON[f.pronoun];
    var full = clean(f.name), name = full || '[Your name]', first = full ? full.split(' ')[0] : name;
    // after the first sentence a third-person bio goes on with "she", "he" or "they", or repeats the first name when no pronoun is chosen
    var s = !third ? 'I' : pr ? pr[0] : first, S = cap(s), sing = third && (!pr || pr[3]), me = !third ? 'me' : pr ? pr[1] : first, my = !third ? 'my' : pr ? pr[2] : first + '’s';
    var v = function (base, s3) { return sing ? s3 : base; }, be = !third ? 'am' : sing ? 'is' : 'are';
    var role = clean(f.role) || '[job title]', company = clean(f.company), years = yearsText(f.years), focus = inl(f.focus), st = skillList(f.strengths, 4), proof = low1(phrase(f.proof));
    var extra = inl(f['extra_' + place] || f.extra), outside = inl(f.outside), contact = clean(f.contact);
    var who = (third ? name + ' is ' : 'I am ') + article(role) + ' ' + role, at = company ? ' at ' + company : '';
    var works = focus ? (company ? ', where ' + s + ' ' + v('work', 'works') + ' on ' + focus : ', working on ' + focus) : '';
    var recent = proof ? 'Recently, ' + s + ' ' + proof + '.' : '', away = outside ? 'Outside work, you will find ' + me + ' ' + outside + '.' : '';
    var before = low1(phrase(f.before)), degree = mid(f.degree), earlier = before ? 'Before that, ' + s + ' ' + before + '.' : '', holds = degree ? S + ' ' + v('hold', 'holds') + ' ' + degree + '.' : '';
    var one, sh, lg;
    if (place === 'linkedin') {
      one = who + at + (focus ? ', working on ' + focus : years ? ' with ' + years + ' of experience' : '') + '.';
      sh = [who + at + (years ? ' with ' + years + ' of experience' : '') + (focus ? (years ? ' in ' : ', working on ') + focus : '') + '.',
        st.length ? cap(my) + (st.length === 1 ? ' strongest area is ' : ' strongest areas are ') + andList(st) + '.' : '', recent];
      lg = sh.concat([earlier, holds, extra ? S + ' ' + be + ' open to ' + extra + '.' : '', away, 'The best way to reach ' + me + ' is ' + (contact || 'a message here on LinkedIn') + '.']);
    } else if (place === 'company') {
      one = who + at + works + '.';
      sh = [who + (years ? ' with ' + years + ' of experience' : '') + '.', focus ? (company ? 'At ' + company + ', ' + s : S) + ' ' + v('work', 'works') + ' on ' + focus + '.' : '', recent,
        st.length ? cap(my) + ' background is in ' + andList(st) + '.' : ''];
      lg = sh.concat([earlier, extra ? 'Colleagues and customers come to ' + me + ' for ' + extra + '.' : '', holds, away, contact ? 'You can reach ' + me + ' at ' + contact + '.' : '']);
    } else {
      one = who + at + (extra ? ' and ' + (third ? 'speaks' : 'speak') + ' about ' + extra : works) + '.';
      sh = [who + at + works + '.', extra ? 'At this event, ' + s + ' will talk about ' + extra + '.' : '', recent];
      lg = sh.concat([years ? S + ' ' + v('have', 'has') + ' worked in this field for ' + years + '.' : '', earlier, st.length ? cap(my) + ' work centres on ' + andList(st) + '.' : '', holds, away,
        contact ? 'You can find ' + me + ' at ' + contact + '.' : '']);
    }
    var join = function (a) { return tidy(a.filter(Boolean).join(' ')); };
    return { person: third ? 'third' : 'first', place: place, one: stat(tidy(one)), short: stat(join(sh)), long: stat(join(lg)),
      empty: !(full || clean(f.role) || company || years || focus || st.length || proof || extra || outside || before || degree) };
  };

  /* ---------- LinkedIn "About" section from a few answers, in three shapes, inside the 2,600 characters LinkedIn allows ---------- */
  T.linkedinAbout = function (f) {
    f = f || {};
    var style = pickOf(f.style, ['story', 'list', 'short'], 'story');
    var role = clean(f.role) || '[Your job title]', years = yearsText(f.years), who = inl(f.who), st = skillList(f.strengths, 5), proofs = lines(f.proofs, 3).map(sentence), next = inl(f.next), contact = clean(f.contact);
    var how = clean(f.how) ? sentence(f.how) : '';                    // one or two sentences in the visitor's own voice: the part no template can write
    var open = 'I am ' + article(role) + ' ' + role + (years ? ' with ' + years + ' of experience' : '') + '.' + (who ? ' I work with ' + who + '.' : '');
    var make = function (pr) {
      if (style === 'list') return [open, how, st.length ? 'What I do best:\n' + st.map(function (x) { return '• ' + cap(x); }).join('\n') : '', pr.length ? 'Results:\n' + pr.map(function (x) { return '• ' + x; }).join('\n') : '',
        next ? 'Looking for: ' + next + '.' : '', 'Contact: ' + (contact || 'a message here on LinkedIn') + '.'].filter(Boolean).join('\n\n');
      if (style === 'short') return [open, st.length ? 'Strongest in ' + andList(st.slice(0, 3)) + '.' : '', pr[0] || '', next ? 'Now looking for ' + next + '.' : '',
        'You can reach me ' + (contact ? 'at ' + contact : 'with a message here on LinkedIn') + '.'].filter(Boolean).join(' ');
      return [open, how, st.length ? 'I am at my best working on ' + andList(st) + '.' : '', pr.length ? 'What that has looked like in practice: ' + pr.join(' ') : '',
        next ? 'I am now looking for ' + next + '.' : '', 'The quickest way to reach me is ' + (contact || 'a message here on LinkedIn') + '.'].filter(Boolean).join('\n\n');
    };
    var kept = proofs.slice(), text = tidy(make(kept)), cut = false;
    while (text.length > T.ABOUT_MAX && kept.length > 1) { kept.pop(); text = tidy(make(kept)); }           // results go from the end first
    if (text.length > T.ABOUT_MAX) {                                                                       // then the text is cut at a sentence, or at a word when no sentence ends nearby
      cut = true; text = text.slice(0, T.ABOUT_MAX + 1).replace(/\s+\S*$/, '').slice(0, T.ABOUT_MAX);
      var dot = text.lastIndexOf('.'); if (dot > T.ABOUT_MAX * 0.6) text = text.slice(0, dot + 1);
    }
    return { style: style, text: text, length: text.length, left: T.ABOUT_MAX - text.length, words: wordCount(text), opening: text.slice(0, T.OPENING), dropped: proofs.length - kept.length, cut: cut,
      empty: !clean(f.role) && !years && !who && !how && !st.length && !proofs.length && !next };
  };

  /* ---------- elevator pitch: about 30 seconds said aloud, for a job fair, the start of an interview or a networking event ---------- */
  T.PITCH_WPM = 150; T.PITCH_WORDS = 75;                    // 150 words a minute is an ordinary speaking pace, so 30 seconds is about 75 words
  T.pitch = function (f) {
    f = f || {};
    var where = pickOf(f.where, ['fair', 'interview', 'networking'], 'fair');
    var name = clean(f.name), role = clean(f.role), r = role || '[what you do]', years = yearsText(f.years), best = low1(phrase(f.best)), proof = low1(phrase(f.proof)), goal = low1(phrase(f['goal_' + where] || f.goal));
    var company = clean(f.company), job = clean(f.job), s = [], items = [], add = function (level, t, d) { items.push({ level: level, t: t, d: d }); };
    if (where === 'fair') {
      s.push(name ? 'Hi, I’m ' + name + '.' : 'Hi.', 'I’m ' + article(r) + ' ' + r + (years ? ' with ' + years + ' of experience' : '') + '.');
      if (best) s.push('What I do best is ' + best + '.');
      if (proof) s.push('Recently I ' + proof + '.');
      if (goal) s.push('I’m looking for ' + goal + (company ? ', which is why I came over to ' + company : '') + '.');
      s.push('What do you look for in people who apply for that?');
    } else if (where === 'interview') {
      s.push('I’m ' + article(r) + ' ' + r + (years ? ' with ' + years + ' of experience' : '') + '.');
      if (best) s.push('The part of the work I do best is ' + best + '.');
      if (proof) s.push('Recently I ' + proof + '.');
      if (goal) s.push((job ? 'The ' + job + ' role' : 'This role') + (company ? ' at ' + company : '') + ' caught my eye because ' + goal + '.');
      s.push('I’d be glad to go deeper into any of that.');
    } else {
      s.push(name ? 'Hi, I’m ' + name.split(' ')[0] + '.' : 'Hi.', 'I work as ' + article(r) + ' ' + r + (years ? ', ' + years + ' now' : '') + '.');
      if (best) s.push('The thing people come to me for is ' + best + '.');
      if (proof) s.push('Not long ago I ' + proof + '.');
      if (goal) s.push('Right now I’m curious about ' + goal + '.');
      s.push('How about you: what are you working on these days?');
    }
    var text = tidy(s.join(' ')), words = wordCount(text), sec = Math.round(words / T.PITCH_WPM * 60), time = T.speak(sec), empty = !(name || role || years || best || proof || goal);
    if (empty) return { empty: true, where: where, text: '', words: 0, seconds: 0, time: T.speak(0), checks: [], fixes: 0 };
    var basis = words + ' words at ' + T.PITCH_WPM + ' words a minute. ', parts = [['what you do best', best], ['your result', proof], [where === 'fair' ? 'what you are looking for' : where === 'interview' ? 'why this role' : 'what you are curious about', goal]];
    var longest = parts.slice().sort(function (a, b) { return wordCount(b[1]) - wordCount(a[1]); })[0];
    if (sec < 20) add('fix', 'Too short: about ' + time, basis + 'There is room for more: fill in the parts that are still empty.');
    else if (sec < 25) add('warn', 'A little short: about ' + time, basis + 'Aim for 25 to 35 seconds: one more detail in your result would do it.');
    else if (sec <= 35) add('ok', 'Good length: about ' + time, basis + 'That is inside the 25 to 35 seconds this page aims for.');
    else if (sec <= 45) add('warn', 'A little long: about ' + time, basis + 'Aim for 25 to 35 seconds. The longest part is ' + longest[0] + ' (' + wordCount(longest[1]) + ' words): shorten that first.');
    else add('fix', 'Too long: about ' + time, basis + 'A pitch that runs over 45 seconds becomes a speech. The longest part is ' + longest[0] + ' (' + wordCount(longest[1]) + ' words): cut it to one clause.');
    if (!role) add('fix', 'What you do is missing', 'The listener needs your kind of work in the first sentence.');
    parts.forEach(function (x) { if (!x[1]) add('warn', cap(x[0]) + ' is missing', 'The pitch works without it, but this is the part people remember or answer.'); });
    if (proof) {
      if (NUMBER.test(proof)) add('ok', 'The result has a number', 'A figure is the easiest thing to remember from a short talk.');
      else add('warn', 'No number in the result', 'Say how much, how many or how fast. If nothing was measured, say what people could do afterwards that they could not do before.');
    }
    var rank = { fix: 0, warn: 1, info: 2, ok: 3 };
    items.sort(function (a, b) { return rank[a.level] - rank[b.level]; });
    return { where: where, text: text, words: words, seconds: sec, time: time, checks: items, fixes: items.filter(function (i) { return i.level !== 'ok'; }).length, empty: false };
  };

  /* ---------- resume summary: two or three lines, written differently for each level of experience ---------- */
  T.SUMMARY_LEVELS = ['none', 'some', 'senior', 'manager', 'changer'];
  T.resumeSummary = function (f) {
    f = f || {};
    var lv = pickOf(f.level, T.SUMMARY_LEVELS, 'some'), given = clean(f.role), role = given || '[job title]', R = cap(role), years = yearsText(f.years), sk = skillList(f.skills, 5), skills = andList(sk);
    var result = low1(phrase(f.result)), res = result ? cap(result) + '.' : '', study = mid(f['study_' + lv] || f.study), from = inl(f['from_' + lv] || f.from), scope = inl(f.scope), team = inl(f.team);
    var exp = years ? years + ' of experience' : '', a, b, kinds;
    if (lv === 'none') {
      kinds = ['Education first', 'Skills first'];
      a = 'Entry-level ' + role + (study ? ' with ' + study : '') + (skills ? (study ? ' and working knowledge of ' : ' with working knowledge of ') + skills : '') + '.' +
        (result ? ' ' + (from ? 'During ' + from + ', ' + result : cap(result)) + '.' : from ? ' Hands-on practice from ' + from + '.' : '');
      b = (skills ? 'Trained in ' + skills + (study ? ' through ' + study : '') + '. ' : study ? 'Holds ' + study + '. ' : '') + (result ? cap(result) + (from ? ', during ' + from : '') + '. ' : from ? 'Hands-on practice from ' + from + '. ' : '') +
        'Looking for a first role as ' + article(role) + ' ' + role + '.';
    } else if (lv === 'senior') {
      kinds = ['Experience first', 'Result first'];
      a = R + (exp ? ' with ' + exp : '') + (scope ? (exp ? ', responsible for ' : ' responsible for ') + scope : '') + '.' + (skills ? ' Expert in ' + skills + '.' : '') + (res ? ' ' + res : '');
      b = result ? R + ' who ' + result + '.' + (scope ? ' Owns ' + scope + '.' : '') + (exp || skills ? ' ' + cap(exp + (skills ? (exp ? ' across ' : 'works across ') + skills : '')) + '.' : '') : '';
    } else if (lv === 'manager') {
      kinds = ['Experience first', 'Team first'];
      a = R + (exp ? ' with ' + exp : '') + (team ? (exp ? ', now leading ' : ' leading ') + team : '') + '.' + (res ? ' ' + res : '') + (skills ? ' Background in ' + skills + '.' : '');
      b = team ? 'Leads ' + team + ' as ' + article(role) + ' ' + role + (years ? ', with ' + years + ' in the field' : '') + '.' + (res ? ' ' + res : '') + (skills ? ' Hands-on in ' + skills + '.' : '') : '';
    } else if (lv === 'changer') {
      kinds = ['Background first', 'Result first'];
      a = 'Brings ' + (from || '[your earlier work]') + ' to ' + article(role) + ' ' + role + ' role.' + (study ? ' Completed ' + study + (skills ? '; skilled in ' + skills : '') + '.' : skills ? ' Skilled in ' + skills + '.' : '') + (res ? ' ' + res : '');
      b = result ? res + ' Now moving into ' + article(role) + ' ' + role + ' role' + (from ? ' after ' + from : '') + (study ? ', with ' + study : '') + '.' + (skills ? ' Skilled in ' + skills + '.' : '') : '';
    } else {
      kinds = ['Skills first', 'Result first'];
      a = R + (exp ? ' with ' + exp : '') + (skills ? (exp ? ' in ' : ' skilled in ') + skills : '') + '.' + (res ? ' ' + res : '');
      b = result ? R + ' who ' + result + '.' + (exp || skills ? ' ' + cap(exp + (skills ? (exp ? '; strongest in ' : 'strongest in ') + skills : '')) + '.' : '') : '';
    }
    var seen = {}, variants = [];
    [a, b].forEach(function (t, i) {
      t = tidy(t || '');
      if (!t || seen[t]) return;
      seen[t] = 1;
      variants.push({ kind: kinds[i], text: t, length: t.length, words: wordCount(t), lines: Math.max(1, Math.ceil(t.length / T.LINE)) });
    });
    return { level: lv, variants: variants, figure: !!result && hasFigure(result), result: !!result, empty: !given && !years && !sk.length && !result && !study && !from && !scope && !team };
  };

  /* ---------- skills to put on a resume, by job title: the skills today's postings for one kind of work name most (data/role-skills.json) ---------- */
  // data: { date, roles: [[slug, name, postings, [[skill, postings that name it], …]], …], slugs: { skill: its page under /skills/ } }
  T.roleSkills = function (data, slug) {
    var row = data && Array.isArray(data.roles) ? data.roles.filter(function (r) { return r[0] === slug; })[0] : null;
    if (!row) return null;
    var n = row[2], skills = (row[3] || []).map(function (x) { return { name: x[0], n: x[1], pct: n ? x[1] / n * 100 : 0, slug: (data.slugs || {})[x[0]] || '' }; });
    return { slug: row[0], name: row[1], n: n, skills: skills, date: data.date || '' };
  };
  T.skillsLine = function (names) { names = (names || []).map(clean).filter(Boolean); return names.length ? 'Skills: ' + names.join(', ') : ''; };

  /* ---------- letter of recommendation: who writes it, about whom, two strengths with an example each, two tones ---------- */
  T.recommendation = function (f) {
    f = f || {};
    var writer = pickOf(f.writer, ['manager', 'colleague', 'teacher', 'client'], 'manager'), who = pickOf(f.who, ['employee', 'student', 'contractor'], 'employee'), warm = f.tone === 'warm';
    var pr = PRON[f.pronoun] || PRON.they, sub = pr[0], obj = pr[1], pos = pr[2], was = pr[3] ? 'was' : 'were';
    var given = clean(f.cand), cand = given || '[their name]', first = given ? given.split(' ')[0] : cand;
    var role = mid(f['role_' + who] || f.role), org = clean(f.org), dur = inl(f.dur), purpose = mid(f.purpose), to = clean(f.to);
    var own = function (s) { return mid(s).replace(/^(Her|His|Its)\b/, function (w) { return w.toLowerCase(); }); };      // "Her clear writing" inside a sentence; a name at the start keeps its capital
    var s1 = own(f.s1) || '[first strength]', e1 = sentence(f.e1) || '[Add one example that shows it.]', s2 = own(f.s2), e2 = sentence(f.e2);
    var name = clean(f.name) || '[Your name]', title = clean(f.title), contact = clean(f.contact), written = T.longDate(f.date);
    var at = org ? ' at ' + org : '', span = dur ? ' for ' + dur : '', aim = purpose ? ' for ' + purpose : '';
    var did = !role ? '' : ', while ' + sub + ' ' + (who === 'student' ? was + ' a student in ' + role : who === 'contractor' ? 'worked with us on contract as ' + article(role) + ' ' + role : 'worked as ' + article(role) + ' ' + role);
    var rel = writer === 'colleague' && who === 'student' ? 'We studied together' + at + span + (role ? ', in ' + role : '') + '.'
      : (writer === 'manager' ? 'I ' + (who === 'student' ? 'supervised ' : 'managed ') + obj + at + span
        : writer === 'colleague' ? 'We worked side by side' + at + span
        : writer === 'teacher' ? 'I taught ' + obj + at + span
        : (org ? 'At ' + org + ', I' : 'I') + ' was ' + pos + ' client' + span) + did + '.';
    var again = writer === 'manager' ? 'I would hire ' + first + ' again without a second thought.' : writer === 'colleague' ? 'I would gladly share a team with ' + first + ' again.'
      : writer === 'teacher' ? 'I would be glad to have ' + first + ' in my class again.' : 'I would give ' + first + ' our next project without asking anyone else.';
    var p = [written, to ? 'Dear ' + to + ',' : 'To whom it may concern,'];
    if (warm) {
      p.push('I am very glad to recommend ' + cand + aim + '. ' + rel + ' I saw ' + pos + ' work up close.');
      p.push('The first thing people notice about ' + first + ' is ' + s1 + '. ' + e1);
      if (s2 || e2) p.push((s2 ? 'Just as important is ' + s2 + '.' : '') + (e2 ? ' ' + e2 : ''));
      p.push(again + ' I recommend ' + obj + ' wholeheartedly. Please get in touch if you would like to hear more' + (contact ? ': ' + contact : '') + '.');
      p.push('With warm regards,\n' + name + (title || org ? '\n' + [title, org].filter(Boolean).join(', ') : ''));
    } else {
      p.push('I am writing to recommend ' + cand + aim + '. ' + rel);
      p.push('What stands out most is ' + s1 + '. ' + e1);
      if (s2 || e2) p.push((s2 ? 'A second strength is ' + s2 + '.' : '') + (e2 ? ' ' + e2 : ''));
      p.push('I recommend ' + first + ' without reservation.' + (contact ? ' If you would like to know more, you can reach me at ' + contact + '.' : ' I am glad to answer any questions you have.'));
      p.push('Sincerely,\n' + name + (title || org ? '\n' + [title, org].filter(Boolean).join(', ') : ''));
    }
    var m = mail('', p.map(function (x) { return x ? x.trim() : x; }));
    m.text = m.body;                                        // a letter carries a date, not a subject line
    m.writer = writer; m.who = who;
    return m;
  };

  /* ---------- weekly pay with overtime, for hourly work: plain arithmetic, the rules themselves differ by country and state ---------- */
  T.overtime = function (o) {
    o = o || {};
    var rate = num(o.rate), hours = num(o.hours), at = clean(o.threshold) === '' ? 40 : num(o.threshold), mult = clean(o.mult) === '' ? 1.5 : num(o.mult);
    if (!(rate > 0) || rate > 1e6 || !(hours >= 0) || hours > 168 || !(at >= 0) || at > 168 || !(mult >= 1) || mult > 10) return null;
    var reg = Math.min(hours, at), ot = Math.max(0, hours - at), otRate = rate * mult, regPay = reg * rate, otPay = ot * otRate, total = regPay + otPay;
    return { rate: rate, hours: hours, threshold: at, mult: mult, regHours: reg, otHours: ot, otRate: otRate, regPay: regPay, otPay: otPay, total: total,
      effective: hours > 0 ? total / hours : rate, premium: ot * rate * (mult - 1), year: total * 52 };
  };

  /* ---------- paid time off: what unused hours are worth, and how much a year of earning them comes to. Plain arithmetic; whether unused time is paid out on leaving is a rule of the place and the employer ---------- */
  T.pto = function (o) {
    o = o || {};
    var blank = function (v) { return clean(v) === ''; };
    var rate = num(o.rate), unused = blank(o.unused) ? 0 : num(o.unused), per = blank(o.per) ? 0 : num(o.per), n = blank(o.periods) ? 26 : num(o.periods), day = blank(o.day) ? 8 : num(o.day);
    if (blank(o.unused) && blank(o.per)) return null;
    if (!(rate > 0) || rate > 1e6 || !(unused >= 0) || unused > 10000 || !(per >= 0) || per > 200 || !(n >= 1) || n > 366 || !(day > 0) || day > 24) return null;
    var yearHours = per * n;
    return { rate: rate, unused: unused, per: per, periods: n, day: day, payout: unused * rate, days: unused / day, weeks: unused / (day * 5),
      yearHours: yearHours, yearDays: yearHours / day, yearWeeks: yearHours / (day * 5), yearValue: yearHours * rate, periodValue: per * rate };
  };

  /* ---------- a bonus after tax (United States): the flat withholding on bonuses, Social Security, Medicare and a state rate typed by the person ---------- */
  T.bonus = function (o) {
    o = o || {};
    var blank = function (v) { return clean(v) === ''; };
    var b = num(o.bonus), sal = blank(o.salary) ? 0 : num(o.salary), st = blank(o.state) ? 0 : num(o.state), br = blank(o.bracket) ? 0 : num(o.bracket) / 100, X = T.TAX2026;
    if (!(b > 0) || b > 1e9 || !(sal >= 0) || sal > 1e9 || !(st >= 0) || st > 20 || !(br >= 0) || br > 0.37) return null;
    var fed = Math.min(b, 1e6) * 0.22 + Math.max(0, b - 1e6) * 0.37;                                  // flat withholding on supplemental wages: 22% up to $1,000,000 in the year, 37% above
    var ss = Math.max(0, Math.min(b, X.ssBase - sal)) * X.ss;                                           // Social Security stops at the wage base
    var med = b * X.med + Math.max(0, Math.min(b, sal + b - 200000)) * X.addMed;                       // 0.9% more on pay above $200,000, withheld whatever the filing status
    var state = b * st / 100, taken = fed + ss + med + state, net = b - taken;
    var r = { bonus: b, salary: sal, fed: fed, ss: ss, med: med, state: state, taken: taken, net: net, share: taken / b, bracket: br };
    if (br) { r.actualFed = b * br; r.settle = fed - b * br; }                                           // positive: more was withheld than the bracket asks for, so it comes back at filing
    return r;
  };

  /* ---------- severance: weeks of pay for each year worked, plus notice and unused time off, and how many months the total covers. Plain arithmetic; the real amount is whatever the agreement says ---------- */
  T.severance = function (o) {
    o = o || {};
    var blank = function (v) { return clean(v) === ''; };
    var sal = num(o.salary), yrs = num(o.years), wpy = blank(o.perYear) ? 2 : num(o.perYear), notice = blank(o.notice) ? 0 : num(o.notice), pto = blank(o.pto) ? 0 : num(o.pto),
        spend = blank(o.spend) ? 0 : num(o.spend), flat = blank(o.minWeeks) ? 0 : num(o.minWeeks);
    if (!(sal > 0) || sal > 1e8 || !(yrs >= 0) || yrs > 60 || !(wpy >= 0) || wpy > 52 || !(notice >= 0) || notice > 104 || !(pto >= 0) || pto > 500 || !(spend >= 0) || spend > 1e6 || !(flat >= 0) || flat > 104) return null;
    var week = sal / 52, weeks = Math.max(yrs * wpy, flat), sev = weeks * week, noticePay = notice * week, ptoPay = pto * sal / 260, total = sev + noticePay + ptoPay;
    var r = { salary: sal, years: yrs, perYear: wpy, weekly: week, weeks: weeks, floorUsed: flat > yrs * wpy, severance: sev, noticePay: noticePay, ptoPay: ptoPay, total: total, totalWeeks: total / week, spend: spend };
    if (spend > 0) r.months = total / spend;
    return r;
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = T;
  if (typeof document === 'undefined') return;
  window.HRNT = T;                       // the resume builder scores the resume and matches it to a posting with the same code

  /* ================================================================ part 2: pages ================================================================ */
  var root = document.querySelector('.tl[data-tool]'); if (!root) return;
  var H = window.HRN || {
    get: function (k, d) { try { var v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } },
    set: function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
    esc: function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); },
    base: document.documentElement.getAttribute('data-base') || ''
  };
  var esc = H.esc, $ = function (id) { return document.getElementById(id); };
  var KEY = 'hrn_tool_' + root.getAttribute('data-tool').replace(/-/g, '_');
  var each = function (sel, fn) { Array.prototype.forEach.call(root.querySelectorAll(sel), fn); };

  /* Form state: every field with data-k is restored from localStorage, saved on each change, and reset by the [data-clear] button.
     Defaults are whatever the page's HTML says, so the markup stays the single source of truth. */
  function form(render) {
    var els = Array.prototype.slice.call(root.querySelectorAll('[data-k]')), def = {};
    var box = function (el) { return el.type === 'checkbox'; };
    els.forEach(function (el) {
      var k = el.getAttribute('data-k');
      if (box(el)) def[k] = el.defaultChecked;
      else if (el.tagName === 'SELECT') { var o = el.querySelector('option[selected]') || el.options[0]; def[k] = o ? o.value : ''; }
      else def[k] = el.defaultValue || '';
    });
    var put = function (v) {
      els.forEach(function (el) {
        var k = el.getAttribute('data-k'), x = v[k] === undefined ? def[k] : v[k];
        if (box(el)) el.checked = !!x;
        else { el.value = x; if (el.tagName === 'SELECT' && el.selectedIndex < 0) el.value = def[k]; }
      });
    };
    var read = function () { var v = {}; els.forEach(function (el) { v[el.getAttribute('data-k')] = box(el) ? el.checked : el.value; }); return v; };
    var api = {
      read: read,
      save: function () { H.set(KEY, read()); },
      set: function (k, val) { els.forEach(function (el) { if (el.getAttribute('data-k') === k) { if (box(el)) el.checked = !!val; else el.value = val; } }); },
      draw: function () { render(read(), '', api); }
    };
    var saved = H.get(KEY, null);
    put(saved && typeof saved === 'object' ? saved : {});
    var on = function (ev) {
      var k = ev.target && ev.target.getAttribute ? ev.target.getAttribute('data-k') : null;
      if (k == null) return;
      render(read(), k, api); api.save();
    };
    root.addEventListener('input', on);
    root.addEventListener('change', on);
    root.addEventListener('click', function (ev) {
      var x = ev.target.closest ? ev.target.closest('[data-example]') : null;
      if (x) {                                            // fill every empty field with its example so the result shows at once
        var v = read(), any = false;
        els.forEach(function (el) {
          if (box(el) || el.tagName === 'SELECT' || el.value) return;
          var ex = el.getAttribute('data-ex');
          if (ex == null) { var ph = el.getAttribute('placeholder') || ''; ex = /^(paste|type|e\.g)\b/i.test(ph) ? '' : ph.split(' or ')[0]; }
          if (ex) { v[el.getAttribute('data-k')] = ex; any = true; }
        });
        if (any) { put(v); render(read(), '', api); api.save(); }
        else {                                            // nothing was empty, so nothing changed: say why instead of looking broken
          var lab = x.getAttribute('data-label') || x.textContent; x.setAttribute('data-label', lab);
          x.textContent = 'Boxes are filled: press Clear first';
          setTimeout(function () { x.textContent = lab; }, 3500);
        }
        var go = root.querySelector('#tl-run'); if (go) go.click();
        return;
      }
      var b = ev.target.closest ? ev.target.closest('[data-clear]') : null;
      if (!b) return;
      var wipe = function () { try { localStorage.removeItem(KEY); } catch (e) {} if (api.wiped) api.wiped(); put({}); render(read(), '', api); };
      // asked on the page (site.js: HRN.sure); a browser window may be switched off and then the button did nothing
      if (b.getAttribute('data-clear') === 'ask' && window.HRN && window.HRN.sure) { window.HRN.sure(b, 'Erase everything you typed here from this browser?', 'Erase').then(function (ok) { if (ok) wipe(); }); return; }
      wipe();
    });
    render(read(), '', api);
    return api;
  }

  /* copy / download / print buttons */
  function copy(btn, text, src) {
    var label = btn.getAttribute('data-label') || btn.textContent;
    btn.setAttribute('data-label', label);
    var say = function (msg, ms) { btn.textContent = msg; setTimeout(function () { btn.textContent = label; }, ms); };
    var done = function () { say('Copied ✓', 1500); };
    var pick = function () {                      // copying was refused: select the text so it can be copied by hand
      try {
        if (src && src.select) src.select();
        else if (src) { var r = document.createRange(); r.selectNodeContents(src); var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); }
      } catch (e) {}
      say('Selected: copy with Ctrl/⌘+C', 3000);
    };
    var old = function () {
      var ta = document.createElement('textarea'), ok = false; ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { ok = document.execCommand('copy'); } catch (e) {}
      document.body.removeChild(ta);
      if (ok) done(); else pick();
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, old); else old();
  }
  function download(name, text) {
    var a = document.createElement('a'), url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);   // an iPhone asks "Do you want to download…?" first, and a file taken back after 2 seconds failed when the answer took longer (23 Dec 2026)
  }
  root.addEventListener('click', function (ev) {
    var t = ev.target.closest ? ev.target.closest('[data-copy],[data-dl],[data-print]') : null;
    if (!t) return;
    if (t.hasAttribute('data-print')) { window.print(); return; }
    var src = $(t.getAttribute('data-copy') || t.getAttribute('data-dl')), text = src ? ('value' in src ? src.value : src.textContent) : '';
    if (!text || (src && src.getAttribute('data-empty') === '1')) return;
    if (t.hasAttribute('data-copy')) copy(t, text, src); else download(t.getAttribute('data-name') || 'text.txt', text);
  });

  /* result board pieces */
  function board(el, left, right, inner) { el.innerHTML = '<div class="tl-board-h"><span>' + esc(left) + '</span><b>' + esc(right || '') + '</b></div>' + inner; }
  function big(text, small) { return '<p class="tl-big">' + esc(text) + (small ? ' <small>' + esc(small) + '</small>' : '') + '</p>'; }
  function sub(html) { return '<p class="tl-sub">' + html + '</p>'; }
  function kv(rows) { return '<dl class="tl-kv">' + rows.filter(Boolean).map(function (r) { return '<div><dt>' + esc(r[0]) + '</dt><dd>' + esc(r[1]) + '</dd></div>'; }).join('') + '</dl>'; }
  function idle(el, left, msg) { board(el, left, '', '<p class="tl-big tl-dim">—</p>' + sub(esc(msg))); }
  function meter(pct) { return '<div class="tl-meter" aria-hidden="true"><i style="width:' + Math.max(0, Math.min(100, pct)) + '%"></i></div>'; }
  function cash(x, s) { return money(x, s, Math.abs(x) < 100 || Math.abs(x) < 1000 && Math.round(x * 100) % 100 ? 2 : 0); }   // cents only where they say something: $440, not $440.00
  function tags(level) { return { fix: ['fix', 'Fix'], warn: ['warn', 'Check'], info: ['info', 'Note'], ok: ['ok', 'OK'] }[level]; }
  function list(items) {
    return '<ul class="tl-list">' + items.map(function (i) { var t = tags(i.level); return '<li><span class="tl-tag ' + t[0] + '">' + t[1] + '</span><div><b>' + esc(i.t) + '</b>' + (i.d ? '<p>' + esc(i.d) + '</p>' : '') +
      (i.q || []).map(function (q) { return '<blockquote class="tl-quote">' + esc(q) + '</blockquote>'; }).join('') + '</div></li>'; }).join('') + '</ul>';
  }
  var tools = {};

  /* ---------- pay converter ---------- */
  tools['salary-converter'] = function () {
    var out = $('tl-out'), title = 'Your pay in every unit';
    form(function (v) {
      if (!clean(v.amount)) return idle(out, title, 'Enter an amount to see it per hour, day, week, month and year.');
      var r = T.convertPay(v.amount, v.period, v.hours, v.weeks, v.days), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: the amount must be a number, hours per week between 1 and 168, days per week between 1 and 7, paid weeks per year between 1 and 52.');
      var toYear = v.period !== 'year';
      board(out, title, fmt(r.hoursYear, 1) + ' paid hours a year',
        big(toYear ? money(r.year, s, 0) : money(r.hour, s, 2), toYear ? 'per year' : 'per hour') +
        sub('Before tax, for ' + esc(fmt(num(v.hours), 2)) + ' hours a week over ' + esc(fmt(num(v.days), 1)) + ' days, ' + esc(fmt(num(v.weeks), 1)) + ' paid weeks a year.') +
        kv([['Per hour', money(r.hour, s, 2)], ['Per day', cash(r.day, s)], ['Per week', cash(r.week, s)], ['Per month', cash(r.month, s)], ['Per year', money(r.year, s, 0)]]));
    });
  };

  tools['take-home-pay'] = function () {
    var out = $('tl-out'), title = 'Your take-home pay', D = {};
    try { D = JSON.parse($('tl-data').textContent); } catch (e) {}
    var per = { week: 52, biweek: 26, semimonth: 24, month: 12 }, perName = { week: 'weekly', biweek: 'every two weeks', semimonth: 'twice a month', month: 'monthly' };
    var F = form(function (v) {
      if (!clean(v.salary)) return idle(out, title, 'Enter a yearly salary to see what is left after tax.');
      var r = T.takeHome(v.salary, v.status, v.pretax), n = per[v.freq] || 26, S = D[v.state];
      if (!r) return idle(out, title, 'Check the figures: the salary must be a number above zero, and pre-tax contributions cannot be more than the salary.');
      var s = S ? T.stateTax(S, v.salary, v.status, v.pretax) : null, net = r.net - (s ? s.total : 0), gone = r.fed + r.ss + r.med + (s ? s.total : 0);
      board(out, title, 'Tax year 2026' + (S ? ' · ' + S.n : ''),
        big(money(net / n, '$', 2), 'per paycheck, ' + perName[v.freq || 'biweek']) +
        sub(esc(money(net, '$', 0)) + ' a year after ' + (S ? 'federal and ' + esc(S.n) + ' taxes' : 'federal income tax, Social Security and Medicare') + '; ' + esc(fmt(gone / r.gross * 100, 1)) + '% of the salary goes to them. ' + (S ? (S.lr ? 'The county tax is included; city taxes are not.' : 'City and county taxes are not included.') : 'Choose a state to take off its tax as well.')) +
        kv([['Salary', money(r.gross, '$', 0)], r.pretax ? ['Pre-tax contributions', '−' + money(r.pretax, '$', 0)] : null,
            ['Federal income tax', '−' + money(r.fed, '$', 0)], ['Social Security (6.2%)', '−' + money(r.ss, '$', 0)], ['Medicare', '−' + money(r.med, '$', 0)]]
          .concat(s ? [[S.n + ' income tax', '−' + money(s.tax, '$', 0)]].concat(s.local ? [[s.localName, '−' + money(s.local, '$', 0)]] : []).concat(s.pay.map(function (x) { return [x.name, '−' + money(x.amount, '$', 0)]; })) : [])
          .concat([['Take-home per year', money(net, '$', 0)], ['Take-home per month', money(net / 12, '$', 0)], ['Top federal rate on your next dollar', fmt(r.marg * 100, 0) + '%']])));
    });
    var st = root.getAttribute('data-state');
    if (st) { F.set('state', st); F.draw(); }
    var qs = (location.search.match(/[?&]salary=(\d{4,7})(?!\d)/) || [])[1];            // ?salary=<yearly figure>: a link from a job page that states pay
    if (qs) { F.set('salary', qs); F.draw(); }
  };

  /* ---------- pay raise ---------- */
  tools['raise-calculator'] = function () {
    var out = $('tl-out'), FREQ = { '52': 'weekly paychecks', '26': 'a paycheck every two weeks', '24': 'two paychecks a month', '12': 'monthly paychecks' };
    form(function (v, k, F) {
      if (k === 'pct' || k === 'amount' || k === 'next') { v.by = k; F.set('by', k); }
      var by = v.by || 'pct', s = v.cur;
      var r = T.raise({ current: v.current, pct: v.pct, amount: v.amount, next: v.next, by: by, periods: v.freq, inflation: v.infl });
      ['pct', 'amount', 'next'].forEach(function (f) { if (f !== by) F.set(f, r ? plain(r[f], 2) : ''); });       // the two figures the visitor did not type follow from the one they did
      if (!r) return idle(out, 'Your raise', num(v.current) > 0 ? 'Now enter the raise as a percent, as an amount or as the new salary. The other two are filled in for you.' : 'Enter your current yearly salary, then the raise as a percent, an amount or the new salary.');
      var up = r.amount >= 0, word = up ? 'more' : 'less', real = '';
      if (r.realPct !== undefined) {
        real = ' With prices ' + (r.inflation >= 0 ? 'up ' : 'down ') + esc(plain(Math.abs(r.inflation), 2)) + '%, that is ' + (r.realPct >= 0 ? 'a real raise of ' : 'a real pay cut of ') + esc(plain(Math.abs(r.realPct), 2)) + '%: the new salary buys what ' +
          esc(money(r.next / (1 + r.inflation / 100), s, 0)) + ' bought before.';
      }
      board(out, up ? 'Your raise' : 'Your pay cut', (up ? '+' : '−') + plain(Math.abs(r.pct), 2) + '%',
        big(money(r.next, s, 0), 'new yearly salary') +
        sub(esc(money(Math.abs(r.amount), s, 0)) + ' ' + word + ' a year, or ' + esc(money(Math.abs(r.payDiff), s, 2)) + ' ' + word + ' per paycheck before tax (' + esc(FREQ[v.freq] || 'monthly paychecks') + ').' + real) +
        kv([['Paycheck now', money(r.payBefore, s, 2)], ['Paycheck after', money(r.payAfter, s, 2)], ['Change per paycheck', (up ? '+' : '') + money(r.payDiff, s, 2)], ['Change per month', (up ? '+' : '') + money(r.monthDiff, s, 2)],
          r.realPct !== undefined ? ['After inflation', (r.realPct >= 0 ? '+' : '−') + plain(Math.abs(r.realPct), 2) + '%'] : null]));
    });
  };

  /* ---------- offer comparison ---------- */
  tools['compare-offers'] = function () {
    var out = $('tl-out'), table = $('tl-table'), colC = $('tl-col-c'), addBtn = $('tl-add'), FIELDS = ['name', 'base', 'bonus', 'equity', 'signon', 'match', 'other', 'pto', 'cdays', 'ccost'];
    var F = form(function (v) {
      var three = v.n === '3', ids = three ? ['a', 'b', 'c'] : ['a', 'b'], s = v.cur;
      colC.hidden = !three; addBtn.textContent = three ? 'Remove the third offer' : '+ Add a third offer';
      var res = T.compareOffers(ids.map(function (p, i) {
        var o = {}; FIELDS.forEach(function (f) { o[f] = v[p + '_' + f]; });
        o.name = clean(o.name) || 'Offer ' + 'ABC'.charAt(i);
        return o;
      }));
      if (!res.count) { table.innerHTML = ''; return idle(out, 'Yearly value', 'Enter the base salary of each offer. Add bonus, equity and benefits where you know them; leave the rest empty.'); }
      var best = res.offers[res.best], notes = [];
      if (res.count < 2) notes.push('Fill in a second offer to see the difference.');
      else if (res.lead === 0) notes.push('The best two offers are worth the same per year.');
      else notes.push('<b>' + esc(best.name) + '</b> is worth ' + esc(money(res.lead, s, 0)) + ' more a year than ' + esc(res.second.name) + (res.leadPct != null ? ' (+' + esc(plain(res.leadPct, 1)) + '%)' : '') + '.');
      if (res.count > 1 && res.bestFirst !== res.best) notes.push('Counting the sign-on bonus, ' + esc(res.offers[res.bestFirst].name) + ' pays more in the first year.');
      if (res.count > 1 && res.bestDay !== res.best) notes.push(esc(res.offers[res.bestDay].name) + ' pays more per day you actually work.');
      if (res.count > 1 && best.equity > 0 && best.equity >= res.lead) notes.push('The lead depends on equity (' + esc(money(best.equity, s, 0)) + ' a year), which is not cash until the shares can be sold.');
      board(out, 'Highest yearly value', best.name, big(money(best.yearly, s, 0), 'per year') + sub(notes.join(' ')));
      var row = function (label, f, bestIdx, cls) {
        return '<tr' + (cls ? ' class="' + cls + '"' : '') + '><td>' + label + '</td>' + res.offers.map(function (o, i) {
          return '<td class="num' + (bestIdx === i && res.count > 1 ? ' tl-best' : '') + '">' + (o.filled ? esc(f(o)) : '—') + '</td>';
        }).join('') + '</tr>';
      };
      var m = function (k) { return function (o) { return money(o[k], s, 0); }; };
      table.innerHTML = '<div class="tablewrap"><table><tr><th>Per year</th>' + res.offers.map(function (o) { return '<th>' + esc(o.name) + '</th>'; }).join('') + '</tr>' +
        row('Base salary', m('base')) + row('Bonus', m('bonus')) + row('Equity', m('equity')) + row('Retirement match', m('match')) + row('Other benefits', m('other')) +
        row('Commute cost', function (o) { return o.commute ? '−' + money(o.commute, s, 0) : money(0, s, 0); }) +
        row('Yearly value', m('yearly'), res.best, 'tl-total') +
        row('Sign-on bonus (once)', m('signon')) + row('First-year value', m('first'), res.bestFirst, 'tl-total') +
        row('Paid days off', function (o) { return fmt(o.pto, 1); }) + row('Days worked a year', function (o) { return fmt(o.workDays, 1); }) +
        row('Value per day worked', function (o) { return money(o.perDay, s, 0); }, res.bestDay, 'tl-total') + '</table></div>';
    });
    addBtn.addEventListener('click', function () { F.set('n', F.read().n === '3' ? '2' : '3'); F.save(); F.draw(); });
  };

  /* ---------- stock options ---------- */
  tools['equity-calculator'] = function () {
    var out = $('tl-out'), table = $('tl-table');
    var px = function (x, s) { return money(x, s, x < 1 ? 4 : 2); }, share = function (x) { return plain(x * 100, x < 0.001 ? 5 : 3) + '%'; };
    form(function (v) {
      each('[data-show]', function (el) { el.hidden = el.getAttribute('data-show') !== v.mode; });
      var s = v.cur, r = T.equity({ mode: v.mode, options: v.options, strike: v.strike, price: v.price, valuation: v.valuation, fdShares: v.fd, rounds: v.rounds, dilution: v.dilution,
        multiples: [v.m1, v.m2, v.m3], vestYears: v.vestYears, cliffMonths: v.cliff, monthsIn: v.monthsIn });
      if (!r) {
        table.innerHTML = '';
        return idle(out, 'Paper value today', v.mode === 'valuation' ? 'Enter the number of options, the strike price, the company valuation and the fully diluted share count.' : 'Enter the number of options, the strike price and the latest price per share.');
      }
      board(out, 'Paper value today', r.ownership != null ? share(r.ownership) + ' of the company' : 'before tax',
        big(money(r.paper, s, 0), 'before tax') +
        sub(esc(fmt(r.options)) + ' options × (' + esc(px(r.price, s)) + ' a share − ' + esc(px(r.strike, s)) + ' strike). ' +
          (r.paper > 0 ? 'Buying all of them would cost you ' + esc(money(r.cost, s, 0)) + '.' : 'The strike is at or above today’s share price, so on paper the options are worth nothing yet.') +
          ' An estimate, not a promise: private shares cannot be sold freely.') +
        kv([['Price per share', px(r.price, s)], ['Cost to exercise all', money(r.cost, s, 0)], r.valuation ? ['Company value', money(r.valuation, s, 0)] : null,
          r.vest ? ['Vested so far', fmt(r.vest.options) + ' (' + plain(r.vest.pct, 1) + '%)'] : null, r.vest ? ['Vested, paper value', money(r.vest.value, s, 0)] : null,
          r.perYear != null ? ['Per year of vesting', money(r.perYear, s, 0)] : null,
          r.strike > 0 && r.breakEven != null ? ['Worth something above', plain(r.breakEven, 2) + '× today’s value'] : null]));
      if (!r.scenarios.length) { table.innerHTML = ''; return; }
      table.innerHTML = '<div class="tablewrap"><table><tr><th>Exit at</th>' + (r.valuation ? '<th>Company sells for</th>' : '') + '<th>Price per share</th>' + (r.ownership != null ? '<th>Your stake</th>' : '') + '<th>Your options, after the strike</th></tr>' +
        r.scenarios.map(function (x) {
          return '<tr><td class="num">' + esc(plain(x.multiple, 2)) + '× today</td>' + (r.valuation ? '<td class="num">' + esc(money(x.exitValuation, s, 0)) + '</td>' : '') + '<td class="num">' + esc(px(x.price, s)) + '</td>' +
            (r.ownership != null ? '<td class="num">' + esc(share(x.ownership)) + '</td>' : '') + '<td class="num"><strong>' + esc(money(x.net, s, 0)) + '</strong></td></tr>';
        }).join('') + '</table></div><p class="note">' + (r.rounds && r.retained < 1 ? 'After ' + r.rounds + ' more funding round' + (r.rounds === 1 ? '' : 's') + ' at ' + esc(plain((1 - Math.pow(r.retained, 1 / r.rounds)) * 100, 2)) +
          '% dilution each you keep ' + esc(plain(r.retained * 100, 1)) + '% of your stake, so each share is worth less than the headline price suggests. ' : 'No future dilution is assumed. Add expected funding rounds to see their effect. ') +
        'Before tax. Liquidation preferences, which pay investors first, are not modelled and can reduce these figures, most of all in a low exit.</p>';
    });
  };

  /* ---------- time zone overlap ---------- */
  var ZONES = ['Pacific/Honolulu', 'America/Anchorage', 'America/Los_Angeles', 'America/Vancouver', 'America/Denver', 'America/Phoenix', 'America/Chicago', 'America/Mexico_City', 'America/New_York', 'America/Toronto',
    'America/Bogota', 'America/Lima', 'America/Halifax', 'America/St_Johns', 'America/Sao_Paulo', 'America/Argentina/Buenos_Aires', 'America/Santiago', 'Atlantic/Reykjavik', 'Europe/London', 'Europe/Dublin',
    'Europe/Lisbon', 'Europe/Madrid', 'Europe/Paris', 'Europe/Amsterdam', 'Europe/Brussels', 'Europe/Berlin', 'Europe/Zurich', 'Europe/Rome', 'Europe/Vienna', 'Europe/Prague', 'Europe/Warsaw', 'Europe/Stockholm',
    'Europe/Helsinki', 'Europe/Athens', 'Europe/Bucharest', 'Europe/Kiev', 'Europe/Istanbul', 'Europe/Moscow', 'Africa/Lagos', 'Africa/Cairo', 'Africa/Johannesburg', 'Africa/Nairobi', 'Asia/Dubai', 'Asia/Tehran',
    'Asia/Karachi', 'Asia/Kolkata', 'Asia/Kathmandu', 'Asia/Dhaka', 'Asia/Bangkok', 'Asia/Jakarta', 'Asia/Ho_Chi_Minh', 'Asia/Singapore', 'Asia/Kuala_Lumpur', 'Asia/Manila', 'Asia/Hong_Kong', 'Asia/Shanghai',
    'Asia/Taipei', 'Asia/Seoul', 'Asia/Tokyo', 'Australia/Perth', 'Australia/Adelaide', 'Australia/Brisbane', 'Australia/Sydney', 'Australia/Melbourne', 'Pacific/Auckland'];
  tools['time-zone-overlap'] = function () {
    var out = $('tl-out'), dayEl = $('tl-day'), table = $('tl-table'), addBtn = $('tl-add'), rows = Array.prototype.slice.call(root.querySelectorAll('[data-row]'));
    var mine = 'UTC', zones = ZONES, now = new Date();
    try { mine = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'; } catch (e) {}
    try { if (Intl.supportedValuesOf) zones = Intl.supportedValuesOf('timeZone'); } catch (e) {}
    zones = zones.filter(function (z) { try { T.tzOffset(z, now); return true; } catch (e) { return false; } });
    if (zones.indexOf(mine) < 0 && mine !== 'UTC') { try { T.tzOffset(mine, now); zones.push(mine); zones.sort(); } catch (e) { mine = 'UTC'; } }
    // some browsers list zones under older names (Asia/Calcutta, Europe/Kiev); show today's city names, keep the browser's own id as the value
    var MODERN = { 'Asia/Calcutta': 'Asia/Kolkata', 'Asia/Saigon': 'Asia/Ho_Chi_Minh', 'Asia/Katmandu': 'Asia/Kathmandu', 'Asia/Rangoon': 'Asia/Yangon', 'Europe/Kiev': 'Europe/Kyiv', 'Atlantic/Faeroe': 'Atlantic/Faroe',
      'America/Godthab': 'America/Nuuk', 'America/Buenos_Aires': 'America/Argentina/Buenos_Aires', 'America/Indianapolis': 'America/Indiana/Indianapolis', 'America/Louisville': 'America/Kentucky/Louisville',
      'Africa/Asmera': 'Africa/Asmara', 'Pacific/Truk': 'Pacific/Chuuk', 'Pacific/Ponape': 'Pacific/Pohnpei', 'Pacific/Enderbury': 'Pacific/Kanton' };
    var zoneName = function (z) { return (MODERN[z] || z).replace(/_/g, ' '); };
    var place = function (z) { z = MODERN[z] || z; return z.split('/').slice(1).join(' / ').replace(/_/g, ' ') || z; }, groups = {}, order = [];
    var known = function (id) { if (zones.indexOf(id) >= 0) return id; for (var k in MODERN) if (MODERN[k] === id && zones.indexOf(k) >= 0) return k; return 'UTC'; };
    zones.forEach(function (z) { var g = z.indexOf('/') > 0 ? z.split('/')[0] : 'Other'; if (!groups[g]) { groups[g] = []; order.push(g); } groups[g].push(z); });
    order.forEach(function (g) { groups[g].sort(function (a, b) { return place(a) < place(b) ? -1 : place(a) > place(b) ? 1 : 0; }); });
    var isMine = function (id) { return known(id) === mine; };
    var defaults = [mine, isMine('America/New_York') ? 'Europe/London' : 'America/New_York', isMine('Asia/Kolkata') ? 'Europe/Berlin' : 'Asia/Kolkata', isMine('Asia/Singapore') ? 'Australia/Sydney' : 'Asia/Singapore'];
    var poss = function (p) { return p.name.toLowerCase() === 'you' ? 'your' : p.name + '’s'; };
    each('select[data-tz]', function (sel, i) {
      var want = known(defaults[i]);
      sel.innerHTML = '<option value="UTC"' + (want === 'UTC' ? ' selected' : '') + '>UTC</option>' + order.map(function (g) {
        return '<optgroup label="' + esc(g) + '">' + groups[g].map(function (z) { return '<option value="' + esc(z) + '"' + (z === want ? ' selected' : '') + '>' + esc(place(z)) + '</option>'; }).join('') + '</optgroup>';
      }).join('');
    });
    var clock = root.querySelector('[data-k="clock"]'), h12 = false;
    try { h12 = !!new Intl.DateTimeFormat(undefined, { hour: 'numeric' }).resolvedOptions().hour12; } catch (e) {}
    if (clock && h12) Array.prototype.forEach.call(clock.options, function (o) { if (o.value === '12') o.setAttribute('selected', ''); else o.removeAttribute('selected'); });
    var lastClock = '';
    var F = form(function (v) {
      var n = Math.max(2, Math.min(rows.length, +v.n || 2)), am = v.clock === '12';
      rows.forEach(function (el, i) { el.hidden = i >= n; });
      addBtn.hidden = n >= rows.length;
      if (v.clock !== lastClock) { lastClock = v.clock; each('select[data-time] option', function (o) { o.textContent = T.hm(+o.value, am); }); }
      var picked = /^\d{4}-\d{2}-\d{2}$/.test(v.date) && !isNaN(new Date(v.date + 'T12:00:00Z').getTime()), date = picked ? new Date(v.date + 'T12:00:00Z') : new Date();
      var people = [], bad = '';
      for (var i = 1; i <= n; i++) {
        var p = { name: clean(v['z' + i + '_name']) || (i === 1 ? 'You' : 'Person ' + i), tz: v['z' + i + '_tz'], start: +v['z' + i + '_start'], end: +v['z' + i + '_end'] };
        try { p.off = T.tzOffset(p.tz, date); } catch (e) { p.off = NaN; }
        if (isNaN(p.off)) bad = 'This browser does not know the time zone “' + zoneName(p.tz || '?') + '”. Pick another one nearby.';
        else if (p.start === p.end) bad = p.name + ': the working day starts and ends at the same time. Change one of the two.';
        people.push(p);
      }
      if (bad) { dayEl.innerHTML = table.innerHTML = ''; return idle(out, 'Shared working time', bad); }
      var ov = T.overlap(people), me = people[0];
      var span = function (startLocal, len) { var a = mod(startLocal, 1440); return T.hm(a, am) + '–' + T.hm(a + len, am) + (a + len > 1440 ? ' next day' : ''); };
      var shared = function (p) { return ov.blocks.map(function (b) { return span(b.start + p.off, b.len); }).join(' and '); };
      var when = date.toLocaleDateString('en-GB', picked ? { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' } : { day: 'numeric', month: 'short', year: 'numeric' });
      board(out, 'Shared working time', 'Offsets on ' + when,
        big(ov.minutes ? T.dur(ov.minutes) : 'No overlap', ov.minutes ? 'a day' : '') +
        sub(ov.minutes ? people.map(function (p) { return '<b>' + esc(p.name) + '</b> ' + esc(shared(p)); }).join(' · ')
          : 'No hour of the day falls inside everyone’s working day. In ' + esc(poss(me)) + ' local time the others work: ' +
            people.slice(1).map(function (p) { return '<b>' + esc(p.name) + '</b> ' + esc(span(p.start - p.off + me.off, mod(p.end - p.start, 1440))); }).join(' · ') + '. Move a start or an end to find a slot.'));
      // the 24-hour bar, drawn in the first person's local time
      var seg = function (ints, cls) { return ints.map(function (x) { return '<i class="tl-seg ' + cls + '" style="left:' + plain(x[0] / 14.4, 3) + '%;width:' + plain((x[1] - x[0]) / 14.4, 3) + '%"></i>'; }).join(''); };
      dayEl.innerHTML = '<p class="tl-t">24 hours in ' + esc(poss(me)) + ' local time (' + esc(place(me.tz)) + ')</p><div class="tl-day">' +
        people.map(function (p, i) {
          var local = T.shift(T.dayIntervals(p.start, p.end, p.off), me.off);
          return '<div class="tl-day-row"><span class="tl-day-n">' + esc(p.name) + '</span><div class="tl-track" role="img" aria-label="' + esc(p.name + ': working day ' + span(p.start - p.off + me.off, mod(p.end - p.start, 1440)) + ' in ' + poss(me) + ' local time') + '">' + seg(local, i ? 'b' : 'a') + '</div></div>';
        }).join('') +
        '<div class="tl-day-row"><span class="tl-day-n">Overlap</span><div class="tl-track" role="img" aria-label="' + esc(ov.minutes ? 'Shared time ' + shared(me) : 'No shared time') + '">' + seg(T.shift(ov.utc, me.off), 'ov') + '</div></div>' +
        '<div class="tl-day-row" aria-hidden="true"><span></span><div class="tl-axis"><span>' + (am ? ['12am', '6am', '12pm', '6pm', '12am'] : ['00', '06', '12', '18', '24']).join('</span><span>') + '</span></div></div></div>';
      table.innerHTML = '<div class="tablewrap"><table><tr><th>Who</th><th>Time zone</th><th>Offset</th><th>Working day</th><th>Shared time, local</th></tr>' + people.map(function (p) {
        return '<tr><td><strong>' + esc(p.name) + '</strong></td><td>' + esc(zoneName(p.tz)) + '</td><td class="num">' + esc(T.utcLabel(p.off)) + '</td><td class="num">' + esc(span(p.start, mod(p.end - p.start, 1440))) + '</td><td class="num">' + (ov.minutes ? esc(shared(p)) : '—') + '</td></tr>';
      }).join('') + '</table></div>';
    });
    root.addEventListener('click', function (ev) {
      var t = ev.target.closest ? ev.target.closest('#tl-add,[data-rm]') : null; if (!t) return;
      var v = F.read(), n = Math.max(2, Math.min(rows.length, +v.n || 2));
      if (t.id === 'tl-add') n = Math.min(rows.length, n + 1);
      else {                                   // remove a row: shift the rows below it up
        for (var i = +t.getAttribute('data-rm'); i < n; i++) ['name', 'tz', 'start', 'end'].forEach(function (f) { F.set('z' + i + '_' + f, v['z' + (i + 1) + '_' + f]); });
        n = Math.max(2, n - 1);
      }
      F.set('n', String(n)); F.save(); F.draw();
    });
  };

  /* ---------- resume vs job description ---------- */
  tools['resume-match'] = function () {
    var out = $('tl-out'), detail = $('tl-detail'), imp = $('tl-import'), pats = null, offline = false, lics = null, licTry = 0, licWait = 0;
    var licLoad = function () {
      if (lics || licTry < 0 || licTry > 2 || licWait) return;                         // on its way, tried three times, or about to be tried again
      var n = licTry + 1; licTry = -1;
      fetch(H.base + '/data/licenses.json').then(function (res) { if (!res.ok) throw new Error('licenses'); return res.json(); })
        .then(function (data) { lics = T.licPats(data); licTry = n; if (pats) F.draw(); }).catch(function () {
          licTry = n; if (n < 3) licWait = setTimeout(function () { licWait = 0; licLoad(); }, n * 2500);
          if (pats) F.draw();
        });
    };
    var licCard = function (lg) {
      if (!lg) return '<p class="note">' + (licTry > 2 ? 'The list of licenses and certificates could not be loaded, so this score leaves them out. Reload the page to try again.' : 'Loading the list of licenses and certificates: this score does not count them yet.') + '</p>';
      return lg.have.length || lg.lack.length ? '<div class="card"><p class="tl-t">Licenses and certificates the posting asks for</p><div class="tl-pills">' + lg.have.map(function (s) { return pill(s, true); }).join('') +
        lg.lack.map(function (x) { return pill(x.names.join(' or ') + (x.must ? '' : ', preferred'), false); }).join('') + '</div><p class="note">' +
        (lg.lack.length ? 'Dashed = named in the posting, not found in your resume. If you hold one, name it in full with who issued it and the year; a license also with its state.' : 'Every one the posting names is in your resume.') + '</p></div>' : '';
    };
    var pill = function (text, okay) { return '<span class="pill ' + (okay ? 'ok' : 'tl-miss') + '">' + (okay ? '✓ ' : '') + esc(text) + '</span>'; };
    var F = form(function (v) {
      if (pats === null) { detail.innerHTML = ''; return idle(out, 'Match score', 'Loading the skills list…'); }
      if (clean(v.jd)) licLoad();
      var r = T.matchResume(v.resume, v.jd, pats, v.title, lics);
      if (r.error) {
        detail.innerHTML = r.error === 'thin' ? licCard(r.lic) : '';
        return idle(out, 'Match score', !clean(v.resume) && !clean(v.jd) ? 'Paste your resume and the job description to see how well they match.' : r.error === 'resume' ? 'Paste the full text of your resume (at least 30 words).' :
          r.error === 'jd' ? 'Now paste the job description (at least 30 words).' : 'The posting has too little text to compare. Paste the whole description.');
      }
      board(out, 'Match score', r.label, big(String(r.score), '/ 100') + meter(r.score) +
        sub((r.jdSkills || r.licAll ? esc([r.jdSkills ? r.matched.length + ' of ' + r.jdSkills + ' skills' : '', r.licAll ? r.licHave + ' of ' + r.licAll + (r.licAll === 1 ? ' license or certificate' : ' licenses and certificates') : ''].filter(Boolean).join(', ')) + ' and ' : (offline ? '' : 'The posting names no skills from our list, so the score rests on its repeated terms: ')) + esc(r.termsFound + ' of ' + r.terms.length) +
          ' repeated terms from the posting appear in your resume.' + (offline ? ' The skills list could not be loaded, so no skills were compared.' : '') + ' A keyword overlap, not a forecast of your chances.'));
      detail.innerHTML = licCard(r.lic) +
        (r.jdSkills ? '<div class="card"><p class="tl-t">Skills the posting asks for</p><div class="tl-pills">' + r.matched.map(function (s) { return pill(s, true); }).join('') + r.missing.map(function (s) { return pill(s, false); }).join('') +
          '</div><p class="note">' + (r.missing.length ? 'Dashed = named in the posting, not found in your resume.' : 'Every skill the posting names is in your resume.') + '</p></div>' : '') +
        (r.terms.length ? '<div class="card"><p class="tl-t">Other terms the posting repeats</p><div class="tl-pills">' + r.terms.map(function (t) { return pill(t.term + ' ×' + t.n, t.found); }).join('') +
          '</div><p class="note">×2 means the posting uses the term twice. Words that every posting uses (“team”, “experience”) are left out.</p></div>' : '') +
        '<p class="tl-t">What to fix</p>' + list(r.fixes.map(function (f) { return { level: f.ok ? 'ok' : 'fix', t: f.t, d: f.d }; }));
    });
    fetch(H.base + '/data/skills.json').then(function (res) { if (!res.ok) throw new Error('skills'); return res.json(); })
      .then(function (data) { pats = T.compilePats(data); F.draw(); })
      .catch(function () { pats = []; offline = true; F.draw(); });
    var cv = H.get('hrn_resume', null);
    if (imp && cv && (cv.summary || cv.skills || (cv.exp || []).some(function (x) { return x.role || x.text; }))) {
      imp.hidden = false;
      imp.addEventListener('click', function () {
        F.set('resume', T.resumeText(H.get('hrn_resume', cv))); F.save(); F.draw();
      });
    }
    // the resumes saved in My jobs (hrn_resumes, site.js): the primary one fills an empty resume field, so "Tailor your resume for this job" on
    // a job page is one click; "Save to My jobs" keeps the resume pasted here (five at most, kept in this browser, nothing uploaded)
    var pri = H.cvPrimary ? H.cvPrimary() : null, acts = root.querySelector('.tl-actions');
    if (pri && !clean(F.read().resume)) {
      F.set('resume', pri.text); F.save(); F.draw();
      var pn = document.createElement('p'); pn.className = 'note tl-loaded';
      pn.innerHTML = 'Your saved resume <b>' + esc(pri.name || 'Resume') + '</b> is filled in. <a href="' + H.base + '/my-jobs/#resumes">Your resumes</a>';
      var form0 = root.querySelector('.tl-form'); if (form0) form0.parentNode.insertBefore(pn, form0);
    }
    if (acts && H.cvSave && H.cvSkillsOf) {
      var keep = document.createElement('button'), said = document.createElement('span');
      keep.className = 'btn ghost'; keep.type = 'button'; keep.textContent = 'Save to My jobs';
      said.className = 'note'; said.setAttribute('role', 'status');
      acts.appendChild(keep); acts.appendChild(said);
      keep.addEventListener('click', function () {
        var v = F.read(), text = String(v.resume || '').trim();
        if (text.split(/\s+/).length < 30) { said.textContent = 'Paste your whole resume first (at least 30 words).'; return; }
        said.textContent = 'Saving…';
        H.cvSkillsOf(text).catch(function () { return []; }).then(function (skills) {
          var l = H.cvSave({ name: v.title ? 'Resume for ' + String(v.title).slice(0, 48) : 'Resume ' + (H.cvList().length + 1), title: v.title || '', text: text, skills: skills });
          said.innerHTML = l ? 'Saved in <a href="' + H.base + '/my-jobs/#resumes">My jobs</a>, with ' + skills.length + (skills.length === 1 ? ' skill.' : ' skills.') : 'Five resumes are kept already: remove one in <a href="' + H.base + '/my-jobs/#resumes">My jobs</a> first.';
        });
      });
    }
    var go = $('tl-run');
    if (go) go.addEventListener('click', function () { F.draw(); if (out.scrollIntoView) out.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    // #job=<slug> (until 24 Dec 2026 ?job=): a job page sent the visitor here; its posting is read from this site's own page and put into the form
    var slug = ((location.search + location.hash).match(/[?&#]job=([a-z0-9-]{3,160})/) || [])[1];
    if (slug && window.fetch && window.DOMParser) {
      fetch(H.base + '/job/' + slug + '/').then(function (r) { return r.ok ? r.text() : ''; }).then(function (page) {
        if (!page) return;
        var doc = new DOMParser().parseFromString(page, 'text/html'), d = doc.querySelector('.prose.desc') || doc.querySelector('.prose');
        if (!d) return;
        var blocks = [].map.call(d.querySelectorAll('h2,h3,h4,p,li'), function (x) { return x.textContent.trim(); }).filter(Boolean);
        var title = ((doc.querySelector('h1') || {}).textContent || '').trim(), apply = doc.getElementById('apply');
        F.set('jd', blocks.length ? blocks.join('\n') : d.textContent.trim());
        if (title) F.set('title', title);
        F.save(); F.draw();
        var note = document.createElement('p');
        note.className = 'note tl-loaded';
        note.innerHTML = 'The posting <b>' + esc(title) + '</b> is filled in from its page on this site.' +
          (d.classList.contains('desc') ? '' : ' Only its opening lines are here: for a full check, paste the whole description' + (apply ? ' from <a href="' + esc(apply.getAttribute('href')) + '" target="_blank" rel="nofollow noopener">the employer’s page</a>' : '') + '.') +
          (clean(F.read().resume) ? ' Your resume is in the form, so the result is below.' : imp && !imp.hidden ? ' Now press “Use my resume from the builder” or paste your resume.' : ' Now paste your resume.');
        var form_ = document.querySelector('.tl-form');
        if (form_) form_.parentNode.insertBefore(note, form_);
      }).catch(function () {});
    }
  };

  /* ---------- keywords of a job description: the skills it names and the terms it repeats, and a skills line to copy ---------- */
  tools['job-description-keywords'] = function () {
    var out = $('tl-out'), detail = $('tl-detail'), pats = null;
    var F = form(function (v) {
      if (pats === null) { detail.innerHTML = ''; return idle(out, 'Keywords', 'Loading the skills list…'); }
      var jd = clean(v.jd), words = jd ? jd.split(/\s+/).length : 0;
      if (words < 30) { detail.innerHTML = ''; return idle(out, 'Keywords', words ? 'Paste the whole description: at least 30 words.' : 'Paste a job description to see the keywords it stresses.'); }
      var skills = T.findSkills(jd, pats), terms = T.keyTerms(jd, pats, 20);
      board(out, 'Keywords', skills.length + ' skills · ' + terms.length + ' terms', big(String(skills.length + terms.length), 'keywords') +
        sub(skills.length ? 'Named skills: ' + skills.slice(0, 6).join(', ') + (skills.length > 6 ? ' and ' + (skills.length - 6) + ' more.' : '.') : 'The posting names none of the tracked skills; its repeated terms are below.'));
      var pill = function (t) { return '<span class="pill ok">' + esc(t) + '</span>'; };
      detail.innerHTML =
        (skills.length ? '<div class="card"><p class="tl-t">Skills the posting names</p><div class="tl-pills">' + skills.map(pill).join('') + '</div></div>' : '') +
        (terms.length ? '<div class="card"><p class="tl-t">Terms the posting repeats</p><div class="tl-pills">' + terms.map(function (t) { return pill(t.term + ' ×' + t.n); }).join('') +
          '</div><p class="note">×3 means the posting uses the term three times. Use these words where they describe work you really did.</p></div>' : '') +
        (skills.length ? '<div class="card"><p class="tl-t">A skills line to copy</p><textarea id="tl-line" rows="2" readonly aria-label="Skills line">Skills: ' + esc(skills.join(', ')) + '</textarea>' +
          '<p><button class="btn sm" type="button" data-copy="tl-line">Copy the line</button> <span class="note">Delete the skills you do not have before you paste it.</span></p></div>' : '') +
        '<p><a class="btn ghost sm" href="' + H.base + '/tools/resume-match/">Check your resume against this posting</a></p>';
    });
    fetch(H.base + '/data/skills.json').then(function (res) { if (!res.ok) throw new Error('skills'); return res.json(); })
      .then(function (data) { pats = T.compilePats(data); F.draw(); })
      .catch(function () { pats = []; F.draw(); });
    var go = $('tl-run');
    if (go) go.addEventListener('click', function () { F.draw(); if (out.scrollIntoView) out.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    var slug = ((location.search + location.hash).match(/[?&#]job=([a-z0-9-]{3,160})/) || [])[1];         // ?job=<slug>: read the posting from its page on this site
    if (slug && window.fetch && window.DOMParser) {
      fetch(H.base + '/job/' + slug + '/').then(function (r) { return r.ok ? r.text() : ''; }).then(function (page) {
        if (!page) return;
        var doc = new DOMParser().parseFromString(page, 'text/html'), d = doc.querySelector('.prose.desc') || doc.querySelector('.prose');
        if (!d) return;
        var blocks = [].map.call(d.querySelectorAll('h2,h3,h4,p,li'), function (x) { return x.textContent.trim(); }).filter(Boolean);
        F.set('jd', blocks.length ? blocks.join('\n') : d.textContent.trim()); F.save(); F.draw();
      }).catch(function () {});
    }
  };

  /* ---------- cover letter ---------- */
  tools['cover-letter'] = function () {
    var paper = $('tl-paper'), count = $('tl-count'), go = $('tl-fill'), said = $('tl-fill-out'), box = $('tl-found'), pats = null;
    var F = form(function (v) {
      if (box && !clean(v.posting)) { box.hidden = true; box.innerHTML = ''; said.textContent = ''; }
      var text = T.coverLetter(v), n = T.wordCount(text), todo = (text.match(/\[[^\]]+\]/g) || []).length;
      paper.textContent = text;
      count.textContent = n + ' words' + (todo ? ' · ' + todo + ' blank' + (todo === 1 ? '' : 's') + ' in [brackets] still to fill' : n > 320 ? ' · long for a cover letter: shorten your answers' : ' · fits on one page');
    });
    // "Why this company" and the hiring manager's name belong to one employer (24 Dec 2026): the letter for the next job said "Why Harbor? I want
    // to help the SyBridge finance team". They are kept per company in this browser and come back with it; for a new company both are empty, and one
    // press takes the last reason over to be changed.
    var BY = KEY + '_by', whyBox = root.querySelector('[data-k="why"]'), offer = null;
    var forCompany = function (co) {
      var v = F.read(), was = clean(v.company), id = function (x) { return clean(x).toLowerCase(); };
      if (offer) { offer.remove(); offer = null; }
      if (!clean(co) || !was || id(co) === id(was)) return;
      var by = H.get(BY, {}); if (!by || typeof by !== 'object' || Array.isArray(by)) by = {};
      if (clean(v.why) || clean(v.manager)) by[id(was)] = { w: v.why, m: v.manager, t: Date.now() };
      Object.keys(by).sort(function (a, b) { return (by[b].t || 0) - (by[a].t || 0); }).slice(40).forEach(function (k) { delete by[k]; });
      H.set(BY, by);
      var own = Object.prototype.hasOwnProperty.call(by, id(co)) ? by[id(co)] : {}, last = clean(v.why);
      F.set('why', own.w || ''); F.set('manager', own.m || '');
      if (!last || own.w || !whyBox) return;
      offer = document.createElement('p'); offer.className = 'note';
      offer.innerHTML = 'Your reason for ' + esc(was) + ' stays with that letter. <button type="button" class="linkbtn">Use the same text here</button>';
      offer.querySelector('button').addEventListener('click', function () { F.set('why', v.why); F.draw(); F.save(); offer.remove(); offer = null; whyBox.focus(); });
      whyBox.parentNode.insertBefore(offer, whyBox.nextSibling);
    };
    F.wiped = function () { try { localStorage.removeItem(BY); } catch (e) {} if (offer) { offer.remove(); offer = null; } };
    var skillsNow = function () { return F.read().skills.split(',').map(clean).filter(Boolean); };
    var chips = function (names) {                        // only what the posting names; a skill goes into the letter when the person says it is theirs
      var have = skillsNow().map(function (x) { return x.toLowerCase(); });
      box.hidden = !names.length;
      box.innerHTML = names.length ? '<p class="tl-h">The posting names these skills. Tap the ones you really have to add them to the letter.</p><div class="tl-pills">' + names.slice(0, 14).map(function (x) {
        var on = have.indexOf(x.toLowerCase()) >= 0;
        return '<button type="button" class="pill tl-chip' + (on ? ' ok' : '') + '" data-skill="' + esc(x) + '" aria-pressed="' + on + '">' + (on ? '✓ ' : '+ ') + esc(x) + '</button>';
      }).join('') + '</div>' : '';
    };
    var read = function () {
      var text = F.read().posting, got = H.readPosting ? H.readPosting(text) : {}, done = [];
      if (got.company) forCompany(got.company);
      [['title', 'job title'], ['company', 'company']].forEach(function (x) { if (got[x[0]]) { F.set(x[0], got[x[0]]); done.push(x[1]); } });
      var names = T.findSkills(text, pats || []);
      chips(names);
      F.draw(); F.save();
      said.textContent = done.length ? 'Filled in: ' + done.join(' and ') + '. Check them against the posting.' : clean(text) ? 'No job title or company could be read. Type them in below.' : 'Paste the posting first.';
    };
    if (go) go.addEventListener('click', function () {
      if (pats) return read();
      said.textContent = 'Reading the posting…';
      fetch(H.base + '/data/skills.json').then(function (res) { if (!res.ok) throw new Error('skills'); return res.json(); })
        .then(function (data) { pats = T.compilePats(data); read(); }).catch(function () { pats = []; read(); });
    });
    if (box) box.addEventListener('click', function (ev) {
      var b = ev.target.closest ? ev.target.closest('[data-skill]') : null; if (!b) return;
      var x = b.getAttribute('data-skill'), list = skillsNow(), at = list.map(function (y) { return y.toLowerCase(); }).indexOf(x.toLowerCase());
      if (at >= 0) list.splice(at, 1); else list.push(x);
      F.set('skills', list.join(', ')); F.draw(); F.save();
      var on = at < 0; b.classList.toggle('ok', on); b.setAttribute('aria-pressed', String(on)); b.textContent = (on ? '✓ ' : '+ ') + x;
    });
    // ?job=<slug>: "Cover letter for this job" on a job page (25 Nov 2026). The posting is read from its page on this site: the title,
    // the company and the text go into the form, and the skills it names are offered as chips, as when a posting is pasted.
    var slug = ((location.search + location.hash).match(/[?&#]job=([a-z0-9-]{3,160})/) || [])[1];
    if (slug && window.fetch && window.DOMParser) {
      fetch(H.base + '/job/' + slug + '/').then(function (r) { return r.ok ? r.text() : ''; }).then(function (page) {
        if (!page) return;
        var doc = new DOMParser().parseFromString(page, 'text/html'), d = doc.querySelector('.prose.desc') || doc.querySelector('.prose');
        var title = ((doc.querySelector('h1') || {}).textContent || '').trim(), co = ((doc.querySelector('.jhead .js a') || {}).textContent || '').trim();
        var text = d ? ([].map.call(d.querySelectorAll('h2,h3,h4,p,li'), function (x) { return x.textContent.trim(); }).filter(Boolean).join('\n') || d.textContent.trim()) : '';
        if (text) F.set('posting', (title ? title + (co ? ' at ' + co : '') + '\n' : '') + text);
        if (title) F.set('title', title);
        if (co) { forCompany(co); F.set('company', co); }
        F.save(); F.draw();
        if (said) said.textContent = 'Filled in from the job page: ' + (title || 'the posting') + (co ? ' at ' + co : '') + '. Check the details, then add your own results.';
        var withSkills = function () { chips(T.findSkills(text, pats || [])); F.draw(); };
        if (pats) withSkills();
        else fetch(H.base + '/data/skills.json').then(function (res) { if (!res.ok) throw new Error('skills'); return res.json(); })
          .then(function (data) { pats = T.compilePats(data); withSkills(); }).catch(function () { pats = []; });
      }).catch(function () {});
    }
  };

  /* ---------- negotiation email ---------- */
  tools['negotiation-email'] = function () {
    var paper = $('tl-paper'), info = $('tl-count'), offerL = $('tl-offer-l'), dateL = $('tl-date-l');
    var EXTRA = [['x_signon', 'a sign-on bonus', 'counter'], ['x_once', 'a one-time bonus', 'raise'], ['x_equity', 'additional equity', 'counter raise'], ['x_pto', 'extra paid days off', 'counter raise'],
      ['x_remote', 'more remote days', 'counter raise'], ['x_review', 'an earlier salary review', 'counter raise'], ['x_start', 'a later start date', 'counter']];
    form(function (v) {
      var sc = v.scenario;
      each('[data-for]', function (el) { el.hidden = el.getAttribute('data-for').split(' ').indexOf(sc) < 0; });
      if (offerL) offerL.textContent = sc === 'raise' ? 'Your current salary' : 'Salary they offered';
      if (dateL) dateL.textContent = sc === 'time' ? 'Date you will answer by' : sc === 'raise' ? 'Talk before (optional)' : 'Date you will answer by (optional)';
      var f = { scenario: sc, tone: v.tone, name: v.name, to: v.to, company: v.company, title: v.title, cur: v.cur, offer: v.offer, target: v.target, reasons: sc === 'time' ? '' : v.reasons, deadline: v.deadline,
        extras: EXTRA.filter(function (x) { return v[x[0]] && x[2].split(' ').indexOf(sc) >= 0; }).map(function (x) { return x[1]; }) };
      var m = T.negotiationEmail(f), todo = (m.text.match(/\[[^\]]+\]/g) || []).length;
      paper.textContent = m.text;
      info.textContent = (sc !== 'time' && m.pct != null ? (m.gap >= 0 ? 'You are asking for ' + money(m.gap, v.cur, 0) + ' more (' + plain(m.pct, 1) + '%). ' : 'Your figure is below the current one. Check the two numbers. ') : '') +
        T.wordCount(m.body) + ' words' + (todo ? ' · ' + todo + ' blank' + (todo === 1 ? '' : 's') + ' in [brackets] still to fill' : '');
    });
  };

  /* ---------- job description checker ---------- */
  tools['job-description-checker'] = function () {
    var out = $('tl-out'), detail = $('tl-detail');
    var F = form(function (v) {
      var r = T.checkJD(v.text);
      if (r.error) { detail.innerHTML = ''; return idle(out, 'Job description score', clean(v.text) ? 'Paste the whole posting: ' + r.words + ' words is too little to check. At least 40 are needed.' : 'Paste a job description to see its score and what to fix.'); }
      board(out, 'Job description score', r.label, big(String(r.score), '/ 100') + meter(r.score) +
        sub(esc(fmt(r.words)) + ' words. ' + (r.fixes ? r.fixes + ' point' + (r.fixes === 1 ? '' : 's') + ' to fix or check, most important first.' : 'Nothing to fix. The list shows what was tested.')));
      detail.innerHTML = list(r.items);
    });
    var go = $('tl-run');
    if (go) go.addEventListener('click', function () { F.draw(); if (out.scrollIntoView) out.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  };

  /* ---------- JobPosting structured data ---------- */
  tools['jobposting-schema'] = function () {
    var out = $('tl-out'), checks = $('tl-detail'), code = $('tl-code'), TYPES = ['FULL_TIME', 'PART_TIME', 'CONTRACTOR', 'TEMPORARY', 'INTERN', 'VOLUNTEER', 'PER_DIEM', 'OTHER'];
    var d = new Date(), today = d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
    var posted = root.querySelector('[data-k="posted"]'); if (posted) posted.setAttribute('value', today);        // default: published today
    form(function (v) {
      var remote = v.loc === 'remote';
      each('[data-show]', function (el) { el.hidden = el.getAttribute('data-show') !== v.loc; });
      var r = T.jobPosting({ title: v.title, description: v.desc, datePosted: v.posted, validThrough: v.through, employmentType: TYPES.filter(function (t) { return v['et_' + t]; }),
        orgName: v.org, orgUrl: v.orgurl, orgLogo: v.logo, locType: v.loc, street: remote ? '' : v.street, city: remote ? '' : v.city, region: remote ? '' : v.region, postal: remote ? '' : v.postal,
        country: remote ? '' : v.country, remoteCountries: remote ? v.remote : '', salaryCurrency: v.scur, salaryMin: v.smin, salaryMax: v.smax, salaryUnit: v.sunit, identifier: v.ident, directApply: v.direct }, today);
      var e = r.errors.length, w = r.warnings.length;
      board(out, 'Markup check', r.valid ? (w ? 'Valid' : 'Complete') : 'Not valid yet',
        big(r.valid ? (w ? 'Valid' : 'Complete') : e + ' to fix', r.valid ? (w ? 'can be richer' : 'nothing missing') : 'required field' + (e === 1 ? '' : 's')) +
        sub(r.valid ? (w ? 'Every required field is present. ' + w + ' recommended field' + (w === 1 ? ' is' : 's are') + ' still empty: filling them gives Google more to show.' : 'All required and recommended fields are filled. Copy the code and paste it into the HTML of the job page.')
          : 'Google leaves a job out of the job search experience when a required field is missing. Fill in the fields listed below.') +
        kv([['Required missing', String(e)], ['Recommended missing', String(w)]]));
      var item = function (level) { return function (m) { var i = m.indexOf(': '), d = m.slice(i + 2); return { level: level, t: m.slice(0, i), d: d.charAt(0).toUpperCase() + d.slice(1) }; }; };   // "property: text"
      checks.innerHTML = e || w ? list(r.errors.map(item('fix')).concat(r.warnings.map(item('warn')))) : '';
      code.value = r.script;
    });
  };

  /* ---------- Boolean search ---------- */
  tools['boolean-search'] = function () {
    var q1 = $('tl-q1'), q2 = $('tl-q2'), q3 = $('tl-q3'), n1 = $('tl-n1'), n2 = $('tl-n2'), n3 = $('tl-n3');
    var show = function (el, text, hint) { el.textContent = text || hint; el.setAttribute('data-empty', text ? '0' : '1'); };
    var long = function (n) { return n + ' search word' + (n === 1 ? '' : 's') + (n > 32 ? '. Google ignores words after the 32nd, so shorten the lists.' : '.'); };
    form(function (v) {
      var r = T.booleanSearch(v), hint = 'Add a job title or a skill above to build the string.';
      show(q1, r.boolean, hint); show(q2, r.linkedin, hint); show(q3, r.github, r.empty ? hint : 'Add at least one skill: GitHub profiles rarely state a job title, so this string is built from skills.');
      n1.textContent = r.empty ? '' : r.length + ' characters. Operators are in capitals, phrases in quotes.';
      n2.textContent = r.empty ? '' : long(r.words);
      n3.textContent = r.github ? long(r.wordsGithub) : '';
    });
  };

  /* ---------- contractor rate ---------- */
  tools['contractor-rate'] = function () {
    var out = $('tl-out'), title = 'Rate you need to charge';
    form(function (v) {
      if (!clean(v.income)) return idle(out, title, 'Enter the yearly income you want to end up with, before tax.');
      var r = T.contractorRate(v), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: the income must be above zero, days off below 260, the billable share above 0% and hours per day 24 or fewer.');
      board(out, title, fmt(r.days, 1) + ' billable days a year',
        big(money(r.day, s, 0), 'per day') +
        sub('You need to invoice ' + esc(money(r.revenue, s, 0)) + ' a year over ' + esc(fmt(r.days, 1)) + ' billable days. ' +
          (r.upliftPct > 0.5 ? 'Per hour that is ' + esc(plain(r.upliftPct, 0)) + '% more than the ' + esc(money(r.salariedHour, s, 2)) + ' an hour that the same yearly income pays in a salaried job (2,080 paid hours a year). The difference covers your days off, unbilled time and costs, which an employer would otherwise carry.' : 'With no days off, no unbilled time and no extra costs entered, this equals the salaried hourly rate. Fill in those fields for a realistic figure.')) +
        kv([['Per hour', money(r.hour, s, 2)], ['Per day', money(r.day, s, 0)], ['Per month, average', money(r.month, s, 0)], ['Yearly invoices', money(r.revenue, s, 0)], ['Days worked', fmt(r.workDays, 1)], ['Days billed', fmt(r.days, 1)]]));
    });
  };

  /* ---------- salary checker ---------- */
  tools['salary-checker'] = function () {
    var out = $('tl-out'), D = null, failed = false;       // the figures are a data file (data/salary-groups.json), not part of the page: a phone reads the page first
    var text = function (k) { var el = root.querySelector('[data-k="' + k + '"]'), o = el && el.options[el.selectedIndex]; return o ? o.text : ''; };
    var F = form(function (v) {
      if (failed) return idle(out, 'Advertised salaries', 'Today’s figures could not be loaded. Check your connection and reload the page. The table further down shows the median for each category and level.');
      if (!D) return idle(out, 'Advertised salaries', 'Loading today’s figures…');
      var what = (v.lvl && v.lvl !== 'none' ? text('lvl') + ' ' : '') + (v.cat ? text('cat') + ' ' : '') + 'roles' + (v.lvl === 'none' ? ' with no level in the title' : '') + (v.skill ? ' that mention ' + v.skill : '');
      var g = T.salaryGroup(D, v.cat, v.lvl, v.skill), typed = T.payTyped(v.pay, g && g.hourly), pay = typed ? typed.year : NaN;
      var K = function (x) { return T.payOf(g, x); }, an = g && g.hourly ? ' an hour' : '';
      if (!g) {
        // a dead end said "remove the skill": the buttons do it, so the person is one tap from a figure
        var fixes = (v.skill ? '<button type="button" class="btn ghost" data-undo="skill">Remove the skill</button> ' : '') + (v.lvl ? '<button type="button" class="btn ghost" data-undo="lvl">Any level</button> ' : '') + (v.skill && v.cat ? '<button type="button" class="btn ghost" data-undo="cat">Any category</button>' : '');
        return board(out, 'Advertised salaries', '', '<p class="tl-big tl-dim">—</p>' + sub(esc('Fewer than ' + (D ? D.min : 20) + ' open postings with a published salary match ' + what + ', so no figure is shown.' + (fixes ? ' Try a wider group:' : ' Pick another category.')) + (fixes ? '<span class="tl-fixes">' + fixes + '</span>' : '')));
      }
      var lo = g.p10 - (g.p90 - g.p10) * 0.12, hi = g.p90 + (g.p90 - g.p10) * 0.12, at = function (x) { return hi > lo ? Math.max(0, Math.min(100, (x - lo) / (hi - lo) * 100)) : 50; };
      var bar = '<div class="tl-range" aria-hidden="true"><i style="left:' + plain(at(g.p25), 2) + '%;width:' + plain(at(g.p75) - at(g.p25), 2) + '%"></i><u style="left:' + plain(at(g.median), 2) + '%"></u>' +
        (pay >= 1000 ? '<b style="left:' + plain(at(pay), 2) + '%"><span>you</span></b>' : '') + '</div><div class="tl-scale" aria-hidden="true"><span>' + K(g.p10) + ' · lowest tenth</span><span>top tenth · ' + K(g.p90) + '</span></div>';
      var you = '', typo = pay > 0 && pay < 1000;                 // "150" was probably meant as 150,000
      if (typo) you = 'Enter the full yearly figure, for example 150,000 or 150k, or an hourly rate as “18 an hour”. ';
      else if (pay > 0) {
        var p = Math.round(T.percentile(D.q, g.vals, pay)), diff = pay - g.median;
        var say = function (x) { return g.hourly ? money(x / T.HOURS, '$', 2) + ' an hour' : money(x, '$', 0); };
        you = '<b>Your ' + esc(T.payMine(g, typed)) + '</b> is ' + (p <= 0 ? 'below every advertised midpoint in this group' : p >= 100 ? 'above every advertised midpoint in this group' : 'higher than about ' + p + '% of the advertised midpoints in this group') +
          (diff ? ', ' + esc(say(Math.abs(diff))) + ' (' + esc(plain(Math.abs(diff) / g.median * 100, 0)) + '%) ' + (diff > 0 ? 'above' : 'below') + ' the median. ' : ', exactly at the median. ');
      }
      board(out, 'Advertised salaries', fmt(g.n) + ' postings',
        big(K(g.median), g.hourly ? 'an hour, median' : 'median') + bar +
        sub(you + 'Sample: ' + esc(fmt(g.n)) + ' open ' + esc(what) + ', each with ' + esc(T.payStated(g)) + ', as of ' + esc(D.date) + '. The typical posting advertises ' + esc(K(g.low)) + ' to ' + esc(K(g.high)) + an + '.' + (pay > 0 ? '' : ' Enter your pay to see where it sits.')) +
        kv([['Lowest tenth, below', K(g.p10)], ['Middle half', K(g.p25) + ' – ' + K(g.p75)], ['Median', K(g.median)], ['Top tenth, above', K(g.p90)], ['Postings counted', fmt(g.n)]]));
    });
    out.addEventListener('click', function (e) {
      var b = e.target.closest && e.target.closest('[data-undo]'); if (!b) return;
      var el = root.querySelector('[data-k="' + b.getAttribute('data-undo') + '"]'); if (!el) return;
      el.selectedIndex = 0; el.dispatchEvent(new Event('change', { bubbles: true })); el.dispatchEvent(new Event('input', { bubbles: true }));
    });
    fetch(H.base + '/data/salary-groups.json').then(function (res) { if (!res.ok) throw new Error('salary-groups'); return res.json(); })
      .then(function (data) { D = data; F.draw(); })
      .catch(function () { failed = true; F.draw(); });
  };

  /* ================================================================ pages added 2026-11-13 ================================================================ */
  function localIso() { var d = new Date(); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  function fill(el, text, hint) { el.textContent = text || hint; el.setAttribute('data-empty', text ? '0' : '1'); }
  function blanks(text) { var n = (text.match(/\[[^\]]+\]/g) || []).length; return n ? ' · ' + n + ' blank' + (n === 1 ? '' : 's') + ' in [brackets] still to fill' : ''; }
  // a letter or an email on the sheet beside the form; `note` adds a line in front of the word count
  function letter(make, note, each_) {
    var paper = $('tl-paper'), info = $('tl-count');
    return form(function (v) {
      if (each_) each_(v);
      var m = make(v);
      paper.textContent = m.text;
      info.textContent = (note ? note(m, v) : '') + T.wordCount(m.body) + ' words' + blanks(m.text);
    });
  }

  /* ---------- thank-you email ---------- */
  tools['thank-you-email'] = function () { letter(T.thankYou); };

  /* ---------- answering an offer, telling a candidate no ---------- */
  tools['job-offer-response'] = function () {
    letter(T.offerResponse, null, function (v) { each('[data-mode]', function (el) { el.hidden = (' ' + el.getAttribute('data-mode') + ' ').indexOf(' ' + (v.mode || 'accept') + ' ') < 0; }); });
  };
  tools['candidate-rejection-email'] = function () { letter(T.rejection); };

  /* ---------- resignation letter ---------- */
  tools['resignation-letter'] = function () {
    var today = localIso(), date = root.querySelector('[data-k="date"]'), last = root.querySelector('[data-k="lastDay"]'), two = T.lastDay({ date: today, amount: 2, unit: 'weeks' });
    if (date) date.setAttribute('value', today);                        // the letter is dated today unless changed
    if (last && two) last.setAttribute('data-ex', two.last);            // the example leaves two weeks from today
    letter(T.resignation, function (m) {
      return m.days == null ? 'Check your contract for the notice period you owe. '
        : m.days < 0 ? 'The last working day is before the date of the letter. Check the two dates. '
        : 'From the date of the letter to your last day: ' + m.days + ' day' + (m.days === 1 ? '' : 's') + '. Check that this covers the notice period in your contract. ';
    }, function (v) { each('[data-if]', function (el) { el.hidden = !v[el.getAttribute('data-if')]; }); });
  };

  /* ---------- raise request email ---------- */
  tools['raise-request-email'] = function () {
    var out = $('tl-out'), title = 'The raise you are asking for';
    letter(T.raiseRequest, null, function (v) {
      var m = T.raiseRequest(v), s = v.cur, per = v.period === 'month' ? 'month' : 'year';
      if (m.diff == null) return idle(out, title, 'Enter your current pay and the pay you are asking for to see the difference in percent and per month.');
      if (m.diff <= 0) return idle(out, title, 'The pay you ask for is not above your current pay. Check the two numbers.');
      board(out, title, '+' + money(m.perYear, s, 0) + ' a year', big('+' + plain(m.pct, 1) + '%', 'more than now') +
        sub('From ' + esc(money(num(v.current), s, 0)) + ' to ' + esc(money(num(v.target), s, 0)) + ' a ' + per + ', before tax. The email states the same percent, so the reader does not have to work it out.') +
        kv([['More per month', '+' + cash(m.perMonth, s)], ['More per year', '+' + money(m.perYear, s, 0)], ['Pay now, per ' + per, money(num(v.current), s, 0)], ['Pay asked for, per ' + per, money(num(v.target), s, 0)]]));
    });
  };

  /* ---------- reference request email ---------- */
  tools['reference-request-email'] = function () { letter(T.referenceRequest); };

  /* ---------- LinkedIn headline and About ---------- */
  tools['linkedin-headline'] = function () {
    var hint = 'Enter your job title to build the headlines.';
    form(function (v) {
      var r = T.linkedin(v);
      [0, 1, 2].forEach(function (i) {
        var h = r.empty ? null : r.headlines[i], n = i + 1;
        $('tl-c' + n).hidden = !h && i > 0;
        $('tl-k' + n).textContent = 'Headline ' + n + (h ? ' · ' + h.kind.toLowerCase() : '');
        fill($('tl-q' + n), h ? h.text : '', hint);
        $('tl-n' + n).textContent = h ? h.length + ' of ' + T.HEADLINE_MAX + ' characters · ' + h.left + ' left' : '';
      });
      fill($('tl-q4'), r.empty ? '' : r.about, 'Your About paragraph appears here.');
      $('tl-n4').textContent = r.empty ? '' : fmt(r.aboutLength) + ' of ' + fmt(T.ABOUT_MAX) + ' characters · ' + T.wordCount(r.about) + ' words' + blanks(r.about);
    });
  };

  /* ---------- interview answer ---------- */
  tools['interview-answer-builder'] = function () {
    var paper = $('tl-paper'), info = $('tl-count'), out = $('tl-out'), detail = $('tl-detail'), title = 'Speaking time';
    form(function (v) {
      var r = T.star(v), q = clean(v.question);
      if (r.empty) {
        fill(paper, '', 'Fill in the four parts. Your answer appears here as you type.'); info.textContent = ''; detail.innerHTML = '';
        return idle(out, title, 'Describe the situation, the task, what you did and the result to see how long the answer takes to say.');
      }
      fill(paper, (q ? 'Question: ' + q + '\n\n' : '') + r.text);
      info.textContent = r.words + ' words · about ' + r.time + ' spoken at ' + T.WPM + ' words a minute';
      var at = Math.max(4, Math.min(96, r.seconds / 150 * 100));
      board(out, title, r.complete ? (r.fixes ? r.fixes + ' to fix or check' : 'All checks pass') : 'Not complete yet',
        big(r.time, 'said aloud') +
        '<div class="tl-range" aria-hidden="true"><i style="left:40%;width:20%"></i><b style="left:' + plain(at, 1) + '%"><span>this answer</span></b></div>' +
        '<div class="tl-scale" aria-hidden="true"><span>0 s</span><span>green: 60 to 90 s</span><span>2 min 30 s</span></div>' +
        sub(esc(r.words + ' words at ' + T.WPM + ' words a minute. ') + (r.fixes ? 'The list below shows what to fix or check, most important first.' : 'Every check passes.') + ' People speak at different speeds: say it aloud once with a timer.') +
        kv([['Situation', r.parts.situation + ' words'], ['Task', r.parts.task + ' words'], ['Action', r.parts.action + ' words'], ['Result', r.parts.result + ' words']]));
      detail.innerHTML = list(r.checks);
    });
  };

  /* ---------- resume bullet point ---------- */
  tools['resume-bullet-builder'] = function () {
    var out = $('tl-out'), detail = $('tl-detail'), verbs = $('tl-verbs'), title = 'Bullet point check', hint = 'Type a verb, what you did and the result to build the line.';
    if (verbs) verbs.textContent = T.STRONG.map(cap).join(', ') + '.';
    form(function (v) {
      var r = T.bullet(v);
      [0, 1, 2].forEach(function (i) {
        var x = r.variants[i], n = i + 1;
        $('tl-c' + n).hidden = !x && i > 0;
        $('tl-k' + n).textContent = 'Variant ' + n + (x ? ' · ' + x.kind.toLowerCase() : '');
        fill($('tl-q' + n), x ? x.text : '', hint);
        $('tl-n' + n).textContent = x ? x.length + ' characters · about ' + x.lines + ' line' + (x.lines === 1 ? '' : 's') + ' on the page' : '';
      });
      if (r.empty) { detail.innerHTML = ''; return idle(out, title, hint); }
      board(out, title, r.passed === r.of ? 'All checks pass' : (r.of - r.passed) + ' to fix', big(r.passed + ' of ' + r.of, 'checks passed') + meter(r.of ? r.passed / r.of * 100 : 0) +
        sub('The checks are run on the first variant: <b>' + esc(r.variants[0].text) + '</b>'));
      detail.innerHTML = list(r.checks);
    });
  };

  /* ---------- job search funnel ---------- */
  tools['job-search-calculator'] = function () {
    var out = $('tl-out'), title = 'Applications for one offer';
    form(function (v) {
      if (!clean(v.perWeek) && !clean(v.reply) && !clean(v.offer)) return idle(out, title, 'Enter how many applications you send a week and your own two rates.');
      var r = T.funnel(v);
      if (!r) return idle(out, title, 'Check the figures: applications a week and weeks must be above zero, and each rate a percent from 0 to 100 or a count such as “3 of 40”.');
      var n1 = function (x) { return fmt(x, x < 10 ? 1 : 0); }, pc = function (x) { return plain(x, 1) + '%'; }, right = fmt(r.applications, 1) + ' applications in ' + fmt(r.weeks, 1) + ' week' + (r.weeks === 1 ? '' : 's');
      var rough = [r.replyFrom, r.offerFrom].some(function (n) { return n != null && n < 20; }) ? ' A rate worked out from fewer than 20 applications or interviews is rough: update it as your search goes on.' : '';
      var rows = [['Applications sent', fmt(r.applications, 1)], ['Interviews expected', n1(r.interviews)], ['Offers expected', fmt(r.offers, r.offers < 10 ? 2 : 0)], ['Chance of at least one offer', plain(r.chance, 0) + '%'],
        ['Applications that lead to an interview', pc(r.replyPct)], ['Interviews that lead to an offer', pc(r.offerPct)]];
      if (r.perOffer == null) return board(out, title, right, '<p class="tl-big tl-dim">—</p>' +
        sub('One of your rates is 0%, so this arithmetic gives no offer however many applications you send. If your search has only just started, enter the rates again once you have had a few replies.') + kv(rows));
      board(out, title, right, big(fmt(r.perOffer, 0), 'applications') +
        sub('At your rates, one offer takes about ' + esc(fmt(r.perOffer, 0)) + ' applications: ' + esc(n1(r.perInterview)) + ' applications for each interview, and ' + esc(n1(100 / r.offerPct)) + ' interview' + (r.offerPct === 100 ? '' : 's') + ' for each offer. At ' +
          esc(fmt(r.perWeek, 1)) + ' a week that is about ' + esc(n1(r.weeksToOffer)) + ' week' + (r.weeksToOffer === 1 ? '' : 's') + ' of applying. These are averages from the numbers you typed. They are not statistics about the job market and not a promise.' + rough) +
        kv(rows));
    });
  };

  /* ---------- remote work savings ---------- */
  tools['remote-work-savings'] = function () {
    var out = $('tl-out'), title = 'Saved by working from home';
    form(function (v) {
      if (['minutes', 'cost', 'lunch', 'lunchHome', 'home'].every(function (k) { return !clean(v[k]); })) return idle(out, title, 'Enter your commute and what a day at the office costs you.');
      var r = T.remoteSavings(v), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: office days a week from 0 to 7, working weeks a year from 1 to 52, and a commute of at most 12 hours one way.');
      if (!r.days) return board(out, title, 'No change', '<p class="tl-big tl-dim">0</p>' + sub('The number of office days is the same before and after, so nothing changes. Lower “office days a week after the change”.'));
      var more = r.days < 0, flip = more ? -1 : 1, hours = r.hours * flip, cashNet = r.money * flip, gain = cashNet >= 0 !== more;       // gain: money stays in your pocket
      var signed = function (x) { return (x < 0 ? '−' : '') + money(Math.abs(x), s, 0); };
      board(out, more ? 'Cost of more office days' : title, fmt(Math.abs(r.days), 1) + (more ? ' more' : ' fewer') + ' office days a year',
        (cashNet ? big(money(Math.abs(cashNet), s, 0), gain ? 'saved a year' : 'more spent a year') : big(fmt(hours, 0), more ? 'more hours of travel a year' : 'hours of travel saved a year')) +
        sub('Going from ' + esc(fmt(r.daysNow, 1)) + ' to ' + esc(fmt(r.daysNew, 1)) + ' office days a week over ' + esc(fmt(r.weeks, 1)) + ' working weeks ' + (more ? 'adds ' : 'removes ') + '<b>' + esc(fmt(hours, 0)) + ' hours</b> of travel a year, which is ' +
          esc(fmt(hours / 40, 1)) + ' working weeks of 40 hours.' + (cashNet ? ' In money that is ' + esc(money(Math.abs(cashNet) / 12, s, 0)) + ' a month ' + (gain ? 'kept' : 'spent') + '.' : '') +
          (r.timeValue != null ? ' At the hourly figure you entered, the travel time alone is worth ' + esc(money(Math.abs(r.timeValue), s, 0)) + ' a year.' : '') + ' Every figure here is your own; nothing is assumed about prices or taxes.') +
        kv([[more ? 'Extra travel time a year' : 'Travel time saved a year', fmt(hours, 0) + ' h'], [more ? 'Extra travel cost' : 'Travel cost saved', signed(r.travel * flip)],
          [more ? 'Extra lunch and coffee' : 'Lunch and coffee saved', signed(r.food * flip)], r.homeCost ? [more ? 'Saved at home' : 'Extra cost at home', signed(r.homeCost * flip)] : null,
          [gain ? 'Money kept a year' : 'Extra cost a year', money(Math.abs(cashNet), s, 0)], [gain ? 'Money kept a month' : 'Extra cost a month', money(Math.abs(cashNet) / 12, s, 0)],
          r.timeValue != null ? ['Travel time in money', money(Math.abs(r.timeValue), s, 0)] : null]));
    });
  };

  /* ---------- 401(k) match ---------- */
  tools['401k-match'] = function () {
    var out = $('tl-out'), title = 'Your 401(k) match';
    form(function (v) {
      if (!clean(v.salary)) return idle(out, title, 'Enter your yearly salary, the share of it you put in and the match your employer offers.');
      var r = T.match401k(v), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: a salary above zero, your share and the cap from 0 to 100 percent, and a match rate from 0 to 300 percent.');
      if (!r.full) return board(out, title, 'No match', '<p class="tl-big tl-dim">0</p>' + sub('With a match rate or a cap of zero the employer adds nothing to your contribution.'));
      var say = function (x) { return esc(money(x, s, 0)); };
      board(out, title, r.reachesFull ? 'You get the full match' : 'You leave match money unclaimed',
        big(money(r.employer, s, 0), 'from your employer a year') +
        sub('Putting in <b>' + esc(fmt(r.mine, 1)) + '%</b> of ' + say(r.salary) + ' is ' + say(r.yours) + ' a year. The employer adds ' + esc(fmt(r.rate, 1)) + '% of it up to ' + esc(fmt(r.cap, 1)) + '% of your pay, which is ' + say(r.employer) + '. ' +
          (r.reachesFull ? 'That is the largest match on offer.' : 'Raise your share to <b>' + esc(fmt(r.cap, 1)) + '%</b> (' + say(r.fullYours) + ' a year) and the employer adds ' + say(r.full) + ', which is ' + say(r.missed) + ' more than now.') +
          ' Whether the employer’s part is yours at once or only after some years of service depends on the plan: ask for the vesting schedule.') +
        kv([['You put in a year', money(r.yours, s, 0)], ['Employer adds a year', money(r.employer, s, 0)], ['Total into the account a year', money(r.total, s, 0)],
          ['Total as a share of your pay', fmt(r.totalPct, 1) + '%'], ['Largest match on offer', money(r.full, s, 0)],
          r.reachesFull ? null : ['Left unclaimed a year', money(r.missed, s, 0)], r.perDollar ? ['Employer money per dollar you put in', money(r.perDollar, s, 2)] : null]));
    });
  };

  /* ---------- last working day ---------- */
  tools['last-working-day'] = function () {
    var out = $('tl-out'), title = 'Your last working day', date = root.querySelector('[data-k="date"]');
    if (date) date.setAttribute('value', localIso());                   // notice is given today unless changed
    var short = function (s) { var p = T.longDate(s).split(' '); return p[0].slice(0, 3) + ' ' + p.slice(1).join(' '); };
    form(function (v) {
      if (!clean(v.amount)) return idle(out, title, 'Enter the length of your notice period.');
      var r = T.lastDay(v);
      if (!r) return idle(out, title, 'Check the two fields: a real date, and a notice period from 0 up to 10 years.');
      var one = r.count === 1, period = plain(r.count, 2) + ' ' + ({ weeks: one ? 'week' : 'weeks', workdays: one ? 'working day' : 'working days', months: one ? 'month' : 'months', days: one ? 'calendar day' : 'calendar days' })[r.unit];
      board(out, title, r.count ? period + ' of notice' : 'No notice period', big(short(r.last), T.dayName(r.last)) +
        sub('Notice given on ' + esc(T.longDate(r.date, true)) + '. ' + (r.count ? 'The notice period of ' + esc(period) + ' starts ' + (r.from === 'same' ? 'that day' : 'the next day') + ' and ends on ' + esc(T.longDate(r.end, true)) + '.' : 'With no notice period, the job ends that day.') +
          (r.endsOnWeekend ? ' That is a ' + esc(T.dayName(r.end)) + ', so the last Monday-to-Friday on or before it is ' + esc(T.longDate(r.last, true)) + '.' : '') +
          (r.count && !r.workDays ? ' No working day falls inside this notice period.' : '') +
          (r.givenOnWeekend ? ' The day you picked for giving notice is a ' + esc(T.dayName(r.date)) + '; an employer may count it from the next working day.' : '') +
          ' <b>Public holidays are not known to this page.</b> If one falls on that day or inside the period, or if your contract counts notice differently, the date changes: your contract decides.') +
        kv([['Notice ends', short(r.end)], ['Last working day', short(r.last)], ['Working days left', fmt(r.workDays) + ' (Mon to Fri)'], ['Calendar days', fmt(r.calendarDays)]]));
    });
  };

  /* ---------- cost per hire ---------- */
  tools['cost-of-vacancy'] = function () {
    var out = $('tl-out'), title = 'Cost of the vacancy';
    form(function (v) {
      var r = T.costOfVacancy(v), s = v.cur;
      if (!r) return idle(out, title, 'Enter your yearly revenue and headcount, or the yearly pay of the role.');
      board(out, title, (r.method === 'revenue' ? 'From revenue per employee' : 'From the role’s pay × ' + fmt(r.mult, 2)), big(money(r.perDay, s, 0), 'per working day') +
        sub(r.workDays > 0 ? 'Open for ' + esc(fmt(pos(v.days), 0)) + ' days, about ' + esc(fmt(r.workDays, 0)) + ' working days: <b>' + esc(money(r.total, s, 0)) + '</b>' + (r.extra ? ', of which ' + esc(money(r.extra, s, 0)) + ' paid for cover' : '') + '.'
          : 'Enter how many days the role has been open to see the total.') +
        kv([['Each week open', money(r.perWeek, s, 0)], ['Working days a year used', fmt(r.wd, 0)], r.workDays > 0 ? ['Value lost while open', money(r.lost, s, 0)] : null]));
    });
  };
  tools['cost-per-hire'] = function () {
    var out = $('tl-out'), table = $('tl-table'), title = 'Cost per hire';
    form(function (v) {
      var r = T.costPerHire(v), s = v.cur;
      if (!r) { table.innerHTML = ''; return idle(out, title, 'Enter what the hiring cost and how many people were hired.'); }
      var gap = r.unpriced ? ' Hours entered without an hourly cost are not counted: add what an hour of that person’s time costs.' : '';
      if (r.perHire == null) board(out, title, 'Total ' + money(r.total, s, 0), '<p class="tl-big tl-dim">—</p>' + sub('Enter the number of people hired (1 or more) to divide the total of ' + esc(money(r.total, s, 0)) + '.' + gap));
      else board(out, title, fmt(r.hires, 1) + (r.hires === 1 ? ' hire' : ' hires'), big(money(r.perHire, s, 0), 'per hire') +
        sub('Total cost ' + esc(money(r.total, s, 0)) + ' ÷ ' + esc(fmt(r.hires, 1)) + (r.hires === 1 ? ' hire' : ' hires') + '. The largest part is <b>' + esc(r.top.name.toLowerCase()) + '</b>: ' + esc(plain(r.top.share, 0)) + '% of the total.' + gap) +
        kv([['Total cost', money(r.total, s, 0)], ['Paid to others', money(r.outside, s, 0) + ' · ' + plain(r.outside / r.total * 100, 0) + '%'], ['Your staff’s time', money(r.time, s, 0) + ' · ' + plain(r.time / r.total * 100, 0) + '%'],
          r.hours ? ['Staff hours per hire', fmt(r.hoursPerHire, 1)] : null]));
      table.innerHTML = '<div class="tablewrap"><table><tr><th>Part of the cost</th><th>Amount</th><th>Share</th><th>Per hire</th></tr>' + r.parts.map(function (p) {
        return '<tr><td>' + esc(p.name) + '</td><td class="num">' + esc(money(p.amount, s, 0)) + '</td><td class="num">' + esc(plain(p.share, 1)) + '%</td><td class="num">' + (p.perHire == null ? '—' : esc(money(p.perHire, s, 0))) + '</td></tr>';
      }).join('') + '<tr class="tl-total"><td>Total</td><td class="num">' + esc(money(r.total, s, 0)) + '</td><td class="num">100%</td><td class="num">' + (r.perHire == null ? '—' : esc(money(r.perHire, s, 0))) + '</td></tr></table></div>';
    });
  };

  /* ---------- interview scorecard ---------- */
  tools['interview-scorecard'] = function () {
    var out = $('tl-out'), table = $('tl-table'), sheet = $('tl-sheet'), text = $('tl-text'), IDS = ['a', 'b', 'c'], N = 6, title = 'Weighted score';
    var two = function (x) { return roundTo(x, 2).toFixed(2); };          // scores always with two decimals, so 4.05 and 4.00 line up
    form(function (v) {
      var crit = [], i;
      for (i = 1; i <= N; i++) crit.push({ name: v['c' + i], weight: v['w' + i] });
      var r = T.scorecard({ role: v.role, max: v.max, criteria: crit, candidates: IDS.map(function (p) { var x = []; for (var k = 1; k <= N; k++) x.push(v[p + '_r' + k]); return { name: v[p + '_name'], ratings: x }; }) });
      for (i = 1; i <= N; i++) IDS.forEach(function (p) {                // each rating box carries the name of its criterion; a box without one is hidden
        var lab = root.querySelector('label[for="tl-' + p + '_r' + i + '"]'), c = r.criteria.filter(function (x) { return x.i === i - 1; })[0];
        if (!lab) return;
        lab.parentNode.hidden = !c || !(c.weight > 0);
        if (c) lab.textContent = c.name + ', 1 to ' + r.max;
      });
      var notes = [];
      if (r.equal) notes.push('No weights are typed, so every criterion counts the same.');
      else if (r.criteria.length && !r.sum100) notes.push('The weights add up to ' + plain(r.total, 2) + ', not 100, so each one counts as its share of that total.');
      if (r.unweighted.length) notes.push(andList(r.unweighted) + (r.unweighted.length === 1 ? ' has' : ' have') + ' no weight and ' + (r.unweighted.length === 1 ? 'is' : 'are') + ' not counted.');
      if (r.criteria.length && r.criteria.length < 4) notes.push('This page suggests four to six criteria; you have ' + r.criteria.length + '.');
      if (!r.criteria.length) {
        sheet.innerHTML = '<p class="note">Name the criteria above to build the scorecard.</p>'; text.textContent = ''; table.innerHTML = '';
        return idle(out, title, 'Name four to six criteria, give each a weight, then rate each candidate.');
      }
      var scale = []; for (i = 1; i <= r.max; i++) scale.push(i);
      sheet.innerHTML = '<p class="tl-t">Interview scorecard' + (r.role ? ': ' + esc(r.role) : '') + '</p><p class="tl-fill">Candidate ______________________ &nbsp; Interviewer ______________________ &nbsp; Date ______________</p>' +
        '<div class="tablewrap"><table><tr><th>Criterion</th><th>Weight</th><th>Rating: circle one</th><th>What you saw or heard</th></tr>' +
        r.criteria.map(function (c) { return '<tr><td>' + esc(c.name) + '</td><td class="num">' + esc(plain(c.share, 1)) + '%</td><td class="num">' + scale.join(' &nbsp; ') + '</td><td class="tl-wide"></td></tr>'; }).join('') +
        '</table></div><p class="note">' + esc(cap(r.legend)) + '. Weighted score = sum of (rating × weight) ÷ sum of weights = ______ out of ' + r.max + '.</p>';
      text.textContent = r.text;
      var rated = r.candidates.filter(function (c) { return c.score != null; }), bad = r.candidates.reduce(function (n, c) { return n + c.bad; }, 0);
      if (bad) notes.push(bad + ' rating' + (bad === 1 ? '' : 's') + ' outside 1 to ' + r.max + (bad === 1 ? ' was' : ' were') + ' left out.');
      if (!rated.length) { table.innerHTML = ''; return board(out, title, '', '<p class="tl-big tl-dim">—</p>' + sub('Rate a candidate on each criterion, from 1 to ' + r.max + ', to see the weighted score. ' + esc(notes.join(' ')))); }
      var best = r.best >= 0 ? r.candidates[r.best] : null, top = best || rated[0], open = rated.filter(function (c) { return !c.complete; });
      board(out, title, best ? (r.tie ? 'A tie at the top' : best.name) : 'Ratings not complete', big(two(top.score), 'out of ' + r.max) +
        sub((best ? (r.tie ? 'The top candidates have the same weighted score of ' + esc(two(best.score)) + '.' : '<b>' + esc(best.name) + '</b> has the highest weighted score: ' + esc(two(best.score)) + ' out of ' + r.max + ', which is ' + esc(plain(best.pct, 0)) + '% of the maximum.')
          : esc(top.name) + ' so far: ' + esc(two(top.score)) + ' from ' + top.rated + ' of ' + top.of + ' criteria.') +
          (open.length ? ' Not fully rated yet: ' + esc(open.map(function (c) { return c.name + ' (' + c.rated + ' of ' + c.of + ')'; }).join(', ')) + '.' : '') + ' ' + esc(notes.join(' ')) +
          ' The score puts your ratings in order; the decision stays with the people who did the interviews.') +
        kv(rated.map(function (c) { return [c.name, two(c.score) + (c.complete ? '' : ' so far')]; })));
      table.innerHTML = '<div class="tablewrap"><table><tr><th>Criterion</th><th>Weight</th>' + r.candidates.map(function (c) { return '<th>' + esc(c.name) + '</th>'; }).join('') + '</tr>' +
        r.criteria.map(function (c, k) {
          return '<tr><td>' + esc(c.name) + '</td><td class="num">' + esc(plain(c.share, 1)) + '%</td>' + r.candidates.map(function (cd) { var x = cd.rows[k]; return '<td class="num">' + (x ? esc(plain(x.rating, 1)) : '—') + '</td>'; }).join('') + '</tr>';
        }).join('') +
        '<tr class="tl-total"><td>Weighted score</td><td class="num">100%</td>' + r.candidates.map(function (cd, k) { return '<td class="num' + (k === r.best && !r.tie ? ' tl-best' : '') + '">' + (cd.score == null ? '—' : esc(two(cd.score))) + '</td>'; }).join('') + '</tr></table></div>';
    });
  };

  /* ---------- resume review ---------- */
  tools['resume-review'] = function () {
    var out = $('tl-out'), detail = $('tl-detail'), title = 'Resume review';
    var F = form(function (v) {
      var r = T.resumeReview(v.text);
      if (r.error) { detail.innerHTML = ''; return idle(out, title, clean(v.text) ? 'Paste the whole resume: ' + r.words + ' words is too little to review. At least 80 are needed.' : 'Paste the text of your resume to see its score and what to fix.'); }
      var pts = function (c) { return plain(c.points, 1) + ' of ' + plain(c.max, 1); };
      board(out, title, fmt(r.words) + ' words · ' + r.pages, big(plain(r.score, 1), '/ 10') + meter(r.score * 10) +
        sub('<b>' + esc(r.verdict) + '.</b> The score is the sum of the six checks below. It rates how the page reads on a first skim; it cannot tell whether the content is true, how the layout looks or how well you fit a particular job.') +
        kv(r.checks.map(function (c) { return [c.name, pts(c)]; })));
      var ats = T.atsCheck(v.text);
      detail.innerHTML = '<p class="tl-t">Can a hiring system read it? ' + ats.passed + ' of ' + ats.total + ' checks passed</p>' + list(ats.items) +
        '<p class="note">Each hiring system reads files its own way, so this is a check of the common causes of trouble and no guarantee. To test a PDF, open it, select all the text, copy it and paste it here: that shows the order the words really come out in.</p>' +
        '<p class="tl-t">Strengths</p>' + (r.strengths.length ? list(r.strengths.map(function (x) { return { level: 'ok', t: x.name + ': ' + x.t, d: x.d }; })) : '<p class="note">No check has full points yet.</p>') +
        '<p class="tl-t">Weaknesses</p>' + (r.weaknesses.length ? list(r.weaknesses.map(function (c) { return { level: 'warn', t: c.name + ': ' + c.t, d: 'Points: ' + pts(c) + '.' }; })) : '<p class="note">Every check has full points.</p>') +
        '<p class="tl-t">What to fix, starting with what costs the most points</p>' + (r.fixes.length ? list(r.fixes.map(function (x) { return { level: 'fix', t: x.t, d: x.d, q: x.q }; })) : '<p class="note">Nothing on our list. Read the first lines of the page once more: that is the part that gets read.</p>');
    });
    var go = $('tl-run');
    if (go) go.addEventListener('click', function () { F.draw(); if (out.scrollIntoView) out.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  };

  /* ---------- LinkedIn profile review ---------- */
  tools['linkedin-review'] = function () {
    var out = $('tl-out'), detail = $('tl-detail'), title = 'Profile review';
    var F = form(function (v) {
      var r = T.linkedinReview(v);
      if (r.empty) { detail.innerHTML = ''; return idle(out, title, 'Paste your headline and your About text to see what to fix.'); }
      board(out, title, r.fixes ? 'Fixes first' : 'Nothing to fix', big(String(r.fixes), r.fixes === 1 ? 'thing to fix' : 'things to fix') +
        sub((r.fixes ? 'The list below starts with what to fix and quotes the part of your text each point is about.' : 'None of the checks found a problem. The list shows what was tested.') + (r.notes ? ' ' + r.notes + ' smaller note' + (r.notes === 1 ? '' : 's') + ' follow.' : '')) +
        kv([['Headline', r.headline + ' / ' + T.HEADLINE_MAX], ['About', fmt(r.about) + ' / ' + fmt(T.ABOUT_MAX)], ['To fix', String(r.fixes)], ['Notes', String(r.notes)]]));
      detail.innerHTML = (r.opening ? '<div class="card"><p class="tl-t">The first ' + T.OPENING + ' characters of your About text: the part read before “see more”</p><blockquote class="tl-quote">' + esc(r.opening) + (r.more ? '…' : '') + '</blockquote></div>' : '') + list(r.items);
    });
    var go = $('tl-run');
    if (go) go.addEventListener('click', function () { F.draw(); if (out.scrollIntoView) out.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  };

  /* ---------- offer check ---------- */
  tools['offer-check'] = function () {
    var out = $('tl-out'), title = 'Your offer against advertised pay', D;
    try { D = JSON.parse($('tl-data').textContent); } catch (e) { D = null; }
    var label = function (k, val) { var el = root.querySelector('[data-k="' + k + '"]'), o = el ? Array.prototype.filter.call(el.options, function (x) { return x.value === val; })[0] : null; return o ? o.text : ''; };
    var what = function (cat, lvl) { return (lvl && lvl !== 'none' ? label('lvl', lvl) + ' ' : '') + (cat ? label('cat', cat) + ' ' : '') + 'roles' + (lvl === 'none' ? ' with no level in the title' : ''); };
    form(function (v) {
      if (!clean(v.pay)) return idle(out, title, 'Enter the pay you were offered, by the year or by the hour, in US dollars.');
      var r = T.offerCheck(D, v.pay, v.cat, v.lvl);
      if (!r) return idle(out, title, 'Enter the offer as a number, for example 150,000, 150k or 18 an hour.');
      if (r.pay < 1000) return idle(out, title, 'Enter the full yearly figure, for example 150,000 or 150k, or an hourly rate as “18 an hour”.');
      if (!r.group) return idle(out, title, 'There are not enough open postings with a published salary to compare with today.');
      var g = r.group, an = g.hourly ? ' an hour' : '', K = function (x) { return T.payOf(g, x); }, mine = T.payMine(g, { year: r.pay, hour: r.hour }), lo = g.p10 - (g.p90 - g.p10) * 0.12, hi = g.p90 + (g.p90 - g.p10) * 0.12, at = function (x) { return hi > lo ? Math.max(0, Math.min(100, (x - lo) / (hi - lo) * 100)) : 50; };
      var bar = '<div class="tl-range" aria-hidden="true"><i style="left:' + plain(at(g.p25), 2) + '%;width:' + plain(at(g.p75) - at(g.p25), 2) + '%"></i><u style="left:' + plain(at(g.median), 2) + '%"></u>' +
        '<b style="left:' + plain(Math.max(4, Math.min(96, at(r.pay))), 2) + '%"><span>offer</span></b></div><div class="tl-scale" aria-hidden="true"><span>' + K(g.p10) + ' · lowest tenth</span><span>top tenth · ' + K(g.p90) + '</span></div>';
      var zone = r.zone === 'low' ? 'below the lower quarter: three out of four advertised ranges have a higher midpoint' : r.zone === 'high' ? 'above the upper quarter: three out of four advertised ranges have a lower midpoint' : 'in the middle half of the advertised ranges';
      var wide = r.wider ? ' Fewer than ' + (D.min || 20) + ' open postings with a published salary match ' + esc(what(v.cat, v.lvl)) + ', so the offer is compared with the wider group: ' + esc(what(r.cat, r.lvl)) + '.' +
        ' That group mixes ' + (r.mixesLevels && r.mixesCategories ? 'every category and level' : r.mixesLevels ? 'all levels' : 'every category') + ', so read the result as a rough guide.' +
        (r.also ? ' For comparison, ' + esc(what(r.also.cat, r.also.lvl)) + ' at every level have a median of ' + T.payOf(r.also.group, r.also.group.median) + (r.also.group.hourly ? ' an hour' : '') + ' from ' + esc(fmt(r.also.group.n)) + ' postings, senior roles included.' : '') : '';
      board(out, title, fmt(g.n) + ' postings', big((r.diff >= 0 ? '+' : '−') + plain(Math.abs(r.diff), 0) + '%', 'against the median of ' + K(g.median) + an) + bar +
        sub('<b>' + esc(r.verdict) + '.</b> ' + esc(mine) + ' is ' + zone + '.' + wide + ' Compared with ' + esc(fmt(g.n)) + ' open ' + esc(what(r.cat, r.lvl)) + ', each with ' + esc(T.payStated(g)) + ', as of ' + esc(D.date) +
          '. These are advertised ranges, not what people were paid, and bonus and equity are not in them.') +
        kv([['Lower quarter, below', K(g.p25)], ['Median', K(g.median)], ['Upper quarter, above', K(g.p75)], ['Your offer', mine], ['Postings counted', fmt(g.n)]]));
    });
  };

  /* ================================================================ pages added 2026-11-17: eleven more tools ================================================================ */
  // A part of the form that belongs to one choice: <div data-on="who:close distant"> is shown while the field "who" is "close" or "distant".
  function showFor(v) { each('[data-on]', function (el) { var a = el.getAttribute('data-on').split(':'); el.hidden = (' ' + a[1] + ' ').indexOf(' ' + v[a[0]] + ' ') < 0; }); }

  /* ---------- follow-up email, the email that carries a resume, referral request, letter of recommendation ---------- */
  tools['follow-up-email'] = function () { letter(T.followUp, function (m) { return m.tip + ' '; }, showFor); };
  tools['application-email'] = function () { letter(T.applicationEmail, function (m) { return 'Before you send it, attach your resume as a PDF named ' + m.file + '. '; }, showFor); };
  tools['referral-request'] = function () { letter(T.referralRequest, function (m) { return m.channel === 'linkedin' ? fmt(m.length) + ' characters · ' : ''; }, showFor); };
  tools['recommendation-letter'] = function () {
    var date = root.querySelector('[data-k="date"]');
    if (date) date.setAttribute('value', localIso());                   // the letter is dated today unless changed
    letter(T.recommendation, null, showFor);
  };

  /* ---------- LinkedIn connection note ---------- */
  tools['linkedin-connection-message'] = function () {
    var out = $('tl-out'), title = 'Characters used', hint = 'Fill in the form to build the note.';
    form(function (v) {
      showFor(v);
      var r = T.connectionNote(v);
      [0, 1].forEach(function (i) {
        var x = r.empty ? null : r.notes[i], n = i + 1;
        $('tl-k' + n).textContent = 'Note ' + n + (x ? ' · ' + x.kind.toLowerCase() : '');
        fill($('tl-q' + n), x ? x.text : '', hint);
        $('tl-n' + n).textContent = x ? x.length + ' of ' + r.max + ' characters · ' + x.left + ' left' + (x.dropped.length ? ' · left out to fit: ' + x.dropped.join(', ') : '') + blanks(x.text) : '';
      });
      if (r.empty) return idle(out, title, 'Say who you are writing to and what you do to see the note and how much of the limit it uses.');
      var x = r.notes[0];
      board(out, title, 'Limit: ' + r.max + ' characters', big(String(x.length), 'of ' + r.max + ' characters in note 1') + meter(x.length / r.max * 100) +
        sub(esc(x.left + ' left. ') + (x.dropped.length ? 'To stay inside the limit, note 1 leaves out ' + esc(x.dropped.join(' and ')) + '. ' : 'Everything you typed fits. ') +
          (r.max === T.NOTE_MAX ? (x.short ? 'It would also fit the ' + T.NOTE_SHORT + ' characters that some free accounts get.' : 'Some free accounts get only ' + T.NOTE_SHORT + ' characters: if LinkedIn cuts your note, switch the limit above to ' + T.NOTE_SHORT + '.')
            : 'Written for the shorter limit of ' + T.NOTE_SHORT + ' characters.')));
    });
  };

  /* ---------- professional bio ---------- */
  tools['professional-bio'] = function () {
    var hint = 'Enter your name and your job title to build the bio.';
    form(function (v) {
      showFor(v);
      var r = T.bio(v);
      [['One line', r.one], ['Short, about 50 words', r.short], ['Long, about 100 words', r.long]].forEach(function (x, i) {
        var n = i + 1;
        $('tl-k' + n).textContent = x[0];
        fill($('tl-q' + n), r.empty ? '' : x[1].text, hint);
        $('tl-n' + n).textContent = r.empty ? '' : x[1].words + ' words · ' + fmt(x[1].length) + ' characters' + blanks(x[1].text);
      });
    });
  };

  /* ---------- LinkedIn About section ---------- */
  tools['linkedin-summary'] = function () {
    var paper = $('tl-paper'), info = $('tl-count'), out = $('tl-out'), title = 'Characters used';
    form(function (v) {
      var r = T.linkedinAbout(v);
      if (r.empty) {
        fill(paper, '', 'Answer the questions. Your About section appears here as you type.'); info.textContent = '';
        return idle(out, title, 'Answer the questions to see the text and how much of LinkedIn’s ' + fmt(T.ABOUT_MAX) + ' characters it uses.');
      }
      fill(paper, r.text);
      info.textContent = fmt(r.length) + ' of ' + fmt(T.ABOUT_MAX) + ' characters · ' + r.words + ' words' + blanks(r.text);
      board(out, title, fmt(r.left) + ' left', big(fmt(r.length), 'of ' + fmt(T.ABOUT_MAX) + ' characters') + meter(r.length / T.ABOUT_MAX * 100) +
        sub((r.cut ? 'The text ran over the limit and was cut at the end of a sentence: shorten your answers. ' : r.dropped ? 'To stay inside the limit, ' + r.dropped + ' of your results ' + (r.dropped === 1 ? 'was' : 'were') + ' left out. ' : '') +
          'A reader sees only the opening before pressing “see more”, about the first ' + T.OPENING + ' characters, so these lines carry the most weight:') +
        '<blockquote class="tl-quote">' + esc(r.opening) + (r.length > T.OPENING ? '…' : '') + '</blockquote>');
    });
  };

  /* ---------- elevator pitch ---------- */
  tools['elevator-pitch'] = function () {
    var paper = $('tl-paper'), info = $('tl-count'), out = $('tl-out'), detail = $('tl-detail'), title = 'Speaking time';
    form(function (v) {
      showFor(v);
      var r = T.pitch(v);
      if (r.empty) {
        fill(paper, '', 'Fill in the form. Your pitch appears here as you type.'); info.textContent = ''; detail.innerHTML = '';
        return idle(out, title, 'Say what you do, what you do best and one result to see how long the pitch takes to say.');
      }
      fill(paper, r.text);
      info.textContent = r.words + ' words · about ' + r.time + ' spoken at ' + T.PITCH_WPM + ' words a minute' + blanks(r.text);
      var at = Math.max(4, Math.min(96, r.seconds / 60 * 100));
      board(out, title, r.fixes ? r.fixes + ' to fix or check' : 'All checks pass', big(r.time, 'said aloud') +
        '<div class="tl-range" aria-hidden="true"><i style="left:41.67%;width:16.67%"></i><b style="left:' + plain(at, 1) + '%"><span>this pitch</span></b></div>' +
        '<div class="tl-scale" aria-hidden="true"><span>0 s</span><span>green: 25 to 35 s</span><span>1 min</span></div>' +
        sub(esc(r.words + ' words at ' + T.PITCH_WPM + ' words a minute. A 30-second pitch is about ' + T.PITCH_WORDS + ' words. ') + 'People speak at different speeds: say it aloud once with a timer.'));
      detail.innerHTML = list(r.checks);
    });
  };

  /* ---------- resume summary ---------- */
  tools['resume-summary'] = function () {
    var hint = 'Enter the job title, your skills and one result to build the summary.';
    form(function (v) {
      showFor(v);
      var r = T.resumeSummary(v);
      [0, 1].forEach(function (i) {
        var x = r.empty ? null : r.variants[i], n = i + 1;
        $('tl-c' + n).hidden = !x && i > 0;
        $('tl-k' + n).textContent = 'Summary ' + n + (x ? ' · ' + x.kind.toLowerCase() : '');
        fill($('tl-q' + n), x ? x.text : '', hint);
        $('tl-n' + n).textContent = x ? x.words + ' words · about ' + x.lines + ' line' + (x.lines === 1 ? '' : 's') + ' on the page' + (!r.result ? ' · add one result' : r.figure ? '' : ' · add a number to the result') + blanks(x.text) : '';
      });
    });
  };

  /* ---------- skills to put on a resume, by job title: today's counts from /data/role-skills.json ---------- */
  tools['resume-skills'] = function () {
    var out = $('tl-out'), detail = $('tl-detail'), title = 'Skills employers name', D = null, failed = false, cur = null, picks = {}, last = '';
    var drawLine = function () {
      var box = $('tl-line'), note = $('tl-line-n');
      if (!box || !cur) return;
      var names = cur.skills.filter(function (s) { return picks[s.name]; }).map(function (s) { return s.name; });
      box.value = T.skillsLine(names);
      if (note) note.textContent = names.length ? names.length + ' skill' + (names.length === 1 ? '' : 's') + ' in the line. Keep only the ones you can show in an interview.' : 'Tick at least one skill to build the line.';
    };
    var F = form(function (v) {
      if (failed) { detail.innerHTML = ''; cur = null; return idle(out, title, 'Today’s figures could not be loaded. Check your connection and reload the page. The table further down shows the ten most common job titles.'); }
      if (!D) { detail.innerHTML = ''; cur = null; return idle(out, title, 'Loading today’s figures…'); }
      var r = T.roleSkills(D, v.role), top = Math.max(1, Math.min(15, num(v.top) || 10));
      if (!r || !r.skills.length) { detail.innerHTML = ''; cur = null; return idle(out, title, 'Pick a job title to see the skills that today’s postings for it name most.'); }
      var key = r.slug + '|' + top;
      if (key !== last) { picks = {}; r.skills.forEach(function (s, i) { picks[s.name] = i < top; }); last = key; }      // a new job title or a new length starts from the most named skills
      cur = r;
      var first = r.skills[0], widest = first.pct || 1, pc = function (s) { return s.pct < 1 ? 'under 1%' : plain(s.pct, 0) + '%'; };
      board(out, title, fmt(r.n) + ' postings', big(first.name, 'named in ' + pc(first) + ' of them') +
        sub('Counted from ' + esc(fmt(r.n)) + ' open postings on this site whose title says <b>' + esc(r.name) + '</b> or a close variant' + (r.date ? ', as of ' + esc(r.date) : '') +
          '. A skill counts once for each posting that names it.') +
        kv(r.skills.slice(0, 4).map(function (s) { return [s.name, pc(s) + ' of postings']; })));
      detail.innerHTML = '<div class="card"><p class="tl-t">Tick the skills you have</p><ul class="tl-sk">' + r.skills.map(function (s) {
          return '<li><label class="check"><input type="checkbox" data-skill="' + esc(s.name) + '"' + (picks[s.name] ? ' checked' : '') + '> ' + esc(s.name) + '</label>' +
            '<span class="tl-skb" aria-hidden="true"><i style="width:' + plain(Math.max(2, s.pct / widest * 100), 1) + '%"></i></span>' +
            '<span class="tl-skn">' + pc(s) + ' · ' + (s.slug ? '<a href="' + H.base + '/skills/' + esc(s.slug) + '/">' + esc(fmt(s.n)) + ' postings</a>' : esc(fmt(s.n)) + ' postings') + '</span></li>';
        }).join('') + '</ul><p class="note">The percent is the share of the ' + esc(fmt(r.n)) + ' postings that name the skill. The link opens every open job on this site that asks for it.</p></div>' +
        '<div class="card"><p class="tl-t">Your skills line</p><textarea id="tl-line" rows="2" readonly aria-label="Skills line for your resume"></textarea>' +
        '<p><button class="btn sm" type="button" data-copy="tl-line">Copy the line</button> <span class="note" id="tl-line-n"></span></p></div>' +
        '<p><a class="btn ghost sm" href="' + H.base + '/resume/examples/' + esc(r.slug) + '/">Resume example for this work</a> <a class="btn ghost sm" href="' + H.base + '/roles/' + esc(r.slug) + '/">See the ' + esc(fmt(r.n)) + ' open jobs</a> ' +
        '<a class="btn ghost sm" href="' + H.base + '/tools/resume-match/">Check your resume against one posting</a></p>';
      drawLine();
    });
    detail.addEventListener('change', function (ev) {
      var name = ev.target && ev.target.getAttribute ? ev.target.getAttribute('data-skill') : null;
      if (name == null || !cur) return;
      picks[name] = ev.target.checked; drawLine();
    });
    fetch(H.base + '/data/role-skills.json').then(function (res) { if (!res.ok) throw new Error('role-skills'); return res.json(); })
      .then(function (data) {
        D = data;
        var want = (location.search.match(/[?&]role=([a-z0-9-]{2,80})/) || [])[1];                     // ?role=<slug>: a link from the table under the tool
        if (want && T.roleSkills(D, want)) { F.set('role', want); F.save(); }
        F.draw();
      })
      .catch(function () { failed = true; F.draw(); });
  };

  /* ---------- overtime pay ---------- */
  tools['overtime-pay'] = function () {
    var out = $('tl-out'), title = 'Your pay for the week';
    form(function (v) {
      if (!clean(v.rate) || !clean(v.hours)) return idle(out, title, 'Enter your hourly rate and the hours you worked in the week.');
      var r = T.overtime(v), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: the rate must be above zero, and the hours and the overtime threshold must be between 0 and 168, the number of hours in a week.');
      var h = function (x) { return fmt(x, 2) + (x === 1 ? ' hour' : ' hours'); };
      board(out, title, r.otHours ? h(r.otHours) + ' of overtime' : 'No overtime this week',
        big(money(r.total, s, 2), 'before tax') +
        sub(r.otHours ? esc(h(r.regHours)) + ' at ' + esc(money(r.rate, s, 2)) + ' and ' + esc(h(r.otHours)) + ' at ' + esc(money(r.otRate, s, 2)) + ' (' + esc(plain(r.mult, 2)) + ' times the rate). Overtime adds ' + esc(money(r.premium, s, 2)) +
            ' on top of what the same hours would pay at the plain rate. Whether those hours must be paid as overtime depends on the law where you work and on your contract: this is arithmetic, not legal advice.'
          : 'All ' + esc(h(r.hours)) + ' are at or under the threshold of ' + esc(h(r.threshold)) + ', so every hour is paid at the plain rate. Some places also count overtime by the day, which this weekly sum does not.') +
        kv([['Regular pay', money(r.regPay, s, 2)], ['Overtime pay', money(r.otPay, s, 2)], ['Total for the week', money(r.total, s, 2)], ['Average per hour worked', money(r.effective, s, 2)],
          ['Overtime rate', money(r.otRate, s, 2) + ' an hour'], ['52 weeks like this one', money(r.year, s, 0)]]));
    });
  };

  /* ---------- paid time off ---------- */
  tools['pto-payout'] = function () {
    var out = $('tl-out'), title = 'Your paid time off';
    form(function (v) {
      if (!clean(v.rate)) return idle(out, title, 'Enter your hourly rate, then the hours you have not used or the hours you earn in each pay period.');
      if (!clean(v.unused) && !clean(v.per)) return idle(out, title, 'Enter the hours of paid time off you have not used, or the hours you earn in each pay period.');
      var r = T.pto(v), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: the rate must be above zero, the hours cannot be negative, a pay period needs at least 1 a year, and a working day is 1 to 24 hours.');
      var h = function (x) { return fmt(x, 2) + (x === 1 ? ' hour' : ' hours'); }, d = function (x) { return fmt(x, 1) + (x === 1 ? ' day' : ' days'); };
      var rows = [];
      if (r.unused) rows.push(['Unused hours', h(r.unused)], ['In working days', d(r.days) + ' of ' + fmt(r.day, 2) + ' hours'], ['In working weeks of 5 days', fmt(r.weeks, 2)], ['What they are worth', money(r.payout, s, 2)]);
      if (r.per) rows.push(['Earned in a year', h(r.yearHours) + ' (' + d(r.yearDays) + ')'], ['Weeks earned in a year', fmt(r.yearWeeks, 2)], ['Worth in a year', money(r.yearValue, s, 2)], ['Worth in each pay period', money(r.periodValue, s, 2)]);
      var lead = r.unused ? big(money(r.payout, s, 2), 'before tax') : big(h(r.yearHours), 'earned in a year');
      var note = r.unused
        ? esc(h(r.unused)) + ' at ' + esc(money(r.rate, s, 2)) + ' an hour is ' + esc(money(r.payout, s, 2)) + ', which is ' + esc(d(r.days)) + ' of ' + esc(fmt(r.day, 2)) + ' hours. Whether unused time is paid out when you leave depends on where you work and on your employer\u2019s policy: this is arithmetic, not legal advice.'
        : esc(h(r.per)) + ' in each of ' + esc(fmt(r.periods, 0)) + ' pay periods is ' + esc(h(r.yearHours)) + ' a year, which is ' + esc(d(r.yearDays)) + ' of ' + esc(fmt(r.day, 2)) + ' hours.';
      board(out, title, r.unused ? d(r.days) + ' unused' : d(r.yearDays) + ' a year', lead + sub(note) + kv(rows));
    });
  };

  /* ---------- a bonus after tax ---------- */
  tools['bonus-tax'] = function () {
    var out = $('tl-out'), title = 'Your bonus after tax';
    form(function (v) {
      if (!clean(v.bonus)) return idle(out, title, 'Enter the gross bonus, the amount before anything is taken off.');
      var r = T.bonus(v);
      if (!r) return idle(out, title, 'Check the figures: the bonus must be above zero, the salary cannot be negative and the state rate is a percent from 0 to 20.');
      var rows = [['Bonus before tax', money(r.bonus, '$', 2)], ['Federal income tax withheld (' + (r.bonus > 1e6 ? '22% and 37%' : '22%') + ')', '\u2212' + money(r.fed, '$', 2)],
        ['Social Security (6.2%)', '\u2212' + money(r.ss, '$', 2)], ['Medicare', '\u2212' + money(r.med, '$', 2)]];
      if (r.state) rows.push(['State income tax', '\u2212' + money(r.state, '$', 2)]);
      rows.push(['Arrives in your account', money(r.net, '$', 2)]);
      var note = esc(fmt(r.share * 100, 1)) + '% of the bonus is taken before it reaches you. ' + (r.ss === 0 && r.salary ? 'Your salary is above the Social Security limit for 2026, so none is taken from the bonus. ' : '');
      if (r.bracket) {
        rows.push(['Federal tax your bracket asks for (' + fmt(r.bracket * 100, 0) + '%)', money(r.actualFed, '$', 2)]);
        note += r.settle > 0.005 ? 'The 22% withheld is ' + esc(money(r.settle, '$', 2)) + ' more than your bracket asks for, so that much comes back when you file your tax return.'
          : r.settle < -0.005 ? 'The 22% withheld is ' + esc(money(-r.settle, '$', 2)) + ' less than your bracket asks for, so you owe that much when you file your tax return.'
          : 'The withholding matches your bracket, so nothing is left to settle when you file.';
      } else note += 'The 22% is only what the employer holds back. Your real federal tax on the bonus is settled when you file, at your own bracket.';
      board(out, title, fmt(r.share * 100, 1) + '% taken', big(money(r.net, '$', 2), 'after tax') + sub(note) + kv(rows));
    });
  };

  /* ---------- severance pay ---------- */
  tools['severance-pay'] = function () {
    var out = $('tl-out'), title = 'Your severance pay';
    form(function (v) {
      if (!clean(v.salary) || !clean(v.years)) return idle(out, title, 'Enter your yearly salary and the years you worked for the employer.');
      var r = T.severance(v), s = v.cur;
      if (!r) return idle(out, title, 'Check the figures: the salary must be above zero, the years cannot be negative or above 60, and the weeks for each year, the notice weeks and the paid days must be zero or more.');
      var w = function (x) { return fmt(x, 1) + (x === 1 ? ' week' : ' weeks'); };
      var rows = [['Pay for one week', money(r.weekly, s, 2)], ['Weeks of severance', w(r.weeks) + (r.floorUsed ? ' (the minimum applies)' : ' (' + fmt(r.years, 1) + ' years \u00d7 ' + fmt(r.perYear, 1) + ')')], ['Severance pay', money(r.severance, s, 0)]];
      if (r.noticePay) rows.push(['Pay for the notice weeks', money(r.noticePay, s, 0)]);
      if (r.ptoPay) rows.push(['Unused paid days', money(r.ptoPay, s, 0)]);
      rows.push(['All together', money(r.total, s, 0) + ' (' + w(r.totalWeeks) + ' of pay)']);
      if (r.months) rows.push(['Months it covers at ' + money(r.spend, s, 0) + ' a month', fmt(r.months, 1)]);
      board(out, title, w(r.totalWeeks) + ' of pay', big(money(r.total, s, 0), 'before tax') +
        sub('That is ' + esc(w(r.weeks)) + ' of severance at ' + esc(money(r.weekly, s, 2)) + ' a week' + (r.noticePay || r.ptoPay ? ', with the notice and the unused days added' : '') +
          '. Severance is usually taxed like wages, so less reaches your account. Whether you are owed any, and how much, is set by your agreement and the law where you work: this is arithmetic, not legal advice.') + kv(rows));
    });
  };

  var run = tools[root.getAttribute('data-tool')];
  if (run) run();
})();
