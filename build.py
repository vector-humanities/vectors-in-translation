"""Build the translations site from the private translation folders.

Usage: python3 build.py            (writes data/ and site/)

Reads only. Nothing is written outside this folder. Standard library only.
"""
import csv, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parent / 'translations'

ARTICLES = {
    'vector-theory': {
        'code': 'vt',
        'title': 'Vector Theory',
        'subtitle': 'Epistemology, Political Economy, and Probabilistic Computation',
        'cite': 'David M. Berry, <i>Philosophy &amp; Technology</i> 39, article 149, 2026',
        'doi': 'https://doi.org/10.1007/s13347-026-01162-w',
        'cite_plain': 'David M. Berry, “Vector Theory: Epistemology, Political Economy, and Probabilistic Computation”, Philosophy & Technology 39, article 149 (2026), https://doi.org/10.1007/s13347-026-01162-w',
        'english': 'berry-vector-theory/source/vector-theory-en.md',
        # languages with a full text; order is the order of the language switch
        # languages with a full text; order is the order of the language list.
        # tr_dir, lit_dir and pdf name a folder's own layout where it differs from text/translation, text/literal and *(Current).pdf
        'texts': [
            {'lang': 'nb', 'name': 'Norsk bokmål', 'english_name': 'Norwegian', 'folder': 'berry-vector-theory', 'glossary': 'glossary.csv'},
            {'lang': 'is', 'name': 'Íslenska', 'english_name': 'Icelandic', 'folder': 'berry-vector-theory-is', 'glossary': 'glossary.csv'},
            {'lang': 'fr', 'name': 'Français', 'english_name': 'French', 'folder': 'berry-vector-theory-fr', 'glossary': 'glossary.csv'},
            {'lang': 'de', 'name': 'Deutsch', 'english_name': 'German', 'folder': 'berry-vector-theory-de', 'glossary': 'glossary.csv'},
            {'lang': 'es', 'name': 'Español', 'english_name': 'Spanish', 'folder': 'berry-vector-theory-es', 'glossary': 'glossary.csv'},
            {'lang': 'pt-BR', 'name': 'Português (Brasil)', 'english_name': 'Brazilian Portuguese', 'folder': 'berry-vector-theory-pt',
             'glossary': 'glossary-pt-BR.csv', 'tr_dir': 'text/pt-BR', 'pdf': '*-BR-*(Current).pdf'},
            {'lang': 'pt-PT', 'name': 'Português (Portugal)', 'english_name': 'European Portuguese', 'folder': 'berry-vector-theory-pt',
             'glossary': 'glossary-pt-PT.csv', 'tr_dir': 'text/pt-PT', 'pdf': '*-PT-*(Current).pdf'},
            {'lang': 'tr', 'name': 'Türkçe', 'english_name': 'Turkish', 'folder': 'berry-vector-theory-tr', 'glossary': 'glossary.csv',
             'lit_note': 'The Turkish literal version is a first draft that no reviewer has read. Later corrections to the translation were not carried into it.'},
        ],
        # languages with a glossary only, for the concepts table and the greyed entries of the language list
        'terms_only': [],
    },
    'synthetic-media': {
        'code': 'sm',
        'ids': True,  # every paragraph of the English and of each translation begins with an id such as [S1.4]
        'title': 'Synthetic Media',
        'subtitle': 'Synthetic media and computational capitalism: towards a critical theory of artificial intelligence',
        'cite': 'David M. Berry, <i>AI &amp; Society</i> 40, 2025, pp. 5257–5269',
        'doi': 'https://doi.org/10.1007/s00146-025-02265-2',
        'cite_plain': 'David M. Berry, “Synthetic media and computational capitalism: towards a critical theory of artificial intelligence”, AI & Society 40 (2025), pp. 5257–5269, https://doi.org/10.1007/s00146-025-02265-2',
        'english': 'berry-synthetic-media/source/synthetic-media-en.md',
        'texts': [
            {'lang': 'nb', 'name': 'Norsk bokmål', 'english_name': 'Norwegian', 'folder': 'berry-synthetic-media/no', 'glossary': 'glossary.csv',
             'lit_note': 'The Norwegian literal version has not had the later corrections of wording.'},
            {'lang': 'is', 'name': 'Íslenska', 'english_name': 'Icelandic', 'folder': 'berry-synthetic-media/is', 'glossary': 'glossary.csv'},
            {'lang': 'fr', 'name': 'Français', 'english_name': 'French', 'folder': 'berry-synthetic-media/fr', 'glossary': 'glossary.csv'},
            {'lang': 'de', 'name': 'Deutsch', 'english_name': 'German', 'folder': 'berry-synthetic-media/de', 'glossary': 'glossary.csv'},
            {'lang': 'es', 'name': 'Español', 'english_name': 'Spanish', 'folder': 'berry-synthetic-media/es', 'glossary': 'glossary.csv'},
            {'lang': 'pt-BR', 'name': 'Português (Brasil)', 'english_name': 'Brazilian Portuguese', 'folder': 'berry-synthetic-media/pt',
             'glossary': 'glossary-br.csv', 'tr_dir': 'text/translation-br', 'lit_dir': 'text/literal-br', 'pdf': '*-BR-*(Current).pdf'},
            {'lang': 'pt-PT', 'name': 'Português (Portugal)', 'english_name': 'European Portuguese', 'folder': 'berry-synthetic-media/pt',
             'glossary': 'glossary-pt.csv', 'tr_dir': 'text/translation-pt', 'lit_dir': 'text/literal-pt', 'pdf': '*-PT-*(Current).pdf'},
            {'lang': 'tr', 'name': 'Türkçe', 'english_name': 'Turkish', 'folder': 'berry-synthetic-media/tr', 'glossary': 'glossary.csv'},
        ],
        'terms_only': [],
    },
}

NOTE_DEF = re.compile(r'(?m)^\[\^([^\]]+)\]: *(.+)$')
PAGE = re.compile(r'\[p\. (\d+)\]\s*')
LABEL = re.compile(r'\*\*[^*]+\*\*')


def read(p):
    return Path(p).read_text(encoding='utf-8')


def parse(files):
    """Blocks of one text, in order, with the file and line each came from, and its notes."""
    blocks, notes = [], {}
    for f in files:
        text = read(f)
        notes.update(NOTE_DEF.findall(text))
        line = 1
        for chunk in re.split(r'(\n\s*\n)', text):
            here = line
            line += chunk.count('\n')
            b = chunk.strip()
            if not b or NOTE_DEF.match(b):
                continue
            blocks.append({'text': b, 'file': Path(f).name, 'line': here + (len(chunk) - len(chunk.lstrip('\n')))})
    return blocks, notes


def body(blocks):
    """Drop bare page markers and the label over the abstract; record the page each block starts on."""
    out, page = [], None
    for b in blocks:
        t = b['text']
        m = PAGE.match(t)
        if m:
            page = m.group(1)
        if PAGE.fullmatch(t + ' '):
            continue
        bare = PAGE.sub('', t).strip()
        if LABEL.fullmatch(bare):
            continue
        last = PAGE.findall(t)
        out.append(dict(b, text=bare, page=page))
        if last:
            page = last[-1]
    return out


def sections(blocks):
    secs, cur = [], []
    for b in blocks:
        if b['text'].startswith('## '):
            secs.append(cur)
            cur = []
        cur.append(b)
    return secs + [cur]


def english_front(slug='vector-theory'):
    """Abstract and keywords of the published English, which the clean source leaves out."""
    d = json.loads(read(HERE / 'source' / f'{slug}-front.json'))
    return d['abstract'], d['keywords']


def align(article, text):
    en_blocks, en_notes = parse([PRIVATE / article['english']])
    abstract, keywords = english_front()
    E = sections(body(en_blocks))
    E[0] = [E[0][0], {'text': abstract, 'page': '1', 'kind': 'abstract'},
            {'text': keywords, 'page': '1', 'kind': 'keywords'}] + E[0][1:]
    folder = PRIVATE / text['folder']
    tr_files = sorted((folder / text.get('tr_dir', 'text/translation')).glob('0*.md'))
    lit_files = sorted((folder / text.get('lit_dir', 'text/literal')).glob('0*.md'))
    tr_blocks, tr_notes = parse(tr_files)
    lit_blocks, _ = parse(lit_files)
    T, L = sections(body(tr_blocks)), sections(body(lit_blocks))
    problems, rows = [], []
    if len(E) != len(T):
        problems.append(f'sections: English {len(E)}, translation {len(T)}')
    for s, (e, t) in enumerate(zip(E, T)):
        lit = L[s] if s < len(L) and len(L[s]) == len(e) else None
        if lit is None:
            problems.append(f'section {s}: literal not aligned ({len(L[s]) if s < len(L) else 0} blocks, English {len(e)})')
        if len(e) != len(t):
            problems.append(f'section {s}: English {len(e)} blocks, translation {len(t)}')
        n = 0
        for i, (a, b) in enumerate(zip(e, t)):
            kind = a.get('kind') or ('title' if a['text'].startswith('# ') else 'heading' if a['text'].startswith('## ') else 'p')
            if kind == 'p':
                n += 1
            pid = {'title': 'title', 'abstract': 'abstract', 'keywords': 'keywords', 'heading': f'{s}'}.get(kind, f'{s}.{n}')
            rows.append({'id': pid, 'kind': kind, 'page': a.get('page'), 'en': a['text'], 'tr': b['text'],
                         'lit': lit[i]['text'] if lit else None, 'file': b['file'], 'line': b['line']})
    notes = [{'n': k, 'en': v, 'tr': tr_notes.get(k)} for k, v in en_notes.items()]
    tnotes = [{'k': k, 'text': v} for k, v in tr_notes.items() if not k.isdigit()]
    return {'rows': rows, 'notes': notes, 'tnotes': tnotes, 'problems': problems}


PARA_ID = re.compile(r'^(?:> )?\[([ASD])(\d*)\.(\d+)\]\s*')


def walk_ids(blocks):
    """Headings, paragraphs by id, the title and keywords line, and the order they come in."""
    heads, paras, extra, order, page = [], {}, {}, [], None
    for b in blocks:
        t = b['text']
        if t.startswith('<!--'):
            continue
        if t.startswith('# '):
            extra['title'] = b
        elif t.startswith('## '):
            heads.append(b)
            order.append(('h', len(heads) - 1))
        elif PARA_ID.match(t):
            m = PARA_ID.match(t)
            key = f'{m.group(1)}{m.group(2)}.{m.group(3)}'
            rest = t[m.end():]
            first = PAGE.match(rest)
            if first:
                page = first.group(1)
            paras[key] = dict(b, text=PAGE.sub('', rest).strip(), page=page)
            marks = PAGE.findall(rest)
            if marks:
                page = marks[-1]
            order.append(('p', key))
        elif t.startswith('**'):
            extra['keywords'] = b
            order.append(('k', None))
    return heads, paras, extra, order


def align_ids(article, text):
    """As align(), for an article whose paragraphs carry ids: paragraphs pair by id, headings by their order."""
    en_blocks, en_notes = parse([PRIVATE / article['english']])
    folder = PRIVATE / text['folder']
    tr_blocks, tr_notes = parse(sorted((folder / text.get('tr_dir', 'text/translation')).glob('0*.md')))
    lit_blocks, _ = parse(sorted((folder / text.get('lit_dir', 'text/literal')).glob('0*.md')))
    eh, ep, ex, order = walk_ids(en_blocks)
    th, tp, tx, _ = walk_ids(tr_blocks)
    _, lp, _, _ = walk_ids(lit_blocks)
    problems, rows = [], []
    # a translation may keep its notes at the end of each section file and so have no "Notes" heading
    notes_head = 1 if eh and re.sub(r'^#+ ', '', eh[-1]['text']) == 'Notes' else 0
    if len(th) not in (len(eh), len(eh) - notes_head):
        problems.append(f'headings: English {len(eh)}, translation {len(th)}')
    missing = [k for k in ep if k not in tp]
    if missing:
        problems.append(f'paragraphs missing from the translation: {missing}')
    nolit = [k for k in ep if k not in lp]
    if nolit:
        problems.append(f'paragraphs with no literal version: {len(nolit)} of {len(ep)}')
    strip = lambda s_: re.sub(r'^#+ ', '', s_)
    rows.append({'id': 'title', 'kind': 'title', 'page': None, 'en': ex['title']['text'], 'tr': tx['title']['text'], 'lit': None,
                 'file': tx['title']['file'], 'line': tx['title']['line']})
    for kind, key in order:
        if kind == 'h':
            name = strip(eh[key]['text'])
            if name in ('Abstract', 'Notes') or key >= len(th):
                continue
            pid = name.split()[0] if name[0].isdigit() else re.sub(r'[^a-z]+', '-', name.lower()).strip('-')
            rows.append({'id': pid, 'kind': 'heading', 'page': None, 'en': eh[key]['text'], 'tr': th[key]['text'], 'lit': None,
                         'file': th[key]['file'], 'line': th[key]['line']})
        elif kind == 'k':
            if 'keywords' in tx:
                rows.append({'id': 'keywords', 'kind': 'keywords', 'page': None, 'en': ex['keywords']['text'], 'tr': tx['keywords']['text'],
                             'lit': None, 'file': tx['keywords']['file'], 'line': tx['keywords']['line']})
        elif key in tp:
            a, t_ = ep[key], tp[key]
            pid = 'abstract' if key[0] == 'A' else key[1:] if key[0] == 'S' else key
            rows.append({'id': pid, 'kind': 'abstract' if key[0] == 'A' else 'p', 'page': a.get('page'), 'en': a['text'], 'tr': t_['text'],
                         'lit': lp[key]['text'] if key in lp else None, 'file': t_['file'], 'line': t_['line']})
    notes = [{'n': k, 'en': v, 'tr': tr_notes.get(k)} for k, v in en_notes.items()]
    tnotes = [{'k': k, 'text': v} for k, v in tr_notes.items() if not k.isdigit()]
    return {'rows': rows, 'notes': notes, 'tnotes': tnotes, 'problems': problems}


def glossary(path):
    """Rows of a glossary as source, target, competitors, match, whatever the file's columns."""
    out = []
    with open(path, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            src = (r.get('source') or '').strip()
            tgt = (r.get('target') or '').strip()
            if not src or not tgt:
                continue
            # 'word' is the dictionary form to show, where 'target' is only a stem for matching
            out.append({'source': src, 'target': tgt, 'word': (r.get('word') or '').strip(),
                        'forms': [x.strip() for x in (r.get('forms') or '').split(';') if x.strip()],
                        'competitors': [c.strip() for c in (r.get('competitors') or '').split(';') if c.strip()],
                        'match': (r.get('match') or 'word').strip() or 'word',
                        'notes': (r.get('notes') or r.get('evidence') or '').strip()})
    return out


def collect():
    data = {}
    for slug, art in ARTICLES.items():
        d = {'texts': {}, 'glossaries': {}}
        for t in art['texts']:
            d['texts'][t['lang']] = (align_ids if art.get('ids') else align)(art, t)
        for t in art['texts'] + art['terms_only']:
            p = PRIVATE / t['folder'] / t['glossary']
            if p.exists():
                d['glossaries'][t['lang']] = glossary(p)
        data[slug] = d
    return data


if __name__ == '__main__':
    data = collect()
    (HERE / 'data').mkdir(exist_ok=True)
    for slug, d in data.items():
        (HERE / 'data' / f'{slug}.json').write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
        for lang, t in d['texts'].items():
            kinds = {}
            for r in t['rows']:
                kinds[r['kind']] = kinds.get(r['kind'], 0) + 1
            print(slug, lang, kinds, 'notes', len(t['notes']), 'missing', [n['n'] for n in t['notes'] if not n['tr']],
                  'translator notes', len(t['tnotes']))
            for p in t['problems']:
                print('  PROBLEM', p)
        print(slug, 'glossaries', {k: len(v) for k, v in d['glossaries'].items()})
    import pages
    pages.write(ARTICLES, data, PRIVATE)
