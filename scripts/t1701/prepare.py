import pathlib,json,hashlib,subprocess,shutil,shlex,os,re,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');P=R/'out/135-cached-upload-prepared';C=R/'out/133-savedata-names-prepared';U=R/'out/cached-upload-on133';F=pathlib.Path('/mnt/v/masseffect/build/t1701');T=pathlib.Path('/tmp/me1-build/t1701/build-135-cached-upload-on133-ME1');REPO='/home/icasula/e1-spin-fastpath/src';BASE='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707';TARGET='135-cached-upload-on133-ME1'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))
def write(p,x):pathlib.Path(p).write_text(json.dumps(x,indent=2)+'\n')
def path(s):return pathlib.Path(s) if s.startswith('/') else R/s
c=read(C/'receipt.json');ui=read(U/'runtime-ui-recipe.json');ov=read(U/'overlay-recipe.json');assert ui['ready'] and ov['ready']
for k in ['NRO','ELF']:assert sha(C/c[k]['name'])==c[k]['sha256']
assert c['composition_commit']=='397a90ed6231fc7f7e61787ab247d828ce6d0403'
assert sha(U/'overlay-recipe.json')==ui['overlay_recipe_sha256'];assert sha(U/'overlay.patch')==ui['overlay_patch_sha256']
for f,h in ov['sha256'].items():assert sha(U/f)==h,f
assert [(o['member'],o['operation']) for o in ui['objects']]==[('runtime_lift.o','replace'),('cached_ui.o','add'),('lift_overlay.o','replace')]
assert sha(path(ui['effective_runtime_base']))==ui['effective_runtime_base_raw_sha256']
T.mkdir(parents=True,exist_ok=True);F.mkdir(parents=True,exist_ok=True)
# Historical input location is read only; selected inherited paths below are task-owned staging.
old=pathlib.Path('/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1')
for n,h in c['runtime'].items():
 assert sha(old/n)==h,n
 shutil.copyfile(old/n,T/n)
for o in ui['objects']:
 assert sha(path(o['path']))==o['sha256'];assert sha(path(o['receipt']))==o['receipt_sha256'];assert sha(path(o['source']))==o['source_sha256'];rec=read(path(o['receipt']));assert rec['object']['sha256']==o['sha256']
 headers=[h for h in rec['headers'] if h['local_path'].endswith('/telemetry-contract.h')];assert len(headers)==1 and headers[0]['sha256_before']==sha(U/'telemetry-contract.h')
 shutil.copyfile(path(o['path']),T/o['member'])
for s,h in c['corpus'].items():assert sha(path(s))==h,s
for s,h in c['effective_archives'].items():assert sha(path(s))==h,s
for s,h in c['configs'].items():assert sha(path(s))==h['sha256'],s
assert len(c['corpus'])==466
assert any('/off/libguest_profiler_switch.a' in s for s in c['effective_archives'])
m=subprocess.check_output(['git','-C',REPO,'show',BASE+':runtime/switch/Makefile.runtime-lift']);(F/'Makefile.runtime-lift').write_bytes(m)
assert hashlib.sha256(m).hexdigest()=='ad667dc92399669b900fa19e0dad1d97cc53b4047b5cbeef25905ed697fe1c6f'
shutil.copyfile(C/'corpus.rsp',F/'corpus.rsp');assert len(shlex.split((F/'corpus.rsp').read_text()))==len(c['corpus']) and set(shlex.split((F/'corpus.rsp').read_text()))==set(c['corpus'])
(T/'link.mk').write_text('include '+str(F/'Makefile.runtime-lift')+'\nOFILES += cached_ui.o\nLDFLAGS += -Wl,-Map,'+str(F/(TARGET+'.map'))+'\n.PHONY: run-link\nrun-link:\n\t$(LD) $(LDFLAGS) $(OFILES) $(OVERLAY_LIBPATHS) $(LIBPATHS) $(LIBS) -o $(OUTPUT).elf\n')
prof='/home/icasula/e2-t1214-profiler/out/t1214/off/libguest_profiler_switch.a';renderer=str(U/'libshadps4_videocore-135.a')
cmd=['make','--no-print-directory','-C',str(T),'-f','link.mk','GFX=1','GFX_BACKEND=videocore','ME1_NATIVE_2CORE=1','ME1_AUDIO=1','HEAP=1','T73_SIX_CORE=1','NORING=1','STOP=0','FAULT=0','GFX_TARGET='+TARGET,'ROOT='+str(R),'TOPDIR='+str(F),'OUTPUT='+str(F/TARGET),'CORPUS_RSP='+str(F/'corpus.rsp'),'T1214_PROFILER_LIB='+prof,'VIDEOCORE_LIB='+str(T/'libshadps4_videocore_sw2.a'),'SWITCH_SPECS=/opt/devkitpro/libounce/switch.specs','run-link']
env=os.environ.copy();env['DEVKITPRO']='/opt/devkitpro';env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
dry=subprocess.check_output(cmd[:1]+['-n']+cmd[1:],env=env,text=True);(P/'link-dry-run.txt').write_text(dry)
line=next(l for l in dry.splitlines() if l.startswith('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++ '));objs=[s for s in shlex.split(line) if s.endswith('.o')];assert set(objs)==set(c['runtime'])|{'cached_ui.o'} and len(objs)==67
assert prof in line and '128b-driver-profile/libguest' not in line
baseline=re.findall(r'^LOAD (.+)$',(C/'133-savedata-names-ME1.map').read_text(),re.M)
write(P/'composition-recipe.json',dict(task='T1701 (composicion cached 135)',target=TARGET,control='out/133-savedata-names-prepared/receipt.json',control_sha256=sha(C/'receipt.json'),integration_makefile_commit=BASE,temporary_dir=str(T),final_dir=str(F),link_command=cmd,expected_load_order=baseline,runtime_control=c['runtime'],corpus_control=c['corpus'],archives_control=c['effective_archives'],configs_control=c['configs'],ui_objects=ui['objects'],renderer_recipe='out/cached-upload-on133/compose-recipe.json',required_renderer_correction='T1698_SCOPE_CORRECTION (staging leido)',profiler=False,profile_owner_delta=False))
write(P/'preflight.json',dict(task='T1701 (composicion cached 135)',status='PREPARED_WAITING_CORRECTED_RENDERER',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base='133 exact',base_hashes='PASS',inherited_runtime=66,selected_runtime=67,corpus=466,archives='PASS',configs='PASS',runtime_ui_hashes='PASS',shared_header_hash='PASS',dry_run_runtime_selection='PASS',profiler='OFF exact 133 archive',composition_ready=False,renderer_ready=read(U/'compose-recipe.json')['ready'],renderer_old_package_rejected=True,compile_receipt_full_gate='PENDING',qemu='PENDING',ftp=False))
print('PREPARED: base 133, runtime/UI hashes, shared ABI header, 466 corpus and clean link selection verified; renderer not consumed',flush=True)
