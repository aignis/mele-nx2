from pathlib import Path
import argparse,subprocess,re,json,hashlib,math,statistics
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(exist_ok=False)
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';obj=a.build/'switch/decode.o'
nm=subprocess.check_output([prefix+'nm','-S',str(obj)],text=True);rel=subprocess.check_output([prefix+'objdump','-r',str(obj)],text=True)
(o/'symbols.log').write_text(nm);(o/'relocations.log').write_text(rel)
subprocess.run([prefix+'objcopy','--dump-section','.text='+str(o/'text.bin'),str(obj)],check=True);text=(o/'text.bin').read_bytes()
functions=[]
for name in ['lift_cpp_decode_eager_604110','lift_cpp_decode_flags_604110']:
 m=re.search(r'^([0-9a-f]+) ([0-9a-f]+) T '+name+'$',nm,re.M);assert m
 start,size=[int(v,16) for v in m.groups()];rs=[]
 for line in rel.split('RELOCATION RECORDS FOR [.text]:')[1].split('RELOCATION RECORDS FOR [')[0].splitlines():
  m=re.match(r'^([0-9a-f]+)\s+(R_AARCH64_\S+)\s+(.*)$',line)
  if m and start<=int(m[1],16)<start+size:rs.append([int(m[1],16)-start,m[2],m[3]])
 functions.append(dict(name=name,bytes=size,sha256=hashlib.sha256(text[start:start+size]).hexdigest(),relocations=rs))
assert functions[0]['sha256']==functions[1]['sha256'];assert functions[0]['relocations']==functions[1]['relocations']
summary={}
for name in ['thor-aa01','thor-ab01','thor-gate02','thor-aa02','thor-ab02']:
 s=(a.evidence/name/'mode0-enabled1.log').read_text();ws={}
 for workload in [0,128,768,1234]:
  rows=[line for line in s.splitlines() if line.startswith('LOCAL workload='+str(workload)+' ')];assert len(rows)==8
  ratios=[]
  for k,row in enumerate(rows):
   assert ('order='+('BA' if k&1 else 'AB')) in row
   x,y=row.split('checksum=')[1].split('/');assert x==y
   ratios.append(float(row.split('ratio=')[1].split()[0]))
  logs=list(map(math.log,ratios));mean=statistics.mean(logs);half=2.364624251*statistics.stdev(logs)/math.sqrt(8)
  ws[str(workload)]=dict(pairs=8,calls_per_variant_per_pair=20000,ratios=ratios,geomean=math.exp(mean),ci95=[math.exp(mean-half),math.exp(mean+half)])
 summary[name]=ws
(o/'audit.json').write_text(json.dumps(dict(status='PASS',functions=functions,machine_code_and_relocations_identical=True,timing=summary,method='Paired log ratios; Student t(df=7) two-sided 95% CI. Thread CPU clock; core7; identical resets outside intervals. Initial01 and final02 harness attempts all preserved;02 adds selector overhead arm and common indirect call.',decision='No local materialization benefit;compiler already produces identical machine code. Optional experiment only;no game/FPS claim.'),indent=2)+'\n')
print('AUDIT PASS: machine code and relocations identical')
for name,ws in summary.items():print(name,{w:[round(x['geomean'],6),*[round(v,6) for v in x['ci95']]] for w,x in ws.items()})
