from pathlib import Path
import subprocess,re,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3363';D=json.loads((O/'objects.json').read_text());h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for row in D['objects']:
 assert h(row['path'])==row['sha256'];d=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-drC',row['path']],text=True);chunks=re.split(r'(?=^[0-9a-f]+ <)',d,flags=re.M);gc=[s for s in chunks if s.startswith('000')and 'BufferCache::RunGarbageCollector()' in s.splitlines()[0]];assert gc
 text=''.join(gc);(O/('gc-variant-'+str(row['enabled'])+'.txt')).write_text(text)
 assert ('fprintf' in text)==(row['enabled']==0)
D.update(status='PASS_OBJECT_AND_GC_CALLSITE_REMOVAL_R0_PENDING',audit=json.loads((O/'audit.json').read_text()),limits=['static reachable callsites, no physical invocation count','variant removes only GC log, leaves other diagnostic overhead','R0 unavailable T3356; no correctness or gain acceptance'])
(O/'receipt.json').write_text(json.dumps(D,indent=2)+'\n');print(D['status'])
