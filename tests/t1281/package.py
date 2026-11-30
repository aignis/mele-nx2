from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];T=R/'tests/t1281';O=R/'out/t1281';B=Path('/home/icasula/e2-t1214-profiler');C=Path('/home/icasula/e2-t1257-profiler107');D=Path('/mnt/v/masseffect/me1-sw2/out/t1281');D.mkdir(parents=True,exist_ok=True)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=Path('/mnt/v/masseffect/me1-sw2/out/t1257-compose107/107-profiler-fixed-ME1.nro')
assert h(ref)=='c1192e5b442b01d30be99cd8b8eb6058f7b248cb4ddf2426b1dcf8d5e7018ba1'
assert json.loads((O/'verification.json').read_text())['status']=='PASS'
originals=[B/'runtime/switch/profiler'/n for n in ['profiler.c','profiler.h','capture.c','capture.h','switch_capture.c','bridge.S']]+[B/'out/t1214/overlay'/n for n in ['runtime_lift.c','guest_context.c']]
recipe=dict(task='T1281 (transferencia profiler UI guest)',target='110',branch='e1/t1281-transfer',commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),producer=str(R),integration='integration/me1',reference_nro=str(ref),reference_nro_sha256=h(ref),reference_107_commit='5926840bc0ac061e9d8734e17b3bb9a4ab28cae3',configuration=dict(enabled=True,delay_from_bind_seconds=210,duration_seconds=45,hz=100,depth=512,records=8192,fibers=64),object_delta={'runtime_lift.o':dict(reference_sha256=h(C/'runtime/switch/build-107-profiler-fixed-ME1/runtime_lift.o'),candidate_sha256=h(O/'runtime_lift.o'))},archive=dict(reference=str(C/'out/t1257/libguest_profiler_switch.a'),reference_sha256=h(C/'out/t1257/libguest_profiler_switch.a'),candidate='libguest_profiler_switch.a',candidate_sha256=h(O/'libguest_profiler_switch.a'),changed_members=['profiler.c.o','switch_capture.c.o'],unchanged_members=['bridge.S.o','capture.c.o']),original_sources={str(p):h(p) for p in originals},instructions=['Compose exclusively from integration/me1 using the effective 107 payload. Replace runtime_lift.o and the profiler archive only; preserve all other objects, archives and instrumented corpus. No CPU metrics objects from 108/109.','Use commands.json and effective107 sources for reproduction. The ABI return type of pf_activate changes to int; callers in preserved objects ignore the return register and remain compatible.','Verify reference runtime object hash, archive and members before substitution; clean final link, check_nro and receipt of effective payload. Review NRO 110 before physical testing. No FTP by E1.'],validation=json.loads((O/'verification.json').read_text()),pending=['E2 NRO 110 composition from integration/me1','Independent review of complete NRO','Horizon physical validation'])
(O/'e2-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
for p in O.rglob('*'):
 if p.is_file():
  dst=D/p.relative_to(O);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dst)
for src,sub in [(T,D/'tests'),(R/'runtime/switch/profiler',D/'source')]:shutil.copytree(src,sub,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
files={str(p.relative_to(D)):h(p) for p in D.rglob('*') if p.is_file() and p.name!='receipt.json'}
(D/'receipt.json').write_text(json.dumps(dict(commit=recipe['commit'],files=files),indent=2)+'\n')
assert all(h(D/n)==v for n,v in files.items());print('PASS packaged and verified',len(files),'files at',D)
