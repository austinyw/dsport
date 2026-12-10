"""Per-page text and a rules-table index of the AD&D 2e Dark Sun PDFs, so they can be queried without reading a book.

    python tools/pdf_index.py [--force]
    python tools/pdf_index.py --monster-list      markdown list of the stat-block pages (from the index)

Reads   ROOT/2e pdfs/**/*.pdf, subfolders included (the workspace root, outside the repo; third-party:
        never commit them or their text)
Writes  MAIN/work/2e-text/<book-slug>/p####.txt   one file per page (pdftotext -layout)
        MAIN/work/2e-text/index.txt                one line per hit: book<TAB>page<TAB>kind<TAB>caption
Both live in the main checkout so every worktree shares one copy. A book is re-extracted only when
its PDF is newer than its folder (or with --force); the index is always rebuilt. Prints counts only.

Query:  grep -i "thiev" work/2e-text/index.txt   then read the one page file it names.
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

PDFS = os.path.join(paths.ROOT, '2e pdfs')
OUT = os.path.join(paths.MAIN, 'work', '2e-text')
INDEX = os.path.join(OUT, 'index.txt')

# kind -> pattern matched per line of a page; a page with a hit gets one index line per matching line (capped)
KEYWORDS = {
    'table': re.compile(r'^\s*T\s?able\s+[0-9IVXLC]+[A-Z]?\s*[:.\-]?\s*\S', re.I),
    'thief': re.compile(r'\bthie(f|v)\w*\b.*\b(skill|adjust)', re.I),
    'racial': re.compile(r'racial\s+(adjust|modif|level\s+limit|ability)', re.I),
    'proficiency': re.compile(r'\bproficienc(y|ies)\b.*\b(slot|table|group|new)\b', re.I),
    'saving': re.compile(r'saving\s+throws?', re.I),
    'thac0': re.compile(r'\bTHAC0\b', re.I),
    'hitdice': re.compile(r'hit\s+dice\b', re.I),
    'psionic': re.compile(r'\b(wild\s+talent|psionic\s+(strength|power|discipline|devotion|science)s?)\b', re.I),
    'gladiator': re.compile(r'\bgladiators?\b.*\b(table|level|class|abilit)', re.I),
    'defiler': re.compile(r'\b(defil(er|ing)|preserv(er|ing))\b.*\b(table|radius|destruction|level|spell)', re.I),
    'levellimit': re.compile(r'level\s+limits?', re.I),
    'experience': re.compile(r'experience\s+(level|point)s?\s+table|\bexperience\s+levels\b', re.I),
}
PER_PAGE_KIND = 3   # index lines per kind per page (a THAC0 stat-block page would otherwise flood it)

# 'monster' kind: one line per page holding a 2e stat block, captioned with the monster's name
STATBLOCK = re.compile(r'^\s*CLIMATE/TERRAIN\b')
STATFIELD = re.compile(r'^\s*[A-Z][A-Z ./]+:')
TOC_NAME = re.compile(r'^[A-Z][^\d:]{1,38}$')
JUNK = re.compile('[\u0080-\u009f]')                   # stray C1 controls inside some OCR'd names
MONSTER_BOOKS = ('monstrous-compendium', 'monstrous-compendium-appendix-ii')   # for --monster-list


def toc(dest, files, stat_pages):
    """(pdf page, name) pairs from a contents page in the first 6 pages, shifted by the offset that
    lands the most entries on stat-block pages; [] when the book has no usable contents page."""
    best, best_score = [], 0
    for f in files[:6]:                                # encounter tables also look like "name  number"
        text = open(os.path.join(dest, f), encoding='utf-8').read()
        found = []
        for line in text.split('\n'):                  # cells split by 2+ spaces: name, page, name, page
            cells = re.split(r'\s{2,}', JUNK.sub('', line).strip())
            found += [(int(n), ' '.join(name.split())) for name, n in zip(cells, cells[1:])
                      if TOC_NAME.match(name) and n.isdigit() and len(n) <= 3]
        for o in range(-5, 11):
            score = sum(1 if n + o in stat_pages else -1 for n, _ in found)   # dice rows mostly miss
            if score > best_score:
                best, best_score = [(n + o, name) for n, name in found], score
    return sorted(best) if best_score >= 10 else []


def monster_name(lines, contents, page):
    """Name of the monster on a stat-block page: its top caption (plus the column headers above the
    stat block, which name the variants), or the contents entry the page falls under."""
    first = next((l for l in lines if l.strip()), '')
    i = next(i for i, l in enumerate(lines) if STATBLOCK.match(l))
    head = next((lines[j] for j in range(i - 1, max(i - 4, -1), -1) if lines[j].strip()), '')
    cols = [c for c in re.split(r'\s{2,}', head.strip()) if c] if head and not STATFIELD.match(head) else []
    name = ' '.join(first.split()) if first.strip() and not STATFIELD.match(first) else ''
    name = re.sub(r'\s+(\d{4}|[A-Z]{2,4}\d)$', '', name)    # running-head product code (2418, DSR3)
    if re.search(r'\d', name):
        name = ''                                      # a page number or stat line, not a caption
    if contents and (not name or len(name) > 40 or name in cols or ' '.join(cols) == name):
        prev = [n for p, n in contents if p <= page]
        if prev:
            name = prev[-1]
    if len(name) > 40:
        name = ''
    variants = [c for c in cols if c != name and len(c) < 30 and not re.search(r'[\d:]', c)]
    if not name and variants:
        name, variants = variants[0], variants[1:]
    return name + (': ' + ', '.join(variants) if variants else '') if name else '?'


def slug(name):
    s = re.sub(r'^Dark Sun - ', '', os.path.splitext(name)[0])
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def extract(pdf, dest, force):
    if not force and os.path.isdir(dest) and os.path.getmtime(dest) >= os.path.getmtime(pdf) and os.listdir(dest):
        return
    os.makedirs(dest, exist_ok=True)
    for f in os.listdir(dest):
        os.remove(os.path.join(dest, f))
    r = subprocess.run(['pdftotext', '-layout', '-enc', 'UTF-8', pdf, '-'], capture_output=True)
    if r.returncode != 0:
        # a damaged PDF (broken xref table) may still give most pages: keep them, skip the book only if none came out
        err = r.stderr.decode('utf-8', 'replace').strip().splitlines()[0][:120] if r.stderr.strip() else 'no message'
        print('warning: pdftotext exit %d on %s (%s)%s' % (r.returncode, os.path.basename(pdf), err,
                                                           '' if r.stdout.strip() else ': skipped'))
    pages = r.stdout.decode('utf-8', 'replace').split('\f')
    if pages and not pages[-1].strip():
        pages.pop()                                    # pdftotext ends the last page with \f
    for i, text in enumerate(pages, 1):
        with open(os.path.join(dest, 'p%04d.txt' % i), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)


def index_book(book, dest, out):
    hits = 0
    files = sorted(os.listdir(dest))
    pages = {int(f[1:5]): open(os.path.join(dest, f), encoding='utf-8').read().split('\n') for f in files}
    stat_pages = {p for p, lines in pages.items() if any(STATBLOCK.match(l) for l in lines)}
    contents = toc(dest, files, stat_pages) if stat_pages else []
    last = '?'
    for f in files:
        page = int(f[1:5])
        seen = {}
        if page in stat_pages and page > 4:            # a stat block on page <= 4 is the how-to-read example
            name = monster_name(pages[page], contents, page)
            if name == '?' and last != '?':
                name = last + ' (cont.)'                # an entry running over from the previous page
            last = name.split(':')[0].replace(' (cont.)', '')
            out.write('%s\t%d\tmonster\t%s\n' % (book, page, JUNK.sub('', name)))
            hits += 1
        for line in pages[page]:
            cap = ' '.join(line.split())
            if not cap:
                continue
            for kind, rx in KEYWORDS.items():
                if rx.search(line) and seen.get(kind, 0) < PER_PAGE_KIND:
                    seen[kind] = seen.get(kind, 0) + 1
                    out.write('%s\t%d\t%s\t%s\n' % (book, page, kind, cap[:120]))
                    hits += 1
    return hits


def monster_list():
    """Markdown list of the 'monster' index lines, the two compendia first (for the OKF concept)."""
    sys.stdout.reconfigure(encoding='utf-8')
    rows = [l.rstrip('\n').split('\t') for l in open(INDEX, encoding='utf-8')]
    rows = [r for r in rows if len(r) == 4 and r[2] == 'monster']
    books = list(MONSTER_BOOKS) + sorted({r[0] for r in rows} - set(MONSTER_BOOKS))
    for b in books:
        print('\n### %s\n' % b)
        for r in rows:
            if r[0] == b:
                print('- p%s %s' % (r[1], r[3]))


def find_pdfs():
    """Relative paths of every PDF under PDFS, subfolders included (a multi-part book such as
    Dregoth Ascending sits in its own folder); the slug comes from the file name alone."""
    found = []
    for root, dirs, names in os.walk(PDFS):
        dirs.sort()
        found += [os.path.relpath(os.path.join(root, n), PDFS) for n in names if n.lower().endswith('.pdf')]
    return sorted(found, key=lambda rel: (os.path.dirname(rel) != '', rel.lower()))


def main():
    if '--monster-list' in sys.argv:
        return monster_list()
    force = '--force' in sys.argv
    if not os.path.isdir(PDFS):
        sys.exit('no PDF folder: %s' % PDFS)
    os.makedirs(OUT, exist_ok=True)
    total_p = total_h = 0
    scanned = []
    pdfs = find_pdfs()
    slugs = [slug(os.path.basename(rel)) for rel in pdfs]
    dupes = sorted({s for s in slugs if slugs.count(s) > 1})
    if dupes:
        sys.exit('two PDFs share a slug (rename one): %s' % ', '.join(dupes))
    with open(INDEX, 'w', encoding='utf-8', newline='\n') as out:
        for rel, book in zip(pdfs, slugs):
            dest = os.path.join(OUT, book)
            extract(os.path.join(PDFS, rel), dest, force)
            files = sorted(os.listdir(dest))
            if not files:
                continue
            with_text = sum(1 for f in files if os.path.getsize(os.path.join(dest, f)) > 200)
            hits = index_book(book, dest, out)
            total_p += len(files)
            total_h += hits
            if with_text < len(files) // 2:
                scanned.append(book)
            print('%-40s pages %4d  text %4d  hits %5d' % (book, len(files), with_text, hits))
    print('total: %d books, %d pages, %d index lines -> %s' % (len(pdfs), total_p, total_h, INDEX))
    if scanned:
        print('mostly without a text layer (OCR needed): ' + ', '.join(scanned))


if __name__ == '__main__':
    main()
