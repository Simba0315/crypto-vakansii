/* The search filters as menus of our own (owner, 24 Nov 2026: "фильтры не модные а уебищные и местоположение уебищное").
   The native <select> lists opened the system's grey list (a hundred countries with flags in one column). Each filter pill now opens a
   small panel in the site's style: the choices with a tick, a search box where the list is long, and one "Location" control for the
   place (country or region from #loc, or any city typed into #city) instead of two fields side by side.
   The native controls stay in the page (hidden) and keep their ids: a choice here sets their value and fires the same "change" or
   "input" event app.js already listens to, so the search itself is untouched. Labels follow the controls every half second, so a reset
   by app.js ("Clear all", a saved search, the address) shows at once. Keyboard: Enter or Space opens, arrows move, Enter picks, Esc closes. */
(function () {
  var wrap = document.getElementById('fwrap');
  if (!wrap || !document.querySelector('main.srch')) return;
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  var open = null;                                   // the panel that is open: { pop, btn, close }
  // a phone: a menu rises from the bottom over a dimmed page that does not scroll under it (owner, 8 Dec 2026: the Location list had no
  // title and no way to close it but tapping outside)
  var dim = document.createElement('div'); dim.className = 'fx-dim'; dim.hidden = true; document.body.appendChild(dim);
  var head = function (name) { return '<div class="fx-h"><b>' + esc(name) + '</b><button type="button" class="fx-x" aria-label="Close">×</button></div>'; };

  function closeOpen() { if (open) open.close(); }
  document.addEventListener('click', function (e) { if (open && !open.pop.contains(e.target) && !open.btn.contains(e.target)) closeOpen(); });
  window.addEventListener('resize', closeOpen);
  window.addEventListener('scroll', function () { if (open && !open.sheet) place(open.pop, open.btn); }, { passive: true });

  function place(pop, btn) {
    var r = btn.getBoundingClientRect(), w = Math.max(r.width, pop.offsetWidth), left = Math.min(Math.max(8, r.left), window.innerWidth - w - 8);
    pop.style.top = Math.round(r.bottom + 6) + 'px'; pop.style.left = Math.round(left) + 'px';
  }
  function makePop(btn, label) {
    var pop = document.createElement('div');
    pop.className = 'fx-pop'; pop.setAttribute('role', 'dialog'); pop.setAttribute('aria-label', label);
    document.body.appendChild(pop);
    return pop;
  }
  function show(btn, pop, onOpen) {
    closeOpen();
    var sheet = window.innerWidth < 600;
    pop.classList.toggle('sheet', sheet); pop.hidden = false; btn.setAttribute('aria-expanded', 'true');
    if (!sheet) place(pop, btn);
    dim.hidden = !sheet; document.documentElement.classList.toggle('fx-lock', sheet);
    open = { pop: pop, btn: btn, sheet: sheet, close: function () { pop.hidden = true; dim.hidden = true; document.documentElement.classList.remove('fx-lock'); btn.setAttribute('aria-expanded', 'false'); open = null; } };
    if (onOpen) onOpen();
  }
  // arrows, Enter and Esc inside a panel of .fx-o rows
  function keys(pop, btn, pick) {
    pop.addEventListener('keydown', function (e) {
      var rows = [].slice.call(pop.querySelectorAll('.fx-o:not([hidden])')), i = rows.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); closeOpen(); btn.focus(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); (rows[i + 1] || rows[0] || {}).focus && (rows[i + 1] || rows[0]).focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); if (i > 0) rows[i - 1].focus(); else { var q = pop.querySelector('.fx-q'); (q || rows[rows.length - 1]).focus(); } }
      else if (e.key === 'Enter' && document.activeElement.classList.contains('fx-o')) { e.preventDefault(); pick(document.activeElement); }
    });
  }
  function rowsHtml(sel) {
    var out = '';
    [].forEach.call(sel.children, function (c) {
      if (c.tagName === 'OPTGROUP') {
        var pp = c.getAttribute('data-pop') ? ' fx-top' : '';
        out += '<p class="fx-g' + pp + '">' + esc(c.label) + '</p>';
        [].forEach.call(c.children, function (o) { out += '<button type="button" class="fx-o' + pp + '" role="option" data-v="' + esc(o.value) + '">' + esc(o.textContent) + (o.getAttribute('data-n') ? '<span class="fx-c">' + esc(o.getAttribute('data-n')) + '</span>' : '') + '</button>'; });
      } else out += '<button type="button" class="fx-o" role="option" data-v="' + esc(c.value) + '">' + esc(c.textContent) + '</button>';
    });
    return out;
  }
  function filterRows(pop, text) {
    var t = text.trim().toLowerCase(), any = false;
    [].forEach.call(pop.querySelectorAll('.fx-o[data-v]'), function (b) { var hit = !t || b.textContent.toLowerCase().indexOf(t) > -1; b.hidden = !hit; if (hit) any = true; });
    [].forEach.call(pop.querySelectorAll('.fx-g'), function (g) {                 // a group title only over rows that are left
      var n = g.nextElementSibling, keep = false;
      while (n && !n.classList.contains('fx-g')) { if (n.classList.contains('fx-o') && !n.hidden) keep = true; n = n.nextElementSibling; }
      g.hidden = !keep;
    });
    return any;
  }
  function mark(pop, v) { [].forEach.call(pop.querySelectorAll('.fx-o[data-v]'), function (b) { var on = b.getAttribute('data-v') === v; b.classList.toggle('sel', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); }); }

  /* one select -> one pill and its panel */
  function menu(sel, searchable) {
    if (!sel || sel.dataset.fx) return null;
    sel.dataset.fx = '1'; sel.classList.add('fx-n');
    var btn = document.createElement('button'), name = sel.getAttribute('aria-label') || '';
    btn.type = 'button'; btn.className = 'fx'; btn.setAttribute('aria-haspopup', 'dialog'); btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = '<span class="fx-k">' + esc(name) + '</span><span class="fx-v"></span>';
    sel.parentNode.insertBefore(btn, sel);
    var pop = makePop(btn, name);
    pop.hidden = true;
    pop.innerHTML = head(name) + (searchable ? '<input class="fx-q" type="search" placeholder="Search ' + esc(name.toLowerCase()) + '" aria-label="Search ' + esc(name.toLowerCase()) + '" autocomplete="off">' : '') + '<div class="fx-l" role="listbox" aria-label="' + esc(name) + '">' + rowsHtml(sel) + '</div>';
    var q = pop.querySelector('.fx-q');
    function pick(b) { sel.value = b.getAttribute('data-v'); sel.dispatchEvent(new Event('change', { bubbles: true })); sync(); closeOpen(); btn.focus(); }
    pop.addEventListener('click', function (e) { if (e.target.closest('.fx-x')) { closeOpen(); btn.focus(); return; } var b = e.target.closest('.fx-o'); if (b) pick(b); });
    if (q) q.addEventListener('input', function () { filterRows(pop, q.value); });
    keys(pop, btn, pick);
    btn.addEventListener('click', function () {
      if (open && open.pop === pop) return closeOpen();
      show(btn, pop, function () { mark(pop, sel.value); if (q) { q.value = ''; filterRows(pop, ''); q.focus(); } else { var s = pop.querySelector('.fx-o.sel') || pop.querySelector('.fx-o'); if (s) s.focus(); } });
    });
    function sync() {
      var o = sel.options[sel.selectedIndex], on = !!sel.value;
      var t = o ? o.textContent.replace(/^[\u{1F1E6}-\u{1F1FF}]{2}\s*/u, '') : name;
      var v = btn.querySelector('.fx-v'); if (v.textContent !== t) v.textContent = t;
      btn.classList.toggle('on', on);
    }
    sync();
    return sync;
  }

  /* the place: #loc (countries and regions) and #city (any city) as one "Location" pill */
  function placeMenu() {
    var loc = document.getElementById('loc'), city = document.getElementById('city');
    if (!loc || loc.dataset.fx) return null;
    loc.dataset.fx = '1'; loc.classList.add('fx-n'); if (city) city.classList.add('fx-n');
    var cities = null, cityRows = [];
    var btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'fx fx-loc'; btn.setAttribute('aria-haspopup', 'dialog'); btn.setAttribute('aria-expanded', 'false');
    btn.innerHTML = '<span class="fx-k">Location</span><span class="fx-v"></span>';
    loc.parentNode.insertBefore(btn, loc);
    var pop = makePop(btn, 'Location');
    pop.hidden = true; pop.classList.add('fx-wide');
    pop.innerHTML = head('Location') + '<input class="fx-q" type="search" placeholder="City, state or country" aria-label="City, state or country" autocomplete="off">'
      + '<button type="button" class="fx-o fx-city" hidden></button>'
      + '<div class="fx-l" role="listbox" aria-label="Location">' + rowsHtml(loc) + '</div>';
    var q = pop.querySelector('.fx-q'), typed = pop.querySelector('.fx-city');
    // the page carries the names of cities behind the list of jobs (25 Dec 2026), after this script: they are read when the menu first opens
    function addCities() {
      if (cities || !city || !city.list) return;
      var listed = [].map.call(loc.options, function (o) { return o.textContent.replace(/^[\u{1F1E6}-\u{1F1FF}]{2}\s*/u, '').trim(); });     // Toronto and Berlin stand in the menu itself
      cities = [].map.call(city.list.options, function (o) { return o.value; }).filter(function (c) { return c && listed.indexOf(c) < 0; });
      if (cities.length) pop.querySelector('.fx-l').insertAdjacentHTML('beforeend', '<p class="fx-g">More places, by name</p>' + cities.map(function (c) { return '<button type="button" class="fx-o" role="option" data-c="' + esc(c) + '" hidden>' + esc(c) + '</button>'; }).join(''));
      cityRows = pop.querySelectorAll('.fx-o[data-c]');
    }
    function setCity(v) { if (!city) return; city.value = v; city.dispatchEvent(new Event('input', { bubbles: true })); city.dispatchEvent(new Event('change', { bubbles: true })); }
    function pick(b) {
      if (b.hasAttribute('data-v')) {
        if (city && city.value) setCity('');
        loc.value = b.getAttribute('data-v'); loc.dispatchEvent(new Event('change', { bubbles: true }));
      } else {
        var c = b.getAttribute('data-c') || q.value.trim();
        if (loc.value) { loc.value = ''; loc.dispatchEvent(new Event('change', { bubbles: true })); }
        setCity(c);
      }
      sync(); closeOpen(); btn.focus();
    }
    pop.addEventListener('click', function (e) { if (e.target.closest('.fx-x')) { closeOpen(); btn.focus(); return; } var b = e.target.closest('.fx-o'); if (b) pick(b); });
    q.addEventListener('input', function () {
      var t = q.value.trim();
      filterRows(pop, t);
      if (t) [].forEach.call(pop.querySelectorAll('.fx-top'), function (r) { r.hidden = true; });     // while a name is typed, each place once
      var n = 0;
      [].forEach.call(cityRows, function (b) { var hit = t.length > 1 && n < 8 && b.textContent.toLowerCase().indexOf(t.toLowerCase()) > -1; b.hidden = !hit; if (hit) n++; });
      var g = pop.querySelector('.fx-l .fx-g:last-of-type'); if (g && cityRows.length) g.hidden = !n;
      typed.hidden = t.length < 2;
      typed.textContent = 'Jobs in “' + t + '”';
    });
    q.addEventListener('keydown', function (e) { if (e.key === 'Enter' && q.value.trim().length > 1) { e.preventDefault(); pick(typed); } });
    keys(pop, btn, pick);
    btn.addEventListener('click', function () {
      if (open && open.pop === pop) return closeOpen();
      addCities();
      show(btn, pop, function () { mark(pop, loc.value); q.value = ''; q.dispatchEvent(new Event('input')); q.focus(); });
    });
    function sync() {
      var c = city ? city.value.trim() : '', o = loc.options[loc.selectedIndex];
      var t = c || (loc.value && o ? o.textContent.replace(/^[\u{1F1E6}-\u{1F1FF}]{2}\s*/u, '') : 'Anywhere');
      var v = btn.querySelector('.fx-v'); if (v.textContent !== t) v.textContent = t;
      btn.classList.toggle('on', !!(c || loc.value));
    }
    sync();
    return sync;
  }

  var syncs = [placeMenu(), menu(document.getElementById('age')), menu(document.getElementById('cat'), true), menu(document.getElementById('lvl')), menu(document.getElementById('etype')),
    menu(document.getElementById('sal'))].filter(Boolean);
  // one bar for the five menus (owner, 24 Nov 2026: the row of separate pills still looked cheap): Location, Category, Level, Salary,
  // Posted, each a label over its value, divided by thin lines; the groups are moved, the controls and their ids stay the same
  var bar = document.createElement('div'); bar.className = 'fx-bar'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Filters');
  ['loc', 'cat', 'lvl', 'etype', 'sal', 'age'].forEach(function (id) {
    var c = document.getElementById(id), g = c && c.closest('.fgroup');
    if (g && g.parentNode === wrap) bar.appendChild(g);
  });
  if (bar.children.length) wrap.insertBefore(bar, wrap.firstChild);
  // the on/off chips ("Remote open to <country>", Remote, Hybrid …) in one row under the bar: it wraps on a computer and scrolls sideways on a phone
  var chips = document.createElement('div'), rc = document.getElementById('f-rc-w'), work = wrap.querySelector(':scope > .f-work');
  chips.className = 'fx-chips';
  // "Also show jobs that do not state pay" belongs to the Salary choice but is wider than its cell of the bar, so under a chosen salary it
  // overflowed the cell and the card; as a chip at the start of this row (shown only while a salary is chosen) it fits and is seen on a phone
  var nosal = document.getElementById('f-nosal'), nosalBox = nosal && nosal.closest('.filters');
  if (nosalBox) { nosalBox.style.marginTop = '0'; chips.appendChild(nosalBox); }
  if (work) chips.appendChild(work);
  if (rc) chips.appendChild(rc);
  // "Last 90 days only" (21 Dec 2026): on by default, so it is seen among the chips and not only in "All filters" (app.js ties the two)
  var real = document.getElementById('f-real');
  if (real) {
    var fr = document.createElement('label'); fr.className = 'check'; fr.id = 'f-fresh-w'; fr.title = 'Leaves out roles open 90 days or more and talent pools (standing invitations, not a specific opening)';
    fr.innerHTML = '<input type="checkbox" id="f-fresh"' + (real.checked ? ' checked' : '') + '> <span>Last 90 days only</span>';
    chips.appendChild(fr);
  }
  // the bar and the chips in one box: two rows on a computer, one row that scrolls sideways on a phone, beside "All filters" (style.css)
  var row = document.createElement('div'); row.className = 'fx-row';
  wrap.insertBefore(row, wrap.firstChild);
  if (bar.children.length) row.appendChild(bar);
  if (chips.children.length) row.appendChild(chips);
  // a row that scrolls sideways on a phone fades at its right edge while there is more to the right (style.css); at the end, no fade
  [bar, chips, row].forEach(function (row) {
    function edge() { row.classList.toggle('at-end', row.scrollLeft + row.clientWidth >= row.scrollWidth - 4); }
    row.addEventListener('scroll', edge, { passive: true });
    window.addEventListener('resize', edge);
    edge();
  });
  /* "All filters" (owner, 8 Dec 2026: "не красиво", the rows above it jumped when it opened): a panel over the page, from the right on a
     computer and from the bottom on a phone, with a title, a close button, and "Show N jobs" with the count of the list under it */
  var more = wrap.querySelector('.morefilters'), showB = document.getElementById('mf-show');
  if (more) {
    var shut = function () { more.open = false; };
    more.addEventListener('toggle', function () {
      document.documentElement.classList.toggle('mf-open', more.open);
      if (more.open) { closeOpen(); var x = more.querySelector('.mf-x'); if (x) x.focus({ preventScroll: true }); }
    });
    more.addEventListener('click', function (e) {
      if (e.target === more || e.target.closest('.mf-x') || e.target.closest('#mf-show')) { if (e.target !== more.querySelector('summary')) { e.preventDefault(); shut(); } }
      else if (e.target.closest('#mf-clear')) { var c = document.getElementById('fclear'); if (c) c.click(); }
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && more.open && !open) { shut(); var s = more.querySelector('summary'); if (s) s.focus(); } });
  }
  setInterval(function () {
    syncs.forEach(function (f) { f(); });
    if (showB) { var c = document.getElementById('count'), m = c && /([\d,]+)\s+jobs?\b/.exec(c.textContent); var t = m ? 'Show ' + m[1] + (m[1] === '1' ? ' job' : ' jobs') : 'Show jobs'; if (showB.textContent !== t) showB.textContent = t; }
  }, 500);
})();
