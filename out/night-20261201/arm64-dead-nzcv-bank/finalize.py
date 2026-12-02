from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
O=Path(__file__).resolve().parent;R=O.parents[2];T=Path('/tmp/me1-build/t1860')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rd(p):return json.loads(Path(p).read_text())
r=rd(O.parent/'arm64-dead-nzcv-recipe.json')
for n in ['off-reproduction','on-object','negative-matcher','differential']:assert rd(O/(n+'.json'))['status'].startswith('PASS')
assert sha(r['off_reproduction']['input'])==sha(O/'code_125-frozen.s')==r['off_reproduction']['input_sha256']
# Verify bytes executed by both bank positive variants against the exact object window.
window=bytes.fromhex(r['evidence']['window_bytes_hex']);data=(T/'bank').read_bytes();on=bytes.fromhex('1f2003d5')+window[4:];assert data.count(window)==2 and data.count(on)==2
identity={}
for tool in ['/usr/bin/clang-19','/usr/bin/aarch64-linux-gnu-gcc','/usr/bin/qemu-aarch64-static']:
 identity[tool]=dict(sha256=sha(tool),version=subprocess.check_output([tool,'--version']).decode().splitlines()[0])
(O/'bank-identity.json').write_text(json.dumps(dict(toolchains=identity,exact_frozen_window_occurrences=2,exact_ON_window_occurrences=2,binary_sha256=sha(T/'bank'),free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp']}),indent=2))
res=dict(task='T1860',interface='arm64-dead-nzcv-bank-v1',status='PASS_ISOLATED_BANK_ONLY',global_pass=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),recipe_sha256=sha(O.parent/'arm64-dead-nzcv-recipe.json'),inventory_sha256=sha(O.parent/'arm64-dead-nzcv-inventory.json'),off=rd(O/'off-reproduction.json'),on=rd(O/'on-object.json'),differential=rd(O/'differential.json'),negative_controls=rd(O/'negative-matcher.json'),effective_sites=1,other_sites_enabled=0,existing_bank_patterns='Reused static AArch64 GCC/QEMU max and state-fixture convention from packed-cache-asm/build_bank.py and quota-native; no existing production lifecycle bank repeated. New local full-state wrapper exercises the frozen straight-line window.',I06_modified=False,evidence={str(p.relative_to(R)):sha(p) for p in O.iterdir() if p.is_file() and p.name!='verification.json'},limits=['Isolated correctness at the instruction immediately after ANDS, not activation or final linked candidate approval','Transient C before ANDS may differ; asynchronous observer/debug/profiler contract remains required before activation','Memory canaries model arbitrary unchanged backing storage; no actual guest-context helper runs in this register-only window','x4/x5 PF/AF scratch compared as part of all31GPR; SP is the same aligned harness stack, not arbitrary unsafe addresses','Negative matcher is intentionally exact-window whitelist; no global or generalized NZCV liveness','QEMU correctness coverage, no physical Switch ordering, timing, frequency or FPS claim','No NRO, link, FTP or changes to I06; other369 sites excluded'])
(O/'verification.json').write_text(json.dumps(res,indent=2)+'\n');print(res['status'])
