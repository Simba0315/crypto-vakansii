// promo.html?w=440&h=280: the tile at that size; every length in the page is a share of the height (--u), so one page draws every store's size.
(function () {
  var q = new URLSearchParams(location.search), w = +q.get('w') || 440, h = +q.get('h') || 280;
  var r = document.documentElement.style;
  r.setProperty('--w', w + 'px'); r.setProperty('--h', h + 'px'); r.setProperty('--u', (h / 15) + 'px');
  if (w / h < 1.2) document.body.classList.add('square');
})();
