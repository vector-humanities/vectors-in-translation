// Suggestions from readers: the repository's open issues that carry a correction, listed by translation.
(function () {
  var data = JSON.parse(document.getElementById('review-data').textContent);
  var api = data.repo.replace('https://github.com/', 'https://api.github.com/repos/');
  var state = document.getElementById('review-state'), root = document.getElementById('review');
  root.className = 'review';

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  function tokens(x) { return x.match(/\s+|[^\s]+/g) || []; }
  function showDiff(a, b, into) {
    var A = tokens(a), B = tokens(b), n = A.length, m = B.length, i, j, L = [];
    for (i = 0; i <= n; i++) L[i] = new Uint16Array(m + 1);
    for (i = n - 1; i >= 0; i--) for (j = m - 1; j >= 0; j--) L[i][j] = A[i] === B[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
    var changed = false, tail = '';
    function flush(last) {
      if (!tail) return;
      var t = tail; tail = '';
      if (t.length > 110) t = (changed ? t.slice(0, 50) : '') + ' … ' + (last ? '' : t.slice(-50));
      into.appendChild(document.createTextNode(t));
    }
    function add(tag, t) { flush(false); changed = true; into.appendChild(el(tag, '', t)); }
    i = 0; j = 0;
    while (i < n && j < m) { if (A[i] === B[j]) { tail += A[i]; i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) add('del', A[i++]); else add('ins', B[j++]); }
    while (i < n) add('del', A[i++]);
    while (j < m) add('ins', B[j++]);
    flush(true);
  }

  // an issue's body, as the reading page writes it
  function parse(issue) {
    var b = issue.body || '';
    if (b.indexOf('<!-- correction v1 -->') < 0) return null;
    var f = {}, m, rx = /^- ([a-z-]+): (.*)$/gm;
    while ((m = rx.exec(b))) f[m[1]] = m[2].trim();
    var s = b.match(/\*\*Suggested wording\*\*\s*~~~\n([\s\S]*?)\n~~~/);
    var why = b.match(/\*\*Why\*\*\s*\n\s*\n([\s\S]*?)\n\s*\n\*\*Credit\*\*/), credit = b.match(/\*\*Credit\*\*\s*\n\s*\n([\s\S]*?)\s*$/);
    if (!s || !f.article || !f.language || !f.file || !/^docs\/[a-z-]+\/[A-Za-z-]+\/translation\/[0-9A-Za-z._-]+\.md$/.test(f.file)) return null;
    return { n: issue.number, url: issue.html_url, when: (issue.created_at || '').slice(0, 10), article: f.article, lang: f.language, par: f.paragraph || '',
             version: f.version || '', file: f.file, line: Number(f.line), suggested: s[1].replace(/\s*\n\s*/g, ' ').trim(),
             why: why ? why[1].trim() : '', credit: credit ? credit[1].trim() : '' };
  }

  function changeList(c, old) {
    return '### translation | ' + c.par + '\nOLD:\n~~~\n' + old + '\n~~~\nNEW:\n~~~\n' + c.suggested + '\n~~~\nWHY: ' + (c.why || 'No reason given.') +
           '\nORIGIN: witness reader' + (c.credit && c.credit !== 'No name given.' ? ' ' + c.credit : '') + ' (' + c.url + ')\n';
  }

  var branches = {};
  function row(c, pulls) {
    var r = el('div', 'sug'), id = el('div', 'id', 'Paragraph ' + c.par), mid = el('div'), does = el('div', 'do');
    id.appendChild(el('span', '', 'Version ' + c.version)); id.appendChild(el('span', '', c.when));
    id.appendChild(el('span', '', c.credit && c.credit !== 'No name given.' ? 'from ' + c.credit : 'no name given'));
    var diff = el('p'); diff.lang = c.lang; diff.textContent = 'Reading the current wording.';
    mid.appendChild(diff); mid.appendChild(el('p', 'why', c.why || 'No reason given.'));
    var pr = pulls['correction/' + c.n], ready = branches['correction/' + c.n];
    var open = el('a', 'go', pr ? 'Open the pull request' : ready ? 'Make the pull request' : 'Open the suggestion');
    open.href = pr || (ready ? data.repo + '/compare/main...correction/' + c.n + '?expand=1' : c.url); does.appendChild(open);
    var copy = el('button', '', 'Copy as a change list'); copy.type = 'button'; does.appendChild(copy);
    var aside = el('a', '', 'Set aside, on GitHub'); aside.href = c.url; does.appendChild(aside);
    var old = '';
    fetch(c.file.replace(/^docs\//, '')).then(function (x) { return x.ok ? x.text() : ''; }).then(function (text) {
      old = (text.split('\n')[c.line - 1] || '').trim();
      diff.textContent = '';
      if (!old) { diff.textContent = c.suggested; return; }
      if (old === c.suggested) { diff.textContent = 'The text already has this wording.'; return; }
      showDiff(old, c.suggested, diff);
    });
    copy.addEventListener('click', function () {
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(changeList(c, old)).then(function () { copy.textContent = 'Copied'; setTimeout(function () { copy.textContent = 'Copy as a change list'; }, 1600); });
    });
    r.appendChild(id); r.appendChild(mid); r.appendChild(does);
    return r;
  }

  function draw(items, pulls) {
    root.textContent = '';
    data.articles.forEach(function (art) {
      var mine = items.filter(function (c) { return c.article === art.slug; });
      root.appendChild(el('h2', '', art.title));
      var tabs = el('div', 'tabs'), list = el('div');
      function show(lang) {
        tabs.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-lang') === lang ? 'true' : 'false'); });
        list.textContent = '';
        var here = mine.filter(function (c) { return c.lang === lang; });
        if (!here.length) list.appendChild(el('p', 'none', 'No suggestions are waiting for this translation.'));
        here.forEach(function (c) { list.appendChild(row(c, pulls)); });
      }
      art.texts.forEach(function (t) {
        var b = el('button', '', t.name); b.type = 'button'; b.setAttribute('data-lang', t.lang); b.lang = t.lang;
        b.appendChild(el('i', '', String(mine.filter(function (c) { return c.lang === t.lang; }).length)));
        b.addEventListener('click', function () { show(t.lang); });
        tabs.appendChild(b);
      });
      root.appendChild(tabs); root.appendChild(list);
      var first = art.texts.filter(function (t) { return mine.some(function (c) { return c.lang === t.lang; }); })[0] || art.texts[0];
      if (first) show(first.lang);
    });
  }

  Promise.all([
    fetch(api + '/issues?state=open&per_page=100').then(function (r) { if (!r.ok) throw r.status; return r.json(); }),
    fetch(api + '/pulls?state=open&per_page=100').then(function (r) { return r.ok ? r.json() : []; }),
    fetch(api + '/git/matching-refs/heads/correction/').then(function (r) { return r.ok ? r.json() : []; })
  ]).then(function (got) {
    got[2].forEach(function (b) { branches[b.ref.replace('refs/heads/', '')] = true; });
    var items = got[0].filter(function (i) { return !i.pull_request; }).map(parse).filter(Boolean), pulls = {};
    got[1].forEach(function (p) { pulls[p.head.ref] = p.html_url; });
    state.textContent = items.length + (items.length === 1 ? ' suggestion is' : ' suggestions are') + ' waiting.';
    draw(items, pulls);
  }).catch(function () {
    state.textContent = 'GitHub could not be read just now. It allows a limited number of readings an hour from one address.';
    draw([], {});
  });
})();
