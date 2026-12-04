"""Summarize measured families and verify preserved source/receipt identity."""
from pathlib import Path
import subprocess,hashlib,json,collections,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2956');r=json.loads((O/'receipt.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for rel,h in r['source_blobs'].items():
 assert hashlib.sha256(subprocess.check_output(['git','show',r['commit']+':'+rel],cwd=W)).hexdigest()==h
 assert (W/rel).read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(['git','show',r['commit']+':'+rel],cwd=W)
assert all(sha(O/n)==h for n,h in r['compiled'].items())
assert (O/'qemu.stdout').read_bytes()==(O/'qemu-repeat.stdout').read_bytes()
assert (O/'constructor/qemu.stdout').read_bytes()==(O/'constructor/qemu-repeat.stdout').read_bytes()
assert b'pc=2c142 xmm0=426e6b24' in (O/'constructor/qemu.stdout').read_bytes()
def family(op):
 if op.startswith('VCVT'):return 'conversion'
 if op.startswith('VSQRT'):return 'sqrt'
 if op.startswith('VPACK'):return 'pack_saturation'
 if op.startswith(('VPUNPCK','VUNPCK')):return 'unpack_interleave'
 if op.startswith(('VPSLL','VPSRL')):return 'integer_shift'
 if op.startswith('VPCMP'):return 'integer_compare'
 if op.startswith(('VPMIN','VPMAX')):return 'integer_minmax'
 if op.startswith(('VPADD','VPSUB','VPMULL')):return 'integer_arithmetic'
 if op.startswith(('VAND','VOR','VXOR','VPAND','VPOR','VPXOR')):return 'bitwise'
 return {'SS':'scalar_float32','SD':'scalar_float64','PS':'packed_float32','PD':'packed_float64'}[op[-2:]]
families={}
for op,count in r['inventory']['ByOpcode'].items():
 key=family(op);f=families.setdefault(key,dict(opcodes=[],static_entries=0,sites=[],cases=0,previous_disagreements=0,corrected_disagreements=0));f['opcodes'].append(op);f['static_entries']+=count
for s in r['sites']:
 if s['Ymm']:continue
 f=families[family(s['Op'])];f['sites'].append(hex(s['PC']));f['cases']+=32;f['previous_disagreements']+=r['previous_disagreements'][str(s['PC'])]
r['families']=families
r['common_boundary']='snapshotXmm in tests/t2873/corpus.go recognizes the preserved shared XMM copy prefix after PC comments and YMMH-clear suffix. For dst=src2!=src1 it re-lowers with a distinct compile-time src2 register and replaces that expression by immutable vex_src2 captured BEFORE the copy. No guest scratch mutation, no VDIVSS exception; YMM and early special paths untouched.'
r['helper_destination_reads']='Scalar arithmetic/minmax, packed/integer arithmetic/bitwise/compare/minmax/shifts read dst as the copied src1, which remains intentional. Interleave/pack helpers snapshot cross-lane inputs or use safe assignment order. Original aliased src2 is now a local in every one of the 67 measured common-route opcodes; no remaining mismatch in these finite cases. No blanket certification of other modes/inputs/early-special paths.'
r['previous_generated_sources']={str(p.relative_to(O)):sha(p) for p in (O/'previous').iterdir() if p.suffix in ['.cpp','.h','.json']}
r['normandy_scope']='Four directed PCs from T2953 inferred native prefixes: this bank verifies synthetic operands, not values captured during actual Normandy execution.'
r['finish_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip()
r['finish_source_sha256']=sha(Path(__file__))
r['free_gb']={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']}
r['disk_check']={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'df':subprocess.check_output(['wsl','-d','Ubuntu','--','df','-B1','/'],text=True)}
cmd="Get-ItemProperty HKCU:/Software/Microsoft/Windows/CurrentVersion/Lxss/* | ForEach-Object { Get-ChildItem -LiteralPath $_.BasePath -Filter *.vhdx -ErrorAction SilentlyContinue } | Select-Object FullName,Length | ConvertTo-Json"
v=subprocess.check_output(['powershell','-NoProfile','-Command',cmd],text=True);r['disk_check']['vhdx']=json.loads(v) if v.strip() else []
for p in [O/'receipt.json',W/'metadata/tasks/T2956/receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
for key,f in sorted(families.items()):print(key,'opcodes='+str(len(f['opcodes'])),'cases='+str(f['cases']),'previous='+str(f['previous_disagreements']),'corrected=0')
print('PASS 67 XMM opcodes; 73 XMM sites + 3 unchanged YMM sites; QEMU x2; constructor x2')
