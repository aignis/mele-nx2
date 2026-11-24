#!/usr/bin/env python3
"""Reassemble sealed corpus and compare machine instructions and branch symbols."""
from pathlib import Path
import concurrent.futures, hashlib, json, re, shutil, subprocess, sys, struct, os
ROOT = Path(os.environ.get('B1_BASELINE', '/home/icasula/e1-b1-real-corpus-20261124'))
REPO = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1])
SRC = OUT/'sources'
PRE = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
base_manifest = ROOT/'sources/b1-manifest.json'
base_rows = {r['file']:r for r in json.loads(base_manifest.read_text())['rows']} if base_manifest.exists() else {}
base_proof = ROOT/'machine-results.json'
base_objects = {r['file']:r['sha256'] for r in json.loads(base_proof.read_text()) if r.get('sha256')} if base_proof.exists() else {}
def run(cmd):
    p = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
    if p.returncode: raise RuntimeError(str(cmd) + '\n' + p.stderr)
    return p.stdout

def disassemble(obj):
    # Binutils extracts section bytes; Python only decodes fixed ARM instruction
    # words and their documented immediate fields. No ELF parser is reinvented.
    p=subprocess.run([PRE+'objcopy','--dump-section','.text=/dev/stdout',str(obj),'/dev/null'],capture_output=True)
    assert not p.returncode,p.stderr
    assert len(p.stdout)%4==0
    instructions={i*4:word[0] for i,word in enumerate(struct.iter_unpack('<I',p.stdout))}
    relocs={};active=False
    for line in run([PRE+'objdump','-r',obj]).splitlines():
        if line.startswith('RELOCATION RECORDS FOR '):active=line=='RELOCATION RECORDS FOR [.text]:'
        if not active:continue
        m=re.match(r'([0-9a-f]+)\s+(R_AARCH64_\w+)\s+(.+)',line)
        if m:relocs[int(m[1],16)]=(m[2],m[3])
    return instructions,{},relocs

def source_instructions(text):
    active=False;result=[]
    for line in text.splitlines():
        code=line.split('//')[0].strip()
        if code == '.section .text': active=True;continue
        if code.startswith('.pushsection'): active=False
        if not active or not code or code.startswith('.') or code.endswith(':'):continue
        assert re.match(r'^[a-z][a-z0-9.]*\s',code) or code in {'ret','nop','cfinv','brk'},code
        result.append(code)
    return result

def source_labels(text):
    active=False;pc=0;labels=[]
    for line in text.splitlines():
        code=line.split('//')[0].strip()
        if code == '.section .text':active=True;continue
        if code.startswith('.pushsection'):active=False
        if not active or not code or code.startswith('.'):continue
        if code.endswith(':'):labels.append((code[:-1],pc))
        else:pc+=4
    return labels

def build(row):
    name=row['file'];original=ROOT/'objects'/(Path(name).stem+'.o');obj=OUT/'objects'/original.name
    before=(ROOT/'sources'/name).read_text();after=(SRC/name).read_text()
    if name in base_rows:
        assert hashlib.sha256((ROOT/'sources'/name).read_bytes()).hexdigest()==base_rows[name]['output_sha256']
    if name in base_objects:
        assert hashlib.sha256(original.read_bytes()).hexdigest()==base_objects[name]
    added=row['barriers']-base_rows.get(name,{}).get('barriers',0)
    assert added>=0
    if before == after:
        shutil.copy2(original,obj)
        assert obj.read_bytes()==original.read_bytes()
        return dict(file=name,changed=False)
    if not obj.exists(): run([PRE+'gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-c',SRC/name,'-o',obj])
    old=source_instructions(before);new=source_instructions(after)
    mapping={};i=0
    for j,line in enumerate(new):
        if i<len(old) and line==old[i]:mapping[i*4]=j*4;i+=1
        else:assert line in {'dmb ish','dmb ishld'},(name,i,line)
    assert i==len(old) and len(new)-len(old)==added
    a,sa,ra=disassemble(original);b,sb,rb=disassemble(obj)
    assert len(a)==len(old) and len(b)==len(new),(name,len(a),len(old),len(b),len(new))
    labels_before=source_labels(before);labels_after=source_labels(after)
    assert [x[0] for x in labels_before]==[x[0] for x in labels_after]
    label_targets={}
    for (_,pc),(_,npc) in zip(labels_before,labels_after):
        label_targets.setdefault(pc,set()).add(npc)
    branches=0
    for pc,word in a.items():
        npc=mapping[pc];nword=b[npc]
        if pc in ra:
            assert rb.get(npc)==ra[pc],(name,pc,'reloc')
            continue
        if word & 0x7c000000 == 0x14000000: bits,shift=26,0
        elif word & 0xff000010 == 0x54000000 or word & 0x7e000000 == 0x34000000:bits,shift=19,5
        elif word & 0x7e000000 == 0x36000000:bits,shift=14,5
        else:
            assert word==nword,(name,hex(pc),hex(word),hex(nword))
            continue
        mask=((1<<bits)-1)<<shift
        assert word & ~mask == nword & ~mask
        def target(w,p):
            val=(w>>shift)&((1<<bits)-1)
            if val & (1<<(bits-1)):val-=1<<bits
            return p+4*val
        dest=target(word,pc);ndest=target(nword,npc)
        assert ndest in label_targets.get(dest,set()),(name,hex(pc),hex(dest),hex(ndest),sa.get(dest),sb.get(ndest))
        branches+=1
    assert {mapping[k]:v for k,v in ra.items()}==rb
    return dict(file=name,changed=True,branches=branches,original_instructions=len(old),barriers=added,sha256=hashlib.sha256(obj.read_bytes()).hexdigest())

manifest=json.loads((SRC/'b1-manifest.json').read_text())
(OUT/'objects').mkdir(exist_ok=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(build,manifest['rows']))
(OUT/'machine-results.json').write_text(json.dumps(results,indent=2))
changed=[OUT/'objects'/(Path(r['file']).stem+'.o') for r in results if r['changed']]
run([PRE+'ar','rcs',OUT/'b1-changed.a',*changed])
isa=run(['python3',REPO/'scripts/t8b_audit_switch_tls.py',OUT/'b1-changed.a',OUT/'isa.json','--require-clean'])
(OUT/'isa.log').write_text(isa)
summary=dict(files=len(results),changed=len(changed),baseline=str(ROOT),barriers=sum(r.get('barriers',0) for r in results),branches_checked=sum(r.get('branches',0) for r in results),isa='PASS')
(OUT/'machine-summary.json').write_text(json.dumps(summary,indent=2))
print(summary)
