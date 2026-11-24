#!/usr/bin/env python3
from pathlib import Path
import sys,subprocess,json,hashlib
repo=Path(__file__).resolve().parents[2];src=Path(__file__).resolve().parent;out=Path(sys.argv[1]);out.mkdir(exist_ok=False);pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';commands=[]
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True);(out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(cmd=cmd,rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2));print(label,r.returncode,flush=True);assert not r.returncode,r.stderr[-3000:]
flags=['-O2','-g','-Wall','-Wextra','-Werror','-std=gnu11','-ffunction-sections','-fdata-sections','-fPIE','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-D__SWITCH__','-I/opt/devkitpro/libounce/include','-I'+str(src)]
objs=[]
for f in ['b1_mp.c','b1_mp.S']:
 obj=out/(f.replace('.','-')+'.o');run([pre+'gcc',*flags,'-c',src/f,'-o',obj],f);objs.append(obj)
run([pre+'gcc','-nostdlib','-r',*objs,'-o',out/'b1-mp-combined.o'],'relocatable-link')
run([pre+'nm','--undefined-only',out/'b1-mp-combined.o'],'undefined')
assert 'b1_' not in (out/'undefined.log').read_text(), 'unresolved internal litmus symbol'
(out/'readtp.o').write_bytes(subprocess.check_output([pre+'ar','p','/opt/devkitpro/libounce/lib/libounce.a','readtp.o']));objs.append(out/'readtp.o')
run([pre+'ar','rcs',out/'b1-mp-switch.a',*objs],'archive')
run(['python3',repo/'scripts/t8b_audit_switch_tls.py',out/'b1-mp-switch.a',out/'isa.json','--require-clean'],'isa')
run([pre+'objdump','-dr',out/'b1_mp-S.o'],'assembly-disassembly')
(out/'hashes.json').write_text(json.dumps({f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [*objs,out/'b1-mp-switch.a']},indent=2))

import re
asm=(out/'assembly-disassembly.log').read_text()
def body(name):
    match=re.search(r'<'+name+r'>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)',asm,re.S)
    assert match,name
    return match[1]
assert 'stlr' not in body('b1_publish_weak')
assert 'ldapr' not in body('b1_observe_weak')
assert body('b1_publish_release').count('stlr')==1
assert body('b1_observe_acquire').count('ldapr')==1
assert len(re.findall(r'dmb\s+ish\b',body('b1_publish_fenced')))==2
assert len(re.findall(r'dmb\s+ishld\b',body('b1_observe_fenced')))==2
for name in ['b1_publish_weak','b1_publish_release','b1_publish_fenced','b1_observe_weak','b1_observe_acquire','b1_observe_fenced']:
    code=body(name)
    assert re.search(r'stp\s+x25, x28, \[sp, #-16\]!',code),name
    assert re.search(r'ldp\s+x25, x28, \[sp\], #16',code),name
(out/'machine-contract.json').write_text(json.dumps(dict(weak_unordered=True,release_acquire_present=True,fenced_matches_postprocessor=True,callee_saved_preserved=True,internal_symbols_resolved=True),indent=2))
