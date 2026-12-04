"""Synthetic validator fixtures only; no candidate images or NRO execution."""
from pathlib import Path
import hashlib,json,subprocess,sys,copy
import struct,zlib
W=Path(__file__).resolve().parents[2];B=Path('/tmp/me1-build/t3231-tests');B.mkdir(parents=True,exist_ok=True);O=Path('/mnt/v/masseffect/me1-sw2/out/t3231');O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
(B/'fake.nro').write_bytes(b'SYNTHETIC_VALIDATOR_FIXTURE');(B/'fake.elf').write_bytes(b'SYNTHETIC_ELF_FIXTURE');chunk=lambda k,p:struct.pack('>I',len(p))+k+p+struct.pack('>I',zlib.crc32(k+p)&0xffffffff)
(B/'frame.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',16,16,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes(16*3))*16))+chunk(b'IEND',b''))
base=[dict(kind='present',sequence=0,time_ms=0,revision=0,menu_open=False,final=False,text='Captura en curso - 1/3',status_text='Captura en curso - 1/3'),dict(kind='present',sequence=1,time_ms=100,revision=0,menu_open=False,final=True,text='Captura guardada - 3/3',status_text='Captura guardada - 3/3'),dict(kind='present',sequence=2,time_ms=1000,revision=0,menu_open=False,final=True,text='FPS 60\nCaptura guardada - 3/3',status_text='Captura guardada - 3/3'),dict(kind='exit_decision',time_ms=2100,revision=0,allow_exit=True,writers_closed=True,expected_streams=8,finished_streams=8,open_streams=0,error_code=0)]
results=[]
for case in ['valid','short','stale','menu','missing','changed','open-writer']:
 events=copy.deepcopy(base)
 if case=='short':events[-1]['time_ms']=2099
 if case=='stale':events[-1]['revision']=1
 if case=='menu':events[2]['menu_open']=True
 if case=='missing':events[2]['sequence']=3
 if case=='changed':events[2]['status_text']='Captura incompleta'
 if case=='open-writer':events[-1]['open_streams']=1
 trace=B/(case+'.jsonl');trace.write_text(''.join(json.dumps(e)+'\n'for e in events));package=dict(task='T3231',check_nro='PASS',case='success',nro=dict(path=str(B/'fake.nro'),sha256=sha(B/'fake.nro')),elf=dict(path=str(B/'fake.elf'),sha256=sha(B/'fake.elf')),trace=dict(path=str(trace),sha256=sha(trace)),bank=dict(execution='bank_selected_code',nro_sha256=sha(B/'fake.nro'),mocked_components=['ALL SYNTHETIC TEST FIXTURE']),images={phase:dict(path=str(B/'frame.png'),sha256=sha(B/'frame.png'),sequence=seq)for phase,seq in [('progress',0),('result',1)]});p=B/(case+'.json');p.write_text(json.dumps(package))
 cmd=[sys.executable,str(W/'scripts/t3231/collect.py'),'--package',str(p),'--output',str(B/(case+'-result.json')),'--png-dir',str(B/'test-pngs')];r=subprocess.run(cmd,capture_output=True,text=True);assert (r.returncode==0)==(case=='valid'),(case,r.stderr);results.append(dict(case=case,accepted=r.returncode==0))
(O/'tool-tests.json').write_text(json.dumps(dict(status='PASS',cases=results,scope='Synthetic validator tests; no actual NRO/ELF, no candidate images; outputs confined to /tmp/me1-build/t3231-tests'),indent=2));print('PASS validator: valid 2000 ms; six incomplete/stale/changed cases rejected')
