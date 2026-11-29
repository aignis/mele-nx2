from pathlib import Path
import json,hashlib,subprocess,shutil,sys
R=Path(__file__).resolve().parents[2];O=R/('out/'+(sys.argv[1] if len(sys.argv)>1 else 't1087-capture'));O.mkdir(parents=True,exist_ok=False)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s')
s=source.read_text()
hook=['sub sp,sp,#768']
for i in range(0,30,2):hook+=['stp x%d,x%d,[sp,#%d]'%(i,i+1,i*8)]
hook+=['str x30,[sp,#240]','mrs x9,nzcv','str x9,[sp,#248]']
for i in range(0,32,2):hook+=['stp q%d,q%d,[sp,#%d]'%(i,i+1,256+i*16)]
hook+=['bl _recomp_guest_context_v2','mov x2,x16','mov x0,sp','mov w1,#PHASE','bl t1087_capture']
for i in range(0,32,2):hook+=['ldp q%d,q%d,[sp,#%d]'%(i,i+1,256+i*16)]
hook+=['ldr x9,[sp,#248]','msr nzcv,x9','ldr x30,[sp,#240]']
for i in range(0,30,2):hook+=['ldp x%d,x%d,[sp,#%d]'%(i,i+1,i*8)]
hook+=['add sp,sp,#768']
h='\n    '.join(hook)+'\n'
assert s.count('L_fn_0x604f60_loc_0x605120:')==1
# Entry hook precedes the label: the internal back edge must NOT recapture.
s=s.replace('L_fn_0x604f60_loc_0x605120:',h.replace('PHASE','0')+'L_fn_0x604f60_loc_0x605120:')
s=s.replace('L_fn_0x604f60_loc_0x6053af:','L_fn_0x604f60_loc_0x6053af:\n    '+h.replace('PHASE','1'))
(O/'code_125.s').write_text(s)
subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a',str(O/'code_125.s'),'-o',str(O/'code_125.o')],check=True)
subprocess.run(['aarch64-linux-gnu-gcc','-O2','-g','-pthread','-Wall','-Wextra','-Werror','-c',str(R/'tests/t1087/capture.c'),'-o',str(O/'snapshot.o')],check=True)
c=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/build.json').read_text())
old='/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects/code_125.o'
assert c['link'].count(old)==1 and sha(old)=='ecd1d3ea27cbed935d718663c9e3cfd01022e7db587646791a59b4e4aff5c7c6'
link=[str(O/'code_125.o') if x==old else str(O/'lift-host-t1087') if x.endswith('/lift-host-t976') else '-Wl,-Map='+str(O/'link.map') if x.startswith('-Wl,-Map=') else x for x in c['link']]
link.insert(1,str(O/'snapshot.o'))
with (O/'link.log').open('w') as f:subprocess.run(link,stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'build.json').write_text(json.dumps(dict(binary_sha256=sha(O/'lift-host-t1087'),control_sha256=c['binary_sha256'],source_sha256=sha(source),link=link,diagnostic=True,not_a_candidate=True),indent=2))
print('BUILD_CAPTURE_PASS',sha(O/'lift-host-t1087'),flush=True)
