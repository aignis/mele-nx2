"""Prepare only: never invokes adb. T2398 protocol with T2425 F4 ELF."""
from pathlib import Path
import json, hashlib, subprocess, shutil, ast, argparse
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2428'
p=argparse.ArgumentParser();p.add_argument('--candidate-directory',default='t2425-f4-thor');p.add_argument('--audio-recipe',type=Path);p.add_argument('--output',default='t2428');args=p.parse_args();O=R/'out'/args.output
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
baseline=read(R/'out/t2425-f4-thor/thor-manifest.json')
selected=lambda m:{Path(x['path']).name:(x['path'],x['sha256']) for x in m['retained_inputs']}
base_inputs=selected(baseline);audio_slot=dict(task='T2423',member='code_124.o',current=base_inputs['code_124.o'],status='PENDING_AUDIO_NOT_REQUIRED_FOR_PREPARATION',required_delta='Only code_124.o; fresh link/map/probes before preparing alternate launch')
candidate=read(R/'out'/args.candidate_directory/'thor-manifest.json');candidate_hash=candidate['binary']['sha256']
if args.candidate_directory!='t2425-f4-thor':
 assert args.output!='t2428','Preserve default preparation; use new output for audio variant'
 assert args.audio_recipe,'Audio delta requires recipe'
 rows=read(args.audio_recipe)['rows'];assert len(rows)==1 and rows[0]['name']=='code_124.o';row=rows[0]
 assert row['replaces']['object_sha256']==base_inputs['code_124.o'][1]
 for k in ['source','object','compile_receipt']:assert sha(Path(row[k].replace('/mnt/v/','V:/')))==row[k+'_sha256']
 new=selected(candidate);assert new.keys()==base_inputs.keys()
 assert [k for k in new if new[k]!=base_inputs[k]]==['code_124.o']
 assert new['code_124.o']==(row['object'],row['object_sha256'])
 assert read(R/'out'/args.candidate_directory/'verification.json')['status']=='IDENTITY_MAP_PASS_CANDIDATE_NOT_RUN'
 audio_slot.update(status='BOUND_RELINKED_AUDIO_VARIANT',recipe_sha256=sha(args.audio_recipe))
else:assert candidate_hash=='9db49d8e71a72460d7eb761a984f5e927414d8190c58461699d7b8f730e9af20'
measured=R/'out/t2396-linux42/thor.elf';assert sha(measured)=='c485b7c97a7a70122e12cb8da15340d356316fb9b1f44013969ea03c680b9095'
O.mkdir(exist_ok=True)
variants=[('control','t2328-af-variant','e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3'),('candidate',args.candidate_directory,candidate_hash)]
identities={}
for variant,source,expected in variants:
 d=O/variant;d.mkdir(exist_ok=True);assert not (d/'monitor.started').exists()
 m=read(R/'out'/source/'thor-manifest.json');exe=Path(m['binary']['path'].replace('/mnt/v/','V:/'))
 assert sha(exe)==expected==m['binary']['sha256']
 shutil.copyfile(R/'out'/source/'thor-manifest.json',d/'thor-manifest.json')
 for name in ['save-inventory.json','heap-test.json','task-test.json']:
  shutil.copyfile(R/'out/t2398/control'/name,d/name)
 inv=read(d/'save-inventory.json')
 for f in inv['files']:
  for root in ['original_root','working_root']:assert sha(Path(inv[root])/f['relative'])==f['sha256']
 symbols=subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',exe.as_posix().replace('V:/','/mnt/v/')],text=True)
 syms={x.split()[-1]:int(x.split()[0],16) for x in symbols.splitlines() if len(x.split())==3}
 save(d/'symbols.json',{k:syms[k] for k in ['g_threads','vo_flips']})
 for name in ['launch','run','collect']:
  text=(R/f'out/t2398/{variant}/{name}.py').read_text().replace('t2398/'+variant,args.output+'/'+variant)
  if name=='launch':
   old="assert json.loads((R/'out/t2396-linux42/verification.json').read_text())['status']=='IDENTITY_MAP_PASS_CANDIDATE_NOT_RUN'"
   assert old in text;text=text.replace(old,"assert sha(exe_gate)=="+repr(expected))
   # exe_gate must be defined before the inherited gate.
   text=text.replace('assert sha(exe_gate)',"exe_gate=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert sha(exe_gate)")
   text=text.replace("assert m['binary']['sha256']=='c485b7c97a7a70122e12cb8da15340d356316fb9b1f44013969ea03c680b9095'","assert m['binary']['sha256']=="+repr(expected))
  if name=='run':
   for module in ['measure','analyze','tops']:
    text=text.replace(str(W/'scripts/t2328'/f'{module}.py'),str(d/f'{module}.py'))
    text=text.replace("str(W/'scripts/t2328/"+module+".py')","str(O/"+repr(module+'.py')+")")
   text=text.replace("'t2328-af-variant','sample'",repr(args.output+'/'+variant)+",'sample'")
  ast.parse(text);(d/(name+'.py')).write_text(text)
 for name in ['measure','analyze','tops']:
  text=(W/f'scripts/t2328/{name}.py').read_text();ast.parse(text);(d/(name+'.py')).write_text(text)
 identities[variant]=dict(elf= str(exe),sha256=expected,manifest_sha256=sha(d/'thor-manifest.json'),save_sha256=sha(d/'save-inventory.json'),symbols=read(d/'symbols.json'))
assert identities['control']['save_sha256']==identities['candidate']['save_sha256']
save(O/'audio-slot.json',audio_slot)
receipt=dict(task='T2428',status='PREPARED_NOT_EXECUTED',identities=identities,audio_slot=audio_slot,preserved_measured_elf_sha256=sha(measured),protocol=dict(reference='T2398',native_threads=1,stabilization_seconds=30,windows=3,window_seconds=60,map='MapNOR01',transform_hex='0058a2c56b002746d8ed0cc7000000000040000000000000',save='same preserved manual/autosave seed; CROSS only',run_commands=[f'python {O/v}/run.py' for v,_,_ in variants],analysis_command='python scripts/t2428/finish.py --output '+args.output),limits=['No adb/Thor connection, no SD or FTP','Run only after E1 T2417 releases Thor and orchestration authorizes device use','No performance result or optimization acceptance; retired counters unavailable/null','Audio T2423 optional for this preparation; requires fresh Linux link/map/probes before alternate launch','Switch F4 T2425 preparation unchanged'])
receipt['prior_measurement_evidence']={n:sha(R/'out/t2398'/n) for n in ['comparison.json','table.csv','control/results.json','candidate/results.json']}
receipt['generated_files']={str(p.relative_to(O)):sha(p) for p in O.glob('*/*') if p.is_file()}
receipt['offline_validation']='PASS_BINARY_SAVE_SYMBOLS_SCRIPT_AST_NO_DEVICE'
save(O/'preparation.json',receipt);save(W/'metadata/tasks/T2428/receipt.json',receipt)
print('PREPARED_NOT_EXECUTED; audio:',audio_slot['status'])

