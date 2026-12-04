"""Interpret four T2797 local results; no console access or new performance gates."""
import hashlib, importlib.util, json, re, sys
from pathlib import Path
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path.cwd()
output=root/'out/t2992';output.mkdir(exist_ok=True)
load=lambda p:json.loads((root/p).read_text())
receipt=load('out/t2797/collection-receipt.json');corr=load('out/t2797/correspondence.json')
source=Path(__file__).resolve().parents[1]/'t2677/extract.py'
spec=importlib.util.spec_from_file_location('extract',source);extract=importlib.util.module_from_spec(spec);spec.loader.exec_module(extract)
results={};proof=[]
def evidence(path,lines):
 p=root/path
 f=next(f for f in receipt['files'] if Path(f['local']).resolve()==p.resolve())
 assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
 e={'file':str(p.relative_to(root)).replace('\\','/'),'lines':lines,'sha256':f['sha256'],'bytes':f['bytes']};proof.append(e);return e
for name in ['F4-V1-T2592-ME1.nro','T2766-calibration-visible.nro']:
 info=corr['nro_run_map']['/switch/'+name];assert len(info['runs'])==1
 local='out/t2797/console'+info['runs'][0];path=root/local
 assert f"build={info['build']} run={Path(info['runs'][0]).name}" in (path/'session.partial').read_text().splitlines()[0]
 results[name]={'identity':info,'local':local,'identity_evidence':evidence(local+'/session.partial',[1])}
control=results['F4-V1-T2592-ME1.nro'];windows=extract.analyze({'run_dir':str(root/control['local']),'diagnostic':'off'})
(output/'control-windows.json').write_text(json.dumps(windows,indent=2)+'\n')
assert windows['eligible']
control.update({'result':'TELEMETRY_WINDOWS_PASS_SINGLE_RUN','windows':'out/t2992/control-windows.json','main_ms_frame':windows['metrics']['main']['weighted_ms_frame'],'cp_ms_frame':windows['metrics']['cp']['weighted_ms_frame'],'coverage_s':[w['seconds'] for w in windows['windows']],'frames':[w['frames'] for w in windows['windows']],'limits':['No candidate comparison or gain claim.','No common geometric point signature; no scene-equivalence claim.','Original profile is logged with targets_unverified=1; actual dimensions not accredited.','cpu_main_ms/cpu_cp_ms are interval CPU time divided by frame increments; game_ms/cp_ms cumulative fields are not substituted.'],'evidence':[evidence(control['local']+'/overlay.log',[1,2,5,27]),evidence(control['local']+'/t8-telemetry.log',[i+1 for i,l in enumerate((root/control['local']/'t8-telemetry.log').read_text().splitlines()) if 'SAMPLER seq=' in l])]})
cal=results['T2766-calibration-visible.nro'];rows=[json.loads(l) for l in (root/cal['local']/'calibration.jsonl').read_text().splitlines()];head,origin,pair,marker=rows[:4];point=rows[-1];events=rows[4:-1]
assert len(events)==10 and [e['seq'] for e in events]==list(range(10))
assert head['source_image_match']==1 and head['autobench_conflict']==0 and head['prior_inputs']==0 and marker['input_complete']==1 and marker['dropped']==0 and marker['memory_anchors_match']==1 and pair['clock_pair_valid']==1 and origin['clock_errors']==0
assert point['typed_identity_valid']==1 and point['point_found']==0 and point['pawn']==0 and point['point_signature_sha256']=='' and point['scene_ready'] is None
cal.update({'result':'INCOMPLETE_GEOMETRIC_POINT_INPUT_CAPTURE_VALID','usable':'Ten input events and valid before-input clock origin; typed World/Engine/controller identity only.','reason':'read_budget_exhausted at 16384 reads; point_found=0, pawn=0, transform/signature empty. Logical map is from typed save, not loaded-map proof. JSONL is complete as written; not evidence of a truncated transfer or input loss.','not_usable':['Autonomous same-point replay/scene validation','Performance comparison; mode CALIBRATION_NOT_MEASUREMENT'],'evidence':evidence(cal['local']+'/calibration.jsonl',[1,2,3,4,5,14,15])})
for name,folder in [('T2745-t2715.nro','drv0'),('T2745-t2731.nro','gpu-timestamp')]:
 files=corr['probe_runs'][name];path=next(p for p in files if '/'+folder+'/' in p);local='out/t2797/console'+path;lines=(root/local).read_text().splitlines();assert 'PASS' in lines[-1]
 result={'result':'BOUNDED_FUNCTIONAL_PASS','remote_logs':files,'local_log':local,'evidence':evidence(local,([2,8,13,20,21,23,24] if folder=='drv0' else [14,25,28,36,39,47,50,52,53])),'identity_limit':'Standalone logs identify probe label and startup stage chain, not a full embedded NRO SHA. Association uses approved delivery SHA, recovered filename, exact active opt-in and unique collected startup/run logs; no wall-clock attribution from FTP dates.'}
 if folder=='drv0':result.update({'usable':'1 MiB host import/bind/map, GPU copy/fence/invalidate and byte-for-byte readback; sampled ranges avoid reserved hole.','not_proven':'Global allocator VA reservation, complete 3.5 GiB arena and game compatibility.'})
 else:
  pubs=[dict(re.findall(r'(\w+)=([^ ]+)',l)) for l in lines if 'T2731 PUBLISH' in l];assert len(pubs)==3 and all(p['completed']=='1' and p['delta']==p['delayed_delta'] and p['bytes_verified']=='1048576' for p in pubs)
  result.update({'usable':'Three tickets/generations reuse query slots; publish after completion, delayed same-query deltas stable, 1 MiB copy checked each epoch; 64 valid bits and 1 ns period.','guest_tick_deltas':[int(p['delta']) for p in pubs],'not_proven':'Actual game guest-reader acquisition, end-to-end guest integration, game GPU timings or compatibility. Synthetic 8-bit wrap test is not hardware wrap evidence.'})
 results[name]=result
for n in load('out/t2982/stage.json')['nros']:
 name=Path(n['local']).name
 if name not in results:continue
 data=Path(n['local']).read_bytes();assert len(data)==n['bytes'] and hashlib.sha256(data).hexdigest()==n['sha256']
 results[name]['nro_sha256']=n['sha256']
 if 'identity' in results[name]:assert data[0x40:0x50].hex()==results[name]['identity']['build']
summary={'task':'T2992','results':results,'inputs_verified':len(proof),'source_extractor':{'path':'scripts/t2677/extract.py','sha256':hashlib.sha256(source.read_bytes()).hexdigest()},'no_ftp':True,'raw_evidence_preserved':True}
(output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print('PASS: control windows; calibration input/identity vs missing point; bounded DRV0/timestamp checks; evidence SHA256 verified')
