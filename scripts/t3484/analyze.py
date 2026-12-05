"""Summarize original NRO observations without inferring graphics or closure PASS."""
import json,hashlib,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3484'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
results=json.loads((O/'results.json').read_text());assert len(results['runs'])==3
reports=[]
for row in results['runs']:
 d=O/row['label'];raw=(d/'qemu.log').read_text(errors='replace');logs=list((d/'sd-after').rglob('*.log'));texts={str(p.relative_to(d/'sd-after')):p.read_text(errors='replace')for p in logs};telemetry=next((v for k,v in texts.items()if k.endswith('t8-telemetry.log')),'');last=telemetry.splitlines()[-1]if telemetry else '';fields=dict(re.findall(r'(\w+)=([^\s]+)',last))
 boots=[l for l in raw.splitlines()if 'BOOT schema='in l];aff=[l for l in raw.splitlines()if 'HOS_AFFINITY'in l]
 original_text='\n'.join(texts.values());errors=list(dict.fromkeys(l for l in original_text.splitlines()if not l.startswith('BOOT')and any(k in l for k in ['LIFT_PERF CLOCK','SCENE identification rejected','fatal','FAIL'])))
 scene=[]
 for p in (d/'sd-after').rglob('scene-*.json'):
  try:
   x=json.loads(p.read_text());scene.append(dict(path=str(p),scene_ready=x.get('scene_ready'),identity_reason=x.get('observation',{}).get('identity_reason')))
  except (ValueError,OSError):pass
 summary=dict(label=row['label'],nro_sha256=row['nro_sha256'],rc=row['rc'],external_timeout=row['external_timeout'],last_boot=boots[-1]if boots else None,affinity=dict(shim_startup=aff,per_role_last_fields={k:v for k,v in fields.items()if any(k.startswith(x+'_')for x in ['main','input','cp','gpu','audio','aux'])and any(t in k for t in ['valid','chosen','core','rc','after','process'])},previous_0xf_abort_seen='set_rc=0xfffffffe'in original_text),graphics=dict(initialization='NOT_ACCREDITED',last_fields={k:v for k,v in fields.items()if any(s in k for s in ['present','frames','gpu_valid','host_sequence'])},presentation='NOT_ACCREDITED'),marker_observed='OVERLAY MARK tramo='in original_text,closure=dict(run_end_observed='RUN_END build='in original_text,automatic_exit_accredited=False),exact_diagnostics=errors[:12],scene=scene,outputs=[dict(path=str(p),sha256=sha(p))for p in (d/'sd-after').rglob('*')if p.is_file()],global_pass=False)
 summary['memory_observations']=[dict(line=i+1,text=l)for i,l in enumerate(raw.splitlines())if any(k in l.lower()for k in ['arena','guest_image','guest image','heap region reserved'])];summary['last_real_log_lines']=raw.splitlines()[-25:];summary['loaded_library']=json.loads((d/'loaded-library.json').read_text());summary['memory_records']=[dict(source=k,line=i+1,text=l)for k,v in {'qemu.log':raw,**texts}.items()for i,l in enumerate(v.splitlines())if any(t in l.lower()for t in ['application budget','arena','guest_image','guest image','process_total_bytes=','guest.load','guest_load'])];summary['memory_claim']='Original records only; attempted allocation is not successful reservation; guest load start is not completion';reports.append(summary);print(row['label'],row['rc'],'marker',summary['marker_observed'],'RUN_END',summary['closure']['run_end_observed'],flush=True)
result=dict(task='T3484',status='THREE_EXACT_NRO_RUNS_OBSERVED_NO_PASS',runs=reports,common_inputs=json.loads((O/'execution-started.json').read_text()),limits=['Affinity startup/readback and runtime fields are distinct from full game thread coverage.','No graphics init/presentation/auto-exit PASS from timeout or rc=0.','Error records are observations, not proof of the unique cause of the stall.','No service expansion, NRO modification, FTP or separate producer substitution.'])
(O/'analysis.json').write_text(json.dumps(result,indent=2))
