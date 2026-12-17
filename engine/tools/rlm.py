# Adds U+200F to Hebrew lines that start with a non-Hebrew char (Obsidian RTL fix).
# Skips frontmatter, fenced code (incl. mermaid), $$ math blocks, headings, tables, embeds, callout headers.
# Usage: rlm.py <files>           fix in place (a file is rewritten only when a line really changes)
#        rlm.py --check <files>   print the files that need fixing, change nothing
import re,sys
RLM='‏'
heb=re.compile(r'[֐-׿]')
def fix_text(text):
    L=text.split('\n')
    out=[];fm=0;infence=False;inmath=False
    for i,l in enumerate(L):
        s=l.strip()
        if fm<2 and s=='---' and (i==0 or fm==1): fm+=1; out.append(l); continue
        if fm<2: out.append(l); continue
        if s.startswith('```'): infence=not infence; out.append(l.replace(RLM,'') if infence else l); continue
        if infence: out.append(l.replace(RLM,'')); continue
        n=s.count('$$')
        if inmath:
            out.append(l)
            if n%2==1: inmath=False
            continue
        if n%2==1 and s.startswith('$$'):
            inmath=True; out.append(l); continue
        if l.startswith('#') or l.startswith('|') or l.startswith('![[') or not heb.search(l) or re.match(r'^\s*>\s*\[!(?!question)',l):
            out.append(l); continue
        m=re.match(r'^(\s*(?:>\s*)?(?:\[!question\]-\s*)?(?:[-*]\s+|\d+\.\s+)?(?:\[[ x]\]\s+)?)(.*)$',l)
        pre,rest=m.group(1),m.group(2).lstrip(RLM)
        if rest and not heb.match(rest[0]): rest=RLM+rest
        out.append(pre+rest)
    return '\n'.join(out)
def fix(path,check=False):
    old=open(path,encoding='utf-8').read()
    new=fix_text(old)
    if new!=old and not check:
        open(path,'w',encoding='utf-8').write(new)
    return new!=old
if __name__=='__main__':
    args=sys.argv[1:]
    check=bool(args) and args[0]=='--check'
    if check: args=args[1:]
    for p in args:
        if fix(p,check) and check: print(p)
