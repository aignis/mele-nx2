from pathlib import Path
import subprocess,json,hashlib,shutil,os,shlex
R=Path(__file__).resolve().parents[1];B=Path('/home/icasula/e2-t1008-nro84');P=Path('/mnt/v/masseffect/me1-sw2/out/t1190/68e615f4');O=R/'out/t1190-compose';O.mkdir(parents=True,exist_ok=True)
N='103-cpp-function-ME1';OLD='84-object-wakes-ME1';D=R/'runtime/switch'/('build-'+N);D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n,cwd=R,env=None):
 with (O/n).open('w') as f:subprocess.run([str(x) for x in c],cwd=cwd,env=env,stdout=f,stderr=f,check=True)
j=json.loads((P/'receipt.json').read_text());ov=json.loads((P/'overlay/overlay.json').read_text())
for n,v in j['artifacts'].items():assert sha(P/n)==v['sha256'],n
for n,v in ov['files'].items():assert sha(R/n)==v['after_sha256'],n
assert sha(B/'dist/84-object-wakes-ME1.nro')==j['reference_nro_sha256']
for p in (B/'runtime/switch'/('build-'+OLD)).iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro','.nacp']:shutil.copyfile(p,D/p.name)
before={p.name:sha(p) for p in D.glob('*.o')};assert before==json.loads((B/'out/t1008/objects.json').read_text())['candidate']
(D/'runtime_lift.o').unlink()
for n in ['lift-gen','pd3-gen','codex-imports']:
 p=R/'out'/n
 if not p.exists():p.symlink_to(B/'out'/n,target_is_directory=True)
# prepare_rsp resolves the corpus manifest relative to its source tree.
helper=R/'tests/t1190/prepare_rsp.py';helper.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P/'sources/tests/t1190/prepare_rsp.py',helper)
manifest=R/'docs/reports/t22-switch-two-core/corpus.json';manifest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P/'sources/docs/reports/t22-switch-two-core/corpus.json',manifest)
prior=json.loads((B/'out/t1008/link-command.json').read_text());original=Path(next(x.split('=',1)[1] for x in prior['command'] if x.startswith('SWITCH_CORPUS_RSP=')));rsp=O/'corpus.rsp'
run(['python3',helper,'--package',P,'--input',original,'--output',rsp],'prepare-rsp.log')
a=shlex.split(original.read_text());b=shlex.split(rsp.read_text());assert len(a)==len(b)==466
assert [i for i in range(466) if a[i]!=b[i]]==[i for i,x in enumerate(a) if Path(x).name=='code_125.o']
(O/'corpus-payload.json').write_text(json.dumps([dict(original=x,effective=y,original_sha256=sha(x),sha256=sha(y)) for x,y in zip(a,b)],indent=2))
cmd=[x.replace(OLD,N).replace(' -o runtime_lift.o','') for x in prior['command']];cmd=[('SWITCH_CORPUS_RSP='+str(rsp)) if x.startswith('SWITCH_CORPUS_RSP=') else x for x in cmd]
cmd+=['T1190_CORPUS_RECEIPT='+str(rsp.with_suffix('.receipt.json')),'T1190_CPP_LIB='+str(P/'switch/libt1190_cpp.a')]
env=os.environ|prior['env'];(O/'link-command.json').write_text(json.dumps(dict(command=cmd,env=prior['env']),indent=2))
run(cmd,'run-link.log',R/'runtime/switch',env)
after={p.name:sha(p) for p in D.glob('*.o')};assert before.keys()==after.keys();assert [n for n in before if before[n]!=after[n]]==['runtime_lift.o']
(O/'objects.json').write_text(json.dumps(dict(base84=before,candidate=after,changed=['runtime_lift.o']),indent=2))
run(['python3','scripts/check_nro.py',R/'dist'/(N+'.nro'),D/(N+'-nx2.elf')],'check_nro.log')
run(['python3','scripts/e2_audit_09_isa.py',D/(N+'-nx2.elf'),O/'isa.json'],'isa.log')
print('LINK CHECK ISA PASS',flush=True)
