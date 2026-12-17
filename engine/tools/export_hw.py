#!/usr/bin/env python3
"""Export a homework note to its submission PDF.

Usage: python3 .lifeguard/tools/export_hw.py "<path to homework note .md>"
Writes "<note name> Submission.pdf" next to the note (overwrites an
earlier export of the same note). Hebrew right to left, LaTeX math, code LTR,
every question (## heading) except the first and the AI declaration on a new page.
Prints the PDF path, or ERROR and the LaTeX error lines.

python3 .lifeguard/tools/export_hw.py --pending
lists (one path per line) every homework note with status "מוכן להגשה" that is
not in a programming course (config kind programming) and whose submission PDF is missing or older
than the note.
"""
import glob, os, re, subprocess, sys, tempfile, shutil, json


def _cfg():
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json'), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


SUFFIX = ' Submission.pdf'

PREAMBLE = r"""\documentclass[12pt,a4paper]{article}
\usepackage[margin=18mm]{geometry}
\usepackage{amsmath,amssymb,amsthm,mathtools}
\usepackage[english,bidi=default]{babel}
\babelprovide[import,main]{hebrew}
\babelfont{rm}{DejaVu Sans}
\babelfont{tt}{DejaVu Sans Mono}
\usepackage{graphicx,fancyvrb,longtable,booktabs,array,calc,etoolbox}
\usepackage{xcolor}
\setlength{\parindent}{0pt}\setlength{\parskip}{6pt}
\linespread{1.25}
\providecommand{\texorpdfstring}[2]{#1}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\makeatletter\def\maxwidth{\ifdim\Gin@nat@width>\linewidth\linewidth\else\Gin@nat@width\fi}\makeatother
\setkeys{Gin}{width=\maxwidth,keepaspectratio}
\pagestyle{plain}
\begin{document}
"""


def clean(md, notedir, vault):
    md = re.sub(r'\A---\n.*?\n---\n', '', md, flags=re.S)
    md = re.sub('[\u200e\u200f\u202a-\u202e\u2066-\u2069]', '', md)
    # Obsidian callouts: "> [!type] title" -> plain quote line
    md = re.sub(r'^(>\s*)\[![^\]]+\][+-]?\s*', r'\1', md, flags=re.M)
    # embedded images ![[file]] -> markdown image
    def emb(m):
        name = m.group(1).split('|')[0]
        for root, _, files in os.walk(vault):
            if os.path.basename(name) in files and '.obsidian' not in root:
                return '![](%s)' % os.path.join(root, os.path.basename(name))
        return ''
    md = re.sub(r'!\[\[([^\]]+)\]\]', emb, md)
    md = re.sub(r'\[\[([^\]|]+)\|([^\]]+)\]\]', r'\2', md)
    md = re.sub(r'\[\[([^\]]+)\]\]', lambda m: os.path.basename(m.group(1)), md)
    md = re.sub(r'%%.*?%%', '', md, flags=re.S)          # Obsidian comments
    md = re.sub(r'^\s*---\s*$', '', md, flags=re.M)      # rules between questions
    md = re.sub(r'<div[^>]*page-break[^>]*>\s*</div>', '', md)
    return ltr_runs(md)


PROTECT = re.compile(r'(\$\$.*?\$\$|\$[^$\n]+\$|`[^`\n]*`|!?\[[^\]\n]*\]\([^)\n]*\)|<[^>\n]+>)', re.S)
LATIN = re.compile(r'(?<![\\\w])([A-Za-z][A-Za-z0-9.\'-]*(?:[ ]+[A-Za-z0-9][A-Za-z0-9.\'-]*)*)')


def ltr_runs(md):
    """Wrap runs of Latin words in Hebrew prose so they keep left to right order."""
    out, fence = [], False
    for part in re.split(r'(^```.*?^```[^\n]*$)', md, flags=re.M | re.S):
        if part.startswith('```'):
            out.append(part)
            continue
        lines = []
        for line in part.split('\n'):
            if re.search('[\u0590-\u05ff]', line):
                pieces = PROTECT.split(line)
                for i in range(0, len(pieces), 2):
                    pieces[i] = LATIN.sub(lambda m: '\\foreignlanguage{english}{%s}' % m.group(1), pieces[i])
                line = ''.join(pieces)
            lines.append(line)
        out.append('\n'.join(lines))
    return ''.join(out)


def find_xelatex():
    """xelatex from PATH, else from a TeX install whose /Library/TeX link is missing."""
    found = shutil.which('xelatex') or shutil.which('xelatex', path='/Library/TeX/texbin')
    if found:
        return found
    installs = sorted(glob.glob('/usr/local/texlive/*/bin/universal-darwin/xelatex'))
    return installs[-1] if installs else 'xelatex'


def main(note):
    note = os.path.abspath(note)
    vault = note
    while vault != '/' and not os.path.isdir(os.path.join(vault, '.lifeguard')):
        vault = os.path.dirname(vault)
    d = os.path.dirname(note)
    stem = os.path.splitext(os.path.basename(note))[0]
    out = os.path.join(d, stem + SUFFIX)
    md = clean(open(note, encoding='utf-8').read(), d, vault)
    body = subprocess.run(['pandoc', '-f', 'markdown+tex_math_dollars-implicit_figures-auto_identifiers+hard_line_breaks-smart', '-t', 'latex',
                           '--wrap=preserve', '--no-highlight', '-M', 'link-citations=false'],
                          input=md, capture_output=True, text=True, check=True).stdout
    # code blocks left to right
    body = re.sub(r'\\begin\{verbatim\}', r'\\begin{otherlanguage}{english}\\begin{verbatim}', body)
    body = re.sub(r'\\end\{verbatim\}', r'\\end{verbatim}\\end{otherlanguage}', body)
    # new page before every question except the first and the AI declaration
    # "## " headings come out of pandoc as \subsection; the declaration may sit
    # first or last, and its "AI" is wrapped in a language command, so match the
    # whole heading line by its Hebrew word
    secs = [m for m in re.finditer(r'^\\subsection\{.*$', body, flags=re.M)
            if 'הצהרת' not in m.group(0)]
    for m in reversed(secs[1:]):
        body = body[:m.start()] + '\\clearpage\n' + body[m.start():]
    body = re.sub(r'\\(section|subsection|subsubsection|paragraph)\{', r'\\\1*{', body)
    # headings without Hebrew letters, like "(a) i", read left to right
    def ltr(m):
        t = m.group(2)
        if re.search('[\u0590-\u05ff]', t):
            return m.group(0)
        return '\\%s*{\\foreignlanguage{english}{%s}}' % (m.group(1), t)
    body = re.sub(r'\\(subsection|subsubsection)\*\{([^{}]*)\}', ltr, body)
    tmp = tempfile.mkdtemp(prefix='hwpdf')
    try:
        tex = os.path.join(tmp, 'hw.tex')
        open(tex, 'w', encoding='utf-8').write(PREAMBLE + body + '\n\\end{document}\n')
        for _ in range(2):
            r = subprocess.run([find_xelatex(), '-interaction=nonstopmode', '-halt-on-error', 'hw.tex'],
                               cwd=tmp, capture_output=True, text=True, timeout=170)
        pdf = os.path.join(tmp, 'hw.pdf')
        if r.returncode != 0 or not os.path.exists(pdf):
            log = open(os.path.join(tmp, 'hw.log'), encoding='utf-8', errors='replace').read()
            print('ERROR')
            print('\n'.join(l for l in log.splitlines() if l.startswith('!') or l.startswith('l.'))[:2000])
            return 1
        shutil.copyfile(pdf, out)
        print(out)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def pending():
    here = os.path.dirname(os.path.abspath(__file__))
    vault = os.path.dirname(os.path.dirname(here))
    for sem in sorted(os.listdir(vault)):
        if not sem.startswith('Semester'):
            continue
        for course in sorted(os.listdir(os.path.join(vault, sem))):
            hw = os.path.join(vault, sem, course, 'Homework')
            if (_cfg().get('courses', {}).get(course) or {}).get('kind') == 'programming' or not os.path.isdir(hw):
                continue
            for root, _, files in os.walk(hw):
                for f in sorted(files):
                    if not f.endswith('.md'):
                        continue
                    p = os.path.join(root, f)
                    head = open(p, encoding='utf-8').read(3000)
                    fm = re.match(r'---\n(.*?)\n---', head, re.S)
                    if not fm or not re.search(r'^\s*-\s*homework\s*$|tags:.*homework', fm.group(1), re.M):
                        continue
                    if not re.search(r'^status:\s*מוכן להגשה\s*$', fm.group(1), re.M):
                        continue
                    if os.path.exists(os.path.join(root, f[:-3] + ' template.pdf')):
                        continue    # handwritten on a template: the student's own export is the submission
                    out = os.path.join(root, f[:-3] + SUFFIX)
                    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(p):
                        print(os.path.relpath(p, vault))


if __name__ == '__main__':
    if sys.argv[1:] == ['--pending']:
        pending()
        sys.exit(0)
    sys.exit(main(sys.argv[1]))
