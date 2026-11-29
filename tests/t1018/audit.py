import subprocess,json,hashlib,struct
from pathlib import Path
R=Path(__file__).resolve().parents[2];T=R/'tests/t1018';O=R/'out/t1018';W=Path('/mnt/v/masseffect/me1-sw2/out/t1018')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'build.json').read_text())
assert all(sha(p)==h for p,h in m['unchanged_input_objects'].items())
assert all(sha(T/p)==h for p,h in m['source_sha256'].items())
objects={}
for v in ['A','B']:
 row=m['variants'][v];assert sha(O/('lift-host-t1018'+v))==row['binary_sha256']
 objects[v]={Path(p).name:sha(p) for p in row['link'] if p.endswith('.o')}
assert {n for n in objects['A'] if objects['A'][n]!=objects['B'][n]}=={'sw_libc_shims.o'}
corpus=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1');corpus_proof=[]
for num,pc in [(145,'736500'),(366,'1619f30')]:
 orig=corpus/'objects'/('code_%03d.o'%num);fresh=O/('baseline_%03d.o'%num);patched=O/('code_%03d.o'%num)
 def section(p):
  dst=O/(p.name+'.audit.text');subprocess.run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',str(p),str(dst)],check=True);return dst.read_bytes()
 a,b,c=section(orig),section(fresh),section(patched);assert a==b and len(a)==len(c)
 nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(orig)],text=True)
 offset=int(next(l.split()[0] for l in nm.splitlines() if l.endswith(' _fn_0x'+pc)),16)
 assert a[:offset]==c[:offset] and a[offset+4:]==c[offset+4:]
 assert struct.unpack_from('<I',a,offset)[0]==0xf81f0ffe
 assert struct.unpack_from('<I',c,offset)[0]==0x14000000
 corpus_proof.append(dict(pc=pc,source_sha256=sha(corpus/'sources'/('code_%03d.s'%num)),original_sha256=sha(orig),patched_sha256=sha(patched),baseline_text_identical=True,only_text_instruction_changed=offset))
# T84 original observer transformation remains reversible.
parent=json.loads(Path('/home/icasula/e1-t976-thor-calibration/out/t976/build.json').read_text());old=next(p for p in parent['link'] if p.endswith('/perturb.o'))
subprocess.run(['aarch64-linux-gnu-objcopy','--redefine-sym','t999_parent_hle=__wrap_hle_dispatch_frame',str(O/'perturb.o'),str(O/'perturb-restored.o')],check=True);assert sha(old)==sha(O/'perturb-restored.o')
a=json.loads((W/'analysis.json').read_text());assert len(a['cases'])==2
assert sum(c['classes']['useful'] for c in a['cases'])>0
assert sum(c['classes']['indeterminate'] for c in a['cases'])>0
assert all(c['hle_paths']['fast']>0 and c['hle_paths']['slow']>0 for c in a['cases'])
assert any('1619f30:1' in c['target_classes'] for c in a['cases'])
assert 'PASS ABI snapshots=3' in (W/'abi-native.log').read_text()
abi=json.loads((W/'abi-native.json').read_text());assert abi['binary_sha256']==sha(O/'abi-test')
validation=dict(corpus=corpus_proof,AB_only_runtime_difference='sw_libc_shims.o',observer_T84_reversible=True,unchanged_inputs=len(m['unchanged_input_objects']),case_count=2,performance_claim=False,zero_progress_class_test='synthetic state test PASS; zero occurrences observed in retained native rows',c_free_bytes=__import__('shutil').disk_usage('/mnt/c').free)
(W/'validation.json').write_text(json.dumps(validation,indent=2)+'\n');print('PASS: input hashes, A/B isolation, exact corpus baseline, single instruction probes, T84, native ABI/capture evidence')
