"""Compare exact F4/Blackbox OFF originals using the conserved T3251/T2677 reader."""
import argparse,hashlib,importlib.util,json,re
from pathlib import Path
R=Path('V:/masseffect/me1-sw2') if Path('V:/').exists() else Path('/mnt/v/masseffect/me1-sw2')
W=Path(__file__).resolve().parents[2]
def mod(task,name):
 s=importlib.util.spec_from_file_location(task,W/'scripts'/task/name);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
legacy=mod('t3251','read.py');correction=mod('t3271','correct.py')
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
NROS={'T3264':R/'out/t3264/T3264-OFF-ME1.nro','T3490':R/'out/t3490/T3490-BLACKBOX-AUTO-ME1.nro'}
def summarize(run,build,run_id):
 logs='\n'.join(p.read_text(errors='replace') for p in run.glob('*.log'))
 session=(run/'session.partial').read_text(errors='replace')
 # Exact T3264/T3490 emitter has MARK/DONE only: identity is checked via session and telemetry.
 events=[json.loads(l)for l in (run/'off-autobench.jsonl').read_text().splitlines() if l.strip()]
 ids=[e for e in events if e.get('kind')=='identity'];marks=[e for e in events if e.get('event')=='MARK'];done=[e for e in events if e.get('event')=='DONE']
 why=[]
 if len(ids)>1 or (ids and (ids[0].get('build')!=build or ids[0].get('run')!=run_id)):why.append('OFF identity missing/mismatched')
 if len(marks)!=1 or marks[0].get('duration_ms')!=100000:why.append('100 s MARK missing/mismatched')
 if len(done)!=1 or done[0].get('complete',True) is not True or done[0].get('elapsed_ms',0)<100000:why.append('100 s DONE incomplete')
 if not ('RUN_BEGIN build='+build+' run='+run_id in session and 'RUN_END build='+build+' run='+run_id in session):why.append('session closure/identity incomplete')
 diagnostic=bool(re.search(r'GFX_DIAG enabled|R0V3 ON|R0V3 TOTALS_ONLY',logs))
 if diagnostic:why.append('diagnostic activation observed (menu or CP)')
 if re.search(r'off_timer_aborted|off_diagnostic_enabled|off_prior_sampler_error',logs):why.append('OFF producer reported abort/diagnostic/prior error')
 return dict(reasons=why,diagnostic_active=diagnostic,off_events=events,session_closed=not any('session closure' in x for x in why))
def analyze(label,spec):
 r=load(spec);run=legacy.path(r['local_run']);expected=NROS[label];raw=expected.read_bytes();build=raw[64:80].hex();why=[]
 if r['build']!=build:why.append('NRO/build mismatch')
 # Existing reader verifies every downloaded manifest size/hash and telemetry identity.
 old=legacy.read(str(spec));corrected=correction.correct(old)
 manifest=load(legacy.path(r['manifest']));verified={legacy.path(x['local']).resolve() for x in manifest['files']}
 required=['t8-telemetry.log','session.partial','off-autobench.jsonl','scene-mark.json']
 for name in required:
  if not (run/name).exists() or (run/name).resolve() not in verified:why.append('required verified original missing: '+name)
 for p in run.glob('*.log'):
  if p.resolve() not in verified:why.append('unverified diagnostic/context log: '+p.name)
 status=summarize(run,r['build'],r['run']);why+=status['reasons']
 if len([e for e in status['off_events'] if e.get('event')=='MARK'])==1:
  mark=next(e for e in status['off_events'] if e.get('event')=='MARK')
  if mark['mark_ms']!=old['anchor']['tick_ms']:why.append('OFF/overlay anchor mismatch')
 why+=old['reasons']
 clocks=[]
 for line in (run/'t8-telemetry.log').read_text(errors='replace').splitlines():
  if 'SAMPLER seq=' in line:
   f=dict(re.findall(r'(\w+)=([^ ]+)',line));clocks.append(tuple(f.get('clk_'+k+'_mhz')for k in ('cpu','gpu','emc')))
 return dict(label=label,build=r['build'],run=r['run'],nro_sha256=hashlib.sha256(raw).hexdigest(),manifest=str(r['manifest']),manifest_sha256=sha(legacy.path(r['manifest'])),classification='diagnostic_active' if status['diagnostic_active'] else 'incomplete_or_ineligible' if why else 'complete_OFF',eligible=not why,reasons=why,scene=load(run/'scene-mark.json') if (run/'scene-mark.json').exists() else None,observed_clocks_mhz=[list(x)for x in sorted(set(clocks))],protocol=status,measurement=corrected)
def compare(control,candidate,context=None):
 reasons=[]
 for x in (control,candidate):
  if not x.get('eligible'):reasons.append(x['label']+' not eligible')
 # A human/independent evidence record may assert the same save/camera only with a reference.
 verified=bool(context and context.get('same_scene_save_camera') is True and context.get('evidence') and context.get('identities')==[[control.get('build'),control.get('run')],[candidate.get('build'),candidate.get('run')]])
 if not verified:reasons.append('scene/save/camera equivalence unaccredited')
 if control.get('observed_clocks_mhz')!=candidate.get('observed_clocks_mhz'):reasons.append('clock sets differ')
 a=control.get('measurement',{}).get('wall_ms_per_completed_publication');b=candidate.get('measurement',{}).get('wall_ms_per_completed_publication')
 return dict(eligible=not reasons,reasons=reasons,control_ms_per_publication=a,candidate_ms_per_publication=b,descriptive_saved_ms=a-b if a is not None and b is not None else None,descriptive_saved_percent=100*(a-b)/a if a and b is not None else None,improvement_accredited=not reasons and a is not None and b is not None and b<a,context=context)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--control',type=Path,help='T3251 originals spec: manifest, local_run, build, run');p.add_argument('--candidate',type=Path);p.add_argument('--control-run',type=Path);p.add_argument('--control-manifest',type=Path);p.add_argument('--candidate-run',type=Path);p.add_argument('--candidate-manifest',type=Path);p.add_argument('--context',type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();rows=[]
 a.output.parent.mkdir(parents=True,exist_ok=True)
 for label in ('control','candidate'):
  if getattr(a,label) is None:
   run=getattr(a,label+'_run');manifest=getattr(a,label+'_manifest')
   if run is None or manifest is None:p.error('supply --'+label+' or --'+label+'-run and --'+label+'-manifest')
   spec=a.output.parent/(label+'-originals.json');spec.write_text(json.dumps(dict(manifest=str(manifest.resolve()),local_run=str(run.resolve()),build=run.parent.name,run=run.name),indent=2));setattr(a,label,spec)
 for label,spec in [('T3264',a.control),('T3490',a.candidate)]:
  try:rows.append(analyze(label,spec))
  except (AssertionError,ValueError,KeyError,OSError) as e:rows.append(dict(label=label,eligible=False,classification='incomplete_or_invalid',reasons=[str(e)],spec=str(spec)))
 out=dict(unit='ms per completed lift_vc_present publication',control=rows[0],candidate=rows[1],comparison=compare(*rows,load(a.context) if a.context else None),limits=['100 s is the autonomous MARK/DONE protocol; cost uses valid full SAMPLER intervals in existing 35-55/55-75/75-95 s windows, not all 100 s.','No new guest frames, rendered FPS, GPU execution time or exact CPU concurrency inferred.','Partial accepted values remain descriptive; diagnostic/incomplete runs and unknown scene equivalence cannot establish a performance improvement.'])
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(out,indent=2));print(json.dumps(dict(output=str(a.output),comparison=out['comparison'])))
if __name__=='__main__':main()
