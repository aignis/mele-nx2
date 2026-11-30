"""T1214 (salidas no locales): reproduce evidence without changing the 104/105 payload.
The effective corpus has no calls/imports to setjmp/longjmp. The dynamic negative
probe uses the same transformer and exact production bridge, stub body, support,
and fault objects. A host longjmp is injected only by the weak fault observer;
it is NOT a guest implementation or evidence that guest longjmp is implemented.
Only lifecycle roots/configuration and real context activation/reset use the API;
all ENTER/RETURN/UNKNOWN/CALLBACK events execute through assembly bridges.
"""
from pathlib import Path
import argparse,subprocess,json,hashlib,re,sys,collections
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tests/t1205'));from transform import transform
parser=argparse.ArgumentParser();parser.add_argument('--composition',type=Path,default=Path('/mnt/v/masseffect/me1-sw2/out/t1214-compose'));parser.add_argument('--effective',type=Path,default=Path('/home/icasula/e2-t1214-profiler/out/t1214'));parser.add_argument('--base-build',type=Path,default=Path('/home/icasula/e2-t1008-nro84/runtime/switch/build-84-object-wakes-ME1'));a=parser.parse_args()
C=a.composition;E=a.effective;B=a.base_build;O=R/'out/t1214-nonlocal';O.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def write(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,name,expected=0):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==expected,(name,p.returncode,p.stderr[-3000:]);return p.stdout
pinned=['on/105-profiler-on-ME1.nro','on/105-profiler-on-ME1.elf','on/libguest_profiler_switch.a','on/configuration.json','on/payload.json','off/104-profiler-off-ME1.nro','off/104-profiler-off-ME1.elf','off/libguest_profiler_switch.a','off/configuration.json','off/payload.json']
before={n:sha(C/n) for n in pinned}
print('Pinned 104/105 artifacts',flush=True)
prep=json.loads((C/'preparation.json').read_text());assert prep['producer_commit'].startswith('7b03bfb3')
manifest=json.loads((C/'corpus-source-proof.json').read_text());payload=json.loads((C/'on/payload.json').read_text());rows=[];external=collections.Counter();targets=['_recomp_guest_setjmp','_recomp_guest_do_longjmp','_recomp_save_jmp_record']
for row in manifest['rows']:
 f=E/'corpus'/Path(row['name']).with_suffix('.s');data=f.read_bytes();assert sha(f)==row['instrumented_source_sha256'];assert sha(f.with_suffix('.o'))==row['object_sha256']
 s=data.decode();assert not any(t in s for t in targets)
 for op,target in re.findall(r'^\s*(bl|b)\s+([^\s/]+)',s,re.M):
  if not target.startswith(('L','_fn_','pf_bridge')):external[op+' '+target]+=1
 rows.append(dict(name=row['name'],source=row['instrumented_source_sha256'],object=row['object_sha256']))
print('Audited',len(rows),'effective corpus sources/objects; no nonlocal helper calls',flush=True)
# Imports are pinned by the unchanged effective payload; no nonlocal guest import.
imports=Path('/home/icasula/e2-t1214-profiler/out/codex-imports/final/import_map.c');assert not re.search('setjmp|longjmp',imports.read_text(),re.I)
original=C/'overlay/originals';stub=(original/'sw_trampoline.S').read_text();macro=stub[stub.index('.macro RECOMP_STUB'):];assert all('RECOMP_STUB '+t in macro for t in targets)
assert '    b lift_stub_common' in macro
(O/'stubs.S').write_text('.text\n'+macro+'\n.section .note.GNU-stack,"",%progbits\n')
# Exact fault/support objects already in 105 (not recompilations).
for n in ['lift_dispatch_support','lift_cpu_fault']:
 assert sha(B/(n+'.o'))==payload['runtime'][n+'.o']
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',B/(n+'.o')],n+'.disassembly')
# Compare each linked stub and its termination chain in the effective final ELF.
elf=C/'on/105-profiler-on-ME1.elf';disassembler='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
for t in targets+['lift_stub_common','lift_cpu_helper_fault']:
 d=run([disassembler,'-d','--disassemble='+t,elf],t+'.linked.txt')
 assert ('<lift_stub_common>' in d if t in targets else '<lift_cpu_helper_fault>' in d)
# Exact production profiler/bridge core objects from the ON library; no mock hooks.
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';core={}
for n in ['profiler.c.o','bridge.S.o']:
 f=O/n;f.write_bytes(subprocess.check_output([ar,'p',str(C/'on/libguest_profiler_switch.a'),n]));assert sha(f)==sha(E/'on'/n);core[n]=sha(f)
# Linux soft TLS is the same adaptation already used by E2's approved QEMU gate.
(O/'tls.S').write_bytes((E/'qemu/tls.S').read_bytes())
(O/'wrapper.S').write_text(""".text
.global guest_run
guest_run:
 stp x24,x30,[sp,#-16]!
 mov x24,x1
 blr x0
 ldp x24,x30,[sp],#16
 ret
.section .note.GNU-stack,"",%progbits
""")
text,counts=transform((T/'fixture.s').read_text(),{'observe_leaf','observe_reentry','observe_recovered','run_other_fiber','observe_other'});assert counts['unknown']==3
(O/'fixture.s').write_text(text)
# Unknown event must precede each actual helper transfer, never only its return.
for t in targets:
 at=text.index(' bl '+t);assert re.search(r'\.word 3, 0.*// PF END\n$',text[max(0,at-220):at],re.S)
flags=['-static','-O2','-g','-Wall','-Wextra','-Werror','-DPF_DEPTH=512','-DPF_RECORDS=8192','-I'+str(R/'runtime/switch/profiler'),'-I'+str(original),'-I'+str(R/'runtime/switch/source')]
cmd=['aarch64-linux-gnu-gcc',*flags,T/'gate.c',O/'fixture.s',O/'wrapper.S',O/'stubs.S',O/'tls.S',C/'overlay/guest_call.S',C/'overlay/guest_context.c',original/'guest_context.S',O/'profiler.c.o',O/'bridge.S.o',B/'lift_dispatch_support.o',B/'lift_cpu_fault.o','-o',O/'gate']
write('command.json',[str(x) for x in cmd]);run(cmd,'build.log')
for helper in range(3):run(['qemu-aarch64-static','-cpu','max',O/'gate','0',str(helper)],'qemu-termination-'+str(helper)+'.log',86)
result=run(['qemu-aarch64-static','-cpu','max',O/'gate','1'],'qemu-nonlocal.log')
assert before=={n:sha(C/n) for n in pinned}
write('evidence.json',dict(status='PASS',producer=prep['producer_commit'],payload_unchanged=before,corpus=rows,external_transfers=dict(external),nonlocal_calls=0,nonlocal_imports=0,imports_source_sha256=sha(imports),exact_core=core,fault_objects={n:sha(B/n) for n in ['lift_dispatch_support.o','lift_cpu_fault.o']},fixture_hooks=counts,result=result.strip(),runtime_change=False,coverage=dict(additional_loss_in_105=0,probe_policy='PF_EXIT persists after injected nonlocal exit; callback/ordinary reentry stays non-valid until context reset plus explicit lifecycle root. No buffer-based stack restoration.',game_loss_rate='Not measured: no guest nonlocal implementation/call in this corpus.'),scope='Actual105 stub/fault route with transformer-generated adversarial caller. Native longjmp injected by test-only weak fault observer; not guest semantics or an executed game path. Horizon validation remains pending.'))
print('PASS nonlocal evidence; exact 105 payload unchanged; no runtime patch or new NRO')
