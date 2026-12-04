/* The remote jobs world map (/remote/map/): a circle at the middle of each country, as big as the remote jobs a person living there can
   apply to (light), with the jobs that name the country itself inside it (dark). The figures are the table under the map, one row per
   country: data-cc, data-name, data-ll = "lat,lng", data-n = "name it,open to its region,open anywhere", data-rg = the regions that count.
   So the page reads the same without this script. Map drawing: MapLibre GL with the free OpenFreeMap base map, as on /map/. */
(function () {
  var box = document.getElementById('rmap');
  if (!box) return;
  var note = document.getElementById('rmnote'), panel = document.getElementById('rmpanel');
  var num = function (x) { return Number(x).toLocaleString('en-US'); };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  function flag(cc) { return cc && cc.length === 2 ? '<i class="fl">' + String.fromCodePoint(0x1F1E6 + cc.charCodeAt(0) - 65, 0x1F1E6 + cc.charCodeAt(1) - 65) + '</i>' : ''; }
  function fail() { box.classList.add('off'); if (note) note.textContent = 'The map could not load here. Every country is in the table below.'; }
  if (!window.maplibregl) { fail(); return; }

  var C = [];
  [].forEach.call(document.querySelectorAll('tr[data-cc][data-ll]'), function (tr) {
    var ll = tr.getAttribute('data-ll').split(',').map(Number), n = (tr.getAttribute('data-n') || '').split(',').map(Number), a = tr.querySelector('a[href]');
    if (ll.length !== 2 || isNaN(ll[0]) || isNaN(ll[1]) || n.length !== 3) return;
    C.push({ cc: tr.getAttribute('data-cc'), name: tr.getAttribute('data-name') || '', lat: ll[0], lng: ll[1], a: n[0] || 0, b: n[1] || 0, c: n[2] || 0,
             href: a ? a.getAttribute('href') : '', rg: tr.getAttribute('data-rg') || '' });
  });
  if (!C.length) { fail(); return; }
  C.forEach(function (c) { c.t = c.a + c.b + c.c; });
  var top = Math.max.apply(null, C.map(function (c) { return c.t; })) || 1;
  // the radius grows with the square root of the count, so a circle's area follows the number; the largest is 30 px across the world view
  var k = 26 / Math.sqrt(top);
  var radius = function (key) {
    return ['interpolate', ['linear'], ['zoom'], 1, ['+', 2, ['*', k, ['sqrt', ['get', key]]]], 5, ['+', 3, ['*', k * 1.9, ['sqrt', ['get', key]]]]];
  };
  var geo = { type: 'FeatureCollection', features: C.map(function (c, i) {
    return { type: 'Feature', id: i, properties: { i: i, t: c.t, a: c.a }, geometry: { type: 'Point', coordinates: [c.lng, c.lat] } };
  }) };

  if (note) note.textContent = 'Loading the map…';
  var map = new maplibregl.Map({ container: box, style: 'https://tiles.openfreemap.org/styles/positron', center: [20, 28], zoom: 1.2,
    // as on /map/: the wheel scrolls the page (Ctrl or ⌘ with the wheel zooms), a phone pans with two fingers
    minZoom: 1, maxZoom: 7, attributionControl: { compact: true }, cooperativeGestures: true });
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
  map.on('error', function (ev) { if (ev && ev.error && /style|Failed to fetch/i.test(String(ev.error.message || ''))) fail(); });

  function row(label, n, of) {
    return '<li><span>' + label + '</span><b>' + num(n) + '</b><i style="width:' + (of ? Math.max(1, Math.round(100 * n / of)) : 0) + '%"></i></li>';
  }
  function show(i) {
    var c = C[i];
    panel.innerHTML = '<div class="mp-head"><h3>' + flag(c.cc) + esc(c.name) + '</h3>' +
      '<button type="button" class="mp-close" aria-label="Close the figures of ' + esc(c.name) + '">×</button></div>' +
      '<p class="rmp-t"><b>' + num(c.t) + '</b> open remote jobs a person living in ' + esc(c.name) + ' can apply to:</p>' +
      '<ul class="rmp-rows">' + row('Name ' + esc(c.name), c.a, c.t) + row(c.rg ? 'Open to ' + esc(c.rg) : 'Open to its region', c.b, c.t) +
      row('Open to any country', c.c, c.t) + '</ul>' +
      '<p>' + (c.href && c.a ? '<a class="btn primary sm" href="' + esc(c.href) + '">Remote jobs in ' + esc(c.name) + '</a> ' : '') +
      '<a class="btn ghost sm" href="' + esc(box.getAttribute('data-any') || '') + '">Jobs open to any country</a></p>';
    panel.hidden = false;
  }
  panel.addEventListener('click', function (ev) {
    if (!ev.target.closest || !ev.target.closest('.mp-close')) return;
    panel.hidden = true; map.resize();
  });

  // the circles go on as soon as the map style is in (style.load), not after every base-map tile (load)
  new Promise(function (ok) { if (map.isStyleLoaded()) ok(); else map.once('style.load', ok); }).then(function () {
    map.addSource('lands', { type: 'geojson', data: geo });
    map.addLayer({ id: 'all', type: 'circle', source: 'lands', paint: {
      'circle-radius': radius('t'), 'circle-color': '#1f9d55', 'circle-opacity': 0.2, 'circle-stroke-color': '#1f9d55', 'circle-stroke-width': 1 } });
    map.addLayer({ id: 'named', type: 'circle', source: 'lands', filter: ['>', ['get', 'a'], 0], paint: {
      'circle-radius': radius('a'), 'circle-color': '#1f9d55', 'circle-opacity': 0.85, 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1 } });
    var tip = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10 });
    map.on('mouseenter', 'all', function (ev) {
      map.getCanvas().style.cursor = 'pointer';
      var c = C[ev.features[0].properties.i];
      tip.setLngLat([c.lng, c.lat]).setHTML('<b>' + esc(c.name) + '</b><br>' + num(c.t) + ' remote jobs open to people there<br>' + num(c.a) + ' name ' + esc(c.name)).addTo(map);
    });
    map.on('mouseleave', 'all', function () { map.getCanvas().style.cursor = ''; tip.remove(); });
    map.on('click', 'all', function (ev) {
      // the smallest circle under the pointer: a small country drawn inside a big neighbour's circle can still be picked
      var f = ev.features.slice().sort(function (x, y) { return x.properties.t - y.properties.t; })[0], i = f.properties.i;
      show(i); panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      map.resize(); map.easeTo({ center: [C[i].lng, C[i].lat], duration: 500 });
    });
    if (note) note.innerHTML = '<span class="rml t"></span>All remote jobs open to people in the country <span class="rml a"></span>Jobs that name the country. Click a circle for its figures.';
  }).catch(fail);
})();
