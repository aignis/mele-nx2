"""Read-only audit of existing T3441 originals; never launches a benchmark."""
import argparse,gzip,hashlib,importlib.util,json,re,statistics as st
from pathlib import Path

def audit(root):
 r=root/'out/t3441';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 load=lambda p:json.loads(p.read_text())
 c=load(r/'composition.json');assert c['parent_sha256']==c['parent_relinked_sha256']=='7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c'
 assert sha(r/'thor.elf')==c['binary']['sha256'];assert sha(r/'lift_threads.o')==c['object_sha256']
 spec=importlib.util.spec_from_file_location('t3441_reader',r/'pair-0-off/analyze.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 reader_hash=sha(r/'pair-0-off/analyze.py');rows=[];hashes={};identities=set();envs=[];seed_sets=[];scenes=[];clock_counts=[]
 for i in range(16):
  mode='on'if i%2 else 'off';d=r/f'pair-{i}-{mode}';result=load(d/'result.json');proof=load(d/'startup-proof.json');seed=load(d/'seed-proof.json')
  assert result['failure']is None and result['status']=='PASS_AF_THOR2_MEASURED'
  assert result['binary']['sha256']==proof['binary_sha256']==c['binary']['sha256']
  assert proof['stop_reason']=='semantic_stability_complete'and proof['returncode']=='124'
  assert not proof['fatal_lines']and proof['originals_unchanged']and proof['local_working_seed_unchanged']and proof['neutral_release_observed']
  assert (d/'device/runner.complete').exists()
  assert sha(d/'device/startup.log.gz')==proof['startup_log_gz_sha256']
  assert (d/'device/startup.log.gz').stat().st_size==proof['remote_gzip_bytes']
  fatal=[l for l in gzip.decompress((d/'device/startup.log.gz').read_bytes()).decode(errors='replace').splitlines()if any(k in l for k in ['HOST_BLOCK_FAULT','HOST_INDIRECT_UNMAPPED','T1935_FATAL'])]
  assert not fatal,(i,fatal[:3])
  assert sha(d/'analyze.py')==reader_hash
  env=dict(proof['environment']);assert env.pop('ME1_NATIVE_THREADS')=='1';assert re.findall(r'ME1_NATIVE_SEMA_BY_ID=([01])', (d/'run.sh').read_text())==[str(i%2)];env.pop('ME1_NATIVE_SEMA_BY_ID',None);env.pop('ME1_T1943_RUN_ROOT');envs.append(env)
  assert seed['source_inventory_sha256']==sha(d/'save-inventory.json')==proof['source_inventory_sha256']
  seed_sets.append({k.removeprefix(proof['remote']):v for k,v in seed['verified_files'].items()})
  identities.add(proof['remote'])
  records=[json.loads(l)for l in (d/'snapshots.jsonl').read_text().splitlines()];by={x['label']:x for x in records};assert len(by)==len(records)==4
  assert by['stabilization-end']['host_monotonic']-by['stabilization-start']['host_monotonic']>=30
  a,b=by['window-1-start'],by['window-1-end'];row=reader.delta(a,b)
  for x in records:
   assert x['variant']['native_sema_by_id']==i%2 and x['variant']['native_enabled']==1
   assert x['witness']['status']=='PASS_TYPED_RESTORATION'
   scenes.append({k:x['witness'][k]for k in ['base_package','logical_map','transform_hex']})
  v0,v1=a['variant'],b['variant'];delta={k:v1[k]-v0[k]for k in ['native_sema_id_waits','native_sema_id_wakes']}
  assert all(n>0 if i%2 else n==0 for n in delta.values())
  assert (d/'run.stderr').stat().st_size==0
  clocks=[json.loads(l)for l in (d/'clocks.jsonl').read_text().splitlines()];assert clocks;clock_counts.append(len(clocks))
  rows.append(dict(run=i,mode=mode,seconds=row['seconds'],publications=row['flips'],main_ms_publication=row['cpu_ms_frame']['main'],publication_interval_ms=1000/row['submitflip_s'],native_branch_delta=delta,observer_seconds=row['boundary_observer_seconds']))
  hashes.update({str(p.relative_to(root)):sha(p)for p in d.rglob('*')if p.is_file()})
 assert len(identities)==16 and all(e==envs[0]for e in envs)and all(s==seed_sets[0]for s in seed_sets)and all(s==scenes[0]for s in scenes)
 prior=load(r/'windows.json');assert len(prior)==16
 for a,b in zip(rows,prior):assert abs(a['main_ms_publication']-b['cpu_ms_frame']['main'])<1e-10
 def stats(v):return dict(mean=st.mean(v),median=st.median(v),sd=st.stdev(v),min=min(v),max=max(v))
 pairs=[]
 for a,b in zip(rows[::2],rows[1::2]):pairs.append(dict(pair=a['run']//2,off_ms=a['main_ms_publication'],on_ms=b['main_ms_publication'],delta_ms=b['main_ms_publication']-a['main_ms_publication'],delta_percent=100*(b['main_ms_publication']/a['main_ms_publication']-1)))
 report=dict(status='PASS_INTEGRITY_8_PAIRS_NO_CONSISTENT_CPU_GAIN',parent_sha256=c['parent_sha256'],derived_sha256=c['binary']['sha256'],comparison='Same ELF derived from F4/T2592 with one object replaced; selector OFF versus ON, both native. Historical parent itself is not a new measured arm.',runs=rows,pairs=pairs,main_off_ms_publication=stats([x['off_ms']for x in pairs]),main_on_ms_publication=stats([x['on_ms']for x in pairs]),paired_delta_ms=stats([x['delta_ms']for x in pairs]),paired_delta_percent=stats([x['delta_percent']for x in pairs]),improved_pairs=sum(x['delta_ms']<0 for x in pairs),scene=scenes[0],clocks_records_per_run=clock_counts,run_errors=[],controlled_stop='All 16 returncode=124, stop_reason=semantic_stability_complete; bounded stop after measurement, not crash or natural game completion.',limits=['startup-proof.environment omits the injected selector; actual run.sh and all runtime snapshots verify it.','Typed restoration/map/24-byte transform only; no physical visual validation or new-frame accreditation.','Unpaired aggregate means and publication rates do not establish semaphore CPU gain.','Clock/thermal samples retained; equality of clocks/thermal conditions is not established by this audit.','Session 36101 unavailable and no local runner observed at collection; current remote liveness unverified because ADB device absent.'],artifacts_sha256=hashes)
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('V:/masseffect/me1-sw2'));a=p.parse_args();report=audit(a.root);out=a.root/'out/t3459';out.mkdir(exist_ok=True);(out/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items()if k in ['status','paired_delta_ms','paired_delta_percent','improved_pairs','scene']},indent=2))
