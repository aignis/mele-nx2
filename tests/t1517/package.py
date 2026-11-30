from pathlib import Path
import hashlib,json,subprocess,sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parent;W=Path('/home/icasula/e1-t1517-safe-dispatch');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result=json.loads((O/'tests/final-result.json').read_text());assert result['default']=='OFF' and not result['game_activation_permitted'] and result['ISA_prohibited']==0
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip();assert not subprocess.check_output(['git','-C',str(W),'status','--porcelain'],text=True)
(O/'delta.patch').write_bytes(subprocess.check_output(['git','-C',str(W),'diff','c85e5579',commit,'--','runtime/bare','tools/safe_dispatch_corpus.py','tests/t1517']))
source_hashes=[]
for p in sorted((O/'source').glob('*')):
 if p.is_file():source_hashes.append(dict(path=str(p.relative_to(O)),sha256=sha(p),bytes=p.stat().st_size))
(O/'source-hashes.json').write_text(json.dumps(source_hashes,indent=2))
compiler=json.loads((O/'recompiler-binding.json').read_text());timing=json.loads((O/'tests/first-delivery-timing.json').read_text());assert timing['less_than_one_hour']
receipt=dict(task='T1517 (safe typed dispatch)',delivery='V:/masseffect/me1-sw2/out/130-safe-dispatch',ready=True,delivery_mode='DEFAULT-OFF REVIEW / ISOLATED TEST PACKAGE',ready_for_game_activation=False,ready_for_NRO=False,commit=commit,branch='e1/t1517-safe-dispatch',worktree=str(W),source_base='c85e557982eb054a9f2d5fc1c0d09c4a87817ada',compiler=compiler,default='OFF',first_qemu_seconds_after_recipe=timing['seconds_after_recipe'],tests=result,reference=json.loads((O/'reference.json').read_text()),objects='objects-test-only/ are not candidate replacement payload; do not link into 126/127',scope='Typed immutable exact-RIP lookup, live-frame bridge, typed same-owner internal CALL, profiler adapter, fault context persistence, producer admission/unwind/quiescence/close coordinator; actual game producer integration and full corpus validation are NOT enabled',activation_limits=result['limits'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
files=sorted(p for p in O.rglob('*') if p.is_file() and p!=O/'SHA256SUMS' and '__pycache__' not in p.parts)
(O/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(O).as_posix()}\n' for p in files))
print('READY DEFAULT-OFF ONLY',commit,'files',len(files),'game_activation',receipt['ready_for_game_activation'])
