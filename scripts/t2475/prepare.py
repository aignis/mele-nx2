"""Prepare paired THOR-2 launchers without adb. Candidate may be bound later."""
from pathlib import Path
import argparse,json,hashlib,subprocess,shutil,ast,sys
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');F=R/'out/t2438-f4-thor';T=R/'out/t2438-thor2/candidate'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def linux(p):return str(p.resolve()).replace('\\','/').replace('V:/','/mnt/v/')
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
p=argparse.ArgumentParser();p.add_argument('--candidate-elf',type=Path);p.add_argument('--candidate-identity',type=Path);p.add_argument('--output',default='t2475-thor2');a=p.parse_args()
assert bool(a.candidate_elf)==bool(a.candidate_identity)
O=R/'out'/a.output;O.mkdir(exist_ok=True)
assert sha(F/'thor.elf')=='260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'
receipt=dict(task='T2475',status='PREPARED_CANDIDATE_BINDING_PENDING',device_access=False,tests_E1_repeated=False,identities={})
for side in ['control','candidate']:
 d=O/side;d.mkdir(exist_ok=True);assert not (d/'monitor.started').exists()
 elf=F/'thor.elf' if side=='control' else a.candidate_elf;identity=F/'identity.json' if side=='control' else a.candidate_identity
 if elf:
  subprocess.run(['wsl','-d','Ubuntu','--','python3',linux(W/'scripts/t2475/bind.py'),linux(F/'thor.elf'),linux(elf),linux(F/'thor-manifest.json'),linux(identity),linux(d)],check=True)
  expected=sha(elf);receipt['identities'][side]=dict(elf=str(elf),sha256=expected,symbols=json.loads((d/'symbols.json').read_text()),probe_proof_sha256=sha(d/'probe-proof.json'))
 for name in ['save-inventory.json','heap-test.json','task-test.json']:
  shutil.copyfile(T/name,d/name)
 inv=json.loads((d/'save-inventory.json').read_text())
 for item in inv['files']:
  for root in ['original_root','working_root']:assert sha(Path(inv[root])/item['relative'])==item['sha256']
 for name in ['launch','run','collect','measure','analyze','tops']:
  text=(T/(name+'.py')).read_text().replace('t2438-thor2/candidate',a.output+'/'+side)
  if name=='launch':
   text=text.replace('260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2',expected if elf else 'CANDIDATE_NOT_BOUND')
  if name=='run':text=text.replace('Same preserved F3 ELF/corpus/runtime','F4 reference versus runtime-only 5.1 substep')
  if not elf:text="raise RuntimeError('Bind candidate ELF/identity with scripts/t2475/prepare.py before running')\n"+text
  ast.parse(text);(d/(name+'.py')).write_text(text)
receipt['protocol']=json.loads((R/'out/t2438-thor2/preparation.json').read_text())['protocol'];receipt['protocol'].update(run_commands=[f'python {O/s}/run.py' for s in ['control','candidate']],analysis_command=f'python {W}/scripts/t2475/finish.py --output {a.output}')
assert sha(O/'control/save-inventory.json')==sha(O/'candidate/save-inventory.json')
receipt.update(save_inventory_sha256=sha(O/'control/save-inventory.json'),offline_validation='PASS_ELF_PROBES_SYMBOLS_SAVE_AST_NO_DEVICE',limits=['Wait until E1 releases Thor before running','SubmitFlip requests and CPU Thor only; no physical FPS claim','Candidate link and E1 evidence pending; no full F5 acceptance'])
if a.candidate_elf:receipt['status']='PAIRED_LAUNCHERS_BOUND_NOT_EXECUTED'
cfg=json.loads((W/'metadata/tasks/T2330/verification.json').read_text())['configuration']
asset=Path(cfg['asset'].replace('/mnt/v/','V:/'));assert sha(asset)==cfg['sha256'] and asset.read_bytes()==b'0\n'
receipt['configuration']=cfg
receipt['commands']=dict(prepare='python scripts/t2475/prepare.py',offline='python scripts/t2475/test.py',bind_candidate='python scripts/t2475/prepare.py --candidate-elf V:/masseffect/me1-sw2/out/t2473-f5-preparation/thor/thor.elf --candidate-identity V:/masseffect/me1-sw2/out/t2473-f5-preparation/thor/identity.json')
receipt['generated_files']={str(x.relative_to(O)):sha(x) for x in O.glob('*/*') if x.is_file()}
save(O/'preparation.json',receipt);print(receipt['status'])
