"""Resolve the complete threadid call graph independently in each actual ELF."""
from pathlib import Path
import sys, subprocess, json, hashlib, re
from audit_chain import parse, closure
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2825';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def certify(path):
    functions={};pending=['lift_fast_threadid'];listing=[]
    while pending:
        name=pending.pop()
        if name in functions:continue
        text=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr','--disassemble='+name,str(path)],text=True)
        parsed=parse(text);listing.append(text)
        if name not in parsed:continue
        functions[name]=parsed[name]
        pending.extend(e for e in parsed[name]['edges'] if e not in functions)
    report=closure(functions,'lift_fast_threadid')
    report.update(path=str(path),sha256=sha(path),functions=functions)
    return report,'\n'.join(listing)

def main():
    reports={}
    for mode,path in [('thor',R/'out/t2814/control/thor.elf'),('switch',R/'out/t2643/switch.elf')]:
        reports[mode],text=certify(path)
        if mode=='switch':assert reports[mode]['sha256'].startswith('a7560d92')
        (O/(mode+'-closure.asm')).write_text(text)
        print(mode,reports[mode]['status'],reports[mode]['reachable'],flush=True)
    reports['status']='PASS' if all(r['status']=='PASS_SCALAR_CLOSED_CHAIN' for r in reports.values()) else 'USE_ORIGINAL_BRIDGE'
    reports['scope']='Linked machine code, direct call/tail-branch closure; no FP/SIMD, indirect callbacks, unknown instructions or unresolved callees. Objects separately verified by build.py.'
    (O/'closure.json').write_text(json.dumps(reports,indent=2)+'\n')
    assert reports['status']=='PASS'

if __name__=='__main__':main()
