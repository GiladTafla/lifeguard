"""Render the Mermaid maps of one note to PNG so the run can look at them before keeping the note.

  python3 .lifeguard/tools/mermaid_check.py "<note.md>"

Writes only to .lifeguard/scratch.nosync/mermaid/ and prints one line per map: the PNG path to open and look at,
or the mmdc error. Needs the Mermaid command line tool (mmdc, from npm @mermaid-js/mermaid-cli); it never touches
the note itself."""
import sys, os, re, subprocess, shutil
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'scratch.nosync', 'mermaid')


def main():
    if len(sys.argv) != 2 or not sys.argv[1].endswith('.md') or not os.path.isfile(sys.argv[1]):
        print(__doc__)
        return 2
    note = sys.argv[1]
    text = open(note, encoding='utf-8').read()
    blocks = re.findall(r'```mermaid\s*\n(.*?)```', text, re.S)
    if not blocks:
        print('no Mermaid block in the note')
        return 0
    mmdc = shutil.which('mmdc')
    if not mmdc:
        print('mmdc is not installed here: skip the check and keep the map simple')
        return 0
    os.makedirs(OUT, exist_ok=True)
    stem = re.sub(r'[^\w֐-׿-]+', '_', os.path.splitext(os.path.basename(note))[0])[:60]
    bad = 0
    for i, b in enumerate(blocks, 1):
        src = os.path.join(OUT, '%s-%d.mmd' % (stem, i))
        png = os.path.join(OUT, '%s-%d.png' % (stem, i))
        with open(src, 'w', encoding='utf-8') as f:
            f.write(b)
        try:
            r = subprocess.run([mmdc, '-i', src, '-o', png, '-b', 'white'], capture_output=True, text=True, timeout=120)
            ok = r.returncode == 0 and os.path.isfile(png)
            err = (r.stderr or r.stdout).strip().split('\n')[-1] if not ok else ''
        except Exception as e:
            ok, err = False, '%s: %s' % (type(e).__name__, e)
        if ok:
            print('map %d: OK, look at it: %s' % (i, os.path.relpath(png)))
        else:
            bad += 1
            print('map %d: FAILED: %s' % (i, err[:300]))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
