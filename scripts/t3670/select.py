"""Apply T3671 selection without changing shared contracts."""
import hashlib,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');git=['git','--git-dir='+str(R/'.git')]
p=W/'build/noncorpus/config.json';c=json.loads(p.read_text());rows={x['name']:x for x in c['sources']}
rp=R/'out/t3179/t3039_cpu_sample.o.receipt.json';rec=json.loads(rp.read_text());private=Path('runtime/switch/source/selected/t3670/t3039');files=[]
for item in rec['sources']+rec['headers']:
 if item['origin']!='git':continue
 data=subprocess.check_output(git+['show',item['commit']+':'+item['git_path']]);h=hashlib.sha256(data).hexdigest();assert h==item['git_blob_sha256']==item['sha256_after']
 dest=private/Path(item['git_path']).name;local=W/dest;local.parent.mkdir(parents=True,exist_ok=True);local.write_bytes(data);c['pins'][dest.as_posix()]=h;files.append(dict(path=dest.as_posix(),sha256=h,upstream=item['git_path'],commit=item['commit']))
(W/private/'.gitattributes').write_text('* -text\n')
row=rows['t3039_cpu_sample.o'];row['source']=(private/'cpu_sample.cpp').as_posix();row['flags_template']=c['profiles']['renderer']['flags_template'][:]
# Put the private root before historical layer search roots; force the pinned layer02 header.
row['flags_template'][:0]=['-I{source}/'+private.as_posix()]
row['extra_flags_template']=['-include','{source}/'+(private/'t8_guest_memory.h').as_posix(),'-DLIFT_T73_SIX_CORE','-DLIFT_SYNC_CHECKS','-DT292_BUFFER_GC=1','-DT292_BUDGET_MIB=0','-DR0V3_SOURCE_COMMIT="c9c2285594cae4c1e9c90ceb191421e46f8eaadb"']
count=0
for row in c['sources']:
 if row['source'].startswith('third_party/noncorpus/glslang/'):
  flags=row['flags_template']
  for f in ['-ffunction-sections','-fdata-sections']:
   if f not in flags:flags.append(f)
  count+=1
assert count==42,count
# Reference filelist is a single NUL; preserve it as a source directive (no dump index generation).
dest=Path('runtime/switch/source/selected/t3670/nro_filelist.S');data=subprocess.check_output(git+['show','80c4ce37:runtime/switch/source/nro_filelist.S']).replace(b'.incbin "filelist.txt"',b'.byte 0 /* reference filelist.txt: one NUL, T3671 */');(W/dest).write_bytes(data);c['pins'][dest.as_posix()]=hashlib.sha256(data).hexdigest();rows['nro_filelist.o']['source']=dest.as_posix()
(W/dest.parent/'.gitattributes').write_text('* -text\n')
p.write_text(json.dumps(c,indent=2)+'\n');(W/'build/noncorpus/t3671-selection.json').write_text(json.dumps(dict(t3039=dict(receipt=str(rp),files=files),glslang_units=count,filelist=dict(reference_object='out/t1958-rebuild/objects/runtime/nro_filelist.o',sha256='3ed4f1f7dfbfb75da1b5869c12a8b2fa99ec316546e4438a366865c5d54b5344',source_reconstruction='80c4ce37 assembly with one-NUL incbin expanded to byte directive'),ouncevk=dict(retained='T3639',mesa='68c926c2a3',reference_mesa='a904c24b81',limits='Known identity change; Rust and generated sources retain partial provenance'),glslang_limits='Function/data sections restored; historical Switch recipe UNKNOWN; functional equivalence not proven'),indent=2)+'\n');print('PASS T3671 private selection and 42 glslang options')
