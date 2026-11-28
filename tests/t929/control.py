"""Build both original runtime variants with the common overlay; short exclusive QEMU control."""
import argparse,fcntl,hashlib,json,os,re,resource,shutil,struct,subprocess,sys
from pathlib import Path
from adapt import adapt
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--artifacts',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
commands=[]
def run(cmd,**kw):
 commands.append(list(map(str,cmd)));return subprocess.run(list(map(str,cmd)),capture_output=True,text=True,check=True,**kw)
def space():
 free=int(run(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','(Get-PSDrive C).Free']).stdout.strip());assert free>=20*1024**3;return free
before=space();cases=[]
for label,rev in [('control','885e9288'),('candidate','9634bfc4')]:
 case=a.output/label;case.mkdir();source=case/'source';source.mkdir()
 for rel in ['runtime/switch/source/lift_dispatch.c','runtime/bare/libc_shims.c']:
  f=source/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(run(['git','-C',ROOT,'show',rev+':'+rel]).stdout.encode())
 overlay=case/'overlay';adapt(source,overlay,ROOT/'tests/t886/observe.c')
 # hle_call.h differs between variants; never substitute candidate header into control.
 (overlay/'runtime/bare/hle_call.h').write_text(run(['git','-C',ROOT,'show',rev+':runtime/bare/hle_call.h']).stdout)
 s=(overlay/'runtime/bare/libc_shims.c').read_text().replace('extern uint8_t guest[];','extern uint8_t *guest;')
 i=s.index('static int64_t sh_call(uint64_t op, uint64_t *block)');j=s.index('\n}',i)+2
 s=s[:i]+'static int64_t sh_call(uint64_t op,uint64_t *b){extern int64_t host_sh_call(uint64_t,uint64_t*);return host_sh_call(op,b);}'+s[j:]
 s=run(['sed','-f',ROOT/'runtime/host/host_libc_patch.sed'],input=s).stdout.replace('cntpct_el0','cntvct_el0');(case/'libc.c').write_text(s)
 (case/'trampoline.S').write_text(run(['python3',overlay/'scripts/gen_fast_trampoline.py'],input=(ROOT/'runtime/bare/trampoline.S').read_text()).stdout)
 cc=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE','-DLIFT_HLE_COUNTS']
 if label=='candidate':cc+=['-DEXPECT_INDEXED']
 cc+=['-I'+str(overlay/'runtime/bare'),'-I'+str(overlay/'runtime/switch/source'),'-I'+str(ROOT/'runtime/bare'),'-I'+str(ROOT/'runtime/switch/source')]
 cc+=['-I'+str(a.artifacts/x) for x in ['out/codex-imports/final','out/pd3-gen','out/lift-gen']]
 files=[ROOT/'tests/t929/control.c',overlay/'tests/t929/observe.c',overlay/'tests/t929/diagnostic.c',overlay/'runtime/switch/source/lift_dispatch.c',ROOT/'runtime/switch/source/lift_fast_libc.c',ROOT/'runtime/bare/libm_shims.c',ROOT/'runtime/bare/guest_context.c',ROOT/'runtime/bare/guest_context.S',ROOT/'runtime/host/vc_dispatch_trampoline.S',case/'libc.c',case/'trampoline.S']
 cmd=cc+files+['-lm','-Wl,--gc-sections','-Wl,--wrap=pthread_mutex_lock','-Wl,--wrap=pthread_mutex_unlock','-o',case/'control']
 try:r=run(cmd);(case/'build.log').write_text(r.stdout+r.stderr)
 except subprocess.CalledProcessError as e:(case/'build.log').write_text(e.stdout+e.stderr);raise
 cases.append(case)
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert subprocess.run(['pgrep','-af','^qemu-aarch64'],capture_output=True).returncode!=0
 for case in cases:
  cmd=['qemu-aarch64-static','-E','T84_MODE=passive','-E','T84_SEED=101','-E','T923_HLE_COUNTS=1','-E','ME1_SAMPLE_FILE='+str(case/'samples.bin'),'-E','ME1_SAMPLE_META='+str(case/'timer.jsonl'),case/'control']
  try:r=run(cmd,cwd=case,timeout=60);(case/'qemu.log').write_text(r.stdout+r.stderr)
  except subprocess.CalledProcessError as e:(case/'qemu.log').write_text(e.stdout+e.stderr);raise
  assert 'PASS' in r.stdout
  rows=list(struct.iter_unpack('<QQqQQQQQ',(case/'samples.bin').read_bytes()));meta=[json.loads(x) for x in (case/'timer.jsonl').read_text().splitlines()];end=meta[-1];tid=meta[0]['tid']
  assert rows and all(x[1]==tid and x[2]==-1 for x in rows)
  assert not any(end[x] for x in ['write_errors','write_errno','foreign_signals','counter_overflow'])
  assert end['period_ns']==50000000 and end['delivered']==len(rows)
  total=sum(end[k] for k in ['delivered','overruns','drained','drained_overruns']);expected=end['cpu_delta_ns']/50000000
  # T905 CPU accounting gate with >=10 seconds on the sampled principal.
  assert end['cpu_delta_ns']>=10000000000 and abs(total-expected)/expected<=.05
  print(case.name,re.search(r'T929_CONTROL .*',r.stdout).group(), 'samples',len(rows),'overruns',end['overruns'])
# Compare coverage by API/site, aggregating shim-identity-zero fast fallbacks.
import csv
from collections import Counter
coverage=[]
for case in cases:
 table=list(csv.DictReader((case/'hle-counts.tsv').read_text().splitlines()[1:],delimiter='\t'));seen=Counter()
 for row in table:
  for route in ['general','fast','fallback']:seen[(row['site'],row['api'],route)]+=int(row[route])
 coverage.append(seen)
assert coverage[0]==coverage[1],(coverage[0],coverage[1])
for site,api,n in [('1000','wcslen',4),('1010','wcscpy',2),('1020','strncpy',2),('1030','abs',2)]:assert coverage[0][site,api,'general']==n
logs=[(c/'qemu.log').read_text() for c in cases]
fields=[re.search(r'main_calls=(\d+) main_hash=([0-9a-f]+)',x).groups() for x in logs];assert fields[0]==fields[1] and fields[0][0]=='10'
after=space();receipt=dict(result='PASS',scope='short control; no game or performance claim',commands=commands,work_signature=fields,space_before=before,space_after=after,files={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for c in cases for f in c.rglob('*') if f.is_file()})
(a.output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
