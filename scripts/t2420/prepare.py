"""Prepare only: never invokes adb. T2398 protocol with T2409 isolated parity ELF."""
from pathlib import Path
import json, hashlib, subprocess, shutil, ast, argparse
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2420'
p=argparse.ArgumentParser();p.add_argument('--review',type=Path);args=p.parse_args()
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
nro='81cbb02c7460071c480cec897844cb2164a841b61dac1989ca70fef1fcf97a22'
assert sha(R/'out/t2409-fp/FP32-ME1.nro')==nro
isa=read(W/'metadata/tasks/T2413/receipt.json');assert isa['NRO_sha256']==nro
assert isa['status']=='PASS_ISA_ONLY_INCREMENTAL_FINAL_BINDING'
O.mkdir(exist_ok=True)
variants=[('control','t2328-af-variant','e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3'),('candidate','t2409-fp','a0ec7dc7551f6e7d2977c6a5a28a64991606a0b918af59b8d767d80ecfdc4fc7')]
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
  text=(R/f'out/t2398/{variant}/{name}.py').read_text().replace('t2398/'+variant,'t2420/'+variant)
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
   text=text.replace("'t2328-af-variant','sample'",repr('t2420/'+variant)+",'sample'")
  ast.parse(text);(d/(name+'.py')).write_text(text)
 for name in ['measure','analyze','tops']:
  text=(W/f'scripts/t2328/{name}.py').read_text();ast.parse(text);(d/(name+'.py')).write_text(text)
 identities[variant]=dict(elf= str(exe),sha256=expected,manifest_sha256=sha(d/'thor-manifest.json'),save_sha256=sha(d/'save-inventory.json'),symbols=read(d/'symbols.json'))
assert identities['control']['save_sha256']==identities['candidate']['save_sha256']
review=dict(task='T2415',NRO_sha256=nro,status='PENDING_RECEIPT_NOT_AVAILABLE',approval=False)
if args.review:
 x=read(args.review);assert nro in json.dumps(x),'Review must bind full NRO SHA256'
 shutil.copyfile(args.review,O/'T2415-review.json');review.update(status='BOUND_RECEIPT_SEE_ORIGINAL',path=str(args.review),sha256=sha(args.review),receipt=x)
save(O/'review-binding.json',review)
receipt=dict(task='T2420',status='PREPARED_NOT_EXECUTED',identities=identities,ISA_commit='6cca999760bc660f69a3b8f7a10ce71017666796',ISA_receipt_sha256=sha(W/'metadata/tasks/T2413/receipt.json'),review=review,protocol=dict(reference='T2398',native_threads=1,stabilization_seconds=30,windows=3,window_seconds=60,map='MapNOR01',transform_hex='0058a2c56b002746d8ed0cc7000000000040000000000000',save='same preserved manual/autosave seed; CROSS only',run_commands=[f'python {O/v}/run.py' for v,_,_ in variants],analysis_command='python scripts/t2420/finish.py'),limits=['No adb/Thor connection, no SD or FTP','Run only after E1 T2417 releases Thor and orchestration authorizes device use','No performance result or optimization acceptance; retired counters unavailable/null','T2415 receipt pending unless explicitly supplied with --review','Switch F4 T2418 preparation unchanged'])
save(O/'preparation.json',receipt);save(W/'metadata/tasks/T2420/receipt.json',receipt)
print('PREPARED_NOT_EXECUTED; review:',review['status'])

