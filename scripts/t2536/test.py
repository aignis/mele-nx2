"""T2536 controlled direct-command observer and actual Capture parser banks.
No physical F4/renderer or complete IB/resource capture claim.
Run in Ubuntu: python3 scripts/t2536/test.py
"""
from pathlib import Path
import hashlib, json, struct, subprocess
R=Path(__file__).resolve().parents[2]
O=Path('/mnt/v/masseffect/me1-sw2/out/t2536');O.mkdir(exist_ok=True)
B=Path('/tmp/me1-build/t2536');B.mkdir(parents=True,exist_ok=True)
rows=[]
def run(cmd,name):
 p=subprocess.run(cmd,cwd=R,capture_output=True,text=True)
 (O/(name+'.log')).write_text(p.stdout+p.stderr)
 rows.append(dict(name=name,command=cmd,returncode=p.returncode))
 if p.returncode:raise RuntimeError(name+': '+p.stderr[-1200:]+p.stdout[-1200:])
 print(name+': PASS',flush=True)
base=['cc','-D_GNU_SOURCE','-std=c11','-O1','-g','-pthread','-Irenderer/base133/layers/01','-Iruntime/switch/source']
run(base+['scripts/t2536/bridge_bank.c','runtime/switch/source/lift_videocore_bridge.c','-Wl,--wrap=malloc,--wrap=free','-o',str(B/'bridge')],'bridge-build')
run([str(B/'bridge')],'bridge-run')
s=(R/'renderer/replay/me1_replay.cpp').read_text()
a=s.index('struct Range {');z=s.index('\n#if !defined(__SWITCH__)',a)
code=s[a:z]
harness='''#include <fstream>
#include <vector>
#include <string>
#include <stdexcept>
#include <cstring>
#include <sstream>
#include <iostream>
#include <cstdint>
#include <cassert>
#include "renderer/replay/pm4_alloc_probe.h"
constexpr uint32_t kMagic0=0x4631454d,kMagic1=0x454d4152;
'''+code+'''
int main(int argc,char**argv){
 bool reject=std::string(argv[2])=="reject";
 try {Capture c(argv[1]);auto w=c.dwords(0x1000,8);assert(w.size()==2&&w[0]==0xc0001000&&w[1]==0xabcd);
 if(reject)return 3;
 try{c.read(0x2000,4);return 4;}catch(const std::runtime_error&){}
 }catch(const std::runtime_error&){if(!reject)return 5;}
}
'''
(B/'reader.cpp').write_text(harness)
run(['c++','-std=c++20','-O1','-I'+str(R),str(B/'reader.cpp'),'-o',str(B/'reader')],'actual-parser-build')
header=struct.pack('<6I',0x4631454d,0x454d4152,1,1,1,0)
subs=struct.pack('<4Q',0x1000,8,0,0)
good=header+subs+struct.pack('<2Q',0x1000,8)+struct.pack('<2I',0xc0001000,0xabcd)
fixtures={'valid':(good,'accept'),'truncated-last-range':(good[:-1],'reject'),
 'truncated-table':(good[:60],'reject'),'trailing':(good+b'x','reject'),
 'range-overflow':(header+subs+struct.pack('<2Q',2**64-4,8)+bytes(8),'reject'),
 'partial-version':(good[:8]+struct.pack('<I',2)+good[12:],'reject')}
for name,(data,mode) in fixtures.items():
 p=B/(name+'.bin');p.write_bytes(data);run([str(B/'reader'),str(p),mode],name)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(O/'banks.json').write_text(json.dumps(dict(task='T2536',status='PASS_DIRECT_OBSERVER_AND_STRICT_PARSER_ONLY',
 base='506238816c9fae32768354fa0b1a5591f562cff0',commands=rows,
 sources={x:sha(R/x) for x in ['runtime/switch/source/lift_videocore_bridge.c','runtime/switch/source/lift_videocore_bridge.h','renderer/replay/me1_replay.cpp','scripts/t2536/bridge_bank.c','scripts/t2536/test.py']},
 parser_extraction=dict(start=a,end=z,sha256=hashlib.sha256(code.encode()).hexdigest()),
 limits=['Controlled CP stub, not backend consumption','No physical capture or NRO','No IB/resource snapshots, memory/invalidations/flips timeline or complete serializer','ME1FRAME v1 cannot represent per-submit resource versions','No F4 PASS or F4-22 abort reproduction claimed']),indent=2)+'\n')
