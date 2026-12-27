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

  // the download list and the settings panel close on a click elsewhere and on Escape
  document.querySelectorAll('details.dl, details.settings').forEach(function (d) {
    document.addEventListener('click', function (e) { if (d.open && !d.contains(e.target)) d.open = false; });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && d.open) { d.open = false; d.querySelector('summary').focus(); } });
  });

  // the language switch keeps the paragraph
  document.querySelectorAll('a[data-keep-hash]').forEach(function (a) {
    a.addEventListener('click', function () { if (location.hash) a.href = a.href.split('#')[0] + location.hash; });
  });

  // what the reading page shows
  var reading = document.getElementById('reading');
  if (reading) {
    var body = document.body, classes = { en: 'hide-en', lit: 'show-lit', terms: 'hide-terms', sent: 'match-sent' }, positive = { lit: 1, sent: 1 }, shown = {};
    try { shown = JSON.parse(localStorage.getItem('tr-show') || '{}'); } catch (e) {}
    document.querySelectorAll('input[data-show]').forEach(function (box) {
      var k = box.getAttribute('data-show');
      if (k in shown) box.checked = shown[k];
      function apply() {
        var on = box.checked;
        body.classList.toggle(classes[k], positive[k] ? on : !on);
        if (k === 'sent') {
          document.querySelectorAll('button[data-toggle="sent"]').forEach(function (b) { b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
          if (!on) document.querySelectorAll('.s.on').forEach(function (x) { x.classList.remove('on'); });
        }
        shown[k] = on;
        try { localStorage.setItem('tr-show', JSON.stringify(shown)); } catch (e) {}
      }
      box.addEventListener('change', apply);
      apply();
    });

    // text size and line spacing, kept between visits
    var type = { size: 16, lead: 1.5 }, limits = { size: [13, 24, 1] }, leads = [1, 1.5, 2];
    try { var saved = JSON.parse(localStorage.getItem('tr-type') || 'null'); if (saved) type = saved; } catch (e) {}
    // line spacing is single, one and a half, or double: an older saved value goes to the nearest
    function nearestLead(v) { return leads.reduce(function (a, b) { return Math.abs(b - v) < Math.abs(a - v) ? b : a; }); }
    type.lead = nearestLead(Number(type.lead) || 1.5);
    function setType() {
      body.style.setProperty('--read-size', type.size + 'px');
      body.style.setProperty('--read-lead', String(Math.round(type.lead * 100) / 100));
      try { localStorage.setItem('tr-type', JSON.stringify(type)); } catch (e) {}
    }
    document.querySelectorAll('button[data-type]').forEach(function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-type');
        var step = Number(b.getAttribute('data-step'));
        if (k === 'reset') { type = { size: 16, lead: 1.5 }; }
        else if (k === 'lead') { type.lead = leads[Math.min(leads.length - 1, Math.max(0, leads.indexOf(type.lead) + step))]; }
        else { type.size = Math.min(limits.size[1], Math.max(limits.size[0], type.size + step)); }
        setType();
      });
    });
    setType();

    // a term, in every language
    var data = {}, names = {};
    try { data = JSON.parse(document.getElementById('terms-data').textContent); } catch (e) {}
    document.querySelectorAll('.langs [lang]').forEach(function (el) { names[el.getAttribute('lang')] = el.textContent.replace(/, (concepts|in preparation)$/, ''); });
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
      var box = document.createElement('div'), entry = data[key] || {}, row = entry.langs || {};
      var here = document.documentElement.lang === 'en' ? (reading.querySelector('.tr') || {}).lang : null;
      box.className = 'termbox';
      var p = document.createElement('p'); p.className = 'label'; p.textContent = key; box.appendChild(p);
      if (here && row[here]) {
        var r = document.createElement('p'); r.className = 'rendering'; r.setAttribute('lang', here); r.textContent = row[here]; box.appendChild(r);
      }
      if (entry.gloss) {
        var g = document.createElement('p'); g.className = 'gloss';
        g.appendChild(document.createTextNode('In the article: “' + entry.gloss.text + '” '));
        var ga = document.createElement('a'); ga.href = '#' + entry.gloss.at; ga.textContent = '(' + entry.gloss.at + ')'; g.appendChild(ga);
        box.appendChild(g);
      }
      var others = Object.keys(row).filter(function (l) { return l !== here; });
      if (others.length) {
        var det = document.createElement('details'), sum = document.createElement('summary');
        det.className = 'others'; sum.textContent = 'In other languages'; det.appendChild(sum);
        var dl = document.createElement('dl');
        others.forEach(function (lang) {
          var d = document.createElement('div'), dt = document.createElement('dt'), dd = document.createElement('dd');
          dt.textContent = names[lang] || lang; dd.textContent = row[lang]; dd.setAttribute('lang', lang);
          d.appendChild(dt); d.appendChild(dd); dl.appendChild(d);
        });
        det.appendChild(dl);
        var f = document.createElement('p'); f.className = 'facts';
        var a = document.createElement('a');
        a.href = '../concepts.html#' + key.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
        a.textContent = 'Alternatives set aside, in the concepts table';
        f.appendChild(a); det.appendChild(f);
        box.appendChild(det);
      }
      par.appendChild(box);
    }
    document.querySelectorAll('button[data-toggle="sent"]').forEach(function (b) {
      b.addEventListener('click', function () {
        var box = document.querySelector('input[data-show="sent"]');
        box.checked = !box.checked;
        box.dispatchEvent(new Event('change'));
      });
    });
    reading.addEventListener('click', function (e) {
      var s = e.target.closest('.term');
      if (s && !body.classList.contains('hide-terms')) { open(s); return; }
      if (!body.classList.contains('match-sent') || e.target.closest('a')) return;
      var sen = e.target.closest('.s');
      if (!sen) return;
      var was = sen.classList.contains('on'), g = sen.getAttribute('data-g');
      document.querySelectorAll('.s.on').forEach(function (x) { x.classList.remove('on'); });
      if (!was) sen.closest('.par').querySelectorAll('.s[data-g="' + g + '"]').forEach(function (x) { x.classList.add('on'); });
    });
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
