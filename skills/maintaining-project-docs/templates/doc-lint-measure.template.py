#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Re-derive the limits in doc-lint.py from git history.

Prints, per revision, the size distributions the limits are taken from:
README prose lines, ROADMAP Updated lines, CHANGELOG entry size, and
consecutive-comment-block length with process-referencing and math docstring
blocks separated. Edit the revision lists and source directories below to
measure this repository: each list takes (revision, label) pairs, oldest first.
"""
import subprocess,re,statistics as st,collections
def show(rev,path):
    r=subprocess.run(['git','show',f'{rev}:{path}'],capture_output=True,text=True); return r.stdout if r.returncode==0 else None
def pct(xs,p): xs=sorted(xs); return xs[min(len(xs)-1,int(len(xs)*p))]
print("== README line count")
for rev,label in [('HEAD','current')]:
    t=show(rev,'README.md'); lines=t.splitlines(); fence=0;code=0;prose=0
    for l in lines:
        if l.strip().startswith('```'): fence^=1; continue
        (code:=code+1) if fence else (prose:=prose+1)
    print(f"{label:22s} total={len(lines):4d} prose={prose:4d} code={code:4d}")
print("\n== ROADMAP 'Updated' paragraph lines")
for rev,label in [('HEAD','current')]:
    t=show(rev,'ROADMAP.md').splitlines(); i=[k for k,l in enumerate(t) if l.startswith('**Updated**')][0]; n=0
    for l in t[i:]:
        if l.startswith('**Purpose**'): break
        n+=1
    print(f"{label:8s} {n} lines")
print("\n== CHANGELOG bullet length (physical lines per '- ' entry)")
t=show('HEAD','CHANGELOG.md').splitlines(); ent=[];n=0
for l in t:
    if re.match(r'^\s*- ',l):
        if n: ent.append(n)
        n=1
    elif n and l.strip() and not l.startswith('#'): n+=1
    elif not l.strip():
        if n: ent.append(n); n=0
L=ent; print(f"entries={len(L)} median={st.median(L)} p90={pct(L,.9)} max={max(L)}")
print("\n== consecutive comment blocks in the source directories (HEAD), excluding blocks with process refs; math docstrings separate")
files=subprocess.run(['git','ls-tree','-r','HEAD','--name-only','src'],capture_output=True,text=True).stdout.split()
proc=re.compile(r'Task \d+|round-\d|OB-\d+|spec §|\bM[1-5]\b|\b[0-9a-f]{7}\b|deviation \d|carryover')
math=re.compile(r'Definition:|Formula:|Domain:|Returns:')
clean=[];mathb=[];procb=0;total=0
for f in [x for x in files if x.endswith('.rs') and '/tests/' not in x]:
    src=show('HEAD',f).splitlines(); run=[];
    def flush():
        global procb,total
        if not run: return
        total+=1; txt='\n'.join(run)
        if proc.search(txt): procb+=1
        elif math.search(txt): mathb.append(len(run))
        else: clean.append(len(run))
    for l in src:
        if l.strip().startswith('//'): run.append(l)
        else: flush(); run=[]
    flush()
print(f"blocks total={total} with-process-ref={procb} math={len(mathb)} clean={len(clean)}")
print(f"clean blocks: median={st.median(clean)} p90={pct(clean,.9)} p95={pct(clean,.95)} p99={pct(clean,.99)} max={max(clean)}")
print(f"math blocks:  median={st.median(mathb)} p90={pct(mathb,.9)} max={max(mathb)}")
print("\n== same for one directory alone (the worst case)")
files=subprocess.run(['git','ls-tree','-r','HEAD','--name-only','src'],capture_output=True,text=True).stdout.split()
clean=[];procb=0;total=0
for f in [x for x in files if x.endswith('.rs')]:
    src=show('HEAD',f).splitlines(); run=[]
    for l in src+['']:
        if l.strip().startswith('//'): run.append(l)
        else:
            if run:
                total+=1
                if proc.search('\n'.join(run)): procb+=1
                else: clean.append(len(run))
            run=[]
print(f"blocks total={total} with-process-ref={procb}; clean: median={st.median(clean)} p90={pct(clean,.9)} p99={pct(clean,.99)} max={max(clean)}")
