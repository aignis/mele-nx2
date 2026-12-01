#!/usr/bin/env python3
import pathlib,json,hashlib,subprocess,shutil,os,datetime,shlex,sys
R=pathlib.Path('/mnt/v/masseffect/me1-sw2'); P=R/'out/128d-crash-ab-prepared'; F=pathlib.Path('/mnt/v/masseffect/build/t1681-ab'); REPO='/home/icasula/e1-spin-fastpath/src'
BASE='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707'
CONTROL=R/'out/128b-on133-driver-profile-prepared'
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(c,**kw):return subprocess.check_output(c,**kw)
c=read(CONTROL/'receipt.json'); v=read(CONTROL/'verification.json')
assert sha(CONTROL/v['artifacts']['nro']['path'].split('/')[-1])==v['artifacts']['nro']['sha256']
m=run(['git','-C',REPO,'show',BASE+':runtime/switch/Makefile.runtime-lift'])
assert hashlib.sha256(m).hexdigest()=='ad667dc92399669b900fa19e0dad1d97cc53b4047b5cbeef25905ed697fe1c6f'
F.mkdir(exist_ok=True,parents=True)
(F/'Makefile.runtime-lift').write_bytes(m)
rsp=pathlib.Path('/mnt/v/masseffect/build/t128b-on133/corpus.rsp')
corpus=[pathlib.Path(x) for x in shlex.split(rsp.read_text())]
assert len(corpus)==466
for x in corpus:assert sha(x)==c['corpus_hashes'][x.name],x
for k,h in c['effective_archives'].items():assert sha(pathlib.Path(k) if k.startswith('/') else R/k)==h,k
for k,h in c['configs'].items():assert sha(R/k)==h['sha256'],k
runtime=pathlib.Path('/mnt/v/masseffect/build/t128b-on133/build-128b-driver-profile-on133-ME1')
for variant,label,changed in [('A','t351-only',['lift_session.o']),('B','hud-only',['lift_overlay.o'])]:
 out=P/variant;out.mkdir(exist_ok=True,parents=True)
 target='128d-'+variant+'-'+label+'-ME1';tmp=pathlib.Path('/tmp/me1-build/t1684-'+variant)/('build-'+target)
 tmp.mkdir(exist_ok=True,parents=True)
 for n,h in c['runtime'].items():
  assert sha(runtime/n)==h,n
  if n not in changed:shutil.copyfile(runtime/n,tmp/n)
 shutil.copyfile(rsp,F/('corpus-'+variant+'.rsp'))
 (out/'Makefile.runtime-lift').write_bytes(m)
 wrapper='include '+str(F/'Makefile.runtime-lift')+'\nLDFLAGS += -Wl,-Map,'+str(F/(target+'.map'))+'\n.PHONY: run-link\nrun-link:\n\t$(LD) $(LDFLAGS) $(OFILES) $(OVERLAY_LIBPATHS) $(LIBPATHS) $(LIBS) -o $(OUTPUT).elf\n'
 (tmp/'link.mk').write_text(wrapper)
 profiler=R/'out/128b-driver-profile/libguest_profiler_switch.a'
 renderer=R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a'
 cmd=['make','--no-print-directory','-C',str(tmp),'-f','link.mk','GFX=1','GFX_BACKEND=videocore','ME1_NATIVE_2CORE=1','ME1_AUDIO=1','HEAP=1','T73_SIX_CORE=1','NORING=1','STOP=0','FAULT=0','GFX_TARGET='+target,'ROOT='+str(R),'TOPDIR='+str(F),'OUTPUT='+str(F/target),'CORPUS_RSP='+str(F/('corpus-'+variant+'.rsp')),'T1214_PROFILER_LIB='+str(profiler),'VIDEOCORE_LIB='+str(renderer),'SWITCH_SPECS=/opt/devkitpro/libounce/switch.specs','run-link']
 recipe=dict(task='T1684 (composiciones crash A/B)',variant=variant,status='WAITING_VARIANT_OBJECTS',target=target,control=str(CONTROL/'verification.json'),control_nro_sha256=c['NRO']['sha256'],integration_makefile_commit=BASE,integration_remote_observed='31710e967d5bd15e9bf03e89605c57af3f8ee952',integration_remote_differs=True,makefile_sha256=hashlib.sha256(m).hexdigest(),temporary_dir=str(tmp),final_dir=str(F),link_command=cmd,changed_runtime=changed,changed_archive_member='src__video_core__buffer_cache__buffer_cache.cpp.o' if variant=='A' else 'switch_capture.c.o',changed_archive=str(renderer if variant=='A' else profiler),runtime_control=c['runtime'],corpus_control=c['corpus_hashes'],archives_control=c['effective_archives'],configs_control=c['configs'],classification='conservados por hash, sin acreditar',global_provenance_pass=False,visible_self_check_claimed=False,objective='Superar loader 1; sin medicion de rendimiento',ftp=False)
 recipe['check_nro_sha256']=sha(R/'out/source-object-provenance-gate/check_nro.py')
 write(out/'composition-recipe.json',recipe)
 print(variant,'STAGED',len(c['runtime'])-len(changed),'runtime; 466 corpus and all control archives/configs verified',flush=True)
