"""Verify E2 Thor handoff hashes and preserve reference configuration."""
from pathlib import Path
import json,hashlib,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2397-thor-fp';C=R/'out/t2382-t2388-fp-candidate'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
d=json.loads((O/'delivery.json').read_text());s=json.loads((O/'substitutions.json').read_text());assert len(d['objects'])==466 and len(s['substitutions'])==93
assert sum(r['reference_preserved'] for r in d['objects'])==373
for r in d['objects']:assert sha(win(r['path']))==r['sha256']
for r in s['retained_inputs']:assert sha(win(r['path']))==r['sha256']
for r in s['substitutions']:
 assert sha(win(r['compile_receipt']))==r['compile_receipt_sha256']
 assert sha(win(r['reference_path']))==r['reference_sha256']
assert sha(O/'corpus.rsp')==d['corpus_rsp_sha256'] and sha(O/'substitutions.json')==d['substitutions_sha256']
assert sha(win(s['reference_manifest']))==s['reference_manifest_sha256']==d['reference_manifest_sha256']
assert d['configuration']==s['reference_configuration']==dict(AF_liveness=True,PF_liveness=True,CF_OF_conservative=True,saved_CFG=True,profiler=False)
assert d['generator_commit']=='158f436541bc1612b6ec14ced57d9d518d8aba42'
assert sha(C/'delivery.json')==d['candidate_manifest_sha256']
assert sha(O/'linux-probe-code_002.o')==d['linux_probe_object_sha256'] and sha(O/'linux-probe.compile.json')==d['linux_probe_receipt_sha256']
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip();tools={}
for p in Path(__file__).parent.glob('*.py'):
 rel=p.relative_to(W).as_posix();blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+rel]);assert blob==p.read_bytes().replace(b'\r\n',b'\n');tools[rel]=hashlib.sha256(blob).hexdigest()
record=dict(task='T2397',status=d['status'],project_base='3cbda6124e2509f380be97ccd27582055f3d6c25',recipe_commit=commit,recipe_blobs_sha256=tools,candidate_project_commit='fa52024867af91ad25bfee8a7b28aeb4b066b8d1',generator_commit=d['generator_commit'],objects=466,reused_candidate=93,reference_preserved=373,compiled_compatibility_probes=1,certified_sites=199,baseline_cross_target_identical_objects=466,reference_inputs_retained=len(s['retained_inputs']),evidence='out/t2397-thor-fp',artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()},pending=d['limits'],space_free_bytes={s:shutil.disk_usage(s+':/').free for s in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/t2397/verification.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(record,indent=2)+'\n');print('PASS verified Thor corpus handoff; reference inputs retained',len(s['retained_inputs']))
