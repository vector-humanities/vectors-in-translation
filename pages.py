"""Write the static pages from the collected data. Called by build.py."""
import ast, difflib, html, json, re, shutil
from pathlib import Path
from urllib.parse import quote

import sentences

HERE = Path(__file__).resolve().parent
OUT = HERE / 'docs'
REPO = 'https://github.com/vector-humanities/vectors-in-translation'  # placeholder: the repository is not yet created or named
VH = 'https://vector-humanities.github.io/'
SITE = 'https://vector-humanities.github.io/vectors-in-translation/'
METHOD = 'https://vector-humanities.github.io/vector-translation/'
FONTS = 'https://fonts.googleapis.com/css2?family=Gloock&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,600;1,7..72,400&family=Familjen+Grotesk:wght@500;600;700&display=swap'
STYLE = 'https://vector-humanities.github.io/assets/style.css?v=15'
ARTICLE_WORDS = r"(?:la|le|les|l'|l’|el|los|las|der|die|das|o|a|os|as)\s+"


def esc(s):
    return html.escape(s, quote=False)


def inline(s, tnote_marks=None, ids=None):
    """Markdown inline to HTML: bold, italic, note references.
    ids: a set shared over one page. The first call of each note found while it is given gets an id, so the note can link back."""
    s = esc(s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'\*(.+?)\*', r'<i>\1</i>', s)

    def ref(m):
        k = m.group(1)
        anchor = ''
        if ids is not None and k not in ids:
            ids.add(k)
            anchor = f' id="r-{k}"'
        if k.isdigit():
            return f'<sup class="nr"{anchor}><a href="#n{k}">{k}</a></sup>'
        mark = (tnote_marks or {}).get(k, k)
        return f'<sup class="nr tn"{anchor}><a href="#t-{k}">{mark}</a></sup>'
    return re.sub(r'\[\^([^\]]+)\]', ref, s)


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def clean_target(t):
    t = re.sub(r'\([^)]*\)', '', t)
    # a glossary cell may carry an instruction after the word: keep the word
    t = re.split(r',\s*(?:first use|glossed|masculine|feminine|los |las )|;\s*(?:verb |"|«)|\s+only in\b', t)[0]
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
        # inflected forms listed in the glossary are matched as whole words, the longest first
        forms = sorted(g.get('forms') or [], key=len, reverse=True)
        if forms:
            t = '(?<!\\w)(?:' + '|'.join(re.escape(x) for x in forms) + ')(?!\\w)|' + t
        out.append((g['source'], e, re.compile(t, re.I)))
    return sorted(out, key=lambda p: -len(p[0]))


def mark_terms(h, pats, side, seen=None):
    """Wrap the first occurrence of each term in a span, outside tags and outside earlier spans.
    seen: terms already marked earlier in the same paragraph, which are not marked again."""
    for key, e, t in pats:
        if seen is not None and key in seen:
            continue
        rx = e if side == 'en' else t
        parts = re.split(r'(<span class="term".*?</span>|<sup.*?</sup>|<[^>]+>)', h)
        for i, part in enumerate(parts):
            if part.startswith('<'):
                continue
            m = rx.search(part)
            if m:
                parts[i] = part[:m.start()] + f'<span class="term" data-term="{esc(key)}" tabindex="0" role="button">{m.group(0)}</span>' + part[m.end():]
                if seen is not None:
                    seen.add(key)
                break
        h = ''.join(parts)
    return h


def mark_phrase(h, phrase, n, context=None):
    """Mark the phrase, inside its context where one is given, so that the right occurrence is taken."""
    p = esc(phrase)
    start = h.find(esc(context)) if context else 0
    if start < 0:
        return h, False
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


CURRENT = 'vector-theory'  # the article whose pages are being written: the Concepts link in the navigation goes to its table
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
    return f'<details class="dl pop"><summary>Download</summary><div class="dl-list">{out}</div></details>'


def page(path, title, hero, main, root, desc='', small=False, nav_extra=''):
    """root: relative path from this page to the site root, ending in / or empty."""
    nav = f"""<nav class="nav-boxes" aria-label="Contents">
      <div class="box"><a href="{root}vector-theory/">Vector Theory</a><a href="{root}synthetic-media/">Synthetic Media</a></div>
      <div class="box"><a href="{root}{CURRENT}/concepts.html">Concepts</a><a href="{METHOD}">Method</a><button type="button" class="about-link" data-about>About</button>{downloads_menu(root)}<button class="theme-toggle" type="button" aria-label="Switch between light and dark">Dark</button>{nav_extra}</div>
    </nav>"""
    if hero is None:
        # reading pages: a short band, so that the text starts near the top
        header = f"""<header class="band"><div class="wrap">
    <a class="home" href="{root}" aria-label="Vectors in Translation, front page">{mark_svg()}<span>Vectors in Translation</span></a>
    <nav class="band-nav" aria-label="Contents"><a href="{root}vector-theory/">Vector Theory</a><a href="{root}synthetic-media/">Synthetic Media</a><a href="{root}{CURRENT}/concepts.html">Concepts</a><a href="{METHOD}">Method</a><button type="button" class="about-link" data-about>About</button>{downloads_menu(root)}<button class="theme-toggle" type="button" aria-label="Switch between light and dark">Dark</button>{nav_extra}</nav>
  </div></header>"""
    else:
        header = f"""<header class="hero tr{' small' if small else ''}">
  <div class="hero-top wrap">
    <a class="logo-box" href="{VH}" aria-label="Vector Humanities, home">{mark_svg()}<span>Vector<br>Humanities</span></a>
    {nav}
  </div>
  <div class="wrap"><div class="hero-story">{hero}</div></div>
</header>"""
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title if title == 'Vectors in Translation' else title + ', Vectors in Translation')}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:site_name" content="Vectors in Translation">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="article">
<meta property="og:url" content="{SITE}{path[:-10] if path.endswith('index.html') else path}">
<meta property="og:image" content="https://vector-humanities.github.io/assets/og-card.png?v=3">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
{THEME_HEAD}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="{STYLE}">
<link rel="stylesheet" href="{root}assets/page.css?v={stamp()}">
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
{header}
<dialog class="settings-dialog about-dialog" id="about" aria-labelledby="about-title">
  <div class="sd-head"><h2 id="about-title">Vectors in Translation</h2><button type="button" class="sd-close" data-about-close aria-label="Close">×</button></div>
  <section>
    <p>Articles by David M. Berry in translation, each shown beside the English, paragraph by paragraph.</p>
    <p>The translations are preliminary. They were made with the vector translation kit, an experimental set of methods using AI agents to perform multiple attempts at translation, using a corpus to guide word choice and translation veracity. Each page gives the version it shows and says whether a speaker of the language has read it.</p>
    <p>Corrections are welcome. On a reading page, choose a paragraph's number or Correction in the bar, change the wording and send it. A GitHub account is needed for that step.</p>
    <p>The articles and their translations are licensed CC BY 4.0.</p>
  </section>
  <section><p class="links"><a href="{METHOD}">The method</a><a href="{VH}">Vector Humanities</a><a href="{REPO}">Source on GitHub</a><a href="{root}suggestions.html">Suggestions from readers</a></p></section>
</dialog>
<main id="main" class="wrap">
{main}
</main>
<footer class="site-footer wrap">
  <p>Vectors in Translation. Translations made by vector translation, a <a href="{VH}">Vector Humanities</a> method. Articles by <a href="https://github.com/dmberry">David M. Berry</a>, University of Sussex.</p>
  <p>Texts CC BY 4.0. <a href="{root}suggestions.html">Suggestions from readers</a>, <a href="{REPO}">source on GitHub</a></p>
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
        items.append(f'<a class="soon" href="{root}vector-theory/concepts.html" lang="{t["lang"]}">{esc(t["name"])}, concepts</a>')
    return '<nav class="langs" aria-label="Language">' + ''.join(items) + '</nav>'


TYPE_BUTTONS = (
    '<button type="button" data-type="size" data-step="-1" aria-label="Smaller text" title="Smaller text"><span class="a-small">A</span></button>'
    '<button type="button" data-type="size" data-step="1" aria-label="Larger text" title="Larger text"><span class="a-large">A</span></button>'
    '<button type="button" class="lead" data-type="lead" data-value="1.25" aria-pressed="false" aria-label="Line spacing 1.25" title="Line spacing 1.25">1.25</button>'
    '<button type="button" class="lead" data-type="lead" data-value="1.5" aria-pressed="true" aria-label="Line spacing 1.5" title="Line spacing 1.5">1.5</button>'
    '<button type="button" class="lead" data-type="lead" data-value="2" aria-pressed="false" aria-label="Line spacing 2" title="Line spacing 2">2</button>'
    '<button type="button" data-type="reset" aria-label="Reset text" title="Reset text"><svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><path d="M4.5 10a5.5 5.5 0 1 0 1.8-4.1M4 3.5v3h3" stroke="currentColor" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></button>')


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
    ref_ids = set()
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
        page_ = f'<p>Page {r["page"]} of the article</p>' if r.get('page') else ''
        return (f'<details class="num pop"><summary class="pid" title="Share or correct this paragraph">{pid}</summary><div class="menu">{page_}'
                f'<div class="share-items"></div>'
                f'<button type="button" class="hr" data-suggest>Suggest a correction</button><a href="{comment}">Comment</a></div></details>')

    rows = [f'<div class="par head cols"><div></div><div class="cols-head en">English, as published</div><div class="cols-head">{esc(t["name"])}</div></div>']
    for r in text['rows']:
        k, pid = r['kind'], r['id']
        if k in ('title', 'heading'):
            strip = lambda s: re.sub(r'^#+ ', '', s)
            hid = 'title' if k == 'title' else f's{pid}'
            tag = 'h2' if k == 'title' else 'h3'
            where = f'<a class="pid" href="#{hid}">§ {pid}</a>' if k == 'heading' and pid.isdigit() else ''
            rows.append(f'<div class="par head {k}" id="{hid}"><div class="num">{where}</div>'
                        f'<{tag} class="en">{inline(strip(r["en"]))}</{tag}><{tag} lang="{lang}">{inline(strip(r["tr"]), tmarks, ref_ids)}</{tag}></div>')
            continue
        if k == 'keywords':
            en = mark_terms(inline(re.sub(r'^Keywords ', '**Keywords** ', r['en'])), en_pats, 'en')
            tr = mark_terms(inline(r['tr'], tmarks, ref_ids), pats, 'tr')
        else:
            # sentence by sentence, so that a sentence and its counterpart can be shown together
            se, st = sentences.split(r['en']), sentences.split(r['tr'])
            ge, gt = {}, {}
            for g, (ie, it) in enumerate(sentences.pair(se, st)):
                ge.update({i: g for i in ie})
                gt.update({i: g for i in it})
            placed, seen_e, seen_t, en, tr = set(), set(), set(), '', ''
            for i, sen in enumerate(se):
                h = inline(sen)
                for q in by_at.get(pid, []):
                    if q['n'] not in placed:
                        h, ok = mark_phrase(h, q['phrase'], q['n'], q.get('context'))
                        if ok:
                            placed.add(q['n'])
                en += f'<span class="s" data-g="{ge[i]}" data-i="{i}">{mark_terms(h, en_pats, "en", seen_e)}</span>'
            at = 0  # where each sentence starts in the paragraph's text, so that one sentence can be opened for correction
            for i, sen in enumerate(st):
                tr += f'<span class="s" data-g="{gt[i]}" data-o="{at}" data-n="{len(sen)}">{mark_terms(inline(sen, tmarks, ref_ids), pats, "tr", seen_t)}</span>'
                at += len(sen)
            for q in by_at.get(pid, []):
                if q['n'] not in placed:
                    print('  query not placed', q['n'], pid)
        lit = f'<div class="lit" lang="{lang}"><p class="label">Literal</p><p>{inline(re.sub(r"\[\^[^\]]+\]", "", r["lit"]))}</p></div>' if r.get('lit') else ''
        rows.append(f'<div class="par" id="{pid}" data-file="{esc(r["file"])}" data-line="{r["line"]}">{margin(pid, r)}<p class="en">{en}</p>'
                    f'<div class="tr" lang="{lang}"><p>{tr}</p>{lit}{answer_notes(pid)}</div></div>')

    notes = ['<section aria-labelledby="notes-head"><div class="section-bar"><h2 id="notes-head">Notes</h2></div>']
    for n in text['notes']:
        en = inline(n['en'])
        for q in by_at.get('N' + n['n'], []):
            en, _ = mark_phrase(en, q['phrase'], q['n'], q.get('context'))
        notes.append(f'<div class="par note-row" id="n{n["n"]}"><div class="num"><a class="pid" href="#r-{n["n"]}" title="Back to the text">Note {n["n"]} <span aria-hidden="true">↑</span></a></div>'
                     f'<p class="en">{en}</p><div class="tr" lang="{lang}"><p>{inline(n["tr"] or "", tmarks, ref_ids)}</p>{answer_notes("N" + n["n"])}</div></div>')
    notes.append('</section>')
    if text['tnotes']:
        notes.append('<section aria-labelledby="tn-head"><div class="section-bar"><h2 id="tn-head">Translator’s notes</h2></div>')
        for n in text['tnotes']:
            notes.append(f'<div class="par note-row" id="t-{n["k"]}"><div class="num"><a class="pid" href="#r-{n["k"]}" title="Back to the text">Note {tmarks[n["k"]]} <span aria-hidden="true">↑</span></a></div>'
                         f'<p class="en"></p><div class="tr" lang="{lang}"><p>{inline(n["text"], tmarks)}</p></div></div>')
        notes.append('</section>')

    pdf = t.get('pdf_name')
    picks = ''.join(f'<a href="../{x["lang"]}/" data-keep-hash lang="{x["lang"]}"{" aria-current=\"true\"" if x["lang"] == lang else ""}>{esc(x["name"])}</a>' for x in art['texts'])
    picks += ''.join(f'<a class="soon" href="../concepts.html" lang="{x["lang"]}">{esc(x["name"])}, concepts only</a>' for x in art['terms_only'])
    bar = f"""<div class="readbar"><div class="readbar-in">
    <details class="pick pop"><summary lang="{lang}" title="Language">{esc(t['name'])}</summary><div class="pick-list">{picks}</div></details>
    <p class="state">Preliminary, version {t['version']}, {t['date']}. Not yet read by {'an' if t['english_name'][0] in 'AEIOU' and not t['english_name'].startswith('Eu') else 'a'} {t['english_name']} speaker. <a href="corrections.html">Corrections</a></p>
    <div class="seg" role="group" aria-label="Show">
      <label><input type="checkbox" data-show="en" checked><span>English</span></label>
      <label><input type="checkbox" data-show="terms" checked><span>Concepts</span></label>
      <label><input type="checkbox" data-show="sent"><span title="Select a sentence in either language to mark it and its counterpart">Sentences</span></label>
    </div>
    <div class="typeset bar-type" role="group" aria-label="Text size and line spacing">{TYPE_BUTTONS}</div>
    <span class="gap" aria-hidden="true"></span>
    <details class="sharemenu pop"><summary class="btn ico" aria-label="Share" title="Share the marked sentence, or the paragraph at the top of the window"><svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3.5M7.5 7.5 12 3l4.5 4.5M5 12.5V19a1.5 1.5 0 0 0 1.5 1.5h11A1.5 1.5 0 0 0 19 19v-6.5"/></svg></summary><div class="menu right"><div class="share-items"></div></div></details>
    <button type="button" class="btn ico" data-suggest-bar aria-label="Send a correction" title="Send a correction to the marked sentence, or to the paragraph at the top of the window"><svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h4L19.5 8.5a2.1 2.1 0 0 0-4-4L4 16v4zM14 6l4 4"/></svg><span class="t">Correction</span></button>
    {f'<a class="btn ico" href="{quote(pdf)}" download aria-label="Download the PDF" title="Download the PDF"><svg viewBox="0 0 24 24" width="17" height="17" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3.5V15M7.5 11 12 15.5 16.5 11M5 20.5h14"/></svg></a>' if pdf else ''}
  </div></div>"""
    cog = '<button type="button" class="cog" data-settings aria-label="Settings" title="Settings"><svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg></button>'
    dialog = f"""<dialog class="settings-dialog" id="settings" aria-labelledby="settings-title">
  <div class="sd-head"><h2 id="settings-title">Settings</h2><button type="button" class="sd-close" data-settings-close aria-label="Close">×</button></div>
  <section><h3>Text</h3>
    <div class="sd-row"><span>Size and line spacing</span><div class="typeset" role="group" aria-label="Text size and line spacing">{TYPE_BUTTONS}</div></div>
  </section>
  <section><h3>Show</h3>
    <label class="sd-check"><input type="checkbox" data-show="lit"> <span>Literal version</span></label>
    <p class="facts">A close, word-for-word version of the English, shown under each paragraph.{' ' + esc(t['lit_note']) if t.get('lit_note') else ''}</p>
  </section>
  <section><h3>Appearance</h3>
    <div class="sd-row"><span>Light or dark</span><div class="typeset themeset" role="group" aria-label="Light or dark"><button type="button" data-theme-set="light">Light</button><button type="button" data-theme-set="dark">Dark</button></div></div>
  </section>
</dialog>"""
    title = (f'<div class="titleblock"><h1>{esc(art["title"])}</h1>'
             f'<p>{esc(art["subtitle"])}. <a href="{art["doi"]}" title="The published article">{art["cite"]}</a>. Vector translation from the English.</p></div>')
    rail = ('<aside class="rail" aria-label="Concept">'
            '<div class="box empty" id="concept-box" aria-live="polite"><p class="hint">Select an underlined word to see the concept here.</p></div></aside>')
    main = (title + bar + dialog + '<div class="layout"><div class="text">'
            + f'<div class="reading" id="reading" data-version="{t["version"]}" data-lang-name="{esc(t["name"])}" data-english-name="{esc(t["english_name"])}" data-cite="{esc(art["cite_plain"])}" data-title="{esc(art["title"])}" data-repo="{REPO}" data-slug="{slug_}" data-lang="{lang}" data-code="{code}">' + '\n'.join(rows) + '</div>' + '\n'.join(notes)
            + '</div>' + rail + '</div>'
            + f'<script type="application/json" id="terms-data">{json.dumps(terms_index, ensure_ascii=False)}</script>')
    page(f'{slug_}/{lang}/index.html', f'{art["title"]}: {t["name"]}', None, main, '../../',
         f'{art["title"]} by David M. Berry, English beside the {t["english_name"]} vector translation.', nav_extra=cog)


# ---------------------------------------------------------------- terms

def terms_page(slug_, art, d):
    order = [(t['lang'], t['name']) for t in art['texts'] + art['terms_only']]
    table, index = {}, {}
    for lang, _ in order:
        for g in d['glossaries'].get(lang, []):
            table.setdefault(g['source'].lower(), {'source': g['source']})[lang] = g
    for key, row in table.items():
        index[row['source']] = {lang: row[lang].get('word') or clean_target(row[lang]['target']) for lang, _ in order if lang in row}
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
            cells += f'<td lang="{lang}">{inline(g.get("word") or g["target"])}{comp}</td>'
        body.append(f'<tr id="{slug(row["source"])}"><td>{esc(row["source"])}</td>{cells}</tr>')
    n_all = sum(1 for r in table.values() if all(l in r for l, _ in order))
    hero = (f'<p class="chip">{esc(art["title"])}</p><h1 class="hero-head">Concepts</h1>'
            '<p class="standfirst">One row for each concept in the English and one column for each language, with the alternatives that were considered and set aside.</p>')
    main = (f'<p class="facts lead-facts">{len(table)} concepts across {len(order)} glossaries, {n_all} of them decided in every language. Each language’s words were chosen from a corpus of published texts in that language. The evidence for each choice is in that language’s glossary file.</p>'
            '<p class="filter"><label for="term-filter">Find a concept</label> <input id="term-filter" type="search" autocomplete="off"></p>'
            f'<div class="table-wrap"><table class="terms"><thead>{head}</thead><tbody>{"".join(body)}</tbody></table></div>')
    page(f'{slug_}/concepts.html', f'{art["title"]}: concepts', hero, main, '../', 'Concepts of the article in each language.', small=True)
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
        entries.append(f'<div class="item"><h3 lang="{t["lang"]}">{esc(t["name"])}</h3><div><p>Concepts decided. The text is not yet on this site.</p><p class="links"><a href="concepts.html">Concepts</a></p></div></div>')
    hero = (f'<p class="chip">Vector translation, from English</p><h1 class="hero-head">{esc(art["title"])}</h1>'
            f'<p class="standfirst">{esc(art["subtitle"])}. {art["cite"]}, <a href="{art["doi"]}">published text</a>, CC BY 4.0.</p>')
    if art.get('coming'):
        entries.append(f'<div class="item"><h3>In preparation</h3><div><p>{esc(art["coming"])}</p></div></div>')
    main = ('<section><div class="section-bar"><h2>Languages</h2></div>' + '\n'.join(entries) + '</section>'
            '<section><div class="section-bar"><h2>Across the languages</h2></div>'
            '<div class="item"><h3><a href="concepts.html">Concepts</a></h3><div><p>Each concept of the English with its rendering in every language and the alternatives set aside.</p></div></div>'
            '</section>')
    page(f'{slug_}/index.html', art['title'], hero, main, '../', f'{art["title"]} in translation.')


def front_page(arts):
    hero = ('<p class="chip">Vector Humanities</p><h1 class="hero-head">Vectors in Translation</h1>'
            '<p class="standfirst">Articles by David M. Berry translated from English by vector translation, each shown beside the English, paragraph by paragraph, with its concepts and its corrections.</p>')
    items = ''
    for slug_, art in arts.items():
        links = ''.join(f'<a href="{slug_}/{t["lang"]}/" lang="{t["lang"]}">{esc(t["name"])}</a>' for t in art['texts'])
        n = len(art['texts'])
        items += (f'<div class="item"><h3><a href="{slug_}/">{esc(art["title"])}</a></h3><div><p>{esc(art["subtitle"])}. <a href="{art["doi"]}">{art["cite"]}</a>. '
                  f'{n} translation{"" if n == 1 else "s"} on this site.{" " + esc(art["coming"]) if art.get("coming") else ""}</p>'
                  f'<p class="links">{links}<a href="{slug_}/concepts.html">Concepts</a></p></div></div>')
    main = '<section><div class="section-bar"><h2>Articles</h2></div>' + items + '</section>'
    page('index.html', 'Vectors in Translation', hero, main, '', 'Articles by David M. Berry in vector translation.')


def review_page(arts):
    """Suggestions from readers, read from the repository's open issues when the page is opened."""
    index = [{'slug': s_, 'title': a['title'], 'code': a['code'], 'texts': [{'lang': t['lang'], 'name': t['name']} for t in a['texts']]} for s_, a in arts.items()]
    hero = ('<p class="chip">Vectors in Translation</p><h1 class="hero-head">Suggestions from readers</h1>'
            '<p class="standfirst">Corrections that readers have sent from the reading pages, listed by translation. Each one is an issue in the repository, and a pull request that makes the change.</p>')
    main = ('<p class="open" id="review-state" aria-live="polite">Reading the open suggestions from GitHub.</p><div id="review"></div>'
            f'<script type="application/json" id="review-data">{json.dumps({"repo": REPO, "articles": index}, ensure_ascii=False)}</script>'
            f'<script src="assets/review.js?v={stamp()}"></script>')
    page('suggestions.html', 'Suggestions from readers', hero, main, '', 'Corrections sent by readers.', small=True)


def copy_public(slug_, art, private):
    """The files a reader may edit or download, under the same names as in the private folders."""
    dst = OUT / slug_ / 'en'
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy(private / art['english'], dst / Path(art['english']).name)
    for t in art['texts']:
        folder, base = private / t['folder'], OUT / slug_ / t['lang']
        for kind, key in (('translation', 'tr_dir'), ('literal', 'lit_dir')):
            (base / kind).mkdir(parents=True, exist_ok=True)
            for f in sorted((folder / t.get(key, 'text/' + kind)).glob('0*.md')):
                shutil.copy(f, base / kind / f.name)
        # the public glossary has the words only: the working notes of a glossary are not published
        import csv
        with open(folder / t['glossary'], encoding='utf-8', newline='') as f:
            rows_ = list(csv.DictReader(f))
        cols = [c for c in ('source', 'target', 'word', 'forms', 'competitors') if any((r.get(c) or '').strip() for r in rows_)]
        with open(base / 'glossary.csv', 'w', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            w.writerow(cols)
            for r in rows_:
                w.writerow([(r.get(c) or '').strip() for c in cols])
        t.setdefault('version', '1')
        t.setdefault('date', '')
        pdfs = sorted((folder / 'pdf').glob(t.get('pdf', '*(Current).pdf')))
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
    for f in ('page.css', 'site.js', 'review.js'):
        shutil.copy(HERE / 'assets' / f, OUT / 'assets' / f)
    global CURRENT
    for slug_, art in articles.items():
        CURRENT = slug_
        d = data[slug_]
        # queries on the English are kept out of the public site: the file, when present, is in the ignored _tmp folder
        queries = []
        copy_public(slug_, art, private)
        index = terms_page(slug_, art, d)
        gl = HERE / 'glosses' / f'{slug_}.json'
        rows_en = {r['id']: r['en'] for r in next(iter(d['texts'].values()))['rows']}
        glosses = {}
        for x in (json.loads(gl.read_text(encoding='utf-8')) if gl.exists() else []):
            # a gloss is the article's own words: refuse one that is not found in the paragraph it names
            if all(part in rows_en.get(x['at'], '') for part in x['text'].split(' … ')):
                glosses[x['term'].lower()] = {'text': x['text'], 'at': x['at']}
            else:
                print('  gloss not verbatim, left out:', x['term'])
        index = {k: {'langs': v, 'gloss': glosses.get(k.lower())} for k, v in index.items()}
        counts = {}
        for t in art['texts']:
            reading(slug_, art, t, d, queries, index)
            counts[t['lang']] = corrections_page(slug_, art, t, private)
        article_page(slug_, art, counts)
        print(slug_, 'corrections', counts)
    CURRENT = 'vector-theory'
    front_page(articles)
    review_page(articles)
