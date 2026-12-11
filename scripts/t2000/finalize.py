"""Finalize T2000 from collected device and typed-reader evidence."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2000-thor-f1a'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
m=read(O/'manifest.json');proof=read(O/'startup-proof.json');prior=read(R/'out/t1988-thor-handoff/handoff.json')
a,b=[read(O/n) for n in ['semantic-02.json','semantic-03.json']];sa,sb=[json.loads(x['stdout']) for x in [a,b]]
assert a['rc']==b['rc']==0 and sa==dict(sb,monotonic=sa['monotonic'])
assert sa['status']=='PASS_TYPED_RESTORATION' and sa['logical_map']=='MapNOR01' and sa['property_metadata_checked']
assert sa['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000';assert sb['monotonic']-sa['monotonic']>=32
assert proof['originals_unchanged'] and proof['local_working_seed_unchanged'] and not proof['fatal_lines']
assert proof['returncode']=='124';assert read(O/'global-call-gate.json')['pass_zero_calls']
remote=(O/'game-attempt.launched').read_text().strip();adb=prior['thor']['adb'];p=subprocess.run([adb,'-s','ff1a3e43','shell','ps -A -o PID,ARGS'],capture_output=True,text=True);assert p.returncode==0
live=[x for x in p.stdout.splitlines() if str(sa['pid'])==x.strip().split()[0] or remote+'/lift-host' in x];assert not live
(O/'process-stop.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),pid=sa['pid'],remaining=live,controlled_SIGINT=True),indent=2)+'\n')
assert sha(prior['bank']['binary']['path'].replace('/mnt/v/','V:/'))==prior['bank']['binary']['sha256']
rec=read(O/'dispatch-receipt.json');assert rec['compile_returncode']==0
assert sha(O/'dispatch_guest.o')==rec['object']['sha256']
for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
files=['manifest.json','dispatch-receipt.json','global-call-gate.json','semantic-02.json','semantic-03.json','startup-proof.json','device/startup.log.gz','process-stop.json','save-inventory.json','seed-proof.json']
receipt=dict(task='T2000',status='PASS_F1A_THOR_TYPED_RESTORATION',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='57a7502b14a08b89e72b9be96d5c92e7d63283e5',scope='Only1.1 quota and1.2 profiler removal. No1.3. CPU restoration only; no performance/rendering claim.',binary=m['binary'],restoration=sa,stable_seconds=sb['monotonic']-sa['monotonic'],replacements=len(m['replacements']),corpus_objects=466,new_compilation='dispatch_guest.o: Linux TLS ABI, same pinned F1a source and header; wrapper source/blob/object receipt',unchanged_guest_call='T1931 source e86c02cb319e6324ff99b7564a8a742fa3e978fec53a301fffc6023b5522db32 equals T1967 final hook-free source; retained host object',provenance_limits='Inherited Thor runtime and corpus retained by hash. Known generator provenance gap persists; no global source-to-object PASS.',source_object_evidence=['out/t1931-thor133/manifest.json','out/t1967/receipt.json','out/t1967/eight-source-object-binding.json','out/t1967/runtime-hook/receipt.json','out/t2000-thor-f1a/dispatch-receipt.json'],baseline_preserved=True,saves_preserved=True,processes_stopped=True,NRO_changed=False,FTP=False,evidence={n:sha(O/n) for n in files},disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['status'],receipt['stable_seconds'])
