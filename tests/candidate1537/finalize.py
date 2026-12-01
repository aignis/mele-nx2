from pathlib import Path
import json,shutil,hashlib,subprocess,concurrent.futures
P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-stop');W=Path(__file__).resolve().parent
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=json.loads((P/'receipt.json').read_text());assert len(j['changed_members'])==3 and j['unchanged_members']==184
for o in j['objects']:
 assert o['on_sha256']==h(P/'objects'/o['member']);assert o['off_byte_identical']
# The API gate and the tested algorithm are the literal delivered production code.
for n in ['graphics_stop1537.h','lift_vc_safe_stop.h']:assert (W/n).read_bytes()==(P/'source'/n).read_bytes()
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
symbols=subprocess.check_output([nm,'-C',str(P/'objects/backend.cpp.o')],text=True)
assert ' w lift_safe_graphics_external_quiescent' in symbols
for n in ['begin','poll','proofs','destroy_allowed']:assert ' T lift_vc_safe_stop_'+n in symbols
off_symbols=subprocess.check_output([nm,'-C',str(P/'objects/backend.cpp.o.off')],text=True)
assert 'lift_vc_safe_stop_' not in off_symbols
(P/'tests/production-symbols.txt').write_text('\n'.join(l for l in symbols.splitlines() if 'safe_stop_' in l or 'external_quiescent' in l)+'\n')
assert json.loads((P/'tests/results.json').read_text())['asan_ubsan']=='PASS'
AUD=P.parent/'128-normandy-profile-runtime/isa-audit.py'
def audit(o):
 out=P/'tests'/(o['member']+'.isa.json');subprocess.run(['python3',str(AUD),str(P/'objects'/o['member']),str(out)],check=True,capture_output=True)
 a=json.loads(out.read_text());assert not a['prohibited'] and not a['observed_sme_sve'];return o['member']
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:checked=list(pool.map(audit,j['objects']))
(P/'tests/isa-summary.json').write_text(json.dumps({'status':'PASS','objects':checked,'prohibited':0,'SME_SVE':0,'scope':'incremental changed Switch PIE objects only'},indent=2))
for p in W.iterdir():
 if p.is_file() and p.suffix in ['.py','.h','.cpp','.json','.txt'] and p.resolve()!=(P/p.name).resolve():shutil.copy2(p,P/p.name)
j.update({'task':'T1537 (parada grafica segura)','ISA':'PASS incremental 3 objects','host_tests':'ASan/UBSan PASS','game_activation':'BLOCKED: runtime role5 binding, complete producer and CPU/corpus certificates required','source_sha256':{str(p.relative_to(P/'source')):h(p) for p in (P/'source').rglob('*') if p.is_file()},'graphics_contract_sha256':h(P/'graphics-contract.json')})
(P/'receipt.json').write_text(json.dumps(j,indent=2))
(P/'SHA256SUMS').write_text('\n'.join(h(p)+'  '+str(p.relative_to(P)) for p in sorted(P.rglob('*')) if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in str(p))+'\n')
print('PASS 3 changed members, 184 identical; incremental ISA PASS; ON blocked')
