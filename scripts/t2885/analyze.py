"""Audit preserved first C++ tree; static presence and actual QEMU TB execution are distinct."""
import argparse
import bisect
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def trace_counts(lines):
 counts={}
 for line in lines:
  m=re.search(r'\[[^/]+/([0-9a-fA-F]+)/',line)
  if m:
   pc=int(m[1],16);counts[pc]=counts.get(pc,0)+1
 return counts

def symbol_coverage(functions,by_pc):
 counts={};unmapped=0
 for pc,n in by_pc.items():
  names={name for start,size,name in functions if start<=pc<start+size}
  if not names:unmapped+=n
  for name in names:counts[name]=counts.get(name,0)+n
 return counts,unmapped

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--out',required=True,type=Path);p.add_argument('--tools',required=True,type=Path);p.add_argument('--baseline',required=True,type=Path)
 a=p.parse_args();o=a.out
 sys.path.insert(0,str(a.tools/'scripts/t2879'));from guard import inspect,scan
 relink=json.loads((o/'relink.json').read_text());assert relink['identical_to_original']
 assert sha(o/'qemu.elf')==relink['original_elf_sha256']==sha('/home/icasula/me1-build/t2885/qemu.elf')
 execution=json.loads((o/'e1-execution.json').read_text())
 for n,h in execution['inputs'].items():assert sha(o/'inputs'/n)==h
 policy=json.loads(a.baseline.read_text())
 forbidden=['dispatch_guest','_recomp_call_shim','lift_call','t2581_dispatch','t2581_guest_entry','g_dispatch_l1']
 maptext=(o/'qemu-relinked.map').read_text()
 # LOAD paths include ld scripts and their concrete expanded files.
 paths=sorted({l[5:].strip() for l in maptext.splitlines() if l.startswith('LOAD ') and l[5:].strip().endswith(('.o','.a'))})
 checked=[];scripts=[];failures=[];allmembers=[]
 for path in paths+[str(o/'qemu.elf')]:
  raw=Path(path).read_bytes()
  if raw[:4]!=b'\x7fELF' and raw[:8]!=b'!<arch>\n':
   scripts.append(dict(path=path,sha256=sha(path),text=raw.decode()))
   # Recognize the glibc libm GROUP expansion; no silent opaque input acceptance.
   assert 'GNU ld script' in raw.decode() and 'GROUP' in raw.decode(),path
   for target in re.findall(r'/[^\s()]+\.a',raw.decode()):assert target in paths,target
   continue
  try:
   rows=inspect(policy,[path],forbidden)
   checked.append(dict(path=path,sha256=sha(path),members=len(rows),status='STATIC_FINGERPRINT_SYMBOL_PASS'))
  except ValueError as e:
   rows=scan(path);failures.append(dict(path=path,error=str(e)))
  for row in rows:
   allmembers.append(dict(container=path,member=row['member'],ordinal=row['ordinal'],sha256=row['sha256'],mentioned_in_map=bool(row['member'] and path+'('+row['member']+')' in maptext)))
 # nm function ranges: QEMU exec's SECOND slash field is target AArch64 PC,
 # not the first host TCG pointer. No x86 guest RIP is inferred from host ranges.
 funcs=[]
 for line in (o/'qemu.nm').read_text().splitlines():
  v=line.split()
  if len(v)==4 and v[2] in ('t','T','w','W') and int(v[1],16):funcs.append((int(v[0],16),int(v[1],16),v[3]))
 funcs.sort()
 with gzip.open(o/'qemu-exec-complete.log.gz','rt') as f:by_pc=trace_counts(f)
 total=sum(by_pc.values());pcs=set(by_pc);counts,unmapped=symbol_coverage(funcs,by_pc)
 result=dict(task='T2885',status='PARTIAL_TREE_STATIC_AND_QEMU_AUDITED_NOT_FULL_CORPUS_PASS',
  elf_sha256=sha(o/'qemu.elf'),map_sha256=sha(o/'qemu-relinked.map'),map_origin='Independent link replay; identical ELF bytes to E1 original',
  input_sha256=execution['inputs'],objects=relink['objects'],native_inputs=checked,linker_scripts=scripts,static_rejections=failures,archive_members=allmembers,
  trace=dict(command=json.loads((o/'trace-command.json').read_text()),blocks=total,distinct_host_pcs=len(pcs),unmapped_blocks=unmapped,symbol_coverage='TB entry within function range; all overlapping aliases marked; counts are blocks, not function calls',executed_symbols=counts,present_function_symbols=len(funcs),unexecuted_present_symbols=[n for _,_,n in funcs if n not in counts]),
  observed_cpp_symbols={n:c for n,c in counts.items() if n.startswith('_Z') or n=='main'},
  full_auditor='NOT_PASS: not a 466+8 replacement plan; no per-object compile receipts or generator semantic-report contract',
  delegation='No old bridge symbol or byte-preserved corpus fingerprint found if static_rejections empty. Executed tree uses C++ step dispatch and test callback; no integrated HLE/video_core.',
  limits=['Only two C++ translation units plus Linux CRT/static libraries linked; emitted chunk_*.cpp not compiled here','Host TB execution proves function activity, not every instruction or exact guest RIP path','Bank output declares 110 unique guest PCs; no per-guest-PC list, so not independently enumerated from trace','No global semantic-fallback proof or F4 equivalence; report only observed paths','Library provenance retained by hash; no source-to-object claim for inherited CRT/libc/libgcc','Source inputs verified against execution hashes; original compile provenance remains partial'])
 (o/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
 print('inputs',len(paths),'members',len(allmembers),'static rejects',len(failures),'blocks',total,'executed symbols',len(counts));print(result['observed_cpp_symbols'])
 if failures:print(failures[:3])
if __name__=='__main__':main()
