"""Turn a reader's suggestion (an issue written by the reading page) into a change to one line of one translation file.

Run by .github/workflows/correction.yml. The issue's text comes in the environment and is never passed to a shell.
It writes what the workflow needs into _correction/ and says ok=true or ok=false on GITHUB_OUTPUT.
"""
import os, re, sys
from pathlib import Path

body = os.environ.get('ISSUE_BODY', '').replace('\r\n', '\n')
number = os.environ.get('ISSUE_NUMBER', '0')
out = Path('_correction')
out.mkdir(exist_ok=True)


def finish(ok, problem=''):
    if problem:
        (out / 'problem.txt').write_text(
            'This suggestion could not be turned into a pull request: ' + problem +
            '\n\nIt stays here as an issue, and can still be read and applied by hand.\n', encoding='utf-8')
    with open(os.environ.get('GITHUB_OUTPUT', os.devnull), 'a', encoding='utf-8') as f:
        f.write(f'ok={"true" if ok else "false"}\n')
    sys.exit(0)


if '<!-- correction v1 -->' not in body:
    finish(False, 'it was not written by the reading page.')

fields = dict(re.findall(r'(?m)^- ([a-z-]+): (.*)$', body))
m = re.search(r'\*\*Suggested wording\*\*\s*~~~\n(.*?)\n~~~', body, re.S)
if not m:
    finish(False, 'no suggested wording was found.')
new = re.sub(r'\s*\n\s*', ' ', m.group(1)).strip()

path = fields.get('file', '').strip()
# only a translation file of this site, named plainly: no other file can be touched
if not re.fullmatch(r'docs/[a-z-]+/[A-Za-z-]+/translation/[0-9A-Za-z._-]+\.md', path) or '..' in path:
    finish(False, 'the file named is not a translation file of this site.')
target = Path(path)
if not target.is_file():
    finish(False, 'the file named does not exist.')
try:
    line = int(fields.get('line', ''))
except ValueError:
    finish(False, 'no line number was given.')

lines = target.read_text(encoding='utf-8').split('\n')
if not 1 <= line <= len(lines):
    finish(False, 'the line number is outside the file.')
old = lines[line - 1]
starts = fields.get('current-starts', '').strip()
if not starts or not old.strip().startswith(starts):
    finish(False, 'the paragraph has changed since the suggestion was written (it was made for version ' + fields.get('version', '?') + ').')
if not new or new == old.strip():
    finish(False, 'the suggested wording is the same as the text.')
if len(new) > 4 * max(len(old), 200):
    finish(False, 'the suggested wording is far longer than the paragraph.')
# a paragraph keeps its own notes and page marks
marks = lambda s: sorted(re.findall(r'\[\^[^\]]+\]|\[p\. \d+\]|^\[[ASD]\d*\.\d+\]', s))
if marks(old) != marks(new):
    finish(False, 'the note calls or page marks of the paragraph were changed.')

lines[line - 1] = new
target.write_text('\n'.join(lines), encoding='utf-8')

safe = lambda s: re.sub(r'[^0-9A-Za-z.\-]', '', s)
where = f'{safe(fields.get("article", ""))}, {safe(fields.get("language", ""))}, paragraph {safe(fields.get("paragraph", ""))}'
why = re.search(r'\*\*Why\*\*\s*\n\s*\n(.*?)\n\s*\n\*\*Credit\*\*', body, re.S)
credit = re.search(r'\*\*Credit\*\*\s*\n\s*\n(.*?)\s*$', body, re.S)
(out / 'title.txt').write_text(f'Correction: {where} (from #{number})', encoding='utf-8')
(out / 'commit.txt').write_text(f'Correction from a reader: {where}\n\nFrom issue #{number}.\n', encoding='utf-8')
(out / 'pr.txt').write_text(
    f'A reader suggested this change to {where}, made for version {safe(fields.get("version", ""))}. Closes #{number}.\n\n'
    f'**Why**\n\n{(why.group(1).strip() if why else "No reason given.")}\n\n'
    f'**Credit**\n\n{(credit.group(1).strip() if credit else "No name given.")}\n\n'
    '---\n'
    'Merging records the wording in the public file. The pages of the site are built from the working text, '
    'so the change also has to be applied there as a change list, or the next build restores the old wording. '
    'The suggestions page of the site copies it in that form.\n', encoding='utf-8')
finish(True)
