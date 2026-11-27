"""Per-page text and a rules-table index of the AD&D 2e Dark Sun PDFs, so they can be queried without reading a book.

    python tools/pdf_index.py [--force]

Reads   MAIN/2e pdfs/*.pdf (git-ignored, third-party: never commit them or their text)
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

PDFS = os.path.join(paths.MAIN, '2e pdfs')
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
        raise RuntimeError('pdftotext failed on %s: %s' % (pdf, r.stderr.decode('utf-8', 'replace')[:200]))
    pages = r.stdout.decode('utf-8', 'replace').split('\f')
    if pages and not pages[-1].strip():
        pages.pop()                                    # pdftotext ends the last page with \f
    for i, text in enumerate(pages, 1):
        with open(os.path.join(dest, 'p%04d.txt' % i), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text)


def index_book(book, dest, out):
    hits = 0
    for f in sorted(os.listdir(dest)):
        page = int(f[1:5])
        seen = {}
        for line in open(os.path.join(dest, f), encoding='utf-8'):
            cap = ' '.join(line.split())
            if not cap:
                continue
            for kind, rx in KEYWORDS.items():
                if rx.search(line) and seen.get(kind, 0) < PER_PAGE_KIND:
                    seen[kind] = seen.get(kind, 0) + 1
                    out.write('%s\t%d\t%s\t%s\n' % (book, page, kind, cap[:120]))
                    hits += 1
    return hits


def main():
    force = '--force' in sys.argv
    if not os.path.isdir(PDFS):
        sys.exit('no PDF folder: %s' % PDFS)
    os.makedirs(OUT, exist_ok=True)
    total_p = total_h = 0
    scanned = []
    with open(INDEX, 'w', encoding='utf-8', newline='\n') as out:
        for name in sorted(os.listdir(PDFS)):
            if not name.lower().endswith('.pdf'):
                continue
            book = slug(name)
            dest = os.path.join(OUT, book)
            extract(os.path.join(PDFS, name), dest, force)
            files = sorted(os.listdir(dest))
            with_text = sum(1 for f in files if os.path.getsize(os.path.join(dest, f)) > 200)
            hits = index_book(book, dest, out)
            total_p += len(files)
            total_h += hits
            if with_text < len(files) // 2:
                scanned.append(book)
            print('%-40s pages %4d  text %4d  hits %5d' % (book, len(files), with_text, hits))
    print('total: %d books, %d pages, %d index lines -> %s' % (
        len([n for n in os.listdir(PDFS) if n.lower().endswith('.pdf')]), total_p, total_h, INDEX))
    if scanned:
        print('mostly without a text layer (OCR needed): ' + ', '.join(scanned))


if __name__ == '__main__':
    main()
