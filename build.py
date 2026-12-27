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
            d['texts'][t['lang']] = align(art, t)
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
