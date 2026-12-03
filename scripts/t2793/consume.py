"""Temporal V3 -> native PM4 header decoder. Never executes Liverpool/Vulkan."""
from pathlib import Path
import argparse, hashlib, json, subprocess, types

CONSUMER = 'f9fd7bc8a98b2be4eff6fdda770a5cdf5b2cbfeb'
UPSTREAM = 'f952ac205b8b31f52e47c37a15e0b22b9558f2aa'
MISSING = {
 'initial_state': 'Queue-specific Liverpool registers, CE RAM/counters, predicates, index/draw/dispatch state at capture boundary',
 'resources': 'Versioned mapped ranges and bytes for shaders, descriptors, buffers, images, tiling/layout and alias identity at each read',
 'synchronization': 'Cross-queue dependency order, wait observed values, CPU/GPU visibility, GPU completion and EOP publication order',
 'lifetime': 'Allocation/import ownership, mapping generations and retirement tied to completion',
 'backend': 'Functional linked R0 Liverpool/renderer closure with matching revision/layout and Vulkan device capabilities'
}

def blob(repo, commit, path):
 return subprocess.check_output(['git','-C',str(repo),'show',commit+':'+path])

def load(repo):
 m=types.ModuleType('t2755_pinned')
 exec(compile(blob(repo,CONSUMER,'scripts/t2755/consume.py'),'t2755/consume.py','exec'),m.__dict__)
 return m

CPP = r'''
#include <iostream>
#include <cstring>
#include "native_header.h"
int main() {
 unsigned long long raw, count;
 while (std::cin >> raw >> count) {
  if(raw>UINT32_MAX) return 2;
  AmdGpu::PM4Header h{}; h.raw=static_cast<u32>(raw);
  unsigned type=h.type;
  if(type!=2 && type!=3) return 3;
  unsigned words=type==2?1:h.type3.NumWords()+1;
  if(words!=count) return 4;
  std::cout << type << ' ' << words << ' ' << (type==3?unsigned(h.type3.opcode.Value()):0) << '\n';
 }
 return std::cin.eof()?0:5;
}
'''

def build(upstream, output):
 """Use exact existing native declarations; explicitly exclude semantic handlers."""
 output.mkdir(parents=True,exist_ok=True)
 names=['video_core/amdgpu/pm4_cmds.h','video_core/amdgpu/pm4_opcodes.h','common/bit_field.h','common/types.h']
 hashes={}; data={}
 for name in names:
  b=blob(upstream,UPSTREAM,'src/'+name); data[name]=b.decode(); hashes[name]=hashlib.sha256(b).hexdigest()
  dest=output/name; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(b)
 text=data[names[0]]
 # Only the native header decoder. No fake memory manager, kernel or GPU stubs.
 start=text.index('namespace AmdGpu {'); end=text.index('// Write the PM4 header')
 (output/'native_header.h').write_text('#include "common/bit_field.h"\n#include "video_core/amdgpu/pm4_opcodes.h"\n'+text[start:end]+'\n}\n')
 (output/'decode.cpp').write_text(CPP)
 cmd=['g++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(output),str(output/'decode.cpp'),'-o',str(output/'decode')]
 p=subprocess.run(cmd,capture_output=True,text=True)
 (output/'compile.log').write_text(p.stdout+p.stderr)
 p.check_returncode()
 return dict(upstream_commit=UPSTREAM,inputs=hashes,transformation='Exact namespace prefix through PM4Header; excludes packet handlers',command=cmd,executable_sha256=hashlib.sha256((output/'decode').read_bytes()).hexdigest())

def run(capture, repo, exe):
 m=load(repo); sink=m.Journal(); receipt=m.consume(capture,sink,repo)
 packets=[e for e in sink.records if e['kind']=='PACKET']
 wire=''.join(str(int.from_bytes(bytes.fromhex(e['observed_bytes_hex'])[:4],'little'))+' '+str(e['count'])+'\n' for e in packets)
 p=subprocess.run([str(exe)],input=wire,text=True,capture_output=True)
 if p.returncode: raise ValueError('NATIVE_HEADER_REJECTED:'+str(p.returncode))
 decoded=[list(map(int,l.split())) for l in p.stdout.splitlines()]
 if len(decoded)!=len(packets): raise ValueError('DECODER_COUNT_MISMATCH')
 for e,d in zip(packets,decoded): e['native_header']=dict(type=d[0],words=d[1],opcode=d[2])
 return dict(task='T2793',status='HEADER_DECODED_SEMANTIC_REPLAY_REJECTED',receipt=receipt,
             observations=sink.records,missing_inputs=MISSING,backend_executed=False,owners_reproduced=False,
             scope='Native PM4 header declarations only; no Liverpool packet handlers, no memory reconstruction')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True)
 p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args();b=build(a.upstream,a.output/'native')
 try:r=run(a.capture,a.repo,a.output/'native/decode')
 except (ValueError,OSError) as e:r=dict(task='T2793',status='REJECTED',reason=str(e),backend_executed=False,owners_reproduced=False)
 r['build']=b
 (a.output/'result.json').write_text(json.dumps(r,indent=2)+'\n')
 print(r['status']);raise SystemExit(2 if r['status']=='REJECTED' else 0)

