"""Source inventory only: no disassembly, emitter, benchmark or runtime mutation."""
import argparse,collections,hashlib,json,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--corpus',type=Path,default=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources'));a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
profiles={};pins={}
for run in ['p01A','p02A']:
 path=Path('/mnt/v/masseffect/me1-sw2/out/t993')/run/'attribution.json'
 if not path.exists():continue
 d=json.loads(path.read_text());pins[str(path)]=sha(path)
 for t in d['threads']:
  for kind in ['self_functions','inclusive_functions']:
   for name,count in t[kind]:
    if name.startswith('*'):continue
    profiles.setdefault(name,[]).append(dict(run=run,tid=t['tid'],principal=t['principal'],kind=kind,count=count,total_samples=t['samples']))
manual=[]
for name in subprocess.check_output(['git','-C',str(R),'ls-files'],text=True).splitlines():
 p=R/name
 if p.suffix not in ['.s','.S','.asm']:continue
 s=p.read_text();symbols=re.findall(r'^\s*\.(?:global|globl)\s+(\S+)',s,re.M);profile={x:profiles[x] for x in symbols if x in profiles}
 if name.startswith(('tests/','probe/')):kind='test_or_probe';action='preserve reference fixture; not production algorithm'
 elif 'blob' in name or 'filelist' in name or name.endswith(('lift_begin.S','lift_end.S')):kind='data_or_linker';action='retain data/link layout; no executable algorithm to port'
 elif p.name.startswith('fn_'):kind='checked_in_generated';action='convert only with exact CFG/fixture boundary and ABI bridge'
 else:kind='manual_abi_or_architecture';action='retain register/NZCV/SIMD/FP/SP/TLS transport; port isolated semantic bodies behind ABI bridge'
 manual.append(dict(path=name,bytes=p.stat().st_size,sha256=sha(p),kind=kind,symbols=symbols,action=action,profile=profile))
generated=[];total=0
for p in sorted(a.corpus.glob('*.s')):
 h=hashlib.sha256();functions=[];calls=collections.Counter();instructions=0
 with p.open('rb') as f:
  for raw in f:
   h.update(raw)
   if raw.startswith(b'_fn_0x') and raw.rstrip().endswith(b':'):functions.append(raw.decode().strip()[:-1])
   v=raw.strip()
   if v.startswith(b'bl '):calls[v[3:].decode().strip()]+=1
   if raw.startswith(b'    // 0x'):instructions+=1
 total+=p.stat().st_size
 generated.append(dict(path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest(),function_entries=functions,guest_instructions= instructions,context_calls=calls['_recomp_guest_context_v2'],indirect_calls=calls['_recomp_indirect_call'],contains_first_batch='_fn_0x604f60' in functions))
priorities=[dict(rank=1,site='0x605120..0x6053af within _fn_0x604f60',reason='Existing exact source,32 real states,4096 mutations,186 covered instructions,ordered-write and concurrency evidence; transfer ordered scalar helpers to production-compatible opt-in batch. Prior measurements are local-core only.',action='first independently selectable batch; original ARM64 and conservative CPP retained'),dict(rank=2,site='_recomp_indirect_call/_recomp_indirect_jump/_recomp_guest_context_v2',reason='Existing T993 per-thread self/inclusive profiles attached; inclusive counts include callees and are not potential gains.',action='ABI transport stays assembly; semantic extraction waits emitter investigation and destination identity'),dict(rank=3,site='other generated functions',reason='No new cost or coverage inferred from static size; full corpus is indexed by exact source hash.',action='Choose next bounded region using existing profiles and snapshots, after emitter research; no whole-corpus translation'),dict(rank=4,site='data,probes,architecture transport',reason='No interchangeable C++ algorithm or production hot-path evidence.',action='retain originals; do not fabricate conversion value')]
out=dict(task='T1174',description='progressive C++ port inventory',reference='83ca8868 tooling lineage; T1171 effective integration reference pending',manual=manual,generated=generated,generated_files=len(generated),generated_bytes=total,manual_categories=dict(collections.Counter(x['kind'] for x in manual)),priorities=priorities,profile_inputs=pins,limits=['T993 sampled native Thor with diagnostic overhead; no Switch hotness or dynamic coverage inferred.','Generated corpus sources are archived b1 references; destination identity must be verified before replacement.','No new emitter created; HLE is excluded and remains a separate line.','Assembly remains necessary for guest/host ABI transport,architectural registers and ordered memory primitives.'])
(a.out/'inventory.json').write_text(json.dumps(out,indent=2)+'\n');print('INVENTORY',len(manual),'tracked assembly;',len(generated),'generated sources;',total,'bytes')
