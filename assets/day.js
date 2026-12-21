/* ---------- the day dial (home page, 21 Dec 2026): 24 hours, a dot for each new job (or for every k jobs) at the quarter of an hour we
   first saw it, the hand at the visitor's own time. Point at an hour: its number in the middle. Choose it: its jobs in the list below. ---------- */
(function () {
  var d = document.getElementById('dial'), H = window.HRN; if (!d || !window.fetch || !H) return;
  var P = H.base || '';
  var C = 300, R0 = 134, STEP = 7.7, ROWS = 15, BIN = 900, TAU = Math.PI * 2;
  var q = function (s) { return d.querySelector(s); }, svg = q('svg'), tz = q('.tz'), dts = q('.dts'), wdg = q('.wdg'), ds = q('.ds'), hand = q('.hnd'), num = q('.dial-c b'), lab = q('.dial-c span'), em = q('.dial-c em'), key = document.querySelector('.dial-k');
  var off = -new Date().getTimezoneOffset() * 60, now = function () { return Date.now() / 1000; }, fmt = function (n) { return Number(n).toLocaleString('en-US'); };
  var h12 = false; try { h12 = !!new Intl.DateTimeFormat([], { hour: 'numeric' }).resolvedOptions().hour12; } catch (e) {}
  var hour = function (h) { h = (h + 24) % 24; return h12 ? (h % 12 || 12) + (h < 12 ? ' am' : ' pm') : (h < 10 ? '0' : '') + h + ':00'; };
  var data = null, over = -1, pick = -1, per = 1;
  // the numbers on the rim as the visitor reads the clock
  if (h12) Array.prototype.forEach.call(svg.querySelectorAll('.nm text'), function (t, i) { t.textContent = (i * 3 % 12 || 12) + (i % 4 ? '' : i ? ' pm' : ' am'); });
  var turn = function () { hand.setAttribute('transform', 'rotate(' + ((now() + off) % 86400 / 240).toFixed(2) + ' 300 300)'); };
  // one quarter of an hour: its dots, from the middle outwards
  var stack = function (n, i) {
    if (!n) return '';
    var a = ((data.start + i * BIN + BIN / 2 + off) % 86400) / 86400 * TAU, s = '';
    for (var j = 0, m = Math.min(ROWS, Math.max(1, Math.round(n / per))); j < m; j++) { var r = R0 + j * STEP; s += 'M' + (C + r * Math.sin(a)).toFixed(1) + ' ' + (C - r * Math.cos(a)).toFixed(1) + 'h0'; }
    return s;
  };
  var draw = function () {
    var b = data.bins, top = b.slice().sort(function (x, y) { return y - x; })[2] || 0, k = [1, 2, 5, 10, 20, 50, 100].filter(function (n) { return top / n <= ROWS; })[0] || 200, p = ['', '', '', ''];
    per = k;
    b.forEach(function (n, i) { var age = (now() - data.start - i * BIN - BIN / 2) / 3600; p[age <= 1 ? 0 : age <= 6 ? 1 : age <= 14 ? 2 : 3] += stack(n, i); });
    tz.removeAttribute('transform');
    dts.innerHTML = p.map(function (s, g) { return s ? '<path class="d' + g + '" d="' + s + '"/>' : ''; }).join('');
    if (key) key.textContent = (k === 1 ? 'Each dot is a job' : 'Each dot is ' + k + ' jobs') + '. Pick an hour to see them.';
    turn(); show();
  };
  // the hour h of the visitor's day, the last time it came round: when it began, in seconds since 1970
  var began = function (h) { var t = now() + off, base = Math.floor(t / 3600) * 3600, cur = base / 3600 % 24; return base - (cur - h + 24) % 24 * 3600 - off; };
  var count = function (h) { var s = began(h), n = 0; data.bins.forEach(function (c, i) { var t = data.start + i * BIN; if (t >= s && t < s + 3600) n += c; }); return n; };
  var ago = function (s) { var m = Math.max(0, Math.floor(s / 60)); return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : Math.floor(m / 60) + ' h ago'; };
  var wedge = function (h) {
    if (h < 0) { wdg.setAttribute('d', ''); return; }
    var a = h / 24 * TAU, b = (h + 1) / 24 * TAU, pt = function (r, x) { return (C + r * Math.sin(x)).toFixed(1) + ' ' + (C - r * Math.cos(x)).toFixed(1); };
    wdg.setAttribute('d', 'M' + pt(122, a) + 'L' + pt(296, a) + 'A296 296 0 0 1 ' + pt(296, b) + 'L' + pt(122, b) + 'A122 122 0 0 0 ' + pt(122, a) + 'Z');
  };
  var show = function () {
    if (!data) return;
    var h = over >= 0 ? over : pick, s0 = h < 0 ? 0 : began(h); wedge(h);
    ds.setAttribute('d', h < 0 ? '' : data.bins.map(function (n, i) { var t = data.start + i * BIN; return t >= s0 && t < s0 + 3600 ? stack(n, i) : ''; }).join('')); d.classList.toggle('on', h >= 0);
    if (h < 0) { num.textContent = fmt(data.total); lab.textContent = 'new jobs in the last 24 hours'; em.innerHTML = '<i></i>last one ' + ago(now() - data.last); d.setAttribute('aria-valuetext', lab.textContent + ': ' + data.total); return; }
    var n = count(h); num.textContent = fmt(n); lab.textContent = 'new ' + (n === 1 ? 'job' : 'jobs') + ', ' + hour(h) + ' to ' + hour(h + 1);
    em.innerHTML = pick === h ? '<i></i>in the list below' : n ? 'click to list them' : 'a quiet hour';
    d.setAttribute('aria-valuenow', h); d.setAttribute('aria-valuetext', lab.textContent + ': ' + n);
  };
  var at = function (ev) {
    var r = d.getBoundingClientRect(), x = ev.clientX - r.left - r.width / 2, y = ev.clientY - r.top - r.height / 2, dist = Math.sqrt(x * x + y * y) / (r.width / 2);
    if (dist > 1.02 || dist < .38) return -1;
    return Math.floor((Math.atan2(x, -y) + TAU) % TAU / TAU * 24);
  };
  d.addEventListener('pointermove', function (ev) { if (ev.pointerType === 'touch') return; var h = at(ev); if (h !== over) { over = h; show(); } });
  d.addEventListener('pointerleave', function () { over = -1; show(); });
  d.addEventListener('click', function (ev) { choose(at(ev)); });
  d.addEventListener('keydown', function (ev) {
    var k = ev.key, h = pick >= 0 ? pick : Math.floor((now() + off) / 3600) % 24;
    if (k === 'ArrowRight' || k === 'ArrowUp') h = (h + (pick >= 0 ? 1 : 0)) % 24; else if (k === 'ArrowLeft' || k === 'ArrowDown') h = (h + 23) % 24; else if (k === 'Escape') h = -1; else return;
    ev.preventDefault(); choose(h);
  });
  // the list: a tab of its own, first in the row, with the jobs of the chosen hour
  var tabs = document.getElementById('shot-tabs'), box = document.getElementById('shot-panels'), asked = 0;
  var choose = function (h) {
    if (!data || !tabs || !box) return;
    pick = h === pick ? -1 : h; over = -1; show();
    var t = tabs.querySelector('[data-tab="hour"]'), ul = box.querySelector('[data-panel="hour"]');
    if (pick < 0) { if (t) { t.remove(); ul.remove(); var f = tabs.querySelector('a[data-tab]'); if (f) f.click(); } return; }
    var start = began(pick), mine = ++asked, n = count(pick);
    if (!t) {
      t = document.createElement('a'); t.setAttribute('data-tab', 'hour'); t.href = P + '/new/'; tabs.insertBefore(t, tabs.firstChild);
      ul = document.createElement('ul'); ul.className = 'jobs'; ul.setAttribute('data-panel', 'hour'); box.insertBefore(ul, box.firstChild);
    }
    t.textContent = hour(pick) + ' to ' + hour(pick + 1); t.setAttribute('data-more', 'All new jobs');
    ul.innerHTML = '<li class="dy-wait">' + (n ? 'Looking up ' + fmt(n) + (n === 1 ? ' job' : ' jobs') + '…' : 'No new jobs came in that hour.') + '</li>'; t.click();
    if (!n) return;
    fetch(P + '/api/search?list=1&np=1&limit=8&seen=' + start).then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (a) {
      if (mine !== asked) return;
      ul.innerHTML = a.jobs.slice(0, 8).map(function (x) { return H.card(H.fromApi(x)); }).join('') || '<li class="dy-wait">These jobs have closed since.</li>';
      if (H.decorate) H.decorate(ul);
    }).catch(function () { if (mine === asked) ul.innerHTML = '<li class="dy-wait">The list did not load. Try the hour again.</li>'; });
  };
  var pull = function () {
    if (document.visibilityState === 'hidden') return;
    fetch(P + '/api/search?list=1&hours=1').then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (o) {
      if (!o || !o.bins || o.bins.length !== 96) return;
      var fresh = data && o.last > data.last; data = o; d.classList.add('live'); draw();
      if (fresh) { d.classList.remove('ping'); void d.offsetWidth; d.classList.add('ping'); }
    }).catch(function () {});
  };
  tz.setAttribute('transform', 'rotate(' + off / 240 + ' 300 300)');
  d.tabIndex = 0; d.setAttribute('role', 'slider'); d.setAttribute('aria-valuemin', 0); d.setAttribute('aria-valuemax', 23); d.setAttribute('aria-label', 'Hour of the last day');
  pull(); setInterval(pull, 60000); setInterval(function () { if (data) { turn(); show(); } }, 20000);
})();
