#!/usr/bin/env python3
"""Extract one register snapshot using the accepted bank's direct-PM4 rules."""
import argparse, hashlib, json, struct
from pathlib import Path

ap=argparse.ArgumentParser()
ap.add_argument('--capture', type=Path, required=True)
ap.add_argument('--dispatch', required=True, choices=[f'd{i:02}' for i in range(12)])
ap.add_argument('--out', type=Path, required=True)
a=ap.parse_args()
size=a.capture.stat().st_size
with a.capture.open('rb') as f:
    h=f.read(24)
    if len(h)!=24: raise ValueError('truncated capture')
    m0,m1,version,ns,nr,res=struct.unpack('<6I',h)
    if (m0,m1,version,res)!=(1177634125,1162690898,1,0): raise ValueError('invalid ME1FRAME header')
    submits=[struct.unpack('<4Q',f.read(32)) for _ in range(ns)]
    ranges=[]
    for i in range(nr):
        raw=f.read(16)
        if len(raw)!=16: raise ValueError('truncated range header')
        guest,n=struct.unpack('<QQ',raw); off=f.tell()
        if n>size-off: raise ValueError('incomplete capture range')
        ranges.append((guest,n,off)); f.seek(n,1)
    if f.tell()!=size: raise ValueError('unexpected trailing bytes')
    def read(guest,n):
        for start,length,off in ranges:
            if guest>=start and n<=length and guest-start<=length-n:
                f.seek(off+guest-start);data=f.read(n)
                if len(data)!=n: raise ValueError('short read')
                return data
        raise ValueError(f'uncaptured guest range {guest:#x}+{n:#x}')
    regs=[0]*0xd000;regs[0xa202]=0x10; snapshots=[]
    for dcb,n,ccb,cb in submits:
        if not dcb or not n: continue
        if n%4: raise ValueError('unaligned PM4')
        words=struct.unpack('<'+str(n//4)+'I',read(dcb,n)); pos=0
        while pos<len(words):
            h=words[pos]; typ=h>>30
            if typ==2: pos+=1;continue
            if typ!=3: raise ValueError(f'bad PM4 type {typ} at {pos}')
            op=(h>>8)&255;count=((h>>16)&0x3fff)+1
            if count>len(words)-pos-1: raise ValueError('truncated packet')
            body=words[pos+1:pos+1+count]
            if op in (0x68,0x69,0x76,0x79) and body:
                base={0x68:0x2000,0x69:0xa000,0x76:0x2c00,0x79:0xc000}[op]+(body[0]&0xffff)
                for j,v in enumerate(body[1:]):
                    if base+j<len(regs): regs[base+j]=v
            if op==0x15:
                dims=[max(1,v) for v in body[:3]] if len(body)>=3 else [1,1,1]
                snapshots.append((regs.copy(),dims,dcb,pos))
            pos+=count+1
    idx=int(a.dispatch[1:])
    if idx>=len(snapshots): raise ValueError(f'only {len(snapshots)} dispatches')
    selected,dims,dcb,pos=snapshots[idx]
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'registers.bin').write_bytes(struct.pack('<'+str(len(selected))+'I',*selected))
    meta=dict(dispatch=a.dispatch,dimensions=dims,dispatches_found=len(snapshots),dcb=dcb,dword_offset=pos,
              capture=str(a.capture),capture_bytes=size,ranges=[dict(guest=g,size=n,file_offset=o) for g,n,o in ranges])
    (a.out/'snapshot.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(json.dumps(meta,indent=2))
