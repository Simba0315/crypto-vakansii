// store/builder-shot.html?job=Registered%20nurse&tab=finish%20up: the builder as a new visitor sees it after typing a job and taking its example.
(function () {
  var q = new URLSearchParams(location.search), job = q.get('job'), tab = q.get('tab'), dark = q.get('dark');
  // the builder asks for /data/… from the root, where the extension keeps it; this page is served from the folder above src/
  var f0 = window.fetch; window.fetch = function (u, o) { if (typeof u === 'string' && /^\/(data|api)\//.test(u)) u = '/src' + u; return f0.call(this, u, o); };
  try { localStorage.clear(); if (dark) localStorage.setItem('hrn_theme', 'dark'); } catch (e) {}
  if (!job) return;
  var button = function (text) { return Array.prototype.find.call(document.querySelectorAll('button'), function (x) { return x.textContent.trim().toLowerCase() === text; }); };
  var when = function (test, then, tries) { var b = test(); if (b) return then(b); if ((tries || 0) < 60) setTimeout(function () { when(test, then, (tries || 0) + 1); }, 100); };
  window.addEventListener('load', function () {
    when(function () { return document.getElementById('rs-job'); }, function (i) {
      i.value = job; document.getElementById('rs-ask').requestSubmit();
      when(function () { return button('use it as my text'); }, function (b) {
        b.click();
        if (tab) setTimeout(function () { when(function () { return button(tab); }, function (t) { t.click(); }); }, 300);
      });
    });
  });
})();
