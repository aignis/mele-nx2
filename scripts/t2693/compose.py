"""Full T2581 C tree composed over immutable F4; original body selectable OFF."""
from pathlib import Path
import json,subprocess,hashlib,shutil,re,sys
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2693-wave';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=R/'out/t2438-f4-thor';p=R/'out/t2581-calls-02';identity=json.loads((b/'identity.json').read_text());assert sha(b/'thor.elf')=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
assert sha(p/'production.elf')=='6c08c94f71fcdc7418e1c2f79f3ccf3e81859f860b94cf02b49a845236c0e4e0'
T=Path('/tmp/me1-build/t2693');T.mkdir(parents=True,exist_ok=True)
commands=[]
def run(cmd):
 commands.append(list(map(str,cmd)))
 with (O/'build.log').open('a') as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT)
# The production C object is reused byte-for-byte from the 2368-case bank.
shutil.copyfile(p/'production.o',O/'production.o')
run(['aarch64-linux-gnu-ld','-r',R/'out/t2548-c-emitter/pilot-07/production.o',R/'out/t2686/production.o','-o',O/'production.o'])
adapter=(R/'out/t2548-c-emitter/pilot-07/adapter.S').read_text()+(R/'out/t2686/adapter.S').read_text().split('.text',2)[0] if False else (R/'out/t2548-c-emitter/pilot-07/adapter.S').read_text()+(R/'out/t2686/adapter.S').read_text().split('.text',2)[0]
# T2686 contains extra standalone-test adapters: retain only the main entry.
adapter=(R/'out/t2548-c-emitter/pilot-07/adapter.S').read_text()+(R/'out/t2686/adapter.S').read_text().split('.text',2)[1].join(['.text','']) if False else (R/'out/t2548-c-emitter/pilot-07/adapter.S').read_text()+(R/'out/t2686/adapter.S').read_text().split('.text',2)[0]
# First .text is at position zero; cut at the second section.
v=(R/'out/t2686/adapter.S').read_text();v=v[:v.index('.text',5)]
adapter=(R/'out/t2548-c-emitter/pilot-07/adapter.S').read_text()+v

def counter(sym):
 return 'stp x16,x17,[sp,#-16]!\nadrp x16,'+sym+'\nadd x16,x16,:lo12:'+sym+'\nmov x17,#1\nldadd x17,xzr,[x16]\nldp x16,x17,[sp],#16\n'
adapter=adapter.replace('t2548_guest_entry:\n','t2548_guest_entry:\n'+counter('t2693_c_entries')).replace('t2686_entry:\n','t2686_entry:\n'+counter('t2693_c_child_entries'))
(O/'adapter.S').write_text(adapter)
bridge='\n.data\n.balign 8\n'
for sym,size in [('t2693_entries',8),('t2693_child_entries',8),('t2693_c_entries',8),('t2693_c_child_entries',8),('t2693_dispatch_count',8),('t2693_targets',32768)]:bridge+='.global '+sym+'\n'+sym+': .zero '+str(size)+'\n'
(O/'bridge.S').write_text(bridge)
for src,obj in [('adapter.S','adapter.o'),('bridge.S','bridge.o')]:
 run(['/usr/lib/llvm-19/bin/clang','--target=aarch64-linux-gnu','-march=armv8.4-a','-c',O/src,'-o',T/obj]);shutil.copyfile(T/obj,O/obj)
olds={};sources={}
for entry,file,entrypoint,count in [('1c49380','code_451','t2548_guest_entry','t2693_entries'),('771910','code_149','t2686_entry','t2693_child_entries')]:
 old=next(x for x in identity['selected']['thor'] if x.endswith('/'+file+'.o'));olds[file]=old
 source=Path(old).parent/'final.s';source=source if source.exists() else R/'out/t2354-f41/sources'/(file+'.s');raw=source.read_text();k=raw.index('_fn_0x'+entry+':');e=raw.find('\n.globl ',k);original=raw[k:e];assert raw.count(original)==1;body=original
 original=original.replace('_fn_0x'+entry+':','_fn_0x'+entry+'_original:')
 # Local labels stay unique within the unchanged corpus assembly unit.
 prefix='_fn_0x'+entry+':\n'+counter(count)+"""stp x17,x30,[sp,#-16]!
adrp x17,t2693_enabled
ldr w17,[x17,:lo12:t2693_enabled]
cbz w17,1f
ldr x17,[sp]
bl ENTRY
ldr x30,[sp,#8]
add sp,sp,#16
ret
1:
ldp x17,x30,[sp],#16
""".replace('ENTRY',entrypoint)
 new=raw.replace(body,prefix+original)
 sources[file]=new
for mode in ['off','on']:
 d=O/mode;d.mkdir()
 replacements={}
 for file,new in sources.items():
  if file=='code_451':new+='\n.data\n.balign 4\n.global t2693_enabled\nt2693_enabled: .word '+str(int(mode=='on'))+'\n'
  (d/(file+'.s')).write_text(new)
  run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-mcpu=cortex-a78c+crypto','-c',d/(file+'.s'),'-o',T/(file+'.o')]);shutil.copyfile(T/(file+'.o'),d/(file+'.o'));replacements[olds[file]]=str(d/(file+'.o'))
 cmd=[replacements.get(x,x.replace(str(b),str(d))) for x in identity['commands']['thor']]+[str(O/n) for n in ['production.o','adapter.o','bridge.o']];run(cmd)
 loads={x[5:].strip() for x in (d/'thor.map').read_text().splitlines() if x.startswith('LOAD ')}
 for old,new in replacements.items():assert old not in loads and new in loads
 retained={k:v for k,v in identity['selected']['thor'].items() if k not in replacements}
 for path,h in retained.items():assert sha(path)==h and path in loads
 nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(d/'thor.elf')],text=True)
 symbols={x.split()[-1]:int(x.split()[0],16) for x in nm.splitlines() if len(x.split())==3}
 for sym in ['_fn_0x1c49380','_fn_0x771910','t2548_core','c_771910']:assert len([l for l in nm.splitlines() if l.endswith(' '+sym)])==1
 oldsyms={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(b/'thor.elf')],text=True).splitlines() if len(x.split())==3}
 manifest=json.loads((b/'thor-manifest.json').read_text());ordered=sorted((v,k) for k,v in oldsyms.items())
 def relocate(pc):
  v=int(pc,16);a,k=max((a,k) for a,k in ordered if a<=v and k in symbols);return hex(symbols[k]+v-a)
 for row in manifest['application_probes']+manifest['task_probes']:row['host_pc']=relocate(row['host_pc'])
 for key in ['host_pc','success_host_pc']:manifest['ret_probe'][key]=relocate(manifest['ret_probe'][key])
 manifest['binary']=dict(path=str(d/'thor.elf'),sha256=sha(d/'thor.elf'));(d/'thor-manifest.json').write_text(json.dumps(manifest,indent=2))
 (d/'symbols.json').write_text(json.dumps({k:v for k,v in symbols.items() if k in ['g_threads','vo_flips'] or k.startswith('t2693_')}))
 (d/'receipt.json').write_text(json.dumps(dict(mode=mode,retained=retained,replacements=replacements,command=cmd,symbols={k:v for k,v in symbols.items() if k.startswith('t2693_') or k in ['t2548_core','c_771910','_fn_0x1c49380','_fn_0x771910']},production_sha256=sha(O/'production.o'),binary_sha256=sha(d/'thor.elf')),indent=2))
(O/'commands.json').write_text(json.dumps(commands,indent=2));print('COMPOSE_PASS')
