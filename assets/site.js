(function () {
  var root = document.documentElement;

  // light and dark, as on the Vector Humanities site
  var btn = document.querySelector('.theme-toggle');
  function current() {
    var a = root.getAttribute('data-theme');
    if (a) return a;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  function label() { if (btn) btn.textContent = current() === 'dark' ? 'Light' : 'Dark'; }
  if (btn) {
    btn.addEventListener('click', function () {
      var next = current() === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('vh-theme', next); } catch (e) {}
      label();
    });
    if (window.matchMedia) window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', label);
    label();
  }

  // the download list closes on a click elsewhere and on Escape
  var dl = document.querySelector('details.dl');
  if (dl) {
    document.addEventListener('click', function (e) { if (dl.open && !dl.contains(e.target)) dl.open = false; });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && dl.open) { dl.open = false; dl.querySelector('summary').focus(); } });
  }

  // the language switch keeps the paragraph
  document.querySelectorAll('a[data-keep-hash]').forEach(function (a) {
    a.addEventListener('click', function () { if (location.hash) a.href = a.href.split('#')[0] + location.hash; });
  });

  // what the reading page shows
  var reading = document.getElementById('reading');
  if (reading) {
    var body = document.body, classes = { en: 'hide-en', lit: 'show-lit', terms: 'hide-terms' }, shown = {};
    try { shown = JSON.parse(localStorage.getItem('tr-show') || '{}'); } catch (e) {}
    document.querySelectorAll('input[data-show]').forEach(function (box) {
      var k = box.getAttribute('data-show');
      if (k in shown) box.checked = shown[k];
      function apply() {
        var on = box.checked;
        body.classList.toggle(classes[k], k === 'lit' ? on : !on);
        shown[k] = on;
        try { localStorage.setItem('tr-show', JSON.stringify(shown)); } catch (e) {}
      }
      box.addEventListener('change', apply);
      apply();
    });

    // a term, in every language
    var data = {}, names = {};
    try { data = JSON.parse(document.getElementById('terms-data').textContent); } catch (e) {}
    document.querySelectorAll('.langs [lang]').forEach(function (el) { names[el.getAttribute('lang')] = el.textContent.replace(/, (terms|in preparation)$/, ''); });
    function close() {
      var old = document.querySelector('.termbox');
      if (old) old.remove();
      document.querySelectorAll('.term.on').forEach(function (t) { t.classList.remove('on'); });
    }
    function open(span) {
      var key = span.getAttribute('data-term'), par = span.closest('.par'), was = span.classList.contains('on');
      close();
      if (was || body.classList.contains('hide-terms')) return;
      par.querySelectorAll('.term').forEach(function (t) { if (t.getAttribute('data-term') === key) t.classList.add('on'); });
      var box = document.createElement('div'), row = data[key] || {};
      box.className = 'termbox';
      var p = document.createElement('p'); p.className = 'label'; p.textContent = key; box.appendChild(p);
      var dl = document.createElement('dl');
      Object.keys(row).forEach(function (lang) {
        var d = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
        dt.textContent = names[lang] || lang; dd.textContent = row[lang]; dd.setAttribute('lang', lang);
        d.appendChild(dt); d.appendChild(dd); dl.appendChild(d);
      });
      box.appendChild(dl);
      var f = document.createElement('p'); f.className = 'facts';
      var a = document.createElement('a');
      a.href = '../terms.html#' + key.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
      a.textContent = 'Alternatives set aside, in the terms table';
      f.appendChild(a); box.appendChild(f);
      par.appendChild(box);
    }
    reading.addEventListener('click', function (e) { var s = e.target.closest('.term'); if (s) open(s); });
    reading.addEventListener('keydown', function (e) {
      if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('term')) { e.preventDefault(); open(e.target); }
    });
  }

  // the terms table filter
  var filter = document.getElementById('term-filter');
  if (filter) {
    filter.addEventListener('input', function () {
      var q = filter.value.trim().toLowerCase();
      document.querySelectorAll('table.terms tbody tr').forEach(function (tr) {
        tr.hidden = q && tr.textContent.toLowerCase().indexOf(q) < 0;
      });
    });
  }
})();
