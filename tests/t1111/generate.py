"""Generate two isolated replay variants and a manifest, never embedding states in Git."""
from pathlib import Path
import hashlib,json,re,shutil,subprocess,sys,struct
R=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False)
W=Path('/mnt/v/masseffect/me1-sw2/out/t1087');source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s')
receipt=json.loads((W/'48a27eb8/receipt.json').read_text());assert receipt['commit'].startswith('48a27eb8')
for name,digest in receipt['artifacts'].items():assert hashlib.sha256((W/'48a27eb8'/name).read_bytes()).hexdigest()==digest,name
subprocess.run(['python3',str(R/'tests/t1087/emit.py'),str(W/'cfg.json'),str(O)],check=True)
shutil.copyfile(R/'tests/t1087/model.h',O/'model.h')
# Reuse the committed replay generator, without compiling or altering its tree/output.
script=(R/'tests/t1087/build_replay.py').read_text();script=script[:script.index("cmd=['/usr/lib/llvm")];script=script.replace("O=R/'out/replay';O.mkdir(exist_ok=True)","O=Path(sys.argv[2]);O.mkdir(exist_ok=True)")
for variant in ['v','f']:
 ns={'__file__':str(R/'tests/t1087/build_replay.py'),'__name__':'generated'};argv=sys.argv
 try:
  sys.argv=['build_replay.py','coverage' if variant=='v' else 'cost',str(O)];exec(compile(script,'t1087-committed-generator','exec'),ns)
 finally:sys.argv=argv
 replay=(O/'replay.s').read_text();adapter=(O/'adapter.s').read_text()
 mapping={'arm_core':f't1111_{variant}_arm_core','cpp_arm_core':f't1111_{variant}_cpp_arm_core','t1087_cpp_guest_entry':f't1111_{variant}_guest_entry','cpp_core':f't1111_{variant}_cpp_core','_recomp_guest_context_v2':f't1111_{variant}_context','trace_arm_write':'t1111_trace_arm_write'}
 for key,value in mapping.items():
  replay=re.sub(r'\b'+re.escape(key)+r'\b',value,replay);adapter=re.sub(r'\b'+re.escape(key)+r'\b',value,adapter)
 # x18 is the platform register, not a guest register. Do not import Linux x18.
 replay=replay.replace('sub sp,sp,#160','sub sp,sp,#176\nstr x18,[sp,#160]').replace('add sp,sp,#160','ldr x18,[sp,#160]\nadd sp,sp,#176').replace('ldp x18,x19,[x17,#144]','ldr x19,[x17,#152]')
 marker=f't1111_{variant}_last_rip'
 replay=replay.replace('.data',f'.data\n.global {marker}\n{marker}: .quad 0',1)
 end='L_fn_0x604f60_loc_0x6053af:\n'+ '\n'.join(ns['save'])
 assert replay.count(end)==1
 replay=replay.replace(end,end+f'\nadrp x17,{marker}\nmovz x0,#0x53af\nmovk x0,#0x60,lsl #16\nstr x0,[x17,:lo12:{marker}]')
 (O/f'{variant}_replay.s').write_text(replay);(O/f'{variant}_adapter.s').write_text(adapter)
rom=O/'romfs/t1111';rom.mkdir(parents=True)
files=[]
for f in sorted((W/'capture02/device').glob('t1087-*-0.bin')):files.extend([f,f.with_name(f.name[:-5]+'1.bin')])
assert len(files)==64
files=[W/'cost01/tables.bin']+files
manifest=[];span=0x1d3f000
for f in files:
 raw=f.read_bytes();fnv=0xcbf29ce484222325
 for b in raw:fnv=((fnv^b)*0x100000001b3)&0xffffffffffffffff
 digest=hashlib.sha256(raw).hexdigest();shutil.copyfile(f,rom/f.name)
 manifest.append(dict(name=f.name,size=len(raw),sha256=digest,fnv64=fnv))
 if f.suffix=='.bin' and f.name!='tables.bin':
  offset=960
  for _ in range(7):
   addr,n,ok=struct.unpack_from('<3Q',raw,offset);offset+=24;assert ok and n<=8192;span=max(span,addr+n);offset+=n
  assert offset==len(raw)
span=(span+4095)&~4095
header=['#pragma once','#include <stdint.h>','struct FixtureIdentity {const char *name;uint64_t size,fnv;unsigned char sha[32];};',f'static constexpr uint64_t ARENA_SPAN={span}ull;','static constexpr FixtureIdentity fixtures[] = {']
for f in manifest:header.append('{"%s",%d,0x%016xull,{%s}},'%(f['name'],f['size'],f['fnv64'],','.join('0x'+f['sha256'][i:i+2] for i in range(0,64,2))))
header+=['};'];(O/'fixtures.hpp').write_text('\n'.join(header)+'\n')
(O/'data-manifest.json').write_text(json.dumps(dict(parent='48a27eb8',arena_span=span,states=32,files=manifest,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest()),indent=2))
print('GENERATED',O,'states=32 arena_span=',hex(span),flush=True)
