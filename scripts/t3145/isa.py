from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3143';I=O/'isa';I.mkdir(exist_ok=True);sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c';elf,_,_,ph=read(O/'switch-nx2.elf');lines=(O/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l);kept={};section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
rows=[]
for n in ['backend.cpp','lift_videoout','lift_render_job','lift_videocore_bridge']:
 obj=R/'out/t3140-build'/(n+'.o');raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[]
 for name,s in ss.items():
  if not s[2]&4 or not s[5]or not any(k[1]==name and (k[0]==str(obj) or k[0].endswith('(backend.cpp.o)') and n=='backend.cpp') for k in kept):continue
  addr,z=next(v for k,v in kept.items() if k[1]==name and (k[0]==str(obj) or k[0].endswith('(backend.cpp.o)') and n=='backend.cpp'));assert z==s[5];p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
 assert spans,n
 linked=I/(n+'-linked.o');linked.write_bytes(patched)
 for file,label in [(obj,'input'),(linked,'linked')]:
  out=I/(n+'-'+label+'.json');p=subprocess.run(['python3',str(audit),str(file),str(out)],capture_output=True,text=True);(I/(n+'-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0;result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve']
 rows.append(dict(object=str(obj),sha256=sha(obj),linked_sha256=sha(linked),spans=spans))

(I/'objects-result.json').write_text(json.dumps(rows,indent=2));print('PASS input and relocated ISA four objects')
