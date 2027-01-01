/* Job search page: filters, sorting, shareable URLs and saved searches. Uses the shared helpers from site.js.
   The list comes from the server: the page sends its own address to /api/search?list=1 (Lucene on our server, search_engine.py) and
   gets 50 rows back, best or newest first, one row per role; "Show more" asks for the next 50. With no filter the first screen is in
   the page itself (#srch-first), so nothing is waited for. Until 25 Nov 2026 the page downloaded every open job (22 MB, 450 MB of a
   browser's memory) and filtered here; a phone took seconds or closed the tab.
   The search engine lists no deeper than its first 10,000 rows (search_engine.DEEPEST, sent with the page as #srch-first's "deepest"):
   the page never asks past them, and where a list stops there it says so and points to the filters (26 Nov 2026: a request for rows
   10,000 and on answered 503, "search engine unavailable"). A busy or dropped answer is asked once more, quietly, before the page says so. */
(function () {
  var root = document.getElementById('search');
  if (!root || !window.HRN) return;
  var H = window.HRN;
  var $ = function (id) { return document.getElementById(id); };
  var q = $('q'), cat = $('cat'), lvl = $('lvl'), loc = $('loc'), sal = $('sal'), age = $('age'), sort = $('sort');
  var city = $('city') || { value: '', addEventListener: function () {} };      // a city typed by the visitor (any city in a posting's place line)
  var fRemote = $('f-remote'), fEntry = $('f-entry'), fCrypto = $('f-crypto'), fAny = $('f-any'), perk = $('perk'), kind = $('kind'), etype = $('etype'), shf = $('f-shift');
  var fHa = $('f-ha'); if (fHa) { fHa.checked = !!H.get('hrn_hide_applied', false); fHa.addEventListener('change', function () { H.set('hrn_hide_applied', fHa.checked); run(); }); }
  // "Remote" means remote open to the visitor's country when the page knows it (teardown, 26 Nov 2026: Remote for a visitor in Texas began
  // with Canada, the Philippines and Dhaka). The country comes from an earlier visit or the time zone (geo.json below); the address carries
  // rc only when the visitor chose another country (rc=XX) or turned it off (rc=0), and the request to the server carries it always.
  var rcQ = new URLSearchParams(location.search).get('rc') || '', rcOff = rcQ === '0', rcSaid = /^[A-Za-z]{2}$/.test(rcQ);
  var fRc = $('f-rc'), rcCC = rcSaid ? rcQ.toUpperCase() : (H.get('hrn_cc', '') || ''), rcName = rcSaid ? '' : (H.get('hrn_ccn', '') || '');
  // "Remote open to my country" is our default, not the visitor's word: a place they name goes before it (24 Dec 2026: a visitor in Egypt who opened
  // the jobs in Germany saw 54 of 91, as the remote ones among them are closed to Egypt). Ticked by hand, or named in the address, it holds beside a place.
  // rcFree: the search for which the default left nothing and was lifted (run below).
  var rcFree = null, rcHand = false, rcTick = function () { if (fRc && rcCC && !rcSaid && !rcHand && !rcOff) fRc.checked = !(loc.value || city.value.trim()); };
  if (fRc) { fRc.checked = !!rcCC && !rcOff; if (rcCC) $('f-rc-w').hidden = false; if (rcName) $('f-rc-l').textContent = 'Remote open to ' + rcName; }
  // The head of the results (21 Dec 2026): what is listed in words and how many (h1, #count), the sort and the two buttons, and one line
  // (#sx-made) for what the visitor chose: each filter with a cross, the last search, the visitor's country.
  var made = $('sx-made'), h1 = $('sx-h1'), h1Was = h1 ? h1.getAttribute('data-was') || h1.textContent : '', titleWas = h1 && h1.getAttribute('data-title') || document.title;      // data-was, data-title: the server wrote this search's own (search_page.py)
  var lastQ = H.get('hrn_lastq', null);
  if (made && lastQ && lastQ.qs && !location.search) {          // back on the search page with no filters: one tap brings the last search back
    var lq = document.createElement('a'); lq.className = 'lastq'; lq.href = '?' + lastQ.qs;
    lq.innerHTML = 'Your last search: <b>' + H.esc(lastQ.label || 'your filters') + '</b>';
    made.appendChild(lq);
  }
  var fReal = $('f-real'), fTi = $('f-ti'), fNosal = $('f-nosal'), xwords = $('xwords'), xcos = $('xcos'), fHybrid = $('f-hybrid');
  var xlBoxes = Array.prototype.slice.call(document.querySelectorAll('.f-xl'));
  var xlOf = function () { return xlBoxes.filter(function (b) { return b.checked; }).map(function (b) { return b.value; }); };
  var list = $('results'), count = $('count'), more = $('more'), skillbar = $('skills'), saveBtn = $('save-search'), down = $('srch-down');
  // the page carries the count of every job; an address with a search gets its own from the server (data-was, search_page.py) or, when the
  // server could not draw it, waits for the answer rather than show the whole site's count for a moment
  if (count && location.search && !(h1 && h1.hasAttribute('data-was'))) count.textContent = 'Loading…';
  list.setAttribute('aria-busy', 'true');      // until the first results the empty list is drawn as rows still loading (style.css, main.srch); show() takes the mark off
  var ftoggle = $('ftoggle'), fwrap = $('fwrap');
  if (ftoggle && fwrap) ftoggle.addEventListener('click', function () {
    var open = fwrap.classList.toggle('open'); ftoggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  });

  var f0 = H.parse(location.search.slice(1));
  q.value = f0.q; cat.value = f0.cat; lvl.value = f0.lvl; loc.value = f0.loc; city.value = f0.city || ''; sal.value = f0.sal ? String(f0.sal) : ''; age.value = f0.age ? String(f0.age) : ''; sort.value = f0.sort;
  // A least pay the menu does not have left the filter off and showed every job (21 Dec 2026): a job alert's letter links it rounded to the
  // thousand, 1000 for "states a yearly salary", 31000 for $15 an hour (31200). The highest option at it, or up to a thousand over it, is taken.
  if (f0.sal > 1 && !sal.value) {
    var near0 = 0;
    Array.prototype.forEach.call(sal.options, function (o) { var v = Number(o.value); if (v > near0 && v <= f0.sal + 1000) near0 = v; });
    if (near0) sal.value = String(near0);
  }
  fRemote.checked = f0.remote; fEntry.checked = f0.entry; fCrypto.checked = f0.crypto; fAny.checked = f0.any; perk.value = f0.perk; if (kind) kind.value = f0.kind; if (shf) shf.value = f0.shift; etype.value = f0.etype;
  var coOne = { value: f0.co || '' };          // one company, by its name as we write it: the numbers beside the places on a company's page link here (24 Dec 2026)
  // "Leave out roles open 90+ days and talent pools" is on unless the address says old=1 (teardown, 26 Nov 2026: with it off by default
  // the first results of "nurse" and "customer service" were postings from 2021-2023 labelled "Hiring now")
  if (fReal) fReal.checked = f0.real || !new URLSearchParams(location.search).has('old');
  var oldOn = { get checked() { return !!(fReal && !fReal.checked); } };       // the visitor asked to see the old ones too
  if (fHybrid) fHybrid.checked = f0.hybrid;
  xlBoxes.forEach(function (b) { b.checked = f0.xl.indexOf(b.value) >= 0; });
  if (fTi) fTi.checked = f0.titles;
  if (fNosal) { fNosal.checked = f0.nosal; fNosal.parentNode.hidden = !(Number(sal.value) > 1); sal.addEventListener('change', function () { fNosal.parentNode.hidden = !(Number(sal.value) > 1); }); }
  if (xwords) xwords.value = H.mute.w.join(', ');
  var sortTouched = new URLSearchParams(location.search).has('sort');
  var skills = f0.skills.slice();
  // the 30 commonest skills are chips; any other comes from the "Find any skill" box (owner, 8 Dec 2026: "а если нужны другие скилы?")
  // or the address, and gets a chip of its own at the front, so it can be seen and taken off
  var chipOf = function (s) { return Array.prototype.filter.call(skillbar.querySelectorAll('.chipbtn'), function (c) { return c.getAttribute('data-skill') === s; })[0]; };
  var addChip = function (s) {
    if (chipOf(s)) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'chipbtn'; b.setAttribute('data-skill', s); b.textContent = s;
    skillbar.insertBefore(b, skillbar.firstChild);
  };
  var paintChips = function () {
    skills.forEach(addChip);
    Array.prototype.forEach.call(skillbar.querySelectorAll('.chipbtn'), function (c) { c.setAttribute('aria-pressed', skills.indexOf(c.getAttribute('data-skill')) >= 0 ? 'true' : 'false'); });
  };
  paintChips();
  var skillQ = $('skill-q'), skillHint = $('skill-hint');
  if (skillQ) {
    var known = {};
    if (skillQ.list) Array.prototype.forEach.call(skillQ.list.options, function (o) { known[o.value.toLowerCase()] = o.value; });
    var skillSay = function (t) { if (skillHint) { skillHint.textContent = t; skillHint.hidden = !t; } };
    var takeSkill = function () {
      var t = skillQ.value.trim(); if (!t) return;
      var s = known[t.toLowerCase()];
      if (!s) { skillSay('No open job here lists “' + t + '” as a skill. Type it in the search box at the top: it looks in the job text too.'); return; }
      if (skills.indexOf(s) < 0) { if (skills.length >= 10) { skillSay('Up to 10 skills at once: take one off first.'); return; } skills.push(s); }
      skillQ.value = ''; skillSay('');
      paintChips(); run();
    };
    skillQ.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); takeSkill(); } });
    // a name picked from the list arrives whole, without typing (Chrome: insertReplacementText; others: no inputType)
    skillQ.addEventListener('input', function (e) { skillSay(''); if ((!e.inputType || e.inputType === 'insertReplacementText') && known[skillQ.value.trim().toLowerCase()]) takeSkill(); });
  }

  // The first page with no filter came with the page: the newest roles, in the rows the server answers with (search_engine.row)
  var first = null;
  try { first = JSON.parse(($('srch-first') || {}).textContent || 'null'); } catch (e) {}
  var PAGE = 50, DEEPEST = first && first.deepest > 0 ? Number(first.deepest) : 10000;      // rows in one answer; the deepest row the engine lists
  if (first && first.jobs) { first.more = first.jobs.length >= 50; first.without = {}; } else first = null;
  // the employers of that first page with their certified H-1B filings or 0 (build.py), so its cards are drawn with the H-1B mark at once
  if (first && first.h1b && H.h1bSeed) H.h1bSeed(first.h1b);
  var found = [], extra = new Map(), total = 0, got = 0, cards = 0, asked = 0, ctl = null, slow, drawn = {};
  var query = function () {
    var p = new URLSearchParams();
    if (q.value.trim()) p.set('q', q.value.trim());
    if (cat.value) p.set('cat', cat.value);
    if (lvl.value) p.set('lvl', lvl.value);
    if (loc.value) p.set('loc', loc.value);
    if (city.value.trim()) p.set('city', city.value.trim());
    rcTick();
    if (fRc && rcCC && fRc.checked && (rcSaid || rcHand && (loc.value || city.value.trim()))) p.set('rc', rcCC);          // a country the address named, or ticked beside a place
    else if (fRc && rcCC && !fRc.checked && (rcHand || rcOff || rcSaid)) p.set('rc', '0');                  // the visitor turned "remote open to my country" off
    if (sal.value) p.set('sal', sal.value);
    if (age.value) p.set('age', age.value);
    if (fRemote.checked) p.set('remote', '1');
    if (fHybrid && fHybrid.checked) p.set('hybrid', '1');
    if (xlOf().length) p.set('xl', xlOf().join(','));
    if (fEntry.checked) p.set('entry', '1');
    if (fCrypto.checked) p.set('crypto', '1');
    if (fAny.checked) p.set('any', '1');
    if (fReal && !fReal.checked) p.set('old', '1');
    if (fTi && fTi.checked) p.set('ti', '1');
    if (fNosal && fNosal.checked && Number(sal.value) > 1) p.set('nosal', '1');
    if (perk.value) p.set('perk', perk.value);
    if (kind && kind.value) p.set('kind', kind.value);
    if (shf && shf.value) p.set('shift', shf.value);
    if (coOne.value) p.set('co', coOne.value);
    if (etype.value) p.set('etype', etype.value);
    if (skills.length) p.set('skills', skills.join(','));
    if (sort.value !== 'new') p.set('sort', sort.value);
    var qs = p.toString();
    if (rcFree !== null && !rcHand) { if (rcFree === qs) fRc.checked = false; else { rcFree = null; rcTick(); } }
    return qs;
  };
  var text = function (el) { return el.options[el.selectedIndex].text; };
  var describe = function () {
    var parts = [];
    if (q.value.trim()) parts.push('“' + q.value.trim() + '”');
    [cat, lvl, loc, age, sal, perk, kind, shf, etype].forEach(function (el) { if (el && el.value) parts.push(text(el)); });
    if (city.value.trim()) parts.push('in ' + city.value.trim());
    if (coOne.value) parts.push('at ' + coOne.value);
    if (fAny.checked) parts.push('Work from anywhere');
    if (oldOn.checked) parts.push('With roles open 90+ days');
    if (fRemote.checked) parts.push('Remote');
    if (fHybrid && fHybrid.checked) parts.push('Hybrid');
    if (xlOf().length) parts.push('No ' + xlOf().join(', ').toLowerCase());
    if (fEntry.checked) parts.push('Entry-level');
    if (fCrypto.checked) parts.push('Crypto');
    if (skills.length) parts.push(skills.join(' + '));
    return parts.join(' · ') || 'All jobs';
  };
  // The heading says the search in plain words ("Remote nurse in Texas"); with nothing chosen it is the page's own, "All jobs". The words
  // stay as typed (a capital at the start of an all-lower-case search); the tab says them too, with the count, so two searches open in
  // two tabs can be told apart.
  var headline = function () {
    var w = q.value.trim(), flag = function (t) {           // the menu's name of a place, as it stands after "in"
      return t.replace(/^[\u{1F1E6}-\u{1F1FF}]{2}\s*/u, '').replace(/\s*\((?!country).*\)$/, '').replace(/^(?=United |Netherlands|Philippines|Czech Republic|Dominican Republic|San Francisco Bay|Middle East|UAE\b|UK\b|US\b)/, 'the ');
    };
    var where = city.value.trim() || (loc.value ? flag(text(loc)) : ''), pre = [], tail = '', noun = 'jobs';
    var put = function (x) { if (!new RegExp('\\b' + x + '\\b', 'i').test(w)) pre.push(x); };       // a word the visitor typed is not said twice
    if (fRemote.checked || fAny.checked) put('remote'); else if (fHybrid && fHybrid.checked) put('hybrid');
    if (etype.value === 'Internship' || lvl.value === 'Intern') noun = 'internships';
    if (etype.value && etype.value !== 'Internship') put(etype.value.toLowerCase());
    if (lvl.value === 'Lead' || lvl.value === 'Exec') tail = ', ' + text(lvl).toLowerCase(); else if (lvl.value && lvl.value !== 'Intern') put(lvl.value.toLowerCase()); else if (fEntry.checked) put('entry-level');
    if (fCrypto.checked) put('crypto');
    if (kind && kind.value) {
      var kn = text(kind).replace(/^[A-Z](?=[a-z])/, function (x) { return x.toLowerCase(); });
      if (/^(?:internships-|new-grad)/.test(kind.value) && !w && noun !== 'internships') noun = kn; else tail += ', ' + kn;      // "Summer 2027 internships in Texas"
    }
    if (shf && shf.value) tail += ', ' + text(shf).replace(/^(?!Monday)./, function (x) { return x.toLowerCase(); });
    var field = cat.value ? (pre.length ? text(cat).replace(/\b[A-Z][a-z]+/g, function (x) { return x.toLowerCase(); }) : text(cat)) + ' ' : '';
    var what = !w ? field + noun : noun !== 'internships' || /\bintern(?:s|ships?)?\b/i.test(w) ? w : w + ' internships';
    var t = (pre.length ? pre.join(' ') + ' ' : '') + what + (coOne.value ? ' at ' + coOne.value : '') + (where ? ' in ' + where : '') + tail;
    return t === 'jobs' ? '' : t.charAt(0).toUpperCase() + t.slice(1);
  };
  var paintHead = function () {
    var t = headline();
    if (h1 && h1.textContent !== (t || h1Was)) h1.textContent = t || h1Was;
    document.title = t ? t + (total ? ': ' + total.toLocaleString('en-US') + ' open' : '') + ' | Jobs Every Hour' : titleWas;
  };
  // what the visitor keeps out of every list, in this browser: companies and title words go to the server with the search; jobs marked
  // "Not interested" and, when asked, jobs already applied to are taken out of the rows here
  var muted = function () { return Object.keys(H.mute.c).length > 0 || H.mute.w.length > 0; };
  var hid = {}, done = null;          // read once per answer (show)
  var keep = function (j) {
    if (hid[j[0]] || (done && done[j[0]]) || H.mute.c[j[2]]) return false;
    var low = j[1].toLowerCase();
    for (var w = 0; w < H.mute.w.length; w++) if (low.indexOf(H.mute.w[w]) >= 0) return false;
    return true;
  };
  // The address asked of the server: the page's own, keys in one order and the words in lower case, so one search is one answer
  // in the caches (nginx keeps each answer 2 minutes, serve.py one minute)
  var apiUrl = function (qs, offset) {
    var p = new URLSearchParams(qs), out = new URLSearchParams(), keys = [];
    out.set('list', '1');
    p.forEach(function (_, k) { if (keys.indexOf(k) < 0) keys.push(k); });
    keys.sort().forEach(function (k) { var v = p.get(k); out.set(k, k === 'q' ? v.toLowerCase().replace(/\s+/g, ' ').trim() : v); });
    Object.keys(H.mute.c).sort().forEach(function (c) { out.append('xc', c); });
    H.mute.w.slice().sort().forEach(function (w) { out.append('xw', w); });
    if (!offset) out.set('near', '1');                       // with fewer than five jobs, the closest others too (search_engine.listing)
    if (!p.has('old')) out.set('real', '1');                 // fresh openings only, the default (the page's address stays clean)
    if (!p.has('rc') && fRc && fRc.checked && rcCC) out.set('rc', rcCC);      // remote open to the visitor's country, the default
    else if (!p.has('rc') && rcCC && !rcOff && !rcHand && !offset && (p.has('loc') || p.has('city'))) out.set('rcd', rcCC);      // beside a place it is off: "without Dallas" is counted as this page will ask it
    if (out.get('rc') === '0') out.delete('rc');
    if (offset) out.set('offset', String(offset));
    if (offset + PAGE > DEEPEST) out.set('limit', String(Math.max(1, DEEPEST - offset)));     // the last page ends at the engine's limit
    return H.base + '/api/search?' + out.toString();
  };
  var ask = function (qs, offset) {
    if (ctl) try { ctl.abort(); } catch (e) {}
    ctl = window.AbortController ? new AbortController() : null;
    var my = ++asked;
    return fetch(apiUrl(qs, offset), ctl ? { signal: ctl.signal } : {}).then(function (r) {
      if (r.ok) return r.json();
      var err = new Error('search answered ' + r.status); err.status = r.status;
      return r.json().then(function (b) { err.body = b || {}; throw err; }, function () { err.body = {}; throw err; });
    }).then(function (d) {
      if (my !== asked) throw { stale: true };
      if (!d || !Array.isArray(d.jobs)) throw new Error('search answered without jobs');
      return d;
    }, function (err) { if (my !== asked) throw { stale: true }; throw err; });
  };
  // A busy engine (503), a server error or a dropped connection: asked once more after a moment, so a short hiccup never shows.
  // A 400 is an answer (a page past the engine's limit), not a hiccup.
  var again = function (err) { return err && !err.stale && err.name !== 'AbortError' && (!err.status || err.status >= 500); };
  var askTwice = function (qs, offset) {
    return ask(qs, offset).then(null, function (err) {
      if (!again(err)) throw err;
      var mine = asked;
      return new Promise(function (res) { setTimeout(res, 1500); }).then(function () {
        if (mine !== asked) throw { stale: true };          // the visitor changed the search meanwhile
        return ask(qs, offset);
      });
    });
  };
  // The end of what the engine lists: the list stops at DEEPEST rows, the count says how many jobs match, and one click opens the filters.
  var cap = document.createElement('p'); cap.className = 'relax srch-cap'; cap.hidden = true; cap.setAttribute('role', 'status');
  if (more.parentNode && more.parentNode.parentNode) more.parentNode.parentNode.insertBefore(cap, more.parentNode.nextSibling);
  var paintCap = function (deepest) {
    var n = deepest > 0 ? deepest : DEEPEST;
    cap.innerHTML = '<span>Showing the first ' + n.toLocaleString('en-US') + ' of ' + (total || 0).toLocaleString('en-US') + ' jobs.</span>' +
      '<button class="linkbtn" type="button" data-narrow="1">Add a filter or a place to see the rest</button>';
    cap.hidden = false; more.hidden = true;
  };
  cap.addEventListener('click', function (ev) {
    if (!(ev.target.closest && ev.target.closest('[data-narrow]'))) return;
    if (ftoggle && fwrap && !fwrap.classList.contains('open') && ftoggle.offsetParent !== null) ftoggle.click();      // a phone: open the filters
    var to = (fwrap && fwrap.querySelector('.fx-loc')) || (fwrap && fwrap.offsetParent !== null ? loc : null) || q;     // the Location control (fsel.js)
    var box = fwrap && fwrap.offsetParent !== null ? fwrap : to;
    try { box.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (e) { box.scrollIntoView(); }
    try { to.focus({ preventScroll: true }); } catch (e) { to.focus(); }
  });
  // "What's excluded?" under the count (build.py, 23 Dec 2026): it says why the count is lower than the site's total, so it stands only
  // while the old postings and talent pools are left out; its link (the address with old=1) takes them in and keeps the rest of the search
  var exD = $('sx-ex'), exA = $('sx-old');
  // a US city's list holds its whole metro area (build.sx_metro): said under the count, with the way to its towns.
  // No "only this city" button: the search reads a city that has a page as its metro area too (search_engine.city_clause)
  var mtP = $('sx-metro'), mtOf = {};
  if (mtP) mtP.getAttribute('data-m').split('|').forEach(function (x) { var i = x.indexOf(':'); mtOf[x.slice(0, i)] = x.slice(i + 1); });
  var paintMetro = function () {
    if (!mtP) return;
    var nm = total && !city.value.trim() && mtOf[loc.value];
    mtP.hidden = !nm;
    if (nm) mtP.innerHTML = 'The ' + H.esc(nm) + ' list covers the whole ' + (loc.value === 'new-york' ? 'state and the metro area, New Jersey’s side included' : 'metro area, nearby towns included') + '. <a href="' + H.base + '/locations/' + loc.value + '/#towns">Jobs by town</a>';
  };
  // The towns' page is one for everybody: the search goes along in this tab, and site.js gives it to every town there (a visitor's walk,
  // 24 Dec 2026: "nursing assistant, night shift, pay stated" in Houston, then a click on Pearland, showed every job of Pearland)
  if (mtP) mtP.addEventListener('click', function (ev) {
    if (!ev.target.closest('a')) return;
    var p = new URLSearchParams(query()), said = [].map.call(applied.querySelectorAll('.achip:not([data-rm="loc"]):not([data-rm="city"])'), function (b) { return b.firstChild.textContent; });
    ['loc', 'city', 'sort'].forEach(function (k) { p.delete(k); });
    if (q.value.trim()) said.unshift('“' + q.value.trim() + '”');
    try { if (p.toString()) sessionStorage.setItem('hrn_towns', JSON.stringify({ l: loc.value, q: p.toString(), s: said })); else sessionStorage.removeItem('hrn_towns'); } catch (e) {}
  });
  var paintCount = function () {
    // Nothing found: when the search words are the only thing chosen there is no filter to remove, so say what to try instead
    var onlyWords = q.value.trim() && !applied.querySelector('.achip');
    var folded = 0; extra.forEach(function (n) { folded += n; });
    count.textContent = total ? total.toLocaleString('en-US') + (total === 1 ? ' job' : ' jobs') + (folded && cards + folded === total ? ' in ' + cards + (cards === 1 ? ' card' : ' cards') + ': a role open in several places is one card' : '') :
      (onlyWords ? 'No jobs match “' + q.value.trim() + '”. Check the spelling, or try fewer or different words.' : 'No jobs match. Try removing a filter.');
    if (exD) exD.hidden = oldOn.checked;
    paintMetro();
    paintHead();
  };
  // The list leaves out roles open 90+ days and talent pools unless asked; the figure is then lower than the site's total. The chip
  // "Last 90 days only" among the quick filters says it and takes it off in one tap (it was a sentence beside the count until 21 Dec 2026).
  var fFresh = $('f-fresh');
  if (fFresh && fReal) {
    fFresh.checked = fReal.checked;
    fFresh.addEventListener('change', function () { fReal.checked = fFresh.checked; run(); });
  }
  if (exA && fReal) exA.addEventListener('click', function (ev) { ev.preventDefault(); fReal.checked = false; if (fFresh) fFresh.checked = false; run(); });
  // The newest first, broken by the hour they were posted (21 Dec 2026): a small clock face whose hand stands at that hour of the visitor's
  // day, then the hour in words; older jobs by the day. Only where the order is the time (no words typed: with words the jobs that have
  // them in the title come first) and only over jobs whose time is known.
  var FACE = function (h) {
    var a = (h % 12) * Math.PI / 6;
    return '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="12" r="10.4"/><path d="M12 12L' + (12 + 5.4 * Math.sin(a)).toFixed(1) + ' ' + (12 - 5.4 * Math.cos(a)).toFixed(1) + 'M12 12V4.6"/></svg>';
  };
  var hourOf = function (j) {                 // [key, html] of the group a job stands in; null when its time is not known
    var now = new Date(), day = j[16], exact = j[23] ? new Date(j[23] * 60000) : null, dayN = day ? Date.UTC(Math.floor(day / 10000), Math.floor(day / 100) % 100 - 1, day % 100) : 0;
    if (exact && dayN && Math.abs(exact - dayN) >= 2 * 864e5) exact = null;             // a time far from the employer's own day (site.js card)
    if (exact && now - exact < 864e5 && now >= exact) {
      var s = new Date(exact); s.setMinutes(0, 0, 0);
      var at = s.toLocaleTimeString('en-US', { hour: 'numeric' }), here = s.getHours() === now.getHours() && s.getDate() === now.getDate();
      return ['h' + s.getDate() + '-' + s.getHours(), FACE(s.getHours()) + (here ? '<b>This hour</b><span>since ' + at + '</span>' : '<b>' + at + '</b><span>' + (s.getDate() === now.getDate() ? 'today' : 'yesterday') + '</span>')];
    }
    if (!dayN) return null;
    var d = Math.round((Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) - dayN) / 864e5);
    return d <= 0 ? ['d0', '<i></i><b>Today</b><span>hour not given</span>'] : d === 1 ? ['d1', '<i></i><b>Yesterday</b><span>hour not given</span>'] : d < 7 ? ['d' + d, '<i></i><b>' + d + ' days ago</b>'] : d < 31 ? ['w' + Math.floor(d / 7), '<i></i><b>' + (d < 14 ? 'Last week' : Math.floor(d / 7) + ' weeks ago') + '</b>'] : ['m', '<i></i><b>Over a month ago</b>'];
  };
  var lastHour = '', shown = 0;
  // days since the posting for the small ring beside a row's age: the same 60-day dial as on the job's own page
  var openFor = function (j) {
    var d = j[16]; if (!d) return -1;
    return Math.max(0, Math.min(60, Math.round((Date.now() - Date.UTC(Math.floor(d / 10000), Math.floor(d / 100) % 100 - 1, d % 100)) / 864e5)));
  };
  // For a visitor who has not answered the questions of "For you": one line among the results, after the third (it stood above them)
  var askFit = function () {
    return '<li class="sx-ask"><a href="' + H.base + '/for-you/"><i aria-hidden="true"></i><span>See how well each job fits you: answer 6 questions</span></a></li>';
  };
  // rows of an answer into the list: a new list, or the next page under the rows already there ("Show more")
  var show = function (d, append) {
    clearTimeout(slow);
    var rows = [], fresh = [];
    hid = H.get('hrn_hidden', {}); done = H.parse('').done;
    if (!append) { found = []; got = cards = 0; extra = new Map(); drawn = {}; }
    d.jobs.forEach(function (a) {
      if (drawn[a[0]]) return;                                                        // the list has moved between two pages: no job twice
      drawn[a[0]] = 1;
      var j = H.fromApi(a); rows.push(j); if (keep(j)) { fresh.push(j); if (a[17]) extra.set(j[0], a[17]); } });
    found = found.concat(fresh); cards += rows.length; got = d.next || got + rows.length; total = append && d.total ? Math.min(total, d.total) : d.total || 0;          // next: the server's own count, closed jobs it left out included
    if (!append) { lastHour = ''; shown = 0; }
    var byHour = sort.value === 'new' && !q.value.trim(), mineToo = H.fitMine && H.fitMine();
    var html = fresh.map(function (j) {
      var g = byHour && !j[11] ? hourOf(j) : null, head = g && g[0] !== lastHour ? '<li class="sx-hr">' + g[1] + '</li>' : '', o = openFor(j);
      if (g) lastHour = g[0];
      var row = H.card(j, extra.get(j[0]) || 0, null, false, true);                 // with the line of duties (17 Dec 2026)
      if (o >= 0) row = row.replace('<time', '<time style="--o:' + o + '"');
      return head + row + (++shown === 3 && !mineToo ? askFit() : '');
    }).join('');
    if (!append && d.near && d.near.jobs && d.near.jobs.length) {
      var close = d.near.jobs.map(H.fromApi).filter(keep), many = {};
      d.near.jobs.forEach(function (a) { many[a[0]] = a[17]; });
      if (close.length) {
        found = found.concat(close);
        html += nearHead(d) + close.map(function (j) { return H.card(j, many[j[0]] || 0, null, false, true); }).join('');
      }
    }
    if (!append) { var lz = 0; html = html.replace(/ loading="lazy"/g, function (m) { return lz++ < 5 ? '' : m; }); }        // the logos of the first screen at once
    if (append) list.insertAdjacentHTML('beforeend', html); else list.innerHTML = html;
    list.removeAttribute('aria-busy'); if (down) down.hidden = true; more.disabled = false; more.textContent = 'Show more';
    paintCount();
    more.hidden = !d.more || got >= DEEPEST; cap.hidden = true;
    if (got >= DEEPEST && (d.more || total > got)) paintCap();          // the engine lists no further: say so instead of a dead end
    H.decorate(list); rowActs();
    if (append) return;
    if (pane && wide.matches) {                      // show the first result next to the list
      var firstRow = list.querySelector('.job > a');
      current = '';
      if (firstRow) preview(firstRow); else { pane.classList.remove('pane-wait'); pane.removeAttribute('aria-busy'); pane.innerHTML = '<p class="pane-empty">No job selected.</p>'; }
    }
    relax(d);
    pageLink();
    if (d.part) { hint.innerHTML = 'Our full search is being restarted, so this list has only some of the newest matches. ' + (hint.hidden ? '' : hint.innerHTML); hint.hidden = false; }
  };
  // Words that name a ready-made list ("jobs that hire felons"): the search below only matches those words as
  // plain text, so point to the list that was made for them (17 Dec 2026). Nothing is changed in the search itself.
  var pageLink = function () {
    var w = q.value + (shf && shf.value === 'night' ? ' night shift' : shf && shf.value === 'weekend' ? ' weekend' : ''), a = '';
    if (/\b(?:felons?|felony|fair[- ]chance|second[- ]chance|ban[- ]the[- ]box|ex[- ]?(?:offenders?|convicts?)|criminal (?:record|history|background)|convictions?)\b/i.test(w))
      a = '<a href="' + H.base + '/fair-chance-jobs/">Fair chance jobs</a>: employers whose postings mention a fair chance law or say they consider people with a record.';
    // weekend, night and same-day-pay work have ready lists too (18 Dec 2026): the pointer names the list, the search still runs on the words
    var more_ = [];
    if (/\b(?:weekends?(?: only| shifts?| jobs?| work)?|saturday|sunday)\b/i.test(w)) more_.push('<a href="' + H.base + '/weekend/">Weekend jobs</a>: postings that mention weekend work.');
    if (/\b(?:night[- ]?shifts?|nights|overnight|graveyard|third[- ]shift|3rd shift)\b/i.test(w)) more_.push('<a href="' + H.base + '/night-shift/">Night shift jobs</a>: postings that mention night or overnight work.');
    if (/\b(?:daily pay|same[- ]day pay|paid daily|day[- ]of pay|instant pay|get paid (?:today|daily))\b/i.test(w)) more_.push('<a href="' + H.base + '/daily-pay-jobs/">Daily pay jobs</a>: postings that mention daily or same-day pay.');
    // weekly pay, sign-on bonus and PRN / per diem have ready lists as well (18 Dec 2026); a weekly amount ("$900 a week") is already read as pay
    if (/\b(?:weekly pay|paid weekly|pay(?:s|ing)? weekly|weekly paychecks?|get paid weekly)\b/i.test(w)) more_.push('<a href="' + H.base + '/weekly-pay-jobs/">Weekly pay jobs</a>: postings that mention weekly pay.');
    if (/\b(?:sign[- ]?on bonus(?:es)?|signing bonus(?:es)?|hiring bonus(?:es)?)\b/i.test(w)) more_.push('<a href="' + H.base + '/sign-on-bonus-jobs/">Jobs with a sign-on bonus</a>: postings that offer one.');
    if (/\b(?:prn|per[- ]diem)\b/i.test(w)) more_.push('<a href="' + H.base + '/prn-jobs/">PRN and per diem jobs</a>: work paid by the shift or by the day.');
    // summer, temporary / seasonal, government and nonprofit work have ready lists too (18 Dec 2026)
    if (/\b(?:summer(?: jobs?| work| internships?)?|seasonal|holiday (?:jobs?|work|hiring)|temp(?:orary)?(?: jobs?| work| roles?))\b/i.test(w)) more_.push('<a href="' + H.base + '/summer/">Summer jobs and internships</a> and <a href="' + H.base + '/temporary/">Temporary and seasonal jobs</a>: ready-made lists.');
    if (/\b(?:government|federal|public sector|civil service)\b/i.test(w)) more_.push('<a href="' + H.base + '/government-jobs/">Government jobs</a>: public-sector postings.');
    if (/\b(?:non[- ]?profits?|charity|ngo)(?: jobs?| work| careers?| hiring)?\b/i.test(w)) more_.push('<a href="' + H.base + '/nonprofit-jobs/">Nonprofit jobs</a>: postings from nonprofit employers.');
    // 21 Dec 2026: "jobs for seniors" found 87,750 postings for senior engineers and managers; "over 45", "55+", "senior citizens" are the same wish as "over 50"
    // people-first lists (19 Dec 2026): "veteran", "retired", "college student", "stay at home mom", "career gap" are searched as plain words,
    // but the site has a list written for each of these readers
    if (/\b(?:veterans?|military|ex[- ]military)\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/veterans/">Jobs for veterans</a>: kinds of work that fit military experience.');
    if (/\b(?:retired|retirees?|retirement|over 5\d(?!\s*(?:hours?|hrs?|k\b|%|\/))|over (?:6\d|70)(?!\s*(?:hours?|hrs?|k\b|%|\/))|older (?:workers?|adults?|people)|senior citizens?|seniors)\b|(?<!\w)(?:4[5-9]|5\d|6\d)\+(?!\w|\s*(?:hours?|hrs?|%|k\b|years?|yrs?))/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/retirees/">Jobs for retirees and people over 50</a>.');
    if (/\b(?:college|university|uni) students?\b|\bstudent jobs?\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/college-students/">Jobs for college students</a>: work that fits around classes.');
    if (/\b(?:stay[- ]at[- ]home|sahm|work(?:ing)? (?:mom|mum|mother|dad|parent)s?|moms?|mums?|mothers?|dads?|(?:single|busy|new) (?:parents?|moms?|mums?|dads?))\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/stay-at-home-parents/">Jobs for stay-at-home parents</a>: remote and part-time work.');
    // "typing jobs" is searched as the word "typing", which the posting text matches as "Type III Driver"; the data entry list is what the reader means (19 Dec 2026)
    if (/\b(?:typing|typist|typists|data[- ]entry|transcription|transcriber)\b/i.test(w)) more_.push('<a href="' + H.base + '/roles/data-entry/">Data entry jobs</a>: typing and keying work, with what it pays and which skills it asks for.');
    // more people-first lists (20 Dec 2026): "career change" found "AI Change Manager", "introvert jobs" found nothing; each of these has a list written for the reader
    if (/\b(?:career chang(?:e|ers?|ing)|chang(?:e|ing) careers?|switch(?:ing)? careers?|new career)\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/career-changers/">Jobs for career changers</a>: kinds of work that take skills from another field.');
    if (/\b(?:introverts?|introverted|quiet jobs?)\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/introverts/">Jobs for introverts</a>: kinds of work with little small talk.');
    if (/\b(?:work(?:ing)? alone|solo work|(?:former|ex|retired|leaving) teachers?|teachers? (?:leaving|changing|looking))\b/i.test(w)) more_.push((/teacher/i.test(w) ? '<a href="' + H.base + '/jobs-for/former-teachers/">Jobs for former teachers</a>' : '<a href="' + H.base + '/jobs-for/working-alone/">Jobs where you work alone</a>') + '.');
    if (/\b(?:recent|new|fresh) (?:grads?|graduates?)\b|\bgraduate jobs?\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/recent-graduates/">Jobs for recent graduates</a>: kinds of work that hire without experience.');
    if (/\b(?:career gap|employment gap|returning to work|return to work|back to work|re-?entry|after (?:a )?break)\b/i.test(w)) more_.push('<a href="' + H.base + '/jobs-for/returning-to-work/">Jobs for returning to work after a career gap</a>.');
    if (more_.length) a = (a ? a + ' ' : '') + more_.join(' ');
    // "hiring now" is dropped from the words (every open job is hiring), which left an empty box and every job with no word why (21 Dec 2026)
    if (noteNow && sort.value !== 'new') { hint.innerHTML = (hint.hidden ? '' : hint.innerHTML + ' ') + 'Every job here is open now, so “hiring now” is not searched. <button class="linkbtn" type="button" data-newest="1">Show the newest first</button>'; hint.hidden = false; }
    if (!a) return;
    hint.innerHTML = (hint.hidden ? '' : hint.innerHTML + ' ') + 'Looking for a ready-made list? ' + a;
    hint.hidden = false;
  };
  // The search did not answer (the server is down or busy, or the connection dropped): say so, keep the filters, and offer the lists
  // that need no search. Never the list of every job instead: that was 22 MB.
  var fail = function (err) {
    if (err && (err.stale || err.name === 'AbortError')) return;
    clearTimeout(slow);
    found = []; got = 0; list.innerHTML = ''; list.removeAttribute('aria-busy'); more.hidden = true; more.disabled = false; hint.hidden = true; cap.hidden = true;
    // one message: the panel below says it and offers "Try again"; the count line says it only where the panel is missing
    count.textContent = down ? '' : navigator.onLine === false ? 'You are offline.' : 'Search is not answering right now.';
    if (down) {
      $('srch-down-t').innerHTML = (navigator.onLine === false ? 'No connection, so this search cannot be listed. ' : 'Our search is not answering for a moment, so this search cannot be listed. ') +
        '<button class="linkbtn" type="button" data-retry="1">Try again</button> or browse the lists below.';
      down.hidden = false;
    }
    if (pane) pane.innerHTML = '<p class="pane-empty">No job selected.</p>';
  };
  if (down) down.addEventListener('click', function (ev) { if (ev.target.getAttribute && ev.target.getAttribute('data-retry')) run(); });
  var run = function () {
    var qs = query();
    var active = [cat, lvl, loc, city, sal, age, perk, kind, shf, etype].filter(function (el) { return el && el.value; }).length + [fRemote, fHybrid, fEntry, fCrypto, fAny, oldOn].filter(function (el) { return el && el.checked; }).length + (xlOf().length ? 1 : 0) + (coOne.value ? 1 : 0) + skills.length;
    if (ftoggle) ftoggle.textContent = 'Filters' + (active ? ' (' + active + ')' : '');
    if (fwrap) {                                  // the filter bar: a chosen filter is a filled pill, "Clear all" shows only when one is chosen,
      fwrap.classList.toggle('has-on', active > 0);  // and "All filters" counts the chosen ones it hides
      [cat, lvl, loc, city, sal, age, perk, kind, shf, etype].forEach(function (el) { if (el) el.classList.toggle('on', !!el.value); });
      var mfs = fwrap.querySelector('.morefilters summary');
      var hid = [perk, kind, shf].filter(function (el) { return el && el.value; }).length + [oldOn, fTi].filter(function (el) { return el && el.checked; }).length + (xlOf().length ? 1 : 0) + skills.length;
      if (mfs) mfs.setAttribute('data-n', hid ? String(hid) : '');
    }
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);       // keep #alert-search-h (site.js jumps to it once the list has settled)
    if (qs) H.set('hrn_lastq', { qs: qs, label: describe() });
    saveBtn.textContent = 'Save this search'; saveBtn.disabled = false;
    paintApplied();
    hint.hidden = true; hint.innerHTML = '';
    // nothing chosen: the first page that came with the page, no request at all. It lists every country's remote jobs, so with "Remote open to
    // India" ticked the list is asked for, as "Show more" always asked (25 Dec 2026: rows 1-50 were of the one list and 51-100 of the other)
    var ready = !qs && first && !muted();
    if (ready && !(fRc && fRc.checked && rcCC)) {
      if (ctl) try { ctl.abort(); } catch (e) {}
      asked++; show(first, false); return;
    }
    list.setAttribute('aria-busy', 'true'); more.hidden = true; cap.hidden = true;
    clearTimeout(slow); slow = setTimeout(function () { count.textContent = 'Searching…'; }, 400);
    askTwice(qs, 0).then(function (d) {
      // 24 Dec 2026, a visitor's walk: a link from ChatGPT ("frontend engineer, remote, entry-level") opened in India with three jobs, then our own
      // "open to India" emptied the list. When only that default leaves nothing, the jobs stay and a line says where they stand.
      var say = function (all) {
        hint.innerHTML = 'No remote job for this search says that it is open to ' + H.esc(rcName || 'your country') + '. ' + (all.total === 1 ? 'This one names' : 'These name') + ' other countries, or none: check the place before you apply.' + (hint.hidden ? '' : ' ' + hint.innerHTML);
        hint.hidden = false;
      };
      var free = function (all) { all.without = {}; all.near = null; };          // the links of a list without the country would ask for it again
      if (rcFree === qs) free(d);
      if (d.total || !(fRemote.checked && fRc && fRc.checked && rcCC) || rcSaid || rcHand) { show(d, false); if (rcFree === qs && d.total && !d.fuzzy) say(d); return; }
      fRc.checked = false;
      return askTwice(qs, 0).then(function (all) {
        if (!all.total || all.fuzzy) { fRc.checked = true; show(d, false); return; }
        rcFree = qs; paintApplied(); free(all); show(all, false); say(all);
      }, function (err) {                                       // the second question failed: the answer to the first one stays
        if (err && (err.stale || err.name === 'AbortError')) throw err;
        fRc.checked = true; show(d, false);
      });
    }).then(null, function (err) {
      if (ready && !(err && (err.stale || err.name === 'AbortError'))) {          // the page's own first rows are better than none: every country's, and "Show more" goes on with those
        asked++; fRc.checked = false; rcFree = qs; paintApplied(); show(first, false); return;
      }
      return fail(err);
    });
  };
  // Nothing found: say which single filter stands in the way and how many jobs appear without it, one click each (the server counts them).
  var hint = document.createElement('p'); hint.className = 'relax'; hint.hidden = true; list.parentNode.insertBefore(hint, list);
  // Applied filters as chips: one click on a chip removes that filter; "Clear all" removes every one.
  // (21 Dec 2026) they stand in the head of the results; the words typed are not repeated there: the box above holds them.
  var applied = document.createElement('p'); applied.className = 'applied'; applied.hidden = true;
  if (made) made.insertBefore(applied, made.firstChild); else list.parentNode.insertBefore(applied, hint);
  var paintApplied = function () {
    var items = [];
    if (q.value.trim()) items.push(['q', '“' + q.value.trim() + '”']);
    [['cat', cat], ['lvl', lvl], ['loc', loc], ['sal', sal], ['age', age], ['perk', perk], ['kind', kind], ['shift', shf], ['etype', etype]].forEach(function (x) { if (x[1] && x[1].value) items.push([x[0], text(x[1])]); });
    if (city.value.trim()) items.push(['city', city.value.trim()]);
    if (coOne.value) items.push(['co', 'At ' + coOne.value]);
    [['remote', fRemote, fRc && fRc.checked && rcCC && rcName ? 'Remote, open to ' + rcName : 'Remote'], ['hybrid', fHybrid, 'Hybrid'], ['entry', fEntry, 'Entry-level'], ['crypto', fCrypto, 'Crypto'], ['any', fAny, 'Work from anywhere'], ['old', oldOn, 'With roles open 90+ days']].forEach(function (x) { if (x[1] && x[1].checked) items.push([x[0], x[2]]); });
    if (xlOf().length) items.push(['xl', 'No ' + xlOf().join(', ').toLowerCase()]);
    skills.forEach(function (s) { items.push(['skill:' + s, s]); });
    var said = items.filter(function (x) { return x[0] !== 'q' && x[0] !== 'old'; });
    if (fFresh && fReal) fFresh.checked = fReal.checked;
    applied.innerHTML = said.map(function (x) { return '<button class="achip" type="button" data-rm="' + H.esc(x[0]) + '" aria-label="Remove filter: ' + H.esc(x[1]) + '">' + H.esc(x[1]) + '<span aria-hidden="true">×</span></button>'; }).join('') +
      (said.length > 1 || (said.length && q.value.trim()) ? '<button class="linkbtn" type="button" data-rm="*">Clear all</button>' : '');
    applied.hidden = !said.length;
    if (made && lq) lq.hidden = !!items.length;
    paintHead();
    // The email alert below the list keeps only words, field, place, remote and pay. Say which search it will send, and which chosen
    // filters it cannot keep, so a person who picked "Senior" is not promised senior jobs only.
    var af = document.querySelector('form[data-alert-search]');
    if (af) {
      var kept = [], lost = [];
      items.forEach(function (x) { (/^(q|cat|loc|sal)$/.test(x[0]) || x[0] === 'remote' ? kept : lost).push(x[1]); });
      // 23 Dec 2026: with no search the heading said "new jobs for this search" above the note "No search chosen yet": it names what is sent
      var hb = af.querySelector('h2 b'); if (hb) hb.textContent = kept.length ? 'new jobs for ' + kept.join(' · ') : 'the newest jobs of every kind';
      var ln = af.querySelector('[data-alert-lost]');
      if (!ln) { ln = document.createElement('p'); ln.className = 'note'; ln.setAttribute('data-alert-lost', ''); var rw = af.querySelector('.alertf-row'); if (rw) rw.parentNode.insertBefore(ln, rw); }
      ln.textContent = lost.length ? 'An alert keeps the words, field, place, remote and pay of this search. It does not keep: ' + lost.join(', ') + '.'
        : (kept.length ? '' : 'No search chosen yet, so this alert would send the newest jobs of every kind. Type words, or pick a field, place or pay at the top of the page, to narrow it.');
      ln.hidden = !ln.textContent;
    }
  };
  applied.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('[data-rm]'); if (!b) return;
    var k = b.getAttribute('data-rm');
    var boxes = { remote: fRemote, hybrid: fHybrid, entry: fEntry, crypto: fCrypto, any: fAny, real: fReal }, sels = { cat: cat, lvl: lvl, loc: loc, city: city, sal: sal, age: age, perk: perk, kind: kind, shift: shf, etype: etype, co: coOne };
    if (k === 'xl' || k === '*') xlBoxes.forEach(function (x) { x.checked = false; });
    if (k === '*' || k === 'old') { if (fReal) fReal.checked = true; }
    if (k === '*') { q.value = ''; skills = []; Object.keys(boxes).forEach(function (n) { if (boxes[n] && n !== 'real') boxes[n].checked = false; }); Object.keys(sels).forEach(function (n) { if (sels[n]) sels[n].value = ''; }); if (!sortTouched) sort.value = 'new'; }
    else if (k === 'q') { q.value = ''; if (!sortTouched) sort.value = 'new'; }
    else if (k.indexOf('skill:') === 0) skills = skills.filter(function (s) { return s !== k.slice(6); });
    else if (boxes[k]) boxes[k].checked = false; else if (sels[k]) sels[k].value = '';
    unsay(k); paintChips(); run();
  });
  // each filter as the visitor set it, for "without …" (search_page.py named(), word for word)
  var dropNames = function () {
    var in_ = function (t) { return t ? '“' + t + '”' : ''; }, of = function (el) { return el && el.value ? in_(text(el).replace(/^[\u{1F1E6}-\u{1F1FF}]{2}\s*/u, '').replace(/\s*\((?!country).*\)$/, '')) : ''; };
    return { q: 'the words “' + q.value.trim() + '”', cat: of(cat), lvl: of(lvl), loc: of(loc), city: in_(city.value.trim()), sal: sal.value === '1' ? '“Pay stated”' : of(sal), age: of(age), perk: of(perk), kind: of(kind), shift: of(shf) || 'the schedule', etype: of(etype) || 'the job type',          // said in the words ("part-time nurse")
      co: in_(coOne.value), remote: '“Remote”', hybrid: '“Hybrid”', xl: 'the levels left out', entry: '“Entry-level”', crypto: '“Crypto & web3”', any: '“Work from anywhere”', real: 'the 90-day limit', skills: in_(skills.join(' + ')) };
  };
  // Fewer than five jobs (25 Dec 2026: 90 of the 640 searches ChatGPT made in a day): the list goes on with the jobs of the same search without the
  // one filter that is given up most easily, under a line that says which; a click on it takes that filter off (search_page.py near_head() the same).
  var nearHead = function (d) {
    var names = dropNames(), but = function (k, t) { return '<button class="linkbtn" type="button" data-drop="' + k + '">' + t + '</button>'; }, n = d.near;
    var jobs = function (v) { return v.toLocaleString('en-US') + (v === 1 ? ' job' : ' jobs'); };
    var others = Object.keys(d.without || {}).filter(function (k) { return k !== n.drop && names[k]; }).slice(0, 3).map(function (k) { return but(k, 'Without ' + H.esc(names[k]) + ': ' + jobs(d.without[k])); });
    return '<li class="sx-near"><b>Close matches</b> <span>The same search without ' + H.esc(names[n.drop] || 'one filter') + ': ' + but(n.drop, jobs(n.total)) + '</span>' + (others.length ? ' <span class="sx-or">' + others.join(' ') + '</span>' : '') + '</li>';
  };
  // A typo: the server found nothing (or only a few) for the words as typed and listed the closest spelling instead; nothing at all:
  // the filters that stand in the way, with what is left without each.
  var relax = function (d) {
    var words = q.value.trim();
    if (d.fuzzy && total) {
      hint.innerHTML = (d.exact ? 'Only ' + d.exact + (d.exact === 1 ? ' job matches “' : ' jobs match “') + H.esc(words) + '” as typed' : 'Nothing for “' + H.esc(words) + '” as typed') +
        ': showing jobs for the closest spelling.';
      hint.hidden = false; return;
    }
    if (d.begun && total) {                                      // a word half written: the server read it as the beginning of a longer one
      hint.textContent = 'Showing jobs with words that begin with “' + words.split(/\s+/).pop() + '”.';
      hint.hidden = false; return;
    }
    if (total || !d.without || list.querySelector('.sx-near')) return;      // the line above the closest jobs offers the same
    var names = dropNames();                                     // in the server's order: the closest search first, the one without the words last
    var out = Object.keys(d.without).filter(function (k) { return names[k] && d.without[k] > 0; }).map(function (k) { return [d.without[k], k, names[k]]; });
    if (!out.length) return;
    hint.innerHTML = 'Nothing fits all of that. ' + out.slice(0, 4).map(function (x) {
      return '<button class="linkbtn" type="button" data-drop="' + x[1] + '">Without ' + H.esc(x[2]) + ': ' + x[0].toLocaleString('en-US') + (x[0] === 1 ? ' job' : ' jobs') + '</button>';
    }).join(' ');
    hint.hidden = false;
  };
  // the words that say a filter go with it: "remote nurse" without Remote is "nurse" (search_engine.py unsaid() the same)
  var SAID = { remote: /\bremote\b/gi, entry: /\bentry[- ]level\b/gi, etype: /\b(?:part|full)[- ]?time\b/gi,
    shift: /\b(?:night|3rd|third|overnight|graveyard|evening|2nd|second|swing|day|1st|first|morning|rotating)[- ]shifts?\b|\bweekends?(?:[- ](?:only|shifts?|work))?\b|\bflexible (?:hours|schedules?|work(?:ing)? hours)\b/gi };
  var unsay = function (k) { if (!SAID[k]) return; var t = q.value.replace(/\s+/g, ' ').replace(SAID[k], ' ').replace(/\s+/g, ' ').trim(); if (t || k !== 'shift') q.value = t; };
  var dropped = function (ev) {
    var fixQ = ev.target.getAttribute && ev.target.getAttribute('data-q');
    if (ev.target.getAttribute && ev.target.getAttribute('data-newest')) { sort.value = 'new'; sortTouched = true; run(); return; }
    if (fixQ) { q.value = fixQ; run(); return; }
    var k = ev.target.getAttribute && ev.target.getAttribute('data-drop'); if (!k) return;
    var boxes = { remote: fRemote, hybrid: fHybrid, entry: fEntry, crypto: fCrypto, any: fAny, real: fReal }, sels = { cat: cat, lvl: lvl, loc: loc, city: city, sal: sal, age: age, perk: perk, kind: kind, shift: shf, etype: etype, co: coOne };
    if (k === 'xl') xlBoxes.forEach(function (x) { x.checked = false; });
    if (k === 'q') q.value = ''; else if (k === 'skills') { skills = []; paintChips(); } else if (boxes[k]) boxes[k].checked = false; else if (sels[k]) sels[k].value = '';
    unsay(k); run();
  };
  hint.addEventListener('click', dropped);
  list.addEventListener('click', function (ev) { if (ev.target.closest('.sx-near')) { dropped(ev); scrollTo(0, Math.min(scrollY, count.getBoundingClientRect().top + scrollY - 90)); } });
  var timer;
  // typing a query switches to "best match" unless the visitor picked a sort order themselves; the server is asked once typing pauses
  q.addEventListener('input', function () { if (!sortTouched) sort.value = q.value.trim() ? 'rel' : 'new'; clearTimeout(timer); timer = setTimeout(run, 300); });
  sort.addEventListener('change', function () { sortTouched = true; });
  var ctimer; city.addEventListener('input', function () { clearTimeout(ctimer); ctimer = setTimeout(run, 400); });
  if (fRc) fRc.addEventListener('change', function () { rcHand = true; rcFree = null; });      // before run() below
  [cat, lvl, loc, sal, age, perk, kind, shf, etype, sort, fRemote, fHybrid, fEntry, fCrypto, fAny, fReal, fTi, fNosal, fRc].concat(xlBoxes).forEach(function (el) { if (el) el.addEventListener('change', run); });
  // words and companies the visitor never wants to see: remembered in this browser, applied to every list
  var drawMuted = function () {
    if (!xcos) return;
    var cos = Object.keys(H.mute.c);
    xcos.innerHTML = cos.length ? '<span class="flabel">Hidden companies</span>' + cos.map(function (c) { return '<button class="xchip" type="button" data-c="' + H.esc(c) + '" aria-label="Show ' + H.esc(c) + ' again">' + H.esc(c) + ' ×</button>'; }).join('') : '';
  };
  drawMuted();
  if (xcos) xcos.addEventListener('click', function (ev) {
    var b = ev.target.closest('.xchip'); if (!b) return;
    delete H.mute.c[b.getAttribute('data-c')]; H.saveMute(); drawMuted(); run();
  });
  var xtimer;
  if (xwords) xwords.addEventListener('input', function () {
    clearTimeout(xtimer);
    xtimer = setTimeout(function () {
      H.mute.w = xwords.value.toLowerCase().split(',').map(function (s) { return s.trim(); }).filter(function (s) { return s.length > 1; }).slice(0, 20);
      H.saveMute(); run();
    }, 400);
  });
  skillbar.addEventListener('click', function (ev) {
    var c = ev.target.closest('.chipbtn'); if (!c) return;
    var s = c.getAttribute('data-skill'), i = skills.indexOf(s);
    if (i >= 0) skills.splice(i, 1); else skills.push(s);
    paintChips(); run();
  });
  more.addEventListener('click', function () {                // the next 50 rows of the same search, never past the engine's limit; from two rows back, for a job may have closed above since
    if (got >= DEEPEST) { paintCap(); return; }
    more.disabled = true;
    askTwice(query(), Math.max(0, got - 2)).then(function (d) { show(d, true); }, function (err) {
      if (err && (err.stale || err.name === 'AbortError')) return;
      more.disabled = false;
      if (err && err.status === 400 && err.body && err.body.deepest > 0) { paintCap(Number(err.body.deepest)); return; }      // past the limit
      more.textContent = 'Could not load more. Try again';
    });
  });
  var clearBtn = $('fclear');
  if (clearBtn) clearBtn.addEventListener('click', function () {
    [cat, lvl, loc, city, sal, age, perk, kind, shf, etype, coOne].forEach(function (el) { if (el) el.value = ''; });
    [fRemote, fHybrid, fEntry, fCrypto, fAny].concat(xlBoxes).forEach(function (el) { if (el) el.checked = false; });
    if (fReal) fReal.checked = true;
    skills = []; paintChips(); run();
  });

  /* preview pane: on wide screens a click shows the job next to the list instead of leaving the page */
  var pane = $('pane'), wide = window.matchMedia('(min-width: 1240px)'), current = '', allCss = null;
  // This page's stylesheet is cut to the search page (build.cut_css, 26 Nov 2026); a job shown in the pane needs a job page's rules.
  // The first preview adds the whole style.css (the same rules in the same order, so the list's look does not change) and the job is
  // put in once it has arrived.
  var wholeCss = function () {
    if (allCss) return allCss;
    var cut = document.querySelector('link[rel="stylesheet"][href*="/css/"]');
    if (!cut) return (allCss = Promise.resolve());
    var l = document.createElement('link'), v = (cut.getAttribute('href') || '').match(/\?v=\w+/);
    l.rel = 'stylesheet'; l.href = H.base + '/style.css' + (v ? v[0] : '');
    allCss = new Promise(function (res) { l.onload = res; l.onerror = res; setTimeout(res, 8000); });
    document.head.appendChild(l);
    return allCss;
  };
  // The description scrolls inside the pane, and the Apply button left the view with it (2 Dec 2026). The job page's own small Apply card
  // (.jstick, left out of the pane until now) moves to the top of the pane and shows once that button has scrolled above it.
  var keepApply = function () {
    var card = pane.querySelector('.jstick'), bar = document.createElement('div');
    if (!card || !pane.querySelector('#apply')) return;
    bar.className = 'pbar'; card.classList.add('off'); bar.appendChild(card); pane.insertBefore(bar, pane.firstChild);
  };
  if (pane) pane.addEventListener('scroll', function () {
    var card = pane.querySelector('.pbar .jstick'), own = pane.querySelector('#apply');
    if (card && own) card.classList.toggle('off', own.getBoundingClientRect().bottom > pane.getBoundingClientRect().top);
  }, { passive: true });
  if (pane) pane.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.pane-copy'); if (!b) return;
    var link = pane.querySelector('.pane-open').href;                // whole address: https://…/job/…/
    var done = function () { b.textContent = 'Link copied'; setTimeout(function () { b.textContent = 'Copy job link'; }, 1800); };
    var ask = function () { window.prompt('Copy this link', link); };
    if (navigator.clipboard) navigator.clipboard.writeText(link).then(done, ask); else ask();
  });
  // With a keyboard (24 Dec 2026, a visitor's walk): Enter on a row left the focus there, 32 Tabs away from the posting beside it, and Escape in the
  // posting did nothing. Enter now moves into the posting; Escape, or the first thing in it, goes back to the row.
  var intoPane = function () { var h = pane.querySelector('.pane-h'); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } };
  var toRow = function () {
    var a = list.querySelector('.job.sel > a'); if (!a) return;
    a.focus({ preventScroll: true }); a.scrollIntoView({ block: 'center' });
  };
  if (pane) pane.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && !ev.defaultPrevented && !pane.querySelector('dialog[open]')) { ev.preventDefault(); toRow(); } });
  if (pane) pane.addEventListener('click', function (ev) { if (ev.target.closest && ev.target.closest('.pane-back')) toRow(); });
  var preview = function (a, keys) {
    var href = a.getAttribute('href');
    if (!pane || !href) return;
    if (href === current) { if (keys) intoPane(); return; }
    current = href;
    list.querySelectorAll('.job.sel').forEach(function (li) { li.classList.remove('sel'); });
    a.parentNode.classList.add('sel');
    var css = wholeCss();
    pane.classList.add('pane-wait'); pane.setAttribute('aria-busy', 'true');       // the job that was open stays on screen until the new one arrives: dim it so it is not taken for the selected one
    var ready = function () { if (current === href) { pane.classList.remove('pane-wait'); pane.removeAttribute('aria-busy'); } };
    fetch(href).then(function (r) { return r.text(); }).then(function (html) { return css.then(function () { return html; }); }).then(function (html) {
      if (current !== href) return;
      var main = new DOMParser().parseFromString(html, 'text/html').querySelector('main');
      if (!main) { ready(); return; }
      Array.prototype.forEach.call(main.querySelectorAll('h1'), function (h) {       // one H1 per page: the job's title becomes an H2 in the preview
        var h2 = main.ownerDocument.createElement('h2'); h2.className = 'pane-h'; h2.innerHTML = h.innerHTML; h.replaceWith(h2);
      });
      // the job's own page carries its JobPosting markup; a copy of it in a list of jobs is against Google's rules for job postings
      // ("must not be on a page that lists jobs"), so the words come without it (23 Dec 2026)
      Array.prototype.forEach.call(main.querySelectorAll('meta[itemprop],link[itemprop],script[type="application/ld+json"]'), function (x) { x.remove(); });
      Array.prototype.forEach.call(main.querySelectorAll('[itemscope],[itemprop],[itemtype],[itemid]'), function (x) {
        ['itemscope', 'itemprop', 'itemtype', 'itemid', 'itemref'].forEach(function (k) { x.removeAttribute(k); });
      });
      // the address bar holds the search, not the job: a job shown here had no link to send to somebody (23 Dec 2026)
      pane.innerHTML = '<button class="pane-back" type="button">Back to this job in the list</button><p><button class="pane-copy" type="button">Copy job link</button> <a class="pane-open" href="' + href + '">Open full page ↗</a></p>' + main.innerHTML;
      if (H.fitMine && H.fitMine()) { var ask = pane.querySelector('.fitask'); if (ask) ask.remove(); }      // already answered
      keepApply(); pane.scrollTop = 0; H.bindJob(pane); H.decorate(list); ready();
      if (keys) intoPane();
    }).catch(function () { ready(); pane.innerHTML = '<p class="pane-empty">Could not load this job. <a href="' + href + '">Open it in a new page</a>.</p>'; });
  };
  // Save a job, or leave it out of your searches, without opening it (2 Dec 2026, after Indeed's result rows): two buttons at the end of a
  // row on hover and keyboard focus. Touch screens keep the rows as they were (style.css, .ract).
  var ICON = { save: 'M7 4h10v16l-5-4-5 4z', hide: 'M6 6l12 12M18 6L6 18' };
  var paintRow = function (li) {
    var s = li.getAttribute('data-s'), st = H.jobState(s), t = li.querySelector('.jt').textContent, sv = li.querySelector('[data-act=save]'), hd = li.querySelector('.ract [data-act=hide]');
    sv.setAttribute('aria-pressed', st.saved ? 'true' : 'false'); sv.disabled = st.kept;
    sv.title = st.kept ? 'In My jobs' : st.saved ? 'Saved: click to remove' : 'Save job'; sv.setAttribute('aria-label', sv.title + ': ' + t);
    hd.title = 'Not interested'; hd.setAttribute('aria-label', 'Not interested: ' + t);
    var gone = li.querySelector('.rgone-t');
    if (st.hidden && !gone) { gone = document.createElement('p'); gone.className = 'rgone-t'; gone.innerHTML = 'Hidden from your searches. <button class="linkbtn" type="button" data-act="hide">Undo</button>'; li.appendChild(gone); }
    if (!st.hidden && gone) gone.remove();
    li.classList.toggle('rgone', st.hidden);
  };
  var rowActs = function () {
    Array.prototype.forEach.call(list.querySelectorAll('.job'), function (li) {
      var a = li.querySelector('a'), m = a && !li.querySelector('.ract') && (a.getAttribute('href') || '').match(/\/job\/([^\/]+)\/$/);
      if (!m || !li.querySelector('.jt') || !H.jobState) return;
      li.setAttribute('data-s', decodeURIComponent(m[1]));
      var box = document.createElement('span'); box.className = 'ract';
      box.innerHTML = ['save', 'hide'].map(function (k) { return '<button type="button" data-act="' + k + '"><svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true"><path d="' + ICON[k] + '"/></svg></button>'; }).join('');
      li.appendChild(box); paintRow(li);
    });
  };
  list.addEventListener('click', function (ev) {
    var b = ev.target.closest('[data-act]'), li = b && b.closest('.job'); if (!li) return;
    var s = li.getAttribute('data-s');
    if (b.getAttribute('data-act') === 'hide') {
      H.hideJob(s); paintRow(li);
      var to = li.classList.contains('rgone') ? li.querySelector('.rgone-t button') : li.querySelector('a'); if (to) to.focus({ preventScroll: true });
    } else {
      var j = found.filter(function (x) { return x[0] === s; })[0];
      if (j) { H.saveJob({ s: s, t: j[1], c: j[2], l: j[21] ? 1 : 0 }); paintRow(li); }
    }
  });
  document.addEventListener('hrn:jobs', function () { Array.prototype.forEach.call(list.querySelectorAll('.job[data-s]'), paintRow); });      // changed in another tab
  if (pane) pane.addEventListener('click', function (ev) {         // the open job's own Save, Applied and Not interested change its row too
    if (ev.target.closest('#save, #applied, #hide')) setTimeout(function () { Array.prototype.forEach.call(list.querySelectorAll('.job[data-s]'), paintRow); }, 0);
  });
  list.addEventListener('click', function (ev) {
    var a = ev.target.closest('.job > a');
    if (!a || !wide.matches || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button) return;
    ev.preventDefault(); preview(a, ev.detail === 0);
  });
  // Smart search: words that are really filters move out of the text box and into the filters, where the visitor can see and undo them.
  // "remote senior python jobs in berlin 150k" becomes: text "python", Remote, Senior, Berlin, $150K+.
  var places = Array.prototype.slice.call(loc.options).filter(function (o) { return o.value; }).map(function (o) {
    var t = o.text.replace(/^[\u{1F1E6}-\u{1F1FF}]{2}\s*/u, '').toLowerCase(), names = [t];
    t.split(' & ').forEach(function (part) { names.push(part.replace(/^the /, '')); });
    if (/, [a-z]{2}$/.test(t)) names.push(t.replace(/, [a-z]{2}$/, ''));         // "New York, NY" is typed "new york"
    ({ 'united-states': ['usa', 'united states', 'the us', 'america'], 'united-kingdom': ['uk', 'britain', 'england', 'united kingdom'], 'san-francisco': ['san francisco', 'bay area', 'sf'],
       'new-york': ['new york', 'nyc', 'ny', 'new york city'], 'washington-dc': ['washington dc', 'dc'], 'uae': ['dubai', 'uae', 'emirates', 'united arab emirates'],
       // a metro area by the names people give it (each list holds its whole metro area, metros.py; search_engine.PLACE_ALIAS the same)
       'dallas': ['dfw', 'dallas fort worth', 'dallas-fort worth', 'dallas/fort worth'], 'minneapolis': ['minneapolis', 'twin cities', 'st. paul', 'st paul', 'saint paul'],
       'philadelphia': ['philly'] }[o.value] || []).forEach(function (a) { names.push(a); });
    return { v: o.value, names: names.filter(function (x, i, a) { return x.length > 1 && a.indexOf(x) === i; }) };
  });
  var rxEsc = function (x) { return x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); };
  // the cities in today's postings (the build counts them into the City box's suggestions)
  var cityNames = Array.prototype.map.call(($('city-list') || { options: [] }).options, function (o) { return o.value.toLowerCase(); });
  var noteNow = false;                       // "hiring now" was typed and dropped: say so above the list (21 Dec 2026)
  var wantNear = false, nearGo = null;       // "jobs near me" typed in the box: the visitor's country (from the time zone), not the word "me"
  var smart = function () {
    var text = ' ' + q.value + ' ', took = false;
    var take = function (rx, fn) { if (rx.test(text)) { text = text.replace(rx, ' '); fn(); took = true; } };
    if (q.value.trim()) noteNow = false;
    take(/\b(?:work(?:ing)? from anywhere|anywhere in the world|worldwide)\b/i, function () { fAny.checked = true; fRemote.checked = true; });
    // "100% remote", "remote-first", "remote only", "remote friendly", "remote work jobs": the extra word only restates Remote; left in the words it cut the list
    // to postings that contain it ("100%" or "first" matches almost nothing)
    take(/\b(?:(?:100\s?%|fully|completely|totally|entirely)[- ])?remote(?:ly)?(?:[- ](?:only|first|based|friendly|work(?=\s+(?:jobs?|roles|positions?|opportunit(?:y|ies)|openings?)\b|\s*$)))?(?!\w)/i, function () { fRemote.checked = true; });
    // "work from home jobs", "wfh", "telecommute": the same wish as Remote. As plain words they listed whatever carried the phrase
    // (agency posts titled "Work From Home Sales" first); as the Remote filter they list remote jobs, and show a chip to undo.
    // "work at home" and "work-from-home" are the same wish. A bare "from home" counts too: "remote jobs from home" took Remote first and left "from home" behind as two plain words (50 jobs, not hundreds)
    take(/\b(?:(?:work(?:ing)?[- ])?from[- ]home|work(?:ing)?[- ]at[- ]home|wfh|telecommut(?:e|ing|er))\b/i, function () { fRemote.checked = true; });
    // "warehouse jobs hiring now": "hiring now" says how the visitor feels, not what the posting says. As plain words it cut 16,631 warehouse
    // jobs to 1,078 (and with "no experience" to 16, none of them a warehouse job), so the phrase is dropped; every open job is hiring now
    take(/\b(?:(?:now|currently|actively|urgently|immediately) hiring|hiring (?:now|today|immediately|urgently|asap))\b/i, function () { noteNow = true; });
    // "latest nurse jobs", "newest remote jobs", "recently posted": the visitor wants the newest first, which the Sort menu already does; as plain words
    // "newest nurse" listed 117 of 58,113 nurse jobs and "latest nurse" 841 (only postings that contain that word). "new jobs" / "new roles" count too, a bare "new" does not ("new york")
    take(/\b(?:latest|newest|most recent|(?:recently|just|freshly) (?:posted|added|listed)|(?:brand[- ])?new(?=\s+(?:jobs?|roles|positions?|openings?|vacanc(?:y|ies))\b))\b/i, function () { sort.value = 'new'; sortTouched = true; });
    // "high paying nurse jobs", "best paid developer roles": the visitor wants the best pay first, which the Sort menu's "Highest salary" does; as plain
    // words "high paying" only found postings that contain those two words, and none of them is about pay
    take(/\b(?:highest|best|top|high|higher|well)[- ](?:paying|paid|pay|salary|salaries)\b/i, function () { sort.value = 'sal'; sortTouched = true; });
    if (fHybrid) take(/\bhybrid\b/i, function () { fHybrid.checked = true; });
    // "jobs for 16 year olds": postings never say "year olds", so the words found 329 jobs with no link to age; a teenager's age (14-19) asks for the
    // same jobs as "jobs for teens"
    take(/\b(?:aged? )?(?:1[4-9])[- ]?(?:years?[- ]?olds?|yrs?[- ]?olds?|y\/o)(?= |$)/i, function () { text += ' teens '; });
    // "teenager jobs", "jobs for teenagers", "teenage jobs", "teen jobs", "high schoolers": the same wish as "teens" (471 jobs), but as plain words they
    // found 51, 20, 215 and 125; a teenager's own words now ask for the same list
    take(/\b(?:teen|teenagers?|teenaged?|(?:high[- ]?)schoolers?)\b/i, function () { text += ' teens '; });
    // "under 18 jobs", "jobs for under 16s", "17 and under": the same wish; as plain words "under 18" matched 5,559 unrelated postings
    take(/\b(?:(?:aged? )?under[- ](?:1[5-9]|eighteen)s?|1[4-7] (?:and|or) (?:under|younger))(?!\w|\s*(?:hours?|hrs?|h\b|min|%|\/))/i, function () { text += ' teens '; });
    take(/\b(?:(?:near|close to|around) (?:me|my (?:area|location|home))|nearby|in my area)\b/i, function () { wantNear = true; });
    // "graduate scheme / programme / trainee" and "for beginners" mean the same wish; as plain words "scheme finance" and "beginners" found 58 and 17 jobs
    take(/\b(?:entry[- ]level|new[- ]grad(?:uate)?s?|graduate(?: (?:scheme|programme|program|trainee|trainees))?|(?:for )?beginners?|first[- ]job)\b/i, function () { fEntry.checked = true; });
    // "no experience" asked for the entry-level list, whose first job said "Asks 1+ year" (24 Dec 2026): now for the postings that say none is needed
    take(/\b(?:(?:with |requiring )?no (?:work |prior |previous )?experience(?: (?:is )?(?:needed|required|necessary))?|without (?:any )?experience)\b/i, function () { if (kind && !kind.value) kind.value = 'no-experience-jobs'; if (!kind || !kind.value) fEntry.checked = true; });
    // LinkedIn's search reads a plain sentence ("entry level design jobs in the US", 20 Nov 2026): the same here for the type of work,
    // how recent, the perks and "pay listed", each only when its filter is still empty
    // "night shift nurse", "weekend cashier", "warehouse 2nd shift" (24 Dec 2026): as plain words they found every posting that speaks of a shift
    // differential for nights; the menu "Schedule" holds the postings whose own hours they are (shifts.py; search_engine.SHIFT_SAID the same)
    if (shf && !shf.value) [['night', /\b(?:night|3rd|third|overnight|graveyard)[- ]shifts?\b/i], ['evening', /\b(?:evening|2nd|second|swing)[- ]shifts?\b/i], ['day', /\b(?:day|1st|first|morning)[- ]shifts?\b/i],
      ['rotating', /\brotating[- ]shifts?\b/i], ['weekend', /\bweekends?(?:[- ](?:only|shifts?|work))?\b/i], ['flex', /\bflexible (?:hours|schedules?|work(?:ing)? hours)\b/i]].forEach(function (x) {
      if (!shf.value) take(x[1], function () { shf.value = x[0]; });
    });
    if (!etype.value) {
      take(/\bpart[- ]?time\b/i, function () { etype.value = 'Part-time'; });
      take(/\bfull[- ]?time\b/i, function () { etype.value = 'Full-time'; });
      take(/\b(?:contract|freelance|contractor)(?=\s+(?:jobs?|roles?|work|gigs?|positions?)\b|\s*$)/i, function () { etype.value = 'Contract'; });
    }
    if (!age.value) {
      take(/\b(?:posted\s+)?(?:today|in the (?:last|past) 24 hours|(?:last|past) 24 hours)\b/i, function () { age.value = '1'; });
      take(/\b(?:posted\s+)?(?:in the )?(?:last|past) (?:3|three) days\b/i, function () { age.value = '3'; });
      take(/\b(?:posted\s+)?(?:this|in the (?:last|past)|(?:last|past)) week\b|\b(?:posted\s+)?(?:in the )?(?:last|past) 7 days\b/i, function () { age.value = '7'; });
      take(/\b(?:posted\s+)?(?:this|in the (?:last|past)|(?:last|past)) month\b|\b(?:posted\s+)?(?:in the )?(?:last|past) 30 days\b/i, function () { age.value = '30'; });
    }
    if (!perk.value) {
      take(/\b(?:with |offering )?(?:(?:h-?1b|us|u\.s\.) )?(?:visa sponsorship|sponsor(?:s|ing)? (?:a |your )?(?:visa|h-?1b)s?|h-?1b (?:visa )?sponsorship|h-?1b visas?)\b/i, function () { perk.value = 'Visa sponsorship'; });
      take(/\b(?:with |offering )?relocation(?: support| assistance| package| help)?\b/i, function () { perk.value = 'Relocation support'; });
      take(/\b(?:with (?:a )?)?(?:4|four)[- ]day (?:work ?)?weeks?\b/i, function () { perk.value = '4-day week'; });
      take(/\b(?:with )?unlimited (?:pto|vacation|paid time off)\b/i, function () { perk.value = 'Unlimited PTO'; });
      take(/\b(?:no (?:college )?degree(?: required| needed)?|without (?:a )?(?:college )?degree)\b/i, function () { perk.value = 'No degree required'; });
      take(/\b(?:with )?(?:paid )?parental leave\b/i, function () { perk.value = 'Parental leave'; });
      // "startup jobs with equity", "stock options", "learning budget", "home office stipend": the Perk filter has them; as plain words they only matched postings
      // that repeat the phrase. A bare "equity" is left alone ("equity analyst", "private equity" are job titles).
      take(/\b(?:(?:with|offering|including) (?:(?:some|company|startup) )?equity|equity (?:compensation|package|grants?)|(?:with |offering )?(?:employee )?stock options)\b/i, function () { perk.value = 'Equity'; });
      take(/\b(?:with |offering )?(?:learning|education|training|professional development|l&d) (?:budget|stipend|allowance)\b/i, function () { perk.value = 'Learning budget'; });
      take(/\b(?:with |offering )?(?:home[- ]office|wfh|remote work) (?:stipend|allowance|budget)\b/i, function () { perk.value = 'Home office stipend'; });
      take(/\b(?:with |offering )?tuition (?:reimbursement|assistance|support|benefits?)\b/i, function () { perk.value = 'Tuition assistance'; });
      take(/\b(?:with |offering )?student loan (?:repayment|assistance|help|support|benefits?)\b/i, function () { perk.value = 'Student loan help'; });
    }
    if (!lvl.value) {
      take(/\b(?:internships?|interns?)\b/i, function () { lvl.value = 'Intern'; });
      take(/\b(?:junior|jr\.?)(?=\s)/i, function () { lvl.value = 'Junior'; });
      take(/\b(?:senior|sr\.?)(?=\s)/i, function () { lvl.value = 'Senior'; });
    }
    var salWas = sal.value;
    if (!sal.value) {                // "$20 an hour", "over $25/hr": the hourly options (data-h, the dollars an hour)
      // also without the dollar sign ("25/hr", "18 an hour") and as a range ("$15-20/hr", "$20 - $25 per hour": the lower figure picks the option, the range goes out of the words)
      var mh = text.match(/(?:\b(?:over|above|from|min(?:imum)?|at least|more than|paying|earning|making|starting at)\s+)?(?:\$\s?(\d{1,3}(?:\.\d{1,2})?)(?:\s?(?:-|–|—|to)\s?\$?\s?\d{1,3}(?:\.\d{1,2})?)?|\b(\d{1,3}(?:\.\d{1,2})?)(?:\s?(?:-|–|—|to)\s?\d{1,3}(?:\.\d{1,2})?)?)\+?(?:\s?(?:dollars?|bucks|usd)\b)?\s*(?:\/\s*(?:hour|hr|h)\b|(?:an|per|a)\s+hour\b|hourly\b)\+?/i);
      if (mh) {
        var wantH = Number(mh[1] || mh[2]), bestH = '';
        Array.prototype.forEach.call(sal.options, function (o) { var h = Number(o.getAttribute('data-h')); if (h && h <= wantH) bestH = o.value; });
        // above the top hourly option ($35/h+) the yearly ones fit better: "$50 an hour" is about $104K a year, so $100K+, not $35/h+ (2080 working hours a year)
        if (wantH > 35) Array.prototype.forEach.call(sal.options, function (o) { var v = Number(o.value); if (!o.getAttribute('data-h') && v >= 50000 && v <= wantH * 2080 && (!bestH || v > Number(bestH))) bestH = o.value; });
        if (bestH) { sal.value = bestH; text = text.replace(mh[0], ' '); took = true; }
      }
    }
    if (!sal.value) {                // "$5,000 a month", "8k per month", "4000 monthly": a month is read as twelve, then the nearest yearly option at or under it
      var mm_ = text.match(/(?:\b(?:over|above|from|min(?:imum)?|at least|more than|paying|earning|making|starting at)\s+)?(?:\$\s?(\d{1,2}(?:,\d{3}|\d{3})|\d{1,2})\s?(k)?|\b(\d{1,2}(?:,\d{3}|\d{3}))\b|\b(\d{1,2})\s?(k)\b)\+?\s*(?:\/\s*(?:month|mo)\b|\b(?:an?|per|each)\s+month\b|\bmonthly\b)/i);
      if (mm_) {
        var amt_ = Number((mm_[1] || mm_[3] || mm_[4] || '').replace(',', ''));
        if (mm_[2] || mm_[5]) amt_ *= 1000;
        var wantY = amt_ * 12, bestY = '';
        if (wantY) Array.prototype.forEach.call(sal.options, function (o) { var v = Number(o.value); if (v >= 1000 && v <= wantY && (!bestY || v > Number(bestY))) bestY = o.value; });   // the hourly options count too: $4,000 a month is about $23 an hour, so "$20/h+"
        if (bestY) { sal.value = bestY; text = text.replace(mm_[0], ' '); took = true; }
      }
    }
    if (!sal.value) {                // "$1,200 a week", "800 per week", "$900/wk": a week is read as fifty-two, then the nearest yearly option at or under it
      var mw_ = text.match(/(?:\b(?:over|above|from|min(?:imum)?|at least|more than|paying|earning|making|starting at)\s+)?(?:\$\s?(\d{1,2}(?:,\d{3})|\d{2,5})|\b(\d{1,2},\d{3}|\d{3,5})\b)\+?\s*(?:\/\s*(?:week|wk)\b|\b(?:an?|per|each)\s+week\b|\bweekly\b)/i);
      if (mw_) {
        var wantW = Number((mw_[1] || mw_[2] || '').replace(',', '')) * 52, bestW = '';
        if (wantW) Array.prototype.forEach.call(sal.options, function (o) { var v = Number(o.value); if (v >= 1000 && v <= wantW && (!bestW || v > Number(bestW))) bestW = o.value; });
        if (bestW) { sal.value = bestW; text = text.replace(mw_[0], ' '); took = true; }
      }
    }
    // "401k", "401(k)", "403b": a retirement plan, not a $401K pay; set aside while the pay is read, put back after
    var planKeep = [];
    text = text.replace(/\b(?:401|403|457)\s?\(?[kb]\)?(?![\w])/gi, function (x) { planKeep.push(x); return ' \u0001' + (planKeep.length - 1) + '\u0001 '; });
    if (!sal.value) {
      // "80k", "$80,000", "80,000 a year", and a bare "80000" when a word like "over", "at least" or "salary" comes before it
      var yr = '(?:\\s*(?:\\/|\\b(?:an?|per)\\s+)\\s*(?:year|yr|annum)\\b|\\s+(?:yearly|annually)\\b)?';
      var m = text.match(new RegExp('(?:\\b(?:over|above|from|min(?:imum)?|at least|more than|paying|earning|making|starting at)\\s+)?(?:\\$?\\s?(\\d{2,3})\\s?k\\b|\\$\\s?(\\d{2,3}),?000\\b|\\b(\\d{2,3}),000\\b)\\+?' + yr, 'i'))
        || text.match(new RegExp('\\b(?:(?:annual |yearly )?(?:salary|pay|wage)(?: of)?|over|above|from|min(?:imum)?|at least|more than|paying|earning|making|starting at)\\s+\\$?\\s?(\\d{2,3})000\\b\\+?' + yr, 'i'));
      if (m) {
        var want = Number(m[1] || m[2] || m[3]) * 1000, best = '';
        Array.prototype.forEach.call(sal.options, function (o) { var v = Number(o.value); if (v >= 1000 && v <= want && !o.getAttribute('data-h')) best = o.value; });
        if (best) {
          // a range "100k-150k", "$100k - $150k", "100k to 150k": the lower figure picks the pay filter, and the upper one goes with it (left in,
          // "-150k" was searched as a word and found nothing)
          var tail = text.slice(m.index + m[0].length).match(/^\s*(?:-|\u2013|\u2014|to)\s*\$?\s?\d{2,3}(?:\s?k\b|,000\b)\+?(?:\s*(?:\/|\b(?:an?|per)\s+)\s*(?:year|yr|annum)\b|\s+(?:yearly|annually)\b)?/i);
          sal.value = best; text = text.replace(m[0] + (tail ? tail[0] : ''), ' '); took = true;
        }
      }
    }
    text = text.replace(/ ?\u0001(\d+)\u0001 ?/g, function (x, i) { return ' ' + planKeep[Number(i)] + ' '; });
    // "react developer remote salary 120k": once an amount from the words has picked the pay filter, a bare "salary" / "salaries" / "wage" /
    // "paying" beside it only restates it; left in the words it cut 19 jobs from hundreds (only when the amount came from this text, so a
    // "salary analyst" with no amount is untouched)
    if (!salWas && sal.value && sal.value !== '1') text = text.replace(/\b(?:annual\s+|yearly\s+|hourly\s+)?(?:salary|salaries|wages?|paying|pays?)\b/gi, ' ');
    take(/\b(?:with|showing|that (?:show|list|state)s?)\s+(?:the\s+)?(?:salary|salaries|pay)(?:\s+(?:listed|stated|shown|included))?\b|\b(?:salary|pay)\s+(?:listed|stated|shown|included)\b/i, function () { if (!sal.value) sal.value = '1'; });
    // a place typed with "in" / "near" / "at" is the newest thing the visitor said, so it replaces a place chosen earlier (a Texas left
    // over from the last search must not hide "software engineer in new york"); a bare place name only fills an empty Location
    // "us" for the country (22 Dec 2026: "remote support us" listed the Philippines and India first): as the first or last word, or as
    // "us-based" / "us only"; anywhere else it may be the word "us" ("join us"). "remote" is taken out above. search_engine.read_query the same.
    if (!loc.value) {
      var usRx = /^\s*(?:(?:in|near|across)\s+)?(?:the\s+)?us(?:[- ](?:based|only))?(?=\s)|\s(?:(?:in|near|across)\s+)?(?:the\s+)?us(?:[- ](?:based|only))?\s*$|\bus[- ](?:based|only)\b/i;
      if (usRx.test(text) && text.replace(usRx, ' ').trim()) { loc.value = 'united-states'; text = text.replace(usRx, ' '); took = true; }
    }
    var hadLoc = !!loc.value;
    {
      var hit = null;
      places.forEach(function (p) { p.names.forEach(function (nm) {
        var rx = new RegExp('(?:\\b(?:in|near|at)\\s+)?\\b' + rxEsc(nm) + '\\b', 'i'), mm = text.match(rx);
        if (mm && hadLoc && !/^(?:in|near|at)\s/i.test(mm[0])) return;
        if (mm && (!hit || mm[0].length > hit.len)) hit = { v: p.v, rx: rx, len: mm[0].length };
      }); });
      if (hit) { if (hadLoc && loc.value !== hit.v) city.value = ''; loc.value = hit.v; text = text.replace(hit.rx, ' '); took = true; }
    }
    if (wantNear && !loc.value && nearGo) nearGo();
    if (!loc.value && !city.value.trim() && cityNames.length) {
      var cm = text.match(/\b(?:in|near|at)\s+([a-z][a-z .'-]{1,38}?)\s*$/i);
      if (cm && cityNames.indexOf(cm[1].trim().toLowerCase()) >= 0) { city.value = cm[1].trim(); text = text.replace(cm[0], ' '); took = true; }
    }
    if (took || /\b(?:jobs?|roles|positions?|vacanc(?:y|ies)|openings?)\b/i.test(text)) {
      text = text.replace(/\b(?:jobs?|roles|positions?|vacanc(?:y|ies)|openings?)\b(?:\s+(?:for|at|with|in)\b)?/gi, ' ').replace(/\s+(?:in|at|near|for|with|and|paying|that pay)\s*$/i, ' ').replace(/^\s*(?:in|at|near|for|with|and)\s+/i, ' ');
      q.value = text.replace(/\s+/g, ' ').trim();
    }
    return took;
  };
  var form = $('qform'); if (form) form.addEventListener('submit', function (ev) { ev.preventDefault(); clearTimeout(timer); smart(); run(); });
  q.addEventListener('change', function () { if (smart()) { clearTimeout(timer); run(); } });
  saveBtn.addEventListener('click', function () {
    var all = H.get('hrn_searches', []), qs = query();
    if (!all.some(function (s) { return s.qs === qs; })) all.unshift({ qs: qs, label: describe(), seen: H.today() });
    H.set('hrn_searches', all.slice(0, 30));
    saveBtn.textContent = 'Saved to My jobs ✓'; saveBtn.disabled = true;
  });
  if (!sortTouched && q.value.trim()) sort.value = 'rel';
  // Near you: one click narrows the list to the visitor's country (taken from the time zone, or the place they picked on the home page)
  fetch(H.base + '/data/geo.json').then(function (r) { return r.json(); }).then(function (G) {
    var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    var cc0 = H.get('hrn_place', '') || G.tz[tz] || '', c = G.c[cc0];
    if (fRc && cc0 && G.c[cc0]) {        // "hide remote jobs closed to my country": on by default, and the label names the country
      var fresh = !rcCC;
      if (!rcCC) rcCC = cc0;
      if (!rcSaid) { H.set('hrn_cc', cc0); H.set('hrn_ccn', G.c[cc0][0]); rcName = G.c[cc0][0]; }
      $('f-rc-l').textContent = 'Remote open to ' + (G.c[rcCC] || G.c[cc0])[0]; $('f-rc-w').title = 'Hide remote jobs that are closed to this country';
      $('f-rc-w').hidden = false;
      if (fresh && !rcOff) { fRc.checked = true; rcTick(); if (fRc.checked || list.querySelector('.sx-near') || !hint.hidden || list.getAttribute('aria-busy') === 'true') run(); }               // first visit: the list again, now for this country, or the counts of "without Dallas", also when that answer is still on its way
    }
    if (!c || !c[1] || !c[2] || !Array.prototype.some.call(loc.options, function (o) { return o.value === c[1]; })) return;
    var b = document.createElement('button'); b.type = 'button'; b.className = 'linkbtn nearbtn';
    // no figure here: the country's own total counts what this list leaves out, and stood higher than the whole list (701,220 of 652,048; 24 Dec 2026)
    b.textContent = 'Near you: only ' + c[0];
    b.addEventListener('click', function () { loc.value = c[1]; run(); b.hidden = true; });
    nearGo = function () { loc.value = c[1]; b.hidden = true; };
    if (wantNear && !loc.value) { nearGo(); run(); }       // "near me" was typed before the country was known
    b.hidden = !!loc.value;
    loc.addEventListener('change', function () { b.hidden = !!loc.value; });
    if (made) made.appendChild(b); else count.parentNode.insertBefore(b, count.nextSibling);
  }).catch(function () {});
  var sp = new URLSearchParams(location.search), wh = sp.get('where');          // the "where" field of the home page search
  // "Berlin, Germany", "Austin, TX", "Sydney, Australia": a city and what it lies in, as every address is written. The first part is the
  // place; a later part that is a country or region of the menu narrows it ("Sydney" inside Australia) and any other (a state's letters)
  // is dropped. Before (9 Dec 2026) the pieces went into the words, so "cook" + "Berlin, Germany" searched for the word "Germany" and
  // found nothing, and "Sydney, Australia" lost the city.
  var whParts = wh ? wh.split(',').map(function (x) { return x.trim(); }).filter(Boolean) : [];
  var placeOf = function (t) {
    t = (t || '').toLowerCase().replace(/\s+/g, ' ');
    return places.filter(function (p) { return p.names.indexOf(t) >= 0; })[0] || null;
  };
  if (wh && whParts.length > 1 && !loc.value && !city.value) {
    var town = whParts[0], rest = whParts.slice(1), remoteFirst = /^(?:fully[- ])?remote$/i.test(town);          // not "first", which is the page's own first list
    var pFirst = placeOf(town), pRest = null;
    rest.forEach(function (x) { if (!pRest && placeOf(x)) pRest = placeOf(x); });
    if (remoteFirst) { fRemote.checked = true; if (pRest) loc.value = pRest.v; }
    else if (pFirst) loc.value = pFirst.v;
    else if (pRest && /^[a-z][a-z .'-]{1,38}$/i.test(town)) { loc.value = pRest.v; city.value = town; }
    wh = loc.value || city.value || remoteFirst ? '' : town;     // a place the menu does not know: its first part is searched as before
  }
  if (wh) q.value = (q.value + ' in ' + wh).trim();
  // The place as other job sites write it in an address (location=, l=), or a loc= the menu does not have ("Austin, TX"): it was dropped
  // without a word (2 Dec 2026). A place of the menu is chosen there; any other is searched as a city or state the visitor typed.
  var said = (sp.get('location') || sp.get('l') || (f0.loc && !loc.value ? f0.loc.replace(/-/g, ' ') : '')).trim().slice(0, 60);
  if (said && !wh && !loc.value && !city.value) {
    var low = said.toLowerCase(), known = places.filter(function (p) { return p.names.some(function (nm) { return nm.toLowerCase() === low; }); })[0];
    if (known) loc.value = known.v; else if (low === 'remote') fRemote.checked = true; else city.value = said;
  }
  if (q.value) smart();              // a query typed on the home page arrives here as text: read the filters out of it
  run();
})();
