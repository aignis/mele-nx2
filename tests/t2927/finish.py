from pathlib import Path
import hashlib,json,subprocess
w=Path(__file__).resolve().parents[2];o=Path('V:/masseffect/me1-sw2/out/t2927');p=w/'metadata/tasks/T2927/receipt.json';r=json.loads(p.read_text())
r['unit']={'cases':96768,'effective_zero_preserved':36864,'runs':2,'result':'PASS','scope':'SHL 8/16/32/64; defined and preserved bits only; CF undefined at count >= width; OF undefined except count 1; AF undefined for nonzero count'}
r['real_entry']={'pc':'0x67862','cases':128,'inputs':['0','0x100000000'],'results':[0,0],'cf':[0,1],'qemu_runs':2}
r['limits'].append('T2926 reports no CF reader before overwrite in explicit successors up to 24 instructions over 38092 SHL; game effect unproven.')
r['unit_sources']={}
for rel in ['tests/t2927/unit.py','tests/t2927/flags-bank.cpp','tests/t2927/shifts.go','tests/t2894/flags.h']:
 b=subprocess.check_output(['git','show',r['code_commit']+':'+rel],cwd=w);assert b==(w/rel).read_bytes().replace(b'\r\n',b'\n');r['unit_sources'][rel]=hashlib.sha256(b).hexdigest()
r['unit_artifacts']={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in o.iterdir() if x.is_file() and (x.name.startswith('unit-') or x.name in ['shift-step.cpp','oracle.bin','flags.elf','flags-bank.cpp'])}
for n in range(2):assert json.loads((o/('unit-qemu-'+str(n)+'.stdout')).read_text())['cases']==96768
assert (o/'qemu.stdout').read_bytes()==(o/'qemu-repeat.stdout').read_bytes()
p.write_text(json.dumps(r,indent=2)+'\n')
