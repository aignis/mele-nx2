from pathlib import Path
import subprocess,json,hashlib,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-model';P=R/'out/night-20261201/I02-quota-native';v=json.loads((P/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path'];ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);b,ss,sy,ph=ns['read'](elf)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(elf)==v['artifacts']['elf_final']['sha256']
selected=json.loads((P/'frozen-inputs.json').read_text());paths=[x['path'] for x in selected];names=['recomp_indirect_cache','recomp_indirect_packed_cache','recomp_dispatch_rows','recomp_dispatch_index','recomp_lookup_guest','_start']
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-A']+paths
r=subprocess.run(cmd,capture_output=True,text=True);hits=[x for x in r.stdout.splitlines() if x.split() and x.split()[-1] in names];(O/'access-symbol-references.txt').write_text('\n'.join(hits)+'\n');print('REFERENCES',len(hits));print('\n'.join(hits)[:3500])
for n in ['_start','__nx_dynamic','__libnx_init','main','runtime_thread','threadStart','me1_threads_init','me1_thread_create','recomp_lookup_guest','_recomp_indirect_call','_recomp_indirect_jump']:
 if n not in sy:print('MISSING',n);continue
 x=sy[n];start=x[3];size=x[4];cmd=['/usr/bin/llvm-objdump-19','-d','--start-address='+str(start),'--stop-address='+str(start+min(size or 512,16384)),str(elf)];r=subprocess.run(cmd,capture_output=True,text=True);(O/('access-'+n+'.dis')).write_text(r.stdout+r.stderr);print(n,hex(start),size)
mp=(R/v['artifacts']['map']['path']).read_text().splitlines();contexts={}
for n in names+['__nx_dynamic','__libnx_init','threadStart','me1_thread_create']:
 ids=[i for i,l in enumerate(mp) if l.strip().endswith(' '+n)];contexts[n]=['\n'.join(mp[max(0,i-3):i+1]) for i in ids]
(O/'access-map-providers.json').write_text(json.dumps(contexts,indent=2))
