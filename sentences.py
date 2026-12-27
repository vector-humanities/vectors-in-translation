"""Split a paragraph into sentences and pair the sentences of two languages.

The pairing is by length and by shared anchors (numbers, note references, names), after Gale and Church (1993).
One sentence may pair with two or three, since a translation splits and joins sentences.
"""
import math, re

BOUNDARY = re.compile(r'[.!?…]+(?:\[\^[^\]]+\])*[\s\u00a0]?[»”"’)\]]*(?:\[\^[^\]]+\])*\s+(?=[«“"‘(\[]*[\s\u00a0]?[A-ZÀ-ÖØ-ÞİŞĞÇ0-9])')
ABBREV = re.compile(r'(?:\b(?:i\.e|e\.g|et al|cf|pp?|vs|ca|jf|dvs|f\.eks|bl\.a|osv|ex|éd|trad|vol|no|nr|bd|ibid)|\(see)\.(?:\[\^[^\]]+\])*\s*$', re.I)


def split(text):
    """Sentences of a paragraph. Joined together they give the paragraph back unchanged."""
    out, start = [], 0
    for m in BOUNDARY.finditer(text):
        cur = text[start:m.end()]
        if ABBREV.search(text[start:m.start() + 1]) or cur.count('(') > cur.count(')'):
            continue
        out.append(cur)
        start = m.end()
    if text[start:]:
        out.append(text[start:])
    return out


def anchors(s):
    return set(re.findall(r'\d+', s)) | set(re.findall(r'\b[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]{3,}\b', s[1:]))


def length_cost(l1, l2):
    if l1 == 0 and l2 == 0:
        return 0.0
    mean = (l1 + l2) / 2
    delta = (l2 - l1) / math.sqrt(6.8 * mean)
    p = 2 * (1 - 0.5 * (1 + math.erf(abs(delta) / math.sqrt(2))))
    return -math.log(max(p, 1e-12))


PRIOR = {(1, 1): 0.0, (1, 2): 2.3, (2, 1): 2.3, (2, 2): 4.5, (1, 3): 4.6, (3, 1): 4.6, (1, 0): 8.0, (0, 1): 8.0}


def pair(a, b):
    """Groups [(indices in a, indices in b)] covering both lists in order."""
    n, m = len(a), len(b)
    la = [len(re.sub(r'\[\^[^\]]+\]', '', s)) for s in a]
    lb = [len(re.sub(r'\[\^[^\]]+\]', '', s)) for s in b]
    aa, ab = [anchors(s) for s in a], [anchors(s) for s in b]
    INF = float('inf')
    best = [[INF] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 0.0
    for i in range(n + 1):
        for j in range(m + 1):
            if best[i][j] == INF:
                continue
            for (di, dj), prior in PRIOR.items():
                if i + di > n or j + dj > m:
                    continue
                x = set().union(*aa[i:i + di]) if di else set()
                y = set().union(*ab[j:j + dj]) if dj else set()
                cost = (best[i][j] + prior + length_cost(sum(la[i:i + di]), sum(lb[j:j + dj]))
                        - 1.5 * len(x & y) + 0.5 * len(x ^ y))
                if cost < best[i + di][j + dj]:
                    best[i + di][j + dj] = cost
                    back[i + di][j + dj] = (di, dj)
    groups, i, j = [], n, m
    while i or j:
        di, dj = back[i][j]
        groups.append((list(range(i - di, i)), list(range(j - dj, j))))
        i, j = i - di, j - dj
    return groups[::-1]
