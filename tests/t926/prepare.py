"""Prepare exact72/passive versus isolated indexed-HLE candidate; never runs QEMU."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import space
out=ROOT/'out/t926';out.mkdir(exist_ok=False);before=space()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(rev,path):return subprocess.check_output(['git','show',rev+':'+path],cwd=ROOT)
def run(cmd,name,cwd=None):
 with (out/(name+'.log')).open('w') as log:subprocess.run(list(map(str,cmd)),cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True)
base=ROOT/'out/t899/integration-03/build';control=json.loads((ROOT/'out/t921/build.json').read_text());assert control['t84_mode']=='passive'
assert sha(control['binary'])==control['binary_sha256']
for obj in control['objects']:assert sha(obj['path'])==obj['sha256'],obj['path']
project=out/'project';shutil.copytree(control['project'],project)
changed=['runtime/bare/hle_call.h','runtime/bare/libc_shims.c','runtime/switch/source/lift_dispatch.c'];sources=[]
for rel in changed:
 path=project/rel;assert path.read_bytes()==git('9634bfc4^',rel),rel
 old=sha(path);path.write_bytes(git('9634bfc4',rel));sources.append(dict(path=rel,control_sha256=old,candidate_sha256=sha(path)))
# No T917 diagnostic source/flags in either ELF: use the T921 frozen snapshot.
build=out/'build';shutil.copytree(base/'build',build)
commands=json.loads((base/'commands.json').read_text());old=next(x['command'] for x in commands if x['name']=='host-build')
targets=[str(build/(x+'.o')) for x in ['lift_dispatch','sw_libc_shims']]
cmd=[x.replace('BUILD='+str(base/'build'),'BUILD='+str(build)) for x in old if x!='bench-objects']+targets
assert not any('LIFT_HLE_COUNTS' in x for x in cmd);run(cmd,'objects',project/'runtime/host')
replace={str(base/'build'/Path(x).name):x for x in targets}
replace.update({str(base/'perturb.o'):str(ROOT/'out/t921/perturb.o'),str(base/'lift-host-t344'):str(out/'candidate-72')})
link=next(x['command'] for x in commands if x['name']=='seeded-link');cmd=[replace.get(x,'-Wl,-Map='+str(out/'link.map') if x.startswith('-Wl,-Map=') else x) for x in link];run(cmd,'link')
candidate=json.loads(json.dumps(control));candidate.update(binary=str(out/'candidate-72'),binary_sha256=sha(out/'candidate-72'),project=str(project),candidate_commit='9634bfc4ad86d02c99e368e7d6442e75c8aba183')
deltas=[]
for row,old in zip(candidate['objects'],control['objects']):
 path=replace.get(row['path'],row['path']);row.update(path=path,sha256=sha(path))
 if row['sha256']!=old['sha256']:deltas.append(dict(name=Path(path).name,control=old,candidate=dict(row)))
assert sorted(x['name'] for x in deltas)==['lift_dispatch.o','sw_libc_shims.o']
# Prove entire source snapshot differs only in the three candidate files.
oldroot=Path(control['project']);oldfiles={str(x.relative_to(oldroot)):sha(x) for x in oldroot.rglob('*') if x.is_file()};newfiles={str(x.relative_to(project)):sha(x) for x in project.rglob('*') if x.is_file()}
assert sorted(k for k in oldfiles.keys()|newfiles.keys() if oldfiles.get(k)!=newfiles.get(k))==sorted(changed)
for label,b in [('control',control),('candidate',candidate)]:
 names=subprocess.check_output(['aarch64-linux-gnu-nm',b['binary']],text=True)
 assert not any(n in names for n in ['lift_hle_counts_begin','t923_boundary','t907_','t911_'])
 assert (' hle_dispatch_indexed' in names)==(label=='candidate')
 b['runtime_sources']=[dict(path=str(x),sha256=sha(x)) for x in sorted(Path(b['project']).rglob('*')) if x.is_file()]
 b['t923_hle_counts']=0
 (out/(label+'.json')).write_text(json.dumps(b,indent=2))
template=json.loads((ROOT/'out/t923/off/1/command.json').read_text())
for label,b in [('control',control),('candidate',candidate)]:
 cmd=[b['binary'] if x==template[-1] else x for x in template]
 assert 'T84_MODE=passive' in cmd and 'T923_HLE_COUNTS=0' in cmd and 'ME1_FAST_HLE=1' in cmd
 assert not any('ME1_SAMPLE_MS=' in x or x=='-g' for x in cmd)
 (out/(label+'-command.json')).write_text(json.dumps(cmd,indent=2))
qemu=Path(shutil.which('qemu-aarch64-static')).resolve()
identity=dict(control_binary_sha256=control['binary_sha256'],candidate_binary_sha256=candidate['binary_sha256'],image_sha256=sha(control['image']),qemu_sha256=sha(qemu),source_deltas=sources,object_deltas=deltas,unchanged_objects=len(control['objects'])-2,control_manifest_sha256=sha(out/'control.json'),candidate_manifest_sha256=sha(out/'candidate.json'),hle_diagnostic=False,sampler=False,fast_hle=1,fast_tier2=0,seed=101,affinity=[0,1],t84_mode='passive',space_before=before,space_after=space())
(out/'identity.json').write_text(json.dumps(identity,indent=2))
protocol=json.loads((ROOT/'tests/t913/protocol-t912.json').read_text());protocol.update(id='T926',purpose='Exact72 passive versus isolated indexed HLE9634bfc4; no gain attributed to harness mode.',reference='control.json / candidate.json frozen by identity.json',pairs=['AB','BA']*4,run_order=list('ABBA'*4),new_processes=16,confidence=dict(n=8,transform='log',student_t_critical=2.364624251,formula='exp(mean(log(B/A)) +/- 2.364624251*sample_sd(log(B/A))/sqrt(8))'),acceptance=dict(upper_ci95_ratio_max=0.50,semantic_equivalence_required=True,all_eight_pairs_required=True),execution_authorized=False,pending='Investigator verdict and exclusive window release',identity_sha256=sha(out/'identity.json'))
protocol['config']['T84_MODE']='passive';protocol['config']['HLE_diagnostic']=False
protocol['constraints']=[x for x in protocol['constraints'] if 'T914' not in x]+['Do not run before investigator verdict and exclusive release','No unit test repetition of E1','No NRO/FTP']
protocol['strict_MISMATCH']='Reject semantic equivalence and CPU gain claim; retain all evidence without replacement or signature normalization.'
(out/'protocol.json').write_text(json.dumps(protocol,indent=2))
(out/'frozen.json').write_text(json.dumps(dict(protocol_sha256=sha(out/'protocol.json'),identity_sha256=sha(out/'identity.json')),indent=2))
print(json.dumps(dict(status='PREPARED_NOT_EXECUTED',control=control['binary_sha256'],candidate=candidate['binary_sha256'],changed_objects=[x['name'] for x in deltas],protocol_sha256=sha(out/'protocol.json'))))
