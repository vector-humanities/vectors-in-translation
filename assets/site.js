(function () {
  var root = document.documentElement;

  // light and dark, as on the Vector Humanities site
  var btn = document.querySelector('.theme-toggle');
  function current() {
    var a = root.getAttribute('data-theme');
    if (a) return a;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }
  // the switch shows a moon in light, a sun in dark
  var MOON = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>';
  var SUN = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/></svg>';
  function label() {
    if (!btn) return;
    var dark = current() === 'dark';
    btn.innerHTML = dark ? SUN : MOON;
    btn.title = dark ? 'Switch to light' : 'Switch to dark';
    btn.setAttribute('aria-label', btn.title);
  }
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
  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.pop[open]').forEach(function (d) { if (!d.contains(e.target)) d.open = false; });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    document.querySelectorAll('details.pop[open]').forEach(function (d) { d.open = false; d.querySelector('summary').focus(); });
  });

  // about: a dialog on every page
  var about = document.getElementById('about');
  if (about && about.showModal) {
    document.querySelectorAll('[data-about]').forEach(function (b) { b.addEventListener('click', function () { about.showModal(); }); });
    about.querySelectorAll('[data-about-close]').forEach(function (b) { b.addEventListener('click', function () { about.close(); }); });
    about.addEventListener('click', function (e) { if (e.target === about) about.close(); });
  }

  // settings: a dialog opened from the cog in the band
  var dlg = document.getElementById('settings');
  if (dlg && dlg.showModal) {
    document.querySelectorAll('[data-settings]').forEach(function (b) { b.addEventListener('click', function () { marks(); dlg.showModal(); }); });
    dlg.querySelectorAll('[data-settings-close]').forEach(function (b) { b.addEventListener('click', function () { dlg.close(); }); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
  }
  function marks() {
    document.querySelectorAll('[data-theme-set]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-theme-set') === current() ? 'true' : 'false'); });
  }
  document.querySelectorAll('[data-theme-set]').forEach(function (b) {
    b.addEventListener('click', function () {
      var next = b.getAttribute('data-theme-set');
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('vh-theme', next); } catch (e) {}
      label(); marks();
    });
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

    // share: a paragraph, or the marked sentence, in this language against the English.
    // A sentence link names the English sentence by number and by its first characters, so it still finds the
    // sentence after the text changes, and works in every language.
    function squash(x) { return x.normalize('NFC').replace(/[\s\u00a0\u200b*]+/g, ''); }
    function plain(el) { var c = el.cloneNode(true); c.querySelectorAll('sup').forEach(function (x) { x.remove(); }); return c.textContent.replace(/\s+/g, ' ').trim(); }
    function texts(par, g) {
      var pick = function (side) {
        var all = Array.prototype.slice.call(par.querySelectorAll(side + ' .s'));
        if (g !== null) all = all.filter(function (x) { return x.getAttribute('data-g') === g; });
        return all.map(plain).join(' ');
      };
      return { en: pick('.en'), tr: pick('.tr > p') };
    }
    function setSentences(on) {
      var box = document.querySelector('input[data-show="sent"]');
      if (box && box.checked !== on) { box.checked = on; box.dispatchEvent(new Event('change')); }
    }
    function shareData(par) {
      var on = par.querySelector('.en .s.on'), g = on ? on.getAttribute('data-g') : null;
      var pid = par.id, t = texts(par, g), base = location.href.split('#')[0].split('?')[0];
      var url = base + '#' + pid + (on ? ';s=' + on.getAttribute('data-i') + ';q=' + encodeURIComponent(squash(plain(on)).slice(0, 16)) : '');
      var what = (on ? 'Sentence in paragraph ' : 'Paragraph ') + pid;
      var note = reading.getAttribute('data-cite') + ', ' + what.charAt(0).toLowerCase() + what.slice(1) + '. ' + reading.getAttribute('data-english-name') + ' vector translation, version ' + reading.getAttribute('data-version') + ', preliminary.';
      return { url: url, what: what, title: (reading.getAttribute('data-title') || '') + ', ' + what.charAt(0).toLowerCase() + what.slice(1) + ', ' + reading.getAttribute('data-lang-name'),
               both: 'English: ' + t.en + '\n\n' + reading.getAttribute('data-lang-name') + ': ' + t.tr + '\n\n' + note + '\n' + url };
    }
    // the share items, the same in the bar and in a paragraph's menu
    function shareItems(into, par) {
      var d = shareData(par);
      into.textContent = '';
      function item(label, act) {
        var b = document.createElement('button'); b.type = 'button'; b.textContent = label;
        b.addEventListener('click', function () { act(b, label); });
        into.appendChild(b);
      }
      function copy(value) {
        return function (b, label) {
          if (!navigator.clipboard || !navigator.clipboard.writeText) { b.textContent = 'Copying is not allowed here'; return; }
          navigator.clipboard.writeText(value).then(function () { b.textContent = 'Copied'; setTimeout(function () { b.textContent = label; }, 1600); },
                                                    function () { b.textContent = 'Copying is not allowed here'; });
        };
      }
      item('Copy link', copy(d.url));
      var mail = document.createElement('a'); mail.textContent = 'Email';
      mail.href = 'mailto:?subject=' + encodeURIComponent(d.title) + '&body=' + encodeURIComponent(d.both);
      into.appendChild(mail);
      return d;
    }
    document.querySelectorAll('details.num').forEach(function (d) {
      d.addEventListener('toggle', function () { if (d.open) shareItems(d.querySelector('.share-items'), d.closest('.par')); });
    });
    // Share in the bar: the marked sentence if there is one, otherwise the paragraph at the top of the window
    var barShare = document.querySelector('details.sharemenu');
    if (barShare) barShare.addEventListener('toggle', function () {
      if (!barShare.open) return;
      var on = document.querySelector('.s.on'), par = on && on.closest('.par');
      if (!par) par = Array.prototype.slice.call(reading.querySelectorAll('.par[id]:not(.head)')).filter(function (x) { return x.getBoundingClientRect().bottom > 90; })[0];
      if (par) shareItems(barShare.querySelector('.share-items'), par);
    });

    function openLink() {
      var m = decodeURIComponent(location.hash.slice(1)).match(/^([^;]+);s=(\d+);q=(.*)$/);
      if (!m) return;
      var par = document.getElementById(m[1]), old = document.querySelector('.notice');
      if (old) old.remove();
      var find = function (scope) { return Array.prototype.slice.call(scope.querySelectorAll('.en .s')).filter(function (x) { return squash(plain(x)).indexOf(m[3]) === 0; })[0]; };
      var sen = par && par.querySelector('.en .s[data-i="' + m[2] + '"]');
      if (!sen || squash(plain(sen)).indexOf(m[3]) !== 0) sen = (par && find(par)) || find(reading);
      if (!sen) {
        var n = document.createElement('p'); n.className = 'notice';
        n.textContent = 'The sentence this link was made for is no longer in the text as it was. ' + (par ? 'Its paragraph is shown.' : '');
        (par || reading).parentNode.insertBefore(n, par || reading);
        if (par) par.scrollIntoView({ block: 'start' });
        return;
      }
      setSentences(true);
      document.querySelectorAll('.s.on').forEach(function (x) { x.classList.remove('on'); });
      sen.closest('.par').querySelectorAll('.s[data-g="' + sen.getAttribute('data-g') + '"]').forEach(function (x) { x.classList.add('on'); });
      sen.scrollIntoView({ block: 'center' });
    }
    window.addEventListener('hashchange', openLink);

    // suggest a correction: the paragraph opens for editing in the bar. Sending makes an issue on GitHub,
    // which a workflow in the repository turns into a pull request on that paragraph's line.
    function tokens(x) { return x.match(/\s+|[^\s]+/g) || []; }
    function showDiff(a, b, into) {
      var A = tokens(a), B = tokens(b), n = A.length, m = B.length, i, j, L = [];
      for (i = 0; i <= n; i++) L[i] = new Uint16Array(m + 1);
      for (i = n - 1; i >= 0; i--) for (j = m - 1; j >= 0; j--) L[i][j] = A[i] === B[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
      into.textContent = '';
      var changed = false, tail = '';
      function same(t) { tail += t; }
      function flush(last) {
        if (!tail) return;
        var t = tail; tail = '';
        if (t.length > 90) t = (changed ? t.slice(0, 40) : '') + ' … ' + (last ? '' : t.slice(-40));
        into.appendChild(document.createTextNode(t));
      }
      function add(tag, t) { flush(false); changed = true; var e = document.createElement(tag); e.textContent = t; into.appendChild(e); }
      i = 0; j = 0;
      while (i < n && j < m) { if (A[i] === B[j]) { same(A[i]); i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) add('del', A[i++]); else add('ins', B[j++]); }
      while (i < n) add('del', A[i++]);
      while (j < m) add('ins', B[j++]);
      if (changed) flush(true); else into.textContent = 'Nothing is changed yet.';
      return changed;
    }
    // where a sentence of the page lies in the paragraph's line of the file. The page's text has the paragraph id
    // and the page marks taken out, so the line is walked with the same marks left out.
    function locate(raw, o, n) {
      var lead = raw.match(/^(?:> )?(?:\[[ASD]\d*\.\d+\]\s*)?/)[0], rest = raw.slice(lead.length), map = [], text = '', rx = /\[p\. \d+\]\s*/g, m, i = 0;
      while ((m = rx.exec(rest))) { for (; i < m.index; i++) { map.push(lead.length + i); text += rest[i]; } i = m.index + m[0].length; }
      for (; i < rest.length; i++) { map.push(lead.length + i); text += rest[i]; }
      var skip = text.length - text.replace(/^\s+/, '').length;
      return [map[skip + o], skip + o + n < map.length ? map[skip + o + n] : raw.length];
    }
    function suggest(par, sentence) {
      var file = par.getAttribute('data-file'), line = Number(par.getAttribute('data-line'));
      var slug = reading.getAttribute('data-slug'), lang = reading.getAttribute('data-lang'), repo = reading.getAttribute('data-repo');
      var gid = reading.getAttribute('data-code') + '-' + lang + '-' + par.id;
      var box = document.createElement('div'); box.className = 'suggestbox';
      function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
      var marked = sentence ? Array.prototype.slice.call(par.querySelectorAll('.tr .s.on')) : [];
      box.appendChild(el('p', 'label', 'Suggest a correction, ' + (marked.length ? 'sentence in paragraph ' : 'paragraph ') + par.id + ', ' + reading.getAttribute('data-lang-name') + ', version ' + reading.getAttribute('data-version')));
      var state = el('p', 'said', 'Fetching the paragraph.'); state.setAttribute('aria-live', 'polite');
      box.appendChild(state);
      place(box);
      holder.classList.add('tall');
      fetch('translation/' + encodeURIComponent(file)).then(function (r) { if (!r.ok) throw 0; return r.text(); }).then(function (text) {
        var raw = text.split('\n')[line - 1] || '';
        var pm = raw.match(/^(?:> )?(?:\[[ASD]\d*\.\d+\]\s*)?(?:\[p\. \d+\]\s*)?/), prefix = pm ? pm[0] : '', old = raw.slice(prefix.length), after = '';
        if (marked.length) {
          // only the marked sentence is edited. The rest of the line is kept as it is
          var o = Number(marked[0].getAttribute('data-o')), last = marked[marked.length - 1];
          var span = locate(raw, o, Number(last.getAttribute('data-o')) + Number(last.getAttribute('data-n')) - o);
          var seg = raw.slice(span[0], span[1]), ws = seg.match(/\s*$/)[0];
          prefix = raw.slice(0, span[0]); old = seg.slice(0, seg.length - ws.length); after = ws + raw.slice(span[1]);
        }
        var grid = el('div', 'suggest-grid'), left = el('div'), right = el('div');
        var l1 = el('label', '', 'Your wording (edit the text)'); l1.htmlFor = 'sg-text';
        var ta = el('textarea'); ta.id = 'sg-text'; ta.value = old; ta.lang = lang; ta.rows = marked.length ? 3 : 6; ta.spellcheck = true;
        if (marked.length) ta.style.minHeight = '70px';
        var hint = el('p', 'said', 'Marks such as [^21] and [p. 18] are note calls and page numbers. Leave them where they are.');
        left.appendChild(l1); left.appendChild(ta); left.appendChild(hint);
        var l2 = el('label', '', 'Why (optional)'); l2.htmlFor = 'sg-why';
        var why = el('input'); why.id = 'sg-why'; why.type = 'text';
        var l3 = el('label', '', 'Your name, as you want it credited (optional)'); l3.htmlFor = 'sg-name';
        var name = el('input'); name.id = 'sg-name'; name.type = 'text'; name.autocomplete = 'name';
        var l4 = el('p', 'label small', 'What changes'), diff = el('p', 'diff'); diff.lang = lang;
        right.appendChild(l2); right.appendChild(why); right.appendChild(l3); right.appendChild(name); right.appendChild(l4); right.appendChild(diff);
        grid.appendChild(left); grid.appendChild(right); box.insertBefore(grid, state);
        var acts = el('div', 'acts'), send = el('button', 'go', 'Send through GitHub'), copy = el('button', '', 'Copy, to send another way');
        send.type = 'button'; copy.type = 'button';
        acts.appendChild(send); acts.appendChild(copy); box.insertBefore(acts, state);
        state.textContent = 'Sending opens GitHub with everything filled in. A GitHub account is needed for that step.';
        function clean(v) { return v.replace(/\s*\n\s*/g, ' ').trim(); }
        function refresh() { return showDiff(old, clean(ta.value), diff); }
        ta.addEventListener('input', refresh); refresh();
        function body() {
          return '<!-- correction v1 -->\n**Correction to a translation**, sent from the reading page. Please leave the lines below as they are.\n\n' +
            '- article: ' + slug + '\n- language: ' + lang + '\n- paragraph: ' + par.id + '\n- version: ' + reading.getAttribute('data-version') + '\n' +
            '- file: docs/' + slug + '/' + lang + '/translation/' + file + '\n- line: ' + line + '\n- current-starts: ' + raw.slice(0, 60) + '\n\n' +
            '**Suggested wording**\n\n~~~\n' + prefix + clean(ta.value) + after + '\n~~~\n\n**Why**\n\n' + (clean(why.value) || 'No reason given.') + '\n\n**Credit**\n\n' + (clean(name.value) || 'No name given.') + '\n';
        }
        function need() { if (refresh()) return true; state.textContent = 'Change the wording first.'; ta.focus(); return false; }
        send.addEventListener('click', function () {
          if (!need()) return;
          var base = repo + '/issues/new?title=' + encodeURIComponent('Correction: ' + gid), url = base + '&body=' + encodeURIComponent(body());
          if (url.length > 7000 && navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(body()).then(function () { state.textContent = 'This paragraph is too long for a link, so the suggestion has been copied. Paste it into the box on the GitHub page that has opened.'; window.open(base, '_blank', 'noopener'); });
          } else { window.open(url, '_blank', 'noopener'); state.textContent = 'GitHub has opened in a new tab. Choose "Create" there to send it.'; }
        });
        copy.addEventListener('click', function () {
          if (!need()) return;
          if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText('Correction: ' + gid + '\n\n' + body()).then(function () { state.textContent = 'Copied. It can be pasted into an email or a message.'; });
        });
        ta.focus();
      }).catch(function () { state.textContent = 'The paragraph could not be fetched. Try again in a moment.'; });
    }
    // the same from the bar: the marked sentence's paragraph, otherwise the paragraph at the top of the window
    var barSuggest = document.querySelector('[data-suggest-bar]');
    if (barSuggest) barSuggest.addEventListener('click', function () {
      var on = document.querySelector('.s.on'), par = on && on.closest('.par');
      if (!par) par = Array.prototype.slice.call(reading.querySelectorAll('.par[data-file]')).filter(function (x) { return x.getBoundingClientRect().bottom > 90; })[0];
      if (par) suggest(par, !!on);
    });
    reading.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-suggest]');
      if (b) { b.closest('details').open = false; suggest(b.closest('.par')); }
    });

    // text size and line spacing, kept between visits
    var type = { size: 16, lead: 1.5 }, limits = { size: [13, 24, 1] }, leads = [1.25, 1.5, 2];
    try { var saved = JSON.parse(localStorage.getItem('tr-type') || 'null'); if (saved) type = saved; } catch (e) {}
    // line spacing is single, one and a half, or double: an older saved value goes to the nearest
    function nearestLead(v) { return leads.reduce(function (a, b) { return Math.abs(b - v) < Math.abs(a - v) ? b : a; }); }
    type.lead = nearestLead(Number(type.lead) || 1.5);
    function setType() {
      body.style.setProperty('--read-size', type.size + 'px');
      body.style.setProperty('--read-lead', String(Math.round(type.lead * 100) / 100));
      document.querySelectorAll('button[data-type="lead"]').forEach(function (b) { b.setAttribute('aria-pressed', Number(b.getAttribute('data-value')) === type.lead ? 'true' : 'false'); });
      try { localStorage.setItem('tr-type', JSON.stringify(type)); } catch (e) {}
    }
    document.querySelectorAll('button[data-type]').forEach(function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-type');
        var step = Number(b.getAttribute('data-step'));
        if (k === 'reset') { type = { size: 16, lead: 1.5 }; }
        else if (k === 'lead') { type.lead = nearestLead(Number(b.getAttribute('data-value'))); }
        else { type.size = Math.min(limits.size[1], Math.max(limits.size[0], type.size + step)); }
        setType();
      });
    });
    setType();

    // the box in the rail, where a concept or a share opens
    var holder = document.getElementById('concept-box');
    function emptyBox() {
      holder.querySelectorAll('.termbox, .sharebox, .suggestbox, .close').forEach(function (x) { x.remove(); });
      holder.classList.add('empty');
      holder.classList.remove('tall');
    }
    function place(box) {
      emptyBox();
      var x = document.createElement('button');
      x.type = 'button'; x.className = 'close'; x.setAttribute('aria-label', 'Close'); x.textContent = '×';
      x.addEventListener('click', function () { emptyBox(); document.querySelectorAll('.term.on').forEach(function (t) { t.classList.remove('on'); }); });
      holder.appendChild(x);
      holder.appendChild(box);
      holder.classList.remove('empty');
    }

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !holder.classList.contains('empty') && !holder.querySelector('.suggestbox')) { emptyBox(); document.querySelectorAll('.term.on').forEach(function (t) { t.classList.remove('on'); }); }
    });

    // a term, in every language
    var data = {}, names = {};
    try { data = JSON.parse(document.getElementById('terms-data').textContent); } catch (e) {}
    document.querySelectorAll('.pick-list [lang]').forEach(function (el) { names[el.getAttribute('lang')] = el.textContent.replace(/, (concepts only|in preparation)$/, ''); });
    function close() {
      if (holder.querySelector('.termbox')) emptyBox();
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
      place(box);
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
      var sb = document.querySelector('[data-suggest-bar]');
      if (sb) sb.classList.toggle('ready', !was);
    });
    openLink();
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
