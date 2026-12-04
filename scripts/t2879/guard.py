"""Conservative native-code fingerprint/symbol audit, including EVERY ar member.
Static evidence only: cannot prove arbitrary C++ has no semantic fallback.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile


def digest(b): return hashlib.sha256(b).hexdigest()
def require(ok, why):
    if not ok: raise ValueError(why)

def members(data):
    require(not data.startswith(b'!<thin>'), 'Thin archive prohibited: external members')
    if not data.startswith(b'!<arch>\n'): return [(None, data)]
    pos=8; names=b''; result=[]
    while pos<len(data):
        h=data[pos:pos+60]; require(len(h)==60 and h[58:]==b'`\n','Malformed ar header')
        size=int(h[48:58]); raw=data[pos+60:pos+60+size]
        require(len(raw)==size,'Truncated ar member'); pos+=60+size+(size%2)
        n=h[:16].decode().strip()
        if n=='//': names=raw; continue
        if n in ('/','/SYM64/'): continue
        if n.startswith('#1/'):
            count=int(n[3:]); n=raw[:count].decode().rstrip('\0'); raw=raw[count:]
        elif n.startswith('/') and n[1:].isdigit():
            at=int(n[1:]); end=names.find(b'/\n',at); require(end>=at,'Invalid long ar name'); n=names[at:end].decode()
        else: n=n.rstrip('/')
        if n.startswith('__SYMDEF'): continue
        result.append((n,raw))
    require(pos==len(data),'Trailing ar bytes')
    return result

def elf_evidence(data):
    require(data[:6]==b'\x7fELF\x02\x01','Expected ELF64 LE native object (LTO/opaque inputs rejected)')
    off=struct.unpack_from('<Q',data,40)[0]; size,count,strings=struct.unpack_from('<HHH',data,58)
    require(size==64 and count>0,'Missing/extended ELF section table')
    sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(count)]
    fingerprints=set(); symbols=[]
    for i,s in enumerate(sections):
        name,typ,flags,addr,start,length,link,info,align,entsize=s
        if flags&4 and length: fingerprints.add(digest(data[start:start+length]))
        if typ not in (2,11): continue
        st=sections[link]; table=data[st[4]:st[4]+st[5]]
        require(entsize==24,'Unknown ELF symbol layout')
        for p in range(start,start+length,entsize):
            n,info,other,idx,value,nbytes=struct.unpack_from('<IBBHQQ',data,p)
            end=table.find(b'\0',n); text=table[n:end].decode(errors='replace')
            if text: symbols.append(dict(name=text,defined=idx!=0,type=info&15,size=nbytes))
            if info&15==2 and 0<idx<len(sections) and nbytes>=32:
                code=sections[idx]
                if code[2]&4:
                    begin=code[4]+value-code[3]
                    fingerprints.add(digest(data[begin:begin+nbytes]))
    require(fingerprints or any(s[1]==1 for s in sections),'Opaque object')
    return dict(sha256=digest(data),fingerprints=sorted(fingerprints),symbols=symbols)

def scan(path):
    data=Path(path).read_bytes(); result=[]
    for index,(name,raw) in enumerate(members(data)):
        e=elf_evidence(raw); e.update(container=str(path),member=name,ordinal=index)
        result.append(e)
    return result

def baseline(inventory):
    entries=[]
    for r in inventory['selected']:
        if r['kind'] not in ('corpus','bridge'): continue
        require(digest(Path(r['path']).read_bytes())==r['sha256'],'Baseline hash changed')
        entries+=scan(r['path'])
    return dict(entries=entries,inventory_digest=digest(json.dumps(inventory,sort_keys=True).encode()))

def inspect(policy, paths, forbidden):
    require(forbidden,'Empty forbidden symbol contract')
    oldhash={r['sha256'] for r in policy['entries']}
    oldcode={h for r in policy['entries'] for h in r['fingerprints']}
    found=[]
    for path in paths:
        for r in scan(path):
            where=f"{path}({r['member']})#{r['ordinal']}"
            require(r['sha256'] not in oldhash,'Old corpus/bridge object: '+where)
            require(not (set(r['fingerprints'])&oldcode),'Old corpus/bridge machine code: '+where)
            bad={s['name'] for s in r['symbols']} & set(forbidden)
            require(not bad,'Fallback symbol (defined OR referenced): '+where+str(sorted(bad)))
            found.append(r)
    return found

def semantic(report, emitted, expected_operations, expected_targets):
    """Report is necessary evidence, never a proof of implementation semantics."""
    require(report['policy']=='fail-explicit-no-arm64-fallback','Wrong generator policy')
    require(report['fallback_count']==0 and report['delegated_count']==0,'Semantic fallback/delegation')
    require(report['operations']==expected_operations,'Incomplete operation coverage')
    require(report['targets']==expected_targets,'Incomplete CFG target coverage')
    require(all(v in ('cpp','explicit_failure') for v in report['operations'].values()),'Unclassified operation')
    require(all(v in ('resolved','explicit_failure') for v in report['targets'].values()),'Unresolved target without failure')
    require(report['emitted_sha256']=={str(p):digest(Path(p).read_bytes()) for p in emitted},'Emission/report mismatch')
    require(report['explicit_failure_handler'] and report['runtime_witness_sha256'],'Missing failure/runtime witness binding')
    return 'REPORT_CONSISTENT_NOT_SEMANTIC_PROOF'


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    b=sub.add_parser('baseline'); b.add_argument('--inventory',required=True); b.add_argument('--out',required=True)
    s=sub.add_parser('inspect');s.add_argument('--policy',required=True);s.add_argument('--contract',required=True);s.add_argument('--out',required=True);s.add_argument('paths',nargs='+')
    a=p.parse_args()
    if a.mode=='baseline': result=baseline(json.loads(Path(a.inventory).read_text()))
    else:
        contract=json.loads(Path(a.contract).read_text()); found=inspect(json.loads(Path(a.policy).read_text()),a.paths,contract['forbidden_symbols'])
        result=dict(status='STATIC_INPUTS_PASS_SEMANTIC_ACCEPTANCE_PENDING',members=found,limits=['Fingerprinting detects byte-preserved native code; transformed/inlined/reimplemented fallback needs source review and functional witnesses.','All members inspected including unselected members; conservative collision rejection.','No whole-program semantic proof or candidate acceptance.'])
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__': main()
