from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[1];O=R/'out/t1195';P=Path('/mnt/v/masseffect/me1-sw2/out/t1195-103-audit');S=Path('/mnt/v/masseffect/me1-sw2/out/t1190-compose')
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Independently check every sealed delivery member; do not write under103.
m=json.loads((S/'manifest.json').read_text())
for n,v in m['files'].items():assert h(S/n)==v['sha256'],n
assert h(S/'103-cpp-function-ME1.nro')=='168af6f1b82402f40121a67b524eb973c3add9156120a97cb3501ad98af79e33'
assert json.loads((O/'entry-trace.json').read_text())['status']=='PASS';shims=json.loads((O/'shims.json').read_text());assert shims['status']=='PASS';g=json.loads((O/'gate/result.json').read_text());assert g['status']=='PASS'
shared=[]
for d in ['t1174-compose','t1172-compose']:
 p=S.parent/d/'objects.json';j=json.loads(p.read_text());assert j['candidate']['sw_libc_shims.o']==shims['input_sha256'];shared.append(dict(delivery=d,objects_receipt_sha256=h(p),sw_libc_shims_sha256=j['candidate']['sw_libc_shims.o'],scope='Same exact84 shim input; no evidence of a shared executable shim change. Does not assert all other candidate payloads identical.'))
prior=Path('/home/icasula/e2-t1174-nro102/scripts/t1174_qemu.py');text=prior.read_text();assert 'core-replay.elf' in text and 'prefix-' in text
receipt=dict(task='T1195 (traza y puerta real)',status='PASS; two review blockers addressed',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),candidate103=dict(sha256=h(S/'103-cpp-function-ME1.nro'),manifest_sha256=h(S/'manifest.json'),all_sealed_members_verified=len(m['files']),unchanged=True),candidate104=False,CPU_sources_modified=False,final_ELF_entry=json.loads((O/'entry-trace.json').read_text()),gate=g,shims_summary=dict(executable_sections=len(shims['linked_executable_sections']),bytes=sum(x['bytes'] for x in shims['linked_executable_sections']),input_sha256=shims['input_sha256'],debug='Input objects identical including debug; final ELF debug layout differs in nonallocated sections; see shims.json.'),shared_scope=shared,producer_gap=dict(file='tests/t1190/build.py',point="replay=left+'_fn_0x604110_candidate:\n'+gate+asm+right",problem='Previous replay copies gate and isolated body; it does not enter the complete supplied switch/code_125.o. E2 now links the unchanged full object plus unchanged production archive and branches to its real _fn_0x604110.',E1_action='Reuse composition gate as downstream regression or add a full-object Linux ABI wrapper in producer tests; no CPU-source patch required.',related102=dict(script=str(prior),sha256=h(prior),scope='Same coverage omission: QEMU uses isolated core/prefix replay ELFs rather than complete candidate corpus entry. No102 binary failure is established; it needs its own real-entry coverage before claiming that coverage.')),limits=['QEMU uses Linux ABI wrapper/TLS provider, not Horizon. Whole production code125 and archive are unmodified; unrelated imports remain unresolved and are outside exercised paths.','This gate sets the frozen selector value before exercising the entry; producer selector11 cases cover boot parsing/freeze separately.','No new performance, concurrency or physical validation claim. Experimental local C++ cost remains unfavorable.'],FTP=False,promotion=False,review='PENDING unique review of supplemental evidence')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
P.mkdir(exist_ok=False)
for f in O.iterdir():
 if f.is_file():shutil.copyfile(f,P/f.name)
shutil.copytree(O/'gate',P/'gate',copy_function=shutil.copyfile)
for n in ['t1195_audit.py','t1195_gate.py','t1195_deliver.py']:shutil.copyfile(R/'scripts'/n,P/n)
# Preserve exact object inputs and producer selector evidence alongside the gate.
q=Path('/mnt/v/masseffect/me1-sw2/out/t1190/68e615f4');(P/'inputs').mkdir()
for n in ['switch/code_125.o','switch/libt1190_cpp.a','evidence/selector/result.json','sources/tests/t1190/probe.cpp','build/f_replay.s']:
 target=P/'inputs'/Path(n).name;shutil.copyfile(q/n,target)
files={str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=h(f)) for f in P.rglob('*') if f.is_file()};(P/'manifest.json').write_text(json.dumps(files,indent=2));(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+n+'\n' for n,v in files.items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print('DELIVERY PASS',P,'files',len(files),'protected103 members',len(m['files']))
