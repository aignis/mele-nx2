"""Run coverage/rejection checks through the complete linked Linux replay."""
from pathlib import Path
import hashlib,json,struct,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/t2536');B=Path('/tmp/me1-build/t2536/full/fixtures');B.mkdir(parents=True,exist_ok=True)
exe=O/'me1_replay-linux'
def frame(words,ranges):
 return struct.pack('<6I',0x4631454d,0x454d4152,1,1,len(ranges),0)+struct.pack('<4Q',0x1000,len(words)*4,0,0)+b''.join(struct.pack('<2Q',a,len(data))+data for a,data in ranges)
nop=struct.pack('<2I',0xc0001000,0)
zero=frame([0,0],[(0x1000,nop),(0x2000,bytes(16))])
ib=struct.pack('<4I',0xc0023f00,0x3000,0,2)
files={'zero':zero,'truncated':zero[:-1], 'missing-ib':frame([0]*4,[(0x1000,ib)]),'covered-ib':frame([0]*4,[(0x1000,ib),(0x3000,nop)])}
for name,data in files.items():(B/(name+'.me1cap')).write_bytes(data)
rows=[]
def run(name,args,code,needle):
 p=subprocess.run([str(exe),*args],capture_output=True,text=True,timeout=30)
 (O/(name+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==code and needle in p.stdout+p.stderr,(name,p.returncode,p.stdout[-1000:],p.stderr[-1000:])
 rows.append(dict(name=name,command=[str(exe),*args],returncode=p.returncode,required_output=needle));print(name+': PASS',flush=True)
z=str(B/'zero.me1cap')
for mode in ['--check-capture-range','--check-memory-range','--check-capture-resource']:
 run(mode[2:]+'-zero',[mode,z,'0x2000','16'],0,'CAPTURE_RANGE_OK bytes=16 zero_bytes=16 graphics_executed=0')
 run(mode[2:]+'-absent',[mode,z,'0x1800','4'],1,'CAPTURE_REJECT')
run('truncated-full',['--headless',str(B/'truncated.me1cap')],1,'truncated range data')
run('missing-ib-normal',['--headless',str(B/'missing-ib.me1cap')],1,'indirect buffer is outside captured ranges')
run('covered-ib-normal',['--headless',str(B/'covered-ib.me1cap')],1,'indirect buffer execution is unsupported')
(O/'full-executable-tests.json').write_text(json.dumps(dict(status='PASS_COMPLETE_LINUX_EXECUTABLE_COVERAGE_ONLY',binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),tests=rows,fixtures={n:hashlib.sha256(data).hexdigest() for n,data in files.items()},limits=['Synthetic coverage fixtures, no physical F4 capture','No Vulkan graphics execution or F4-22 abort reproduction','R0 remains open']),indent=2)+'\n')
