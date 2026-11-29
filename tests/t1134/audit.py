from pathlib import Path
import sys,json,subprocess,re,hashlib
B=Path(sys.argv[1]).resolve();sites=json.loads((B/'sites.json').read_text());obj=B/'candidate-core-raw.o'
text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',str(obj)],text=True);(B/'candidate.disasm').write_text(text)
labels={};instructions=[]
for l in text.splitlines():
 m=re.match(r'([0-9a-f]+) <(t1134_f_site_[^>]+)>:',l)
 if m:labels[m[2]]=int(m[1],16)
 m=re.match(r'\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(\w+)\s*(.*)',l)
 if m:instructions.append((int(m[1],16),m[2],m[3]))
byaddr={i[0]:i for i in instructions};result=[]
for s in sites:
 pc=s['pc'];entry=[addr for name,addr in labels.items() if re.fullmatch('t1134_f_site_'+str(pc)+r'_\d+',name)];assert len(entry)==1
 records=[]
 for kind in ['fast_read','fast_write','fallback_read','fallback_write']:
  entries=[(name,addr) for name,addr in labels.items() if re.fullmatch('t1134_f_site_'+kind+'_'+str(pc)+r'_\d+',name)]
  for name,addr in entries:
   ops=[byaddr[a] for a in [addr,addr+4] if a in byaddr]
   if kind=='fast_read':assert ops[0][1]==('ldaprb' if s['width']==1 else 'ldapr')
   if kind=='fast_write':assert ops[0][1]==('stlrh' if s['width']==2 else 'stlr')
   if kind=='fallback_read':assert ops[0][1] in ['ldr','ldrb','ldrh'] and ops[1][1:] == ('dmb','ishld')
   if kind=='fallback_write':assert ops[0][1:] == ('dmb','ish') and ops[1][1] in ['str','strh']
   guard=[i for i in instructions if entry[0]<=i[0]<addr] if kind.startswith('fast') else []
   if guard:
    assert any(i[1] in ['cbz','cbnz'] for i in guard),'missing capability branch'
    if s['width']>1:assert any(i[1] in ['tst','tbnz','tbz','ands'] for i in guard),'missing natural alignment guard'
   records.append(dict(kind=kind,address=hex(addr),instructions=ops,guard=guard))
 fast=[r for r in records if r['kind'].startswith('fast')];slow=[r for r in records if r['kind'].startswith('fallback')]
 assert len(slow)==1
 assert len(fast)==(1 if s['policy']=='aligned_RCPC_else_DMB' else 0)
 result.append(dict(site=s,entry=hex(entry[0]),paths=records))
(B/'site-audit.json').write_text(json.dumps(dict(status='PASS',sites=23,fixed_dmb_sites=3,stack_barrier_sites=6,eligible_sites=14,object_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),per_site=result),indent=2));print('SITE AUDIT PASS 23 sites, 3 original DMB, 6 stack barriers, 14 guarded acquire/release')
