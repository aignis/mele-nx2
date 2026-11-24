#!/usr/bin/env python3
"""Cost/proof experiment ONLY on disposable ext4 copies. Does not promote output.
Insert existing project's DMB fallback around audited unordered base-RBP accesses.
All source hashes must match the audit inventory. Outputs a separate replacement
RSP for manual review; no original .s/.o/RSP is overwritten.
"""
from pathlib import Path
import sys,json,time,collections,concurrent.futures,subprocess,hashlib
from audit import FN,COMMENT,PLAIN,audit
root=Path(sys.argv[1]).resolve();dest=Path(sys.argv[2]).resolve()
assert str(dest).startswith(('/home/icasula/','/tmp/')) and dest!=root
assert not dest.exists();dest.mkdir();(dest/'sources').mkdir();(dest/'objects').mkdir()
original=json.loads((Path(sys.argv[3]) if len(sys.argv)>3 else root/'audit.json').read_text());inventory={x['name']+'.s':x for x in json.loads((root/'inventory-paths.json').read_text())}
t=time.monotonic();changes=[]
for row in original['rows']:
 selected=[s for s in row['sites'] if s['rbp_base'] and any(not a['ordered'] for a in s['arm'])]
 if not selected:continue
 src=root/'sources'/row['file'];text=src.read_text();assert hashlib.sha256(src.read_bytes()).hexdigest()==inventory[src.name]['source_sha256']
 keys={(s['function'],s['guest_pc']):s for s in selected};edits=[]
 funcs=list(FN.finditer(text))
 for n,f in enumerate(funcs):
  offset=f.end();body=text[offset:funcs[n+1].start() if n+1<len(funcs) else len(text)];comments=list(COMMENT.finditer(body))
  for j,c in enumerate(comments):
   site=keys.get((f[1],c[1]))
   if not site:continue
   wanted=collections.Counter(a['arm'] for a in site['arm'] if not a['ordered'])
   end=comments[j+1].start() if j+1<len(comments) else len(body);lower=body[c.end():end]
   for m in PLAIN.finditer(lower):
    line=m[0].strip()
    if wanted[line]:
     # Account for PLAIN's leading blank whitespace without changing instructions.
     raw=m[0];instruction=raw.lstrip();lead=raw[:-len(instruction)]
     replacement=lead+instruction+'\n    dmb ishld' if m[1].startswith('ld') else lead+'dmb ish\n    '+instruction
     edits.append((offset+c.end()+m.start(),offset+c.end()+m.end(),replacement));wanted[line]-=1
   assert not any(wanted.values()),(site,wanted)
 for start,end,repl in sorted(edits,reverse=True):text=text[:start]+repl+text[end:]
 out=dest/'sources'/src.name;out.write_text(text)
 after=audit(out,original.get("cfg",False));left=[s for s in after['sites'] if s['rbp_base'] and any(not z['ordered'] for z in s['arm'])];assert not left,left
 changes.append(dict(file=src.name,barriers=len(edits),bytes_before=src.stat().st_size,bytes_after=out.stat().st_size))
patch_seconds=time.monotonic()-t
start=time.monotonic()
def build(change):
 src=dest/'sources'/change['file'];obj=dest/'objects'/(src.stem+'.o');cmd=['clang-19','--target=aarch64-none-elf','-mcpu=cortex-a78c+crypto','-c',str(src),'-o',str(obj)]
 r=subprocess.run(cmd,capture_output=True,text=True);assert not r.returncode,r.stderr;return dict(file=src.name,cmd=cmd,rc=r.returncode)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:commands=list(pool.map(build,changes))
compile_seconds=time.monotonic()-start
# Every unchanged object remains a read-only local copy of the sealed object.
changed={Path(x['file']).stem for x in changes};rsp=[]
for it in inventory.values():rsp.append(str((dest/'objects' if it['name'] in changed else root/'objects')/(it['name']+'.o')))
(dest/'replacement.rsp').write_text(''.join('"'+s+'"\n' for s in rsp))
result=dict(files=len(changes),barriers=sum(c['barriers'] for c in changes),patch_and_reaudit_seconds=patch_seconds,compile_seconds=compile_seconds,remaining_unordered_base_rbp=0,changes=changes,commands=commands)
(dest/'results.json').write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k not in ['changes','commands']})
