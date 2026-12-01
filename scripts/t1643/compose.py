from pathlib import Path
import subprocess,json,hashlib,shutil,os,time
R=Path('/home/icasula/e1-spin-fastpath/src'); V=Path('/mnt/v/masseffect/me1-sw2'); W=Path('/mnt/v/masseffect/build/t134-telemetry'); O=V/'out/134-savedata-telemetry-prepared'; B=V/'out/133-savedata-names-prepared'; T='134-savedata-telemetry-ME1'
REPO=V
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
def run(cmd,log,cwd=W,env=None):
 with (O/log).open('w') as f:subprocess.run(cmd,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
O.mkdir(exist_ok=True)
c=read(V/'out/134-savedata-telemetry/compose-recipe.json'); assert c['ready']
i=read(B/'identity-effective.json'); assert sha(B/i['NRO']['name'])==c['base']['nro_sha256']; assert sha(B/i['ELF']['name'])==c['base']['elf_sha256']
assert sha(W/'lift_savedata.o')==c['outputs']['object_sha256']
source=W/'source/lift_savedata.c'; source_before=sha(source); assert source_before==c['outputs']['source_sha256']
commit='f9750804d2fb8fdacf91005e015d5fc151d8319b'
gate=W/'check_nro.py'; gate.write_bytes(subprocess.check_output(['git','-C',str(REPO),'show','2abf93667697b20dfa3dc2e0beb76372edf20b38:scripts/check_nro.py']))
files={f'runtime/switch/savedata/{n}':str(W/'source'/n) for n in ('lift_savedata.c','lift_savedata.h','lift_savedata_psf.h')}
manifest=dict(repo=str(REPO),commit=commit,files=files); dump('source-manifest.json',manifest)
run(['python3',str(gate),'--source-manifest',str(O/'source-manifest.json')],'source-gate-before.log')
mc=subprocess.check_output(['git','-C',str(R),'rev-parse','integration/me1'],text=True).strip(); assert mc=='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707'
(W/'Makefile.runtime-lift').write_bytes(subprocess.check_output(['git','-C',str(R),'show',mc+':runtime/switch/Makefile.runtime-lift']))
BUILD=W/('build-'+T); BUILD.mkdir(exist_ok=True)
OLD=Path('/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1')
for n,h in i['runtime'].items():
 p=W/'lift_savedata.o' if n=='lift_savedata.o' else OLD/n
 assert sha(p)==(c['outputs']['object_sha256'] if n=='lift_savedata.o' else h),str(p)
 shutil.copy2(p,BUILD/n)
for group in ('corpus','effective_archives'):
 for p,h in i[group].items():assert sha(p)==h,p
shutil.copy2(B/'corpus.rsp',W/'corpus.rsp')
shutil.copy2(OLD.parent/'133-savedata-names-ME1.nacp',W/(T+'.nacp'))
link=read(B/'link-command.json'); cmd=[x.replace('133-savedata-names-ME1',T) for x in link['command']]
cmd=[('SWITCH_CORPUS_RSP='+str(W/'corpus.rsp')) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
support=W/'support'
for rel in ('scripts/t22_check_two_core_corpus.py','scripts/patch_replay_libgcc.py','docs/reports/t22-switch-two-core/corpus.json'):
 p=support/rel; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(subprocess.check_output(['git','-C',str(R),'show',mc+':'+rel]))
cmd+=['ROOT='+str(support),'CORPUS_RSP='+str(W/'corpus.rsp'),'NM=true']
env=os.environ.copy();env.update(link['env']); env['TMPDIR']=str(W/'tmp');(W/'tmp').mkdir(exist_ok=True)
assert not (W/(T+'.elf')).exists() and not (W/(T+'.nro')).exists(),'clean link required'
# Dry run is mandatory: refuse every compilation and every output outside W.
run(cmd+['-n'],'link-dry-run.log',env=env)
dry=(O/'link-dry-run.log').read_text(); assert ' -c ' not in dry,'compilation forbidden'
dump('link-command.json',dict(command=cmd,env=link['env'],cwd=str(W)))
start=time.time();run(cmd,'run-link.log',env=env); elapsed=time.time()-start
assert sha(source)==source_before
for n,h in i['runtime'].items():assert sha(BUILD/n)==(c['outputs']['object_sha256'] if n=='lift_savedata.o' else h)
elf=BUILD/(T+'-nx2.elf'); nro=W/(T+'.nro')
run(['python3',str(gate),str(nro),str(elf),'--source-manifest',str(O/'source-manifest.json')],'check_nro.log')
run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(W/'reconverted.nro'),'--nacp='+str(W/(T+'.nacp'))],'reconvert.log'); assert sha(W/'reconverted.nro')==sha(nro)
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(elf)],text=True)
sink=[l for l in nm.splitlines() if l.endswith(' T lift_session_log_line')];assert len(sink)==1
for p in (nro,elf,W/(T+'.elf'),BUILD/(T+'.map')):shutil.copy2(p,O/p.name)
v=dict(task='T1643 (enlace de telemetria)',status='LINK_CHECK_NRO_SOURCE_GATE_PASS_REVIEW_ISA_PENDING',composition_commit=commit,integration_makefile_commit=mc,base_commit=i['composition_commit'],base_nro_sha256=c['base']['nro_sha256'],objects_recompiled=0,changed_runtime={'lift_savedata.o':sha(BUILD/'lift_savedata.o')},unchanged_runtime_objects=65,corpus=i['corpus'],effective_archives=i['effective_archives'],configs=i['configs'],runtime={n:sha(BUILD/n) for n in i['runtime']},source_manifest=manifest,source_sha256=source_before,source_unchanged_after_link=True,strong_sink=sink[0],elf_to_nro_exact=True,link_seconds=elapsed,stat_and_at_preserved=c['delta_verification'],review='PENDING',ISA='PENDING',FTP=False)
for k,p in [('NRO',nro),('ELF',elf)]:v[k]=dict(path=str(O/p.name),sha256=sha(p),bytes=p.stat().st_size)
v['build_id']=nro.read_bytes()[0x40:0x60].hex()
dump('verification.json',v);dump('identity-effective.json',v);print('PASS',v['NRO'],flush=True)
