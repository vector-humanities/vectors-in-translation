"""Write the static pages from the collected data. Called by build.py."""
import ast, difflib, html, json, re, shutil
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
OUT = HERE / 'docs'
REPO = 'https://github.com/vector-humanities/vectors-in-translation'  # placeholder: the repository is not yet created or named
VH = 'https://vector-humanities.github.io/'
METHOD = 'https://vector-humanities.github.io/vector-translation/'
FONTS = 'https://fonts.googleapis.com/css2?family=Gloock&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&family=Familjen+Grotesk:wght@500;600;700&display=swap'
STYLE = 'https://vector-humanities.github.io/assets/style.css?v=15'
ARTICLE_WORDS = r"(?:la|le|les|l'|l’|el|los|las|der|die|das|o|a|os|as)\s+"


def esc(s):
    return html.escape(s, quote=False)


def inline(s, tnote_marks=None):
    """Markdown inline to HTML: bold, italic, note references."""
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'\*(.+?)\*', r'<i>\1</i>', s)

    def ref(m):
        k = m.group(1)
        if k.isdigit():
            return f'<sup class="nr"><a href="#n{k}">{k}</a></sup>'
        mark = (tnote_marks or {}).get(k, k)
        return f'<sup class="nr tn"><a href="#t-{k}">{mark}</a></sup>'
    return re.sub(r'\[\^([^\]]+)\]', ref, s)


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def clean_target(t):
    t = re.sub(r'\([^)]*\)', '', t)
    t = t.replace('*', '').strip(' ,;')
    t = re.sub(r'^' + ARTICLE_WORDS, '', t, flags=re.I)
    return t.strip()


def usable(src):
    return not re.search(r'[()"“”]', src) and len(src.split()) <= 4 and len(src) > 1


def patterns(gloss):
    """For one glossary: (key, English regex, target regex), longest English first."""
    out = []
    for g in gloss:
        if not usable(g['source']):
            continue
        tgt = clean_target(g['target'])
        if len(tgt) < 2:
            continue
        e = re.compile(r'(?<!\w)' + re.escape(g['source']) + r'(?:s|es)?(?!\w)', re.I)
        core = re.escape(tgt)
        t = {'prefix': r'(?<!\w)' + core + r'\w*', 'part': r'\w*' + core + r'\w*'}.get(g['match'], r'(?<!\w)' + core + r'(?!\w)')
        out.append((g['source'], e, re.compile(t, re.I)))
    return sorted(out, key=lambda p: -len(p[0]))


def mark_terms(h, pats, side):
    """Wrap the first occurrence of each term in a span, outside tags and outside earlier spans."""
    for key, e, t in pats:
        rx = e if side == 'en' else t
        parts = re.split(r'(<span class="term".*?</span>|<sup.*?</sup>|<[^>]+>)', h)
        for i, part in enumerate(parts):
            if part.startswith('<'):
                continue
            m = rx.search(part)
            if m:
                parts[i] = part[:m.start()] + f'<span class="term" data-term="{esc(key)}" tabindex="0" role="button">{m.group(0)}</span>' + part[m.end():]
                break
        h = ''.join(parts)
    return h


def mark_phrase(h, phrase, n, context=None):
    """Mark the phrase, inside its context where one is given, so that the right occurrence is taken."""
    p = esc(phrase)
    start = h.find(esc(context)) if context else 0
    if start < 0:
        start = 0
    i = h.find(p, start)
    if i < 0:
        return h, False
    return h[:i] + f'<mark class="mk" id="q{n}-here">{p}</mark>' + h[i + len(p):], True


# ---------------------------------------------------------------- page shell

def mark_svg():
    src = (HERE.parent / 'vector-translation' / 'index.html').read_text(encoding='utf-8')
    return re.search(r'<svg xmlns="http://www.w3.org/2000/svg" class="vh mark".*?</svg>', src, re.S).group(0)


THEME_HEAD = """<script>(function(){var s=null;try{s=localStorage.getItem('vh-theme');}catch(e){}if(s==='dark'||s==='light')document.documentElement.setAttribute('data-theme',s);})();</script>"""


def stamp():
    """A short hash of the page styles and script, so that a browser does not keep an old copy."""
    import hashlib
    return hashlib.sha1(b''.join((HERE / 'assets' / f).read_bytes() for f in ('page.css', 'site.js'))).hexdigest()[:8]


DOWNLOADS = []  # (article title, language name, language code, path from the site root), filled as the PDFs are copied


def downloads_menu(root):
    if not DOWNLOADS:
        return ''
    out, last = '', None
    for art, name, lang, path in DOWNLOADS:
        if art != last:
            out += f'<p>{esc(art)}</p>'
            last = art
        out += f'<a href="{root}{quote(path)}" lang="{lang}" download>{esc(name)}, PDF</a>'
    return f'<details class="dl"><summary>Download</summary><div class="dl-list">{out}</div></details>'


def page(path, title, hero, main, root, desc='', small=False):
    """root: relative path from this page to the site root, ending in / or empty."""
    nav = f"""<nav class="nav-boxes" aria-label="Contents">
      <div class="box"><a href="{root}vector-theory/">Vector Theory</a><a href="{root}synthetic-media/">Synthetic Media</a></div>
      <div class="box"><a href="{root}vector-theory/terms.html">Terms</a><a href="{root}vector-theory/queries.html">Queries</a><a href="{METHOD}">Method</a>{downloads_menu(root)}<button class="theme-toggle" type="button" aria-label="Switch between light and dark">Dark</button></div>
    </nav>"""
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title if title == 'Vectors in Translation' else title + ', Vectors in Translation')}</title>
<meta name="description" content="{esc(desc)}">
{THEME_HEAD}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{STYLE}">
<link rel="stylesheet" href="{root}assets/page.css?v={stamp()}">
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="hero tr{' small' if small else ''}">
  <div class="hero-top wrap">
    <a class="logo-box" href="{VH}" aria-label="Vector Humanities, home">{mark_svg()}<span>Vector<br>Humanities</span></a>
    {nav}
  </div>
  <div class="wrap"><div class="hero-story">{hero}</div></div>
</header>
<main id="main" class="wrap">
{main}
</main>
<footer class="site-footer wrap">
  <p>Vectors in Translation. Translations made by vector translation, a <a href="{VH}">Vector Humanities</a> method. Articles by <a href="https://github.com/dmberry">David M. Berry</a>, University of Sussex.</p>
  <p>Texts CC BY 4.0. <a href="{REPO}">Source on GitHub</a></p>
</footer>
<script src="{root}assets/site.js?v={stamp()}"></script>
</body>
</html>
"""
    p = OUT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(doc, encoding='utf-8')


def langs_nav(art, current, root):
    items = []
    for t in art['texts']:
        cur = ' aria-current="true"' if t['lang'] == current else ''
        items.append(f'<a href="{root}vector-theory/{t["lang"]}/" data-keep-hash{cur} lang="{t["lang"]}">{esc(t["name"])}</a>')
    for t in art['terms_only']:
        items.append(f'<a class="soon" href="{root}vector-theory/terms.html" lang="{t["lang"]}">{esc(t["name"])}, terms</a>')
    items.append('<span class="soon" lang="tr">Türkçe, in preparation</span>')
    return '<nav class="langs" aria-label="Language">' + ''.join(items) + '</nav>'


# ---------------------------------------------------------------- reading page

def reading(slug_, art, t, d, queries, terms_index):
    lang, code = t['lang'], art['code']
    text = d['texts'][lang]
    pats = patterns(d['glossaries'].get(lang, []))
    seen, en_pats = set(), []
    for gl in d['glossaries'].values():
        for g in gl:
            if usable(g['source']) and g['source'].lower() not in seen:
                seen.add(g['source'].lower())
                en_pats.append((g['source'], re.compile(r'(?<!\w)' + re.escape(g['source']) + r'(?:s|es)?(?!\w)', re.I), None))
    en_pats.sort(key=lambda p: -len(p[0]))
    tmarks = {n['k']: chr(97 + i) for i, n in enumerate(text['tnotes'])}
    by_at = {}
    for q in queries:
        by_at.setdefault(q['at'], []).append(q)

    def answer_notes(at):
        out = ''
        for q in by_at.get(at, []):
            diff = ' The translation follows this answer and differs from the published English.' if q['differs'] else ''
            out += f'<p class="answer"><b>Query {q["n"]}.</b> {esc(q["query"])} Your answer: {esc(q["answer"])}{diff} <a href="../queries.html#q{q["n"]}">All {len(queries)} queries</a></p>'
        return out.replace('Your answer:', 'The author’s answer:')

    def margin(pid, r):
        gid = f'{code}-{lang}-{pid}'
        edit = f'{REPO}/edit/main/docs/{slug_}/{lang}/translation/{r["file"]}#L{r["line"]}'
        body = f'Paragraph {gid}, version {t["version"]}\n\nCurrent wording:\n{r["tr"][:400]}\n\nSuggested wording:\n\nReason:\n'
        comment = f'{REPO}/issues/new?title={quote(gid)}&body={quote(body)}'
        page_ = f'<span>p. {r["page"]}</span>' if r.get('page') else ''
        return (f'<div class="where"><a class="pid" href="#{pid}" title="Link to this paragraph">{pid}</a>{page_}'
                f'<a href="{edit}">Edit</a><a href="{comment}">Comment</a></div>')

    rows = [f'<div class="par head cols"><div></div><div class="cols-head en">English, as published</div><div class="cols-head">{esc(t["name"])}</div></div>']
    for r in text['rows']:
        k, pid = r['kind'], r['id']
        if k in ('title', 'heading'):
            strip = lambda s: re.sub(r'^#+ ', '', s)
            hid = 'title' if k == 'title' else f's{pid}'
            tag = 'h2' if k == 'title' else 'h3'
            where = '' if k == 'title' else f'<a class="pid" href="#{hid}">§ {pid}</a>'
            rows.append(f'<div class="par head {k}" id="{hid}"><div class="where">{where}</div>'
                        f'<{tag} class="en">{inline(strip(r["en"]))}</{tag}><{tag} lang="{lang}">{inline(strip(r["tr"]), tmarks)}</{tag}></div>')
            continue
        en = inline(re.sub(r'^Keywords ', '**Keywords** ', r['en']))
        tr = inline(r['tr'], tmarks)
        for q in by_at.get(pid, []):
            en, ok = mark_phrase(en, q['phrase'], q['n'], q.get('context'))
            if not ok:
                print('  query not placed', q['n'], pid)
        en, tr = mark_terms(en, en_pats, 'en'), mark_terms(tr, pats, 'tr')
        lit = f'<div class="lit" lang="{lang}"><p class="label">Literal</p><p>{inline(re.sub(r"\[\^[^\]]+\]", "", r["lit"]))}</p></div>' if r.get('lit') else ''
        rows.append(f'<div class="par" id="{pid}">{margin(pid, r)}<p class="en">{en}</p>'
                    f'<div class="tr" lang="{lang}"><p>{tr}</p>{lit}{answer_notes(pid)}</div></div>')

    notes = ['<section aria-labelledby="notes-head"><div class="section-bar"><h2 id="notes-head">Notes</h2></div>']
    for n in text['notes']:
        en = inline(n['en'])
        for q in by_at.get('N' + n['n'], []):
            en, _ = mark_phrase(en, q['phrase'], q['n'], q.get('context'))
        notes.append(f'<div class="par note-row" id="n{n["n"]}"><div class="where"><a class="pid" href="#n{n["n"]}">Note {n["n"]}</a></div>'
                     f'<p class="en">{en}</p><div class="tr" lang="{lang}"><p>{inline(n["tr"] or "", tmarks)}</p>{answer_notes("N" + n["n"])}</div></div>')
    notes.append('</section>')
    if text['tnotes']:
        notes.append('<section aria-labelledby="tn-head"><div class="section-bar"><h2 id="tn-head">Translator’s notes</h2></div>')
        for n in text['tnotes']:
            notes.append(f'<div class="par note-row" id="t-{n["k"]}"><div class="where"><a class="pid" href="#t-{n["k"]}">Note {tmarks[n["k"]]}</a></div>'
                         f'<p class="en"></p><div class="tr" lang="{lang}"><p>{inline(n["text"], tmarks)}</p></div></div>')
        notes.append('</section>')

    pdf = t.get('pdf_name')
    links = (f'<a href="{quote(pdf)}">PDF</a>' if pdf else '') + '<a href="corrections.html">Corrections</a>'
    state = f"""<div class="state">
    <p class="facts">Preliminary translation, version {t['version']}, {t['date']}. Drafted and checked by AI agents. No {t['english_name']} speaker has read it yet.</p>
    <p class="links">{links}</p>
    <div class="show"><label><input type="checkbox" data-show="en" checked> English</label><label><input type="checkbox" data-show="lit"> Literal</label><label><input type="checkbox" data-show="terms" checked> Terms</label></div>
  </div>"""
    hero = (f'<p class="chip">Vector translation, from English</p><h1 class="hero-head">{esc(art["title"])}</h1>'
            f'<p class="standfirst">{esc(art["subtitle"])}. {art["cite"]}. The English article beside the translation, paragraph by paragraph.</p>')
    main = (langs_nav(art, lang, '../../') + state + '<div class="reading" id="reading">' + '\n'.join(rows) + '</div>' + '\n'.join(notes)
            + f'<script type="application/json" id="terms-data">{json.dumps(terms_index, ensure_ascii=False)}</script>')
    page(f'{slug_}/{lang}/index.html', f'{art["title"]}: {t["name"]}', hero, main, '../../',
         f'{art["title"]} by David M. Berry, English beside the {t["english_name"]} vector translation.', small=True)


# ---------------------------------------------------------------- terms

def terms_page(slug_, art, d):
    order = [(t['lang'], t['name']) for t in art['texts'] + art['terms_only']]
    table, index = {}, {}
    for lang, _ in order:
        for g in d['glossaries'].get(lang, []):
            table.setdefault(g['source'].lower(), {'source': g['source']})[lang] = g
    for key, row in table.items():
        index[row['source']] = {lang: clean_target(row[lang]['target']) for lang, _ in order if lang in row}
    head = '<tr><th>English</th>' + ''.join(f'<th lang="{l}">{esc(n)}</th>' for l, n in order) + '</tr>'
    body = []
    for key in sorted(table):
        row = table[key]
        cells = ''
        for lang, _ in order:
            g = row.get(lang)
            if not g:
                cells += '<td></td>'
                continue
            comp = f'<small>not {esc(", ".join(g["competitors"]))}</small>' if g['competitors'] else ''
            cells += f'<td lang="{lang}">{inline(g["target"])}{comp}</td>'
        body.append(f'<tr id="{slug(row["source"])}"><td>{esc(row["source"])}</td>{cells}</tr>')
    n_all = sum(1 for r in table.values() if all(l in r for l, _ in order))
    hero = (f'<p class="chip">{esc(art["title"])}</p><h1 class="hero-head">Terms</h1>'
            '<p class="standfirst">One row for each English term and one column for each language, with the alternatives that were considered and set aside.</p>')
    main = (f'<p class="facts lead-facts">{len(table)} English terms across {len(order)} glossaries, {n_all} of them decided in every language. Each language’s terms were chosen from a corpus of published texts in that language. The evidence for each choice is in that language’s term file.</p>'
            '<p class="filter"><label for="term-filter">Find a term</label> <input id="term-filter" type="search" autocomplete="off"></p>'
            f'<div class="table-wrap"><table class="terms"><thead>{head}</thead><tbody>{"".join(body)}</tbody></table></div>')
    page(f'{slug_}/terms.html', f'{art["title"]}: terms', hero, main, '../', 'Terms of the translations, language by language.', small=True)
    return index


# ---------------------------------------------------------------- queries

def sentence(par, needle):
    for s in re.split(r'(?<=[.!?])\s+(?=[A-Z“"])', par):
        if needle in s:
            return s
    return par


def queries_page(slug_, art, d, queries):
    first = d['texts'][art['texts'][0]['lang']]
    rows = {r['id']: r['en'] for r in first['rows']}
    rows.update({'N' + n['n']: n['en'] for n in first['notes']})
    items = []
    for q in queries:
        par = re.sub(r'\[\^[^\]]+\]', '', rows[q['at']])
        s = sentence(par, q.get('context') or q['phrase'])
        s_html, _ = mark_phrase(esc(s), q['phrase'], q['n'], q.get('context'))
        anchor = 'n' + q['at'][1:] if q['at'].startswith('N') else q['at']
        place = f'Note {q["at"][1:]}' if q['at'].startswith('N') else f'Paragraph {q["at"]}'
        links = ', '.join(f'<a href="{t["lang"]}/#{anchor}" lang="{t["lang"]}">{esc(t["name"])}</a>' for t in art['texts'])
        diff = '<dt>Published text</dt><dd>The translations follow the answer and differ from the published English here.</dd>' if q['differs'] else ''
        items.append(f"""<div class="item" id="q{q['n']}"><h3>Query {q['n']}</h3><div>
      <p class="quoted">{s_html}</p>
      <dl class="record"><dt>Place</dt><dd>{place}. Read it in {links}</dd><dt>Question</dt><dd>{esc(q['query'])}</dd><dt>Answer</dt><dd>{esc(q['answer'])}</dd>{diff}</dl></div></div>""")
    nd = sum(1 for q in queries if q['differs'])
    hero = (f'<p class="chip">{esc(art["title"])}</p><h1 class="hero-head">Queries on the English</h1>'
            '<p class="standfirst">Places where translating showed that the published English could be read in more than one way, with the author’s answer to each.</p>')
    main = (f'<p class="open">{len(queries)} places so far. In {nd} of them every translation follows the answer and so differs from the published English.</p>' + '\n'.join(items))
    page(f'{slug_}/queries.html', f'{art["title"]}: queries on the English', hero, main, '../', 'Queries on the English raised by translating it.', small=True)


# ---------------------------------------------------------------- corrections

def change_lists(folder):
    out = []
    files = sorted((folder / 'checks' / 'review').glob('changes-*.py'), key=lambda p: int(re.search(r'(\d+)', p.stem).group(1)))
    for f in files:
        src = f.read_text(encoding='utf-8')
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        note = ast.get_docstring(tree) or ' '.join(l.lstrip('# ').strip() for l in src.split('\n') if l.startswith('#'))
        pairs = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == 'C' for t in node.targets):
                try:
                    for item in ast.literal_eval(node.value):
                        pairs.append((item[-2], item[-1], item[0] if len(item) == 3 else ''))
                except (ValueError, SyntaxError):
                    pass
        if pairs:
            out.append({'n': int(re.search(r'(\d+)', f.stem).group(1)), 'note': note, 'pairs': pairs})
    return out


def word_diff(a, b):
    tok = lambda x: re.findall(r'\s+|\w+|[^\w\s]', x)
    ta, tb = tok(a), tok(b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == 'equal':
            out.append(esc(''.join(ta[i1:i2])))
        else:
            if i2 > i1:
                out.append(f'<del>{esc("".join(ta[i1:i2]))}</del>')
            if j2 > j1:
                out.append(f'<ins>{esc("".join(tb[j1:j2]))}</ins>')
    return ''.join(out)


def corrections_page(slug_, art, t, private):
    lists = change_lists(private / t['folder'])
    total = sum(len(l['pairs']) for l in lists)
    secs = []
    for l in lists:
        rows = ''.join(f'<li lang="{t["lang"]}">{word_diff(a, b)}</li>' for a, b, _ in l['pairs'])
        note = ''  # the working note of each round is not printed: it was written for the translation session, not for readers
        secs.append(f'<div class="item" id="round-{l["n"]}"><h3>Round {l["n"]}</h3><div>{note}<p class="facts">{len(l["pairs"])} changes</p><ol class="changes">{rows}</ol></div></div>')
    hero = (f'<p class="chip">{esc(art["title"])}, {esc(t["name"])}</p><h1 class="hero-head">Corrections</h1>'
            '<p class="standfirst">Every change made to the translation after its first full version, round by round, with the words removed and the words added.</p>')
    main = (f'<p class="open">{total} changes in {len(lists)} rounds, up to version {t["version"]}. <a href="./">Back to the text</a></p>' + '\n'.join(secs))
    page(f'{slug_}/{t["lang"]}/corrections.html', f'{art["title"]}, {t["name"]}: corrections', hero, main, '../../', 'Corrections to the translation, round by round.', small=True)
    return total, len(lists)


# ---------------------------------------------------------------- landing pages

def article_page(slug_, art, counts):
    entries = []
    for t in art['texts']:
        c, r = counts[t['lang']]
        entries.append(f'<div class="item"><h3 lang="{t["lang"]}"><a href="{t["lang"]}/">{esc(t["name"])}</a></h3><div><p>Preliminary translation, version {t["version"]}, {t["date"]}. Drafted and checked by AI agents, {c} corrections in {r} rounds. No {t["english_name"]} speaker has read it yet.</p>'
                       f'<p class="links"><a href="{t["lang"]}/">Read beside the English</a><a href="{t["lang"]}/corrections.html">Corrections</a></p></div></div>')
    for t in art['terms_only']:
        entries.append(f'<div class="item"><h3 lang="{t["lang"]}">{esc(t["name"])}</h3><div><p>Terms decided. The text is not yet on this site.</p><p class="links"><a href="terms.html">Terms</a></p></div></div>')
    entries.append('<div class="item"><h3 lang="tr">Türkçe</h3><div><p>In preparation.</p></div></div>')
    hero = (f'<p class="chip">Vector translation, from English</p><h1 class="hero-head">{esc(art["title"])}</h1>'
            f'<p class="standfirst">{esc(art["subtitle"])}. {art["cite"]}, <a href="{art["doi"]}">published text</a>, CC BY 4.0.</p>')
    main = ('<section><div class="section-bar"><h2>Languages</h2></div>' + '\n'.join(entries) + '</section>'
            '<section><div class="section-bar"><h2>Across the languages</h2></div>'
            '<div class="item"><h3><a href="terms.html">Terms</a></h3><div><p>Each English term with its rendering in every language and the alternatives set aside.</p></div></div>'
            '<div class="item"><h3><a href="queries.html">Queries on the English</a></h3><div><p>Places where translating showed the published English could be read in more than one way, with the author’s answers.</p></div></div></section>')
    page(f'{slug_}/index.html', art['title'], hero, main, '../', f'{art["title"]} in translation.')


def front_page(arts):
    hero = ('<p class="chip">Vector Humanities</p><h1 class="hero-head">Vectors in Translation</h1>'
            '<p class="standfirst">Two articles by David M. Berry translated from English by vector translation, each shown beside the English with its terms, its corrections and the questions the translating raised.</p>')
    main = ('<section><div class="section-bar"><h2>Articles</h2></div>'
            '<div class="item"><h3><a href="vector-theory/">Vector Theory</a></h3><div><p>Epistemology, Political Economy, and Probabilistic Computation. <i>Philosophy &amp; Technology</i> 39, 2026. Norwegian and French on this site, five more languages with their terms decided.</p><p class="links"><a href="vector-theory/nb/" lang="nb">Norsk bokmål</a><a href="vector-theory/fr/" lang="fr">Français</a><a href="vector-theory/terms.html">Terms</a><a href="vector-theory/queries.html">Queries</a></p></div></div>'
            '<div class="item"><h3>Synthetic media and computational capitalism</h3><div><p><i>AI &amp; Society</i> 40, 2025. In preparation in seven languages.</p></div></div></section>')
    page('index.html', 'Vectors in Translation', hero, main, '', 'Articles by David M. Berry in vector translation.')
    page('synthetic-media/index.html', 'Synthetic media and computational capitalism',
         '<p class="chip">Vector translation, from English</p><h1 class="hero-head">Synthetic Media</h1><p class="standfirst">Synthetic media and computational capitalism. David M. Berry, <i>AI &amp; Society</i> 40, 2025.</p>',
         '<p class="open">In preparation in seven languages. Nothing is on this site yet.</p>', '../', small=True)


def copy_public(slug_, art, private):
    """The files a reader may edit or download, under the same names as in the private folders."""
    dst = OUT / slug_ / 'en'
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy(private / art['english'], dst / Path(art['english']).name)
    for t in art['texts']:
        folder, base = private / t['folder'], OUT / slug_ / t['lang']
        for kind in ('translation', 'literal'):
            (base / kind).mkdir(parents=True, exist_ok=True)
            for f in sorted((folder / 'text' / kind).glob('0*.md')):
                shutil.copy(f, base / kind / f.name)
        shutil.copy(folder / t['glossary'], base / 'glossary.csv')
        pdfs = sorted((folder / 'pdf').glob('*(Current).pdf'))
        if pdfs:
            name = pdfs[0].name.replace(' (Current)', '')
            shutil.copy(pdfs[0], base / name)
            t['pdf_name'] = name
            DOWNLOADS.append((art['title'], t['name'], t['lang'], f'{slug_}/{t["lang"]}/{name}'))
            m = re.search(r'-v(\d+)-(\d{4})-(\d{2})-(\d{2})', name)
            if m:
                months = 'January February March April May June July August September October November December'.split()
                t['version'] = m.group(1)
                t['date'] = f'{int(m.group(4))} {months[int(m.group(3)) - 1]} {m.group(2)}'


def write(articles, data, private):
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / 'assets').mkdir(parents=True)
    (OUT / '.nojekyll').write_text('')
    for f in ('page.css', 'site.js'):
        shutil.copy(HERE / 'assets' / f, OUT / 'assets' / f)
    for slug_, art in articles.items():
        d = data[slug_]
        queries = json.loads((HERE / 'queries' / f'{slug_}.json').read_text(encoding='utf-8'))
        copy_public(slug_, art, private)
        index = terms_page(slug_, art, d)
        counts = {}
        for t in art['texts']:
            reading(slug_, art, t, d, queries, index)
            counts[t['lang']] = corrections_page(slug_, art, t, private)
        queries_page(slug_, art, d, queries)
        article_page(slug_, art, counts)
        print(slug_, 'corrections', counts)
    front_page(articles)
