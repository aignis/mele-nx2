"""Isolated C leaf over immutable F4, OFF and ON differ only selector word."""
from pathlib import Path
import json,subprocess,hashlib,copy,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2555-thor-c-emitter';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=R/'out/t2438-f4-thor';p=R/'out/t2548-c-emitter/pilot-07';identity=json.loads((b/'identity.json').read_text());assert sha(b/'thor.elf')=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
old=next(x for x in identity['selected']['thor'] if x.endswith('/code_451.o'));src=Path(old).with_name('final.s');raw=src.read_text();original=(p/'original.s').read_text();assert original in raw
candidate=(p/'candidate.s').read_text().replace('_fn_0x1c49380_candidate:','_fn_0x1c49380:');new=raw.replace(original,candidate);assert new!=raw
T=Path('/tmp/me1-build/t2555');T.mkdir(parents=True,exist_ok=True)
commands=[]
def run(cmd):
 commands.append(list(map(str,cmd)))
 with (O/'build.log').open('a') as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT)
for mode in [0,1]:
 d=O/('on' if mode else 'off');d.mkdir(exist_ok=False)
 (d/'code_451.s').write_text(new+'\n.data\n.balign 4\n.global t2548_enabled\nt2548_enabled: .word '+str(mode)+'\n')
 for name in ['core.cpp','adapter.S']:shutil.copyfile(p/name,d/name)
 inputs={n:sha(d/n) for n in ['code_451.s','core.cpp','adapter.S']}
 for source,obj,cc in [('code_451.s','code_451.o',['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-mcpu=cortex-a78c+crypto']),('adapter.S','adapter.o',['/usr/lib/llvm-19/bin/clang','--target=aarch64-linux-gnu','-march=armv8.4-a']),('core.cpp','production.o',['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','-O2','-fno-exceptions','-fno-rtti'])]:
  run(cc+['-c',d/source,'-o',T/obj]);shutil.copyfile(T/obj,d/obj)
 assert sha(d/'production.o')==sha(p/'production.o')
 cmd=[str(d/'code_451.o') if x==old else x.replace(str(b),str(d)) for x in identity['commands']['thor']]+[str(d/'production.o'),str(d/'adapter.o')];run(cmd)
 loads={x[5:].strip() for x in (d/'thor.map').read_text().splitlines() if x.startswith('LOAD ')}
 assert old not in loads and str(d/'code_451.o') in loads
 retained={k:v for k,v in identity['selected']['thor'].items() if k!=old}
 for path,h in retained.items():assert sha(path)==h and path in loads
 symbols={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(d/'thor.elf')],text=True).splitlines() if len(x.split())==3}
 # Re-resolve existing functional probes using their invariant symbol-relative offsets.
 oldsyms={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(b/'thor.elf')],text=True).splitlines() if len(x.split())==3}
 manifest=json.loads((b/'thor-manifest.json').read_text())
 ordered=sorted((v,k) for k,v in oldsyms.items())
 def relocate(pc):
  v=int(pc,16);a,k=max((a,k) for a,k in ordered if a<=v and k in symbols);return hex(symbols[k]+v-a)
 for row in manifest['application_probes']+manifest['task_probes']:row['host_pc']=relocate(row['host_pc'])
 for key in ['host_pc','success_host_pc']:manifest['ret_probe'][key]=relocate(manifest['ret_probe'][key])
 manifest['binary']=dict(path=str(d/'thor.elf'),sha256=sha(d/'thor.elf'));(d/'thor-manifest.json').write_text(json.dumps(manifest,indent=2))
 (d/'symbols.json').write_text(json.dumps({k:symbols[k] for k in ['g_threads','vo_flips']}))
 (d/'receipt.json').write_text(json.dumps(dict(inputs=inputs,objects={n:sha(d/n) for n in ['code_451.o','production.o','adapter.o']},retained=retained,command=cmd,symbols={k:symbols[k] for k in ['_fn_0x1c49380','_fn_0x1c49380_original','t2548_guest_entry','t2548_core','t2548_enabled']},reference_sha256=sha(b/'thor.elf'),mode=mode),indent=2))
(O/'commands.json').write_text(json.dumps(commands,indent=2));print('COMPOSE_PASS')
