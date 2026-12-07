#!/usr/bin/env python3
"""Build the review cards on the website from content/reviews.yaml.

usage (from the repo root):
    python3 scripts/build_reviews.py           # rewrite the pages
    python3 scripts/build_reviews.py --check   # only check the file and show what would change

Every page named in a review's "page" field must contain the two markers
    <!-- reviews:start -->  and  <!-- reviews:end -->
Only the text between them is replaced: the three featured cards, then a
"Show all reviews (N)" button that opens the rest in place. Nothing else on the page changes.
Works with Python 3.8+ and no extra packages (PyYAML is used if installed).
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'content' / 'reviews.yaml'
START, END = '<!-- reviews:start -->', '<!-- reviews:end -->'
FIELDS = ('name', 'role', 'country', 'page', 'featured', 'quote')
VISIBLE = 3  # cards always shown before the button

FIGURE = ('<figure style="flex: 1 1 300px; margin: 0; box-sizing: border-box; padding: clamp(24px, 6vw, 32px) clamp(20px, 5vw, 32px); '
          'background: #F8F6F2; border: 1px solid #E4DFD6; border-left: 6px solid #A87C3D; border-radius: 0 4px 4px 0; '
          'box-shadow: 0 2px 10px rgba(60,45,25,.05); display: flex; flex-direction: column; gap: 20px;">\n'
          '<blockquote style="margin: 0; font-family: \'Spectral\', Georgia, serif; font-size: 21px; line-height: 1.45; flex: 1 1 auto;">'
          '“{quote}”</blockquote>\n'
          '<figcaption style="font-size: 14px; color: #6E675D;">{caption}</figcaption>\n'
          '</figure>\n')
ROW = '<div style="display: flex; flex-wrap: wrap; gap: 24px;{extra}">\n{cards}</div>\n'
MORE = ('<details class="kc-more" id="all-reviews" style="margin-top: 32px;">\n'
        '<summary><span class="kc-more-show">Show all reviews ({total})</span>'
        '<span class="kc-more-hide">Show fewer reviews</span></summary>\n{row}</details>\n')


def load(path):
    text = path.read_text(encoding='utf-8')
    try:
        import yaml  # optional
        data = yaml.safe_load(text)
    except ImportError:
        data = mini_yaml(text)
    if not isinstance(data, list):
        sys.exit(f'{path.name}: expected a list of reviews')
    return data


def mini_yaml(text):
    """Reads the simple layout used in reviews.yaml: '- key: value', '  key: value', and 'key: >' text blocks."""
    items, cur, block = [], None, None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if block is not None:
            if line.strip() and (len(line) - len(line.lstrip())) > block[1]:
                cur[block[0]].append(line.strip())
                continue
            cur[block[0]] = ' '.join(cur[block[0]])
            block = None
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line.startswith('- '):
            cur = {}
            items.append(cur)
            line = '  ' + line[2:]
        if cur is None or ':' not in line:
            sys.exit(f'reviews.yaml line {n}: cannot read "{raw.strip()}"')
        key, val = line.strip().split(':', 1)
        key, val = key.strip(), val.strip()
        if val in ('>', '|', '>-', '|-'):
            cur[key], block = [], (key, len(line) - len(line.lstrip()))
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in '"\'':
            val = val[1:-1]
        cur[key] = {'true': True, 'false': False}.get(val.lower(), val)
    if block is not None:
        cur[block[0]] = ' '.join(cur[block[0]])
    return items


def check(reviews):
    problems = []
    for i, r in enumerate(reviews, 1):
        who = r.get('name', f'review {i}')
        for f in FIELDS:
            if f not in r or r[f] in (None, ''):
                problems.append(f'{who}: missing "{f}"')
        if not isinstance(r.get('featured'), bool):
            problems.append(f'{who}: "featured" must be true or false')
        q = str(r.get('quote', ''))
        if re.search(r'\b(Dorian|Kantor)\b', q):
            problems.append(f'{who}: the quote names Dorian; write [My language trainer] instead')
        if q.strip()[:1] in '"“' or q.strip()[-1:] in '"”':
            problems.append(f'{who}: leave out the quotation marks around the quote; the page adds them')
        if not re.fullmatch(r"[A-ZÀ-ſ][\wÀ-ſ'\-]+ [A-ZÀ-ſ]\.", str(r.get('name', ''))):
            problems.append(f'{who}: name should be a first name and an initial, e.g. "Nina K."')
    for page in {r.get('page') for r in reviews}:
        p = ROOT / f'{page}.html'
        if not p.exists():
            problems.append(f'page "{page}": {p.name} not found')
        elif START not in p.read_text(encoding='utf-8'):
            problems.append(f'page "{page}": {p.name} has no {START} marker')
    return problems


def cards(rs):
    out = ''
    for r in rs:
        quote = html.escape(' '.join(str(r['quote']).split()), quote=False)
        caption = html.escape(f"{r['name']} · {r['role']} · {r['country']}", quote=False)
        out += FIGURE.format(quote=quote, caption=caption)
    return out


def section(rs):
    featured = [r for r in rs if r['featured']]
    others = [r for r in rs if not r['featured']]
    shown = (featured + others)[:VISIBLE] if len(featured) < VISIBLE else featured
    rest = [r for r in rs if r not in shown]
    out = ROW.format(extra='', cards=cards(shown))
    if rest:
        out += MORE.format(total=len(rs), row=ROW.format(extra=' margin-top: 28px;', cards=cards(rest)))
    return out


def main():
    dry = '--check' in sys.argv
    reviews = load(DATA)
    problems = check(reviews)
    if problems:
        print('Nothing written. Please fix these first:')
        for p in problems:
            print('  -', p)
        sys.exit(1)
    for page in sorted({r['page'] for r in reviews}):
        rs = [r for r in reviews if r['page'] == page]
        p = ROOT / f'{page}.html'
        t = p.read_text(encoding='utf-8')
        a, b = t.index(START) + len(START), t.index(END)
        new = t[:a] + '\n' + section(rs) + t[b:]
        shown = sum(1 for r in rs if r['featured'])
        status = 'unchanged' if new == t else ('would change' if dry else 'updated')
        print(f'{p.name}: {len(rs)} reviews ({min(max(shown, VISIBLE), len(rs))} visible) - {status}')
        if not dry and new != t:
            p.write_text(new, encoding='utf-8')


if __name__ == '__main__':
    main()
