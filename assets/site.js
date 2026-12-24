/* Site-wide behaviour: theme, mobile menu, job tracker ("My jobs"), saved searches, skill profile ("For you").
   Everything is stored in the visitor's browser; there is no account and nothing is sent anywhere. */
(function () {
  var P = document.documentElement.getAttribute('data-base') || '';
  // while everything on the site is free (build.py FREE, config.json "free_only"): no paid option or billing in the menus
  var FREE = document.documentElement.getAttribute('data-free') === '1';
  var SYNCED = null;                     // the lists kept the same on every device (filled in below, with the sync)
  function get(k, d) {
    var v; try { v = JSON.parse(localStorage.getItem(k)); if (v == null) v = d; } catch (e) { v = d; }
    // a synced list remembers which merge it was read after (syncKeep): not written out, not counted among its keys
    if (SYNCED && SYNCED[k] && v && typeof v === 'object') try { Object.defineProperty(v, '__g', { value: syncGen[k] || 0, configurable: true }); } catch (e) {}
    return v;
  }
  function set(k, v) {
    var was = null; if (SYNCED[k]) try { was = localStorage.getItem(k); } catch (e) {}
    // written from a copy read before the last merge (or built without reading): the merged news in it is kept
    if (SYNCED[k] && syncFresh[k] && !(v && v.__g === (syncGen[k] || 0) && syncGen[k])) v = syncKeep(k, v);
    try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {}
    // saved jobs and a resume are the visitor's work: ask the browser not to clear them when it tidies up
    if ((k === 'hrn_jobs' || k === 'hrn_resume') && !set.asked && navigator.storage && navigator.storage.persist) { set.asked = true; try { navigator.storage.persist(); } catch (e) {} }
    if (SYNCED[k]) syncMark(k, was, v);
  }
  /* My jobs and the "Not interested" list stay in this page's memory while it is open. Another tab, a page the visitor comes Back to and the
     account's copy change them meanwhile, and the next Save here wrote the old copy over the new one: the application and the note made in the
     other tab were gone (review of the home page's Save button, 23 Dec 2026; the job pages had it before). keeper() knows how each item was
     when this page last read or wrote the list. What changed elsewhere since is taken in; what this page changed itself stands, field by field. */
  function keeper(k, mem) {
    var was = {}, J = JSON.stringify;
    var read = function () { try { var t = localStorage.getItem(k); return t === null ? {} : JSON.parse(t) || {}; } catch (e) { return null; } };
    var mark = function (c) { was = {}; Object.keys(c || {}).forEach(function (id) { was[id] = J(c[id]); }); };
    var fresh = function () {
      var cur = read(), moved = false; if (!cur) return false;
      Object.keys(Object.assign({}, was, cur)).forEach(function (id) {
        var c = id in cur ? J(cur[id]) : '', w = was[id] || '', m = id in mem ? J(mem[id]) : '';
        if (c === w || c === m) return;
        if (m === w) { if (c) mem[id] = cur[id]; else delete mem[id]; moved = true; return; }
        if (!m || !c || !w || typeof cur[id] !== 'object') return;
        var W = JSON.parse(w), M = mem[id], C = cur[id];
        Object.keys(Object.assign({}, W, C)).forEach(function (f) {
          if (J(M[f]) !== J(W[f]) || J(C[f]) === J(W[f])) return;
          if (f in C) M[f] = C[f]; else delete M[f];
          moved = true;
        });
      });
      mark(cur);
      // the page knows the account's news too now, so a job it takes away after that stays away (syncKeep)
      try { Object.defineProperty(mem, '__g', { value: syncGen[k] || 0, configurable: true }); } catch (e) {}
      return moved;
    };
    mark(read());
    return { fresh: fresh, save: function () { fresh(); set(k, mem); mark(read()); } };
  }
  function put(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }      // a write that is not a change by the visitor (the merged copy, the sync's own notes)

  /* ---------- The same lists on every device (22 Dec 2026). Signed in with a confirmed email, what My jobs keeps goes to the account by
     itself: on any page (at most every 10 minutes, or at once when something here is not sent yet) and 3 seconds after a change. Before,
     it ran only when /account/ was opened, so "what you save on your phone is on your computer too" was not true, a job taken away came
     back from the other copy and an opened saved search came back twice. Now each saved job, search and follow carries the time it last
     changed (hrn_sync_meta; a negative time marks one taken away, forgotten after 60 days), the newer of two copies wins item by item,
     and a page that still holds the lists as they were before the merge cannot write the old ones back (syncKeep). ---------- */
  var SYNC_KEYS = ['hrn_jobs', 'hrn_saved', 'hrn_searches', 'hrn_follow', 'hrn_hidden', 'hrn_mute', 'hrn_profile', 'hrn_apply_never'];
  SYNCED = {};
  SYNC_KEYS.forEach(function (k) { SYNCED[k] = 1; });
  var syncFresh = {}, syncGen = {}, syncTimer = 0, syncBusy = false, syncAgain = false;
  function syncId(x) { return x && typeof x === 'object' ? String(x.qs || x.s || JSON.stringify(x)) : String(x); }
  // the items of one list by their key; null for what is kept whole (the mute list, the answers, "don't ask again")
  function syncItems(k, v) {
    if (v == null) return {};
    if (Array.isArray(v)) { var m = {}; v.forEach(function (x) { m[syncId(x)] = x; }); return m; }
    return k === 'hrn_mute' || k === 'hrn_profile' || typeof v !== 'object' ? null : v;
  }
  function syncList(k, items, order) {             // the items back in the shape the page keeps: a list in its order, or an object
    if (!Array.isArray(order)) return items;
    var out = [], seen = {};
    order.forEach(function (x) { var id = syncId(x); if (id in items && !seen[id]) { seen[id] = 1; out.push(items[id]); } });
    Object.keys(items).forEach(function (id) { if (!seen[id]) out.push(items[id]); });
    return k === 'hrn_searches' ? out.slice(0, 30) : out;
  }
  function syncMark(k, wasText, v) {
    var before; try { before = JSON.parse(wasText); } catch (e) { before = null; }
    var meta = get('hrn_sync_meta', {}) || {}, m = meta[k] || {}, now = Date.now(), A = syncItems(k, before), B = syncItems(k, v), moved = false;
    if (A === null || B === null) { if (JSON.stringify(before) !== JSON.stringify(v)) { m._ = now; moved = true; } }
    else {
      Object.keys(B).forEach(function (id) { if (!(id in A) || JSON.stringify(A[id]) !== JSON.stringify(B[id])) { m[id] = now; moved = true; } });
      Object.keys(A).forEach(function (id) { if (!(id in B)) { m[id] = -now; moved = true; } });
    }
    if (!moved) return;
    meta[k] = m; put('hrn_sync_meta', meta); put('hrn_sync_dirty', 1);
    syncSoon(3000);
  }
  // a page read the lists before a merge brought news from another device; what it writes back unchanged must not undo the news
  function syncKeep(k, v) {
    var cur = syncItems(k, get(k, null)), N = syncItems(k, v), tag = v && typeof v.__g === 'number' ? v.__g : 0, was = {};
    if (cur === null || N === null) return v;
    // what the page saw of each item: its value before the first merge that came after the page read the list
    syncFresh[k].forEach(function (e) { if (e.g > tag) Object.keys(e.w).forEach(function (id) { if (!(id in was)) was[id] = e.w[id]; }); });
    N = Object.assign({}, N);
    Object.keys(was).forEach(function (id) {
      var mine = id in N ? JSON.stringify(N[id]) : '';
      if (mine !== was[id]) return;                                   // the page changed this one itself: its word stands
      if (id in cur) N[id] = cur[id]; else delete N[id];
    });
    return syncList(k, N, Array.isArray(v) ? v.concat(Array.isArray(get(k, null)) ? get(k, null) : []) : null);
  }
  function syncMerge(srv) {
    var lmeta = get('hrn_sync_meta', {}) || {}, rmeta = (srv && srv._meta) || {}, data = {}, meta = {}, up = false, local = false, cut = Date.now() - 60 * 864e5;
    srv = srv || {};
    SYNC_KEYS.forEach(function (k) {
      var lv = get(k, null), rv = srv[k] != null ? srv[k] : null, lm = lmeta[k] || {}, rm = rmeta[k] || {}, L = syncItems(k, lv), R = syncItems(k, rv), v, mm = {};
      if (L === null || R === null) {
        var lu = lm._ || (lv != null ? 1 : 0), ru = rm._ || (rv != null ? 1 : 0);
        v = ru > lu ? rv : (lv != null ? lv : rv);
        if (Math.max(lu, ru)) mm._ = Math.max(lu, ru);
      } else {
        var ids = {}, out = {};
        [L, R, lm, rm].forEach(function (o) { Object.keys(o).forEach(function (id) { if (id !== '_') ids[id] = 1; }); });
        Object.keys(ids).forEach(function (id) {
          var a = lm[id] || (id in L ? 1 : 0), b = rm[id] || (id in R ? 1 : 0), fromR = Math.abs(b) > Math.abs(a), u = fromR ? b : a, item = fromR ? R[id] : L[id];
          if (item === undefined && u > 0) { item = id in L ? L[id] : R[id]; }
          if (u < 0 && -u < cut) return;                              // taken away more than 60 days ago: nothing to remember
          if (u) mm[id] = u;
          if (u > 0 && item !== undefined) out[id] = item;
        });
        var arr = Array.isArray(lv) || Array.isArray(rv);
        v = (lv == null && rv == null && !Object.keys(out).length) ? null : syncList(k, out, arr ? (Array.isArray(lv) ? lv : []).concat(Array.isArray(rv) ? rv : []) : null);
      }
      meta[k] = mm;
      if (v != null) data[k] = v;
      var lt = JSON.stringify(lv), vt = JSON.stringify(v == null ? null : v);
      if (vt !== lt) {
        var w = {}, Lw = syncItems(k, lv), Vw = syncItems(k, v);
        if (Lw && Vw) Object.keys(Lw).concat(Object.keys(Vw)).forEach(function (id) { var a = id in Lw ? JSON.stringify(Lw[id]) : '', b = id in Vw ? JSON.stringify(Vw[id]) : ''; if (a !== b) w[id] = a; });
        if (v != null) put(k, v); else try { localStorage.removeItem(k); } catch (e) {}
        syncGen[k] = (syncGen[k] || 0) + 1; local = true;
        (syncFresh[k] || (syncFresh[k] = [])).push({ g: syncGen[k], w: w });
      }
      if (vt !== JSON.stringify(rv) || JSON.stringify(mm) !== JSON.stringify(rm)) up = true;
    });
    data._meta = meta; put('hrn_sync_meta', meta);
    return { data: data, up: up, local: local };
  }
  // The API's address is on the header's "Sign in" link, which the header swaps for the account button once someone is signed in (further
  // down): read then, #hsign is gone and every sync stopped before it began (22-23 Dec 2026). It is kept from the first read, and the
  // header leaves it in HRN.api for a page that signs in later.
  var syncApiV = '';
  function syncApi() {
    if (!syncApiV) { var a = document.getElementById('hsign'); syncApiV = ((a && a.getAttribute('data-api')) || (window.HRN && window.HRN.api) || '').replace(/\/+$/, ''); }
    return syncApiV;
  }
  function syncOn() { return !!(get('hrn_token', '') && get('hrn_me_conf', 0) && syncApi() && window.fetch); }
  function syncSoon(ms) { if (!syncOn()) return; clearTimeout(syncTimer); syncTimer = setTimeout(function () { syncNow(); }, ms); }
  // srv: the account's copy when the caller has it already (the account page reads it with everything else)
  function syncNow(srv) {
    if (!syncOn()) return Promise.resolve(null);
    if (syncBusy) { syncAgain = true; return Promise.resolve(null); }
    syncBusy = true;
    var api = syncApi(), hdr = { Authorization: 'Bearer ' + get('hrn_token', '') };
    var got = srv !== undefined ? Promise.resolve({ data: srv }) : fetch(api + '/api/sync', { headers: hdr }).then(function (r) { return r.ok ? r.json() : Promise.reject(r.status); });
    return got.then(function (b) {
      var res = syncMerge((b && b.data) || null);
      put('hrn_sync_at', Date.now());
      if (!res.up) { put('hrn_sync_dirty', 0); return res; }
      return fetch(api + '/api/sync', { method: 'PUT', headers: Object.assign({ 'Content-Type': 'application/json' }, hdr), body: JSON.stringify({ data: res.data }) })
        .then(function (r) { if (r.ok) put('hrn_sync_dirty', 0); return res; });
    }).catch(function () { return null; }).then(function (res) {
      syncBusy = false;
      if (syncAgain) { syncAgain = false; syncSoon(3000); }
      if (res && res.local) try { document.dispatchEvent(new CustomEvent('hrn:synced')); } catch (e) {}
      return res;
    });
  }
  if (syncOn() && (get('hrn_sync_dirty', 0) || Date.now() - (get('hrn_sync_at', 0) || 0) > 6e5)) syncSoon(1500);
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function dateInt(d) { return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate(); }
  function today() { return dateInt(new Date()); }
  function since(days) { var d = new Date(); d.setDate(d.getDate() - days); return dateInt(d); }
  function slugOf(s) { return String(s).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 60).replace(/-+$/, ''); }
  // The square at the start of a row (build.py ava): the company's logo, or the line icon of the job's field of work out of /fields.svg (21 Dec 2026; it was the
  // first letter of the name). guess: we do not know whether there is a logo, so it is asked for, and dropLogo puts the icon there when there is none.
  function fieldIcon(cat) { return '<svg><use href="' + P + '/fields.svg?1#' + (/^[a-z-]+$/.test(cat || '') ? cat : 'other') + '"/></svg>'; }
  function avatar(company, logo, guess, cat) {
    // the small copy of the logo (build.small_logos: 72 px, 1 to 2 KB) for these 28 to 44 px squares
    var src = logo || (guess ? slugOf(company) : ''), alt = esc(company) + ' logo';
    if (!src) return '<span class="ava" aria-hidden="true">' + fieldIcon(cat) + '</span>';
    return '<span class="ava has"' + (cat ? ' data-f="' + esc(cat) + '"' : '') + ' aria-hidden="true"><img src="' + P + '/logos/s/' + src + '.png" alt="' + alt + '" title="' + alt + '" width="72" height="72" loading="lazy"></span>';
  }
  function hue(name) { var h = 0; for (var i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) % 360; return h; }
  var $ = function (id) { return document.getElementById(id); };
  // a logo that fails to load must never leave an empty square: the icon of the field takes its place
  function dropLogo(img) {
    var box = img.parentNode;
    if (box && box.classList && box.classList.contains('ava')) { box.classList.remove('has'); img.remove(); if (!box.querySelector('svg')) box.innerHTML = fieldIcon(box.getAttribute('data-f')); }
  }
  document.addEventListener('error', function (ev) { if (ev.target && ev.target.tagName === 'IMG') dropLogo(ev.target); }, true);
  Array.prototype.forEach.call(document.querySelectorAll('.ava img'), function (img) { if (img.complete && !img.naturalWidth) dropLogo(img); });
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  var hidden = get('hrn_hidden', {}), hiddenKeep = keeper('hrn_hidden', hidden);   // jobs the visitor marked "Not interested"
  var mute = get('hrn_mute', {});       // what the visitor never wants in lists: { c: {company: 1}, w: [words in the title] }
  if (!mute.c) mute.c = {}; if (!mute.w) mute.w = [];

  /* ---------- job index: compact file expanded into rows ---------- */
  // row: [0 slug, 1 title, 2 company, 3 location, 4 remote, 5 cat, 6 level, 7 tags, 8 salary, 9 postedText, 10 entry, 11 featured, 12 hue,
  //       13 salaryHigh, 14 places, 15 crypto, 16 postedInt, 17 search text (lazy), 18 perks, 19 type, 20 anywhere, 21 logo, 22 talent pool,
  //       23 exact posting time in minutes since 1970 (0 when only the day is known or the job is over a week old),
  //       24 country codes of the places the job is in, for the flags, 25 hybrid, 26 "Urgently hiring" badge bought for the job,
  //       27 'tg' or 'usajobs' for a job not read from the employer's own system, 28 when we first saw it, minutes since 1970 (only in its first week),
  //       29 a line of the duties: only in rows from the server (fromApi); data/index.json has none, to keep that file small,
  //       30 the years of experience asked for, 0 for none named: from the server too, 31 the day it was last on its employer's list: as well,
  //       32 the schedule the posting names, "night,weekend" (shifts.py), 33 the posting refuses to sponsor a visa (collect.mend_visa)]
  var cache, headCache;
  function expand(d) {
    var cslug = d.c.map(function (c) { return slugOf(c) || 'job'; });
    return d.r.map(function (r) {
        var c = d.c[r[2]], li = r[6], pi = r[9], s = r[0];
        if (typeof s !== 'string') { var b = (slugOf(r[1]) || 'job') + '-' + cslug[r[2]]; s = s ? b + '-' + s : b; }   // slug rebuilt from title and company
        return [s, r[1], c, r[3], r[4] & 1, d.k[r[5]], d.l[li], r[7].map(function (i) { return d.t[i]; }), r[8],
          pi ? MONTHS[Math.floor(pi / 100) % 100 - 1] + ' ' + (pi % 100) : '', li === 1 || li === 2 ? 1 : 0, r[4] & 2 ? 1 : 0, hue(c), r[10],
          r[11].map(function (i) { return d.p[i]; }), r[4] & 4 ? 1 : 0, pi, '',
          (r[12] || []).map(function (i) { return d.x[i]; }), d.e ? d.e[r[13] || 0] : '', r[4] & 8 ? 1 : 0, d.g && d.g[r[2]] ? slugOf(c) : '', r[4] & 16 ? 1 : 0, r[14] || 0,
          d.f ? r[11].map(function (i) { return d.f[i]; }).filter(function (c, i, a) { return c && a.indexOf(c) === i; }).slice(0, 3) : [], r[4] & 32 ? 1 : 0, r[4] & 64 ? 1 : 0,
          r[4] & 128 ? 'tg' : r[4] & 256 ? 'usajobs' : '', r[15] || 0, '', 0, 0, r[4] > 511 && d.w ? d.w.filter(function (k, i) { return r[4] & 512 << i; }).join(',') : '', d.w && r[4] & 512 << d.w.length ? 1 : 0];
    });
  }
  function load() {
    if (!cache) cache = fetch(P + '/data/index.json').then(function (r) { return r.json(); }).then(expand);
    return cache;
  }
  // the newest rows only (a small file), so a list can be painted before the full index arrives
  function loadHead() {
    if (!headCache) headCache = fetch(P + '/data/head.json').then(function (r) { return r.json(); }).then(function (d) { return { rows: expand(d), total: d.n }; });
    return headCache;
  }
  // A row as the server sends it (search_engine.row: /api/search?list=1, and the first page inside /jobs/) -> the row above:
  // [slug, title, company, place, flags, field, level, skills, pay, posted yyyymmdd, top of the pay in USD, places, perks, type,
  //  exact time in minutes, country codes, has a logo, other postings of the same role, the time we first saw it in minutes,
  //  a line of the duties (search_engine.summary; 17 Dec 2026), kept as row[29] and shown only in the search page's results (card(.., sum)),
  //  the years of experience the posting asks for, kept as row[30]]
  // a job offered full-time or part-time (build.BOTH_HOURS) counts under both types
  function etIs(has, want) { return has === want || has === 'Full-time or part-time' && (want === 'Full-time' || want === 'Part-time'); }
  function fromApi(a) {
    var f = a[4], pi = a[9];
    return [a[0], a[1], a[2], a[3], f & 1, a[5], a[6], a[7], a[8], pi ? MONTHS[Math.floor(pi / 100) % 100 - 1] + ' ' + (pi % 100) : '', a[6] === 'Intern' || a[6] === 'Junior' ? 1 : 0,
      f & 2 ? 1 : 0, hue(a[2]), a[10], a[11], f & 4 ? 1 : 0, pi, '', a[12], a[13], f & 8 ? 1 : 0, a[16] ? slugOf(a[2]) : '', f & 16 ? 1 : 0, a[14], a[15], f & 32 ? 1 : 0, f & 64 ? 1 : 0, '', a[18] || 0,
      typeof a[19] === 'string' ? a[19] : '', a[20] || 0, a[21] || 0, typeof a[22] === 'string' ? a[22] : '', f & 128 ? 1 : 0];
  }
  // The open jobs among these slugs, as rows, from the server (60 to a request): for a page that needs a few jobs, not every job.
  // A slug that is missing from the answer is a job that is closed (or never was).
  function rowsOf(slugs) {
    var parts = [];
    slugs = slugs.filter(function (s) { return /^[a-z0-9][a-z0-9-]*$/.test(s); });
    for (var i = 0; i < slugs.length; i += 60) parts.push(slugs.slice(i, i + 60).sort());
    return Promise.all(parts.map(function (part) {
      return fetch(P + '/api/search?list=1&ids=' + encodeURIComponent(part.join(','))).then(function (r) { if (!r.ok) throw new Error('search answered ' + r.status); return r.json(); })
        .then(function (d) { return d.jobs.map(fromApi); });
    })).then(function (all) { return [].concat.apply([], all); });
  }
  // One page of a list from the server (/api/search?list=1, search_engine.py), as rows: {total, rows, more, sum}. qs is written like the
  // search page's own address, plus np (no talent pools), onsite, sk (any of these skills), co (one company), after (yyyymmdd), count, sum.
  function listOf(qs) {
    return fetch(P + '/api/search?list=1' + (qs ? '&' + qs : '')).then(function (r) { if (!r.ok) throw new Error('search answered ' + r.status); return r.json(); })
      .then(function (d) { return { total: d.total, rows: (d.jobs || []).map(fromApi), more: !!d.more, sum: d.sum || null }; });
  }
  // the For you answers (hrn_profile) as a list's address: the jobs fitTest() keeps (null without answers)
  function fitQuery(p) {
    p = p || {};
    var cats = p.cats || [], skills = p.skills || [], pay = Number(p.pay) || 0, out = ['np=1'];
    if (!cats.length && !skills.length && !p.where && !pay && !p.nopay && !p.etype && !(p.shift || []).length) return null;
    if (cats.length) out.push('cat=' + encodeURIComponent(cats.slice().sort().join(',')));
    if (p.where === 'remote') out.push('remote=1'); else if (p.where === 'hybrid') out.push('hybrid=1'); else if (p.where === 'office') out.push('onsite=1');
    if (p.etype) out.push('etype=' + encodeURIComponent(p.etype));       // the search's "Job type": jobs that state this one
    if ((p.shift || []).length === 1) out.push('shift=' + p.shift[0]);      // one time only ("nights"): the jobs that name it
    else if ((p.shift || []).length) out.push('times=' + p.shift.join(','));             // of several any will do: out go the postings that name only other times of the day
    if (pay >= 1000) out.push('sal=' + pay);
    if (pay >= 1000 && !p.nopay) out.push('nosal=1');                    // a job that does not say its pay stays in, as in fitTest(), unless the visitor hides those
    if (pay < 1000 && p.nopay) out.push('sal=1');                        // only jobs that state a pay
    if (skills.length) out.push('sk=' + encodeURIComponent(skills.slice().sort().join(',')));
    return out.join('&');
  }
  // The list of every open job (data/index.json: 22 MB to download, about 450 MB of memory once read) is fetched only where nothing
  // smaller can answer, and on a phone, a small device or a metered connection only when the visitor asks for it.
  function heavyOk() {
    var c = navigator.connection || {};
    if (c.saveData || /(^|-)2g$/.test(c.effectiveType || '') || (navigator.deviceMemory && navigator.deviceMemory < 4)) return false;
    return !(/Mobi|Android|iPhone|iPad|iPod/i.test(navigator.userAgent) || (window.matchMedia && window.matchMedia('(max-width: 760px)').matches));
  }
  function doneSet() {             // the jobs the visitor applied to (any status after "saved"), only when "leave out jobs I applied to" is on
    if (!get('hrn_hide_applied', false)) return null;
    var mine = get('hrn_jobs', {}), o = {};
    Object.keys(mine).forEach(function (k) { if (mine[k] && mine[k].st && mine[k].st !== 'saved') o[k] = 1; });
    return o;
  }
  // A city typed with its state must be in that state: "Dallas, TX" is not Dallas, Oregon, nor "GA - Dallas" (teardown, 26 Nov 2026; the
  // same rule as search_engine.city_clause on the server)
  var ST = { alabama: 'AL', alaska: 'AK', arizona: 'AZ', arkansas: 'AR', california: 'CA', colorado: 'CO', connecticut: 'CT', delaware: 'DE', florida: 'FL', georgia: 'GA',
    hawaii: 'HI', idaho: 'ID', illinois: 'IL', indiana: 'IN', iowa: 'IA', kansas: 'KS', kentucky: 'KY', louisiana: 'LA', maine: 'ME', maryland: 'MD', massachusetts: 'MA',
    michigan: 'MI', minnesota: 'MN', mississippi: 'MS', missouri: 'MO', montana: 'MT', nebraska: 'NE', nevada: 'NV', 'new hampshire': 'NH', 'new jersey': 'NJ',
    'new mexico': 'NM', 'new york': 'NY', 'north carolina': 'NC', 'north dakota': 'ND', ohio: 'OH', oklahoma: 'OK', oregon: 'OR', pennsylvania: 'PA', 'rhode island': 'RI',
    'south carolina': 'SC', 'south dakota': 'SD', tennessee: 'TN', texas: 'TX', utah: 'UT', vermont: 'VT', virginia: 'VA', washington: 'WA', 'west virginia': 'WV',
    wisconsin: 'WI', wyoming: 'WY', 'district of columbia': 'DC' };
  var stOf = function (w) {
    w = (w || '').trim().toLowerCase();
    if (ST[w]) return ST[w];
    for (var k in ST) if (ST[k].toLowerCase() === w) return ST[k];
    return '';
  };
  var rxEsc = function (x) { return x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); };
  function citySplit(c) {
    var m = (c || '').match(/^(.+?)\s*,?\s+([a-z]{2}|[a-z][a-z ]+[a-z])\s*$/i);
    return m && stOf(m[2]) ? [m[1].replace(/[\s,]+$/, ''), stOf(m[2])] : [c, ''];
  }
  function cityRx(c) { return c ? new RegExp('(^|[^a-z])' + rxEsc(citySplit(c)[0].toLowerCase()), 'i') : null; }
  function cityState(c) {
    var st = c ? citySplit(c)[1] : '';
    if (!st) return null;
    var name = Object.keys(ST).filter(function (k) { return ST[k] === st; })[0] || '';
    var code = new RegExp('(^|[^A-Za-z])' + st + '([^A-Za-z]|$)'), full = name ? new RegExp('\\b' + rxEsc(name) + '\\b', 'i') : null;     // "TX" as written, "Texas" in any case
    return { test: function (x) { return code.test(x) || !!(full && full.test(x)); } };
  }
  function parse(qs) {
    var p = new URLSearchParams(qs || '');
    var sal = p.get('sal') ? Number(p.get('sal')) : (p.has('salary') ? 1 : 0), age = Number(p.get('age')) || 0;
    return {
      q: p.get('q') || '', words: (p.get('q') || '').toLowerCase().split(/\s+/).filter(Boolean),
      cat: p.get('cat') || '', lvl: p.get('lvl') || '', loc: p.get('loc') || '', sal: sal || 0, age: age, since: age ? since(age) : 0,
      rc: (p.get('rc') || '').toUpperCase(), city: (p.get('city') || '').trim(), cityRx: cityRx((p.get('city') || '').trim()), cityStRx: cityState((p.get('city') || '').trim()),
      remote: p.has('remote'), hybrid: p.has('hybrid'), xl: (p.get('xl') || '').split(',').filter(Boolean), entry: p.has('entry'), crypto: p.has('crypto'), any: p.has('any'), perk: p.get('perk') || '', kind: p.get('kind') || '', shift: p.get('shift') || '', co: p.get('co') || '', etype: p.get('etype') || '',
      skills: (p.get('skills') || '').split(',').filter(Boolean), sort: p.get('sort') || 'new',
      titles: p.has('ti'), nosal: p.has('nosal'), real: p.has('real'), realSince: since(90),         // "fresh openings only": no talent pools, nothing open 90+ days
      done: doneSet()                                                                               // jobs already applied to, when the visitor hides them
    };
  }
  // words people type for the same thing: a query word also matches its other spellings ("js" finds JavaScript jobs)
  var SYN = { js: ['javascript', 'js'], javascript: ['javascript', 'js'], ts: ['typescript'], golang: ['go ', 'golang'], k8s: ['kubernetes', 'k8s'], kubernetes: ['kubernetes', 'k8s'],
    postgres: ['postgres'], postgresql: ['postgres'], py: ['python'], ml: ['machine learning', ' ml', 'ml '], ai: [' ai', 'ai ', 'artificial intelligence', 'llm'],
    frontend: ['frontend', 'front end', 'front-end'], 'front-end': ['frontend', 'front end', 'front-end'], backend: ['backend', 'back end', 'back-end'], 'back-end': ['backend', 'back end', 'back-end'],
    fullstack: ['fullstack', 'full stack', 'full-stack'], 'full-stack': ['fullstack', 'full stack', 'full-stack'], devops: ['devops', 'dev ops', 'site reliability', 'platform engineer'],
    sre: ['site reliability', 'sre'], swe: ['software engineer', 'swe'], pm: ['product manager', 'project manager', ' pm'], ux: ['ux', 'user experience'], ui: ['ui ', ' ui', 'user interface'],
    qa: ['qa', 'quality assurance', 'test engineer'], hr: ['hr ', ' hr', 'human resources', 'people partner'], cs: ['customer success', 'customer support'],
    dev: ['developer', 'engineer', 'dev'], developer: ['developer', 'engineer'], programmer: ['developer', 'engineer', 'programmer'], coder: ['developer', 'engineer'],
    ios: ['ios', 'swift'], android: ['android', 'kotlin'], web3: ['web3', 'crypto', 'blockchain', 'defi'], crypto: ['crypto', 'blockchain', 'web3', 'defi'], blockchain: ['blockchain', 'crypto', 'web3'],
    nurse: ['nurse', 'nursing', 'rn '], accountant: ['accountant', 'accounting'], lawyer: ['lawyer', 'counsel', 'attorney', 'legal'], attorney: ['attorney', 'counsel', 'lawyer'],
    copywriter: ['copywriter', 'writer'], sales: ['sales', 'account executive', 'business development'], bdr: ['business development', 'bdr'], sdr: ['sales development', 'sdr'], sde: ['software development engineer', 'sde'], csr: ['customer service rep', 'csr'], tpm: ['technical program manager', ' tpm ', ' tpm,', ' tpm-', '(tpm)'], np: ['nurse practitioner', ' np ', ' np,', ' np-', '(np)'], cna: ['certified nursing assistant', ' cna ', ' cna,', ' cna-', '(cna)', ' cna/'], mgr: ['manager', 'mgr'], rn: ['registered nurse', ' rn', 'rn '], lpn: ['licensed practical nurse', 'lpn'] };
  var EXEC = /\b(director|vp|svp|evp|vice president|head of|chief|cto|ceo|cfo|coo|cmo|cpo|ciso|cro)\b/i;      // "Director and above" in the level list
  function match(j, f) {
    if (mute.c[j[2]]) return false;
    if (f.done && f.done[j[0]]) return false;
    if (f.real && (j[22] || !(j[16] >= f.realSince))) return false;
    if (mute.w.length) { var low = j[1].toLowerCase(); for (var w = 0; w < mute.w.length; w++) if (low.indexOf(mute.w[w]) >= 0) return false; }
    if (f.cat && j[5] !== f.cat) return false;
    if (f.lvl && (f.lvl === 'Exec' ? !EXEC.test(j[1]) : j[6] !== f.lvl)) return false;
    if (f.loc && j[14].indexOf(f.loc) < 0) return false;
    if (f.cityRx && !f.cityRx.test(j[3] || '')) return false;
    if (f.cityStRx && !f.cityStRx.test(j[3] || '')) return false;
    if (f.rc && j[4] && !j[20] && j[24] && j[24].length && j[24].indexOf(f.rc) < 0) return false;    // remote, but only for other countries                                        // a city typed by the visitor, matched in the posting's own place line
    if ((f.remote || f.hybrid) && !((f.remote && j[4]) || (f.hybrid && j[25]))) return false;     // both ticked: either kind
    if (f.xl && f.xl.length && f.xl.indexOf(j[6]) >= 0) return false;                             // levels the visitor leaves out
    if (f.entry && !j[10]) return false;
    if (f.crypto && !j[15]) return false;
    if (f.any && !(j[20] && j[4])) return false;
    if (f.perk && j[18].indexOf(f.perk) < 0) return false;
    if (f.etype && !etIs(j[19], f.etype)) return false;
    if (hidden[j[0]]) return false;
    if (f.since && !(j[16] >= f.since)) return false;
    if (f.sal === 1 && !j[8]) return false;
    if (f.sal > 1 && !(j[13] >= f.sal) && !(f.nosal && !j[8])) return false;      // "also show jobs that do not state pay" lets the unknowns through
    for (var i = 0; i < f.skills.length; i++) if (j[7].indexOf(f.skills[i]) < 0) return false;
    if (f.words.length) {
      var hay = f.titles ? j[1].toLowerCase() : j[17] || (j[17] = (j[1] + ' ' + j[2] + ' ' + j[3] + ' ' + j[7].join(' ')).toLowerCase());
      for (var k = 0; k < f.words.length; k++) {
        var alts = SYN[f.words[k]];
        if (!alts) { if (hay.indexOf(f.words[k]) < 0) return false; continue; }
        var hit = false;
        for (var a = 0; a < alts.length && !hit; a++) hit = (' ' + hay + ' ').indexOf(alts[a]) >= 0;
        if (!hit) return false;
      }
    }
    return true;
  }
  // collapse the same role posted once per city: returns rows, fills `extra` (slug -> number of extra postings)
  // the role a title names, without the store, mall or town at its end (search_engine.role_key): "Seasonal Key Holder - Oak Park Mall"
  var ROLE_TAIL = /(?:\s[-–—|@]\s*|\s*[–—|@:,]\s*|\s+at\s+)((?:(?!\s[-–—|@]\s|[–—|@:,]).){2,80})$|\s*[\(\[]([^\)\]]{2,80})[\)\]]\s*(?:seasonal hire)?\s*$/i;
  var PLACEISH = /\b(?:malls?|cent(?:er|re)|outlets?|plaza|village|galleria|square|commons|crossings?|marketplace|mills|promenade|pavilion|shops|shoppes|station|stores?|cinemas?|theat(?:er|re)s?|hospital|campus|clinic|branch|downtown|airport|towne?|city|county|park|parkway|fashion|premium|place|pointe?|landing|district|metro|lodge|resort|hotel|depot|terminal|warehouse|dc|location|#\s?\d+|\d{3,})\b/i;
  var STATE_TAIL = /(?:^|,\s?|\s)(?:A[KLRZ]|C[AOT]|D[CE]|FL|GA|HI|I[ADLN]|K[SY]|LA|M[ADEINOST]|N[CDEHJMVY]|O[HKR]|PA|RI|S[CD]|T[NX]|UT|V[AT]|W[AIVY])\s*$/;
  function roleKey(title, place) {
    var t = (title || '').replace(/\s+/g, ' ').trim(), lp = (place || '').toLowerCase(), city = lp.split(',')[0].trim();
    for (var i = 0; i < 3; i++) {
      var m = t.match(ROLE_TAIL);
      if (!m) break;
      var tail = (m[1] || m[2] || '').trim();
      if (!tail || !(PLACEISH.test(tail) || STATE_TAIL.test(tail) || (tail.length > 3 && lp.indexOf(tail.toLowerCase()) >= 0) || (city.length > 3 && tail.toLowerCase().indexOf(city) >= 0)) || t.slice(0, m.index).trim().length < 3) break;
      t = t.slice(0, m.index).trim();
    }
    return t.toLowerCase().replace(/[^\w+#]+/g, ' ').trim();
  }
  function collapse(rows, extra) {
    var first = new Map(), out = [];
    rows.forEach(function (j) {
      var k = j[2] + '|' + roleKey(j[1], j[3]);
      if (first.has(k)) extra.set(first.get(k), (extra.get(first.get(k)) || 0) + 1);
      else { first.set(k, j[0]); out.push(j); }
    });
    return out;
  }
  function ageOf(pi) {            // [label, fresh] from a yyyymmdd number
    if (!pi) return ['', false];
    var d = new Date(Math.floor(pi / 10000), Math.floor(pi / 100) % 100 - 1, pi % 100), now = new Date();
    var days = Math.max(0, Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - d) / 864e5));
    return [days === 0 ? 'Today' : days < 14 ? days + 'd' : days < 60 ? Math.floor(days / 7) + 'w' : Math.floor(days / 30) + 'mo', days <= 2];
  }
  // How long ago, in words, for an age in seconds under 24 hours; '' for anything older (the day label stays).
  // Short for list rows ("now", "20 min", "3 h": the age column is 44px wide), long for a sentence ("20 minutes ago").
  // An age below zero (a time in the future, a clock that is off) reads as "now", never as a negative number.
  function ago(sec, full) {
    if (!(sec < 86400)) return '';
    var m = Math.max(0, Math.floor(sec / 60)), h = Math.floor(m / 60);
    if (!m) return full ? 'just now' : 'now';
    if (!h) return full ? m + (m === 1 ? ' minute ago' : ' minutes ago') : m + ' min';
    return full ? h + (h === 1 ? ' hour ago' : ' hours ago') : h + ' h';
  }
  // Every <time data-t="seconds since 1970"> younger than 24 hours says how long ago that was and is marked new; data-long asks for the
  // sentence form. Runs on load, after every list a script renders (see decorate) and once a minute. What the page was built with stays
  // in data-day and comes back when the posting turns a day old while the page is open.
  // A day label the page was built with that is two days or more ("3d", "2w", "4mo") is the employer's date: an exact time never turns it
  // into "3 h" (teardown, 26 Nov 2026: a list read a July posting as "3 h" from the time a hiring system last republished it).
  function freshen(scope) {
    var now = Date.now() / 1000, OLD_DAY = /^(?:[2-9]|1\d)d$|^\d+(?:w|mo)$/;
    // <time data-ck="seconds since 1970">: when we last read the job on the employer's list ("checked 12 min ago"), never marked new
    Array.prototype.forEach.call((scope || document).querySelectorAll('time[data-ck]'), function (el) {
      if (!el.hasAttribute('data-day')) el.setAttribute('data-day', el.textContent);
      var label = ago(now - Number(el.getAttribute('data-ck') || NaN), true);
      el.textContent = label || el.getAttribute('data-day');
    });
    Array.prototype.forEach.call((scope || document).querySelectorAll('time[data-t]'), function (el) {
      if (OLD_DAY.test(el.getAttribute('data-day') || el.textContent.trim())) return;
      var label = ago(now - Number(el.getAttribute('data-t') || NaN), el.hasAttribute('data-long'));
      if (label) {
        if (!el.hasAttribute('data-day')) el.setAttribute('data-day', el.textContent);
        if (el.textContent !== label) el.textContent = label;
        el.classList.add('new');
      } else if (el.hasAttribute('data-day')) { el.textContent = el.getAttribute('data-day'); el.removeAttribute('data-day'); }
    });
    // "New today · apply early" as the build or a job page wrote it (build.py new_mark: hidden, with the time we first saw the job):
    // shown while that time is under 24 hours old by this visitor's clock (fitNew's rule), with the hours in its tip; hidden after
    Array.prototype.forEach.call((scope || document).querySelectorAll('.fitb.nw[data-seen]'), function (el) {
      var a = now - Number(el.getAttribute('data-seen')), on = a <= 86400 && a >= -3600, hrs = Math.round(a / 3600);
      var t = on && el.closest && el.closest('li') && el.closest('li').querySelector('time');       // "New today" never stands beside "2d" (22 Dec 2026)
      if (t && OLD_DAY.test(t.getAttribute('data-day') || t.textContent.trim())) on = false;
      if (el.hidden === on) el.hidden = !on;
      if (on) el.title = 'We first saw it on the employer’s careers page ' + (hrs < 1 ? 'within the hour' : hrs === 1 ? 'an hour ago' : hrs + ' hours ago') + '. How many people applied is not known.';
    });
  }
  /* ---------- flags: a country is never shown without one ---------- */
  // Chrome and Edge on Windows have no flag pictures and print the two letters instead; there the icon becomes a small badge with the code
  var flagsOk = (function () {
    // only Windows lacks flag pictures: elsewhere the canvas test (which loads the emoji font, about 260 ms of a phone's main thread
    // on the home page, Lighthouse 24 Nov 2026) is skipped
    if (!/Windows/.test(navigator.userAgent)) return true;
    try {
      var c = document.createElement('canvas').getContext('2d'); c.font = '16px sans-serif';
      return c.measureText('\uD83C\uDDFA\uD83C\uDDF8').width < c.measureText('\uD83C\uDDFA').width * 1.6;
    } catch (e) { return true; }
  })();
  function flag(code) {
    if (!flagsOk) return '<i class="fl cc">' + code + '</i>';
    return '<i class="fl">' + String.fromCodePoint(0x1F1E6 + code.charCodeAt(0) - 65, 0x1F1E6 + code.charCodeAt(1) - 65) + '</i>';
  }
  function flags(codes) { return (codes || []).map(flag).join(''); }
  if (!flagsOk) {
    var letters = function (t) { return t.replace(/[\uD83C][\uDDE6-\uDDFF]/g, function (m) { return String.fromCharCode(65 + m.charCodeAt(1) - 0xDDE6); }); };
    var plain = function (root) {
      Array.prototype.forEach.call((root || document).querySelectorAll('i.fl:not(.cc)'), function (el) {
        var t = letters(el.textContent); if (t === el.textContent) { el.remove(); return; }       // a globe has no letters: drop it
        el.textContent = t; el.className = 'fl cc';
      });
      Array.prototype.forEach.call((root || document).querySelectorAll('option'), function (o) { if (/[\uD83C][\uDDE6-\uDDFF]/.test(o.textContent)) o.textContent = o.textContent.replace(/[\uD83C][\uDDE6-\uDDFF]/g, '').trim(); });
    };
    plain(); document.addEventListener('DOMContentLoaded', function () { plain(); });
  }
  var mySkills = (get('hrn_profile', {}).skills || []).concat((cvPrimary() || {}).skills || []).filter(function (s, i, a) { return typeof s === 'string' && a.indexOf(s) === i; });
  /* The skills a visitor has: the ones picked on "For you" and, when a resume was made in the builder here, every skill its text
     names (resumai shows a job's skills as "on your resume" and "to grow"). Read once per page; nothing leaves the browser.
     A name of one or two letters (Go, R, C) counts only when it is an item of the resume's skills line: "go" is also a word. */
  var cvSkillsLine = {}, cvText = (function () {
    var cv = get('hrn_resume', null), parts = [];
    if (!cv || typeof cv !== 'object') return '';
    String(cv.skills || '').split(',').forEach(function (x) { x = x.trim().toLowerCase(); if (x) cvSkillsLine[x] = 1; });
    parts.push(cv.title, cv.summary, cv.skills);
    ['exp', 'proj', 'cert', 'vol', 'course'].forEach(function (k) { (Array.isArray(cv[k]) ? cv[k] : []).forEach(function (x) { if (x) parts.push(x.role, x.name, x.text); }); });
    var t = parts.filter(function (x) { return typeof x === 'string'; }).join('\n').toLowerCase();
    return t.replace(/\s/g, '').length > 40 ? t : '';
  })(), haveMemo = {};
  function have(t) {
    if (mySkills.indexOf(t) >= 0) return true;
    if (!cvText) return false;
    var k = t.toLowerCase();
    if (haveMemo[k] == null) haveMemo[k] = k.length <= 2 ? !!cvSkillsLine[k]
      : new RegExp('(^|[^a-z0-9+#])' + k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![a-z0-9+#])').test(cvText);
    return haveMemo[k];
  }
  var knowsSkills = mySkills.length > 0 || !!cvText;
  function skillFit(j) {           // "2 of 3 skills": how many of the skills this job names the visitor has (only when the visitor named some)
    if (!knowsSkills || !j[7] || !j[7].length) return '';
    var hit = j[7].filter(have).length;
    return hit ? '<span class="pill fit" title="Skills you have, of the skills this job names">' + hit + ' of ' + j[7].length + ' skills</span>' : '';
  }
  function tagPills(tags, n) {     // n: how many (3); a job's first three skills; with a resume or answers, the ones you have first (✓), the rest "to grow"
    // a security clearance decides whether to apply at all: it stands first, as in the rows the build writes (build.card, 23 Dec 2026)
    var sc = tags.indexOf('Security clearance');
    if (sc > 0) tags = [tags[sc]].concat(tags.slice(0, sc), tags.slice(sc + 1));
    if (!knowsSkills) return tags.slice(0, n || 3).map(function (t) { return '<span class="pill' + (t === 'Security clearance' ? ' key' : '') + '">' + esc(t) + '</span>'; }).join('');
    return tags.filter(have).concat(tags.filter(function (t) { return !have(t); })).slice(0, n || 3).map(function (t) {
      var key = t === 'Security clearance' ? ' key' : '';
      return have(t) ? '<span class="pill have' + key + '" title="On your resume">✓ ' + esc(t) + '</span>' : '<span class="pill grow' + key + '" title="To grow: not on your resume yet">' + esc(t) + '</span>';
    }).join('');
  }
  // the same figure twice ("$23 - $23 an hour") is one rate; "$0 - $125" means up to $125 (build.py pay_shown does the same)
  function payShown(p) { return String(p).replace(/^\$0 *[-–] *(?=\S)/, 'Up to ').replace(/^((?:[^\d\s]{1,4} ?)?\d[\d,.]*K?) *[-–] *\1(?=\s|$)/, '$1').replace(/^([A-Z]{3} )(\d[\d,.]*K?) *[-–] *\1(?=\d)/, '$1$2 - '); }
  // sum: also a line of the job's duties under the company (the search page's results, assets/app.js; j[29] from the server)
  function card(j, more, badge, noFit, sum) {
    if (ROWS && !j.lite) ROWS[j[0]] = j;             // its marks need no request (fitMark); a live row (j.lite) lacks the field and the pay
    // where a job not read from the employer's own hiring system comes from (j[27], data/index.json flags 128 and 256)
    var src = j[27] === 'tg' ? '<span class="pill key" title="A post in a public Telegram job channel, not checked with the employer">Telegram post</span>'
      : j[27] === 'usajobs' ? '<span class="pill" title="A federal job, read from USAJOBS, the US government’s official job site">USAJOBS</span>' : '';
    var me = fitMine(), fb = null, fw = 0;
    if (me) fb = !noFit && me.h1b && !j.lite ? fitBadges(j, me.A, me.h1b, Date.now(), 2) : null;     // drawn with the card: nothing grows later
    else if (!noFit && !j.lite) {
      // without answers (1 Dec 2026): "New today" and the H-1B mark for every visitor, as the build writes them into its own cards.
      // The employer's filings come from the static list (h1bOf); a card drawn before it is read gets its mark when it is (fitMark)
      fb = fitBadges(j, null, H1BS, Date.now(), 2);
      if (h1bOf(j[2]) === undefined) { fw = 1; h1bLoad(); }
    }
    var work = j[4] ? (j[20] ? 'Remote, anywhere' : 'Remote') : j[25] ? 'Hybrid' : '';
    var workPill = work ? '<span class="pill' + (j[4] ? ' ok' : '') + '"' + (sum ? ' data-work="' + work + '">' : '>' + work) + '</span>' : '';
    var pills = (fb ? fb.map(fitPill).join('') : '') + src + (badge ? '<span class="pill acc">' + esc(badge) + '</span>' : '') + skillFit(j) + (j[11] ? '<span class="pill acc key">Featured</span>' : '') + (j[26] ? '<span class="pill urg key">Urgently hiring</span>' : '') +
      workPill + (j[6] ? '<span class="pill">' + esc(j[6] === 'Lead' ? 'Lead and above' : j[6]) + '</span>' : '') +
      (j[30] ? '<span class="pill' + (j[10] ? ' key" title="Read from the words of the posting">Asks ' : '" title="Years of experience the posting asks for">') + j[30] + '+ year' + (j[30] > 1 ? 's' : '') + '</span>' : '') +
      tagPills(j[7], j[30] ? 2 : 3);
    // a remote job whose remote part lies past the cut shows that part first (build.row_place, 23 Dec 2026: "HYBRID - Atlanta, GA; Boston, MA…"
    // on /remote/, whose "/REMOTE - U.S. Based" was cut away)
    var place = j[3], rmp = place.length > 60 && j[4] && !/\bremote\b/i.test(place.slice(0, 57)) ? /[^;|\/]*\bremote\b/i.exec(place) : null;
    if (rmp && rmp.index) place = place.slice(rmp.index).trim() + '; ' + place.slice(0, rmp.index).replace(/[\s;|\/]+$/, '');
    if (place.length > 60) {
      place = place.slice(0, 57);
      if (sum) place = place.replace(/[ ,;]+$/, '');
      place += '…';
    }
    var ag = ageOf(j[16]);
    // the exact time only when it falls on the employer's day or the day next to it (build.exact says why)
    var tx = j[23] && (!j[16] || Math.abs(j[23] * 60000 - Date.UTC(Math.floor(j[16] / 10000), Math.floor(j[16] / 100) % 100 - 1, j[16] % 100)) < 2 * 864e5) ? j[23] : 0;
    // 23 Dec 2026: as in build.card, keep the full text once. A short label is only for display.
    var loc = esc(place), pay = payShown(j[8] || ''), price = esc(pay.slice(0, 32)) || '—', mode = '', details = '';
    if (sum) {
      if (place !== j[3]) loc = '<span data-wide="' + loc + '"><span>' + esc(j[3]) + '</span></span>';
      var brief = pay.replace(/ - /g, '–').replace(/ an hour/g, '/hr');
      if (pay.length > 32) price = '<span data-wide="' + price + '"><span>' + esc(pay) + '</span></span>';
      else if (brief !== pay) price = '<span data-brief="' + esc(brief) + '"><span>' + price + '</span></span>';
      if (work && j[3].toLowerCase().indexOf(work.split(',')[0].toLowerCase()) < 0) mode = '<span class="rsmall"> · ' + work + '</span>';
      else if (work === 'Remote, anywhere' && j[3].toLowerCase().indexOf('anywhere') < 0) mode = '<span class="rsmall"> · Anywhere</span>';
      var pi = j[16];   // a live row has the day but no preformatted date at [9]
      var info = [j[19], pi ? MONTHS[Math.floor(pi / 100) % 100 - 1] + ' ' + (pi % 100) + ', ' + Math.floor(pi / 10000) : ''].filter(Boolean);
      details = '<details class="rowmore"><summary>Details</summary>' + esc(info.join(' · ')) + '<a href="' + P + '/job/' + j[0] + '/">View full job</a></details>';
    }
    return '<li class="job' + (j[11] ? ' feat' : '') + '"><a href="' + P + '/job/' + j[0] + '/"' + (fw ? ' data-fw="1"' : fb ? ' data-fb="1"' : '') + '>' + avatar(j[2], j[21], false, j[5]) +
      '<span><span class="jt">' + esc(j[1]) + '</span><span class="js">' + esc(j[2]) + (place ? ' · ' + flags(j[24]) + loc : '') +
      (more ? ' · +' + more + ' more location' + (more > 1 ? 's' : '') : '') + mode + '</span>' + (sum && j[29] ? '<span class="jx">' + esc(j[29]).replace(/…$/, '<span class="rwide">…</span>') + '</span>' : '') + '</span>' +
      '<span class="jr"><span class="jp' + (j[8] ? '' : ' none') + '">' + price + '</span><span class="pills">' + pills + '</span><time' + (tx ? ' data-t="' + tx * 60 + '"' : '') + (ag[1] ? ' class="new"' : '') + '>' + esc(ag[0]) + '</time></span></a>' + details + '</li>';
  }
  // 23 Dec 2026: without scripts the disclosure reveals the row's own tags and excerpt above it. Keep the
  // opener under the thumb by putting them below it when possible. Read the current tags, including personal ones.
  document.addEventListener('toggle', function (ev) {
    var d = ev.target;
    if (!d.open || !d.matches('.rowmore')) return;
    var a = d.previousElementSibling, facts = d.querySelector('.rfacts') || document.createElement('div');
    facts.className = 'rfacts'; facts.textContent = '';
    var tags = Array.prototype.map.call(a.querySelectorAll('.pills .pill:not([hidden]):not(.key):not(.saved-mark):not([data-work])'), function (p) { return p.textContent; });
    if (tags.length) facts.textContent = tags.join(' · ');
    var excerpt = a.querySelector('.jx');
    if (excerpt) {
      var copy = facts.appendChild(excerpt.cloneNode(true));
      // The search record sometimes ends partway through a sentence. Label that fragment even without the desktop ellipsis.
      if (copy.querySelector('.rwide')) copy.insertAdjacentHTML('afterbegin', '<b>Excerpt</b> ');
    }
    d.insertBefore(facts, d.firstElementChild.nextSibling);
  }, true);
  // The search page has rowActs (app.js). Ready-made lists use the very same saved record, including its notes and status.
  function listBookmark(a, slug, company) {
    var li = a.parentNode, title = a.querySelector('.jt').textContent;
    var b = document.createElement('button'); b.className = 'rmark'; b.type = 'button';
    b.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M7 4h10v16l-5-4-5 4z"/></svg>';
    var paint = function () {
      var st = HRN.jobState(slug);
      b.disabled = st.kept; b.setAttribute('aria-pressed', st.saved ? 'true' : 'false');
      b.setAttribute('aria-label', (st.kept ? 'In My jobs' : st.saved ? 'Remove saved job' : 'Save job') + ': ' + title);
    };
    b.addEventListener('click', function () {
      HRN.saveJob({ s: slug, t: title, c: company, l: a.querySelector('.ava.has') ? 1 : 0 }); repaintRows();
    });
    b.paint = paint; li.appendChild(b); paint();
  }
  // the visitor's own mark in a row: "Saved", "Applied", ... On a phone the bookmark says "Saved"; the others stand in sight there too (.key)
  var STAGE = { saved: 'Saved', closed: 'Closed out', offer: 'Offer', interview: 'Interviewing' };
  function mineMark(a, rec) {
    var pills = a.querySelector('.pills'), old = a.querySelector('.saved-mark'), fbs = pills ? pills.querySelectorAll('.fitb') : [];
    if (old) old.remove();
    if (rec && pills) (fbs.length ? fbs[fbs.length - 1] : pills).insertAdjacentHTML(fbs.length ? 'afterend' : 'afterbegin', '<span class="pill acc saved-mark' + (rec.st === 'saved' ? '' : ' key') + '">' + (STAGE[rec.st] || 'Applied') + '</span>');
  }
  // 23 Dec 2026: a job saved on its own page, in another tab or by the account left this list's bookmark empty, and a tap on it removed the job
  function repaintRows() {
    var mine = get('hrn_jobs', {});
    Array.prototype.forEach.call(document.querySelectorAll('.job > a[data-d]'), function (a) {
      var m = (a.getAttribute('href') || '').match(/\/job\/([^/]+)\/?$/), b = a.parentNode.querySelector('.rmark');
      if (m) mineMark(a, mine[decodeURIComponent(m[1])]);
      if (b && b.paint) b.paint();
    });
  }
  document.addEventListener('hrn:jobs', repaintRows);
  // mark cards of jobs the visitor already saved, applied to or opened (works for static and script-built lists)
  function decorate(scope) {
    freshen();                                              // whole page, not only `scope`: the search page fills its preview pane just before it calls this
    var mine = get('hrn_jobs', {}), seen = {};
    get('hrn_seen', []).forEach(function (x) { seen[x.s] = 1; });
    (scope || document).querySelectorAll('.job > a').forEach(function (a) {
      if (a.getAttribute('data-d')) return;
      var m = (a.getAttribute('href') || '').match(/\/job\/([^/]+)\/?$/);
      if (!m) return;
      a.setAttribute('data-d', '1');
      var sub = a.querySelector('.js');                       // rows of a company the visitor chose to hide disappear from ready-made lists too
      if (sub && mute.c[sub.textContent.split(' · ')[0]]) { a.parentNode.hidden = true; return; }
      var slug = decodeURIComponent(m[1]), rec = mine[slug];
      if (sub && a.parentNode.querySelector('.rowmore') && !a.closest('#results')) listBookmark(a, slug, sub.textContent.split(' · ')[0]);
      if (rec) mineMark(a, rec);
      else if (seen[slug]) a.parentNode.classList.add('seen');
    });
    fitMark(scope);
    if (homeButtons) homeButtons(scope || document);
  }
  /* "Are you sure?" drawn on the page, next to the button that was pressed. The browser's own confirm() and prompt() windows are
     switched off in some browsers and in-app views; there they answer "no" without showing anything, so a Delete button did
     nothing at all (the owner pressed Delete on a job on 18 Nov 2026 and no request ever left the page). sure() resolves to
     true or false; askText() to the text typed, or null. */
  function sureBox(btn, text, inner, pick) {
    return new Promise(function (done) {
      var old = document.querySelector('.sure-box'); if (old && old._end) old._end();
      var box = document.createElement('div'), inDom = btn && btn.parentNode && document.body.contains(btn) && btn.getClientRects().length > 0;      // a hidden button would hide the question too
      box.className = 'sure-box' + (inDom ? '' : ' float'); box.setAttribute('role', 'alertdialog'); box.setAttribute('aria-label', text);
      box.innerHTML = '<p class="sure-t">' + esc(text) + '</p>' + inner;
      var end = function (v) { if (!box.parentNode) return; box.parentNode.removeChild(box); if (inDom && btn.focus) { try { btn.focus(); } catch (e) {} } done(v); };
      box._end = function () { end(pick(box, false)); };
      box.addEventListener('click', function (ev) { var b = ev.target.closest ? ev.target.closest('[data-sure]') : null; if (b) { ev.preventDefault(); ev.stopPropagation(); end(pick(box, b.getAttribute('data-sure') === '1')); } });
      box.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') end(pick(box, false)); else if (ev.key === 'Enter' && ev.target.tagName === 'INPUT') { ev.preventDefault(); end(pick(box, true)); } });
      if (inDom) btn.parentNode.insertBefore(box, btn.nextSibling); else document.body.appendChild(box);
      var first = box.querySelector('input') || box.querySelector('[data-sure="0"]'); if (first) { try { first.focus(); if (first.select) first.select(); } catch (e) {} }
    });
  }
  function sure(btn, text, yes) {
    return sureBox(btn, text, '<p class="sure-act"><button type="button" class="btn sm" data-sure="1">' + esc(yes || 'Yes') + '</button><button type="button" class="btn ghost sm" data-sure="0">Cancel</button></p>',
      function (box, ok) { return !!ok; });
  }
  function askText(btn, text, value, yes) {
    return sureBox(btn, text, '<p class="sure-act"><input type="text" maxlength="80" value="' + esc(value || '') + '" aria-label="' + esc(text) + '"><button type="button" class="btn sm" data-sure="1">' + esc(yes || 'Save') +
      '</button><button type="button" class="btn ghost sm" data-sure="0">Cancel</button></p>', function (box, ok) { return ok ? box.querySelector('input').value : null; });
  }
  /* A pasted posting -> the fields of the form, by plain rules (seen on hirehi.ru, 18 Nov 2026: "paste the text and the fields fill
     themselves"; there an AI does it, here nothing leaves the browser). What the rules do not find stays for the person to type. */
  function readPosting(text) {
    var lines = String(text || '').replace(/\r/g, '').split('\n').map(function (l) { return l.replace(/[​-‍﻿]/g, '').trim(); }), out = {}, used = {};
    var body = lines.filter(Boolean), all = body.join('\n');
    if (!body.length || all.length < 60) return out;           // a word or two is not a posting
    var label = function (names) {                              // "Location: Berlin", "Salary - $90K", "Company | Acme"
      for (var i = 0; i < body.length; i++) {
        var m = new RegExp('^(?:[^A-Za-z0-9]{0,4})(?:' + names + ')\\s*[:\\-–|]\\s*(.{2,140})$', 'i').exec(body[i]);
        if (m) { used[i] = 1; return m[1].trim(); }
      }
      return '';
    };
    var url = /https?:\/\/[^\s<>"')\]]+/g, links = all.match(url) || [];
    var apply = links.filter(function (u) { return /apply|career|jobs?[./-]|greenhouse|lever\.co|ashby|workable|workday|recruitee|personio|teamtailor|smartrecruiters/i.test(u); })[0] || links[0] || '';
    if (apply) out.apply_url = apply.replace(/[.,;]+$/, '');
    var t = label('job title|title|position|role|vacancy');
    if (!t) for (var i = 0; i < body.length; i++) {            // else the first line that reads like a title
      var l = body[i].replace(/#[\w-]+/g, '').replace(/^[^A-Za-z0-9(]+/, '').replace(/^(?:we(?:['’]| a)re hiring|hiring|now hiring|vacancy|job|open role|open position)\s*[:!\-–]\s*/i, '').trim();
      if (l.length >= 4 && l.length <= 120 && !/^https?:/i.test(l) && !/[.!?]$/.test(l) && l.split(' ').length <= 14) { t = l; used[i] = 1; break; }
    }
    if (t) {
      var at = /^(.{4,90}?)\s+(?:at|@)\s+([A-Z][\w&.,' -]{1,60})$/.exec(t);             // "Senior Engineer at Acme"
      if (at) { t = at[1].trim(); out.company = at[2].trim(); }
      out.title = t.replace(/\s*[(\[](?:m\/f\/d|f\/m\/d|m\/w\/d|all genders)[)\]]/i, '').replace(/\s{2,}/g, ' ').slice(0, 120);
    }
    var co = label('company|employer');
    if (co) out.company = co.slice(0, 80);
    var pay = label('salary|compensation|pay|rate');
    if (!pay) { var pm = /(?:[$€£]\s?\d[\d,.]*\s?[kK]?(?:\s?(?:-|–|—|to)\s?[$€£]?\s?\d[\d,.]*\s?[kK]?)?|\d{2,3}(?:[,.]\d{3})?\s?[kK]?\s?(?:-|–|—|to)\s?\d{2,3}(?:[,.]\d{3})?\s?[kK]?\s?(?:USD|EUR|GBP|usd|eur|gbp))(?:\s?(?:\/|per|a|an)\s?(?:year|yr|annum|month|mo|hour|hr))?/.exec(all); if (pm) pay = pm[0]; }
    if (pay) out.salary = pay.replace(/\s+/g, ' ').trim().slice(0, 60);
    var loc = label('location|where|based in|office|city');
    var remote = /\b(?:fully remote|100% remote|remote[- ]first|remote|work from home|work from anywhere|wfh|distributed team)\b/i.test(all) && !/\b(?:not remote|no remote|on-?site only)\b/i.test(all);
    var hybrid = /\bhybrid\b/i.test(all);
    if (!loc && remote) { var rg = /\bremote\s*(?:[,(–-]|in|within|from|across)\s*\(?((?:the )?(?:US|USA|United States|UK|United Kingdom|EU|Europe|EMEA|APAC|LATAM|Americas|Canada|Germany|worldwide|anywhere))\b/i.exec(all); loc = rg ? 'Remote, ' + rg[1].replace(/^the /i, '').trim() : 'Remote'; }
    if (loc) out.location = loc.replace(/\s+/g, ' ').slice(0, 120);
    if (remote && !hybrid) out.remote = true;
    var ty = label('employment type|job type|type|contract type|commitment') + ' ' + all.slice(0, 1500);
    out.etype = /\bintern(?:ship)?\b/i.test(ty) ? 'Internship' : /\bpart[- ]time\b/i.test(ty) ? 'Part-time' : /\b(?:contract(?:or)?|freelance|temporary|fixed[- ]term)\b/i.test(ty) ? 'Contract' : /\bfull[- ]time\b/i.test(ty) ? 'Full-time' : '';
    var rest = body.filter(function (l, i) { return !used[i] && !/^https?:\/\/\S+$/.test(l) && !/^(?:full[- ]time|part[- ]time|contract|internship|remote|hybrid|on-?site)$/i.test(l) && !/^(?:[^A-Za-z0-9]{0,4})(?:location|where|salary|compensation|pay|rate|company|employer|employment type|job type|type|apply|how to apply|contact)\s*[:\-–|]/i.test(l); }).join('\n').replace(url, '').replace(/[ \t]{2,}/g, ' ').trim();
    if (rest.length > 1500) { rest = rest.slice(0, 1500); rest = rest.slice(0, Math.max(rest.lastIndexOf('. '), rest.lastIndexOf('\n'), 1200) + 1).trim(); }
    if (rest.length >= 80) out.description = rest;
    return out;
  }
  // the jobs that fit the For you answers (hrn_profile), newest first: the home window's "For you" tab and the account's "Jobs that fit
  // you". null when no answer is given.
  function fitTest(p) {
    p = p || {};
    var cats = p.cats || [], skills = p.skills || [], pay = Number(p.pay) || 0;
    if (!cats.length && !skills.length && !p.where && !pay && !p.nopay && !p.etype && !(p.shift || []).length) return null;
    return function (j) {
      if (j[22] || (cats.length && cats.indexOf(j[5]) < 0)) return false;
      if ((p.where === 'remote' && !j[4]) || (p.where === 'hybrid' && !j[25]) || (p.where === 'office' && j[4])) return false;
      if (p.etype && !etIs(j[19], p.etype)) return false;
      var sh = (j[32] || '').split(','), can = (p.shift || []).some(function (k) { return sh.indexOf(k) >= 0; });
      if ((p.shift || []).length && !can && (p.shift.length === 1 || ['day', 'evening', 'night'].some(function (k) { return sh.indexOf(k) >= 0; }))) return false;
      if (pay && j[13] && j[13] < pay || p.nopay && !j[8]) return false;
      return !skills.length || j[7].some(function (t) { return skills.indexOf(t) >= 0; });
    };
  }
  /* ---------- The visitor's fit on every job (27 Nov 2026, from the owner's study of Jobright: a match on every card and job page, not only
     on For you). One profile, kept in this browser and never sent anywhere:
       hrn_profile  the For you answers: cats (kinds of work; catN their names), roles (job titles; rolePat their patterns), exp ('0' starting
                    out, '1' a few years, '2' many years, '3' leads people), where ('remote', 'hybrid', 'office' or ''), place (a country code;
                    pl = [its place slug, its region, its name]; placeGuess when it came from the time zone), etype (the search's job
                    types: 'Full-time', 'Part-time', 'Contract', 'Internship' or ''), pay (US dollars a year), nopay (hide jobs without
                    pay), skills (picked by hand, or found in a resume pasted on For you)
       hrn_resumes  up to five saved resumes, [{id, name, title (the job it is for), text, skills, primary, at}]: the skills of the primary
                    one count as the visitor's skills too (My jobs, the resume match checker, For you)
     fitAnswers() turns them into the answers the rules read; fitOf() is the rules, the same for For you, the job page, every card and Swipe:
     each answer gets a tick (1), a question mark (0, the posting does not say) or a cross (-1, it contradicts the answer), with the reason. */
  function fitCat(c) {             // a kind of work's name from its slug, where the page does not have it: "data-research" -> "Data research"
    c = String(c || '').replace(/-/g, ' ');
    return c.charAt(0).toUpperCase() + c.slice(1);
  }
  function fitPlace(p) {           // the country answer as {s: place slug, r: region, n: name}; a country guessed from the time zone counts once question 3 is answered
    if (!p || !p.place || (p.placeGuess && !p.whereSet) || !p.pl) return null;
    return { s: p.pl[0] || '', r: p.pl[1] || '', n: p.pl[2] || '' };
  }
  function fitAnswers(p, o) {      // o: skip (leave one question out), place (For you: from its menu), rx and names (For you: from the page), extra (resume skills)
    p = p || {}; o = o || {};
    var skip = o.skip || '', pl = o.place === undefined ? fitPlace(p) : o.place, cats = p.cats || (p.cat ? [p.cat] : []), roles = p.roles || [];
    var exp = p.exp != null ? p.exp : { Intern: '0', Junior: '0', Senior: '2', Lead: '3' }[p.lvl] || '';      // older profiles: a level name, "remote only", sal
    var where = p.where != null ? p.where : p.remote ? 'remote' : '', pay = p.pay != null ? Number(p.pay) || 0 : p.sal > 1 ? Number(p.sal) : 0;
    var skills = [], has = {}, rx = o.rx;
    (p.skills || []).concat(o.extra || []).forEach(function (s) { if (typeof s === 'string' && !has[s]) { has[s] = 1; skills.push(s); } });
    if (!rx) {
      rx = {};
      roles.forEach(function (r) { try { rx[r] = new RegExp((p.rolePat || {})[r] || '\\b' + String(r).replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'i'); } catch (e) {} });
    }
    var A = { cats: skip === 'work' ? [] : cats, roles: skip === 'work' ? [] : roles, rx: rx, names: o.names || p.catN || {},
      exp: skip === 'exp' || exp === '' ? '' : Number(exp), where: skip === 'where' ? '' : where || '',
      slug: skip === 'where' || skip === 'country' || !pl ? '' : pl.s || '', reg: pl ? pl.r || '' : '', cname: pl ? pl.n || '' : '',
      etype: skip === 'etype' ? '' : p.etype || '', shift: skip === 'shift' ? [] : p.shift || [], pay: skip === 'pay' ? 0 : pay, nopay: skip === 'pay' ? false : !!p.nopay, skills: skip === 'skills' ? [] : skills, set: has,
      lv: { Intern: -1, Junior: 0, '': 1, Senior: 2, Lead: 3 }, regs: { europe: 1, 'asia-pacific': 1, 'latin-america': 1, africa: 1 } };
    A.n = (A.cats.length || A.roles.length ? 1 : 0) + (A.exp !== '' ? 1 : 0) + (A.where || A.slug ? 1 : 0) + (A.etype ? 1 : 0) + (A.shift.length ? 1 : 0) + (A.pay || A.nopay ? 1 : 0) + (A.skills.length ? 1 : 0);
    return A;
  }
  function fitOf(j, A) {           // one job against the answers: {ok, half, no, n, s (For you sorts by it), bits: [[1|0|-1, reason, question]], hit: skills you have}
    var ok = 0, half = 0, no = 0, bits = [], hit = [], edge = 0, i;
    var put = function (v, t, q) { if (v > 0) ok++; else if (v < 0) no++; else half++; bits.push([v, t, q]); };
    var kf = function (v) { return '$' + (v >= 1000 ? Math.round(v / 1000) + 'K' : v); };
    if (A.cats.length || A.roles.length) {
      var byRole = '';
      for (i = 0; i < A.roles.length && !byRole; i++) if (A.rx[A.roles[i]] && A.rx[A.roles[i]].test(j[1])) byRole = A.roles[i];
      if (byRole || A.cats.indexOf(j[5]) >= 0) put(1, byRole || A.names[j[5]] || fitCat(j[5]), 'work');
      else put(-1, A.cats.length ? 'Another kind of work than you picked' : 'Not one of the job titles you picked', 'work');
    }
    if (A.exp !== '') {
      var lv = A.lv[j[6]] == null ? 1 : A.lv[j[6]], d = A.exp === 0 && lv <= 0 ? 0 : Math.abs(A.exp - lv), nm = j[6] ? j[6] + ' level' : 'Mid-level title';
      if (!d) put(1, nm, 'level');
      else if (d === 1) put(0, j[6] ? nm + ', a step ' + (lv > A.exp ? 'above' : 'below') + ' yours' : 'Title does not name a level', 'level');
      else put(-1, nm + ', ' + (lv > A.exp ? 'well above' : 'well below') + ' yours', 'level');
    }
    if (A.where || A.slug) {
      var pl = j[14] || [], inC = !!A.slug && pl.indexOf(A.slug) >= 0, res;
      var fromHome = function () {
        if (!j[4]) return null;
        if (!A.slug) return [1, 'Remote'];
        if (j[20]) return [1, 'Remote, open to any country'];
        if (inC) return [1, 'Remote, names ' + A.cname];
        if (A.reg && pl.indexOf(A.reg) >= 0 && pl.every(function (x) { return A.regs[x]; })) return [1, 'Remote across your region'];
        return pl.length ? null : [0, 'Remote, does not say from which countries'];
      };
      var onSite = function () { return j[4] ? null : !A.slug ? [1, 'On site or hybrid'] : inC ? [1, 'In ' + A.cname] : null; };
      var hybrid = function () { return !j[25] ? null : !A.slug ? [1, 'Hybrid'] : inC ? [1, 'Hybrid, in ' + A.cname] : null; };
      res = A.where === 'remote' ? fromHome() : A.where === 'hybrid' ? hybrid() : A.where === 'office' ? onSite() : onSite() || fromHome();
      if (!res) res = [-1, A.where === 'remote' ? (j[4] ? 'Remote, but not open to ' + A.cname : 'On site, you want remote')
        : A.where === 'hybrid' ? (j[25] ? 'Hybrid, but not in ' + A.cname : (j[4] ? 'Remote' : 'On site') + ', you want hybrid')
        : A.where === 'office' ? (j[4] ? 'Remote, you want an office' : 'Not in ' + A.cname)
        : j[4] ? 'Remote, but not open to ' + A.cname : 'Not in ' + A.cname];
      put(res[0], res[1], 'place');
    }
    if (A.etype) {                 // about six postings in ten do not say: a question mark, never a guess
      var et = { Contract: 'contract work', Internship: 'an internship' }[A.etype] || A.etype.toLowerCase();
      if (!j[19]) put(0, 'Does not say if it is ' + et, 'etype');
      else if (etIs(j[19], A.etype)) put(1, j[19], 'etype');
      else put(-1, j[19] + ', you want ' + et, 'etype');
    }
    if (A.shift.length) {          // the schedule the posting names (shifts.py): "day,weekend"; six in ten name none
      var SN = { day: 'Day shift', evening: 'Evening shift', night: 'Night shift' }, SW = { day: 'days', evening: 'evenings', night: 'nights', weekend: 'weekends' };
      var sh = (j[32] || '').split(','), says = function (k) { return sh.indexOf(k) >= 0; }, can = function (k) { return A.shift.indexOf(k) >= 0; };
      var times = ['day', 'evening', 'night'].filter(says), fit = times.filter(can), wants = A.shift.map(function (k) { return SW[k]; }).join(' or ');
      if (says('weekend') && can('weekend') && (!times.length || fit.length || A.shift.length === 1)) put(1, (fit.length ? SN[fit[0]] + ', w' : 'W') + 'eekend work', 'shift');
      else if (times.length && !fit.length) put(-1, SN[times[0]] + ', you want ' + wants, 'shift');
      else if (A.shift.length === 1 && can('weekend') && says('weekdays')) put(-1, 'Weekdays, you want weekends', 'shift');
      else if (says('rotating')) put(0, 'Shifts change', 'shift');
      else if (says('weekend')) put(0, (fit.length ? SN[fit[0]] + ', and' : 'Has') + ' some weekend work', 'shift');
      else if (fit.length) put(1, SN[fit[0]] + (says('weekdays') ? ', weekdays' : ''), 'shift');
      else if (says('weekdays') && can('day')) put(1, 'Weekdays', 'shift');
      else put(0, 'Does not name its shift', 'shift');
    }
    if (A.pay || A.nopay) {
      if (j[13]) {
        if (A.pay && j[13] < A.pay) put(-1, 'Pay tops out at ' + kf(j[13]) + ', under your ' + kf(A.pay), 'pay');
        else {
          // the lower end of the yearly US-dollar range, read from the pay line; 0 when it cannot be read
          var m = /(\d{1,3}(?:[ , ]\d{3})+|\d[\d.]*)\s?(k)?/i.exec(j[8] || ''), lo = m ? parseFloat(m[1].replace(/[ , ]/g, '')) * (m[2] ? 1000 : 1) : 0;
          if (!(lo >= 10000 && lo <= j[13])) lo = 0;
          if (!A.pay) put(1, 'States pay', 'pay');
          else if (lo >= A.pay) put(1, 'Whole range is above ' + kf(A.pay), 'pay');
          else { edge = 1; put(1, 'Top of the range, ' + kf(j[13]) + ', reaches ' + kf(A.pay), 'pay'); }
        }
      } else if (!j[8]) put(A.nopay ? -1 : 0, 'Does not state pay', 'pay');
      else if (!A.pay) put(1, 'States pay', 'pay');
      else if (/^\$\d{2,3}(\.\d+)?K$/.test(j[8])) {           // one yearly figure, "$50K": it has no top of a range (j[13])
        var one = parseFloat(j[8].slice(1)) * 1000;
        put(one < A.pay ? -1 : 1, one < A.pay ? 'Pays ' + kf(one) + ', under your ' + kf(A.pay) : 'Pays ' + kf(one), 'pay');
      }
      else put(0, 'Pay is given per hour or in another currency', 'pay');
    }
    if (A.skills.length) {
      var tags = j[7] || [];
      for (i = 0; i < tags.length; i++) if (A.set[tags[i]]) hit.push(tags[i]);
      if (hit.length) put(1, (hit.length === 1 ? 'Your skill: ' : hit.length + ' of your skills: ') + hit.slice(0, 4).join(', ') + (hit.length > 4 ? ' and more' : ''), 'skills');
      else if (A.n === 1) put(-1, tags.length ? 'Names none of your skills' : 'Names no skills', 'skills');     // skills are the only answer: no match
      else put(0, tags.length ? 'Asks for skills you did not pick' : 'Names no skills', 'skills');
    }
    return { ok: ok, half: half, no: no, n: A.n, s: ok * 10 + half * 3 + Math.min(hit.length, 5) - edge * 0.5, bits: bits, hit: hit };
  }
  function fitNew(j, now) {        // "New today · apply early": we first saw it on the employer's list in the last 24 hours (j[28]), and the employer dates it that day or the day before
    var seen = (j[28] || 0) * 60000, d = j[16] || 0;
    if (!seen || !d || now - seen > 864e5 || seen - now > 36e5) return false;
    var day = Date.UTC(Math.floor(d / 10000), Math.floor(d / 100) % 100 - 1, d % 100), n = new Date(now);
    if (new Date(n.getFullYear(), n.getMonth(), n.getDate()) - new Date(Math.floor(d / 10000), Math.floor(d / 100) % 100 - 1, d % 100) > 1.5 * 864e5) return false;   // the row says "2d" (ageOf)
    return seen - day < 2 * 864e5 && day - seen < 864e5;
  }
  function fitBadges(j, A, h1b, now, max) {   // the marks of a job, best first: [class, text, tip]. A card shows two at most (Fits you, New today, the H-1B mark)
    var out = [], w, h = h1b && h1b[j[2]];
    if (h && j[24] && j[24].length && j[24].length < 3 && j[24].indexOf('US') < 0 && j[24].indexOf('PR') < 0) h = null;     // a US visa says nothing about a job in Madrid (build.py h1b_pill)
    if (A && A.n >= 2) {
      w = fitOf(j, A);
      out.push([w.no ? 'fitb no' : w.ok === w.n ? 'fitb all' : 'fitb', 'Fits you ' + w.ok + '/' + w.n,
        w.bits.map(function (b) { return (b[0] > 0 ? '✓ ' : b[0] < 0 ? '✗ ' : '? ') + b[1]; }).join(' · ')]);
    }
    if (fitNew(j, now)) {
      var hrs = Math.round((now - j[28] * 60000) / 36e5);
      out.push(['fitb nw', 'New today · apply early', 'We first saw it on the employer’s careers page ' + (hrs < 1 ? 'within the hour' : hrs === 1 ? 'an hour ago' : hrs + ' hours ago') + '. How many people applied is not known.']);
    }
    // 23 Dec 2026 (build.py h1b_say): "H-1B sponsor" said of the posting what only the employer's past filings show. It is "Past H-1B
    // filings" with the reason, and a posting that mentions sponsorship itself (its perk, j[18]) says "Visa sponsorship"; one
    // that refuses it (j[33], since 24 Dec 2026) says "No visa sponsorship". These two need no filings and hold in any country.
    var says = j[33] ? -1 : (j[18] || []).indexOf('Visa sponsorship') >= 0 ? 1 : 0;
    if (says || h && h[0] > 0) {
      var past = !(h && h[0] > 0) ? '' : ' ' + j[2] + ' had ' + h[0].toLocaleString('en-US') + ' certified H-1B ' + (h[0] === 1 ? 'filing' : 'filings') + ' in FY ' + h[1] + ' (US Department of Labor).';
      out.push(says > 0 ? ['fitb h1b', 'Visa sponsorship', 'The posting offers visa sponsorship or says it may be possible.' + past]
        : says ? ['fitb h1b', 'No visa sponsorship', 'The posting says it does not offer visa sponsorship.' + past]
          : ['fitb h1b', 'Past H-1B filings', past.slice(1) + ' This posting doesn’t confirm sponsorship.']);
    }
    return out.slice(0, max || 2);
  }
  function askApplied(me, now, never, asked, rec) {   // ask "Did you apply?" about the job whose Apply was pressed (me, sessionStorage)?
    // only after a real press that took the visitor away (me.gone), within 2 hours, once per job, never after "Don't ask again", and not when
    // My jobs already has it past "Saved"
    return !!(me && me.s && me.gone && now - me.at <= 2 * 36e5 && now >= me.at && !never && !(asked && asked[me.s]) && !(rec && rec.st && rec.st !== 'saved'));
  }
  function followDue(all, now) {   // the applied jobs of My jobs whose follow-up day ("Remind me to follow up in 7 days") has come
    return Object.keys(all || {}).filter(function (k) { var r = all[k]; return !!(r && r.fu && r.fu <= now && r.st === 'applied'); });
  }
  // saved resumes (hrn_resumes): the list, the primary one, the skills a text names, and saving one (null when five are kept already)
  function cvList() {
    var x = get('hrn_resumes', []);
    return Array.isArray(x) ? x.filter(function (r) { return r && typeof r.text === 'string'; }) : [];
  }
  function cvPrimary() {
    var l = cvList();
    return l.filter(function (r) { return r.primary; })[0] || l[0] || null;
  }
  function cvSkillsOf(text) {      // the skills this site tracks that a text names (data/skills.json, read as For you and the resume checker read it)
    return fetch(P + '/data/skills.json').then(function (r) { return r.json(); }).then(function (pats) {
      var got = [];
      pats.forEach(function (x) { try { if (new RegExp(x[1], 'i').test(text)) got.push(x[0]); } catch (e) {} });
      return got;
    });
  }
  function cvSave(r) {
    var l = cvList(), i = -1;
    l.forEach(function (x, k) { if ((r.id && x.id === r.id) || x.text === r.text) i = k; });
    if (i < 0 && !/^rb-/.test(r.id || '') && l.filter(function (x) { return !/^rb-/.test(x.id); }).length >= 5) return null;
    var rec = { id: r.id || 'cv' + Date.now().toString(36), name: String(r.name || '').slice(0, 60), title: String(r.title || '').slice(0, 80),
      text: String(r.text || '').slice(0, 30000), skills: (r.skills || []).slice(0, 200), at: Date.now() };
    if (i >= 0) { rec.id = l[i].id; rec.primary = !!l[i].primary; if (!rec.name) rec.name = l[i].name; if (!rec.title) rec.title = l[i].title; l[i] = rec; }
    else { rec.primary = !l.some(function (x) { return x.primary; }); l.push(rec); }
    set('hrn_resumes', l);
    return l;
  }
  /* The resumes made in the builder (23 Dec 2026, one resume library): the open one is hrn_resume, the others wait in hrn_resume_set
     with their data; a resume kept only in the account (far) has none here yet. My jobs lists them beside the pasted ones, can match
     jobs to one (an hrn_resumes record 'rb-<id>' holds its text and skills, refreshed when the resume changes), and an applied job
     remembers the resume that was open when it was marked (rv: {id, n}). */
  function rbList() {
    var cur = get('hrn_resume', null), st = get('hrn_resume_set', null), out = [];
    var has = function (d) { return !!(d && typeof d === 'object' && ((d.name || '') + (d.summary || '') + (Array.isArray(d.exp) ? d.exp.map(function (x) { return (x && (x.role || '') + (x.text || '')) || ''; }).join('') : '')).trim()); };
    var items = st && Array.isArray(st.items) ? st.items.filter(function (x) { return x && typeof x.id === 'string'; }) : [{ id: 'r1', label: '' }];
    var curId = st && st.cur || items[0].id;
    items.forEach(function (it) {
      var d = it.id === curId ? cur : it.data;
      if (!has(d) && !it.far) return;
      d = d || {};
      out.push({ id: it.id, acc: it.acc || '', far: !!it.far && !has(d), cur: it.id === curId, d: d,
        n: String(it.label || d.title || d.name || 'Untitled resume').slice(0, 60), title: String(d.title || '').slice(0, 80) });
    });
    return out;
  }
  function rbText(d) {
    var out = [d.title, d.summary, d.skills];
    ['exp', 'proj', 'cert', 'edu', 'course', 'award', 'vol'].forEach(function (k) {
      (Array.isArray(d[k]) ? d[k] : []).forEach(function (x) { if (x && typeof x === 'object') out.push(x.role, x.name, x.what, x.org, x.text); });
    });
    return out.filter(function (x) { return typeof x === 'string' && x.trim(); }).join('\n');
  }
  function rbHref(r) { return P + '/resume/' + (r.far && r.acc ? '#acc=' + encodeURIComponent(r.acc) : r.cur ? '' : '#open=' + encodeURIComponent(r.id)); }
  // a saved job becomes an applied one: the contact, the town, the note and the rest that the person kept with it stay (24 Dec 2026)
  function nowApplied(rec, me, now) { return Object.assign({ at: now, note: '' }, rec || {}, { t: me.t, c: me.c, l: me.l, st: 'applied', sa: now }); }
  function sentWith(rec) {      // the builder resume open when a job is marked Applied: most often the one sent; My jobs lets it be changed
    if (rec && rec.st === 'applied' && !rec.rv) { var c = rbList().filter(function (r) { return r.cur; })[0]; if (c) rec.rv = { id: c.id, n: c.n, g: 1 }; }      // g: our guess, until the person says so
    return rec;
  }

  /* ---------- "Fits you", "New today" and the H-1B mark on the cards of every list. Since 1 Dec 2026 the build writes "New today" and
     the H-1B mark into its own cards for every visitor (build.py new_mark, h1b_pill) and card() below draws them too; "Fits you" needs the
     visitor's answers and stays here. For a visitor with answers a card this script drew has its row already (card() keeps it); for the
     cards a page was built with, the rows are asked of our server, 60 to a request (rowsOf), and the build's marks give way to the whole
     set. Two marks at most, at the start of the card's line of tags. ---------- */
  var ROWS = {}, fitMemo = null, fitWait = null, fitQ = [], fitT = 0;
  // The employers with certified H-1B filings (data/h1b-co.json, {name: [filings, fiscal year]}): a static file the build writes, read
  // once a page and only when a card this script draws names an employer the page did not say about (no call to our server's search).
  // A page may hand over its own part first (h1bSeed: the first screen of /jobs/), each employer with its filings or 0.
  var H1BS = {}, h1bAll = false, h1bWait = null;
  function h1bOf(c) { return H1BS[c] !== undefined ? H1BS[c] : h1bAll ? 0 : undefined; }
  function h1bSeed(m) { for (var k in m || {}) if (H1BS[k] === undefined) H1BS[k] = m[k]; }
  function h1bLoad() {
    if (!h1bWait) h1bWait = fetch(P + '/data/h1b-co.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; })
      .then(function (m) { for (var k in m || {}) H1BS[k] = m[k]; h1bAll = true; return H1BS; });
    return h1bWait;
  }
  function fitMine() {             // {p: the answers, A, cv: the primary resume} or null when the visitor has given nothing
    if (fitMemo === null) {
      var p = get('hrn_profile', null) || {}, cv = cvPrimary(), A = fitAnswers(p, { extra: cv ? cv.skills : [] });
      fitMemo = A.n ? { p: p, A: A, cv: cv } : false;
    }
    return fitMemo || null;
  }
  function fitReady() {            // the profile with its country filled in (profiles saved before 27 Nov 2026 hold only its code) and the H-1B list
    if (fitWait) return fitWait;
    var me = fitMine();
    if (!me) return (fitWait = Promise.resolve(null));
    var place = me.p.place && !me.p.pl ? fetch(P + '/data/geo.json').then(function (r) { return r.json(); }).then(function (G) {
      var c = G.c && G.c[me.p.place]; if (!c) return;
      var p = get('hrn_profile', {}); p.pl = [c[1] || '', c[4] || '', c[0] || '']; set('hrn_profile', p);
      me.p = p; me.A = fitAnswers(p, { extra: me.cv ? me.cv.skills : [] });
    }).catch(function () {}) : null;
    return (fitWait = Promise.all([h1bLoad(), place]).then(function (a) { me.h1b = a[0] || {}; return me; }));
  }
  function fitPill(b) {            // one mark as a card shows it; "· apply early" gives way on a computer's narrow column of tags (style.css)
    return '<span class="pill ' + b[0] + '" title="' + esc(b[2]) + '">' + esc(b[1]).replace(' · apply early', '<span class="fx"> · apply early</span>') + '</span>';
  }
  function fitMark(scope) {
    var me = fitMine();
    Array.prototype.forEach.call((scope || document).querySelectorAll('.job > a'), function (a) {
      if (a.getAttribute('data-fb') || (a.closest && a.closest('#fy-list,#closed'))) return;      // For you writes its own fit line
      if (!me && !a.getAttribute('data-fw')) return;        // without answers: a built card has its marks; a drawn one may wait for the H-1B list
      var m = (a.getAttribute('href') || '').match(/\/job\/([^/?#]+)\/?$/);
      if (!m) return;
      a.setAttribute('data-fb', '1'); fitQ.push([a, decodeURIComponent(m[1])]);
    });
    if (!fitQ.length) return;
    clearTimeout(fitT); fitT = setTimeout(fitFlush, 50);          // the rows that slide into a live list one at a time go in one request
  }
  function fitFlush() {
    var q = fitQ.splice(0, fitQ.length), mine = fitMine();
    if (!q.length) return;
    (mine ? fitReady() : h1bLoad().then(function (m) { return { A: null, h1b: m }; })).then(function (me) {
      if (!me) return;
      var need = [];
      if (mine) q.forEach(function (x) { if (!ROWS[x[1]] && need.indexOf(x[1]) < 0 && need.length < 180) need.push(x[1]); });     // only "Fits you" needs a built card's row
      return (need.length ? rowsOf(need).then(function (rows) { rows.forEach(function (j) { ROWS[j[0]] = j; }); }, function () {}) : Promise.resolve()).then(function () {
        var now = Date.now();
        q.forEach(function (x) {
          var j = ROWS[x[1]], pills = x[0].querySelector('.pills');
          if (!j || !pills) return;
          // the marks the build or card() wrote give way to the whole set, by the same rules; a card whose row did not come keeps them
          Array.prototype.forEach.call(pills.querySelectorAll('.fitb'), function (el) { el.parentNode.removeChild(el); });
          pills.insertAdjacentHTML('afterbegin', fitBadges(j, me.A, me.h1b, now, 2).map(fitPill).join(''));
        });
      });
    });
  }
  if (fitMine()) fitReady();
  window.HRN = { fitAnswers: fitAnswers, fitOf: fitOf, fitNew: fitNew, fitBadges: fitBadges, fitMine: fitMine, fitReady: fitReady, h1bSeed: h1bSeed, cvList: cvList, cvPrimary: cvPrimary, cvSave: cvSave, cvSkillsOf: cvSkillsOf,
    fitTest: fitTest, readPosting: readPosting, jobAsk: jobAsk, sure: sure, askText: askText, mute: mute, saveMute: function () { set('hrn_mute', mute); }, parse: parse, match: match, load: load, loadHead: loadHead, fromApi: fromApi, rowsOf: rowsOf, listOf: listOf, fitQuery: fitQuery, heavyOk: heavyOk, collapse: collapse, card: card, decorate: decorate, payShown: payShown, get: get, set: set, syncNow: syncNow, syncOn: syncOn, syncApi: syncApi, esc: esc, today: today, base: P };

  /* (the search page's own line for a visitor without answers stands among the results since 21 Dec 2026: assets/app.js, askFit) */

  /* ---------- "Save this list" on a list page: the list goes into My jobs as the search that gives the same jobs, and My jobs counts
     the jobs posted since the last look. A second press takes it out again. Nothing is sent anywhere. ---------- */
  Array.prototype.forEach.call(document.querySelectorAll('[data-save-list]'), function (btn) {
    var qs = btn.getAttribute('data-save-list'), label = btn.getAttribute('data-label') || document.title;
    var paint = function () {
      var on = get('hrn_searches', []).some(function (x) { return x.qs === qs; });
      btn.textContent = on ? 'Saved to My jobs ✓' : 'Save this list'; btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    };
    paint();
    btn.addEventListener('click', function () {
      var all = get('hrn_searches', []), had = all.some(function (x) { return x.qs === qs; });
      all = had ? all.filter(function (x) { return x.qs !== qs; }) : [{ qs: qs, label: label, seen: today() }].concat(all);
      set('hrn_searches', all.slice(0, 30)); paint();
    });
  });

  // The order of the home page's window, the same as build.py home_pick(): IT first, then other desk work, then everything else, at most 4, 2 and 1 of each in
  // seven rows; inside a group the newest hour first, in one hour a job that states its pay, then the newest; one job an employer, no vacancy twice (k: its
  // marks); a place a thin group leaves open goes to the next best row, and jobs over three days old come last. fresh_test.js runs both on one list.
  function homePick(rows, cap, now, lead) {
    var MIX = [4, 2, 1], old = now - 259200, out = [], cos = {}, had = {}, n = [0, 0, 0];
    var take = function (r) { cos['c ' + r.co] = 1; r.k.forEach(function (m) { had['k ' + m] = 1; }); };
    var cmp = function (a, b) {
      return (a.ts < old ? 1 : 0) - (b.ts < old ? 1 : 0) || a.g - b.g || Math.floor(b.ts / 3600) - Math.floor(a.ts / 3600) || (a.pay ? 0 : 1) - (b.pay ? 0 : 1) || b.ts - a.ts ||
        (a.slug < b.slug ? -1 : a.slug > b.slug ? 1 : 0);
    };
    (lead || []).forEach(take);
    rows = rows.slice().sort(cmp);
    [false, true].forEach(function (wide) {
      rows.forEach(function (r) {
        if (out.length >= cap || cos['c ' + r.co] || r.k.some(function (m) { return had['k ' + m]; }) || (!wide && (r.ts < old || n[r.g] >= MIX[r.g]))) return;
        out.push(r); take(r); n[r.g]++;
      });
    });
    return out.sort(cmp);
  }

  /* ---------- live lists: the home "Latest jobs" window and the first page of /new/ take the newest jobs from /api/latest, on load
     and then once a minute while the tab is in view. On /new/ a job the server found after the page was built slides in where its posting
     time puts it (for a new job, the top), one row at a time; the home window shows homePick() of its rows and the new ones, so its order
     stays the one the build gave it (IT and office vacancies first). Its row says when we found it ("Found 3 minutes ago") and, when the
     employer's date is more than a day earlier, that date too ("posted Aug 21"). Both come from the server unchanged; a job without a
     time we found it gets no such line. If the request fails, the list stays as the build wrote it. ---------- */
  (function () {
    var ul = document.querySelector('ul.jobs[data-live]');
    if (!ul || !window.fetch) return;
    var home = ul.getAttribute('data-live') === 'home', since = ul.getAttribute('data-since') || '';
    var cap = home ? ul.children.length : 0;                // the home window keeps its size: a row in, the bottom row out
    var calm = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
    // The jobs the first request brings go in at once, without the slide and the glow: they belong to the page as it opens, and a
    // window that keeps moving for three seconds after the first paint is what PageSpeed's Speed Index counts as a page still loading
    // (20 Nov 2026). Only the jobs found while the page stays open slide in.
    var still = true;
    var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], thisYear = new Date().getFullYear();
    var dayName = function (y, m, d) { return MON[m - 1] + ' ' + d + (y !== thisYear ? ', ' + y : ''); };
    var isoDay = function (iso) { var m = /^(\d{4})-(\d\d)-(\d\d)/.exec(iso || ''); return m ? [+m[1], +m[2], +m[3]] : null; };
    // the time a row sorts by, in seconds: what the build sorts by too (the exact posting time, or the start of the posting day, UTC)
    var rowTs = function (li) {
      if (li.getAttribute('data-ts')) return +li.getAttribute('data-ts');
      var t = li.querySelector('time'); if (!t) return 0;
      if (t.getAttribute('data-t')) return +t.getAttribute('data-t');
      var d = isoDay(t.getAttribute('datetime')); return d ? Date.UTC(d[0], d[1] - 1, d[2]) / 1000 : 0;
    };
    var shown = function () {
      var slugs = {}, names = {};
      Array.prototype.forEach.call(ul.children, function (li) {
        var a = li.querySelector('a'), m = a && (a.getAttribute('href') || '').match(/\/job\/([^/]+)\/?$/);
        if (m) slugs[decodeURIComponent(m[1])] = 1;
        var jt = li.querySelector('.jt'), js = li.querySelector('.js'), co = js ? js.textContent.split(' · ')[0] : '';
        if (jt) names[co + '\n' + jt.textContent] = 1;    // a job listed in several places is one row (+2 more locations)
      });
      return { slugs: slugs, names: names };
    };
    var foundText = function (o) {
      var f = Date.parse(o.found_at || ''); if (isNaN(f)) return '';
      f /= 1000;
      var age = Date.now() / 1000 - f, when = ago(age, true);
      if (!when) { var d = new Date(f * 1000); when = 'on ' + dayName(d.getFullYear(), d.getMonth() + 1, d.getDate()); }
      var p = isoDay(o.posted), pt = o.ts || (p ? Date.UTC(p[0], p[1] - 1, p[2]) / 1000 : 0);
      return 'Found ' + when + (p && pt && f - pt > 86400 ? ' · posted ' + dayName(p[0], p[1], p[2]) : '');
    };
    var row = function (o) {
      var p = isoDay(o.posted), j = [];                       // the same row as every list: card() reads these places of a job
      j[0] = o.slug; j[1] = o.title; j[2] = o.company; j[3] = o.location || ''; j[4] = o.remote ? 1 : 0; j[5] = o.cat || ''; j[6] = o.level || '';
      j[7] = o.tags || []; j[8] = o.salary || ''; j[11] = o.featured ? 1 : 0; j[16] = p ? p[0] * 10000 + p[1] * 100 + p[2] : 0;
      j[20] = o.anywhere ? 1 : 0; j[25] = o.hybrid ? 1 : 0; j[26] = o.urgent ? 1 : 0;
      j[21] = o.logo || ''; j[23] = o.t && Date.now() / 1000 - o.t < 7 * 86400 ? Math.floor(o.t / 60) : 0; j[24] = o.cc || []; j.lite = 1;
      var box = document.createElement('ul'); box.innerHTML = home ? homeCard(j) : card(j, 0, null, false, !!ul.closest('main.lp'));
      var li = box.firstChild, ft = foundText(o);
      li.setAttribute('data-ts', o.ts || 0); if (!still) li.classList.add('lv');
      if (ft) {
        var s = document.createElement('span'); s.className = 'jf'; s.setAttribute('data-found', o.found_at); s.setAttribute('data-posted', o.posted || '');
        s.setAttribute('data-pts', o.ts || 0); s.textContent = ft;
        li.querySelector('.jt').parentNode.appendChild(s);
      }
      return li;
    };
    var say = (function () {                                  // a screen reader hears that rows were added; the page does not jump
      var r = document.createElement('p'); r.className = 'vh'; r.setAttribute('aria-live', 'polite'); ul.parentNode.insertBefore(r, ul);
      return function (t) { r.textContent = t; };
    })();
    var queue = [], busy = false;
    var drop = function (li) {
      if (calm || still) { li.remove(); return; }
      li.classList.add('lv-out'); setTimeout(function () { li.remove(); }, 420);
    };
    // the home window: every row it holds or could hold, as homePick() reads them (the build writes data-g, data-k and data-ts on its rows)
    var slugIn = function (li) { var a = li.querySelector('a'), m = a && (a.getAttribute('href') || '').match(/\/job\/([^/]+)\/?$/); return m ? decodeURIComponent(m[1]) : ''; };
    var on = function (r) { return !!r.li && r.li.parentNode === ul && !r.li.classList.contains('lv-out'); };
    var pool = [], lead = [], want = [], known = {};
    if (home) {
      if (Array.prototype.some.call(ul.children, function (li) { return !li.hasAttribute('data-g'); })) return;      // a page of an older build: its list stays as written
      Array.prototype.forEach.call(ul.children, function (li) {
        var js = li.querySelector('.js'), r = { slug: slugIn(li), co: js ? js.textContent.split(' · ')[0] : '', g: +li.getAttribute('data-g'), ts: rowTs(li), pay: !li.querySelector('.jp.none'),
          k: (li.getAttribute('data-k') || '').split(' ').filter(Boolean), li: li };
        known[r.slug] = 1; (li.classList.contains('feat') ? lead : pool).push(r);                                     // paid places keep theirs at the top
      });
    }
    // where a wanted row goes in: before the next wanted row the list shows, or after the one before it, so no row has to move later
    var spot = function (w) {
      for (var i = w + 1; i < want.length; i++) if (on(want[i])) return want[i].li;
      for (i = w - 1; i >= 0; i--) if (on(want[i])) return want[i].li.nextSibling;
      return ul.children[lead.length] || null;
    };
    var nextHome = function () {
      var it = queue.shift(), i;
      if (!it) {
        for (i = want.length - 1; i >= 0; i--) {                // each row before the next one: only a row that turned three days old moves
          var after = i + 1 < want.length ? want[i + 1].li : null;
          if (on(want[i]) && after && on(want[i + 1]) && !(want[i].li.compareDocumentPosition(after) & 4)) ul.insertBefore(want[i].li, after);
        }
        busy = false; still = false; return;
      }
      busy = true;
      if (want.indexOf(it) < 0 || on(it)) return nextHome();
      var at = spot(want.indexOf(it));
      it.li = it.o ? row(it.o) : it.li.cloneNode(true);         // a row the build wrote, wanted again after newer ones had pushed it out
      it.li.classList.remove('lv-out');
      if (!calm && !still) { it.li.classList.add('lv-in'); it.li.addEventListener('animationend', function (e) { if (e.target === it.li) it.li.classList.remove('lv-in'); }); }
      ul.insertBefore(it.li, at);
      var extra = Array.prototype.filter.call(ul.children, function (li) { return !li.classList.contains('lv-out') && !want.concat(lead).some(function (r) { return r.li === li; }); });
      if (extra.length && Array.prototype.filter.call(ul.children, function (li) { return !li.classList.contains('lv-out'); }).length > cap) drop(extra.pop());      // a row in, a row out
      try { decorate(it.li); } catch (e) {}
      added++;
      say(added === 1 ? 'A new job was added to the list.' : added + ' new jobs were added to the list.');
      if (calm || still) nextHome(); else setTimeout(nextHome, 450);
    };
    var settle = function (jobs) {
      jobs.forEach(function (o) {
        if (known[o.slug] || typeof o.g !== 'number') return;       // no group: a server older than this script, and the built list stays
        known[o.slug] = 1; pool.push({ slug: o.slug, co: o.company, g: o.g, ts: o.ts || 0, pay: !!o.salary, k: o.k || [], o: o });
      });
      want = homePick(pool, cap - lead.length, Date.now() / 1000, lead);
      if (pool.length > 400) pool = pool.filter(function (r) { return on(r) || want.indexOf(r) >= 0; });
      queue = want.filter(function (r) { return !on(r); }).reverse();            // from the bottom row up: the best one lands last, on top
      tick();
      if (!busy) nextHome();
    };
    var next = function () {
      var it = queue.shift();
      if (!it) { busy = false; still = false; return; }
      busy = true;
      var have = shown();
      if (have.slugs[it.slug] || have.names[it.company + '\n' + it.title]) return next();
      var li = row(it), ts = +li.getAttribute('data-ts'), rows = Array.prototype.slice.call(ul.children), at = null;
      for (var i = 0; i < rows.length; i++) { if (rows[i].classList.contains('feat') || rows[i].classList.contains('lday') || rows[i].classList.contains('lv-out')) continue; if (rowTs(rows[i]) < ts) { at = rows[i]; break; } }
      if (!at) return next();                                 // older than every row here: it belongs on a later page
      if (!calm && !still) { li.classList.add('lv-in'); li.addEventListener('animationend', function (e) { if (e.target === li) li.classList.remove('lv-in'); }); }
      ul.insertBefore(li, at);
      try { decorate(li); } catch (e) {}
      added++;
      say(added === 1 ? 'A new job was added to the list.' : added + ' new jobs were added to the list.');
      if (calm || still) next(); else setTimeout(next, 450);
    };
    var added = 0, last = 0;
    var tick = function () {                                  // the "found" lines age while the page is open
      Array.prototype.forEach.call(ul.querySelectorAll('.jf[data-found]'), function (s) {
        var t = foundText({ found_at: s.getAttribute('data-found'), posted: s.getAttribute('data-posted'), ts: +s.getAttribute('data-pts') });
        if (t && s.textContent !== t) s.textContent = t;
      });
    };
    var pull = function () {
      if (document.visibilityState === 'hidden') return;
      last = Date.now();
      fetch(P + '/api/latest?limit=30' + (home ? '&home=1' : ''), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (d) {
        var jobs = (d && d.jobs) || [];
        jobs = jobs.filter(function (o) { return o && o.slug && o.title && o.company && !(home && o.pool) && !(since && (o.posted || '') < since); });
        if (home) return settle(jobs);
        jobs.sort(function (a, b) { return (a.ts || 0) - (b.ts || 0); });     // oldest first: each one goes in above the last, so the newest ends on top
        queue = queue.concat(jobs);
        tick();
        if (!busy) next();
      }).catch(function () {});                               // no feed (an old server, a static copy, offline): the built list stays
    };
    pull();
    setInterval(pull, 60000);
    document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible' && Date.now() - last > 60000) pull(); });
  })();

  /* ---------- theme + mobile menu + shortcuts ---------- */
  // the switch sits in the header (top right, where the owner looks for it: 27 Nov 2026) and in the footer; both do the same
  var themeFlip = function () {
    var root = document.documentElement, cur = root.getAttribute('data-theme');
    var dark = cur ? cur === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
    var next = dark ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    try { localStorage.setItem('hrn_theme', next); } catch (e) {}
  };
  Array.prototype.forEach.call(document.querySelectorAll('#theme, [data-theme-toggle]'), function (b) { b.addEventListener('click', themeFlip); });
  var menuBtn = $('menu'), header = document.querySelector('header.site');
  if (menuBtn && header) menuBtn.addEventListener('click', function () {
    var open = header.classList.toggle('open');
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  // a tap on the dimmed page under the open drawer (header.site.open::after, 26 Nov 2026) closes it instead of opening what lay under the finger
  if (menuBtn && header) header.addEventListener('click', function (ev) {
    if (ev.target !== header || !header.classList.contains('open')) return;
    header.classList.remove('open'); menuBtn.setAttribute('aria-expanded', 'false');
  });
  // 23 Dec 2026: reveal the target of an incoming link in the summary, including on browsers that leave details closed.
  function jobTarget(hash) {
    var el = document.getElementById(hash.slice(1));
    if (!el || !el.closest('.jv')) return;
    var fold = el.closest('details:not([open])');
    if (!fold) return;
    while (fold) { fold.open = true; fold = fold.parentNode.closest('details:not([open])'); }
    el.scrollIntoView();
  }
  if (document.querySelector('.jv, #pane')) {
    window.addEventListener('hashchange', function () { jobTarget(location.hash); });
    if (location.hash) jobTarget(location.hash);
  }
  /* ---------- job page on a phone: the sticky Apply bar only while the page's own Apply button is out of view (24 Nov 2026: since the
     button moved to the top on phones, both showed at once on the first screen) ---------- */
  (function () {
    // v4: the same goes for the small Apply card that stays in view in the side column on wide screens (.jstick)
    var own = document.getElementById('apply'), bars = document.querySelectorAll('.mbar, .jstick');
    if (!own || !bars.length) return;
    // 23 Dec 2026: below a long title the button may still be ahead. A jump to an anchor can skip the intersection altogether.
    var check = function () {
      var off = own.getBoundingClientRect().bottom > 0;
      Array.prototype.forEach.call(bars, function (b) { b.classList.toggle('off', off); });
    };
    check();
    if (window.IntersectionObserver) new IntersectionObserver(check).observe(own);
    window.addEventListener('scroll', check, { passive: true });
    window.addEventListener('resize', check);
    // A long service name or larger type can make Apply two lines tall. Keep focused links and the last line clear of it.
    var phone = document.querySelector('.mbar');
    if (phone && window.ResizeObserver) new ResizeObserver(function () {
      document.documentElement.style.setProperty('--apply-height', phone.offsetHeight + 'px');
    }).observe(phone);
  })();
  /* ---------- job page: where the posting comes from, and a ready question for an AI assistant ---------- */
  function jobQuestion(root, apply, title, company, url) {
    var host = ''; try { host = new URL(apply.href).hostname.replace(/^www\./, ''); } catch (e) {}
    var ats = /greenhouse\.io$/.test(host) ? 'Greenhouse' : /lever\.co$/.test(host) ? 'Lever' : /ashbyhq\.com$/.test(host) ? 'Ashby' : '';
    var pills = root.querySelector('.jhead .pills');
    var tg = host === 't.me';                 // a post read from a public Telegram channel: said plainly, no check mark
    if (pills && !pills.querySelector('.pill.src')) pills.insertAdjacentHTML('afterbegin', tg
      ? '<span class="pill src" title="Read from the public page of a Telegram job channel; not checked with the employer">From a Telegram channel</span>'
      : '<span class="pill ok src" title="Read from ' + (ats ? ats + ', the hiring system the employer itself uses' : 'the employer’s own careers site') + '">✓ Employer’s own posting</span>');
    var ask = 'I am looking at this job: "' + title + '"' + (company ? ' at ' + company : '') + ' (' + url + '). Explain in plain words what the role involves and what it requires, which interview questions I should prepare for, and what I should ask the employer. Then ask me about my experience and tell me how well I fit.';
    var q = encodeURIComponent(ask);
    var box = document.createElement('details');
    box.className = 'askai';
    box.innerHTML = '<summary>Ask about this job</summary><p>Opens with a ready question. What you type there goes to that service.</p>'
      + '<p class="askai-l"><a href="https://chatgpt.com/?q=' + q + '" target="_blank" rel="nofollow noopener">ChatGPT</a><a href="https://claude.ai/new?q=' + q + '" target="_blank" rel="nofollow noopener">Claude</a>'
      + '<a href="https://www.perplexity.ai/search?q=' + q + '" target="_blank" rel="nofollow noopener">Perplexity</a></p>';
    var after = root.querySelector('.jhelp .fitask') || root.querySelector('.jhelp .rmbox') || apply;
    after.parentNode.insertBefore(box, after.nextSibling);
  }

  /* ---------- interview questions: practise out loud. The browser reads each question, listens to the answer (where it can),
     and checks it the way the interview answer builder does: 60 to 90 seconds, a number, "I" more than "we". This site keeps nothing; the browser's own speech service turns the words into text. ---------- */
  (function () {
    var qs = Array.prototype.slice.call(document.querySelectorAll('ol.iq li h3'));
    if (!qs.length) return;
    var SR = window.SpeechRecognition || window.webkitSpeechRecognition, say = window.speechSynthesis;
    var box = document.createElement('section');
    box.className = 'sec voicepr'; box.id = 'practise';               // the "Practise out loud" button under the opening paragraph jumps here
    box.innerHTML = '<div class="vp-card"><p class="vp-h"><b>Practise out loud</b><span>' + (SR ? 'The page reads a question, listens to your answer and checks it. This site keeps nothing; your browser’s own speech service turns your words into text.' : 'The page reads a question; type your answer and it is checked. This browser cannot listen; Chrome and Edge can.') + '</span></p>'
      + '<p class="vp-q" id="vp-q"></p><div class="vp-row"><button class="btn primary sm" type="button" id="vp-start">Start question 1</button><button class="btn ghost sm" type="button" id="vp-stop" hidden>I have finished</button>'
      + '<button class="btn ghost sm" type="button" id="vp-next" hidden>Next question</button><span class="note" id="vp-time"></span></div>'
      + (SR ? '' : '<textarea id="vp-type" rows="4" placeholder="Type your answer here" hidden></textarea>') + '<p class="vp-said" id="vp-said"></p><ul class="vp-checks" id="vp-checks"></ul></div>';
    var first = document.querySelector('ol.iq'); first.parentNode.insertBefore(box, first);
    var i = 0, rec = null, said = '', t0 = 0, tick = 0;
    var el = function (id) { return document.getElementById(id); };
    var check = function () {
      var secs = Math.round((Date.now() - t0) / 1000), txt = SR ? said : (el('vp-type') || {}).value || '', w = txt.trim() ? txt.trim().split(/\s+/).length : 0;
      var I = (txt.match(/\bI\b|\bI'm\b|\bI've\b|\bmy\b/g) || []).length, we = (txt.match(/\bwe\b|\bour\b/gi) || []).length, num = /\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|percent|half|double)\b/i.test(txt);
      var rows = [[secs >= 45 && secs <= 120, 'Length: ' + secs + ' seconds' + (secs < 45 ? ', short: add the result and what you did yourself.' : secs > 120 ? ', long: cut the background.' : ', a good length.')],
        [num, num ? 'You gave a number. Results with numbers are remembered.' : 'No number: say what changed, by how much.'],
        [I >= we, I >= we ? 'You said what you did yourself.' : 'More “we” than “I”: say which part was yours.'],
        [w >= 60, w + ' words' + (w < 60 ? ': give the situation, what you did and the result.' : '.')]];
      // spoken answers only: the pace (this page calls 110 to 170 words a minute easy to follow) and filler words the browser heard
      var wpm = SR && secs >= 15 && w >= 20 ? Math.round(w * 60 / secs) : 0;
      if (wpm) rows.push([wpm >= 110 && wpm <= 170, 'Pace: ' + wpm + ' words a minute' + (wpm > 170 ? ', fast: slow down and pause after the result.' : wpm < 110 ? ', slow: shorter sentences, fewer pauses.' : ', easy to follow.') + ' This page calls 110 to 170 comfortable.']);
      if (SR && w) {
        var fill = {}, nf = 0;
        (txt.toLowerCase().match(/\b(?:you know|basically|actually|kind of|sort of|literally|i mean|um+|uh+|erm)\b/g) || []).forEach(function (x) { fill[x] = (fill[x] || 0) + 1; nf++; });
        rows.push([nf <= 2, nf ? 'Filler words: ' + Object.keys(fill).map(function (k) { return '“' + k.replace(/^i /, 'I ') + '”' + (fill[k] > 1 ? ' ×' + fill[k] : ''); }).join(', ') + (nf > 2 ? '. Pause instead.' : '.') : 'No filler words heard.']);
      }
      el('vp-checks').innerHTML = rows.map(function (r) { return '<li class="' + (r[0] ? 'ok' : 'fix') + '">' + r[1] + '</li>'; }).join('');
    };
    var stop = function () {
      clearInterval(tick); if (rec) { try { rec.stop(); } catch (e) {} rec = null; }
      el('vp-stop').hidden = true; el('vp-next').hidden = i >= qs.length - 1; el('vp-start').hidden = false; el('vp-start').textContent = 'Try again'; check();
    };
    var start = function () {
      var q = qs[i].textContent.trim(); el('vp-q').textContent = (i + 1) + '. ' + q; said = ''; el('vp-said').textContent = ''; el('vp-checks').innerHTML = '';
      el('vp-start').hidden = true; el('vp-next').hidden = true; el('vp-stop').hidden = false;
      var listen = function () {
        t0 = Date.now(); tick = setInterval(function () { el('vp-time').textContent = Math.round((Date.now() - t0) / 1000) + ' s'; }, 500);
        if (!SR) { var ta = el('vp-type'); ta.hidden = false; ta.value = ''; ta.focus(); return; }
        rec = new SR(); rec.lang = 'en-US'; rec.continuous = true; rec.interimResults = true;
        rec.onresult = function (ev) { var t = ''; for (var k = 0; k < ev.results.length; k++) t += ev.results[k][0].transcript + ' '; said = t; el('vp-said').textContent = t; };
        rec.onerror = function () { el('vp-said').textContent = 'The microphone is not available: allow it in the browser, or type in another browser.'; };
        try { rec.start(); } catch (e) {}
      };
      if (say) { try { say.cancel(); var u = new SpeechSynthesisUtterance(q); u.lang = 'en-US'; u.onend = listen; say.speak(u); return; } catch (e) {} }
      listen();
    };
    el('vp-start').addEventListener('click', start);
    el('vp-stop').addEventListener('click', stop);
    el('vp-next').addEventListener('click', function () { i = Math.min(qs.length - 1, i + 1); start(); });
  })();

  /* ---------- job page: the chance the posting is still open in 7 days, from the closings we have seen (data/survival.json) ---------- */
  (function () {
    var meta = document.querySelector('aside dl.meta'), apply = $('apply');
    if (!meta || !apply || !window.fetch || document.querySelector('.banner.down')) return;      // not beside "Not confirmed since" or an outage note
    var tm = meta.querySelector('time[data-posted]'), crumb = document.querySelector('.crumbs a[href*="/jobs/"]');
    if (!tm) return;
    var posted = new Date(tm.getAttribute('datetime').slice(0, 10) + 'T00:00:00Z'), cat = crumb ? (crumb.getAttribute('href').match(/\/jobs\/([^/]+)\//) || [])[1] : '';
    fetch(P + '/data/survival.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (S) {
      if (!S || !S.all) return;
      var h = (cat && S.cat && S.cat[cat]) || S.all, age = Math.max(0, Math.floor((Date.now() - posted) / 864e5)), p = 1;
      var hz = function (a) { var i = 0; while (i < S.bands.length && a > S.bands[i]) i++; var v = h[i]; return v == null ? S.all[i] : v; };
      for (var d = 0; d < 7; d++) { var v = hz(age + d); if (v == null) return; p *= 1 - v; }
      var pct = Math.round(p * 100);
      meta.insertAdjacentHTML('beforeend', '<dt>Still open in 7 days</dt><dd><b>About ' + pct + '% likely</b><br><span class="note">From how often postings of this age' + (cat && S.cat && S.cat[cat] ? ' in this field' : '') + ' closed since we started watching on ' +
        new Date(S.since + 'T00:00:00Z').toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) + ' (' + S.closed.toLocaleString('en-US') + ' closings so far). More exact every day.</span></dd>');
    }).catch(function () {});
  })();

  /* ---------- job page: when Apply is pressed, how much of the posting's skills the resume in this browser names (hh.ru warns
     before an application that does not fit). It never blocks: the employer's page opens as usual. ---------- */
  (function () {
    var apply = $('apply'), tagsEl = document.querySelector('#match');
    if (!apply || !tagsEl) return;
    apply.addEventListener('click', function () {
      var cv = get('hrn_resume', null), tags = (tagsEl.getAttribute('data-tags') || '').split('|').filter(Boolean);
      if (!cv || !tags.length || document.querySelector('.applyfit')) return;
      var text = [cv.title, cv.summary, cv.skills].concat((cv.exp || []).map(function (x) { return (x.role || '') + ' ' + (x.text || ''); })).join(' ').toLowerCase();
      if (text.replace(/\s+/g, ' ').length < 60) return;
      var has = tags.filter(function (t) { return text.indexOf(t.toLowerCase()) >= 0; }), miss = tags.filter(function (t) { return has.indexOf(t) < 0; });
      var m = (location.pathname.match(/\/job\/([^/]+)\//) || [])[1];
      apply.insertAdjacentHTML('afterend', '<p class="applyfit note"><b>Your resume names ' + has.length + ' of the ' + tags.length + ' skills this job names.</b> '
        + (miss.length ? 'Missing: ' + miss.slice(0, 5).map(esc).join(', ') + '. ' : '') + (m ? '<a href="' + P + '/resume/#job=' + m + '">Tailor it to this job</a>' : '') + '</p>');
    });
  })();

  /* ---------- job page: "Tailor my resume to this job" next to "Check my resume for this job" ---------- */
  Array.prototype.forEach.call(document.querySelectorAll('a.rmbox'), function (a) {
    var m = (a.getAttribute('href') || '').match(/[?&]job=([a-z0-9-]+)/);
    if (!m || a.nextElementSibling && a.nextElementSibling.classList.contains('rmbox') || document.querySelector('.jtwo')) return;   // v4: the page has its own "Tailor my resume" button
    var b = document.createElement('a');
    b.className = 'rmbox'; b.href = P + '/resume/#job=' + m[1];
    b.innerHTML = '<b>Tailor my resume to this job</b><span>Open the resume builder with this posting as the target</span>';
    a.parentNode.insertBefore(b, a.nextSibling);
  });

  /* ---------- header menus (rebuilt 25 Nov 2026, the owner: "can the menu be better?"). Built here, so the pages carry no extra bytes.
     Each menu is its hub link plus a small button that opens a panel of grouped links (the disclosure pattern: Enter or Space on the
     button, ArrowDown on either opens it and moves into it, arrows move inside, Escape closes it and gives the focus back to the button).
     Wide screens: the panel spans the window under the header and also opens on mouse hover; the jobs panel has a search box and
     the count of open jobs the build wrote on the nav (data-n). Phones: the same panel is a section of the menu that opens in place.
     The section of the page is marked on its menu (the hub or any link of its panel), and the mark steps aside while a panel is open. */
  (function () {
    var nav = $('nav');
    if (!nav || !header) return;
    var I = {     // line icons, 24 x 24, drawn like the field icons of build.py (ICON)
      search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
      clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
      pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
      home: '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10M10 20v-5h4v5"/>',
      target: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
      mark: '<path d="M6 3h12v18l-6-4-6 4z"/>',
      bag: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18"/>',
      half: '<circle cx="12" cy="12" r="9"/><path d="M12 3v9h9"/>',
      swap: '<path d="M4 8h15l-3-3M20 16H5l3 3"/>',
      globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18"/>',
      doc: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h4"/>',
      cal: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
      moon: '<path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/>',
      sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
      cap: '<path d="M2 9l10-5 10 5-10 5L2 9z"/><path d="M6 11.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-4.5"/>',
      sprout: '<path d="M12 21v-9"/><path d="M12 12c0-3.5-2.5-6-7-6 0 3.5 2.5 6 7 6zM12 14c0-3 2.2-5 7-5 0 3-2.2 5-7 5z"/>',
      steps: '<path d="M3 20h5v-5h5v-5h5V5h3"/>',
      code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5"/>',
      gov: '<path d="M3 21h18M5 21v-9M10 21v-9M14 21v-9M19 21v-9M2 10l10-6 10 6z"/>',
      grid: '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
      coin: '<circle cx="12" cy="12" r="9"/><path d="M15 9.5c-.5-1-1.6-1.5-3-1.5-1.7 0-2.8.8-2.8 2s1.1 1.6 2.8 2 2.8.8 2.8 2-1.1 2-2.8 2c-1.4 0-2.5-.5-3-1.5M12 6v2M12 16v2"/>',
      pen: '<path d="M4 20l4-1L19 8l-3-3L5 16l-1 4z"/><path d="M14 7l3 3"/>',
      mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
      text: '<path d="M4 6h16M4 11h16M4 16h9"/>',
      exit: '<path d="M10 4H5v16h5"/><path d="M14 8l4 4-4 4M18 12H9"/>',
      check: '<circle cx="12" cy="12" r="9"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
      cols: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16M6 9h3M6 13h3M15 9h3M15 13h3"/>',
      chat: '<path d="M4 5h16v11H9l-5 4z"/>',
      trend: '<path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
      compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
      map: '<path d="M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3z"/><path d="M9 3v15M15 6v15"/>',
      plane: '<path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4z"/>',
      book: '<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h11"/>',
      spark: '<circle cx="12" cy="12" r="2.5"/><path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18"/>',
      tool: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
      key: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3"/>',
      plus: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>',
      tag: '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.5"/>',
      users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.5a6.5 6.5 0 0 1 3.5 5.5"/>',
      win: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M7 6.5h.01M10 6.5h.01"/>'
    };
    // hub path: [card, columns]. A column is a list of groups [heading, links]; a link is [path, name, icon, one short line or nothing].
    // The card is the search box (jobs) or the menu's main action, which is also a link in a group for the phone menu.
    var M = {
      '/jobs/': [{ search: 1 }, [
        [['Search', [['/jobs/', 'All jobs', 'search', 'Every open job, with filters'], ['/remote/', 'Remote jobs', 'home', 'Work from home, by country'],
          ['/jobs-near-me/', 'Jobs near me', 'pin', 'Open jobs in your city'], ['/new/', 'New jobs', 'clock', 'Posted in the last 3 days']]],
         ['For you', [['/for-you/', 'Jobs that fit you', 'target', 'Six questions, your matches'], ['/my-jobs/', 'My jobs', 'mark', 'Saved jobs and applications']]]],
        [['Schedule and type', [['/jobs/?etype=Full-time', 'Full-time', 'bag'], ['/part-time/', 'Part-time', 'half'], ['/hybrid/', 'Hybrid', 'swap'],
          ['/work-from-anywhere/', 'Work from anywhere', 'globe'], ['/contract/', 'Contract', 'doc'], ['/temporary/', 'Temporary, seasonal', 'cal'],
          ['/night-shift/', 'Night shift', 'moon'], ['/weekend/', 'Weekend', 'sun']]]],
        [['Experience', [['/entry-level/', 'Entry-level', 'sprout'], ['/internships/', 'Internships', 'cap'], ['/no-experience-jobs/', 'No experience', 'steps']]],
         ['By field', [['/categories/', 'All categories', 'grid'], ['/tech/', 'Tech jobs', 'code'], ['/government-jobs/', 'Government jobs', 'gov'], ['/salaries/', 'Salaries by title', 'coin']]]]]],
      '/resume/': [{ h: '/resume/', t: 'Resume builder', p: 'A one-page resume in your browser, no account.', a: 'Start a resume', h2: '/resume/examples/', a2: 'See resume examples' }, [
        [['Write', [['/resume/', 'Resume builder', 'pen', 'A one-page resume, no account'], ['/resume/examples/', 'Resume examples', 'doc', 'A written example for each kind of work'],
          ['/cover-letter-examples/', 'Cover letter examples', 'mail', 'A letter for each kind of work, ready to copy'],
          ['/resume-words/', 'Resume words', 'text', 'What to write instead of “managed”'],
          ['/resignation-letters/', 'Resignation letters', 'exit', 'From two weeks notice to effective immediately']]]],
        [['Check and tailor', [['/tools/resume-review/', 'Resume review', 'check', 'A score out of 10 and what to fix first'],
          ['/tools/resume-match/', 'Resume match', 'cols', 'Your resume against a posting, word by word'],
          ['/tools/cover-letter/', 'Cover letter writer', 'mail', 'A letter for one posting, in your browser']]]]]],
      '/tools/': [{ h: '/tools/', t: 'Free tools', p: 'Offer check, raise calculator, letters and more. They run in your browser.', a: 'See all tools' }, [
        [['Prepare', [['/tools/', 'All free tools', 'tool', 'Offer check, raise calculator and more'], ['/interview-questions/', 'Interview questions', 'chat', 'What to prepare for each job'],
          ['/career-quiz/', 'Career quiz', 'compass', 'Seven plain questions, the fields that fit'], ['/how-to-become/', 'How to become…', 'trend', 'Skills, pay and first jobs, career by career'],
          ['/ahead/', 'Helpers in your browser', 'spark', 'Skill GPS, interview practice out loud']]]],
        [['Learn', [['/guides/', 'Guides', 'book', 'The job market with today’s numbers'], ['/relocate/', 'Relocation guides', 'plane', 'Jobs abroad with visa or relocation help'],
          ['/map/', 'Jobs map', 'map', 'Every city with open jobs on one map'], ['/glossary/', 'Glossary', 'text', 'Hiring words in plain English']]]]]],
      '/post-a-job/': FREE ? [{ h: '/post-a-job/', t: 'Post a job', p: 'Free: 30 days in the lists and in search.', a: 'Start posting' }, [
        [['Hire', [['/post-a-job/', 'Post a job', 'plus', 'Free, checked before it goes live'], ['/account/?as=employer', 'Employer sign in', 'key', 'Your jobs, views and clicks']]]],
        [['Resources', [['/how-to-hire/', 'How to hire…', 'users', 'Who else hires each role, and the pay'], ['/job-descriptions/', 'Job description templates', 'doc', 'A template per role, with today’s figures'],
          ['/widgets/', 'Jobs for your website', 'win', 'A widget with your jobs or any list'], ['/api/', 'Data for developers', 'code', 'Every open job as free JSON']]]]]] :
      [{ h: '/post-a-job/', t: 'Post a job', p: 'Free, with paid options to stand out.', a: 'Start posting' }, [
        [['Hire', [['/post-a-job/', 'Post a job', 'plus', 'Free, with paid options to stand out'], ['/account/?as=employer', 'Employer sign in', 'key', 'Your jobs, views, clicks and billing'],
          ['/pricing/#employers', 'Pricing for employers', 'tag', 'Every plan and what it includes']]]],
        [['Resources', [['/how-to-hire/', 'How to hire…', 'users', 'Who else hires each role, and the pay'], ['/job-descriptions/', 'Job description templates', 'doc', 'A template per role, with today’s figures'],
          ['/widgets/', 'Jobs for your website', 'win', 'A widget with your jobs or any list'], ['/api/', 'Data for developers', 'code', 'Every open job as free JSON']]]]]]
    };
    var here = location.pathname.slice(P.length) || '/';
    var svg = function (k) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + I[k] + '</svg>'; };
    var cardHtml = function (c) {
      if (c.search) {
        // the schedule and the measured share, as every page states them (build.FACTS: nav data-c); until 27 Nov 2026 it promised an hourly check, which /status/ did not bear out
        var n = +nav.getAttribute('data-n') || 0, c = nav.getAttribute('data-c');
        return '<div class="np-card"><p class="np-k"><i></i>Checked around the clock</p>' +
          // the count with commas by hand: toLocaleString here was the page's first use of the browser's number formatting, which loads
          // its locale data (about 60 ms of a phone's main thread at 4x slowdown, inside the script's first run; 26 Nov 2026)
          (n ? '<p class="np-n"><b>' + String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + '</b> open jobs' + (c ? ', ' + (+c) + '% re-checked in&nbsp;24&nbsp;h' : '') + '</p>' : '<p class="np-n"><b>Every open job</b></p>') +
          '<form class="np-f" action="' + P + '/jobs/" method="get" role="search">' +
          '<input type="search" name="q" placeholder="Job title or skill" aria-label="What: job title, skill or company" autocomplete="off">' +
          '<input type="search" name="where" placeholder="City or remote" aria-label="Where: city, country or remote" autocomplete="off">' +
          '<button class="btn" type="submit">Search jobs</button></form></div>';
      }
      return '<div class="np-card"><p class="np-t">' + esc(c.t) + '</p><p class="np-p">' + esc(c.p) + '</p><a class="btn ghost sm" href="' + P + c.h + '">' + esc(c.a) + '</a>' +
        (c.h2 ? '<a class="np-a2" href="' + P + c.h2 + '">' + esc(c.a2) + '</a>' : '') + '</div>';
    };
    var panel = function (m, id) {
      var p = document.createElement('div');
      p.className = 'np'; p.id = id; p.hidden = true;
      p.innerHTML = '<div class="np-in">' + cardHtml(m[0]) + '<div class="np-cols' + (m[1].length > 2 ? ' np-c3' : '') + '">' + m[1].map(function (col, ci) {
        return '<div class="np-col">' + col.map(function (g, gi) {
          var gid = id + '-' + ci + gi;
          return '<div class="np-g"><p class="np-h" id="' + gid + '">' + esc(g[0]) + '</p><ul aria-labelledby="' + gid + '">' + g[1].map(function (x) {
            return '<li' + (x[0] === m[0].h ? ' class="np-m"' : '') + '><a href="' + P + x[0] + '"' + (x[3] ? ' class="np-d"' : '') + (x[0] === here ? ' aria-current="page"' : '') + '>' +
              '<span class="np-i">' + svg(x[2]) + '</span><span class="np-x"><b>' + esc(x[1]) + '</b>' + (x[3] ? '<small>' + esc(x[3]) + '</small>' : '') + '</span></a></li>';
          }).join('') + '</ul></div>';
        }).join('') + '</div>';
      }).join('') + '</div></div>';
      return p;
    };
    var wideQ = window.matchMedia('(min-width: 1121px)'), cur = null, via = '', timer = 0, all = [];      // style.css: the drawer up to 1,120 px
    var later = function (f, ms) { clearTimeout(timer); timer = setTimeout(f, ms); };
    var close = function () {
      clearTimeout(timer);
      if (!cur) return;
      cur.b.setAttribute('aria-expanded', 'false'); cur.a.classList.remove('on'); cur.p.hidden = true; nav.classList.remove('np-on');
      cur = null; via = '';
    };
    var open = function (t, how) {
      clearTimeout(timer);
      if (cur === t) { if (how !== 'hover') via = how; return; }
      t.p.classList.toggle('np-sw', !!cur);        // from one open menu to the next: no fade, so the page never shows between them
      close();
      cur = t; via = how;
      t.p.hidden = false; t.b.setAttribute('aria-expanded', 'true'); t.a.classList.add('on'); nav.classList.add('np-on');
    };
    var links = function (t) { return Array.prototype.filter.call(t.p.querySelectorAll('a'), function (x) { return x.offsetParent !== null; }); };
    var mouse = function (ev) { return ev.pointerType === 'mouse' && wideQ.matches; };
    Array.prototype.forEach.call(nav.querySelectorAll('a.nl'), function (a) {
      var key = (a.getAttribute('href') || '').slice(P.length), m = M[key];
      if (!m || a.classList.contains('only-m')) return;
      var name = a.textContent.trim(), t = { a: a, p: panel(m, 'np-' + key.replace(/\W/g, '')), m: m }, b = t.b = document.createElement('button');
      b.type = 'button'; b.className = 'nlb'; b.setAttribute('aria-expanded', 'false'); b.setAttribute('aria-controls', t.p.id); b.setAttribute('aria-label', name + ' menu');
      b.innerHTML = '<span class="nlb-t">' + esc(name) + '</span>';
      a.classList.add('hasmenu');
      a.parentNode.insertBefore(b, a.nextSibling);
      b.parentNode.insertBefore(t.p, b.nextSibling);
      all.push(t);
      var enter = function (ev) { if (mouse(ev)) later(function () { open(t, 'hover'); }, cur ? 0 : 120); };
      var leave = function (ev) { if (mouse(ev) && (via === 'hover' || !cur)) later(close, 260); };
      [a, b].forEach(function (el) {
        el.addEventListener('pointerenter', enter);
        el.addEventListener('pointerleave', leave);
        el.addEventListener('keydown', function (ev) {
          if (ev.key !== 'ArrowDown') return;
          ev.preventDefault(); open(t, 'key');
          var l = links(t); if (l[0]) l[0].focus();
        });
      });
      t.p.addEventListener('pointerenter', function (ev) { if (mouse(ev)) clearTimeout(timer); });
      t.p.addEventListener('pointerleave', function (ev) { if (mouse(ev) && via === 'hover') later(close, 260); });
      t.p.addEventListener('focusin', function () { if (cur === t && via === 'hover') via = 'focus'; });      // typing in its search box: the panel stays when the mouse wanders off
      b.addEventListener('click', function () { if (cur === t && via !== 'hover') close(); else open(t, 'click'); });
      t.p.addEventListener('keydown', function (ev) {         // arrows move between the links of the open panel
        if ((ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp') || ev.target.tagName !== 'A') return;
        var l = links(t), i = l.indexOf(ev.target);
        if (i < 0) return;
        ev.preventDefault();
        if (ev.key === 'ArrowUp' && i === 0) b.focus(); else if (l[i + (ev.key === 'ArrowDown' ? 1 : -1)]) l[i + (ev.key === 'ArrowDown' ? 1 : -1)].focus();
      });
      var inside = function (el) { return el && (el === a || el === b || t.p.contains(el)); };
      [a, b, t.p].forEach(function (el) {
        el.addEventListener('focusout', function (ev) {        // the focus left the menu (Tab past its last link): a wide panel closes
          if (cur !== t || !wideQ.matches || inside(ev.relatedTarget)) return;
          setTimeout(function () { if (cur === t && !inside(document.activeElement) && !t.p.matches(':hover') && !a.matches(':hover') && !b.matches(':hover')) close(); }, 0);
        });
      });
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key !== 'Escape') return;
      if (cur) { var t = cur; close(); t.b.focus(); return; }
      if (menuBtn && header.classList.contains('open')) { header.classList.remove('open'); menuBtn.setAttribute('aria-expanded', 'false'); menuBtn.focus(); }
    });
    document.addEventListener('click', function (ev) { if (cur && wideQ.matches && !nav.contains(ev.target)) close(); });
    if (menuBtn) menuBtn.addEventListener('click', function () { if (!header.classList.contains('open')) close(); });
    if (wideQ.addEventListener) wideQ.addEventListener('change', close);
    // the section of this page: the top link or panel link with the longest match (a top link wins a tie; ? and # links are not places)
    var best = null, len = 1;
    Array.prototype.forEach.call(nav.querySelectorAll('a.nl:not(.only-m)'), function (a) {
      var h = (a.getAttribute('href') || '').slice(P.length);
      if (h.length > len && here.indexOf(h) === 0) { best = a; len = h.length; }
    });
    all.forEach(function (t) {
      t.m[1].forEach(function (col) { col.forEach(function (g) { g[1].forEach(function (x) {
        if (!/[?#]/.test(x[0]) && x[0].length > len && here.indexOf(x[0]) === 0) { best = t.a; len = x[0].length; }
      }); }); });
    });
    if (best) best.setAttribute('aria-current', best.getAttribute('href') === location.pathname ? 'page' : 'true');
  })();
  document.addEventListener('keydown', function (ev) {
    if (ev.key === '/' && !/input|textarea|select/i.test((ev.target && ev.target.tagName) || '')) {
      var box = $('q') || document.querySelector('.searchbar input');
      if (box) { ev.preventDefault(); box.focus(); }
    }
  });

  // 23 Dec 2026: the seven rows on the home page have room for the whole place and pay (build.home_card). Also pass just
  // the job to card: Array.map's index and array would otherwise become the number of other places and a badge.
  function homeCard(j) {
    var html = card(j);
    if (j[3].length > 60) html = html.replace(/(<span class="js">[^<]*? · (?:<i class="fl(?: cc)?">[^<]*<\/i>)*)[^<]*<\/span>/, function (_, start) { return start + esc(j[3]) + '</span>'; });
    if (j[8] && j[8].length > 32) html = html.replace(/(<span class="jp">)[^<]*/, function (_, start) { return start + esc(payShown(j[8])); });
    return html;
  }

  /* ---------- home window: the tabs swap the list in place (each tab is also a plain link to its full list) ---------- */
  var homeButtons;
  (function () {
    var tabs = $('shot-tabs'), box = $('shot-panels'), more = $('shot-more');
    if (!tabs || !box) return;
    var all = more && more.innerHTML, hour = document.querySelector('.dy-hour'), wide = window.matchMedia('(min-width: 1060px)');
    HRN.card = homeCard;         // the hour chosen on the dial (day.js)
    // The same dial on the right or behind By hour. Keep the native disclosure and its keyboard state on a phone.
    if (hour) {
      var size = function () { hour.open = wide.matches || location.hash === '#dial' || hour.contains(document.activeElement); };
      size(); wide.addListener(size);
      var reveal = function () {
        var target = $(location.hash === '#near-sel' ? 'near' : location.hash.slice(1)), d = target && target.closest('.dy-top details');
        if (d && !d.open) { d.open = true; target.scrollIntoView({ block: 'nearest' }); }
      };
      reveal(); window.addEventListener('hashchange', reveal);
    }
    // One sibling button per job, including rows arriving later. Save through My jobs so a second click can never
    // discard an application, a note or a follow-up. A job can appear on several tabs.
    var paintSave = function (b) {
      var st = HRN.jobState(b.dataset.slug);
      b.setAttribute('aria-pressed', String(st.saved)); b.disabled = st.kept;
      b.title = st.kept ? 'In My jobs' : st.saved ? 'Remove from My jobs' : 'Save job';
      b.setAttribute('aria-label', b.title + ': ' + b.parentNode.querySelector('.jt').textContent);
    };
    homeButtons = function (scope) {
      scope.querySelectorAll('#shot-panels .job > a').forEach(function (a) {
        var li = a.parentNode, b = li.querySelector('.shot-save'), m = a.pathname.match(/\/job\/([^/]+)\/?$/);
        if (!m) return;
        if (!b) {
          b = document.createElement('button'); b.type = 'button'; b.className = 'shot-save'; b.dataset.slug = decodeURIComponent(m[1]);
          b.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M6 4h12v16l-6-4-6 4z"/></svg>';
          li.appendChild(b);
        }
        paintSave(b);
      });
    };
    document.addEventListener('hrn:jobs', function () { homeButtons(document); });
    box.addEventListener('click', function (ev) {
      var b = ev.target.closest('.shot-save'); if (!b) return;
      var li = b.parentNode;
      HRN.saveJob({ s: b.dataset.slug, t: li.querySelector('.jt').textContent, c: li.querySelector('.js').textContent.split(' · ')[0], l: li.querySelector('.ava.has') ? 1 : 0 });
      box.querySelectorAll('.shot-save').forEach(function (other) { if (other.dataset.slug === b.dataset.slug) paintSave(other); });
    });
    // A visitor who answered For you gets a first tab of the newest jobs that fit the answers, open at once, as LinkedIn's jobs home
    // opens on "jobs based on your preferences" (checked 20 Nov 2026). Counted here from the jobs index; nothing is sent anywhere.
    // Without answers, the jobs saved here say it instead (LinkedIn picks jobs "based on your profile, preferences and activity such
    // as applies, searches and saves"): the kinds of work most saved, home or office as most of them, the newest jobs not saved yet.
    // The jobs are asked of the server (the list of every job, 22 MB, was downloaded for this until 25 Nov 2026)
    var fq = fitQuery(get('hrn_profile', null)), mine = get('hrn_jobs', {}), saved = Object.keys(mine), how = '', href = P + '/for-you/';
    (fq ? Promise.resolve(fq) : saved.length >= 2 ? rowsOf(saved).then(function (kept) {
      if (kept.length < 2) return null;
      var cats = {}; kept.forEach(function (j) { cats[j[5]] = (cats[j[5]] || 0) + 1; });
      var top = Object.keys(cats).sort(function (x, y) { return cats[y] - cats[x]; }).filter(function (c) { return cats[c] >= 2 || kept.length < 4; }).slice(0, 2);
      var rem = kept.filter(function (j) { return j[4]; }).length * 2 > kept.length;
      if (!top.length) return null;
      how = 'that are like the jobs you saved'; href = P + '/jobs/?cat=' + encodeURIComponent(top[0]) + (rem ? '&remote=1' : '');
      return 'np=1&cat=' + encodeURIComponent(top.slice().sort().join(',')) + (rem ? '&remote=1' : '');
    }) : Promise.resolve(null)).then(function (qs) { return qs ? listOf(qs) : null; }).then(function (got) {
      if (!got) return;
      var fit = got.rows.filter(function (j) { return !mine[j[0]]; }).sort(function (a, b) { return (b[16] || 0) - (a[16] || 0); });
      if (fit.length < 3 || tabs.querySelector('[data-tab="fy"]')) return;
      var t = document.createElement('a'); t.href = href; t.setAttribute('data-tab', 'fy'); t.textContent = 'For you';
      // For you asks more of a job than this count does (experience, country, how many of the skills): "See all 11,062 that fit your answers" led to 573 (24 Dec 2026)
      t.setAttribute('data-more', how ? 'See all ' + got.total.toLocaleString('en-US') + ' ' + how : 'See every job that fits your answers');
      var ul = document.createElement('ul'); ul.className = 'jobs'; ul.setAttribute('data-panel', 'fy');
      ul.innerHTML = fit.slice(0, Math.max(5, (box.querySelector('[data-panel="0"]') || { children: [] }).children.length)).map(homeCard).join('');
      var first = tabs.querySelector('a[data-tab]');
      tabs.insertBefore(t, first); box.insertBefore(ul, box.firstChild);
      if (window.HRN.decorate) window.HRN.decorate(ul);
      t.click();
    }).catch(function () {});
    tabs.addEventListener('click', function (ev) {
      var a = ev.target.closest ? ev.target.closest('a[data-tab]') : null;
      if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
      ev.preventDefault();
      var i = a.getAttribute('data-tab');
      [].forEach.call(tabs.querySelectorAll('a[data-tab]'), function (t) {
        t.classList.toggle('on', t === a); t.setAttribute('aria-current', String(t === a));
      });
      [].forEach.call(box.querySelectorAll('[data-panel]'), function (u) { u.hidden = u.getAttribute('data-panel') !== i; });
      if (more) {
        more.href = a.href;
        if (i === '0') more.innerHTML = all;
        else more.textContent = a.getAttribute('data-more');
      }
    });
  })();

  /* ---------- "Jobs by town" of a city: the search the visitor came with stays with each town (24 Dec 2026, see app.js) ---------- */
  (function () {
    var box = document.getElementById('towns'), m = /\/locations\/([a-z0-9-]+)\/?$/.exec(location.pathname), kept = null;
    if (!box || !m) return;
    try { kept = JSON.parse(sessionStorage.getItem('hrn_towns') || 'null'); } catch (e) {}
    if (!kept || kept.l !== m[1] || !kept.q) return;
    var links = [].slice.call(box.querySelectorAll('a[href*="/jobs/?city="]')), chips = links[0] && links[0].parentNode;
    if (!chips) return;
    var was = links.map(function (a) { return a.getAttribute('href'); });
    links.forEach(function (a, i) { a.setAttribute('href', was[i] + '&' + kept.q); });
    var p = document.createElement('p'); p.className = 'note';
    p.innerHTML = 'A town opens with your search: <b>' + esc((kept.s || []).join(' · ')) + '</b>. The numbers count every open job in the town. <button class="linkbtn" type="button">Show all jobs instead</button>';
    p.querySelector('button').addEventListener('click', function () {
      links.forEach(function (a, i) { a.setAttribute('href', was[i]); });
      try { sessionStorage.removeItem('hrn_towns'); } catch (e) {}
      p.remove();
    });
    chips.parentNode.insertBefore(p, chips);
  })();

  /* ---------- voice search: say it instead of typing it (browsers with speech recognition) ---------- */
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SR) Array.prototype.forEach.call(document.querySelectorAll('.searchbar'), function (bar) {
    var input = bar.querySelector('input[type=search]'); if (!input) return;
    var mic = document.createElement('button'); mic.type = 'button'; mic.className = 'mic'; mic.setAttribute('aria-label', 'Say what you are looking for');
    input.parentNode.insertBefore(mic, input.nextSibling);
    mic.addEventListener('click', function () {
      var rec = new SR(); rec.lang = 'en-US'; rec.interimResults = false; rec.maxAlternatives = 1;
      mic.classList.add('on');
      rec.onresult = function (ev) {
        input.value = ev.results[0][0].transcript.replace(/[.?!]$/, '');
        input.dispatchEvent(new Event('input', { bubbles: true }));
        var form = input.form; if (form && form.getAttribute('action')) form.submit(); else if (form) form.dispatchEvent(new Event('submit', { cancelable: true, bubbles: true }));
      };
      rec.onend = rec.onerror = function () { mic.classList.remove('on'); };
      try { rec.start(); } catch (e) { mic.classList.remove('on'); }
    });
  });

  /* ---------- follow a company ---------- */
  var followBtn = $('follow');
  if (followBtn) {
    var follows = get('hrn_follow', {}), fs = followBtn.getAttribute('data-slug'), fname = followBtn.getAttribute('data-name');
    var paintFollow = function () { followBtn.textContent = follows[fs] ? 'Following ✓' : 'Follow ' + fname; followBtn.setAttribute('aria-pressed', follows[fs] ? 'true' : 'false'); };
    if (follows[fs]) { follows[fs].seen = today(); set('hrn_follow', follows); }      // visiting the page counts as "seen"
    paintFollow();
    followBtn.addEventListener('click', function () {
      if (follows[fs]) delete follows[fs]; else follows[fs] = { name: fname, seen: today() };
      set('hrn_follow', follows); paintFollow();
    });
  }

  /* ---------- quick search: Ctrl/Cmd+K or the search icon ---------- */
  var pal;
  function palette() {
    if (!pal) {
      pal = document.createElement('div'); pal.className = 'pal'; pal.hidden = true;
      var recent = get('hrn_searches', []).slice(0, 4).map(function (x) { return '<a href="' + P + '/jobs/?' + esc(x.qs) + '">' + esc(x.label) + '<span>saved search</span></a>'; }).join('');
      pal.innerHTML = '<div class="pal-box" role="dialog" aria-label="Quick search"><form action="' + P + '/jobs/" method="get"><input type="search" name="q" placeholder="Search jobs, skills, companies…" aria-label="Search" autocomplete="off"></form>' +
        '<div class="pal-links">' + recent +
        '<a href="' + P + '/remote/">Remote jobs<span>list</span></a><a href="' + P + '/new/">New in the last 3 days<span>list</span></a><a href="' + P + '/for-you/">Jobs for you<span>match</span></a>' +
        '<a href="' + P + '/salaries/">Salaries<span>data</span></a><a href="' + P + '/tools/">Free tools<span>calculators</span></a><a href="' + P + '/companies/">Companies<span>directory</span></a><a href="' + P + '/my-jobs/">My jobs<span>tracker</span></a></div>' +
        '<p class="pal-hint">Enter to search · Esc to close</p></div>';
      document.body.appendChild(pal);
      pal.addEventListener('click', function (ev) { if (ev.target === pal) pal.hidden = true; });
    }
    pal.hidden = !pal.hidden;
    if (!pal.hidden) pal.querySelector('input').focus();
  }
  document.addEventListener('keydown', function (ev) {
    if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === 'k') { ev.preventDefault(); palette(); }
    else if (ev.key === 'Escape' && pal && !pal.hidden) pal.hidden = true;
  });
  var palBtn = $('palbtn'); if (palBtn) palBtn.addEventListener('click', palette);

  /* A job as people type it (23 Dec 2026; ChatGPT's check of the site typed "new grad RN" into /resume/examples/ and got "Intern and new
     grad"). The words for how far along the person is come off the front of it and are kept as the level, a short name is written out, and
     the rest is the work itself. The directories' search box and the resume builder's first screen read a typed job with it. */
  var JOB_ENTRY = /(^|[^\w-])(?:new[- ]?grad(?:uate)?s?|recent (?:college )?graduates?|entry[- ]level|junior|jr\.?|(?:with )?no experience|without experience|first job|trainee|apprentice|beginner|student|graduate|intern(?:ship)?)(?![\w-])/g,
    JOB_SENIOR = /(^|[^\w-])(?:senior|sr\.?|experienced)(?![\w-])/g,
    JOB_SHORT = { rn: 'registered nurse', lpn: 'licensed practical nurse', lvn: 'licensed practical nurse', cna: 'certified nursing assistant', stna: 'certified nursing assistant', np: 'nurse practitioner', fnp: 'nurse practitioner', crna: 'nurse anesthetist',
      ma: 'medical assistant', cma: 'medical assistant', hha: 'home health aide', pca: 'caregiver', dsp: 'direct support professional', pt: 'physical therapist', pta: 'physical therapist assistant', ot: 'occupational therapist', cota: 'occupational therapy assistant',
      slp: 'speech language pathologist', bcba: 'behavior analyst', rbt: 'behavior technician', emt: 'emt', pa: 'physician assistant', md: 'physician', swe: 'software engineer', sde: 'software engineer', sre: 'site reliability engineer', dba: 'database administrator',
      pm: 'project manager', tpm: 'technical program manager', ba: 'business analyst', ae: 'account executive', am: 'account manager', csm: 'customer success manager', csr: 'customer support', sdr: 'sales development representative', bdr: 'sales development representative',
      hr: 'human resources', ea: 'executive assistant', cpa: 'accountant', gm: 'general manager', cdl: 'truck driver', ux: 'ux designer', ui: 'ui designer', ml: 'machine learning', cfo: 'chief financial officer', coo: 'chief operating officer', ciso: 'chief information security officer' };
  function jobAsk(t) {
    var lv = '', work = String(t || '').toLowerCase().replace(/[()]/g, ' ').replace(/\s+/g, ' ').trim();
    work = work.replace(JOB_ENTRY, function (m, a) { lv = 'entry'; return a; }).replace(JOB_SENIOR, function (m, a) { lv = lv || 'senior'; return a; }).replace(/\s+/g, ' ').replace(/^[\s,\/-]+|[\s,\/-]+$/g, '');
    var other = function (w) { return Object.prototype.hasOwnProperty.call(JOB_SYN, w) ? JOB_SYN[w] : ''; };
    if (Object.prototype.hasOwnProperty.call(JOB_SHORT, work)) work = JOB_SHORT[work];
    else work = work.split(' ').map(function (w) { return w.length > 1 && w !== 'ma' && w !== 'am' && w !== 'pt' && w !== 'pa' && w !== 'ux' && w !== 'ui' && Object.prototype.hasOwnProperty.call(JOB_SHORT, w) ? JOB_SHORT[w] : w; }).join(' ');
    return { lv: lv, work: work, same: other(other(work)) || other(work) };
  }
  var JOB_SYN = { nurse: 'registered nurse', lawyer: 'legal counsel', 'software developer': 'software engineer', 'customer service': 'customer support', 'warehouse worker': 'warehouse associate', 'personal assistant': 'administrative assistant', 'uber driver': 'delivery driver',
    waiter: 'restaurant server', waitress: 'restaurant server', server: 'restaurant server', attorney: 'lawyer', cop: 'police', barber: 'hair stylist', hairdresser: 'hair stylist', hairstylist: 'hair stylist', babysitter: 'nanny',
    // other names for work that the lists carry under one name (found 12 Dec 2026 by typing common job names into /resume/examples/)
    'web designer': 'designer', sre: 'site reliability', 'ml engineer': 'machine learning', copywriter: 'content writer', 'line cook': 'chef and cook', 'sous chef': 'chef', hostess: 'restaurant host',
    'assistant manager': 'manager', 'picker packer': 'warehouse associate', 'virtual assistant': 'administrative assistant', firefighter: 'fire protection', fireman: 'fire protection', sysadmin: 'system administrator', realtor: 'real estate', fresher: 'intern',
    // the names people use for the free tools (/tools/): the page names them resume builder, take-home pay calculator, paid time off calculator...
    cv: 'resume', 'cv builder': 'resume builder', 'cv maker': 'resume builder', 'resume maker': 'resume builder', 'resume generator': 'resume builder', 'resume creator': 'resume builder', 'resume checker': 'resume review', 'ats checker': 'resume review', 'resume scanner': 'resume review',
    'cover letter generator': 'cover letter builder', 'cover letter maker': 'cover letter builder', 'cover letter writer': 'cover letter builder', 'resignation letter generator': 'resignation letter builder', 'resignation letter maker': 'resignation letter builder',
    'recommendation letter': 'letter of recommendation', 'rejection letter': 'rejection email', 'job tracker': 'application tracker', 'paycheck calculator': 'take-home pay', paycheck: 'take-home pay', 'tax calculator': 'take-home pay', 'net salary': 'take-home pay', 'salary after tax': 'take-home pay',
    'pto calculator': 'paid time off', pto: 'paid time off', '401k': '401(k)', '401k calculator': '401(k) match', 'hourly to salary': 'salary converter', 'hourly rate calculator': 'salary converter', 'wage calculator': 'salary converter', timezone: 'time zone', 'timezone converter': 'time zone', student: 'intern', coder: 'programmer', developer: 'software engineer', dev: 'software engineer', swe: 'software engineer', 'dev ops': 'devops',
    // found 20 Dec 2026 on the live /salaries/ and /resume/examples/: everyday job names that matched nothing (each is shown with a "shown as" note)
    cashier: 'retail sales associate', 'customer service rep': 'customer support', 'customer service representative': 'customer support', csr: 'customer support',
    'call center agent': 'call center representative', 'call centre agent': 'call center representative', 'bus driver': 'driver and chauffeur',
    housekeeper: 'janitor and cleaner', custodian: 'janitor and cleaner', groundskeeper: 'janitor and cleaner', caregiver: 'home health aide', 'front desk': 'receptionist',
    'forklift operator': 'warehouse associate', loader: 'warehouse associate', stocker: 'warehouse associate', mover: 'warehouse associate', baker: 'chef and cook',
    'software tester': 'qa engineer', 'content creator': 'content writer', translator: 'translation', interpreter: 'translation', videographer: 'video',
    auditor: 'audit', cpa: 'accountant', 'legal secretary': 'paralegal', 'paralegal assistant': 'paralegal', 'supply chain analyst': 'supply chain', 'inventory clerk': 'inventory',
    'seo specialist': 'seo', 'teaching assistant': 'teacher assistant', host: 'restaurant host', 'event planner': 'events manager', mason: 'construction',
    'solar installer': 'solar', lineman: 'electrician', 'electrical lineman': 'electrician', 'yoga instructor': 'fitness', 'personal trainer': 'fitness',
    surgeon: 'physician', radiologist: 'physician', 'loss prevention': 'security guard', pastor: 'chaplain', sdr: 'sales development', bdr: 'business development',
    // found 17 Dec 2026: common names that matched nothing on /resume/examples/ (each is shown with a "shown as" note)
    'ux designer': 'product designer', 'ui designer': 'product designer', 'ui ux designer': 'product designer', 'ux ui designer': 'product designer', 'ux/ui designer': 'product designer', 'data analyst': 'analyst', barista: 'food service', dishwasher: 'food service', tutor: 'teacher' };

  /* ---------- categories page: type a few letters, keep the kinds of work that contain them ---------- */
  var dirfilter = $('dirfilter');
  if (dirfilter) dirfilter.addEventListener('input', function () {
    var q = dirfilter.value.trim().toLowerCase(), shown = 0, qw = q.split(/\s+/);
    // every typed word must be in the name, in any order: "engineer data" finds "Data engineer". The first pass takes a typed word only at the
    // start of a word ("rn" finds "Registered nurse (RN)", not "Kernel engineer"); when nothing matches that way, a second pass takes it anywhere
    var strict = true, res = null, alt = '';
    function mkres() { try { res = qw.map(function (w) { return new RegExp('(^|[^\\p{L}\\p{N}])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'u'); }); } catch (e) { res = null; } }
    mkres();
    function has(t) {
      t = t || '';
      for (var k = 0; k < qw.length; k++) if (strict && res ? !res[k].test(t) : t.indexOf(qw[k]) < 0) return false;
      return true;
    }
    function pass() {
      shown = 0;
    document.querySelectorAll('#dir .dirb').forEach(function (b) {
      var any = 0, head = (b.querySelector('h2,h3') || b).textContent.toLowerCase(), whole = !q || has(head);
      b.querySelectorAll('li').forEach(function (li) {
        var n = li.getAttribute('data-n'), hit = whole || (n != null && has(n));
        li.hidden = !hit; if (hit) any++;
      });
      b.hidden = !any; shown += any;
    });
    document.querySelectorAll('dl#dir > div').forEach(function (row) {      // the glossary index: one row per term
      var hit = !q || has(row.textContent.toLowerCase());
      row.hidden = !hit; if (hit) shown++;
    });
    document.querySelectorAll('#rolelist > li').forEach(function (li) {    // the A-to-Z list of roles: one tile per role
      var hit = !q || has(li.getAttribute('data-n') || '');
      li.hidden = !hit; if (hit) shown++;
    });
    document.querySelectorAll('table.dirt tr[data-n]').forEach(function (tr) {    // a table with a row per name (salaries by job title)
      var hit = !q || has(tr.getAttribute('data-n'));
      tr.hidden = !hit; if (hit) shown++;
    });
    document.querySelectorAll('[data-dirg]').forEach(function (g) {      // groups of named items (skills, tools, resume words): a group left empty steps aside
      var any = 0;
      g.querySelectorAll('[data-n]').forEach(function (el) {
        var hit = !q || has(el.getAttribute('data-n'));
        el.hidden = !hit; if (hit) any++;
      });
      g.hidden = !!q && !any; shown += any;
    });
    }
    pass();
    var ask = q ? jobAsk(q) : { lv: '', work: '', same: '' };
    if (q && !shown && ask.work && ask.work !== q) { qw = ask.work.split(/\s+/); mkres(); pass(); if (shown) alt = ask.work; else { qw = q.split(/\s+/); mkres(); } }
    if (q && !shown && res) { strict = false; pass(); }
    if (q && !shown) {
      // nothing carries the typed words: try the plural ("nurses") and the other name people use for the same work ("waiter" is a restaurant server,
      // "software developer" a software engineer), then say which name was used
      var one = qw.join(' '), plain = qw.map(function (w) { return w.length > 3 && /[^s]s$/.test(w) ? w.slice(0, -1) : w; }).join(' ');
      alt = JOB_SYN[one] || JOB_SYN[plain] || ask.same || JOB_SYN[ask.work] || (plain !== one ? plain : '');
      if (alt && alt !== one) {
        qw = alt.split(/\s+/); mkres(); strict = true; pass();
        if (!shown) { strict = false; pass(); }
        if (!shown) alt = '';
      } else alt = '';
    }
    var none = $('dirnone'); if (none) none.hidden = shown > 0;
    if (none && !none.hidden) none.querySelectorAll('a[href$="/jobs/"], a[href*="/jobs/?q="]').forEach(function (a) {      // the job search link carries the typed word, so one tap searches for it
      var qs = a.getAttribute('data-qs') || '';
      a.href = a.href.split('?')[0] + (q ? '?q=' + encodeURIComponent(dirfilter.value.trim()) + (qs ? '&' + qs : '') : '');
    });
    var leveled = document.querySelector('[data-lv]');       // the directory whose pages hold an entry-level and a senior example (/resume/examples/, /cv-examples/)
    if (leveled) leveled.querySelectorAll('li a').forEach(function (a) { a.hash = q && ask.work ? ask.lv : ''; if (a.href.slice(-1) === '#') a.href = a.href.slice(0, -1); });
    /* a line under the box says what the typing did, and where the matches are when they sit below the first screen */
    var stat = $('dirstat'), box = dirfilter.closest('.dirfind') || dirfilter.parentNode;
    if (!stat) {
      stat = document.createElement('p'); stat.id = 'dirstat'; stat.className = 'dirstat'; stat.setAttribute('role', 'status');
      box.parentNode.insertBefore(stat, box.nextSibling);
    }
    stat.textContent = '';
    if (q && shown > 0) {
      var firstHit = null, firstTop = 1e9;
      document.querySelectorAll('#dir .dirb:not([hidden]), dl#dir > div:not([hidden]), #rolelist > li:not([hidden]), table.dirt tr[data-n]:not([hidden]), [data-dirg]:not([hidden])').forEach(function (el) {
        var t = el.getBoundingClientRect().top + window.pageYOffset;
        if (t < firstTop) { firstTop = t; firstHit = el; }
      });
      stat.appendChild(document.createTextNode(shown + (shown === 1 ? ' match' : ' matches') + ' for “' + dirfilter.value.trim() + '”' + (alt ? ', shown as “' + alt + '”' : '')));
      if (firstHit && firstHit.getBoundingClientRect().top > window.innerHeight - 120) {
        var go = document.createElement('button'); go.type = 'button'; go.textContent = 'Show them';
        go.addEventListener('click', function () { window.scrollTo({ top: Math.max(0, firstTop - 96), behavior: 'smooth' }); });
        // the best few of them right here (23 Dec 2026): on /resume/examples/ a gallery of other jobs stood between the box and the match
        var want = qw.join(' '), hits = Array.prototype.map.call(document.querySelectorAll('#dir .dirb:not([hidden]) li:not([hidden]) a, #rolelist > li:not([hidden]) a, table.dirt tr[data-n]:not([hidden]) td:first-child a, [data-dirg]:not([hidden]) [data-n]:not([hidden])'), function (el) {
          var a = el.tagName === 'A' ? el : el.querySelector('a'), t = a ? a.textContent.trim() : '', l = t.toLowerCase().replace(/ \(.*$/, '');
          var open = el.closest('li') && el.closest('li').querySelector('span'), n = open ? parseInt(open.textContent.replace(/,/g, ''), 10) || 0 : 0;       // "1,204 jobs": the work with more open jobs first
          return a && t ? [l === want ? 0 : (' ' + l + ' ').indexOf(' ' + want + ' ') >= 0 ? 1 : 2, n, t, a.href] : null;
        }).filter(Boolean).sort(function (a, b) { return a[0] - b[0] || b[1] - a[1] || a[2].length - b[2].length; }).slice(0, 5);
        if (hits.length) {
          var top_ = document.createElement('span'); top_.className = 'dirtop';
          hits.forEach(function (h) { var a = document.createElement('a'); a.href = h[3]; a.textContent = h[2] + (leveled && ask.lv && ask.work ? (ask.lv === 'entry' ? ', entry level' : ', senior') : ''); top_.appendChild(a); });
          stat.appendChild(top_);
        }
        go.textContent = !hits.length ? 'Show them' : shown > hits.length ? 'Show all ' + shown : 'Show in the list';
        stat.appendChild(document.createTextNode(hits.length ? ' ' : ' · ')); stat.appendChild(go);
      }
    }
  });

  /* ---------- help page: type a word, keep the answers that contain it ---------- */
  var helpfilter = $('helpfilter');
  if (helpfilter) helpfilter.addEventListener('input', function () {
    var q = helpfilter.value.trim().toLowerCase(), shown = 0;
    document.querySelectorAll('#help .helpb').forEach(function (b) {
      var any = 0;
      b.querySelectorAll('dl > div').forEach(function (d) { var hit = !q || (d.getAttribute('data-n') || '').indexOf(q) >= 0; d.hidden = !hit; if (hit) any++; });
      b.hidden = !any; if (any) shown++;
    });
    var none = $('helpnone'); if (none) none.hidden = shown > 0;
  });

  /* ---------- compare two companies: bars from data/compare.json ---------- */
  var vsOut = $('vs-out'), vsA = $('vs-a'), vsB = $('vs-b');
  if (vsOut && vsA && vsB) {
    var qp = new URLSearchParams(location.search);
    vsA.value = qp.get('a') || vsOut.getAttribute('data-a'); vsB.value = qp.get('b') || vsOut.getAttribute('data-b');
    fetch(P + '/data/compare.json').then(function (r) { return r.json(); }).then(function (D) {
      var nf = function (x) { return Number(x).toLocaleString('en-US'); }, pc = function (a, b) { return Math.round(100 * a / Math.max(1, b)); };
      var money = function (v) { return v ? '$' + Math.round(v / 1000) + 'K' : 'too few postings'; };
      var draw = function () {
        var a = D[vsA.value], b = D[vsB.value]; if (!a || !b) return;
        var rows = [['Open jobs', a[1], b[1], nf(a[1]), nf(b[1])], ['Can be done from home', pc(a[2], a[1]), pc(b[2], b[1]), pc(a[2], a[1]) + '%', pc(b[2], b[1]) + '%'],
          ['State the pay', pc(a[3], a[1]), pc(b[3], b[1]), pc(a[3], a[1]) + '%', pc(b[3], b[1]) + '%'], ['Median advertised pay', a[4], b[4], money(a[4]), money(b[4])],
          ['Posted in the last 7 days', a[5], b[5], nf(a[5]), nf(b[5])], ['For beginners', a[6], b[6], nf(a[6]), nf(b[6])],
          ['Open ' + vsOut.getAttribute('data-long') + ' days or more', pc(a[7], a[1]), pc(b[7], b[1]), pc(a[7], a[1]) + '%', pc(b[7], b[1]) + '%']];
        var side = function (x, slug) { return '<div><p class="flabel">' + esc(x[0]) + ' hires most in</p><p>' + esc(x[8].join(', ')) + '</p>' + (x[9].length ? '<p class="flabel">Skills it asks for most</p><p>' + esc(x[9].join(', ')) + '</p>' : '') +
          '<p><a class="btn sm" href="' + P + '/companies/' + slug + '/">See ' + esc(x[0]) + ' jobs</a></p></div>'; };
        vsOut.innerHTML = '<div class="vsh"><a href="' + P + '/companies/' + vsA.value + '/"><b>' + esc(a[0]) + '</b></a><span>vs</span><a href="' + P + '/companies/' + vsB.value + '/"><b>' + esc(b[0]) + '</b></a></div><div class="vs">' +
          rows.map(function (r) { var mx = Math.max(r[1], r[2], 1); return '<div class="vsr"><span class="vl">' + r[0] + '</span><span class="va"><b>' + r[3] + '</b><i style="width:' + Math.round(100 * r[1] / mx) + '%"></i></span><span class="vb"><i style="width:' + Math.round(100 * r[2] / mx) + '%"></i><b>' + r[4] + '</b></span></div>'; }).join('') +
          '</div><div class="vsside">' + side(a, vsA.value) + side(b, vsB.value) + '</div>';
        try { history.replaceState(null, '', '?a=' + encodeURIComponent(vsA.value) + '&b=' + encodeURIComponent(vsB.value)); } catch (e) {}
      };
      vsA.addEventListener('change', draw); vsB.addEventListener('change', draw);
      if (qp.get('a') || qp.get('b')) draw();
    }).catch(function () {});
  }

  /* ---------- feeds page: pick a feed, copy its address ---------- */
  var feedpick = $('feedpick'), feedurl = $('feedurl'), feedcopy = $('feedcopy');
  if (feedpick && feedurl) {
    feedpick.addEventListener('change', function () { feedurl.value = feedpick.value; });
    feedurl.addEventListener('focus', function () { feedurl.select(); });
    if (feedcopy) feedcopy.addEventListener('click', function () {
      var done = function () { feedcopy.textContent = 'Copied'; setTimeout(function () { feedcopy.textContent = 'Copy the address'; }, 1600); };
      if (navigator.clipboard) navigator.clipboard.writeText(feedurl.value).then(done, function () { feedurl.select(); }); else { feedurl.select(); done(); }
    });
  }

  /* ---------- companies page: quick filter ---------- */
  var cfilter = $('cfilter'), cfield = $('cfield'), clist = $('clist'), cmore = $('cmore'), cmorebtn = $('cmorebtn');
  /* The page carries the employers with the most open roles; the rest are data/company-directory.json, added to the list the first time
     a visitor types, picks a field, sorts or presses the button. rows: [name, slug, open roles, posted in 7 days, field, has a logo, [H-1B filings, fiscal year] or 0, the last 14 days].
     The tile is build.py co_tile(): the name, what is new this week and the field, the open jobs, and the days as dots (beat()). */
  var beat = function (code) {
    if (!code) return '';
    var d = ['', ''];
    for (var i = 0; i < 14; i++) if (code.charAt(i) > '0') d[i < 7 ? 0 : 1] += 'M' + (4 * i + 2) + ' 14v-' + (4 * (code.charAt(i) - 1) || '') + '.1';
    return '<svg class="beat" viewBox="0 0 56 16" aria-hidden="true"><path d="' + d[0] + '"/><path d="' + d[1] + '"/></svg>';
  };
  var cfname = {};
  if (cfield) [].forEach.call(cfield.options, function (o) { cfname[o.value] = o.value ? o.textContent.replace(/ \([\d,]+\)$/, '') : ''; });
  var cstate = cmore ? 'idle' : 'done', cwaiting = [];
  var cload = function (then) {
    if (cstate === 'done') { if (then) then(); return; }
    if (then) cwaiting.push(then);
    if (cstate === 'busy') return;
    cstate = 'busy';
    if (cmorebtn) { cmorebtn.disabled = true; cmorebtn.textContent = 'Loading the other employers…'; }
    fetch(P + '/data/company-directory.json').then(function (r) { if (!r.ok) throw 0; return r.json(); }).then(function (rows) {
      var frag = document.createDocumentFragment();
      rows.forEach(function (r) {
        var li = document.createElement('li'), a = document.createElement('a'), av = document.createElement('span'), nm = document.createElement('span'), c = document.createElement('span');
        li.setAttribute('data-n', r[0].toLowerCase()); li.setAttribute('data-o', r[2]); li.setAttribute('data-w', r[3]); li.setAttribute('data-f', r[4]);
        a.className = 'tile cot'; a.href = P + '/companies/' + r[1] + '/';
        av.className = 'ava sm' + (r[5] ? ' has' : ''); av.setAttribute('aria-hidden', 'true');
        if (!r[5]) av.innerHTML = fieldIcon(r[4]);
        if (r[5]) { var im = document.createElement('img'); im.src = P + '/logos/s/' + r[1] + '.png'; im.alt = im.title = r[0] + ' logo'; im.width = im.height = 72; im.loading = 'lazy'; av.appendChild(im); }
        nm.className = 'n'; nm.textContent = r[0];
        a.appendChild(av); a.appendChild(nm);
        if (r[6]) { var hb = document.createElement('span'); hb.className = 'h1bt'; hb.title = 'Files H-1B: ' + r[6][0].toLocaleString('en-US') + ' certified H-1B ' + (r[6][0] === 1 ? 'filing' : 'filings') + ' (LCAs) in fiscal year ' + r[6][1]; hb.textContent = 'H-1B'; nm.appendChild(hb); li.setAttribute('data-h', '1'); }
        var cs = document.createElement('span'); cs.className = 'cs';
        if (r[3]) { var up = document.createElement('b'); up.title = r[3] + ' posted in the last 7 days'; up.textContent = '+' + r[3].toLocaleString('en-US') + ' this week'; cs.appendChild(up); }
        cs.appendChild(document.createTextNode((r[3] ? ' ' : '') + (r[4] === 'other' ? '' : cfname[r[4]] || ''))); a.appendChild(cs);
        c.className = 'c'; c.textContent = r[2].toLocaleString('en-US'); a.appendChild(c);
        a.insertAdjacentHTML('beforeend', beat(r[7]));
        li.appendChild(a); frag.appendChild(li);
      });
      clist.appendChild(frag);
      cstate = 'done'; if (cmore) cmore.hidden = true;
      var q = cwaiting; cwaiting = []; q.forEach(function (f) { f(); });
    }).catch(function () {
      cstate = 'idle'; cwaiting = [];
      if (cmorebtn) { cmorebtn.disabled = false; cmorebtn.textContent = 'Could not load the other employers. Try again'; }
    });
  };
  if (cmorebtn) { cmorebtn.hidden = false; cmorebtn.addEventListener('click', function () { cload(); }); }
  var ch1b = $('ch1b'), h1bOnly = function () { return !!ch1b && ch1b.getAttribute('aria-pressed') === 'true'; };
  var cfiltered = function () {                       // by name, by the field a company hires for most, and "Files H-1B" (data-h)
    var q = cfilter.value.trim().toLowerCase(), f = cfield ? cfield.value : '', h = h1bOnly(), shown = 0;
    document.querySelectorAll('#clist li').forEach(function (li) {
      var hit = (!q || li.getAttribute('data-n').indexOf(q) >= 0) && (!f || li.getAttribute('data-f') === f) && (!h || li.hasAttribute('data-h'));
      li.hidden = !hit; if (hit) shown++;
    });
    var none = $('cnone'); if (none) {
      none.hidden = shown > 0;
      if (!none.hidden) { var nq = $('cnone-q'), na = $('cnone-a'), qv = cfilter.value.trim(); if (nq) nq.textContent = qv ? '\u201c' + qv + '\u201d' : 'these filters'; if (na) na.href = na.href.split('?')[0] + (qv ? '?q=' + encodeURIComponent(qv) : ''); }
    }
  };
  /* The directory shows its first tiles behind one "Show all N employers" button (the tiles block below); filtering or sorting opens the
     whole list, or a match past the first tiles would stay hidden (26 Nov 2026: two buttons stood in a row under the list). */
  var cuncut = function () {
    if (!clist || !clist.classList.contains('cut')) return;
    clist.classList.remove('cut');
    var nb = clist.nextElementSibling; if (nb && nb.classList.contains('tiles-more')) nb.remove();
    if (cmore && cstate !== 'done') cmore.hidden = false;
  };
  var cfilterNow = function () { cuncut(); cfiltered(); if (cstate !== 'done' && (cfilter.value.trim() || (cfield && cfield.value) || h1bOnly())) cload(cfiltered); };
  if (cfilter) cfilter.addEventListener('input', cfilterNow);
  if (cfilter && cfield) cfield.addEventListener('change', cfilterNow);
  if (cfilter && ch1b) { ch1b.hidden = false; ch1b.addEventListener('click', function () { ch1b.setAttribute('aria-pressed', h1bOnly() ? 'false' : 'true'); cfilterNow(); }); }
  /* companies page: sort by open roles, roles posted in the last 7 days, or name (buttons are hidden until this script runs) */
  var csort = $('csort');
  if (csort && clist) {
    csort.hidden = false;
    csort.addEventListener('click', function (ev) {
      var b = ev.target.closest('button'); if (!b) return;
      var k = b.getAttribute('data-s');
      csort.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      cuncut();
      cload(function () {
        if (csort.querySelector('[aria-pressed="true"]') !== b) return;      // another button was pressed while the list loaded
        var items = Array.prototype.slice.call(clist.children);
        items.sort(function (a, z) {
          if (k === 'n') return a.getAttribute('data-n').localeCompare(z.getAttribute('data-n'));
          return (+z.getAttribute('data-' + k) - +a.getAttribute('data-' + k)) || (+z.getAttribute('data-o') - +a.getAttribute('data-o'));
        });
        var frag = document.createDocumentFragment(); items.forEach(function (li) { frag.appendChild(li); }); clist.appendChild(frag);
      });
    });
  }

  /* ---------- job tracker ---------- */
  var STATUS = [['saved', 'Saved'], ['applied', 'Applied'], ['interview', 'Interviewing'], ['offer', 'Offer'], ['closed', 'Not moving forward']];
  // the step inside "Interviewing" (15 Dec 2026, plan items 571/1741): kept as r.iv; the status menu stays as it was
  var STEPS = [['', 'Which step?'], ['screen', 'Recruiter call'], ['tech', 'Technical interview'], ['task', 'Take-home task'], ['team', 'Team or hiring manager'], ['final', 'Final round']];
  var stepName = function (v) { for (var i = 1; i < STEPS.length; i++) if (STEPS[i][0] === v) return STEPS[i][1]; return ''; };
  var jobs = get('hrn_jobs', null);
  if (!jobs) {
    jobs = {};
    get('hrn_saved', []).forEach(function (x) { jobs[x.s] = { t: x.t, c: x.c, st: 'saved', at: Date.now(), note: '' }; });
    // My jobs must still draw when the browser refuses even the read before this migration (23 Dec 2026).
    try { set('hrn_jobs', jobs); } catch (e) {}
  }
  var badge = $('saved-n');
  function paint() {
    if (badge) { var n = Object.keys(jobs).length; badge.textContent = n ? n : ''; }
    var due = followDue(jobs, Date.now()).length;          // a follow-up whose day has come: a dot on the header's My jobs (drawn over it, nothing moves)
    Array.prototype.forEach.call(document.querySelectorAll('a.hmy'), function (a) {
      a.classList.toggle('due', !!due);
      var cnt = Object.keys(jobs).length;      // how many jobs are kept: a small number on the header's My jobs, so a tap on "Save job" shows where it went
      if (cnt) { a.setAttribute('data-n', cnt > 99 ? '99+' : String(cnt)); a.setAttribute('aria-label', 'My jobs: ' + cnt + (cnt === 1 ? ' job kept' : ' jobs kept') + ', saved searches'); }
      else { a.removeAttribute('data-n'); a.setAttribute('aria-label', 'My jobs: saved jobs and searches'); }
      if (due) a.setAttribute('title', due === 1 ? 'A follow-up is due today' : due + ' follow-ups are due'); else a.removeAttribute('title');
    });
  }
  var jobsKeep = keeper('hrn_jobs', jobs);
  function store() { jobsKeep.save(); paint(); }
  paint();
  // The lists changed elsewhere: this page takes the news in, and its buttons and rows follow (hrn:jobs)
  var news = function () { var a = jobsKeep.fresh(), b = hiddenKeep.fresh(); if (!a && !b) return; paint(); document.dispatchEvent(new CustomEvent('hrn:jobs')); };
  window.addEventListener('storage', function (ev) { if (!ev.key || ev.key === 'hrn_jobs' || ev.key === 'hrn_hidden') news(); });
  window.addEventListener('pageshow', function (ev) { if (ev.persisted) news(); });
  document.addEventListener('hrn:synced', news);
  // Before a click on a job's button does its work: did the job change elsewhere after the button was drawn? Then the button only says so.
  var movedOn = function (s) {
    var look = function () { return !!jobs[s] + '|' + (jobs[s] ? jobs[s].st : '') + '|' + !!hidden[s]; }, was = look();
    news(); return look() !== was;
  };
  var profile = get('hrn_profile', { skills: [], lvl: '', cat: '', sal: 0, remote: false });

  /* job page controls; also used for the preview pane on the search page */
  /* ---------- near you: the country comes from the browser's time zone; nothing is asked and nothing is sent ---------- */
  function near() {
    var box = document.getElementById('near'); if (!box) return;
    fetch(P + '/data/geo.json').then(function (r) { return r.json(); }).then(function (G) {
      var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
      var n = function (x) { return Number(x).toLocaleString('en-US'); };
      // "Georgia (country)" tells the country from the US state on the pages; this list has countries only, so the word goes
      var cn = function (x) { return String(x).replace(/ \(country\)$/, ''); };
      var draw = function () {
        var code = get('hrn_place', '') || G.tz[tz] || '', c = G.c[code], bits = [], label;
        if (c) {
          label = cn(c[0]);
          if (c[2] && c[1]) bits.push('<a href="' + P + '/locations/' + c[1] + '/">' + n(c[2]) + (c[2] === 1 ? ' job' : ' jobs') + ' in ' + flag(code) + esc(cn(c[0])) + '</a>');
          // a remote job whose posting names the country (audit of 5 Dec 2026: "37,889 remote roles name it" was not clear)
          if (c[3] && c[1]) bits.push('<a href="' + P + '/jobs/?remote&loc=' + c[1] + '">' + n(c[3]) + ' remote ' + (c[3] === 1 ? 'job' : 'jobs') + ' you can do from there</a>');
          var reg = G.r[c[4]];
          if (reg && !(c[2] && c[1])) bits.push('<a href="' + P + '/locations/' + c[4] + '/">' + n(reg[1]) + ' jobs in ' + esc(reg[0]) + '</a>');
        } else {
          var key = /^Europe\//.test(tz) ? 'europe' : /^(Asia|Australia|Pacific|Indian)\//.test(tz) ? 'asia-pacific' : /^Africa\//.test(tz) ? 'africa' : /^America\//.test(tz) ? 'latin-america' : '';
          var rg = G.r[key];
          label = rg ? rg[0] : '';
          if (rg) bits.push('<a href="' + P + '/locations/' + key + '/">' + n(rg[1]) + ' jobs in ' + esc(rg[0]) + '</a>');
        }
        bits.push('<a href="' + P + '/jobs/?remote&any">' + n(G.w) + ' remote jobs open to any country</a>');
        var opts = Object.keys(G.c).sort(function (a, b) { return G.c[a][0] < G.c[b][0] ? -1 : 1; }).map(function (k) {
          return '<option value="' + k + '"' + (k === code ? ' selected' : '') + '>' + esc(cn(G.c[k][0])) + '</option>';
        }).join('');
        var picker = '<label class="near-pick">Change place<select id="near-sel" aria-label="Your country"><option value="">Choose a country</option>' + opts + '</select></label>';
        if (box.closest('.dy-links')) {
          var focus = box.contains(document.activeElement);
          box.innerHTML = '<span class="near-l">' + (esc(label) || 'From anywhere') + '</span>' + picker + bits.join('');
          if (focus) $('near-sel').focus({ preventScroll: true });
        } else box.innerHTML = '<span class="near-l">' + (label ? 'Near you, ' + esc(label) + ':' : 'From anywhere:') + '</span> ' + bits.join(' · ') + ' ' + picker;
        box.hidden = false;
      };
      box.addEventListener('change', function (ev) { if (ev.target.id === 'near-sel' && ev.target.value) { set('hrn_place', ev.target.value); draw(); } });
      draw();
    }).catch(function () {});
  }

  function bindJob(root) {
    var q1 = function (sel) { return root.querySelector(sel); };
    var saveBtn = q1('#save'), appliedBtn = q1('#applied');
    if (!saveBtn) return;
    var shareRow = q1('#share');
    // The share row as round icon buttons (the owner, 18 Nov 2026: nine words in three lines "looked untidy, better as icons"); each
    // has its name for screen readers and as a tip. The two "do not show me this" actions stand under them as quiet words.
    var SHARE_ICON = {"copy": "<path d=\"M9 9h10v11H9zM5 15V4h10\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linejoin=\"round\" stroke-linecap=\"round\"/>", "linkedin": "<path d=\"M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9.75h4V21H3zM10 9.75h3.8v1.6h.06c.53-1 1.83-1.95 3.76-1.95C21.2 9.4 22 11.6 22 14.6V21h-4v-5.7c0-1.4-.03-3.1-1.9-3.1s-2.2 1.5-2.2 3V21H10z\" fill=\"currentColor\"/>", "x": "<path d=\"M17.5 3h3.2l-7 8 8.2 10h-6.4l-5-6.1L4.8 21H1.6l7.5-8.6L1.2 3h6.6l4.5 5.6zm-1.1 16h1.8L7.7 4.9H5.8z\" fill=\"currentColor\"/>", "telegram": "<path d=\"M21.9 4.3 18.7 19.6c-.2 1-.9 1.3-1.8.8l-5-3.7-2.400 2.300c-.3.3-.5.5-1 .5l.4-5.100 9.300-8.400c.4-.4-.1-.6-.6-.200L6.100 13.300 1.200 11.700c-1.100-.3-1.100-1.100.2-1.600L20.500 2.700c.9-.3 1.700.2 1.400 1.600z\" fill=\"currentColor\"/>", "whatsapp": "<path d=\"M12 2.2a9.800 9.800 0 0 0-8.400 14.900L2.200 21.800l4.900-1.300A9.800 9.800 0 1 0 12 2.200zm0 1.800a8 8 0 1 1-4.100 14.900l-.300-.200-2.900.800.800-2.800-.200-.300A8 8 0 0 1 12 4zm-3.300 3.900c-.200 0-.500.100-.700.400-.300.300-1 .900-1 2.300s1 2.700 1.100 2.900c.200.200 2 3.100 4.900 4.200 2.400 1 2.900.800 3.400.700.500 0 1.700-.700 1.900-1.300.200-.700.200-1.200.200-1.300-.100-.200-.300-.200-.600-.400l-1.900-.900c-.300-.100-.500-.200-.700.100l-.900 1.100c-.200.200-.300.200-.600.100-.300-.200-1.200-.500-2.300-1.400-.800-.800-1.400-1.700-1.600-2-.100-.300 0-.400.100-.600l.500-.500c.100-.200.200-.300.300-.500.100-.200 0-.400 0-.500l-.900-2.100c-.200-.500-.400-.500-.600-.500z\" fill=\"currentColor\"/>", "reddit": "<path d=\"M22 12.100a2.200 2.200 0 0 0-3.700-1.600c-1.500-1-3.400-1.600-5.500-1.700l1-4.400 3.100.700a1.600 1.600 0 1 0 .200-.900l-3.600-.800a.500.500 0 0 0-.600.400l-1.100 5c-2.100.100-4 .700-5.500 1.700A2.200 2.200 0 1 0 3.900 14c0 .300-.100.500-.100.800 0 3.200 3.700 5.800 8.200 5.800s8.200-2.600 8.200-5.800c0-.300 0-.500-.100-.800.900-.400 1.500-1.200 1.500-2.200zM7.500 13.800a1.500 1.500 0 1 1 3 0 1.500 1.500 0 0 1-3 0zm8.200 3.900c-1 .900-2.900 1.100-3.700 1.100s-2.700-.100-3.700-1.100a.400.400 0 0 1 .600-.600c.600.600 2 .800 3.100.800s2.500-.200 3.100-.800a.400.400 0 0 1 .600.600zm-.200-2.400a1.500 1.500 0 1 1 0-3 1.500 1.500 0 0 1 0 3z\" fill=\"currentColor\"/>", "email": "<path d=\"M3 6h18v12H3zM3.500 6.500l8.500 7 8.500-7\" fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.8\" stroke-linejoin=\"round\" stroke-linecap=\"round\"/>"};
    var shareIcon = function (k) { return '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">' + SHARE_ICON[k] + '</svg>'; };
    if (shareRow && !shareRow.firstChild) shareRow.innerHTML = '<span class="share-l">Share</span><span class="share-i"><button class="shbtn" id="copy" type="button" aria-label="Copy the link" title="Copy the link">' + shareIcon('copy') + '</button>' +
      ['LinkedIn', 'X', 'Telegram', 'WhatsApp', 'Reddit', 'Email'].map(function (n) { return '<button class="shbtn" type="button" data-share="' + n.toLowerCase() + '" aria-label="Share on ' + n + '" title="' + n + '">' + shareIcon(n.toLowerCase()) + '</button>'; }).join('') +
      '</span><span class="share-say" id="copy-say" role="status"></span><span class="share-more"><button class="linkbtn" id="hide" type="button">Not interested</button><button class="linkbtn" id="mute" type="button">Hide this company</button></span>';
    var me = { s: saveBtn.getAttribute('data-slug'), t: saveBtn.getAttribute('data-title'), c: saveBtn.getAttribute('data-company'), l: root.querySelector('.jhead .ava.has') ? 1 : 0 };
    var label = function () {
      var rec = jobs[me.s];
      saveBtn.textContent = rec ? 'Saved ✓' : 'Save job';
      saveBtn.setAttribute('aria-pressed', rec ? 'true' : 'false');
      if (appliedBtn) {
        var done = rec && rec.st !== 'saved';
        appliedBtn.textContent = done ? 'Applied ✓' : 'Mark as applied';
        appliedBtn.setAttribute('aria-pressed', done ? 'true' : 'false');
      }
    };
    label();
    saveBtn.addEventListener('click', function () {
      if (movedOn(me.s)) { label(); return; }
      if (jobs[me.s]) delete jobs[me.s]; else jobs[me.s] = { t: me.t, c: me.c, l: me.l, st: 'saved', at: Date.now(), note: '' };
      store(); label();
    });
    if (appliedBtn) appliedBtn.addEventListener('click', function () {
      if (movedOn(me.s)) { label(); return; }
      var rec = jobs[me.s];
      if (rec && rec.st !== 'saved') rec.st = 'saved';
      else jobs[me.s] = sentWith(nowApplied(rec, me, Date.now()));
      store(); label();
    });
    var applyLink = q1('#apply'), hint = q1('#apply-hint');
    if (applyLink && hint) applyLink.addEventListener('click', function () { hint.hidden = false; });
    var copy = q1('#copy');
    if (copy) copy.addEventListener('click', function () {
      var link = root === document ? location.href.split('#')[0].split('?')[0] : location.origin + P + '/job/' + me.s + '/';
      var say = q1('#copy-say'), done = function () { if (say) say.textContent = 'Link copied'; copy.classList.add('ok'); setTimeout(function () { if (say) say.textContent = ''; copy.classList.remove('ok'); }, 1600); };
      if (navigator.clipboard) navigator.clipboard.writeText(link).then(done, function () {}); else done();
    });
    // share links are built on click, so pages do not carry five long addresses each
    Array.prototype.forEach.call(root.querySelectorAll('[data-share]'), function (btn) {
      btn.addEventListener('click', function () {
        var link = location.origin + P + '/job/' + me.s + '/', text = me.t + ' at ' + me.c, u = encodeURIComponent(link), t = encodeURIComponent(text);
        var to = { linkedin: 'https://www.linkedin.com/sharing/share-offsite/?url=' + u, x: 'https://x.com/intent/post?text=' + t + '&url=' + u,
          telegram: 'https://t.me/share/url?url=' + u + '&text=' + t, whatsapp: 'https://wa.me/?text=' + t + '%20' + u,
          reddit: 'https://www.reddit.com/submit?url=' + u + '&title=' + t, email: 'mailto:?subject=' + t + '&body=' + u }[btn.getAttribute('data-share')];
        if (to) window.open(to, '_blank', 'noopener');
      });
    });
    var markSeen = function () {
      var seen = get('hrn_seen', []).filter(function (x) { return x.s !== me.s; });
      seen.unshift(me); set('hrn_seen', seen.slice(0, 30));
    };
    if (document.prerendering) document.addEventListener('prerenderingchange', markSeen, { once: true }); else markSeen();
    var fit = q1('#match');
    if (fit && knowsSkills) {                        // on your resume / to grow, as soon as the page opens (resumai's job cards)
      var tags = (fit.getAttribute('data-tags') || '').split('|').filter(Boolean);
      var hit = tags.filter(have), miss = tags.filter(function (t) { return !have(t); });
      var slugM = (location.pathname.match(/\/job\/([^/]+)\//) || [])[1];
      if (tags.length) {
        fit.innerHTML = '<b>' + hit.length + ' of ' + tags.length + ' skills this job names are ' + (cvText ? 'on your resume' : 'in your answers') + '.</b> '
          + (hit.length ? '<span class="fit-have">✓ ' + hit.map(esc).join(', ✓ ') + '</span> ' : '')
          + (miss.length ? '<span class="fit-grow">To grow: ' + miss.map(esc).join(', ') + '</span> ' : '')
          + (cvText && slugM ? '<a href="' + P + '/resume/#job=' + slugM + '">Tailor your resume to it</a>' : '');
        fit.className = 'note fitline'; fit.hidden = false;
      }
    }
    var muteBtn = q1('#mute');
    if (muteBtn) {
      var paintMute = function () { muteBtn.textContent = mute.c[me.c] ? me.c + ' is hidden from your lists · undo' : 'Hide this company'; };
      paintMute();
      muteBtn.addEventListener('click', function () { if (mute.c[me.c]) delete mute.c[me.c]; else mute.c[me.c] = 1; set('hrn_mute', mute); paintMute(); });
    }
    var hideBtn = q1('#hide');
    if (hideBtn) {
      var paintHide = function () { hideBtn.textContent = hidden[me.s] ? 'Hidden from your searches · undo' : 'Not interested'; };
      paintHide();
      hideBtn.addEventListener('click', function () { if (movedOn(me.s)) { paintHide(); return; } if (hidden[me.s]) delete hidden[me.s]; else hidden[me.s] = 1; hiddenKeep.save(); paintHide(); });
    }
  }
  /* Job page extras. Nothing here needs our server: the live check asks the employer's own hiring system from the visitor's
     browser, the voice is the browser's, the reminder is a calendar file made on the spot. */
  function jobExtras(root) {
    var q1 = function (sel) { return root.querySelector(sel); };
    var ap = q1('#apply'); if (!ap || ap.getAttribute('data-x')) return;
    ap.setAttribute('data-x', '1');
    var href = ap.getAttribute('href') || '', m, api = '', ashby = '';
    if ((m = /(?:job-boards|boards)(?:\.eu)?\.greenhouse\.io\/([^\/?#]+)\/jobs\/(\d+)/.exec(href))) api = 'https://boards-api.greenhouse.io/v1/boards/' + m[1] + '/jobs/' + m[2];
    else if ((m = /jobs(\.eu)?\.lever\.co\/([^\/?#]+)\/([0-9a-f-]{36})/.exec(href))) api = 'https://api' + (m[1] || '') + '.lever.co/v0/postings/' + m[2] + '/' + m[3];
    else if ((m = /jobs\.ashbyhq\.com\/([^\/?#]+)\/([0-9a-f-]{36})/.exec(href))) { api = 'https://api.ashbyhq.com/posting-api/job-board/' + m[1]; ashby = m[2]; }
    var h1 = q1('.jhead h1, .pane-h'), title = h1 ? h1.textContent : document.title, saveB = q1('#save'), company = saveB ? saveB.getAttribute('data-company') : '';
    var tagsEl = q1('#match'), tags = tagsEl ? (tagsEl.getAttribute('data-tags') || '').split('|').filter(Boolean) : [];
    var page = q1('.pane-open'), url = page ? page.href : location.href.split('#')[0].split('?')[0];
    jobQuestion(root, ap, title, company, url);
    var box = q1('.jhelp .jtools');
    if (!box) return;
    box.querySelector('[data-act=ics]').disabled = false;
    box.querySelector('.jextra summary').insertAdjacentHTML('afterend',
      (api ? '<button type="button" class="linkbtn" data-act="live">Check with the employer right now</button>' : '') +
      (window.speechSynthesis ? '<button type="button" class="linkbtn" data-act="listen">Listen to this posting</button>' : '') +
      (tags.length ? '<button type="button" class="linkbtn" data-act="plain">What these skills mean</button>' : ''));
    var out = box.querySelector('.jout'), say = function (html) { out.innerHTML = html; out.hidden = false; };
    var hhmm = function () { try { return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }); } catch (e) { return 'now'; } };
    box.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-act]'); if (!b) return;
      var act = b.getAttribute('data-act');
      b.after(out);
      if (act === 'live') {
        say('Asking the employer’s hiring system…');
        fetch(api, { cache: 'no-store' }).then(function (r) {
          if (ashby) return r.json().then(function (d) { return (d.jobs || []).some(function (x) { return x.id === ashby; }); });
          if (r.status === 404) return false;
          if (!r.ok) throw new Error('status');
          return true;
        }).then(function (open) {
          say(open ? '<b class="ok">Still open.</b> The employer’s hiring system confirmed it to your browser at ' + hhmm() + '. We were not asked.'
                   : '<b class="warn">Closed.</b> The employer’s hiring system no longer has this job (checked at ' + hhmm() + '). This page will say so after the next update.');
        }).catch(function () { say('The employer’s system did not answer. The “Apply” button opens its page, where you can see for yourself.'); });
      } else if (act === 'listen') {
        var synth = window.speechSynthesis;
        if (synth.speaking) { synth.cancel(); b.textContent = 'Listen to this posting'; return; }
        var prose = q1('.prose'), text = title + (company ? ', at ' + company : '') + '. ' + (prose ? prose.textContent : '');
        var u = new SpeechSynthesisUtterance(text.slice(0, 5000)); u.lang = 'en-US'; u.rate = 1;
        u.onend = function () { b.textContent = 'Listen to this posting'; };
        b.textContent = 'Stop reading'; synth.speak(u);
      } else if (act === 'ics') {
        var d = new Date(); d.setDate(d.getDate() + 7); d.setHours(9, 0, 0, 0);
        var p2 = function (n) { return (n < 10 ? '0' : '') + n; }, stamp = function (x) { return x.getFullYear() + p2(x.getMonth() + 1) + p2(x.getDate()) + 'T' + p2(x.getHours()) + p2(x.getMinutes()) + '00'; };
        var clean = function (t) { return String(t).replace(/[\\;,]/g, ' ').replace(/\s+/g, ' ').trim(); };
        var ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Jobs Every Hour//EN', 'BEGIN:VEVENT', 'UID:' + Date.now() + '@hrn', 'DTSTAMP:' + stamp(new Date()), 'DTSTART:' + stamp(d),
          'DURATION:PT15M', 'SUMMARY:' + clean('Follow up: ' + title + (company ? ' at ' + company : '')), 'DESCRIPTION:' + clean('You applied a week ago. If there is no answer, write a short follow-up. ' + url),
          'BEGIN:VALARM', 'TRIGGER:PT0M', 'ACTION:DISPLAY', 'DESCRIPTION:Follow up on your application', 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
        var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([ics], { type: 'text/calendar' })); a.download = 'follow-up.ics';
        document.body.appendChild(a); a.click(); a.remove();
        say('A calendar file was saved. Open it and your calendar adds a reminder for ' + d.toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric' }) + ', 9:00.');
      } else if (act === 'plain') {
        say('Loading…');
        fetch(P + '/data/skillinfo.json').then(function (r) { return r.json(); }).then(function (info) {
          var rows = tags.map(function (t) { return info[t] ? '<div><dt>' + esc(t) + '</dt><dd>' + esc(info[t]) + '</dd></div>' : ''; }).join('');
          say(rows ? '<dl class="qa one">' + rows + '</dl>' : 'No plain description for these skills yet.');
        }).catch(function () { say('Could not load the descriptions.'); });
      }
    });
  }
  HRN.jobExtras = jobExtras;
  var bindJob0 = bindJob;
  // While the employer's application site is offline, the bar that stays in view keeps the job instead of only leading there (data-press): the job's own
  // Save button does it, and its words are repeated here.
  var pressed = function (root) {
    var keep = root.querySelectorAll('[data-press="save"]'), mine = root.querySelector('#save');
    if (!mine || !keep.length) return;
    var said = function () { Array.prototype.forEach.call(keep, function (b) { b.textContent = mine.textContent; b.setAttribute('aria-pressed', mine.getAttribute('aria-pressed') || 'false'); }); };
    Array.prototype.forEach.call(keep, function (b) { b.addEventListener('click', function () { mine.click(); setTimeout(said, 0); }); });
    if (window.MutationObserver) new MutationObserver(said).observe(mine, { childList: true, characterData: true, subtree: true });
    said();
  };
  bindJob = function (root) { bindJob0(root); jobExtras(root); pressed(root); };
  HRN.bindJob = bindJob;
  /* The rows of the search list save and hide jobs too (app.js, 2 Dec 2026). My jobs and the hidden list are kept in memory here, so the rows
     ask these functions and never write the two keys themselves: a second copy would erase the first. The open job's buttons follow. */
  var syncJob = function (s) {
    var sb = document.getElementById('save'), ab = document.getElementById('applied'), hb = document.getElementById('hide'), r = jobs[s];
    if (!sb || sb.getAttribute('data-slug') !== s) return;
    sb.textContent = r ? 'Saved ✓' : 'Save job'; sb.setAttribute('aria-pressed', r ? 'true' : 'false');
    if (ab) { var d = r && r.st !== 'saved'; ab.textContent = d ? 'Applied ✓' : 'Mark as applied'; ab.setAttribute('aria-pressed', d ? 'true' : 'false'); }
    if (hb) hb.textContent = hidden[s] ? 'Hidden from your searches · undo' : 'Not interested';
  };
  // kept: the record holds more than "saved" (a status, a note, a follow-up day), so a click on a row must not remove it
  HRN.jobState = function (s) { var r = jobs[s]; return { saved: !!r, kept: !!(r && (r.st !== 'saved' || r.note || r.fu || r.pn)), hidden: !!hidden[s] }; };
  document.addEventListener('hrn:jobs', function () { var sb = document.getElementById('save'); if (sb) syncJob(sb.getAttribute('data-slug')); });
  HRN.saveJob = function (j) {
    if (movedOn(j.s) || HRN.jobState(j.s).kept) return;
    if (jobs[j.s]) delete jobs[j.s]; else jobs[j.s] = { t: j.t, c: j.c, l: j.l, st: 'saved', at: Date.now(), note: '' };
    store(); syncJob(j.s);
  };
  HRN.hideJob = function (s) { if (movedOn(s)) return; if (hidden[s]) delete hidden[s]; else hidden[s] = 1; hiddenKeep.save(); syncJob(s); };
  bindJob(document);
  near();

  /* ---------- "Did you apply?" (27 Nov 2026, the owner after Jobright). Apply opens the employer's site in a new tab; the press is kept in this
     tab's sessionStorage (hrn_apply_ask: slug, title, company, time). When the visitor comes back to this tab within 2 hours, a small card in
     the corner asks once: "Yes, I applied" marks it Applied in My jobs with today's date and offers a reminder to follow up in 7 days (a day
     kept in My jobs: the row shows it and the header's My jobs gets a dot when it comes) and the follow-up email writer; "Not yet" keeps it
     as Saved; "Don't ask again" (hrn_apply_never) stops the question. A job is asked about once (hrn_apply_asked). Nothing without a press,
     so a crawler never sees it; the card floats over the page, so nothing moves; Esc and the close button shut it. ---------- */
  (function () {
    var KEY = 'hrn_apply_ask';
    var ss = function (v) {
      try {
        if (v === undefined) return JSON.parse(sessionStorage.getItem(KEY) || 'null');
        if (v === null) sessionStorage.removeItem(KEY); else sessionStorage.setItem(KEY, JSON.stringify(v));
      } catch (e) {}
      return null;
    };
    document.addEventListener('click', function (ev) {
      var a = ev.target.closest && ev.target.closest('a#apply, .jstick a.go, .mbar a');
      if (!a || ev.button) return;
      var scope = a.closest('.pane') || document, save = scope.querySelector('#save');
      if (!save) return;
      var s = save.getAttribute('data-slug'), rec = jobs[s];
      if (get('hrn_apply_never', 0) || get('hrn_apply_asked', {})[s] || (rec && rec.st !== 'saved')) return;
      ss({ s: s, t: save.getAttribute('data-title'), c: save.getAttribute('data-company'), l: scope.querySelector('.jhead .ava.has') ? 1 : 0, at: Date.now(), gone: 0 });
    }, true);
    var away = function () { var me = ss(); if (me && !me.gone) { me.gone = 1; ss(me); } };
    var labels = function (slug) {             // the job page's own buttons say what My jobs now holds
      var sb = document.getElementById('save'), ab = document.getElementById('applied'), r = jobs[slug];
      if (!sb || sb.getAttribute('data-slug') !== slug) return;
      sb.textContent = r ? 'Saved ✓' : 'Save job'; sb.setAttribute('aria-pressed', r ? 'true' : 'false');
      if (ab) { var d = r && r.st !== 'saved'; ab.textContent = d ? 'Applied ✓' : 'Mark as applied'; ab.setAttribute('aria-pressed', d ? 'true' : 'false'); }
    };
    var show = function (me) {
      var old = document.querySelector('.applyask'); if (old) old.remove();
      var was = document.activeElement, box = document.createElement('div');
      box.className = 'applyask'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'false'); box.setAttribute('aria-labelledby', 'aa-h');
      box.innerHTML = '<button class="aa-x" type="button" aria-label="Close" data-aa="x">×</button>' +
        '<p class="aa-h" id="aa-h">Did you apply to <b>' + esc(me.t) + '</b> at ' + esc(me.c) + '?</p>' +
        '<p class="aa-act"><button class="btn primary sm" type="button" data-aa="yes">Yes, I applied</button><button class="btn ghost sm" type="button" data-aa="no">Not yet</button>' +
        '<button class="linkbtn" type="button" data-aa="never">Don’t ask again</button></p>';
      document.body.appendChild(box);
      var key = function (ev) { if (ev.key === 'Escape') close(); };
      var close = function () {
        box.remove(); document.removeEventListener('keydown', key);
        if (was && was.focus && document.body.contains(was)) try { was.focus({ preventScroll: true }); } catch (e) {}
      };
      document.addEventListener('keydown', key);
      // the card itself takes the focus, not "Yes, I applied": an Enter meant for the page marked a job as applied (23 Dec 2026); somebody
      // who is typing keeps the field
      box.tabIndex = -1;
      if (!was || !/^(INPUT|TEXTAREA|SELECT)$/.test(was.tagName)) try { box.focus({ preventScroll: true }); } catch (e) {}
      box.addEventListener('click', function (ev) {
        var b = ev.target.closest && ev.target.closest('[data-aa]'); if (!b) return;
        news();
        var what = b.getAttribute('data-aa'), rec = jobs[me.s], now = Date.now();
        if (what === 'x') { close(); return; }
        if (what === 'never') { set('hrn_apply_never', { at: Date.now() }); close(); return; }
        if (what === 'no') {
          if (!rec) jobs[me.s] = { t: me.t, c: me.c, l: me.l, st: 'saved', at: now, note: '' };
          store(); labels(me.s);
          box.querySelector('.aa-h').innerHTML = 'Kept in <a href="' + P + '/my-jobs/">My jobs</a> as saved, so you can come back to it. We will not ask about this job again.';
          box.querySelector('.aa-act').innerHTML = '';
          box.querySelector('.aa-x').focus();
          return;
        }
        if (what === 'yes') {
          jobs[me.s] = sentWith(nowApplied(rec, me, now));
          store(); labels(me.s);
          box.querySelector('.aa-h').innerHTML = 'Saved to <a href="' + P + '/my-jobs/">My jobs</a> as applied, today.';
          box.querySelector('.aa-act').innerHTML = '<button class="btn ghost sm" type="button" data-aa="fu" aria-pressed="false">Remind me to follow up in 7 days</button>' +
            '<a class="aa-l" href="' + P + '/tools/follow-up-email/">Write the follow-up email</a>';
          box.querySelector('[data-aa="fu"]').focus();
          return;
        }
        if (what === 'fu' && rec) {
          var on = b.getAttribute('aria-pressed') !== 'true';
          if (on) rec.fu = now + 7 * 864e5; else delete rec.fu;
          store();
          b.setAttribute('aria-pressed', on ? 'true' : 'false');
          b.textContent = on ? '✓ Reminder in My jobs for ' + new Date(rec.fu).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : 'Remind me to follow up in 7 days';
        }
      });
    };
    var back = function () {
      if (document.visibilityState === 'hidden') { away(); return; }
      var me = ss();
      if (!me || !me.gone) return;              // the tab never left: no employer's page was opened
      // back in the resume builder for the file the employer's form asks for: the question waits for the next page (23 Dec 2026)
      if (document.getElementById('rb-app')) return;
      ss(null); news();
      var asked = get('hrn_apply_asked', {}) || {};
      if (!askApplied(me, Date.now(), get('hrn_apply_never', 0), asked, jobs[me.s])) return;
      asked[me.s] = Date.now();
      var ks = Object.keys(asked); if (ks.length > 300) ks.sort(function (a, b) { return asked[a] - asked[b]; }).slice(0, ks.length - 300).forEach(function (k) { delete asked[k]; });
      set('hrn_apply_asked', asked);
      show(me);
    };
    document.addEventListener('visibilitychange', back);
    window.addEventListener('blur', away);
    window.addEventListener('focus', back);
    window.addEventListener('pageshow', back);
    back();                                     // the employer's page opened in this tab and the visitor came back
  })();

  /* ---------- "jobs near me": the list for the visitor's place. Country from the time zone; nearest city only if the visitor allows location (worked out here, sent nowhere) ---------- */
  function nearMe() {
    var box = document.getElementById('nearme'); if (!box) return;
    var et = box.getAttribute('data-etype') || '', head = document.getElementById('nearme-h'), list = document.getElementById('nearme-list'), more = document.getElementById('nearme-more');
    var btn = document.getElementById('nearme-geo'), note = document.getElementById('nearme-note');
    var num = function (x) { return Number(x).toLocaleString('en-US'); };
    function tileOf(slug) { return document.querySelector('[data-place="' + slug + '"]'); }
    function show(slug, name, how, wider) {
      // the place's jobs and their summary from the server (the list of every job, 22 MB, was downloaded for this until 25 Nov 2026)
      listOf('loc=' + encodeURIComponent(slug) + (et ? '&etype=' + encodeURIComponent(et) : '') + '&np=1&sum=1').then(function (got) {
        var n = got.total, rows = got.rows;
        if (!n && wider) return wider();            // nothing in the country today: the part of the world it is in
        var codes = rows.length ? rows[0][24].slice(0, 1) : [];
        head.innerHTML = (et ? esc(et) + ' jobs in ' : 'Jobs in ') + (tileOf(slug) && tileOf(slug).querySelector('.fl') ? tileOf(slug).querySelector('.fl').outerHTML : flags(codes)) + esc(name) +
          ' <span class="pill">' + num(n) + '</span>';
        list.innerHTML = rows.slice(0, 20).map(function (j) { return card(j, 0, null, false, true); }).join('') ||
          '<li class="job"><span class="js" style="padding:16px">No ' + (et ? esc(et.toLowerCase()) + ' ' : '') + 'jobs in ' + esc(name) + ' today. The lists below cover other places and work from home.</span></li>';
        more.innerHTML = n > 20 ? '<a href="' + P + '/jobs/?loc=' + slug + (et ? '&etype=' + encodeURIComponent(et) : '') + '">All ' + num(n) + ' in ' + esc(name) + '</a>' : '';
        // a short summary of the place (plan item 1.13, 20 Nov 2026: the page gave only a count and twenty jobs): counted by the server
        // over the same jobs as the list
        var sum = document.getElementById('nearme-sum');
        if (!sum) { sum = document.createElement('p'); sum.id = 'nearme-sum'; sum.className = 'note'; head.parentNode.insertBefore(sum, head.nextSibling); }
        sum.innerHTML = summary(got.sum, n); sum.hidden = !sum.innerHTML;
        if (how && note) note.textContent = how;
        box.hidden = false; decorate(list);
      }).catch(function () {});
    }
    function summary(S, n) {
      if (!S || n < 10) return '';
      var top = (S.top || []).filter(function (c) { return c[1] >= 2; });
      var pc = function (k) { return Math.round(100 * k / n) + '%'; };
      var parts = [S.remote ? num(S.remote) + ' can be done from home (' + pc(S.remote) + ')' : '', S.pay ? num(S.pay) + ' state the pay (' + pc(S.pay) + ')' : '', S.fresh ? num(S.fresh) + ' posted in the last 7 days' : '',
              top.length ? 'most from ' + top.map(function (c) { return esc(c[0]) + ' (' + num(c[1]) + ')'; }).join(', ') : ''].filter(Boolean);     // a nought says nothing
      return parts.length ? parts.join(' · ') + '.' : '';
    }
    function km(a, b, c, d) {
      var r = Math.PI / 180, x = Math.sin((c - a) * r / 2), y = Math.sin((d - b) * r / 2), h = x * x + Math.cos(a * r) * Math.cos(c * r) * y * y;
      return 12742 * Math.asin(Math.sqrt(h));
    }
    function byZone() {
      fetch(P + '/data/geo.json').then(function (r) { return r.json(); }).then(function (G) {
        var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
        var code = get('hrn_place', '') || G.tz[tz] || '', c = G.c[code];
        if (c && c[1]) return show(c[1], c[0], '', function () {
          var reg = G.r[c[4]];
          if (reg) show(c[4], reg[0], 'Nothing in ' + c[0] + ' today, so this is the list for ' + reg[0] + '.'); else show(c[1], c[0]);
        });
        var key = (c && c[4]) || (/^Europe\//.test(tz) ? 'europe' : /^(Asia|Australia|Pacific|Indian)\//.test(tz) ? 'asia-pacific' : /^Africa\//.test(tz) ? 'africa' : /^America\//.test(tz) ? 'latin-america' : '');
        if (key && G.r[key]) show(key, G.r[key][0]);
      }).catch(function () {});
    }
    byZone();
    document.addEventListener('change', function (ev) { if (ev.target.id === 'near-sel' && ev.target.value) setTimeout(byZone, 0); });
    if (btn && navigator.geolocation) {
      btn.hidden = false;
      btn.addEventListener('click', function () {
        btn.disabled = true; btn.textContent = 'Asking your browser…';
        navigator.geolocation.getCurrentPosition(function (pos) {
          var best = null;
          Array.prototype.forEach.call(document.querySelectorAll('[data-ll]'), function (a) {
            var ll = a.getAttribute('data-ll').split(','), d = km(pos.coords.latitude, pos.coords.longitude, Number(ll[0]), Number(ll[1]));
            if (!best || d < best.d) best = { d: d, slug: a.getAttribute('data-place'), name: a.getAttribute('data-name') };
          });
          btn.disabled = false; btn.textContent = 'Use my location for the nearest city';
          if (best && best.d <= 150) show(best.slug, best.name, 'Nearest list: ' + best.name + ', about ' + Math.round(best.d) + ' km from you. Your location stayed on this device.');
          else if (note) note.textContent = 'No city list within 150 km of you yet, so the country list is shown. Your location stayed on this device.';
        }, function () { btn.disabled = false; btn.textContent = 'Use my location for the nearest city'; if (note) note.textContent = 'Location was not shared. The country is taken from your device’s time zone.'; },
        { maximumAge: 600000, timeout: 10000 });
      });
    }
  }
  nearMe();

  /* ---------- lists: saved / applied / viewed marks, faster navigation ---------- */
  decorate(document);
  setInterval(function () { freshen(); }, 60000);           // "20 min" becomes "21 min" while the page stays open
  /* instant navigation: the browser prepares a page while the pointer rests on its link (Chrome and Edge);
     other browsers fall back to fetching the job page on hover */
  var specOk = window.HTMLScriptElement && HTMLScriptElement.supports && HTMLScriptElement.supports('speculationrules');
  if (specOk) {
    var no = function (p) { return { not: { href_matches: P + p } }; };
    var spec = document.createElement('script'); spec.type = 'speculationrules';
    spec.textContent = JSON.stringify({
      prerender: [{ where: { and: [{ href_matches: P + '/*' }, no('/jobs/'), no('/for-you/'), no('/*.json'), no('/*.xml'), no('/*.csv'), no('/*.svg'), no('/*.txt'),
        { not: { selector_matches: '[target=_blank],[download],[rel~=nofollow]' } }] }, eagerness: 'moderate' }],
      prefetch: [{ where: { or: [{ href_matches: P + '/jobs/' }, { href_matches: P + '/for-you/' }] }, eagerness: 'moderate' }]
    });
    document.head.appendChild(spec);
  }
  // The worker is registered under the build's version, so a new build is a new address. Under the bare /sw.js the CDN kept the
  // copy of 14 Nov 2026 for 30 days (the address ends in .js) and no browser ever received a newer worker.
  var swVer = ((document.querySelector('script[src*="/site.js?v="]') || {}).src || '').match(/[?&]v=([a-f0-9]+)/);
  // Registered once the page has loaded (26 Nov 2026): installing it fetches the offline page and My jobs to keep, about 40 KB, which
  // came in while a phone was still loading the page's own fonts and scripts.
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    var swReg = function () { navigator.serviceWorker.register(P + '/sw.js' + (swVer ? '?v=' + swVer[1] : '')).catch(function () {}); };
    if (document.readyState === 'complete') swReg(); else window.addEventListener('load', swReg);
  }
  var warmed = {};
  if (!specOk) document.addEventListener('mouseover', function (ev) {
    var a = ev.target.closest && ev.target.closest('.job > a');
    if (!a || warmed[a.href] || !a.href || a.href.indexOf('/job/') < 0) return;
    warmed[a.href] = 1;
    var l = document.createElement('link'); l.rel = 'prefetch'; l.href = a.href; document.head.appendChild(l);
  });

  /* ---------- home: pick up where you left off ---------- */
  var recent = $('home-recent');
  if (recent) {
    var seenList = get('hrn_seen', []).slice(0, 3), lastSearch = get('hrn_searches', [])[0];
    if (seenList.length || lastSearch) {
      var html = seenList.map(function (j) {
        return '<li class="job"><a href="' + P + '/job/' + encodeURIComponent(j.s) + '/">' + avatar(j.c, j.l ? slugOf(j.c) : '', false) + '<span><span class="jt">' + esc(j.t) + '</span><span class="js">' + esc(j.c) + ' · viewed recently</span></span></a></li>';
      }).join('');
      if (lastSearch) html += '<li class="job"><a href="' + P + '/jobs/?' + esc(lastSearch.qs) + '"><span class="ava" aria-hidden="true">' + fieldIcon('search') + '</span><span><span class="jt">' + esc(lastSearch.label) + '</span><span class="js">Your saved search</span></span></a></li>';
      $('home-recent-list').innerHTML = html; recent.hidden = false;
    }
  }

  /* ---------- For you: six plain questions; every open job is checked against the answers ---------- */
  var fy = $('fy-root');
  if (fy) {
    // the answers stay in this browser; an older profile (one category, a level name, "remote only") is carried over
    if (!profile.skills) profile.skills = [];
    if (!profile.cats) profile.cats = profile.cat ? [profile.cat] : [];
    if (!profile.roles) profile.roles = [];
    // exact job titles, picked by typing: the same patterns the role pages use
    var roleRx = {};
    try { JSON.parse(($('fy-role-data') || {}).textContent || '[]').forEach(function (r) { try { roleRx[r[0]] = new RegExp(r[1], 'i'); } catch (e) {} }); } catch (e) {}
    var roleHit = function (title, roles) { for (var i = 0; i < roles.length; i++) if (roleRx[roles[i]] && roleRx[roles[i]].test(title)) return roles[i]; return ''; };
    if (profile.exp == null) profile.exp = { Intern: '0', Junior: '0', Senior: '2', Lead: '3' }[profile.lvl] || '';
    if (profile.where == null) profile.where = profile.remote ? 'remote' : '';
    if (profile.pay == null) profile.pay = profile.sal > 1 ? profile.sal : 0;
    if (profile.etype == null) profile.etype = '';
    if (!Array.isArray(profile.shift)) profile.shift = [];
    var chips = Array.prototype.slice.call(fy.querySelectorAll('#fy-skills .chipbtn'));
    var place = $('fy-place'), payIn = $('fy-pay-in'), noPay = $('fy-nopay'), list = $('fy-list'), count = $('fy-count'), more = $('fy-more'), jump = $('fy-jump');
    var payNote = $('fy-pay-note'), gap = $('fy-gap'), scanned = [];
    // the skills of the primary saved resume (My jobs) count as answers to question 6 too: said under the question, with where to change it
    (function () {
      var pri = cvPrimary(), box = $('fy-skills');
      if (!pri || !(pri.skills || []).length || !box) return;
      var n = document.createElement('p'); n.className = 'ask-h fy-cv';
      n.innerHTML = 'Also counted: the ' + pri.skills.length + ' skills of your saved resume “' + esc(pri.name || 'Resume') + '” (' + esc(pri.skills.slice(0, 6).join(', ')) + (pri.skills.length > 6 ? ' and more' : '') + '). <a href="' + P + '/my-jobs/#resumes">Your resumes</a>';
      box.insertBefore(n, box.firstChild);
    })();
    var shown = 30, found = [], nFull = 0, extra = new Map(), why = new Map(), asked = 0, fromLink = false;
    // The personal radar (plan item 14, 20 Nov 2026): the day of the last visit is kept here, and on the next visit the jobs that fit
    // and were posted after it are counted in the heading and marked in the list. Nothing is sent anywhere.
    var td0 = new Date(), today8 = td0.getFullYear() * 10000 + (td0.getMonth() + 1) * 100 + td0.getDate(), seen0 = Number(get('hrn_fy_seen', 0)) || 0, fresh = {};
    var dayOf = function (n) { return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][Math.floor(n / 100) % 100 - 1] + ' ' + (n % 100); };
    // answers that arrived in a link are shown, and kept only once the visitor changes something
    try {
      if (location.hash.indexOf('#a=') === 0) {
        var got = JSON.parse(decodeURIComponent(escape(atob(location.hash.slice(3)))));
        profile = { skills: got.s || [], cats: got.c || [], exp: got.e == null ? '' : String(got.e), where: got.w || '', whereSet: !!got.w, place: got.p || '', placeSet: true, etype: ['Full-time', 'Part-time', 'Contract', 'Internship'].indexOf(got.t) >= 0 ? got.t : '', shift: ['day', 'evening', 'night', 'weekend'].filter(function (k) { return (got.h || []).indexOf(k) >= 0; }), pay: got.y || 0, paySet: !!got.y, nopay: !!got.n };
        fromLink = true;
      }
    } catch (e) {}
    var DROP = { work: 'Any kind of work', exp: 'Any experience', where: 'Home or office, any country', country: 'Any country', etype: 'Any job type', shift: 'Any shift', pay: 'Any pay', skills: 'Without the skills' };
    var nf = function (x) { return Number(x).toLocaleString('en-US'); };
    var kfmt = function (v) { return '$' + (v >= 1000 ? Math.round(v / 1000) + 'K' : v); };
    var jobsWord = function (k) { return nf(k) + (k === 1 ? ' job' : ' jobs'); };
    var catName = {};
    Array.prototype.forEach.call(fy.querySelectorAll('#fy-work .opt'), function (b) { catName[b.getAttribute('data-v')] = b.querySelector('b').textContent; });
    var press = function (boxId, test) { Array.prototype.forEach.call(fy.querySelectorAll('#' + boxId + ' .opt'), function (b) { b.setAttribute('aria-pressed', test(b.getAttribute('data-v')) ? 'true' : 'false'); }); };
    var paint = function () {
      chips.forEach(function (c) { c.setAttribute('aria-pressed', profile.skills.indexOf(c.getAttribute('data-skill')) >= 0 ? 'true' : 'false'); });
      press('fy-work', function (v) { return profile.cats.indexOf(v) >= 0; });
      press('fy-exp', function (v) { return String(profile.exp) === v && v !== ''; });
      press('fy-where', function (v) { return (profile.where || '') === v && (v !== '' || profile.whereSet); });
      press('fy-etype', function (v) { return profile.etype === v; });
      press('fy-shift', function (v) { return (profile.shift || []).indexOf(v) >= 0; });
      press('fy-pay', function (v) { return Number(v) === (profile.pay || 0) && (Number(v) > 0 || profile.paySet); });
      place.value = profile.place || '';
      noPay.checked = !!profile.nopay;
      if (document.activeElement !== payIn) payIn.value = profile.pay && !fy.querySelector('#fy-pay .opt[data-v="' + profile.pay + '"]') ? profile.pay : '';
    };
    // the answers in the shape the checks need; `skip` leaves one question out (used for "what if I drop this answer"). The rules are
    // fitAnswers() and fitOf() at the top of this file, the same for every card, the job page and Swipe; the country comes from the menu here.
    var placeOf = function () {
      var o = place.options[place.selectedIndex];
      return o ? { s: o.getAttribute('data-s') || '', r: o.getAttribute('data-r') || '', n: o.value ? o.textContent.replace(/[\uD83C][\uDDE6-\uDDFF]/g, '').trim() : '' } : null;
    };
    var answers = function (skip) {
      var pri = cvPrimary();
      return fitAnswers(profile, { skip: skip, place: profile.placeGuess && !profile.whereSet ? null : placeOf(), rx: roleRx, names: catName, extra: pri ? pri.skills : [] });
    };
    // one job against the answers: null when it contradicts one (the list leaves it out), otherwise ticks, question marks and the reasons to show
    var judge = function (j, A) {
      if (mute.c[j[2]] || hidden[j[0]]) return null;
      if (mute.w.length) { var low = j[1].toLowerCase(); for (var w = 0; w < mute.w.length; w++) if (low.indexOf(mute.w[w]) >= 0) return null; }
      var f = fitOf(j, A);
      return f.no ? null : f;
    };
    var render = function () {
      var html = '', rows = found.slice(0, shown);
      rows.forEach(function (j, i) {
        var w = why.get(j[0]);
        if (asked && i === nFull && nFull > 0) html += '<li class="fy-div">Fit in part: at least one answer could not be checked</li>';
        var line = w ? '<p class="why"><b>' + w.ok + ' of ' + asked + '</b>' + w.bits.map(function (b) { return '<span class="' + (b[0] ? 'y' : 'q') + '">' + esc(b[1]) + '</span>'; }).join('') + '</p>' : '';
        if (fresh[j[0]]) line = line ? line.replace('<p class="why">', '<p class="why"><span class="y nw">New since your last visit</span>') : '<p class="why"><span class="y nw">New since your last visit</span></p>';
        html += card(j, extra.get(j[0]) || 0, '', 1).replace(/<\/li>$/, line + '</li>');      // For you writes its own fit line
      });
      list.innerHTML = html; more.hidden = found.length <= shown; decorate(list);
    };
    var roleBox = $('fy-roles'), roleIn = $('fy-role'), skillIn = $('fy-skill-q');
    var drawRoles = function () {
      if (!roleBox) return;
      roleBox.innerHTML = (profile.roles || []).map(function (r, i) { return '<button class="chipbtn" type="button" aria-pressed="true" data-role-i="' + i + '">' + esc(r) + ' <span aria-hidden="true">×</span></button>'; }).join('');
    };
    if (roleIn) roleIn.addEventListener('change', function () {
      var v = roleIn.value.trim(), name = Object.keys(roleRx).filter(function (k) { return k.toLowerCase() === v.toLowerCase(); })[0];
      if (name && profile.roles.indexOf(name) < 0) { profile.roles.push(name); drawRoles(); run(); }
      roleIn.value = '';
    });
    if (roleBox) roleBox.addEventListener('click', function (ev) {
      var b = ev.target.closest && ev.target.closest('[data-role-i]');
      if (!b) return;
      profile.roles.splice(Number(b.getAttribute('data-role-i')), 1); drawRoles(); run();
    });
    if (skillIn) skillIn.addEventListener('change', function () {
      var v = skillIn.value.trim().toLowerCase(), c = chips.filter(function (x) { return x.getAttribute('data-skill').toLowerCase() === v; })[0];
      if (c) { var s = c.getAttribute('data-skill'); if (profile.skills.indexOf(s) < 0) profile.skills.push(s); chips.forEach(function (x) { x.setAttribute('aria-pressed', profile.skills.indexOf(x.getAttribute('data-skill')) >= 0 ? 'true' : 'false'); }); run(); }
      skillIn.value = '';
    });
    var bigOk = false;                    // the visitor asked to score every job (a phone waits for this; see heavyOk)
    count.addEventListener('click', function (ev) { if (ev.target && ev.target.id === 'fy-all') { bigOk = true; run(); } });
    var run = function () {
      if (!profile.roles) profile.roles = [];
      drawRoles();
      paint();
      // what other pages need to read the answers the same way: the country's place slug, region and name, the names of the kinds of work, the
      // patterns of the job titles (fitAnswers)
      var o0 = placeOf(); profile.pl = o0 && o0.n ? [o0.s, o0.r, o0.n] : null;
      profile.catN = {}; profile.cats.forEach(function (c) { if (catName[c]) profile.catN[c] = catName[c]; });
      profile.rolePat = {}; profile.roles.forEach(function (r) { if (roleRx[r]) profile.rolePat[r] = roleRx[r].source; });
      if (!fromLink) set('hrn_profile', profile);
      var A = answers(); asked = A.n;
      if (!asked) {
        payNote.textContent = ''; gap.hidden = true; gap.innerHTML = ''; why = new Map(); nFull = 0;
        count.innerHTML = '<p class="fy-n">Answer any question and the jobs that fit are listed here.</p><p class="note">Until then, these are the newest postings.</p>';
        if (jump) jump.hidden = true;
        loadHead().then(function (h) { if (asked) return; extra = new Map(); found = collapse(h.rows.filter(function (j) { return !mute.c[j[2]] && !hidden[j[0]]; }), extra).slice(0, 30); shown = 30; render(); }).catch(function () {});
        return;
      }
      if (!bigOk && !heavyOk()) {
        // a phone: scoring every job against every answer needs the list of every job (22 MB), so it waits for a tap; meanwhile the
        // server lists the newest jobs in the visitor's fields, place, job type and pay (fitQuery), and each is held against every answer here:
        // until 24 Dec 2026 this list showed jobs of other countries and levels, and jobs without a pay to a visitor who hides them
        why = new Map(); nFull = 0; gap.hidden = true;
        var later = 'To score every open job against all your answers, this page downloads the whole list (about 22 MB), so on a phone it waits for you. <button class="btn sm" type="button" id="fy-all">Check every open job</button></p>';
        count.innerHTML = '<p class="fy-n">Your answers are saved.</p><p class="note">Below: the newest jobs that fit them. ' + later;
        var fq = fitQuery(profile) || 'np=1', fits = [], turn = run.turn = (run.turn || 0) + 1;
        var take = function (g) {
          g.rows.forEach(function (j) { if (why.has(j[0])) return; var w = judge(j, A); if (w) { why.set(j[0], w); fits.push(j); } });
          return g;
        };
        listOf(A.slug ? fq + '&loc=' + encodeURIComponent(A.slug) : fq).then(take).then(function () {
          return A.slug && A.where !== 'office' && fits.length < 10 ? listOf(fq).then(take) : null;          // few in the country itself: the remote jobs open to any country too
        }).then(function () {
          if (bigOk || !asked || turn !== run.turn) return;
          var whole = function (j) { return why.get(j[0]).ok === asked ? 1 : 0; };
          fits.sort(function (a, b) { return whole(b) - whole(a) || b[16] - a[16]; });
          nFull = fits.filter(whole).length;
          extra = new Map(); found = fits; shown = 30; render();
          if (!fits.length) count.innerHTML = '<p class="fy-n">Your answers are saved.</p><p class="note">None of the newest jobs in your fields fits all your answers. ' + later;
        }).catch(function () {});
        return;
      }
      count.innerHTML = '<p class="fy-n">Checking every open job…</p>';
      load().then(function (all) {
        if (answers().n !== asked) return;
        why = new Map();
        var rows = all.filter(function (j) { var w = judge(j, A); if (!w) return false; why.set(j[0], w); return true; });
        rows.sort(function (a, b) { return why.get(b[0]).s - why.get(a[0]).s || (A.pay ? b[13] - a[13] : 0) || b[16] - a[16]; });
        extra = new Map(); found = collapse(rows, extra); shown = 30;
        nFull = 0; found.forEach(function (j) { if (why.get(j[0]).ok === asked) nFull++; });
        // one employer with many similar roles must not fill the first screen: two rows per company, then the next two, and so on
        var spread = function (group) {
          var out = [], rest = group;
          while (rest.length) {
            var seen = {}, later = [];
            rest.forEach(function (j) { seen[j[2]] = (seen[j[2]] || 0) + 1; if (seen[j[2]] <= 2) out.push(j); else later.push(j); });
            rest = later;
          }
          return out;
        };
        found = spread(found.slice(0, nFull)).concat(spread(found.slice(nFull)));
        var part = found.length - nFull, qs = asked === 1 ? 'your answer' : (asked === 2 ? 'both' : 'all ' + asked) + ' of your answers';
        var head = nFull ? '<b class="hl">' + nf(nFull) + '</b> ' + (nFull === 1 ? 'job fits ' : 'jobs fit ') + qs : 'No open job fits ' + qs;
        var mark = ' A tick is an answer the job agrees with; a question mark is something the posting does not say.';
        var sub = part && nFull ? nf(part) + ' more ' + (part === 1 ? 'fits' : 'fit') + ' in part and ' + (part === 1 ? 'comes' : 'come') + ' after them.' + mark
          : part ? jobsWord(part) + (part === 1 ? ' fits' : ' fit') + ' in part and ' + (part === 1 ? 'is' : 'are') + ' listed below.' + mark
          : nFull ? 'A tick is an answer the job agrees with.' : 'Try one of the changes below, or clear an answer.';
        // which single answer, if dropped, opens the most jobs: shown when the full matches are few
        var tips = '';
        if (nFull < 10 && asked > 1) {
          var opts = [];
          ['work', 'exp', 'country', 'where', 'etype', 'shift', 'pay', 'skills'].forEach(function (q) {
            var B = answers(q); if (q === 'country' ? !(A.slug && A.where) : B.n === asked) return;
            var c = 0; all.forEach(function (j) { var w = judge(j, B); if (w && w.ok === B.n) c++; });
            if (c > nFull) opts.push([q, c]);
          });
          opts.sort(function (a, b) { return b[1] - a[1]; });
          if (opts.length) tips = '<p class="flabel">Change one answer and more jobs fit</p><p class="fy-tips">' + opts.slice(0, 3).map(function (o) { return '<button class="chipbtn" type="button" data-drop="' + o[0] + '">' + DROP[o[0]] + ': ' + jobsWord(o[1]) + '</button>'; }).join('') + '</p>';
        }
        var full = profile.cats.length <= 1 && !profile.skills.length ? '<a href="' + P + '/jobs/?' + [profile.cats[0] ? 'cat=' + profile.cats[0] : '', profile.where === 'remote' ? 'remote' : profile.where === 'hybrid' ? 'hybrid=1' : '', A.slug ? 'loc=' + A.slug : '', A.etype ? 'etype=' + A.etype : '', A.shift.length === 1 ? 'shift=' + A.shift[0] : '', A.pay ? 'sal=' + A.pay + (A.nopay ? '' : '&nosal') : ''].filter(Boolean).join('&') + '">Open the same in the full search</a>' : '';
        fresh = {}; var nNew = 0;
        if (seen0 && seen0 < today8 && !fromLink) found.slice(0, nFull).forEach(function (j) { if ((j[16] || 0) > seen0) { fresh[j[0]] = 1; nNew++; } });
        if (nNew) head += ' · <b>' + nf(nNew) + ' new</b> since your last visit on ' + dayOf(seen0);
        if (!fromLink && asked) set('hrn_fy_seen', today8);
        count.innerHTML = '<p class="fy-n">' + head + '</p>' + (sub ? '<p class="note">' + sub + '</p>' : '') + tips + (full ? '<p class="note">' + full + '</p>' : '');
        if (jump) { jump.hidden = false; jump.textContent = (nFull ? jobsWord(nFull) + ' fit' : jobsWord(found.length) + ' fit in part') + ' · show the list'; }
        render();
        // question 5: what the jobs that fit the other answers pay, so the figure asked for can be a realistic one
        var hi = []; var B5 = answers('pay'), fitOther = 0;
        all.forEach(function (j) { var w = judge(j, B5); if (w && w.ok === B5.n) { fitOther++; if (j[13]) hi.push(j[13]); } });
        hi.sort(function (a, b) { return a - b; });
        payNote.textContent = hi.length >= 15 ? 'Of the ' + jobsWord(fitOther) + ' that fit your other answers, ' + nf(hi.length) + ' state pay in US dollars. Half of those go up to ' + kfmt(hi[Math.floor(hi.length / 2)]) + ' or more.' : '';
        // question 6: which single skill would add the most jobs you do not match yet
        var gain = {};
        if (profile.skills.length) all.forEach(function (j) {
          var w = why.get(j[0]); if (!w || w.ok === asked) return;
          j[7].forEach(function (t) { if (!A.set[t]) gain[t] = (gain[t] || 0) + 1; });
        });
        var best = Object.keys(gain).sort(function (a, b) { return gain[b] - gain[a]; }).slice(0, 5);
        gap.hidden = !best.length;
        gap.innerHTML = best.length ? '<p class="flabel">Skills asked for most by the jobs that fit you only in part</p><div class="skillbar">' + best.map(function (t) {
          return '<button class="chipbtn gapbtn" type="button" data-add="' + esc(t) + '">+ ' + esc(t) + ' · ' + nf(gain[t]) + '</button>';
        }).join('') + '</div>' : '';
      }).catch(function () { count.innerHTML = '<p class="fy-n">Could not load the jobs. Please reload the page.</p>'; });
    };
    var fyNote = $('fy-note'), tell = function (msg) { if (fyNote) { fyNote.textContent = msg; fyNote.hidden = !msg; } };
    if (fromLink) tell('These answers came from a link. They replace your own only if you change something here.');
    fy.addEventListener('click', function (ev) {
      var t = ev.target, opt = t.closest && t.closest('.opt'), c = t.closest && t.closest('#fy-skills .chipbtn');
      if (t.id !== 'fy-share' && t.id !== 'fy-pic' && t.id !== 'fy-alert' && t.id !== 'fy-more') fromLink = false;
      if (t.id === 'fy-share') {
        var o = { c: profile.cats, e: profile.exp, w: profile.where, p: profile.place, t: profile.etype || '', h: profile.shift || [], y: profile.pay, n: profile.nopay ? 1 : 0, s: profile.skills };
        var url = location.origin + P + '/for-you/#a=' + btoa(unescape(encodeURIComponent(JSON.stringify(o))));
        var ok = function () { tell('Link copied. Whoever opens it sees today’s jobs for the same answers: a friend, a recruiter, or you on another device.'); };
        if (navigator.clipboard) navigator.clipboard.writeText(url).then(ok, function () { tell(url); }); else tell(url);
        return;
      }
      if (t.id === 'fy-pic') {
        if (!asked || !found.length) { tell('Answer a question first: the picture is drawn from your result.'); return; }
        var cv = document.createElement('canvas'); cv.width = 1200; cv.height = 630;
        var g = cv.getContext('2d'), full = found.slice(0, nFull || found.length), paid = full.filter(function (j) { return j[13]; }).map(function (j) { return j[13]; }).sort(function (a, b) { return a - b; });
        var cos = {}; full.forEach(function (j) { cos[j[2]] = (cos[j[2]] || 0) + 1; });
        var top = Object.keys(cos).sort(function (a, b) { return cos[b] - cos[a]; }).slice(0, 3);
        g.fillStyle = '#ffffff'; g.fillRect(0, 0, 1200, 630); g.fillStyle = '#1f9d55'; g.fillRect(0, 0, 1200, 14);
        g.fillStyle = '#121110'; g.font = '600 30px system-ui, sans-serif'; g.fillText('My job market · ' + new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }), 70, 96);
        g.font = '800 150px system-ui, sans-serif'; g.fillText(nf(nFull || found.length), 70, 270);
        g.font = '500 36px system-ui, sans-serif'; g.fillText((nFull ? 'open jobs fit all ' + asked + ' of my answers' : 'open jobs fit my answers in part'), 76, 326);
        g.fillStyle = '#55534c'; g.font = '500 28px system-ui, sans-serif';
        var lines = [profile.cats.length ? 'Work: ' + profile.cats.map(function (c) { return catName[c] || c; }).join(', ') : '', [profile.where === 'remote' ? 'From home' : profile.where === 'hybrid' ? 'Hybrid' : profile.where === 'office' ? 'At an office' : '', profile.etype, (profile.shift || []).join(', ')].filter(Boolean).join(' · '),
          profile.pay ? 'Pay from ' + kfmt(profile.pay) + ' a year' : '', profile.skills.length ? 'Skills: ' + profile.skills.slice(0, 5).join(', ') : ''].filter(Boolean);
        lines.forEach(function (ln, i) { g.fillText(ln.slice(0, 70), 76, 392 + i * 40); });
        g.fillStyle = '#121110'; g.font = '600 28px system-ui, sans-serif';
        if (paid.length >= 5) g.fillText('Half of them pay up to ' + kfmt(paid[Math.floor(paid.length / 2)]) + ' or more', 700, 392);
        if (top.length) g.fillText('Hiring most: ' + top.join(', ').slice(0, 34), 700, 432);
        g.fillStyle = '#1f9d55'; g.fillRect(70, 560, 60, 6); g.fillStyle = '#121110'; g.font = '700 26px system-ui, sans-serif'; g.fillText('Jobs Every Hour', 146, 572);
        g.fillStyle = '#6c6a62'; g.font = '500 22px system-ui, sans-serif'; g.fillText(location.host + P + '/for-you/', 380, 572);
        cv.toBlob(function (blob) { var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'my-job-market.png'; document.body.appendChild(a); a.click(); a.remove(); tell('The picture was saved to your downloads.'); });
        return;
      }
      if (t.id === 'fy-alert') {
        if (!('Notification' in window)) { tell('This browser cannot show notifications.'); return; }
        if (!asked) { tell('Answer a question first, so there is something to watch for.'); return; }
        Notification.requestPermission().then(function (perm) {
          if (perm !== 'granted') { tell('Notifications are switched off for this site in your browser settings.'); return; }
          profile.alert = Date.now(); set('hrn_profile', profile); keepForWorker();
          tell('Done. This browser will tell you when new jobs fit these answers. No email, no account: it works while this site is open in a tab, and in the background where the browser allows it (the site installed as an app).');
          if (navigator.serviceWorker && navigator.serviceWorker.ready) navigator.serviceWorker.ready.then(function (reg) {
            if (reg.periodicSync) reg.periodicSync.register('hrn-fit', { minInterval: 3 * 3600 * 1000 }).catch(function () {});
          });
        });
        return;
      }
      if (opt) {
        var box = opt.parentNode.id, v = opt.getAttribute('data-v'), on = opt.getAttribute('aria-pressed') === 'true';
        if (box === 'fy-work') { var i = profile.cats.indexOf(v); if (i >= 0) profile.cats.splice(i, 1); else profile.cats.push(v); }
        else if (box === 'fy-exp') profile.exp = on ? '' : v;
        else if (box === 'fy-where') { profile.where = on ? '' : v; profile.whereSet = !on; }
        else if (box === 'fy-etype') profile.etype = on ? '' : v;
        else if (box === 'fy-shift') profile.shift = on ? profile.shift.filter(function (x) { return x !== v; }) : ['day', 'evening', 'night', 'weekend'].filter(function (x) { return x === v || profile.shift.indexOf(x) >= 0; });
        else if (box === 'fy-pay') { profile.pay = on ? 0 : Number(v); profile.paySet = !on; }
        run(); return;
      }
      if (c) { var s = c.getAttribute('data-skill'), k = profile.skills.indexOf(s); if (k >= 0) profile.skills.splice(k, 1); else profile.skills.push(s); run(); return; }
      if (t.id === 'fy-more') { shown += 30; render(); return; }
      if (t.getAttribute('data-add')) { var add = t.getAttribute('data-add'); if (profile.skills.indexOf(add) < 0) profile.skills.push(add); run(); return; }
      if (t.getAttribute('data-drop')) {
        var q = t.getAttribute('data-drop');
        if (q === 'work') profile.cats = []; else if (q === 'exp') profile.exp = ''; else if (q === 'country') { profile.place = ''; profile.placeSet = true; profile.placeGuess = false; } else if (q === 'where') { profile.where = ''; profile.whereSet = false; profile.place = ''; profile.placeSet = true; profile.placeGuess = false; }
        else if (q === 'etype') profile.etype = '';
        else if (q === 'shift') profile.shift = [];
        else if (q === 'pay') { profile.pay = 0; profile.paySet = false; profile.nopay = false; } else profile.skills = [];
        run(); return;
      }
      if (t.id === 'fy-clear' || t.id === 'fy-example') {
        var txt = $('fy-text'), sn = $('fy-scan-note');
        profile = { skills: [], cats: [], roles: [], exp: '', where: '', place: '', etype: '', shift: [], pay: 0, nopay: false };
        if (t.id === 'fy-example') profile = { skills: ['Python', 'SQL'].filter(function (s) { return chips.some(function (c) { return c.getAttribute('data-skill') === s; }); }), cats: ['data-research'], exp: '1', where: 'remote', whereSet: true, place: '', etype: '', shift: [], pay: 100000, paySet: true, nopay: false };
        if (txt) txt.value = ''; if (sn) sn.textContent = '';
        run(); return;
      }
      if (t.id === 'fy-keep') {           // the pasted resume joins the saved ones (My jobs); the first one saved is the primary one
        var kept = cvSave({ name: 'Resume pasted on For you', title: '', text: ($('fy-text') || {}).value || '', skills: scanned });
        t.outerHTML = kept ? '<b>Kept in <a href="' + P + '/my-jobs/#resumes">My jobs</a>.</b>' : '<b>Five resumes are kept in <a href="' + P + '/my-jobs/#resumes">My jobs</a> already: remove one there first.</b>';
        return;
      }
      if (t.id === 'fy-scan') {
        var text = $('fy-text').value, note = $('fy-scan-note');
        if (text.trim().length < 40) { note.textContent = 'Paste a bit more text first.'; return; }
        note.textContent = 'Reading…';
        fetch(P + '/data/skills.json').then(function (r) { return r.json(); }).then(function (pats) {
          var got = [];
          pats.forEach(function (p) { try { if (new RegExp(p[1], 'i').test(text)) got.push(p[0]); } catch (e) {} });
          var known = chips.map(function (c) { return c.getAttribute('data-skill'); });
          got = got.filter(function (s) { return known.indexOf(s) >= 0; });
          got.forEach(function (s) { if (profile.skills.indexOf(s) < 0) profile.skills.push(s); });
          note.textContent = got.length ? 'Found ' + got.length + (got.length === 1 ? ' skill: ' : ' skills: ') + got.join(', ') + '.' : 'No known skills found. Pick them by hand above.';
          if (got.length) { scanned = got; note.insertAdjacentHTML('beforeend', ' <button class="linkbtn" type="button" id="fy-keep">Keep this resume in My jobs</button>'); }
          run();
        }).catch(function () { note.textContent = 'Could not read the skills list. Pick skills by hand above.'; });
      }
    });
    // alerts without an account: the answers are kept where the service worker can read them, and an open tab checks every 20 minutes
    var keepForWorker = function () {
      if (!window.caches) return;
      caches.open('hrn-profile').then(function (c) { return c.put(P + '/__profile', new Response(JSON.stringify({ A: { cats: profile.cats, where: profile.where, etype: profile.etype, shift: profile.shift, pay: profile.pay, exp: profile.exp }, seen: profile.alert || Date.now() }))); }).catch(function () {});
    };
    var watch = function () {
      if (!profile.alert || !('Notification' in window) || Notification.permission !== 'granted') return;
      loadHead().then(function (h) {
        var A = answers(), fresh = h.rows.filter(function (j) { if (!j[23] || j[23] * 60000 <= profile.alert) return false; var w = judge(j, A); return w && w.ok === A.n; });
        if (!fresh.length) return;
        profile.alert = Date.now(); set('hrn_profile', profile); keepForWorker();
        var title = fresh.length + (fresh.length === 1 ? ' new job fits' : ' new jobs fit') + ' your answers', body = fresh[0][1] + ' at ' + fresh[0][2] + (fresh.length > 1 ? ' and ' + (fresh.length - 1) + ' more' : '');
        if (navigator.serviceWorker && navigator.serviceWorker.controller) navigator.serviceWorker.ready.then(function (reg) { reg.showNotification(title, { body: body, tag: 'hrn-fit', data: P + '/for-you/' }); });
        else try { new Notification(title, { body: body }); } catch (e) {}
      }).catch(function () {});
    };
    if (profile.alert) { keepForWorker(); setTimeout(watch, 8000); setInterval(function () { headCache = null; watch(); }, 20 * 60 * 1000); }
    place.addEventListener('change', function () { profile.place = place.value; profile.placeSet = true; profile.placeGuess = false; run(); });
    noPay.addEventListener('change', function () { profile.nopay = noPay.checked; run(); });
    var payTimer;
    payIn.addEventListener('input', function () {
      clearTimeout(payTimer);
      payTimer = setTimeout(function () { var v = Math.round(Number(payIn.value)) || 0; profile.pay = v >= 1000 ? v : 0; profile.paySet = profile.pay > 0; run(); }, 350);
    });
    // on a phone the list is below the form: a bar at the bottom says how many jobs fit and jumps to them
    if (jump && 'IntersectionObserver' in window) new IntersectionObserver(function (en) { jump.classList.toggle('off', en[0].isIntersecting); }, { rootMargin: '0px 0px -30% 0px' }).observe($('fy-out'));
    run();
    // the country is filled in from the browser's time zone the first time; it can be changed or cleared
    if (!profile.placeSet && !profile.place) fetch(P + '/data/geo.json').then(function (r) { return r.json(); }).then(function (G) {
      var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
      var code = get('hrn_place', '') || G.tz[tz] || '';
      if (code && !profile.placeSet && place.querySelector('option[value="' + code + '"]')) {
        place.value = code; var nt = $('fy-place-note');
        if (nt) nt.textContent = 'Set from your device’s time zone. It only counts once you pick how you want to work, and you can change it.';
        profile.place = code; profile.placeGuess = true; set('hrn_profile', profile);
      }
    }).catch(function () {});
  }

  /* ---------- My jobs: the setup steps stay available even when all four are done (23 Dec 2026). ---------- */
  var mjProf = $('mj-prof'), mjCvs = $('mj-cvs');
  if (mjProf && mjCvs) {
    // Everything the visitor kept stays in the tracker, also when its company or a word of its title was hidden from the search later:
    // hiding a company must never take an application out of sight (23 Dec 2026).
    var mjVisible = function (k) { return !!jobs[k]; };
    // A token alone says nothing about whether sync is enabled or whether a change reached the account.
    var syncL = $('mj-sync');
    if (syncL && get('hrn_token', '')) syncL.querySelector('details').outerHTML =
      '<span>Sync is ' + (syncOn() ? 'on' : 'off') + ' for <a href="' + P + '/account/">your account</a>.</span>';
    var EXPN = { '0': 'Starting out', '1': 'A few years', '2': 'Many years', '3': 'I lead people' }, WHERE = { remote: 'From home', hybrid: 'Hybrid', office: 'At an office' };
    var kfmt0 = function (v) { return '$' + Math.round(v / 1000) + 'K'; };
    var dayOf0 = function (ts) { try { return new Date(ts).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); } catch (e) { return ''; } };
    // A saved job changes the checklist, but must leave a half-written resume alone.
    var drawSteps = function () {
      var pri = cvPrimary(), A = fitAnswers(get('hrn_profile', {}) || {}, { extra: pri ? pri.skills : [] });
      // (five answers of the six are enough: the job type and the skills are optional questions)
      var steps = { answers: A.n >= 5, resume: cvList().length > 0 || rbList().length > 0, alert: !!get('hrn_alert_on', null), save: Object.keys(jobs).some(mjVisible) }, done = 0;
      var sec = $('mj-setup');
      if (sec) {
        Array.prototype.forEach.call(sec.querySelectorAll('li[data-step]'), function (li) {
          var k = li.getAttribute('data-step'); li.classList.toggle('done', !!steps[k]); if (steps[k]) done++;
          var tick = li.querySelector('i');
          tick.textContent = steps[k] ? '✓' : '';
          tick.setAttribute('aria-hidden', String(!steps[k]));
          if (k === 'answers') { var s = li.querySelector('small'); if (s) s.textContent = A.n && A.n < 5 ? A.n + ' of 6 answered: finish the rest' : 'Every job then shows how well it fits you'; }
        });
        var n = $('mj-setup-n'); if (n) n.textContent = done + ' of 4 done';
        sec.querySelector('progress').value = done;
      }
    };
    var drawMe = function () {
      var p = get('hrn_profile', null) || {}, cvs = cvList(), pri = cvPrimary(), own = fitAnswers(p), rbs = rbList();
      drawSteps();
      // 2. the profile: the six answers in words, change them on For you, or clear them
      if (!own.n) {
        mjProf.innerHTML = '<p>No answers yet. Six questions, about a minute, and every job here shows how well it fits you: on each card and on the job’s page.</p>' +
          '<p class="mj-act"><a class="btn primary sm" href="' + P + '/for-you/">Answer 6 questions</a></p>';
      } else {
        var cn = p.catN || {}, work = own.cats.map(function (c) { return cn[c] || fitCat(c); }).concat(own.roles);
        var rowsP = [['Work', work.join(', ')], ['Level', own.exp === '' ? '' : EXPN[String(own.exp)] || ''],
          ['Place', own.where || own.slug ? (WHERE[own.where] || 'Home or office') + (own.cname ? ', ' + own.cname : '') : ''],
          ['Type', own.etype], ['Shift', own.shift.map(function (k) { return { day: 'Days', evening: 'Evenings', night: 'Nights', weekend: 'Weekends' }[k] || ''; }).filter(Boolean).join(', ')],
          ['Pay', own.pay ? kfmt0(own.pay) + ' a year or more' + (own.nopay ? ', pay stated' : '') : own.nopay ? 'Jobs that state pay' : ''],
          ['Skills', (p.skills || []).slice(0, 8).join(', ') + ((p.skills || []).length > 8 ? ' and ' + (p.skills.length - 8) + ' more' : '') + (pri && pri.skills && pri.skills.length ? ((p.skills || []).length ? ' · ' : '') + pri.skills.length + ' from your resume' : '')]];
        mjProf.innerHTML = '<dl class="mj-dl">' + rowsP.map(function (r) { return '<div><dt>' + r[0] + '</dt><dd' + (r[1] ? '' : ' class="nd"') + '>' + esc(r[1] || 'Not answered') + '</dd></div>'; }).join('') + '</dl>' +
          '<p class="mj-act"><a class="btn primary sm" href="' + P + '/for-you/">Change my answers</a> <button class="btn ghost sm" type="button" id="mj-prof-clear">Clear my answers</button></p>';
      }
      // 3. the resumes, one list (23 Dec 2026): the builder's first (the same ones as in the account), then the pasted ones; one is
      // primary and its skills count in every match. A builder resume used for matching keeps a copy of its text as 'rb-<id>'.
      var cvById = {}, pasted = cvs.filter(function (r) { return !/^rb-/.test(r.id); });
      cvs.forEach(function (r) { cvById[r.id] = r; });
      var rbRows = rbs.map(function (b) {
        var rec = cvById['rb-' + b.id], isP = !!(rec && pri && pri.id === rec.id);
        return '<li data-rb="' + esc(b.id) + '"><div class="main"><b>' + esc(b.n) + '</b><span class="js">' + (b.title && b.title !== b.n ? 'For ' + esc(b.title) + ' · ' : '') +
          (b.far ? 'kept in your account' : 'made in the builder' + (b.cur ? ', open there now' : '')) + (rec ? ' · ' + (rec.skills || []).length + ' skills found' : '') + '</span></div>' +
          '<div class="ctl">' + (isP ? '<span class="pill ok" title="Its skills count in every match">Primary</span>' : b.far ? '' : '<button class="linkbtn" type="button" data-rb-pri="1" title="Its skills then count in every match">Match jobs to it</button>') +
          '<a class="linkbtn" href="' + rbHref(b) + '">Open</a></div></li>';
      });
      var cvRows = pasted.map(function (r) {
        var isP = pri && pri.id === r.id;
        return '<li data-cv="' + esc(r.id) + '"><div class="main"><b>' + esc(r.name || 'Resume') + '</b><span class="js">' + (r.title ? 'For ' + esc(r.title) + ' · ' : '') + 'pasted here · ' + (r.skills || []).length + ' skills found · saved ' + esc(dayOf0(r.at)) + '</span></div>' +
          '<div class="ctl">' + (isP ? '<span class="pill ok" title="Its skills count in every match">Primary</span>' : '<button class="linkbtn" type="button" data-cv-pri="1">Make primary</button>') +
          '<button class="unsave" type="button" data-cv-del="1">Remove</button></div></li>';
      });
      var html = rbRows.length + cvRows.length ? '<ul class="cvl">' + rbRows.concat(cvRows).join('') + '</ul>' +
          (rbRows.length ? '<p class="note">The builder’s resumes are the same ones you see in the <a href="' + P + '/resume/">builder</a>' + (get('hrn_token', '') ? ' and in <a href="' + P + '/account/#resumes">your account</a>' : '') + '; rename, copy or delete them there.</p>' : '') +
          '<p class="note">' + (rbRows.length ? '' : '<a href="' + P + '/resume/">Make one in the builder</a> · ') + '<a href="' + P + '/tools/resume-match/">Resume match checker</a></p>' :
        '<p class="note">No resume yet. <a href="' + P + '/resume/">Make one in the builder</a> (free, PDF and Word), paste one below, or press “Save to My jobs” in the <a href="' + P + '/tools/resume-match/">resume match checker</a>. Its skills then count in every match.</p>';
      // a builder resume used for matching follows its changes; with no resume chosen yet, the one open in the builder counts by itself
      var stale = rbs.filter(function (b) { var rec = cvById['rb-' + b.id]; return rec && !b.far && rec.text !== rbText(b.d).slice(0, 30000); })[0];
      var auto = !cvs.length && rbs.filter(function (b) { return b.cur && !b.far && rbText(b.d).split(/\s+/).length >= 30; })[0];
      var orphan = cvs.filter(function (r) { return /^rb-/.test(r.id) && !rbs.some(function (b) { return 'rb-' + b.id === r.id; }); });
      if (orphan.length) {
        var l0 = cvs.filter(function (r) { return orphan.indexOf(r) < 0; });
        if (l0.length && !l0.some(function (r) { return r.primary; })) l0[0].primary = true;
        set('hrn_resumes', l0); setTimeout(drawMe, 0);
      } else if ((stale || auto) && !rbBusy) {
        var job_ = stale || auto, tx_ = rbText(job_.d); rbBusy = true;
        cvSkillsOf(tx_).catch(function () { return []; }).then(function (sk) { cvSave({ id: 'rb-' + job_.id, name: job_.n, title: job_.title, text: tx_, skills: sk }); rbBusy = false; drawMe(); });
      }
      var tool = get('hrn_tool_resume_match', null), toolText = tool && typeof tool.resume === 'string' ? tool.resume.trim() : '';
      if (toolText.split(/\s+/).length >= 30 && !cvs.some(function (r) { return r.text.trim() === toolText; }) && pasted.length < 5)
        html += '<p><button class="btn ghost sm" type="button" id="cv-import">Add the resume you pasted in the match checker</button></p>';
      html += pasted.length >= 5 ? '<p class="note">Five pasted resumes are kept, the most this page holds. Remove one to add another.</p>' :
        '<details class="cvadd" id="cv-add"' + (location.hash === '#resumes' && !cvs.length ? ' open' : '') + '><summary>Add a resume</summary>' +
        '<label for="cv-name">Name</label><input id="cv-name" type="text" maxlength="60" placeholder="For example: Data analyst resume">' +
        '<label for="cv-title">The job it is for</label><input id="cv-title" type="text" maxlength="80" placeholder="For example: Data analyst">' +
        '<label for="cv-text">The resume’s text</label><textarea id="cv-text" rows="7" placeholder="Paste the text of your resume here"></textarea>' +
        '<p class="mj-act"><button class="btn primary sm" type="button" id="cv-save">Save the resume</button> <span class="note" id="cv-note" role="status"></span></p></details>';
      mjCvs.innerHTML = html;
    };
    var rbBusy = false;
    var cvAdd = function (rec, note) {
      if (String(rec.text || '').trim().split(/\s+/).length < 30) { if (note) note.textContent = 'Paste the whole resume first: at least 30 words.'; return; }
      if (note) note.textContent = 'Reading the skills…';
      cvSkillsOf(rec.text).catch(function () { return []; }).then(function (skills) {
        rec.skills = skills;
        if (!cvSave(rec)) { if (note) note.textContent = 'Five resumes are kept already. Remove one first.'; return; }
        drawMe();
      });
    };
    document.addEventListener('click', function (ev) {
      var t = ev.target, li = t.closest && t.closest('.cvl li');
      if (t.id === 'mj-prof-clear') {
        sure(t, 'Clear your six answers from this browser? Your saved resumes stay.', 'Clear my answers').then(function (ok) {
          if (!ok) return;
          try { localStorage.removeItem('hrn_profile'); } catch (e) {}
          drawMe();
        });
      } else if (t.id === 'cv-save') {
        cvAdd({ name: ($('cv-name').value || '').trim() || 'Resume ' + (cvList().length + 1), title: ($('cv-title').value || '').trim(), text: $('cv-text').value }, $('cv-note'));
      } else if (t.id === 'cv-import') {
        var tool = get('hrn_tool_resume_match', {}) || {};
        cvAdd({ name: tool.title ? 'Resume for ' + String(tool.title).slice(0, 48) : 'Resume ' + (cvList().length + 1), title: tool.title || '', text: tool.resume || '' }, null);
      } else if (t.getAttribute && t.getAttribute('data-rb-pri')) {
        var rli = t.closest('li[data-rb]'), b = rli && rbList().filter(function (x) { return x.id === rli.getAttribute('data-rb'); })[0];
        if (!b) return;
        var tx = rbText(b.d); t.disabled = true; t.textContent = 'Reading the skills…';
        cvSkillsOf(tx).catch(function () { return []; }).then(function (sk) {
          var l3 = cvSave({ id: 'rb-' + b.id, name: b.n, title: b.title, text: tx, skills: sk }) || cvList();
          l3.forEach(function (r) { r.primary = r.id === 'rb-' + b.id; }); set('hrn_resumes', l3); drawMe();
        });
      } else if (li && t.getAttribute('data-cv-pri')) {
        var id = li.getAttribute('data-cv'), l = cvList(); l.forEach(function (r) { r.primary = r.id === id; }); set('hrn_resumes', l); drawMe();
      } else if (li && t.getAttribute('data-cv-del')) {
        var id2 = li.getAttribute('data-cv');
        sure(t, 'Remove this resume from this browser?', 'Remove').then(function (ok) {
          if (!ok) return;
          var l2 = cvList().filter(function (r) { return r.id !== id2; });
          if (l2.length && !l2.some(function (r) { return r.primary; })) l2[0].primary = true;
          set('hrn_resumes', l2); drawMe();
        });
      }
    });
    drawMe();
  }

  /* ---------- My jobs page ---------- */
  var root = $('mj-root');
  if (root) {
    // is the saved job still open, and when was that seen (a visitor's walk, 24 Dec 2026: only the job's own page said it)
    var listed = function (d) { return '<span class="mj-on">On the employer’s list on ' + MONTHS[Math.floor(d / 100) % 100 - 1] + ' ' + (d % 100) + '</span>'; };
    var tab = 'all', openSet = null, openRow = {}, cmpOn = false, cmpOut = {};
    var daysSince = function (ts) { return Math.floor((Date.now() - ts) / 864e5); };
    var when = function (ts) { try { return new Date(ts).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); } catch (e) { return ''; } };
    /* A job from another site (22 Dec 2026): kept under "u:" + a hash of its link (or title and company), with u: 1 and its own link,
       which opens the employer's or the board's page (nofollow). The server is never asked whether it is still open. */
    var jobLink = function (k, r, sub) {
      var title = '<span>' + esc(r.t) + '</span>' + (sub || '');
      if (!r.u) return '<a class="tt" href="' + P + '/job/' + encodeURIComponent(k) + '/">' + title + '</a>';
      return r.url ? '<a class="tt" href="' + esc(r.url) + '" rel="nofollow noopener" target="_blank">' + title + '</a>' : '<span class="tt">' + title + '</span>';
    };
    var cleanUrl = function (u) {
      u = String(u || '').trim(); if (!u) return '';
      if (!/^[a-z][a-z0-9+.-]*:/i.test(u)) u = 'https://' + u;
      try { var x = new URL(u); return /^https?:$/.test(x.protocol) ? x.href : ''; } catch (e) { return ''; }
    };
    var outKey = function (t, c, u) { var s_ = (u || t + '|' + c).toLowerCase(), h = 0; for (var i = 0; i < s_.length; i++) h = (h * 31 + s_.charCodeAt(i)) | 0; return 'u:' + (h >>> 0).toString(36); };
    var ST_OF = function (v) {
      v = String(v || '').toLowerCase();
      return /offer/.test(v) ? 'offer' : /interview|screen|onsite|assessment/.test(v) ? 'interview' : /reject|declin|closed|not moving|archiv|ghost|withdr/.test(v) ? 'closed' : /appl/.test(v) ? 'applied' : 'saved';
    };
    // one job into the list; returns 1 when it is new. A link to a job page of this site keeps the site's own key (re-importing our export)
    var addOne = function (t, c, u, st, note, at, step, who) {
      t = String(t || '').trim().slice(0, 140); c = String(c || '').trim().slice(0, 100); if (!t || !c) return 0;
      u = cleanUrl(u);
      var own = u && u.indexOf(location.origin + P + '/job/') === 0 ? decodeURIComponent(u.slice((location.origin + P + '/job/').length).replace(/\/.*$/, '')) : '';
      var k = own && /^[a-z0-9][a-z0-9-]*$/.test(own) ? own : outKey(t, c, u);
      if (jobs[k]) return 0;
      jobs[k] = { t: t, c: c, st: st || 'saved', at: at || Date.now(), note: String(note || '').slice(0, 500) };
      if (!own) { jobs[k].u = 1; if (u) jobs[k].url = u; }
      if (jobs[k].st !== 'saved') jobs[k].sa = jobs[k].at;
      // 23 Dec 2026: keep the interview step on a round trip through this page's own CSV.
      if (st === 'interview' && step) STEPS.forEach(function (x) { if (x[0] && x[1] === step) jobs[k].iv = x[0]; });
      // the Contact column: "name; role; how to reach" as the export here writes it, or the one thing another tracker keeps there
      var w_ = String(who || '').split(/\s*;\s*/).map(function (x) { return x.trim(); }), pn = {};
      if (w_.length === 1 && /@|linkedin\.com|^\+?[\d\s().-]{7,20}$/i.test(w_[0])) w_ = ['', '', w_[0]];
      ['n', 'w', 'l'].forEach(function (x, i) { if (w_[i]) pn[x] = w_[i].slice(0, i === 2 ? 300 : 80); });
      if (Object.keys(pn).length) jobs[k].pn = pn;
      return 1;
    };
    // a CSV of another tracker (Huntr, Teal, a spreadsheet) or of this one: the columns are found by their names.
    // One separator, the one the first line uses most outside quotes (23 Dec 2026): comma, semicolon and tab all at once split an unquoted
    // "Called HR; waiting" of a comma file in two and moved every later column one place on.
    var parseCsv = function (txt) {
      var rows = [], row = [], f = '', q = false;
      txt = String(txt).replace(/^\ufeff/, '');
      var sep = ',', many = { ',': 0, ';': 0, '\t': 0 };
      for (var j = 0, qq = false; j < txt.length && (qq || (txt[j] !== '\n' && txt[j] !== '\r')); j++) {
        if (txt[j] === '"') qq = !qq; else if (!qq && (txt[j] === ',' || txt[j] === ';' || txt[j] === '\t')) many[txt[j]]++;
      }
      if (many[';'] > many[sep]) sep = ';';
      if (many['\t'] > many[sep]) sep = '\t';
      for (var i = 0; i < txt.length; i++) {
        var ch = txt[i];
        if (q) { if (ch === '"') { if (txt[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += ch; }
        else if (ch === '"') q = true;
        else if (ch === sep) { row.push(f); f = ''; }
        else if (ch === '\n' || ch === '\r') { if (ch === '\r' && txt[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
        else f += ch;
      }
      if (f || row.length) { row.push(f); rows.push(row); }
      return rows.filter(function (r_) { return r_.some(function (x) { return String(x).trim(); }); });
    };
    // 23 Dec 2026: our own export comes back as it went out. Its "'" in front of a cell that starts with = + - or @ (kept from running as a
    // formula) is taken off again, not only in the column names; its "Added" day (2026-12-22, a day of the visitor's own calendar) is read
    // as that day, where Date.parse took a bare date for midnight UTC, the day before anywhere west of it; and a file with the column
    // names but no rows says so, instead of "no job title and company columns were found".
    // a day that does not exist (2026-13-45) is no day: new Date() would roll it on into the next year, where Date.parse gave NaN (now)
    var csvDay = function (v) {
      var m = /^\s*(\d{4})-(\d\d)-(\d\d)\s*$/.exec(String(v || ''));
      if (!m) return Date.parse(v);
      var d = new Date(+m[1], +m[2] - 1, +m[3]);
      return d.getFullYear() === +m[1] && d.getMonth() === +m[2] - 1 && d.getDate() === +m[3] ? d.getTime() : NaN;
    };
    var importCsv = function (txt) {
      var rows = parseCsv(txt).map(function (r_) { return r_.map(function (x) { return String(x).replace(/^'(?=[=+\-@])/, ''); }); });
      if (!rows.length) return { add: 0, had: 0, bad: true };
      var h = rows[0].map(function (x) { return String(x).trim().toLowerCase().replace(/^'/, ''); });
      var col = function (rx) { for (var i = 0; i < h.length; i++) if (rx.test(h[i])) return i; return -1; };
      var ct = col(/^(title|job title|position|job|role|job name)$/), cc = col(/^(company|company name|employer|organization|organisation)$/);
      if (ct < 0 || cc < 0) return { add: 0, had: 0, bad: true };
      if (rows.length < 2) return { add: 0, had: 0, none: true };
      var cs = col(/^(status|stage|state|list)$/), cu = col(/^(link|url|job url|job link|posting|posting url|job posting url)$/), cn = col(/^(note|notes)$/), cd = col(/^(added|date|date added|created|created at|date saved)$/);
      var ci = col(/^interview step$/), cp = col(/^(contacts?|contact name|contact person|recruiter|hiring manager)$/), add = 0, had = 0;
      rows.slice(1, 1001).forEach(function (r_) {
        var d = cd >= 0 ? csvDay(r_[cd]) : NaN;
        var n_ = addOne(r_[ct], r_[cc], cu >= 0 ? r_[cu] : '', cs >= 0 ? ST_OF(r_[cs]) : 'saved', cn >= 0 ? r_[cn] : '', isNaN(d) ? Date.now() : d, ci >= 0 ? r_[ci] : '', cp >= 0 ? r_[cp] : '');
        if (n_) add++; else if (String(r_[ct] || '').trim()) had++;
      });
      return { add: add, had: had };
    };
    // the job title and the employer in the title of a page on another site: "Acme hiring Nurse in Dallas, TX | LinkedIn", "Job Application for Nurse at Acme".
    // Where the parts only stand side by side ("Nurse - Acme - Dallas") nobody can tell which one is the employer: left for the visitor to write
    var guessJob = function (s) {
      var m;
      s = String(s || '').replace(/\s+/g, ' ').trim().replace(/\s+[|\u2013\u2014-]\s+(?:linkedin|indeed(?:\.com)?|glassdoor|ziprecruiter|monster(?:\.com)?|dice(?:\.com)?|simplyhired|wellfound|careers?|jobs?|careers? (?:page|site)|job (?:details|search|board))\s*$/i, '');
      if ((m = s.match(/^(.{2,80}?) (?:is )?hiring (?:an? )?(.+?)(?: in [A-Z].*)?$/))) return { t: m[2], c: m[1] };
      s = s.replace(/^(?:job application for|apply for|apply to|job:)\s+/i, '');
      if ((m = s.match(/^(.+) (?:at|@) ([^|]+?)(?:\s+[|\u2013\u2014-]\s.*)?$/))) return { t: m[1], c: m[2].replace(/\s*\([^)]*\)$/, '') };
      return { t: s.split(/\s+[|\u2013\u2014-]\s+/)[0], c: '' };
    };
    var addNote = function (html) { var n_ = $('mj-add-n'); if (n_) n_.innerHTML = html; };
    // 23 Dec 2026: the same native select and change event in either view. A long selected value can wrap.
    var pick = function (options, value, label, attrs) {
      var current = options.filter(function (x) { return x[0] === value; })[0] || options[0];
      return '<span class="mj-pick"><span aria-hidden="true">' + esc(current[1]) + '</span><select aria-label="' + label + '" ' + attrs + '>' +
        options.map(function (x) { return '<option value="' + esc(x[0]) + '"' + (x === current ? ' selected' : '') + '>' + esc(x[1]) + '</option>'; }).join('') + '</select></span>';
    };
    var follow = function (r) {
      if (r.st !== 'applied' || !r.fu) return '';
      return r.fu <= Date.now() ? '<a class="fu-due" href="' + P + '/tools/follow-up-email/">Follow up today: write the email</a>' : '<span>Follow up on ' + esc(when(r.fu)) + '</span>';
    };
    // the person at the employer (24 Dec 2026): name, what they do and one way to reach them, kept with the job in rec.pn = { n, w, l }
    var reach = function (l) {
      l = String(l || '').trim();
      if (!l) return '';
      if (/^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i.test(l)) return '<a href="mailto:' + esc(l) + '">' + esc(l) + '</a>';
      if (/^\+?[\d\s().-]{7,20}$/.test(l)) return '<a href="tel:' + esc(l.replace(/[^\d+]/g, '')) + '">' + esc(l) + '</a>';
      var u = !/\s/.test(l) && /\.[a-z]{2,}/i.test(l) && cleanUrl(l);
      return u ? '<a href="' + esc(u) + '" target="_blank" rel="noopener noreferrer nofollow">' + (/(?:^|[/.])linkedin\.com\//i.test(u) ? 'LinkedIn' : 'Link') + '</a>' : esc(l);
    };
    // "Add note", "Edit contact": a phone shows the second word alone, so both buttons stay beside the status (style.css)
    var verb = function (has, what) { return '<span><i>' + (has ? 'Edit' : 'Add') + ' </i>' + what + '</span>'; };
    var whoLine = function (r) {
      var p = r.pn; if (!p) return '';
      return [[p.n, p.w].filter(Boolean).map(esc).join(', '), reach(p.l)].filter(Boolean).join(' · ');
    };
    // "Your contacts at employers" (24 Dec 2026): the contacts of all the jobs in one list, one row a person with every job they stand for; the block is there from the first contact on
    var drawPeople = function () {
      var box = $('people'), seen = {}, all = [];
      if (!box) return;
      Object.keys(jobs).filter(mjVisible).sort(function (a, b) { return jobs[b].at - jobs[a].at; }).forEach(function (k) {
        var p = jobs[k].pn; if (!p || !(p.n || p.w || p.l)) return;
        var id = (p.l ? String(p.l) : (p.n || p.w) + '|' + jobs[k].c).toLowerCase().trim(), who = seen[id];
        if (!who) all.push(who = seen[id] = { n: p.n || '', w: p.w || '', l: p.l || '', k: [] });
        who.n = who.n || p.n || ''; who.w = who.w || p.w || ''; who.k.push(k);
      });
      box.hidden = !all.length;
      $('mj-ppl').innerHTML = all.map(function (x) {
        return '<li><p><b>' + esc(x.n || x.w || 'No name yet') + '</b>' + [x.n && esc(x.w), reach(x.l)].filter(Boolean).map(function (t) { return ' · ' + t; }).join('') + '</p>' + x.k.map(function (k) {
          var r = jobs[k], st = STATUS.filter(function (s) { return s[0] === r.st; })[0];
          return '<p class="note"><a href="' + (r.u ? esc(cleanUrl(r.url) || '#mj-list') : P + '/job/' + encodeURIComponent(k) + '/') + '"' + (r.u ? ' target="_blank" rel="noopener noreferrer nofollow"' : '') + '>' + esc(r.t) + '</a>, ' + esc(r.c) + (st ? ' · ' + esc(st[1]) : '') + '</p>';
        }).join('') + '</li>';
      }).join('');
    };
    var filters = $('mj-tabs'), more = $('mj-more'), list = $('mj-list'), board = $('mj-board');
    var selectedFilter = function () {
      var active = filters.querySelector('[aria-pressed="true"]');
      return active && active.offsetWidth ? active : more;
    };
    var drawNudge = function () {
      var quiet = Object.keys(jobs).filter(function (k) { return mjVisible(k) && jobs[k].st === 'applied' && daysSince(jobs[k].sa || jobs[k].at) >= 10 && !(openSet && openSet[k] === false); }).length, nudge = $('mj-nudge');
      if (nudge) {
        nudge.hidden = !quiet;
        nudge.textContent = quiet ? quiet + (quiet === 1 ? ' application has' : ' applications have') + ' stayed in Applied for 10 days or more. One short, polite follow-up is reasonable. After about three weeks of silence, treat it as a no and move on.' : '';
      }
    };
    // "Compare": the saved jobs that are open, side by side, by what their postings say. Of the stage that is chosen, the last saved first, eight at most
    var TIMES = { day: 'Day shift', evening: 'Evening shift', night: 'Night shift', weekdays: 'Weekdays', weekend: 'Weekend work', flex: 'Flexible hours', rotating: 'Rotating shifts', long: 'Shifts of 10 hours or more', oncall: 'On call' };
    var drawCmp = function () {
      var btn = $('mj-cmp'), box = $('mj-cmpb'), all = Object.keys(jobs).filter(function (k) { return openRow[k] && mjVisible(k) && jobs[k].st !== 'closed'; });
      btn.hidden = all.length < 2; if (btn.hidden) cmpOn = false;
      btn.setAttribute('aria-pressed', String(cmpOn)); btn.querySelector('span').textContent = cmpOn ? 'Close the comparison' : 'Compare';
      box.hidden = !cmpOn; if (!cmpOn) { box.innerHTML = ''; return; }
      var stage = all.filter(function (k) { return tab === 'all' || jobs[k].st === tab; }), of = stage.length > 1 ? stage : all;
      var ks = of.filter(function (k) { return !cmpOut[k]; }).sort(function (a, b) { return (jobs[b].at || 0) - (jobs[a].at || 0); }).slice(0, 8);
      if (ks.length < 2) { cmpOut = {}; ks = of.slice(0, 8); }
      var no = '<span class="no">Not stated</span>', row = function (name, f) {
        var cells = ks.map(function (k) { return f(openRow[k], jobs[k]); });
        return cells.some(function (c) { return c; }) ? '<tr><th scope="row">' + name + '</th>' + cells.map(function (c) { return '<td>' + (c || no) + '</td>'; }).join('') + '</tr>' : '';
      };
      box.innerHTML = '<table><tr><th scope="row"><button class="linkbtn" type="button" id="mj-cmpc" aria-label="Close the comparison">Close</button></th>' + ks.map(function (k) {
        return '<th scope="col"><a href="' + P + '/job/' + encodeURIComponent(k) + '/">' + esc(openRow[k][1]) + '</a><span>' + esc(openRow[k][2]) + '</span>' +
          (ks.length > 2 ? '<button class="linkbtn" type="button" data-cmpx="' + esc(k) + '" aria-label="Leave out ' + esc(openRow[k][1]) + ', ' + esc(openRow[k][2]) + '">Leave out</button>' : '') + '</th>';
      }).join('') + '</tr>' +
        row('Pay', function (j) { return j[8] ? '<b>' + esc(payShown(j[8])) + '</b>' : ''; }) +
        row('Where', function (j) { return esc([j[4] ? 'Remote' : j[25] ? 'Hybrid' : '', j[3]].filter(Boolean).join(' · ')); }) +
        row('Hours', function (j) { return esc([j[19]].concat((j[32] || '').split(',').map(function (x) { return TIMES[x] || ''; })).filter(Boolean).join(' · ')); }) +
        row('Experience', function (j) { return j[30] ? j[30] + '+ years' : ''; }) +
        row('Skills', function (j) { return esc((j[7] || []).join(', ')); }) +
        row('Offers', function (j) { return esc((j[18] || []).join(', ')); }) +
        row('Posted', function (j) { return esc(j[9] || ''); }) +
        row('Your note', function (j, r) { return esc(r.note || ''); }).replace(/<span class="no">Not stated<\/span>/g, '') + '</table>';
    };
    var draw = function (focusKey, control) {
      var boardOn = get('hrn_mj_view', '') === 'board', rowsNow = function () { return Array.prototype.slice.call((boardOn ? board : list).querySelectorAll('[data-s]')); };
      var place = focusKey ? rowsNow().map(function (el) { return el.dataset.s; }).indexOf(focusKey) : -1;
      var keys = Object.keys(jobs).filter(mjVisible).sort(function (a, b) { return jobs[b].at - jobs[a].at; });
      var counts = { all: keys.length };
      STATUS.forEach(function (s) { counts[s[0]] = 0; });
      keys.forEach(function (k) { counts[jobs[k].st] = (counts[jobs[k].st] || 0) + 1; });
      if (!keys.length) tab = 'all';
      root.classList.toggle('has-jobs', !!keys.length);
      root.style.removeProperty('--mj-rows');
      var extra = false;
      Array.prototype.forEach.call(filters.querySelectorAll('[data-tab]'), function (button) {
        var k = button.getAttribute('data-tab');
        button.querySelector('i').textContent = counts[k];
        button.setAttribute('aria-pressed', String(tab === k));
        if (tab === k && button.parentNode === $('mj-extra')) extra = button.textContent;
      });
      more.textContent = extra || 'More';
      more.classList.toggle('chosen', !!extra);
      var shownKeys = keys.filter(function (k) { return tab === 'all' || jobs[k].st === tab; }), rbs = rbList();
      // "Sent with": which of the builder's resumes went with an application (guessed when it was marked Applied, changed here)
      var sentRow = function (r) {
        if (r.st === 'saved' || (!rbs.length && !r.rv)) return '';
        var on = r.rv && rbs.filter(function (x) { return x.id === r.rv.id; })[0];
        var options = [['', 'Not noted']].concat(rbs.map(function (x) { return [x.id, x.n]; }));
        if (r.rv && !on) options.push([r.rv.id, r.rv.n + ' (not in this browser)']);
        return '<div class="mj-rv">' + (r.rv && r.rv.g ? 'Probably sent with ' : 'Sent with ') + pick(options, r.rv ? r.rv.id : '', 'The resume sent with this application', 'data-rv="1"') +
          (r.rv && r.rv.g ? ' <button class="linkbtn" type="button" data-rvok="1">Yes, this one</button>' : '') +
          (on ? ' <a href="' + rbHref(on) + '" title="The resume as it is now, with the changes made since">Open today’s version</a>' : '') + '</div>';
      };
      list.innerHTML = shownKeys.map(function (k, i) {
        var r = jobs[k], applied = r.st === 'applied', at = applied ? r.sa || r.at : null;
        var date = at ? 'Applied ' + (new Date(at).toDateString() === new Date().toDateString() ? 'today' : when(at)) :
          r.st !== 'saved' && r.sa ? 'Updated ' + when(r.sa) : r.at ? 'Added ' + when(r.at) : '';
        var sub = '<span class="js">' + [esc(r.c), esc(r.p || ''), r.u ? 'your own entry' : '', esc(date)].filter(Boolean).join(' · ') + '</span>';
        var gone = openSet && openSet[k] === false ? '<span class="pill warn">Closed by the employer</span>' : openSet && openSet[k] > 1 ? listed(openSet[k]) : '';
        var step = r.st === 'interview' ? '<div class="mj-rv">Interview step ' + pick(STEPS, r.iv || '', 'Interview step', 'class="iv"') + '</div>' : '';
        return '<li class="trow" data-s="' + esc(k) + '" data-status="' + esc(r.st) + '">' +
          '<div class="main">' + jobLink(k, r, sub) + gone + follow(r) + '</div>' +
          '<div class="ctl">' + pick(STATUS, r.st, 'Status', 'class="mj-status"') +
          '<button class="mj-note" type="button" aria-expanded="false" aria-controls="mj-edit-' + i + '"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v10l-6 6H4zM14 20v-6h6M8 9h8"/></svg>' + verb(r.note, 'note') + '</button>' +
          '<button class="mj-note mj-who" type="button" aria-expanded="false" aria-controls="mj-who-' + i + '"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/></svg>' + verb(r.pn, 'contact') + '</button></div>' +
          '<button class="mj-dots" type="button" aria-expanded="false" aria-label="More actions for ' + esc(r.t) + '" aria-controls="mj-info-' + i + '">···</button>' +
          '<div class="mj-info" id="mj-info-' + i + '" hidden>' + avatar(r.c, r.l ? slugOf(r.c) : '', false) + (r.at ? 'Added ' + esc(when(r.at)) : '') +
          '<button class="unsave" type="button">Remove</button></div>' +
          step + sentRow(r) + '<p class="mj-pn">' + whoLine(r) + '</p>' +
          '<div class="mj-whof" id="mj-who-' + i + '" hidden>' + [['n', 'Name', 'Ana Ruiz'], ['w', 'Their role', 'Recruiter'], ['l', 'Email, phone or LinkedIn', 'ana@example.com']].map(function (x) {
            return '<label>' + x[1] + '<input type="text" data-pn="' + x[0] + '" maxlength="' + (x[0] === 'l' ? 300 : 80) + '" autocomplete="off" placeholder="' + x[2] + '" value="' + esc(r.pn && r.pn[x[0]] || '') + '"></label>';
          }).join('') + '</div><p class="mj-text">' + esc(r.note || '') + '</p>' +
          '<input class="nt" id="mj-edit-' + i + '" type="text" placeholder="Add a note: next step, salary discussed…" value="' + esc(r.note || '') + '" aria-label="Note" hidden></li>';
      }).join('');
      drawCmp();
      $('mj-empty').hidden = !!keys.length;
      $('mj-stage').hidden = boardOn || !keys.length || !!shownKeys.length;
      board.hidden = !boardOn || !keys.length; list.hidden = boardOn; filters.hidden = boardOn && !!keys.length;
      var vb = $('mj-view');
      vb.setAttribute('aria-pressed', String(boardOn)); vb.querySelector('span').textContent = boardOn ? 'List view' : 'Board view';
      if (boardOn) board.innerHTML = STATUS.filter(function (s) { return s[0] !== 'closed'; }).map(function (s) {
        var ks = keys.filter(function (k) { return jobs[k].st === s[0]; });
        return '<section class="mj-col" data-col="' + s[0] + '"><h2>' + s[1] + ' <i>' + ks.length + '</i></h2>' + ks.map(function (k) {
          var r = jobs[k], gone = openSet && openSet[k] === false;
          return '<div class="mj-card" draggable="true" data-s="' + esc(k) + '">' + jobLink(k, r) + '<span class="js">' + esc(r.c) + (r.p ? ' · ' + esc(r.p) : '') + (r.u ? ' · your own entry' : '') + (r.st === 'interview' && stepName(r.iv) ? ' · ' + esc(stepName(r.iv)) : '') + (gone ? ' · closed by the employer' : '') + (r.rv && r.st !== 'saved' ? ' · sent with ' + esc(r.rv.n) : '') + (r.pn && r.pn.n ? ' · contact: ' + esc(r.pn.n) : '') + '</span>' +
            follow(r) + pick(STATUS, r.st, 'Move to', 'class="mj-status"') + '</div>';
        }).join('') + (ks.length ? '' : '<p class="note">Nothing here yet.</p>') + '</section>';
      }).join('') + (counts.closed ? '<p class="note mj-closed">' + counts.closed + ' marked “Not moving forward”: switch to the list view to see them.</p>' : '');
      // data-s, not the list index: a change can move the card to a different column or out of the current stage.
      if (focusKey) {
        var rows = rowsNow(), row = rows.filter(function (el) { return el.dataset.s === focusKey; })[0], next = rows[Math.min(place, rows.length - 1)];
        if (row) (row.querySelector(control || '.mj-status') || row.querySelector('.mj-status')).focus();
        // the job left this view (Applied to Not moving forward): the one that took its place has the focus, so the page does not jump to the
        // filters above the list or under the board (23 Dec 2026). Not its status menu: an arrow key there would change the next job too
        else if (place >= 0 && next && (next = next.querySelector('.mj-dots, a, button'))) next.focus({ preventScroll: true });
        else if (!$('mj-stage').hidden) $('mj-stage').querySelector('button').focus();
        else (boardOn ? vb : selectedFilter()).focus();
      }
      var save = $('mj-setup-list').querySelector('[data-step="save"]');
      if (save.classList.contains('done') !== !!keys.length) drawSteps();
      drawNudge(); drawPeople();
      var seen = get('hrn_seen', []);
      $('seen-list').innerHTML = seen.map(function (j) {
        return '<li class="job"><a href="' + P + '/job/' + encodeURIComponent(j.s) + '/">' + avatar(j.c, j.l ? slugOf(j.c) : '', false) + '<span><span class="jt">' + esc(j.t) + '</span><span class="js">' + esc(j.c) + '</span></span></a></li>';
      }).join('');
      $('seen-empty').hidden = seen.length > 0;
    };
    var formNote = function (html) { $('mj-form-n').innerHTML = html; };
    var fold = function (button, open) {
      button.setAttribute('aria-expanded', String(open));
      var panel = $(button.getAttribute('aria-controls'));
      if (button === more || button.id === 'mj-files') return;   // always visible on wide screens
      panel.hidden = !open;
      if (open && button.matches('.mj-note')) (panel.querySelector('input') || panel).focus();
      if (open && button.id === 'mj-add-b') panel.querySelector('input').focus();
    };
    root.addEventListener('keydown', function (ev) {
      if (ev.key !== 'Escape') return;
      var button = ev.target.closest('button[aria-expanded="true"]'), block = ev.target.closest('#mj-add,#mj-io,#mj-extra,.mj-info,.mj-whof,.nt');
      if (block) button = root.querySelector('[aria-controls="' + block.id + '"]');
      if (button && button.offsetWidth && button.hasAttribute('aria-controls')) {
        fold(button, false); button.focus();
      } else {
        var details = ev.target.closest('details[open]');
        if (details) { details.open = false; details.querySelector('summary').focus(); }
      }
    });
    root.addEventListener('click', function (ev) {
      var t = ev.target.closest('button'); if (!t) return;
      if (t.id === 'mj-cmp' || t.id === 'mj-cmpc') { cmpOn = !cmpOn; cmpOut = {}; drawCmp(); if (cmpOn) { root.querySelector('.mj-panel').scrollIntoView({ block: 'start' }); $('mj-cmpc').focus({ preventScroll: true }); } else $('mj-cmp').focus(); return; }
      if (t.hasAttribute('data-cmpx')) { cmpOut[t.getAttribute('data-cmpx')] = 1; drawCmp(); $('mj-cmp').focus(); return; }
      if (t.id === 'mj-view') { set('hrn_mj_view', get('hrn_mj_view', '') === 'board' ? '' : 'board'); draw(); return; }
      if (t.id === 'mj-add-x') { formNote(''); fold($('mj-add-b'), false); $('mj-add-b').focus(); return; }
      if (t.hasAttribute('aria-controls')) {
        if (t.id === 'mj-add-b') formNote('');
        fold(t, t.getAttribute('aria-expanded') !== 'true');
        return;
      }
      if (t.hasAttribute('data-tab')) {
        tab = t.getAttribute('data-tab'); fold(more, false); draw(); selectedFilter().focus(); return;
      }
      if (t.hasAttribute('data-rvok')) {           // the resume we guessed is the one that was sent
        var kr = t.closest('.trow').dataset.s; if (jobs[kr] && jobs[kr].rv) { delete jobs[kr].rv.g; store(); draw(kr, '[data-rv]'); } return;
      }
      if (t.classList.contains('unsave') && t.closest('#mj-list')) {
        var row = t.closest('.trow'), next = row.nextElementSibling || row.previousElementSibling;
        delete jobs[row.dataset.s]; store(); addNote(''); formNote(''); draw((next || row).dataset.s, '.mj-dots'); return;
      }
      if (t.id === 'mj-export') {
        var rows = [['Title', 'Company', 'Status', 'Interview step', 'Added', 'Note', 'Contact', 'Link']].concat(Object.keys(jobs).map(function (k) {
          var r = jobs[k], d = new Date(r.at);
          var day = d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
          return [r.t, r.c, r.st, r.st === 'interview' ? stepName(r.iv) : '', day, r.note || '', r.pn ? [r.pn.n, r.pn.w, r.pn.l].map(function (x) { return x || ''; }).join('; ').replace(/(?:; )+$/, '') : '', r.u ? r.url || '' : location.origin + P + '/job/' + k + '/'];
        }));
        if (rows.length < 2) return;
        var cell = function (c) { c = String(c); if (/^[=+\-@]/.test(c)) c = "'" + c; return '"' + c.replace(/"/g, '""') + '"'; };   // a title starting with "=" must not run as a formula
        var csv = '\ufeff' + rows.map(function (r) { return r.map(cell).join(','); }).join('\n');
        var a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = 'my-jobs.csv';
        document.body.appendChild(a); a.click(); a.remove();
      }
    });
    root.addEventListener('submit', function (ev) {
      if (ev.target.id !== 'mj-add') return;
      ev.preventDefault();
      var fm = ev.target, t_ = fm.t.value.trim(), c_ = fm.c.value.trim();
      if (!t_ || !c_) { formNote('Write the job title and the company first.'); (t_ ? fm.c : fm.t).focus(); return; }
      if (fm.u.value.trim() && !cleanUrl(fm.u.value)) { formNote('That link does not look like a web address. Leave it empty or paste the posting’s address.'); fm.u.focus(); return; }
      var n_ = addOne(t_, c_, fm.u.value, fm.st.value, '', Date.now());
      formNote(n_ ? '<b>Added.</b> “' + esc(t_) + '” at ' + esc(c_) + ' is in your list.' : 'This job is already in your list.');
      if (n_) store();
      var kept_ = 0; try { kept_ = Object.keys(JSON.parse(localStorage.getItem('hrn_jobs') || '{}')).length; } catch (e) {}
      if (n_ && kept_ < Object.keys(jobs).length) { draw(); formNote('This browser did not keep the job: its storage is full or turned off. It is in the list only until you close this page.'); return; }
      if (n_) { tab = 'all'; fm.reset(); fold($('mj-add-b'), false); $('mj-add-b').focus(); draw(); }
    });
    // A job handed over from another site (24 Dec 2026): the button for the bookmarks bar opens /my-jobs/#save&t=…&c=…&p=…&u=…, a phone's Share
    // sheet opens /my-jobs/?title=…&text=…&url=… (manifest.json, share_target), which sw.js turns into /my-jobs/#share&title=… on the phone itself,
    // so what was shared does not reach our server. The form opens filled in; nothing is kept before "Add to My jobs".
    var anyBtn = $('mj-any'), handed = function () {
      var h = /^#save&/.test(location.hash), q = new URLSearchParams(h ? location.hash.slice(6) : /^#share&/.test(location.hash) ? location.hash.slice(7) : location.search);
      if (!h && !q.has('title') && !q.has('text') && !q.has('url')) return;
      var g = function (k) { return String(q.get(k) || '').replace(/\s+/g, ' ').trim(); }, fm = $('mj-add'), said = g('text'), link = /https?:\/\/\S+/;
      var page = guessJob(h ? g('p') : g('title') || said.replace(link, '')), t_ = (h && g('t')) || page.t, c_ = (h && g('c')) || page.c;
      history.replaceState(null, '', location.pathname);
      fold($('mj-add-b'), true);
      fm.t.value = t_.slice(0, 140); fm.c.value = c_.slice(0, 100); fm.u.value = cleanUrl(h ? g('u') : g('url') || (said.match(link) || [''])[0]);
      formNote(t_ && c_ ? 'Check the title and the company, then press “Add to My jobs”.' : 'Write the ' + (t_ ? 'company' : c_ ? 'job title' : 'job title and the company') + ', then press “Add to My jobs”.');
      (t_ ? c_ ? fm.querySelector('[type=submit]') : fm.c : fm.t).focus();
    };
    if (anyBtn) {
      anyBtn.href = 'javascript:' + encodeURIComponent('(function(){var d=document,j={},f=function(o){if(!o)return;if(Array.isArray(o))return o.forEach(f);if(/JobPosting/.test(o["@type"]))j=o;else f(o["@graph"])},e=encodeURIComponent;' +
        '[].forEach.call(d.querySelectorAll("script[type=\'application/ld+json\']"),function(s){try{f(JSON.parse(s.textContent))}catch(x){}});var o=j.hiringOrganization||"",h=d.querySelector("h1");' +
        'open("' + location.origin + P + '/my-jobs/#save&t="+e(j.title||h&&h.innerText||"")+"&c="+e(o.name||(typeof o=="string"?o:""))+"&p="+e(d.title)+"&u="+e(location.href))})()');
      anyBtn.addEventListener('click', function (ev) { ev.preventDefault(); formNote('Drag this button to your bookmarks bar. Then press it there while a job page of another site is open.'); });
    }
    handed();
    var csvIn = $('mj-csv');
    if (csvIn) csvIn.addEventListener('change', function () {
      var f = csvIn.files && csvIn.files[0]; if (!f) return;
      if (f.size > 2e6) { addNote('That file is larger than 2 MB. Export only the jobs you track.'); csvIn.value = ''; return; }
      var rd = new FileReader();
      rd.onload = function () {
        var r_ = importCsv(rd.result);
        if (r_.bad) addNote('No job title and company columns were found in that file. The first row must name them, for example “Title” and “Company”.');
        else if (r_.none) addNote('That file has the column names but no jobs under them.');
        else { addNote('<b>' + r_.add + (r_.add === 1 ? ' job' : ' jobs') + ' added</b> from the file' + (r_.had ? '; ' + r_.had + ' were already in your list.' : '.')); if (r_.add) { store(); tab = 'all'; draw(); } }
        csvIn.value = '';
      };
      rd.readAsText(f);
    });
    var dragKey = null;
    root.addEventListener('dragstart', function (ev) { var c = ev.target.closest && ev.target.closest('.mj-card'); if (!c) return; dragKey = c.getAttribute('data-s'); try { ev.dataTransfer.setData('text/plain', dragKey); } catch (e) {} });
    root.addEventListener('dragover', function (ev) { if (dragKey && ev.target.closest && ev.target.closest('.mj-col')) ev.preventDefault(); });
    root.addEventListener('drop', function (ev) {
      var col = ev.target.closest && ev.target.closest('.mj-col'); if (!col || !dragKey || !jobs[dragKey]) return;
      ev.preventDefault(); var st = col.getAttribute('data-col');
      if (jobs[dragKey].st !== st) { jobs[dragKey].st = st; jobs[dragKey].sa = Date.now(); sentWith(jobs[dragKey]); store(); }
      draw(dragKey); dragKey = null;
    });
    root.addEventListener('dragend', function () { dragKey = null; });
    root.addEventListener('change', function (ev) {
      var row = ev.target.closest && (ev.target.closest('.trow') || ev.target.closest('.mj-card')); if (!row) return;
      var rec = jobs[row.getAttribute('data-s')]; if (!rec) return;
      if (ev.target.classList.contains('iv')) { rec.iv = ev.target.value; rec.sa = Date.now(); store(); draw(row.dataset.s, '.iv'); }
      else if (ev.target.tagName === 'SELECT' && ev.target.hasAttribute('data-rv')) {       // "Sent with": another of the builder's resumes, or none
        var rid = ev.target.value, rr = rbList().filter(function (x) { return x.id === rid; })[0];
        if (rr) rec.rv = { id: rr.id, n: rr.n }; else delete rec.rv;
        store(); draw(row.dataset.s, '[data-rv]');
      }
      else if (ev.target.tagName === 'SELECT') { rec.st = ev.target.value; rec.sa = Date.now(); sentWith(rec); store(); draw(row.dataset.s); }
      else if (ev.target.hasAttribute('data-pn')) {
        var pn = {};
        Array.prototype.forEach.call(row.querySelectorAll('[data-pn]'), function (el) { var v = el.value.trim(); if (v) pn[el.getAttribute('data-pn')] = v; });
        if (Object.keys(pn).length) rec.pn = pn; else delete rec.pn;
        store();
        row.querySelector('.mj-pn').innerHTML = whoLine(rec);
        row.querySelector('.mj-who span').outerHTML = verb(rec.pn, 'contact');
        drawPeople();
      }
      else if (ev.target.classList.contains('nt')) {
        rec.note = ev.target.value; store();
        row.querySelector('.mj-text').textContent = rec.note;
        row.querySelector('.mj-note span').outerHTML = verb(rec.note, 'note');
      }
    });
    draw();
    document.addEventListener('hrn:jobs', function () {
      var on = root.contains(document.activeElement) && document.activeElement;
      if (dragKey || (on && /^(INPUT|TEXTAREA|SELECT)$/.test(on.tagName))) return;       // drawn with the next change
      var row = on && on.closest('[data-s]');
      draw(row && row.dataset.s, '.mj-dots');
    });
    // which saved jobs are still open: asked of the server by slug (the list of every job, 22 MB, was downloaded for this until 25 Nov 2026)
    // Only a missing answer for a slug we actually asked about means closed. Update the mark in place:
    // someone can already be typing a note or have a menu open when the answer comes back.
    var askedJobs = Object.keys(jobs).filter(function (k) { return !jobs[k].u && /^[a-z0-9][a-z0-9-]*$/.test(k); });
    if (askedJobs.length) rowsOf(askedJobs).then(function (rows) {
      openSet = Object.create(null);
      askedJobs.forEach(function (k) { openSet[k] = false; });
      // the town (24 Dec 2026): two openings of one caregiver job in two towns looked the same. Kept with the job, as a closed one has no answer.
      var towns = 0;
      rows.forEach(function (j) { openRow[j[0]] = j; openSet[j[0]] = j[31] || true; var r = jobs[j[0]], at = String(j[3] || '').slice(0, 60); if (r && at && r.p !== at) { r.p = at; towns++; } });
      // not a change by the person: it must not outdo a newer status or contact on another device (syncMark), so it is written without a mark
      if (towns) { jobsKeep.fresh(); put('hrn_jobs', jobs); Array.prototype.forEach.call(root.querySelectorAll('.trow[data-s] .main .js'), function (el) {
        var r = jobs[el.closest('[data-s]').dataset.s], t = el.textContent; if (!r || !r.p || r.u || t.indexOf(' · ' + r.p) >= 0) return;
        el.textContent = t.replace(r.c, function (m) { return m + ' · ' + r.p; });
      }); }
      Array.prototype.forEach.call(root.querySelectorAll('[data-s]'), function (row) {
        if (openSet[row.dataset.s] !== false) { if (openSet[row.dataset.s] > 1 && !row.matches('.mj-card')) row.querySelector('.main').insertAdjacentHTML('beforeend', listed(openSet[row.dataset.s])); return; }
        if (row.matches('.mj-card')) row.querySelector('.js').append(' · closed by the employer');
        else row.querySelector('.main').insertAdjacentHTML('beforeend', '<span class="pill warn">Closed by the employer</span>');
      });
      drawNudge(); drawCmp();
    }).catch(function () {});
    // Links from the builder and this page use the same route, including a second visit to the same fragment.
    var reveal = function () {
      var el = $(location.hash.slice(1)); if (!el || !root.contains(el)) return;
      for (var node = el; node !== root; node = node.parentElement) if (node.tagName === 'DETAILS') node.open = true;
      if (el.id === 'resumes' && $('cv-add')) { $('cv-add').open = true; el = $('cv-name'); }
      if (el.tagName === 'DETAILS') el = el.querySelector('summary');
      if (el.tabIndex < 0) el.tabIndex = -1;
      el.focus({ preventScroll: true }); el.scrollIntoView({ block: 'start' });
    };
    window.addEventListener('hashchange', reveal);
    root.addEventListener('click', function (ev) {
      var a = ev.target.closest('a');
      if (a && a.href === location.href && a.hash) requestAnimationFrame(reveal);
    });
    if (location.hash) requestAnimationFrame(reveal);
    var hiddenNote = $('mj-hidden'), hiddenCount = Object.keys(hidden).length, mutedCos = Object.keys(mute.c);
    if (hiddenNote && (hiddenCount || mutedCos.length || mute.w.length)) {
      hiddenNote.innerHTML = [hiddenCount ? hiddenCount + (hiddenCount === 1 ? ' job' : ' jobs') : '', mutedCos.length ? 'these companies: ' + mutedCos.map(esc).join(', ') : '',
        mute.w.length ? 'titles with: ' + mute.w.map(esc).join(', ') : ''].filter(Boolean).join('; ') + ' — hidden from your lists. <button class="linkbtn" id="mj-unhide" type="button">Show everything again</button>';
      hiddenNote.hidden = false;
      $('mj-unhide').addEventListener('click', function () { hiddenKeep.fresh(); Object.keys(hidden).forEach(function (k) { delete hidden[k]; }); hiddenKeep.save(); mute.c = {}; mute.w = []; set('hrn_mute', mute); hiddenNote.hidden = true; draw(); });
    }
    // your data: a copy to keep, a way to move it to another device, and a way to wipe it
    var KEYS = ['hrn_jobs', 'hrn_searches', 'hrn_follow', 'hrn_profile', 'hrn_mute', 'hrn_hidden', 'hrn_seen', 'hrn_resume', 'hrn_resume_set', 'hrn_resumes', 'hrn_alert_on', 'hrn_apply_never', 'hrn_apply_asked'], dataNote = $('mj-data-note'), fileIn = $('mj-file');
    if ($('mj-backup')) {
      $('mj-backup').addEventListener('click', function () {
        var data = {}; KEYS.forEach(function (k) { var v = get(k, null); if (v != null) data[k] = v; });
        var a = document.createElement('a');
        a.href = URL.createObjectURL(new Blob([JSON.stringify({ app: 'hiring-right-now', version: 1, saved: new Date().toISOString(), data: data })], { type: 'application/json' }));
        a.download = 'my-jobs-backup.json'; document.body.appendChild(a); a.click(); a.remove();
        dataNote.textContent = 'Backup downloaded. Keep the file somewhere safe: it holds your notes.';
      });
      $('mj-restore').addEventListener('click', function () { fileIn.click(); });
      fileIn.addEventListener('change', function () {
        var file = fileIn.files && fileIn.files[0]; if (!file) return;
        var reader = new FileReader();
        reader.onload = function () {
          try {
            var b = JSON.parse(String(reader.result));
            if (!b || b.app !== 'hiring-right-now' || !b.data || typeof b.data !== 'object') throw new Error('not a backup');
            var LISTS = { hrn_searches: 1, hrn_seen: 1, hrn_resumes: 1 };
            KEYS.forEach(function (k) {
              var v = b.data[k];
              if (v == null || typeof v !== 'object' || Array.isArray(v) !== !!LISTS[k]) return;      // wrong shape: leave what is there
              set(k, v);
            });
            location.reload();
          } catch (e) { dataNote.textContent = 'That file is not a backup from this site.'; }
        };
        reader.readAsText(file);
      });
      $('mj-erase').addEventListener('click', function () {
       // Everything of the visitor's goes, the record of what was changed when for the account copy too (hrn_sync_meta: the key of every saved
       // job, search and follow, 23 Dec 2026); kept are the sign-in, the theme and "do not count my visits", which hold nothing they saved.
       var signedIn = !!get('hrn_token', ''), KEEP = { hrn_token: 1, hrn_me_email: 1, hrn_me_conf: 1, hrn_known: 1, hrn_role: 1, hrn_theme: 1, hrn_nostats: 1, hrn_owner_key: 1 };
       sure($('mj-erase'), 'Erase everything this site keeps in this browser: saved jobs, applications, notes, searches, hidden items, your match profile, your resumes and what you typed into the tools? This cannot be undone.'
         + (signedIn ? ' Your account keeps its own copy of the lists and resumes, and it comes back here the next time this browser is in step with it. On the account page you can delete the resumes one by one, or the account with everything it holds.' : ''), 'Erase everything').then(function (ok) {
        if (!ok) return;
        try {
          Object.keys(localStorage).forEach(function (k) { if ((k.indexOf('hrn_') === 0 && !KEEP[k]) || KEYS.indexOf(k) >= 0) localStorage.removeItem(k); });
        } catch (e) {}
        location.reload();
       });
      });
    }

    var searches = get('hrn_searches', []), ssCounts = null, ssOpen = -1, ssMsg = '', ssApi = syncApi();
    // Letters with the new jobs of a saved search (strategy item 23, 23 Dec 2026): the same alert as the account's Job alerts and the forms under
    // the lists (server/src/alerts.js). Signed in with a confirmed address it starts at once (POST /api/me/alerts); otherwise the address gets a
    // link to confirm first (POST /api/alerts). The row keeps a note of it (mail: how often, the day, waiting for the link), synced with the list.
    // An alert knows words, kind of work, place, remote and pay; a search with none of the first three would send every new job, so it has no button.
    var SS_ALERT = { q: 1, cat: 1, loc: 1, remote: 1, sal: 1 }, SS_SKIP = { sort: 1, after: 1, count: 1, age: 1, page: 1, old: 1, any: 1, rc: 1 },
      SS_LOST = { lvl: 'the level', city: 'the city', perk: 'the benefit', kind: 'the kind of work', shift: 'the schedule', hybrid: 'hybrid', entry: 'entry-level', crypto: 'crypto' };
    var ssAlert = function (s) {
      var p = new URLSearchParams(s.qs || ''), a = { q: p.get('q') || '', cat: p.get('cat') || '', loc: p.get('loc') || '', remote: p.has('remote') ? '1' : '', sal: p.get('sal') || '' }, other = 0, lost = [];
      p.forEach(function (v, k) { if (v && !SS_ALERT[k] && !SS_SKIP[k]) { other++; if (SS_LOST[k]) lost.push(SS_LOST[k]); else if (k === 'etype' || k === 'skills' || k === 'co') lost.push(v.replace(/,/g, ', ')); } });
      return { a: a, lost: lost, ok: !!(a.q || a.cat || a.loc), other: other };
    };
    var ssDay = function (t) { try { return new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); } catch (e) { return ''; } };
    var ssMailForm = function (s, i) {
      var inn = syncOn(), em = get('hrn_me_email', ''), x = ssAlert(s);
      return '<li class="ss-mailf" data-i="' + i + '"><form novalidate><p class="ss-mh"><b>Email me the new jobs of this search</b>' + (inn && em ? ' at ' + esc(em) : '') + '<span class="js">' + esc(s.label) + '</span></p>' +
        (x.other ? '<p class="note">The letter follows the words, field, place, remote and pay of this search. It does not keep: ' + esc(x.lost.join(', ') || 'its other filters') + '.</p>' : '') +
        '<div class="ss-mrow">' + (inn ? '' : '<input type="email" name="email" required autocomplete="email" maxlength="254" placeholder="Your email" aria-label="Your email">') +
        '<select name="freq" aria-label="How often"><option value="daily">Daily</option><option value="weekly">Weekly</option></select>' +
        '<button class="btn primary" type="submit">' + (inn ? 'Start the letters' : 'Send me the link') + '</button><button class="btn ghost ss-mx" type="button">Cancel</button></div>' +
        // the stop is in every letter, not beside every job (23 Dec 2026: "jobs in a letter, each with a one-click stop" read as the latter)
        '<p class="note">' + (inn ? 'Up to 20 new jobs in a letter; every letter has a one-click stop. Your account lists this alert under Job alerts.' :
          'We send a link to confirm first, and nothing comes until you open it. Up to 20 new jobs in a letter; every letter has a one-click stop.') +
        ' <a href="' + P + '/privacy/#alerts">How we keep your address</a></p><p class="note" role="status" aria-live="polite" data-ss-out></p></form></li>';
    };
    var ssNote = document.createElement('p'); ssNote.id = 'ss-note'; ssNote.className = 'note ss-note'; ssNote.setAttribute('role', 'status'); ssNote.setAttribute('aria-live', 'polite');
    $('ss-list').parentNode.insertBefore(ssNote, $('ss-list').nextSibling);
    var drawSearches = function (counts) {           // counts: the new jobs of each saved search, as the server counted them
      if (counts) ssCounts = counts;
      $('ss-empty').hidden = searches.length > 0;
      $('ss-list').innerHTML = searches.map(function (s, i) {
        var fresh = '', n = ssCounts ? ssCounts[i] : null, m = s.mail, mail = '';
        if (n != null) fresh = n ? '<span class="pill ok">' + n.toLocaleString('en-US') + ' new</span>' : '<span class="pill">No new jobs</span>';
        if (m) mail = m.p ? '<span class="pill" title="We sent a link to confirm it">Email alert: link sent ' + esc(ssDay(m.at)) + '</span>'
          : '<a class="pill ok" href="' + P + '/account/#alerts">Emails ' + (m.f === 'weekly' ? 'weekly' : 'daily') + '</a>';
        else if (ssApi && ssAlert(s).ok) mail = '<button class="unsave ss-mail" type="button" aria-expanded="' + (ssOpen === i) + '">Email me new ones</button>';
        return '<li class="trow" data-i="' + i + '"><span class="ava" aria-hidden="true">' + fieldIcon('search') + '</span><div class="main"><a class="tt ss-open" href="' + P + '/jobs/?' + esc(s.qs) + '">' + esc(s.label) + '</a>' +
          '<span class="js">Saved search</span></div><div class="ctl">' + fresh + mail + '<button class="unsave ss-del" type="button">Remove</button></div></li>' + (ssOpen === i ? ssMailForm(s, i) : '');
      }).join('');
      ssNote.textContent = ssMsg; ssNote.hidden = !ssMsg;
    };
    drawSearches(null);
    $('ss-list').addEventListener('click', function (ev) {
      var row = ev.target.closest('[data-i]'); if (!row) return;
      var i = Number(row.getAttribute('data-i')), t = ev.target.classList;
      if (t.contains('ss-del')) {
        var had = searches[i] && searches[i].mail;
        searches.splice(i, 1); if (ssCounts) ssCounts.splice(i, 1); set('hrn_searches', searches); ssOpen = -1;
        ssMsg = had ? 'The search is gone from this list. Its letters go on until you stop them with the link in any letter' + (syncOn() ? ' or under Job alerts in your account.' : '.') : '';
        drawSearches(null);
      }
      else if (t.contains('ss-open')) { searches[i].seen = today(); set('hrn_searches', searches); }
      else if (t.contains('ss-mail')) {
        ssOpen = ssOpen === i ? -1 : i; ssMsg = ''; drawSearches(null);
        var f = $('ss-list').querySelector('.ss-mailf form'), el = f && (f.elements.email || f.elements.freq);
        if (el) try { el.focus({ preventScroll: true }); } catch (e) { el.focus(); }
        else $('ss-list').querySelector('[data-i="' + i + '"] .ss-mail').focus();
      }
      else if (t.contains('ss-mx')) { ssOpen = -1; drawSearches(null); $('ss-list').querySelector('[data-i="' + i + '"] .ss-mail').focus(); }
    });
    $('ss-list').addEventListener('submit', function (ev) {
      ev.preventDefault();
      var f = ev.target, li = f.closest('.ss-mailf'), s = li && searches[Number(li.getAttribute('data-i'))]; if (!s) return;
      var inn = syncOn(), out = f.querySelector('[data-ss-out]'), btn = f.querySelector('button[type=submit]'), b = ssAlert(s).a;
      b.freq = f.elements.freq.value === 'weekly' ? 'weekly' : 'daily';
      if (!inn) {
        var em = String(f.elements.email.value || '').trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(em)) { out.textContent = 'Enter your email address.'; f.elements.email.focus(); return; }
        b.email = em;
      }
      var hdr = { 'Content-Type': 'application/json' }; if (inn) hdr.Authorization = 'Bearer ' + get('hrn_token', '');
      btn.disabled = true; out.textContent = 'Sending…';
      fetch(ssApi + (inn ? '/api/me/alerts' : '/api/alerts'), { method: 'POST', headers: hdr, body: JSON.stringify(b) })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { ok: r.ok, d: d || {} }; }); })
        .then(function (x) {
          if (!x.ok) { out.textContent = x.d.message || 'The alert was not saved. Please try again.'; btn.disabled = false; return; }
          s.mail = { f: b.freq, at: Date.now(), p: inn ? 0 : 1 }; set('hrn_searches', searches);
          try { localStorage.setItem('hrn_alert_on', JSON.stringify({ at: Date.now() })); } catch (e) {}      // My jobs' "Get set up" ticks it
          drawSteps();
          ssOpen = -1;
          ssMsg = inn ? 'Done: the new jobs of “' + s.label.replace(/[“”"]/g, '') + '” come ' + b.freq + '. Change or stop it under Job alerts in your account.'
            : 'Check your inbox: we sent a link to ' + em + ' to confirm this alert. Nothing is sent until you open it.';
          drawSearches(null);
        }, function () { out.textContent = 'The alert could not be sent. Check the connection and try again.'; btn.disabled = false; });
    });
    var follows = get('hrn_follow', {}), fkeys = Object.keys(follows);
    var drawFollows = function (counts) {           // counts: company -> [new, open], as the server counted them
      $('fc-empty').hidden = fkeys.length > 0;
      $('fc-list').innerHTML = fkeys.map(function (k) {
        var fresh = '', c = counts && counts[k];
        if (c) fresh = (c[0] ? '<span class="pill ok">' + c[0].toLocaleString('en-US') + ' new</span>' : '') + '<span class="pill">' + c[1].toLocaleString('en-US') + ' open</span>';
        return '<li class="trow" data-k="' + esc(k) + '">' + avatar(follows[k].name, '', true) + '<div class="main"><a class="tt" href="' + P + '/companies/' + esc(k) + '/">' + esc(follows[k].name) + '</a>' +
          '<span class="js">Company you follow</span></div><div class="ctl">' + fresh + '<button class="unsave fc-del" type="button">Unfollow</button></div></li>';
      }).join('');
    };
    drawFollows(null);
    $('fc-list').addEventListener('click', function (ev) {
      if (!ev.target.classList.contains('fc-del')) return;
      var k = ev.target.closest('.trow').getAttribute('data-k');
      delete follows[k]; fkeys = Object.keys(follows); set('hrn_follow', follows); drawFollows(null);
    });
    // the counts come from the server, one small request each (the list of every job, 22 MB, was downloaded for them until 25 Nov 2026)
    var countOf = function (qs) { return listOf(qs + '&count=1').then(function (g) { return g.total; }, function () { return null; }); };
    if (searches.length) Promise.all(searches.map(function (s) {
      var qs = (s.qs || '').split('&').filter(function (x) { return x && !/^(?:sort|after|count)=/.test(x); }).join('&');
      return countOf((qs ? qs + '&' : '') + 'after=' + Number(s.seen || 0));
    })).then(drawSearches);
    if (fkeys.length) Promise.all(fkeys.slice(0, 40).map(function (k) {
      var co = 'co=' + encodeURIComponent(follows[k].name || '');
      return Promise.all([countOf(co + '&after=' + Number(follows[k].seen || 0)), countOf(co)]);
    })).then(function (all) { var out = {}; all.forEach(function (c, i) { if (c[1] != null) out[fkeys[i]] = [c[0] || 0, c[1]]; }); drawFollows(out); });
  }
})();

/* Pricing: one table for people looking for work, another for employers, and the figures under the switch for the side shown.
   Without this script both sides are shown, one after the other (the employers' figures stay hidden). */
(function () {
  var sw = document.getElementById('pswitch'); if (!sw) return;
  var a = document.getElementById('for-seekers'), b = document.getElementById('for-employers');
  function show(emp) {
    a.hidden = emp; b.hidden = !emp;
    [].forEach.call(document.querySelectorAll('.pside'), function (x) { x.hidden = (x.getAttribute('data-side') === 'e') !== emp; });   // the figures under the switch
    [].forEach.call(sw.querySelectorAll('button'), function (x) { x.setAttribute('aria-pressed', String((x.getAttribute('data-v') === 'e') === emp)); });
  }
  sw.hidden = false;
  sw.addEventListener('click', function (ev) {
    var t = ev.target.closest('button'); if (!t) return;
    var emp = t.getAttribute('data-v') === 'e'; show(emp);
    try { history.replaceState(null, '', emp ? '#employers' : location.pathname); } catch (e) {}
  });
  window.addEventListener('hashchange', function () { show(location.hash === '#employers'); });
  show(location.hash === '#employers');
})();

/* a resume read from a file, in the browser: <input type="file" data-into="id of a textarea">. A .docx is unzipped here (its
   word/document.xml), a PDF is read with pdf.js, fetched only when someone picks a PDF; a .txt is read as it is. The file never
   leaves the device; only the text is put into the box, where the person can check it before running the tool. */
(function () {
  var u16 = function (b, o) { return b[o] | (b[o + 1] << 8); };
  var u32 = function (b, o) { return (b[o] | (b[o + 1] << 8) | (b[o + 2] << 16)) + b[o + 3] * 16777216; };
  var inflate = async function (bytes) {
    var s = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    return new Uint8Array(await new Response(s).arrayBuffer());
  };
  var docx = async function (buf) {
    var b = new Uint8Array(buf), end = -1, i, k;
    for (i = b.length - 22; i >= Math.max(0, b.length - 66000); i--) if (u32(b, i) === 0x06054b50) { end = i; break; }
    if (end < 0) throw new Error('not a zip');
    var n = u16(b, end + 10), off = u32(b, end + 16);
    for (k = 0; k < n && u32(b, off) === 0x02014b50; k++) {
      var method = u16(b, off + 10), size = u32(b, off + 20), nl = u16(b, off + 28), xl = u16(b, off + 30), cl = u16(b, off + 32), lho = u32(b, off + 42);
      if (new TextDecoder().decode(b.subarray(off + 46, off + 46 + nl)) === 'word/document.xml') {
        var start = lho + 30 + u16(b, lho + 26) + u16(b, lho + 28), data = b.subarray(start, start + size);
        var xml = new TextDecoder().decode(method === 8 ? await inflate(data) : data);
        return xml.replace(/<w:tab\/>/g, '\t').replace(/<w:br[^>]*\/>/g, '\n').replace(/<\/w:p>/g, '\n').replace(/<[^>]+>/g, '')
          .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&').replace(/\n{3,}/g, '\n\n').trim();
      }
      off += 46 + nl + xl + cl;
    }
    throw new Error('no document.xml');
  };
  var PDFJS = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/';
  var pdfjs = function () {
    return new Promise(function (ok, no) {
      if (window.pdfjsLib) return ok(window.pdfjsLib);
      var s = document.createElement('script'); s.src = PDFJS + 'pdf.min.js';
      s.onload = function () { window.pdfjsLib.GlobalWorkerOptions.workerSrc = PDFJS + 'pdf.worker.min.js'; ok(window.pdfjsLib); };
      s.onerror = no; document.head.appendChild(s);
    });
  };
  var pdf = async function (buf) {
    var lib = await pdfjs(), doc = await lib.getDocument({ data: buf }).promise, out = [], p;
    for (p = 1; p <= doc.numPages; p++) {
      var items = (await (await doc.getPage(p)).getTextContent()).items, line = '', lastY = null;
      items.forEach(function (it) {
        var y = it.transform[5];
        if (lastY !== null && Math.abs(y - lastY) > 2) { out.push(line); line = ''; }
        line += (line && !/\s$/.test(line) && !/^\s/.test(it.str) ? ' ' : '') + it.str; lastY = y;
        if (it.hasEOL) { out.push(line); line = ''; lastY = null; }
      });
      if (line) out.push(line);
      out.push('');
    }
    return out.join('\n').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
  };
  document.addEventListener('change', async function (ev) {
    var inp = ev.target;
    if (!inp.matches || !inp.matches('input[type=file][data-into]')) return;
    var f = inp.files && inp.files[0], box = document.getElementById(inp.getAttribute('data-into')), wrap = inp.closest('.tl-file'), msg = wrap && wrap.querySelector('.tl-fmsg');
    if (!f || !box) return;
    var say = function (t) { if (msg) msg.textContent = t; };
    say('Reading ' + f.name + '…');
    try {
      var buf = await f.arrayBuffer(), nm = f.name.toLowerCase(), text;
      if (/\.docx$/.test(nm)) text = await docx(buf);
      else if (/\.pdf$/.test(nm)) text = await pdf(buf);
      else text = new TextDecoder().decode(buf);
      if (!text || text.length < 20) throw new Error('no text');
      box.value = text; box.dispatchEvent(new Event('input', { bubbles: true }));
      say('Read ' + f.name + ' in your browser; nothing was uploaded. Check the text below, then run the check.');
    } catch (e) { say('This file could not be read here (a scanned PDF has no text to read). Copy the text from it and paste it below.'); }
    inp.value = '';
  });
})();

/* a letter template as a file: <button data-doc="id of the element" data-name="file name"> downloads a Word file made in the browser,
   <button data-pdf="id"> opens the letter alone in a print window, where "Save as PDF" is a printer. Nothing is sent anywhere. */
(function () {
  var esc = function (x) { return x.replace(/[&<>]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]; }); };
  var body = function (text) {
    return text.replace(/\r/g, '').split(/\n{2,}/).map(function (p) { return '<p>' + esc(p).replace(/\n/g, '<br>') + '</p>'; }).join('');
  };
  var css = 'body{font-family:Calibri,Arial,sans-serif;font-size:11pt;line-height:1.45;max-width:640px;margin:40px auto;color:#111}p{margin:0 0 12pt}';
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('[data-doc],[data-pdf]') : null; if (!b) return;
    var src = document.getElementById(b.getAttribute('data-doc') || b.getAttribute('data-pdf')); if (!src) return;
    var text = src.textContent, name = (b.getAttribute('data-name') || 'letter').replace(/[^a-z0-9-]+/gi, '-');
    if (b.hasAttribute('data-doc')) {
      var html = '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:w="urn:schemas-microsoft-com:office:word"><head><meta charset="utf-8"><title>' + esc(name) + '</title><style>' + css + '</style></head><body>' + body(text) + '</body></html>';
      var a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(['\ufeff' + html], { type: 'application/msword' }));
      a.download = name + '.doc'; document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 60000);   // an iPhone asks "Do you want to download…?" first, and a file taken back after a second failed when the answer took longer (23 Dec 2026)
    } else {
      var w = window.open('', '_blank'); if (!w) return;
      w.document.write('<!doctype html><html><head><meta charset="utf-8"><title>' + esc(name) + '</title><style>' + css + '@media print{body{margin:0 auto}}</style></head><body>' + body(text) + '</body></html>');
      w.document.close(); w.focus(); setTimeout(function () { w.print(); }, 250);
    }
  });
})();

/* a "copy" button for a sentence or a block of text on the page: <button data-clip="id of the element"> */
(function () {
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('[data-clip]') : null; if (!b) return;
    var src = document.getElementById(b.getAttribute('data-clip')); if (!src) return;
    var text = 'value' in src ? src.value : src.textContent, old = b.textContent;
    if (!b.hasAttribute('data-raw')) text = text.replace(/\s+/g, ' ').trim();
    var done = function () { b.textContent = 'Copied'; setTimeout(function () { b.textContent = old; }, 1600); };
    var pick = function () { var r = document.createRange(); r.selectNodeContents(src); var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r); };
    if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, pick); else pick();
  });
})();

/* job page: how this job fits the visitor (rewritten 27 Nov 2026 on the rules of For you, HRN.fitOf; it had its own copy of them). Its marks
   (Fits you 4/5, New today, Past H-1B filings), each answer with a tick, a question mark or a cross and the reason, and the posting's skills as
   "you have" and "missing", with the resume checker one click away when some are missing. The card is drawn at once, a row per answer, and
   filled when this job's row comes from our server, so it keeps its height. Without a profile: one quiet line that asks for the six answers. */
(function () {
  var H = window.HRN, save = document.getElementById('save'), help = document.querySelector('.rmbox') || document.getElementById('apply');
  if (!H || !save || !help || !H.fitMine) return;
  var me = H.fitMine(), slug = save.getAttribute('data-slug'), P = H.base, esc = H.esc;
  if (!me) return;
  var ask = document.querySelector('.jhelp .fitask'); if (ask) ask.remove();
  var A = me.A, tagsEl = document.getElementById('match'), tags = tagsEl ? (tagsEl.getAttribute('data-tags') || '').split('|').filter(Boolean) : [];
  var LBL = { work: 'Work', level: 'Level', place: 'Place', etype: 'Type', shift: 'Shift', pay: 'Pay', skills: 'Skills' }, SIGN = { '1': 'y', '0': 'q', '-1': 'n' };
  var asked = [A.cats.length || A.roles.length ? 'work' : '', A.exp !== '' ? 'level' : '', A.where || A.slug ? 'place' : '', A.etype ? 'etype' : '', A.shift.length ? 'shift' : '', A.pay || A.nopay ? 'pay' : '', A.skills.length ? 'skills' : ''].filter(Boolean);
  var rowsHtml = function (bits) {
    return bits.map(function (b) { return '<li class="' + (SIGN[b[0]] || 'q') + '"><b>' + LBL[b[2]] + '</b><span>' + esc(b[1]) + '</span></li>'; }).join('');
  };
  var chips = function (list) {
    if (!list.length) return '';
    var known = A.skills.length > 0, miss = list.filter(function (t) { return !A.set[t]; });
    return '<p class="fit-k">' + (known ? 'Skills this job names: ' + (list.length - miss.length) + ' of ' + list.length + ' are yours' : 'Skills this job names') + '</p><p class="fit-chips">' +
      list.map(function (t) { return known ? (A.set[t] ? '<span class="chip have" title="You have it">✓ ' + esc(t) + '</span>' : '<span class="chip miss" title="Missing from your skills">' + esc(t) + '</span>') : '<span class="chip">' + esc(t) + '</span>'; }).join('') + '</p>' +
      (!known ? '<p class="note"><a href="' + P + '/my-jobs/#resumes">Add a resume</a> to see which of them you have.</p>'
        : miss.length ? '<p class="fit-go"><a class="btn ghost sm" href="' + P + '/tools/resume-match/#job=' + encodeURIComponent(slug) + '">Tailor your resume for this job</a></p>' : '');
  };
  var box = document.createElement('div');
  box.className = 'jcard jfit'; box.id = 'fit'; box.setAttribute('aria-live', 'polite');
  box.innerHTML = '<p class="jcard-h">How this job fits you</p><p class="fit-top"><span class="pill fitb wait">Checking…</span></p>' +
    '<ul class="fit-rows">' + rowsHtml(asked.map(function (q) { return [0, '…', q]; })).replace(/class="q"/g, 'class="w"') + '</ul>' + chips(tags) +
    '<p class="fit-more"><a href="' + P + '/for-you/">' + (asked.length < 5 ? 'Answer the other ' + (6 - asked.length) + ' questions' : 'Change your answers') + '</a>' +
    (me.cv ? ' · skills from your resume “' + esc(me.cv.name || 'Primary') + '”, <a href="' + P + '/my-jobs/#resumes">My jobs</a>' : '') + '</p>';
  var dec = document.querySelector('.jv .jdec') || document.querySelector('.jv .jhelp');
  if (dec && dec.parentNode) dec.parentNode.insertBefore(box, dec.nextSibling); else help.parentNode.insertBefore(box, help.nextSibling);
  // on a phone the card stands after the posting; a line under Apply gives the marks and leads to it
  var line = null;
  var act = document.querySelector('.jv .jact');
  if (act || dec) {
    line = document.createElement('a'); line.className = 'fit1'; line.href = '#fit'; line.innerHTML = '<span class="pill fitb wait">Checking how this job fits you…</span>';
    if (act) act.parentNode.insertBefore(line, act.nextSibling); else dec.appendChild(line);
  }
  Promise.all([H.fitReady(), H.rowsOf([slug])]).then(function (a) {
    var m2 = a[0], j = a[1][0];
    if (!m2 || !j) throw new Error('no row');
    A = m2.A;
    var w = H.fitOf(j, A), marks = H.fitBadges(j, A, m2.h1b, Date.now(), 3);
    var pill = function (b) {
      return b[0].indexOf('h1b') >= 0 ? '<a class="pill ' + b[0] + '" href="' + P + '/perks/visa-sponsorship/" title="' + esc(b[2]) + '">' + esc(b[1]) + '</a>'
        : '<span class="pill ' + b[0] + '" title="' + esc(b[2]) + '">' + esc(b[1]) + '</span>';
    };
    box.querySelector('.fit-top').innerHTML = marks.map(pill).join('') + (A.n < 2 ? '<span class="note">' + w.ok + ' of ' + w.n + (w.n === 1 ? ' answer fits' : ' answers fit') + '</span>' : '');
    box.querySelector('.fit-rows').innerHTML = rowsHtml(w.bits);
    var ch = box.querySelectorAll('.fit-k, .fit-chips, .fit-go, .fit-chips + .note');
    if (!tags.length && j[7].length) {              // the page names no skills of its own: the row's
      Array.prototype.forEach.call(ch, function (el) { el.remove(); });
      box.querySelector('.fit-rows').insertAdjacentHTML('afterend', chips(j[7]));
    }
    if (line) line.innerHTML = marks.slice(0, 2).map(function (b) { return '<span class="pill ' + b[0] + '">' + esc(b[1]) + '</span>'; }).join('') + '<span class="fit1-go">See why</span>';
  }).catch(function () {
    box.querySelector('.fit-top').innerHTML = '<span class="note">This job could not be checked right now. Reload the page to try again.</span>';
    box.querySelector('.fit-rows').innerHTML = '';
    if (line) line.remove();
  });
})();


/* "Email me new jobs" on the search page jumps to the alert form: put the cursor in the email field, so the visitor can type at once
   (on a phone the keyboard opens), instead of finding the field after the jump. */
(function () {
  // A link to /jobs/#alert-search-h (the Email alerts menu entry, /alerts/, /job-alerts/ ...) landed at the top of the page: the alert form is
  // below a long list, and the browser's own jump ran before the list was drawn (and the search page rewrote the address without the #).
  // Jump again once the list has settled, unless the visitor has started to scroll or touch the page themselves.
  if (location.hash === '#alert-search-h') {
    var mine = false;
    ['wheel', 'touchmove', 'keydown', 'mousedown'].forEach(function (ev) { window.addEventListener(ev, function () { mine = true; }, { passive: true, once: true }); });
    var hop = function () {
      var t = document.getElementById('alert-search-h');
      if (!t || mine) return;
      t.scrollIntoView();
    };
    [300, 1200, 3000].forEach(function (ms) { setTimeout(hop, ms); });
  }
  var a = document.getElementById('alert-jump');
  if (!a) return;
  a.addEventListener('click', function () {
    var f = document.querySelector('form[data-alert-search]'), em = f && f.elements.email;
    if (!em) return;
    setTimeout(function () { try { em.focus({ preventScroll: true }); } catch (e) { em.focus(); } }, 400);
  });
})();


/* ---------- job alerts: "Email me new jobs like these" (alert_form in build.py, server/src/alerts.js) ----------
   Sends the form as JSON and writes the answer under it; without this script the form posts itself and the API answers with a page.
   On the search page the current search is copied into the form first, so the alert is the search the visitor is looking at. */
(function () {
  var forms = document.querySelectorAll('form[data-alert]');
  for (var i = 0; i < forms.length; i++) (function (f) {
    // on a phone a list shows only the button "Email me new jobs" (style.css, "Lists"); once pressed, the form stays open
    if (f.closest('.lalert')) f.addEventListener('focusin', function () { f.closest('.lalert').classList.add('open'); });
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (f.hasAttribute('data-alert-search')) {
        var p = new URLSearchParams(location.search), set = function (k, v) { var el = f.elements[k]; if (el) el.value = v; };
        set('q', p.get('q') || ''); set('cat', p.get('cat') || ''); set('loc', p.get('loc') || ''); set('remote', p.has('remote') ? '1' : ''); set('sal', p.get('sal') || '');
      }
      var out = f.querySelector('[data-alert-out]'), btn = f.querySelector('button[type=submit]'), data = {};
      new FormData(f).forEach(function (v, k) { data[k] = String(v); });
      btn.disabled = true; out.textContent = 'Sending…';
      fetch(f.action, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (x) {
          out.textContent = x.d.message || (x.ok ? 'Done.' : 'The alert was not saved. Please try again.');
          if (x.ok) try { localStorage.setItem('hrn_alert_on', JSON.stringify({ at: Date.now() })); } catch (e) {}      // My jobs' "Get set up" ticks it (no address is kept here)
          if (x.ok && f.elements.email) f.elements.email.value = '';
        })
        .catch(function () { out.textContent = 'The alert could not be sent. Check the connection and try again.'; })
        .then(function () { btn.disabled = false; });
    });
  })(forms[i]);
})();

// "On this page": mark the section being read (long article pages, wide screens only)
(function () {
  var toc = document.querySelector('.toc');
  if (!toc || !('IntersectionObserver' in window)) return;
  var links = [].slice.call(toc.querySelectorAll('li a')), byId = {};
  links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (en) {
      if (!en.isIntersecting) return;
      links.forEach(function (a) { a.classList.remove('on'); });
      var a = byId[en.target.id]; if (a) a.classList.add('on');
    });
  }, { rootMargin: '-90px 0px -65% 0px' });
  Object.keys(byId).forEach(function (id) { var el = document.getElementById(id); if (el) io.observe(el); });
})();

// the account in the header: "Sign in" for everyone, and once signed in a round button with the first letter and a menu.
// The menu follows the side the person uses (hrn_role: a job seeker sees resumes, saved jobs and alerts; an employer sees their jobs,
// posting, promotion and billing). It is drawn again whenever the sign-in or the side changes: the account page says so with the event
// "hrn:auth", another tab of the site through the "storage" event. Signing out puts "Sign in" back at once, without loading a page.
(function () {
  var a = document.getElementById('hsign');
  if (!a) return;
  var api = (a.getAttribute('data-api') || '').replace(/\/+$/, ''), base = (window.HRN && window.HRN.base) || '';
  if (window.HRN) window.HRN.api = api;                 // for the pages that keep something in the account (the resume builder)
  var get = function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
  var acc = base + '/account/', wrap = null;
  var MENU = {
    seeker: [[acc + '#overview', 'Your account'], [acc + '#resumes', 'Resumes'], [base + '/my-jobs/', 'Saved jobs and applications'], [acc + '#alerts', 'Job alerts'], [acc + '#settings', 'Settings']],
    employer: [[acc + '#overview', 'Your account'], [acc + '#jobs', 'Your jobs'], [acc + '#post', 'Post a job'], [acc + '#promote', 'Promote a job'], [acc + '#company', 'Company page'], [acc + '#billing', 'Billing'], [acc + '#settings', 'Settings']]
  };
  // while everything is free (<html data-free>): no promotion and no billing in the employer's menu
  if (document.documentElement.getAttribute('data-free') === '1') MENU.employer = MENU.employer.filter(function (x) { return !/#(promote|billing)$/.test(x[0]); });
  var close = function () { if (!wrap) return; wrap.querySelector('.hacc-m').hidden = true; wrap.querySelector('.hacc-b').setAttribute('aria-expanded', 'false'); };
  function paint() {
    var token = get('hrn_token'), email = get('hrn_me_email') || '', role = get('hrn_role') === 'employer' ? 'employer' : 'seeker';
    if (!token) { if (wrap) { wrap.replaceWith(a); wrap = null; } return; }      // signed out: the link "Sign in" is back as it was
    var w = document.createElement('div'); w.className = 'hacc';
    w.innerHTML = '<button class="hacc-b" type="button" aria-haspopup="true" aria-expanded="false" aria-label="Your account">' +
      (email ? email.charAt(0).toUpperCase() : '•') + '</button><div class="hacc-m" role="menu" hidden>' +
      '<p class="hacc-e">' + (email ? '<b>' + email.replace(/[<>&"]/g, '') + '</b>' : '') + '<span>' + (role === 'employer' ? 'Employer account' : 'Job seeker account') + '</span></p>' +
      MENU[role].map(function (x) { return '<a role="menuitem" href="' + x[0] + '">' + x[1] + '</a>'; }).join('') +
      '<button role="menuitem" type="button" class="hacc-out">Sign out</button></div>';
    (wrap || a).replaceWith(w); wrap = w;
    var b = w.querySelector('.hacc-b'), m = w.querySelector('.hacc-m');
    b.addEventListener('click', function (ev) { ev.stopPropagation(); m.hidden = !m.hidden; b.setAttribute('aria-expanded', String(!m.hidden)); });
    m.addEventListener('click', function (ev) { if (ev.target.tagName === 'A') close(); });      // a part of the account page that is open already: the menu must not stay over it
    w.querySelector('.hacc-out').addEventListener('click', function () {
      if (document.getElementById('acc')) { close(); document.dispatchEvent(new CustomEvent('hrn:signout')); return; }      // on the account page the page itself signs out and shows the form
      fetch(api + '/api/auth/logout', { method: 'POST', headers: { Authorization: 'Bearer ' + token } }).catch(function () {});
      try { localStorage.setItem('hrn_token', '""'); localStorage.setItem('hrn_me_email', '""'); } catch (e) {}
      paint();
      try { document.dispatchEvent(new CustomEvent('hrn:auth')); } catch (e) {}
    });
  }
  document.addEventListener('click', function (ev) { if (wrap && !wrap.contains(ev.target)) close(); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && wrap && !wrap.querySelector('.hacc-m').hidden) { close(); wrap.querySelector('.hacc-b').focus(); } });
  document.addEventListener('hrn:auth', paint);
  window.addEventListener('storage', function (ev) { if (!ev.key || ev.key === 'hrn_token' || ev.key === 'hrn_role' || ev.key === 'hrn_me_email') paint(); });
  paint();
})();

/* Swipe through jobs (/swipe/, plan item 4.30, 20 Nov 2026): one card at a time, newest first; the visitor's field first when For you
   has their answers, with how many of them fit. Save puts the job in My jobs (hrn_jobs), Pass keeps it out of this page (hrn_swiped).
   Touch: drag the card right or left; keys: → and ←. Nothing is sent anywhere. */
(function () {
  var H = window.HRN, box = document.getElementById('swipe');
  if (!H || !box) return;
  var P = H.base, esc = H.esc, pri = H.cvPrimary ? H.cvPrimary() : null, A = H.fitAnswers(H.get('hrn_profile', null) || {}, { extra: pri ? pri.skills : [] });
  var queue = [], i = 0, done = 0;
  function fit(j) {                // [answers that fit, answers given], by the rules of For you (HRN.fitOf)
    var w = H.fitOf(j, A);
    return [w.ok, w.n];
  }
  function draw() {
    var j = queue[i];
    if (!j) { box.innerHTML = '<div class="swcard end"><p><b>That is all for now.</b> ' + done + ' looked at. New jobs arrive through the day.</p><p><a class="btn primary" href="' + P + '/my-jobs/">Open My jobs</a></p></div>'; return; }
    var f = fit(j), pills = (j[4] ? '<span class="pill ok">Remote</span>' : j[25] ? '<span class="pill">Hybrid</span>' : '') + (j[6] ? '<span class="pill">' + esc(j[6]) + '</span>' : '');
    box.innerHTML = '<div class="swcard" id="swcard" tabindex="0">' +
      (f[1] ? '<p class="swfit"><b>' + f[0] + ' of ' + f[1] + '</b> of your answers fit</p>' : '') +
      '<h2><a href="' + P + '/job/' + j[0] + '/">' + esc(j[1]) + '</a></h2><p class="swco">' + esc(j[2]) + (j[3] ? ' · ' + esc(j[3]) : '') + '</p>' +
      '<p class="swpay">' + (j[8] ? esc(H.payShown(j[8])) : 'Pay not stated') + '</p><p class="pills">' + pills + '</p>' +
      (j[7].length ? '<p class="swtags">' + j[7].slice(0, 8).map(function (t) { return '<span>' + esc(t) + '</span>'; }).join('') + '</p>' : '') +
      '<p class="swact"><button class="btn ghost" type="button" data-sw="pass">← Pass</button><a class="btn ghost" href="' + P + '/job/' + j[0] + '/">Open</a><button class="btn primary" type="button" data-sw="save">Save →</button></p>' +
      '<p class="note">' + (queue.length - i - 1).toLocaleString('en-US') + ' more after this one.</p></div>';
    var card = document.getElementById('swcard'), x0 = null, dx = 0;
    card.addEventListener('pointerdown', function (ev) { if (ev.target.closest('a,button')) return; x0 = ev.clientX; dx = 0; card.setPointerCapture(ev.pointerId); });
    card.addEventListener('pointermove', function (ev) { if (x0 === null) return; dx = ev.clientX - x0; card.style.transform = 'translateX(' + dx + 'px) rotate(' + dx / 30 + 'deg)'; });
    card.addEventListener('pointerup', function () { if (x0 === null) return; x0 = null; if (Math.abs(dx) > 90) act(dx > 0 ? 'save' : 'pass'); else card.style.transform = ''; });
  }
  function act(what) {
    var j = queue[i]; if (!j) return;
    if (what === 'save') { var mine = H.get('hrn_jobs', {}) || {}; if (!mine[j[0]]) mine[j[0]] = { t: j[1], c: j[2], st: 'saved', at: Date.now(), note: '' }; H.set('hrn_jobs', mine); }
    var sw = H.get('hrn_swiped', {}) || {}; sw[j[0]] = 1; var ks = Object.keys(sw); if (ks.length > 5000) ks.slice(0, ks.length - 5000).forEach(function (k) { delete sw[k]; }); H.set('hrn_swiped', sw);
    i++; done++; draw();
  }
  box.addEventListener('click', function (ev) { var b = ev.target.closest('[data-sw]'); if (b) act(b.getAttribute('data-sw')); });
  document.addEventListener('keydown', function (ev) { if (ev.target.closest && ev.target.closest('input,textarea,select')) return; if (ev.key === 'ArrowRight') act('save'); else if (ev.key === 'ArrowLeft') act('pass'); });
  var reset = document.getElementById('swipe-reset');
  if (reset) reset.addEventListener('click', function () { H.set('hrn_swiped', {}); location.reload(); });
  H.load().then(function (rows) {
    var mine = H.get('hrn_jobs', {}) || {}, sw = H.get('hrn_swiped', {}) || {}, hid = H.get('hrn_hidden', {}) || {};
    var once = {};          // one card for a role a company posts in many places, as the lists show it
    queue = rows.filter(function (j) { var k = (j[1] + '|' + j[2]).toLowerCase(); if (once[k]) return false; once[k] = 1; return !j[22] && !mine[j[0]] && !sw[j[0]] && !hid[j[0]]; })
      .map(function (j) { var f = fit(j); return [j, f[1] ? f[0] / f[1] : 0]; })
      .sort(function (a, b) { return (b[1] >= 0.6) - (a[1] >= 0.6) || (b[0][16] || 0) - (a[0][16] || 0); })
      .map(function (x) { return x[0]; }).slice(0, 500);
    draw();
  }).catch(function () { box.innerHTML = '<p class="note">The jobs could not be loaded. Try again in a minute.</p>'; });
})();

/* The footer's groups of links (26 Nov 2026) are <details>, open in the HTML so every link is there without JavaScript. On a phone they
   start closed, one row of 52 px each, and open on a tap; on a wider screen they stay open as columns (their row names are hidden there).
   Turning a phone from portrait to landscape past 720 px opens them again. */
(function () {
  var gs = document.querySelectorAll('footer details.fgrp');
  if (!gs.length || !window.matchMedia) return;
  var mq = window.matchMedia('(max-width: 720px)');
  function fit() { for (var i = 0; i < gs.length; i++) gs[i].open = !mq.matches; }
  fit();
  if (mq.addEventListener) mq.addEventListener('change', fit); else if (mq.addListener) mq.addListener(fit);
})();

/* A salary in the visitor's own currency (plan item 4.25, 20 Nov 2026): an element with data-usd gets "about €148K a year", from the
   ECB euro reference rates in /data/fx.json and the country of the device's time zone (/data/geo.json, as "near you" uses). Nothing
   is shown for a visitor in the United States, or when either file is missing. */
(function () {
  var els = document.querySelectorAll('[data-usd]'); if (!els.length || !window.fetch) return;
  var P = (window.HRN && window.HRN.base) || '';
  var EUR = 'AT BE HR CY EE FI FR DE GR IE IT LV LT LU MT NL PT SK SI ES BG'.split(' ');
  var CUR = { GB: 'GBP', CH: 'CHF', SE: 'SEK', NO: 'NOK', DK: 'DKK', PL: 'PLN', CZ: 'CZK', HU: 'HUF', RO: 'RON', IS: 'ISK', TR: 'TRY', AU: 'AUD', CA: 'CAD', NZ: 'NZD', JP: 'JPY',
              CN: 'CNY', HK: 'HKD', SG: 'SGD', KR: 'KRW', IN: 'INR', ID: 'IDR', MY: 'MYR', PH: 'PHP', TH: 'THB', IL: 'ILS', MX: 'MXN', BR: 'BRL', ZA: 'ZAR' };
  Promise.all([fetch(P + '/data/fx.json').then(function (r) { return r.ok ? r.json() : null; }), fetch(P + '/data/geo.json').then(function (r) { return r.ok ? r.json() : null; })]).then(function (a) {
    var fx = a[0], G = a[1]; if (!fx || !G) return;
    var tz = ''; try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
    var code = (window.HRN && window.HRN.get('hrn_place', '')) || G.tz[tz] || '', cur = EUR.indexOf(code) >= 0 ? 'EUR' : CUR[code];
    var rate = cur && fx.per_usd[cur]; if (!rate) return;
    // the page is in English: €197K, not 197 тыс. €
    var fmt = function (v) { try { return new Intl.NumberFormat('en-US', { style: 'currency', currency: cur, notation: 'compact', maximumFractionDigits: 0 }).format(v); } catch (e) { return Math.round(v / 1000) + 'K ' + cur; } };
    Array.prototype.forEach.call(els, function (el) {
      var usd = Number(el.getAttribute('data-usd')); if (!usd) return;
      el.textContent = 'In your currency: about ' + fmt(usd * rate) + ' a year at the median (European Central Bank reference rate of ' + fx.date + '; employers set pay in their own currency, so read it as a guide).';
      el.hidden = false;
    });
  }).catch(function () {});
})();

/* Placeholders that do not fit a narrow field ("Type a word, for example vesting or…") are cut by the browser mid-word.
   Where the text is wider than the field, use the longest shorter wording that fits: "…, e.g. vesting", then the part before the example,
   then the list cut at a comma. The full text comes back on a wide screen. */
(function () {
  // Sizes come from a ResizeObserver, which reports them after the browser's own layout. Reading clientWidth on load forced a layout
  // of the whole page: about 250 ms of a phone's main thread on the home page (24 Nov 2026).
  if (!window.ResizeObserver) return;
  var cv = null;            // made on first need: most placeholders fit
  function variants(t) {
    var out = [t], m = t.match(/^(.*?)[,:]?\s+(?:for example|e\.g\.)\s+(.+)$/i);
    if (m) {
      var first = m[2].split(/\s+or\s+|,\s*/)[0];
      out.push(m[1] + ', e.g. ' + first, m[1]);
      // a field too narrow even for the lead-in (a phone's search box shows 17 letters): keep the example, which says what to type
      var ex = m[2].split(/\s+/);
      for (var j = Math.min(ex.length, 4); j >= 1; j--) out.push('e.g. ' + ex.slice(0, j).join(' '));
      out.push(m[1].split(',')[0] + '…');      // last resort on a 360 px phone, where even "e.g. remote" was cut at the edge (19 Dec 2026)
    }
    var parts = t.replace(/…$/, '').split(', ');
    for (var i = parts.length - 1; i >= 1; i--) out.push(parts.slice(0, i).join(', ') + '…');
    var w = parts[0].split(' ');
    for (var k = w.length - 1; k >= 2; k--) out.push(w.slice(0, k).join(' ') + '…');
    return out;
  }
  function fitOne(inp, room) {
    var full = inp.getAttribute('data-ph') || inp.getAttribute('placeholder');
    if (!full || room < 60) return;
    if (!inp.getAttribute('data-ph')) inp.setAttribute('data-ph', full);
    var cs = getComputedStyle(inp), pick = full;
    room = Math.min(room, inp.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight));   // the box the text really has (a search field keeps more room back than its content box says)
    if (full.length * parseFloat(cs.fontSize) * 0.62 > room) {        // may not fit: measure the wordings
      if (!cv) cv = document.createElement('canvas').getContext('2d');
      cv.font = cs.font;
      var v = variants(full); pick = v[v.length - 1];
      for (var i = 0; i < v.length; i++) if (cv.measureText(v[i]).width <= room - 3) { pick = v[i]; break; }
    }
    if (inp.getAttribute('placeholder') !== pick) inp.setAttribute('placeholder', pick);
  }
  var ro = new ResizeObserver(function (entries) { entries.forEach(function (en) { fitOne(en.target, en.contentRect.width); }); });
  function watch() {
    Array.prototype.forEach.call(document.querySelectorAll('input[placeholder],input[data-ph]'), function (inp) {
      if (!inp.hasAttribute('data-ph-w')) { inp.setAttribute('data-ph-w', ''); ro.observe(inp); }
    });
  }
  watch();
  window.addEventListener('load', watch);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () {     // the web font changes the widths: measure again
    Array.prototype.forEach.call(document.querySelectorAll('input[data-ph-w]'), function (inp) { ro.unobserve(inp); ro.observe(inp); });
  });
})();

/* ---------- the site's own visit statistics (POST /api/public/ev in server/src/worker.js; the owner's page /stats/) ----------
   Anonymous and without cookies: a random id for this tab in sessionStorage (gone when the tab closes), nothing else. A visit is
   reported only after the first move of the mouse, scroll, key, touch, or 15 seconds with the tab in view, so scripts that load pages
   without a person mostly never start one. Reported: the page, where the visit came from (the referring site and utm), the language,
   clicks on Apply (company and the employer's host), searches and the result opened, buttons, links to other sites, job alerts asked
   for, resumes downloaded. Never what is typed into a form or a tool. The owner's browser leaves itself out once it opens /stats/.
   What it means for visitors is on the privacy page ("Counting visits"). */
(function () {
  // once someone is signed in the header has swapped #hsign for the account button: its address is then in HRN.api (23 Dec 2026)
  var a = document.getElementById('hsign'), api = ((a && a.getAttribute('data-api')) || (window.HRN && window.HRN.api) || '').replace(/\/+$/, '');
  if (!api || !navigator.sendBeacon || /bot|crawl|spider|headless|lighthouse|pagespeed/i.test(navigator.userAgent) || navigator.webdriver) return;
  var ss, v, started;
  try { if (localStorage.getItem('hrn_nostats') === '1') return; ss = window.sessionStorage; v = ss.getItem('hrn_v'); started = ss.getItem('hrn_vs') === '1'; } catch (e) { return; }
  if (!v || !/^[a-z0-9]{8,32}$/.test(v)) {
    v = ''; var r = new Uint8Array(10); (window.crypto || window.msCrypto).getRandomValues(r);
    for (var i = 0; i < r.length; i++) v += ('0' + r[i].toString(16)).slice(-2);
    try { ss.setItem('hrn_v', v); ss.setItem('hrn_vs', ''); } catch (e) {}
    started = false;
  }
  var path = location.pathname, queue = [], q = new URLSearchParams(location.search), words = (q.get('q') || '').trim().slice(0, 100);
  function beacon(d) { try { navigator.sendBeacon(api + '/api/public/ev', JSON.stringify(d)); } catch (e) {} }
  function send(k, extra) {
    var d = { v: v, k: k, p: path };
    for (var x in extra) if (extra[x]) d[x] = String(extra[x]).slice(0, 200);
    if (started) beacon(d); else queue.push(d);
  }
  function start() {
    if (started) return;
    started = true;
    try { ss.setItem('hrn_vs', '1'); } catch (e) {}
    var u = {}; ['source', 'medium', 'campaign'].forEach(function (n) { var x = q.get('utm_' + n); if (x) u[n] = x.slice(0, 60); });
    var app = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone ? 'app' : 'browser';
    beacon({ v: v, k: 'visit', p: path, r: document.referrer || '', u: u, l: navigator.language || '', m: app });
    // whether people come back (strategy of 22 Dec 2026: "people who return within a week" could not be counted): this browser keeps
    // only the day of its last visit, and a new visit on another day reports how long ago that was, in four bands, never the day itself
    try {
      var today_ = new Date().toISOString().slice(0, 10), last_ = localStorage.getItem('hrn_lv');
      if (last_ && /^\d{4}-\d{2}-\d{2}$/.test(last_) && last_ < today_) {
        var gap_ = Math.round((Date.parse(today_) - Date.parse(last_)) / 864e5);
        queue.push({ v: v, k: 'btn', p: path, a: 'Came back after ' + (gap_ <= 1 ? '1 day' : gap_ <= 7 ? '2-7 days' : gap_ <= 30 ? '8-30 days' : 'over 30 days') });
      }
      localStorage.setItem('hrn_lv', today_);
    } catch (e) {}
    setTimeout(function () { queue.forEach(beacon); queue = []; }, 400);       // the visit first, then what happened before it began
    ['mousemove', 'scroll', 'wheel', 'keydown', 'touchstart', 'pointerdown'].forEach(function (n) { removeEventListener(n, start, true); });
  }
  if (started) beacon({ v: v, k: 'pv', p: path });
  else {
    ['mousemove', 'scroll', 'wheel', 'keydown', 'touchstart', 'pointerdown'].forEach(function (n) { addEventListener(n, start, { capture: true, passive: true }); });
    var timer = null, arm = function () { if (!document.hidden && !timer && !started) timer = setTimeout(start, 15000); };
    document.addEventListener('visibilitychange', function () { if (document.hidden && timer) { clearTimeout(timer); timer = null; } else arm(); });
    arm();
  }
  if (words) send('search', { a: words });
  // a resume made in the builder is counted where its file is made (resume.js, 23 Dec 2026): this page's clicks were matched by the
  // buttons' ids, and rb-print3, rb-print4 (the phone's PDF button), rb-doc3 and rb-vprint were never counted. Only "pdf" or "word" is sent.
  if (window.HRN) window.HRN.countResume = function (kind) { send('resume', { a: kind === 'word' ? 'word' : 'pdf' }); };
  document.addEventListener('submit', function (e) { if (e.target && e.target.matches && e.target.matches('form.alertf')) send('alert'); }, true);
  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('a, button, [role="button"], [data-ev]') : null;
    if (!t) return;
    // every Apply of a job counts once, as "apply" (23 Dec 2026): the small Apply card of the side column (.jstick, also at the top of the
    // search page's preview pane) and the phone's bar (.mbar) have no id, and their clicks were counted as links to another site ("out").
    // The same three as the "Did you apply?" card above; the company is the one of the job shown, in the pane or on the page.
    if (t.matches && t.matches('a#apply, a[data-apply], .jstick a.go, .mbar a')) {
      var co = (t.closest('.pane') || document).querySelector('.jhead .js a'), h = '';
      try { h = new URL(t.href).hostname.replace(/^www\./, ''); } catch (x) {}
      return send('apply', { a: t.getAttribute('data-company') || (co ? co.textContent.trim() : ''), b: h });
    }
    if (/^rb-(v?print|doc)\d*$/.test(t.id || '')) return;          // counted by resume.js (HRN.countResume), not again as a button
    if (t.tagName === 'A' && t.href) {
      var url; try { url = new URL(t.href, location.href); } catch (x) { return; }
      if (url.host && url.host !== location.host && /^https?:$/.test(url.protocol)) return send('out', { a: url.hostname.replace(/^www\./, '') });
      if (words && /\/job\/[^/]+\/?$/.test(url.pathname)) send('pick', { a: words, b: url.pathname });
      if (!t.hasAttribute('data-ev') && !/\bbtn\b/.test(t.className || '')) return;
    }
    var name = t.getAttribute('data-ev') || t.getAttribute('aria-label') || (t.textContent || '').replace(/\s+/g, ' ').trim() || t.id;
    if (name) send('btn', { a: name.slice(0, 60) });
  }, true);
})();

/* ---------- long grids of tiles (companies, places, fields): the first 12 shown, the rest behind "Show all N" (the links stay in the page) ---------- */
(function () {
  [].forEach.call(document.querySelectorAll('ul.tiles'), function (ul) {
    var items = ul.children;
    if (items.length <= 15 || ul.closest('[data-dirg]') || ul.classList.contains('cut')) return;
    ul.classList.add('cut');
    // a directory may open with more on a wide screen (data-first)
    for (var i = innerWidth > 700 && +ul.getAttribute('data-first') || 12; i < items.length; i++) items[i].classList.add('cut-x');
    var b = document.createElement('button');
    /* The companies directory carries the first employers in the page and loads the rest on demand (#cmore): one button opens both. */
    var cm = ul.id === 'clist' ? document.getElementById('cmore') : null;
    var total = items.length + (cm && !cm.hidden ? +(cm.getAttribute('data-n') || '0').replace(/,/g, '') : 0);
    if (cm) cm.hidden = true;
    b.type = 'button'; b.className = 'tiles-more'; b.textContent = 'Show all ' + String(total).replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (cm ? ' employers' : '');      // commas by hand, as in the menu's count
    b.addEventListener('click', function () {
      ul.classList.remove('cut'); b.remove();
      if (cm && total > items.length) { cm.hidden = false; var mb = document.getElementById('cmorebtn'); if (mb) mb.click(); }
    });
    ul.parentNode.insertBefore(b, ul.nextSibling);
  });
})();

/* ---------- chart tooltips (26 Nov 2026): one small card for every bar, column and tick, on hover, tap or keyboard focus.
   A column or a tick carries data-tip "label · value · more"; a bar row (.hbars) gives its name and figure, a table bar
   (td.salbar) its row's name and figure. The figure leads, the label follows; text only (textContent), never markup.
   Every figure here is also on the page (labels, rows, a table), so the card adds nothing a reader cannot get without it. ---------- */
(function () {
  var tip, cur = null, root = document.documentElement;
  root.classList.add('vt');                                   // style.css then hides the CSS-only fallback tooltip
  function text(el) { return el ? (el.textContent || '').replace(/\s+/g, ' ').trim() : ''; }
  function target(n) {
    if (!n || !n.closest) return null;
    var t = n.closest('[data-tip],.hbars>a,.hbars>div,td');
    if (!t) return null;
    if (t.matches('.hbars>a,.hbars>div') && !t.querySelector('.hb')) return null;
    if (t.tagName === 'TD' && !t.querySelector(':scope>span.bar')) return null;
    return t;
  }
  function parts(t) {                                          // [figure, label, notes]
    if (t.hasAttribute('data-tip')) {
      var p = t.getAttribute('data-tip').split(' · ');
      return p.length > 1 ? [p[1], p[0], p.slice(2).join(' · ')] : [p[0], '', ''];
    }
    if (t.tagName === 'TD') {                                  // a bar in a table cell: the cell's figure, the row's name and the column's
      var row = t.parentNode, th = t.closest('table') && t.closest('table').querySelector('tr th:nth-child(' + (t.cellIndex + 1) + ')'), name = '';
      for (var i = 0; i < row.cells.length && !name; i++) if (!/^[#\d\s.]*$/.test(text(row.cells[i]))) name = text(row.cells[i]);      // the rank column is not the name
      return [text(t), name + (th ? ' · ' + text(th).toLowerCase() : ''), ''];
    }
    return [text(t.querySelector('.hc')), text(t.querySelector('.hn')), ''];
  }
  function mark(t) { return t.matches('.vc-c,.va,.vb') ? t.querySelector('i') : t.matches('.hbars>a,.hbars>div') ? t.querySelector('.hb i') : t.tagName === 'TD' ? t.querySelector('span.bar i') : t; }
  function show(t) {
    var p = parts(t);
    if (!p[0]) return hide();
    if (!tip) {
      tip = document.createElement('div'); tip.className = 'vtip'; tip.setAttribute('role', 'tooltip'); tip.id = 'vtip';
      document.body.appendChild(tip);
    }
    tip.textContent = '';
    var m = mark(t) || t, col = getComputedStyle(m).backgroundColor;
    if (!m.getClientRects().length || !m.offsetParent) return hide();          // the bar is not drawn here (a phone hides bars in tables)
    tip.style.setProperty('--k', col && col !== 'rgba(0, 0, 0, 0)' && col !== 'transparent' ? col : 'var(--viz-1)');
    var b = document.createElement('b'); b.textContent = p[0]; tip.appendChild(b);
    if (p[1]) { var s = document.createElement('span'); s.textContent = p[1]; tip.appendChild(s); }
    if (p[2]) { var n = document.createElement('em'); n.textContent = p[2]; tip.appendChild(n); }
    cur = t;
    var r = m.getBoundingClientRect(), horiz = t.matches('.hbars>a,.hbars>div,td,.va,.vb'), w = tip.offsetWidth, h = tip.offsetHeight;
    var lab = t.matches('.vc-c') && t.querySelector('b'), top0 = lab ? Math.min(r.top, lab.getBoundingClientRect().top) : r.top;      // above the column's own figure
    var x = horiz ? (t.matches('.va') ? r.left : r.right) : r.left + r.width / 2, y = top0 - 8;
    var left = Math.max(8, Math.min(innerWidth - w - 8, x - w / 2)), top = y - h;
    if (top < 8) top = r.bottom + 10;                          // no room above the mark: under it
    tip.style.left = Math.round(left) + 'px'; tip.style.top = Math.round(top) + 'px';
    tip.classList.add('on');
  }
  function hide() { cur = null; if (tip) tip.classList.remove('on'); }
  document.addEventListener('pointermove', function (ev) { var t = target(ev.target); if (t && t !== cur) show(t); else if (!t && cur) hide(); }, { passive: true });      // move, not over: after a scroll hid it, the next move shows it again
  document.addEventListener('pointerleave', hide, { passive: true });
  document.addEventListener('pointerdown', function (ev) { var t = target(ev.target); if (t) show(t); else hide(); }, { passive: true });
  document.addEventListener('focusin', function (ev) { var t = target(ev.target); if (t) show(t); else hide(); });
  document.addEventListener('focusout', function () { hide(); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') hide(); });
  addEventListener('scroll', function () { if (cur) hide(); }, { passive: true });
})();

/* ---------- "or with Google" (27 Nov 2026): a page says it only while Google sign-in is switched on. The owner has not created the
   Google sign-in client yet, so the server answers google: "off" in GET /api/public/products (server/src/worker.js) and the account
   page shows no Google button; the words in [data-if-google] stay hidden until the same answer says "on". ---------- */
(function () {
  var els = document.querySelectorAll('[data-if-google]'), a = document.getElementById('hsign');
  var api = ((a && a.getAttribute('data-api')) || (window.HRN && window.HRN.api) || '').replace(/\/+$/, '');
  if (!els.length || !api || !window.fetch) return;
  fetch(api + '/api/public/products').then(function (r) { return r.json(); }).then(function (p) {
    if (p && p.google === 'on') Array.prototype.forEach.call(els, function (el) { el.hidden = false; });
  }).catch(function () {});
})();

/* ---------- "Report a problem with this listing" (15 Dec 2026): on a job page the link opens a short form that goes straight to the
   server (POST /api/report in server/src/worker.js) instead of a mail program. The mail link stays in the page and in the form, so
   nothing is lost without the script or when the server does not answer. Two reports from different people, or one saying the job asks
   for money or for an app to be installed, hold a job posted here for a person to look at. Styles are inline: the per-page CSS cut
   keeps only selectors found in the page's own HTML. ---------- */
(function () {
  // once someone is signed in the header has swapped #hsign for the account button: its address is then in HRN.api (23 Dec 2026)
  var a = document.getElementById('hsign'), api = ((a && a.getAttribute('data-api')) || (window.HRN && window.HRN.api) || '').replace(/\/+$/, '');
  if (!api || !window.fetch || !/^\/job\/[a-z0-9-]+\/?$/.test(location.pathname)) return;
  var REASONS = [['job_not_real', 'The job is closed, fake or not at this company'], ['asks_for_money', 'It asks me to pay for something'],
    ['asks_to_install', 'It asks me to install an app or software'], ['moved_to_chat', 'They moved me to a chat app (Telegram, WhatsApp)'],
    ['impersonation', 'Someone pretends to be this company'], ['other', 'Something else']];
  function el(tag, css, text) { var n = document.createElement(tag); if (css) n.style.cssText = css; if (text) n.textContent = text; return n; }
  function open(mail) {
    var d = el('dialog', 'max-width:440px;width:calc(100% - 32px);border:1px solid var(--line2);border-radius:10px;padding:20px;background:var(--card);color:var(--text)');
    d.setAttribute('aria-labelledby', 'rp-h');
    var f = el('form'); f.method = 'dialog';
    var h = el('h2', 'font-size:18px;margin:0 0 6px', 'Report a problem with this job'); h.id = 'rp-h';
    f.appendChild(h);
    f.appendChild(el('p', 'margin:0 0 12px;color:var(--muted);font-size:14px', 'A person reads every report. We never share who sent it.'));
    REASONS.forEach(function (r, i) {
      var l = el('label', 'display:flex;gap:8px;align-items:flex-start;margin:0 0 8px;font-size:15px;cursor:pointer'), x = el('input');
      x.type = 'radio'; x.name = 'reason'; x.value = r[0]; x.required = true; if (!i) x.style.marginTop = '3px';
      l.appendChild(x); l.appendChild(document.createTextNode(r[1])); f.appendChild(l);
    });
    var t = el('textarea', 'width:100%;box-sizing:border-box;min-height:70px;margin:6px 0 4px;padding:8px;border:1px solid var(--line2);border-radius:6px;font:inherit;font-size:14px;background:var(--bg);color:var(--text)');
    t.name = 'note'; t.maxLength = 500; t.placeholder = 'What happened? (optional)'; t.setAttribute('aria-label', 'What happened (optional)');
    f.appendChild(t);
    var msg = el('p', 'margin:6px 0 10px;font-size:14px;min-height:1em'); msg.setAttribute('role', 'status'); f.appendChild(msg);
    var row = el('div', 'display:flex;gap:10px;flex-wrap:wrap;align-items:center');
    var send = el('button', '', 'Send report'); send.type = 'submit'; send.className = 'btn';
    var close = el('button', 'background:none;border:1px solid var(--line2);border-radius:6px;padding:9px 14px;font:inherit;color:var(--text);cursor:pointer', 'Cancel'); close.type = 'button';
    var alt = el('a', 'font-size:14px;margin-left:auto', 'Email us instead'); alt.href = mail; alt.rel = 'nofollow';
    row.appendChild(send); row.appendChild(close); row.appendChild(alt); f.appendChild(row); d.appendChild(f);
    close.addEventListener('click', function () { d.close(); });
    d.addEventListener('close', function () { d.remove(); });
    f.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var r = f.querySelector('input[name=reason]:checked');
      if (!r) { msg.textContent = 'Choose what is wrong with this job.'; return; }
      send.disabled = true; msg.textContent = 'Sending…';
      fetch(api + '/api/report', { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job: location.pathname, reason: r.value, note: t.value.trim() }) })
        .then(function (res) { return res.json().catch(function () { return {}; }).then(function (b) { return { ok: res.ok, b: b }; }); })
        .then(function (x) {
          if (x.ok) { f.replaceChildren(h, el('p', 'margin:8px 0 14px;font-size:15px', x.b.message || 'Thank you. A person will look at this job.'), close); close.textContent = 'Close'; close.focus(); return; }
          send.disabled = false; msg.textContent = (x.b && x.b.message) || 'That did not go through. Try again, or email us instead.';
        })
        .catch(function () { send.disabled = false; msg.textContent = 'That did not go through. Try again, or email us instead.'; });
    });
    document.body.appendChild(d);
    if (d.showModal) d.showModal(); else d.setAttribute('open', '');
    var first = f.querySelector('input[name=reason]'); if (first) first.focus();
  }
  document.addEventListener('click', function (ev) {
    var l = ev.target && ev.target.closest && ev.target.closest('a[href^="mailto:"]');
    if (!l || !/subject=Listing/.test(l.getAttribute('href')) || ev.metaKey || ev.ctrlKey || ev.shiftKey || typeof HTMLDialogElement === 'undefined') return;
    ev.preventDefault(); open(l.getAttribute('href'));
  });
})();

/* Long lists wait to be laid out until they come near the screen (style.css, content-visibility); a row then takes its real height, and
   after a jump down the page the rows moved under the pointer: a press opened the job next to the one aimed at (23 Dec 2026). Once the
   page has loaded and the browser is idle every block gets its own height, so nothing moves later; a page reached with Back, which opens
   where it was left, gets it at once. About 15 ms of work for a list of 100. */
(function () {
  if (!document.querySelector('main ul.jobs')) return;
  var done = function () { document.documentElement.style.setProperty('--cv', 'visible'); };
  var nav = window.performance && performance.getEntriesByType && performance.getEntriesByType('navigation')[0];
  if (nav && nav.type === 'back_forward') { done(); return; }
  var idle = function () { if (window.requestIdleCallback) requestIdleCallback(done, { timeout: 800 }); else setTimeout(done, 200); };
  if (document.readyState === 'complete') idle(); else window.addEventListener('load', idle);
})();
