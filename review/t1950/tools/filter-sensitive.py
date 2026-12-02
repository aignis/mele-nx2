import subprocess,json,re,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1950-publication'
exec((O/'sources.py').read_text().split('\nrows=[]\n')[0].replace("'source-index'","'sensitive-index'"))
ref='revision/t1950-runtime-docs';tip=git(R,'rev-parse',ref).decode().strip();entries=[]
for l in git(R,'ls-tree','-r',tip).decode().splitlines():
 info,name=l.split('\t',1)
 if name.endswith(('.json','.md','.txt','.log')):entries.append((name,info.split()[2]))
data=batch(R,list(dict.fromkeys(o for n,o in entries)));bad=[]
for name,oid in entries:
 if name=='PUBLICATION-MANIFEST.json':continue
 b=data[oid][1];s=b.decode('utf-8-sig');reasons=[]
 if name.endswith('.json') and re.search(r'"(?:asm|disasm|mnemonic|opcode_bytes|raw_bytes|word|encoding|insn|instruction|opcode)"\s*:\s*"',s):reasons.append('Instruction/disassembly string field mixed into text evidence')
 if re.search(r'(?mi)^\s*(?:0x)?[0-9a-f]{6,16}:\s+(?:ldr|str|mov|ldp|stp|add|sub|cmp|cset|b\.\w+|bl|ret|orr|and)\s',s):reasons.append('Addressed disassembly without encoded word column')
 if re.search(r'(?m)^\s*[0-9a-fA-F]{8,16}\s+(?:[0-9a-fA-F]{2}\s+){16}',s):reasons.append('Hex memory dump')
 if reasons:bad.append(dict(path=name,oid=oid,reason=reasons))
manifest=json.loads((O/'runtime-docs-final-manifest.json').read_text());paths={r['path'] for r in bad};manifest['files']=[r for r in manifest['files'] if r['path'] not in paths];manifest['excluded'].extend(bad)
# Remove sensitive mixed files from a new root snapshot, so no excluded content enters new history.
files={}
for l in git(R,'ls-tree','-r',tip).decode().splitlines():
 info,name=l.split('\t',1)
 if name not in paths and name!='PUBLICATION-MANIFEST.json':files[name]=info.split()[2]
files['PUBLICATION-MANIFEST.json']=git(R,'hash-object','-w','--stdin',input=json.dumps(manifest,indent=2).encode()).decode().strip();c=commit(R,files,ref,'T1950 reviewed source and evidence snapshot excluding mixed disassembly');(O/'runtime-docs-final-plan.json').write_text(json.dumps(dict(commit=c,ref=ref,files=len(files),excluded=len(manifest['excluded']),additional_exclusions=bad),indent=2));(O/'runtime-docs-final-manifest.json').write_text(json.dumps(manifest,indent=2));print('final',c,'files',len(files),'additional exclusions',len(bad));print([x['path'] for x in bad])
