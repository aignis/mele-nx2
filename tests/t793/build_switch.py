#!/usr/bin/env python3
"""Build only isolated runtime objects over72, never the permanent corpus/NRO."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
r=Path(__file__).resolve().parents[2];out=r/'out/t793/switch';out.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-t72-all-in-one')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs={}
for rel in ['out/lift-gen/dispatch_gen.c','out/codex-imports/final/import_map.h']:
 src=base/rel;dst=r/rel;dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():assert sha(dst)==sha(src)
 else:shutil.copyfile(src,dst)
 inputs[str(src)]=sha(src)
# CPU dispatch table entries stay byte-for-byte identical; adapt only function code.
source=(r/'out/lift-gen/dispatch_gen.c').read_text()
x=subprocess.run([sys.executable,str(r/'scripts/patch_dispatch_counter.py')],input=source,capture_output=True,text=True,check=True)
extract=lambda s:s[s.index('const dispatch_row recomp_dispatch_rows[]'):s.index('const size_t recomp_dispatch_count')]
assert extract(source)==extract(x.stdout)
(out/'table-preservation.json').write_text(json.dumps({'sha256':hashlib.sha256(extract(source).encode()).hexdigest(),'entries_unchanged':True,'inputs':inputs},indent=2))
env=dict(os.environ,DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64');env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
results=[]
jobs=[('common',['lift_session.o','lift_threads.o'],''),('control',['bare_dispatch_guest.o','dispatch_gen.o'],''),('candidate',['bare_dispatch_guest.o','dispatch_gen.o'],'-DLIFT_INDIRECT_ROW_CACHE')]
for name,targets,flags in jobs:
 if '--only-common' in sys.argv and name!='common':continue
 b=out/name/'build-runtime-lift-gfx';b.mkdir(parents=True,exist_ok=True)
 cmd=['make','-B','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'BARE_ROOT='+str(r),'VPATH='+':'.join(map(str,[r/'runtime/switch/source',r/'runtime/bare',r/'out/lift-gen'])),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_AUDIO=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','NORING=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','INDIRECT_CACHE_FLAGS='+flags,*targets]
 (out/(name+'-command.json')).write_text(json.dumps(cmd,indent=2))
 with (out/(name+'.log')).open('w') as log:p=subprocess.run(cmd,env=env,stdout=log,stderr=log)
 assert p.returncode==0,(name,out/(name+'.log'))
 for target in targets:results.append({'variant':name,'object':str(b/target),'sha256':sha(b/target),'depfile_exists':(b/target.replace('.o','.d')).exists()})
 print('SWITCH_OBJECTS_PASS',name,flush=True)
# Separate cache symbols + alias force mismatched candidate/control objects to fail link.
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
for name,size,symbol in [('control','0000000000020000','recomp_indirect_cache'),('candidate','0000000000008000','recomp_indirect_row_cache')]:
 b=out/name/'build-runtime-lift-gfx';text=subprocess.check_output([nm,'-S',str(b/'bare_dispatch_guest.o')],text=True)
 assert any(size in line and line.endswith(symbol) for line in text.splitlines()),text
 lookup=subprocess.check_output([nm,str(b/'dispatch_gen.o')],text=True)
 assert ('recomp_lookup_guest_row' in lookup)==(name=='candidate')
for f,digest in inputs.items():assert sha(Path(f))==digest
manifest=out/'objects.json'
if '--only-common' in sys.argv and manifest.exists():results=[x for x in json.loads(manifest.read_text())['objects'] if x['variant']!='common']+results
(out/'objects.json').write_text(json.dumps({'base':'885e9288','objects':results,'inputs_unchanged':True,'corpus_modified':False,'NRO_generated':False,'integration':'Link common objects plus exactly one dispatch pair. Candidate selected with INDIRECT_CACHE_FLAGS=-DLIFT_INDIRECT_ROW_CACHE; control keeps that variable empty. Both have identical hit/slow accounting.'},indent=2)+'\n')
