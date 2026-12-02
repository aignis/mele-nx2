from pathlib import Path
import json,re,subprocess,hashlib
O=Path(__file__).resolve().parent;Q=O/'differential';rows=json.loads((O/'synthetic-successor-cases.json').read_text());S=O/'synthetic-successor';S.mkdir(exist_ok=True)
# Each fixture occupies a distinct guest address, with original encoded bytes
# executed natively. ARM snippets come from the actual admitted producer pass.
entries=[];stops=[];image=bytearray(0x50000)
for k,row in enumerate(rows):
 pc=0x20000+k*0x100;code=bytes.fromhex(row['hex'])+bytes.fromhex('b878563412');image[pc:pc+len(code)]=code;entries.append(pc);stops.append(pc+len(code))
(S/'image.bin').write_bytes(image)
c=(Q/'test.c').read_text();c=re.sub(r'static uint64_t entries\[\]=\{[^}]+\},stops\[\]=\{[^}]+\};','static uint64_t entries[]={'+','.join(map(str,entries))+'},stops[]={'+','.join(map(str,stops))+'};',c);c=c.replace('i<14','i<84').replace('k<14','k<84');(S/'test.c').write_text(c);(S/'native.S').write_bytes((Q/'native.S').read_bytes())
for mode in ['off','on']:
 source=(Q/(mode+'.S')).read_text();prefix=source[:source.index('case_table:')]+ 'case_table:\n'+''.join(f'.quad case{k}\n' for k in range(84));tail=source[source.index('capture_arm:'):];a=[prefix]
 for k,row in enumerate(rows):
  a +=[f'case{k}:',row[mode]+'    movz w19,#0x5678\n    movk w19,#0x1234,lsl #16\n',f'mov x17,#{stops[k]&65535}',f'movk x17,#{stops[k]>>16},lsl #16','adrp x16,hit_pc','str x17,[x16,:lo12:hit_pc]','b capture_arm']
 (S/(mode+'.S')).write_text('\n'.join(a)+'\n'+tail)
def run(cmd):
 r=subprocess.run(cmd,cwd=S,capture_output=True,text=True);assert r.returncode==0,(cmd,r.returncode,r.stderr)
run(['gcc','-O1','-fPIE','-pie','test.c','native.S','-o','native']);run(['./native','image.bin','native.bin'])
results={};cases=84*16*44
for mode in ['off','on']:
 run(['aarch64-linux-gnu-gcc','-static','-O1','-march=armv8.4-a','-Wl,-Ttext-segment=0x10000000','test.c',mode+'.S','-o',mode]);run(['qemu-aarch64-static','-cpu','max,sve=off','./'+mode,'image.bin',mode+'.bin'])
 ref=(S/'native.bin').read_bytes();got=(S/(mode+'.bin')).read_bytes();assert len(ref)==len(got)==cases*8848
 bad=[]
 for k in range(cases):
  if ref[k*8848:(k+1)*8848]!=got[k*8848:(k+1)*8848]:bad.append({'case':k,'fixture':rows[k//704]['name'],'bytes':[j for j,(u,v) in enumerate(zip(ref[k*8848:(k+1)*8848],got[k*8848:(k+1)*8848])) if u!=v][:20]})
 results[mode]={'status':'FAIL' if bad else 'PASS','cases':cases,'failures':bad[:20],'sha256':hashlib.sha256(got).hexdigest()};(S/'results.json').write_text(json.dumps(results,indent=2));assert not bad,results[mode]
print('PASS',cases,'synthetic cases each OFF and ON, 84 fixtures; includes immediate killers and flag-neutral first successor')
